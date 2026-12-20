"""Measure each source on HiPerGator and write source_stats.csv for the docs.

For every entry in sources.yaml this records the size and file count of its ``raw_dirs``,
and, when converted annotations exist, the number of images and annotations and the
geometry type. Read the Docs cannot see HiPerGator, so the docs read the committed CSV.

Converted annotations are found at the entry's ``annotations`` path, or else at
``<annotations-dir>/<slug>.csv`` (or ``<annotations-dir>/<slug>/annotations.csv``).

    python data_prep/source_registry/update_stats.py
    python data_prep/source_registry/update_stats.py --annotations-dir /path/to/annotations
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import subprocess
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
SOURCES = HERE / "sources.yaml"
STATS = HERE / "source_stats.csv"
ANNOTATIONS_DIR = Path("/blue/ewhite/b.weinstein/MillionAnimals/annotations")
COLUMNS = [
    "slug", "raw_bytes", "raw_files", "n_images", "n_annotations", "geometry_type",
    "annotations_path", "measured"
]


def du(path: Path) -> tuple:
    """Return (bytes, files) under path; (0, 0) when it does not exist."""
    if not path.exists():
        return 0, 0
    size = subprocess.run(["du", "-sb", str(path)], capture_output=True,
                          text=True).stdout.split()
    files = subprocess.run(f"find '{path}' -type f | wc -l",
                           shell=True,
                           capture_output=True,
                           text=True).stdout.strip()
    return int(size[0]) if size else 0, int(files or 0)


def find_annotations(entry: dict, annotations_dir: Path):
    candidates = [Path(entry["annotations"])] if entry.get("annotations") else []
    candidates += [
        annotations_dir / f"{entry['slug']}.csv",
        annotations_dir / entry["slug"] / "annotations.csv"
    ]
    return next((p for p in candidates if p.exists()), None)


def count_annotations(path: Path) -> tuple:
    """Return (n_images, n_annotations, geometry types) from a shared-format CSV."""
    images, n, kinds = set(), 0, set()
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            n += 1
            images.add(row["image_path"])
            kinds.add(row["geometry"].split("(", 1)[0].strip().upper())
    return len(images), n, "+".join(sorted(kinds))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--annotations-dir", type=Path, default=ANNOTATIONS_DIR)
    args = p.parse_args(argv)

    today = dt.date.today().isoformat()
    rows = []
    for entry in yaml.safe_load(SOURCES.read_text()):
        raw_bytes = raw_files = 0
        for d in entry.get("raw_dirs") or []:
            b, f = du(Path(d))
            raw_bytes, raw_files = raw_bytes + b, raw_files + f
        ann = find_annotations(entry, args.annotations_dir)
        n_images, n_ann, kind = count_annotations(ann) if ann else ("", "", "")
        if not (raw_bytes or ann):
            continue
        rows.append(dict(slug=entry["slug"], raw_bytes=raw_bytes, raw_files=raw_files,
                         n_images=n_images, n_annotations=n_ann, geometry_type=kind,
                         annotations_path=str(ann or ""), measured=today))
        print(f"{entry['slug']:40s} {raw_bytes / 1e9:8.1f} GB  {raw_files:>8} files  "
              f"{n_ann or '-':>8} annotations")

    with open(STATS, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {STATS} ({len(rows)} sources)")


if __name__ == "__main__":
    main()
