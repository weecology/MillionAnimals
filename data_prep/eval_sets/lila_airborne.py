"""Build an open airborne evaluation set from LILA BC datasets.

Downloads a reproducible sample of images (fixed seed) from LILA's public Google Cloud
bucket and writes their annotations in the shared format (``data_prep/converters``)::

    python -m data_prep.eval_sets.lila_airborne --output-dir /path/to/lila-airborne-v0

Output: ``<output-dir>/annotations.csv`` (image paths relative to it) and
``<output-dir>/images/<source>/...``. The sources are complete, published datasets whose
licences allow re-use, chosen to span birds and marine mammals, boxes and polygons, and
ground sampling distances from about 0.5 cm to several cm:

- ``Kabra_UAS_waterfowl``: UAS imagery of migratory waterfowl at New Mexico refuges,
  expert-refined boxes (Kabra et al. 2022; LILA "uas-imagery-of-migratory-waterfowl").
  All 12 expert images.
- ``Izembek_brant``: aerial survey frames of Pacific brant and other geese at Izembek
  Lagoon, Alaska, boxes (USGS; LILA "izembek-lagoon-birds").
- ``NOAA_Kotzebue_seals``: RGB frames from the 2019 NOAA Kotzebue Sound ice seal survey,
  boxes (LILA "noaa-kotz"). Only seals found by the survey's thermal-triggered review are
  boxed, so some animals may be unlabelled.
- ``BigBird``: drone images of 102 bird species from many countries, boxes and polygons
  (Wilson et al. 2026, RSEC; LILA "big-bird"). Empty images are skipped, because the shared
  format has one row per object.

Because the shared format cannot represent empty images, this set measures how well models
find animals, not false positives on empty frames.
"""

from __future__ import annotations

import argparse
import json
import random
import shutil
import urllib.request
from pathlib import Path

import pandas as pd

from data_prep.converters.schema import box_wkt, polygon_wkt, record, to_frame, validate

BUCKET = "https://storage.googleapis.com/public-datasets-lila"
LIST_API = "https://storage.googleapis.com/storage/v1/b/public-datasets-lila/o"
SEED = 0


def fetch(url: str, dest: Path) -> Path:
    """Download ``url`` to ``dest`` unless it is already there."""
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    with urllib.request.urlopen(url, timeout=120) as response, open(tmp, "wb") as f:
        shutil.copyfileobj(response, f)
    tmp.rename(dest)
    return dest


def clipped_box(x0, y0, x1, y1) -> str:
    """Box WKT with corners clipped at the image's top-left edge (some sources run past it)."""
    return box_wkt(*(max(0.0, float(v)) for v in (x0, y0, x1, y1)))


def clipped_polygon(points) -> str:
    return polygon_wkt([(max(0.0, float(x)), max(0.0, float(y))) for x, y in points])


def fetch_json(url: str):
    with urllib.request.urlopen(url, timeout=120) as response:
        return json.load(response)


def list_bucket(prefix: str) -> list:
    names, token = [], None
    while True:
        url = f"{LIST_API}?prefix={prefix}&maxResults=5000&fields=items(name),nextPageToken"
        page = fetch_json(url + (f"&pageToken={token}" if token else ""))
        names += [item["name"] for item in page.get("items", [])]
        token = page.get("nextPageToken")
        if not token:
            return names


