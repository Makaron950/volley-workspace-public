#!/usr/bin/env python3
"""Extract reception rows from a scouting export and optionally cut video clips."""

from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path
from typing import Any


SCOUT_RAW_COLUMNS = [
    "match_id",
    "set_no",
    "rally_no",
    "reception_id",
    "team",
    "player",
    "start_ms",
    "end_ms",
    "current_effect",
    "score_home",
    "score_away",
    "rotation",
]

MANIFEST_COLUMNS = [
    "match_id",
    "set_no",
    "rally_no",
    "reception_id",
    "video_path",
    "start_ms",
    "end_ms",
    "receiver_team",
    "receiver_player",
    "current_effect",
    "final_effect",
    "was_corrected",
    "score_home",
    "score_away",
    "rotation",
    "quality_flag",
]

DEFAULT_EVENT_PATTERNS = [
    "reception",
    "receive",
    "recv",
    "przyjecie",
    "przyjęcie",
]

DEFAULT_CLIP_TOTAL_MS = 5000
DEFAULT_CLIP_PRE_MS = 2000

VSM_TEAM_MARKERS = {
    "*": "home",
    "h": "home",
    "home": "home",
    "a": "away",
    "away": "away",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Wyciagnij przyjecia z eksportu scoutingu, zapisz kanoniczny scout_raw.csv "
            "i opcjonalnie potnij klipy wideo."
        )
    )
    parser.add_argument("--input", required=True, help="Sciezka do eksportu CSV lub TSV.")
    parser.add_argument(
        "--output-csv",
        required=True,
        help="Docelowy scout_raw.csv w kanonicznym formacie datasetu.",
    )
    parser.add_argument(
        "--match-id",
        help="Wymusza match_id dla wszystkich wierszy. Domyslnie bierze z kolumny albo nazwy pliku.",
    )
    parser.add_argument(
        "--manifest-parquet",
        help="Opcjonalny receptions.parquet do zapisu albo aktualizacji.",
    )
    parser.add_argument(
        "--append-manifest",
        action="store_true",
        help="Jesli receptions.parquet istnieje, dopisze nowe rekordy zamiast nadpisywac.",
    )
    parser.add_argument("--video", help="Pelne wideo meczu do wycinania klipow.")
    parser.add_argument(
        "--clips-dir",
        help="Folder docelowy na klipy przyjec. Wymaga --video.",
    )
    parser.add_argument(
        "--clip-pre-ms",
        type=int,
        default=None,
        help="Ile milisekund przed kontaktem zapisac w klipie. Domyslnie wynikajace z clip-total-ms.",
    )
    parser.add_argument(
        "--clip-post-ms",
        type=int,
        default=None,
        help="Ile milisekund po kontakcie zapisac w klipie. Domyslnie wynikajace z clip-total-ms.",
    )
    parser.add_argument(
        "--clip-total-ms",
        type=int,
        default=DEFAULT_CLIP_TOTAL_MS,
        help="Docelowa laczna dlugosc klipu. Domyslnie 5000 ms.",
    )
    parser.add_argument(
        "--time-field",
        choices=["auto", "time", "originalTime"],
        default="auto",
        help="Pole czasu z VSM. auto zachowuje sie jak w vsm_clips.py.",
    )
    parser.add_argument(
        "--time-offset-s",
        type=float,
        default=0.0,
        help="Reczna korekta czasu klipow w sekundach, gdy caly mecz jest stale przesuniety.",
    )
    parser.add_argument(
        "--time-unit",
        choices=["auto", "ms", "cs", "ds", "s"],
        default="auto",
        help="Jednostka czasu z VSM. auto probuje wykryc na podstawie danych i dlugosci wideo.",
    )
    parser.add_argument(
        "--event-column",
        default="event",
        help="Nazwa kolumny z typem akcji. Jesli jej brak, skrypt bierze wszystkie wiersze.",
    )
    parser.add_argument(
        "--event-patterns",
        default=",".join(DEFAULT_EVENT_PATTERNS),
        help="Lista wzorcow oznaczajacych przyjecie, rozdzielona przecinkami.",
    )
    parser.add_argument("--match-id-column", default="match_id")
    parser.add_argument("--set-column", default="set_no")
    parser.add_argument("--rally-column", default="rally_no")
    parser.add_argument("--reception-id-column", default="reception_id")
    parser.add_argument("--team-column", default="team")
    parser.add_argument("--player-column", default="player")
    parser.add_argument(
        "--time-column",
        default="start_ms",
        help="Kolumna z czasem kontaktu lub startem akcji w milisekundach.",
    )
    parser.add_argument(
        "--end-time-column",
        default="end_ms",
        help="Kolumna z koncem akcji w milisekundach. Jesli jej brak, uzyty zostanie time-column.",
    )
    parser.add_argument("--effect-column", default="current_effect")
    parser.add_argument("--score-home-column", default="score_home")
    parser.add_argument("--score-away-column", default="score_away")
    parser.add_argument("--rotation-column", default="rotation")
    return parser.parse_args()


