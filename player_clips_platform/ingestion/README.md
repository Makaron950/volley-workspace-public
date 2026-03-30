# Ingestion Discovery

This module is a local stand-in for the future Drive watcher.

It scans an inbox directory where each subfolder is treated as one candidate
session and reports whether the folder is ready for processing.

## Example

```bash
python -m player_clips_platform.ingestion.local_inbox_runner \
  --inbox "/path/to/INBOX" \
  --out "./outputs/out_platform_test" \
  --source-type training
```

Expected folder shape:

- `INBOX/session_a/source_video.mp4`
- `INBOX/session_a/source_data.vsm`
