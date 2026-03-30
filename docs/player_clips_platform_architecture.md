# Player Clips Platform

## Goal

Build a production workflow that:

1. accepts `video + VSM` dropped into Google Drive,
2. generates player clips automatically,
3. stores finished clips in cloud storage,
4. exposes a secure player portal where each athlete sees only their own actions.

This design assumes the current local clip logic in [vsm_clips.py](../vsm_clips.py) remains the source of truth for parsing VSM and clip generation rules.

## Chosen Architecture

Use this split:

- Google Drive: coach inbox and archive
- Cloud Run service: ingestion API and player portal
- Cloud Run Jobs: FFmpeg batch processing
- Cloud Storage: final clips and derived manifests
- Firestore: session state, clip index, player access mapping

This is the preferred version because it separates:

- human workflow from heavy processing,
- metadata storage from binary storage,
- player-facing UI from FFmpeg execution.

## Why This Version

- Drive is convenient for uploads and staff workflow.
- Cloud Run Jobs are better for long FFmpeg batch work than a request/response web app.
- Cloud Storage is more reliable for serving many MP4 clips than Drive preview links.
- Firestore gives simple indexed lookup by player, date, session, skill, and combination.

## End-to-End Flow

```mermaid
flowchart LR
    A["Coach uploads video + VSM to Drive INBOX"] --> B["Ingestion service detects new session"]
    B --> C["Firestore session record created"]
    C --> D["Cloud Run Job starts processing"]
    D --> E["Processor downloads source video + VSM"]
    E --> F["Processor runs VSM parse + FFmpeg clip generation"]
    F --> G["Clips uploaded to Cloud Storage"]
    F --> H["Manifest JSON uploaded to Cloud Storage"]
    G --> I["Firestore clip index written"]
    H --> I
    I --> J["Player portal queries Firestore"]
    J --> K["Player streams own clips from Cloud Storage"]
```

## Components

### 1. Drive Inbox

Purpose:

- coach drops source files without touching cloud internals.

Recommended folder:

- `Shared Drive / Volleyball Clips / INBOX /`

Recommended session folder name:

- `2026-03-23_training_zaksa_block-defense`
- `2026-03-23_match_ked-gor`

Inside the session folder:

- `source_video.mp4`
- `source_data.vsm`
- optional `notes.txt`

Rules:

- one session folder = one processing job
- the job starts only when both video and VSM are present
- duplicate session names are blocked by a generated `session_id`

### 2. Ingestion Service

Runs as a lightweight Cloud Run service.

Responsibilities:

- polls or receives Drive change notifications,
- detects complete session folders,
- validates required files,
- creates `sessions/{session_id}` in Firestore,
- launches a Cloud Run Job for processing.

Idempotency rules:

- same Drive folder id always maps to the same `session_id`
- if session is already `PROCESSING` or `READY`, ingestion does not re-enqueue

### 3. Processing Job

Runs as a Cloud Run Job with FFmpeg available in the container.

Responsibilities:

- downloads source assets from Drive,
- parses VSM using the same rules as local tooling,
- generates clips per player,
- writes session manifest,
- uploads clips and manifest to Cloud Storage,
- writes clip records to Firestore.

Core inputs:

- Drive file id for video
- Drive file id for VSM
- processing profile

Core outputs:

- MP4 clips
- `session_manifest.json`
- clip index records

### 4. Cloud Storage

Purpose:

- durable storage for generated clips and manifests.

Bucket layout:

```text
gs://volleyball-player-clips/
  sessions/
    {session_id}/
      manifest.json
      clips/
        {player_id}/
          {clip_id}.mp4
```

Object naming rules:

- clip object path must be stable and deterministic
- prefer ids over human names in paths
- player name remains metadata, not primary key

### 5. Firestore

Purpose:

- fast portal queries
- workflow state
- player-to-account access mapping

Collections:

- `sessions`
- `clips`
- `players`
- `users`

Minimal collection design:

#### `sessions/{session_id}`

- `session_id`
- `source_type` = `training` or `match`
- `title`
- `session_date`
- `team_name`
- `team_abbr`
- `opponent_name`
- `opponent_abbr`
- `drive_folder_id`
- `source_video_drive_id`
- `source_vsm_drive_id`
- `status` = `UPLOADED | PROCESSING | READY | FAILED`
- `clip_count`
- `created_at`
- `updated_at`
- `error_message`

#### `clips/{clip_id}`

- `clip_id`
- `session_id`
- `player_id`
- `player_name`
- `team_name`
- `team_abbr`
- `opp_abbr`
- `clip_type`
- `skill`
- `combination`
- `label`
- `effect`
- `set_number`
- `score_text`
- `storage_path`
- `duration_s`
- `action_key`
- `source_video_time_s`
- `created_at`

#### `players/{player_id}`

- `player_id`
- `player_name`
- `team_name`
- `team_abbr`
- `aliases`
- `active`

#### `users/{user_id}`

- `google_email`
- `role` = `admin | coach | player`
- `player_ids`
- `active`

### 6. Player Portal

Runs as a separate Cloud Run service.

Responsibilities:

- Google login
- resolve user to player identity
- query Firestore for accessible clips
- generate signed clip URLs or proxy access
- provide player UI

Views:

- dashboard with latest sessions
- session detail
- clip list with filters
- clip player with next/previous navigation

Player filters:

- date
- session type
- skill
- combination
- set

## Security Model

Use Google Identity for login.

Rules:

- players do not access raw source videos by default
- players access only generated clips assigned to their `player_id`
- coaches/admins can access all sessions

Recommended serving model:

- player portal creates short-lived signed URLs to Cloud Storage
- raw bucket is not public

## Data Contracts

The processing job should emit one canonical manifest per session.

See:

- [clip_manifest.schema.json](../platform/contracts/clip_manifest.schema.json)
- [session_manifest.example.json](../platform/contracts/session_manifest.example.json)

## Operational Rules

### Matching logic

- one Drive folder = one session
- video and VSM are matched inside the same folder
- if multiple videos are present, session is marked `FAILED_REQUIRES_REVIEW`

### Retry logic

- ingestion retries on transient Drive errors
- processing retries on transient FFmpeg or upload failures
- processing is idempotent by `session_id`

### Failure handling

Failure states to store:

- `FAILED_MISSING_VIDEO`
- `FAILED_MISSING_VSM`
- `FAILED_PARSE_VSM`
- `FAILED_CLIP_GENERATION`
- `FAILED_UPLOAD`

### Auditability

Each clip should retain:

- `action_key`
- source session
- player
- combination
- score
- set number
- exact start/end seconds

## Recommended MVP Scope

Build in this order:

### Phase 1

- ingestion service
- processing job
- Cloud Storage uploads
- Firestore indexing
- admin-only session list

### Phase 2

- player login
- player dashboard
- clip filtering
- signed URL playback

### Phase 3

- coach notes on clips
- clip tags
- playlists
- favorites

## Folder and Repo Split

Recommended repo structure for the next implementation step:

```text
platform/
  contracts/
  docs/
  ingestion/
  processor/
  portal/
  infra/
```

Use shared Python models for:

- session payload
- processing request
- clip manifest

## Immediate Next Steps

1. create the processing manifest contract
2. define Firestore indexes and security assumptions
3. scaffold `ingestion`, `processor`, and `portal` services
4. adapt current `vsm_clips.py` logic into a reusable processing module
