"""Draw one sample image per source, with its annotations, for the Datasets page.

For each source in ``data_prep/source_registry/source_stats.csv`` that has converted
annotations, pick an image at random (fixed seed) among the images with at least the
median number of annotations, draw its boxes, polygons or points, and save
``docs/public/datasets/<slug>.jpg``. Large images are cropped to the densest
``--crop``-pixel window so individual animals are visible.

Run on HiPerGator after converting a source, then commit the new JPEGs:

    python docs/scripts/make_dataset_previews.py              # only sources with no preview
    python docs/scripts/make_dataset_previews.py --overwrite  # redraw all
    python docs/scripts/make_dataset_previews.py --slug icaerus_goats
"""

from __future__ import annotations

import argparse
import csv
import random
import statistics
from collections import defaultdict
from pathlib import Path

from PIL import Image, ImageDraw
from shapely import wkt

Image.MAX_IMAGE_PIXELS = None
ROOT = Path(__file__).resolve().parents[2]
STATS = ROOT / "data_prep" / "source_registry" / "source_stats.csv"
OUT = ROOT / "docs" / "public" / "datasets"
COLOR = (255, 214, 0)  # yellow reads on vegetation, water, ice and sand


def read_annotations(path: Path) -> dict:
    by_image = defaultdict(list)
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            image = Path(row["image_path"])
            if not image.is_absolute():
                image = path.parent / image
            by_image[image].append(wkt.loads(row["geometry"]))
    return by_image


def pick_image(by_image: dict, seed: int):
    counts = {k: len(v) for k, v in by_image.items() if k.exists()}
    if not counts:
        return None
    floor = statistics.median(counts.values())
    pool = sorted(k for k, n in counts.items() if n >= floor)
    return random.Random(seed).choice(pool)


def densest_window(geoms, width, height, size):
    """Top-left corner of the size x size window holding the most annotation centres."""
    if width <= size and height <= size:
        return 0, 0
    centres = [(g.centroid.x, g.centroid.y) for g in geoms]
    step = max(size // 4, 1)
    best, best_xy = -1, (0, 0)
    for x0 in range(0, max(width - size, 0) + 1, step):
        for y0 in range(0, max(height - size, 0) + 1, step):
            n = sum(x0 <= x < x0 + size and y0 <= y < y0 + size for x, y in centres)
            if n > best:
                best, best_xy = n, (x0, y0)
    return best_xy


def draw(image_path: Path, geoms, crop: int, max_side: int) -> Image.Image:
    img = Image.open(image_path).convert("RGB")
    x0, y0 = densest_window(geoms, img.width, img.height, crop)
    img = img.crop((x0, y0, min(x0 + crop, img.width), min(y0 + crop, img.height)))
    line = max(2, round(max(img.size) / 400))
    d = ImageDraw.Draw(img)
    for g in geoms:
        if g.geom_type == "Point":
            r = line * 3
            x, y = g.x - x0, g.y - y0
            d.ellipse((x - r, y - r, x + r, y + r), outline=COLOR, width=line)
        else:
            for poly in getattr(g, "geoms", [g]):
                pts = [(x - x0, y - y0) for x, y in poly.exterior.coords]
                d.line(pts, fill=COLOR, width=line, joint="curve")
    img.thumbnail((max_side, max_side))
    return img


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--slug", action="append", help="Only these sources (repeatable)")
    p.add_argument("--overwrite", action="store_true")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--crop", type=int, default=1200, help="Crop window in pixels")
    p.add_argument("--max-side", type=int, default=1000, help="Longest side of the JPEG")
    args = p.parse_args(argv)

    OUT.mkdir(parents=True, exist_ok=True)
    with open(STATS, newline="") as f:
        stats = [r for r in csv.DictReader(f) if r["annotations_path"]]
    for row in stats:
        slug, out = row["slug"], OUT / f"{row['slug']}.jpg"
        if (args.slug and slug not in args.slug) or (out.exists() and not args.overwrite):
            continue
        by_image = read_annotations(Path(row["annotations_path"]))
        image = pick_image(by_image, args.seed)
        if image is None:
            print(f"{slug}: no image files found, skipped")
            continue
        draw(image, by_image[image], args.crop, args.max_side).save(out, quality=85)
        print(f"{slug}: {image.name} ({len(by_image[image])} annotations) -> {out}")


if __name__ == "__main__":
    main()
