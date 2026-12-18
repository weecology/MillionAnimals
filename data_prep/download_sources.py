"""Download the open data_prep sources into a shared raw-data root on HiPerGator.

Layout created under --data-root (default /blue/ewhite/b.weinstein/MillionAnimals):

    raw/<source_slug>/                 one folder per source, files as downloaded
    raw/<source_slug>/_manifest.json   url, bytes, sha256 and time for each file
    annotations/                       formatted <slug>_annotations.csv go here later
    download_log.csv                   one row per attempted file (ok / skipped / failed)

Sources:
    1. Every row of source_registry/ready_to_download_links.csv (Dryad, Figshare, Zenodo).
    2. All files of the Zenodo records listed in ZENODO_RECORDS (not only the PDF).
    3. GitHub repos listed in GIT_REPOS (cloned shallow).
    4. Kaggle competitions in KAGGLE_COMPETITIONS, only if ~/.kaggle/kaggle.json exists.

Re-running is safe: files already present with a manifest entry are skipped.

Usage (from a clone of this repo, on a node with internet access):
    python data_prep/download_sources.py
    python data_prep/download_sources.py --data-root /blue/ewhite/b.weinstein/MillionAnimals --dry-run
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import re
import shutil
import subprocess
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
LINKS_CSV = HERE / "source_registry" / "ready_to_download_links.csv"
REGISTRY_CSV = HERE / "source_registry" / "airborne_sources_registry.csv"

# Zenodo record id -> source slug. Every file in the record is pulled.
ZENODO_RECORDS = {
    "5787947": "detecting_african_hoofed_animals_in_aerial_imagery_using_convolutional_neural_network",
}

# Source slug -> git URL. Code/annotation repos that may hold labels or data links.
GIT_REPOS = {
    "wildlifemapper_aerial_image_analysis_for_multi_species_detection_and_identification":
        "https://github.com/UCSB-VRL/WildlifeMapper.git",
    "drone_and_ground_truth_data_collection_image_annotation_and_machine_learning_a_protocol_fo":
        "https://github.com/SeaBee-no/annotation.git",
}

# Kaggle competition -> folder name under raw/.
KAGGLE_COMPETITIONS = {
    "noaa-right-whale-recognition": "kaggle_noaa_right_whale_recognition",
}


def title_to_slug() -> dict[str, str]:
    with open(REGISTRY_CSV, newline="", encoding="utf-8") as f:
        return {row["title"].strip(): row["source_slug"] for row in csv.DictReader(f)}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class Downloader:

    def __init__(self, data_root: Path, dry_run: bool):
        self.root = data_root
        self.raw = data_root / "raw"
        self.dry_run = dry_run
        self.log_rows: list[dict] = []

    def _manifest_path(self, slug: str) -> Path:
        return self.raw / slug / "_manifest.json"

    def _load_manifest(self, slug: str) -> dict:
        p = self._manifest_path(slug)
        return json.loads(p.read_text()) if p.exists() else {}

    def _save_manifest(self, slug: str, manifest: dict) -> None:
        self._manifest_path(slug).write_text(json.dumps(manifest, indent=2))

    def log(self, slug: str, kind: str, target: str, url: str, status: str, note: str = ""):
        self.log_rows.append(dict(time=dt.datetime.now().isoformat(timespec="seconds"),
                                  source_slug=slug, kind=kind, target=target, url=url,
                                  status=status, note=note))
        print(f"[{status:7}] {slug}/{target}  {note}")

    def fetch_file(self, slug: str, name: str, url: str) -> None:
        dest_dir = self.raw / slug
        dest = dest_dir / name
        manifest = self._load_manifest(slug)
        if dest.exists() and name in manifest:
            self.log(slug, "file", name, url, "skipped", "already downloaded")
            return
        if self.dry_run:
            self.log(slug, "file", name, url, "dry-run")
            return
        dest_dir.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(dest.suffix + ".part")
        # curl: follows redirects, retries, and resumes partial files.
        cmd = ["curl", "-fL", "--retry", "5", "--retry-delay", "10", "-C", "-",
               "-o", str(tmp), url]
        rc = subprocess.run(cmd).returncode
        if rc != 0:
            self.log(slug, "file", name, url, "failed", f"curl exit {rc}")
            return
        tmp.rename(dest)
        manifest[name] = dict(url=url, bytes=dest.stat().st_size, sha256=sha256(dest),
                              downloaded=dt.datetime.now().isoformat(timespec="seconds"))
        self._save_manifest(slug, manifest)
        self.log(slug, "file", name, url, "ok", f"{dest.stat().st_size:,} bytes")

    def ready_links(self) -> None:
        slugs = title_to_slug()
        with open(LINKS_CSV, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                slug = slugs.get(row["source_title"].strip())
                if slug is None:
                    slug = re.sub(r"[^a-z0-9]+", "_", row["source_title"].lower()).strip("_")[:90]
                self.fetch_file(slug, row["asset_name"], row["download_url"])

    def zenodo(self) -> None:
        for rec, slug in ZENODO_RECORDS.items():
            api = f"https://zenodo.org/api/records/{rec}"
            try:
                with urllib.request.urlopen(api, timeout=60) as r:
                    meta = json.load(r)
            except Exception as e:  # noqa: BLE001
                self.log(slug, "zenodo", rec, api, "failed", str(e))
                continue
            if not self.dry_run:
                (self.raw / slug).mkdir(parents=True, exist_ok=True)
                (self.raw / slug / "_zenodo_record.json").write_text(json.dumps(meta, indent=2))
            for fobj in meta.get("files", []):
                self.fetch_file(slug, fobj["key"], fobj["links"]["self"])

    def git_repos(self) -> None:
        for slug, url in GIT_REPOS.items():
            dest = self.raw / slug / "repo"
            if dest.exists():
                self.log(slug, "git", "repo", url, "skipped", "already cloned")
                continue
            if self.dry_run:
                self.log(slug, "git", "repo", url, "dry-run")
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            rc = subprocess.run(["git", "clone", "--depth", "1", url, str(dest)]).returncode
            self.log(slug, "git", "repo", url, "ok" if rc == 0 else "failed",
                     "" if rc == 0 else f"git exit {rc}")

    def kaggle(self) -> None:
        creds = Path.home() / ".kaggle" / "kaggle.json"
        for comp, folder in KAGGLE_COMPETITIONS.items():
            if not creds.exists() or shutil.which("kaggle") is None:
                self.log(folder, "kaggle", comp, comp, "skipped",
                         "need ~/.kaggle/kaggle.json and `pip install kaggle`; "
                         "competition rules must be accepted on kaggle.com")
                continue
            dest = self.raw / folder
            if any(dest.glob("*.zip")):
                self.log(folder, "kaggle", comp, comp, "skipped", "zip already present")
                continue
            if self.dry_run:
                self.log(folder, "kaggle", comp, comp, "dry-run")
                continue
            dest.mkdir(parents=True, exist_ok=True)
            rc = subprocess.run(["kaggle", "competitions", "download", "-c", comp,
                                 "-p", str(dest)]).returncode
            self.log(folder, "kaggle", comp, comp, "ok" if rc == 0 else "failed",
                     "" if rc == 0 else f"kaggle exit {rc}")

    def write_log(self) -> None:
        if self.dry_run or not self.log_rows:
            return
        path = self.root / "download_log.csv"
        new = not path.exists()
        with open(path, "a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(self.log_rows[0]))
            if new:
                w.writeheader()
            w.writerows(self.log_rows)
        print(f"\nLog appended to {path}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--data-root", type=Path,
                   default=Path("/blue/ewhite/b.weinstein/MillionAnimals"))
    p.add_argument("--dry-run", action="store_true", help="List what would be fetched.")
    p.add_argument("--only", choices=["links", "zenodo", "git", "kaggle"], nargs="+",
                   default=["links", "zenodo", "git", "kaggle"])
    args = p.parse_args()

    for sub in ("raw", "annotations"):
        (args.data_root / sub).mkdir(parents=True, exist_ok=True)

    d = Downloader(args.data_root, args.dry_run)
    steps = dict(links=d.ready_links, zenodo=d.zenodo, git=d.git_repos, kaggle=d.kaggle)
    for name in args.only:
        steps[name]()
    d.write_log()

    failed = [r for r in d.log_rows if r["status"] == "failed"]
    print(f"\n{len(d.log_rows)} items, {len(failed)} failed.")


if __name__ == "__main__":
    main()
