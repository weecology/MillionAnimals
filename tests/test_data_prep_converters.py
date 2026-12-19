"""Tests for data_prep.converters on small hand-written fixtures."""

import json
import os
import sys

import pandas as pd
import pytest
from PIL import Image
from shapely import wkt

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from data_prep.converters import formats, schema  # noqa: E402
from data_prep.converters.__main__ import main as cli_main  # noqa: E402
from data_prep.converters.sources import iguanas_from_above, wildlifemapper  # noqa: E402


def bounds(df, i=0):
    return tuple(round(v, 3) for v in wkt.loads(df.geometry.iloc[i]).bounds)


@pytest.fixture
def images(tmp_path):
    d = tmp_path / "images"
    d.mkdir()
    for name in ("a.jpg", "b.png"):
        Image.new("RGB", (200, 100)).save(d / name)
    return d


# ---- schema ---------------------------------------------------------------------------


def test_box_wkt_normalizes_swapped_corners():
    assert wkt.loads(schema.box_wkt(10, 20, 5, 2)).bounds == (5, 2, 10, 20)


def test_validate_rejects_missing_columns():
    with pytest.raises(ValueError, match="Missing required columns"):
        schema.validate(pd.DataFrame({"geometry": ["POINT (1 1)"]}))


def test_validate_rejects_mixed_geometry():
    df = pd.DataFrame({
        "geometry": ["POINT (1 1)", schema.box_wkt(0, 0, 1, 1)],
        "image_path": ["a", "a"],
        "label": "Animal",
        "source": "s",
    })
    with pytest.raises(ValueError, match="only Points or only Polygons"):
        schema.validate(df)


def test_validate_rejects_bad_geometry():
    df = pd.DataFrame({
        "geometry": ["not wkt", "POINT (-1 3)"],
        "image_path": "a",
        "label": "Animal",
        "source": "s"
    })
    with pytest.raises(ValueError, match="2 invalid geometries"):
        schema.validate(df)


def test_validate_check_files(tmp_path):
    df = pd.DataFrame({
        "geometry": ["POINT (1 1)"],
        "image_path": [str(tmp_path / "missing.jpg")],
        "label": "Animal",
        "source": "s"
    })
    schema.validate(df)
    with pytest.raises(FileNotFoundError):
        schema.validate(df, check_files=True)


def test_geometry_kind_and_to_deepforest():
    boxes = pd.DataFrame({
        "geometry": [schema.box_wkt(1, 2, 3, 4)],
        "image_path": "a",
        "label": "Animal",
        "source": "s"
    })
    assert schema.geometry_kind(boxes) == "box"
    df = schema.to_deepforest(boxes)
    assert df.loc[0, ["xmin", "ymin", "xmax", "ymax"]].tolist() == [1, 2, 3, 4]

    points = boxes.assign(geometry=[schema.point_wkt(5, 6)])
    assert schema.geometry_kind(points) == "point"
    assert schema.to_deepforest(points).loc[0, ["x", "y"]].tolist() == [5, 6]

    poly = boxes.assign(geometry=[schema.polygon_wkt([(0, 0), (4, 0), (2, 3)])])
    assert schema.geometry_kind(poly) == "polygon"


# ---- COCO ------------------------------------------------------------------------------


@pytest.fixture
def coco_json(tmp_path):
    coco = {
        "images": [{"id": 1, "file_name": "a.jpg", "width": 200, "height": 100}],
        "categories": [{"id": 1, "name": "zebra"}, {"id": 2, "name": "car"}],
        "annotations": [
            {"id": 1, "image_id": 1, "category_id": 1, "bbox": [10, 20, 30, 40],
             "segmentation": [[10, 20, 40, 20, 40, 60], [0, 0, 1, 0, 1, 1]]},
            {"id": 2, "image_id": 1, "category_id": 2, "bbox": [50, 50, 10, 10],
             "keypoints": [0, 0, 0, 55, 56, 2]},
            {"id": 3, "image_id": 99, "category_id": 1, "bbox": [0, 0, 1, 1]},
        ],
    }
    path = tmp_path / "coco.json"
    path.write_text(json.dumps(coco))
    return path


def test_coco_boxes(coco_json, images):
    df = formats.from_coco(coco_json, "test", images_dir=images)
    schema.validate(df, check_files=True)
    assert len(df) == 2
    assert bounds(df) == (10, 20, 40, 60)
    assert set(df.label) == {"Animal"}
    assert df.original_label.tolist() == ["zebra", "car"]


def test_coco_label_map_drops_unmapped(coco_json):
    df = formats.from_coco(coco_json, "test", label_map={"zebra": "Animal"})
    assert df.original_label.tolist() == ["zebra"]
    assert df.image_path.tolist() == ["a.jpg"]


