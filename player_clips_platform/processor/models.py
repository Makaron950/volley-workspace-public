from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class SessionAssets:
    session_id: str
    source_type: str
    title: str
    session_date: str
    vsm_path: Path
    video_path: Path
    output_dir: Path
    team_filter: str | None = None
    source_video_drive_id: str = ""
    source_vsm_drive_id: str = ""


@dataclass(frozen=True)
class ProcessingConfig:
    attacks_target: int = 15
    serves_target: int = 20
    attack_pre: float = 3.0
    attack_post: float = 5.0
    serve_pre: float = 3.0
    serve_post: float = 5.0
    time_offset_s: float = 0.0
    time_field_mode: str = "auto"
    random_seed: int = 7
    include_serves: bool = True
    burn_score_overlay: bool = True
    execute_ffmpeg: bool = False
    force_regen: bool = False
    ffmpeg_workers: int = 2


@dataclass
class ProcessingResult:
    session_id: str
    output_dir: Path
    clips_dir: Path
    script_path: Path
    manifest_csv_path: Path
    manifest_json_path: Path
    summary_path: Path
    clip_count: int
    generated_clip_count: int
    failed_clip_count: int
    warnings: list[str] = field(default_factory=list)
