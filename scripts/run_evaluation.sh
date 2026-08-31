#!/usr/bin/env zsh
set -euo pipefail
PYTHON="${PYTHON:-python3}"
rm -f runs/evaluation.db
printf '\n=== Adaptive strategy ===\n'
"$PYTHON" -m src.experiment --strategy adaptive --budget 5 --db runs/evaluation.db
printf '\n=== Random baseline ===\n'
"$PYTHON" -m src.experiment --strategy random --budget 5 --db runs/evaluation.db
printf '\nDatabase written to runs/evaluation.db\n'
