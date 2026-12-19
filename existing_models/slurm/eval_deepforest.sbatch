#!/bin/bash
#SBATCH --job-name=ma_eval_deepforest
#SBATCH --output=/home/b.weinstein/logs/%x_%A_%a.out
#SBATCH --error=/home/b.weinstein/logs/%x_%A_%a.err
#SBATCH --array=0-2
#SBATCH --time=06:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --partition=hpg-turin
#SBATCH --gpus=1
# Zero-shot DeepForest release models, one per array task.
# deepforest-marine-biodiversity is gated: run `hf auth login` once with an account that
# has access, or set HF_TOKEN.
set -euo pipefail
source "${MA_REPO:-/blue/ewhite/b.weinstein/src/MillionAnimals}/existing_models/slurm/_common.sh"

MODELS=(weecology/deepforest-bird weecology/deepforest-marine-biodiversity weecology/deepforest-livestock)
NAMES=(bird marine livestock)
i=$SLURM_ARRAY_TASK_ID

python existing_models/deepforest/predict.py \
  --model-name "${MODELS[$i]}" \
  --annotations "$ANNOTATIONS" \
  --split "$SPLIT" \
  --output-dir "existing_models/deepforest/outputs/${NAMES[$i]}/$SPLIT"
