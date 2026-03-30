#!/usr/bin/env zsh
set -euo pipefail

source "${0:A:h}/project_env.sh"
cd "$PROJECT_ROOT"

"$PROJECT_PYTHON" -m py_compile \
  "$PROJECT_ROOT/v_asist.py" \
  "$PROJECT_ROOT/tests/test_vasist_live_smoke.py" \
  "$PROJECT_ROOT"/vasist_split/*.py

"$PROJECT_ROOT/scripts/smoke_live.sh"
