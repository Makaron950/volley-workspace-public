from __future__ import annotations

import concurrent.futures as cf
import json
import os
import re
import shlex
import shutil
import subprocess
from datetime import datetime
from time import perf_counter
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import pandas as pd
import streamlit as st
import streamlit.runtime as st_runtime

APP_DIR = Path(__file__).resolve().parent
OUTPUTS_DIR = Path(os.environ.get("VOLLEY_OUTPUTS_DIR") or (APP_DIR / "outputs"))
ROLE_CLIPS_DIR = OUTPUTS_DIR / "out_role_clips"


# Wymagane reguly od trenera
ROLE_COMBOS = {
    "przyjmujacy": {"X5", "V5", "XP", "XB"},
    "srodkowy": {"XC", "X1", "X2", "X7"},
    "atakujacy": {"X6", "V6", "X8", "V8", "X5", "V5"},
}

ROLE_BUCKETS = {
    "przyjmujacy": [
        ("pos.4", {"X5", "V5"}),
        ("pipe", {"XP", "XB"}),
    ],
    "srodkowy": [
        ("attack MB", {"XC", "X1", "X2", "X7"}),
    ],
    "atakujacy": [
        ("pos.4", {"X5", "V5"}),
        ("pos.2", {"X6", "V6"}),
        ("pos.1", {"X8", "V8"}),
    ],
}

COMBO_LABELS = {
    "X5": "pos.4",
    "V5": "pos.4",
    "X6": "pos.2",
    "V6": "pos.2",
    "X8": "pos.1",
    "V8": "pos.1",
    "XC": "attack MB",
    "X1": "attack MB",
    "X2": "attack MB",
    "X7": "attack MB",
    "XP": "pipe",
    "XB": "pipe",
}

KNOWN_COMBOS = set().union(*ROLE_COMBOS.values())

ATTACK_SKILL = "A"
SERVE_SKILL = "S"

DEFAULT_ATTACK_PRE = 3.0
DEFAULT_ATTACK_POST = 5.0
DEFAULT_SERVE_PRE = 3.0
DEFAULT_SERVE_POST = 5.0
DEFAULT_BURN_SCORE_OVERLAY = True

MIN_ATTACKS = 5
MAX_ATTACKS = 30
DEFAULT_ATTACK_TARGET = 15
DEFAULT_SERVE_TARGET = 20
VIDEO_EXTENSIONS = (".mp4", ".mov", ".mkv", ".m4v", ".avi")
QC_STATUS_OPTIONS = ("do_sprawdzenia", "trafiony", "nie_trafiony")
NORMALIZE_VF = (
    "scale=1280:720:force_original_aspect_ratio=decrease,"
    "pad=1280:720:(ow-iw)/2:(oh-ih)/2:black,"
    "fps=25,setsar=1,format=yuv420p"
)
OVERLAY_FONTFILE = "/System/Library/Fonts/Supplemental/Arial\\ Bold.ttf"

LIVE_EXPORT_PRESETS = {
    "Przyjmujacy pos.4 (X5+V5)": {"clip_type": "attack", "role": "przyjmujacy", "combos": ["X5", "V5"]},
    "Atakujacy pos.2 (X6+V6)": {"clip_type": "attack", "role": "atakujacy", "combos": ["X6", "V6"]},
    "Atakujacy pos.1 (X8+V8)": {"clip_type": "attack", "role": "atakujacy", "combos": ["X8", "V8"]},
    "Pipe (XP+XB)": {"clip_type": "attack", "role": "przyjmujacy", "combos": ["XP", "XB"]},
    "Srodkowy attack MB (X1+XC+X7+X2)": {"clip_type": "attack", "role": "srodkowy", "combos": ["X1", "XC", "X7", "X2"]},
    "Zagrywka service": {"clip_type": "serve", "role": "all", "combos": ["S"]},
}

RAW_BUCKET_HINTS = {
    "X5": "pos.4 (przyjmujacy/atakujacy)",
    "V5": "pos.4 (przyjmujacy/atakujacy)",
    "X6": "pos.2 (atakujacy)",
    "V6": "pos.2 (atakujacy)",
    "X8": "pos.1 (atakujacy)",
    "V8": "pos.1 (atakujacy)",
    "XP": "pipe (przyjmujacy)",
    "XB": "pipe (przyjmujacy)",
    "XC": "attack MB (srodkowy)",
    "X1": "attack MB (srodkowy)",
    "X2": "attack MB (srodkowy)",
    "X7": "attack MB (srodkowy)",
}


def _cache_data_if_streamlit(**kwargs):
    try:
        if st_runtime.exists():
            return st.cache_data(**kwargs)
    except Exception:
        pass

    def decorator(func):
        return func

    return decorator


@dataclass
class ClipRow:
    vsm_name: str
    role: str
    clip_type: str
    team: str
    team_abbr: str
    opp_abbr: str
    player: str
    player_number: str
    combo: str
    combo_label: str
    effect: str
    set_number: int | None
    score_team: int | None
    score_opp: int | None
    score_text: str
    exchange_id: str
    play_in_exchange: int | None
    action_time_ms: float | None
    action_key: str
    source_video: str
    clip_start: float
    clip_end: float
    output_path: str


def _to_number(value) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except Exception:
        return None


def _to_int(value) -> int | None:
    n = _to_number(value)
    if n is None:
        return None
    try:
        return int(n)
    except Exception:
        return None


def _score_before_rally(event: dict, exchange: dict) -> tuple[int | None, int | None]:
    score = (event.get("score") or {}) if isinstance(event, dict) else {}
    home = _to_int(score.get("home"))
    away = _to_int(score.get("away"))
    if home is None or away is None:
        return None, None

    point = str((exchange or {}).get("point") or "").strip().lower()
    if point in {"*", "h", "home"}:
        home = max(0, home - 1)
    elif point in {"a", "away"}:
        away = max(0, away - 1)
    return home, away


def _score_for_team(team_code: object, home_score: int | None, away_score: int | None) -> tuple[int | None, int | None]:
    code = str(team_code or "").strip().lower()
    if home_score is None or away_score is None:
        return None, None
    if code in {"*", "h", "home"}:
        return home_score, away_score
    if code in {"a", "away"}:
        return away_score, home_score
    return None, None


def _format_score_text(score_team: int | None, score_opp: int | None) -> str:
    if score_team is None or score_opp is None:
        return ""
    return f"{score_team}:{score_opp}"


def _fallback_team_abbr(name: object) -> str:
    txt = str(name or "").strip().upper()
    if not txt:
        return "TEAM"
    words = [w for w in re.split(r"[^A-Z0-9]+", txt) if w]
    if not words:
        return "TEAM"
    if len(words) >= 2:
        joined = "".join(w[:1] for w in words[:3])
        if len(joined) >= 3:
            return joined[:3]
    return re.sub(r"[^A-Z0-9]", "", words[0])[:3] or "TEAM"


def _team_abbr_for_side(data: dict, side: str, fallback_name: str) -> str:
    info = _get_in(data, ["team", side], default={}) or {}
    short = str(info.get("shortCode") or info.get("shortcode") or info.get("code") or "").strip().upper()
    if short:
        return short
    return _fallback_team_abbr(fallback_name)


def _format_overlay_score(team_abbr: str, score_text: str, opp_abbr: str, set_number: int | None) -> str:
    score = str(score_text or "").strip()
    if not score:
        return ""
    left = str(team_abbr or "TEAM").strip().upper() or "TEAM"
    right = str(opp_abbr or "OPP").strip().upper() or "OPP"
    set_part = f" SET {int(set_number)}" if set_number is not None else ""
    return f"{left} {score} {right}{set_part}"


def _normalize_time_to_ms(value, time_multiplier_ms: float) -> float | None:
    n = _to_number(value)
    if n is None:
        return None
    return n * float(time_multiplier_ms)