def test_coco_keep_class_labels(coco_json):
    df = formats.from_coco(coco_json, "test", label=None)
    assert df.label.tolist() == ["zebra", "car"]


def test_coco_polygon_keeps_largest_part(coco_json):
    df = formats.from_coco(coco_json, "test", geometry="polygon")
    assert len(df) == 1
    assert bounds(df) == (10, 20, 40, 60)
    assert schema.geometry_kind(df) == "polygon"


def test_coco_points_use_keypoints_then_bbox_centre(coco_json):
    df = formats.from_coco(coco_json, "test", geometry="point")
    assert df.geometry.tolist() == ["POINT (25 40)", "POINT (55 56)"]


# ---- YOLO ------------------------------------------------------------------------------


def test_yolo_boxes_and_polygons(tmp_path, images):
    labels = tmp_path / "labels"
    labels.mkdir()
    (labels / "a.txt").write_text("0 0.5 0.5 0.1 0.2\n")
    (labels / "b.txt").write_text("1 0.5 0.5 0.1 0.2\n\n")
    df = formats.from_yolo(labels, images, "test", class_names=["zebra", "gnu"])
    schema.validate(df, check_files=True)
    assert bounds(df) == (90, 40, 110, 60)
    assert df.original_label.tolist() == ["zebra", "gnu"]

    (labels / "b.txt").write_text("0 0.1 0.1 0.5 0.1 0.3 0.9\n")
    (labels / "a.txt").unlink()
    df = formats.from_yolo(labels, images, "test")
    assert bounds(df) == (20, 10, 100, 90)
    assert df.original_label.tolist() == ["0"]


def test_yolo_missing_image(tmp_path, images):
    labels = tmp_path / "labels"
    labels.mkdir()
    (labels / "nope.txt").write_text("0 0.5 0.5 0.1 0.1\n")
    with pytest.raises(FileNotFoundError):
        formats.from_yolo(labels, images, "test")


# ---- Pascal VOC ------------------------------------------------------------------------


def test_pascal_voc(tmp_path, images):
    xml_dir = tmp_path / "xml"
    xml_dir.mkdir()
    (xml_dir / "a.xml").write_text("""<annotation><filename>a.jpg</filename>
      <object><name>elephant</name><bndbox><xmin>1</xmin><ymin>2</ymin><xmax>30</xmax>
      <ymax>40</ymax></bndbox></object>
      <object><name>giraffe</name><bndbox><xmin>5</xmin><ymin>5</ymin><xmax>9</xmax>
      <ymax>9</ymax></bndbox></object></annotation>""")
    df = formats.from_pascal_voc(xml_dir, "test", images_dir=images)
    schema.validate(df, check_files=True)
    assert len(df) == 2
    assert bounds(df) == (1, 2, 30, 40)
    assert df.original_label.tolist() == ["elephant", "giraffe"]


# ---- Label Studio ----------------------------------------------------------------------


def _ls_result(kind, value):
    return {"type": kind, "value": value, "original_width": 200, "original_height": 100}


def test_label_studio(tmp_path):
    tasks = [
        {"data": {"image": "/data/upload/3/1a2b3c-a.jpg"},
         "annotations": [{"was_cancelled": False, "result": [
             _ls_result("rectanglelabels",
                        {"x": 10, "y": 20, "width": 5, "height": 10,
                         "rectanglelabels": ["Bird"]}),
         ]}]},
        {"data": {"image": "b.png"},
         "annotations": [{"was_cancelled": True, "result": [
             _ls_result("keypointlabels", {"x": 1, "y": 1, "keypointlabels": ["Bird"]})]}]},
    ]
    path = tmp_path / "export.json"
    path.write_text(json.dumps(tasks))
    df = formats.from_label_studio(path, "test", strip_upload_prefix=True)
    assert len(df) == 1
    assert df.image_path.tolist() == ["a.jpg"]
    assert bounds(df) == (20, 20, 30, 30)

    tasks[0]["annotations"][0]["result"] = [
        _ls_result("keypointlabels", {"x": 50, "y": 50, "keypointlabels": ["Bird"]}),
        _ls_result("keypointlabels", {"x": 25, "y": 10, "keypointlabels": ["Bird"]}),
    ]
    path.write_text(json.dumps(tasks))
    df = formats.from_label_studio(path, "test")
    assert df.geometry.tolist() == ["POINT (100 50)", "POINT (50 10)"]
    assert df.image_path.tolist() == ["1a2b3c-a.jpg"] * 2

    tasks[0]["annotations"][0]["result"] = [
        _ls_result("polygonlabels", {"points": [[0, 0], [50, 0], [50, 50]],
                                     "polygonlabels": ["Seal"]})]
    path.write_text(json.dumps(tasks))
    df = formats.from_label_studio(path, "test")
    assert bounds(df) == (0, 0, 100, 50)


