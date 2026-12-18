"""Tests for data_prep/download_sources.py using local file:// URLs (no network)."""

import csv
import json
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "data_prep"))
import download_sources as ds  # noqa: E402

pytestmark = pytest.mark.skipif(shutil.which("curl") is None, reason="curl not installed")


def make_source(src_dir: Path) -> ds.Source:
    src_dir.mkdir()
    for i in range(3):
        (src_dir / f"img{i}.jpg").write_bytes(b"jpg" * (i + 1))
    with open(src_dir / "subjects.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["subject_id", "metadata", "locations"])
        for i in range(3):
            w.writerow([100 + i, "{}", json.dumps({"0": (src_dir / f"img{i}.jpg").as_uri()})])
    return ds.Source(
        "fake", "Fake", "open", "points",
        [ds.Asset("annotations", "subjects.csv", (src_dir / "subjects.csv").as_uri()),
         ds.Asset("images", "zooniverse_subjects", method="zooniverse_subjects",
                  from_csv="subjects.csv", expected_count=3)])


def test_open_sources_have_images_and_annotations():
    for s in ds.SOURCES:
        if s.status == "open":
            assert {a.kind for a in s.assets} >= {"images", "annotations"}, s.slug
        else:
            assert s.reason, s.slug


def test_dry_run_writes_nothing(tmp_path):
    d = ds.Downloader(tmp_path / "root", dry_run=True, force=False, workers=2)
    for s in ds.SOURCES:
        d.run_source(s)
    d.write_log()
    assert not (tmp_path / "root").exists()
    assert {r["source_slug"] for r in d.log_rows} == {s.slug for s in ds.SOURCES}


def test_download_then_skip(tmp_path):
    src = make_source(tmp_path / "src")
    root = tmp_path / "root"
    d = ds.Downloader(root, dry_run=False, force=False, workers=2)
    d.run_source(src)
    raw = root / "raw" / "fake"
    assert (raw / "_COMPLETE").exists()
    assert sorted(p.name for p in (raw / "images").iterdir()) == ["100_0.jpg", "101_0.jpg", "102_0.jpg"]
    assert (raw / "annotations" / "subjects.csv").exists()
    assert (raw / "download_log.csv").exists()

    d2 = ds.Downloader(root, dry_run=False, force=False, workers=2)
    d2.run_source(src)
    assert [r["status"] for r in d2.log_rows] == ["skipped"]