def _q(sorted_vals: list[float], q: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = int((len(sorted_vals) - 1) * q)
    return float(sorted_vals[idx])


def _collect_raw_times(sets: list[dict], field: str) -> tuple[list[float], list[float], list[float]]:
    raw_vals: list[float] = []
    diffs: list[float] = []
    set_spans: list[float] = []

    for set_obj in sets:
        prev_val: float | None = None
        vals_set: list[float] = []
        for event in (set_obj.get("events", []) or []):
            exchange = event.get("exchange", {}) or {}
            plays = exchange.get("plays", []) or event.get("plays", []) or []
            for play in plays:
                if not isinstance(play, dict):
                    continue
                val = _to_number(play.get(field))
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


def _detect_time_field(sets: list[dict], mode: str) -> tuple[str, dict]:
    """
    Wybiera pole czasu:
      - mode='auto' => heurystyka
      - mode='time' / 'originalTime' => wymuszenie
    """
    m = str(mode or "auto").strip().lower()
    if m in {"time", "originaltime"}:
        forced = "originalTime" if m == "originaltime" else "time"
        return forced, {"mode": m, "reason": "forced"}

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
    # W praktyce time bywa skorygowanym timeline do wideo.
    if t_max < o_max:
        return "time", {"mode": "auto", "reason": "time_has_lower_max", "t_max": t_max, "o_max": o_max}
    if span_t > 0 and span_o > 0 and span_t <= span_o:
        return "time", {"mode": "auto", "reason": "time_not_worse_span", "span_t": span_t, "span_o": span_o}
    return "originalTime", {"mode": "auto", "reason": "fallback_originalTime", "t_max": t_max, "o_max": o_max}


def _detect_time_unit(sets: list[dict], time_field: str) -> tuple[float, str]:
    """
    Zgadnij jednostke czasu z VSM:
      - ms  -> mnoznik 1
      - cs  -> mnoznik 10 (1/100 s)
      - s   -> mnoznik 1000
    """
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
        med_sec = med_diff * mult / 1000.0
        p95_sec = p95_diff * mult / 1000.0
        max_sec = max_raw * mult / 1000.0
        set_span_sec = med_set_span_raw * mult / 1000.0
        avg_interval_sec = max_sec / max(1.0, float(len(raw_vals)))

        score = 0
        # Dla akcji siatkarskich odstepy pomiedzy wpisami zwykle ~0.5-4s.
        if 0.5 <= med_sec <= 4.0:
            score += 4
        elif 0.2 <= med_sec <= 8.0:
            score += 2
        elif med_sec < 0.2:
            score -= 4

        if 1.0 <= p95_sec <= 20:
            score += 2
        elif 0.5 <= p95_sec <= 35:
            score += 1

        # Set zwykle trwa kilkanascie-kilkadziesiat minut (wideo).
        if 600 <= set_span_sec <= 3000:
            score += 4
        elif 300 <= set_span_sec <= 4200:
            score += 2

        # Match timeline powinien byc sensowny wzgledem liczby akcji.
        if 2.0 <= avg_interval_sec <= 20.0:
            score += 3
        elif 1.0 <= avg_interval_sec <= 30.0:
            score += 1
        elif avg_interval_sec < 1.0:
            score -= 2

        if 1800 <= max_sec <= 20000:
            score += 2
        elif max_sec < 600:
            score -= 2

        if score > best_score:
            best_score = score
            best = (mult, label)

    return best


def _sanitize(text: str) -> str:
    txt = str(text or "").strip()
    txt = re.sub(r"[^\w\-.]+", "_", txt, flags=re.UNICODE)
    return txt or "NA"


def _sanitize_filename(text: str) -> str:
    txt = str(text or "").strip()
    txt = re.sub(r'[\\/:*?"<>|]+', " ", txt)
    txt = re.sub(r"\s+", " ", txt, flags=re.UNICODE).strip()
    txt = txt.rstrip(".")
    return txt or "NA"


@_cache_data_if_streamlit(show_spinner=False)
def _read_binary_file(path_value: str, mtime_ns: int, size_bytes: int) -> bytes:
    del mtime_ns, size_bytes
    return Path(path_value).read_bytes()


def _load_video_preview_bytes(path_value: str, max_size_mb: float = 180.0) -> tuple[bytes | None, str]:
    p = Path(str(path_value or "").strip())
    if not p.exists():
        return None, "Brak pliku do podgladu."
    try:
        stat = p.stat()
    except Exception as exc:
        return None, f"Nie mozna odczytac pliku podgladu: {exc}"

    size_mb = stat.st_size / (1024.0 * 1024.0)
    if size_mb > float(max_size_mb):
        return None, f"Plik jest zbyt duzy do podgladu w aplikacji ({size_mb:.1f} MB)."

    try:
        return _read_binary_file(str(p), int(stat.st_mtime_ns), int(stat.st_size)), ""
    except Exception as exc:
        return None, f"Nie udalo sie wczytac pliku podgladu: {exc}"


def _open_path_in_system(path_value: str, reveal: bool = False) -> tuple[bool, str]:
    p = Path(str(path_value or "").strip()).expanduser()
    if not p.exists():
        return False, f"Nie istnieje plik: {p}"

    if shutil.which("open"):
        cmd = ["open", "-R", str(p)] if reveal else ["open", str(p)]
    elif shutil.which("xdg-open"):
        cmd = ["xdg-open", str(p.parent if reveal else p)]
    else:
        return False, "Brak polecenia systemowego do otwierania plikow."

    try:
        proc = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
    except Exception as exc:
        return False, f"Nie udalo sie otworzyc pliku: {exc}"

    if proc.returncode == 0:
        return True, "ok"
    return False, (proc.stderr or proc.stdout or "Nieznany blad otwierania pliku.").strip()[-1000:]


def _number_variants(raw_number: str) -> list[str]:
    s = str(raw_number or "").strip()
    if not s:
        return []
    digits = re.sub(r"[^0-9]", "", s)
    if not digits:
        return []
    try:
        n = int(digits)
    except Exception:
        n = None
    variants: list[str] = []
    for candidate in (
        digits,
        digits.lstrip("0") or "0",
        str(n) if n is not None else "",
        f"{n:02d}" if n is not None else "",
        f"{n:03d}" if n is not None else "",
    ):
        if candidate and candidate not in variants:
            variants.append(candidate)
    return variants


def _extract_player_no_from_code(code_val: object) -> str:
    code = str(code_val or "").strip()
    if not code:
        return ""
    # Bezpieczny fallback: tylko gdy kod faktycznie zaczyna sie od numeru zawodnika.
    m = re.match(r"^[aA\*\.]?(\d{1,3})(?=[A-Z#=+\-!/\.]|$)", code)
    if not m:
        return ""
    return str(int(m.group(1)))


def _extract_combo_token(*values: object) -> str | None:
    sorted_tokens = sorted(KNOWN_COMBOS, key=len, reverse=True)
    for v in values:
        if v is None:
            continue
        s = str(v).upper()
        parts = [p for p in re.split(r"[^A-Z0-9]+", s) if p]
        for part in parts:
            for tok in sorted_tokens:
                # Pozwala wykryc np. X5A / XP-L / X6_1 jako token bazowy.
                if part.startswith(tok):
                    return tok
        for tok in sorted_tokens:
            if tok in s:
                return tok
    return None


def _get_in(data: dict, path: Iterable[str], default=None):
    cur = data
    for key in path:
        if not isinstance(cur, dict):
            return default
        if key not in cur:
            return default
        cur = cur[key]
    return cur


def _emit_error(message: str, on_error=None) -> None:
    if callable(on_error):
        on_error(message)
        return
    try:
        st.error(message)
    except Exception:
        pass


def _build_roster_map(data: dict, side: str) -> dict[str, str]:
    roster = _get_in(data, ["team", side, "players"], default=[]) or []
    mapping: dict[str, str] = {}
    for p in roster:
        if not isinstance(p, dict):
            continue
        num = str(p.get("shirtNumber", "")).strip()
        first = str(p.get("firstName", "")).strip()
        last = str(p.get("lastName", "")).strip()
        full = (first + " " + last).strip()
        if num:
            for key in _number_variants(num):
                mapping[key] = full or num
    return mapping


def _video_ref(play: dict, event: dict, set_obj: dict) -> tuple[str | None, float | None, float | None]:
    raw_video = (
        _get_in(play, ["video"])
        or _get_in(play, ["videoRef"])
        or _get_in(play, ["video_ref"])
        or {}
    )
    file_name = (
        raw_video.get("file")
        or raw_video.get("name")
        or raw_video.get("path")
        or _get_in(event, ["video", "file"])
        or _get_in(event, ["video", "name"])
        or _get_in(set_obj, ["video", "file"])
        or None
    )
    start_ms = (
        raw_video.get("startMs")
        or raw_video.get("tsStart")
        or raw_video.get("start")
        or _get_in(raw_video, ["start", "ms"])
        or _get_in(event, ["video", "startMs"])
        or None
    )
    end_ms = (
        raw_video.get("endMs")
        or raw_video.get("tsEnd")
        or raw_video.get("end")
        or _get_in(raw_video, ["end", "ms"])
        or _get_in(event, ["video", "endMs"])
        or None
    )
    start_ms = _to_number(start_ms)
    end_ms = _to_number(end_ms)
    return file_name, start_ms, end_ms


def _find_video_for_vsm(vsm_name: str, videos_base_dir: str) -> str | None:
    if not str(videos_base_dir or "").strip():
        return None
    base = Path(videos_base_dir).expanduser()
    if not base.exists() or not base.is_dir():
        return None

    stem = Path(vsm_name).stem
    for ext in VIDEO_EXTENSIONS:
        candidate = base / f"{stem}{ext}"
        if candidate.exists() and candidate.is_file():
            return str(candidate)

    for p in base.iterdir():
        if not p.is_file():
            continue
        if p.suffix.lower() not in VIDEO_EXTENSIONS:
            continue
        if p.stem.lower() == stem.lower():
            return str(p)
    return None


def _stem_token(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(text or "").lower())


def _resolve_video_source(source_value: str, videos_base_dir: str, vsm_name: str = "") -> str:
    src_raw = str(source_value or "").strip().strip('"').strip("'")
    if src_raw.startswith("file://"):
        src_raw = src_raw[7:]
    src_posix = src_raw.replace("\\", "/")
    src_path = Path(src_posix).expanduser()
    if src_raw and src_path.exists() and src_path.is_file():
        return str(src_path)

    base = Path(videos_base_dir).expanduser() if str(videos_base_dir or "").strip() else None
    if base and base.exists() and base.is_dir():
        # 1) Relatywnie do katalogu video.
        if src_posix and not Path(src_posix).is_absolute():
            rel_candidate = (base / src_posix).expanduser()
            if rel_candidate.exists() and rel_candidate.is_file():
                return str(rel_candidate)
        # 2) Po samej nazwie pliku.
        name = Path(src_posix).name if src_posix else ""
        if name:
            by_name = (base / name).expanduser()
            if by_name.exists() and by_name.is_file():
                return str(by_name)
            stem = Path(name).stem
            for ext in VIDEO_EXTENSIONS:
                c = base / f"{stem}{ext}"
                if c.exists() and c.is_file():
                    return str(c)
            stem_norm = _stem_token(stem)
            if stem_norm:
                for p in base.iterdir():
                    if not p.is_file():
                        continue
                    if p.suffix.lower() not in VIDEO_EXTENSIONS:
                        continue
                    if _stem_token(p.stem) == stem_norm:
                        return str(p)
        # 3) Po nazwie VSM.
        if vsm_name:
            by_vsm = _find_video_for_vsm(vsm_name, str(base))
            if by_vsm:
                return by_vsm

    return src_raw


def apply_video_mapping_by_stem(df_in: pd.DataFrame, videos_base_dir: str) -> tuple[pd.DataFrame, list[str]]:
    notes: list[str] = []
    if df_in.empty:
        return df_in, notes

    if not str(videos_base_dir or "").strip():
        notes.append("Auto-dopasowanie wideo: podaj katalog z nagraniami.")
        return df_in, notes

    base = Path(videos_base_dir).expanduser()
    if not base.exists() or not base.is_dir():
        notes.append(f"Auto-dopasowanie wideo: katalog nie istnieje: {base}")
        return df_in, notes

    out = df_in.copy()
    vsm_names = sorted(out["vsm_name"].astype(str).unique().tolist())
    found = 0
    already_present = 0
    missing: list[str] = []

    for vsm_name in vsm_names:
        existing_vals = (
            out.loc[out["vsm_name"].astype(str) == vsm_name, "video_file"]
            .dropna()
            .astype(str)
            .str.strip()
        )
        has_existing = bool((existing_vals != "").any())
        video_path = _find_video_for_vsm(vsm_name, str(base))
        if video_path:
            out.loc[out["vsm_name"].astype(str) == vsm_name, "video_file"] = video_path
            found += 1
        elif has_existing:
            already_present += 1
        else:
            missing.append(vsm_name)

    notes.append(
        f"Auto-dopasowanie wideo: znaleziono po nazwie {found}/{len(vsm_names)}, "
        f"juz w VSM: {already_present}."
    )
    if missing:
        preview = ", ".join(missing[:6])
        suffix = "..." if len(missing) > 6 else ""
        notes.append(f"Brak dopasowanego wideo dla: {preview}{suffix}")
    return out, notes


def parse_vsm_bytes(
    raw_bytes: bytes,
    file_name: str,
    time_field_mode: str = "auto",
    on_error=None,
) -> pd.DataFrame:
    try:
        data = json.loads(raw_bytes.decode("utf-8"))
    except Exception:
        _emit_error(f"Nie moge odczytac pliku: {file_name}", on_error=on_error)
        return pd.DataFrame()

    sets = (
        _get_in(data, ["scout", "sets"])
        or _get_in(data, ["content", "scout", "sets"])
        or data.get("sets")
        or []
    )
    if not isinstance(sets, list) or not sets:
        return pd.DataFrame()
    time_field_used, time_field_meta = _detect_time_field(sets, time_field_mode)
    time_multiplier_ms, time_unit_label = _detect_time_unit(sets, time_field_used)

    home_name = (
        data.get("homeTeamName")
        or _get_in(data, ["team", "home", "name"])
        or _get_in(data, ["teams", "home", "name"])
        or "HOME"
    )
    away_name = (
        data.get("awayTeamName")
        or _get_in(data, ["team", "away", "name"])
        or _get_in(data, ["teams", "away", "name"])
        or "AWAY"
    )
    home_abbr = _team_abbr_for_side(data, "home", str(home_name))
    away_abbr = _team_abbr_for_side(data, "away", str(away_name))
    home_roster = _build_roster_map(data, "home")
    away_roster = _build_roster_map(data, "away")
    default_video_path = (
        _get_in(data, ["scout", "video", "path"])
        or _get_in(data, ["video", "path"])
        or _get_in(data, ["content", "scout", "video", "path"])
        or None
    )

    rows: list[dict] = []
    for set_idx, set_obj in enumerate(sets, start=1):
        if not isinstance(set_obj, dict):
            continue
        events = set_obj.get("events", []) or []
        for event in events:
            if not isinstance(event, dict):
                continue
            exchange = event.get("exchange", {}) or {}
            plays = exchange.get("plays", []) or event.get("plays", []) or []
            exchange_id = (
                event.get("_id")
                or exchange.get("_id")
                or exchange.get("id")
                or f"set{set_idx}_e{len(rows)}"
            )
            for play_idx, play in enumerate(plays, start=1):
                if not isinstance(play, dict):
                    continue
                team_code = play.get("team")
                if team_code == "*":
                    team_name = home_name
                    roster_map = home_roster
                    team_abbr = home_abbr
                    opp_abbr = away_abbr
                elif team_code == "a":
                    team_name = away_name
                    roster_map = away_roster
                    team_abbr = away_abbr
                    opp_abbr = home_abbr
                else:
                    team_name = str(play.get("team_name") or team_code or "TEAM")
                    roster_map = {}
                    team_abbr = _fallback_team_abbr(team_name)
                    opp_abbr = "OPP"

                player_no_raw = str(play.get("player")) if play.get("player") is not None else ""
                player_no_from_code = _extract_player_no_from_code(play.get("code"))
                player_no = player_no_raw or player_no_from_code
                player_no_norm = ""
                variants = _number_variants(player_no)
                if variants:
                    player_no_norm = variants[0]

                player_full = str(play.get("player_fullname") or "").strip()
                player_map_source = "play.player_fullname"
                if not player_full:
                    hit_name = ""
                    for key in variants:
                        hit_name = roster_map.get(key, "")
                        if hit_name:
                            break
                    if not hit_name and team_code not in ("*", "a"):
                        # Fallback gdy team nieoznaczony: sprawdz oba roster'y.
                        alt_names = []
                        for key in variants:
                            if key in home_roster:
                                alt_names.append(home_roster[key])
                            if key in away_roster and away_roster[key] not in alt_names:
                                alt_names.append(away_roster[key])
                        if len(alt_names) == 1:
                            hit_name = alt_names[0]
                    if hit_name:
                        player_full = hit_name
                        player_map_source = "roster"
                    else:
                        player_full = player_no_norm or player_no or "NA"
                        if player_no_from_code and not player_no_raw:
                            player_map_source = "code_number_fallback"
                        else:
                            player_map_source = "number_fallback"

                combo = _extract_combo_token(
                    play.get("combination"),
                    play.get("code"),
                    play.get("custom"),
                    play.get("attackType"),
                    play.get("playCode"),
                )
                video_file, video_start_ms, video_end_ms = _video_ref(play, event, set_obj)
                if not video_file and default_video_path:
                    video_file = default_video_path
                if video_start_ms is None:
                    video_start_ms = _normalize_time_to_ms(play.get(time_field_used), time_multiplier_ms)
                if video_start_ms is None:
                    fallback_field = "originalTime" if time_field_used == "time" else "time"
                    video_start_ms = _normalize_time_to_ms(play.get(fallback_field), time_multiplier_ms)
                if video_end_ms is None:
                    video_end_ms = _normalize_time_to_ms(play.get("endTime"), time_multiplier_ms)
                action_time_ms = video_start_ms if video_start_ms is not None else _normalize_time_to_ms(play.get(time_field_used), time_multiplier_ms)
                score_home, score_away = _score_before_rally(event, exchange)
                score_team, score_opp = _score_for_team(team_code, score_home, score_away)
                score_text = _format_score_text(score_team, score_opp)
                action_key = (
                    f"{file_name}|S{set_idx}|E{exchange_id}|P{play_idx}|"
                    f"{str(play.get('skill') or '').upper().strip()}|{player_no_norm or player_no}|"
                    f"{_extract_combo_token(play.get('combination'), play.get('code')) or ''}"
                )

                rows.append(
                    {
                        "vsm_name": file_name,
                        "setNumber": set_idx,
                        "exchange_id": str(exchange_id),
                        "play_in_exchange": play_idx,
                        "team_name": str(team_name),
                        "team_abbr": team_abbr,
                        "opp_abbr": opp_abbr,
                        "player_fullname": player_full,
                        "player_number": player_no_norm or player_no,
                        "player_map_source": player_map_source,
                        "skill": str(play.get("skill") or "").upper().strip(),
                        "effect": str(play.get("effect") or "").upper().strip(),
                        "combination": combo,
                        "score_team": score_team,
                        "score_opp": score_opp,
                        "score_text": score_text,
                        "video_file": video_file,
                        "video_start_ms": video_start_ms,
                        "video_end_ms": video_end_ms,
                        "action_time_ms": action_time_ms,
                        "action_key": action_key,
                        "time_unit_label": time_unit_label,
                        "time_multiplier_ms": time_multiplier_ms,
                        "time_field_used": time_field_used,
                        "time_field_reason": str(time_field_meta.get("reason", "")),
                        "raw_original_time": _to_number(play.get("originalTime")),
                        "raw_time": _to_number(play.get("time")),
                    }
                )

    df = pd.DataFrame(rows)
    if df.empty:
        return df
    for col in [
        "vsm_name",
        "setNumber",
        "exchange_id",
        "play_in_exchange",
        "team_name",
        "team_abbr",
        "opp_abbr",
        "player_fullname",
        "player_number",
        "player_map_source",
        "skill",
        "effect",
        "combination",
        "score_team",
        "score_opp",
        "score_text",
        "video_file",
        "video_start_ms",
        "video_end_ms",
        "action_time_ms",
        "action_key",
        "time_unit_label",
        "time_multiplier_ms",
        "time_field_used",
        "time_field_reason",
        "raw_original_time",
        "raw_time",
    ]:
        if col not in df.columns:
            df[col] = pd.NA
    return df


def build_raw_attack_counts(df_in: pd.DataFrame) -> pd.DataFrame:
    if df_in.empty:
        return pd.DataFrame()

    raw = df_in[
        (df_in["skill"] == ATTACK_SKILL)
        & (df_in["combination"].notna())
        & (df_in["combination"].isin(KNOWN_COMBOS))
    ].copy()
    if raw.empty:
        return pd.DataFrame()

    raw["bucket_hint"] = raw["combination"].astype(str).map(RAW_BUCKET_HINTS).fillna(
        raw["combination"].astype(str).map(COMBO_LABELS).fillna(raw["combination"].astype(str))
    )
    raw["combo_label"] = raw["combination"].astype(str).map(COMBO_LABELS).fillna(raw["combination"].astype(str))

    counts = (
        raw.groupby(
            ["team_name", "player_fullname", "player_number", "combination", "combo_label", "bucket_hint"],
            dropna=False,
        )
        .size()
        .reset_index(name="akcje")
        .sort_values(["akcje", "player_fullname", "combination"], ascending=[False, True, True])
        .reset_index(drop=True)
    )
    return counts


def limit_rows(df: pd.DataFrame, n_max: int, random_seed: int) -> pd.DataFrame:
    if df.empty:
        return df
    if len(df) > n_max:
        return df.sample(n=n_max, random_state=random_seed).sort_values(
            ["vsm_name", "setNumber", "exchange_id", "play_in_exchange"]
        )
    return df.sort_values(["vsm_name", "setNumber", "exchange_id", "play_in_exchange"])


def build_attack_rows(
    base: pd.DataFrame,
    role_key: str,
    attacks_target: int,
    attack_pre: float,
    attack_post: float,
    time_offset_s: float,
    videos_base_dir: str,
    random_seed: int,
) -> tuple[list[ClipRow], list[str]]:
    clips: list[ClipRow] = []
    warnings: list[str] = []
    role_title = {"przyjmujacy": "przyjmujacy", "srodkowy": "srodkowy", "atakujacy": "atakujacy"}[role_key]
    role_buckets = ROLE_BUCKETS[role_key]

    role_df_all = base[
        (base["skill"] == ATTACK_SKILL)
        & (base["combination"].isin(ROLE_COMBOS[role_key]))
    ].copy()
    if role_df_all.empty:
        warnings.append(f"[{role_title}] Brak atakow z wymaganych kombinacji.")
        return clips, warnings

    for bucket_label, bucket_combos in role_buckets:
        bucket_df = role_df_all[role_df_all["combination"].isin(bucket_combos)].copy()
        if bucket_df.empty:
            continue

        for (team, player), g in bucket_df.groupby(["team_name", "player_fullname"], dropna=False):
            g_limited = limit_rows(g, n_max=attacks_target, random_seed=random_seed)
            if len(g_limited) < MIN_ATTACKS:
                warnings.append(
                    f"[{role_title} {bucket_label}] Pomijam {team} / {player}: "
                    f"tylko {len(g_limited)} atakow (<{MIN_ATTACKS})."
                )
                continue

            for idx, row in g_limited.reset_index(drop=True).iterrows():
                src = str(row.get("video_file") or "").strip()
                start_ms = _to_number(row.get("video_start_ms"))
                end_ms = _to_number(row.get("video_end_ms"))
                if not src or start_ms is None:
                    continue
                src_path = _resolve_video_source(
                    source_value=src,
                    videos_base_dir=videos_base_dir,
                    vsm_name=str(row.get("vsm_name") or ""),
                )
                start_ref_s = start_ms / 1000.0 + float(time_offset_s)
                start_s = max(0.0, start_ref_s - attack_pre)
                if end_ms is None or end_ms <= start_ms:
                    end_s = start_s + attack_pre + attack_post
                else:
                    end_s = end_ms / 1000.0 + float(time_offset_s) + attack_post
                combo = str(row.get("combination") or "")
                combo_label = COMBO_LABELS.get(combo, combo)

                clips.append(
                    ClipRow(
                        vsm_name=str(row.get("vsm_name") or ""),
                        role=role_title,
                        clip_type="attack",
                        team=str(team),
                        team_abbr=str(row.get("team_abbr") or ""),
                        opp_abbr=str(row.get("opp_abbr") or ""),
                        player=str(player),
                        player_number=str(row.get("player_number") or ""),
                    combo=combo,
                    combo_label=combo_label,
                    effect=str(row.get("effect") or ""),
                    set_number=int(row["setNumber"]) if pd.notna(row["setNumber"]) else None,
                    score_team=_to_int(row.get("score_team")),
                    score_opp=_to_int(row.get("score_opp")),
                    score_text=str(row.get("score_text") or ""),
                    exchange_id=str(row.get("exchange_id") or ""),
                    play_in_exchange=int(row["play_in_exchange"]) if pd.notna(row.get("play_in_exchange")) else None,
                    action_time_ms=_to_number(row.get("action_time_ms")),
                    action_key=str(row.get("action_key") or ""),
                    source_video=src_path,
                        clip_start=float(start_s),
                        clip_end=float(end_s),
                        output_path=f"attacks/{role_title}/{_sanitize(player)}/{idx+1:03d}_{_sanitize(combo_label)}.mp4",
                    )
                )
    return clips, warnings


def build_serve_rows(
    base: pd.DataFrame,
    serves_target: int,
    serve_pre: float,
    serve_post: float,
    time_offset_s: float,
    videos_base_dir: str,
    random_seed: int,
) -> tuple[list[ClipRow], list[str]]:
    clips: list[ClipRow] = []
    warnings: list[str] = []
    srv = base[base["skill"] == SERVE_SKILL].copy()
    if srv.empty:
        warnings.append("Brak zagrywek w danych.")
        return clips, warnings

    for (team, player), g in srv.groupby(["team_name", "player_fullname"], dropna=False):
        g_limited = limit_rows(g, n_max=serves_target, random_seed=random_seed)
        if g_limited.empty:
            continue
        if len(g_limited) < serves_target:
            warnings.append(f"[zagrywka] {team} / {player}: tylko {len(g_limited)} zagrywek (<{serves_target}).")
        for idx, row in g_limited.reset_index(drop=True).iterrows():
            src = str(row.get("video_file") or "").strip()
            start_ms = _to_number(row.get("video_start_ms"))
            end_ms = _to_number(row.get("video_end_ms"))
            if not src or start_ms is None:
                continue
            src_path = _resolve_video_source(
                source_value=src,
                videos_base_dir=videos_base_dir,
                vsm_name=str(row.get("vsm_name") or ""),
            )
            start_ref_s = start_ms / 1000.0 + float(time_offset_s)
            start_s = max(0.0, start_ref_s - serve_pre)
            if end_ms is None or end_ms <= start_ms:
                end_s = start_s + serve_pre + serve_post
            else:
                end_s = end_ms / 1000.0 + float(time_offset_s) + serve_post

            clips.append(
                ClipRow(
                    vsm_name=str(row.get("vsm_name") or ""),
                    role="all",
                    clip_type="serve",
                    team=str(team),
                    team_abbr=str(row.get("team_abbr") or ""),
                    opp_abbr=str(row.get("opp_abbr") or ""),
                    player=str(player),
                    player_number=str(row.get("player_number") or ""),
                    combo="S",
                    combo_label="serve",
                    effect=str(row.get("effect") or ""),
                    set_number=int(row["setNumber"]) if pd.notna(row["setNumber"]) else None,
                    score_team=_to_int(row.get("score_team")),
                    score_opp=_to_int(row.get("score_opp")),
                    score_text=str(row.get("score_text") or ""),
                    exchange_id=str(row.get("exchange_id") or ""),
                    play_in_exchange=int(row["play_in_exchange"]) if pd.notna(row.get("play_in_exchange")) else None,
                    action_time_ms=_to_number(row.get("action_time_ms")),
                    action_key=str(row.get("action_key") or ""),
                    source_video=src_path,
                    clip_start=float(start_s),
                    clip_end=float(end_s),
                    output_path=f"serves/{_sanitize(player)}/{idx+1:03d}_serve.mp4",
                )
            )
    return clips, warnings


def build_script_and_manifest(
    clips: list[ClipRow],
    out_folder: str,
    burn_score_overlay: bool = False,
) -> tuple[str, pd.DataFrame]:
    lines = ["#!/usr/bin/env bash", "set -euo pipefail", f"mkdir -p \"{out_folder}\""]
    rows: list[dict] = []

    for row in clips:
        dst = f"{out_folder}/{row.output_path}"
        dst_dir = str(Path(dst).parent)
        lines.append(f"mkdir -p \"{dst_dir}\"")
        lines.append(
            f"# {row.action_key} | set={row.set_number} ex={row.exchange_id} play={row.play_in_exchange} "
            f"player={row.player} combo={row.combo} effect={row.effect} score={row.score_text or 'NA'}"
        )
        lines.append(
            _shell_join_cmd(
                _ffmpeg_extract_cmd(
                    row.source_video,
                    dst,
                    row.clip_start,
                    row.clip_end,
                    team_abbr=row.team_abbr,
                    score_text=row.score_text,
                    opp_abbr=row.opp_abbr,
                    set_number=row.set_number,
                    burn_score_overlay=burn_score_overlay,
                )
            )
        )
        rows.append(
            {
                "vsm_name": row.vsm_name,
                "role": row.role,
                "clip_type": row.clip_type,
                "team": row.team,
                "team_abbr": row.team_abbr,
                "opp_abbr": row.opp_abbr,
                "player": row.player,
                "player_number": row.player_number,
                "combination": row.combo,
                "label": row.combo_label,
                "effect": row.effect,
                "set": row.set_number,
                "score_team": row.score_team,
                "score_opp": row.score_opp,
                "score_text": row.score_text,
                "exchange_id": row.exchange_id,
                "play_in_exchange": row.play_in_exchange,
                "action_time_ms": row.action_time_ms,
                "action_time_s": round(row.action_time_ms / 1000.0, 3) if row.action_time_ms is not None else None,
                "action_key": row.action_key,
                "source_video": row.source_video,
                "clip_start_s": round(row.clip_start, 3),
                "clip_end_s": round(row.clip_end, 3),
                "output_path": dst,
            }
        )
    return "\n".join(lines) + "\n", pd.DataFrame(rows)


def _bash_single_quote(text: str) -> str:
    return "'" + str(text).replace("'", "'\"'\"'") + "'"


def _abs_path_str(path_value: str) -> str:
    p = Path(str(path_value or "").strip()).expanduser()
    if not p.is_absolute():
        p = Path.cwd() / p
    return str(p.resolve())


def _shell_join_cmd(cmd: list[str]) -> str:
    return " ".join(shlex.quote(str(part)) for part in cmd)


def _clip_duration_s(start_s: float, end_s: float) -> float:
    return max(0.05, float(end_s) - float(start_s))


def _escape_drawtext_text(text: str) -> str:
    out = str(text or "")
    out = out.replace("\\", r"\\")
    out = out.replace(":", r"\:")
    out = out.replace("'", r"\'")
    out = out.replace("%", r"\%")
    out = out.replace(",", r"\,")
    out = out.replace("[", r"\[")
    out = out.replace("]", r"\]")
    return out


def _build_clip_vf(
    team_abbr: str = "",
    score_text: str = "",
    opp_abbr: str = "",
    set_number: int | None = None,
    burn_score_overlay: bool = False,
) -> str:
    vf = NORMALIZE_VF
    score = str(score_text or "").strip()
    if not burn_score_overlay or not score:
        return vf

    team_txt = _escape_drawtext_text(str(team_abbr or "TEAM").strip().upper() or "TEAM")
    opp_txt = _escape_drawtext_text(str(opp_abbr or "OPP").strip().upper() or "OPP")
    score_txt = _escape_drawtext_text(score)
    set_txt = _escape_drawtext_text(f"SET {int(set_number)}" if set_number is not None else "SET")

    overlay_parts = [
        "drawbox=x=16:y=16:w=430:h=58:color=black@0.18:t=fill",
        "drawbox=x=20:y=20:w=88:h=50:color=0x17324d@0.94:t=fill",
        "drawbox=x=110:y=20:w=104:h=50:color=0x101418@0.88:t=fill",
        "drawbox=x=216:y=20:w=88:h=50:color=0x7a1f2b@0.94:t=fill",
        "drawbox=x=316:y=20:w=118:h=50:color=0xe0b11f@0.96:t=fill",
        (
            "drawtext="
            f"text='{team_txt}':"
            "x=34:y=31:"
            f"fontcolor=white:fontsize=26:fontfile={OVERLAY_FONTFILE}:"
            "shadowcolor=black@0.35:shadowx=1:shadowy=1"
        ),
        (
            "drawtext="
            f"text='{score_txt}':"
            "x=128:y=31:"
            f"fontcolor=white:fontsize=26:fontfile={OVERLAY_FONTFILE}:"
            "shadowcolor=black@0.35:shadowx=1:shadowy=1"
        ),
        (
            "drawtext="
            f"text='{opp_txt}':"
            "x=230:y=31:"
            f"fontcolor=white:fontsize=26:fontfile={OVERLAY_FONTFILE}:"
            "shadowcolor=black@0.35:shadowx=1:shadowy=1"
        ),
        (
            "drawtext="
            f"text='{set_txt}':"
            "x=334:y=33:"
            f"fontcolor=black:fontsize=22:fontfile={OVERLAY_FONTFILE}"
        ),
    ]
    return f"{vf}," + ",".join(overlay_parts)


def _ffmpeg_extract_cmd(
    src: str,
    dst: str,
    start_s: float,
    end_s: float,
    team_abbr: str = "",
    score_text: str = "",
    opp_abbr: str = "",
    set_number: int | None = None,
    burn_score_overlay: bool = False,
) -> list[str]:
    return [
        "ffmpeg",
        "-y",
        "-ss",
        f"{float(start_s):.3f}",
        "-t",
        f"{_clip_duration_s(start_s, end_s):.3f}",
        "-i",
        str(src),
        "-map",
        "0:v:0",
        "-map",
        "0:a?",
        "-sn",
        "-dn",
        "-vf",
        _build_clip_vf(
            team_abbr=team_abbr,
            score_text=score_text,
            opp_abbr=opp_abbr,
            set_number=set_number,
            burn_score_overlay=burn_score_overlay,
        ),
        "-fps_mode",
        "cfr",
        "-c:v",
        "libx264",
        "-crf",
        "20",
        "-preset",
        "veryfast",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-movflags",
        "+faststart",
        str(dst),
    ]


def _ffmpeg_concat_cmd(list_path: str, out_path: str) -> list[str]:
    return [
        "ffmpeg",
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(list_path),
        "-map",
        "0:v:0",
        "-map",
        "0:a?",
        "-c:v",
        "libx264",
        "-crf",
        "20",
        "-preset",
        "veryfast",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-movflags",
        "+faststart",
        str(out_path),
    ]


def _extract_round_tag(vsm_names: Iterable[object]) -> str:
    rounds: set[int] = set()
    for raw in vsm_names:
        txt = str(raw or "").upper()
        m = re.search(r"\b(\d{1,2})K\b", txt)
        if not m:
            continue
        try:
            rounds.add(int(m.group(1)))
        except Exception:
            continue
    if not rounds:
        return "K00"
    vals = sorted(rounds)
    if len(vals) == 1:
        return f"K{vals[0]:02d}"
    tag = "-".join(f"{v:02d}" for v in vals)
    if len(tag) > 20:
        return f"K{vals[0]:02d}-{vals[-1]:02d}"
    return f"K{tag}"


def _combo_export_label(clip_type: str, combos: Iterable[object], role: str = "") -> str:
    cset = {str(c or "").upper().strip() for c in combos if str(c or "").strip()}
    if str(clip_type).lower() == "serve":
        return "service"
    if not cset:
        return "attack"

    if cset.issubset({"X5", "V5"}):
        return "pos.4"
    if cset.issubset({"X6", "V6"}):
        return "pos.2"
    if cset.issubset({"X8", "V8"}):
        return "pos.1"
    if cset.issubset({"XP", "XB"}):
        return "pipe"
    if cset.issubset({"X1", "XC", "X7", "X2"}) or str(role).lower() == "srodkowy":
        return "attack MB"
    if len(cset) == 1:
        c = next(iter(cset))
        return COMBO_LABELS.get(c, c)
    return "attack"


def _build_export_basename(
    player_name: str,
    clip_type: str,
    role: str,
    combos: Iterable[object],
    vsm_names: Iterable[object],
    prefix: str = "",
) -> str:
    label = _combo_export_label(clip_type=clip_type, combos=combos, role=role)
    player_part = str(player_name or "").strip() or "ALL"
    if player_part.upper() == "ALL":
        player_part = "wszyscy"
    parts = [player_part, label]
    if str(prefix or "").strip():
        parts.insert(0, str(prefix).strip())
    return _sanitize_filename(" ".join(part for part in parts if str(part).strip()))


def build_concat_script(
    selected_df: pd.DataFrame,
    out_folder: str,
    merged_rel_path: str,
) -> tuple[str, str, str]:
    out_root = Path(_abs_path_str(out_folder))
    list_rel_path = f"concat_lists/{_sanitize(Path(merged_rel_path).stem)}.txt"
    list_abs_path = str((out_root / list_rel_path).resolve())
    merged_abs_path = str((out_root / merged_rel_path).resolve())
    merged_dir = str(Path(merged_abs_path).parent.resolve())
    list_dir = str(Path(list_abs_path).parent.resolve())

    lines = [
        "#!/usr/bin/env bash",
        "set -euo pipefail",
        f"mkdir -p \"{str(out_root)}\"",
        f"mkdir -p \"{list_dir}\"",
        f"mkdir -p \"{merged_dir}\"",
        f"cat > \"{list_abs_path}\" <<'EOF'",
    ]
    for p in selected_df["output_path"].astype(str).tolist():
        lines.append(f"file {_bash_single_quote(_abs_path_str(p))}")
    lines.extend(
        [
            "EOF",
            _shell_join_cmd(_ffmpeg_concat_cmd(list_abs_path, merged_abs_path)),
        ]
    )
    return "\n".join(lines) + "\n", list_abs_path, merged_abs_path


def _run_ffmpeg_cmd(cmd: list[str]) -> tuple[bool, str]:
    try:
        proc = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
    except FileNotFoundError:
        return False, "Nie znaleziono ffmpeg w PATH."
    except Exception as exc:
        return False, f"Blad uruchomienia ffmpeg: {exc}"
    if proc.returncode == 0:
        return True, (proc.stderr or proc.stdout or "").strip()[-600:]
    return False, (proc.stderr or proc.stdout or "").strip()[-3000:]


def _ensure_clip_generated(
    row: pd.Series,
    videos_base_dir: str,
    force_regen: bool = False,
    burn_score_overlay: bool = False,
) -> tuple[bool, str, str]:
    dst = str(row.get("output_path") or "").strip()
    src_raw = str(row.get("source_video") or "").strip()
    vsm_name = str(row.get("vsm_name") or "")
    src = _resolve_video_source(src_raw, videos_base_dir=videos_base_dir, vsm_name=vsm_name)

    if not dst:
        return False, "", "Brak output_path."
    if not src:
        return False, dst, "Brak source_video."

    dst_path = Path(_abs_path_str(dst))
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    if dst_path.exists() and not force_regen:
        return True, str(dst_path), "ok_exists"

    if not Path(src).exists():
        return False, str(dst_path), f"Nie istnieje source_video: {src}"

    start_s = _to_number(row.get("clip_start_s"))
    end_s = _to_number(row.get("clip_end_s"))
    if start_s is None or end_s is None or end_s <= start_s:
        return False, str(dst_path), f"Niepoprawny czas klipu: start={start_s} end={end_s}"

    ok, msg = _run_ffmpeg_cmd(
        _ffmpeg_extract_cmd(
            src,
            str(dst_path),
            float(start_s),
            float(end_s),
            team_abbr=str(row.get("team_abbr") or ""),
            score_text=str(row.get("score_text") or ""),
            opp_abbr=str(row.get("opp_abbr") or ""),
            set_number=_to_int(row.get("set")),
            burn_score_overlay=burn_score_overlay,
        )
    )
    return ok, str(dst_path), msg


def _concat_files_to_video(
    clip_paths: list[str],
    out_path: str,
    list_path: str,
) -> tuple[bool, str]:
    if not clip_paths:
        return False, "Brak klipow do scalenia."

    list_file = Path(_abs_path_str(list_path))
    list_file.parent.mkdir(parents=True, exist_ok=True)
    out_file = Path(_abs_path_str(out_path))
    out_file.parent.mkdir(parents=True, exist_ok=True)

    with list_file.open("w", encoding="utf-8") as f:
        for p in clip_paths:
            f.write(f"file {_bash_single_quote(_abs_path_str(p))}\n")

    ok_reencode, msg_reencode = _run_ffmpeg_cmd(_ffmpeg_concat_cmd(str(list_file), str(out_file)))
    if ok_reencode:
        return True, "concat_reencode"

    return False, f"concat_reencode:\n{msg_reencode}"


def _init_qc_store(action_keys: Iterable[str]) -> tuple[dict[str, str], dict[str, str]]:
    keys = [str(k) for k in action_keys if str(k).strip()]
    uniq_keys = sorted(set(keys))
    status_map = dict(st.session_state.get("qc_status_map", {}))
    note_map = dict(st.session_state.get("qc_note_map", {}))

    # Zachowuj tylko bieżące akcje.
    status_map = {k: status_map.get(k, "do_sprawdzenia") for k in uniq_keys}
    note_map = {k: note_map.get(k, "") for k in uniq_keys}

    for k, v in list(status_map.items()):
        if v not in QC_STATUS_OPTIONS:
            status_map[k] = "do_sprawdzenia"

    st.session_state["qc_status_map"] = status_map
    st.session_state["qc_note_map"] = note_map
    return status_map, note_map


def _with_qc_columns(df_in: pd.DataFrame) -> pd.DataFrame:
    out = df_in.copy()
    status_map = st.session_state.get("qc_status_map", {})
    note_map = st.session_state.get("qc_note_map", {})
    if "action_key" not in out.columns:
        out["action_key"] = ""
    out["qc_status"] = out["action_key"].astype(str).map(status_map).fillna("do_sprawdzenia")
    out["qc_note"] = out["action_key"].astype(str).map(note_map).fillna("")
    return out


def _save_qc_from_editor(edited_df: pd.DataFrame):
    status_map = dict(st.session_state.get("qc_status_map", {}))
    note_map = dict(st.session_state.get("qc_note_map", {}))
    if edited_df is None or edited_df.empty:
        st.session_state["qc_status_map"] = status_map
        st.session_state["qc_note_map"] = note_map
        return

    for _, row in edited_df.iterrows():
        key = str(row.get("action_key") or "").strip()
        if not key:
            continue
        status = str(row.get("qc_status") or "do_sprawdzenia").strip()
        if status not in QC_STATUS_OPTIONS:
            status = "do_sprawdzenia"
        note = str(row.get("qc_note") or "").strip()
        status_map[key] = status
        note_map[key] = note

    st.session_state["qc_status_map"] = status_map
    st.session_state["qc_note_map"] = note_map


def _sync_selectbox_key(key: str, options: list[str], fallback_index: int = 0):
    if not options:
        if key in st.session_state:
            del st.session_state[key]
        return
    idx = min(max(int(fallback_index), 0), len(options) - 1)
    cur = st.session_state.get(key)
    if cur not in options:
        st.session_state[key] = options[idx]


def _sync_multiselect_key(key: str, options: list[str], default_values: list[str] | None = None):
    opts = [str(o) for o in options]
    default_values = [str(v) for v in (default_values or [])]
    cur = st.session_state.get(key, [])
    if not isinstance(cur, list):
        cur = []
    valid_cur = [str(v) for v in cur if str(v) in opts]
    if valid_cur:
        st.session_state[key] = valid_cur
        return
    valid_default = [v for v in default_values if v in opts]
    st.session_state[key] = valid_default



def run_app() -> None:
    st.set_page_config(page_title="VSM Role Clip Generator", layout="wide")
    st.title("Generator klipow z VSM (ataki + zagrywki)")
    st.caption(
        "Reguly: przyjmujacy (X5/V5/XP/XB), srodkowi (XC/X1/X2/X7), atakujacy (X6/V6/X8/V8/X5/V5)."
    )

    source_mode = st.radio(
        "Zrodlo plikow VSM",
        options=["Upload plikow", "Katalog lokalny"],
        horizontal=True,
    )

    selected_inputs: list[tuple[str, bytes]] = []

    if source_mode == "Upload plikow":
        uploaded = st.file_uploader(
            "Wgraj pliki VSM",
            type=["vsm", "json"],
            accept_multiple_files=True,
        )
        for up in uploaded or []:
            selected_inputs.append((up.name, up.getvalue()))
    else:
        default_vsm_dir = str(Path.home() / "Desktop")
        vsm_dir = st.text_input("Katalog z plikami VSM", value=default_vsm_dir)
        vsm_dir_path = Path(vsm_dir).expanduser()
        candidates: list[Path] = []
        if vsm_dir_path.exists() and vsm_dir_path.is_dir():
            candidates = sorted(vsm_dir_path.glob("*.vsm")) + sorted(vsm_dir_path.glob("*.json"))
        candidate_names = [p.name for p in candidates]
        if not candidate_names:
            st.warning("Brak plikow .vsm/.json w podanym katalogu.")
        picked_names = st.multiselect("Wybierz pliki VSM", options=candidate_names, default=candidate_names)
        picked_set = set(picked_names)
        for p in candidates:
            if p.name in picked_set:
                try:
                    selected_inputs.append((p.name, p.read_bytes()))
                except Exception:
                    st.warning(f"Nie moge odczytac: {p}")

    videos_base = st.text_input(
        "Katalog z nagraniami video",
        value=str(Path.home() / "Desktop"),
    )
    auto_match_video_by_name = st.checkbox(
        "Auto-dopasowanie wideo po nazwie VSM (ten sam stem)",
        value=True,
    )

    c1, c2, c3 = st.columns(3)
    with c1:
        attack_target = st.slider(
            "Ataki na zawodnika (min 5, max 30)",
            min_value=MIN_ATTACKS,
            max_value=MAX_ATTACKS,
            value=DEFAULT_ATTACK_TARGET,
            step=1,
        )
    with c2:
        serve_target = st.number_input(
            "Zagrywki na zawodnika",
            min_value=1,
            max_value=60,
            value=DEFAULT_SERVE_TARGET,
            step=1,
        )
    with c3:
        seed = st.number_input("Seed", min_value=0, max_value=999999, value=42, step=1)

    c4, c5 = st.columns(2)
    with c4:
        attack_pre = st.number_input("Atak: sekundy przed", min_value=0.0, max_value=10.0, value=DEFAULT_ATTACK_PRE, step=0.5)
        attack_post = st.number_input("Atak: sekundy po", min_value=0.0, max_value=10.0, value=DEFAULT_ATTACK_POST, step=0.5)
    with c5:
        serve_pre = st.number_input("Zagrywka: sekundy przed", min_value=0.0, max_value=10.0, value=DEFAULT_SERVE_PRE, step=0.5)
        serve_post = st.number_input("Zagrywka: sekundy po", min_value=0.0, max_value=10.0, value=DEFAULT_SERVE_POST, step=0.5)

    time_field_choice = st.selectbox(
        "Pole czasu z VSM",
        options=["auto", "time", "originalTime"],
        index=0,
        help="auto zwykle wybiera 'time'. Przelacz na originalTime tylko gdy time nie trafia.",
    )

    time_offset_s = st.number_input(
        "Offset czasu klipow [s] (korekta + / - gdy nie trafia)",
        min_value=-3600.0,
        max_value=3600.0,
        value=0.0,
        step=0.5,
    )

    burn_score_overlay = st.checkbox(
        "Pokaz aktualny wynik na klipie",
        value=DEFAULT_BURN_SCORE_OVERLAY,
        help="Wypala wynik z VSM bezposrednio na obrazie kazdego klipu.",
    )

    if not selected_inputs:
        st.info("Dodaj przynajmniej jeden plik VSM.")
        st.stop()

    frames: list[pd.DataFrame] = []
    for file_name, raw_bytes in selected_inputs:
        df_one = parse_vsm_bytes(raw_bytes, file_name, time_field_mode=time_field_choice)
        if df_one.empty:
            st.warning(f"Brak akcji w pliku: {file_name}")
            continue
        frames.append(df_one)

    if not frames:
        st.error("Nie udalo sie odczytac akcji z podanych plikow.")
        st.stop()

    df_all = pd.concat(frames, ignore_index=True)
    if auto_match_video_by_name:
        df_all, mapping_notes = apply_video_mapping_by_stem(df_all, videos_base)
        for msg in mapping_notes:
            st.info(msg)

    if not df_all.empty:
        tmp = df_all.copy()
        tmp["delta_raw"] = pd.to_numeric(tmp["raw_original_time"], errors="coerce") - pd.to_numeric(tmp["raw_time"], errors="coerce")
        tmp["delta_s"] = tmp["delta_raw"] * pd.to_numeric(tmp["time_multiplier_ms"], errors="coerce") / 1000.0
        time_diag = (
            tmp.groupby("vsm_name", dropna=False)
            .agg(
                field_used=("time_field_used", "first"),
                field_reason=("time_field_reason", "first"),
                unit=("time_unit_label", "first"),
                multiplier_ms=("time_multiplier_ms", "first"),
                t_min_ms=("video_start_ms", "min"),
                t_max_ms=("video_start_ms", "max"),
                original_minus_time_s=("delta_s", "median"),
            )
            .reset_index()
        )
        time_diag["t_min_s"] = (time_diag["t_min_ms"] / 1000.0).round(3)
        time_diag["t_max_s"] = (time_diag["t_max_ms"] / 1000.0).round(3)
        time_diag["original_minus_time_s"] = time_diag["original_minus_time_s"].round(3)
        st.markdown("Detekcja czasu VSM:")
        st.dataframe(
            time_diag[
                [
                    "vsm_name",
                    "field_used",
                    "field_reason",
                    "unit",
                    "multiplier_ms",
                    "t_min_s",
                    "t_max_s",
                    "original_minus_time_s",
                ]
            ],
            width="stretch",
            hide_index=True,
        )
        st.caption("Jesli klipy sa stale za pozno o X sekund, ustaw offset czasu = -X.")

    df_all = df_all[
        df_all["video_file"].notna() & df_all["video_start_ms"].notna()
    ].copy()

    if df_all.empty:
        st.error("Brak akcji z referencja do wideo (video_file/video_start_ms).")
        st.stop()

    set_list = sorted([int(x) for x in df_all["setNumber"].dropna().unique().tolist()])
    team_list = sorted([str(x) for x in df_all["team_name"].dropna().unique().tolist()])

    if not team_list:
        st.error("Brak zespolow w danych po wstepnym parsowaniu VSM.")
        st.stop()

    with st.expander("Filtry danych", expanded=False):
        f1, f2 = st.columns(2)
        with f1:
            set_filter = st.multiselect("Sety", options=set_list, default=set_list)
        with f2:
            team_filter = st.selectbox(
                "Zespol (wymagany jeden)",
                options=team_list,
                index=0,
                help="Aplikacja wideo pracuje na jednym wybranym zespole (jak start6).",
            )

    scope = df_all.copy()
    if set_filter:
        scope = scope[scope["setNumber"].isin(set_filter)]
    else:
        scope = scope.iloc[0:0]
    scope = scope[scope["team_name"] == team_filter]

    st.write(f"Akcje po filtrach: {len(scope)}")

    with st.expander("Surowe liczniki atakow z VSM", expanded=True):
        raw_attack_counts = build_raw_attack_counts(scope)
        if raw_attack_counts.empty:
            st.info("Brak atakow z rozpoznanymi kombinacjami po aktualnych filtrach.")
        else:
            st.caption("To sa surowe liczby z VSM po filtrach zespol/sety, przed zasadami min 5 / max 30.")
            st.dataframe(raw_attack_counts, width="stretch", hide_index=True)

    with st.expander("Diagnostyka mapowania zawodnikow", expanded=False):
        if scope.empty:
            st.info("Brak akcji po filtrach.")
        else:
            map_stats = (
                scope.groupby("player_map_source", dropna=False)
                .size()
                .reset_index(name="akcje")
                .sort_values("akcje", ascending=False)
            )
            st.markdown("Zrodla mapowania:")
            st.dataframe(map_stats, width="stretch", hide_index=True)

            weak_map = scope[scope["player_map_source"].isin(["number_fallback", "code_number_fallback"])].copy()
            if weak_map.empty:
                st.success("Wszystkie akcje maja mapowanie na nazwisko z rosteru lub bezposrednio z VSM.")
            else:
                unresolved = (
                    weak_map.groupby(["team_name", "player_number", "player_fullname", "player_map_source"], dropna=False)
                    .size()
                    .reset_index(name="akcje")
                    .sort_values("akcje", ascending=False)
                )
                st.warning("Czesc akcji nadal mapuje sie fallbackiem numeru. Sprawdz tabele:")
                st.dataframe(unresolved, width="stretch", hide_index=True)

            st.markdown("Podglad akcji do kontroli (set/exchange/play):")
            preview_cols = [
                "vsm_name",
                "setNumber",
                "exchange_id",
                "play_in_exchange",
                "score_text",
                "team_name",
                "player_number",
                "player_fullname",
                "player_map_source",
                "skill",
                "effect",
                "combination",
                "action_time_ms",
            ]
            st.dataframe(
                scope[preview_cols].sort_values(["vsm_name", "setNumber", "exchange_id", "play_in_exchange"]).head(300),
                width="stretch",
                hide_index=True,
            )

    attacks_all: list[ClipRow] = []
    notes: list[str] = []
    for role_key in ("przyjmujacy", "srodkowy", "atakujacy"):
        rows, warnings_for_role = build_attack_rows(
            base=scope,
            role_key=role_key,
            attacks_target=int(attack_target),
            attack_pre=float(attack_pre),
            attack_post=float(attack_post),
            time_offset_s=float(time_offset_s),
            videos_base_dir=videos_base,
            random_seed=int(seed),
        )
        attacks_all.extend(rows)
        notes.extend(warnings_for_role)

    serves_all, warnings_serves = build_serve_rows(
        base=scope,
        serves_target=int(serve_target),
        serve_pre=float(serve_pre),
        serve_post=float(serve_post),
        time_offset_s=float(time_offset_s),
        videos_base_dir=videos_base,
        random_seed=int(seed),
    )
    notes.extend(warnings_serves)

    all_clips = attacks_all + serves_all
    if notes:
        for n in notes:
            st.warning(n)

    if not all_clips:
        st.error("Brak klipow do wygenerowania po wszystkich filtrach.")
        st.stop()

    script_text, manifest_df = build_script_and_manifest(
        all_clips,
        out_folder=str(ROLE_CLIPS_DIR),
        burn_score_overlay=bool(burn_score_overlay),
    )
    _init_qc_store(manifest_df.get("action_key", pd.Series(dtype=str)).astype(str).tolist())
    manifest_df = _with_qc_columns(manifest_df)

    st.subheader("Podsumowanie")
    sum_df = (
        manifest_df.groupby(["clip_type", "role", "team", "player"], dropna=False)
        .size()
        .reset_index(name="clips")
        .sort_values(["clip_type", "role", "team", "player"])
    )
    st.dataframe(sum_df, width="stretch", hide_index=True)
    st.write(f"Liczba klipow lacznie: {len(manifest_df)}")

    with st.expander("Scalanie atakow do 1 pliku", expanded=True):
        attacks_manifest = manifest_df[manifest_df["clip_type"] == "attack"].copy()
        if attacks_manifest.empty:
            st.info("Brak atakow do scalania.")
        else:
            team_options_merge = sorted(attacks_manifest["team"].dropna().astype(str).unique().tolist())
            if not team_options_merge:
                st.info("Brak zespolow ataku do scalania.")
            else:
                default_team_idx = 0
                if team_filter in team_options_merge:
                    default_team_idx = team_options_merge.index(team_filter)

                m1, m2, m3 = st.columns(3)
                with m1:
                    merge_team = st.selectbox(
                        "Zespol do scalenia",
                        options=team_options_merge,
                        index=default_team_idx,
                        key="merge_team",
                    )

                team_scope = attacks_manifest[attacks_manifest["team"] == merge_team].copy()
                player_options_merge = sorted(team_scope["player"].dropna().astype(str).unique().tolist())
                if not player_options_merge:
                    st.info("Brak zawodnikow atakujacych dla wybranego zespolu.")
                else:
                    with m2:
                        merge_player = st.selectbox(
                            "Zawodnik",
                            options=player_options_merge,
                            index=0,
                            key="merge_player",
                        )

                    player_scope = team_scope[team_scope["player"] == merge_player].copy()
                    combo_options_merge = sorted(player_scope["combination"].dropna().astype(str).unique().tolist())
                    default_combos = [c for c in ("X5", "V5") if c in combo_options_merge] or combo_options_merge
                    with m3:
                        merge_combos = st.multiselect(
                            "Kombinacje ataku",
                            options=combo_options_merge,
                            default=default_combos,
                            key="merge_combos",
                        )

                    if merge_combos:
                        merge_scope = player_scope[player_scope["combination"].isin(merge_combos)].copy()
                    else:
                        merge_scope = player_scope.copy()

                    merge_scope = merge_scope.sort_values(
                        ["vsm_name", "set", "exchange_id", "play_in_exchange", "clip_start_s"]
                    ).reset_index(drop=True)
                    if merge_scope.empty:
                        st.warning("Brak klipow dla wybranego zawodnika/kombinacji.")
                    else:
                        merge_scope["clip_duration_s"] = (
                            pd.to_numeric(merge_scope["clip_end_s"], errors="coerce")
                            - pd.to_numeric(merge_scope["clip_start_s"], errors="coerce")
                        ).round(3)
                        total_duration_s = float(merge_scope["clip_duration_s"].fillna(0.0).sum())
                        st.write(
                            f"Wybrane klipy: {len(merge_scope)} | laczny czas: {total_duration_s:.1f}s "
                            f"({total_duration_s/60.0:.1f} min)"
                        )
                        st.dataframe(
                            merge_scope[
                                [
                                    "vsm_name",
                                    "set",
                                    "exchange_id",
                                    "play_in_exchange",
                                    "player",
                                    "player_number",
                                    "combination",
                                    "effect",
                                    "score_text",
                                    "clip_start_s",
                                    "clip_end_s",
                                    "output_path",
                                ]
                            ],
                            width="stretch",
                            hide_index=True,
                        )

                        combos_for_name = merge_combos or merge_scope["combination"].dropna().astype(str).tolist()
                        default_merged_base = _build_export_basename(
                            player_name=merge_player,
                            clip_type="attack",
                            role=str(merge_scope["role"].iloc[0]) if "role" in merge_scope.columns and not merge_scope.empty else "",
                            combos=combos_for_name,
                            vsm_names=merge_scope["vsm_name"].astype(str).tolist(),
                            prefix="",
                        )
                        default_merged_name = f"{default_merged_base}.mp4"
                        merged_name_input = st.text_input(
                            "Nazwa scalonego pliku (.mp4)",
                            value=default_merged_name,
                            key="merged_name_input",
                        ).strip()
                        merged_stem = Path(merged_name_input or default_merged_name).stem.strip() or default_merged_base
                        merged_name = f"{_sanitize_filename(merged_stem)}.mp4"
                        merged_rel = f"merged/{merged_name}"

                        merge_script_text, concat_list_path, merged_output_path = build_concat_script(
                            selected_df=merge_scope,
                            out_folder=str(ROLE_CLIPS_DIR),
                            merged_rel_path=merged_rel,
                        )
                        st.download_button(
                            "Pobierz skrypt scalajacy 1 plik (.sh)",
                            data=merge_script_text.encode("utf-8"),
                            file_name="generate_merged_player_clip.sh",
                            mime="text/x-sh",
                        )
                        st.code("chmod +x generate_merged_player_clip.sh && ./generate_merged_player_clip.sh", language="bash")
                        st.caption(
                            f"Skrypt utworzy liste concat: {concat_list_path} i plik wynikowy: {merged_output_path}"
                        )

    with st.expander("Generowanie wideo bezposrednio w aplikacji (FFmpeg)", expanded=False):
        live_manifest = manifest_df.copy()
        if live_manifest.empty:
            st.info("Brak danych do generowania.")
        else:
            preset_options = ["(brak)"] + list(LIVE_EXPORT_PRESETS.keys())
            p1, p2 = st.columns([3, 1])
            with p1:
                preset_choice = st.selectbox(
                    "Preset szybkiego wyboru",
                    options=preset_options,
                    index=0,
                    key="live_preset_choice",
                    help="Ustawia typ akcji, role i kombinacje pod gotowy szablon.",
                )
            with p2:
                st.write("")
                st.write("")
                if st.button("Zastosuj preset", key="live_apply_preset") and preset_choice != "(brak)":
                    preset = LIVE_EXPORT_PRESETS[preset_choice]
                    st.session_state["live_clip_type"] = preset["clip_type"]
                    st.session_state["live_role"] = preset["role"]
                    st.session_state["live_combos"] = list(preset["combos"])

            teams_live = sorted(live_manifest["team"].dropna().astype(str).unique().tolist())
            if not teams_live:
                st.info("Brak zespolow w danych manifestu.")
            else:
                default_live_team_idx = teams_live.index(team_filter) if team_filter in teams_live else 0
                _sync_selectbox_key("live_team", teams_live, fallback_index=default_live_team_idx)
                g0, g1 = st.columns(2)
                with g0:
                    live_team = st.selectbox(
                        "Zespol",
                        options=teams_live,
                        key="live_team",
                    )
                with g1:
                    _sync_selectbox_key("live_clip_type", ["attack", "serve"], fallback_index=0)
                    live_clip_type = st.selectbox(
                        "Typ akcji",
                        options=["attack", "serve"],
                        key="live_clip_type",
                        format_func=lambda x: "Atak" if x == "attack" else "Zagrywka",
                    )

                team_live_scope = live_manifest[
                    (live_manifest["team"] == live_team) & (live_manifest["clip_type"] == live_clip_type)
                ].copy()
                if team_live_scope.empty:
                    st.warning("Brak akcji dla wybranego zespolu i typu akcji.")
                else:
                    if live_clip_type == "attack":
                        role_options = sorted(team_live_scope["role"].dropna().astype(str).unique().tolist())
                        if not role_options:
                            st.warning("Brak roli ataku w danych.")
                            role_live_scope = team_live_scope.iloc[0:0].copy()
                            live_role = ""
                        else:
                            current_role = str(st.session_state.get("live_role") or "")
                            if current_role in role_options:
                                default_role_idx = role_options.index(current_role)
                            elif "przyjmujacy" in role_options:
                                default_role_idx = role_options.index("przyjmujacy")
                            else:
                                default_role_idx = 0
                            _sync_selectbox_key("live_role", role_options, fallback_index=default_role_idx)
                            live_role = st.selectbox(
                                "Rola",
                                options=role_options,
                                key="live_role",
                                help="Np. przyjmujacy i kombinacje X5/V5.",
                            )
                            role_live_scope = team_live_scope[team_live_scope["role"] == live_role].copy()

                        combo_live_options = sorted(role_live_scope["combination"].dropna().astype(str).unique().tolist())
                        combo_state = st.session_state.get("live_combos", [])
                        combo_live_default = [c for c in combo_state if c in combo_live_options]
                        if not combo_live_default:
                            combo_live_default = [c for c in ("X5", "V5") if c in combo_live_options] or combo_live_options
                        _sync_multiselect_key("live_combos", combo_live_options, default_values=combo_live_default)
                        live_combos = st.multiselect(
                            "Kombinacje",
                            options=combo_live_options,
                            key="live_combos",
                        )
                    else:
                        live_role = "all"
                        role_live_scope = team_live_scope.copy()
                        _sync_multiselect_key("live_combos", ["S"], default_values=["S"])
                        live_combos = st.multiselect(
                            "Kombinacje",
                            options=["S"],
                            key="live_combos",
                        )
                        st.caption("Dla zagrywki plik nazywa sie automatycznie: <zawodnik> service.")

                    filtered_live_scope = role_live_scope.copy()
                    if live_clip_type == "attack" and live_combos:
                        filtered_live_scope = filtered_live_scope[
                            filtered_live_scope["combination"].isin(live_combos)
                        ].copy()

                    live_players_all = sorted(filtered_live_scope["player"].dropna().astype(str).unique().tolist())
                    _sync_multiselect_key("live_players", live_players_all, default_values=live_players_all[:1])
                    live_players = st.multiselect(
                        "Zawodnicy",
                        options=live_players_all,
                        key="live_players",
                    )
                    if filtered_live_scope.empty:
                        st.warning("Brak akcji dla wybranej roli i kombinacji.")
                    elif live_players_all:
                        player_counts = (
                            filtered_live_scope.groupby("player", dropna=False)
                            .size()
                            .reset_index(name="akcje")
                            .sort_values(["akcje", "player"], ascending=[False, True])
                        )
                        st.caption("Liczba akcji dla aktualnego filtra (rola + kombinacje):")
                        st.dataframe(player_counts, width="stretch", hide_index=True)

                    gl1, gl2, gl3, gl4 = st.columns(4)
                    with gl1:
                        per_player_output = st.checkbox(
                            "Plik osobny na zawodnika",
                            value=True,
                            key="per_player_output",
                        )
                    with gl2:
                        all_players_output = st.checkbox(
                            "Dodatkowo 1 plik laczny (wszyscy)",
                            value=True,
                            key="all_players_output",
                        )
                    with gl3:
                        force_regen_live = st.checkbox(
                            "Nadpisz istniejace klipy po drodze",
                            value=False,
                            key="force_regen_live",
                        )
                    with gl4:
                        parallel_jobs = st.slider(
                            "Rownolegle FFmpeg",
                            min_value=1,
                            max_value=8,
                            value=4,
                            step=1,
                            key="parallel_jobs",
                            help="Ile klipow ffmpeg generowac jednoczesnie.",
                        )

                    out_prefix = st.text_input(
                        "Opcjonalny prefix nazwy pliku (np. ALU)",
                        value="",
                        key="live_out_prefix",
                    ).strip()

                    if st.button("Generuj wideo teraz", key="run_live_generation"):
                        if shutil.which("ffmpeg") is None:
                            st.error("Brak ffmpeg w systemie. Zainstaluj ffmpeg i sprobuj ponownie.")
                        elif not live_players:
                            st.warning("Wybierz co najmniej jednego zawodnika.")
                        elif not per_player_output and not all_players_output:
                            st.warning("Zaznacz co najmniej jeden tryb wyjscia (osobny i/lub laczny).")
                        else:
                            run_t0 = perf_counter()
                            live_scope = filtered_live_scope[filtered_live_scope["player"].isin(live_players)].copy()
                            live_scope = live_scope.sort_values(
                                ["player", "vsm_name", "set", "exchange_id", "play_in_exchange", "clip_start_s"]
                            ).reset_index(drop=True)

                            if live_scope.empty:
                                st.warning("Brak akcji po filtrach (rola/zawodnicy/kombinacje).")
                            else:
                                group_iter: list[tuple[str, pd.DataFrame]] = []
                                if per_player_output:
                                    group_iter.extend(
                                        [(str(player_name), gdf.copy()) for player_name, gdf in live_scope.groupby("player", dropna=False)]
                                    )
                                if all_players_output:
                                    group_iter.append(("ALL", live_scope.copy()))

                                # Najpierw wygeneruj unikalne klipy (raz), potem scalaj dla grup.
                                clip_tasks_df = (
                                    live_scope.sort_values(
                                        ["vsm_name", "set", "exchange_id", "play_in_exchange", "clip_start_s"]
                                    )
                                    .drop_duplicates(subset=["output_path"])
                                    .reset_index(drop=True)
                                )
                                total_rows = len(clip_tasks_df)
                                progress = st.progress(0)
                                status_box = st.empty()
                                results: list[dict] = []
                                clip_result_map: dict[str, tuple[bool, str, str]] = {}
                                clip_gen_t0 = perf_counter()
                                clip_gen_elapsed_s = 0.0
                                merge_elapsed_s = 0.0

                                if total_rows == 0:
                                    st.warning("Brak unikalnych klipow do wygenerowania.")
                                else:
                                    workers = int(parallel_jobs)
                                    if workers <= 1:
                                        for i, r in clip_tasks_df.iterrows():
                                            status_box.info(
                                                f"Generowanie klipow (1x): {i+1}/{total_rows} | "
                                                f"{r.get('player')} S{r.get('set')} E{r.get('exchange_id')} P{r.get('play_in_exchange')}"
                                            )
                                            key = str(r.get("output_path") or "").strip()
                                            clip_result_map[key] = _ensure_clip_generated(
                                                row=r,
                                                videos_base_dir=videos_base,
                                                force_regen=bool(force_regen_live),
                                                burn_score_overlay=bool(burn_score_overlay),
                                            )
                                            progress.progress(min((i + 1) / max(1, total_rows), 1.0))
                                    else:
                                        with cf.ThreadPoolExecutor(max_workers=workers) as ex:
                                            future_to_meta: dict[cf.Future, tuple[str, str, object, object, object]] = {}
                                            for _, r in clip_tasks_df.iterrows():
                                                key = str(r.get("output_path") or "").strip()
                                                fut = ex.submit(
                                                    _ensure_clip_generated,
                                                    row=r,
                                                    videos_base_dir=videos_base,
                                                    force_regen=bool(force_regen_live),
                                                    burn_score_overlay=bool(burn_score_overlay),
                                                )
                                                future_to_meta[fut] = (
                                                    key,
                                                    str(r.get("player") or ""),
                                                    r.get("set"),
                                                    r.get("exchange_id"),
                                                    r.get("play_in_exchange"),
                                                )

                                            done_rows = 0
                                            for fut in cf.as_completed(future_to_meta):
                                                done_rows += 1
                                                key, p, set_no, ex_id, play_no = future_to_meta[fut]
                                                try:
                                                    clip_result_map[key] = fut.result()
                                                except Exception as exc:
                                                    clip_result_map[key] = (
                                                        False,
                                                        key,
                                                        f"Wyjatek generowania klipu: {exc}",
                                                    )
                                                status_box.info(
                                                    f"Generowanie klipow ({workers}x): {done_rows}/{total_rows} | "
                                                    f"{p} S{set_no} E{ex_id} P{play_no}"
                                                )
                                                progress.progress(min(done_rows / max(1, total_rows), 1.0))

                                clip_gen_elapsed_s = perf_counter() - clip_gen_t0
                                if total_rows > 0:
                                    status_box.info("Scalanie wygenerowanych klipow...")
                                    merge_t0 = perf_counter()

                                    for player_name, gdf in group_iter:
                                        gdf = gdf.sort_values(
                                            ["vsm_name", "set", "exchange_id", "play_in_exchange", "clip_start_s"]
                                        ).reset_index(drop=True)

                                        clip_paths_ok: list[str] = []
                                        clip_errors: list[str] = []
                                        for _, r in gdf.iterrows():
                                            key = str(r.get("output_path") or "").strip()
                                            ok_clip, clip_path, clip_msg = clip_result_map.get(
                                                key,
                                                (
                                                    False,
                                                    key,
                                                    "Brak wyniku generowania klipu (clip_result_map).",
                                                ),
                                            )
                                            if ok_clip and clip_path:
                                                clip_paths_ok.append(str(clip_path))
                                            else:
                                                clip_errors.append(str(clip_msg))

                                        combos_for_group = gdf["combination"].dropna().astype(str).tolist()
                                        merged_base = _build_export_basename(
                                            player_name=player_name,
                                            clip_type=live_clip_type,
                                            role=live_role,
                                            combos=combos_for_group,
                                            vsm_names=gdf["vsm_name"].astype(str).tolist(),
                                            prefix=out_prefix,
                                        )
                                        merged_name = f"{merged_base}.mp4"
                                        merged_path = str((ROLE_CLIPS_DIR / "merged" / merged_name).resolve())
                                        list_path = str((ROLE_CLIPS_DIR / "concat_lists" / f"{Path(merged_name).stem}.txt").resolve())

                                        if clip_paths_ok:
                                            ok_merge, merge_msg = _concat_files_to_video(
                                                clip_paths=clip_paths_ok,
                                                out_path=merged_path,
                                                list_path=list_path,
                                            )
                                        else:
                                            ok_merge, merge_msg = False, "Brak poprawnych klipow do scalania."

                                        export_label = f"{player_name} {_combo_export_label(live_clip_type, combos_for_group, live_role)}"
                                        results.append(
                                            {
                                                "export_label": export_label,
                                                "clips_selected": len(gdf),
                                                "clips_ok": len(clip_paths_ok),
                                                "clip_errors": len(clip_errors),
                                                "merge_ok": bool(ok_merge),
                                                "merge_mode_or_error": merge_msg,
                                                "output_video": merged_path,
                                            }
                                        )
                                    merge_elapsed_s = perf_counter() - merge_t0

                                progress.progress(1.0)
                                status_box.success("Generowanie zakonczone.")
                                res_df = pd.DataFrame(results)
                                total_elapsed_s = perf_counter() - run_t0
                                ok_files = [
                                    str(x)
                                    for x in res_df.loc[res_df["merge_ok"] == True, "output_video"].astype(str).tolist()
                                ]
                                first_error = (
                                    res_df.loc[res_df["merge_ok"] == False, "merge_mode_or_error"]
                                    .astype(str)
                                    .head(1)
                                    .tolist()
                                )
                                st.session_state["live_generation_result"] = {
                                    "rows": results,
                                    "total_elapsed_s": float(total_elapsed_s),
                                    "clip_gen_elapsed_s": float(clip_gen_elapsed_s),
                                    "merge_elapsed_s": float(merge_elapsed_s),
                                    "total_rows": int(total_rows),
                                    "ok_files": ok_files,
                                    "first_error": first_error[0] if first_error else "",
                                }

                    live_generation_result = st.session_state.get("live_generation_result")
                    if live_generation_result:
                        st.markdown("Ostatni wynik generowania")
                        res_df = pd.DataFrame(live_generation_result.get("rows", []))
                        if not res_df.empty:
                            st.dataframe(res_df, width="stretch", hide_index=True)

                        total_elapsed_s = float(live_generation_result.get("total_elapsed_s", 0.0) or 0.0)
                        clip_gen_elapsed_s = float(live_generation_result.get("clip_gen_elapsed_s", 0.0) or 0.0)
                        merge_elapsed_s = float(live_generation_result.get("merge_elapsed_s", 0.0) or 0.0)
                        total_rows = int(live_generation_result.get("total_rows", 0) or 0)
                        t1, t2, t3, t4 = st.columns(4)
                        t1.metric("Czas calkowity", f"{total_elapsed_s:.2f} s")
                        t2.metric("Generowanie klipow", f"{clip_gen_elapsed_s:.2f} s")
                        t3.metric("Scalanie", f"{merge_elapsed_s:.2f} s")
                        if clip_gen_elapsed_s > 0:
                            t4.metric("Klipy/s", f"{(total_rows / clip_gen_elapsed_s):.2f}")
                        else:
                            t4.metric("Klipy/s", "0.00")

                        ok_files = [
                            str(p)
                            for p in live_generation_result.get("ok_files", [])
                            if str(p).strip() and Path(str(p)).exists()
                        ]
                        if ok_files:
                            st.success(f"Gotowe pliki: {len(ok_files)}")
                            preview_file = ok_files[0]
                            preview_bytes, preview_msg = _load_video_preview_bytes(preview_file)
                            if preview_bytes is not None:
                                st.video(preview_bytes, format="video/mp4")
                            else:
                                st.info(preview_msg)
                            st.caption(f"Pierwszy plik podgladu: {preview_file}")
                            open_key = _sanitize(preview_file)[:80]
                            ob1, ob2 = st.columns(2)
                            if ob1.button("Otworz w odtwarzaczu", key=f"open_preview_player_{open_key}"):
                                ok_open, open_msg = _open_path_in_system(preview_file, reveal=False)
                                if ok_open:
                                    st.success("Otwarto plik w domyslnym odtwarzaczu.")
                                else:
                                    st.error(open_msg)
                            if ob2.button("Pokaz w Finder", key=f"open_preview_finder_{open_key}"):
                                ok_open, open_msg = _open_path_in_system(preview_file, reveal=True)
                                if ok_open:
                                    st.success("Pokazano plik w Finder.")
                                else:
                                    st.error(open_msg)
                        else:
                            st.error("Nie udalo sie wygenerowac finalnego wideo.")
                            first_error = str(live_generation_result.get("first_error") or "").strip()
                            if first_error:
                                st.code(first_error, language="text")

    with st.expander("Kontrola trafienia w wybrane akcje", expanded=True):
        if manifest_df.empty:
            st.info("Brak wygenerowanych akcji.")
        else:
            qc1, qc2, qc3 = st.columns(3)
            with qc1:
                qc_players = sorted(manifest_df["player"].dropna().astype(str).unique().tolist())
                qc_player_sel = st.selectbox("Zawodnik do kontroli", options=["(wszyscy)"] + qc_players)
            with qc2:
                qc_types = sorted(manifest_df["clip_type"].dropna().astype(str).unique().tolist())
                qc_type_sel = st.selectbox("Typ akcji", options=["(wszystkie)"] + qc_types)
            with qc3:
                qc_roles = sorted(manifest_df["role"].dropna().astype(str).unique().tolist())
                qc_role_sel = st.selectbox("Rola", options=["(wszystkie)"] + qc_roles)

            qc = manifest_df.copy()
            if qc_player_sel != "(wszyscy)":
                qc = qc[qc["player"] == qc_player_sel]
            if qc_type_sel != "(wszystkie)":
                qc = qc[qc["clip_type"] == qc_type_sel]
            if qc_role_sel != "(wszystkie)":
                qc = qc[qc["role"] == qc_role_sel]

            qc = qc.sort_values(["vsm_name", "set", "exchange_id", "play_in_exchange", "clip_start_s"])
            st.write(f"Akcje po filtrze kontroli: {len(qc)}")
            bulk1, bulk2, bulk3 = st.columns(3)
            visible_keys = qc["action_key"].astype(str).tolist()
            if bulk1.button("Oznacz widoczne: trafiony"):
                status_map = dict(st.session_state.get("qc_status_map", {}))
                for key in visible_keys:
                    status_map[key] = "trafiony"
                st.session_state["qc_status_map"] = status_map
            if bulk2.button("Oznacz widoczne: nie_trafiony"):
                status_map = dict(st.session_state.get("qc_status_map", {}))
                for key in visible_keys:
                    status_map[key] = "nie_trafiony"
                st.session_state["qc_status_map"] = status_map
            if bulk3.button("Oznacz widoczne: do_sprawdzenia"):
                status_map = dict(st.session_state.get("qc_status_map", {}))
                for key in visible_keys:
                    status_map[key] = "do_sprawdzenia"
                st.session_state["qc_status_map"] = status_map

            qc_cols = [
                "qc_status",
                "qc_note",
                "vsm_name",
                "clip_type",
                "role",
                "team",
                "player",
                "player_number",
                "set",
                "score_text",
                "exchange_id",
                "play_in_exchange",
                "combination",
                "effect",
                "action_time_ms",
                "clip_start_s",
                "clip_end_s",
                "source_video",
                "output_path",
                "action_key",
            ]
            qc_edit = qc[qc_cols].head(500).copy()
            qc_edit = st.data_editor(
                qc_edit,
                width="stretch",
                hide_index=True,
                key="qc_editor_table",
                column_config={
                    "qc_status": st.column_config.SelectboxColumn(
                        "trafiony_nie_trafiony",
                        options=list(QC_STATUS_OPTIONS),
                        required=True,
                    ),
                    "qc_note": st.column_config.TextColumn("notatka"),
                    "action_key": st.column_config.TextColumn("action_key"),
                },
                disabled=[
                    "vsm_name",
                    "clip_type",
                    "role",
                    "team",
                    "player",
                    "player_number",
                    "set",
                    "score_text",
                    "exchange_id",
                    "play_in_exchange",
                    "combination",
                    "effect",
                    "action_time_ms",
                    "clip_start_s",
                    "clip_end_s",
                    "source_video",
                    "output_path",
                    "action_key",
                ],
            )
            _save_qc_from_editor(qc_edit)

            status_view = _with_qc_columns(qc)
            stat = (
                status_view["qc_status"]
                .value_counts(dropna=False)
                .rename_axis("qc_status")
                .reset_index(name="akcje")
                .sort_values("akcje", ascending=False)
            )
            st.markdown("Status kontroli:")
            st.dataframe(stat, width="stretch", hide_index=True)

            st.markdown("Podglad akcji (wideo)")
            qc_preview = _with_qc_columns(qc).sort_values(
                ["vsm_name", "set", "exchange_id", "play_in_exchange", "clip_start_s"]
            ).head(500).reset_index(drop=True)
            if qc_preview.empty:
                st.info("Brak akcji do podgladu po filtrze.")
            else:
                def _preview_label(i: int) -> str:
                    r = qc_preview.iloc[int(i)]
                    return (
                        f"{r.get('vsm_name')} | S{r.get('set')} E{r.get('exchange_id')} P{r.get('play_in_exchange')} | "
                        f"{r.get('player')} {r.get('combination')} {r.get('effect')} | wynik {r.get('score_text') or 'NA'}"
                    )

                preview_idx = st.selectbox(
                    "Wybierz akcje do podgladu",
                    options=list(range(len(qc_preview))),
                    format_func=_preview_label,
                    key="qc_preview_idx",
                )
                preview_row = qc_preview.iloc[int(preview_idx)]
                preview_key = str(preview_row.get("action_key") or "").strip()
                preview_status = str(preview_row.get("qc_status") or "do_sprawdzenia")
                preview_note = str(preview_row.get("qc_note") or "").strip()
                source_video = str(preview_row.get("source_video") or "").strip()
                clip_start = float(preview_row.get("clip_start_s") or 0.0)
                clip_end = float(preview_row.get("clip_end_s") or 0.0)
                resolved_preview_video = _resolve_video_source(
                    source_value=source_video,
                    videos_base_dir=videos_base,
                    vsm_name=str(preview_row.get("vsm_name") or ""),
                )

                pv1, pv2 = st.columns([2, 1])
                with pv1:
                    if resolved_preview_video and Path(resolved_preview_video).exists():
                        st.video(resolved_preview_video, start_time=max(0, int(clip_start)))
                    else:
                        st.warning(
                            "Brak pliku wideo do podgladu. "
                            f"VSM: {preview_row.get('vsm_name')} | source: {source_video or 'NA'}"
                        )
                with pv2:
                    st.write(f"**Status:** `{preview_status}`")
                    st.write(f"**Zawodnik:** {preview_row.get('player')} ({preview_row.get('player_number')})")
                    st.write(
                        f"**Akcja:** set={preview_row.get('set')} ex={preview_row.get('exchange_id')} "
                        f"play={preview_row.get('play_in_exchange')}"
                    )
                    st.write(f"**Wynik:** {preview_row.get('score_text') or 'NA'}")
                    st.write(f"**Klip:** {clip_start:.3f}s -> {clip_end:.3f}s")
                    st.write(f"**Wideo:** {resolved_preview_video or 'NA'}")
                    if preview_note:
                        st.write(f"**Notatka:** {preview_note}")

                mk = _sanitize(preview_key)[:80] if preview_key else "na"
                mk1, mk2, mk3 = st.columns(3)
                if mk1.button("Trafiony (podglad)", key=f"preview_hit_{mk}"):
                    status_map = dict(st.session_state.get("qc_status_map", {}))
                    status_map[preview_key] = "trafiony"
                    st.session_state["qc_status_map"] = status_map
                if mk2.button("Nie_trafiony (podglad)", key=f"preview_miss_{mk}"):
                    status_map = dict(st.session_state.get("qc_status_map", {}))
                    status_map[preview_key] = "nie_trafiony"
                    st.session_state["qc_status_map"] = status_map
                if mk3.button("Do_sprawdzenia (podglad)", key=f"preview_todo_{mk}"):
                    status_map = dict(st.session_state.get("qc_status_map", {}))
                    status_map[preview_key] = "do_sprawdzenia"
                    st.session_state["qc_status_map"] = status_map

            st.caption(
                "Jak sprawdzac trafienie: porownaj set/exchange/play_in_exchange z VSM i obejrzyj ten sam moment po clip_start_s."
            )

            qc_csv = _with_qc_columns(qc).to_csv(index=False).encode("utf-8")
            st.download_button(
                "Pobierz CSV kontroli trafien",
                data=qc_csv,
                file_name="role_clips_qc.csv",
                mime="text/csv",
            )

    csv_data = _with_qc_columns(manifest_df).to_csv(index=False).encode("utf-8")
    st.download_button(
        "Pobierz manifest CSV",
        data=csv_data,
        file_name="role_clips_manifest.csv",
        mime="text/csv",
    )
    st.download_button(
        "Pobierz skrypt FFmpeg (.sh)",
        data=script_text.encode("utf-8"),
        file_name="generate_role_clips.sh",
        mime="text/x-sh",
    )

    st.code("chmod +x generate_role_clips.sh && ./generate_role_clips.sh", language="bash")


if __name__ == "__main__":
    run_app()
