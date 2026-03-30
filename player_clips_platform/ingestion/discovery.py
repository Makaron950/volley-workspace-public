from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path

from player_clips_platform.processor.service import infer_session_assets


@dataclass(frozen=True)
class InboxSessionCandidate:
    session_dir: str
    status: str
    session_id: str
    title: str
    session_date: str
    vsm_path: str
    video_path: str
    output_dir: str
    reason: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def discover_local_inbox(
    inbox_dir: str | Path,
    output_root: str | Path,
    source_type: str = "training",
    team_filter: str | None = None,
) -> list[InboxSessionCandidate]:
    inbox_path = Path(inbox_dir).expanduser().resolve()
    if not inbox_path.exists() or not inbox_path.is_dir():
        raise FileNotFoundError(f"Inbox directory does not exist: {inbox_path}")

    candidates: list[InboxSessionCandidate] = []
    for session_dir in sorted([p for p in inbox_path.iterdir() if p.is_dir()]):
        try:
            assets = infer_session_assets(
                session_dir=session_dir,
                output_root=output_root,
                source_type=source_type,
                team_filter=team_filter,
            )
            candidates.append(
                InboxSessionCandidate(
                    session_dir=str(session_dir),
                    status="READY",
                    session_id=assets.session_id,
                    title=assets.title,
                    session_date=assets.session_date,
                    vsm_path=str(assets.vsm_path),
                    video_path=str(assets.video_path),
                    output_dir=str(assets.output_dir),
                )
            )
        except Exception as exc:
            candidates.append(
                InboxSessionCandidate(
                    session_dir=str(session_dir),
                    status="SKIP",
                    session_id="",
                    title=session_dir.name,
                    session_date="",
                    vsm_path="",
                    video_path="",
                    output_dir="",
                    reason=str(exc),
                )
            )
    return candidates