def normalize_text(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).strip().lower()
    text = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in text if not unicodedata.combining(ch))


def parse_int(value: Any) -> int | None:
    if value is None:
        return None
    text = str(value).strip()
    if text == "":
        return None
    try:
        return int(float(text.replace(",", ".")))
    except ValueError:
        return None


def parse_float(value: Any) -> float | None:
    if value is None:
        return None
    text = str(value).strip()
    if text == "":
        return None
    try:
        return float(text.replace(",", "."))
    except ValueError:
        return None


def sniff_dialect(path: Path) -> csv.Dialect:
    sample = path.read_text(encoding="utf-8-sig", errors="replace")[:4096]
    try:
        return csv.Sniffer().sniff(sample, delimiters=",;\t|")
    except csv.Error:
        return csv.get_dialect("excel")


def read_rows(path: Path) -> list[dict[str, str]]:
    dialect = sniff_dialect(path)
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, dialect=dialect)
        return [dict(row) for row in reader]


def detect_input_type(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".vsm":
        return "vsm"
    return "table"


def _collect_raw_times(sets: list[dict[str, Any]], field: str) -> tuple[list[float], list[float], list[float]]:
    raw_vals: list[float] = []
    diffs: list[float] = []
    set_spans: list[float] = []

    for set_obj in sets:
        prev_val: float | None = None
        vals_set: list[float] = []
        for event in set_obj.get("events", []) or []:
            exchange = event.get("exchange", {}) or {}
            plays = exchange.get("plays", []) or event.get("plays", []) or []
            for play in plays:
                if not isinstance(play, dict):
                    continue
                val = parse_float(play.get(field))
                if val is None:
                    continue
                raw_vals.append(val)
                vals_set.append(val)
                if prev_val is not None and val >= prev_val:
                    diffs.append(val - prev_val)
                prev_val = val
        if vals_set:
            set_spans.append(max(vals_set) - min(vals_set))

    return raw_vals, diffs, set_spans


def _q(sorted_vals: list[float], q: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = int((len(sorted_vals) - 1) * q)
    return float(sorted_vals[idx])


def detect_time_field(sets: list[dict[str, Any]], mode: str) -> tuple[str, dict[str, Any]]:
    normalized_mode = str(mode or "auto").strip().lower()
    if normalized_mode in {"time", "originaltime"}:
        forced = "originalTime" if normalized_mode == "originaltime" else "time"
        return forced, {"mode": normalized_mode, "reason": "forced"}

    vals_t, _, _ = _collect_raw_times(sets, "time")
    vals_o, _, _ = _collect_raw_times(sets, "originalTime")
    if vals_t and not vals_o:
        return "time", {"mode": "auto", "reason": "only_time"}
    if vals_o and not vals_t:
        return "originalTime", {"mode": "auto", "reason": "only_originalTime"}
    if not vals_t and not vals_o:
        return "time", {"mode": "auto", "reason": "no_values"}

    t_min, t_max = min(vals_t), max(vals_t)
    o_min, o_max = min(vals_o), max(vals_o)
    span_t = t_max - t_min
    span_o = o_max - o_min
    if t_max < o_max:
        return "time", {"mode": "auto", "reason": "time_has_lower_max", "t_max": t_max, "o_max": o_max}
    if span_t > 0 and span_o > 0 and span_t <= span_o:
        return "time", {"mode": "auto", "reason": "time_not_worse_span", "span_t": span_t, "span_o": span_o}
    return "originalTime", {"mode": "auto", "reason": "fallback_originalTime", "t_max": t_max, "o_max": o_max}


def normalize_time_to_ms(value: Any, time_multiplier_ms: float) -> int | None:
    numeric = parse_float(value)
    if numeric is None:
        return None
    return int(round(numeric * float(time_multiplier_ms)))


def probe_video_duration_s(video_path: str | None) -> float | None:
    if not video_path:
        return None
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return None
    path = Path(video_path)
    if not path.exists():
        return None
    command = [
        ffprobe,
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(path),
    ]
    try:
        proc = subprocess.run(command, check=True, capture_output=True, text=True)
        return float(proc.stdout.strip())
    except (subprocess.SubprocessError, ValueError):
        return None


def detect_time_unit(
    sets: list[dict[str, Any]],
    time_field: str,
    mode: str = "auto",
    video_duration_s: float | None = None,
) -> tuple[float, str]:
    normalized_mode = str(mode or "auto").strip().lower()
    forced = {
        "ms": (1.0, "ms"),
        "cs": (10.0, "cs"),
        "ds": (100.0, "ds"),
        "s": (1000.0, "s"),
    }
    if normalized_mode in forced:
        return forced[normalized_mode]

    raw_vals, diffs, set_spans = _collect_raw_times(sets, time_field)

    if not raw_vals:
        return 1.0, "ms"

    diffs_pos = sorted([d for d in diffs if d > 0])
    raw_sorted = sorted(raw_vals)
    med_diff = _q(diffs_pos, 0.50) if diffs_pos else 0.0
    p95_diff = _q(diffs_pos, 0.95) if diffs_pos else 0.0
    max_raw = raw_sorted[-1]
    span_sorted = sorted([s for s in set_spans if s > 0])
    med_set_span_raw = _q(span_sorted, 0.50) if span_sorted else 0.0

    candidates = [
        (1.0, "ms"),
        (10.0, "cs"),
        (100.0, "ds"),
        (1000.0, "s"),
    ]
    best_score = -10**9
    best = (1.0, "ms")

    for mult, label in candidates:
        med_ms = med_diff * mult
        p95_ms = p95_diff * mult
        max_ms = max_raw * mult
        set_span_ms = med_set_span_raw * mult
        score = 0.0

        if 100 <= med_ms <= 10000:
            score += 25
        else:
            score -= min(abs(med_ms - 1500) / 100.0, 40)

        if 500 <= p95_ms <= 30000:
            score += 12
        else:
            score -= min(abs(p95_ms - 6000) / 250.0, 20)

        if 10 * 60 * 1000 <= max_ms <= 4 * 60 * 60 * 1000:
            score += 20
        else:
            score -= min(abs(max_ms - 90 * 60 * 1000) / (5 * 60 * 1000), 20)

        if 5 * 60 * 1000 <= set_span_ms <= 60 * 60 * 1000:
            score += 8
        else:
            score -= min(abs(set_span_ms - 25 * 60 * 1000) / (2 * 60 * 1000), 10)

        if label == "ms":
            score += 2

        if video_duration_s and video_duration_s > 0:
            duration_gap_s = abs(max_ms / 1000.0 - video_duration_s)
            if duration_gap_s <= 10:
                score += 60
            elif duration_gap_s <= 60:
                score += 35
            elif duration_gap_s <= 300:
                score += 10
            else:
                score -= min(duration_gap_s / 120.0, 25)

        if score > best_score:
            best_score = score
            best = (mult, label)

    return best


def row_get(row: dict[str, Any], column: str) -> Any:
    if column in row:
        return row[column]
    normalized = {normalize_text(key): value for key, value in row.items()}
    return normalized.get(normalize_text(column))


def matches_reception(row: dict[str, Any], event_column: str, patterns: list[str]) -> bool:
    event_value = row_get(row, event_column)
    if event_value in (None, ""):
        return True
    normalized_event = normalize_text(event_value)
    return any(pattern in normalized_event for pattern in patterns)


def build_reception_id(match_id: str, set_no: int | None, row_index: int) -> str:
    if set_no is None:
        return f"{match_id}_R{row_index:04d}"
    return f"{match_id}_S{set_no}_R{row_index:04d}"


def sanitize_filename(value: str) -> str:
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", value)
    return safe.strip("_") or "clip"


def build_scout_row(row: dict[str, Any], args: argparse.Namespace, row_index: int) -> dict[str, Any]:
    match_id = (
        args.match_id
        or row_get(row, args.match_id_column)
        or Path(args.input).stem
    )
    set_no = parse_int(row_get(row, args.set_column))
    rally_no = parse_int(row_get(row, args.rally_column))
    start_ms = parse_int(row_get(row, args.time_column))
    end_ms = parse_int(row_get(row, args.end_time_column))
    if end_ms is None:
        end_ms = start_ms
    reception_id = row_get(row, args.reception_id_column) or build_reception_id(match_id, set_no, row_index)
    scout_row = {
        "match_id": str(match_id),
        "set_no": set_no,
        "rally_no": rally_no,
        "reception_id": str(reception_id),
        "team": row_get(row, args.team_column) or "",
        "player": parse_int(row_get(row, args.player_column)),
        "start_ms": start_ms,
        "end_ms": end_ms,
        "current_effect": row_get(row, args.effect_column) or "",
        "score_home": parse_int(row_get(row, args.score_home_column)),
        "score_away": parse_int(row_get(row, args.score_away_column)),
        "rotation": parse_int(row_get(row, args.rotation_column)),
    }
    return scout_row


def resolve_vsm_side(team_token: Any) -> str | None:
    normalized = normalize_text(team_token)
    return VSM_TEAM_MARKERS.get(normalized)


def resolve_vsm_team_code(team_meta: dict[str, Any], side: str | None) -> str:
    if not side:
        return ""
    team_info = team_meta.get(side, {})
    return (
        team_info.get("shortCode")
        or team_info.get("code")
        or team_info.get("name")
        or side
    )


def video_ref(play: dict[str, Any], event: dict[str, Any], set_obj: dict[str, Any]) -> tuple[str | None, int | None, int | None]:
    raw_video = (
        play.get("video")
        or play.get("videoRef")
        or play.get("video_ref")
        or {}
    )
    file_name = (
        raw_video.get("file")
        or raw_video.get("name")
        or raw_video.get("path")
        or ((event.get("video") or {}).get("file"))
        or ((event.get("video") or {}).get("name"))
        or ((set_obj.get("video") or {}).get("file"))
        or None
    )
    start_ms = (
        raw_video.get("startMs")
        or raw_video.get("tsStart")
        or raw_video.get("start")
        or ((raw_video.get("start") or {}).get("ms") if isinstance(raw_video.get("start"), dict) else None)
        or ((event.get("video") or {}).get("startMs"))
        or None
    )
    end_ms = (
        raw_video.get("endMs")
        or raw_video.get("tsEnd")
        or raw_video.get("end")
        or ((raw_video.get("end") or {}).get("ms") if isinstance(raw_video.get("end"), dict) else None)
        or ((event.get("video") or {}).get("endMs"))
        or None
    )
    return file_name, parse_int(start_ms), parse_int(end_ms)


def extract_vsm_receptions(path: Path, args: argparse.Namespace) -> tuple[list[dict[str, Any]], str | None, int]:
    data = json.loads(path.read_text(encoding="utf-8"))
    match_id = args.match_id or path.stem
    team_meta = data.get("team", {})
    vsm_video_path = data.get("scout", {}).get("video", {}).get("path")
    sets = data.get("scout", {}).get("sets", [])
    time_field_mode = getattr(args, "time_field", "auto")
    time_field_used, _ = detect_time_field(sets, time_field_mode)
    time_unit_mode = getattr(args, "time_unit", "auto")
    video_duration_s = probe_video_duration_s(vsm_video_path)
    time_multiplier_ms, _ = detect_time_unit(
        sets,
        time_field_used,
        mode=time_unit_mode,
        video_duration_s=video_duration_s,
    )
    fallback_field = "originalTime" if time_field_used == "time" else "time"
    time_offset_ms = int(round(float(getattr(args, "time_offset_s", 0.0)) * 1000.0))

    scout_rows: list[dict[str, Any]] = []
    total_plays = 0

    for set_index, set_data in enumerate(sets, start=1):
        rally_index = 0
        for event in set_data.get("events", []):
            exchange = event.get("exchange")
            if not exchange:
                continue

            plays = exchange.get("plays", [])
            if not plays:
                continue

            rally_index += 1
            total_plays += len(plays)
            lineup = event.get("lineup") or {}

            for play_index, play in enumerate(plays, start=1):
                if play.get("skill") != "R":
                    continue

                side = resolve_vsm_side(play.get("team"))
                team_code = resolve_vsm_team_code(team_meta, side)
                rotation = None
                if side:
                    rotation = parse_int((lineup.get(side) or {}).get("setterAt"))

                _, video_start_ms, _ = video_ref(play, event, set_data)
                play_time = video_start_ms
                if play_time is None:
                    play_time = normalize_time_to_ms(play.get(time_field_used), time_multiplier_ms)
                if play_time is None:
                    play_time = normalize_time_to_ms(play.get(fallback_field), time_multiplier_ms)
                if play_time is not None:
                    play_time += time_offset_ms

                player = parse_int(play.get("player"))
                player_label = f"{player:02d}" if player is not None else "00"
                reception_id = (
                    f"{match_id}_S{set_index:02d}_R{rally_index:03d}_{team_code}_{player_label}_{play_index:02d}"
                )

                scout_rows.append(
                    {
                        "match_id": str(match_id),
                        "set_no": set_index,
                        "rally_no": rally_index,
                        "reception_id": reception_id,
                        "team": team_code,
                        "player": player,
                        "start_ms": play_time,
                        "end_ms": play_time,
                        "current_effect": play.get("effect") or "",
                        "score_home": parse_int((event.get("score") or {}).get("home")),
                        "score_away": parse_int((event.get("score") or {}).get("away")),
                        "rotation": rotation,
                    }
                )

    return scout_rows, vsm_video_path, total_plays


def write_scout_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=SCOUT_RAW_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def format_seconds(milliseconds: int) -> str:
    return f"{milliseconds / 1000:.3f}"


def resolve_clip_window(args: argparse.Namespace) -> tuple[int, int, int]:
    total_ms = max(int(args.clip_total_ms or DEFAULT_CLIP_TOTAL_MS), 1)
    pre_ms = args.clip_pre_ms
    post_ms = args.clip_post_ms

    if pre_ms is None and post_ms is None:
        pre_ms = min(DEFAULT_CLIP_PRE_MS, total_ms)
        post_ms = max(total_ms - pre_ms, 0)
    elif pre_ms is None:
        post_ms = max(int(post_ms or 0), 0)
        pre_ms = max(total_ms - post_ms, 0)
    elif post_ms is None:
        pre_ms = max(int(pre_ms or 0), 0)
        post_ms = max(total_ms - pre_ms, 0)
    else:
        pre_ms = max(int(pre_ms), 0)
        post_ms = max(int(post_ms), 0)
        total_ms = pre_ms + post_ms

    return pre_ms, post_ms, total_ms


def extract_clip(video_path: Path, clip_path: Path, start_ms: int, end_ms: int) -> None:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("Nie znaleziono ffmpeg w PATH.")
    clip_path.parent.mkdir(parents=True, exist_ok=True)
    duration_ms = max(end_ms - start_ms, 1)
    command = [
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-ss",
        format_seconds(start_ms),
        "-i",
        str(video_path),
        "-t",
        format_seconds(duration_ms),
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "18",
        "-an",
        str(clip_path),
    ]
    subprocess.run(command, check=True)


def build_manifest_rows(
    scout_rows: list[dict[str, Any]],
    args: argparse.Namespace,
) -> list[dict[str, Any]]:
    manifest_rows: list[dict[str, Any]] = []
    clips_dir = Path(args.clips_dir) if args.clips_dir else None
    video_path = Path(args.video) if args.video else None
    clip_pre_ms, clip_post_ms, _ = resolve_clip_window(args)

    for row in scout_rows:
        clip_path_str = ""
        if clips_dir and video_path and row["start_ms"] is not None:
            clip_start = max(row["start_ms"] - clip_pre_ms, 0)
            clip_end = row["start_ms"] + clip_post_ms
            clip_name = sanitize_filename(row["reception_id"]) + ".mp4"
            full_clip_path = clips_dir / clip_name
            extract_clip(video_path, full_clip_path, clip_start, clip_end)
            clip_path_str = str(full_clip_path)

        manifest_rows.append(
            {
                "match_id": row["match_id"],
                "set_no": row["set_no"],
                "rally_no": row["rally_no"],
                "reception_id": row["reception_id"],
                "video_path": clip_path_str,
                "start_ms": row["start_ms"],
                "end_ms": row["end_ms"],
                "receiver_team": row["team"],
                "receiver_player": row["player"],
                "current_effect": row["current_effect"],
                "final_effect": None,
                "was_corrected": None,
                "score_home": row["score_home"],
                "score_away": row["score_away"],
                "rotation": row["rotation"],
                "quality_flag": None,
            }
        )
    return manifest_rows


def write_manifest(path: Path, rows: list[dict[str, Any]], append: bool) -> None:
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
    except ImportError as exc:
        raise RuntimeError("Do zapisu parquet potrzebny jest pyarrow.") from exc

    arrays = []
    schema_fields = [
        ("match_id", pa.string()),
        ("set_no", pa.int32()),
        ("rally_no", pa.int32()),
        ("reception_id", pa.string()),
        ("video_path", pa.string()),
        ("start_ms", pa.int32()),
        ("end_ms", pa.int32()),
        ("receiver_team", pa.string()),
        ("receiver_player", pa.int32()),
        ("current_effect", pa.string()),
        ("final_effect", pa.string()),
        ("was_corrected", pa.bool_()),
        ("score_home", pa.int32()),
        ("score_away", pa.int32()),
        ("rotation", pa.int32()),
        ("quality_flag", pa.string()),
    ]
    schema = pa.schema(schema_fields)
    for column_name, column_type in schema_fields:
        arrays.append(pa.array([row.get(column_name) for row in rows], type=column_type))
    table = pa.Table.from_arrays(arrays, schema=schema)

    if append and path.exists():
        existing = pq.read_table(path)
        table = pa.concat_tables([existing, table], promote_options="default")

    path.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(table, path)


def main() -> int:
    args = parse_args()
    input_path = Path(args.input)
    output_csv = Path(args.output_csv)

    if not input_path.exists():
        print(f"Brak pliku wejscia: {input_path}", file=sys.stderr)
        return 1

    input_type = detect_input_type(input_path)
    source_video_path: str | None = None

    if input_type == "vsm":
        scout_rows, source_video_path, input_rows = extract_vsm_receptions(input_path, args)
    else:
        rows = read_rows(input_path)
        patterns = [normalize_text(item) for item in args.event_patterns.split(",") if item.strip()]
        filtered = [row for row in rows if matches_reception(row, args.event_column, patterns)]
        scout_rows = [
            build_scout_row(row, args, index)
            for index, row in enumerate(filtered, start=1)
        ]
        input_rows = len(rows)

    if args.clips_dir and not args.video and source_video_path:
        args.video = source_video_path

    if bool(args.video) != bool(args.clips_dir):
        print("--video i --clips-dir musza byc podane razem.", file=sys.stderr)
        return 1

    write_scout_csv(output_csv, scout_rows)

    if args.manifest_parquet:
        manifest_rows = build_manifest_rows(scout_rows, args)
        write_manifest(Path(args.manifest_parquet), manifest_rows, append=args.append_manifest)

    summary = {
        "input_rows": input_rows,
        "receptions_found": len(scout_rows),
        "output_csv": str(output_csv),
        "input_type": input_type,
    }
    if args.manifest_parquet:
        summary["manifest_parquet"] = args.manifest_parquet
    if args.video and args.clips_dir:
        summary["clips_dir"] = args.clips_dir
        _, _, clip_total_ms = resolve_clip_window(args)
        summary["clip_total_ms"] = clip_total_ms
    if source_video_path:
        summary["source_video_path"] = source_video_path
    print(json.dumps(summary, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
