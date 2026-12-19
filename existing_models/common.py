"""Shared driver for evaluating released (not fine-tuned) detectors on MillionAnimals.

Each model folder has a ``predict.py`` that only knows how to turn one image into
detections. This module does the rest, the same way for every model:

1. read the ground-truth CSV (shared annotation format, ``data_prep/converters``),
2. run the model once per unique ``image_path``,
3. write ``predictions_<split>.csv`` in the shared format plus a ``score`` column,
4. score it with :mod:`millionanimals.evaluation` and write ``results_<split>.{json,txt}``.

``scripts/make_benchmark_table.py`` turns the result files into the leaderboard.
"""

from __future__ import annotations

import argparse
import platform
import time
from pathlib import Path
from typing import Callable, Iterable

import pandas as pd
from shapely.geometry import Point, box

from millionanimals.evaluation import (DEFAULT_IOU, DEFAULT_RADIUS, DEFAULT_SCORE_THRESHOLD,
                                       evaluate, format_results, load, write_results)

# A predictor maps an image path to rows of (geometry WKT, score, original label).
Predictor = Callable[[str], Iterable[dict]]


def box_row(xmin, ymin, xmax, ymax, score, label="Animal") -> dict:
    return {"geometry": box(xmin, ymin, xmax, ymax).wkt, "score": float(score),
            "original_label": str(label)}


def point_row(x, y, score, label="Animal") -> dict:
    return {"geometry": Point(x, y).wkt, "score": float(score), "original_label": str(label)}


def add_common_args(parser: argparse.ArgumentParser) -> argparse.ArgumentParser:
    parser.add_argument("--annotations", required=True,
                        help="Ground-truth CSV in the shared annotation format")
    parser.add_argument("--split", default="test",
                        help="Name of the evaluation set, used in output file names")
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--max-images", type=int, default=None,
                        help="Only predict the first N images (smoke tests)")
    parser.add_argument("--sources", nargs="*", default=None,
                        help="Only evaluate these sources")
    parser.add_argument("--reuse-predictions", action="store_true",
                        help="Skip inference and rescore an existing predictions CSV")
    parser.add_argument("--radius", type=float, default=DEFAULT_RADIUS,
                        help="Centre-distance match radius in pixels")
    parser.add_argument("--iou", type=float, default=DEFAULT_IOU)
    parser.add_argument("--eval-score-threshold", type=float, default=DEFAULT_SCORE_THRESHOLD,
                        help="Operating point for precision, recall, F1 and counts")
    return parser


def select_ground_truth(args) -> pd.DataFrame:
    gt = load(args.annotations)
    if args.sources:
        gt = gt[gt["source"].isin(args.sources)]
    if args.max_images:
        keep = gt["image_path"].drop_duplicates().iloc[:args.max_images]
        gt = gt[gt["image_path"].isin(keep)]
    if gt.empty:
        raise ValueError("No ground truth left to evaluate")
    return gt


def run(args, model: str, predictor: Predictor | None, config: dict) -> dict:
    """Predict every ground-truth image, write predictions, score them and write results.

    Args:
        args: parsed arguments from :func:`add_common_args` (plus model-specific ones).
        model: leaderboard name of the model, e.g. ``"DeepForest-bird"``.
        predictor: function from image path to detection rows; may be None with
            ``--reuse-predictions``.
        config: settings that produced the numbers (weights, tile size, thresholds), stored
            in the results JSON and published in the leaderboard's configuration table.
    """
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    gt = select_ground_truth(args)
    pred_csv = out / f"predictions_{args.split}.csv"

    if args.reuse_predictions:
        pred = load(pred_csv, require_score=True)
    else:
        rows = []
        images = gt["image_path"].drop_duplicates().tolist()
        start = time.time()
        root = Path(args.annotations).resolve().parent
        for i, image in enumerate(images, 1):
            # Relative image paths are relative to the annotations CSV.
            for row in predictor(str(root / image)):
                rows.append({**row, "image_path": image, "label": "Animal"})
            if i % 25 == 0 or i == len(images):
                rate = (time.time() - start) / i
                print(f"[{model}] {i}/{len(images)} images, {rate:.2f} s/image", flush=True)
        pred = pd.DataFrame(rows, columns=["geometry", "image_path", "label", "score",
                                           "original_label"])
        pred.to_csv(pred_csv, index=False)
        config = {**config, "seconds_per_image": round((time.time() - start) / len(images), 3)}

    results = evaluate(gt, pred, args.radius, args.iou, args.eval_score_threshold)
    config = {**config, "annotations": str(args.annotations), "python": platform.python_version()}
    write_results(results, out, model, args.split, config)
    print(format_results(results))
    print(f"Wrote {out / f'results_{args.split}.json'}")
    return results

