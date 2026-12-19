"""Generate the leaderboard tables from evaluation result files.

Reads the ``results_<split>.json`` files written by ``existing_models/*/predict.py`` (and, later,
fine-tuned training runs) and rewrites the generated section of ``docs/leaderboard.md``
between the ``BEGIN GENERATED`` / ``END GENERATED`` markers: one metrics table per evaluation
set, a per-source AP40px table, and a run-configuration table recording what produced each
number.

Every published row is declared in ``RUNS``, following MillionTrees: an output directory
reaches the leaderboard only by being listed here, so stale or exploratory runs are never
published by accident.

    python scripts/make_benchmark_table.py            # rewrite docs/leaderboard.md
    python scripts/make_benchmark_table.py --print    # print the tables instead
"""

import argparse
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEADERBOARD = ROOT / "docs" / "leaderboard.md"
BEGIN, END = "<!-- BEGIN GENERATED -->", "<!-- END GENERATED -->"

# Evaluation sets: name -> description shown above its table.
SPLITS = {
    "lila-airborne-v0": (
        "Open zero-shot evaluation set built from LILA BC by "
        "`data_prep/eval_sets/lila_airborne.py` (seed 0): Kabra UAS waterfowl (12 images), "
        "Izembek brant (10), NOAA Kotzebue seals (10) and Big Bird (10); 3,696 animals."),
}

# Published rows: (model, kind, results directory relative to the repo, split).
# kind is "zero-shot" for released weights evaluated as is, "fine-tuned" for models trained
# on MillionAnimals train splits.
RUNS = [
    ("DroneMegaDetector", "zero-shot", "existing_models/dronemegadetector/outputs/{split}",
     "lila-airborne-v0"),
    ("DeepForest-bird", "zero-shot", "existing_models/deepforest/outputs/bird/{split}",
     "lila-airborne-v0"),
    ("DeepForest-livestock", "zero-shot", "existing_models/deepforest/outputs/livestock/{split}",
     "lila-airborne-v0"),
    ("DeepForest-marine", "zero-shot", "existing_models/deepforest/outputs/marine/{split}",
     "lila-airborne-v0"),
    ("OWL-C", "zero-shot", "existing_models/owl/outputs/owl-c/{split}", "lila-airborne-v0"),
    ("OWL-D", "zero-shot", "existing_models/owl/outputs/owl-d/{split}", "lila-airborne-v0"),
]

COLUMNS = [("AP40px", "AP40px"), ("best_F1", "Best F1"), ("AP_IoU40", "Box AP40"),
           ("precision", "Precision"), ("recall", "Recall"), ("F1", "F1"),
           ("count_error", "Count error")]
CONFIG_KEYS = ["weights", "revision", "patch_size", "tile_size", "overlap", "tile_overlap",
               "score_threshold", "eval_score_threshold", "seconds_per_image"]


def fmt(value, signed=False) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "-"
    return f"{value:+.1%}" if signed else f"{value:.3f}"


def load_runs():
    rows = []
    for model, kind, directory, split in RUNS:
        path = ROOT / directory.format(split=split) / f"results_{split}.json"
        if path.exists():
            rows.append((model, kind, split, json.loads(path.read_text())))
    return rows


def metrics_table(rows) -> list:
    header = "| Model | Type | " + " | ".join(label for _, label in COLUMNS) + " |"
    lines = [header, "|" + "---|" * (len(COLUMNS) + 2)]
    for model, kind, _, res in sorted(rows, key=lambda r: -r[3]["average"]["AP40px"]):
        avg = res["average"]
        cells = [fmt(avg[k], signed=(k == "count_error")) for k, _ in COLUMNS]
        lines.append(f"| {model} | {kind} | " + " | ".join(cells) + " |")
    return lines


def source_table(rows) -> list:
    sources = sorted({s for *_, res in rows for s in res["sources"]})
    lines = ["| Model | " + " | ".join(sources) + " |", "|" + "---|" * (len(sources) + 1)]
    for model, _, _, res in sorted(rows, key=lambda r: -r[3]["average"]["AP40px"]):
        cells = [fmt(res["sources"].get(s, {}).get("AP40px")) for s in sources]
        lines.append(f"| {model} | " + " | ".join(cells) + " |")
    first = rows[0][3]["sources"]
    lines += ["", "| Source | Images | Animals |", "|---|---|---|"]
    lines += [f"| {s} | {first[s]['n_images']} | {first[s]['n_gt']} |" for s in sources
              if s in first]
    return lines


def config_table(rows) -> list:
    lines = ["| Model | Split | " + " | ".join(CONFIG_KEYS) + " |",
             "|" + "---|" * (len(CONFIG_KEYS) + 2)]
    for model, _, split, res in rows:
        cfg = res.get("config", {})
        cells = [str(cfg.get(k, "-")) for k in CONFIG_KEYS]
        lines.append(f"| {model} | {split} | " + " | ".join(cells) + " |")
    return lines


def render() -> str:
    rows = load_runs()
    out = []
    for split, description in SPLITS.items():
        split_rows = [r for r in rows if r[2] == split]
        out += [f"### {split}", "", description, ""]
        if not split_rows:
            out += ["No results yet.", ""]
            continue
        settings = split_rows[0][3]["settings"]
        out += [
            f"Centre-distance radius {settings['radius_px']:g} px, box IoU "
            f"{settings['iou']:g}; precision, recall, F1 and count error at score "
            f"{settings['score_threshold']:g}. Sorted by AP40px, averaged across sources.", ""
        ]
        out += metrics_table(split_rows) + ["", "AP40px by source:", ""]
        out += source_table(split_rows) + [""]
    if rows:
        out += ["### Run configuration", ""] + config_table(rows) + [""]
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--print", action="store_true", help="Print instead of writing")
    args = parser.parse_args()
    generated = render()
    if args.print:
        print(generated)
        return
    text = LEADERBOARD.read_text()
    if BEGIN not in text or END not in text:
        raise ValueError(f"{LEADERBOARD} has no {BEGIN} / {END} markers")
    head, rest = text.split(BEGIN, 1)
    _, tail = rest.split(END, 1)
    LEADERBOARD.write_text(f"{head}{BEGIN}\n{generated}\n{END}{tail}")
    print(f"Updated {LEADERBOARD}")


if __name__ == "__main__":
    main()
