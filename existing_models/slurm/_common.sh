# Shared settings for the existing-model eval jobs. Override any of these with
# `sbatch --export=ALL,VAR=value ...`.
REPO=${MA_REPO:-/blue/ewhite/b.weinstein/src/MillionAnimals}
SPLIT=${MA_SPLIT:-lila-airborne-v0}
EVAL_DIR=${MA_EVAL_DIR:-/blue/ewhite/b.weinstein/MillionAnimals/eval/$SPLIT}
ANNOTATIONS=${MA_ANNOTATIONS:-$EVAL_DIR/annotations.csv}
WEIGHTS_DIR=${MA_WEIGHTS_DIR:-/blue/ewhite/b.weinstein/MillionAnimals/weights}
VENV=${MA_VENV:-$REPO/.venv}

source "$VENV/bin/activate"
export PYTHONPATH=$REPO
cd "$REPO"
[ -f "$ANNOTATIONS" ] || { echo "missing $ANNOTATIONS; build it with python -m data_prep.eval_sets.lila_airborne --output-dir $EVAL_DIR" >&2; exit 1; }
