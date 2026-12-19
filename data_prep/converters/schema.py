"""Shared annotation schema for MillionAnimals data_prep.

Every source converter returns a DataFrame with (at least) these columns, following the
MillionTrees convention that ``package_datasets.py`` consumes:

- ``geometry``: WKT in pixel coordinates of the image, origin at the top-left corner.
  Boxes are written as axis-aligned ``POLYGON``s, points as ``POINT`` and outlines as
  ``POLYGON``.
- ``image_path``: path to the image file (absolute when the images directory is known).
- ``label``: benchmark class, ``"Animal"`` by default.
- ``source``: dataset name, one value per source.

Optional columns:

- ``original_label``: the class name as published by the source (species, age class, ...),
  so nothing is lost when ``label`` collapses everything to ``"Animal"``.

:func:`to_deepforest` turns the shared format into DeepForest-style columns
(``xmin, ymin, xmax, ymax`` for boxes, ``x, y`` for points).
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, Optional

import pandas as pd
from shapely import wkt as shapely_wkt
from shapely.geometry import Point, Polygon, box

REQUIRED_COLUMNS = ["geometry", "image_path", "label", "source"]
OPTIONAL_COLUMNS = ["original_label"]
DEFAULT_LABEL = "Animal"

# Geometry types each benchmark accepts.
GEOMETRY_TYPES = {"box": "Polygon", "point": "Point", "polygon": "Polygon"}


def box_wkt(xmin: float, ymin: float, xmax: float, ymax: float) -> str:
    """Return an axis-aligned box as WKT, normalizing swapped corners."""
    x0, x1 = sorted((float(xmin), float(xmax)))
    y0, y1 = sorted((float(ymin), float(ymax)))
    return box(x0, y0, x1, y1).wkt


def xywh_wkt(x: float, y: float, w: float, h: float) -> str:
    """Return a box given its top-left corner, width and height as WKT."""
    return box_wkt(x, y, float(x) + float(w), float(y) + float(h))


def point_wkt(x: float, y: float) -> str:
    return Point(float(x), float(y)).wkt


def polygon_wkt(coords: Iterable[Iterable[float]]) -> str:
    return Polygon([(float(x), float(y)) for x, y in coords]).wkt


def record(geometry: str,
           image_path,
           source: str,
           label: str = DEFAULT_LABEL,
           original_label: Optional[str] = None) -> dict:
    """Build one row of the shared format."""
    return {
        "geometry": geometry,
        "image_path": str(image_path),
        "label": label,
        "source": source,
        "original_label": None if original_label is None else str(original_label),
    }


def resolve_image_path(name, images_dir=None) -> str:
    """Join ``name`` onto ``images_dir`` when given, and return it as a string."""
    if images_dir is None:
        return str(name)
    return str((Path(images_dir) / str(name)).resolve())


def to_frame(rows: list) -> pd.DataFrame:
    """Turn a list of :func:`record` dicts into a DataFrame in column order."""
    df = pd.DataFrame(rows, columns=REQUIRED_COLUMNS + OPTIONAL_COLUMNS)
    if df["original_label"].isna().all():
        df = df.drop(columns="original_label")
    return df


def geometry_kind(df: pd.DataFrame) -> str:
    """Return ``"box"``, ``"point"`` or ``"polygon"`` for a shared-format frame.

    Raises ValueError when a frame mixes points with polygons.
    """
    geoms = df["geometry"].map(shapely_wkt.loads)
    types = set(geoms.map(lambda g: g.geom_type))
    if types == {"Point"}:
        return "point"
    if types == {"Polygon"}:
        is_box = geoms.map(lambda g: abs(g.area - g.envelope.area) < 1e-6 and len(g.exterior.coords) == 5)
        return "box" if is_box.all() else "polygon"
    raise ValueError(f"Expected only Points or only Polygons, found {sorted(types)}")


def validate(df: pd.DataFrame, check_files: bool = False) -> pd.DataFrame:
    """Check a frame against the shared format and return it unchanged.

    Checks required columns, missing values, parseable non-empty WKT, non-negative
    coordinates, one geometry kind per frame and (optionally) that image files exist.
    """
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    if df.empty:
        raise ValueError("No annotations")
    nulls = df[REQUIRED_COLUMNS].isna().any()
    if nulls.any():
        raise ValueError(f"Null values in columns: {list(nulls[nulls].index)}")

    bad = []
    for i, text in df["geometry"].items():
        try:
            g = shapely_wkt.loads(text)
        except Exception:  # shapely raises several error types
            bad.append((i, "unparseable"))
            continue
        if g.is_empty:
            bad.append((i, "empty"))
        elif g.geom_type == "Polygon" and g.area <= 0:
            bad.append((i, "zero area"))
        elif min(g.bounds[:2]) < 0:
            bad.append((i, "negative coordinates"))
    if bad:
        raise ValueError(f"{len(bad)} invalid geometries, first few: {bad[:5]}")

    geometry_kind(df)

    if check_files:
        absent = [p for p in df["image_path"].unique() if not Path(p).is_file()]
        if absent:
            raise FileNotFoundError(f"{len(absent)} images not found, first few: {absent[:5]}")
    return df


def write_annotations(df: pd.DataFrame, output_csv, check_files: bool = False) -> Path:
    """Validate and write a shared-format CSV."""
    validate(df, check_files=check_files)
    output_csv = Path(output_csv)
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_csv, index=False)
    return output_csv


def to_deepforest(df: pd.DataFrame) -> pd.DataFrame:
    """Add DeepForest-style coordinate columns.

    Boxes get ``xmin, ymin, xmax, ymax``; points get ``x, y``; polygons keep only
    ``geometry``. ``image_path`` is kept as is.
    """
    out = df.copy()
    kind = geometry_kind(out)
    geoms = out["geometry"].map(shapely_wkt.loads)
    if kind == "box":
        bounds = pd.DataFrame(geoms.map(lambda g: g.bounds).tolist(),
                              columns=["xmin", "ymin", "xmax", "ymax"],
                              index=out.index)
        out = pd.concat([out, bounds], axis=1)
    elif kind == "point":
        out["x"] = geoms.map(lambda g: g.x)
        out["y"] = geoms.map(lambda g: g.y)
    return out
