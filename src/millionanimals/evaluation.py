"""Score detector predictions against ground truth in the shared annotation format.

Both files follow the MillionAnimals shared annotation format (``data_prep/converters``):
one row per object with ``geometry`` (WKT in image pixels), ``image_path`` and ``source``.
Predictions add a ``score`` column. Ground truth may be boxes or points, and so may
predictions, so every model is scored on one cross-geometry metric:

- ``AP40px``: average precision where a prediction matches a ground-truth object when their
  centres are within ``radius`` pixels (40 by default), greedy one-to-one in descending score
  order. This is the AP@40px used by OWL (Chacon et al. 2026) and DroneMegaDetector (Elchik et
  al. 2026), and lets point models and box models share one table.
- ``AP_IoU40``: COCO-style average precision at IoU 0.4, the MillionTrees box metric. Only
  defined when both ground truth and predictions are boxes.
- ``best_F1``: the highest F1 over all score thresholds, so models with different score
  calibrations can be compared without picking a threshold for each.
- ``precision``, ``recall`` and ``F1`` at ``score_threshold`` (0.3 by default), with the same
  centre-distance matching as ``AP40px``.
- ``count_MAE`` (mean absolute error of per-image counts above ``score_threshold``) and
  ``count_error`` (relative error of the total count).

Metrics are computed per source and averaged across sources, so a large source does not
dominate the headline number.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, Optional

import numpy as np
import pandas as pd
from shapely import wkt as shapely_wkt

DEFAULT_RADIUS = 40.0
DEFAULT_IOU = 0.4
DEFAULT_SCORE_THRESHOLD = 0.3
SOURCE_METRICS = [
    "AP40px", "AP_IoU40", "best_F1", "precision", "recall", "F1", "count_MAE",
    "count_error"
]


def _parse(df: pd.DataFrame) -> pd.DataFrame:
    """Add centre coordinates, box bounds and a geometry type to a shared-format frame."""
    out = df.copy()
    geoms = out["geometry"].map(shapely_wkt.loads)
    out["cx"] = geoms.map(lambda g: g.centroid.x)
    out["cy"] = geoms.map(lambda g: g.centroid.y)
    bounds = np.array([g.bounds for g in geoms]).reshape(-1, 4)
    out[["xmin", "ymin", "xmax", "ymax"]] = bounds
    is_box = geoms.map(lambda g: g.geom_type == "Polygon" and abs(
        g.area - g.envelope.area) < 1e-6 and g.area > 0)
    out["is_box"] = is_box.values
    return out


def load(path, require_score: bool = False) -> pd.DataFrame:
    """Read a shared-format CSV and check the columns evaluation needs."""
    df = pd.read_csv(path)
    needed = ["geometry", "image_path"] + (["score"] if require_score else [])
    missing = [c for c in needed if c not in df.columns]
    if missing:
        raise ValueError(f"{path} is missing columns {missing}")
    return df


def _iou_matrix(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """IoU between every box in ``a`` (N, 4) and ``b`` (M, 4), as xmin, ymin, xmax, ymax."""
    x0 = np.maximum(a[:, None, 0], b[None, :, 0])
    y0 = np.maximum(a[:, None, 1], b[None, :, 1])
    x1 = np.minimum(a[:, None, 2], b[None, :, 2])
    y1 = np.minimum(a[:, None, 3], b[None, :, 3])
    inter = np.clip(x1 - x0, 0, None) * np.clip(y1 - y0, 0, None)
    area_a = (a[:, 2] - a[:, 0]) * (a[:, 3] - a[:, 1])
    area_b = (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1])
    union = area_a[:, None] + area_b[None, :] - inter
    return np.where(union > 0, inter / np.where(union > 0, union, 1), 0.0)


def greedy_match(similarity: np.ndarray, scores: np.ndarray, threshold: float,
                 higher_is_better: bool) -> np.ndarray:
    """Match predictions to ground truth greedily in descending score order.

    Args:
        similarity: (n_pred, n_gt) array of distances or IoUs.
        scores: (n_pred,) prediction scores.
        threshold: largest distance (``higher_is_better=False``) or smallest IoU that counts
            as a match.
        higher_is_better: True for IoU, False for distance.

    Returns:
        Boolean array (n_pred,) marking true positives. Each ground-truth object is matched
        at most once.
    """
    n_pred, n_gt = similarity.shape
    tp = np.zeros(n_pred, dtype=bool)
    if n_pred == 0 or n_gt == 0:
        return tp
    taken = np.zeros(n_gt, dtype=bool)
    for i in np.argsort(-scores, kind="stable"):
        row = np.where(taken, -np.inf if higher_is_better else np.inf,
                       similarity[i])
        j = int(np.argmax(row) if higher_is_better else np.argmin(row))
        ok = row[j] >= threshold if higher_is_better else row[j] <= threshold
        if ok:
            tp[i] = True
            taken[j] = True
    return tp


def average_precision(tp: np.ndarray, scores: np.ndarray, n_gt: int) -> float:
    """Area under the precision-recall curve with all-point interpolation (VOC 2010+)."""
    if n_gt == 0:
        return float("nan")
    if len(tp) == 0:
        return 0.0
    order = np.argsort(-scores, kind="stable")
    tp = tp[order].astype(float)
    cum_tp = np.cumsum(tp)
    recall = cum_tp / n_gt
    precision = cum_tp / np.arange(1, len(tp) + 1)
    mrec = np.concatenate([[0.0], recall, [recall[-1]]])
    mpre = np.concatenate([[1.0], precision, [0.0]])
    mpre = np.maximum.accumulate(mpre[::-1])[::-1]
    idx = np.where(mrec[1:] != mrec[:-1])[0]
    return float(np.sum((mrec[idx + 1] - mrec[idx]) * mpre[idx + 1]))


def best_f1(tp: np.ndarray, scores: np.ndarray, n_gt: int) -> float:
    """Highest F1 over all score thresholds, from the same ranking as ``AP40px``."""
    if n_gt == 0 or len(tp) == 0:
        return 0.0 if n_gt else float("nan")
    order = np.argsort(-scores, kind="stable")
    cum_tp = np.cumsum(tp[order].astype(float))
    precision = cum_tp / np.arange(1, len(tp) + 1)
    recall = cum_tp / n_gt
    f1 = np.where(
        precision + recall > 0,
        2 * precision * recall / np.maximum(precision + recall, 1e-12), 0)
    return float(f1.max())


def _match_image(gt: pd.DataFrame, pred: pd.DataFrame, radius: float,
                 iou: float, use_boxes: bool):
    scores = pred["score"].to_numpy(float)
    gxy, pxy = gt[["cx", "cy"]].to_numpy(float), pred[["cx",
                                                       "cy"]].to_numpy(float)
    dist = np.sqrt(
        ((pxy[:, None, :] -
          gxy[None, :, :])**2).sum(-1)) if len(pxy) and len(gxy) else np.zeros(
              (len(pxy), len(gxy)))
    tp_dist = greedy_match(dist, scores, radius, higher_is_better=False)
    tp_iou = None
    if use_boxes:
        cols = ["xmin", "ymin", "xmax", "ymax"]
        ious = _iou_matrix(
            pred[cols].to_numpy(float),
            gt[cols].to_numpy(float)) if len(pred) and len(gt) else np.zeros(
                (len(pred), len(gt)))
        tp_iou = greedy_match(ious, scores, iou, higher_is_better=True)
    return tp_dist, tp_iou


def evaluate_source(
        gt: pd.DataFrame,
        pred: pd.DataFrame,
        radius: float = DEFAULT_RADIUS,
        iou: float = DEFAULT_IOU,
        score_threshold: float = DEFAULT_SCORE_THRESHOLD) -> Dict[str, float]:
    """Score one source.

    ``gt`` and ``pred`` must already be parsed with :func:`_parse`.
    """
    use_boxes = bool(len(gt)) and bool(gt["is_box"].all()) and bool(
        len(pred) == 0 or pred["is_box"].all())
    images = gt["image_path"].unique()
    gt_groups = dict(tuple(gt.groupby("image_path")))
    pred_groups = dict(tuple(pred.groupby("image_path")))
    empty = pred.iloc[:0]

    # AP uses every prediction; threshold metrics re-match only predictions above the
    # threshold, so a low-scoring match cannot steal a ground-truth object.
    all_tp, all_tp_iou, all_scores = [], [], []
    n_tp_thr = n_pred_thr = 0
    count_abs = []
    for image in images:
        g = gt_groups[image]
        p = pred_groups.get(image, empty)
        tp_dist, tp_iou = _match_image(g, p, radius, iou, use_boxes)
        all_tp.append(tp_dist)
        all_scores.append(p["score"].to_numpy(float))
        if use_boxes:
            all_tp_iou.append(tp_iou)
        p_thr = p[p["score"] >= score_threshold]
        tp_thr, _ = _match_image(g, p_thr, radius, iou, use_boxes=False)
        n_tp_thr += int(tp_thr.sum())
        n_pred_thr += len(p_thr)
        count_abs.append(abs(len(p_thr) - len(g)))

    n_gt = len(gt)
    tp = np.concatenate(all_tp) if all_tp else np.zeros(0, bool)
    scores = np.concatenate(all_scores) if all_scores else np.zeros(0)
    precision = n_tp_thr / n_pred_thr if n_pred_thr else 0.0
    recall = n_tp_thr / n_gt if n_gt else float("nan")
    f1 = 2 * precision * recall / (precision +
                                   recall) if precision + recall > 0 else 0.0
    return {
        "n_images":
            int(len(images)),
        "n_gt":
            int(n_gt),
        "n_pred":
            int(n_pred_thr),
        "AP40px":
            average_precision(tp, scores, n_gt),
        "best_F1":
            best_f1(tp, scores, n_gt),
        "AP_IoU40":
            average_precision(np.concatenate(all_tp_iou), scores, n_gt)
            if use_boxes else float("nan"),
        "precision":
            float(precision),
        "recall":
            float(recall),
        "F1":
            float(f1),
        "count_MAE":
            float(np.mean(count_abs)),
        "count_error":
            float((n_pred_thr - n_gt) / n_gt) if n_gt else float("nan"),
    }


def evaluate(gt: pd.DataFrame,
             pred: pd.DataFrame,
             radius: float = DEFAULT_RADIUS,
             iou: float = DEFAULT_IOU,
             score_threshold: float = DEFAULT_SCORE_THRESHOLD) -> dict:
    """Score predictions against ground truth, per source and averaged across sources.

    Images in ``gt`` define the evaluation set: predictions on other images are ignored and
    an image with no predictions counts every object as missed. Ground-truth images with no
    objects should not appear in ``gt``, because the shared format has one row per object.

    Returns:
        dict with ``sources`` (per-source metrics), ``average`` (unweighted mean across
        sources) and ``settings``.
    """
    gt = _parse(gt)
    if "source" not in gt.columns:
        gt["source"] = "all"
    pred = pred[pred["image_path"].isin(set(gt["image_path"]))]
    pred = _parse(pred) if len(pred) else pred.assign(
        cx=[], cy=[], xmin=[], ymin=[], xmax=[], ymax=[], is_box=[])
    image_source = gt.drop_duplicates("image_path").set_index(
        "image_path")["source"]
    pred = pred.assign(source=pred["image_path"].map(image_source).values)

    sources = {
        source:
            evaluate_source(g, pred[pred["source"] == source], radius, iou,
                            score_threshold)
        for source, g in gt.groupby("source")
    }
    table = pd.DataFrame(sources).T
    average = {
        m: float(table[m].mean()) for m in SOURCE_METRICS
    }  # mean skips NaN
    average.update(
        {k: int(table[k].sum()) for k in ["n_images", "n_gt", "n_pred"]})
    return {
        "sources": sources,
        "average": average,
        "settings": {
            "radius_px": radius,
            "iou": iou,
            "score_threshold": score_threshold
        },
    }


def format_results(results: dict) -> str:
    """Render evaluation results as text, the format ``scripts/make_benchmark_table.py`` reads."""
    lines = [
        f"Average {m} across source: {results['average'][m]:.3f}"
        for m in SOURCE_METRICS
    ]
    lines.append("")
    for source, metrics in sorted(results["sources"].items()):
        lines.append(
            f"source: {source} (images={metrics['n_images']}, gt={metrics['n_gt']}, "
            f"pred={metrics['n_pred']})")
        lines += [f"  {m}: {metrics[m]:.3f}" for m in SOURCE_METRICS]
    return "\n".join(lines) + "\n"


def write_results(results: dict,
                  output_dir,
                  model: str,
                  split: str,
                  config: Optional[dict] = None) -> Path:
    """Write ``results_<split>.json`` and ``results_<split>.txt`` into ``output_dir``."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "model": model,
        "split": split,
        "config": config or {},
        **results
    }
    json_path = output_dir / f"results_{split}.json"
    json_path.write_text(json.dumps(payload, indent=2, default=float))
    (output_dir / f"results_{split}.txt").write_text(format_results(results))
    return json_path


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--annotations",
                        required=True,
                        help="Ground-truth shared-format CSV")
    parser.add_argument("--predictions",
                        required=True,
                        help="Predicted shared-format CSV with a score column")
    parser.add_argument("--model",
                        required=True,
                        help="Model name recorded in the results")
    parser.add_argument("--split",
                        default="test",
                        help="Name of the evaluation set")
    parser.add_argument("--output-dir",
                        help="Write results_<split>.{json,txt} here")
    parser.add_argument("--radius", type=float, default=DEFAULT_RADIUS)
    parser.add_argument("--iou", type=float, default=DEFAULT_IOU)
    parser.add_argument("--score-threshold",
                        type=float,
                        default=DEFAULT_SCORE_THRESHOLD)
    args = parser.parse_args(argv)

    results = evaluate(load(args.annotations),
                       load(args.predictions, require_score=True), args.radius,
                       args.iou, args.score_threshold)
    print(format_results(results))
    if args.output_dir:
        write_results(results, args.output_dir, args.model, args.split)


if __name__ == "__main__":
    main()