# ---- tables ----------------------------------------------------------------------------


def test_deepforest_csv_boxes_and_points(tmp_path):
    boxes = tmp_path / "boxes.csv"
    pd.DataFrame({"image_path": ["a.jpg", "a.jpg", "b.png"], "xmin": [1, 5, None],
                  "ymin": [1, 5, None], "xmax": [4, 9, None], "ymax": [4, 9, None],
                  "label": ["Tree", "Bird", None]}).to_csv(boxes, index=False)
    df = formats.from_deepforest_csv(boxes, "test", label_map={"Bird": "Animal"})
    assert len(df) == 1
    assert bounds(df) == (5, 5, 9, 9)

    points = tmp_path / "points.csv"
    pd.DataFrame({"image_path": ["a.jpg"], "x": [3], "y": [4]}).to_csv(points, index=False)
    df = formats.from_deepforest_csv(points, "test")
    assert df.geometry.tolist() == ["POINT (3 4)"]
    assert "original_label" not in df.columns


def test_table_xywh_and_errors():
    table = pd.DataFrame({"img": ["a.jpg"], "x": [1], "y": [2], "w": [3], "h": [4]})
    df = formats.from_table(table, "test", image_col="img", xywh_cols=("x", "y", "w", "h"))
    assert bounds(df) == (1, 2, 4, 6)
    with pytest.raises(ValueError, match="exactly one"):
        formats.from_table(table, "test", image_col="img")
    with pytest.raises(ValueError, match="Columns not found"):
        formats.from_table(table, "test", point_cols=("x", "y"))


# ---- sources ---------------------------------------------------------------------------


def test_wildlifemapper(tmp_path, images):
    json_dir = tmp_path / "json"
    json_dir.mkdir()
    (json_dir / "a.json").write_text(json.dumps({
        "image": {"image_id": 1, "width": 200, "height": 100, "file_name": "a.jpg"},
        "annotations": [
            {"id": 1, "bbox": [10, 10, 20, 5], "predicted_iou": 0.9, "stability_score": 0.9},
            {"id": 2, "bbox": [0, 0, 0, 5]},
        ],
    }))
    df = wildlifemapper.convert(json_dir, images)
    schema.validate(df, check_files=True)
    assert len(df) == 1
    assert bounds(df) == (10, 10, 30, 15)
    assert df.source.iloc[0] == wildlifemapper.SOURCE


# ---- CLI -------------------------------------------------------------------------------


def test_cli_writes_validated_csv(coco_json, images, tmp_path):
    out = tmp_path / "out" / "annotations.csv"
    cli_main(["coco", "--input", str(coco_json), "--images-dir", str(images), "--source",
              "test", "--output", str(out), "--check-files"])
    df = pd.read_csv(out)
    assert list(df.columns[:4]) == schema.REQUIRED_COLUMNS
    assert len(df) == 2


def _zooniverse_row(cid, subject, created, expert, image_key, image, marks):
    annotations = [{"task": "T0", "value": "Yes" if marks else "No"},
                   {"task": "T2", "value": marks},
                   {"task": "T4", "value": [{"x": 1, "y": 1, "tool_label": "Crabs"}]}]
    return {
        "classification_id": cid,
        "expert": expert,
        "created_at": created,
        "annotations": json.dumps(annotations),
        "subject_data": json.dumps({str(subject): {"retired": None, image_key: image}}),
        "subject_ids": subject,
    }


def test_iguanas_from_above(tmp_path):
    iguana = {"x": 10.5, "y": 20.0, "tool": 2, "tool_label": "Partial iguana"}
    male = {"x": 3, "y": 4, "tool": 0, "tool_label": "Adult Male alone"}
    rows = [
        # Non-expert marks are ignored.
        _zooniverse_row(1, 100, "2020-07-20 10:00:00 UTC", None, "image_name", "A.jpg",
                        [male, male]),
        # Two expert passes on one subject: the later one wins.
        _zooniverse_row(2, 100, "2020-07-20 11:00:00 UTC", "expert", "image_name", "A.jpg",
                        [male]),
        _zooniverse_row(3, 100, "2020-07-21 11:00:00 UTC", "expert", "image_name", "A.jpg",
                        [iguana, male]),
        # Later launches spell the key "Image_name".
        _zooniverse_row(4, 200, "2022-01-01 11:00:00 UTC", "expert", "Image_name", "B.jpg",
                        [iguana]),
        # Expert saw no iguanas.
        _zooniverse_row(5, 300, "2022-01-01 11:00:00 UTC", "expert", "Image_name", "C.jpg", []),
    ]
    csv = tmp_path / "classifications.csv"
    pd.DataFrame(rows).to_csv(csv, index=False)

    df = iguanas_from_above.convert(csv)
    schema.validate(df)
    assert df.image_path.tolist() == ["A.jpg", "A.jpg", "B.jpg"]
    assert df.geometry.tolist() == ["POINT (10.5 20)", "POINT (3 4)", "POINT (10.5 20)"]
    assert df.original_label.tolist() == ["Partial iguana", "Adult Male alone", "Partial iguana"]
    assert set(df.label) == {"Animal"}


