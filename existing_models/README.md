# Existing models

Zero-shot evaluation of released airborne animal detectors on MillionAnimals evaluation sets.
This follows the `existing_models/` layout of MillionTrees.

| Folder | Model | Output |
|---|---|---|
| `deepforest/` | DeepForest bird, marine-biodiversity (gated) and livestock release weights | boxes |
| `dronemegadetector/` | DroneMegaDetector, RF-DETR Medium (Elchik et al. 2026) | boxes |
| `owl/` | OWL-C and OWL-D from microsoft/MegaDetector-Overhead (Chacón et al. 2026) | points |

Each `predict.py` only turns one image into detections. `common.py` does the rest for all of
them: it reads the ground truth, writes `predictions_<split>.csv`, scores it with
`millionanimals.evaluation` and writes `results_<split>.{json,txt}`. Pass
`--reuse-predictions` to rescore without running the model again.

## Run locally

```bash
pip install -e . deepforest rfdetr
python -m data_prep.eval_sets.lila_airborne --output-dir data/lila-airborne-v0
export PYTHONPATH=$PWD
python existing_models/deepforest/predict.py --model-name weecology/deepforest-bird \
  --annotations data/lila-airborne-v0/annotations.csv --split lila-airborne-v0 \
  --output-dir existing_models/deepforest/outputs/bird/lila-airborne-v0
python scripts/make_benchmark_table.py
```

OWL also needs a checkout of `microsoft/MegaDetector-Overhead` (`--owl-repo`) and its
dependencies (`opencv-python-headless scikit-image matplotlib hydra-core wandb ftfy regex
iopath termcolor`).

## Run on HiPerGator

`bash existing_models/slurm/submit_all_eval.sh` submits every model and writes a job ledger
entry for each job. Paths are set in `slurm/_common.sh` and can be overridden with `MA_*`
environment variables.

## Add a model

1. Add `existing_models/<model>/predict.py` that builds a `predict(image_path)` function
   returning `common.box_row(...)` or `common.point_row(...)` dicts, then calls `common.run`.
2. Add an sbatch script and a line in `slurm/submit_all_eval.sh`.
3. Add the run to `RUNS` in `scripts/make_benchmark_table.py`.
