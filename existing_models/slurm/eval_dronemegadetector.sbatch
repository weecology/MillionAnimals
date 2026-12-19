#!/bin/bash
#SBATCH --job-name=ma_eval_dronemegadetector
#SBATCH --output=/home/b.weinstein/logs/%x_%j.out
#SBATCH --error=/home/b.weinstein/logs/%x_%j.err
#SBATCH --time=06:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --partition=hpg-turin
#SBATCH --gpus=1
# Zero-shot DroneMegaDetector (RF-DETR Medium, 1280 px, tiled). Weights:
# https://github.com/ConservationDronesAI/DroneMegaDetector/releases/download/v1.1/DroneMegaDetector_RFDETRMedium_2026.10.04.pth
set -euo pipefail
source "${MA_REPO:-/blue/ewhite/b.weinstein/src/MillionAnimals}/existing_models/slurm/_common.sh"

python existing_models/dronemegadetector/predict.py \
  --weights "$WEIGHTS_DIR/DroneMegaDetector_RFDETRMedium_2026.10.04.pth" \
  --annotations "$ANNOTATIONS" \
  --split "$SPLIT" \
  --output-dir "existing_models/dronemegadetector/outputs/$SPLIT"
