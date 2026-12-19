"""Evaluate DroneMegaDetector (RF-DETR Medium, Elchik et al. 2026) zero-shot.

    python existing_models/dronemegadetector/predict.py \
        --weights DroneMegaDetector_RFDETRMedium_2026.10.04.pth \
        --annotations eval/test.csv --split test \
        --output-dir existing_models/dronemegadetector/outputs/test

Weights: https://github.com/ConservationDronesAI/DroneMegaDetector/releases (MIT). The model
predicts person, animal and vehicle; only ``--classes`` (default ``animal``) are scored.
Images larger than the 1280 px training resolution are tiled with 100 px overlap and merged
with NMS, as in the authors' ``inference-batch.py --tiled``.
"""

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import add_common_args, box_row, run  # noqa: E402

WEIGHTS_URL = ("https://github.com/ConservationDronesAI/DroneMegaDetector/releases/download/"
               "v1.1/DroneMegaDetector_RFDETRMedium_2026.10.04.pth")


def make_predictor(weights: str, classes: list, score_threshold: float, tile_size: int | None,
                   tile_overlap: int):
    import rfdetr
    import supervision as sv

    model = rfdetr.from_checkpoint(weights)
    names = list(model.class_names)
    keep = {names.index(c) for c in classes}
    size = tile_size or model.model_config.resolution

    def detect(image):
        # supervision >= 0.37 hands the slicer callback NumPy BGR tiles instead of PIL images.
        if isinstance(image, np.ndarray):
            image = Image.fromarray(image[..., ::-1])
        d = model.predict(image, threshold=score_threshold, include_source_image=False)
        return sv.Detections(xyxy=d.xyxy, confidence=d.confidence, class_id=d.class_id)

    slicer = sv.InferenceSlicer(callback=detect, slice_wh=size, overlap_wh=tile_overlap,
                                iou_threshold=0.5)

    def predict(image_path: str):
        image = Image.open(image_path).convert("RGB")
        d = detect(image) if max(image.size) <= size else slicer(image)
        return [
            box_row(*xyxy, score, names[c])
            for xyxy, score, c in zip(d.xyxy, d.confidence, d.class_id)
            if c in keep
        ]

    return predict, model.model_config.resolution, size


def main():
    parser = add_common_args(argparse.ArgumentParser(description=__doc__.split("\n\n")[0]))
    parser.add_argument("--weights", required=True, help=f"RF-DETR .pth file ({WEIGHTS_URL})")
    parser.add_argument("--classes", nargs="+", default=["animal"])
    parser.add_argument("--score-threshold", type=float, default=0.05)
    parser.add_argument("--tile-size", type=int, default=None,
                        help="Tile size (default: the model's training resolution)")
    parser.add_argument("--tile-overlap", type=int, default=100)
    args = parser.parse_args()

    predictor, resolution, size = None, None, args.tile_size
    if not args.reuse_predictions:
        predictor, resolution, size = make_predictor(args.weights, args.classes,
                                                     args.score_threshold, args.tile_size,
                                                     args.tile_overlap)
    import rfdetr
    run(args, "DroneMegaDetector", predictor, {
        "weights": Path(args.weights).name,
        "classes": args.classes,
        "resolution": resolution,
        "tile_size": size,
        "tile_overlap": args.tile_overlap,
        "score_threshold": args.score_threshold,
        "eval_score_threshold": args.eval_score_threshold,
        "rfdetr": getattr(rfdetr, "__version__", "unknown"),
    })


if __name__ == "__main__":
    main()
