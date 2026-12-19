"""Readers that turn common annotation formats into the shared MillionAnimals format.

Each reader returns a DataFrame with ``geometry, image_path, label, source`` and, when the
source publishes class names, ``original_label`` (see :mod:`data_prep.converters.schema`).

Coordinates are converted to pixels with the origin at the image's top-left corner.

Arguments shared by every reader:

- ``source``: dataset name written to the ``source`` column.
- ``images_dir``: folder the image names are relative to. When given, ``image_path`` is
  absolute; when omitted it is the name as published.
- ``label``: value for the ``label`` column (``"Animal"``). Pass ``label=None`` to use
  the published class name as the label instead.
- ``label_map``: optional dict from published class name to the value written to
  ``label``; classes missing from the dict are dropped (use it to remove non-animal
  classes such as "vehicle").
"""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Union

import pandas as pd

from . import schema
from .schema import DEFAULT_LABEL

PathLike = Union[str, Path]
IMAGE_SUFFIXES = (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".JPG", ".JPEG", ".PNG",
                  ".TIF", ".TIFF")


def _label_for(original, label: Optional[str], label_map: Optional[Dict[str, str]]):
    """Return the label to write, or None when the class should be dropped."""
    if label_map is not None:
        return label_map.get(str(original))
    if label is None:
        return str(original)
    return label


def _image_size(path: Path):
    from PIL import Image
    with Image.open(path) as im:
        return im.size


# --------------------------------------------------------------------------------------
# COCO
# --------------------------------------------------------------------------------------


def from_coco(coco_json: PathLike,
              source: str,
              images_dir: Optional[PathLike] = None,
              geometry: str = "box",
              label: Optional[str] = DEFAULT_LABEL,
              label_map: Optional[Dict[str, str]] = None) -> pd.DataFrame:
    """Read a COCO detection JSON.

    ``geometry``:

    - ``"box"`` uses ``bbox`` (``[x, y, width, height]``).
    - ``"polygon"`` uses polygon ``segmentation``; annotations with only RLE masks are
      skipped and multi-part polygons keep their largest part.
    - ``"point"`` uses the first labelled ``keypoints`` entry when present, otherwise
      the centre of ``bbox``.
    """
    if geometry not in schema.GEOMETRY_TYPES:
        raise ValueError(f"geometry must be one of {list(schema.GEOMETRY_TYPES)}")
    with open(coco_json) as f:
        coco = json.load(f)

    images = {img["id"]: img for img in coco.get("images", [])}
    categories = {c["id"]: c.get("name", str(c["id"])) for c in coco.get("categories", [])}

    rows = []
    for ann in coco.get("annotations", []):
        img = images.get(ann["image_id"])
        if img is None:
            continue
        original = categories.get(ann.get("category_id"), ann.get("category_id"))
        out_label = _label_for(original, label, label_map)
        if out_label is None:
            continue

        geom = None
        if geometry == "box" and ann.get("bbox"):
            x, y, w, h = ann["bbox"]
            if w > 0 and h > 0:
                geom = schema.xywh_wkt(x, y, w, h)
        elif geometry == "polygon":
            seg = ann.get("segmentation")
            if isinstance(seg, list) and seg:
                parts = [list(zip(p[0::2], p[1::2])) for p in seg if len(p) >= 6]
                if parts:
                    from shapely.geometry import Polygon
                    largest = max(parts, key=lambda p: Polygon(p).area)
                    geom = schema.polygon_wkt(largest)
        elif geometry == "point":
            kps = ann.get("keypoints")
            if kps:
                for i in range(0, len(kps) - 2, 3):
                    if kps[i + 2] > 0:
                        geom = schema.point_wkt(kps[i], kps[i + 1])
                        break
            if geom is None and ann.get("bbox"):
                x, y, w, h = ann["bbox"]
                geom = schema.point_wkt(x + w / 2, y + h / 2)
        if geom is None:
            continue

        rows.append(
            schema.record(geom, schema.resolve_image_path(img["file_name"], images_dir), source,
                          out_label, original))
    return schema.to_frame(rows)


# --------------------------------------------------------------------------------------
# YOLO
# --------------------------------------------------------------------------------------


def _find_image(labels_file: Path, images_dir: Path) -> Optional[Path]:
    for suffix in IMAGE_SUFFIXES:
        candidate = images_dir / (labels_file.stem + suffix)
        if candidate.is_file():
            return candidate
    return None


