# Player Clips Platform Runtime

This package contains executable code for the production-oriented version of the
player clips workflow.

Why this package exists separately from `platform/`:

- `platform/` stays as architecture and deployment documentation
- Python code lives here to avoid confusion with the standard library module `platform`

Current scope:

- local processor entrypoint for one `video + vsm` session
- reusable manifest generation logic for future Cloud Run Jobs

Primary entrypoint:

```bash
python -m player_clips_platform.processor.local_runner --help
```
