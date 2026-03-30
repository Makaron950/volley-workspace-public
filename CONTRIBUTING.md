# Contributing

## Working model

- keep `main` stable
- do active work on short-lived branches such as `codex/...` or feature branches
- open a pull request for non-trivial changes

## Local setup

```bash
make venv
source .venv/bin/activate
make install
```

## Before pushing

Run:

```bash
make test
make ci-local
```

At minimum:

- smoke tests must pass
- linter unit tests must pass
- generated files in `runtime/`, `outputs/`, and `data/generated/` should not be committed

## File placement

- new runtime state goes to `runtime/`
- generated exports go to `outputs/`
- tracked fixtures go to `data/fixtures/`
- architecture and process docs go to `docs/`
- sample layouts and templates go to `examples/`

## Style

- default to ASCII in source files
- prefer small, reviewable commits
- avoid hard-coded absolute local paths
- preserve the existing naming and import style unless a refactor is intentional