def kabra_waterfowl(out: Path, cache: Path, n: int | None) -> list:
    source = "Kabra_UAS_waterfowl"
    archive = fetch(
        f"{BUCKET}/uas-imagery-of-migratory-waterfowl/"
        "uas-imagery-of-migratory-waterfowl.20240220.zip", cache / "uas-waterfowl.zip")
    extracted = cache / "uas-waterfowl"
    if not extracted.exists():
        shutil.unpack_archive(archive, extracted)
    root = extracted / "uas-imagery-of-migratory-waterfowl" / "experts"
    coco = json.loads((root / "20230331_dronesforducks_expert_refined.json").read_text())
    # File names in the JSON end in .JPG; the files on disk end in .jpg.
    on_disk = {p.name.lower(): p for p in (root / "images").iterdir()}
    images = {img["id"]: img for img in coco["images"]}
    categories = {c["id"]: c["name"] for c in coco["categories"]}
    chosen = sorted(images)[:n] if n else sorted(images)
    rows = []
    for image_id in chosen:
        src = on_disk[images[image_id]["file_name"].lower()]
        rel = Path("images") / source / src.name
        (out / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(src, out / rel)
        for ann in coco["annotations"]:
            if ann["image_id"] == image_id:
                x, y, w, h = ann["bbox"]
                rows.append(record(clipped_box(x, y, x + w, y + h), rel, source,
                                   original_label=categories[ann["category_id"]]))
    return rows


def izembek(out: Path, cache: Path, n: int) -> list:
    source = "Izembek_brant"
    archive = fetch(f"{BUCKET}/izembek-lagoon-birds/izembek-lagoon-birds-metadata.zip",
                    cache / "izembek-metadata.zip")
    meta = cache / "izembek-lagoon-birds-metadata.json"
    if not meta.exists():
        shutil.unpack_archive(archive, cache)
    coco = json.loads(meta.read_text())
    categories = {c["id"]: c["name"] for c in coco["categories"]}
    anns = pd.DataFrame(coco["annotations"])
    anns = anns[anns["category_id"].map(categories) != "Empty"]
    images = {img["id"]: img for img in coco["images"]}
    chosen = random.Random(SEED).sample(sorted(anns["image_id"].unique()), n)
    rows = []
    for image_id in chosen:
        rel = Path("images") / source / Path(images[image_id]["file_name"]).name
        fetch(f"{BUCKET}/izembek-lagoon-birds/{images[image_id]['file_name']}", out / rel)
        for ann in anns[anns["image_id"] == image_id].itertuples():
            x, y, w, h = ann.bbox
            rows.append(record(clipped_box(x, y, x + w, y + h), rel, source,
                               original_label=categories[ann.category_id]))
    return rows


def kotzebue(out: Path, cache: Path, n: int) -> list:
    source = "NOAA_Kotzebue_seals"
    csv = fetch(f"{BUCKET}/noaa-kotz/Detections/surv_test_kamera_detections_20210212_full_paths.csv",
                cache / "kotz_detections.csv")
    det = pd.read_csv(csv)
    chosen = random.Random(SEED).sample(sorted(det["rgb_image_path"].unique()), n)
    rows = []
    for path in chosen:
        rel = Path("images") / source / Path(path).name
        fetch(f"{BUCKET}/noaa-kotz/{path}", out / rel)
        # rgb_top is the larger y value in this file, so box_wkt sorts the corners.
        for d in det[det["rgb_image_path"] == path].itertuples():
            rows.append(record(clipped_box(d.rgb_left, d.rgb_top, d.rgb_right, d.rgb_bottom), rel,
                               source, original_label=d.detection_type))
    return rows


def big_bird(out: Path, cache: Path, n: int) -> list:
    source = "BigBird"
    jsons = sorted(name for name in list_bucket("big-bird/") if name.endswith(".json"))
    rng = random.Random(SEED)
    rng.shuffle(jsons)
    rows, taken = [], 0
    for name in jsons:
        labelme = fetch_json(f"{BUCKET}/{name}")
        shapes = [s for s in labelme.get("shapes", []) if s["shape_type"] in ("rectangle",
                                                                                "polygon")]
        if not shapes:
            continue
        image_name = Path(name).with_suffix(".jpg").name
        rel = Path("images") / source / image_name
        fetch(f"{BUCKET}/big-bird/{image_name}", out / rel)
        for s in shapes:
            pts = s["points"]
            if s["shape_type"] == "rectangle":
                (x0, y0), (x1, y1) = pts
                geometry = clipped_box(x0, y0, x1, y1)
            elif len(pts) >= 3:
                geometry = clipped_polygon(pts)
            else:
                continue
            rows.append(record(geometry, rel, source, original_label=s["label"]))
        taken += 1
        if taken == n:
            break
    return rows


BUILDERS = {
    "Kabra_UAS_waterfowl": kabra_waterfowl,
    "Izembek_brant": izembek,
    "NOAA_Kotzebue_seals": kotzebue,
    "BigBird": big_bird,
}


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--cache-dir", type=Path, default=None,
                        help="Where archives and metadata are kept (default: <output>/_cache)")
    parser.add_argument("--images-per-source", type=int, default=10)
    parser.add_argument("--sources", nargs="*", default=list(BUILDERS))
    args = parser.parse_args(argv)

    out = args.output_dir.resolve()
    cache = (args.cache_dir or out / "_cache").resolve()
    cache.mkdir(parents=True, exist_ok=True)
    frames = []
    for source in args.sources:
        # Kabra has only 12 expert images, so all of them are used.
        n = None if source == "Kabra_UAS_waterfowl" else args.images_per_source
        rows = BUILDERS[source](out, cache, n)
        df = validate(to_frame(rows))
        print(f"{source}: {df['image_path'].nunique()} images, {len(df)} objects")
        frames.append(df)
    annotations = pd.concat(frames, ignore_index=True)
    missing = [p for p in annotations["image_path"].unique() if not (out / p).is_file()]
    if missing:
        raise FileNotFoundError(f"{len(missing)} images missing, first few: {missing[:5]}")
    annotations.to_csv(out / "annotations.csv", index=False)
    print(f"Wrote {out / 'annotations.csv'}: {len(annotations)} objects")


if __name__ == "__main__":
    main()
