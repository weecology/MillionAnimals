# Leaderboard

# Tasks

There are three tasks within the MillionAnimals package. 

## Official

The first task is to create the best global detector for individual animals given a set of training and test data. Datasets are split randomly, reflecting information within localities. This is consistant with how most applied users engage with models, by fine-tuning backbone models with sample data from a desired locality.

## Zero-shot

The second task is to create a zero-shot detection system to generalize across geography and aquisition conditions. Selected datasets are held out from training completely and used for evaluation in new conditions. This is a challenging task with no local training data.

## Cross-geometry

Off the shelf tools often limit users for a single annotation type. We have 'point' models, 'box' models and 'polygon' models. To create truly global models for biological inference, we need models that can use all available data, not just one annotation geometry. In particular, polygon annotations are very time consuming to create, but are often desirable for downstream usecases. We opted against polygon training sources, for example polygons to points, as this is an unrealistic, or atleast, very uncommon downstream use case. 


### Boxes to Polygons

All box sources are used to train and predict all polygon sources. There is no local data from the test localities in train.

### Points to Polygons

All point sources are used to train and predict all polygon sources

### Points to Boxes 

All point sources are used to train and predict all box sources.


# Submissions

## Submit to the leaderboard

The tables below are rebuilt from the committed result files at every docs build, so a
merged pull request is all it takes to appear on the leaderboard.

1. Write predictions for the evaluation set in the shared annotation format (WKT
   `geometry`, `image_path`, `score`, `source`). `existing_models/<model>/predict.py` shows
   the pattern; reuse `existing_models/common.py` so your model sees the same images and is
   scored the same way as every other row.
2. Score them with `src/millionanimals/evaluation.py`, which writes
   `results_<split>.json` and `results_<split>.txt`. The JSON holds the per-source metrics
   and a `config` block (weights, revision, tiling, thresholds) that becomes the Run
   configuration row.
3. Open a pull request that adds:
   - the results directory (for example `existing_models/<model>/outputs/<split>/`);
   - one line for your run in the `RUNS` list of `scripts/make_benchmark_table.py`;
   - a row in the Models table below, with a link to the weights (a Hugging Face model
     repository is preferred) and their licence;
   - a link to the code that trained the model.
4. When the pull request is merged, Read the Docs rebuilds the site and your row appears.
   To preview it first, run `python scripts/make_benchmark_table.py --print`.

Only runs listed in `RUNS` are published, so exploratory runs never reach the leaderboard
by accident.

# Results

## How results are produced

The leaderboard copies the MillionTrees layout:

- `existing_models/<model>/predict.py` runs a released detector, unchanged, on an evaluation set
  and writes `predictions_<split>.csv` and `results_<split>.{json,txt}`. Every wrapper shares
  `existing_models/common.py`, so all models see the same images and are scored in the same way.
- `src/millionanimals/evaluation.py` does the scoring. Ground truth and predictions both use the
  shared annotation format from `data_prep/converters` (WKT `geometry`, `image_path`, `source`).
- `scripts/make_benchmark_table.py` rebuilds the tables below from the result files. Only runs
  listed in its `RUNS` registry are published.
- `existing_models/slurm/submit_all_eval.sh` submits every evaluation on HiPerGator.

## How to read the metrics

- **AP40px** is the headline metric. A prediction matches an animal when their centres are
  within 40 pixels of each other. Matching is greedy and one-to-one in descending score order,
  and AP is the area under the precision-recall curve. This is the AP@40px used by OWL (Chacón
  et al. 2026) and DroneMegaDetector (Elchik et al. 2026). Because it needs only centres, it
  scores point models (OWL) and box models (DeepForest, RF-DETR) on the same scale, and it is
  not affected by how tightly each source drew its boxes.
- **Best F1** is the highest F1 over all score thresholds. It compares models whose scores are
  calibrated differently without choosing a threshold for each one.
- **Box AP40** is COCO-style AP at IoU 0.4, the MillionTrees box metric. It is reported only
  when both the ground truth and the predictions are boxes. It is often far below AP40px for
  zero-shot models, because sources differ in box style: for example, Kabra expert boxes include
  the shadow and padding, while DeepForest draws tight boxes.
- **Precision, Recall, F1 and Count error** are measured at a fixed score of 0.3. Count error
  is (predicted − true) / true, summed over the source's images.
- Every metric is computed per source and then averaged across sources, so a large source does
  not dominate.

