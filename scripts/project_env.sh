#!/usr/bin/env zsh
set -euo pipefail

SCRIPT_SOURCE="${(%):-%N}"
SCRIPT_DIR="${SCRIPT_SOURCE:A:h}"
PROJECT_ROOT="${SCRIPT_DIR:h}"

if [[ -x "$PROJECT_ROOT/.venv/bin/python" ]]; then
  PROJECT_PYTHON="$PROJECT_ROOT/.venv/bin/python"
elif [[ -x "$PROJECT_ROOT/bin/python3" ]]; then
  PROJECT_PYTHON="$PROJECT_ROOT/bin/python3"
else
  PROJECT_PYTHON="${PYTHON:-python3}"
fi

export PROJECT_ROOT
export PROJECT_PYTHON
export PYTHONPATH="$PROJECT_ROOT${PYTHONPATH:+:$PYTHONPATH}"
