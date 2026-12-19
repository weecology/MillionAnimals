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

## Bootstrap End-to-End Workflow (AnimalBoxes)

For a full smoke-test of the pipeline (download -> format -> package -> train), see:

- `workflows/animalboxes_bootstrap/README.md`
- `workflows/animalboxes_bootstrap/run_end_to_end.sh`

## Converting Annotations to the Shared Format

`data_prep/converters/` turns each source's annotations into one shared format, the same
`geometry, image_path, label, source` CSV that `package_datasets.py` reads:

- `geometry` is WKT in image pixel coordinates (origin top-left): boxes as axis-aligned
  `POLYGON`s, points as `POINT`, outlines as `POLYGON`.
- `label` is `Animal` by default; the class the source published is kept in an optional
  `original_label` column.
- `converters.to_deepforest(df)` adds DeepForest columns (`xmin, ymin, xmax, ymax` or `x, y`).

Readers for common formats (`converters/formats.py`): COCO JSON, YOLO txt, Pascal VOC XML,
Label Studio JSON export, DeepForest CSV and any one-row-per-annotation table. From the repo root:

```bash
python -m data_prep.converters coco --input instances.json --images-dir images \
    --source "Smith et al. 2023" --output data_prep/annotations/smith2023.csv
```

Source-specific converters live in `converters/sources/`:

- `iguanas_from_above.py`: expert point marks from the Iguanas from Above gold standard
  Zooniverse export on figshare.
- `wildlifemapper.py`: per-image JSON boxes from WildlifeMapper / Mara-Wildlife (only a
  sample is public so far).
- `bird_detector.py`: the merged training data of the Weecology general bird detector
  (weecology/deepforest-models, on HiPerGator under
  `/blue/ewhite/b.weinstein/bird_detector_retrain`). Writes one CSV per source: the 2022
  bird detector paper sources, Izembek, Drones for Ducks, King George Island and SeaBee.
  BOEM sources are not public and are skipped unless `--access restricted` is given.
  The `everglades2026` subcommand converts the zero-shot Everglades 2026 set.

  ```bash
  BASE=/blue/ewhite/b.weinstein/bird_detector_retrain
  python -m data_prep.converters.sources.bird_detector splits \
      --splits-dir $BASE/arch_comparison/splits/in_domain \
      --images-dir $BASE/data --output-dir data_prep/annotations/birds
  ```

The NOAA right whale (`sources_kaggle/`) and MillionTrees bootstrap scripts already write this format. Every converter's output goes
through `converters.write_annotations`, which validates columns and geometries before writing.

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