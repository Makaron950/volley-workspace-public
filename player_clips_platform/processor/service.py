from __future__ import annotations

import concurrent.futures as cf
import hashlib
import json
import re
from datetime import date, datetime
from pathlib import Path
from typing import Any

import pandas as pd

from vsm_clips import (
    ROLE_BUCKETS,
    VIDEO_EXTENSIONS,
    _ensure_clip_generated,
    _sanitize,
    _to_number,
    build_attack_rows,
    build_script_and_manifest,
    build_serve_rows,
    parse_vsm_bytes,
)

from .models import ProcessingConfig, ProcessingResult, SessionAssets


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(text).strip().lower()).strip("_")


def derive_session_id(session_date: str, title: str) -> str:
    date_part = _slug(session_date) or "unknown_date"
    title_part = _slug(title) or "session"
    return f"sess_{date_part}_{title_part}"


def _guess_session_date(vsm_path: Path) -> str:
    try:
        dt = datetime.fromtimestamp(vsm_path.stat().st_mtime)
    except Exception:
        dt = datetime.combine(date.today(), datetime.min.time())
    return dt.date().isoformat()


def infer_session_assets(
    session_dir: str | Path,
    output_root: str | Path,
    source_type: str = "training",
    team_filter: str | None = None,
) -> SessionAssets:
    session_path = Path(session_dir).expanduser().resolve()
    if not session_path.exists() or not session_path.is_dir():
        raise FileNotFoundError(f"Session directory does not exist: {session_path}")

    vsm_files = sorted(list(session_path.glob("*.vsm")) + list(session_path.glob("*.json")))
    if not vsm_files:
        raise FileNotFoundError(f"No VSM/JSON file found in session directory: {session_path}")
    if len(vsm_files) > 1:
        raise ValueError(f"Expected exactly one VSM/JSON file in {session_path}, found {len(vsm_files)}")
    vsm_path = vsm_files[0]

    video_candidates = []
    for ext in VIDEO_EXTENSIONS:
        video_candidates.extend(sorted(session_path.glob(f"*{ext}")))
        video_candidates.extend(sorted(session_path.glob(f"*{ext.upper()}")))
    exact_stem = [p for p in video_candidates if p.stem == vsm_path.stem]
    if exact_stem:
        video_path = exact_stem[0]
    elif len(video_candidates) == 1:
        video_path = video_candidates[0]
    else:
        raise FileNotFoundError(
            f"Could not determine source video in {session_path}. "
            "Place one video file with the same stem as the VSM or keep exactly one video in the folder."
        )

    session_date = _guess_session_date(vsm_path)
    title = vsm_path.stem
    session_id = derive_session_id(session_date, title)
    output_dir = Path(output_root).expanduser().resolve() / session_id
    return SessionAssets(
        session_id=session_id,
        source_type=source_type,
        title=title,
        session_date=session_date,
        vsm_path=vsm_path,
        video_path=video_path,
        output_dir=output_dir,
        team_filter=team_filter,
    )


def _choose_team_filter(df: pd.DataFrame, requested_team: str | None) -> tuple[pd.DataFrame, str | None, list[str]]:
    warnings: list[str] = []
    if df.empty:
        return df, requested_team, warnings

    teams = [str(v).strip() for v in df["team_name"].dropna().tolist() if str(v).strip()]
    unique_teams = sorted(set(teams))
    if requested_team:
        filtered = df[df["team_name"].astype(str) == str(requested_team)].copy()
        if filtered.empty:
            raise ValueError(
                f"Requested team '{requested_team}' not found in VSM. Available teams: {', '.join(unique_teams) or 'none'}"
            )
        return filtered, requested_team, warnings

    if len(unique_teams) <= 1:
        return df.copy(), unique_teams[0] if unique_teams else None, warnings

    attack_scope = df[df["skill"].astype(str) == "A"].copy()
    scope = attack_scope if not attack_scope.empty else df
    counts = scope["team_name"].astype(str).value_counts()
    chosen_team = str(counts.index[0])
    warnings.append(
        "Brak jawnego filtra zespolu. Wybrano domyslnie zespol z najwieksza liczba akcji: "
        f"{chosen_team}."
    )
    return df[df["team_name"].astype(str) == chosen_team].copy(), chosen_team, warnings


def _prepare_base_df(df: pd.DataFrame, assets: SessionAssets) -> tuple[pd.DataFrame, str | None, list[str]]:
    if df.empty:
        return df, assets.team_filter, []

    base = df.copy()
    if "video_file" not in base.columns:
        base["video_file"] = ""
    mask = base["video_file"].isna() | (base["video_file"].astype(str).str.strip() == "")
    if mask.any():
        base.loc[mask, "video_file"] = str(assets.video_path)

    filtered, team_filter, warnings = _choose_team_filter(base, assets.team_filter)
    return filtered, team_filter, warnings


