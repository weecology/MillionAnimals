"""Checks on the source catalogue that drives the Dataset tracking docs page."""

import importlib.util
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "data_prep" / "source_registry"
STATUSES = {
    "candidate", "needs-decision", "requested", "blocked", "downloaded", "converted",
    "released", "rejected"
}


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_sources_yaml_is_consistent():
    sources = yaml.safe_load((REGISTRY / "sources.yaml").read_text())
    slugs = [e["slug"] for e in sources]
    assert len(slugs) == len(set(slugs)), "duplicate slugs"
    for e in sources:
        assert e["status"] in STATUSES, f"{e['slug']}: unknown status {e['status']}"
        assert e.get("name"), f"{e['slug']}: no name (run sync_issues.py?)"
        if e["status"] in ("rejected", "blocked", "requested"):
            assert e.get("reason"), f"{e['slug']}: {e['status']} needs a reason"
        if e["status"] != "rejected":
            assert e.get("geometry") in (None, "box", "point", "polygon"), e["slug"]
        if e["status"] in ("downloaded", "converted", "released"):
            assert e.get("raw_dirs"), f"{e['slug']}: on disk but no raw_dirs"
        if e["status"] in ("converted", "released"):
            assert e.get("converter"), f"{e['slug']}: converted but no converter"


def test_parse_issue_body():
    sync = _load(REGISTRY / "sync_issues.py", "sync_issues")
    body = ("**Download:** https://zenodo.org/records/1\n**Source:** Smith 2024\n"
            "**License:** CC BY 4.0\n\nFree text **Notes:** ignored")
    assert sync.parse_body(body) == {
        "url": "https://zenodo.org/records/1",
        "citation": "Smith 2024",
        "license": "CC BY 4.0"
    }


def test_tracking_page_lists_every_source():
    pages = _load(ROOT / "docs" / "scripts" / "build_pages.py", "build_pages")
    sources, stats = pages.load()
    page = pages.tracking_page(sources, stats)
    for e in sources:
        assert e.get("name", e["slug"]) in page, e["slug"]
