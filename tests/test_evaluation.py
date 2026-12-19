import math

import numpy as np
import pandas as pd
import pytest
from shapely.geometry import Point, box

from millionanimals.evaluation import average_precision, evaluate, greedy_match


def boxes(rows, source="a", score=None):
    df = pd.DataFrame([{
        "geometry": box(*b).wkt,
        "image_path": img,
        "label": "Animal",
        "source": source
    } for img, b in rows])
    if score is not None:
        df["score"] = score
    return df


def points(rows, score):
    return pd.DataFrame([{
        "geometry": Point(x, y).wkt,
        "image_path": img,
        "label": "Animal"
    } for img, (x, y) in rows]).assign(score=score)


GT = boxes([("i1.png", (0, 0, 10, 10)), ("i1.png", (100, 100, 120, 120)),
            ("i2.png", (50, 50, 70, 70))])


def test_perfect_boxes():
    pred = GT.drop(columns="source").assign(score=0.9)
    avg = evaluate(GT, pred)["average"]
    assert avg["AP40px"] == pytest.approx(1)
    assert avg["AP_IoU40"] == pytest.approx(1)
    assert avg["F1"] == pytest.approx(1)
    assert avg["count_MAE"] == 0


def test_points_scored_against_box_centres():
    pred = points([("i1.png", (5, 5)), ("i1.png", (300, 300)), ("i2.png", (61, 59))],
                  score=[0.9, 0.8, 0.7])
    res = evaluate(GT, pred)["sources"]["a"]
    assert math.isnan(res["AP_IoU40"])  # points have no IoU
    assert res["recall"] == pytest.approx(2 / 3)
    assert res["precision"] == pytest.approx(2 / 3)
    # ranks: tp, fp, tp -> AP = 1/3 * 1 + 1/3 * 2/3
    assert res["AP40px"] == pytest.approx(1 / 3 + 2 / 9)
    assert res["best_F1"] == pytest.approx(2 / 3)


def test_radius_and_threshold():
    pred = points([("i1.png", (5, 50))], score=[0.05])
    res = evaluate(GT, pred, radius=40, score_threshold=0.1)["sources"]["a"]
    assert res["AP40px"] == pytest.approx(0)
    assert res["n_pred"] == 0
    res = evaluate(GT, pred, radius=50, score_threshold=0.01)["sources"]["a"]
    assert res["AP40px"] == pytest.approx(1 / 3)


def test_missing_image_counts_as_missed_and_extra_images_ignored():
    pred = points([("i1.png", (5, 5)), ("i1.png", (110, 110)), ("other.png", (1, 1))],
                  score=0.9)
    res = evaluate(GT, pred)["sources"]["a"]
    assert res["recall"] == pytest.approx(2 / 3)
    assert res["precision"] == pytest.approx(1)


def test_average_is_unweighted_across_sources():
    gt = pd.concat([GT, boxes([("j.png", (0, 0, 10, 10))], source="b")])
    pred = GT.drop(columns="source").assign(score=0.9)  # source b gets nothing
    out = evaluate(gt, pred)
    assert out["sources"]["b"]["AP40px"] == 0
    assert out["average"]["AP40px"] == pytest.approx(0.5)
    assert out["average"]["n_gt"] == 4


def test_greedy_match_one_to_one():
    dist = np.array([[1.0], [2.0]])
    tp = greedy_match(dist, np.array([0.5, 0.9]), 40, higher_is_better=False)
    assert tp.tolist() == [False, True]


def test_average_precision_edge_cases():
    assert average_precision(np.zeros(0, bool), np.zeros(0), 3) == 0
    assert math.isnan(average_precision(np.zeros(0, bool), np.zeros(0), 0))
