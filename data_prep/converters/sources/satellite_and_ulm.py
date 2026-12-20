"""Converters for three small box sources: two WorldView satellite sets and the eagle rays.

- ``white_rhino_worldview`` (#22): Roboflow YOLO export ``Real_Labels.zip`` with
  ``{train,valid,test}/{images,labels}``, one class (white rhino). Synthetic textures are
  not used.
- ``duporge2021_elephants_worldview`` (#21): ``Data.zip`` with ``{train,test}_labels.csv``
  (``filename, width, height, class, xmin, ymin, xmax, ymax``) and PNG chips in
  ``{train,test}_images``.
- ``desgarnier2022_eagle_rays`` (#16): ``eagle_ray_images.zip``, one ``.txt`` per JPEG with
  ``xmin ymin xmax ymax label`` lines in pixels (not YOLO, despite the issue's guess).

Each takes the folder the zip was extracted into::

    python -m data_prep.converters.sources.satellite_and_ulm white_rhino_worldview \
        --root raw/white_rhino_worldview/extracted --output annotations/white_rhino_worldview.csv
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from .. import schema
from ..formats import from_table, from_yolo

SOURCES = {
    "white_rhino_worldview": "Rhino WorldView-3 (Zenodo)",
    "duporge2021_elephants_worldview": "Duporge et al. 2021",
    "desgarnier2022_eagle_rays": "Desgarnier et al. 2022",
}


def white_rhino(root: Path) -> pd.DataFrame:
    frames = []
    for split in ("train", "valid", "test"):
        base = root / "Real_Labels" / split
        frames.append(
            from_yolo(base / "labels", base / "images", SOURCES["white_rhino_worldview"],
                      class_names=["white_rhino"]))
    return pd.concat(frames, ignore_index=True)


def duporge(root: Path) -> pd.DataFrame:
    frames = []
    for split in ("train", "test"):
        frames.append(
            from_table(root / "Data" / f"{split}_labels.csv",
                       SOURCES["duporge2021_elephants_worldview"],
                       image_col="filename",
                       images_dir=root / "Data" / f"{split}_images",
                       box_cols=("xmin", "ymin", "xmax", "ymax"),
                       label_col="class"))
    return pd.concat(frames, ignore_index=True)


def eagle_rays(root: Path) -> pd.DataFrame:
    rows = []
    folder = root / "eagle_ray_images"
    for txt in sorted(folder.glob("*.txt")):
        image = txt.with_suffix(".jpeg")
        for line in txt.read_text().splitlines():
            parts = line.split()
            if len(parts) < 4:
                continue
            xmin, ymin, xmax, ymax = (float(v) for v in parts[:4])
            original = " ".join(parts[4:]) or None
            rows.append(
                schema.record(schema.box_wkt(xmin, ymin, xmax, ymax), image.resolve(),
                              SOURCES["desgarnier2022_eagle_rays"], schema.DEFAULT_LABEL,
                              original))
    return schema.to_frame(rows)


CONVERTERS = {
    "white_rhino_worldview": white_rhino,
    "duporge2021_elephants_worldview": duporge,
    "desgarnier2022_eagle_rays": eagle_rays,
}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("slug", choices=sorted(CONVERTERS))
    p.add_argument("--root", required=True, type=Path, help="Folder the zip was extracted into")
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args(argv)
    df = CONVERTERS[args.slug](args.root)
    schema.write_annotations(df, args.output, check_files=True)
    print(f"Wrote {len(df)} annotations on {df.image_path.nunique()} images to {args.output}")


if __name__ == "__main__":
    main()
