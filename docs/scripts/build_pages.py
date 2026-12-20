"""Generate the dataset pages of the docs from the source catalogue.

Runs at the start of every Sphinx build (``docs/conf.py`` calls :func:`main`), so the pages
always match the committed records:

- ``data_prep/source_registry/sources.yaml``: every tracked source and its status.
- ``data_prep/source_registry/source_stats.csv``: sizes and counts measured on HiPerGator
  (``update_stats.py``).
- ``docs/public/datasets/<slug>.jpg``: sample images with annotations
  (``make_dataset_previews.py``).
- ``data_prep/source_registry/airborne_sources_registry.csv``: the spreadsheet triage.

It writes ``docs/dataset_tracking.md`` in full and the generated part of
``docs/datasets.md`` (between the ``BEGIN GENERATED`` / ``END GENERATED`` markers).
It also refreshes the leaderboard tables with ``scripts/make_benchmark_table.py``.

    python docs/scripts/build_pages.py
"""

from __future__ import annotations

import csv
import datetime as dt
import html
import importlib.util
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "data_prep" / "source_registry"
DOCS = ROOT / "docs"
PREVIEWS = DOCS / "public" / "datasets"
ISSUES = "https://github.com/weecology/MillionAnimals/issues"
BEGIN, END = "<!-- BEGIN GENERATED -->", "<!-- END GENERATED -->"

# status -> (badge colour, meaning). Pipeline order.
STATUSES = {
    "released": ("success", "Packaged into an AnimalBoxes, AnimalPoints or AnimalPolygons release"),
    "converted": ("info", "Annotations written in the shared format"),
    "downloaded": ("primary", "Raw files on HiPerGator; converter not run yet"),
    "blocked": ("danger", "Public, but the download fails from HiPerGator"),
    "requested": ("warning", "Not public; waiting on the authors"),
    "needs-decision": ("warning", "Open, but a licence, format or scope question is unsettled"),
    "candidate": ("secondary", "Evaluated and open; not downloaded yet"),
    "rejected": ("dark", "Will not be added"),
}
ON_DISK = ("downloaded", "converted", "released")
WAITING = ("blocked", "requested", "needs-decision", "candidate")
GEOMETRIES = {"box": "Boxes", "point": "Points", "polygon": "Polygons"}


def load():
    sources = yaml.safe_load((REGISTRY / "sources.yaml").read_text())
    stats_path = REGISTRY / "source_stats.csv"
    stats = {}
    if stats_path.exists():
        with open(stats_path, newline="") as f:
            stats = {r["slug"]: r for r in csv.DictReader(f)}
    return sources, stats


def badge(status: str) -> str:
    colour = STATUSES.get(status, ("secondary", ""))[0]
    return f"{{bdg-{colour}}}`{status}`"


def issue_link(entry: dict) -> str:
    n = entry.get("issue")
    return f"[#{n}]({ISSUES}/{n})" if n else ""


def name_link(entry: dict) -> str:
    name = entry.get("name", entry["slug"])
    return f"[{name}]({entry['url']})" if entry.get("url") else name


def cell(text) -> str:
    return str(text or "").replace("|", "/").replace("\n", " ")


def gb(n_bytes) -> str:
    n = float(n_bytes or 0) / 1e9
    return "" if n == 0 else (f"{n:,.0f}\u00a0GB" if n >= 10 else f"{n:.1f}\u00a0GB")


def num(value) -> str:
    return f"{int(value):,}" if str(value or "").strip() else ""


# --------------------------------------------------------------------------------------
# Dataset tracking page
# --------------------------------------------------------------------------------------


def tile(value: str, label: str, note: str = "") -> list:
    return [
        f":::{{grid-item-card}}", f":class-card: ma-tile", "",
        f"<span class=\"ma-tile-value\">{value}</span>", "", f"**{label}**", "",
        *( [f"<span class=\"ma-tile-note\">{note}</span>", ""] if note else []), ":::", ""
    ]