def _collect_clip_rows(
    base: pd.DataFrame,
    assets: SessionAssets,
    config: ProcessingConfig,
) -> tuple[list[Any], list[str]]:
    clips = []
    warnings: list[str] = []

    for role_key in ROLE_BUCKETS:
        rows, role_warnings = build_attack_rows(
            base=base,
            role_key=role_key,
            attacks_target=config.attacks_target,
            attack_pre=config.attack_pre,
            attack_post=config.attack_post,
            time_offset_s=config.time_offset_s,
            videos_base_dir=str(assets.video_path.parent),
            random_seed=config.random_seed,
        )
        clips.extend(rows)
        warnings.extend(role_warnings)

    if config.include_serves:
        serve_rows, serve_warnings = build_serve_rows(
            base=base,
            serves_target=config.serves_target,
            serve_pre=config.serve_pre,
            serve_post=config.serve_post,
            time_offset_s=config.time_offset_s,
            videos_base_dir=str(assets.video_path.parent),
            random_seed=config.random_seed,
        )
        clips.extend(serve_rows)
        warnings.extend(serve_warnings)

    return clips, warnings


def _mode_or_empty(series: pd.Series) -> str:
    clean = series.dropna().astype(str).str.strip()
    clean = clean[clean != ""]
    if clean.empty:
        return ""
    return str(clean.mode().iloc[0])


def _build_session_block(
    all_df: pd.DataFrame,
    selected_df: pd.DataFrame,
    manifest_df: pd.DataFrame,
    assets: SessionAssets,
) -> dict[str, Any]:
    team_name = _mode_or_empty(selected_df["team_name"]) if "team_name" in selected_df else ""
    team_abbr = _mode_or_empty(selected_df["team_abbr"]) if "team_abbr" in selected_df else ""
    opponent_abbr = _mode_or_empty(selected_df["opp_abbr"]) if "opp_abbr" in selected_df else ""
    opponent_name = ""
    if opponent_abbr and "team_abbr" in all_df and "team_name" in all_df:
        opp_hits = all_df[all_df["team_abbr"].astype(str) == opponent_abbr]
        opponent_name = _mode_or_empty(opp_hits["team_name"]) if not opp_hits.empty else ""

    return {
        "session_id": assets.session_id,
        "source_type": assets.source_type,
        "title": assets.title,
        "session_date": assets.session_date,
        "team_name": team_name,
        "team_abbr": team_abbr,
        "opponent_name": opponent_name,
        "opponent_abbr": opponent_abbr,
        "status": "READY",
        "source_video_drive_id": assets.source_video_drive_id,
        "source_vsm_drive_id": assets.source_vsm_drive_id,
        "source_video_file": str(assets.video_path),
        "source_vsm_file": str(assets.vsm_path),
        "clip_count": int(len(manifest_df)),
        "generated_at": datetime.utcnow().isoformat(timespec="seconds") + "Z",
    }


def _player_id(player_name: str) -> str:
    return f"player_{_slug(player_name) or 'unknown'}"


def _clip_id(session_id: str, action_key: str, output_path: str) -> str:
    digest = hashlib.sha1(f"{session_id}|{action_key}|{output_path}".encode("utf-8")).hexdigest()[:12]
    return f"clip_{digest}"


def _to_native(value: Any) -> Any:
    if pd.isna(value):
        return None
    if hasattr(value, "item"):
        try:
            return value.item()
        except Exception:
            return value
    return value


def _build_clip_records(manifest_df: pd.DataFrame, assets: SessionAssets) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for row in manifest_df.to_dict(orient="records"):
        player_name = str(row.get("player") or "").strip()
        clip_output_path = Path(str(row.get("output_path") or "")).resolve()
        relative_output = clip_output_path.relative_to(assets.output_dir).as_posix()
        clip_id = _clip_id(assets.session_id, str(row.get("action_key") or ""), relative_output)
        start_s = _to_number(row.get("clip_start_s")) or 0.0
        end_s = _to_number(row.get("clip_end_s")) or 0.0
        records.append(
            {
                "clip_id": clip_id,
                "session_id": assets.session_id,
                "player_id": _player_id(player_name),
                "player_name": player_name,
                "team_name": str(row.get("team") or ""),
                "team_abbr": str(row.get("team_abbr") or ""),
                "opp_abbr": str(row.get("opp_abbr") or ""),
                "clip_type": str(row.get("clip_type") or ""),
                "skill": "S" if str(row.get("clip_type") or "") == "serve" else "A",
                "combination": str(row.get("combination") or ""),
                "label": str(row.get("label") or ""),
                "effect": str(row.get("effect") or ""),
                "set_number": int(row.get("set")) if row.get("set") is not None else None,
                "score_text": str(row.get("score_text") or ""),
                "clip_start_s": round(start_s, 3),
                "clip_end_s": round(end_s, 3),
                "duration_s": round(max(0.0, end_s - start_s), 3),
                "storage_path": relative_output,
                "action_key": str(row.get("action_key") or ""),
            }
        )
    return records


