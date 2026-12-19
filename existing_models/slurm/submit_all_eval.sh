#!/usr/bin/env bash
# Submit every zero-shot evaluation for the MillionAnimals leaderboard and append one job
# ledger entry per job (MillionTrees CLAUDE.md section 1).
#
#   bash existing_models/slurm/submit_all_eval.sh            # submit
#   bash existing_models/slurm/submit_all_eval.sh --dry-run  # print what would be submitted
#
# When the jobs finish, rebuild the tables with: python scripts/make_benchmark_table.py
set -euo pipefail

cd "${MA_REPO:-/blue/ewhite/b.weinstein/src/MillionAnimals}"
LEDGER="${LEDGER:-/home/b.weinstein/logs/job_ledger.md}"
SPLIT="${MA_SPLIT:-lila-airborne-v0}"
DRY_RUN=0
[ "${1:-}" = "--dry-run" ] && DRY_RUN=1

submit() {  # submit <why> <next> <sbatch script>
  local why="$1" next="$2" script="$3"
  if [ "$DRY_RUN" -eq 1 ]; then
    echo "DRY-RUN: sbatch $script  # $why"
    return
  fi
  local jid
  jid=$(sbatch --parsable "$script")
  echo "submitted $jid: $script"
  {
    printf '\n## %s — %s — %s\n' "$jid" "$(date '+%Y-%m-%d %H:%M')" "$(basename "$script")"
    printf 'Why: %s\n' "$why"
    printf 'Next: %s\n' "$next"
  } >> "$LEDGER"
}

submit "MillionAnimals $SPLIT leaderboard: DeepForest bird, marine and livestock release weights, zero-shot." \
       "results -> existing_models/deepforest/outputs/{bird,marine,livestock}/$SPLIT/; then scripts/make_benchmark_table.py." \
       existing_models/slurm/eval_deepforest.sbatch
submit "MillionAnimals $SPLIT leaderboard: DroneMegaDetector RF-DETR Medium v1.1, zero-shot, tiled at 1280 px." \
       "results -> existing_models/dronemegadetector/outputs/$SPLIT/; then scripts/make_benchmark_table.py." \
       existing_models/slurm/eval_dronemegadetector.sbatch
submit "MillionAnimals $SPLIT leaderboard: OWL-C and OWL-D point models (MegaDetector-Overhead), zero-shot." \
       "results -> existing_models/owl/outputs/{owl-c,owl-d}/$SPLIT/; then scripts/make_benchmark_table.py." \
       existing_models/slurm/eval_owl.sbatch
