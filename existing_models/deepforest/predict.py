"""Evaluate released DeepForest detectors (bird, marine biodiversity, livestock) zero-shot.

    python existing_models/deepforest/predict.py --model-name weecology/deepforest-bird \
        --annotations eval/test.csv --split test \
        --output-dir existing_models/deepforest/outputs/bird/test

Images are cut into ``--patch-size`` windows (``predict_tile``), matching how each model is
meant to be run on full survey frames. Detections are kept down to ``--score-threshold`` so
the AP curve is complete; precision, recall and F1 use ``--eval-score-threshold``.
"""

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import add_common_args, box_row, run  # noqa: E402

# Leaderboard names and the patch size each model was trained or documented with.
MODELS = {
    "weecology/deepforest-bird": ("DeepForest-bird", 400),
    "weecology/deepforest-marine-biodiversity": ("DeepForest-marine", 1000),
    "weecology/deepforest-livestock": ("DeepForest-livestock", 400),
    "weecology/deepforest-tree": ("DeepForest-tree", 400),
}


def load_model(model_name: str, revision: str | None, score_threshold: float):
    from deepforest import main as df_main

    model = df_main.deepforest()
    model.load_model(model_name, revision=revision)
    model.config.score_thresh = score_threshold
    model.model.score_thresh = score_threshold
    model.eval()
    return model


def make_predictor(model, patch_size: int, patch_overlap: float):

    def predict(image_path: str):
        image = np.array(Image.open(image_path).convert("RGB")).astype("float32")
        if max(image.shape[:2]) <= patch_size:
            df = model.predict_image(image=image)
        else:
            df = model.predict_tile(image=image, patch_size=patch_size,
                                    patch_overlap=patch_overlap)
        if df is None or len(df) == 0:
            return []
        return [
            box_row(r.xmin, r.ymin, r.xmax, r.ymax, r.score, r.label)
            for r in df.itertuples()
        ]

    return predict


def main():
    parser = add_common_args(argparse.ArgumentParser(description=__doc__.split("\n\n")[0]))
    parser.add_argument("--model-name", default="weecology/deepforest-bird",
                        help="Hugging Face repo id of the DeepForest model")
    parser.add_argument("--revision", default=None, help="Hugging Face revision to pin")
    parser.add_argument("--patch-size", type=int, default=None,
                        help="Window size for predict_tile (default: per-model, see MODELS)")
    parser.add_argument("--patch-overlap", type=float, default=0.1)
    parser.add_argument("--score-threshold", type=float, default=0.05,
                        help="Lowest score kept, so the AP curve is complete")
    args = parser.parse_args()

    label, default_patch = MODELS.get(args.model_name, (args.model_name.split("/")[-1], 400))
    patch_size = args.patch_size or default_patch
    predictor = None
    if not args.reuse_predictions:
        predictor = make_predictor(load_model(args.model_name, args.revision,
                                              args.score_threshold), patch_size,
                                   args.patch_overlap)
    import deepforest
    run(args, label, predictor, {
        "weights": args.model_name,
        "revision": args.revision or "main",
        "patch_size": patch_size,
        "patch_overlap": args.patch_overlap,
        "score_threshold": args.score_threshold,
        "eval_score_threshold": args.eval_score_threshold,
        "deepforest": deepforest.__version__,
    })


if __name__ == "__main__":
    main()
