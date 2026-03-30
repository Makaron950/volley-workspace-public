# Processor Runner

This module is the first runtime bridge between the existing local VSM logic and
the future Cloud Run Job.

## Local dry run

```bash
python -m player_clips_platform.processor.local_runner \
  --vsm "/path/to/session.vsm" \
  --video "/path/to/session.mp4" \
  --out "./outputs/out_platform_test" \
  --source-type match
```

This writes:

- `generate_clips.sh`
- `clip_manifest.csv`
- `session_manifest.json`
- `summary.json`

## Local session-folder run

```bash
python -m player_clips_platform.processor.local_runner \
  --session-dir "/path/to/session_folder" \
  --out "./outputs/out_platform_test" \
  --source-type training
```

Folder rules:

- exactly one `.vsm` or `.json`
- one source video, preferably with the same stem as the VSM

## Generate MP4 immediately

```bash
python -m player_clips_platform.processor.local_runner \
  --session-dir "/path/to/session_folder" \
  --out "./outputs/out_platform_test" \
  --source-type training \
  --run-ffmpeg \
  --force-regen
```
