#!/bin/bash
#SBATCH --job-name=ma_eval_owl
#SBATCH --output=/home/b.weinstein/logs/%x_%A_%a.out
#SBATCH --error=/home/b.weinstein/logs/%x_%A_%a.err
#SBATCH --array=0-1
#SBATCH --time=08:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --partition=hpg-turin
#SBATCH --gpus=1
# Zero-shot OWL point models from microsoft/MegaDetector-Overhead. Needs a checkout of that
# repo (OWL_REPO) and OWL-C.pth / OWL-D.pth from Zenodo 20802844 in WEIGHTS_DIR. OWL-D
# (3.5 GB, DINOv3 ViT-H+) needs a GPU.
set -euo pipefail
source "${MA_REPO:-/blue/ewhite/b.weinstein/src/MillionAnimals}/existing_models/slurm/_common.sh"
OWL_REPO=${OWL_REPO:-/blue/ewhite/b.weinstein/src/MegaDetector-Overhead}

MODELS=(owl-c owl-d)
CKPTS=(OWL-C.pth OWL-D.pth)
i=$SLURM_ARRAY_TASK_ID

python existing_models/owl/predict.py \
  --owl-repo "$OWL_REPO" \
  --model "${MODELS[$i]}" \
  --checkpoint "$WEIGHTS_DIR/${CKPTS[$i]}" \
  --device cuda \
  --annotations "$ANNOTATIONS" \
  --split "$SPLIT" \
  --output-dir "existing_models/owl/outputs/${MODELS[$i]}/$SPLIT"