def size_bars(rows, stats) -> list:
    """HTML table of on-disk size per source with an inline bar (the bar is decorative;
    the numbers sit beside it, so the table is the accessible view)."""
    sized = sorted(((e, float(stats[e["slug"]]["raw_bytes"])) for e in rows
                    if e["slug"] in stats and float(stats[e["slug"]]["raw_bytes"]) > 0),
                   key=lambda t: -t[1])
    if not sized:
        return ["Sizes appear once `update_stats.py` has been run on HiPerGator.", ""]
    biggest = sized[0][1]
    out = ['<table class="ma-sizes">',
           "<thead><tr><th>Source</th><th>Status</th><th>On disk</th><th></th></tr></thead>",
           "<tbody>"]
    for e, b in sized:
        pct = max(b / biggest * 100, 0.5)
        name = html.escape(e.get("name", e["slug"]))
        out.append(
            f'<tr><td>{name}</td><td>{e["status"]}</td><td class="ma-num">{gb(b)}</td>'
            f'<td class="ma-barcell"><div class="ma-bar" style="width:{pct:.1f}%" '
            f'title="{name}: {gb(b)}"></div></td></tr>')
    out += ["</tbody></table>", ""]
    return out


def spreadsheet_triage() -> list:
    path = REGISTRY / "airborne_sources_registry.csv"
    if not path.exists():
        return []
    with open(path, newline="") as f:
        counts = Counter(r["access_category"] for r in csv.DictReader(f))
    labels = {
        "contact_author": "Data only on request; contact the authors",
        "manual_review": "Needs a manual look (no clear data link)",
        "open_download_candidate": "Link to an open data repository",
    }
    out = [
        "## Screened from the collection spreadsheet", "",
        f"The [dataset collection spreadsheet]"
        f"(https://docs.google.com/spreadsheets/d/12D3BnlE1car_CzngrwoPG7uySKoaKweYkneEBkgrRKw)"
        f" lists {sum(counts.values()):,} airborne papers. A first pass "
        "(`data_prep/source_registry/generate_airborne_registry.py`) sorted them by how the "
        "data can be obtained; promising ones become entries above.", "",
        "| Access | Papers |", "|---|---|"
    ]
    out += [f"| {labels.get(k, k)} | {v:,} |" for k, v in counts.most_common()]
    return out + [""]


def tracking_page(sources, stats) -> str:
    by_status = Counter(e["status"] for e in sources)
    on_disk = [e for e in sources if e["status"] in ON_DISK]
    disk_bytes = sum(float(stats.get(e["slug"], {}).get("raw_bytes") or 0) for e in on_disk)
    n_ann = sum(int(stats.get(e["slug"], {}).get("n_annotations") or 0) for e in sources)
    n_img = sum(int(stats.get(e["slug"], {}).get("n_images") or 0) for e in sources)
    measured = max((s["measured"] for s in stats.values()), default="not yet")
    waiting = sum(by_status[s] for s in WAITING)

    out = [
        "# Dataset tracking", "",
        "Every dataset considered for MillionAnimals, where it is in the pipeline, and why "
        "the rejected ones were turned down. This page is generated from "
        "[`data_prep/source_registry/sources.yaml`]"
        "(https://github.com/weecology/MillionAnimals/blob/main/data_prep/source_registry/sources.yaml)"
        f" at every docs build; sizes and counts were measured on HiPerGator on {measured}.",
        "", "To propose a dataset, open an issue with the `new-data` label "
        f"([examples]({ISSUES}?q=label%3Anew-data)).", "", "::::{grid} 2 3 3 6",
        ":gutter: 2", ""
    ]
    out += tile(str(len(sources)), "Tracked", "every source considered")
    out += tile(str(len(on_disk)), "On HiPerGator", gb(disk_bytes) or "")
    out += tile(str(by_status["converted"] + by_status["released"]), "Converted",
                f"{n_ann:,} annotations, {n_img:,} images" if n_ann else "")
    out += tile(str(by_status["released"]), "Released", "in a packaged dataset")
    out += tile(str(waiting), "Waiting", "blocked, requested, undecided or not fetched")
    out += tile(str(by_status["rejected"]), "Rejected", "with the reason logged")
    out += ["::::", ""]

    out += ["## Pipeline", "", "| Status | Sources | Meaning |", "|---|---|---|"]
    out += [f"| {badge(s)} | {by_status[s]} | {meaning} |"
            for s, (_, meaning) in STATUSES.items()]
    out += [""]

    out += [
        "## On HiPerGator", "",
        "Sources whose raw files are downloaded. Images and annotations are counted from the "
        "converted `annotations.csv`; see [Datasets](datasets.md) for taxa, licences and sample "
        "images.", "",
        "| Source | Status | Geometry | On disk | Images | Annotations | Issue |",
        "|---|---|---|--:|--:|--:|---|"
    ]
    for e in sorted(on_disk, key=lambda e: (list(STATUSES).index(e["status"]), e.get("name", ""))):
        s = stats.get(e["slug"], {})
        out.append(f"| {name_link(e)} | {badge(e['status'])} | {e.get('geometry', '')} | "
                   f"{gb(s.get('raw_bytes'))} | {num(s.get('n_images'))} | {num(s.get('n_annotations'))} | "
                   f"{issue_link(e)} |")
    out += ["", "### Size on disk", ""] + size_bars(on_disk, stats)

    open_questions = [e for e in on_disk if e.get("open_question")]
    if open_questions:
        out += ["### Open questions on downloaded sources", "", "| Source | Question | Issue |",
                "|---|---|---|"]
        out += [f"| {name_link(e)} | {cell(e['open_question'])} | {issue_link(e)} |"
                for e in open_questions]
        out += [""]

    out += [
        "## Waiting", "",
        "Sources not on HiPerGator yet, and what is holding each one up.", "",
        "| Source | Status | Published size | What is needed | Issue |",
        "|---|---|---|---|---|"
    ]
    for status in WAITING:
        for e in sorted((e for e in sources if e["status"] == status),
                        key=lambda e: e.get("name", "")):
            need = e.get("reason") or e.get("open_question") or e.get("notes") or "Download"
            out.append(f"| {name_link(e)} | {badge(status)} | "
                       f"{cell(e.get('published_size'))} | {cell(need)} | {issue_link(e)} |")
    out += [""]

    out += ["## Rejected", "", "| Source | Reason | Issue |", "|---|---|---|"]
    out += [f"| {name_link(e)} | {cell(e.get('reason'))} | {issue_link(e)} |"
            for e in sorted((e for e in sources if e["status"] == "rejected"),
                            key=lambda e: e.get("name", ""))]
    out += [""] + spreadsheet_triage()
    return "\n".join(out).rstrip() + "\n"


