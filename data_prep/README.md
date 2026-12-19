# MillionAnimals Data Preparation

This directory contains utilities for preparing and packaging animal detection datasets for the MillionAnimals benchmark.

## Directory Structure

- **package_datasets.py** - Main script that combines and packages all datasets
- **utilities.py** - General utility functions
- **label_studio_utils.py** - Utilities for working with Label Studio annotations
- **annotation_loop.py** - Script for iterative annotation workflow
- **preprocess_polygons.py** - Utilities for processing polygon annotations
- **sources_airborne/** - Auto-generated dataset prep scaffolds for open-download airborne sources
- **source_registry/** - Worksheet curation outputs (registry CSV, candidate links, contact drafts)
- **Dataset scripts** - Individual Python scripts for each dataset (to be expanded)

## Airborne Worksheet Curation

We run a first-pass curation from the Airborne worksheet in the collection spreadsheet and store the outputs under `source_registry/`:

- `airborne_sources_registry.csv`: normalized source table with inferred access category
- `open_download_candidates.md`: sources with links that appear to be open download repositories
- `contact_author_email_drafts.md`: brief request emails for contact-required/request-only sources

This pass creates metadata and scaffolds only. No datasets are downloaded in this step.

## Downloading Open Sources (HiPerGator)

`setup_hipergator.sh` creates `/blue/ewhite/b.weinstein/MillionAnimals/{raw,annotations,logs}`,
clones this repo to `/blue/ewhite/b.weinstein/src/MillionAnimals`, and runs `download_sources.py`:

```bash
bash data_prep/setup_hipergator.sh            # or: sbatch data_prep/setup_hipergator.sh
python data_prep/download_sources.py --dry-run
```

`download_sources.py` only fetches sources where **both imagery and annotations** are public. The
`SOURCES` list at the top of the script says, per source, where the images and the label files come
from; sources whose public files are only count tables or a paper PDF stay in the list as
`unavailable` (or `manual`) with the reason, so they show in the dry run and the log.
`--dry-run` lists the expected images and annotation files per source and writes nothing.

Each source lands in `raw/<source_slug>/{images,annotations}/` with a `_manifest.json` (url, bytes,
sha256) and its own `download_log.csv`; every attempt is also appended to the top-level
`download_log.csv`. A source that finishes gets a `_COMPLETE` marker and is skipped on re-runs
(`--force` re-checks it); an unfinished source resumes, skipping files already in its manifest.
Kaggle sources need `~/.kaggle/kaggle.json`.

`source_registry/ready_to_download_links.csv` is the original link catalogue and is no longer read by
the script: most of its rows are count spreadsheets, not labelled imagery.

## Bootstrap End-to-End Workflow (AnimalBoxes)

For a full smoke-test of the pipeline (download -> format -> package -> train), see:

- `workflows/animalboxes_bootstrap/README.md`
- `workflows/animalboxes_bootstrap/run_end_to_end.sh`

## Adding a New Animal Dataset

1. **Create a dataset script**: Copy `DATASET_TEMPLATE.py` and rename it for your dataset (e.g., `WildlifeDrones2024.py`)

2. **Process your data**: In your dataset script, load and process your data to create an `annotations.csv` file with these required columns:
   - `geometry`: Spatial geometry (WKT format) - polygon, point, or bounding box
   - `image_path`: Path to the image file
   - `label`: Always "Animal" for this benchmark
   - `source`: Dataset name/citation (e.g., "Wildlife Drones 2024")

3. **Add to package_datasets.py**: Add the path to your `annotations.csv` file to the appropriate list in `package_datasets.py`:
   - `AnimalBoxes` - for bounding box annotations
   - `AnimalPoints` - for point annotations  
   - `AnimalPolygons` - for polygon annotations

## Example Dataset Script

```python
from deepforest.utilities import read_file
import pandas as pd
import geopandas as gpd

# Load your annotations (CSV, shapefile, etc.)
gdf = gpd.read_file("/path/to/your/annotations.shp")

# Add required columns
gdf["image_path"] = "drone_image_001.tif"  # or map to appropriate images
gdf["label"] = "Animal"
gdf["source"] = "Wildlife Survey 2024"

# Convert to DataFrame with proper geometry
df = read_file(gdf, root_dir="/path/to/images/")

# Save annotations
df.to_csv("/path/to/output/annotations.csv", index=False)
```

## Running the Packaging Script

Once you've added your dataset paths to `package_datasets.py`:

```bash
python package_datasets.py
```

This will:
- Combine all datasets
- Create train/test splits (official, cross-geometry, zero-shot)
- Generate mini datasets for visualization
- Package everything into zip files

## Dataset Requirements

- **Images**: RGB images in standard formats (TIFF, PNG, JPG)
- **Annotations**: Must include geometry, image_path, label, and source
- **Coordinate System**: Annotations should be in pixel coordinates relative to the image

## Notes

- The `label` field should always be "Animal" for consistency
- The `source` field should identify the dataset for proper attribution
- Images with alpha channels will be automatically converted to RGB