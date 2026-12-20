# Airborne Source Registry

This folder stores the first-pass curation outputs for the "Airborne data" worksheet from the MillionAnimals collection spreadsheet.

## Source catalogue (drives the docs)

- `sources.yaml`: every source considered, with its status (candidate, needs-decision,
  requested, blocked, downloaded, converted, released, rejected) and the reason for any
  rejection or hold-up. The "Dataset tracking" and "Datasets" docs pages are generated from it
  at every build (`docs/scripts/build_pages.py`).
- `sync_issues.py`: copies Download/Source/Taxa/Platform/Labels/Size/License from each
  `Add dataset:` issue into `sources.yaml`; `--check` reports drift (a weekly GitHub Action
  runs it).
- `update_stats.py`: run on HiPerGator; measures each source's raw size and counts converted
  annotations into `source_stats.csv`.
- `docs/scripts/make_dataset_previews.py`: run on HiPerGator after converting a source; draws a
  sample image with annotations into `docs/public/datasets/<slug>.jpg`.

To add a source: open an `Add dataset:` issue with the `new-data` label, run
`sync_issues.py --add-new`, download, convert, then run `update_stats.py` and
`make_dataset_previews.py` and commit the CSV and JPEG.

## Spreadsheet triage files

- `airborne_sources_registry.csv`: normalized table of all worksheet rows with inferred access category and extracted candidate download URLs.
- `open_download_candidates.md`: subset of sources with links that look open/repository-backed.
- `contact_author_email_drafts.md`: short outreach drafts for request-only/contact-required sources.
- `generate_airborne_registry.py`: script to regenerate all of the above from an exported worksheet CSV.
- `ready_to_download_links.md`: curated list of direct file download URLs discovered via API checks.
- `ready_to_download_links.csv`: machine-readable version of the direct-download list.

## Access category rules (heuristic)

- `open_download_candidate`: one or more URLs matched known open data/repo domains.
- `contact_author`: source appears request-only and includes contact information.
- `manual_review`: everything else requiring human triage.

## Current counts

- Total worksheet rows processed: 366
- Open download candidates: 6
- Contact-author drafts generated: 58

No datasets were downloaded during this pass.

## Regeneration

```bash
python data_prep/source_registry/generate_airborne_registry.py /path/to/airborne.csv
```