def from_yolo(labels_dir: PathLike,
              images_dir: PathLike,
              source: str,
              class_names: Optional[Sequence[str]] = None,
              label: Optional[str] = DEFAULT_LABEL,
              label_map: Optional[Dict[str, str]] = None) -> pd.DataFrame:
    """Read YOLO ``.txt`` label files (one per image, normalized coordinates).

    Lines with five values (``class cx cy w h``) become boxes; longer lines
    (``class x1 y1 x2 y2 ...``, YOLO segmentation) become polygons. Image sizes are read
    from the images, so ``images_dir`` is required. ``class_names`` maps class indices to
    names (for example the ``names`` list from the dataset's ``data.yaml``).
    """
    labels_dir, images_dir = Path(labels_dir), Path(images_dir)
    rows = []
    for txt in sorted(labels_dir.glob("*.txt")):
        if txt.name == "classes.txt":
            continue
        image = _find_image(txt, images_dir)
        if image is None:
            raise FileNotFoundError(f"No image found for {txt.name} in {images_dir}")
        width, height = _image_size(image)
        for line in txt.read_text().splitlines():
            parts = line.split()
            if not parts:
                continue
            cls = int(float(parts[0]))
            original = class_names[cls] if class_names is not None else str(cls)
            out_label = _label_for(original, label, label_map)
            if out_label is None:
                continue
            values = [float(v) for v in parts[1:]]
            if len(values) == 4:
                cx, cy, w, h = values
                geom = schema.box_wkt((cx - w / 2) * width, (cy - h / 2) * height,
                                      (cx + w / 2) * width, (cy + h / 2) * height)
            elif len(values) >= 6 and len(values) % 2 == 0:
                coords = [(values[i] * width, values[i + 1] * height)
                          for i in range(0, len(values), 2)]
                geom = schema.polygon_wkt(coords)
            else:
                raise ValueError(f"Unrecognized YOLO line in {txt}: {line!r}")
            rows.append(schema.record(geom, image.resolve(), source, out_label, original))
    return schema.to_frame(rows)


# --------------------------------------------------------------------------------------
# Pascal VOC
# --------------------------------------------------------------------------------------


def from_pascal_voc(xml_dir: PathLike,
                    source: str,
                    images_dir: Optional[PathLike] = None,
                    label: Optional[str] = DEFAULT_LABEL,
                    label_map: Optional[Dict[str, str]] = None) -> pd.DataFrame:
    """Read Pascal VOC ``.xml`` files (one per image, ``bndbox`` in pixels)."""
    rows = []
    for xml_file in sorted(Path(xml_dir).glob("*.xml")):
        root = ET.parse(xml_file).getroot()
        filename = root.findtext("filename") or (xml_file.stem + ".jpg")
        image_path = schema.resolve_image_path(filename, images_dir)
        for obj in root.iter("object"):
            original = (obj.findtext("name") or "").strip()
            out_label = _label_for(original, label, label_map)
            if out_label is None:
                continue
            bb = obj.find("bndbox")
            if bb is None:
                continue
            coords = [float(bb.findtext(k)) for k in ("xmin", "ymin", "xmax", "ymax")]
            rows.append(schema.record(schema.box_wkt(*coords), image_path, source, out_label,
                                      original))
    return schema.to_frame(rows)


# --------------------------------------------------------------------------------------
# Label Studio
# --------------------------------------------------------------------------------------


def _ls_image_name(task: dict) -> str:
    data = task.get("data", {})
    ref = data.get("image") or next((v for v in data.values() if isinstance(v, str)), "")
    name = Path(str(ref).split("?")[0]).name
    return name


def from_label_studio(export_json: PathLike,
                      source: str,
                      images_dir: Optional[PathLike] = None,
                      label: Optional[str] = DEFAULT_LABEL,
                      label_map: Optional[Dict[str, str]] = None,
                      strip_upload_prefix: bool = False) -> pd.DataFrame:
    """Read a Label Studio JSON export (``rectanglelabels``, ``keypointlabels`` and
    ``polygonlabels`` results; percent coordinates are scaled by ``original_width`` and
    ``original_height``).

    Uses each task's most recent annotation that was not cancelled. Set
    ``strip_upload_prefix`` to drop the ``<hash>-`` prefix Label Studio adds to uploaded
    file names.
    """
    with open(export_json) as f:
        tasks = json.load(f)

    rows = []
    for task in tasks:
        annotations = [a for a in task.get("annotations", []) if not a.get("was_cancelled")]
        if not annotations:
            continue
        name = _ls_image_name(task)
        if strip_upload_prefix and "-" in name:
            name = name.split("-", 1)[1]
        image_path = schema.resolve_image_path(name, images_dir)
        for result in annotations[-1].get("result", []):
            kind = result.get("type")
            value = result.get("value", {})
            W, H = result.get("original_width"), result.get("original_height")
            if W is None or H is None:
                continue
            names = value.get(kind) or []
            original = names[0] if names else ""
            out_label = _label_for(original, label, label_map)
            if out_label is None:
                continue
            if kind == "rectanglelabels":
                if value.get("rotation"):
                    raise ValueError("Rotated rectangles are not supported")
                geom = schema.box_wkt(value["x"] / 100 * W, value["y"] / 100 * H,
                                      (value["x"] + value["width"]) / 100 * W,
                                      (value["y"] + value["height"]) / 100 * H)
            elif kind == "keypointlabels":
                geom = schema.point_wkt(value["x"] / 100 * W, value["y"] / 100 * H)
            elif kind == "polygonlabels":
                geom = schema.polygon_wkt([(x / 100 * W, y / 100 * H)
                                           for x, y in value["points"]])
            else:
                continue
            rows.append(schema.record(geom, image_path, source, out_label, original))
    return schema.to_frame(rows)


