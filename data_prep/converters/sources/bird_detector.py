"""Training data of the Weecology general bird detector (weecology/deepforest-models).

The bird detector merges ~20 airborne bird datasets into one DeepForest box CSV. The
merged data live on HiPerGator under ``/blue/ewhite/b.weinstein/bird_detector_retrain``:

- ``data/``: every image (mostly symlinks to the original crops, plus the BOEM, KGI,
  SeaBee tiles and Izembek crops cut by the bird recipe scripts).
- ``arch_comparison/splits/<split>/{train,val,test}.csv``: the split CSVs written by
  ``deepforest_models.birds.splits`` with columns
  ``image_path, xmin, ymin, xmax, ymax, label, source, domain, parent``. ``label`` is
  always ``Bird``; ``parent`` is the original frame a tile was cut from; ``source`` is
  one of the keys of :data:`SOURCES` below. Empty images are rows of ``0, 0, 0, 0``.

Every split (``in_domain``, ``out_of_domain``, ...) holds the same boxes, so reading the
three files of any one split gives the whole dataset. This converter reads them, drops
empty images and the synthetic ``blank`` source, and writes one shared-format CSV per
source so that each dataset keeps its own ``source`` for MillionAnimals' zero-shot
splits. The extra ``parent`` column is kept so tiles from one frame can stay in the same
split.

Each source is tagged with an access level:

- ``public``: openly downloadable (link in :data:`SOURCES`).
- ``unverified``: used in the 2022 bird detector paper but not in its Zenodo record;
  check the license before release.
- ``restricted``: BOEM/USGS offshore surveys, not public. Skipped unless asked for.

The zero-shot Everglades 2026 set (``everglades2026/gt_all.csv``, never trained on) can
be converted with the ``everglades2026`` subcommand; its species is kept in
``original_label``.

Examples::

    BASE=/blue/ewhite/b.weinstein/bird_detector_retrain
    python -m data_prep.converters.sources.bird_detector splits \\
        --splits-dir $BASE/arch_comparison/splits/in_domain \\
        --images-dir $BASE/data --output-dir data_prep/annotations/birds
    python -m data_prep.converters.sources.bird_detector everglades2026 \\
        --csv $BASE/everglades2026/gt_all.csv \\
        --images-dir /blue/ewhite/everglades/open_drone_map/RawData/SkyScoutFlights \\
        --output data_prep/annotations/birds/everglades_2026.csv
"""

from __future__ import annotations

import argparse
import os
import re
from pathlib import Path
from typing import Dict, Iterable, Optional, Sequence

import pandas as pd

from .. import schema

ZENODO_2022 = "https://doi.org/10.5281/zenodo.5033174"
LILA = "https://lila.science/datasets"

# key in the bird detector's ``source`` column -> (MillionAnimals source, access, link)
SOURCES: Dict[str, tuple] = {
    # Weinstein et al. 2022, Ecological Applications, general bird detector paper.
    "everglades": ("Weinstein et al. 2022 Everglades", "public", ZENODO_2022),
    "hayes": ("Weinstein et al. 2022 Hayes", "public", ZENODO_2022),
    "mckellar": ("Weinstein et al. 2022 McKellar", "public", ZENODO_2022),
    "monash": ("Weinstein et al. 2022 Monash", "public", ZENODO_2022),
    "palmyra": ("Weinstein et al. 2022 Palmyra", "public", ZENODO_2022),
    "penguins": ("Weinstein et al. 2022 Penguins", "public", ZENODO_2022),
    "pfeifer": ("Weinstein et al. 2022 Pfeifer", "public", ZENODO_2022),
    "seabirdwatch": ("Weinstein et al. 2022 Seabirdwatch", "public", ZENODO_2022),
    "terns": ("Weinstein et al. 2022 Terns", "public", ZENODO_2022),
    "neill": ("Weinstein et al. 2022 Neill", "unverified", None),
    "umesc": ("Weinstein et al. 2022 UMESC", "unverified", None),
    "murres": ("Weinstein et al. 2022 Murres", "unverified", None),
    "schedl": ("Weinstein et al. 2022 Schedl", "unverified", None),
    # Added for the bird detector retrain.
    "izembek": ("USGS Izembek Lagoon Waterfowl", "public", LILA),
    "drones_for_ducks": ("Drones for Ducks Migratory Waterfowl", "public", LILA),
    "kgi": ("King George Island Penguin Nests", "public",
            "https://doi.org/10.25452/figshare.plus.33283815.v1"),
    "seabee": ("SeaBee Norway Seabirds", "public", "https://doi.org/10.5281/zenodo.17379310"),
    "boem_2016_2020": ("BOEM Offshore Birds 2016-2020", "restricted", None),
    "boem_2021_2026": ("BOEM Offshore Birds 2021-2026", "restricted", None),
    "boem_frames": ("BOEM Offshore Birds Frames", "restricted", None),
}
SKIP_SOURCES = {"blank"}  # synthetic white images with no birds
DEFAULT_ACCESS = ("public", "unverified")
BOX_COLS = ["xmin", "ymin", "xmax", "ymax"]


