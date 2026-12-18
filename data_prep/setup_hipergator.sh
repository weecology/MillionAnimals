#!/bin/bash
# Create the MillionAnimals data/source folders on HiPerGator and download open sources.
#
# Run on a login node (small files), or submit with sbatch for long downloads:
#   bash data_prep/setup_hipergator.sh
#   sbatch data_prep/setup_hipergator.sh
#
#SBATCH --job-name=ma_download
#SBATCH --account=ewhite
#SBATCH --qos=ewhite
#SBATCH --time=12:00:00
#SBATCH --mem=4GB
#SBATCH --cpus-per-task=1
#SBATCH --output=/blue/ewhite/b.weinstein/MillionAnimals/logs/download_%j.out
#SBATCH --error=/blue/ewhite/b.weinstein/MillionAnimals/logs/download_%j.err

set -euo pipefail

DATA_ROOT=${DATA_ROOT:-/blue/ewhite/b.weinstein/MillionAnimals}
SRC_DIR=${SRC_DIR:-/blue/ewhite/b.weinstein/src/MillionAnimals}
REPO_URL=${REPO_URL:-https://github.com/weecology/MillionAnimals.git}
BRANCH=${BRANCH:-main}

mkdir -p "$DATA_ROOT"/{raw,annotations,logs} "$(dirname "$SRC_DIR")"

if [ ! -d "$SRC_DIR/.git" ]; then
    git clone --branch "$BRANCH" "$REPO_URL" "$SRC_DIR"
else
    echo "Repo already at $SRC_DIR; leaving it as is (git pull yourself if needed)."
fi

cd "$SRC_DIR"
python3 data_prep/download_sources.py --data-root "$DATA_ROOT" "$@"