# --------------------------------------------------------------------------------------
# Tables (DeepForest CSV and other per-annotation tables)
# --------------------------------------------------------------------------------------


def from_table(table: Union[PathLike, pd.DataFrame],
               source: str,
               image_col: str = "image_path",
               images_dir: Optional[PathLike] = None,
               box_cols: Optional[Sequence[str]] = None,
               xywh_cols: Optional[Sequence[str]] = None,
               point_cols: Optional[Sequence[str]] = None,
               label_col: Optional[str] = None,
               label: Optional[str] = DEFAULT_LABEL,
               label_map: Optional[Dict[str, str]] = None) -> pd.DataFrame:
    """Read a table with one annotation per row.

    Give exactly one of:

    - ``box_cols``: ``(xmin, ymin, xmax, ymax)`` column names.
    - ``xywh_cols``: ``(x, y, width, height)`` column names, top-left corner.
    - ``point_cols``: ``(x, y)`` column names.

    Rows with missing coordinates (images without animals) are dropped.
    """
    df = table if isinstance(table, pd.DataFrame) else pd.read_csv(table)
    given = [c for c in (box_cols, xywh_cols, point_cols) if c is not None]
    if len(given) != 1:
        raise ValueError("Give exactly one of box_cols, xywh_cols or point_cols")
    coord_cols = list(given[0])
    missing = [c for c in coord_cols + [image_col] + ([label_col] if label_col else [])
               if c not in df.columns]
    if missing:
        raise ValueError(f"Columns not found: {missing}; table has {list(df.columns)}")

    rows = []
    for _, row in df.dropna(subset=coord_cols).iterrows():
        original = row[label_col] if label_col else None
        if original is None and (label is None or label_map is not None):
            raise ValueError("label=None or label_map needs label_col")
        out_label = _label_for(original, label, label_map)
        if out_label is None:
            continue
        values = [row[c] for c in coord_cols]
        if box_cols is not None:
            geom = schema.box_wkt(*values)
        elif xywh_cols is not None:
            geom = schema.xywh_wkt(*values)
        else:
            geom = schema.point_wkt(*values)
        rows.append(
            schema.record(geom, schema.resolve_image_path(row[image_col], images_dir), source,
                          out_label, original))
    return schema.to_frame(rows)


def from_deepforest_csv(csv: PathLike,
                        source: str,
                        images_dir: Optional[PathLike] = None,
                        label: Optional[str] = DEFAULT_LABEL,
                        label_map: Optional[Dict[str, str]] = None) -> pd.DataFrame:
    """Read a DeepForest CSV (``image_path`` and either ``xmin..ymax`` or ``x, y``)."""
    df = pd.read_csv(csv)
    label_col = "label" if "label" in df.columns else None
    if {"xmin", "ymin", "xmax", "ymax"} <= set(df.columns):
        return from_table(df, source, images_dir=images_dir,
                          box_cols=("xmin", "ymin", "xmax", "ymax"), label_col=label_col,
                          label=label, label_map=label_map)
    if {"x", "y"} <= set(df.columns):
        return from_table(df, source, images_dir=images_dir, point_cols=("x", "y"),
                          label_col=label_col, label=label, label_map=label_map)
    raise ValueError(f"Not a DeepForest box or point CSV: {list(df.columns)}")


READERS = {
    "coco": from_coco,
    "yolo": from_yolo,
    "voc": from_pascal_voc,
    "label_studio": from_label_studio,
    "deepforest": from_deepforest_csv,
}
