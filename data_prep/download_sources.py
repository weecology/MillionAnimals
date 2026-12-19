"""Download labelled data (imagery + annotations) for the data_prep sources.

Every source in SOURCES says where its images and its annotations come from. A source only
counts as downloadable when both are openly available; sources where only summary tables
(counts, capture histories) or a paper PDF are public are kept in SOURCES with a reason, so
they show up in the dry run and the log instead of being silently fetched as if they were
training data.

Layout created under --data-root (default /blue/ewhite/b.weinstein/MillionAnimals):

    raw/<source_slug>/annotations/     label files as published
    raw/<source_slug>/images/          imagery
    raw/<source_slug>/_manifest.json   url, bytes, sha256 and time for each downloaded file
    raw/<source_slug>/download_log.csv this source's rows of the log
    raw/<source_slug>/_COMPLETE        written once images and annotations are all present
    download_log.csv                   one row per attempted item, all sources

Re-running is safe: sources with _COMPLETE are skipped, and inside an unfinished source any
file already in the manifest is skipped.

Usage (from a clone of this repo, on a node with internet access):
    python data_prep/download_sources.py --dry-run           # list expected files per source
    python data_prep/download_sources.py                     # download everything open
    python data_prep/download_sources.py --sources iguanas_from_above_citizen_scientists_provide_reliable_counts_of_endangered_gal_pagos_mari
    python data_prep/download_sources.py --force             # ignore _COMPLETE markers
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import shutil
import subprocess
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Asset:
    kind: str                 # "images" or "annotations"
    name: str                 # file or folder name under raw/<slug>/<kind>/
    url: str = ""
    method: str = "http"      # http | zooniverse_subjects | kaggle
    note: str = ""
    from_csv: str = ""        # zooniverse_subjects: annotation file holding image locations
    expected_count: int = 0   # zooniverse_subjects: approximate number of images


@dataclass
class Source:
    slug: str
    title: str
    status: str               # open | unavailable | manual
    labels: str = ""          # what the annotations are (points, boxes, image-level ids...)
    assets: list[Asset] = field(default_factory=list)
    reason: str = ""          # why not open, or what to do by hand
    links: list[str] = field(default_factory=list)


SOURCES: list[Source] = [
    Source(
        slug="iguanas_from_above_citizen_scientists_provide_reliable_counts_of_endangered_gal_pagos_mari",
        title="Iguanas from above (Galápagos marine iguanas, Zooniverse gold standard)",
        status="open",
        labels="points: expert gold-standard counts plus volunteer point marks per Zooniverse subject",
        assets=[
            Asset("annotations", "iguanas-from-above-subjects-GoldStandard.csv",
                  "https://ndownloader.figshare.com/files/46812514",
                  note="Zooniverse subjects export (; separated): subject_id, metadata.image_name"),
            Asset("annotations", "iguanas-from-above-aggregateddataset-GoldStandard.csv",
                  "https://ndownloader.figshare.com/files/46812517",
                  note="expert gold-standard counts per subject"),
            Asset("annotations", "iguanas-from-above-classifications_anonymized_GoldStandard.csv",
                  "https://ndownloader.figshare.com/files/46863763",
                  note="volunteer classifications with point marks (~261 MB)"),
            Asset("images", "zooniverse_subjects", method="zooniverse_subjects",
                  from_csv="iguanas-from-above-subjects-GoldStandard.csv", expected_count=4345,
                  note="drone image tiles; URLs looked up per subject_id in the Zooniverse API"),
        ],
        links=["https://doi.org/10.6084/m9.figshare.25196306"],
    ),
    Source(
        slug="kaggle_noaa_right_whale_recognition",
        title="NOAA Right Whale Recognition (Kaggle)",
        status="open",
        labels="image-level whale IDs (train.csv); boxes come from format_for_animalboxes.py",
        assets=[
            Asset("annotations", "train.csv", "noaa-right-whale-recognition", method="kaggle"),
            Asset("images", "imgs", "noaa-right-whale-recognition", method="kaggle"),
        ],
        reason="needs ~/.kaggle/kaggle.json, `pip install kaggle`, and the competition rules "
               "accepted on kaggle.com",
        links=["https://www.kaggle.com/competitions/noaa-right-whale-recognition"],
    ),
    Source(
        slug="wildlifemapper_aerial_image_analysis_for_multi_species_detection_and_identification",
        title="WildlifeMapper (Mara-Wildlife dataset)",
        status="manual",
        labels="boxes (one JSON per image)",
        reason="Only a sample is public, in a BisQue viewer with no direct file URL; the full "
               "Mara-Wildlife release is 'approvals under review'. Download the sample by hand "
               "or ask the authors.",
        links=["https://github.com/UCSB-VRL/WildlifeMapper",
               "https://bisque2.ece.ucsb.edu/client_service/view?resource=https%3A%2F%2Fbisque2.ece.ucsb.edu%2Fdata_service%2F00-TGbt6MLRm7VCn4mWmVaQsc"],
    ),
    Source(
        slug="a_comparison_of_thermal_drones_and_camera_trap_population_estimates_for_sitka_black_tailed",
        title="Thermal drones vs camera traps, Sitka black-tailed deer",
        status="unavailable",
        reason="Dryad dataset holds camera-trap capture histories and trap nights only; "
               "no drone imagery or image labels. Contact authors.",
        links=["https://datadryad.org/dataset/doi:10.5061/dryad.brv15dvk2"],
    ),
    Source(
        slug="an_experimental_approach_to_evaluate_the_potential_of_drones_in_terrestrial_mammal_researc",
        title="Drones for guanaco research (RSOS 191482)",
        status="unavailable",
        reason="Supplementary files are count and behaviour spreadsheets (rsos191482_si_001/002.xlsx); "
               "the 125 UAS images are not published. Contact authors.",
        links=["https://rs.figshare.com/collections/Supplementary_material_from_An_experimental_approach_to_evaluate_the_potential_of_drones_in_terrestrial_mammal_research_a_gregarious_ungulate_as_a_study_model_/4784556"],
    ),
    Source(
        slug="detecting_african_hoofed_animals_in_aerial_imagery_using_convolutional_neural_network",
        title="Detecting African hoofed animals (IJRA 2021)",
        status="unavailable",
        reason="Zenodo record 5787947 contains only the paper PDF; no images or annotations. "
               "Contact authors.",
        links=["https://zenodo.org/records/5787947"],
    ),
    Source(
        slug="drone_and_ground_truth_data_collection_image_annotation_and_machine_learning_a_protocol_fo",
        title="SeaBee coastal habitat annotation protocol",
        status="unavailable",
        reason="GitHub repo has annotation workflow notes and class definitions only (habitat "
               "classes, not animals); no imagery or labels to download.",
        links=["https://github.com/SeaBee-no/annotation"],
    ),
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def now() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


PANOPTES_API = "https://www.zooniverse.org/api/subjects"


def read_zooniverse_subjects(subjects_csv: Path) -> list[dict]:
    """Rows of a Zooniverse subjects export (comma- or semicolon-separated)."""
    csv.field_size_limit(1 << 30)
    with open(subjects_csv, newline="", encoding="utf-8") as f:
        header = f.readline()
        f.seek(0)
        delim = ";" if header.count(";") > header.count(",") else ","
        rows = list(csv.DictReader(f, delimiter=delim))
    if rows and "subject_id" not in rows[0]:
        raise ValueError(f"{subjects_csv.name} has no subject_id column "
                         f"(columns: {list(rows[0])}); cannot list images")
    return rows


def panoptes_locations(subject_ids: list[str], batch: int = 100) -> dict[str, dict]:
    """subject_id -> {frame index: image URL}, from the public Zooniverse (Panoptes) API."""
    out: dict[str, dict] = {}
    headers = {"Accept": "application/vnd.api+json; version=1",
               "Content-Type": "application/json"}
    for i in range(0, len(subject_ids), batch):
        ids = subject_ids[i:i + batch]
        url = f"{PANOPTES_API}?id={','.join(ids)}&page_size={batch}"
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers),
                                    timeout=60) as r:
            data = json.load(r)
        for subj in data.get("subjects", []):
            # locations is a list of {mime type: url}, one per frame.
            out[str(subj["id"])] = {str(k): next(iter(loc.values()))
                                    for k, loc in enumerate(subj.get("locations", []))}
    return out


def zooniverse_image_urls(subjects_csv: Path) -> list[tuple[str, str]]:
    """(file name, url) for every image of every subject in a Zooniverse subjects export.

    Uses the export's `locations` column when present; otherwise (as in the Iguanas from
    Above figshare release, which only keeps `metadata`) looks the subjects up in the
    Panoptes API. Files are named by metadata `image_name` when given, else by subject id.
    """
    rows = read_zooniverse_subjects(subjects_csv)
    if rows and "locations" in rows[0]:
        locs = {r["subject_id"]: json.loads(r["locations"] or "{}") for r in rows}
    else:
        locs = panoptes_locations([r["subject_id"] for r in rows])
    out = []
    for r in rows:
        meta = json.loads(r.get("metadata") or "{}")
        frames = sorted(locs.get(r["subject_id"], {}).items())
        for i, url in frames:
            ext = Path(url.split("?")[0]).suffix or ".jpg"
            name = meta.get("image_name") if len(frames) == 1 else None
            out.append((name or f"{r['subject_id']}_{i}{ext}", url))
    return out


LOG_FIELDS = ["time", "source_slug", "kind", "target", "url", "status", "note"]


class Downloader:

    def __init__(self, data_root: Path, dry_run: bool, force: bool, workers: int):
        self.root = data_root
        self.raw = data_root / "raw"
        self.dry_run = dry_run
        self.force = force
        self.workers = workers
        self.log_rows: list[dict] = []

    # ---- bookkeeping -------------------------------------------------------------------

    def _manifest_path(self, slug: str) -> Path:
        return self.raw / slug / "_manifest.json"

    def _load_manifest(self, slug: str) -> dict:
        p = self._manifest_path(slug)
        return json.loads(p.read_text()) if p.exists() else {}

    def _save_manifest(self, slug: str, manifest: dict) -> None:
        self._manifest_path(slug).write_text(json.dumps(manifest, indent=2))

    def log(self, slug: str, kind: str, target: str, url: str, status: str, note: str = "",
            echo: bool = True) -> None:
        self.log_rows.append(dict(time=now(), source_slug=slug, kind=kind, target=target,
                                  url=url, status=status, note=note))
        if echo:
            print(f"  [{status:11}] {kind:11} {target}  {note}")

    # ---- fetching ------------------------------------------------------------------------

    def _curl(self, url: str, dest: Path) -> int:
        tmp = dest.with_name(dest.name + ".part")
        cmd = ["curl", "-fsSL", "--retry", "5", "--retry-delay", "10", "-C", "-",
               "-o", str(tmp), url]
        rc = subprocess.run(cmd).returncode
        if rc == 0:
            tmp.rename(dest)
        return rc

    def fetch_file(self, slug: str, kind: str, name: str, url: str, manifest: dict,
                   echo: bool = True) -> bool:
        rel = f"{kind}/{name}"
        dest = self.raw / slug / rel
        if dest.exists() and rel in manifest:
            self.log(slug, kind, name, url, "skipped", "already downloaded", echo)
            return True
        if self.dry_run:
            self.log(slug, kind, name, url, "would-fetch", "", echo)
            return True
        dest.parent.mkdir(parents=True, exist_ok=True)
        rc = self._curl(url, dest)
        if rc != 0:
            self.log(slug, kind, name, url, "failed", f"curl exit {rc}", echo)
            return False
        manifest[rel] = dict(url=url, bytes=dest.stat().st_size, sha256=sha256(dest),
                             downloaded=now())
        self.log(slug, kind, name, url, "ok", f"{dest.stat().st_size:,} bytes", echo)
        return True

    def zooniverse_images(self, src: Source, asset: Asset, manifest: dict) -> bool:
        subjects = self.raw / src.slug / "annotations" / asset.from_csv
        if not subjects.exists():
            self.log(src.slug, "images", asset.name, "", "would-fetch" if self.dry_run else "failed",
                     f"~{asset.expected_count:,} images; URLs read from {asset.from_csv} "
                     "once it is downloaded")
            return self.dry_run
        if self.dry_run:
            rows = read_zooniverse_subjects(subjects)
            have = sum(1 for p in (self.raw / src.slug / "images").glob("*") if p.is_file())
            self.log(src.slug, "images", asset.name, PANOPTES_API, "would-fetch",
                     f"{len(rows):,} subjects listed; {have:,} images already on disk")
            return True
        try:
            items = zooniverse_image_urls(subjects)
        except (ValueError, OSError) as e:
            self.log(src.slug, "images", asset.name, "", "failed", str(e))
            return False
        todo = [(n, u) for n, u in items
                if not ((self.raw / src.slug / "images" / n).exists() and f"images/{n}" in manifest)]
        print(f"  fetching {len(todo):,} of {len(items):,} images with {self.workers} workers")
        with ThreadPoolExecutor(self.workers) as pool:
            results = list(pool.map(
                lambda nu: self.fetch_file(src.slug, "images", nu[0], nu[1], manifest, echo=False),
                todo))
        failed = results.count(False)
        self.log(src.slug, "images", asset.name, "", "ok" if failed == 0 else "failed",
                 f"{len(todo) - failed:,} fetched, {failed:,} failed, {len(items):,} listed")
        return failed == 0

    def kaggle(self, src: Source, assets: list[Asset]) -> bool:
        comp = assets[0].url
        dest = self.raw / src.slug
        expected = {a.kind: dest / a.kind / a.name for a in assets}
        if all(p.exists() for p in expected.values()):
            for a in assets:
                self.log(src.slug, a.kind, a.name, comp, "skipped", "already extracted")
            return True
        have_creds = (Path.home() / ".kaggle" / "kaggle.json").exists() and shutil.which("kaggle")
        if self.dry_run:
            note = "" if have_creds else "NOTE: " + src.reason
            for a in assets:
                self.log(src.slug, a.kind, a.name, f"kaggle:{comp}", "would-fetch", note)
            return True
        if not have_creds:
            for a in assets:
                self.log(src.slug, a.kind, a.name, f"kaggle:{comp}", "failed", src.reason)
            return False
        tmp = dest / "_kaggle"
        tmp.mkdir(parents=True, exist_ok=True)
        rc = subprocess.run(["kaggle", "competitions", "download", "-c", comp,
                             "-p", str(tmp)]).returncode
        if rc != 0:
            self.log(src.slug, "kaggle", comp, comp, "failed", f"kaggle exit {rc}")
            return False
        # The bundle nests zips (e.g. imgs.zip inside the competition zip); unpack until flat.
        while zips := list(tmp.rglob("*.zip")):
            for z in zips:
                with zipfile.ZipFile(z) as zf:
                    zf.extractall(z.parent)
                z.unlink()
        ok = True
        for a in assets:
            found = next(iter(tmp.rglob(a.name)), None)
            if found is None:
                self.log(src.slug, a.kind, a.name, comp, "failed", "not found in Kaggle bundle")
                ok = False
                continue
            expected[a.kind].parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(found), expected[a.kind])
            self.log(src.slug, a.kind, a.name, comp, "ok", "extracted")
        return ok

    # ---- per source ----------------------------------------------------------------------

    def run_source(self, src: Source) -> None:
        print(f"\n== {src.slug}\n   {src.title}  [{src.status}]")
        if src.labels:
            print(f"   labels: {src.labels}")
        done_marker = self.raw / src.slug / "_COMPLETE"
        n_before = len(self.log_rows)

        if src.status != "open":
            status = "manual" if src.status == "manual" else "no-labels"
            self.log(src.slug, "source", src.slug, "; ".join(src.links), status, src.reason)
        elif done_marker.exists() and not self.force:
            self.log(src.slug, "source", src.slug, "", "skipped",
                     f"complete since {done_marker.read_text().strip()}")
        else:
            kinds = {a.kind for a in src.assets}
            missing = {"images", "annotations"} - kinds
            if missing:
                raise ValueError(f"{src.slug}: open source lacks {missing} assets")
            manifest = self._load_manifest(src.slug)
            ok = True
            kaggle_assets = [a for a in src.assets if a.method == "kaggle"]
            if kaggle_assets:
                ok &= self.kaggle(src, kaggle_assets)
            # Annotations first: image lists may be read from them.
            for a in sorted(src.assets, key=lambda a: a.kind != "annotations"):
                try:
                    if a.method == "http":
                        ok &= self.fetch_file(src.slug, a.kind, a.name, a.url, manifest)
                    elif a.method == "zooniverse_subjects":
                        ok &= self.zooniverse_images(src, a, manifest)
                finally:
                    if not self.dry_run and manifest:
                        self._save_manifest(src.slug, manifest)
            if ok and not self.dry_run:
                done_marker.write_text(now() + "\n")
                self.log(src.slug, "source", src.slug, "", "complete", "images + annotations")

        if not self.dry_run:
            self._append_log(self.raw / src.slug / "download_log.csv", self.log_rows[n_before:])

    # ---- output --------------------------------------------------------------------------

    @staticmethod
    def _append_log(path: Path, rows: list[dict]) -> None:
        if not rows:
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        new = not path.exists()
        with open(path, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=LOG_FIELDS)
            if new:
                w.writeheader()
            w.writerows(rows)

    def write_log(self) -> None:
        if self.dry_run:
            return
        path = self.root / "download_log.csv"
        self._append_log(path, self.log_rows)
        print(f"\nLog appended to {path}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--data-root", type=Path,
                   default=Path("/blue/ewhite/b.weinstein/MillionAnimals"))
    p.add_argument("--dry-run", action="store_true",
                   help="List the expected images and annotation files per source; write nothing.")
    p.add_argument("--sources", nargs="+", metavar="SLUG",
                   help="Only these source slugs (default: all).")
    p.add_argument("--force", action="store_true",
                   help="Re-check sources already marked complete.")
    p.add_argument("--workers", type=int, default=8, help="Parallel image downloads.")
    args = p.parse_args()

    sources = SOURCES
    if args.sources:
        known = {s.slug for s in SOURCES}
        unknown = set(args.sources) - known
        if unknown:
            p.error(f"unknown source(s): {', '.join(sorted(unknown))}")
        sources = [s for s in SOURCES if s.slug in args.sources]

    if not args.dry_run:
        for sub in ("raw", "annotations", "logs"):
            (args.data_root / sub).mkdir(parents=True, exist_ok=True)

    d = Downloader(args.data_root, args.dry_run, args.force, args.workers)
    for src in sources:
        d.run_source(src)
    d.write_log()

    counts: dict[str, int] = {}
    for s in sources:
        counts[s.status] = counts.get(s.status, 0) + 1
    failed = [r for r in d.log_rows if r["status"] == "failed"]
    print(f"\n{len(sources)} sources: " + ", ".join(f"{v} {k}" for k, v in counts.items())
          + f"; {len(failed)} failed items.")


if __name__ == "__main__":
    main()