**Known limitations of the zero-shot set.** The shared format has one row per animal, so empty
images are not included and false positives on empty frames are not measured. A fixed 40 px
radius is generous for the smallest Big Bird targets (about 12 px) and strict for nothing in
this set. MillionTrees moved to a radius normalized by GSD, and MillionAnimals should do the
same once per-source GSD is recorded. NOAA Kotzebue labels come from a thermally triggered
review, so seals the review missed can count as false positives.

**Training overlap.** "Zero-shot" means the released weights were run unchanged. It does not
guarantee the model never saw these sources. Izembek and the Kabra "drones for ducks" imagery
are part of the merged data for the retrained Weecology bird detector, so check which
`weecology/deepforest-bird` revision a row used (see Run configuration) before reading its
Izembek and Kabra scores as out-of-distribution. DroneMegaDetector lists Kabra Birds as an
external test set, not training data.

<!-- BEGIN GENERATED -->
### lila-airborne-v0

Open zero-shot evaluation set built from LILA BC by `data_prep/eval_sets/lila_airborne.py` (seed 0): Kabra UAS waterfowl (12 images), Izembek brant (10), NOAA Kotzebue seals (10) and Big Bird (10); 3,696 animals.

Centre-distance radius 40 px, box IoU 0.4; precision, recall, F1 and count error at score 0.3. Sorted by AP40px, averaged across sources.

| Model | Type | AP40px | Best F1 | Box AP40 | Precision | Recall | F1 | Count error |
|---|---|---|---|---|---|---|---|---|
| DroneMegaDetector | zero-shot | 0.634 | 0.641 | 0.537 | 0.745 | 0.536 | 0.592 | -11.5% |
| DeepForest-bird | zero-shot | 0.572 | 0.565 | 0.280 | 0.475 | 0.645 | 0.491 | +248.1% |

AP40px by source:

| Model | BigBird | Izembek_brant | Kabra_UAS_waterfowl | NOAA_Kotzebue_seals |
|---|---|---|---|---|
| DroneMegaDetector | 0.551 | 0.728 | 0.813 | 0.442 |
| DeepForest-bird | 0.809 | 0.797 | 0.657 | 0.024 |

| Source | Images | Animals |
|---|---|---|
| BigBird | 10 | 187 |
| Izembek_brant | 10 | 1242 |
| Kabra_UAS_waterfowl | 12 | 2243 |
| NOAA_Kotzebue_seals | 10 | 24 |

### Run configuration

| Model | Split | weights | revision | patch_size | tile_size | overlap | tile_overlap | score_threshold | eval_score_threshold | seconds_per_image |
|---|---|---|---|---|---|---|---|---|---|---|
| DroneMegaDetector | lila-airborne-v0 | DroneMegaDetector_RFDETRMedium_2026.10.04.pth | - | - | 1280 | - | 100 | 0.05 | 0.3 | 56.924 |
| DeepForest-bird | lila-airborne-v0 | weecology/deepforest-bird | main | 400 | - | - | - | 0.05 | 0.3 | 152.028 |

<!-- END GENERATED -->

## Models

| Model | Output | Weights | Licence |
|---|---|---|---|
| DeepForest-bird | boxes | [weecology/deepforest-bird](https://huggingface.co/weecology/deepforest-bird) | MIT |
| DeepForest-marine | boxes | [weecology/deepforest-marine-biodiversity](https://huggingface.co/weecology/deepforest-marine-biodiversity) (gated) | - |
| DeepForest-livestock | boxes | [weecology/deepforest-livestock](https://huggingface.co/weecology/deepforest-livestock) | MIT |
| DroneMegaDetector | boxes (person, animal, vehicle; animal scored) | [GitHub release v1.1](https://github.com/ConservationDronesAI/DroneMegaDetector/releases) | MIT |
| OWL-C / OWL-D | points | [Zenodo 20802844](https://zenodo.org/records/20802844), code at [microsoft/MegaDetector-Overhead](https://github.com/microsoft/MegaDetector-Overhead) | CC BY-NC-SA 4.0 (weights) |

Planned: CountGD (points, text prompt "animal"), HerdNet, and the YOLO and Grounding DINO
baselines from the DroneMegaDetector paper once their weights are released.

## Fine-tuned results

The official, zero-shot and cross-geometry fine-tuning tasks above will be filled in once the
packaged AnimalBoxes, AnimalPoints and AnimalPolygons releases exist.
