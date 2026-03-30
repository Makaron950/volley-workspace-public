# Repository Layout

## Top-level conventions

- repo root: main entrypoints and core modules only
- `docs/`: human-facing documentation and architecture notes
- `scripts/`: stable local runners and automation entrypoints
- `tests/`: tracked automated tests
- `data/fixtures/`: tracked fixtures required by tests
- `data/generated/`: generated spreadsheets and local derived files
- `runtime/`: mutable local state such as cache and SQLite databases
- `outputs/`: exported clips, manifests, and ad hoc generated artifacts
- `examples/`: templates, sample datasets, and reference layouts

## Practical rules

- do not commit runtime databases
- do not commit generated exports
- avoid adding new files directly to the root unless they are true entrypoints
- prefer placing supporting documentation in `docs/`
- prefer placing sample data layouts in `examples/`

## Current entrypoints

- `v_asist.py`
- `v_compare.py`
- `vsm_clips.py`
- `vsm_linter.py`
- `tune_preparation_workbook.py`
- `player_clips_platform.processor.local_runner`
- `player_clips_platform.ingestion.local_inbox_runner`
