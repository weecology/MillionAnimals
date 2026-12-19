"""The shared driver behind existing_models/*/predict.py, run with a stand-in model."""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd
import pytest
from shapely import wkt

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "existing_models"))
from common import add_common_args, box_row, run  # noqa: E402


def test_run_writes_predictions_and_results(tmp_path):
    gt = pd.DataFrame({
        "geometry": ["POLYGON ((0 0, 10 0, 10 10, 0 10, 0 0))",
                     "POLYGON ((50 50, 60 50, 60 60, 50 60, 50 50))"],
        "image_path": ["images/a.png", "images/b.png"],
        "label": "Animal",
        "source": ["s1", "s2"],
    })
    gt.to_csv(tmp_path / "annotations.csv", index=False)
    seen = []

    def predictor(path):
        seen.append(path)
        name = Path(path).relative_to(tmp_path).as_posix()
        g = wkt.loads(gt.loc[gt.image_path == name, "geometry"].iloc[0])
        return [box_row(*g.bounds, 0.9)]

    args = add_common_args(argparse.ArgumentParser()).parse_args([
        "--annotations", str(tmp_path / "annotations.csv"), "--split", "t", "--output-dir",
        str(tmp_path / "out")
    ])
    results = run(args, "Oracle", predictor, {"weights": "none"})
    assert seen == [str(tmp_path / "images/a.png"), str(tmp_path / "images/b.png")]
    assert results["average"]["AP40px"] == pytest.approx(1)
    saved = json.loads((tmp_path / "out" / "results_t.json").read_text())
    assert saved["model"] == "Oracle" and saved["config"]["weights"] == "none"
    pred = pd.read_csv(tmp_path / "out" / "predictions_t.csv")
    assert list(pred["image_path"]) == ["images/a.png", "images/b.png"]

    # Rescoring reuses the saved predictions without a model.
    args.reuse_predictions = True
    assert run(args, "Oracle", None, {})["average"]["AP40px"] == pytest.approx(1)