# --- Bird detector (deepforest-models) ---------------------------------------------------

from data_prep.converters.sources import bird_detector  # noqa: E402

_BIRD_COLS = "image_path,xmin,ymin,xmax,ymax,label,source,domain,parent\n"


@pytest.fixture
def bird_splits(tmp_path):
    d = tmp_path / "in_domain"
    d.mkdir()
    (d / "train.csv").write_text(
        _BIRD_COLS +
        "a.png,10,20,30,40,Bird,everglades,everglades,frameA\n"
        "a.png,1,2,3,4,Bird,everglades,everglades,frameA\n"
        "b.png,0,0,0,0,Bird,izembek,izembek,frameB\n"  # empty image
        "w.png,0,0,0,0,Bird,blank,blank,w\n"
        "c.png,5,5,15,25,Bird,boem_2016_2020,boem,frameC\n")
    (d / "val.csv").write_text(_BIRD_COLS + "d.png,0.5,1.5,9.5,8.5,Bird,neill,neill,frameD\n")
    (d / "test.csv").write_text(_BIRD_COLS + "e.png,2,2,6,6,Bird,kgi,kgi,frameE\n")
    return d


def test_bird_detector_default_skips_restricted_and_empty(bird_splits, tmp_path):
    df = bird_detector.convert(bird_splits, images_dir=tmp_path / "data")
    schema.validate(df)
    assert schema.geometry_kind(df) == "box"
    assert sorted(df["source"].unique()) == [
        "King George Island Penguin Nests", "Weinstein et al. 2022 Everglades",
        "Weinstein et al. 2022 Neill"
    ]
    assert len(df) == 4
    assert (df["label"] == "Animal").all() and (df["original_label"] == "Bird").all()
    first = df.iloc[0]
    assert wkt.loads(first["geometry"]).bounds == (10, 20, 30, 40)
    assert first["image_path"] == os.path.join(str(tmp_path / "data"), "a.png")
    assert first["parent"] == "frameA"


def test_bird_detector_access_and_sources(bird_splits):
    df = bird_detector.convert(bird_splits, access=["restricted"])
    assert df["source"].unique().tolist() == ["BOEM Offshore Birds 2016-2020"]
    df = bird_detector.convert(bird_splits, sources=["kgi"])
    assert df["source"].unique().tolist() == ["King George Island Penguin Nests"]


def test_bird_detector_unknown_source_raises(bird_splits):
    with open(bird_splits / "test.csv", "a") as f:
        f.write("z.png,1,1,2,2,Bird,mystery,mystery,z\n")
    with pytest.raises(ValueError, match="mystery"):
        bird_detector.convert(bird_splits)


def test_bird_detector_cli_writes_one_csv_per_source(bird_splits, tmp_path):
    out = tmp_path / "birds"
    bird_detector.main(["splits", "--splits-dir", str(bird_splits), "--output-dir", str(out)])
    names = sorted(p.name for p in out.glob("*.csv"))
    assert names == ["king_george_island_penguin_nests.csv",
                     "weinstein_et_al_2022_everglades.csv", "weinstein_et_al_2022_neill.csv"]
    schema.validate(pd.read_csv(out / "weinstein_et_al_2022_everglades.csv"))


def test_bird_detector_everglades2026(tmp_path):
    csv = tmp_path / "gt_all.csv"
    csv.write_text("image_path,xmin,ymin,xmax,ymax,label,species,site,flight,export\n"
                   "DSC1.JPG,1,2,11,12,Bird,Great Egret,Jetport,f1,e1\n"
                   "DSC2.JPG,0,0,0,0,Bird,,Jetport,f1,e1\n")
    df = bird_detector.convert_everglades2026(csv)
    schema.validate(df)
    assert len(df) == 1 and df.loc[0, "original_label"] == "Great Egret"
