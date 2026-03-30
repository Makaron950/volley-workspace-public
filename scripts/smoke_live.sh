#!/usr/bin/env zsh
set -euo pipefail

source "${0:A:h}/project_env.sh"
cd "$PROJECT_ROOT"

"$PROJECT_PYTHON" -m py_compile "$PROJECT_ROOT/tests/test_vasist_live_smoke.py"
"$PROJECT_PYTHON" -m unittest -q "$PROJECT_ROOT/tests/test_vasist_live_smoke.py"
