# Platform Starter

This directory is the starting point for the cloud version of the player clips workflow.

Planned modules:

- `contracts/`: shared file and API contracts
- `ingestion/`: Drive inbox watcher and session creation
- `processor/`: FFmpeg and VSM batch processing
- `portal/`: player-facing application
- `infra/`: deployment descriptors

Current scope:

- architecture and data contracts only

Next implementation step:

- executable runtime now starts in [player_clips_platform](../player_clips_platform)
- `platform/` remains documentation and contracts only