# --------------------------------------------------------------------------------------
# Datasets page: one section per source on HiPerGator, with its preview
# --------------------------------------------------------------------------------------


def dataset_sections(sources, stats) -> str:
    out = []
    shown = [e for e in sources if e["status"] in ON_DISK]
    for geometry, title in GEOMETRIES.items():
        group = sorted((e for e in shown if e.get("geometry") == geometry),
                       key=lambda e: (list(STATUSES).index(e["status"]), e.get("name", "")))
        if not group:
            continue
        out += [f"## {title}", ""]
        for e in group:
            s = stats.get(e["slug"], {})
            out += [f"### {e.get('name', e['slug'])}", ""]
            preview = PREVIEWS / f"{e['slug']}.jpg"
            if preview.exists():
                out += [f"![{e.get('name', e['slug'])}](public/datasets/{preview.name})", ""]
            else:
                out += ["*Sample image appears once this source is converted.*", ""]
            fields = [
                ("Status", badge(e["status"])),
                ("Citation", cell(e.get("citation"))),
                ("Taxa", cell(e.get("taxa"))),
                ("Platform", cell(e.get("platform"))),
                ("Labels", cell(e.get("labels"))),
                ("Licence", cell(e.get("license"))),
                ("Converted", f"{num(s.get('n_annotations'))} annotations on "
                 f"{num(s.get('n_images'))} images" if s.get("n_annotations") else ""),
                ("Data", f"[download]({e['url']})" if e.get("url") else ""),
                ("Tracking", issue_link(e)),
            ]
            out += [f"- **{k}:** {v}" for k, v in fields if v] + [""]
    return "\n".join(out)


def replace_generated(path: Path, generated: str):
    text = path.read_text()
    if BEGIN not in text or END not in text:
        raise ValueError(f"{path} has no {BEGIN} / {END} markers")
    head, rest = text.split(BEGIN, 1)
    _, tail = rest.split(END, 1)
    new = f"{head}{BEGIN}\n{generated}\n{END}{tail}"
    if new != text:
        path.write_text(new)


def refresh_leaderboard():
    spec = importlib.util.spec_from_file_location("make_benchmark_table",
                                                  ROOT / "scripts" / "make_benchmark_table.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    replace_generated(module.LEADERBOARD, module.render())


def main():
    sources, stats = load()
    page = tracking_page(sources, stats)
    target = DOCS / "dataset_tracking.md"
    if not target.exists() or target.read_text() != page:
        target.write_text(page)
    replace_generated(DOCS / "datasets.md", dataset_sections(sources, stats))
    refresh_leaderboard()
    print(f"build_pages: {len(sources)} sources, {len(stats)} measured, "
          f"{len(list(PREVIEWS.glob('*.jpg'))) if PREVIEWS.exists() else 0} previews "
          f"({dt.date.today()})")


if __name__ == "__main__":
    main()
