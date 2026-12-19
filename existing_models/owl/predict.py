"""Evaluate OWL (Overhead Wildlife Locator, MegaDetector-Overhead; Chacon et al. 2026).

    python existing_models/owl/predict.py --owl-repo /path/to/MegaDetector-Overhead \
        --model owl-c --checkpoint OWL-C.pth \
        --annotations eval/test.csv --split test --output-dir existing_models/owl/outputs/owl-c/test

OWL is a point model: it predicts a FIDT heatmap and reports local maxima as animal
locations, so it is scored on AP40px only. Code: https://github.com/microsoft/MegaDetector-Overhead
(MIT). Weights: Zenodo record 20802844 (CC BY-NC-SA 4.0); the checkpoint's size and SHA-256
are checked against the published values before loading. Tiling follows the paper: 512 px
tiles with 160 px overlap, averaged heatmaps, 3x3 peak finding with an adaptive threshold.
"""

import argparse
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import add_common_args, point_row, run  # noqa: E402

MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


def make_predictor(args):
    sys.path.insert(0, str(Path(args.owl_repo).resolve()))
    import torch
    from animaloc.eval.stitchers import HerdNet_Detection_Branch_Stitcher
    from animaloc.utils.owl_demo import heatmap_detections, load_demo_model

    torch.set_num_threads(args.cpu_threads)
    device = args.device or ("cuda" if torch.cuda.is_available() else "cpu")
    model, _ = load_demo_model(args.model, device, Path(args.checkpoint))
    stitcher = HerdNet_Detection_Branch_Stitcher(model, size=(args.tile_size, args.tile_size),
                                                 overlap=args.overlap, batch_size=1,
                                                 down_ratio=2, up=False, reduction="mean",
                                                 device_name=device)

    def predict(image_path: str):
        image = Image.open(image_path).convert("RGB")
        # The stitcher's heatmap is half resolution; pad to even sides so it lines up.
        width, height = image.size
        padded = Image.new("RGB", (2 * math.ceil(width / 2), 2 * math.ceil(height / 2)))
        padded.paste(image)
        array = (np.asarray(padded, dtype=np.float32) / 255.0 - MEAN) / STD
        tensor = torch.from_numpy(array).permute(2, 0, 1).contiguous()
        with torch.inference_mode():
            heatmap = stitcher(tensor).cpu()
        rows = heatmap_detections(heatmap, Path(image_path).name, padded.width, padded.height,
                                  args.score_threshold, args.adapt_threshold,
                                  args.negative_threshold)
        return [
            point_row(r["x"], r["y"], r["dscores"])
            for r in rows
            if r["x"] < width and r["y"] < height
        ]

    return predict


def main():
    parser = add_common_args(argparse.ArgumentParser(description=__doc__.split("\n\n")[0]))
    parser.add_argument("--owl-repo", help="Checkout of microsoft/MegaDetector-Overhead")
    parser.add_argument("--model", choices=["owl-c", "owl-d"], default="owl-c")
    parser.add_argument("--checkpoint", help="OWL-C.pth or OWL-D.pth from Zenodo 20802844")
    parser.add_argument("--device", default=None)
    parser.add_argument("--cpu-threads", type=int, default=4)
    parser.add_argument("--tile-size", type=int, default=512)
    parser.add_argument("--overlap", type=int, default=160)
    parser.add_argument("--score-threshold", type=float, default=0.0,
                        help="Lowest peak score kept, so the AP curve is complete")
    parser.add_argument("--adapt-threshold", type=float, default=0.2,
                        help="Peaks below this fraction of the image maximum are dropped")
    parser.add_argument("--negative-threshold", type=float, default=0.1)
    args = parser.parse_args()
    if not args.reuse_predictions and not (args.owl_repo and args.checkpoint):
        parser.error("--owl-repo and --checkpoint are required unless --reuse-predictions")

    predictor = None if args.reuse_predictions else make_predictor(args)
    run(args, {"owl-c": "OWL-C", "owl-d": "OWL-D"}[args.model], predictor, {
        "weights": Path(args.checkpoint).name if args.checkpoint else None,
        "tile_size": args.tile_size,
        "overlap": args.overlap,
        "adapt_threshold": args.adapt_threshold,
        "negative_threshold": args.negative_threshold,
        "score_threshold": args.score_threshold,
        "eval_score_threshold": args.eval_score_threshold,
    })


if __name__ == "__main__":
    main()
