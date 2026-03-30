# Volley Workspace

Volleyball analytics workspace for live dashboards, VSM tooling, local clip generation,
and the first production-oriented player clips runtime.

## Scope

This repository currently contains four main areas:

- live analysis apps: `v_asist.py`, `v_compare.py`, `start6.py`
- VSM and clip tooling: `vsm_linter.py`, `vsm_clips.py`, `tune_preparation_workbook.py`
- shared domain modules: `vasist_split/`, `player_clips_platform/`
- local development workflow: `scripts/`, `tests/`, `Makefile`, GitHub CI

## Quickstart

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[dev]'
```

## Daily commands

```bash
make help
make test
make ci-local
make run-live
make run-compare
```

Direct entrypoints:

```bash
./smoke_live.sh
./ci_local.sh
python -m unittest -q tests/test_vsm_linter.py
python -m player_clips_platform.processor.local_runner --help
python -m player_clips_platform.ingestion.local_inbox_runner --help
```

## Repository layout

- `docs/`: project docs, architecture notes, changelog, repo conventions
- `scripts/`: canonical local runners
- `tests/`: smoke and unit tests
- `data/fixtures/`: tracked lightweight fixtures for tests
- `data/generated/`: generated local workbooks, ignored by git
- `runtime/`: local cache and database state, ignored by git
- `outputs/`: generated exports and artifacts, ignored by git
- `examples/`: templates and sample dataset layouts

Detailed layout notes: `docs/repository-layout.md`

## Key files

- `v_asist.py`: main Streamlit live dashboard
- `v_compare.py`: comparison dashboard backed by SQLite in `runtime/db/`
- `vsm_clips.py`: local FFmpeg clip generation flow
- `vsm_linter.py`: VSM linting CLI and reusable rules engine
- `player_clips_platform/`: local processor and ingestion modules for the future cloud runtime

## Project standards

- use `.venv` as the default interpreter
- keep generated state in `runtime/` and `outputs/`, not in the repo root
- keep tracked test data in `data/fixtures/`
- run `make test` before pushing

## Local overrides

Machine-specific defaults are intentionally not committed to the repository.
Use environment variables when you want local prefilled paths in the apps:

- `VASIST_DEFAULT_VSM_PATH`: default VSM file for `v_asist.py`
- `VASIST_DEFAULT_SCOUT_DIR`: default scout directory for `v_asist.py`
- `VCOMPARE_DEFAULT_VSM_PATH`: default VSM file for `v_compare.py`
- `VCOMPARE_DEFAULT_SCOUT_DIR`: default scout directory for `v_compare.py`
- `START6_DEFAULT_VSM_PATHS`: newline-separated list of default files for `start6.py`
- `PREPARATION_WORKBOOK_PATH`: explicit workbook source for `tune_preparation_workbook.py`

## Additional docs

- `CONTRIBUTING.md`
- `docs/README-smoke.md`
- `docs/CHANGELOG-live.md`
- `docs/player_clips_platform_architecture.md`