def _build_summary(manifest_df: pd.DataFrame, warnings: list[str], team_filter: str | None) -> dict[str, Any]:
    per_player: list[dict[str, Any]] = []
    if not manifest_df.empty:
        grouped = (
            manifest_df.groupby(["player", "clip_type", "label"], dropna=False)
            .size()
            .reset_index(name="clips")
            .sort_values(["player", "clip_type", "label"])
        )
        per_player = grouped.to_dict(orient="records")
    return {
        "team_filter": team_filter or "",
        "clip_count": int(len(manifest_df)),
        "warnings": warnings,
        "per_player": per_player,
    }


def process_local_session(
    assets: SessionAssets,
    config: ProcessingConfig | None = None,
) -> ProcessingResult:
    config = config or ProcessingConfig()
    assets.output_dir.mkdir(parents=True, exist_ok=True)
    clips_dir = assets.output_dir / "clips"
    clips_dir.mkdir(parents=True, exist_ok=True)

    parse_errors: list[str] = []
    df = parse_vsm_bytes(
        assets.vsm_path.read_bytes(),
        assets.vsm_path.name,
        time_field_mode=config.time_field_mode,
        on_error=parse_errors.append,
    )
    if df.empty:
        detail = parse_errors[-1] if parse_errors else "No playable actions found in VSM."
        raise ValueError(detail)

    base, resolved_team_filter, base_warnings = _prepare_base_df(df, assets)
    if base.empty:
        raise ValueError("No actions left after team filtering.")

    clips, clip_warnings = _collect_clip_rows(base, assets, config)
    if not clips:
        raise ValueError("No clips matched the processing rules for this session.")

    script_text, manifest_df = build_script_and_manifest(
        clips=clips,
        out_folder=str(clips_dir),
        burn_score_overlay=config.burn_score_overlay,
    )
    manifest_df = manifest_df.sort_values(["player", "clip_type", "label", "clip_start_s"]).reset_index(drop=True)

    script_path = assets.output_dir / "generate_clips.sh"
    script_path.write_text(script_text)

    manifest_csv_path = assets.output_dir / "clip_manifest.csv"
    manifest_df.to_csv(manifest_csv_path, index=False)

    clip_records = _build_clip_records(manifest_df, assets)
    session_block = _build_session_block(df, base, manifest_df, assets)
    manifest_payload = {
        "session": session_block,
        "clips": clip_records,
    }
    manifest_json_path = assets.output_dir / "session_manifest.json"
    manifest_json_path.write_text(json.dumps(manifest_payload, ensure_ascii=False, indent=2))

    warnings = [*base_warnings, *clip_warnings]
    summary_path = assets.output_dir / "summary.json"
    summary_path.write_text(
        json.dumps(_build_summary(manifest_df, warnings, resolved_team_filter), ensure_ascii=False, indent=2)
    )

    generated_clip_count = 0
    failed_clip_count = 0
    if config.execute_ffmpeg:
        rows = [row for _, row in manifest_df.iterrows()]
        with cf.ThreadPoolExecutor(max_workers=max(1, int(config.ffmpeg_workers))) as pool:
            futures = [
                pool.submit(
                    _ensure_clip_generated,
                    row,
                    str(assets.video_path.parent),
                    config.force_regen,
                    config.burn_score_overlay,
                )
                for row in rows
            ]
            for future in cf.as_completed(futures):
                ok, _, msg = future.result()
                if ok:
                    generated_clip_count += 1
                else:
                    failed_clip_count += 1
                    warnings.append(msg)

    return ProcessingResult(
        session_id=assets.session_id,
        output_dir=assets.output_dir,
        clips_dir=clips_dir,
        script_path=script_path,
        manifest_csv_path=manifest_csv_path,
        manifest_json_path=manifest_json_path,
        summary_path=summary_path,
        clip_count=int(len(manifest_df)),
        generated_clip_count=generated_clip_count,
        failed_clip_count=failed_clip_count,
        warnings=warnings,
    )