def _box_wkt(df: pd.DataFrame) -> pd.Series:
    # Same output as schema.box_wkt, vectorised for the ~1.6M boxes.
    x0, y0, x1, y1 = (df[c].astype(float).map(repr) for c in BOX_COLS)
    return ("POLYGON ((" + x1 + " " + y0 + ", " + x1 + " " + y1 + ", " + x0 + " " + y1 + ", " +
            x0 + " " + y0 + ", " + x1 + " " + y0 + "))")


def _boxes(df: pd.DataFrame) -> pd.DataFrame:
    """Drop empty-image rows (0,0,0,0) and boxes with no area."""
    df = df.dropna(subset=BOX_COLS)
    return df[(df["xmax"] > df["xmin"]) & (df["ymax"] > df["ymin"])]


def _join(images_dir: Optional[Path], names: pd.Series) -> pd.Series:
    if images_dir is None:
        return names.astype(str)
    root = str(images_dir)
    return names.astype(str).map(lambda n: os.path.join(root, n))


def read_splits(splits_dir, files: Sequence[str] = ("train.csv", "val.csv", "test.csv")):
    """Concatenate the split CSVs of one bird detector split, without duplicate rows."""
    frames = [pd.read_csv(Path(splits_dir) / f) for f in files if (Path(splits_dir) / f).exists()]
    if not frames:
        raise FileNotFoundError(f"None of {list(files)} found in {splits_dir}")
    return pd.concat(frames, ignore_index=True).drop_duplicates()


def convert(splits_dir,
            images_dir=None,
            access: Iterable[str] = DEFAULT_ACCESS,
            sources: Optional[Iterable[str]] = None,
            label: str = schema.DEFAULT_LABEL) -> pd.DataFrame:
    """Return the bird detector boxes in the shared format, plus a ``parent`` column.

    ``access`` picks which access levels to keep; ``sources`` (bird detector keys)
    narrows further. Unknown source keys raise, so a new source is not silently dropped.
    """
    df = read_splits(splits_dir)
    unknown = sorted(set(df["source"]) - set(SOURCES) - SKIP_SOURCES)
    if unknown:
        raise ValueError(f"Bird detector sources missing from SOURCES: {unknown}")
    access = set(access)
    keep = {k for k, (_, level, _) in SOURCES.items() if level in access}
    if sources is not None:
        keep &= set(sources)
    df = _boxes(df[df["source"].isin(keep)])

    out = pd.DataFrame({
        "geometry": _box_wkt(df),
        "image_path": _join(images_dir, df["image_path"]),
        "label": label,
        "source": df["source"].map(lambda k: SOURCES[k][0]),
        "original_label": df["label"].astype(str),
        "parent": df["parent"].astype(str) if "parent" in df.columns else df["image_path"],
    })
    return out.reset_index(drop=True)


def convert_everglades2026(csv, images_dir=None,
                           source: str = "Everglades 2026 Wading Bird Colonies",
                           label: str = schema.DEFAULT_LABEL) -> pd.DataFrame:
    """Convert ``everglades2026/gt_all.csv``; ``species`` goes to ``original_label``."""
    df = _boxes(pd.read_csv(csv))
    original = df["species"] if "species" in df.columns else df["label"]
    return pd.DataFrame({
        "geometry": _box_wkt(df),
        "image_path": _join(images_dir, df["image_path"]),
        "label": label,
        "source": source,
        "original_label": original.astype(str),
    }).reset_index(drop=True)


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def write_by_source(df: pd.DataFrame, output_dir, check_files: bool = False) -> Dict[str, Path]:
    """Write one shared-format CSV per source; return {source: path}."""
    written = {}
    for source, group in df.groupby("source", sort=True):
        path = Path(output_dir) / f"{_slug(source)}.csv"
        written[source] = schema.write_annotations(group, path, check_files=check_files)
    return written


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("splits", help="Convert the merged bird detector training data")
    s.add_argument("--splits-dir", required=True, type=Path,
                   help="Folder holding train.csv, val.csv and test.csv of one split")
    s.add_argument("--images-dir", type=Path, help="bird_detector_retrain/data")
    s.add_argument("--output-dir", required=True, type=Path)
    s.add_argument("--access", nargs="+", default=list(DEFAULT_ACCESS),
                   choices=["public", "unverified", "restricted"])
    s.add_argument("--sources", nargs="+", choices=sorted(SOURCES),
                   help="Only these bird detector sources")
    s.add_argument("--check-files", action="store_true")

    e = sub.add_parser("everglades2026", help="Convert the zero-shot Everglades 2026 set")
    e.add_argument("--csv", required=True, type=Path)
    e.add_argument("--images-dir", type=Path)
    e.add_argument("--output", required=True, type=Path)
    e.add_argument("--check-files", action="store_true")

    args = p.parse_args(argv)
    if args.command == "splits":
        df = convert(args.splits_dir, args.images_dir, args.access, args.sources)
        for source, path in write_by_source(df, args.output_dir, args.check_files).items():
            n = (df["source"] == source).sum()
            print(f"{n:>9,} boxes  {source}  -> {path}")
    else:
        df = convert_everglades2026(args.csv, args.images_dir)
        schema.write_annotations(df, args.output, check_files=args.check_files)
        print(f"Wrote {len(df):,} boxes to {args.output}")


if __name__ == "__main__":
    main()
