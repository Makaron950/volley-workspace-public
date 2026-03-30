from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

from .models import ProcessingConfig, SessionAssets
from .service import derive_session_id, infer_session_assets, process_local_session


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Local runner for one player-clips processing session."
    )
    parser.add_argument("--session-dir", help="Directory containing one VSM/JSON and matching video file.")
    parser.add_argument("--vsm", help="Path to a single VSM/JSON file.")
    parser.add_argument("--video", help="Path to a single source video file.")
    parser.add_argument("--out", required=True, help="Output root directory.")
    parser.add_argument("--source-type", choices=["training", "match"], default="training")
    parser.add_argument("--session-date", help="Override session date (YYYY-MM-DD).")
    parser.add_argument("--title", help="Override session title.")
    parser.add_argument("--team", help="Process only one team from the VSM.")
    parser.add_argument("--attacks-target", type=int, default=15)
    parser.add_argument("--serves-target", type=int, default=20)
    parser.add_argument("--attack-pre", type=float, default=3.0)
    parser.add_argument("--attack-post", type=float, default=5.0)
    parser.add_argument("--serve-pre", type=float, default=3.0)
    parser.add_argument("--serve-post", type=float, default=5.0)
    parser.add_argument("--time-offset-s", type=float, default=0.0)
    parser.add_argument("--time-field-mode", choices=["auto", "time", "originalTime"], default="auto")
    parser.add_argument("--random-seed", type=int, default=7)
    parser.add_argument("--ffmpeg-workers", type=int, default=2)
    parser.add_argument("--no-serves", action="store_true", help="Skip serve clip generation.")
    parser.add_argument("--run-ffmpeg", action="store_true", help="Generate MP4 clips immediately.")
    parser.add_argument("--force-regen", action="store_true", help="Overwrite already generated clips.")
    parser.add_argument(
        "--burn-score-overlay",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Burn score overlay into generated clips.",
    )
    return parser


def _assets_from_args(args: argparse.Namespace) -> SessionAssets:
    out_root = Path(args.out).expanduser().resolve()
    if args.session_dir:
        return infer_session_assets(
            session_dir=args.session_dir,
            output_root=out_root,
            source_type=args.source_type,
            team_filter=args.team,
        )

    if not args.vsm or not args.video:
        raise ValueError("Use --session-dir or provide both --vsm and --video.")

    vsm_path = Path(args.vsm).expanduser().resolve()
    video_path = Path(args.video).expanduser().resolve()
    session_date = args.session_date
    if not session_date:
        try:
            session_date = datetime.fromtimestamp(vsm_path.stat().st_mtime).date().isoformat()
        except Exception:
            session_date = "unknown-date"
    title = args.title or vsm_path.stem
    session_id = derive_session_id(session_date, title)
    return SessionAssets(
        session_id=session_id,
        source_type=args.source_type,
        title=title,
        session_date=session_date,
        vsm_path=vsm_path,
        video_path=video_path,
        output_dir=out_root / session_id,
        team_filter=args.team,
    )


def main() -> int:
    parser = _build_parser()
    args = parser.parse_args()
    assets = _assets_from_args(args)
    config = ProcessingConfig(
        attacks_target=args.attacks_target,
        serves_target=args.serves_target,
        attack_pre=args.attack_pre,
        attack_post=args.attack_post,
        serve_pre=args.serve_pre,
        serve_post=args.serve_post,
        time_offset_s=args.time_offset_s,
        time_field_mode=args.time_field_mode,
        random_seed=args.random_seed,
        include_serves=not args.no_serves,
        burn_score_overlay=bool(args.burn_score_overlay),
        execute_ffmpeg=bool(args.run_ffmpeg),
        force_regen=bool(args.force_regen),
        ffmpeg_workers=args.ffmpeg_workers,
    )
    result = process_local_session(assets, config=config)
    print(
        json.dumps(
            {
                "session_id": result.session_id,
                "output_dir": str(result.output_dir),
                "clips_dir": str(result.clips_dir),
                "script_path": str(result.script_path),
                "manifest_csv_path": str(result.manifest_csv_path),
                "manifest_json_path": str(result.manifest_json_path),
                "summary_path": str(result.summary_path),
                "clip_count": result.clip_count,
                "generated_clip_count": result.generated_clip_count,
                "failed_clip_count": result.failed_clip_count,
                "warnings": result.warnings,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
