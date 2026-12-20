"""Fill sources.yaml from the per-dataset GitHub issues.

Each candidate source gets an issue titled ``Add dataset: ...`` with the ``new-data`` label
and a body of ``**Field:** value`` lines (Download, Source, Taxa / place, Platform, Labels,
Size, License). This script copies those fields into the matching ``sources.yaml`` entry
(matched on ``issue``), so the issue stays the place to edit them. Hand-edited fields
(status, geometry, raw_dirs, ...) are never touched.

It also reports drift: a ``new-data`` issue with no entry (added as ``status: candidate``
with ``--add-new``), and an entry whose issue is closed while its status is not
``released`` or ``rejected``.

    python data_prep/source_registry/sync_issues.py            # update sources.yaml
    python data_prep/source_registry/sync_issues.py --check    # report only; exit 1 on drift

Needs the GitHub CLI (``gh``), authenticated.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
SOURCES = HERE / "sources.yaml"
REPO = "weecology/MillionAnimals"

# Issue body field -> sources.yaml key.
FIELDS = {
    "Download": "url",
    "Source": "citation",
    "Taxa / place": "taxa",
    "Platform": "platform",
    "Labels": "labels",
    "Size": "published_size",
    "License": "license",
}
KEY_ORDER = [
    "slug", "name", "issue", "status", "geometry", "url", "citation", "taxa", "platform",
    "labels", "license", "published_size", "raw_dirs", "annotations", "converter", "eval_sets",
    "open_question", "reason", "notes"
]
TITLE_PREFIX = "Add dataset:"


def fetch_issues() -> list:
    out = subprocess.run([
        "gh", "issue", "list", "-R", REPO, "--label", "new-data", "--state", "all", "--limit",
        "500", "--json", "number,title,body,state"
    ],
                         check=True,
                         capture_output=True,
                         text=True).stdout
    return json.loads(out)


def parse_body(body: str) -> dict:
    found = dict(re.findall(r"^\*\*([^*]+?):\*\*\s*(.+?)\s*$", body or "", re.M))
    return {key: found[field] for field, key in FIELDS.items() if field in found}


def ordered(entry: dict) -> dict:
    keys = [k for k in KEY_ORDER if k in entry] + [k for k in entry if k not in KEY_ORDER]
    return {k: entry[k] for k in keys if entry[k] not in (None, "", [])}


def load_text_and_entries():
    text = SOURCES.read_text()
    return text, yaml.safe_load(text)


def dump(entries: list) -> str:
    """Re-emit sources.yaml keeping its header comment."""
    header = []
    for line in SOURCES.read_text().splitlines():
        if line.startswith("#") or not line.strip():
            header.append(line)
        else:
            break
    body = yaml.safe_dump([ordered(e) for e in entries],
                          sort_keys=False,
                          allow_unicode=True,
                          width=100)
    body = re.sub(r"^- slug:", "\n- slug:", body, flags=re.M).lstrip("\n")
    return "\n".join(header).rstrip() + "\n\n" + body


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true", help="Report drift without writing")
    p.add_argument("--add-new", action="store_true",
                   help="Append new-data issues that have no entry as candidates")
    args = p.parse_args(argv)

    _, entries = load_text_and_entries()
    by_issue = {}
    for e in entries:
        by_issue.setdefault(e.get("issue"), []).append(e)

    drift = []
    for issue in fetch_issues():
        if not issue["title"].startswith(TITLE_PREFIX):
            continue  # tracking issues such as #5 and #31 cover many sources
        number = issue["number"]
        # Drop the trailing "(host, geometry)" hint, e.g. "Aerial Elephant Dataset (Zenodo, points)".
        name = re.sub(r"\s*\([^()]*\)$", "", issue["title"][len(TITLE_PREFIX):].strip())
        fields = parse_body(issue["body"])
        matches = by_issue.get(number, [])
        if not matches:
            drift.append(f"#{number} has no entry: {name}")
            if args.add_new:
                slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")[:60]
                entries.append({"slug": slug, "name": name, "issue": number,
                                "status": "candidate", **fields})
            continue
        for e in matches:
            e["name"] = name
            e.update(fields)
            if issue["state"] == "CLOSED" and e.get("status") not in ("released", "rejected"):
                drift.append(f"#{number} is closed but {e['slug']} is '{e.get('status')}'")

    for line in drift:
        print(line)
    if args.check:
        return 1 if drift else 0
    SOURCES.write_text(dump(entries))
    print(f"wrote {SOURCES.relative_to(HERE.parents[1])} ({len(entries)} sources)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
