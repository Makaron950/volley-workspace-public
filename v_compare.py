import json
import os
import re
import sqlite3
import unicodedata
import hashlib
from dataclasses import dataclass
from datetime import date, datetime
from difflib import SequenceMatcher
from io import BytesIO, StringIO
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd
import streamlit as st

from volley_helpers import ensure_combo_columns


st.set_page_config(page_title="VCompare - Porownanie Statystyk", layout="wide")


APP_DIR = Path(__file__).resolve().parent
RUNTIME_DIR = APP_DIR / "runtime"
DEFAULT_VSM_PATH = os.environ.get("VCOMPARE_DEFAULT_VSM_PATH", "").strip()
DEFAULT_SCOUT_DIR = os.environ.get("VCOMPARE_DEFAULT_SCOUT_DIR", str(Path.home())).strip() or str(Path.home())
DB_PATH = Path(os.environ.get("VCOMPARE_DB_PATH") or (RUNTIME_DIR / "db" / "vcompare_stats.sqlite3"))
MPL_CACHE_DIR = Path(os.environ.get("VCOMPARE_MPL_CACHE_DIR") or (RUNTIME_DIR / "cache" / "mplcache"))
ANALYSIS_CACHE_SCHEMA_VERSION = 7
PLAYER360_CACHE_SCHEMA_VERSION = 4
OPPONENT_PROFILER_CACHE_SCHEMA_VERSION = 5
LINEUP_PROFILER_CACHE_SCHEMA_VERSION = 1
TACTICAL_SIM_CACHE_SCHEMA_VERSION = 3
try:
    MPL_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("MPLCONFIGDIR", str(MPL_CACHE_DIR))
except Exception:
    pass

POSITION_NUM_MAP = {
    "0": "libero",
    "1": "przyjmujacy",
    "2": "atakujacy",
    "3": "srodkowy",
    "4": "rozgrywajacy",
    0: "libero",
    1: "przyjmujacy",
    2: "atakujacy",
    3: "srodkowy",
    4: "rozgrywajacy",
}

POSITION_TEXT_MAP = {
    "l": "libero",
    "lib": "libero",
    "libero": "libero",
    "s": "rozgrywajacy",
    "set": "rozgrywajacy",
    "setter": "rozgrywajacy",
    "rozgrywajacy": "rozgrywajacy",
    "r": "przyjmujacy",
    "oh": "przyjmujacy",
    "outside": "przyjmujacy",
    "przyjmujacy": "przyjmujacy",
    "p": "przyjmujacy",
    "a": "atakujacy",
    "opp": "atakujacy",
    "opposite": "atakujacy",
    "atakujacy": "atakujacy",
    "m": "srodkowy",
    "mb": "srodkowy",
    "middle": "srodkowy",
    "srodkowy": "srodkowy",
}

ROLE_ORDER = ["przyjmujacy", "srodkowy", "atakujacy", "rozgrywajacy", "libero", "nieznana"]
LEAGUE_AVG_LABEL = "🌍 ŚREDNIA LIGOWA"
SETTER_BASE_ORDER = ["K1", "K7", "K2", "KE"]
OPPONENT_RX_QUALITY_ORDER = [
    "Dobre (+/#)",
    "Odrzucone (-/!)",
    "Freeball",
    "Po obronie/bloku",
    "Inne",
]

ATTACK_SKILL_TYPE_LABELS: dict[str, str] = {
    "H": "H - mocny",
    "P": "P - soft",
    "T": "T - tips",
}

ATTACK_BLOCKERS_LABELS: dict[str, str] = {
    "0": "0 - bez bloku",
    "1": "1 - jeden blokujacy",
    "2": "2 - dwoch blokujacych",
    "3": "3 - trzech blokujacych",
}

_ATTACK_MAP_ZONES_OUR = {
    1: (7.5, 1.5),
    6: (4.5, 1.5),
    5: (1.5, 1.5),
    9: (7.5, 4.5),
    8: (4.5, 4.5),
    7: (1.5, 4.5),
    2: (7.5, 7.5),
    3: (4.5, 7.5),
    4: (1.5, 7.5),
}


TEAM_CANONICAL_ALIASES: dict[str, list[str]] = {
    "Aluron CMC Warta Zawiercie": [
        "Aluron Warta Zawiercie",
        "Warta Zawiercie",
        "Aluron CMC Warta Zawierce",
    ],
    "Asseco Resovia Rzeszów": [
        "Asseco Resovia Rzeszow",
        "Resovia Rzeszow",
        "Resovia Rzeszów",
    ],
    "BOGDANKA LUK Lublin": [
        "Bogdanka LUK Lublin",
        "LUK Lublin",
        "Luk Lublin",
    ],
    "PGE Projekt Warszawa": [
        "Projekt Warszawa",
        "Projekt Warzsawa",
        "Projekt Warszwa",
    ],
    "Indykpol AZS Olsztyn": [
        "AZS Indykpol Olsztyn",
        "Indykpol Olsztyn",
        "AZS Olsztyn",
    ],
    "JSW Jastrzębski Węgiel": [
        "JSW Jastrzebski Wegiel",
        "Jastrzebski Wegiel",
        "Jastrzebski Węgiel",
        "Jastrzębski Wegiel",
    ],
    "ZAKSA Kędzierzyn-Koźle": [
        "ZAKSA Kedzierzyn-Kozle",
        "ZAKSA Kedzierzyn Kozle",
        "Zaksa Kedzierzyn Kozle",
        "Grupa Azoty ZAKSA Kędzierzyn-Koźle",
        "Grupa Azoty ZAKSA Kedzierzyn-Kozle",
        "Grupa Azoty ZAKSA Kędzierzyn-K",
        "Grupa Azoty ZAKSA Kedzierzyn-K",
        "Grupa Azoty ZAKSA Kêdzierzyn-K",
    ],
    "Steam Hemarpol Norwid Częstochowa": [
        "Steam Hemarpol Politechnika Częstochowa",
        "Steam Hemarpol Politechnika Czestochowa",
        "Exact Systems Norwid Częstochowa",
        "Exact Systems Hemarpol Częstochowa",
        "Exact Systems Hemarpol Częstoc",
        "Norwid Częstochowa",
        "Norwid Czestochowa",
    ],
    "Trefl Gdańsk": [
        "Energa Trefl Gdańsk",
        "Energa Trefl Gdansk",
        "Trefl Gdansk",
    ],
    "Ślepsk Malow Suwałki": [
        "Slepsk Malow Suwalki",
        "Slepsk Suwalki",
        "Ślepsk Suwałki",
    ],
    "PGE GiEK Skra Bełchatów": [
        "PGE Skra Bełchatów",
        "PGE Skra Belchatow",
        "Skra Bełchatów",
        "Skra Belchatow",
    ],
    "GKS Katowice": [],
    "Barkom Każany Lwów": [
        "Barkom Kazany Lwow",
        "Barkom-Kazany Lwow",
    ],
    "PSG Stal Nysa": [
        "Stal Nysa",
    ],
    "Cuprum Stilon Gorzów": [
        "Cuprum Stilon Gorzow",
        "Cuprum Gorzow",
    ],
    "Nowak-Mosty MKS Będzin": [
        "Nowak Mosty MKS Bedzin",
        "MKS Bedzin",
        "MKS Będzin",
        "Nowak-Mosty Bedzin",
    ],
    "Enea Czarni Radom": [
        "Cerrad Enea Czarni Radom",
        "Czarni Radom",
    ],
}


MOJIBAKE_POLISH_MAP = str.maketrans(
    {
        "¥": "Ą",
        "¹": "ą",
        "Æ": "Ć",
        "æ": "ć",
        "Ê": "Ę",
        "ê": "ę",
        "£": "Ł",
        "³": "ł",
        "Ñ": "Ń",
        "ñ": "ń",
        "Œ": "Ś",
        "œ": "ś",
        "¯": "Ż",
        "¿": "ż",
        "Ÿ": "Ź",
        "Ÿ": "Ź",
    }
)


@dataclass
class IngestResult:
    path: str
    status: str
    rows: int = 0
    message: str = ""
    season_id: str = ""
    match_id: str = ""
    replaced_match: bool = False
    replaced_files: int = 0
    replaced_events: int = 0


def _is_pct_column(col_name: object) -> bool:
    s = str(col_name).strip().lower()
    if not s:
        return False
    return ("%" in s) or s.endswith("_pct") or (" pct" in s)


def _numeric_formatters(df: pd.DataFrame) -> dict[object, object]:
    def _fmt_num(v: object, decimals: int = 1, pct: bool = False) -> str:
        if pd.isna(v):
            return ""
        x = float(v)
        txt = f"{x:.{int(decimals)}f}"
        if "." in txt:
            txt = txt.rstrip("0").rstrip(".")
        txt = txt.replace(".", ",")
        return f"{txt}%" if pct else txt

    out: dict[object, object] = {}
    for c in df.columns:
        ser = df[c]
        if not pd.api.types.is_numeric_dtype(ser):
            continue
        if _is_pct_column(c):
            out[c] = lambda v, _f=_fmt_num: _f(v, decimals=1, pct=True)
            continue
        if pd.api.types.is_integer_dtype(ser):
            out[c] = lambda v: "" if pd.isna(v) else f"{int(v):d}"
            continue
        cname = str(c).lower()
        if ("index" in cname) or ("delta" in cname) or ("net" in cname):
            out[c] = lambda v, _f=_fmt_num: _f(v, decimals=2, pct=False)
        else:
            out[c] = lambda v, _f=_fmt_num: _f(v, decimals=1, pct=False)
    return out


def _apply_dark_table_style(
    styler: object,
    df: pd.DataFrame,
    zebra: bool = True,
    zebra_subset: list[str] | None = None,
) -> object:
    if df is None or df.empty:
        return styler

    idx_pos = {idx: i for i, idx in enumerate(df.index.tolist())}

    def _row_zebra(row: pd.Series) -> list[str]:
        pos = idx_pos.get(row.name, 0)
        if int(pos) % 2 == 1:
            return ["background-color: rgba(255,255,255,0.08);"] * len(row)
        return ["background-color: rgba(255,255,255,0.00);"] * len(row)

    if zebra:
        try:
            if zebra_subset:
                use_subset = [c for c in zebra_subset if c in df.columns]
                if use_subset:
                    styler = styler.apply(_row_zebra, axis=1, subset=use_subset)
            else:
                styler = styler.apply(_row_zebra, axis=1)
        except Exception:
            pass
    try:
        styler = styler.set_table_styles(
            [
                {"selector": "th", "props": [("font-weight", "600"), ("color", "rgba(226,232,240,0.82)")]},
                {"selector": "td", "props": [("font-weight", "450"), ("color", "rgba(241,245,249,0.92)")]},
            ],
            overwrite=False,
        )
    except Exception:
        pass
    try:
        styler = styler.format(_numeric_formatters(df), na_rep="")
    except Exception:
        pass
    return styler


def _zebra_style_df(df: pd.DataFrame) -> object:
    if df is None or df.empty:
        return df
    return _apply_dark_table_style(df.style, df)


def zebra_df(df: pd.DataFrame) -> object:
    return _zebra_style_df(df)


def _norm_zone(v: object) -> int | None:
    if v is None:
        return None
    try:
        if pd.isna(v):
            return None
    except Exception:
        pass
    if isinstance(v, (int, np.integer)):
        z = int(v)
        return z if 1 <= z <= 9 else None
    s = str(v).strip().upper()
    if not s:
        return None
    m = re.search(r"([1-9])", s)
    if not m:
        return None
    z = int(m.group(1))
    return z if 1 <= z <= 9 else None


def _get_in(d: dict, path: list[str], default=None):
    cur = d
    for key in path:
        if not isinstance(cur, dict) or key not in cur:
            return default
        cur = cur[key]
    return cur


def _norm_jersey_keys(v: object) -> list[str]:
    if v is None:
        return []
    keys = {str(v)}
    try:
        iv = int(str(v))
        keys.update({str(iv), f"{iv:02d}", f"{iv:03d}"})
    except Exception:
        pass
    return list(keys)


def _file_signature(path: str) -> str:
    p = Path(path).expanduser()
    try:
        stt = p.stat()
    except Exception:
        return f"missing::{p}"
    return f"{p.resolve()}::{int(stt.st_mtime)}::{int(stt.st_size)}"


def _match_id_from_path(path: str) -> str:
    p = Path(path)
    return p.stem.strip() or p.name


def _is_pls_match(path: str, match_id: str = "") -> bool:
    raw = f"{Path(path).name} {match_id}".upper()
    norm = re.sub(r"[_\\/\-]+", " ", raw)
    if re.search(r"\bPLS\b", norm):
        return True
    return "PLS" in raw



def _match_date_from_path(path: str) -> str:
    name = Path(path).stem
    m_iso = re.search(r"(?<!\d)(\d{4}-\d{2}-\d{2})(?!\d)", name)
    if m_iso:
        return m_iso.group(1)
    m_pl = re.search(r"(?<!\d)(\d{1,2})\.(\d{1,2})\.(\d{4})(?!\d)", name)
    if m_pl:
        d = int(m_pl.group(1))
        m = int(m_pl.group(2))
        y = int(m_pl.group(3))
        try:
            return str(date(y, m, d))
        except Exception:
            pass
    try:
        return datetime.fromtimestamp(Path(path).stat().st_mtime).date().isoformat()
    except Exception:
        return ""


# Best-effort season id extraction from file path
def _season_from_path(path: str) -> str:
    """Best-effort season id extraction.

    Supports patterns like:
    - "2526" (season 25/26)
    - "2425" (season 24/25)
    - optional prefixed patterns like "PlusLiga2526"
    """
    name = f"{Path(path).stem} {Path(path).name}"
    up = name.upper()
    # Strong signal: 4 digits like 2526, 2425, 2324 etc.
    m = re.search(r"(?<!\d)(\d{2})(\d{2})(?!\d)", up)
    if m:
        yy1 = m.group(1)
        yy2 = m.group(2)
        # Accept only plausible volleyball season windows 10-99
        try:
            a = int(yy1)
            b = int(yy2)
            if 0 <= a <= 99 and 0 <= b <= 99:
                return f"{yy1}{yy2}"
        except Exception:
            pass
    return ""


def _strip_accents(txt: str) -> str:
    txt = str(txt).replace("Ł", "L").replace("ł", "l")
    norm = unicodedata.normalize("NFKD", txt)
    return "".join(ch for ch in norm if not unicodedata.combining(ch))


def _fix_mojibake_pl(txt: object) -> str:
    s = str(txt or "")
    # Typowe artefakty CP1250/Latin-1.
    s = s.translate(MOJIBAKE_POLISH_MAP)
    return s


def _team_key(v: object) -> str:
    s = _fix_mojibake_pl(v).strip()
    if not s:
        return ""
    s = _strip_accents(s).upper()
    s = re.sub(r"[^A-Z0-9]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _build_team_alias_map() -> dict[str, str]:
    out: dict[str, str] = {}
    for canonical, aliases in TEAM_CANONICAL_ALIASES.items():
        for nm in [canonical, *aliases]:
            key = _team_key(nm)
            if key:
                out[key] = canonical
    return out


TEAM_KEY_TO_CANONICAL = _build_team_alias_map()


def normalize_team_name(v: object) -> str:
    raw = _fix_mojibake_pl(v).strip()
    if not raw:
        return ""
    key = _team_key(raw)
    if not key:
        return raw
    direct = TEAM_KEY_TO_CANONICAL.get(key)
    if direct:
        return direct

    # Fuzzy fallback tylko dla dluzszych nazw - lapie drobne literowki.
    if len(key) >= 8:
        best_name = ""
        best_score = 0.0
        for alias_key, canonical in TEAM_KEY_TO_CANONICAL.items():
            score = SequenceMatcher(None, key, alias_key).ratio()
            if score > best_score:
                best_score = score
                best_name = canonical
        if best_name and best_score >= 0.93:
            return best_name

    return re.sub(r"\s+", " ", raw).strip()


PLAYER_KEY_OVERRIDES: dict[str, str] = {
    "ADRIAN ACIOBANI EI": "Adrian Aciobăniței",
    "GRZEGORZ LOMACZ": "Grzegorz Łomacz",
    "LUKASZ KACZMAREK": "Łukasz Kaczmarek",
    "LUKASZ USOWICZ": "Łukasz Usowicz",
}


def _player_key(v: object) -> str:
    s = _fix_mojibake_pl(v).strip()
    if not s:
        return ""
    s = _strip_accents(s).upper()
    s = re.sub(r"[^A-Z0-9]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def normalize_player_name_value(v: object) -> str:
    raw = re.sub(r"\s+", " ", _fix_mojibake_pl(v)).strip()
    if not raw:
        return ""
    key = _player_key(raw)
    if key in PLAYER_KEY_OVERRIDES:
        return PLAYER_KEY_OVERRIDES[key]
    return raw


def _normalize_position(v: object) -> str:
    if v is None:
        return "nieznana"
    if isinstance(v, float) and np.isnan(v):
        return "nieznana"
    if v in POSITION_NUM_MAP:
        return POSITION_NUM_MAP[v]
    s = str(v).strip().lower()
    if not s:
        return "nieznana"
    if s in POSITION_NUM_MAP:
        return POSITION_NUM_MAP[s]
    return POSITION_TEXT_MAP.get(s, "nieznana")


def parse_serve_speed_from_custom(val: object) -> float:
    """
    Zgodnie z v_asist.py:
    - "1_095" -> 95
    - "2_105" -> 105
    - fallback: ostatnia grupa 2-3 cyfr
    """
    if val is None:
        return float("nan")
    s = str(val).strip()
    if not s:
        return float("nan")
    m = re.search(r"_(\d{2,3})(?!\d)", s)
    if m:
        try:
            return float(int(m.group(1).lstrip("0") or "0"))
        except Exception:
            return float("nan")
    m2 = re.findall(r"(\d{2,3})(?!\d)", s)
    if m2:
        try:
            return float(int(m2[-1].lstrip("0") or "0"))
        except Exception:
            return float("nan")
    return float("nan")


def _build_roster_maps(data: dict, side: str) -> tuple[dict[str, str], dict[str, str]]:
    roster = _get_in(data, ["team", side, "players"]) or _get_in(data, ["teams", side, "players"]) or []
    name_map: dict[str, str] = {}
    pos_map: dict[str, str] = {}
    for p in roster:
        if not isinstance(p, dict):
            continue
        num = str(p.get("shirtNumber", "")).strip()
        if not num:
            continue
        fn = str(p.get("firstName", "")).strip()
        ln = str(p.get("lastName", "")).strip()
        full = (fn + " " + ln).strip() or ln or fn or num
        name_map[num] = full
        pos_map[num] = _normalize_position(p.get("position"))
    return name_map, pos_map


def _normalize_jersey_text(v: object) -> str:
    if v is None:
        return ""
    txt = str(v).strip()
    if not txt:
        return ""
    try:
        return str(int(float(txt)))
    except Exception:
        return txt


def _roster_lookup_name(roster_map: dict[str, str], jersey: object) -> str:
    for key in _norm_jersey_keys(jersey):
        if key in roster_map:
            return normalize_player_name_value(roster_map[key])
    return normalize_player_name_value(jersey)


def _roster_lookup_position(pos_map: dict[str, str], jersey: object) -> str:
    for key in _norm_jersey_keys(jersey):
        if key in pos_map:
            return _normalize_position(pos_map[key])
    return "nieznana"


def _lineup_member_sort_key(member: dict[str, object]) -> tuple[int, str]:
    num_txt = _normalize_jersey_text(member.get("number"))
    try:
        num_ord = int(num_txt)
    except Exception:
        num_ord = 10_000
    return (num_ord, str(member.get("name") or "").strip().lower())


def _extract_lineup_members(
    lineup_obj: object,
    side: str,
    roster_map: dict[str, str],
    pos_map: dict[str, str],
) -> list[dict[str, object]]:
    lineup = lineup_obj if isinstance(lineup_obj, dict) else {}
    side_obj = _get_in(lineup, [side], {}) or {}
    raw_positions = {}
    if isinstance(side_obj, dict):
        raw_positions = side_obj.get("positions") or lineup.get(f"{side}_positions") or {}

    members: list[dict[str, object]] = []
    if isinstance(raw_positions, dict):
        iterator = list(raw_positions.items())
    elif isinstance(raw_positions, list):
        iterator = []
        for item in raw_positions:
            if not isinstance(item, dict):
                continue
            zone_raw = (
                item.get("zone")
                or item.get("position")
                or item.get("courtPosition")
                or item.get("rotationPosition")
                or item.get("rotPosition")
            )
            player_raw = (
                item.get("player")
                or item.get("shirtNumber")
                or item.get("number")
                or item.get("playerNumber")
            )
            iterator.append((zone_raw, player_raw))
    else:
        iterator = []

    seen_zones: set[int] = set()
    for zone_raw, player_raw in iterator:
        zone = _norm_zone(zone_raw)
        num_txt = _normalize_jersey_text(player_raw)
        if zone is None or not num_txt or zone in seen_zones:
            continue
        seen_zones.add(zone)
        members.append(
            {
                "zone": int(zone),
                "number": num_txt,
                "name": _roster_lookup_name(roster_map, num_txt),
                "pos": _roster_lookup_position(pos_map, num_txt),
            }
        )

    members = sorted(members, key=lambda x: int(pd.to_numeric(x.get("zone"), errors="coerce") or 99))
    return members


def _lineup_json_text(members: list[dict[str, object]]) -> str:
    if not members:
        return ""
    return json.dumps(members, ensure_ascii=False, separators=(",", ":"))


def _lineup_key_text(members: list[dict[str, object]]) -> str:
    if not members:
        return ""
    parts = []
    for member in sorted(members, key=_lineup_member_sort_key):
        num_txt = _normalize_jersey_text(member.get("number"))
        name_txt = normalize_player_name_value(member.get("name"))
        parts.append(f"{num_txt}:{name_txt}")
    return "|".join(parts)


def _parse_lineup_json_text(v: object) -> list[dict[str, object]]:
    txt = str(v or "").strip()
    if not txt:
        return []
    try:
        raw = json.loads(txt)
    except Exception:
        return []
    if not isinstance(raw, list):
        return []
    out: list[dict[str, object]] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        zone = _norm_zone(item.get("zone"))
        num_txt = _normalize_jersey_text(item.get("number"))
        name_txt = normalize_player_name_value(item.get("name"))
        pos_txt = _normalize_position(item.get("pos"))
        if not num_txt:
            continue
        out.append(
            {
                "zone": int(zone) if zone is not None else pd.NA,
                "number": num_txt,
                "name": name_txt,
                "pos": pos_txt,
            }
        )
    out.sort(key=lambda x: int(pd.to_numeric(x.get("zone"), errors="coerce") or 99))
    return out


def _lineup_label_from_json(v: object) -> str:
    members = _parse_lineup_json_text(v)
    if not members:
        return "—"
    labels: list[str] = []
    for member in members:
        name_txt = str(member.get("name") or "").strip()
        last = name_txt.split()[-1] if name_txt else str(member.get("number") or "").strip()
        labels.append(last)
    return " | ".join(labels[:6])


def _position_short_label(v: object) -> str:
    pos = _normalize_position(v)
    return {
        "rozgrywajacy": "S",
        "atakujacy": "OPP",
        "przyjmujacy": "OH",
        "srodkowy": "MB",
        "libero": "L",
    }.get(pos, "?")


@st.cache_data(show_spinner=False)
def _load_vsm_actions_cached(vsm_path: str, file_sig: str) -> pd.DataFrame:
    # file_sig is used only to invalidate Streamlit cache when file changes (mtime/size)
    try:
        with open(vsm_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return pd.DataFrame()

    sets = (
        data.get("scout", {}).get("sets")
        or data.get("content", {}).get("scout", {}).get("sets")
        or data.get("sets")
        or []
    )
    if not isinstance(sets, list) or not sets:
        return pd.DataFrame()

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

    home_roster, home_pos = _build_roster_maps(data, "home")
    away_roster, away_pos = _build_roster_maps(data, "away")

    rows: list[dict] = []
    for set_idx, set_obj in enumerate(sets, start=1):
        if not isinstance(set_obj, dict):
            continue
        set_num_raw = pd.to_numeric(set_obj.get("number"), errors="coerce")
        set_num = int(set_num_raw) if pd.notna(set_num_raw) else int(set_idx)
        events = set_obj.get("events", [])
        if not isinstance(events, list):
            events = []
        for ev_idx, ev in enumerate(events, start=1):
            if not isinstance(ev, dict):
                continue
            ex = ev.get("exchange", {}) or {}
            plays = ex.get("plays", []) or ev.get("plays", []) or []
            ex_id = ev.get("_id") or ex.get("_id") or ex.get("id") or f"{set_num}_{ev_idx}"
            point = ex.get("point", ev.get("point"))
            lineup = ev.get("lineup", {}) or {}
            home_setter = (
                _get_in(lineup, ["home", "setterAt"])
                or _get_in(lineup, ["home_setterAt"])
                or _get_in(lineup, ["home_setter_zone"])
            )
            away_setter = (
                _get_in(lineup, ["away", "setterAt"])
                or _get_in(lineup, ["away_setterAt"])
                or _get_in(lineup, ["away_setter_zone"])
            )
            home_lineup_members = _extract_lineup_members(lineup, "home", home_roster, home_pos)
            away_lineup_members = _extract_lineup_members(lineup, "away", away_roster, away_pos)
            home_lineup_key = _lineup_key_text(home_lineup_members)
            away_lineup_key = _lineup_key_text(away_lineup_members)
            home_lineup_json = _lineup_json_text(home_lineup_members)
            away_lineup_json = _lineup_json_text(away_lineup_members)

            # Synthetic substitution row (if present on event level in VSM)
            sub = ev.get("substitution")
            if isinstance(sub, dict) and str(sub.get("team")) in {"*", "a"}:
                sub_team = str(sub.get("team"))
                p_in = str(sub.get("playerIn") or "").strip()
                p_out = str(sub.get("playerOut") or "").strip()
                if sub_team == "*":
                    sub_team_name = home_name
                    sub_roster = home_roster
                    sub_pos = home_pos
                else:
                    sub_team_name = away_name
                    sub_roster = away_roster
                    sub_pos = away_pos

                in_name = ""
                out_name = ""
                in_pos = "nieznana"
                for key in _norm_jersey_keys(p_in):
                    if key in sub_roster:
                        in_name = sub_roster[key]
                        break
                for key in _norm_jersey_keys(p_out):
                    if key in sub_roster:
                        out_name = sub_roster[key]
                        break
                for key in _norm_jersey_keys(p_in):
                    if key in sub_pos:
                        in_pos = sub_pos[key]
                        break

                rows.append(
                    {
                        "set_number": set_num,
                        "exchange_id": str(ex_id),
                        "play_in_exchange": 0,
                        "point": str(point or ""),
                        "team_symbol": sub_team,
                        "team_name": str(sub_team_name or ""),
                        "player_number": str(p_in or ""),
                        "player_fullname": str(in_name or p_in or "SUB"),
                        "player_position": in_pos,
                        "skill": "SUB",
                        "effect": str(out_name or p_out or ""),
                        "start_zone": None,
                        "end_zone": None,
                        "code": f"SUB:{str(in_name or p_in or '?')}->{str(out_name or p_out or '?')}",
                        "custom": "",
                        "hit_type": "",
                        "skill_type": "",
                        "players": np.nan,
                        "combination": "",
                        "serve_speed": np.nan,
                        "home_setter_at": str(home_setter or ""),
                        "away_setter_at": str(away_setter or ""),
                        "home_lineup_key": home_lineup_key,
                        "away_lineup_key": away_lineup_key,
                        "home_lineup_json": home_lineup_json,
                        "away_lineup_json": away_lineup_json,
                    }
                )

            for play_idx, play in enumerate(plays, start=1):
                if not isinstance(play, dict):
                    continue
                team_symbol = play.get("team")
                if team_symbol == "*":
                    team_name = home_name
                    roster = home_roster
                    pos_map = home_pos
                elif team_symbol == "a":
                    team_name = away_name
                    roster = away_roster
                    pos_map = away_pos
                else:
                    team_name = str(team_symbol or "UNKNOWN")
                    roster = {}
                    pos_map = {}

                jersey = play.get("player")
                full = None
                ppos = "nieznana"
                for key in _norm_jersey_keys(jersey):
                    if key in roster:
                        full = roster[key]
                        break
                for key in _norm_jersey_keys(jersey):
                    if key in pos_map:
                        ppos = pos_map[key]
                        break
                if ppos == "nieznana":
                    ppos = _normalize_position(play.get("player_position"))

                row = {
                    "set_number": set_num,
                    "exchange_id": str(ex_id),
                    "play_in_exchange": int(play_idx),
                    "point": str(point or ""),
                    "team_symbol": str(team_symbol or ""),
                    "team_name": str(team_name or ""),
                    "player_number": str(jersey or ""),
                    "player_fullname": str(full or play.get("player_fullname") or jersey or "—"),
                    "player_position": ppos,
                    "skill": str(play.get("skill") or ""),
                    "effect": str(play.get("effect") or ""),
                    "start_zone": _norm_zone(play.get("startZone") or play.get("start_zone") or play.get("fromZone")),
                    "end_zone": _norm_zone(play.get("endZone") or play.get("end_zone") or play.get("toZone")),
                    "code": str(play.get("code") or ""),
                    "custom": str(play.get("custom") or ""),
                    "hit_type": str(
                        play.get("hitType")
                        or play.get("ballType")
                        or play.get("receiveType")
                        or play.get("receptionType")
                        or play.get("r_type")
                        or ""
                    ),
                    "skill_type": str(play.get("skillType") or ""),
                    "players": play.get("players"),
                    "combination": str(play.get("combination") or ""),
                    "serve_speed": (
                        parse_serve_speed_from_custom(play.get("custom"))
                        if str(play.get("skill") or "") == "S"
                        else np.nan
                    ),
                    "home_setter_at": str(home_setter or ""),
                    "away_setter_at": str(away_setter or ""),
                    "home_lineup_key": home_lineup_key,
                    "away_lineup_key": away_lineup_key,
                    "home_lineup_json": home_lineup_json,
                    "away_lineup_json": away_lineup_json,
                }
                rows.append(row)

    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows)
    for c in ["set_number", "play_in_exchange", "start_zone", "end_zone", "players", "serve_speed"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def load_vsm_actions(vsm_path: str) -> pd.DataFrame:
    """Public loader: computes file signature and delegates to cached implementation."""
    try:
        sig = _file_signature(str(vsm_path))
    except Exception:
        sig = str(vsm_path)
    return _load_vsm_actions_cached(str(vsm_path), sig)


def db_connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS files_ingested (
            file_sig TEXT PRIMARY KEY,
            source_path TEXT NOT NULL,
            match_id TEXT NOT NULL,
            match_date TEXT,
            season_id TEXT,
            team_home TEXT,
            team_away TEXT,
            rows_count INTEGER NOT NULL DEFAULT 0,
            ingested_at TEXT NOT NULL
        );
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS events (
            file_sig TEXT NOT NULL,
            match_id TEXT NOT NULL,
            match_date TEXT,
            season_id TEXT,
            set_number INTEGER,
            exchange_id TEXT,
            play_in_exchange INTEGER,
            point TEXT,
            team_symbol TEXT,
            team_name TEXT,
            player_number TEXT,
            player_fullname TEXT,
            player_position TEXT,
            skill TEXT,
            effect TEXT,
            start_zone INTEGER,
            end_zone INTEGER,
            code TEXT,
            custom TEXT,
            hit_type TEXT,
            skill_type TEXT,
            players INTEGER,
            combination TEXT,
            serve_speed REAL,
            home_setter_at TEXT,
            away_setter_at TEXT,
            home_lineup_key TEXT,
            away_lineup_key TEXT,
            home_lineup_json TEXT,
            away_lineup_json TEXT
        );
        """
    )
    # Lightweight per-team-per-match summary table for fast league ranking
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS match_team_summary (
            season_id TEXT,
            match_id TEXT NOT NULL,
            match_date TEXT,
            team_name TEXT NOT NULL,
            opponent TEXT,
            location TEXT,
            so_n INTEGER NOT NULL DEFAULT 0,
            so_wins INTEGER NOT NULL DEFAULT 0,
            bp_n INTEGER NOT NULL DEFAULT 0,
            bp_wins INTEGER NOT NULL DEFAULT 0,
            sb_n INTEGER NOT NULL DEFAULT 0,
            sb_wins INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (season_id, match_id, team_name)
        );
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS import_replace_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            logged_at TEXT NOT NULL,
            season_id TEXT,
            match_id TEXT NOT NULL,
            new_file_sig TEXT,
            new_source_path TEXT,
            removed_file_sig TEXT,
            removed_source_path TEXT,
            removed_rows_count INTEGER NOT NULL DEFAULT 0,
            removed_ingested_at TEXT
        );
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS tactical_similarity_cache (
            scope_hash TEXT NOT NULL,
            cache_schema_version INTEGER NOT NULL,
            db_token TEXT NOT NULL,
            profile_type TEXT NOT NULL,
            recent_n INTEGER NOT NULL DEFAULT 0,
            payload_json TEXT NOT NULL,
            row_count INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            PRIMARY KEY (scope_hash, cache_schema_version, db_token, profile_type, recent_n)
        );
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_events_team ON events(team_name);")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_events_player ON events(player_fullname);")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_events_skill ON events(skill);")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_events_match ON events(match_id);")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_events_season_match ON events(season_id, match_id);")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_mts_season_team ON match_team_summary(season_id, team_name);")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_events_match_exchange ON events(match_id, exchange_id);")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_events_match_set_exchange ON events(match_id, set_number, exchange_id);")
    ev_cols = set(str(r[1]) for r in conn.execute("PRAGMA table_info(events)").fetchall())
    if "season_id" not in ev_cols:
        conn.execute("ALTER TABLE events ADD COLUMN season_id TEXT")
    if "custom" not in ev_cols:
        conn.execute("ALTER TABLE events ADD COLUMN custom TEXT")
    if "hit_type" not in ev_cols:
        conn.execute("ALTER TABLE events ADD COLUMN hit_type TEXT")
    if "skill_type" not in ev_cols:
        conn.execute("ALTER TABLE events ADD COLUMN skill_type TEXT")
    if "players" not in ev_cols:
        conn.execute("ALTER TABLE events ADD COLUMN players INTEGER")
    if "combination" not in ev_cols:
        conn.execute("ALTER TABLE events ADD COLUMN combination TEXT")
    if "serve_speed" not in ev_cols:
        conn.execute("ALTER TABLE events ADD COLUMN serve_speed REAL")
    if "home_lineup_key" not in ev_cols:
        conn.execute("ALTER TABLE events ADD COLUMN home_lineup_key TEXT")
    if "away_lineup_key" not in ev_cols:
        conn.execute("ALTER TABLE events ADD COLUMN away_lineup_key TEXT")
    if "home_lineup_json" not in ev_cols:
        conn.execute("ALTER TABLE events ADD COLUMN home_lineup_json TEXT")
    if "away_lineup_json" not in ev_cols:
        conn.execute("ALTER TABLE events ADD COLUMN away_lineup_json TEXT")

    conn.execute("CREATE INDEX IF NOT EXISTS idx_events_home_lineup_key ON events(home_lineup_key);")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_events_away_lineup_key ON events(away_lineup_key);")

    fi_cols = set(str(r[1]) for r in conn.execute("PRAGMA table_info(files_ingested)").fetchall())
    if "season_id" not in fi_cols:
        conn.execute("ALTER TABLE files_ingested ADD COLUMN season_id TEXT")

    # Create season indexes AFTER ensuring the columns exist
    try:
        conn.execute("CREATE INDEX IF NOT EXISTS idx_events_season ON events(season_id);")
    except Exception:
        pass
    try:
        conn.execute("CREATE INDEX IF NOT EXISTS idx_events_season_team ON events(season_id, team_name);")
    except Exception:
        pass
    try:
        conn.execute("CREATE INDEX IF NOT EXISTS idx_files_season ON files_ingested(season_id);")
    except Exception:
        pass
    try:
        conn.execute("CREATE INDEX IF NOT EXISTS idx_files_season_match ON files_ingested(season_id, match_id);")
    except Exception:
        pass
    try:
        conn.execute("CREATE INDEX IF NOT EXISTS idx_replace_log_match ON import_replace_log(season_id, match_id, logged_at);")
    except Exception:
        pass
    try:
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_tactical_sim_cache_lookup "
            "ON tactical_similarity_cache(cache_schema_version, db_token, profile_type, recent_n, created_at)"
        )
    except Exception:
        pass

    conn.commit()


def _delete_file_sig_records(conn: sqlite3.Connection, file_sig: str) -> dict[str, int]:
    sig_txt = str(file_sig or "").strip()
    if not sig_txt:
        return {"files_removed": 0, "events_removed": 0}
    events_removed = int(
        conn.execute("SELECT COUNT(*) FROM events WHERE file_sig = ?", (sig_txt,)).fetchone()[0] or 0
    )
    files_removed = int(
        conn.execute("SELECT COUNT(*) FROM files_ingested WHERE file_sig = ?", (sig_txt,)).fetchone()[0] or 0
    )
    conn.execute("DELETE FROM events WHERE file_sig = ?", (sig_txt,))
    conn.execute("DELETE FROM files_ingested WHERE file_sig = ?", (sig_txt,))
    return {"files_removed": files_removed, "events_removed": events_removed}


def _existing_match_imports(
    conn: sqlite3.Connection,
    season_id: str,
    match_id: str,
    exclude_file_sig: str = "",
) -> pd.DataFrame:
    season_txt = str(season_id or "").strip()
    match_txt = str(match_id or "").strip()
    exclude_sig = str(exclude_file_sig or "").strip()
    if not match_txt:
        return pd.DataFrame(columns=["file_sig", "source_path", "rows_count", "ingested_at", "season_id", "match_id"])

    if season_txt:
        df = pd.read_sql_query(
            """
            SELECT file_sig, source_path, rows_count, ingested_at, season_id, match_id
            FROM files_ingested
            WHERE match_id = ? AND COALESCE(TRIM(season_id), '') = ?
            ORDER BY datetime(ingested_at) DESC, rowid DESC
            """,
            conn,
            params=(match_txt, season_txt),
        )
    else:
        df = pd.read_sql_query(
            """
            SELECT file_sig, source_path, rows_count, ingested_at, season_id, match_id
            FROM files_ingested
            WHERE match_id = ? AND COALESCE(TRIM(season_id), '') = ''
            ORDER BY datetime(ingested_at) DESC, rowid DESC
            """,
            conn,
            params=(match_txt,),
        )
    if df.empty:
        return df
    if exclude_sig:
        df = df[df["file_sig"].astype(str).str.strip() != exclude_sig].copy()
    return df.reset_index(drop=True)


def _delete_match_records(conn: sqlite3.Connection, season_id: str, match_id: str) -> dict[str, int]:
    season_txt = str(season_id or "").strip()
    match_txt = str(match_id or "").strip()
    if not match_txt:
        return {"files_removed": 0, "events_removed": 0}

    if season_txt:
        file_sigs = [
            str(r[0])
            for r in conn.execute(
                """
                SELECT file_sig
                FROM files_ingested
                WHERE match_id = ? AND COALESCE(TRIM(season_id), '') = ?
                """,
                (match_txt, season_txt),
            ).fetchall()
        ]
    else:
        file_sigs = [
            str(r[0])
            for r in conn.execute(
                """
                SELECT file_sig
                FROM files_ingested
                WHERE match_id = ? AND COALESCE(TRIM(season_id), '') = ''
                """,
                (match_txt,),
            ).fetchall()
        ]
    if not file_sigs:
        return {"files_removed": 0, "events_removed": 0}

    placeholders = ",".join("?" for _ in file_sigs)
    events_removed = int(
        conn.execute(
            f"SELECT COUNT(*) FROM events WHERE file_sig IN ({placeholders})",
            tuple(file_sigs),
        ).fetchone()[0]
        or 0
    )
    files_removed = int(len(file_sigs))
    conn.execute(f"DELETE FROM events WHERE file_sig IN ({placeholders})", tuple(file_sigs))
    conn.execute(f"DELETE FROM files_ingested WHERE file_sig IN ({placeholders})", tuple(file_sigs))
    return {"files_removed": files_removed, "events_removed": events_removed}


def _log_match_replacement(
    conn: sqlite3.Connection,
    season_id: str,
    match_id: str,
    new_file_sig: str,
    new_source_path: str,
    removed_df: pd.DataFrame,
) -> int:
    if removed_df is None or removed_df.empty:
        return 0
    logged_at = datetime.now().isoformat(timespec="seconds")
    rows = []
    for _, row in removed_df.iterrows():
        removed_rows = pd.to_numeric(row.get("rows_count"), errors="coerce")
        rows.append(
            (
                logged_at,
                str(season_id or "").strip(),
                str(match_id or "").strip(),
                str(new_file_sig or "").strip(),
                str(new_source_path or "").strip(),
                str(row.get("file_sig", "") or "").strip(),
                str(row.get("source_path", "") or "").strip(),
                int(removed_rows) if pd.notna(removed_rows) else 0,
                str(row.get("ingested_at", "") or "").strip(),
            )
        )
    conn.executemany(
        """
        INSERT INTO import_replace_log
        (logged_at, season_id, match_id, new_file_sig, new_source_path, removed_file_sig, removed_source_path, removed_rows_count, removed_ingested_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        rows,
    )
    return int(len(rows))


def load_recent_replacement_log(conn: sqlite3.Connection, limit: int = 15) -> pd.DataFrame:
    lim = max(1, int(limit))
    return pd.read_sql_query(
        f"""
        SELECT logged_at, season_id, match_id, removed_rows_count, removed_source_path, new_source_path
        FROM import_replace_log
        ORDER BY datetime(logged_at) DESC, id DESC
        LIMIT {lim}
        """,
        conn,
    )


def load_import_health_summary(conn: sqlite3.Connection, replace_days: int = 7) -> dict[str, int]:
    days_n = max(1, int(replace_days))
    base = pd.read_sql_query(
        """
        SELECT
            COUNT(*) AS files_n,
            COUNT(DISTINCT CASE
                WHEN COALESCE(TRIM(match_id), '') <> ''
                THEN COALESCE(TRIM(season_id), '') || '|' || TRIM(match_id)
                ELSE NULL
            END) AS matches_n,
            COALESCE(SUM(rows_count), 0) AS actions_n
        FROM files_ingested
        """,
        conn,
    )
    dup = pd.read_sql_query(
        """
        SELECT COUNT(*) AS duplicate_matches_n
        FROM (
            SELECT COALESCE(TRIM(season_id), '') AS season_id_norm, TRIM(match_id) AS match_id_norm
            FROM files_ingested
            WHERE COALESCE(TRIM(match_id), '') <> ''
            GROUP BY season_id_norm, match_id_norm
            HAVING COUNT(*) > 1
        ) t
        """,
        conn,
    )
    repl = pd.read_sql_query(
        f"""
        SELECT COUNT(DISTINCT COALESCE(TRIM(season_id), '') || '|' || TRIM(match_id)) AS replacements_n
        FROM import_replace_log
        WHERE datetime(logged_at) >= datetime('now', '-{days_n} days')
        """,
        conn,
    )
    out = {
        "files_n": 0,
        "matches_n": 0,
        "actions_n": 0,
        "duplicate_matches_n": 0,
        "replacements_n": 0,
    }
    if not base.empty:
        out["files_n"] = int(pd.to_numeric(base.iloc[0].get("files_n"), errors="coerce") or 0)
        out["matches_n"] = int(pd.to_numeric(base.iloc[0].get("matches_n"), errors="coerce") or 0)
        out["actions_n"] = int(pd.to_numeric(base.iloc[0].get("actions_n"), errors="coerce") or 0)
    if not dup.empty:
        out["duplicate_matches_n"] = int(pd.to_numeric(dup.iloc[0].get("duplicate_matches_n"), errors="coerce") or 0)
    if not repl.empty:
        out["replacements_n"] = int(pd.to_numeric(repl.iloc[0].get("replacements_n"), errors="coerce") or 0)
    return out


def dedupe_match_records(conn: sqlite3.Connection) -> dict[str, int]:
    files_df = pd.read_sql_query(
        """
        SELECT rowid AS _rowid, file_sig, season_id, match_id, ingested_at
        FROM files_ingested
        """,
        conn,
    )
    if files_df.empty:
        return {"matches_deduped": 0, "files_removed": 0, "events_removed": 0, "summary_rows": 0}

    files_df["season_id_norm"] = files_df["season_id"].astype(str).str.strip()
    files_df["match_id_norm"] = files_df["match_id"].astype(str).str.strip()
    files_df = files_df[files_df["match_id_norm"] != ""].copy()
    if files_df.empty:
        return {"matches_deduped": 0, "files_removed": 0, "events_removed": 0, "summary_rows": 0}

    files_df["dedupe_key"] = np.where(
        files_df["season_id_norm"] != "",
        files_df["season_id_norm"] + "|" + files_df["match_id_norm"],
        "__NOSEASON__|" + files_df["match_id_norm"],
    )
    files_df["ingested_at_dt"] = pd.to_datetime(files_df["ingested_at"], errors="coerce")
    files_df = files_df.sort_values(
        ["dedupe_key", "ingested_at_dt", "_rowid"],
        ascending=[True, False, False],
        kind="mergesort",
    )
    dupes = files_df[files_df.duplicated("dedupe_key", keep="first")].copy()
    if dupes.empty:
        summary_rows = rebuild_match_team_summary(conn, season_filter=None)
        conn.commit()
        return {"matches_deduped": 0, "files_removed": 0, "events_removed": 0, "summary_rows": int(summary_rows)}

    remove_sigs = dupes["file_sig"].astype(str).tolist()
    placeholders = ",".join("?" for _ in remove_sigs)
    events_removed = int(
        conn.execute(
            f"SELECT COUNT(*) FROM events WHERE file_sig IN ({placeholders})",
            tuple(remove_sigs),
        ).fetchone()[0]
        or 0
    )
    files_removed = int(len(remove_sigs))
    matches_deduped = int(dupes["dedupe_key"].nunique())
    conn.execute(f"DELETE FROM events WHERE file_sig IN ({placeholders})", tuple(remove_sigs))
    conn.execute(f"DELETE FROM files_ingested WHERE file_sig IN ({placeholders})", tuple(remove_sigs))
    summary_rows = rebuild_match_team_summary(conn, season_filter=None)
    conn.commit()
    return {
        "matches_deduped": matches_deduped,
        "files_removed": files_removed,
        "events_removed": events_removed,
        "summary_rows": int(summary_rows),
    }


def purge_non_pls_records(conn: sqlite3.Connection) -> dict[str, int]:
    cond_files = "NOT (UPPER(match_id) LIKE '%PLS%' OR UPPER(source_path) LIKE '%PLS%')"
    files_removed = int(conn.execute(f"SELECT COUNT(*) FROM files_ingested WHERE {cond_files}").fetchone()[0] or 0)
    conn.execute(f"DELETE FROM files_ingested WHERE {cond_files}")

    cond_events = (
        "UPPER(match_id) NOT LIKE '%PLS%' "
        "OR file_sig NOT IN (SELECT file_sig FROM files_ingested)"
    )
    events_removed = int(conn.execute(f"SELECT COUNT(*) FROM events WHERE {cond_events}").fetchone()[0] or 0)
    conn.execute(f"DELETE FROM events WHERE {cond_events}")
    conn.commit()
    return {"files_removed": files_removed, "events_removed": events_removed}


def normalize_team_names_in_db(conn: sqlite3.Connection) -> tuple[dict[str, int], pd.DataFrame]:
    """Standaryzuje nazwy zespolow w istniejacej bazie.

    Aktualizuje:
    - events.team_name
    - files_ingested.team_home / team_away
    Potem przelicza match_team_summary z juz poprawionych danych.
    """
    ev = pd.read_sql_query(
        "SELECT DISTINCT team_name AS name FROM events WHERE COALESCE(TRIM(team_name), '') <> ''",
        conn,
    )
    fi_h = pd.read_sql_query(
        "SELECT DISTINCT team_home AS name FROM files_ingested WHERE COALESCE(TRIM(team_home), '') <> ''",
        conn,
    )
    fi_a = pd.read_sql_query(
        "SELECT DISTINCT team_away AS name FROM files_ingested WHERE COALESCE(TRIM(team_away), '') <> ''",
        conn,
    )
    names = sorted(
        {
            str(x)
            for x in pd.concat([ev, fi_h, fi_a], ignore_index=True)["name"].dropna().astype(str).tolist()
            if str(x).strip()
        }
    )
    rows: list[dict[str, str]] = []
    for old in names:
        new = normalize_team_name(old)
        if old != new and new:
            rows.append({"old_name": old, "new_name": new})

    if not rows:
        return (
            {
                "name_changes": 0,
                "events_rows_updated": 0,
                "files_rows_updated": 0,
                "summary_rows": 0,
            },
            pd.DataFrame(columns=["old_name", "new_name"]),
        )

    mapping_df = pd.DataFrame(rows).sort_values(["new_name", "old_name"], kind="mergesort").reset_index(drop=True)
    events_rows_updated = 0
    files_rows_updated = 0

    for _, r in mapping_df.iterrows():
        old = str(r["old_name"])
        new = str(r["new_name"])
        if not old or not new or old == new:
            continue
        cur = conn.execute("UPDATE events SET team_name = ? WHERE team_name = ?", (new, old))
        events_rows_updated += int(cur.rowcount or 0)
        cur = conn.execute("UPDATE files_ingested SET team_home = ? WHERE team_home = ?", (new, old))
        files_rows_updated += int(cur.rowcount or 0)
        cur = conn.execute("UPDATE files_ingested SET team_away = ? WHERE team_away = ?", (new, old))
        files_rows_updated += int(cur.rowcount or 0)

    conn.commit()
    summary_rows = rebuild_match_team_summary(conn, season_filter=None)
    stats = {
        "name_changes": int(len(mapping_df)),
        "events_rows_updated": int(events_rows_updated),
        "files_rows_updated": int(files_rows_updated),
        "summary_rows": int(summary_rows),
    }
    return stats, mapping_df


def normalize_player_names_in_db(conn: sqlite3.Connection) -> tuple[dict[str, int], pd.DataFrame]:
    """Standaryzuje player_fullname w tabeli events.

    Strategia:
    - normalizacja spacji i prostych problemow encodingu,
    - grupowanie po kluczu bez diakrytyki/case,
    - wybor kanonicznej wersji (najpierw bez smieciowych znakow, potem najczestsza).
    """
    src = pd.read_sql_query(
        """
        SELECT player_fullname AS old_name, COUNT(*) AS n
        FROM events
        WHERE COALESCE(TRIM(player_fullname), '') <> ''
        GROUP BY player_fullname
        """,
        conn,
    )
    if src.empty:
        return (
            {"name_changes": 0, "events_rows_updated": 0},
            pd.DataFrame(columns=["old_name", "new_name"]),
        )

    src["old_name"] = src["old_name"].astype(str)
    src["name_clean"] = src["old_name"].map(normalize_player_name_value)
    src["pkey"] = src["name_clean"].map(_player_key)
    src = src[src["pkey"].astype(str).str.strip() != ""].copy()
    if src.empty:
        return (
            {"name_changes": 0, "events_rows_updated": 0},
            pd.DataFrame(columns=["old_name", "new_name"]),
        )

    mapping_rows: list[dict[str, str]] = []
    for pkey, g in src.groupby("pkey", observed=True):
        key = str(pkey)
        canonical = PLAYER_KEY_OVERRIDES.get(key, "")
        if not canonical:
            gg = g.copy()
            gg["bad_chars"] = gg["name_clean"].astype(str).str.count(r"[?£¿�]")
            gg = gg.sort_values(["bad_chars", "n", "name_clean"], ascending=[True, False, True], kind="mergesort")
            canonical = str(gg.iloc[0]["name_clean"])
        canonical = normalize_player_name_value(canonical)
        for old in g["old_name"].tolist():
            old_s = str(old)
            if old_s != canonical:
                mapping_rows.append({"old_name": old_s, "new_name": canonical})

    if not mapping_rows:
        return (
            {"name_changes": 0, "events_rows_updated": 0},
            pd.DataFrame(columns=["old_name", "new_name"]),
        )

    mapping_df = (
        pd.DataFrame(mapping_rows)
        .drop_duplicates(["old_name", "new_name"], keep="first")
        .sort_values(["new_name", "old_name"], kind="mergesort")
        .reset_index(drop=True)
    )

    events_rows_updated = 0
    for _, r in mapping_df.iterrows():
        old = str(r["old_name"])
        new = str(r["new_name"])
        if not old or not new or old == new:
            continue
        cur = conn.execute("UPDATE events SET player_fullname = ? WHERE player_fullname = ?", (new, old))
        events_rows_updated += int(cur.rowcount or 0)
    conn.commit()

    stats = {
        "name_changes": int(len(mapping_df)),
        "events_rows_updated": int(events_rows_updated),
    }
    return stats, mapping_df


def team_name_variants_report(events_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    cols_sum = ["canonical_name", "variants_n", "actions_n", "variants"]
    cols_det = ["canonical_name", "old_name", "actions_n"]
    if events_df is None or events_df.empty or "team_name" not in events_df.columns:
        return pd.DataFrame(columns=cols_sum), pd.DataFrame(columns=cols_det)

    d = events_df[["team_name"]].copy()
    d["old_name"] = d["team_name"].astype(str).map(lambda x: re.sub(r"\s+", " ", str(x)).strip())
    d = d[d["old_name"].astype(str) != ""].copy()
    if d.empty:
        return pd.DataFrame(columns=cols_sum), pd.DataFrame(columns=cols_det)

    d["canonical_name"] = d["old_name"].map(normalize_team_name)
    det = (
        d.groupby(["canonical_name", "old_name"], observed=True)
        .size()
        .rename("actions_n")
        .reset_index()
    )
    det = det[det["old_name"].astype(str) != det["canonical_name"].astype(str)].copy()
    if det.empty:
        return pd.DataFrame(columns=cols_sum), pd.DataFrame(columns=cols_det)

    summ = (
        det.groupby("canonical_name", observed=True)
        .agg(
            variants_n=("old_name", "nunique"),
            actions_n=("actions_n", "sum"),
            variants=("old_name", lambda s: " | ".join(sorted({str(x) for x in s})[:8])),
        )
        .reset_index()
        .sort_values(["actions_n", "variants_n", "canonical_name"], ascending=[False, False, True], kind="mergesort")
    )
    det = det.sort_values(["canonical_name", "actions_n", "old_name"], ascending=[True, False, True], kind="mergesort")
    return summ[cols_sum].copy(), det[cols_det].copy()


def player_name_variants_report(events_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    cols_sum = ["team_name", "canonical_name", "variants_n", "actions_n", "variants"]
    cols_det = ["team_name", "canonical_name", "old_name", "actions_n"]
    need = {"team_name", "player_fullname"}
    if events_df is None or events_df.empty or not need.issubset(set(events_df.columns)):
        return pd.DataFrame(columns=cols_sum), pd.DataFrame(columns=cols_det)

    d = events_df[["team_name", "player_fullname"]].copy()
    d["team_name"] = d["team_name"].map(normalize_team_name).astype(str)
    d["old_name"] = d["player_fullname"].astype(str).map(lambda x: re.sub(r"\s+", " ", str(x)).strip())
    d = d[(d["team_name"].astype(str) != "") & (d["old_name"].astype(str) != "")].copy()
    if d.empty:
        return pd.DataFrame(columns=cols_sum), pd.DataFrame(columns=cols_det)

    d["pkey"] = d["old_name"].map(_player_key)
    d = d[~d["pkey"].isin({"", "-", "—", "SUB", "UNKNOWN"})].copy()
    if d.empty:
        return pd.DataFrame(columns=cols_sum), pd.DataFrame(columns=cols_det)

    agg = (
        d.groupby(["team_name", "pkey", "old_name"], observed=True)
        .size()
        .rename("actions_n")
        .reset_index()
    )
    agg["name_clean"] = agg["old_name"].map(normalize_player_name_value)

    rows: list[dict[str, object]] = []
    for (team_name, pkey), g in agg.groupby(["team_name", "pkey"], observed=True):
        key = str(pkey)
        canonical = PLAYER_KEY_OVERRIDES.get(key, "")
        if not canonical:
            cand = (
                g.groupby("name_clean", observed=True)["actions_n"]
                .sum()
                .reset_index()
            )
            cand["bad_chars"] = cand["name_clean"].astype(str).str.count(r"[?£¿�]")
            cand = cand.sort_values(["bad_chars", "actions_n", "name_clean"], ascending=[True, False, True], kind="mergesort")
            canonical = str(cand.iloc[0]["name_clean"])
        canonical = normalize_player_name_value(canonical)

        for _, r in g.iterrows():
            old_name = str(r["old_name"])
            if old_name == canonical:
                continue
            rows.append(
                {
                    "team_name": str(team_name),
                    "canonical_name": str(canonical),
                    "old_name": old_name,
                    "actions_n": int(r["actions_n"]),
                }
            )

    if not rows:
        return pd.DataFrame(columns=cols_sum), pd.DataFrame(columns=cols_det)

    det = (
        pd.DataFrame(rows)
        .groupby(["team_name", "canonical_name", "old_name"], observed=True)["actions_n"]
        .sum()
        .reset_index()
        .sort_values(["actions_n", "team_name", "canonical_name", "old_name"], ascending=[False, True, True, True], kind="mergesort")
    )
    summ = (
        det.groupby(["team_name", "canonical_name"], observed=True)
        .agg(
            variants_n=("old_name", "nunique"),
            actions_n=("actions_n", "sum"),
            variants=("old_name", lambda s: " | ".join(sorted({str(x) for x in s})[:8])),
        )
        .reset_index()
        .sort_values(["actions_n", "variants_n", "team_name", "canonical_name"], ascending=[False, False, True, True], kind="mergesort")
    )
    return summ[cols_sum].copy(), det[cols_det].copy()


# Rebuild fast per-team-per-match summary table from events
def rebuild_match_team_summary(conn: sqlite3.Connection, season_filter: list[str] | None = None) -> int:
    """Rebuild fast per-team-per-match summary table from events.

    Returns number of rows written.
    """
    ev = load_events(conn)
    if ev is None or ev.empty:
        conn.execute("DELETE FROM match_team_summary")
        conn.commit()
        return 0

    if "season_id" not in ev.columns:
        ev["season_id"] = ""
    ev["season_id"] = ev["season_id"].astype(str)
    if season_filter:
        allow = set(str(x) for x in season_filter if str(x).strip())
        ev = ev[ev["season_id"].isin(allow)].copy()
        if ev.empty:
            conn.execute("DELETE FROM match_team_summary")
            conn.commit()
            return 0

    ctx = build_team_exchange_context(ev)
    if ctx is None or ctx.empty:
        conn.execute("DELETE FROM match_team_summary")
        conn.commit()
        return 0

    # Ensure match_date exists for grouping (older contexts may not carry it).
    if "match_date" not in ctx.columns:
        ctx["match_date"] = pd.NA
    if "match_date" in ev.columns:
        md_ev = (
            ev[["match_id", "match_date"]]
            .copy()
            .astype({"match_id": str})
            .drop_duplicates("match_id", keep="last")
        )
        ctx = ctx.merge(md_ev, on="match_id", how="left", suffixes=("", "_ev"))
        if "match_date_ev" in ctx.columns:
            cur = ctx["match_date"].astype(str).str.strip()
            use_old = ctx["match_date"].notna() & (cur != "")
            ctx["match_date"] = np.where(use_old, ctx["match_date"], ctx["match_date_ev"])
            ctx = ctx.drop(columns=["match_date_ev"], errors="ignore")
    if ctx["match_date"].isna().all() or (ctx["match_date"].astype(str).str.strip() == "").all():
        try:
            md_fi = pd.read_sql_query("SELECT match_id, match_date FROM files_ingested", conn).astype({"match_id": str})
            md_fi = md_fi.drop_duplicates("match_id", keep="last")
            ctx = ctx.merge(md_fi, on="match_id", how="left", suffixes=("", "_fi"))
            if "match_date_fi" in ctx.columns:
                cur = ctx["match_date"].astype(str).str.strip()
                use_old = ctx["match_date"].notna() & (cur != "")
                ctx["match_date"] = np.where(use_old, ctx["match_date"], ctx["match_date_fi"])
                ctx = ctx.drop(columns=["match_date_fi"], errors="ignore")
        except Exception:
            pass
    ctx["match_date"] = ctx["match_date"].fillna("").astype(str)

    # location relative to team
    base_is_home = (ctx["team_symbol"].astype(str) == "*")
    ctx["location"] = np.where(base_is_home, "dom", "wyjazd")

    out = (
        ctx.groupby(["season_id", "match_id", "match_date", "team_name", "opponent", "location"], observed=True)
        .agg(
            so_n=("so_n", "sum"),
            so_wins=("so_wins", "sum"),
            bp_n=("bp_n", "sum"),
            bp_wins=("bp_wins", "sum"),
        )
        .reset_index()
    )
    out["sb_n"] = out["so_n"] + out["bp_n"]
    out["sb_wins"] = out["so_wins"] + out["bp_wins"]

    # overwrite table (scoped if season_filter provided)
    if season_filter:
        marks = ",".join(["?"] * len(season_filter))
        conn.execute(f"DELETE FROM match_team_summary WHERE season_id IN ({marks})", tuple(season_filter))
    else:
        conn.execute("DELETE FROM match_team_summary")

    out.to_sql("match_team_summary", conn, if_exists="append", index=False)
    conn.commit()
    return int(len(out))


def ingest_one_vsm(conn: sqlite3.Connection, path: str, force: bool = False, pls_only: bool = True) -> IngestResult:
    p = Path(path).expanduser()
    if not p.exists() or not p.is_file():
        return IngestResult(path=str(p), status="error", message="Plik nie istnieje")
    match_id = _match_id_from_path(str(p))
    season_id = _season_from_path(str(p))
    if bool(pls_only) and (not _is_pls_match(str(p), match_id=match_id)):
        return IngestResult(path=str(p), status="skip", message="Pominieto: nie-PLS", season_id=season_id, match_id=match_id)
    sig = _file_signature(str(p))
    if not force:
        existing = conn.execute("SELECT 1 FROM files_ingested WHERE file_sig = ? LIMIT 1", (sig,)).fetchone()
        if existing:
            return IngestResult(path=str(p), status="skip", message="Plik juz zaciagniety", season_id=season_id, match_id=match_id)

    df = load_vsm_actions(str(p))
    if df is None or df.empty:
        return IngestResult(path=str(p), status="error", message="Brak akcji lub bledny format VSM", season_id=season_id, match_id=match_id)
    if "team_name" in df.columns:
        df["team_name"] = df["team_name"].map(normalize_team_name)
    if "player_fullname" in df.columns:
        df["player_fullname"] = df["player_fullname"].map(normalize_player_name_value)

    match_date = _match_date_from_path(str(p))
    team_home = ""
    team_away = ""
    if "team_symbol" in df.columns and "team_name" in df.columns:
        home_vals = df.loc[df["team_symbol"].astype(str) == "*", "team_name"].dropna().astype(str)
        away_vals = df.loc[df["team_symbol"].astype(str) == "a", "team_name"].dropna().astype(str)
        team_home = home_vals.iloc[0] if len(home_vals) else ""
        team_away = away_vals.iloc[0] if len(away_vals) else ""
    if not team_home or not team_away:
        teams = df["team_name"].dropna().astype(str).unique().tolist() if "team_name" in df.columns else []
        if not team_home:
            team_home = teams[0] if len(teams) > 0 else ""
        if not team_away:
            team_away = teams[1] if len(teams) > 1 else ""
    team_home = normalize_team_name(team_home)
    team_away = normalize_team_name(team_away)

    payload = df.copy()
    payload["file_sig"] = sig
    payload["match_id"] = match_id
    payload["match_date"] = match_date
    payload["season_id"] = season_id
    for c, default in {
        "hit_type": "",
        "skill_type": "",
        "players": np.nan,
        "combination": "",
        "home_lineup_key": "",
        "away_lineup_key": "",
        "home_lineup_json": "",
        "away_lineup_json": "",
    }.items():
        if c not in payload.columns:
            payload[c] = default
    payload = payload[
        [
            "file_sig",
            "match_id",
            "match_date",
            "season_id",
            "set_number",
            "exchange_id",
            "play_in_exchange",
            "point",
            "team_symbol",
            "team_name",
            "player_number",
            "player_fullname",
            "player_position",
            "skill",
            "effect",
            "start_zone",
            "end_zone",
            "code",
            "custom",
            "hit_type",
            "skill_type",
            "players",
            "combination",
            "serve_speed",
            "home_setter_at",
            "away_setter_at",
            "home_lineup_key",
            "away_lineup_key",
            "home_lineup_json",
            "away_lineup_json",
        ]
    ].copy()

    existing_match_rows = _existing_match_imports(conn, season_id, match_id, exclude_file_sig=sig)
    _delete_file_sig_records(conn, sig)
    replace_stats = _delete_match_records(conn, season_id, match_id)
    payload.to_sql("events", conn, if_exists="append", index=False)
    conn.execute(
        """
        INSERT INTO files_ingested
        (file_sig, source_path, match_id, match_date, season_id, team_home, team_away, rows_count, ingested_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            sig,
            str(p.resolve()),
            match_id,
            match_date,
            season_id,
            team_home,
            team_away,
            int(len(payload)),
            datetime.now().isoformat(timespec="seconds"),
        ),
    )
    if not existing_match_rows.empty:
        _log_match_replacement(
            conn,
            season_id=season_id,
            match_id=match_id,
            new_file_sig=sig,
            new_source_path=str(p.resolve()),
            removed_df=existing_match_rows,
        )
    conn.commit()
    replaced_match = bool(not existing_match_rows.empty and int(replace_stats.get("files_removed", 0)) > 0)
    msg = ""
    if replaced_match:
        msg = (
            f"Zastapiono poprzedni import meczu: pliki={int(replace_stats['files_removed'])}, "
            f"akcje={int(replace_stats['events_removed'])}"
        )
    return IngestResult(
        path=str(p),
        status="ok",
        rows=int(len(payload)),
        message=msg,
        season_id=season_id,
        match_id=match_id,
        replaced_match=replaced_match,
        replaced_files=int(replace_stats.get("files_removed", 0)),
        replaced_events=int(replace_stats.get("events_removed", 0)),
    )


def scan_vsm_files(folder: str) -> list[str]:
    root = Path(folder).expanduser()
    if not root.exists() or not root.is_dir():
        return []
    out: list[str] = []
    for p in root.rglob("*.vsm"):
        if p.is_file():
            out.append(str(p.resolve()))
    return sorted(out)


def ingest_folder(conn: sqlite3.Connection, folder: str, force: bool = False, pls_only: bool = True) -> list[IngestResult]:
    files = scan_vsm_files(folder)
    res: list[IngestResult] = []
    for f in files:
        res.append(ingest_one_vsm(conn, f, force=force, pls_only=pls_only))
    return res


def _invalidate_runtime_caches() -> None:
    try:
        st.cache_data.clear()
    except Exception:
        pass
    try:
        st.session_state.pop("_analysis_cache", None)
    except Exception:
        pass
    try:
        st.session_state.pop("_player360_cache", None)
    except Exception:
        pass
    try:
        st.session_state.pop("_opponent_profiler_cache", None)
    except Exception:
        pass
    try:
        st.session_state.pop("_tactical_similarity_cache", None)
    except Exception:
        pass


def _db_cache_token() -> str:
    try:
        stt = DB_PATH.stat()
        return f"{int(stt.st_mtime_ns)}::{int(stt.st_size)}"
    except Exception:
        return "db-missing"


def _tactical_similarity_scope_hash(
    analysis_scope_key: tuple[object, ...],
    recent_n: int = 0,
    profile_type: str = "Zespol",
) -> str:
    raw = repr(
        (
            int(TACTICAL_SIM_CACHE_SCHEMA_VERSION),
            tuple(analysis_scope_key),
            int(recent_n),
            str(profile_type or "Zespol"),
        )
    )
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()


def _serialize_tactical_similarity_df(df: pd.DataFrame) -> str:
    try:
        return df.to_json(orient="split", date_format="iso", force_ascii=False)
    except Exception:
        safe_df = (df.copy() if isinstance(df, pd.DataFrame) else pd.DataFrame()).reset_index(drop=True)
        return safe_df.to_json(orient="split", date_format="iso", force_ascii=False)


def _deserialize_tactical_similarity_df(payload_json: str) -> pd.DataFrame:
    txt = str(payload_json or "").strip()
    if not txt:
        return pd.DataFrame()
    try:
        return pd.read_json(StringIO(txt), orient="split")
    except Exception:
        return pd.DataFrame()


def _load_tactical_similarity_cache_db(
    scope_hash: str,
    db_token: str,
    profile_type: str,
    recent_n: int = 0,
) -> pd.DataFrame | None:
    if not str(scope_hash or "").strip() or not str(db_token or "").strip():
        return None
    conn = db_connect()
    try:
        row = conn.execute(
            """
            SELECT payload_json
            FROM tactical_similarity_cache
            WHERE scope_hash = ?
              AND cache_schema_version = ?
              AND db_token = ?
              AND profile_type = ?
              AND recent_n = ?
            LIMIT 1
            """,
            (
                str(scope_hash).strip(),
                int(TACTICAL_SIM_CACHE_SCHEMA_VERSION),
                str(db_token).strip(),
                str(profile_type or "Zespol").strip(),
                int(recent_n),
            ),
        ).fetchone()
        if not row or row[0] is None:
            return None
        return _deserialize_tactical_similarity_df(str(row[0]))
    except Exception:
        return None
    finally:
        try:
            conn.close()
        except Exception:
            pass


def _store_tactical_similarity_cache_db(
    scope_hash: str,
    db_token: str,
    profile_type: str,
    recent_n: int,
    snapshots_df: pd.DataFrame,
) -> None:
    if not str(scope_hash or "").strip() or not str(db_token or "").strip():
        return
    payload_json = _serialize_tactical_similarity_df(snapshots_df if isinstance(snapshots_df, pd.DataFrame) else pd.DataFrame())
    conn = db_connect()
    try:
        conn.execute(
            """
            INSERT OR REPLACE INTO tactical_similarity_cache (
                scope_hash,
                cache_schema_version,
                db_token,
                profile_type,
                recent_n,
                payload_json,
                row_count,
                created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(scope_hash).strip(),
                int(TACTICAL_SIM_CACHE_SCHEMA_VERSION),
                str(db_token).strip(),
                str(profile_type or "Zespol").strip(),
                int(recent_n),
                payload_json,
                int(len(snapshots_df)) if isinstance(snapshots_df, pd.DataFrame) else 0,
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
        # Keep only the current DB token and current schema to avoid unbounded growth.
        conn.execute(
            "DELETE FROM tactical_similarity_cache WHERE cache_schema_version <> ? OR db_token <> ?",
            (int(TACTICAL_SIM_CACHE_SCHEMA_VERSION), str(db_token).strip()),
        )
        conn.commit()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
    finally:
        try:
            conn.close()
        except Exception:
            pass


@st.cache_data(show_spinner=False)
def _load_events_cached(
    match_ids_key: tuple[str, ...],
    season_ids_key: tuple[str, ...],
    db_token: str,
) -> pd.DataFrame:
    _ = db_token  # part of cache key only
    conn = db_connect()
    try:
        if match_ids_key:
            marks = ",".join(["?"] * len(match_ids_key))
            return pd.read_sql_query(
                f"SELECT rowid AS _rowid, * FROM events WHERE match_id IN ({marks})",
                conn,
                params=list(match_ids_key),
            )
        if season_ids_key:
            marks = ",".join(["?"] * len(season_ids_key))
            return pd.read_sql_query(
                f"SELECT rowid AS _rowid, * FROM events WHERE season_id IN ({marks})",
                conn,
                params=list(season_ids_key),
            )
        return pd.read_sql_query("SELECT rowid AS _rowid, * FROM events", conn)
    finally:
        try:
            conn.close()
        except Exception:
            pass


def load_events(
    conn: sqlite3.Connection,
    match_ids: Iterable[str] | None = None,
    season_ids: Iterable[str] | None = None,
) -> pd.DataFrame:
    ids = tuple(sorted(str(x).strip() for x in (match_ids or []) if str(x).strip()))
    seasons = tuple(sorted(str(x).strip() for x in (season_ids or []) if str(x).strip()))
    return _load_events_cached(ids, seasons, _db_cache_token())


# Helper for loading match metadata with season
def load_match_meta(conn: sqlite3.Connection) -> pd.DataFrame:
    return pd.read_sql_query(
        "SELECT match_id, match_date, season_id, team_home, team_away, rows_count, ingested_at, source_path FROM files_ingested",
        conn,
    )


def _calc_metrics(df: pd.DataFrame, group_cols: list[str]) -> pd.DataFrame:
    cols_out = group_cols + [
        "actions",
        "attack_t",
        "attack_kill",
        "attack_err",
        "attack_block",
        "attack_kill_pct",
        "attack_eff_pct",
        "serve_t",
        "serve_ace",
        "serve_err",
        "serve_ace_pct",
        "rx_t",
        "rx_pos",
        "rx_exc",
        "rx_err",
        "rx_pos_pct",
        "block_t",
        "block_point",
        "block_point_pct",
    ]
    if df is None or df.empty:
        return pd.DataFrame(columns=cols_out)

    d = df.copy()
    for c in group_cols + ["skill", "effect"]:
        if c not in d.columns:
            return pd.DataFrame(columns=cols_out)
    d = d[d["skill"].isin(["A", "S", "R", "B"])].copy()
    if d.empty:
        return pd.DataFrame(columns=cols_out)

    base = d.groupby(group_cols, observed=True).size().rename("actions").reset_index()

    def by_skill(skill: str) -> pd.DataFrame:
        x = d[d["skill"] == skill]
        if x.empty:
            return pd.DataFrame(columns=group_cols + ["t", "kill", "err", "blk", "pos", "exc"])
        return (
            x.groupby(group_cols, observed=True)["effect"]
            .agg(
                t="size",
                kill=lambda s: int((s == "#").sum()),
                err=lambda s: int((s == "=").sum()),
                blk=lambda s: int((s == "/").sum()),
                pos=lambda s: int(((s == "+") | (s == "#")).sum()),
                exc=lambda s: int((s == "#").sum()),
            )
            .reset_index()
        )

    a = by_skill("A").rename(columns={"t": "attack_t", "kill": "attack_kill", "err": "attack_err", "blk": "attack_block"})
    s = by_skill("S").rename(columns={"t": "serve_t", "kill": "serve_ace", "err": "serve_err"})
    r = by_skill("R").rename(columns={"t": "rx_t", "pos": "rx_pos", "exc": "rx_exc", "err": "rx_err"})
    b = by_skill("B").rename(columns={"t": "block_t", "kill": "block_point"})

    out = base.copy()
    out = out.merge(
        a[group_cols + ["attack_t", "attack_kill", "attack_err", "attack_block"]] if not a.empty else pd.DataFrame(columns=group_cols + ["attack_t", "attack_kill", "attack_err", "attack_block"]),
        on=group_cols,
        how="left",
    )
    out = out.merge(
        s[group_cols + ["serve_t", "serve_ace", "serve_err"]] if not s.empty else pd.DataFrame(columns=group_cols + ["serve_t", "serve_ace", "serve_err"]),
        on=group_cols,
        how="left",
    )
    out = out.merge(
        r[group_cols + ["rx_t", "rx_pos", "rx_exc", "rx_err"]] if not r.empty else pd.DataFrame(columns=group_cols + ["rx_t", "rx_pos", "rx_exc", "rx_err"]),
        on=group_cols,
        how="left",
    )
    out = out.merge(
        b[group_cols + ["block_t", "block_point"]] if not b.empty else pd.DataFrame(columns=group_cols + ["block_t", "block_point"]),
        on=group_cols,
        how="left",
    )

    int_cols = [
        "actions",
        "attack_t",
        "attack_kill",
        "attack_err",
        "attack_block",
        "serve_t",
        "serve_ace",
        "serve_err",
        "rx_t",
        "rx_pos",
        "rx_exc",
        "rx_err",
        "block_t",
        "block_point",
    ]
    for c in int_cols:
        out[c] = pd.to_numeric(out.get(c), errors="coerce").fillna(0).round(0).astype(int)

    out["attack_kill_pct"] = np.where(out["attack_t"] > 0, (100.0 * out["attack_kill"] / out["attack_t"]).round(1), np.nan)
    out["attack_eff_pct"] = np.where(out["attack_t"] > 0, (100.0 * (out["attack_kill"] - out["attack_err"] - out["attack_block"]) / out["attack_t"]).round(1), np.nan)
    out["serve_ace_pct"] = np.where(out["serve_t"] > 0, (100.0 * out["serve_ace"] / out["serve_t"]).round(1), np.nan)
    out["rx_pos_pct"] = np.where(out["rx_t"] > 0, (100.0 * out["rx_pos"] / out["rx_t"]).round(1), np.nan)
    out["block_point_pct"] = np.where(out["block_t"] > 0, (100.0 * out["block_point"] / out["block_t"]).round(1), np.nan)
    return out[cols_out].copy()

def add_league_average_row(df: pd.DataFrame, team_col: str = "team_name") -> pd.DataFrame:
    if df is None or df.empty or team_col not in df.columns:
        return df

    res = df.copy()
    # Idempotencja: usuń istniejący wiersz średniej, żeby nie dublować po kolejnych odświeżeniach.
    res = res[res[team_col].astype(str) != LEAGUE_AVG_LABEL].copy()
    avg_row = {team_col: LEAGUE_AVG_LABEL}

    # Ignorujemy kolumny rankingowe (żeby średnia nie dostała np. 8.5 miejsca)
    ignore_cols = ["rank_so", "rank_bp", "rank_x", "rank_clutch", "rank_so_team", "rank_bp_team"]

    for c in res.columns:
        if c == team_col or c in ignore_cols or not pd.api.types.is_numeric_dtype(res[c]):
            continue
        avg_row[c] = res[c].mean()

    # Precyzyjne wyliczenia z sum dla kluczowych metryk
    if "so_n" in res.columns and "so_wins" in res.columns:
        avg_row["so_pct"] = (100.0 * res["so_wins"].sum() / res["so_n"].sum()) if res["so_n"].sum() > 0 else np.nan
    if "bp_n" in res.columns and "bp_wins" in res.columns:
        avg_row["bp_pct"] = (100.0 * res["bp_wins"].sum() / res["bp_n"].sum()) if res["bp_n"].sum() > 0 else np.nan

    if "attack_t" in res.columns and "attack_kill" in res.columns:
        avg_row["attack_kill_pct"] = (100.0 * res["attack_kill"].sum() / res["attack_t"].sum()) if res["attack_t"].sum() > 0 else np.nan
        err = res["attack_err"].sum() if "attack_err" in res.columns else 0
        blk = res["attack_block"].sum() if "attack_block" in res.columns else 0
        avg_row["attack_eff_pct"] = (100.0 * (res["attack_kill"].sum() - err - blk) / res["attack_t"].sum()) if res["attack_t"].sum() > 0 else np.nan

    if "rx_t" in res.columns and "rx_pos" in res.columns:
        avg_row["rx_pos_pct"] = (100.0 * res["rx_pos"].sum() / res["rx_t"].sum()) if res["rx_t"].sum() > 0 else np.nan

    if "serve_t" in res.columns and "serve_ace" in res.columns:
        avg_row["serve_ace_pct"] = (100.0 * res["serve_ace"].sum() / res["serve_t"].sum()) if res["serve_t"].sum() > 0 else np.nan

    # Dodajemy na sam koniec
    avg_df = pd.DataFrame([avg_row])
    return pd.concat([res, avg_df], ignore_index=True)


def add_delta_vs_league_average(
    df: pd.DataFrame,
    team_col: str = "team_name",
    metric_cols: list[str] | None = None,
    rename_map: dict[str, str] | None = None,
) -> pd.DataFrame:
    if df is None or df.empty or team_col not in df.columns:
        return df

    out = df.copy()
    avg_mask = out[team_col].astype(str) == LEAGUE_AVG_LABEL
    if not bool(avg_mask.any()):
        return out

    if metric_cols is None:
        metric_cols = [
            c
            for c in out.columns
            if c != team_col and pd.api.types.is_numeric_dtype(out[c]) and _is_pct_column(c)
        ]
    rename_map = rename_map or {}
    avg_idx = out.index[avg_mask][0]

    for c in metric_cols:
        if c not in out.columns:
            continue
        ref = pd.to_numeric(out.at[avg_idx, c], errors="coerce")
        if pd.isna(ref):
            continue
        delta_name = rename_map.get(c, f"Δ {c} (pp)")
        out[delta_name] = (pd.to_numeric(out[c], errors="coerce") - float(ref)).round(1)
        out.loc[avg_mask, delta_name] = 0.0
    return out


# Globalna funkcja do kolorowania - sprawdza wszystkie kolumny w poszukiwaniu nazwy
def highlight_avg_row(row):
    is_avg = any(str(val) == LEAGUE_AVG_LABEL for val in row.values)
    if is_avg:
        return ["background-color: rgba(255, 215, 0, 0.15); font-weight: bold; color: #FFD700;"] * len(row)
    return [""] * len(row)


def style_avg_delta_table(df: pd.DataFrame, team_col: str = "team_name") -> object:
    if df is None or df.empty:
        return df
    sty = _apply_dark_table_style(df.style, df)
    delta_cols = [c for c in df.columns if str(c).startswith("Δ ")]
    if delta_cols:
        delta_vals = pd.to_numeric(df[delta_cols].stack(), errors="coerce")
        finite_vals = delta_vals[np.isfinite(delta_vals.to_numpy())]
        max_abs = float(np.max(np.abs(finite_vals))) if len(finite_vals) else 0.0
        if not np.isfinite(max_abs) or max_abs <= 0.0:
            max_abs = 1.0
        try:
            sty = sty.background_gradient(subset=delta_cols, cmap="RdYlGn", vmin=-max_abs, vmax=max_abs)
        except Exception:
            pass
    try:
        sty = sty.apply(highlight_avg_row, axis=1)
    except Exception:
        pass
    return sty


def _safe_float(v: object) -> float:
    x = pd.to_numeric(v, errors="coerce")
    try:
        return float(x) if pd.notna(x) else float("nan")
    except Exception:
        return float("nan")


def _fmt_pp_delta(v: float) -> str | None:
    if not np.isfinite(v):
        return None
    return f"{v:+.1f} pp"


def render_overview_kpis(
    files_scope: pd.DataFrame,
    events_scope: pd.DataFrame,
    ranking_df: pd.DataFrame,
    team_metrics: pd.DataFrame,
    base_team: str,
) -> None:
    match_n = int(pd.to_numeric(files_scope.get("match_id"), errors="coerce").notna().sum()) if "match_id" in files_scope.columns else 0
    if "match_id" in files_scope.columns:
        match_n = int(files_scope["match_id"].astype(str).nunique())
    actions_n = int(len(events_scope)) if events_scope is not None else 0
    teams_n = int(events_scope["team_name"].astype(str).nunique()) if events_scope is not None and "team_name" in events_scope.columns else 0

    so_val = bp_val = atk_eff_val = float("nan")
    so_delta = bp_delta = atk_eff_delta = float("nan")

    if ranking_df is not None and not ranking_df.empty and "team_name" in ranking_df.columns:
        r = add_league_average_row(ranking_df.copy(), team_col="team_name")
        b = r[r["team_name"].astype(str) == str(base_team)].head(1)
        a = r[r["team_name"].astype(str) == LEAGUE_AVG_LABEL].head(1)
        if not b.empty:
            so_val = _safe_float(b.iloc[0].get("so_pct"))
            bp_val = _safe_float(b.iloc[0].get("bp_pct"))
        if not b.empty and not a.empty:
            so_delta = so_val - _safe_float(a.iloc[0].get("so_pct"))
            bp_delta = bp_val - _safe_float(a.iloc[0].get("bp_pct"))

    if team_metrics is not None and not team_metrics.empty and "team_name" in team_metrics.columns:
        t = add_league_average_row(team_metrics.copy(), team_col="team_name")
        b2 = t[t["team_name"].astype(str) == str(base_team)].head(1)
        a2 = t[t["team_name"].astype(str) == LEAGUE_AVG_LABEL].head(1)
        if not b2.empty:
            atk_eff_val = _safe_float(b2.iloc[0].get("attack_eff_pct"))
        if not b2.empty and not a2.empty:
            atk_eff_delta = atk_eff_val - _safe_float(a2.iloc[0].get("attack_eff_pct"))

    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("Mecze", f"{match_n}")
    c2.metric("Akcje", f"{actions_n}")
    c3.metric("Zespoly", f"{teams_n}")
    c4.metric("SO% bazowy", "-" if not np.isfinite(so_val) else f"{so_val:.1f}%", delta=_fmt_pp_delta(so_delta))
    c5.metric("BP% bazowy", "-" if not np.isfinite(bp_val) else f"{bp_val:.1f}%", delta=_fmt_pp_delta(bp_delta))
    c6.metric("Atak Eff% bazowy", "-" if not np.isfinite(atk_eff_val) else f"{atk_eff_val:.1f}%", delta=_fmt_pp_delta(atk_eff_delta))

def compare_two_rows(df: pd.DataFrame, entity_col: str, left: str, right: str) -> pd.DataFrame:
    left_row = df[df[entity_col].astype(str) == str(left)].head(1)
    right_row = df[df[entity_col].astype(str) == str(right)].head(1)
    if left_row.empty or right_row.empty:
        return pd.DataFrame()

    metrics = [
        ("Atak Pkt %", "attack_kill_pct"),
        ("Atak Eff %", "attack_eff_pct"),
        ("Serwis Ace %", "serve_ace_pct"),
        ("Rec. +/# %", "rx_pos_pct"),
        ("Blok Pkt %", "block_point_pct"),
        ("Atak T", "attack_t"),
        ("Rec. T", "rx_t"),
        ("Serwis T", "serve_t"),
    ]
    out = []
    for label, key in metrics:
        lv = float(pd.to_numeric(left_row.iloc[0].get(key), errors="coerce")) if pd.notna(pd.to_numeric(left_row.iloc[0].get(key), errors="coerce")) else np.nan
        rv = float(pd.to_numeric(right_row.iloc[0].get(key), errors="coerce")) if pd.notna(pd.to_numeric(right_row.iloc[0].get(key), errors="coerce")) else np.nan
        delta = lv - rv if np.isfinite(lv) and np.isfinite(rv) else np.nan
        out.append({"Metryka": label, left: lv, right: rv, "Delta (A-B)": delta})
    return pd.DataFrame(out)


def _fmt_int_cols(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    out = df.copy()
    for c in cols:
        if c in out.columns:
            out[c] = pd.to_numeric(out[c], errors="coerce").fillna(0).round(0).astype(int)
    return out


def _fmt_display(v: object, kind: str = "num") -> str:
    def _fmt_num(x: float, decimals: int = 1, pct: bool = False) -> str:
        txt = f"{float(x):.{int(decimals)}f}"
        if "." in txt:
            txt = txt.rstrip("0").rstrip(".")
        txt = txt.replace(".", ",")
        return f"{txt}%" if pct else txt

    x = pd.to_numeric(v, errors="coerce")
    if kind == "text":
        return str(v or "").strip()
    if pd.isna(x):
        return "—"
    if kind == "int":
        return f"{int(round(float(x)))}"
    if kind == "pct":
        return _fmt_num(float(x), decimals=1, pct=True)
    if kind == "float2":
        return _fmt_num(float(x), decimals=2, pct=False)
    return _fmt_num(float(x), decimals=1, pct=False)


def _kv_table(rows: list[tuple[str, object, str]]) -> pd.DataFrame:
    data = [{"Metryka": str(label), "Wartosc": _fmt_display(value, kind)} for label, value, kind in rows]
    return pd.DataFrame(data, columns=["Metryka", "Wartosc"])


def _with_sample_badge(df: pd.DataFrame, attempts_col: str, threshold: int, badge_col: str = "Próba") -> pd.DataFrame:
    if df is None or df.empty:
        return df.copy() if isinstance(df, pd.DataFrame) else pd.DataFrame()
    out = df.copy()
    if attempts_col not in out.columns:
        return out
    n = pd.to_numeric(out[attempts_col], errors="coerce").fillna(0)
    thr = int(max(1, threshold))
    out[badge_col] = np.where((n > 0) & (n < thr), f"⚠ n<{thr}", "")
    return out


def _inject_player360_css() -> None:
    st.markdown(
        """
        <style>
        .player360-title{
            margin:0 0 .18rem 0;
            font-size:2.7rem;
            line-height:1.02;
            font-weight:760;
            letter-spacing:.01em;
            color:rgba(248,250,252,.94);
        }
        .player360-subtitle{
            margin:0 0 .8rem 0;
            font-size:.96rem;
            color:rgba(203,213,225,.74);
            font-weight:450;
        }
        .player360-badge-row{
            margin:0 0 .7rem 0;
        }
        .player360-badge{
            display:inline-block;
            padding:.24rem .58rem;
            border-radius:999px;
            background:rgba(148,163,184,.16);
            border:1px solid rgba(148,163,184,.28);
            color:rgba(226,232,240,.94);
            font-size:.8rem;
            font-weight:600;
            letter-spacing:.01em;
        }
        .player360-badge-soft{
            background:rgba(100,116,139,.12);
            border:1px solid rgba(100,116,139,.20);
            color:rgba(226,232,240,.86);
            font-weight:560;
        }
        .player360-badge-row-tight{
            margin:-.12rem 0 .55rem 0;
        }
        div[data-testid="stMetricLabel"] p{
            color:rgba(203,213,225,.76) !important;
            font-weight:500 !important;
            letter-spacing:.01em;
        }
        div[data-testid="stMetricValue"]{
            color:rgba(241,245,249,.94) !important;
            font-weight:600 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _player360_base_badge_html(season_txt: object, label: str = "Sezon bazowy") -> str:
    txt = str(season_txt or "").strip() or "—"
    return (
        '<div class="player360-badge-row player360-badge-row-tight">'
        f'<span class="player360-badge player360-badge-soft">{str(label)}: {txt}</span>'
        "</div>"
    )


def _style_gradient(
    df: pd.DataFrame,
    gradient_specs: list[tuple[list[str], str, float | None, float | None]],
) -> object:
    if df is None or df.empty:
        return df
    sty = df.style
    grad_cols_all: list[str] = []
    for cols, cmap, vmin, vmax in gradient_specs:
        use_cols = [c for c in cols if c in df.columns]
        if not use_cols:
            continue
        grad_cols_all.extend([c for c in use_cols if c not in grad_cols_all])
        kwargs = {"subset": use_cols, "cmap": str(cmap)}
        if vmin is not None:
            kwargs["vmin"] = float(vmin)
        if vmax is not None:
            kwargs["vmax"] = float(vmax)
        sty = sty.background_gradient(**kwargs)
    try:
        if grad_cols_all:
            sty = sty.set_properties(subset=grad_cols_all, **{"font-weight": "500"})
    except Exception:
        pass
    zebra_subset = [c for c in df.columns if c not in set(grad_cols_all)]
    return _apply_dark_table_style(sty, df, zebra=True, zebra_subset=zebra_subset)


def _first_non_empty_str(s: pd.Series) -> str:
    for v in s:
        try:
            if pd.notna(v):
                txt = str(v).strip()
                if txt:
                    return txt
        except Exception:
            continue
    return ""


def build_exchange_summary(events_df: pd.DataFrame) -> pd.DataFrame:
    cols = [
        "match_id",
        "exchange_id",
        "set_number",
        "order_idx",
        "home_setter_at",
        "away_setter_at",
        "serve_effect",
        "home_team",
        "away_team",
        "serving_symbol",
        "receiving_symbol",
        "winner_symbol",
        "serving_team",
        "receiving_team",
    ]
    if events_df is None or events_df.empty:
        return pd.DataFrame(columns=cols)

    d = events_df.copy()
    for c in [
        "match_id",
        "exchange_id",
        "team_symbol",
        "team_name",
        "skill",
        "point",
        "play_in_exchange",
        "set_number",
        "home_setter_at",
        "away_setter_at",
        "_rowid",
    ]:
        if c not in d.columns:
            d[c] = pd.NA
    d["match_id"] = d["match_id"].astype(str)
    d["exchange_id"] = d["exchange_id"].astype(str)
    d["skill"] = d["skill"].astype(str).str.strip().str.upper()
    d["play_in_exchange"] = pd.to_numeric(d["play_in_exchange"], errors="coerce").fillna(0)
    d["set_number"] = pd.to_numeric(d["set_number"], errors="coerce")
    d["_rowid"] = pd.to_numeric(d["_rowid"], errors="coerce")
    # Prefer rowid if present; otherwise build deterministic order from sorted plays
    if d["_rowid"].notna().any():
        d["order_idx"] = d["_rowid"]
    else:
        d = d.sort_values(["match_id", "set_number", "exchange_id", "play_in_exchange"], kind="mergesort")
        d["order_idx"] = d.groupby(["match_id", "set_number"], observed=True).cumcount().astype(float)
    d = d[(d["match_id"].str.strip() != "") & (d["exchange_id"].str.strip() != "")].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    # Ignore synthetic substitution-only exchanges (SUB events without real rally plays).
    # They appear in older VSM files and zaniżają SO/BP, bo mają mianownik bez zwycięzcy.
    d["_is_sub_row"] = (d["skill"] == "SUB").astype(int)
    all_sub_exchange = (
        d.groupby(["match_id", "exchange_id"], observed=True)["_is_sub_row"]
        .transform("min")
        .astype(bool)
    )
    d = d[~all_sub_exchange].copy()
    d = d.drop(columns=["_is_sub_row"], errors="ignore")
    if d.empty:
        return pd.DataFrame(columns=cols)

    home_map = (
        d[d["team_symbol"].astype(str) == "*"]
        .groupby("match_id", observed=True)["team_name"]
        .agg(_first_non_empty_str)
        .rename("home_team")
        .reset_index()
    )
    away_map = (
        d[d["team_symbol"].astype(str) == "a"]
        .groupby("match_id", observed=True)["team_name"]
        .agg(_first_non_empty_str)
        .rename("away_team")
        .reset_index()
    )

    ex = (
        d.sort_values(["match_id", "order_idx", "play_in_exchange"], kind="mergesort")
        .drop_duplicates(["match_id", "exchange_id"], keep="last")
        [[
            "match_id",
            "exchange_id",
            "set_number",
            "order_idx",
            "point",
            "home_setter_at",
            "away_setter_at",
        ]]
        .copy()
    )
    ex = ex.merge(home_map, on="match_id", how="left").merge(away_map, on="match_id", how="left")
    ex["winner_symbol"] = ex["point"].astype(str).where(ex["point"].astype(str).isin(["*", "a"]), "")
    winner_raw = ex["point"].astype(str).str.strip()
    blank_mask = ex["winner_symbol"].astype(str) == ""
    ex.loc[blank_mask & (winner_raw == ex["home_team"].astype(str)), "winner_symbol"] = "*"
    ex.loc[blank_mask & (winner_raw == ex["away_team"].astype(str)), "winner_symbol"] = "a"

    serves = (
        d[d["skill"].astype(str) == "S"]
        .sort_values(["match_id", "order_idx", "play_in_exchange"], kind="mergesort")
        .drop_duplicates(["match_id", "exchange_id"], keep="first")
        [["match_id", "exchange_id", "team_symbol", "effect"]]
        .rename(columns={"team_symbol": "serving_symbol", "effect": "serve_effect"})
    )
    first_play = (
        d.sort_values(["match_id", "order_idx", "play_in_exchange"], kind="mergesort")
        .drop_duplicates(["match_id", "exchange_id"], keep="first")
        [["match_id", "exchange_id", "team_symbol"]]
        .rename(columns={"team_symbol": "first_symbol"})
    )

    ex = ex.merge(serves, on=["match_id", "exchange_id"], how="left")
    ex = ex.merge(first_play, on=["match_id", "exchange_id"], how="left")
    ex["serve_effect"] = ex.get("serve_effect", pd.Series(index=ex.index, dtype=object)).astype(str)
    ex["serving_symbol"] = np.where(
        ex["serving_symbol"].astype(str).isin(["*", "a"]),
        ex["serving_symbol"].astype(str),
        ex["first_symbol"].astype(str),
    )
    ex["serving_symbol"] = ex["serving_symbol"].where(ex["serving_symbol"].isin(["*", "a"]), "")
    ex["receiving_symbol"] = np.where(
        ex["serving_symbol"] == "*",
        "a",
        np.where(ex["serving_symbol"] == "a", "*", ""),
    )
    ex["serving_team"] = np.where(
        ex["serving_symbol"] == "*",
        ex["home_team"],
        np.where(ex["serving_symbol"] == "a", ex["away_team"], ""),
    )
    ex["receiving_team"] = np.where(
        ex["receiving_symbol"] == "*",
        ex["home_team"],
        np.where(ex["receiving_symbol"] == "a", ex["away_team"], ""),
    )
    return ex[cols].copy()


def sub_only_exchange_audit(events_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    overview_cols = [
        "exchanges_total",
        "sub_only_exchanges",
        "valid_exchanges",
        "sub_only_pct",
        "matches_affected",
        "seasons_affected",
    ]
    season_cols = [
        "season_id",
        "matches_n",
        "exchanges_total",
        "sub_only_exchanges",
        "valid_exchanges",
        "sub_only_rows_n",
        "sub_only_pct",
    ]
    match_cols = [
        "season_id",
        "match_id",
        "exchanges_total",
        "sub_only_exchanges",
        "valid_exchanges",
        "sub_only_rows_n",
        "sub_only_pct",
    ]
    if events_df is None or events_df.empty:
        return (
            pd.DataFrame(columns=overview_cols),
            pd.DataFrame(columns=season_cols),
            pd.DataFrame(columns=match_cols),
        )

    d = events_df.copy()
    for c in ["season_id", "match_id", "exchange_id", "skill"]:
        if c not in d.columns:
            d[c] = pd.NA
    d["season_id"] = d["season_id"].astype(str).str.strip()
    d["match_id"] = d["match_id"].astype(str).str.strip()
    d["exchange_id"] = d["exchange_id"].astype(str).str.strip()
    d["skill"] = d["skill"].astype(str).str.strip().str.upper()
    d = d[(d["match_id"] != "") & (d["exchange_id"] != "")].copy()
    if d.empty:
        return (
            pd.DataFrame(columns=overview_cols),
            pd.DataFrame(columns=season_cols),
            pd.DataFrame(columns=match_cols),
        )

    d["_is_sub"] = (d["skill"] == "SUB").astype(int)
    ex = (
        d.groupby(["season_id", "match_id", "exchange_id"], observed=True)
        .agg(
            rows_n=("_is_sub", "size"),
            sub_rows_n=("_is_sub", "sum"),
        )
        .reset_index()
    )
    ex["sub_only_exchange"] = (ex["sub_rows_n"] == ex["rows_n"]).astype(int)
    ex["sub_only_rows_n"] = np.where(ex["sub_only_exchange"] == 1, ex["rows_n"], 0)
    ex["valid_exchange"] = 1 - ex["sub_only_exchange"]

    season = (
        ex.groupby("season_id", observed=True)
        .agg(
            matches_n=("match_id", "nunique"),
            exchanges_total=("exchange_id", "size"),
            sub_only_exchanges=("sub_only_exchange", "sum"),
            valid_exchanges=("valid_exchange", "sum"),
            sub_only_rows_n=("sub_only_rows_n", "sum"),
        )
        .reset_index()
    )
    season["sub_only_pct"] = np.where(
        season["exchanges_total"] > 0,
        (100.0 * season["sub_only_exchanges"] / season["exchanges_total"]).round(2),
        0.0,
    )

    match = (
        ex.groupby(["season_id", "match_id"], observed=True)
        .agg(
            exchanges_total=("exchange_id", "size"),
            sub_only_exchanges=("sub_only_exchange", "sum"),
            valid_exchanges=("valid_exchange", "sum"),
            sub_only_rows_n=("sub_only_rows_n", "sum"),
        )
        .reset_index()
    )
    match["sub_only_pct"] = np.where(
        match["exchanges_total"] > 0,
        (100.0 * match["sub_only_exchanges"] / match["exchanges_total"]).round(2),
        0.0,
    )

    sub_only = ex[ex["sub_only_exchange"] == 1][["season_id", "match_id"]].drop_duplicates()
    overview = pd.DataFrame(
        [
            {
                "exchanges_total": int(len(ex)),
                "sub_only_exchanges": int(ex["sub_only_exchange"].sum()),
                "valid_exchanges": int(ex["valid_exchange"].sum()),
                "sub_only_pct": round(float(100.0 * ex["sub_only_exchange"].sum() / len(ex)), 2) if len(ex) > 0 else 0.0,
                "matches_affected": int(sub_only["match_id"].nunique()) if not sub_only.empty else 0,
                "seasons_affected": int(sub_only["season_id"].nunique()) if not sub_only.empty else 0,
            }
        ]
    )

    season = season[season_cols].copy()
    match = match[match_cols].copy()
    overview = overview[overview_cols].copy()
    return overview, season, match


def so_bp_ranking(events_df: pd.DataFrame) -> pd.DataFrame:
    ex = build_exchange_summary(events_df)
    cols = ["team_name", "exchanges", "so_n", "so_wins", "so_pct", "bp_n", "bp_wins", "bp_pct", "rank_so", "rank_bp"]
    if ex.empty:
        return pd.DataFrame(columns=cols)

    home = ex[["match_id", "exchange_id", "winner_symbol", "serving_symbol", "receiving_symbol", "home_team"]].copy()
    home["team_symbol"] = "*"
    home["team_name"] = home["home_team"]
    away = ex[["match_id", "exchange_id", "winner_symbol", "serving_symbol", "receiving_symbol", "away_team"]].copy()
    away["team_symbol"] = "a"
    away["team_name"] = away["away_team"]
    long_df = pd.concat([home, away], ignore_index=True)
    long_df = long_df[long_df["team_name"].astype(str).str.strip() != ""].copy()
    if long_df.empty:
        return pd.DataFrame(columns=cols)

    long_df["so_n"] = (long_df["receiving_symbol"].astype(str) == long_df["team_symbol"].astype(str)).astype(int)
    long_df["so_wins"] = (
        (long_df["receiving_symbol"].astype(str) == long_df["team_symbol"].astype(str))
        & (long_df["winner_symbol"].astype(str) == long_df["team_symbol"].astype(str))
    ).astype(int)
    long_df["bp_n"] = (long_df["serving_symbol"].astype(str) == long_df["team_symbol"].astype(str)).astype(int)
    long_df["bp_wins"] = (
        (long_df["serving_symbol"].astype(str) == long_df["team_symbol"].astype(str))
        & (long_df["winner_symbol"].astype(str) == long_df["team_symbol"].astype(str))
    ).astype(int)

    out = (
        long_df.groupby("team_name", observed=True)
        .agg(
            exchanges=("exchange_id", "count"),
            so_n=("so_n", "sum"),
            so_wins=("so_wins", "sum"),
            bp_n=("bp_n", "sum"),
            bp_wins=("bp_wins", "sum"),
        )
        .reset_index()
    )
    out["so_pct"] = np.where(out["so_n"] > 0, (100.0 * out["so_wins"] / out["so_n"]).round(1), np.nan)
    out["bp_pct"] = np.where(out["bp_n"] > 0, (100.0 * out["bp_wins"] / out["bp_n"]).round(1), np.nan)
    out["rank_so"] = out["so_pct"].rank(method="min", ascending=False, na_option="bottom").astype("Int64")
    out["rank_bp"] = out["bp_pct"].rank(method="min", ascending=False, na_option="bottom").astype("Int64")
    out = out.sort_values(["rank_so", "rank_bp", "team_name"], kind="mergesort")
    return out[cols].copy()


def so_bp_variant_ranking(events_df: pd.DataFrame) -> pd.DataFrame:
    cols = ["variant", "team_name", "n", "wins", "pct", "rank"]
    ex = build_exchange_summary(events_df)
    if ex.empty:
        return pd.DataFrame(columns=cols)

    home = ex[
        [
            "match_id",
            "exchange_id",
            "winner_symbol",
            "serving_symbol",
            "receiving_symbol",
            "home_team",
            "serve_effect",
        ]
    ].copy()
    home["team_symbol"] = "*"
    home["team_name"] = home["home_team"]
    away = ex[
        [
            "match_id",
            "exchange_id",
            "winner_symbol",
            "serving_symbol",
            "receiving_symbol",
            "away_team",
            "serve_effect",
        ]
    ].copy()
    away["team_symbol"] = "a"
    away["team_name"] = away["away_team"]
    d = pd.concat([home, away], ignore_index=True)
    d = d[d["team_name"].astype(str).str.strip() != ""].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    d["is_so"] = (d["receiving_symbol"].astype(str) == d["team_symbol"].astype(str))
    d["is_bp"] = (d["serving_symbol"].astype(str) == d["team_symbol"].astype(str))
    d["is_win"] = (d["winner_symbol"].astype(str) == d["team_symbol"].astype(str))

    seff = d["serve_effect"].astype(str).str.strip()
    is_ace = seff == "#"
    is_srv_err = seff == "="

    variants = [
        ("SO total", d["is_so"]),
        ("SO bez zepsutej zagrywki rywala", d["is_so"] & (~is_srv_err)),
        ("SO bez asa serwisowego rywala", d["is_so"] & (~is_ace)),
        ("SO clean rally (bez asa i bez bledu S rywala)", d["is_so"] & (~is_ace) & (~is_srv_err)),
        ("BP total", d["is_bp"]),
        ("BP bez asow serwisowych", d["is_bp"] & (~is_ace)),
        ("BP bez zepsutych zagrywek", d["is_bp"] & (~is_srv_err)),
        ("BP clean rally (bez asa i bez bledu S)", d["is_bp"] & (~is_ace) & (~is_srv_err)),
    ]

    out_parts: list[pd.DataFrame] = []
    for label, mask in variants:
        tmp = d.copy()
        tmp["mask"] = mask.astype(int)
        tmp["mask_win"] = (mask & tmp["is_win"]).astype(int)
        g = (
            tmp.groupby("team_name", observed=True)
            .agg(n=("mask", "sum"), wins=("mask_win", "sum"))
            .reset_index()
        )
        g["pct"] = np.where(g["n"] > 0, (100.0 * g["wins"] / g["n"]).round(1), np.nan)
        g["variant"] = str(label)
        g["rank"] = g["pct"].rank(method="min", ascending=False, na_option="bottom").astype("Int64")
        out_parts.append(g[["variant", "team_name", "n", "wins", "pct", "rank"]])

    if not out_parts:
        return pd.DataFrame(columns=cols)
    out = pd.concat(out_parts, ignore_index=True)
    return out[cols].copy()


def base_vs_opponents_so_bp(events_df: pd.DataFrame, base_team: str, opponents: list[str] | None = None) -> pd.DataFrame:
    cols = ["opponent", "matches_n", "so_n", "so_wins", "so_pct", "bp_n", "bp_wins", "bp_pct"]
    if not str(base_team).strip():
        return pd.DataFrame(columns=cols)
    ex = build_exchange_summary(events_df)
    if ex.empty:
        return pd.DataFrame(columns=cols)

    d = ex[(ex["home_team"].astype(str) == str(base_team)) | (ex["away_team"].astype(str) == str(base_team))].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)
    if opponents:
        allowed = set(str(x) for x in opponents if str(x).strip())
        d = d[
            ((d["home_team"].astype(str) == str(base_team)) & (d["away_team"].astype(str).isin(allowed)))
            | ((d["away_team"].astype(str) == str(base_team)) & (d["home_team"].astype(str).isin(allowed)))
        ].copy()
        if d.empty:
            return pd.DataFrame(columns=cols)

    d["base_symbol"] = np.where(d["home_team"].astype(str) == str(base_team), "*", "a")
    d["opponent"] = np.where(d["home_team"].astype(str) == str(base_team), d["away_team"], d["home_team"])
    d["so_n"] = (d["receiving_symbol"].astype(str) == d["base_symbol"].astype(str)).astype(int)
    d["so_wins"] = (
        (d["receiving_symbol"].astype(str) == d["base_symbol"].astype(str))
        & (d["winner_symbol"].astype(str) == d["base_symbol"].astype(str))
    ).astype(int)
    d["bp_n"] = (d["serving_symbol"].astype(str) == d["base_symbol"].astype(str)).astype(int)
    d["bp_wins"] = (
        (d["serving_symbol"].astype(str) == d["base_symbol"].astype(str))
        & (d["winner_symbol"].astype(str) == d["base_symbol"].astype(str))
    ).astype(int)

    out = (
        d.groupby("opponent", observed=True)
        .agg(
            matches_n=("match_id", "nunique"),
            so_n=("so_n", "sum"),
            so_wins=("so_wins", "sum"),
            bp_n=("bp_n", "sum"),
            bp_wins=("bp_wins", "sum"),
        )
        .reset_index()
    )
    out["so_pct"] = np.where(out["so_n"] > 0, (100.0 * out["so_wins"] / out["so_n"]).round(1), np.nan)
    out["bp_pct"] = np.where(out["bp_n"] > 0, (100.0 * out["bp_wins"] / out["bp_n"]).round(1), np.nan)
    out = out.sort_values(["so_pct", "bp_pct"], ascending=[False, False], kind="mergesort")
    return out[cols].copy()


def _filter_matchups(files_df: pd.DataFrame, base_team: str, opponents: list[str] | None = None) -> list[str]:
    if files_df is None or files_df.empty or not str(base_team).strip():
        return []
    f = files_df.copy()
    f["team_home"] = f["team_home"].astype(str)
    f["team_away"] = f["team_away"].astype(str)
    mask_base = (f["team_home"] == str(base_team)) | (f["team_away"] == str(base_team))
    if opponents:
        opp_set = set(str(x) for x in opponents if str(x).strip())
        mask_opp = f["team_home"].isin(opp_set) | f["team_away"].isin(opp_set)
    else:
        mask_opp = True
    out = f[mask_base & mask_opp]["match_id"].astype(str).unique().tolist()
    return sorted(out)


def _default_opponents_for_base(teams: list[str], base_team: str) -> list[str]:
    if not teams:
        return []
    wanted = ["resovia", "luk", "projekt", "olsztyn", "indykpol"]
    out: list[str] = []
    for t in teams:
        if t == base_team:
            continue
        norm = str(t).strip().lower()
        if any(k in norm for k in wanted):
            out.append(t)
    return out


def infer_competition_phase(match_id: object, source_path: object = None) -> str:
    txt = f"{str(match_id or '')} {str(source_path or '')}"
    txt = _fix_mojibake_pl(txt)
    txt = _strip_accents(txt).upper()
    txt = re.sub(r"\s+", " ", txt).strip()
    if not txt:
        return "nieznana"

    playoff_patterns = [
        r"(?:^|\s|-)PO(?:\s|$|-)",
        r"\bPLAY[\s-]?OFF\b",
        r"\bCWIERC(?:FINAL)?\b",
        r"\bPOLFINAL\b",
        r"\bFINAL\b",
        r"\bMECZ O\b",
    ]
    for pat in playoff_patterns:
        if re.search(pat, txt):
            return "playoff"

    if re.search(r"\bPLS\b", txt):
        return "sezon zasadniczy"
    return "nieznana"


def _rotation_to_int(v: object) -> int | None:
    try:
        n = int(pd.to_numeric(v, errors="coerce"))
    except Exception:
        return None
    return n if 1 <= n <= 6 else None


def so_bp_rotation_ranking(events_df: pd.DataFrame) -> pd.DataFrame:
    cols = [
        "team_name",
        "rotation",
        "exchanges",
        "so_n",
        "so_wins",
        "so_pct",
        "bp_n",
        "bp_wins",
        "bp_pct",
        "rank_so_team",
        "rank_bp_team",
    ]
    ex = build_exchange_summary(events_df)
    if ex.empty:
        return pd.DataFrame(columns=cols)

    home = ex[
        [
            "match_id",
            "exchange_id",
            "winner_symbol",
            "serving_symbol",
            "receiving_symbol",
            "home_team",
            "home_setter_at",
        ]
    ].copy()
    home["team_symbol"] = "*"
    home["team_name"] = home["home_team"]
    home["rotation"] = home["home_setter_at"].map(_rotation_to_int)

    away = ex[
        [
            "match_id",
            "exchange_id",
            "winner_symbol",
            "serving_symbol",
            "receiving_symbol",
            "away_team",
            "away_setter_at",
        ]
    ].copy()
    away["team_symbol"] = "a"
    away["team_name"] = away["away_team"]
    away["rotation"] = away["away_setter_at"].map(_rotation_to_int)

    long_df = pd.concat([home, away], ignore_index=True)
    long_df = long_df[
        (long_df["team_name"].astype(str).str.strip() != "")
        & pd.notna(long_df["rotation"])
    ].copy()
    if long_df.empty:
        return pd.DataFrame(columns=cols)

    long_df["rotation"] = long_df["rotation"].astype(int)
    long_df["so_n"] = (long_df["receiving_symbol"].astype(str) == long_df["team_symbol"].astype(str)).astype(int)
    long_df["so_wins"] = (
        (long_df["receiving_symbol"].astype(str) == long_df["team_symbol"].astype(str))
        & (long_df["winner_symbol"].astype(str) == long_df["team_symbol"].astype(str))
    ).astype(int)
    long_df["bp_n"] = (long_df["serving_symbol"].astype(str) == long_df["team_symbol"].astype(str)).astype(int)
    long_df["bp_wins"] = (
        (long_df["serving_symbol"].astype(str) == long_df["team_symbol"].astype(str))
        & (long_df["winner_symbol"].astype(str) == long_df["team_symbol"].astype(str))
    ).astype(int)

    out = (
        long_df.groupby(["team_name", "rotation"], observed=True)
        .agg(
            exchanges=("exchange_id", "count"),
            so_n=("so_n", "sum"),
            so_wins=("so_wins", "sum"),
            bp_n=("bp_n", "sum"),
            bp_wins=("bp_wins", "sum"),
        )
        .reset_index()
    )
    out["so_pct"] = np.where(out["so_n"] > 0, (100.0 * out["so_wins"] / out["so_n"]).round(1), np.nan)
    out["bp_pct"] = np.where(out["bp_n"] > 0, (100.0 * out["bp_wins"] / out["bp_n"]).round(1), np.nan)
    out["rank_so_team"] = (
        out.groupby("team_name", observed=True)["so_pct"].rank(method="min", ascending=False, na_option="bottom").astype("Int64")
    )
    out["rank_bp_team"] = (
        out.groupby("team_name", observed=True)["bp_pct"].rank(method="min", ascending=False, na_option="bottom").astype("Int64")
    )
    out = out.sort_values(["team_name", "rotation"], kind="mergesort")
    return out[cols].copy()


def rotation_wide_table(rotation_df: pd.DataFrame) -> pd.DataFrame:
    cols = ["team_name"]
    for r in [1, 2, 3, 4, 5, 6]:
        cols.extend([f"P{r} exchanges", f"P{r} SO%", f"P{r} BP%"])
    if rotation_df is None or rotation_df.empty:
        return pd.DataFrame(columns=cols)

    d = rotation_df.copy()
    d["rotation"] = pd.to_numeric(d["rotation"], errors="coerce")
    d = d[pd.notna(d["rotation"])].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)
    d["rotation"] = d["rotation"].astype(int)
    teams = sorted(d["team_name"].dropna().astype(str).unique().tolist())
    out = pd.DataFrame({"team_name": teams})

    for r in [1, 2, 3, 4, 5, 6]:
        one = d[d["rotation"] == r][["team_name", "exchanges", "so_pct", "bp_pct"]].copy()
        if one.empty:
            out[f"P{r} exchanges"] = 0
            out[f"P{r} SO%"] = np.nan
            out[f"P{r} BP%"] = np.nan
            continue
        one = one.rename(
            columns={
                "exchanges": f"P{r} exchanges",
                "so_pct": f"P{r} SO%",
                "bp_pct": f"P{r} BP%",
            }
        )[["team_name", f"P{r} exchanges", f"P{r} SO%", f"P{r} BP%"]]
        out = out.merge(one, on="team_name", how="left")

    int_cols = [c for c in out.columns if c.endswith("exchanges")]
    out = _fmt_int_cols(out, int_cols)
    return out.sort_values("team_name", kind="mergesort").reset_index(drop=True)


def build_team_exchange_context(events_df: pd.DataFrame) -> pd.DataFrame:
    cols = [
        "match_id",
        "season_id",
        "exchange_id",
        "set_number",
        "order_idx",
        "team_symbol",
        "team_name",
        "opponent",
        "rotation",
        "opp_rotation",
        "serving_symbol",
        "receiving_symbol",
        "winner_symbol",
        "serve_effect",
        "rx_effect",
        "rx_bucket",
        "serve_bucket",
        "so_n",
        "so_wins",
        "bp_n",
        "bp_wins",
        "team_score_before",
        "opp_score_before",
        "phase",
    ]
    ex = build_exchange_summary(events_df)
    if ex.empty:
        return pd.DataFrame(columns=cols)

    ex = ex.copy()
    # bring season_id from events_df (best-effort)
    if "season_id" in events_df.columns:
        sid = (
            events_df[["match_id", "season_id"]]
            .dropna()
            .astype({"match_id": str, "season_id": str})
            .drop_duplicates("match_id", keep="last")
        )
        ex = ex.merge(sid, on="match_id", how="left")
    else:
        ex["season_id"] = ""

    ex["set_number"] = pd.to_numeric(ex["set_number"], errors="coerce")
    ex["set_grp"] = ex["set_number"].fillna(-1).round(0).astype(int)
    ex["order_idx"] = pd.to_numeric(ex["order_idx"], errors="coerce")
    ex = ex.sort_values(["match_id", "set_grp", "order_idx"], kind="mergesort")
    ex["home_win"] = (ex["winner_symbol"].astype(str) == "*").astype(int)
    ex["away_win"] = (ex["winner_symbol"].astype(str) == "a").astype(int)
    ex["home_score_before"] = ex.groupby(["match_id", "set_grp"], observed=True)["home_win"].cumsum() - ex["home_win"]
    ex["away_score_before"] = ex.groupby(["match_id", "set_grp"], observed=True)["away_win"].cumsum() - ex["away_win"]

    rx = events_df.copy()
    for c in ["match_id", "exchange_id", "team_symbol", "skill", "effect", "play_in_exchange", "_rowid"]:
        if c not in rx.columns:
            rx[c] = pd.NA
    rx["match_id"] = rx["match_id"].astype(str)
    rx["exchange_id"] = rx["exchange_id"].astype(str)
    rx["team_symbol"] = rx["team_symbol"].astype(str)
    rx["play_in_exchange"] = pd.to_numeric(rx["play_in_exchange"], errors="coerce").fillna(0)
    rx["_rowid"] = pd.to_numeric(rx["_rowid"], errors="coerce")
    rx["_ord"] = np.where(rx["_rowid"].notna(), rx["_rowid"], np.arange(len(rx), dtype=float))
    rx = rx[
        (rx["skill"].astype(str) == "R")
        & (rx["team_symbol"].isin(["*", "a"]))
        & (rx["match_id"].str.strip() != "")
        & (rx["exchange_id"].str.strip() != "")
    ].copy()
    if rx.empty:
        rx_first = pd.DataFrame(columns=["match_id", "exchange_id", "team_symbol", "rx_effect"])
    else:
        rx_first = (
            rx.sort_values(["match_id", "exchange_id", "team_symbol", "_ord", "play_in_exchange"], kind="mergesort")
            .drop_duplicates(["match_id", "exchange_id", "team_symbol"], keep="first")
            [["match_id", "exchange_id", "team_symbol", "effect"]]
            .rename(columns={"effect": "rx_effect"})
        )

    base_cols = [
        "match_id",
        "season_id",
        "exchange_id",
        "set_number",
        "order_idx",
        "winner_symbol",
        "serving_symbol",
        "receiving_symbol",
        "serve_effect",
        "home_team",
        "away_team",
        "home_setter_at",
        "away_setter_at",
        "home_score_before",
        "away_score_before",
    ]
    home = ex[base_cols].copy()
    home["team_symbol"] = "*"
    home["team_name"] = home["home_team"]
    home["opponent"] = home["away_team"]
    home["rotation"] = home["home_setter_at"].map(_rotation_to_int)
    home["opp_rotation"] = home["away_setter_at"].map(_rotation_to_int)
    home["team_score_before"] = home["home_score_before"]
    home["opp_score_before"] = home["away_score_before"]

    away = ex[base_cols].copy()
    away["team_symbol"] = "a"
    away["team_name"] = away["away_team"]
    away["opponent"] = away["home_team"]
    away["rotation"] = away["away_setter_at"].map(_rotation_to_int)
    away["opp_rotation"] = away["home_setter_at"].map(_rotation_to_int)
    away["team_score_before"] = away["away_score_before"]
    away["opp_score_before"] = away["home_score_before"]

    d = pd.concat([home, away], ignore_index=True)
    d = d[d["team_name"].astype(str).str.strip() != ""].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    d["match_id"] = d["match_id"].astype(str)
    d["exchange_id"] = d["exchange_id"].astype(str)
    d["team_symbol"] = d["team_symbol"].astype(str)
    d = d.merge(rx_first, on=["match_id", "exchange_id", "team_symbol"], how="left")

    rx_eff = d["rx_effect"].astype(str).str.strip()
    d["rx_bucket"] = np.where(
        rx_eff.isin(["#", "+", "!", "-"]),
        rx_eff,
        "inne",
    )
    seff = d["serve_effect"].astype(str).str.strip()
    d["serve_bucket"] = np.where(
        seff == "#",
        "ace",
        np.where(seff == "=", "srv_err", np.where(seff == "", "unknown", "in_play")),
    )

    d["so_n"] = (d["receiving_symbol"].astype(str) == d["team_symbol"].astype(str)).astype(int)
    d["so_wins"] = (
        (d["receiving_symbol"].astype(str) == d["team_symbol"].astype(str))
        & (d["winner_symbol"].astype(str) == d["team_symbol"].astype(str))
    ).astype(int)
    d["bp_n"] = (d["serving_symbol"].astype(str) == d["team_symbol"].astype(str)).astype(int)
    d["bp_wins"] = (
        (d["serving_symbol"].astype(str) == d["team_symbol"].astype(str))
        & (d["winner_symbol"].astype(str) == d["team_symbol"].astype(str))
    ).astype(int)

    d["team_score_before"] = pd.to_numeric(d["team_score_before"], errors="coerce")
    d["opp_score_before"] = pd.to_numeric(d["opp_score_before"], errors="coerce")
    score_max = np.maximum(d["team_score_before"].fillna(-1), d["opp_score_before"].fillna(-1))
    sn = pd.to_numeric(d["set_number"], errors="coerce")
    d["phase"] = np.where(
        (sn == 5) & (score_max >= 10),
        "TB 10+",
        np.where((sn != 5) & pd.notna(sn) & (score_max >= 20), "20+", "inne"),
    )
    return d[cols].copy()


def xso_xbp_ranking(events_df: pd.DataFrame) -> pd.DataFrame:
    cols = [
        "team_name",
        "so_n",
        "so_wins",
        "so_pct",
        "xso_pct",
        "so_vs_x_pp",
        "bp_n",
        "bp_wins",
        "bp_pct",
        "xbp_pct",
        "bp_vs_x_pp",
        "net_vs_x_pts",
        "x_index",
        "rank_x",
    ]
    d = build_team_exchange_context(events_df)
    if d.empty:
        return pd.DataFrame(columns=cols)

    so = d[d["so_n"] == 1].copy()
    bp = d[d["bp_n"] == 1].copy()
    if so.empty and bp.empty:
        return pd.DataFrame(columns=cols)

    g_so = float(so["so_wins"].sum() / so["so_n"].sum()) if (not so.empty and so["so_n"].sum() > 0) else 0.5
    g_bp = float(bp["bp_wins"].sum() / bp["bp_n"].sum()) if (not bp.empty and bp["bp_n"].sum() > 0) else 0.5
    alpha_ctx = 35.0
    alpha_opp = 50.0

    if not so.empty:
        so["rot_key"] = so["rotation"].map(lambda x: f"P{int(x)}" if pd.notna(x) else "P?")
        so["rx_key"] = so["rx_bucket"].astype(str)
        so_ctx = (
            so.groupby(["rx_key", "rot_key"], observed=True)
            .agg(n=("so_n", "sum"), wins=("so_wins", "sum"))
            .reset_index()
        )
        so_ctx["p_ctx_so"] = (so_ctx["wins"] + alpha_ctx * g_so) / (so_ctx["n"] + alpha_ctx)
        so = so.merge(so_ctx[["rx_key", "rot_key", "p_ctx_so"]], on=["rx_key", "rot_key"], how="left")
    else:
        so["p_ctx_so"] = np.nan

    if not bp.empty:
        bp["rot_key"] = bp["rotation"].map(lambda x: f"P{int(x)}" if pd.notna(x) else "P?")
        bp["srv_key"] = bp["serve_bucket"].astype(str)
        bp_ctx = (
            bp.groupby(["srv_key", "rot_key"], observed=True)
            .agg(n=("bp_n", "sum"), wins=("bp_wins", "sum"))
            .reset_index()
        )
        bp_ctx["p_ctx_bp"] = (bp_ctx["wins"] + alpha_ctx * g_bp) / (bp_ctx["n"] + alpha_ctx)
        bp = bp.merge(bp_ctx[["srv_key", "rot_key", "p_ctx_bp"]], on=["srv_key", "rot_key"], how="left")
    else:
        bp["p_ctx_bp"] = np.nan

    if not bp.empty:
        opp_bp = (
            bp.groupby("team_name", observed=True)
            .agg(n=("bp_n", "sum"), wins=("bp_wins", "sum"))
            .reset_index()
            .rename(columns={"team_name": "opp_team"})
        )
        opp_bp["opp_bp_strength"] = (opp_bp["wins"] + alpha_opp * g_bp) / (opp_bp["n"] + alpha_opp)
        so = so.merge(opp_bp[["opp_team", "opp_bp_strength"]], left_on="opponent", right_on="opp_team", how="left")
        so["p_opp_so"] = 1.0 - pd.to_numeric(so["opp_bp_strength"], errors="coerce")
    else:
        so["p_opp_so"] = np.nan

    if not so.empty:
        opp_so = (
            so.groupby("team_name", observed=True)
            .agg(n=("so_n", "sum"), wins=("so_wins", "sum"))
            .reset_index()
            .rename(columns={"team_name": "opp_team"})
        )
        opp_so["opp_so_strength"] = (opp_so["wins"] + alpha_opp * g_so) / (opp_so["n"] + alpha_opp)
        bp = bp.merge(opp_so[["opp_team", "opp_so_strength"]], left_on="opponent", right_on="opp_team", how="left")
        bp["p_opp_bp"] = 1.0 - pd.to_numeric(bp["opp_so_strength"], errors="coerce")
    else:
        bp["p_opp_bp"] = np.nan

    so["p_ctx_so"] = pd.to_numeric(so.get("p_ctx_so"), errors="coerce").fillna(g_so)
    so["p_opp_so"] = pd.to_numeric(so.get("p_opp_so"), errors="coerce").fillna(g_so)
    so["xso_prob"] = np.clip(0.65 * so["p_ctx_so"] + 0.35 * so["p_opp_so"], 0.02, 0.98)

    bp["p_ctx_bp"] = pd.to_numeric(bp.get("p_ctx_bp"), errors="coerce").fillna(g_bp)
    bp["p_opp_bp"] = pd.to_numeric(bp.get("p_opp_bp"), errors="coerce").fillna(g_bp)
    bp["xbp_prob"] = np.clip(0.65 * bp["p_ctx_bp"] + 0.35 * bp["p_opp_bp"], 0.02, 0.98)

    teams = sorted(d["team_name"].dropna().astype(str).unique().tolist())
    out = pd.DataFrame({"team_name": teams})
    actual = (
        d.groupby("team_name", observed=True)
        .agg(
            so_n=("so_n", "sum"),
            so_wins=("so_wins", "sum"),
            bp_n=("bp_n", "sum"),
            bp_wins=("bp_wins", "sum"),
        )
        .reset_index()
    )
    exp_so = so.groupby("team_name", observed=True)["xso_prob"].sum().rename("xso_wins").reset_index()
    exp_bp = bp.groupby("team_name", observed=True)["xbp_prob"].sum().rename("xbp_wins").reset_index()
    out = out.merge(actual, on="team_name", how="left")
    out = out.merge(exp_so, on="team_name", how="left")
    out = out.merge(exp_bp, on="team_name", how="left")

    for c in ["so_n", "so_wins", "bp_n", "bp_wins"]:
        out[c] = pd.to_numeric(out[c], errors="coerce").fillna(0).round(0).astype(int)
    out["xso_wins"] = pd.to_numeric(out["xso_wins"], errors="coerce").fillna(0.0)
    out["xbp_wins"] = pd.to_numeric(out["xbp_wins"], errors="coerce").fillna(0.0)

    out["so_pct"] = np.where(out["so_n"] > 0, (100.0 * out["so_wins"] / out["so_n"]).round(1), np.nan)
    out["xso_pct"] = np.where(out["so_n"] > 0, (100.0 * out["xso_wins"] / out["so_n"]).round(1), np.nan)
    out["so_vs_x_pp"] = (out["so_pct"] - out["xso_pct"]).round(1)
    out["bp_pct"] = np.where(out["bp_n"] > 0, (100.0 * out["bp_wins"] / out["bp_n"]).round(1), np.nan)
    out["xbp_pct"] = np.where(out["bp_n"] > 0, (100.0 * out["xbp_wins"] / out["bp_n"]).round(1), np.nan)
    out["bp_vs_x_pp"] = (out["bp_pct"] - out["xbp_pct"]).round(1)
    out["net_vs_x_pts"] = ((out["so_wins"] - out["xso_wins"]) + (out["bp_wins"] - out["xbp_wins"])).round(2)
    out["x_index"] = ((out["so_vs_x_pp"].fillna(0.0) + out["bp_vs_x_pp"].fillna(0.0)) / 2.0).round(2)
    out["rank_x"] = out["x_index"].rank(method="min", ascending=False, na_option="bottom").astype("Int64")
    out = out.sort_values(["rank_x", "team_name"], kind="mergesort")
    return out[cols].copy()


def clutch_index_table(events_df: pd.DataFrame) -> pd.DataFrame:
    cols = [
        "team_name",
        "sezon_so_pct",
        "sezon_bp_pct",
        "20+ n",
        "20+ SO%",
        "20+ BP%",
        "TB10+ n",
        "TB10+ SO%",
        "TB10+ BP%",
        "clutch_n",
        "clutch_so_pct",
        "clutch_bp_pct",
        "so_delta_pp",
        "bp_delta_pp",
        "clutch_index",
        "rank_clutch",
    ]
    d = build_team_exchange_context(events_df)
    if d.empty:
        return pd.DataFrame(columns=cols)

    teams = sorted(d["team_name"].dropna().astype(str).unique().tolist())
    out = pd.DataFrame({"team_name": teams})

    def _agg_scope(src: pd.DataFrame, prefix: str) -> pd.DataFrame:
        if src is None or src.empty:
            return pd.DataFrame(columns=["team_name", f"{prefix}_n", f"{prefix}_so_pct", f"{prefix}_bp_pct"])
        g = (
            src.groupby("team_name", observed=True)
            .agg(
                n=("exchange_id", "count"),
                so_n=("so_n", "sum"),
                so_wins=("so_wins", "sum"),
                bp_n=("bp_n", "sum"),
                bp_wins=("bp_wins", "sum"),
            )
            .reset_index()
        )
        g[f"{prefix}_so_pct"] = np.where(g["so_n"] > 0, (100.0 * g["so_wins"] / g["so_n"]).round(1), np.nan)
        g[f"{prefix}_bp_pct"] = np.where(g["bp_n"] > 0, (100.0 * g["bp_wins"] / g["bp_n"]).round(1), np.nan)
        g = g.rename(columns={"n": f"{prefix}_n"})
        return g[["team_name", f"{prefix}_n", f"{prefix}_so_pct", f"{prefix}_bp_pct"]].copy()

    all_df = _agg_scope(d, "sezon")
    c20 = _agg_scope(d[d["phase"].astype(str) == "20+"].copy(), "w20")
    ctb = _agg_scope(d[d["phase"].astype(str) == "TB 10+"].copy(), "tb10")
    clutch = _agg_scope(d[d["phase"].astype(str).isin(["20+", "TB 10+"])].copy(), "clutch")
    reg = _agg_scope(d[d["phase"].astype(str) == "inne"].copy(), "reg")

    for part in [all_df, c20, ctb, clutch, reg]:
        out = out.merge(part, on="team_name", how="left")

    for c in ["sezon_n", "w20_n", "tb10_n", "clutch_n", "reg_n"]:
        if c in out.columns:
            out[c] = pd.to_numeric(out[c], errors="coerce").fillna(0).round(0).astype(int)

    so_ref = pd.to_numeric(out.get("reg_so_pct"), errors="coerce")
    bp_ref = pd.to_numeric(out.get("reg_bp_pct"), errors="coerce")
    so_ref = so_ref.where(pd.notna(so_ref), pd.to_numeric(out.get("sezon_so_pct"), errors="coerce"))
    bp_ref = bp_ref.where(pd.notna(bp_ref), pd.to_numeric(out.get("sezon_bp_pct"), errors="coerce"))
    out["so_delta_pp"] = (pd.to_numeric(out.get("clutch_so_pct"), errors="coerce") - so_ref).round(1)
    out["bp_delta_pp"] = (pd.to_numeric(out.get("clutch_bp_pct"), errors="coerce") - bp_ref).round(1)

    clutch_n = pd.to_numeric(out.get("clutch_n"), errors="coerce").fillna(0.0)
    conf = np.sqrt(clutch_n / (clutch_n + 40.0))
    out["clutch_index"] = (((out["so_delta_pp"].fillna(0.0) + out["bp_delta_pp"].fillna(0.0)) / 2.0) * conf).round(2)
    out["rank_clutch"] = out["clutch_index"].rank(method="min", ascending=False, na_option="bottom").astype("Int64")

    out["20+ n"] = out.get("w20_n")
    out["20+ SO%"] = out.get("w20_so_pct")
    out["20+ BP%"] = out.get("w20_bp_pct")
    out["TB10+ n"] = out.get("tb10_n")
    out["TB10+ SO%"] = out.get("tb10_so_pct")
    out["TB10+ BP%"] = out.get("tb10_bp_pct")
    out = out.sort_values(["rank_clutch", "team_name"], kind="mergesort")
    return out[cols].copy()


def rotation_matchup_table(
    events_df: pd.DataFrame,
    base_team: str,
    opponents: list[str] | None = None,
) -> pd.DataFrame:
    cols = [
        "team_name",
        "opponent",
        "rotation",
        "opp_rotation",
        "exchanges",
        "so_n",
        "so_wins",
        "so_pct",
        "bp_n",
        "bp_wins",
        "bp_pct",
        "sb_n",
        "sb_wins",
        "sb_pct",
    ]
    if not str(base_team).strip():
        return pd.DataFrame(columns=cols)
    d = build_team_exchange_context(events_df)
    if d.empty:
        return pd.DataFrame(columns=cols)
    d = d[d["team_name"].astype(str) == str(base_team)].copy()
    if opponents:
        opp_set = set(str(x) for x in opponents if str(x).strip())
        d = d[d["opponent"].astype(str).isin(opp_set)].copy()
    d = d[pd.notna(d["rotation"]) & pd.notna(d["opp_rotation"])].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)
    d["rotation"] = pd.to_numeric(d["rotation"], errors="coerce").astype(int)
    d["opp_rotation"] = pd.to_numeric(d["opp_rotation"], errors="coerce").astype(int)

    out = (
        d.groupby(["team_name", "opponent", "rotation", "opp_rotation"], observed=True)
        .agg(
            exchanges=("exchange_id", "count"),
            so_n=("so_n", "sum"),
            so_wins=("so_wins", "sum"),
            bp_n=("bp_n", "sum"),
            bp_wins=("bp_wins", "sum"),
        )
        .reset_index()
    )
    out["so_pct"] = np.where(out["so_n"] > 0, (100.0 * out["so_wins"] / out["so_n"]).round(1), np.nan)
    out["bp_pct"] = np.where(out["bp_n"] > 0, (100.0 * out["bp_wins"] / out["bp_n"]).round(1), np.nan)
    out["sb_n"] = out["so_n"] + out["bp_n"]
    out["sb_wins"] = out["so_wins"] + out["bp_wins"]
    out["sb_pct"] = np.where(out["sb_n"] > 0, (100.0 * out["sb_wins"] / out["sb_n"]).round(1), np.nan)
    out = out.sort_values(["rotation", "opp_rotation", "opponent"], kind="mergesort")
    return out[cols].copy()


def rotation_matchup_matrix(detail_df: pd.DataFrame, metric_col: str) -> pd.DataFrame:
    if detail_df is None or detail_df.empty or str(metric_col) not in set(detail_df.columns):
        return pd.DataFrame()
    d = detail_df.copy()
    d["Base"] = d["rotation"].map(lambda x: f"P{int(x)}" if pd.notna(x) else "P?")
    d["Ryw"] = d["opp_rotation"].map(lambda x: f"P{int(x)}" if pd.notna(x) else "P?")
    agg_name = "sum" if str(metric_col) in {"exchanges", "so_n", "bp_n", "sb_n"} else "mean"
    piv = d.pivot_table(index="Base", columns="Ryw", values=str(metric_col), aggfunc=agg_name)
    order = [f"P{i}" for i in [1, 2, 3, 4, 5, 6]]
    piv = piv.reindex(index=order, columns=order)
    return piv.round(1)


def _serve_speed_long(
    events_df: pd.DataFrame,
    group_cols: list[str],
    speed_min: int = 1,
    speed_max: int = 200,
) -> pd.DataFrame:
    cols = group_cols + ["serve_type", "n", "speed_avg", "speed_med", "speed_p90"]
    if events_df is None or events_df.empty:
        return pd.DataFrame(columns=cols)

    d = events_df.copy()
    for c in group_cols + ["skill", "code", "custom", "serve_speed", "hit_type"]:
        if c not in d.columns:
            d[c] = pd.NA
    d = d[d["skill"].astype(str) == "S"].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    d["serve_type"] = _extract_serve_type_series(d["code"], d.get("hit_type"))
    spd_from_col = pd.to_numeric(d.get("serve_speed"), errors="coerce")
    spd_from_custom = d["custom"].apply(parse_serve_speed_from_custom)
    d["serve_speed"] = spd_from_col.where(pd.notna(spd_from_col), spd_from_custom)

    d = d[d["serve_type"].isin(["SQ", "SM", "ST", "SO"])].copy()
    d = d[pd.notna(d["serve_speed"])].copy()
    d["serve_speed"] = pd.to_numeric(d["serve_speed"], errors="coerce")
    d = d[
        (d["serve_speed"] >= float(speed_min))
        & (d["serve_speed"] <= float(speed_max))
    ].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    for c in group_cols:
        d[c] = d[c].astype(str)
    d = d[d[group_cols].apply(lambda r: all(str(x).strip() != "" for x in r), axis=1)].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    by_type = (
        d.groupby(group_cols + ["serve_type"], observed=True)["serve_speed"]
        .agg(
            n="size",
            speed_avg="mean",
            speed_med="median",
            speed_p90=lambda s: float(s.quantile(0.9)) if len(s) else np.nan,
        )
        .reset_index()
    )
    all_types = (
        d.groupby(group_cols, observed=True)["serve_speed"]
        .agg(
            n="size",
            speed_avg="mean",
            speed_med="median",
            speed_p90=lambda s: float(s.quantile(0.9)) if len(s) else np.nan,
        )
        .reset_index()
    )
    all_types["serve_type"] = "ALL"
    out = pd.concat([all_types, by_type], ignore_index=True)
    out["n"] = pd.to_numeric(out["n"], errors="coerce").fillna(0).round(0).astype(int)
    for c in ["speed_avg", "speed_med", "speed_p90"]:
        out[c] = pd.to_numeric(out[c], errors="coerce").round(1)
    return out[cols].copy()


def _serve_speed_wide(long_df: pd.DataFrame, group_cols: list[str]) -> pd.DataFrame:
    cols = group_cols.copy()
    for t in ["ALL", "SQ", "SM", "ST", "SO"]:
        cols.extend([f"{t} n", f"{t} sr", f"{t} med", f"{t} p90"])
    if long_df is None or long_df.empty:
        return pd.DataFrame(columns=cols)

    d = long_df.copy()
    for c in group_cols + ["serve_type", "n", "speed_avg", "speed_med", "speed_p90"]:
        if c not in d.columns:
            return pd.DataFrame(columns=cols)
    base = d[group_cols].drop_duplicates().copy()
    out = base.copy()
    for t in ["ALL", "SQ", "SM", "ST", "SO"]:
        one = d[d["serve_type"].astype(str) == str(t)].copy()
        if one.empty:
            out[f"{t} n"] = 0
            out[f"{t} sr"] = np.nan
            out[f"{t} med"] = np.nan
            out[f"{t} p90"] = np.nan
            continue
        one = one.rename(
            columns={
                "n": f"{t} n",
                "speed_avg": f"{t} sr",
                "speed_med": f"{t} med",
                "speed_p90": f"{t} p90",
            }
        )[group_cols + [f"{t} n", f"{t} sr", f"{t} med", f"{t} p90"]]
        out = out.merge(one, on=group_cols, how="left")
    n_cols = [c for c in out.columns if c.endswith(" n")]
    out = _fmt_int_cols(out, n_cols)
    sort_col = "ALL sr" if "ALL sr" in out.columns else n_cols[0] if n_cols else group_cols[0]
    out = out.sort_values(sort_col, ascending=False, kind="mergesort")
    return out[cols].copy()


SERVE_TYPE_ORDER = ["SQ", "SM", "ST", "SO"]
SERVE_STEP_LABELS = {1: "1.", 2: "2.", 3: "3.", 4: "4+"}
SERVE_TYPE_DISPLAY = {
    "ALL": "ALL",
    "SQ": "JUMP",
    "SM": "FLOAT",
    "ST": "HYBRYD",
    "SO": "VAR",
}


def _serve_type_label(value: object) -> str:
    txt = str(value or "").strip().upper()
    return SERVE_TYPE_DISPLAY.get(txt, txt)


def _rename_serve_type_display_cols(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return df.copy() if isinstance(df, pd.DataFrame) else pd.DataFrame()
    rename_map = {c: _serve_type_label(c) for c in df.columns if str(c).strip().upper() in SERVE_TYPE_DISPLAY}
    return df.rename(columns=rename_map).copy()


def _serve_type_tooltip_html() -> str:
    tip = "JUMP = dawne SQ | FLOAT = dawne SM | HYBRYD = dawne ST | VAR = dawne SO"
    return f"<span title='{tip}' style='cursor:help; opacity:.8; font-size:.9em;'>ⓘ</span>"


def _normalize_attack_skill_type_series(skill_type_s: pd.Series | None, custom_s: pd.Series | None = None) -> pd.Series:
    if skill_type_s is None:
        idx = custom_s.index if custom_s is not None else None
        out = pd.Series("", index=idx, dtype=object)
    else:
        out = skill_type_s.astype(str).str.strip().str.upper().str[:1]
        out = out.where(out.isin(["H", "P", "T"]), "")
    if custom_s is not None:
        custom = custom_s.astype(str).str.strip().str.upper()
        out = out.mask((out == "") & custom.isin(["PUSH", "SOFT"]), "P")
        out = out.mask((out == "") & custom.isin(["TIP", "TIPS"]), "T")
    return out.fillna("")


def _extract_attack_blockers_series(players_s: pd.Series | None, code_s: pd.Series | None = None) -> pd.Series:
    if players_s is None:
        idx = code_s.index if code_s is not None else None
        out = pd.Series(pd.array([pd.NA] * (len(idx) if idx is not None else 0), dtype="Int64"), index=idx)
    else:
        out = pd.to_numeric(players_s, errors="coerce").round().astype("Int64")
        out = out.where(out.isin([0, 1, 2, 3]))
    if code_s is not None:
        fallback = pd.to_numeric(
            code_s.astype(str).str.upper().str.extract(r"H([0-3])(?:\D|$)", expand=False),
            errors="coerce",
        ).astype("Int64")
        out = out.fillna(fallback)
    return out.astype("Int64")


def _attack_skill_type_label(value: object) -> str:
    key = str(value or "").strip().upper()
    return ATTACK_SKILL_TYPE_LABELS.get(key, key or "Wszystkie")


def _attack_blockers_label(value: object) -> str:
    key = str(value or "").strip()
    return ATTACK_BLOCKERS_LABELS.get(key, key or "Wszyscy")


def _prepare_serve_events(events_df: pd.DataFrame) -> pd.DataFrame:
    cols = [
        "match_id",
        "set_number",
        "exchange_id",
        "play_in_exchange",
        "team_name",
        "player_fullname",
        "effect",
        "serve_type",
        "serve_speed",
        "serve_in_run",
        "serve_step",
        "zagrywka_w_serii",
    ]
    if events_df is None or events_df.empty:
        return pd.DataFrame(columns=cols)

    d = events_df.copy()
    need = [
        "match_id",
        "set_number",
        "exchange_id",
        "play_in_exchange",
        "_rowid",
        "team_name",
        "player_fullname",
        "skill",
        "effect",
        "code",
        "custom",
        "serve_speed",
        "hit_type",
    ]
    for c in need:
        if c not in d.columns:
            d[c] = pd.NA
    d["match_id"] = d["match_id"].astype(str)
    d["set_number"] = pd.to_numeric(d["set_number"], errors="coerce")
    d["exchange_id"] = d["exchange_id"].astype(str)
    d["play_in_exchange"] = pd.to_numeric(d["play_in_exchange"], errors="coerce").fillna(0)
    d["_rowid"] = pd.to_numeric(d["_rowid"], errors="coerce")
    d["team_name"] = d["team_name"].astype(str).str.strip()
    d["player_fullname"] = d["player_fullname"].map(normalize_player_name_value).astype(str).str.strip()
    d["skill"] = d["skill"].astype(str).str.strip().str.upper()
    d["effect"] = d["effect"].astype(str).str.strip()
    d = d[d["skill"] == "S"].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    d["serve_type"] = _extract_serve_type_series(d["code"], d.get("hit_type"))
    spd_from_col = pd.to_numeric(d.get("serve_speed"), errors="coerce")
    spd_from_custom = d["custom"].apply(parse_serve_speed_from_custom)
    d["serve_speed"] = spd_from_col.where(pd.notna(spd_from_col), spd_from_custom)
    d["serve_speed"] = pd.to_numeric(d["serve_speed"], errors="coerce")
    d["_ord"] = np.where(d["_rowid"].notna(), d["_rowid"], np.arange(len(d), dtype=float))
    d["_set_sort"] = pd.to_numeric(d["set_number"], errors="coerce").fillna(0)
    d["_ex_sort"] = pd.to_numeric(d["exchange_id"], errors="coerce")
    d = d.sort_values(
        ["match_id", "_set_sort", "_ex_sort", "exchange_id", "play_in_exchange", "_ord"],
        kind="mergesort",
    ).reset_index(drop=True)

    prev = d.shift(1)
    new_run = (
        d["match_id"].ne(prev["match_id"])
        | d["_set_sort"].ne(prev["_set_sort"])
        | d["team_name"].ne(prev["team_name"])
        | d["player_fullname"].ne(prev["player_fullname"])
    )
    d["run_id"] = new_run.cumsum()
    d["serve_in_run"] = d.groupby("run_id", observed=True).cumcount() + 1
    d["serve_step"] = d["serve_in_run"].apply(lambda x: int(x) if int(x) in {1, 2, 3} else 4)
    d["zagrywka_w_serii"] = d["serve_step"].map(SERVE_STEP_LABELS).fillna("")
    return d[cols].copy()


def _serve_type_breakdown_compact_df(serves_df: pd.DataFrame, index_cols: list[str]) -> pd.DataFrame:
    cols = index_cols + SERVE_TYPE_ORDER
    if serves_df is None or serves_df.empty:
        return pd.DataFrame(columns=cols)
    d = serves_df.copy()
    for c in index_cols + ["serve_type", "serve_speed"]:
        if c not in d.columns:
            return pd.DataFrame(columns=cols)
    d["serve_type"] = d["serve_type"].astype(str).str.upper().str.strip()
    d["serve_speed"] = pd.to_numeric(d["serve_speed"], errors="coerce")
    d = d[d["serve_type"].isin(SERVE_TYPE_ORDER) & pd.notna(d["serve_speed"])].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    grp = (
        d.groupby(index_cols + ["serve_type"], observed=True)
        .agg(
            attempts=("serve_type", "size"),
            avg_kmh=("serve_speed", "mean"),
        )
        .reset_index()
    )
    grp["avg_kmh"] = pd.to_numeric(grp["avg_kmh"], errors="coerce").round(1)
    grp["value"] = grp.apply(
        lambda r: f"{int(r['attempts'])}/{round(float(r['avg_kmh']), 1)}" if pd.notna(r["avg_kmh"]) else f"{int(r['attempts'])}/-",
        axis=1,
    )
    piv = grp.pivot(index=index_cols, columns="serve_type", values="value").reset_index()
    for t in SERVE_TYPE_ORDER:
        if t not in piv.columns:
            piv[t] = ""
    return piv[cols].copy()


def serve_speed_rank_table(serves_df: pd.DataFrame, group_cols: list[str]) -> pd.DataFrame:
    cols = group_cols + ["Sr. km/h", "Max km/h", "Proby (z predkoscia)", "Proby (lacznie)", "Pokrycie %"] + SERVE_TYPE_ORDER
    if serves_df is None or serves_df.empty:
        return pd.DataFrame(columns=cols)

    all_d = serves_df.copy()
    for c in group_cols + ["serve_speed"]:
        if c not in all_d.columns:
            return pd.DataFrame(columns=cols)
    for c in group_cols:
        all_d[c] = all_d[c].astype(str).str.strip()
    all_d = all_d[all_d[group_cols].apply(lambda r: all(str(x).strip() != "" for x in r), axis=1)].copy()
    if all_d.empty:
        return pd.DataFrame(columns=cols)

    spd = all_d[pd.notna(pd.to_numeric(all_d["serve_speed"], errors="coerce"))].copy()
    rank_all = all_d.groupby(group_cols, observed=True).size().rename("Proby (lacznie)").reset_index()
    if spd.empty:
        out = rank_all.copy()
        out["Sr. km/h"] = np.nan
        out["Max km/h"] = np.nan
        out["Proby (z predkoscia)"] = 0
        out["Pokrycie %"] = 0.0
        for t in SERVE_TYPE_ORDER:
            out[t] = ""
        return out[cols].copy()

    rank_spd = (
        spd.groupby(group_cols, observed=True)["serve_speed"]
        .agg(
            **{
                "Sr. km/h": "mean",
                "Max km/h": "max",
                "Proby (z predkoscia)": "size",
            }
        )
        .reset_index()
    )
    out = rank_all.merge(rank_spd, on=group_cols, how="left")
    out["Proby (z predkoscia)"] = pd.to_numeric(out["Proby (z predkoscia)"], errors="coerce").fillna(0)
    out["Pokrycie %"] = np.where(
        pd.to_numeric(out["Proby (lacznie)"], errors="coerce").fillna(0) > 0,
        (
            100.0
            * pd.to_numeric(out["Proby (z predkoscia)"], errors="coerce").fillna(0)
            / pd.to_numeric(out["Proby (lacznie)"], errors="coerce").fillna(0)
        ).round(1),
        np.nan,
    )
    compact = _serve_type_breakdown_compact_df(spd, group_cols)
    if not compact.empty:
        out = out.merge(compact, on=group_cols, how="left")
    for t in SERVE_TYPE_ORDER:
        if t not in out.columns:
            out[t] = ""
        out[t] = out[t].fillna("")
    out["Sr. km/h"] = pd.to_numeric(out["Sr. km/h"], errors="coerce").round(1)
    out["Max km/h"] = pd.to_numeric(out["Max km/h"], errors="coerce").round(0)
    out["Proby (z predkoscia)"] = pd.to_numeric(out["Proby (z predkoscia)"], errors="coerce").fillna(0).round(0).astype(int)
    out["Proby (lacznie)"] = pd.to_numeric(out["Proby (lacznie)"], errors="coerce").fillna(0).round(0).astype(int)
    out = out.sort_values(["Sr. km/h", "Proby (z predkoscia)"], ascending=[False, False], kind="mergesort")
    return out[cols].copy()


def _aggregate_serve_effects(src: pd.DataFrame, group_cols: list[str]) -> pd.DataFrame:
    cols = group_cols + ["Serwis T", "Z predkoscia", "Pokrycie %", "Sr. km/h", "Max km/h", "#", "+", "!", "-", "/", "=", "Ace%", "Err%", "Eff%"]
    if src is None or src.empty:
        return pd.DataFrame(columns=cols)
    d = src.copy()
    for c in group_cols + ["effect", "serve_speed"]:
        if c not in d.columns:
            return pd.DataFrame(columns=cols)
    for c in group_cols:
        d[c] = d[c].astype(str).str.strip()
    d = d[d[group_cols].apply(lambda r: all(str(x).strip() != "" for x in r), axis=1)].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)
    eff = d["effect"].astype(str).str.strip()
    d["_ace"] = eff.isin(["#", "A"]).astype(int)
    d["_plus"] = (eff == "+").astype(int)
    d["_bang"] = (eff == "!").astype(int)
    d["_minus"] = (eff == "-").astype(int)
    d["_slash"] = (eff == "/").astype(int)
    d["_err"] = (eff == "=").astype(int)
    d["serve_speed"] = pd.to_numeric(d["serve_speed"], errors="coerce")

    agg = (
        d.groupby(group_cols, observed=True)
        .agg(
            **{
                "Serwis T": ("effect", "size"),
                "Z predkoscia": ("serve_speed", lambda s: int(pd.to_numeric(s, errors="coerce").notna().sum())),
                "Sr. km/h": ("serve_speed", "mean"),
                "Max km/h": ("serve_speed", "max"),
                "#": ("_ace", "sum"),
                "+": ("_plus", "sum"),
                "!": ("_bang", "sum"),
                "-": ("_minus", "sum"),
                "/": ("_slash", "sum"),
                "=": ("_err", "sum"),
            }
        )
        .reset_index()
    )
    agg["Pokrycie %"] = np.where(
        pd.to_numeric(agg["Serwis T"], errors="coerce").fillna(0) > 0,
        (
            100.0
            * pd.to_numeric(agg["Z predkoscia"], errors="coerce").fillna(0)
            / pd.to_numeric(agg["Serwis T"], errors="coerce").fillna(0)
        ).round(1),
        np.nan,
    )
    agg["Ace%"] = np.where(
        pd.to_numeric(agg["Serwis T"], errors="coerce").fillna(0) > 0,
        (100.0 * pd.to_numeric(agg["#"], errors="coerce").fillna(0) / pd.to_numeric(agg["Serwis T"], errors="coerce").fillna(0)).round(1),
        np.nan,
    )
    agg["Err%"] = np.where(
        pd.to_numeric(agg["Serwis T"], errors="coerce").fillna(0) > 0,
        (100.0 * pd.to_numeric(agg["="], errors="coerce").fillna(0) / pd.to_numeric(agg["Serwis T"], errors="coerce").fillna(0)).round(1),
        np.nan,
    )
    agg["Eff%"] = (pd.to_numeric(agg["Ace%"], errors="coerce") - pd.to_numeric(agg["Err%"], errors="coerce")).round(1)
    agg["Sr. km/h"] = pd.to_numeric(agg["Sr. km/h"], errors="coerce").round(1)
    agg["Max km/h"] = pd.to_numeric(agg["Max km/h"], errors="coerce").round(0)
    for c in ["Serwis T", "Z predkoscia", "#", "+", "!", "-", "/", "="]:
        agg[c] = pd.to_numeric(agg[c], errors="coerce").fillna(0).round(0).astype(int)
    return agg[cols].copy()


def serve_type_effect_table(serves_df: pd.DataFrame, group_cols: list[str]) -> pd.DataFrame:
    cols = group_cols + ["Typ", "Serwis T", "Z predkoscia", "Pokrycie %", "Sr. km/h", "Max km/h", "#", "+", "!", "-", "/", "=", "Ace%", "Err%", "Eff%"]
    if serves_df is None or serves_df.empty:
        return pd.DataFrame(columns=cols)
    d = serves_df.copy()
    for c in group_cols + ["serve_type"]:
        if c not in d.columns:
            return pd.DataFrame(columns=cols)

    all_part = _aggregate_serve_effects(d, group_cols)
    if not all_part.empty:
        all_part["Typ"] = "ALL"

    typed = d[d["serve_type"].astype(str).isin(SERVE_TYPE_ORDER)].copy()
    typed_part = _aggregate_serve_effects(typed, group_cols + ["serve_type"])
    if not typed_part.empty:
        typed_part = typed_part.rename(columns={"serve_type": "Typ"})

    out = pd.concat([all_part, typed_part], ignore_index=True) if not all_part.empty or not typed_part.empty else pd.DataFrame(columns=cols)
    if out.empty:
        return pd.DataFrame(columns=cols)
    out["Typ"] = pd.Categorical(out["Typ"], categories=["ALL"] + SERVE_TYPE_ORDER, ordered=True)
    sort_cols = group_cols + ["Typ"] if group_cols else ["Typ"]
    out = out.sort_values(sort_cols, kind="mergesort").reset_index(drop=True)
    out["Typ"] = out["Typ"].astype(str)
    return out[cols].copy()


def serve_run_summary_table(serves_df: pd.DataFrame, group_cols: list[str]) -> pd.DataFrame:
    cols = group_cols + ["zagrywka_w_serii", "Serwis T", "Z predkoscia", "Pokrycie %", "Sr. km/h", "Max km/h", "Aces", "Bledy", "Ace%", "Err%", "Eff%"] + SERVE_TYPE_ORDER
    if serves_df is None or serves_df.empty:
        return pd.DataFrame(columns=cols)
    d = serves_df.copy()
    for c in group_cols + ["serve_step", "zagrywka_w_serii", "effect", "serve_speed"]:
        if c not in d.columns:
            return pd.DataFrame(columns=cols)
    idx_cols = group_cols + ["serve_step", "zagrywka_w_serii"]
    agg = _aggregate_serve_effects(d.rename(columns={"#": "#"}), idx_cols)
    if agg.empty:
        return pd.DataFrame(columns=cols)
    agg = agg.rename(columns={"#": "Aces", "=": "Bledy"})
    agg = agg.drop(columns=["+", "!", "-", "/", "="], errors="ignore")
    agg["serve_step"] = pd.to_numeric(agg["serve_step"], errors="coerce")
    compact = _serve_type_breakdown_compact_df(
        d[pd.notna(pd.to_numeric(d["serve_speed"], errors="coerce"))].copy(),
        idx_cols,
    )
    if not compact.empty:
        compact["serve_step"] = pd.to_numeric(compact["serve_step"], errors="coerce")
        agg = agg.merge(compact, on=idx_cols, how="left")
    for t in SERVE_TYPE_ORDER:
        if t not in agg.columns:
            agg[t] = ""
        agg[t] = agg[t].fillna("")
    agg["serve_step"] = pd.to_numeric(agg["serve_step"], errors="coerce").fillna(99).round(0).astype(int)
    agg["Aces"] = pd.to_numeric(agg["Aces"], errors="coerce").fillna(0).round(0).astype(int)
    agg["Bledy"] = pd.to_numeric(agg["Bledy"], errors="coerce").fillna(0).round(0).astype(int)
    agg = agg.sort_values(group_cols + ["serve_step"], kind="mergesort").drop(columns=["serve_step"], errors="ignore")
    return agg[cols].copy()


def _window_match_ids(match_meta: pd.DataFrame, team_match_ids: list[str], live_match_id: str, window_pick: str) -> list[str]:
    if match_meta is None or match_meta.empty:
        return []
    mm = match_meta.copy()
    mm["match_id"] = mm["match_id"].astype(str)
    mm = mm[mm["match_id"].isin(set(str(x) for x in team_match_ids))].copy()
    mm = mm[mm["match_id"] != str(live_match_id)].copy()
    if mm.empty:
        return []
    mm["match_date_dt"] = pd.to_datetime(mm.get("match_date"), errors="coerce")
    mm = mm.sort_values(["match_date_dt", "match_id"], ascending=[False, False], kind="mergesort")
    if str(window_pick) == "Last 3":
        return mm.head(3)["match_id"].astype(str).tolist()
    if str(window_pick) == "Last 5":
        return mm.head(5)["match_id"].astype(str).tolist()
    return mm["match_id"].astype(str).tolist()


def live_vs_window_table(
    events_df: pd.DataFrame,
    match_meta: pd.DataFrame,
    team_name: str,
    live_match_id: str,
    window_pick: str,
) -> tuple[pd.DataFrame, list[str]]:
    cols = ["Metryka", "LIVE", str(window_pick), "Delta (LIVE-HIST)"]
    if events_df is None or events_df.empty or not str(team_name).strip() or not str(live_match_id).strip():
        return pd.DataFrame(columns=cols), []

    d = events_df.copy()
    d["match_id"] = d["match_id"].astype(str)
    d["team_name"] = d["team_name"].astype(str)
    d = d[d["team_name"] == str(team_name)].copy()
    if d.empty:
        return pd.DataFrame(columns=cols), []

    live_ev = d[d["match_id"] == str(live_match_id)].copy()
    if live_ev.empty:
        return pd.DataFrame(columns=cols), []

    team_ids = d["match_id"].dropna().astype(str).unique().tolist()
    hist_ids = _window_match_ids(match_meta, team_ids, str(live_match_id), str(window_pick))
    hist_ev = d[d["match_id"].isin(set(hist_ids))].copy() if hist_ids else pd.DataFrame(columns=d.columns)

    live_m = _calc_metrics(live_ev, ["team_name"])
    hist_m = _calc_metrics(hist_ev, ["team_name"]) if not hist_ev.empty else pd.DataFrame()
    if live_m.empty:
        return pd.DataFrame(columns=cols), hist_ids

    lrow = live_m.iloc[0]
    hrow = hist_m.iloc[0] if not hist_m.empty else pd.Series(dtype=object)
    pairs = [
        ("Atak Pkt %", "attack_kill_pct"),
        ("Atak Eff %", "attack_eff_pct"),
        ("Rec. +/# %", "rx_pos_pct"),
        ("Serwis Ace %", "serve_ace_pct"),
        ("Blok Pkt %", "block_point_pct"),
        ("Atak T", "attack_t"),
        ("Rec. T", "rx_t"),
        ("Serwis T", "serve_t"),
    ]
    rows = []
    for label, key in pairs:
        lv = pd.to_numeric(lrow.get(key), errors="coerce")
        hv = pd.to_numeric(hrow.get(key), errors="coerce") if len(hrow) else np.nan
        lvf = float(lv) if pd.notna(lv) else np.nan
        hvf = float(hv) if pd.notna(hv) else np.nan
        dlt = lvf - hvf if np.isfinite(lvf) and np.isfinite(hvf) else np.nan
        rows.append(
            {
                "Metryka": label,
                "LIVE": lvf,
                str(window_pick): hvf,
                "Delta (LIVE-HIST)": dlt,
            }
        )
    return pd.DataFrame(rows, columns=cols), hist_ids


def _match_label_map(match_meta: pd.DataFrame, base_team: str) -> dict[str, str]:
    out: dict[str, str] = {}
    if match_meta is None or match_meta.empty:
        return out
    for _, r in match_meta.iterrows():
        mid = str(r.get("match_id", "")).strip()
        if not mid:
            continue
        md = str(r.get("match_date", "") or "")
        h = str(r.get("team_home", "") or "")
        a = str(r.get("team_away", "") or "")
        if h == str(base_team):
            opp = a
        elif a == str(base_team):
            opp = h
        else:
            opp = f"{h} vs {a}".strip()
        out[mid] = f"{md} | {base_team} vs {opp} | {mid}"
    return out


def build_report_csv(sections: list[tuple[str, pd.DataFrame]]) -> bytes:
    s = StringIO()
    s.write(f"VCompare report generated at,{datetime.now().isoformat(timespec='seconds')}\n\n")
    for title, df in sections:
        s.write(f"## {title}\n")
        if df is None or df.empty:
            s.write("(empty)\n\n")
            continue
        df.to_csv(s, index=False)
        s.write("\n")
    return s.getvalue().encode("utf-8")


def build_report_pdf(sections: list[tuple[str, pd.DataFrame]], report_title: str) -> bytes | None:
    try:
        import matplotlib.pyplot as plt
        from matplotlib.backends.backend_pdf import PdfPages
    except Exception:
        return None

    buf = BytesIO()
    with PdfPages(buf) as pdf:
        fig = plt.figure(figsize=(11.69, 8.27))
        ax = fig.add_subplot(111)
        ax.axis("off")
        ax.text(0.01, 0.95, report_title, fontsize=18, weight="bold", va="top")
        ax.text(0.01, 0.90, f"Generated: {datetime.now().isoformat(timespec='seconds')}", fontsize=10, va="top")
        ax.text(0.01, 0.84, "Sections:", fontsize=11, va="top")
        y = 0.80
        for i, (title, _) in enumerate(sections, start=1):
            ax.text(0.03, y, f"{i}. {title}", fontsize=10, va="top")
            y -= 0.04
            if y < 0.1:
                break
        pdf.savefig(fig, bbox_inches="tight")
        plt.close(fig)

        for title, df in sections:
            fig = plt.figure(figsize=(11.69, 8.27))
            ax = fig.add_subplot(111)
            ax.axis("off")
            ax.set_title(title, fontsize=12, loc="left")
            if df is None or df.empty:
                ax.text(0.01, 0.92, "(empty)", fontsize=10, va="top")
            else:
                show = df.copy()
                if len(show) > 24:
                    show = show.head(24)
                if show.shape[1] > 10:
                    show = show.iloc[:, :10]
                for c in show.columns:
                    if pd.api.types.is_float_dtype(show[c]):
                        show[c] = show[c].round(2)
                table = ax.table(
                    cellText=show.astype(str).values,
                    colLabels=list(show.columns),
                    cellLoc="center",
                    loc="center",
                )
                table.auto_set_font_size(False)
                table.set_fontsize(8)
                table.scale(1, 1.25)
            pdf.savefig(fig, bbox_inches="tight")
            plt.close(fig)
    buf.seek(0)
    return buf.getvalue()


def _pct(wins: float, attempts: float) -> float:
    if attempts <= 0:
        return float("nan")
    return round(100.0 * wins / attempts, 1)


def h2h_per_opponent(
    events_df: pd.DataFrame,
    base_team: str,
    opponents: list[str] | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    match_cols = [
        "opponent",
        "matches_n",
        "home_n",
        "away_n",
        "match_wins",
        "match_losses",
        "so_pct",
        "bp_pct",
    ]
    set_cols = [
        "opponent",
        "S1_pct",
        "S1_n",
        "S2_pct",
        "S2_n",
        "S3_pct",
        "S3_n",
        "S4_pct",
        "S4_n",
        "TB_pct",
        "TB_n",
    ]
    if not str(base_team).strip():
        return pd.DataFrame(columns=match_cols), pd.DataFrame(columns=set_cols)

    ex = build_exchange_summary(events_df)
    if ex.empty:
        return pd.DataFrame(columns=match_cols), pd.DataFrame(columns=set_cols)

    d = ex[(ex["home_team"].astype(str) == str(base_team)) | (ex["away_team"].astype(str) == str(base_team))].copy()
    if opponents:
        opp_set = set(str(x) for x in opponents if str(x).strip())
        d = d[
            ((d["home_team"].astype(str) == str(base_team)) & (d["away_team"].astype(str).isin(opp_set)))
            | ((d["away_team"].astype(str) == str(base_team)) & (d["home_team"].astype(str).isin(opp_set)))
        ].copy()
    if d.empty:
        return pd.DataFrame(columns=match_cols), pd.DataFrame(columns=set_cols)

    d["base_symbol"] = np.where(d["home_team"].astype(str) == str(base_team), "*", "a")
    d["opponent"] = np.where(d["home_team"].astype(str) == str(base_team), d["away_team"], d["home_team"])
    d["location"] = np.where(d["base_symbol"] == "*", "dom", "wyjazd")

    sw = d[d["winner_symbol"].astype(str).isin(["*", "a"])].copy()
    sw["set_number"] = pd.to_numeric(sw["set_number"], errors="coerce")
    sw = sw[pd.notna(sw["set_number"])].copy()
    sw["set_number"] = sw["set_number"].astype(int)
    if sw.empty:
        return pd.DataFrame(columns=match_cols), pd.DataFrame(columns=set_cols)

    set_points = (
        sw.groupby(["match_id", "set_number", "winner_symbol"], observed=True)
        .size()
        .rename("pts")
        .reset_index()
        .sort_values(["match_id", "set_number", "pts"], ascending=[True, True, False], kind="mergesort")
        .drop_duplicates(["match_id", "set_number"], keep="first")
    )
    match_info = (
        d[["match_id", "opponent", "base_symbol", "location"]]
        .drop_duplicates("match_id", keep="last")
        .copy()
    )
    set_points = set_points.merge(match_info, on="match_id", how="left")
    set_points["base_set_win"] = (set_points["winner_symbol"].astype(str) == set_points["base_symbol"].astype(str)).astype(int)

    match_result = (
        set_points.groupby(["match_id", "opponent", "location"], observed=True)
        .agg(
            base_sets_won=("base_set_win", "sum"),
            sets_played=("set_number", "count"),
        )
        .reset_index()
    )
    match_result["opp_sets_won"] = match_result["sets_played"] - match_result["base_sets_won"]
    match_result["match_win"] = (match_result["base_sets_won"] > match_result["opp_sets_won"]).astype(int)

    summary = (
        match_result.groupby("opponent", observed=True)
        .agg(
            matches_n=("match_id", "nunique"),
            home_n=("location", lambda s: int((s.astype(str) == "dom").sum())),
            away_n=("location", lambda s: int((s.astype(str) == "wyjazd").sum())),
            match_wins=("match_win", "sum"),
        )
        .reset_index()
    )
    summary["match_losses"] = summary["matches_n"] - summary["match_wins"]

    sb = base_vs_opponents_so_bp(events_df, base_team=base_team, opponents=opponents)
    if not sb.empty:
        summary = summary.merge(sb[["opponent", "so_pct", "bp_pct"]], on="opponent", how="left")
    else:
        summary["so_pct"] = np.nan
        summary["bp_pct"] = np.nan
    summary = summary[match_cols].sort_values(["match_wins", "matches_n"], ascending=[False, False], kind="mergesort")

    set_points["set_grp"] = set_points["set_number"].map(lambda x: "TB" if int(x) == 5 else f"S{int(x)}")
    set_grp = (
        set_points.groupby(["opponent", "set_grp"], observed=True)
        .agg(n=("set_number", "count"), wins=("base_set_win", "sum"))
        .reset_index()
    )
    set_grp["pct"] = np.where(set_grp["n"] > 0, (100.0 * set_grp["wins"] / set_grp["n"]).round(1), np.nan)

    parts = []
    wanted = ["S1", "S2", "S3", "S4", "TB"]
    for grp in wanted:
        one = set_grp[set_grp["set_grp"] == grp][["opponent", "pct", "n"]].copy()
        one = one.rename(columns={"pct": f"{grp}_pct", "n": f"{grp}_n"})
        parts.append(one)

    set_out = summary[["opponent"]].drop_duplicates().copy()
    for p in parts:
        set_out = set_out.merge(p, on="opponent", how="left")
    for c in [x for x in set_cols if x.endswith("_n")]:
        if c in set_out.columns:
            set_out[c] = pd.to_numeric(set_out[c], errors="coerce").fillna(0).round(0).astype(int)
    set_out = set_out[set_cols].copy()

    return summary, set_out


def build_team_exchange_outcomes(events_df: pd.DataFrame) -> pd.DataFrame:
    cols = [
        "match_id",
        "exchange_id",
        "set_number",
        "order_idx",
        "team_symbol",
        "team_name",
        "so_n",
        "so_wins",
        "bp_n",
        "bp_wins",
        "seq_idx",
    ]
    ex = build_exchange_summary(events_df)
    if ex.empty:
        return pd.DataFrame(columns=cols)

    home = ex[
        [
            "match_id",
            "exchange_id",
            "set_number",
            "order_idx",
            "winner_symbol",
            "serving_symbol",
            "receiving_symbol",
            "home_team",
        ]
    ].copy()
    home["team_symbol"] = "*"
    home["team_name"] = home["home_team"]

    away = ex[
        [
            "match_id",
            "exchange_id",
            "set_number",
            "order_idx",
            "winner_symbol",
            "serving_symbol",
            "receiving_symbol",
            "away_team",
        ]
    ].copy()
    away["team_symbol"] = "a"
    away["team_name"] = away["away_team"]

    d = pd.concat([home, away], ignore_index=True)
    d = d[d["team_name"].astype(str).str.strip() != ""].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    d["so_n"] = (d["receiving_symbol"].astype(str) == d["team_symbol"].astype(str)).astype(int)
    d["so_wins"] = (
        (d["receiving_symbol"].astype(str) == d["team_symbol"].astype(str))
        & (d["winner_symbol"].astype(str) == d["team_symbol"].astype(str))
    ).astype(int)
    d["bp_n"] = (d["serving_symbol"].astype(str) == d["team_symbol"].astype(str)).astype(int)
    d["bp_wins"] = (
        (d["serving_symbol"].astype(str) == d["team_symbol"].astype(str))
        & (d["winner_symbol"].astype(str) == d["team_symbol"].astype(str))
    ).astype(int)
    d = d.sort_values(["match_id", "order_idx", "set_number", "exchange_id"], kind="mergesort")
    d["seq_idx"] = d.groupby(["match_id", "team_name"], observed=True).cumcount() + 1
    return d[cols].copy()


def substitution_impact_so_bp(
    events_df: pd.DataFrame,
    team_name: str | None = None,
    window_size: int = 12,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    det_cols = [
        "team_name",
        "match_id",
        "set_number",
        "sub_label",
        "window_n",
        "so_pre_pct",
        "so_post_pct",
        "delta_so_pp",
        "bp_pre_pct",
        "bp_post_pct",
        "delta_bp_pp",
        "impact_pp",
    ]
    agg_cols = [
        "player_in",
        "changes_n",
        "avg_delta_so_pp",
        "avg_delta_bp_pp",
        "avg_impact_pp",
    ]
    if events_df is None or events_df.empty:
        return pd.DataFrame(columns=det_cols), pd.DataFrame(columns=agg_cols)

    d = events_df.copy()
    d["skill"] = d["skill"].astype(str)
    subs = d[d["skill"] == "SUB"].copy()
    if team_name and str(team_name).strip():
        subs = subs[subs["team_name"].astype(str) == str(team_name)].copy()
    if subs.empty:
        return pd.DataFrame(columns=det_cols), pd.DataFrame(columns=agg_cols)

    outcomes = build_team_exchange_outcomes(d)
    if outcomes.empty:
        return pd.DataFrame(columns=det_cols), pd.DataFrame(columns=agg_cols)

    subs = subs.sort_values(["match_id", "_rowid"], kind="mergesort") if "_rowid" in subs.columns else subs
    rows = []
    for _, r in subs.iterrows():
        mid = str(r.get("match_id", "") or "")
        tnm = str(r.get("team_name", "") or "")
        exid = str(r.get("exchange_id", "") or "")
        if not mid or not tnm or not exid:
            continue
        m = outcomes[(outcomes["match_id"].astype(str) == mid) & (outcomes["team_name"].astype(str) == tnm)].copy()
        if m.empty:
            continue
        point = m[m["exchange_id"].astype(str) == exid]
        if point.empty:
            continue
        seq = int(pd.to_numeric(point["seq_idx"].min(), errors="coerce"))
        pre = m[m["seq_idx"] < seq].tail(int(window_size))
        post = m[m["seq_idx"] > seq].head(int(window_size))
        if pre.empty or post.empty:
            continue

        so_pre = _pct(float(pre["so_wins"].sum()), float(pre["so_n"].sum()))
        so_post = _pct(float(post["so_wins"].sum()), float(post["so_n"].sum()))
        bp_pre = _pct(float(pre["bp_wins"].sum()), float(pre["bp_n"].sum()))
        bp_post = _pct(float(post["bp_wins"].sum()), float(post["bp_n"].sum()))
        d_so = (so_post - so_pre) if np.isfinite(so_post) and np.isfinite(so_pre) else np.nan
        d_bp = (bp_post - bp_pre) if np.isfinite(bp_post) and np.isfinite(bp_pre) else np.nan
        impact = (
            ((d_so if np.isfinite(d_so) else 0.0) + (d_bp if np.isfinite(d_bp) else 0.0))
            if (np.isfinite(d_so) or np.isfinite(d_bp))
            else np.nan
        )

        in_name = str(r.get("player_fullname", "") or "").strip()
        out_name = str(r.get("effect", "") or "").strip()
        if not out_name:
            code_txt = str(r.get("code", "") or "")
            m_out = re.search(r"->(.+)$", code_txt)
            out_name = m_out.group(1).strip() if m_out else ""
        label = f"{in_name} za {out_name}".strip() if out_name else in_name
        rows.append(
            {
                "team_name": tnm,
                "match_id": mid,
                "set_number": int(pd.to_numeric(r.get("set_number"), errors="coerce") or 0),
                "sub_label": label,
                "window_n": int(window_size),
                "so_pre_pct": so_pre,
                "so_post_pct": so_post,
                "delta_so_pp": d_so,
                "bp_pre_pct": bp_pre,
                "bp_post_pct": bp_post,
                "delta_bp_pp": d_bp,
                "impact_pp": impact,
                "player_in": in_name,
            }
        )

    if not rows:
        return pd.DataFrame(columns=det_cols), pd.DataFrame(columns=agg_cols)

    det = pd.DataFrame(rows).sort_values(["impact_pp", "delta_so_pp", "delta_bp_pp"], ascending=[False, False, False], kind="mergesort")
    agg = (
        det.groupby("player_in", observed=True)
        .agg(
            changes_n=("sub_label", "count"),
            avg_delta_so_pp=("delta_so_pp", "mean"),
            avg_delta_bp_pp=("delta_bp_pp", "mean"),
            avg_impact_pp=("impact_pp", "mean"),
        )
        .reset_index()
        .sort_values(["avg_impact_pp", "changes_n"], ascending=[False, False], kind="mergesort")
    )
    return det[det_cols].copy(), agg[agg_cols].copy()


def positional_matchups(
    events_df: pd.DataFrame,
    base_team: str,
    opponents: list[str] | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    oh_cols = ["opponent", "attempts", "points", "blocked", "errors", "blocked_pct", "eff_pct"]
    opp_cols = ["opponent", "opp_rotation", "attempts", "points", "blocked", "errors", "blocked_pct", "eff_pct"]
    if events_df is None or events_df.empty or not str(base_team).strip():
        return pd.DataFrame(columns=oh_cols), pd.DataFrame(columns=opp_cols)

    d = events_df.copy()
    d = d[(d["skill"].astype(str) == "A") & (d["team_name"].astype(str) == str(base_team))].copy()
    if d.empty:
        return pd.DataFrame(columns=oh_cols), pd.DataFrame(columns=opp_cols)

    home_map = (
        events_df[events_df["team_symbol"].astype(str) == "*"]
        .groupby("match_id", observed=True)["team_name"]
        .agg(_first_non_empty_str)
    )
    away_map = (
        events_df[events_df["team_symbol"].astype(str) == "a"]
        .groupby("match_id", observed=True)["team_name"]
        .agg(_first_non_empty_str)
    )
    d["match_id"] = d["match_id"].astype(str)
    d["opponent"] = np.where(
        d["team_symbol"].astype(str) == "*",
        d["match_id"].map(away_map),
        np.where(d["team_symbol"].astype(str) == "a", d["match_id"].map(home_map), ""),
    )
    if opponents:
        d = d[d["opponent"].astype(str).isin(set(str(x) for x in opponents if str(x).strip()))].copy()
    if d.empty:
        return pd.DataFrame(columns=oh_cols), pd.DataFrame(columns=opp_cols)

    d["opp_rotation"] = np.where(
        d["team_symbol"].astype(str) == "*",
        d["away_setter_at"],
        np.where(d["team_symbol"].astype(str) == "a", d["home_setter_at"], pd.NA),
    )
    d["opp_rotation"] = d["opp_rotation"].map(_rotation_to_int)

    def _agg(src: pd.DataFrame, by: list[str]) -> pd.DataFrame:
        if src.empty:
            return pd.DataFrame()
        g = (
            src.groupby(by, observed=True)["effect"]
            .agg(
                attempts="size",
                points=lambda s: int((s == "#").sum()),
                blocked=lambda s: int((s == "/").sum()),
                errors=lambda s: int((s == "=").sum()),
            )
            .reset_index()
        )
        g["blocked_pct"] = np.where(g["attempts"] > 0, (100.0 * g["blocked"] / g["attempts"]).round(1), np.nan)
        g["eff_pct"] = np.where(g["attempts"] > 0, (100.0 * (g["points"] - g["errors"] - g["blocked"]) / g["attempts"]).round(1), np.nan)
        return g

    oh = d[d["player_position"].astype(str) == "przyjmujacy"].copy()
    oh_out = _agg(oh, ["opponent"])
    if oh_out.empty:
        oh_out = pd.DataFrame(columns=oh_cols)
    else:
        oh_out = oh_out[oh_cols].sort_values(["blocked_pct", "attempts"], ascending=[False, False], kind="mergesort")

    opp = d[d["player_position"].astype(str) == "atakujacy"].copy()
    opp = opp[pd.notna(opp["opp_rotation"])].copy()
    opp_out = _agg(opp, ["opponent", "opp_rotation"])
    if opp_out.empty:
        opp_out = pd.DataFrame(columns=opp_cols)
    else:
        opp_out["opp_rotation"] = pd.to_numeric(opp_out["opp_rotation"], errors="coerce").fillna(0).astype(int)
        opp_out = opp_out[opp_cols].sort_values(["opponent", "opp_rotation"], kind="mergesort")

    return oh_out, opp_out


def _agg_attack_effects(df: pd.DataFrame, group_cols: list[str]) -> pd.DataFrame:
    cols = group_cols + ["attempts", "points", "blocked", "errors", "skut_pct", "eff_pct"]
    if df is None or df.empty:
        return pd.DataFrame(columns=cols)
    d = df.copy()
    for c in group_cols + ["effect"]:
        if c not in d.columns:
            return pd.DataFrame(columns=cols)
    g = (
        d.groupby(group_cols, observed=True)["effect"]
        .agg(
            attempts="size",
            points=lambda s: int((s.astype(str) == "#").sum()),
            blocked=lambda s: int((s.astype(str) == "/").sum()),
            errors=lambda s: int((s.astype(str) == "=").sum()),
        )
        .reset_index()
    )
    g["skut_pct"] = np.where(g["attempts"] > 0, (100.0 * g["points"] / g["attempts"]).round(1), np.nan)
    g["eff_pct"] = np.where(
        g["attempts"] > 0,
        (100.0 * (g["points"] - g["errors"] - g["blocked"]) / g["attempts"]).round(1),
        np.nan,
    )
    return g[cols].copy()


def attack_kill_trend_table(
    events_df: pd.DataFrame,
    match_meta_df: pd.DataFrame,
    team_name: str,
    position: str | None = None,
    seasons: list[str] | None = None,
    min_attempts_per_match: int = 1,
    rolling_window: int = 3,
) -> pd.DataFrame:
    cols = [
        "season_id",
        "match_id",
        "match_date",
        "match_no",
        "attack_t",
        "attack_kill",
        "attack_kill_pct",
        "attack_kill_pct_ma",
    ]
    if events_df is None or events_df.empty or not str(team_name).strip():
        return pd.DataFrame(columns=cols)

    d = events_df.copy()
    for c in ["season_id", "match_id", "team_name", "skill", "effect", "player_position"]:
        if c not in d.columns:
            d[c] = pd.NA
    d["season_id"] = d["season_id"].astype(str).str.strip()
    d["match_id"] = d["match_id"].astype(str).str.strip()
    d["team_name"] = d["team_name"].astype(str).str.strip()
    d["skill"] = d["skill"].astype(str).str.strip().str.upper()
    d["effect"] = d["effect"].astype(str).str.strip()
    d["player_position"] = d["player_position"].astype(str).str.strip()

    d = d[
        (d["match_id"] != "")
        & (d["team_name"] == str(team_name).strip())
        & (d["skill"] == "A")
    ].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    if position and str(position).strip() and str(position).strip().lower() != "wszystkie":
        d = d[d["player_position"].astype(str) == str(position).strip()].copy()
        if d.empty:
            return pd.DataFrame(columns=cols)

    if seasons:
        allow = set(str(x).strip() for x in seasons if str(x).strip())
        if allow:
            d = d[d["season_id"].astype(str).isin(allow)].copy()
            if d.empty:
                return pd.DataFrame(columns=cols)

    agg = (
        d.groupby(["season_id", "match_id"], observed=True)["effect"]
        .agg(
            attack_t="size",
            attack_kill=lambda s: int((s.astype(str) == "#").sum()),
        )
        .reset_index()
    )
    agg["attack_t"] = pd.to_numeric(agg["attack_t"], errors="coerce").fillna(0).round(0).astype(int)
    agg["attack_kill"] = pd.to_numeric(agg["attack_kill"], errors="coerce").fillna(0).round(0).astype(int)
    agg["attack_kill_pct"] = np.where(
        agg["attack_t"] > 0,
        (100.0 * agg["attack_kill"] / agg["attack_t"]).round(1),
        np.nan,
    )
    agg = agg[agg["attack_t"] >= int(max(1, min_attempts_per_match))].copy()
    if agg.empty:
        return pd.DataFrame(columns=cols)

    md = pd.DataFrame(columns=["season_id", "match_id", "match_date"])
    if match_meta_df is not None and not match_meta_df.empty:
        md = match_meta_df.copy()
        for c in ["season_id", "match_id", "match_date"]:
            if c not in md.columns:
                md[c] = pd.NA
        md = md[["season_id", "match_id", "match_date"]].copy()
        md["season_id"] = md["season_id"].astype(str).str.strip()
        md["match_id"] = md["match_id"].astype(str).str.strip()
        md["match_date"] = md["match_date"].astype(str).str.strip()
        md = md.drop_duplicates(["season_id", "match_id"], keep="last")
        agg = agg.merge(md, on=["season_id", "match_id"], how="left")
    else:
        agg["match_date"] = ""

    agg["match_date"] = agg["match_date"].fillna("").astype(str)
    agg["match_date_dt"] = pd.to_datetime(agg["match_date"], errors="coerce")
    agg["season_sort"] = agg["season_id"].map(_season_sort_key)
    agg = agg.sort_values(
        ["season_sort", "season_id", "match_date_dt", "match_id"],
        ascending=[True, True, True, True],
        kind="mergesort",
    )
    agg["match_no"] = agg.groupby("season_id", observed=True).cumcount() + 1

    win = int(max(1, rolling_window))
    agg["attack_kill_pct_ma"] = (
        agg.groupby("season_id", observed=True)["attack_kill_pct"]
        .transform(lambda s: s.rolling(win, min_periods=1).mean())
        .round(2)
    )
    return agg[cols].copy()


def _full_counter_attack_effects(events_df: pd.DataFrame) -> pd.DataFrame:
    cols = [
        "season_id",
        "match_id",
        "exchange_id",
        "set_number",
        "team_name",
        "player_fullname",
        "player_position",
        "counter_kind",
        "effect",
    ]
    if events_df is None or events_df.empty:
        return pd.DataFrame(columns=cols)

    plays = events_df.copy()
    need = [
        "season_id",
        "match_id",
        "exchange_id",
        "set_number",
        "team_symbol",
        "team_name",
        "player_fullname",
        "player_position",
        "skill",
        "effect",
        "play_in_exchange",
        "_rowid",
    ]
    for c in need:
        if c not in plays.columns:
            plays[c] = pd.NA
    plays["season_id"] = plays["season_id"].astype(str).str.strip()
    plays["match_id"] = plays["match_id"].astype(str)
    plays["exchange_id"] = plays["exchange_id"].astype(str)
    plays["set_number"] = pd.to_numeric(plays["set_number"], errors="coerce")
    plays["team_symbol"] = plays["team_symbol"].astype(str)
    plays["team_name"] = plays["team_name"].astype(str).str.strip()
    plays["player_fullname"] = plays["player_fullname"].map(normalize_player_name_value).astype(str).str.strip()
    plays["player_position"] = plays["player_position"].map(_normalize_position)
    plays["skill"] = plays["skill"].astype(str).str.strip().str.upper()
    plays["effect"] = plays["effect"].astype(str).str.strip()
    plays["play_in_exchange"] = pd.to_numeric(plays["play_in_exchange"], errors="coerce").fillna(0)
    plays["_rowid"] = pd.to_numeric(plays["_rowid"], errors="coerce")
    plays["_ord"] = np.where(plays["_rowid"].notna(), plays["_rowid"], np.arange(len(plays), dtype=float))
    plays = plays.sort_values(["match_id", "exchange_id", "_ord", "play_in_exchange"], kind="mergesort")
    plays = plays[
        (plays["match_id"].str.strip() != "")
        & (plays["exchange_id"].str.strip() != "")
        & (plays["team_symbol"].isin(["*", "a"]))
        & (plays["skill"].isin(["A", "R", "D", "B", "F", "E"]))
    ].copy()
    if plays.empty:
        return pd.DataFrame(columns=cols)

    contra_src = plays[
        (plays["skill"].isin(["D", "B", "F"]))
        | ((plays["skill"] == "R") & (plays["effect"] == "/"))
        | ((plays["skill"] == "E") & (plays["effect"] == "/"))
    ].copy()
    if contra_src.empty:
        return pd.DataFrame(columns=cols)

    contra_src["counter_kind"] = np.select(
        [
            contra_src["skill"] == "D",
            contra_src["skill"] == "B",
            contra_src["skill"] == "F",
            (contra_src["skill"] == "R") & (contra_src["effect"] == "/"),
            (contra_src["skill"] == "E") & (contra_src["effect"] == "/"),
        ],
        [
            "DEFENCE",
            "BLOCK_TOUCH",
            "FREEBALL",
            "FREEBALL",
            "FREEBALL",
        ],
        default="TRANSITION",
    )
    contra_src = (
        contra_src.sort_values(["match_id", "exchange_id", "team_symbol", "_ord", "play_in_exchange"], kind="mergesort")
        .groupby(["match_id", "exchange_id", "team_symbol"], observed=True)
        .first()
        .reset_index()[["match_id", "exchange_id", "team_symbol", "_ord", "play_in_exchange", "counter_kind"]]
        .rename(columns={"_ord": "src_ord", "play_in_exchange": "src_play_idx"})
    )

    joined = plays.merge(contra_src, on=["match_id", "exchange_id", "team_symbol"], how="inner")
    attacks = joined[
        (joined["skill"] == "A")
        & (
            (joined["_ord"] > joined["src_ord"])
            | (
                (joined["_ord"] == joined["src_ord"])
                & (joined["play_in_exchange"] > joined["src_play_idx"])
            )
        )
    ].copy()
    if attacks.empty:
        return pd.DataFrame(columns=cols)

    attacks["team_name"] = attacks["team_name"].astype(str).str.strip()
    attacks = attacks[attacks["team_name"] != ""].copy()
    if attacks.empty:
        return pd.DataFrame(columns=cols)

    return attacks[cols].copy()


def _first_sideout_attack_effects(events_df: pd.DataFrame) -> pd.DataFrame:
    cols = [
        "season_id",
        "match_id",
        "exchange_id",
        "set_number",
        "team_symbol",
        "team_name",
        "player_fullname",
        "player_position",
        "bucket",
        "effect",
    ]
    if events_df is None or events_df.empty:
        return pd.DataFrame(columns=cols)

    plays = events_df.copy()
    need = [
        "season_id",
        "match_id",
        "exchange_id",
        "set_number",
        "team_symbol",
        "team_name",
        "player_fullname",
        "player_position",
        "skill",
        "effect",
        "play_in_exchange",
        "_rowid",
    ]
    for c in need:
        if c not in plays.columns:
            plays[c] = pd.NA
    plays["season_id"] = plays["season_id"].astype(str).str.strip()
    plays["match_id"] = plays["match_id"].astype(str)
    plays["exchange_id"] = plays["exchange_id"].astype(str)
    plays["set_number"] = pd.to_numeric(plays["set_number"], errors="coerce")
    plays["team_symbol"] = plays["team_symbol"].astype(str)
    plays["team_name"] = plays["team_name"].astype(str).str.strip()
    plays["player_fullname"] = plays["player_fullname"].map(normalize_player_name_value).astype(str).str.strip()
    plays["player_position"] = plays["player_position"].map(_normalize_position)
    plays["skill"] = plays["skill"].astype(str).str.strip().str.upper()
    plays["effect"] = plays["effect"].astype(str).str.strip()
    plays["play_in_exchange"] = pd.to_numeric(plays["play_in_exchange"], errors="coerce").fillna(0)
    plays["_rowid"] = pd.to_numeric(plays["_rowid"], errors="coerce")
    plays["_ord"] = np.where(plays["_rowid"].notna(), plays["_rowid"], np.arange(len(plays), dtype=float))
    plays = plays.sort_values(["match_id", "exchange_id", "team_symbol", "_ord", "play_in_exchange"], kind="mergesort")
    plays = plays[
        (plays["match_id"].str.strip() != "")
        & (plays["exchange_id"].str.strip() != "")
        & (plays["team_symbol"].isin(["*", "a"]))
        & (plays["skill"].isin(["R", "A"]))
    ].copy()
    if plays.empty:
        return pd.DataFrame(columns=cols)

    rec = (
        plays[plays["skill"] == "R"]
        .sort_values(["match_id", "exchange_id", "team_symbol", "_ord", "play_in_exchange"], kind="mergesort")
        .groupby(["match_id", "exchange_id", "team_symbol"], observed=True)
        .first()
        .reset_index()[["match_id", "exchange_id", "team_symbol", "_ord", "play_in_exchange", "effect"]]
    )
    if rec.empty:
        return pd.DataFrame(columns=cols)

    rec["bucket"] = rec["effect"].map({"#": "#", "+": "+", "!": "!", "-": "-"})
    rec = rec.dropna(subset=["bucket"]).rename(columns={"_ord": "rec_ord", "play_in_exchange": "rec_play_idx"})
    if rec.empty:
        return pd.DataFrame(columns=cols)

    attacks = plays[plays["skill"] == "A"][
        [
            "season_id",
            "match_id",
            "exchange_id",
            "set_number",
            "team_symbol",
            "team_name",
            "player_fullname",
            "player_position",
            "_ord",
            "play_in_exchange",
            "effect",
        ]
    ].copy()
    if attacks.empty:
        return pd.DataFrame(columns=cols)

    cand = attacks.merge(
        rec[["match_id", "exchange_id", "team_symbol", "bucket", "rec_ord", "rec_play_idx"]],
        on=["match_id", "exchange_id", "team_symbol"],
        how="inner",
    )
    cand = cand[
        (cand["_ord"] > cand["rec_ord"])
        | (
            (cand["_ord"] == cand["rec_ord"])
            & (cand["play_in_exchange"] > cand["rec_play_idx"])
        )
    ].copy()
    if cand.empty:
        return pd.DataFrame(columns=cols)

    first_attacks = (
        cand.sort_values(["match_id", "exchange_id", "team_symbol", "_ord", "play_in_exchange"], kind="mergesort")
        .groupby(["match_id", "exchange_id", "team_symbol"], observed=True)
        .head(1)
    )
    if first_attacks.empty:
        return pd.DataFrame(columns=cols)

    first_attacks["team_name"] = first_attacks["team_name"].astype(str).str.strip()
    first_attacks = first_attacks[first_attacks["team_name"] != ""].copy()
    if first_attacks.empty:
        return pd.DataFrame(columns=cols)

    return first_attacks[cols].copy()


def _attack_effect_summary(df: pd.DataFrame) -> dict[str, float | int]:
    out = {
        "attempts": 0,
        "points": 0,
        "blocked": 0,
        "errors": 0,
        "skut_pct": np.nan,
        "eff_pct": np.nan,
        "blocked_pct": np.nan,
        "error_pct": np.nan,
    }
    if df is None or df.empty or "effect" not in df.columns:
        return out
    eff = df["effect"].astype(str).str.strip()
    attempts = int(len(df))
    points = int((eff == "#").sum())
    blocked = int((eff == "/").sum())
    errors = int((eff == "=").sum())
    out["attempts"] = attempts
    out["points"] = points
    out["blocked"] = blocked
    out["errors"] = errors
    if attempts > 0:
        out["skut_pct"] = round(100.0 * points / attempts, 1)
        out["eff_pct"] = round(100.0 * (points - errors - blocked) / attempts, 1)
        out["blocked_pct"] = round(100.0 * blocked / attempts, 1)
        out["error_pct"] = round(100.0 * errors / attempts, 1)
    return out


def _extract_serve_type_series(code_s: pd.Series, hit_type_s: pd.Series | None = None) -> pd.Series:
    code = code_s.astype(str).str.upper().fillna("")
    if hit_type_s is None:
        hit = pd.Series("", index=code.index, dtype=object)
    else:
        hit = hit_type_s.astype(str).str.upper().fillna("")
    out = pd.Series("", index=code.index, dtype=object)
    mask_so = hit.eq("O") | code.str.contains("SO", regex=False)
    out = out.mask(mask_so, "SO")
    mask_st = out.eq("") & (hit.eq("T") | code.str.contains("ST", regex=False))
    out = out.mask(mask_st, "ST")
    mask_sm = out.eq("") & (hit.isin(["M", "H"]) | code.str.contains("SM", regex=False))
    out = out.mask(mask_sm, "SM")
    mask_sq = out.eq("") & (hit.eq("Q") | code.str.contains(r"S\d", regex=True))
    out = out.mask(mask_sq, "SQ")
    return out.fillna("")


def player_profile_summary(events_df: pd.DataFrame, team_name: str, player_name: str) -> dict[str, object]:
    out: dict[str, object] = {
        "team_name": str(team_name),
        "player_name": str(player_name),
        "player_position": "",
        "player_number": "",
        "matches_n": 0,
        "sets_n": 0,
        "points_n": 0,
        "errors_n": 0,
        "actions_n": 0,
        "points_per_set": np.nan,
        "attack_t": 0,
        "attack_kill_pct": np.nan,
        "attack_eff_pct": np.nan,
        "attack_err_pct": np.nan,
        "attack_block_pct": np.nan,
        "serve_t": 0,
        "serve_ace_pct": np.nan,
        "serve_err_pct": np.nan,
        "serve_eff_pct": np.nan,
        "serve_speed_avg": np.nan,
        "rx_t": 0,
        "rx_pos_pct": np.nan,
        "rx_exc_pct": np.nan,
        "rx_err_pct": np.nan,
        "block_t": 0,
        "block_point": 0,
        "block_point_pct": np.nan,
        "block_points_per_set": np.nan,
    }
    if events_df is None or events_df.empty or not str(team_name).strip() or not str(player_name).strip():
        return out

    d = events_df.copy()
    for c in ["team_name", "player_fullname", "player_number", "player_position", "match_id", "set_number", "skill", "effect"]:
        if c not in d.columns:
            d[c] = pd.NA
    d["team_name"] = d["team_name"].astype(str).str.strip()
    d["player_fullname"] = d["player_fullname"].map(normalize_player_name_value).astype(str).str.strip()
    d["player_position"] = d["player_position"].map(_normalize_position)
    d["match_id"] = d["match_id"].astype(str).str.strip()
    d["set_number"] = pd.to_numeric(d["set_number"], errors="coerce")
    d["skill"] = d["skill"].astype(str).str.strip().str.upper()
    d["effect"] = d["effect"].astype(str).str.strip()
    d = d[
        (d["team_name"] == str(team_name).strip())
        & (d["player_fullname"] == str(player_name).strip())
        & (d["match_id"] != "")
    ].copy()
    if d.empty:
        return out

    pm = _calc_metrics(d, ["team_name", "player_fullname", "player_position"])
    if not pm.empty:
        row = pm.iloc[0]
        def _num(v: object) -> float:
            x = pd.to_numeric(v, errors="coerce")
            return float(x) if pd.notna(x) else 0.0
        for key in ["player_position", "actions", "attack_t", "attack_kill_pct", "attack_eff_pct", "serve_t", "serve_ace_pct", "rx_t", "rx_pos_pct", "block_t", "block_point", "block_point_pct", "attack_err", "attack_block", "serve_err", "rx_exc", "rx_err", "attack_kill", "serve_ace"]:
            if key not in row.index:
                continue
            val = row.get(key)
            if key == "player_position":
                out["player_position"] = str(val or "")
            elif key == "actions":
                out["actions_n"] = int(round(_num(val)))
            elif key == "attack_t":
                out["attack_t"] = int(round(_num(val)))
            elif key == "serve_t":
                out["serve_t"] = int(round(_num(val)))
            elif key == "rx_t":
                out["rx_t"] = int(round(_num(val)))
            elif key == "block_t":
                out["block_t"] = int(round(_num(val)))
            elif key == "block_point":
                out["block_point"] = int(round(_num(val)))
            else:
                out[key] = pd.to_numeric(val, errors="coerce")

    out["matches_n"] = int(d["match_id"].nunique())
    out["sets_n"] = int(d.loc[pd.notna(d["set_number"]), ["match_id", "set_number"]].drop_duplicates().shape[0])
    out["player_number"] = _first_non_empty_str(d["player_number"])

    attack_kill = int(((d["skill"] == "A") & (d["effect"] == "#")).sum())
    serve_ace = int(((d["skill"] == "S") & (d["effect"] == "#")).sum())
    block_point = int(((d["skill"] == "B") & (d["effect"] == "#")).sum())
    errors_n = int((((d["skill"].isin(["A", "S", "R"])) & (d["effect"] == "=")).sum()))
    out["points_n"] = attack_kill + serve_ace + block_point
    out["errors_n"] = errors_n
    out["points_per_set"] = round(out["points_n"] / out["sets_n"], 2) if int(out["sets_n"]) > 0 else np.nan
    out["block_points_per_set"] = round(out["block_point"] / out["sets_n"], 2) if int(out["sets_n"]) > 0 else np.nan

    at_t = int(out["attack_t"])
    if at_t > 0:
        attack_err_num = pd.to_numeric(out.get("attack_err"), errors="coerce")
        attack_block_num = pd.to_numeric(out.get("attack_block"), errors="coerce")
        attack_err = float(attack_err_num) if pd.notna(attack_err_num) else 0.0
        attack_block = float(attack_block_num) if pd.notna(attack_block_num) else 0.0
        out["attack_err_pct"] = round(100.0 * attack_err / at_t, 1)
        out["attack_block_pct"] = round(100.0 * attack_block / at_t, 1)

    srv_t = int(out["serve_t"])
    if srv_t > 0:
        serve_err_num = pd.to_numeric(out.get("serve_err"), errors="coerce")
        serve_err = float(serve_err_num) if pd.notna(serve_err_num) else 0.0
        serve_ace_pct = pd.to_numeric(out.get("serve_ace_pct"), errors="coerce")
        out["serve_err_pct"] = round(100.0 * serve_err / srv_t, 1)
        if pd.notna(serve_ace_pct):
            out["serve_eff_pct"] = round(float(serve_ace_pct) - float(out["serve_err_pct"]), 1)
        speed_long = _serve_speed_long(d, ["team_name", "player_fullname"], speed_min=1, speed_max=200)
        if not speed_long.empty:
            sp = speed_long[speed_long["serve_type"].astype(str) == "ALL"].copy()
            if not sp.empty:
                out["serve_speed_avg"] = pd.to_numeric(sp["speed_avg"].iloc[0], errors="coerce")

    rx_t = int(out["rx_t"])
    if rx_t > 0:
        rx_exc_num = pd.to_numeric(out.get("rx_exc"), errors="coerce")
        rx_err_num = pd.to_numeric(out.get("rx_err"), errors="coerce")
        rx_exc = float(rx_exc_num) if pd.notna(rx_exc_num) else 0.0
        rx_err = float(rx_err_num) if pd.notna(rx_err_num) else 0.0
        out["rx_exc_pct"] = round(100.0 * rx_exc / rx_t, 1)
        out["rx_err_pct"] = round(100.0 * rx_err / rx_t, 1)

    return out


def player_attack_breakdown_table(events_df: pd.DataFrame, team_name: str, player_name: str) -> pd.DataFrame:
    cols = ["skill", "attempts", "skut_pct", "eff_pct", "blocked_pct", "error_pct"]
    if events_df is None or events_df.empty:
        return pd.DataFrame(columns=cols)

    sideout = _first_sideout_attack_effects(events_df)
    if not sideout.empty:
        sideout = sideout[
            (sideout["team_name"].astype(str) == str(team_name).strip())
            & (sideout["player_fullname"].astype(str) == str(player_name).strip())
        ].copy()
    counter = _full_counter_attack_effects(events_df)
    if not counter.empty:
        counter = counter[
            (counter["team_name"].astype(str) == str(team_name).strip())
            & (counter["player_fullname"].astype(str) == str(player_name).strip())
        ].copy()

    rows: list[dict[str, object]] = []
    specs: list[tuple[str, pd.DataFrame]] = [
        ("ATAK PO PRZYJECIU", sideout.copy()),
        ("PO PRZYJECIU #", sideout[sideout["bucket"].astype(str) == "#"].copy()),
        ("PO PRZYJECIU +", sideout[sideout["bucket"].astype(str) == "+"].copy()),
        ("PO PRZYJECIU !", sideout[sideout["bucket"].astype(str) == "!"].copy()),
        ("PO PRZYJECIU -", sideout[sideout["bucket"].astype(str) == "-"].copy()),
        ("KONTRATAK", counter.copy()),
        ("PO FREE BALLU", counter[counter["counter_kind"].astype(str) == "FREEBALL"].copy()),
        ("PO OBRONIE", counter[counter["counter_kind"].astype(str) == "DEFENCE"].copy()),
        ("PO WYBLOKU", counter[counter["counter_kind"].astype(str) == "BLOCK_TOUCH"].copy()),
    ]
    for label, src in specs:
        sm = _attack_effect_summary(src)
        if int(sm["attempts"]) <= 0:
            continue
        rows.append(
            {
                "skill": label,
                "attempts": int(sm["attempts"]),
                "skut_pct": sm["skut_pct"],
                "eff_pct": sm["eff_pct"],
                "blocked_pct": sm["blocked_pct"],
                "error_pct": sm["error_pct"],
            }
        )
    return pd.DataFrame(rows, columns=cols)


def player_attack_combinations_table(events_df: pd.DataFrame, team_name: str, player_name: str, top_n: int = 8) -> pd.DataFrame:
    cols = ["combination", "attempts", "skut_pct", "eff_pct", "blocked_pct", "error_pct"]
    if events_df is None or events_df.empty:
        return pd.DataFrame(columns=cols)

    d = events_df.copy()
    for c in ["team_name", "player_fullname", "skill"]:
        if c not in d.columns:
            d[c] = pd.NA
    d["team_name"] = d["team_name"].astype(str).str.strip()
    d["player_fullname"] = d["player_fullname"].map(normalize_player_name_value).astype(str).str.strip()
    d["skill"] = d["skill"].astype(str).str.strip().str.upper()
    d = d[
        (d["team_name"] == str(team_name).strip())
        & (d["player_fullname"] == str(player_name).strip())
        & (d["skill"] == "A")
    ].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    d = ensure_combo_columns(d)
    d["combination"] = d["combination"].astype(str).str.strip()
    d = d[d["combination"] != ""].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    agg = _agg_attack_effects(d, ["combination"])
    if agg.empty:
        return pd.DataFrame(columns=cols)
    agg["blocked_pct"] = np.where(agg["attempts"] > 0, (100.0 * agg["blocked"] / agg["attempts"]).round(1), np.nan)
    agg["error_pct"] = np.where(agg["attempts"] > 0, (100.0 * agg["errors"] / agg["attempts"]).round(1), np.nan)
    agg = agg.sort_values(["attempts", "skut_pct", "combination"], ascending=[False, False, True], kind="mergesort").head(int(max(1, top_n)))
    return agg.rename(columns={"combination": "combination"})[["combination", "attempts", "skut_pct", "eff_pct", "blocked_pct", "error_pct"]].reset_index(drop=True)


def player_attack_phase_table(events_df: pd.DataFrame, team_name: str, player_name: str) -> pd.DataFrame:
    cols = ["phase", "attempts", "skut_pct", "eff_pct", "blocked_pct", "error_pct"]
    ex = build_exchange_summary(events_df)
    if ex.empty:
        return pd.DataFrame(columns=cols)
    ex = ex.copy()
    ex["set_number"] = pd.to_numeric(ex["set_number"], errors="coerce")
    ex = ex[pd.notna(ex["set_number"])].copy()
    if ex.empty:
        return pd.DataFrame(columns=cols)
    ex["set_number"] = ex["set_number"].round(0).astype(int)
    ex["order_idx"] = pd.to_numeric(ex["order_idx"], errors="coerce")
    ex = ex.sort_values(["match_id", "set_number", "order_idx"], kind="mergesort")
    ex["home_win"] = (ex["winner_symbol"].astype(str) == "*").astype(int)
    ex["away_win"] = (ex["winner_symbol"].astype(str) == "a").astype(int)
    ex["home_score_before"] = ex.groupby(["match_id", "set_number"], observed=True)["home_win"].cumsum() - ex["home_win"]
    ex["away_score_before"] = ex.groupby(["match_id", "set_number"], observed=True)["away_win"].cumsum() - ex["away_win"]

    attacks = events_df.copy()
    for c in ["team_name", "player_fullname", "skill", "match_id", "exchange_id", "set_number", "team_symbol"]:
        if c not in attacks.columns:
            attacks[c] = pd.NA
    attacks["team_name"] = attacks["team_name"].astype(str).str.strip()
    attacks["player_fullname"] = attacks["player_fullname"].map(normalize_player_name_value).astype(str).str.strip()
    attacks["skill"] = attacks["skill"].astype(str).str.strip().str.upper()
    attacks = attacks[
        (attacks["team_name"] == str(team_name).strip())
        & (attacks["player_fullname"] == str(player_name).strip())
        & (attacks["skill"] == "A")
    ].copy()
    if attacks.empty:
        return pd.DataFrame(columns=cols)

    attacks["match_id"] = attacks["match_id"].astype(str)
    attacks["exchange_id"] = attacks["exchange_id"].astype(str)
    attacks = attacks.merge(
        ex[["match_id", "exchange_id", "set_number", "home_score_before", "away_score_before"]].rename(columns={"set_number": "set_number_ex"}),
        on=["match_id", "exchange_id"],
        how="left",
    )
    attacks["set_number"] = pd.to_numeric(attacks["set_number"], errors="coerce").fillna(pd.to_numeric(attacks["set_number_ex"], errors="coerce"))
    attacks["team_score_before"] = np.where(
        attacks["team_symbol"].astype(str) == "*",
        attacks["home_score_before"],
        np.where(attacks["team_symbol"].astype(str) == "a", attacks["away_score_before"], np.nan),
    )
    attacks["team_score_before"] = pd.to_numeric(attacks["team_score_before"], errors="coerce")
    attacks = attacks[pd.notna(attacks["set_number"]) & pd.notna(attacks["team_score_before"])].copy()
    if attacks.empty:
        return pd.DataFrame(columns=cols)

    def _phase(row: pd.Series) -> str:
        sn = int(row["set_number"])
        sc = int(row["team_score_before"])
        if sn == 5 and sc >= 10:
            return "TB 10+"
        if sc <= 10:
            return "0-10"
        if sc <= 19:
            return "11-19"
        return "20+"

    attacks["phase"] = attacks.apply(_phase, axis=1)
    agg = _agg_attack_effects(attacks, ["phase"])
    if agg.empty:
        return pd.DataFrame(columns=cols)
    agg["blocked_pct"] = np.where(agg["attempts"] > 0, (100.0 * agg["blocked"] / agg["attempts"]).round(1), np.nan)
    agg["error_pct"] = np.where(agg["attempts"] > 0, (100.0 * agg["errors"] / agg["attempts"]).round(1), np.nan)
    agg["phase"] = pd.Categorical(agg["phase"], categories=["0-10", "11-19", "20+", "TB 10+"], ordered=True)
    agg = agg.sort_values("phase", kind="mergesort")
    return agg[cols].reset_index(drop=True)


def _player_attack_events_filtered(
    events_df: pd.DataFrame,
    team_name: str,
    player_name: str,
    attack_skill_type: str = "",
    blockers_filter: str = "",
    combination_filter: str = "",
) -> pd.DataFrame:
    cols = ["team_name", "player_fullname", "skill", "effect", "end_zone", "skill_type", "players", "code", "custom"]
    if events_df is None or events_df.empty:
        return pd.DataFrame(columns=cols)

    d = events_df.copy()
    for c in cols:
        if c not in d.columns:
            d[c] = pd.NA
    d["team_name"] = d["team_name"].astype(str).str.strip()
    d["player_fullname"] = d["player_fullname"].map(normalize_player_name_value).astype(str).str.strip()
    d["skill"] = d["skill"].astype(str).str.strip().str.upper()
    d["effect"] = d["effect"].astype(str).str.strip()
    d["end_zone"] = pd.to_numeric(d["end_zone"], errors="coerce").astype("Int64")
    d = d[
        (d["team_name"] == str(team_name).strip())
        & (d["player_fullname"] == str(player_name).strip())
        & (d["skill"] == "A")
        & d["end_zone"].notna()
    ].copy()
    if d.empty:
        return pd.DataFrame(columns=cols + ["skill_type_norm", "blockers_n"])

    d = ensure_combo_columns(d)
    d["combination"] = d["combination"].astype(str).str.strip().str.upper()
    d["skill_type_norm"] = _normalize_attack_skill_type_series(d.get("skill_type"), d.get("custom"))
    d["blockers_n"] = _extract_attack_blockers_series(d.get("players"), d.get("code"))

    skill_pick = str(attack_skill_type or "").strip().upper()
    if skill_pick in {"H", "P", "T"}:
        d = d[d["skill_type_norm"].astype(str) == skill_pick].copy()
        if d.empty:
            return pd.DataFrame(columns=cols + ["skill_type_norm", "blockers_n"])

    blockers_pick = str(blockers_filter or "").strip()
    if blockers_pick in {"0", "1", "2", "3"}:
        d = d[d["blockers_n"].astype(str) == blockers_pick].copy()
        if d.empty:
            return pd.DataFrame(columns=cols + ["skill_type_norm", "blockers_n"])

    combo_pick = str(combination_filter or "").strip().upper()
    if combo_pick:
        d = d[d["combination"].astype(str) == combo_pick].copy()
        if d.empty:
            return pd.DataFrame(columns=cols + ["skill_type_norm", "blockers_n"])

    d = d[d["end_zone"].astype("Int64").isin([1, 2, 3, 4, 5, 6, 7, 8, 9])].copy()
    if d.empty:
        return pd.DataFrame(columns=cols + ["skill_type_norm", "blockers_n"])
    return d


def player_attack_direction_table(
    events_df: pd.DataFrame,
    team_name: str,
    player_name: str,
    attack_skill_type: str = "",
    blockers_filter: str = "",
    combination_filter: str = "",
) -> pd.DataFrame:
    cols = ["end_zone", "attempts", "skut_pct", "eff_pct"]
    d = _player_attack_events_filtered(
        events_df,
        team_name=team_name,
        player_name=player_name,
        attack_skill_type=attack_skill_type,
        blockers_filter=blockers_filter,
        combination_filter=combination_filter,
    )
    if d.empty:
        return pd.DataFrame(columns=cols)
    agg = _agg_attack_effects(d, ["end_zone"])
    if agg.empty:
        return pd.DataFrame(columns=cols)
    agg["end_zone"] = pd.to_numeric(agg["end_zone"], errors="coerce").astype("Int64")
    agg = agg.sort_values("end_zone", kind="mergesort")
    return agg[cols].reset_index(drop=True)


def _draw_attack_endzone_court(ax) -> None:
    from matplotlib import patches

    court = patches.Rectangle(
        (0, 0),
        9,
        9,
        linewidth=2.0,
        edgecolor="#e5e7eb",
        facecolor="#f2c4a7",
        zorder=0,
    )
    ax.add_patch(court)
    for x in [3, 6]:
        ax.plot([x, x], [0, 9], color="#ffffff", linewidth=1.0, alpha=0.45, zorder=1)
    for y in [3, 6]:
        ax.plot([0, 9], [y, y], color="#ffffff", linewidth=1.0, alpha=0.45, zorder=1)
    for z, (x, y) in _ATTACK_MAP_ZONES_OUR.items():
        ax.text(x, y, str(z), ha="center", va="center", fontsize=9, color="#374151", alpha=0.72, zorder=2)


def build_attack_endzone_heat_figure(
    direction_df: pd.DataFrame,
    *,
    title: str = "Kierunki ataku",
    subtitle: str = "",
):
    import matplotlib.pyplot as plt
    from matplotlib import colors as mcolors
    from matplotlib import patches

    if direction_df is None or direction_df.empty:
        return None
    d = direction_df.copy()
    d["end_zone"] = pd.to_numeric(d.get("end_zone"), errors="coerce").astype("Int64")
    d["attempts"] = pd.to_numeric(d.get("attempts"), errors="coerce").fillna(0)
    d["skut_pct"] = pd.to_numeric(d.get("skut_pct"), errors="coerce")
    d["eff_pct"] = pd.to_numeric(d.get("eff_pct"), errors="coerce")
    d = d[d["end_zone"].isin(list(_ATTACK_MAP_ZONES_OUR.keys())) & (d["attempts"] > 0)].copy()
    if d.empty:
        return None

    fig, ax = plt.subplots(figsize=(6.6, 7.3))
    fig.patch.set_facecolor("#0f1117")
    ax.set_facecolor("#0f1117")

    def _text_color(fill_color) -> str:
        r, g, b, _ = mcolors.to_rgba(fill_color)
        luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b
        return "#0f172a" if luminance >= 0.64 else "#f8fafc"

    zone_map: dict[int, dict[str, float]] = {}
    for _, row in d.iterrows():
        zone_map[int(row["end_zone"])] = {
            "attempts": float(row["attempts"]),
            "skut_pct": float(pd.to_numeric(row["skut_pct"], errors="coerce")) if pd.notna(row["skut_pct"]) else np.nan,
            "eff_pct": float(pd.to_numeric(row["eff_pct"], errors="coerce")) if pd.notna(row["eff_pct"]) else np.nan,
        }

    outer = patches.Rectangle((0, 0), 9, 9, linewidth=2.2, edgecolor="#e5e7eb", facecolor="none", zorder=1)
    ax.add_patch(outer)
    for zone, (cx, cy) in _ATTACK_MAP_ZONES_OUR.items():
        x0 = cx - 1.5
        y0 = cy - 1.5
        row = zone_map.get(int(zone))
        if row is None:
            fill = "#1f2937"
            alpha = 0.92
            txt = "#cbd5e1"
        else:
            eff = row.get("eff_pct")
            fill = plt.cm.RdYlGn(np.clip(((0.0 if pd.isna(eff) else float(eff)) + 20.0) / 100.0, 0.0, 1.0))
            alpha = 0.97
            txt = _text_color(fill)
        rect = patches.Rectangle(
            (x0, y0),
            3,
            3,
            linewidth=1.6,
            edgecolor="#f8fafc",
            facecolor=fill,
            alpha=alpha,
            zorder=2,
        )
        ax.add_patch(rect)
        ax.text(
            x0 + 0.22,
            y0 + 2.76,
            f"z{zone}",
            ha="left",
            va="top",
            fontsize=10,
            fontweight="bold",
            color=txt,
            zorder=3,
        )
        if row is None:
            ax.text(cx, cy, "brak", ha="center", va="center", fontsize=11, color=txt, zorder=3)
            continue
        eff = row.get("eff_pct")
        skut = row.get("skut_pct")
        attempts = int(round(float(row.get("attempts", 0.0))))
        ax.text(
            cx,
            cy + 0.38,
            "-" if pd.isna(eff) else f"E {eff:.0f}%",
            ha="center",
            va="center",
            fontsize=15,
            fontweight="bold",
            color=txt,
            zorder=3,
        )
        ax.text(
            cx,
            cy - 0.18,
            f"T {attempts}",
            ha="center",
            va="center",
            fontsize=12,
            fontweight="bold",
            color=txt,
            zorder=3,
        )
        ax.text(
            cx,
            cy - 0.92,
            "-" if pd.isna(skut) else f"A {skut:.0f}%",
            ha="center",
            va="center",
            fontsize=11,
            color=txt,
            zorder=3,
        )

    ax.text(0.0, 9.7, title, fontsize=14, fontweight="bold", color="#f9fafb", ha="left")
    if subtitle:
        ax.text(0.0, 9.25, subtitle, fontsize=10, color="#cbd5e1", ha="left")
    ax.set_xlim(-0.05, 9.05)
    ax.set_ylim(-0.05, 9.95)
    ax.axis("off")
    fig.tight_layout(pad=0.9)
    return fig


def player_attack_combination_options(
    events_df: pd.DataFrame,
    team_name: str,
    player_name: str,
) -> list[str]:
    if events_df is None or events_df.empty:
        return []
    d = events_df.copy()
    for c in ["team_name", "player_fullname", "skill"]:
        if c not in d.columns:
            d[c] = pd.NA
    d["team_name"] = d["team_name"].astype(str).str.strip()
    d["player_fullname"] = d["player_fullname"].map(normalize_player_name_value).astype(str).str.strip()
    d["skill"] = d["skill"].astype(str).str.strip().str.upper()
    d = d[
        (d["team_name"] == str(team_name).strip())
        & (d["player_fullname"] == str(player_name).strip())
        & (d["skill"] == "A")
    ].copy()
    if d.empty:
        return []
    d = ensure_combo_columns(d)
    d["combination"] = d["combination"].astype(str).str.strip().str.upper()
    d = d[d["combination"] != ""].copy()
    if d.empty:
        return []
    agg = (
        d.groupby("combination", observed=True)
        .size()
        .reset_index(name="n")
        .sort_values(["n", "combination"], ascending=[False, True], kind="mergesort")
    )
    return agg["combination"].astype(str).tolist()


def player_reception_type_table(events_df: pd.DataFrame, team_name: str, player_name: str) -> pd.DataFrame:
    cols = ["serve_type", "rx_t", "rx_pos_pct", "rx_exc_pct", "rx_slash_pct", "rx_err_pct"]
    if events_df is None or events_df.empty:
        return pd.DataFrame(columns=cols)

    d = events_df.copy()
    need = ["match_id", "exchange_id", "team_name", "player_fullname", "skill", "effect", "code", "hit_type", "play_in_exchange", "_rowid"]
    for c in need:
        if c not in d.columns:
            d[c] = pd.NA
    d["match_id"] = d["match_id"].astype(str)
    d["exchange_id"] = d["exchange_id"].astype(str)
    d["team_name"] = d["team_name"].astype(str).str.strip()
    d["player_fullname"] = d["player_fullname"].map(normalize_player_name_value).astype(str).str.strip()
    d["skill"] = d["skill"].astype(str).str.strip().str.upper()
    d["effect"] = d["effect"].astype(str).str.strip()
    d["play_in_exchange"] = pd.to_numeric(d["play_in_exchange"], errors="coerce").fillna(0)
    d["_rowid"] = pd.to_numeric(d["_rowid"], errors="coerce")
    d["_ord"] = np.where(d["_rowid"].notna(), d["_rowid"], np.arange(len(d), dtype=float))

    rx = d[
        (d["team_name"] == str(team_name).strip())
        & (d["player_fullname"] == str(player_name).strip())
        & (d["skill"] == "R")
    ].copy()
    if rx.empty:
        return pd.DataFrame(columns=cols)

    serves = d[d["skill"] == "S"].copy()
    if serves.empty:
        return pd.DataFrame(columns=cols)
    serves["serve_type"] = _extract_serve_type_series(serves["code"], serves.get("hit_type"))
    serves = (
        serves.sort_values(["match_id", "exchange_id", "_ord", "play_in_exchange"], kind="mergesort")
        .drop_duplicates(["match_id", "exchange_id"], keep="first")
        [["match_id", "exchange_id", "serve_type"]]
    )
    rx = rx.merge(serves, on=["match_id", "exchange_id"], how="left")
    rx["serve_type"] = rx["serve_type"].astype(str).replace({"": "ALL", "nan": "ALL"})
    rx["serve_type"] = rx["serve_type"].where(rx["serve_type"].isin(["SQ", "SM", "ST", "SO"]), "UNK")

    def _one(src: pd.DataFrame, label: str) -> dict[str, object]:
        eff = src["effect"].astype(str).str.strip()
        rx_t = int(len(src))
        return {
            "serve_type": label,
            "rx_t": rx_t,
            "rx_pos_pct": round(100.0 * ((eff == "#") | (eff == "+")).sum() / rx_t, 1) if rx_t > 0 else np.nan,
            "rx_exc_pct": round(100.0 * (eff == "#").sum() / rx_t, 1) if rx_t > 0 else np.nan,
            "rx_slash_pct": round(100.0 * (eff == "/").sum() / rx_t, 1) if rx_t > 0 else np.nan,
            "rx_err_pct": round(100.0 * (eff == "=").sum() / rx_t, 1) if rx_t > 0 else np.nan,
        }

    rows = [_one(rx, "ALL")]
    for label in ["SQ", "SM", "ST", "SO", "UNK"]:
        one = rx[rx["serve_type"].astype(str) == label].copy()
        if one.empty:
            continue
        rows.append(_one(one, label))
    return pd.DataFrame(rows, columns=cols)


def player_match_log_table(events_df: pd.DataFrame, files_df: pd.DataFrame, team_name: str, player_name: str) -> pd.DataFrame:
    cols = [
        "season_id",
        "match_date",
        "match_id",
        "opponent",
        "location",
        "sets_n",
        "points_n",
        "actions_n",
        "attack_t",
        "attack_kill_pct",
        "attack_eff_pct",
        "serve_t",
        "serve_ace_pct",
        "serve_eff_pct",
        "rx_t",
        "rx_pos_pct",
        "rx_exc_pct",
        "rx_err_pct",
        "block_point",
        "block_points_per_set",
    ]
    if events_df is None or events_df.empty:
        return pd.DataFrame(columns=cols)

    d = events_df.copy()
    for c in ["season_id", "match_id", "team_name", "player_fullname", "set_number"]:
        if c not in d.columns:
            d[c] = pd.NA
    d["season_id"] = d["season_id"].astype(str).str.strip()
    d["match_id"] = d["match_id"].astype(str).str.strip()
    d["team_name"] = d["team_name"].astype(str).str.strip()
    d["player_fullname"] = d["player_fullname"].map(normalize_player_name_value).astype(str).str.strip()
    d["set_number"] = pd.to_numeric(d["set_number"], errors="coerce")
    d = d[
        (d["team_name"] == str(team_name).strip())
        & (d["player_fullname"] == str(player_name).strip())
        & (d["match_id"] != "")
    ].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    met = _calc_metrics(d, ["season_id", "match_id"])
    if met.empty:
        return pd.DataFrame(columns=cols)
    sets_n = (
        d.loc[pd.notna(d["set_number"]), ["season_id", "match_id", "set_number"]]
        .drop_duplicates()
        .groupby(["season_id", "match_id"], observed=True)
        .size()
        .rename("sets_n")
        .reset_index()
    )
    met = met.merge(sets_n, on=["season_id", "match_id"], how="left")
    met["sets_n"] = pd.to_numeric(met["sets_n"], errors="coerce").fillna(0).round(0).astype(int)
    met["points_n"] = (
        pd.to_numeric(met["attack_kill"], errors="coerce").fillna(0)
        + pd.to_numeric(met["serve_ace"], errors="coerce").fillna(0)
        + pd.to_numeric(met["block_point"], errors="coerce").fillna(0)
    ).round(0).astype(int)
    met["actions_n"] = pd.to_numeric(met["actions"], errors="coerce").fillna(0).round(0).astype(int)
    met["serve_eff_pct"] = np.where(
        pd.to_numeric(met["serve_t"], errors="coerce") > 0,
        (
            100.0
            * (
                pd.to_numeric(met["serve_ace"], errors="coerce").fillna(0)
                - pd.to_numeric(met["serve_err"], errors="coerce").fillna(0)
            )
            / pd.to_numeric(met["serve_t"], errors="coerce").replace(0, np.nan)
        ).round(1),
        np.nan,
    )
    met["rx_exc_pct"] = np.where(
        pd.to_numeric(met["rx_t"], errors="coerce") > 0,
        (
            100.0
            * pd.to_numeric(met["rx_exc"], errors="coerce").fillna(0)
            / pd.to_numeric(met["rx_t"], errors="coerce").replace(0, np.nan)
        ).round(1),
        np.nan,
    )
    met["rx_err_pct"] = np.where(
        pd.to_numeric(met["rx_t"], errors="coerce") > 0,
        (
            100.0
            * pd.to_numeric(met["rx_err"], errors="coerce").fillna(0)
            / pd.to_numeric(met["rx_t"], errors="coerce").replace(0, np.nan)
        ).round(1),
        np.nan,
    )
    met["block_points_per_set"] = np.where(
        pd.to_numeric(met["sets_n"], errors="coerce") > 0,
        (
            pd.to_numeric(met["block_point"], errors="coerce").fillna(0)
            / pd.to_numeric(met["sets_n"], errors="coerce").replace(0, np.nan)
        ).round(2),
        np.nan,
    )

    meta = pd.DataFrame(columns=["season_id", "match_id", "match_date", "team_home", "team_away"])
    if files_df is not None and not files_df.empty:
        meta = files_df.copy()
        for c in ["season_id", "match_id", "match_date", "team_home", "team_away"]:
            if c not in meta.columns:
                meta[c] = pd.NA
        meta = meta[["season_id", "match_id", "match_date", "team_home", "team_away"]].copy()
        meta["season_id"] = meta["season_id"].astype(str).str.strip()
        meta["match_id"] = meta["match_id"].astype(str).str.strip()
        meta["match_date"] = meta["match_date"].astype(str).str.strip()
        meta = meta.drop_duplicates(["season_id", "match_id"], keep="last")
    met = met.merge(meta, on=["season_id", "match_id"], how="left")
    met["opponent"] = np.where(
        met["team_home"].astype(str) == str(team_name).strip(),
        met["team_away"],
        np.where(met["team_away"].astype(str) == str(team_name).strip(), met["team_home"], ""),
    )
    met["location"] = np.where(
        met["team_home"].astype(str) == str(team_name).strip(),
        "Dom",
        np.where(met["team_away"].astype(str) == str(team_name).strip(), "Wyjazd", ""),
    )
    met["match_date"] = met["match_date"].fillna("").astype(str)
    met["match_date_dt"] = pd.to_datetime(met["match_date"], errors="coerce")
    met["season_sort"] = met["season_id"].map(_season_sort_key)
    met = met.sort_values(["season_sort", "season_id", "match_date_dt", "match_id"], kind="mergesort")
    met["match_no"] = met.groupby("season_id", observed=True).cumcount() + 1
    return met[cols + ["match_no"]].copy()


def _player_trend_view_specs(player_pos_code: str, trend_df: pd.DataFrame) -> tuple[list[str], dict[str, dict[str, str]]]:
    d = trend_df.copy() if trend_df is not None else pd.DataFrame()
    pos = str(player_pos_code or "").strip().lower()
    specs: dict[str, dict[str, str]] = {}

    def _has_metric(col: str, volume_col: str | None = None) -> bool:
        if col not in d.columns:
            return False
        ser = pd.to_numeric(d[col], errors="coerce")
        if ser.notna().sum() == 0:
            return False
        if volume_col and volume_col in d.columns:
            vol = pd.to_numeric(d[volume_col], errors="coerce").fillna(0)
            return bool((vol > 0).any())
        return bool(ser.notna().any())

    def _add(label: str, mapping: list[tuple[str, str, str | None]]) -> None:
        cols: dict[str, str] = {}
        for view_label, col, volume_col in mapping:
            if _has_metric(col, volume_col):
                cols[view_label] = col
        if cols:
            specs[label] = cols

    _add("Atak", [("Skut%", "attack_kill_pct", "attack_t"), ("Eff%", "attack_eff_pct", "attack_t")])
    _add("Serwis", [("Ace%", "serve_ace_pct", "serve_t"), ("Eff%", "serve_eff_pct", "serve_t")])
    _add("Przyjecie", [("+/#%", "rx_pos_pct", "rx_t"), ("#%", "rx_exc_pct", "rx_t"), ("=%", "rx_err_pct", "rx_t")])
    _add("Blok", [("Pkt/set", "block_points_per_set", "sets_n")])

    preferred_orders = {
        "atakujacy": ["Atak", "Serwis", "Blok"],
        "srodkowy": ["Atak", "Blok", "Serwis"],
        "przyjmujacy": ["Atak", "Przyjecie", "Serwis"],
        "libero": ["Przyjecie"],
        "rozgrywajacy": ["Serwis", "Blok", "Atak"],
    }
    ordered = [label for label in preferred_orders.get(pos, ["Atak", "Przyjecie", "Serwis", "Blok"]) if label in specs]
    extras = [label for label in specs.keys() if label not in ordered]
    return ordered + extras, specs


def player_available_seasons(events_df: pd.DataFrame, team_name: str, player_name: str) -> list[str]:
    if events_df is None or events_df.empty:
        return []
    d = events_df.copy()
    for c in ["season_id", "team_name", "player_fullname"]:
        if c not in d.columns:
            d[c] = pd.NA
    d["season_id"] = d["season_id"].astype(str).str.strip()
    d["team_name"] = d["team_name"].astype(str).str.strip()
    d["player_fullname"] = d["player_fullname"].map(normalize_player_name_value).astype(str).str.strip()
    d = d[
        (d["team_name"] == str(team_name).strip())
        & (d["player_fullname"] == str(player_name).strip())
        & (d["season_id"] != "")
    ].copy()
    if d.empty:
        return []
    return sorted(d["season_id"].dropna().astype(str).unique().tolist(), key=_season_sort_key)


def _season_filtered_player_events(events_df: pd.DataFrame, team_name: str, player_name: str, season_id: str) -> pd.DataFrame:
    if events_df is None or events_df.empty:
        return pd.DataFrame()
    d = events_df.copy()
    for c in ["season_id", "team_name", "player_fullname"]:
        if c not in d.columns:
            d[c] = pd.NA
    d["season_id"] = d["season_id"].astype(str).str.strip()
    d["team_name"] = d["team_name"].astype(str).str.strip()
    d["player_fullname"] = d["player_fullname"].map(normalize_player_name_value).astype(str).str.strip()
    return d[
        (d["season_id"] == str(season_id).strip())
        & (d["team_name"] == str(team_name).strip())
        & (d["player_fullname"] == str(player_name).strip())
    ].copy()


def _season_filtered_events(events_df: pd.DataFrame, season_id: str) -> pd.DataFrame:
    if events_df is None or events_df.empty:
        return pd.DataFrame()
    d = events_df.copy()
    if "season_id" not in d.columns:
        d["season_id"] = pd.NA
    d["season_id"] = d["season_id"].astype(str).str.strip()
    return d[d["season_id"] == str(season_id).strip()].copy()


def _delta_text(delta: object, kind: str, mode: str = "abs") -> str:
    val = pd.to_numeric(delta, errors="coerce")
    if pd.isna(val):
        return "-"
    x = float(val)
    if mode == "pp":
        return f"{x:+.1f} pp"
    if str(kind) == "int":
        return f"{int(round(x)):+d}"
    if str(kind) == "float2":
        return f"{x:+.2f}"
    return f"{x:+.1f}"


def _compare_metric_rows(compare_df: pd.DataFrame, labels: list[str], rename_map: dict[str, str] | None = None) -> pd.DataFrame:
    cols = list(compare_df.columns) if compare_df is not None and not compare_df.empty else ["Metryka"]
    if compare_df is None or compare_df.empty or "Metryka" not in compare_df.columns:
        return pd.DataFrame(columns=cols)
    order_map = {str(label): idx for idx, label in enumerate(labels)}
    out = compare_df[compare_df["Metryka"].astype(str).isin(order_map.keys())].copy()
    if out.empty:
        return pd.DataFrame(columns=cols)
    out["__ord"] = out["Metryka"].astype(str).map(order_map)
    if rename_map:
        out["Metryka"] = out["Metryka"].astype(str).replace({str(k): str(v) for k, v in rename_map.items()})
    out = out.sort_values("__ord", kind="mergesort").drop(columns="__ord").reset_index(drop=True)
    return out[compare_df.columns.tolist()].copy()


def _season_compare_table(
    df_a: pd.DataFrame,
    df_b: pd.DataFrame,
    key_cols: list[str],
    metric_specs: list[tuple[str, str, str, str]],
    season_a: str,
    season_b: str,
    key_order: list[str] | None = None,
) -> pd.DataFrame:
    out_cols = list(key_cols)
    for _, label, delta_label, _ in metric_specs:
        out_cols.extend([f"{season_a} {label}", f"{season_b} {label}", delta_label])

    src_cols = list(key_cols) + [src for src, _, _, _ in metric_specs]
    left = (df_a.copy() if df_a is not None else pd.DataFrame(columns=src_cols))
    right = (df_b.copy() if df_b is not None else pd.DataFrame(columns=src_cols))
    for col in src_cols:
        if col not in left.columns:
            left[col] = pd.NA
        if col not in right.columns:
            right[col] = pd.NA
    left = left[src_cols].copy()
    right = right[src_cols].copy()

    rename_left = {src: f"{season_a} {label}" for src, label, _, _ in metric_specs}
    rename_right = {src: f"{season_b} {label}" for src, label, _, _ in metric_specs}
    out = left.rename(columns=rename_left).merge(right.rename(columns=rename_right), on=key_cols, how="outer")
    if out.empty:
        return pd.DataFrame(columns=out_cols)

    keep_mask = pd.Series(False, index=out.index)
    for _, label, delta_label, kind in metric_specs:
        col_a = f"{season_a} {label}"
        col_b = f"{season_b} {label}"
        out[col_a] = pd.to_numeric(out.get(col_a), errors="coerce")
        out[col_b] = pd.to_numeric(out.get(col_b), errors="coerce")
        if kind == "int":
            out[col_a] = out[col_a].fillna(0).round(0).astype(int)
            out[col_b] = out[col_b].fillna(0).round(0).astype(int)
            out[delta_label] = out[col_b] - out[col_a]
            keep_mask = keep_mask | (out[col_a] != 0) | (out[col_b] != 0)
        else:
            out[delta_label] = (out[col_b] - out[col_a]).round(1)
            keep_mask = keep_mask | out[col_a].notna() | out[col_b].notna()

    out = out[keep_mask].copy()
    if out.empty:
        return pd.DataFrame(columns=out_cols)

    if key_order and len(key_cols) == 1:
        key_col = key_cols[0]
        out[key_col] = pd.Categorical(out[key_col], categories=key_order, ordered=True)
        out = out.sort_values(key_col, kind="mergesort")
        out[key_col] = out[key_col].astype(str)

    return out[out_cols].reset_index(drop=True).copy()


def _kv_table_with_compare_delta(
    base_df: pd.DataFrame,
    compare_df: pd.DataFrame,
    labels: list[str],
    rename_map: dict[str, str] | None = None,
    delta_col: str = "Delta sezon",
) -> pd.DataFrame:
    if base_df is None or base_df.empty:
        return pd.DataFrame(columns=["Metryka", "Wartosc", delta_col])
    out = base_df.copy()
    if compare_df is None or compare_df.empty or "Metryka" not in compare_df.columns:
        return out
    cmp = _compare_metric_rows(compare_df, labels, rename_map)
    if cmp.empty or "Delta (B-A)" not in cmp.columns:
        return out
    out = out.merge(cmp[["Metryka", "Delta (B-A)"]], on="Metryka", how="left")
    out = out.rename(columns={"Delta (B-A)": delta_col})
    return out


def _compact_delta_text(value: object, kind: str = "pp") -> str:
    x = pd.to_numeric(value, errors="coerce")
    if pd.isna(x):
        return ""
    val = float(x)
    if kind == "int":
        if int(round(val)) == 0:
            return ""
        return f"{int(round(val)):+d}"
    if kind == "float2":
        if abs(val) < 1e-9:
            return ""
        return f"{_fmt_display(val, 'float2') if val < 0 else '+' + _fmt_display(val, 'float2')}"
    if abs(val) < 1e-9:
        return ""
    return f"{'+' if val > 0 else ''}{_fmt_display(val, 'num')}"


def _table_with_delta_text(
    base_df: pd.DataFrame,
    compare_df: pd.DataFrame,
    key_col: str,
    delta_specs: list[tuple[str, str, str]],
    delta_col: str = "Delta sezon",
) -> pd.DataFrame:
    if base_df is None or base_df.empty:
        return pd.DataFrame()
    out = base_df.copy()
    if compare_df is None or compare_df.empty or key_col not in compare_df.columns or key_col not in out.columns:
        return out
    cmp = compare_df.copy()
    texts: dict[str, str] = {}
    for _, row in cmp.iterrows():
        key = str(row.get(key_col, "") or "")
        if not key:
            continue
        parts: list[str] = []
        for col, label, kind in delta_specs:
            txt = _compact_delta_text(row.get(col), kind)
            if txt:
                parts.append(f"{label} {txt}")
        texts[key] = " | ".join(parts)
    out[delta_col] = out[key_col].astype(str).map(texts).fillna("")
    return out


def player_season_compare_tables(
    events_df: pd.DataFrame,
    team_name: str,
    player_name: str,
    season_a: str,
    season_b: str,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    cols = ["Metryka", str(season_a), str(season_b), "Delta (B-A)"]
    if not str(season_a).strip() or not str(season_b).strip() or str(season_a).strip() == str(season_b).strip():
        return pd.DataFrame(columns=cols), pd.DataFrame(columns=cols)

    d_a = _season_filtered_player_events(events_df, team_name, player_name, season_a)
    d_b = _season_filtered_player_events(events_df, team_name, player_name, season_b)
    if d_a.empty and d_b.empty:
        return pd.DataFrame(columns=cols), pd.DataFrame(columns=cols)

    s_a = player_profile_summary(d_a, team_name, player_name)
    s_b = player_profile_summary(d_b, team_name, player_name)

    volume_specs = [
        ("Mecze", "matches_n", "int", "abs"),
        ("Sety", "sets_n", "int", "abs"),
        ("Punkty", "points_n", "int", "abs"),
        ("Bledy", "errors_n", "int", "abs"),
        ("Akcje", "actions_n", "int", "abs"),
        ("Pkt/set", "points_per_set", "float2", "abs"),
        ("Atak T", "attack_t", "int", "abs"),
        ("Serwis T", "serve_t", "int", "abs"),
        ("Przyjecie T", "rx_t", "int", "abs"),
        ("Blok T", "block_t", "int", "abs"),
        ("Blok pkt", "block_point", "int", "abs"),
    ]
    quality_specs = [
        ("Atak Skut%", "attack_kill_pct", "pct", "pp"),
        ("Atak Eff%", "attack_eff_pct", "pct", "pp"),
        ("% Bledow ataku", "attack_err_pct", "pct", "pp"),
        ("% Zablok.", "attack_block_pct", "pct", "pp"),
        ("Ace%", "serve_ace_pct", "pct", "pp"),
        ("Err% serwisu", "serve_err_pct", "pct", "pp"),
        ("Eff% serwisu", "serve_eff_pct", "pct", "pp"),
        ("Sr. km/h", "serve_speed_avg", "float2", "abs"),
        ("Przyjecie +/#%", "rx_pos_pct", "pct", "pp"),
        ("Przyjecie #%", "rx_exc_pct", "pct", "pp"),
        ("Przyjecie =%", "rx_err_pct", "pct", "pp"),
        ("Blok pkt%", "block_point_pct", "pct", "pp"),
        ("Blok pkt/set", "block_points_per_set", "float2", "abs"),
    ]

    def _build(specs: list[tuple[str, str, str, str]]) -> pd.DataFrame:
        rows: list[dict[str, object]] = []
        for label, key, kind, mode in specs:
            v_a = pd.to_numeric(s_a.get(key), errors="coerce")
            v_b = pd.to_numeric(s_b.get(key), errors="coerce")
            if str(kind) == "int":
                a_blank = (pd.isna(v_a) or float(v_a) == 0.0)
                b_blank = (pd.isna(v_b) or float(v_b) == 0.0)
                if a_blank and b_blank:
                    continue
            else:
                if pd.isna(v_a) and pd.isna(v_b):
                    continue
            delta = np.nan
            if pd.notna(v_a) and pd.notna(v_b):
                delta = float(v_b) - float(v_a)
            rows.append(
                {
                    "Metryka": label,
                    str(season_a): _fmt_display(v_a, kind),
                    str(season_b): _fmt_display(v_b, kind),
                    "Delta (B-A)": _delta_text(delta, kind, mode),
                }
            )
        return pd.DataFrame(rows, columns=cols)

    return _build(volume_specs), _build(quality_specs)


def player_attack_breakdown_compare_table(
    events_df: pd.DataFrame,
    team_name: str,
    player_name: str,
    season_a: str,
    season_b: str,
) -> pd.DataFrame:
    cols = [
        "Skill",
        f"{season_a} T",
        f"{season_a} Skut%",
        f"{season_a} Eff%",
        f"{season_a} % ZABLK.",
        f"{season_a} % BLEDOW",
        f"{season_b} T",
        f"{season_b} Skut%",
        f"{season_b} Eff%",
        f"{season_b} % ZABLK.",
        f"{season_b} % BLEDOW",
        "Delta T",
        "Delta Skut (pp)",
        "Delta Eff (pp)",
        "Delta ZABLK. (pp)",
        "Delta BLEDOW (pp)",
    ]
    if not str(season_a).strip() or not str(season_b).strip() or str(season_a).strip() == str(season_b).strip():
        return pd.DataFrame(columns=cols)

    # This view needs full rally context inside each season to correctly tag
    # sideout and transition attacks for the selected player.
    d_a = _season_filtered_events(events_df, season_a)
    d_b = _season_filtered_events(events_df, season_b)
    a = player_attack_breakdown_table(d_a, team_name, player_name)
    b = player_attack_breakdown_table(d_b, team_name, player_name)
    if a.empty and b.empty:
        return pd.DataFrame(columns=cols)

    skill_order = [
        "ATAK PO PRZYJECIU",
        "PO PRZYJECIU #",
        "PO PRZYJECIU +",
        "PO PRZYJECIU !",
        "PO PRZYJECIU -",
        "KONTRATAK",
        "PO FREE BALLU",
        "PO OBRONIE",
        "PO WYBLOKU",
    ]

    out = _season_compare_table(
        a.rename(columns={"skill": "Skill"}),
        b.rename(columns={"skill": "Skill"}),
        ["Skill"],
        [
            ("attempts", "T", "Delta T", "int"),
            ("skut_pct", "Skut%", "Delta Skut (pp)", "pct"),
            ("eff_pct", "Eff%", "Delta Eff (pp)", "pct"),
            ("blocked_pct", "% ZABLK.", "Delta ZABLK. (pp)", "pct"),
            ("error_pct", "% BLEDOW", "Delta BLEDOW (pp)", "pct"),
        ],
        season_a,
        season_b,
        key_order=skill_order,
    )
    return out[cols].copy() if not out.empty else pd.DataFrame(columns=cols)


def player_attack_combinations_compare_table(
    events_df: pd.DataFrame,
    team_name: str,
    player_name: str,
    season_a: str,
    season_b: str,
    top_n: int = 8,
) -> pd.DataFrame:
    cols = [
        "Kombinacja",
        f"{season_a} T",
        f"{season_a} % ATAK",
        f"{season_a} % EFF",
        f"{season_a} % ZABLK.",
        f"{season_a} % BLEDOW",
        f"{season_b} T",
        f"{season_b} % ATAK",
        f"{season_b} % EFF",
        f"{season_b} % ZABLK.",
        f"{season_b} % BLEDOW",
        "Delta T",
        "Delta ATAK (pp)",
        "Delta EFF (pp)",
        "Delta ZABLK. (pp)",
        "Delta BLEDOW (pp)",
    ]
    d_a = _season_filtered_player_events(events_df, team_name, player_name, season_a)
    d_b = _season_filtered_player_events(events_df, team_name, player_name, season_b)
    a = player_attack_combinations_table(d_a, team_name, player_name, top_n=999)
    b = player_attack_combinations_table(d_b, team_name, player_name, top_n=999)
    if a.empty and b.empty:
        return pd.DataFrame(columns=cols)
    out = _season_compare_table(
        a.rename(columns={"combination": "Kombinacja"}),
        b.rename(columns={"combination": "Kombinacja"}),
        ["Kombinacja"],
        [
            ("attempts", "T", "Delta T", "int"),
            ("skut_pct", "% ATAK", "Delta ATAK (pp)", "pct"),
            ("eff_pct", "% EFF", "Delta EFF (pp)", "pct"),
            ("blocked_pct", "% ZABLK.", "Delta ZABLK. (pp)", "pct"),
            ("error_pct", "% BLEDOW", "Delta BLEDOW (pp)", "pct"),
        ],
        season_a,
        season_b,
    )
    if out.empty:
        return pd.DataFrame(columns=cols)
    out["_max_t"] = out[[f"{season_a} T", f"{season_b} T"]].max(axis=1)
    out = out.sort_values(["_max_t", f"{season_b} % ATAK", "Kombinacja"], ascending=[False, False, True], kind="mergesort")
    out = out.head(int(max(1, top_n))).drop(columns="_max_t")
    return out[cols].reset_index(drop=True).copy()


def player_attack_phase_compare_table(
    events_df: pd.DataFrame,
    team_name: str,
    player_name: str,
    season_a: str,
    season_b: str,
) -> pd.DataFrame:
    cols = [
        "Faza",
        f"{season_a} T",
        f"{season_a} % ATAK",
        f"{season_a} % EFF",
        f"{season_a} % ZABLK.",
        f"{season_a} % BLEDOW",
        f"{season_b} T",
        f"{season_b} % ATAK",
        f"{season_b} % EFF",
        f"{season_b} % ZABLK.",
        f"{season_b} % BLEDOW",
        "Delta T",
        "Delta ATAK (pp)",
        "Delta EFF (pp)",
        "Delta ZABLK. (pp)",
        "Delta BLEDOW (pp)",
    ]
    d_a = _season_filtered_events(events_df, season_a)
    d_b = _season_filtered_events(events_df, season_b)
    a = player_attack_phase_table(d_a, team_name, player_name)
    b = player_attack_phase_table(d_b, team_name, player_name)
    if a.empty and b.empty:
        return pd.DataFrame(columns=cols)
    return _season_compare_table(
        a.rename(columns={"phase": "Faza"}),
        b.rename(columns={"phase": "Faza"}),
        ["Faza"],
        [
            ("attempts", "T", "Delta T", "int"),
            ("skut_pct", "% ATAK", "Delta ATAK (pp)", "pct"),
            ("eff_pct", "% EFF", "Delta EFF (pp)", "pct"),
            ("blocked_pct", "% ZABLK.", "Delta ZABLK. (pp)", "pct"),
            ("error_pct", "% BLEDOW", "Delta BLEDOW (pp)", "pct"),
        ],
        season_a,
        season_b,
        key_order=["0-10", "11-19", "20+", "TB 10+"],
    )[cols].copy()


def player_attack_direction_compare_table(
    events_df: pd.DataFrame,
    team_name: str,
    player_name: str,
    season_a: str,
    season_b: str,
    attack_skill_type: str = "",
    blockers_filter: str = "",
    combination_filter: str = "",
) -> pd.DataFrame:
    cols = [
        "Kierunek",
        f"{season_a} T",
        f"{season_a} % ATAK",
        f"{season_a} % EFF",
        f"{season_b} T",
        f"{season_b} % ATAK",
        f"{season_b} % EFF",
        "Delta T",
        "Delta ATAK (pp)",
        "Delta EFF (pp)",
    ]
    d_a = _season_filtered_player_events(events_df, team_name, player_name, season_a)
    d_b = _season_filtered_player_events(events_df, team_name, player_name, season_b)
    a = player_attack_direction_table(
        d_a,
        team_name,
        player_name,
        attack_skill_type=attack_skill_type,
        blockers_filter=blockers_filter,
        combination_filter=combination_filter,
    )
    b = player_attack_direction_table(
        d_b,
        team_name,
        player_name,
        attack_skill_type=attack_skill_type,
        blockers_filter=blockers_filter,
        combination_filter=combination_filter,
    )
    if a.empty and b.empty:
        return pd.DataFrame(columns=cols)
    out = _season_compare_table(
        a.assign(Kierunek=a["end_zone"].astype("Int64").astype(str)),
        b.assign(Kierunek=b["end_zone"].astype("Int64").astype(str)),
        ["Kierunek"],
        [
            ("attempts", "T", "Delta T", "int"),
            ("skut_pct", "% ATAK", "Delta ATAK (pp)", "pct"),
            ("eff_pct", "% EFF", "Delta EFF (pp)", "pct"),
        ],
        season_a,
        season_b,
        key_order=[str(i) for i in range(1, 10)],
    )
    return out[cols].copy() if not out.empty else pd.DataFrame(columns=cols)


def player_reception_type_compare_table(
    events_df: pd.DataFrame,
    team_name: str,
    player_name: str,
    season_a: str,
    season_b: str,
) -> pd.DataFrame:
    cols = [
        "Typ",
        f"{season_a} TOT",
        f"{season_a} Rec. +/#",
        f"{season_a} Rec. #",
        f"{season_a} Rec. /",
        f"{season_a} Rec. =",
        f"{season_b} TOT",
        f"{season_b} Rec. +/#",
        f"{season_b} Rec. #",
        f"{season_b} Rec. /",
        f"{season_b} Rec. =",
        "Delta TOT",
        "Delta Rec. +/# (pp)",
        "Delta Rec. # (pp)",
        "Delta Rec. / (pp)",
        "Delta Rec. = (pp)",
    ]
    d_a = _season_filtered_events(events_df, season_a)
    d_b = _season_filtered_events(events_df, season_b)
    a = player_reception_type_table(d_a, team_name, player_name)
    b = player_reception_type_table(d_b, team_name, player_name)
    if a.empty and b.empty:
        return pd.DataFrame(columns=cols)
    return _season_compare_table(
        a.rename(columns={"serve_type": "Typ"}),
        b.rename(columns={"serve_type": "Typ"}),
        ["Typ"],
        [
            ("rx_t", "TOT", "Delta TOT", "int"),
            ("rx_pos_pct", "Rec. +/#", "Delta Rec. +/# (pp)", "pct"),
            ("rx_exc_pct", "Rec. #", "Delta Rec. # (pp)", "pct"),
            ("rx_slash_pct", "Rec. /", "Delta Rec. / (pp)", "pct"),
            ("rx_err_pct", "Rec. =", "Delta Rec. = (pp)", "pct"),
        ],
        season_a,
        season_b,
        key_order=["ALL", "SQ", "SM", "ST", "SO", "UNK"],
    )[cols].copy()


def build_player360_bundle(
    events_scope: pd.DataFrame,
    files_scope: pd.DataFrame,
    team_name: str,
    player_name: str,
    base_season: str,
    compare_season: str = "",
    top_n: int = 8,
    min_player_attacks: int = 10,
    attack_skill_type: str = "",
    blockers_filter: str = "",
    combination_filter: str = "",
) -> dict[str, object]:
    base_season_txt = str(base_season).strip()
    compare_season_txt = str(compare_season).strip()
    profile_events_base = _season_filtered_events(events_scope, base_season_txt) if base_season_txt else events_scope.copy()
    if profile_events_base is None or profile_events_base.empty:
        profile_events_base = events_scope.copy()

    profile_files_base = files_scope.copy() if files_scope is not None else pd.DataFrame()
    if (
        base_season_txt
        and profile_files_base is not None
        and not profile_files_base.empty
        and "season_id" in profile_files_base.columns
    ):
        pf = profile_files_base.copy()
        pf["season_id"] = pf["season_id"].astype(str).str.strip()
        profile_files_base = pf[pf["season_id"].astype(str) == base_season_txt].copy()

    player_metrics_base = _calc_metrics(profile_events_base, ["team_name", "player_fullname", "player_position"])
    profile_summary = player_profile_summary(profile_events_base, team_name, player_name)
    player_breakdown_df = player_attack_breakdown_table(profile_events_base, team_name, player_name)
    player_combo_df = player_attack_combinations_table(profile_events_base, team_name, player_name, top_n=int(top_n))
    player_phase_df = player_attack_phase_table(profile_events_base, team_name, player_name)
    player_direction_df = player_attack_direction_table(
        profile_events_base,
        team_name,
        player_name,
        attack_skill_type=attack_skill_type,
        blockers_filter=blockers_filter,
        combination_filter=combination_filter,
    )
    player_rx_df = player_reception_type_table(profile_events_base, team_name, player_name)
    player_match_log_df = player_match_log_table(profile_events_base, profile_files_base, team_name, player_name)
    player_context_df = player_position_context_table(
        player_metrics_base,
        team_name,
        player_name,
        min_attack_t=int(min_player_attacks),
        min_rx_t=int(min_player_attacks),
        min_serve_t=int(min_player_attacks),
        min_block_t=max(1, int(min_player_attacks // 2)),
    )
    player_pos_code = str(profile_summary.get("player_position", "")).strip()
    mb_summary_df = pd.DataFrame()
    mb_matrix_df = pd.DataFrame()
    mb_detail_df = pd.DataFrame()
    rx_zone_df = pd.DataFrame()
    rx_sideout_df = pd.DataFrame()
    if player_pos_code == "srodkowy":
        mb_summary_df, mb_matrix_df, mb_detail_df = player_middle_block_tables(profile_events_base, team_name, player_name)
    elif player_pos_code in {"przyjmujacy", "libero"}:
        rx_zone_df = player_reception_zone_table(profile_events_base, team_name, player_name)
        rx_sideout_df = player_sideout_after_own_reception_table(profile_events_base, team_name, player_name)

    rx_t_profile = pd.to_numeric(profile_summary.get("rx_t"), errors="coerce")
    rx_t_profile_int = int(round(float(rx_t_profile))) if pd.notna(rx_t_profile) else 0
    cmp_enabled = bool(compare_season_txt and compare_season_txt != base_season_txt)
    cmp_metrics_all_df = pd.DataFrame()
    cmp_attack_df = pd.DataFrame()
    cmp_combo_df = pd.DataFrame()
    cmp_phase_df = pd.DataFrame()
    cmp_direction_df = pd.DataFrame()
    cmp_rx_type_df = pd.DataFrame()
    if cmp_enabled:
        cmp_volume_df, cmp_quality_df = player_season_compare_tables(
            events_scope,
            team_name,
            player_name,
            compare_season_txt,
            base_season_txt,
        )
        cmp_metrics_all_df = (
            pd.concat([x for x in [cmp_volume_df, cmp_quality_df] if x is not None and not x.empty], ignore_index=True)
            if ((cmp_volume_df is not None and not cmp_volume_df.empty) or (cmp_quality_df is not None and not cmp_quality_df.empty))
            else pd.DataFrame()
        )
        cmp_attack_df = player_attack_breakdown_compare_table(
            events_scope,
            team_name,
            player_name,
            compare_season_txt,
            base_season_txt,
        )
        cmp_combo_df = player_attack_combinations_compare_table(
            events_scope,
            team_name,
            player_name,
            compare_season_txt,
            base_season_txt,
            top_n=int(top_n),
        )
        cmp_phase_df = player_attack_phase_compare_table(
            events_scope,
            team_name,
            player_name,
            compare_season_txt,
            base_season_txt,
        )
        cmp_direction_df = player_attack_direction_compare_table(
            events_scope,
            team_name,
            player_name,
            compare_season_txt,
            base_season_txt,
            attack_skill_type=attack_skill_type,
            blockers_filter=blockers_filter,
            combination_filter=combination_filter,
        )
        if int(rx_t_profile_int) > 0:
            cmp_rx_type_df = player_reception_type_compare_table(
                events_scope,
                team_name,
                player_name,
                compare_season_txt,
                base_season_txt,
            )

    return {
        "profile_summary": profile_summary,
        "player_breakdown_df": player_breakdown_df,
        "player_combo_df": player_combo_df,
        "player_phase_df": player_phase_df,
        "player_direction_df": player_direction_df,
        "player_rx_df": player_rx_df,
        "player_match_log_df": player_match_log_df,
        "player_context_df": player_context_df,
        "player_pos_code": player_pos_code,
        "mb_summary_df": mb_summary_df,
        "mb_matrix_df": mb_matrix_df,
        "mb_detail_df": mb_detail_df,
        "rx_zone_df": rx_zone_df,
        "rx_sideout_df": rx_sideout_df,
        "rx_t_profile_int": rx_t_profile_int,
        "cmp_enabled": cmp_enabled,
        "cmp_metrics_all_df": cmp_metrics_all_df,
        "cmp_attack_df": cmp_attack_df,
        "cmp_combo_df": cmp_combo_df,
        "cmp_phase_df": cmp_phase_df,
        "cmp_direction_df": cmp_direction_df,
        "cmp_rx_type_df": cmp_rx_type_df,
        "base_season": base_season_txt,
        "compare_season": compare_season_txt,
        "attack_skill_type": str(attack_skill_type or "").strip().upper(),
        "blockers_filter": str(blockers_filter or "").strip(),
        "combination_filter": str(combination_filter or "").strip().upper(),
    }


def get_player360_bundle(
    analysis_scope_key: tuple[object, ...],
    events_scope: pd.DataFrame,
    files_scope: pd.DataFrame,
    team_name: str,
    player_name: str,
    base_season: str,
    compare_season: str = "",
    top_n: int = 8,
    min_player_attacks: int = 10,
    attack_skill_type: str = "",
    blockers_filter: str = "",
    combination_filter: str = "",
) -> dict[str, object]:
    cache_key = (
        int(PLAYER360_CACHE_SCHEMA_VERSION),
        tuple(analysis_scope_key),
        str(team_name).strip(),
        str(player_name).strip(),
        str(base_season).strip(),
        str(compare_season).strip(),
        int(top_n),
        int(min_player_attacks),
        str(attack_skill_type or "").strip().upper(),
        str(blockers_filter or "").strip(),
        str(combination_filter or "").strip().upper(),
    )
    cache = st.session_state.get("_player360_cache")
    if not isinstance(cache, dict):
        cache = {}
    bundle = cache.get(cache_key)
    if bundle is not None:
        return bundle

    bundle = build_player360_bundle(
        events_scope,
        files_scope,
        team_name=team_name,
        player_name=player_name,
        base_season=base_season,
        compare_season=compare_season,
        top_n=int(top_n),
        min_player_attacks=int(min_player_attacks),
        attack_skill_type=attack_skill_type,
        blockers_filter=blockers_filter,
        combination_filter=combination_filter,
    )
    cache[cache_key] = bundle
    while len(cache) > 48:
        try:
            cache.pop(next(iter(cache)))
        except Exception:
            break
    st.session_state["_player360_cache"] = cache
    return bundle


def _non_empty_text_mask(series: pd.Series) -> pd.Series:
    txt = series.astype(str).str.strip()
    return (~txt.isin(["", "nan", "None", "<NA>"])) & series.notna()


def _short_player_name(name: object) -> str:
    txt = normalize_player_name_value(name)
    parts = [p for p in str(txt or "").strip().split() if p]
    if len(parts) >= 2:
        return f"{parts[0]} {parts[-1]}"
    return str(txt or "").strip()


def _extract_setter_base_series(
    combination_s: pd.Series | None,
    code_s: pd.Series | None = None,
    custom_s: pd.Series | None = None,
) -> pd.Series:
    idx = None
    for ser in [combination_s, code_s, custom_s]:
        if ser is not None:
            idx = ser.index
            break
    if idx is None:
        return pd.Series(dtype=object)

    out = pd.Series(pd.NA, index=idx, dtype="object")
    for ser in [combination_s, code_s, custom_s]:
        if ser is None:
            continue
        cur = (
            ser.astype("string")
            .str.upper()
            .str.extract(r"(K1|K7|K2|KE)", expand=False)
        )
        out = out.where(_non_empty_text_mask(out), cur)
    return out.astype("string").fillna("").str.strip().str.upper()


def _set_phase_detail_series(
    set_number_s: pd.Series,
    team_score_before_s: pd.Series,
    opp_score_before_s: pd.Series,
) -> pd.Series:
    base_index = None
    for ser in [set_number_s, team_score_before_s, opp_score_before_s]:
        if isinstance(ser, pd.Series):
            base_index = ser.index
            break
    if base_index is None:
        base_index = pd.RangeIndex(1)

    def _as_series(value: object) -> pd.Series:
        if isinstance(value, pd.Series):
            return value.reindex(base_index)
        if value is None or np.isscalar(value):
            return pd.Series(value, index=base_index)
        ser = pd.Series(value)
        if len(ser) == len(base_index):
            ser.index = base_index
            return ser
        return pd.Series(pd.NA, index=base_index)

    set_number_s = _as_series(set_number_s)
    team_score_before_s = _as_series(team_score_before_s)
    opp_score_before_s = _as_series(opp_score_before_s)

    sn = pd.to_numeric(set_number_s, errors="coerce")
    team_sc = pd.to_numeric(team_score_before_s, errors="coerce")
    opp_sc = pd.to_numeric(opp_score_before_s, errors="coerce")
    score_max = np.maximum(team_sc.fillna(-1), opp_sc.fillna(-1))
    out = pd.Series("Inne", index=sn.index, dtype="object")
    tb_mask = (sn == 5) & (score_max >= 10)
    out.loc[tb_mask] = "TB 10+"
    rem = ~tb_mask
    out.loc[rem & (score_max >= 0) & (score_max <= 10)] = "0-10"
    out.loc[rem & (score_max >= 11) & (score_max <= 19)] = "11-19"
    out.loc[rem & (score_max >= 20)] = "20+"
    out.loc[sn.isna()] = "Inne"
    return out


def _team_recent_match_files(files_df: pd.DataFrame, team_name: str, recent_n: int = 0) -> pd.DataFrame:
    cols = ["season_id", "match_id", "match_date", "team_home", "team_away"]
    if files_df is None or files_df.empty or not str(team_name).strip():
        return pd.DataFrame(columns=cols)

    f = files_df.copy()
    for c in cols:
        if c not in f.columns:
            f[c] = pd.NA
    f["season_id"] = f["season_id"].astype(str).str.strip()
    f["match_id"] = f["match_id"].astype(str).str.strip()
    f["team_home"] = f["team_home"].map(normalize_team_name).astype(str).str.strip()
    f["team_away"] = f["team_away"].map(normalize_team_name).astype(str).str.strip()
    f["match_date"] = f["match_date"].astype(str).str.strip()
    team_txt = str(team_name).strip()
    f = f[
        (f["match_id"] != "")
        & ((f["team_home"] == team_txt) | (f["team_away"] == team_txt))
    ].copy()
    if f.empty:
        return pd.DataFrame(columns=cols)
    f["match_date_dt"] = pd.to_datetime(f["match_date"], errors="coerce")
    f = f.sort_values(["match_date_dt", "match_id"], ascending=[False, False], kind="mergesort")
    f = f.drop_duplicates("match_id", keep="first")
    if int(recent_n) > 0:
        f = f.head(int(recent_n)).copy()
    return f[cols].copy()


def _setter_prev_input_bucket(prev_skill_s: pd.Series, prev_effect_s: pd.Series, rx_bucket_s: pd.Series) -> pd.Series:
    prev_skill = prev_skill_s.astype(str).str.strip().str.upper()
    prev_eff = prev_effect_s.astype(str).str.strip()
    rx_bucket = rx_bucket_s.astype(str).str.strip()

    out = pd.Series("Inne", index=prev_skill.index, dtype="object")
    out.loc[(prev_skill == "R") & (prev_eff.isin(["#", "+"]))] = "Dobre (+/#)"
    out.loc[(prev_skill == "R") & (prev_eff.isin(["-", "!"]))] = "Odrzucone (-/!)"
    out.loc[(prev_skill == "R") & (prev_eff == "/")] = "Freeball"
    out.loc[prev_skill == "F"] = "Freeball"
    out.loc[prev_skill.isin(["D", "B"])] = "Po obronie/bloku"

    # Fallback do kontektu wymiany, gdy poprzednia akcja nie daje czytelnej klasy.
    out.loc[(out == "Inne") & (rx_bucket.isin(["#", "+"]))] = "Dobre (+/#)"
    out.loc[(out == "Inne") & (rx_bucket.isin(["-", "!"]))] = "Odrzucone (-/!)"
    return out


def opponent_setter_profile_rows(
    events_df: pd.DataFrame,
    files_df: pd.DataFrame,
    team_name: str,
    recent_n: int = 0,
) -> pd.DataFrame:
    cols = [
        "season_id",
        "match_id",
        "match_date",
        "opponent",
        "setter_name",
        "setter_number",
        "rotation",
        "opp_rotation",
        "possession_phase",
        "set_phase_detail",
        "rx_quality",
        "base",
        "attack_player_fullname",
        "attack_player_short",
        "attack_player_position",
        "attack_combination",
        "attack_effect",
    ]
    team_txt = str(team_name).strip()
    if events_df is None or events_df.empty or not team_txt:
        return pd.DataFrame(columns=cols)

    team_matches = _team_recent_match_files(files_df, team_txt, recent_n=recent_n)
    if team_matches.empty:
        return pd.DataFrame(columns=cols)
    match_ids = set(team_matches["match_id"].astype(str).tolist())

    d = events_df.copy()
    need = [
        "season_id",
        "match_id",
        "exchange_id",
        "team_symbol",
        "team_name",
        "player_fullname",
        "player_number",
        "player_position",
        "skill",
        "effect",
        "play_in_exchange",
        "_rowid",
        "combination",
        "code",
        "custom",
    ]
    for c in need:
        if c not in d.columns:
            d[c] = pd.NA
    d["match_id"] = d["match_id"].astype(str).str.strip()
    d["exchange_id"] = d["exchange_id"].astype(str).str.strip()
    d["team_symbol"] = d["team_symbol"].astype(str).str.strip()
    d["team_name"] = d["team_name"].map(normalize_team_name).astype(str).str.strip()
    d["player_fullname"] = d["player_fullname"].map(normalize_player_name_value).astype(str).str.strip()
    d["player_number"] = d["player_number"].astype(str).str.strip()
    d["player_position"] = d["player_position"].map(_normalize_position)
    d["skill"] = d["skill"].astype(str).str.strip().str.upper()
    d["effect"] = d["effect"].astype(str).str.strip()
    d["play_in_exchange"] = pd.to_numeric(d["play_in_exchange"], errors="coerce").fillna(0)
    d["_rowid"] = pd.to_numeric(d["_rowid"], errors="coerce")
    d = d[d["match_id"].isin(match_ids)].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)
    d["_ord"] = np.where(d["_rowid"].notna(), d["_rowid"], np.arange(len(d), dtype=float))
    d = ensure_combo_columns(d)

    ctx = build_team_exchange_context(d)
    if ctx.empty:
        return pd.DataFrame(columns=cols)
    ctx["team_name"] = ctx["team_name"].map(normalize_team_name).astype(str).str.strip()
    ctx = ctx[ctx["team_name"] == team_txt].copy()
    if ctx.empty:
        return pd.DataFrame(columns=cols)

    sets = d[(d["team_name"] == team_txt) & (d["skill"] == "E")].copy()
    if sets.empty:
        return pd.DataFrame(columns=cols)
    sets["base"] = _extract_setter_base_series(sets.get("combination"), sets.get("code"), sets.get("custom"))
    sets = sets[sets["base"].isin(SETTER_BASE_ORDER)].copy()
    if sets.empty:
        return pd.DataFrame(columns=cols)
    sets = sets.reset_index(drop=True)
    sets["set_row_id"] = np.arange(len(sets), dtype=int)
    sets["setter_name"] = sets["player_fullname"].astype(str).str.strip()
    sets["setter_number"] = sets["player_number"].astype(str).str.strip()

    ctx_use = ctx[
        [
            "match_id",
            "exchange_id",
            "team_symbol",
            "opponent",
            "rotation",
            "opp_rotation",
            "rx_bucket",
            "so_n",
            "bp_n",
            "team_score_before",
            "opp_score_before",
        ]
    ].drop_duplicates(["match_id", "exchange_id", "team_symbol"], keep="last")
    sets = sets.merge(ctx_use, on=["match_id", "exchange_id", "team_symbol"], how="left")
    sets["possession_phase"] = np.where(
        pd.to_numeric(sets["so_n"], errors="coerce").fillna(0) == 1,
        "SO",
        np.where(pd.to_numeric(sets["bp_n"], errors="coerce").fillna(0) == 1, "BP", "Inne"),
    )
    sets["set_phase_detail"] = _set_phase_detail_series(
        sets.get("set_number"),
        sets.get("team_score_before"),
        sets.get("opp_score_before"),
    )

    meta = team_matches.copy()
    meta["match_id"] = meta["match_id"].astype(str).str.strip()
    meta = meta.drop_duplicates("match_id", keep="first")
    sets = sets.drop(columns=["match_date"], errors="ignore")
    sets = sets.merge(meta[["match_id", "match_date"]], on="match_id", how="left")

    same_team_actions = d[d["team_name"] == team_txt][
        ["match_id", "exchange_id", "team_symbol", "skill", "effect", "play_in_exchange", "_ord"]
    ].copy()
    prev_link = sets[
        ["set_row_id", "match_id", "exchange_id", "team_symbol", "play_in_exchange", "_ord"]
    ].merge(
        same_team_actions,
        on=["match_id", "exchange_id", "team_symbol"],
        how="left",
        suffixes=("_set", "_prev"),
    )
    prev_link = prev_link[
        (prev_link["_ord_prev"] < prev_link["_ord_set"])
        | (
            (prev_link["_ord_prev"] == prev_link["_ord_set"])
            & (prev_link["play_in_exchange_prev"] < prev_link["play_in_exchange_set"])
        )
    ].copy()
    if not prev_link.empty:
        prev_link = (
            prev_link.sort_values(["set_row_id", "_ord_prev", "play_in_exchange_prev"], kind="mergesort")
            .groupby("set_row_id", observed=True)
            .tail(1)
            .rename(columns={"skill": "prev_skill", "effect": "prev_effect"})
        )
        sets = sets.merge(prev_link[["set_row_id", "prev_skill", "prev_effect"]], on="set_row_id", how="left")
    else:
        sets["prev_skill"] = pd.NA
        sets["prev_effect"] = pd.NA

    attacks = d[(d["team_name"] == team_txt) & (d["skill"] == "A")].copy()
    attacks["attack_combination"] = attacks["combination"].astype(str).str.strip().str.upper()
    att_link = sets[
        ["set_row_id", "match_id", "exchange_id", "team_symbol", "play_in_exchange", "_ord"]
    ].merge(
        attacks[
            [
                "match_id",
                "exchange_id",
                "team_symbol",
                "effect",
                "player_fullname",
                "player_position",
                "attack_combination",
                "play_in_exchange",
                "_ord",
            ]
        ],
        on=["match_id", "exchange_id", "team_symbol"],
        how="left",
        suffixes=("_set", "_att"),
    )
    att_link = att_link[
        (att_link["_ord_att"] > att_link["_ord_set"])
        | (
            (att_link["_ord_att"] == att_link["_ord_set"])
            & (att_link["play_in_exchange_att"] > att_link["play_in_exchange_set"])
        )
    ].copy()
    if not att_link.empty:
        att_link = (
            att_link.sort_values(["set_row_id", "_ord_att", "play_in_exchange_att"], kind="mergesort")
            .groupby("set_row_id", observed=True)
            .head(1)
            .rename(
                columns={
                    "effect": "attack_effect",
                    "player_fullname": "attack_player_fullname",
                    "player_position": "attack_player_position",
                }
            )
        )
        sets = sets.merge(
            att_link[
                [
                    "set_row_id",
                    "attack_effect",
                    "attack_player_fullname",
                    "attack_player_position",
                    "attack_combination",
                ]
            ],
            on="set_row_id",
            how="left",
        )
    else:
        sets["attack_effect"] = pd.NA
        sets["attack_player_fullname"] = pd.NA
        sets["attack_player_position"] = pd.NA
        sets["attack_combination"] = pd.NA

    sets["rx_quality"] = _setter_prev_input_bucket(
        sets.get("prev_skill", pd.Series(index=sets.index, dtype=object)),
        sets.get("prev_effect", pd.Series(index=sets.index, dtype=object)),
        sets.get("rx_bucket", pd.Series(index=sets.index, dtype=object)),
    )
    sets["attack_player_short"] = sets["attack_player_fullname"].map(_short_player_name)
    sets["attack_player_position"] = sets["attack_player_position"].astype(str).str.strip()
    sets["attack_combination"] = sets["attack_combination"].astype(str).str.strip().str.upper()
    sets["attack_effect"] = sets["attack_effect"].astype(str).str.strip()
    sets["match_date"] = sets["match_date"].fillna("").astype(str).str.strip()
    sets["season_id"] = sets["season_id"].astype(str).str.strip()
    sets["rotation"] = pd.to_numeric(sets["rotation"], errors="coerce").round().astype("Int64")
    sets["opp_rotation"] = pd.to_numeric(sets["opp_rotation"], errors="coerce").round().astype("Int64")
    sets["match_date_dt"] = pd.to_datetime(sets["match_date"], errors="coerce")
    sets = sets.sort_values(
        ["match_date_dt", "match_id", "set_number", "play_in_exchange"],
        ascending=[False, False, True, True],
        kind="mergesort",
    )
    return sets[cols].copy()


def setter_base_summary_table(profile_df: pd.DataFrame) -> pd.DataFrame:
    cols = ["Baza", "N", "Udzial %", "SO N", "SO %", "BP N", "BP %", "Atak T", "A%", "E%", "Top komb.", "Top zawodnik"]
    if profile_df is None or profile_df.empty:
        return pd.DataFrame(columns=cols)
    d = profile_df.copy()
    total_n = int(len(d))
    so_total = int((d["possession_phase"].astype(str) == "SO").sum())
    bp_total = int((d["possession_phase"].astype(str) == "BP").sum())
    att_mask_all = _non_empty_text_mask(d["attack_effect"])

    def _top_label(src: pd.DataFrame, col: str) -> str:
        if col not in src.columns:
            return ""
        ser = src[col].astype(str).str.strip()
        ser = ser[~ser.isin(["", "nan", "None", "<NA>"])]
        if ser.empty:
            return ""
        top = (
            ser.value_counts(dropna=False)
            .rename_axis(col)
            .reset_index(name="n")
            .sort_values(["n", col], ascending=[False, True], kind="mergesort")
        )
        return str(top.iloc[0][col])

    rows: list[dict[str, object]] = []
    for base in SETTER_BASE_ORDER:
        src = d[d["base"].astype(str) == str(base)].copy()
        n = int(len(src))
        so_n = int((src["possession_phase"].astype(str) == "SO").sum())
        bp_n = int((src["possession_phase"].astype(str) == "BP").sum())
        att_mask = _non_empty_text_mask(src["attack_effect"]) if not src.empty else pd.Series(dtype=bool)
        att_src = src.loc[att_mask].copy() if n > 0 else pd.DataFrame()
        att_n = int(len(att_src))
        kills = int((att_src["attack_effect"].astype(str) == "#").sum()) if att_n > 0 else 0
        errs = int((att_src["attack_effect"].astype(str) == "=").sum()) if att_n > 0 else 0
        blocks = int((att_src["attack_effect"].astype(str) == "/").sum()) if att_n > 0 else 0
        rows.append(
            {
                "Baza": base,
                "N": n,
                "Udzial %": round(100.0 * n / total_n, 1) if total_n > 0 else np.nan,
                "SO N": so_n,
                "SO %": round(100.0 * so_n / so_total, 1) if so_total > 0 else np.nan,
                "BP N": bp_n,
                "BP %": round(100.0 * bp_n / bp_total, 1) if bp_total > 0 else np.nan,
                "Atak T": att_n,
                "A%": round(100.0 * kills / att_n, 1) if att_n > 0 else np.nan,
                "E%": round(100.0 * (kills - errs - blocks) / att_n, 1) if att_n > 0 else np.nan,
                "Top komb.": _top_label(att_src, "attack_combination"),
                "Top zawodnik": _top_label(att_src, "attack_player_short"),
            }
        )
    out = pd.DataFrame(rows, columns=cols)
    out = out[(pd.to_numeric(out["N"], errors="coerce").fillna(0) > 0)].copy()
    return out.reset_index(drop=True)


def setter_distribution_matrix(profile_df: pd.DataFrame, value_col: str, top_n: int = 8) -> pd.DataFrame:
    if profile_df is None or profile_df.empty or value_col not in profile_df.columns:
        return pd.DataFrame()
    d = profile_df.copy()
    d[value_col] = d[value_col].astype(str).str.strip()
    d = d[~d[value_col].isin(["", "nan", "None", "<NA>"])].copy()
    if d.empty:
        return pd.DataFrame()

    top_values = (
        d.groupby(value_col, observed=True)
        .size()
        .reset_index(name="n")
        .sort_values(["n", value_col], ascending=[False, True], kind="mergesort")
        .head(max(1, int(top_n)))
    )[value_col].astype(str).tolist()
    if not top_values:
        return pd.DataFrame()

    counts = d.pivot_table(index="base", columns=value_col, values="match_id", aggfunc="size", fill_value=0)
    counts = counts.reindex(index=SETTER_BASE_ORDER, fill_value=0)
    counts = counts.reindex(columns=top_values, fill_value=0)
    shares = (100.0 * counts.div(counts.sum(axis=1).replace(0, np.nan), axis=0)).round(1)
    shares = shares.reset_index().rename(columns={"base": "Baza"})
    return shares


def setter_base_detail_table(profile_df: pd.DataFrame, top_n: int = 24) -> pd.DataFrame:
    cols = ["Baza", "Atakujacy", "Kombinacja", "N", "SO N", "BP N", "A%", "E%"]
    if profile_df is None or profile_df.empty:
        return pd.DataFrame(columns=cols)
    d = profile_df.copy()
    d = d[_non_empty_text_mask(d["attack_effect"])].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)
    d["attack_player_short"] = d["attack_player_short"].astype(str).str.strip().replace({"": "—", "nan": "—", "None": "—", "<NA>": "—"})
    d["attack_combination"] = d["attack_combination"].astype(str).str.strip().str.upper().replace({"": "—", "NAN": "—", "NONE": "—", "<NA>": "—"})
    g = (
        d.groupby(["base", "attack_player_short", "attack_combination"], observed=True)
        .agg(
            N=("attack_effect", "size"),
            so_n=("possession_phase", lambda s: int((s.astype(str) == "SO").sum())),
            bp_n=("possession_phase", lambda s: int((s.astype(str) == "BP").sum())),
            kills=("attack_effect", lambda s: int((s.astype(str) == "#").sum())),
            errs=("attack_effect", lambda s: int((s.astype(str) == "=").sum())),
            blocks=("attack_effect", lambda s: int((s.astype(str) == "/").sum())),
        )
        .reset_index()
    )
    if g.empty:
        return pd.DataFrame(columns=cols)
    g["A%"] = np.where(g["N"] > 0, (100.0 * g["kills"] / g["N"]).round(1), np.nan)
    g["E%"] = np.where(g["N"] > 0, (100.0 * (g["kills"] - g["errs"] - g["blocks"]) / g["N"]).round(1), np.nan)
    out = g.rename(
        columns={
            "base": "Baza",
            "attack_player_short": "Atakujacy",
            "attack_combination": "Kombinacja",
            "so_n": "SO N",
            "bp_n": "BP N",
        }
    )[cols]
    out = out.sort_values(["N", "Baza", "Atakujacy", "Kombinacja"], ascending=[False, True, True, True], kind="mergesort")
    return out.head(max(1, int(top_n))).reset_index(drop=True)


def opponent_serve_profile_rows(
    events_df: pd.DataFrame,
    files_df: pd.DataFrame,
    team_name: str,
    recent_n: int = 0,
) -> pd.DataFrame:
    cols = [
        "season_id",
        "match_id",
        "match_date",
        "opponent",
        "server_name",
        "server_short",
        "server_number",
        "serve_type",
        "effect",
        "serve_speed",
        "start_zone",
        "end_zone",
        "rotation",
        "opp_rotation",
        "set_phase_detail",
        "receiver_name",
        "receiver_short",
        "receiver_position",
        "receiver_zone",
        "rx_effect",
    ]
    team_txt = str(team_name).strip()
    if events_df is None or events_df.empty or not team_txt:
        return pd.DataFrame(columns=cols)

    team_matches = _team_recent_match_files(files_df, team_txt, recent_n=recent_n)
    if team_matches.empty:
        return pd.DataFrame(columns=cols)
    match_ids = set(team_matches["match_id"].astype(str).tolist())

    d = events_df.copy()
    need = [
        "season_id",
        "match_id",
        "exchange_id",
        "team_symbol",
        "team_name",
        "player_fullname",
        "player_number",
        "player_position",
        "skill",
        "effect",
        "play_in_exchange",
        "_rowid",
        "code",
        "custom",
        "serve_speed",
        "hit_type",
        "start_zone",
        "end_zone",
    ]
    for c in need:
        if c not in d.columns:
            d[c] = pd.NA
    d["season_id"] = d["season_id"].astype(str).str.strip()
    d["match_id"] = d["match_id"].astype(str).str.strip()
    d["exchange_id"] = d["exchange_id"].astype(str).str.strip()
    d["team_symbol"] = d["team_symbol"].astype(str).str.strip()
    d["team_name"] = d["team_name"].map(normalize_team_name).astype(str).str.strip()
    d["player_fullname"] = d["player_fullname"].map(normalize_player_name_value).astype(str).str.strip()
    d["player_number"] = d["player_number"].astype(str).str.strip()
    d["player_position"] = d["player_position"].map(_normalize_position)
    d["skill"] = d["skill"].astype(str).str.strip().str.upper()
    d["effect"] = d["effect"].astype(str).str.strip()
    d["play_in_exchange"] = pd.to_numeric(d["play_in_exchange"], errors="coerce").fillna(0)
    d["_rowid"] = pd.to_numeric(d["_rowid"], errors="coerce")
    d["start_zone"] = pd.to_numeric(d["start_zone"], errors="coerce").astype("Int64")
    d["end_zone"] = pd.to_numeric(d["end_zone"], errors="coerce").astype("Int64")
    d = d[d["match_id"].isin(match_ids)].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)
    d["_ord"] = np.where(d["_rowid"].notna(), d["_rowid"], np.arange(len(d), dtype=float))

    ctx = build_team_exchange_context(d)
    if ctx.empty:
        return pd.DataFrame(columns=cols)
    ctx["team_name"] = ctx["team_name"].map(normalize_team_name).astype(str).str.strip()
    ctx = ctx[ctx["team_name"] == team_txt].copy()
    if ctx.empty:
        return pd.DataFrame(columns=cols)

    serves = d[(d["team_name"] == team_txt) & (d["skill"] == "S")].copy()
    if serves.empty:
        return pd.DataFrame(columns=cols)
    serves["serve_type"] = _extract_serve_type_series(serves.get("code"), serves.get("hit_type"))
    spd_from_col = pd.to_numeric(serves.get("serve_speed"), errors="coerce")
    spd_from_custom = serves["custom"].apply(parse_serve_speed_from_custom)
    serves["serve_speed"] = spd_from_col.where(pd.notna(spd_from_col), spd_from_custom)
    serves["server_name"] = serves["player_fullname"].astype(str).str.strip()
    serves["server_short"] = serves["server_name"].map(_short_player_name)
    serves["server_number"] = serves["player_number"].astype(str).str.strip()
    serves = serves.reset_index(drop=True)
    serves["serve_row_id"] = np.arange(len(serves), dtype=int)

    ctx_use = ctx[
        [
            "match_id",
            "exchange_id",
            "team_symbol",
            "opponent",
            "rotation",
            "opp_rotation",
            "team_score_before",
            "opp_score_before",
        ]
    ].drop_duplicates(["match_id", "exchange_id", "team_symbol"], keep="last")
    serves = serves.merge(ctx_use, on=["match_id", "exchange_id", "team_symbol"], how="left")
    serves["set_phase_detail"] = _set_phase_detail_series(
        serves.get("set_number"),
        serves.get("team_score_before"),
        serves.get("opp_score_before"),
    )

    meta = team_matches.copy()
    meta["match_id"] = meta["match_id"].astype(str).str.strip()
    meta = meta.drop_duplicates("match_id", keep="first")
    serves = serves.drop(columns=["match_date"], errors="ignore")
    serves = serves.merge(meta[["match_id", "match_date"]], on="match_id", how="left")

    rec = d[d["skill"] == "R"][
        [
            "match_id",
            "exchange_id",
            "team_symbol",
            "player_fullname",
            "player_position",
            "effect",
            "start_zone",
            "play_in_exchange",
            "_ord",
        ]
    ].copy()
    link = serves[
        ["serve_row_id", "match_id", "exchange_id", "team_symbol", "play_in_exchange", "_ord"]
    ].merge(
        rec,
        on=["match_id", "exchange_id"],
        how="left",
        suffixes=("_srv", "_rx"),
    )
    link = link[
        (link["team_symbol_srv"].astype(str) != link["team_symbol_rx"].astype(str))
        & (
            (link["_ord_rx"] > link["_ord_srv"])
            | (
                (link["_ord_rx"] == link["_ord_srv"])
                & (link["play_in_exchange_rx"] > link["play_in_exchange_srv"])
            )
        )
    ].copy()
    if not link.empty:
        link = (
            link.sort_values(["serve_row_id", "_ord_rx", "play_in_exchange_rx"], kind="mergesort")
            .groupby("serve_row_id", observed=True)
            .head(1)
            .rename(
                columns={
                    "player_fullname": "receiver_name",
                    "player_position": "receiver_position",
                    "effect": "rx_effect",
                    "start_zone": "receiver_zone",
                }
            )
        )
        serves = serves.merge(
            link[["serve_row_id", "receiver_name", "receiver_position", "receiver_zone", "rx_effect"]],
            on="serve_row_id",
            how="left",
        )
    else:
        serves["receiver_name"] = pd.NA
        serves["receiver_position"] = pd.NA
        serves["receiver_zone"] = pd.NA
        serves["rx_effect"] = pd.NA

    serves["receiver_name"] = serves["receiver_name"].map(normalize_player_name_value).astype(str).str.strip()
    serves["receiver_short"] = serves["receiver_name"].map(_short_player_name)
    serves["receiver_position"] = serves["receiver_position"].astype(str).str.strip()
    serves["receiver_zone"] = pd.to_numeric(serves["receiver_zone"], errors="coerce").astype("Int64")
    serves["match_date"] = serves["match_date"].fillna("").astype(str).str.strip()
    serves["serve_type"] = serves["serve_type"].astype(str).str.strip().str.upper()
    serves["effect"] = serves["effect"].astype(str).str.strip()
    serves["rx_effect"] = serves["rx_effect"].astype(str).str.strip()
    serves["season_id"] = serves["season_id"].astype(str).str.strip()
    serves["rotation"] = pd.to_numeric(serves["rotation"], errors="coerce").round().astype("Int64")
    serves["opp_rotation"] = pd.to_numeric(serves["opp_rotation"], errors="coerce").round().astype("Int64")
    serves["match_date_dt"] = pd.to_datetime(serves["match_date"], errors="coerce")
    serves = serves.sort_values(
        ["match_date_dt", "match_id", "set_number", "play_in_exchange"],
        ascending=[False, False, True, True],
        kind="mergesort",
    )
    return serves[cols].copy()


def opponent_serve_target_matrix(profile_df: pd.DataFrame, top_n_receivers: int = 6) -> pd.DataFrame:
    if profile_df is None or profile_df.empty:
        return pd.DataFrame()
    d = profile_df.copy()
    d["server_short"] = d["server_short"].astype(str).str.strip()
    d["receiver_short"] = d["receiver_short"].astype(str).str.strip()
    d = d[(d["server_short"] != "") & (d["receiver_short"] != "")].copy()
    if d.empty:
        return pd.DataFrame()
    top_receivers = (
        d.groupby("receiver_short", observed=True)
        .size()
        .reset_index(name="n")
        .sort_values(["n", "receiver_short"], ascending=[False, True], kind="mergesort")
        .head(max(1, int(top_n_receivers)))
    )["receiver_short"].astype(str).tolist()
    counts = d.pivot_table(index="server_short", columns="receiver_short", values="match_id", aggfunc="size", fill_value=0)
    counts = counts.reindex(columns=top_receivers, fill_value=0)
    shares = (100.0 * counts.div(counts.sum(axis=1).replace(0, np.nan), axis=0)).round(1)
    shares = shares.reset_index().rename(columns={"server_short": "Serwujacy"})
    return shares


def opponent_serve_server_summary(profile_df: pd.DataFrame) -> pd.DataFrame:
    if profile_df is None or profile_df.empty:
        return pd.DataFrame()
    d = profile_df.copy()
    d["server_short"] = d["server_short"].astype(str).str.strip()
    d = d[d["server_short"] != ""].copy()
    if d.empty:
        return pd.DataFrame()
    out = serve_type_effect_table(d, ["server_short"])
    if out.empty:
        return pd.DataFrame()
    out = out.rename(columns={"server_short": "Serwujacy"})
    out["Typ"] = out["Typ"].map(_serve_type_label)
    return out


def opponent_serve_endzone_table(profile_df: pd.DataFrame) -> pd.DataFrame:
    cols = ["end_zone", "attempts", "share_pct", "ace_pct", "err_pct", "eff_pct"]
    if profile_df is None or profile_df.empty:
        return pd.DataFrame(columns=cols)
    d = profile_df.copy()
    d["end_zone"] = pd.to_numeric(d["end_zone"], errors="coerce").astype("Int64")
    d["effect"] = d["effect"].astype(str).str.strip()
    d = d[d["end_zone"].isin(list(_ATTACK_MAP_ZONES_OUR.keys()))].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)
    agg = (
        d.groupby("end_zone", observed=True)["effect"]
        .agg(
            attempts="size",
            aces=lambda s: int(s.astype(str).isin(["#", "A"]).sum()),
            errs=lambda s: int((s.astype(str) == "=").sum()),
        )
        .reset_index()
    )
    total = float(pd.to_numeric(agg["attempts"], errors="coerce").fillna(0).sum())
    agg["share_pct"] = np.where(agg["attempts"] > 0, (100.0 * agg["attempts"] / total).round(1), np.nan)
    agg["ace_pct"] = np.where(agg["attempts"] > 0, (100.0 * agg["aces"] / agg["attempts"]).round(1), np.nan)
    agg["err_pct"] = np.where(agg["attempts"] > 0, (100.0 * agg["errs"] / agg["attempts"]).round(1), np.nan)
    agg["eff_pct"] = (pd.to_numeric(agg["ace_pct"], errors="coerce") - pd.to_numeric(agg["err_pct"], errors="coerce")).round(1)
    agg["end_zone"] = pd.to_numeric(agg["end_zone"], errors="coerce").astype("Int64")
    agg = agg.sort_values("end_zone", kind="mergesort")
    return agg[cols].reset_index(drop=True)


def build_serve_endzone_heat_figure(
    zone_df: pd.DataFrame,
    *,
    title: str = "Mapa stref zagrywki",
    subtitle: str = "",
):
    import matplotlib.pyplot as plt
    from matplotlib import colors as mcolors
    from matplotlib import patches

    if zone_df is None or zone_df.empty:
        return None
    d = zone_df.copy()
    d["end_zone"] = pd.to_numeric(d.get("end_zone"), errors="coerce").astype("Int64")
    d["attempts"] = pd.to_numeric(d.get("attempts"), errors="coerce").fillna(0)
    d["share_pct"] = pd.to_numeric(d.get("share_pct"), errors="coerce")
    d["ace_pct"] = pd.to_numeric(d.get("ace_pct"), errors="coerce")
    d["eff_pct"] = pd.to_numeric(d.get("eff_pct"), errors="coerce")
    d = d[d["end_zone"].isin(list(_ATTACK_MAP_ZONES_OUR.keys())) & (d["attempts"] > 0)].copy()
    if d.empty:
        return None

    fig, ax = plt.subplots(figsize=(6.6, 7.3))
    fig.patch.set_facecolor("#0f1117")
    ax.set_facecolor("#0f1117")

    def _text_color(fill_color) -> str:
        r, g, b, _ = mcolors.to_rgba(fill_color)
        luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b
        return "#0f172a" if luminance >= 0.64 else "#f8fafc"

    zone_map: dict[int, dict[str, float]] = {}
    for _, row in d.iterrows():
        zone_map[int(row["end_zone"])] = {
            "attempts": float(row["attempts"]),
            "share_pct": float(pd.to_numeric(row["share_pct"], errors="coerce")) if pd.notna(row["share_pct"]) else np.nan,
            "ace_pct": float(pd.to_numeric(row["ace_pct"], errors="coerce")) if pd.notna(row["ace_pct"]) else np.nan,
            "eff_pct": float(pd.to_numeric(row["eff_pct"], errors="coerce")) if pd.notna(row["eff_pct"]) else np.nan,
        }

    outer = patches.Rectangle((0, 0), 9, 9, linewidth=2.2, edgecolor="#e5e7eb", facecolor="none", zorder=1)
    ax.add_patch(outer)
    for zone, (cx, cy) in _ATTACK_MAP_ZONES_OUR.items():
        x0 = cx - 1.5
        y0 = cy - 1.5
        row = zone_map.get(int(zone))
        if row is None:
            fill = "#1f2937"
            txt = "#cbd5e1"
        else:
            share = row.get("share_pct")
            fill = plt.cm.YlOrRd(np.clip((0.0 if pd.isna(share) else float(share)) / 40.0, 0.0, 1.0))
            txt = _text_color(fill)
        rect = patches.Rectangle(
            (x0, y0),
            3,
            3,
            linewidth=1.6,
            edgecolor="#f8fafc",
            facecolor=fill,
            alpha=0.96,
            zorder=2,
        )
        ax.add_patch(rect)
        ax.text(x0 + 0.22, y0 + 2.76, f"z{zone}", ha="left", va="top", fontsize=10, fontweight="bold", color=txt, zorder=3)
        if row is None:
            ax.text(cx, cy, "brak", ha="center", va="center", fontsize=11, color=txt, zorder=3)
            continue
        attempts = int(round(float(row.get("attempts", 0.0))))
        share = row.get("share_pct")
        ace = row.get("ace_pct")
        eff = row.get("eff_pct")
        ax.text(cx, cy + 0.38, "-" if pd.isna(share) else f"U {share:.0f}%", ha="center", va="center", fontsize=15, fontweight="bold", color=txt, zorder=3)
        ax.text(cx, cy - 0.18, f"T {attempts}", ha="center", va="center", fontsize=12, fontweight="bold", color=txt, zorder=3)
        ax.text(cx, cy - 0.92, "-" if pd.isna(ace) else f"A {ace:.0f}% | E {eff:.0f}%", ha="center", va="center", fontsize=10, color=txt, zorder=3)

    ax.text(0.0, 9.7, title, fontsize=14, fontweight="bold", color="#f9fafb", ha="left")
    if subtitle:
        ax.text(0.0, 9.25, subtitle, fontsize=10, color="#cbd5e1", ha="left")
    ax.set_xlim(-0.05, 9.05)
    ax.set_ylim(-0.05, 9.95)
    ax.axis("off")
    fig.tight_layout(pad=0.9)
    return fig


def _attack_direction_family(start_zone: object, end_zone: object) -> str:
    sz = _norm_zone(start_zone)
    ez = _norm_zone(end_zone)
    if sz is None or ez is None:
        return "Inne"

    left_start = {4, 5, 7}
    right_start = {1, 2, 9}
    middle_start = {3, 6, 8}

    if sz in left_start:
        if ez in {1, 2, 9}:
            return "Prosta"
        if ez in {5, 6, 7}:
            return "Skos"
        return "Srodek"
    if sz in right_start:
        if ez in {4, 5, 7}:
            return "Prosta"
        if ez in {1, 6, 9}:
            return "Skos"
        return "Srodek"
    if sz in middle_start:
        return "Srodek"
    return "Inne"


def opponent_attack_profile_rows(
    events_df: pd.DataFrame,
    files_df: pd.DataFrame,
    team_name: str,
    recent_n: int = 0,
) -> pd.DataFrame:
    cols = [
        "season_id",
        "match_id",
        "match_date",
        "opponent",
        "player_name",
        "player_short",
        "player_position",
        "combination",
        "skill_type_norm",
        "blockers_n",
        "start_zone",
        "end_zone",
        "set_phase_detail",
        "direction_family",
        "effect",
    ]
    team_txt = str(team_name).strip()
    if events_df is None or events_df.empty or not team_txt:
        return pd.DataFrame(columns=cols)

    team_matches = _team_recent_match_files(files_df, team_txt, recent_n=recent_n)
    if team_matches.empty:
        return pd.DataFrame(columns=cols)
    match_ids = set(team_matches["match_id"].astype(str).tolist())

    d = events_df.copy()
    need = [
        "season_id",
        "match_id",
        "exchange_id",
        "team_name",
        "team_symbol",
        "player_fullname",
        "player_position",
        "skill",
        "effect",
        "start_zone",
        "end_zone",
        "skill_type",
        "players",
        "code",
        "custom",
        "combination",
    ]
    for c in need:
        if c not in d.columns:
            d[c] = pd.NA
    d["season_id"] = d["season_id"].astype(str).str.strip()
    d["match_id"] = d["match_id"].astype(str).str.strip()
    d["exchange_id"] = d["exchange_id"].astype(str).str.strip()
    d["team_name"] = d["team_name"].map(normalize_team_name).astype(str).str.strip()
    d["team_symbol"] = d["team_symbol"].astype(str).str.strip()
    d["player_fullname"] = d["player_fullname"].map(normalize_player_name_value).astype(str).str.strip()
    d["player_position"] = d["player_position"].map(_normalize_position)
    d["skill"] = d["skill"].astype(str).str.strip().str.upper()
    d["effect"] = d["effect"].astype(str).str.strip()
    d["start_zone"] = pd.to_numeric(d["start_zone"], errors="coerce").astype("Int64")
    d["end_zone"] = pd.to_numeric(d["end_zone"], errors="coerce").astype("Int64")

    ctx = build_team_exchange_context(d)
    if ctx is None or ctx.empty:
        ctx = pd.DataFrame()

    d = d[
        (d["match_id"].isin(match_ids))
        & (d["team_name"] == team_txt)
        & (d["skill"] == "A")
        & d["end_zone"].notna()
    ].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    d = ensure_combo_columns(d)
    d["combination"] = d["combination"].astype(str).str.strip().str.upper()
    d["skill_type_norm"] = _normalize_attack_skill_type_series(d.get("skill_type"), d.get("custom"))
    d["blockers_n"] = _extract_attack_blockers_series(d.get("players"), d.get("code"))
    d["player_name"] = d["player_fullname"].astype(str).str.strip()
    d["player_short"] = d["player_name"].map(_short_player_name)
    if ctx is not None and not ctx.empty:
        ctx = ctx.copy()
        ctx["match_id"] = ctx["match_id"].astype(str).str.strip()
        ctx["exchange_id"] = ctx["exchange_id"].astype(str).str.strip()
        ctx["team_name"] = ctx["team_name"].map(normalize_team_name).astype(str).str.strip()
        ctx = ctx[ctx["team_name"] == team_txt].copy()
        d = d.drop(columns=["set_number", "team_score_before", "opp_score_before"], errors="ignore")
        d = d.merge(
            ctx[["match_id", "exchange_id", "set_number", "team_score_before", "opp_score_before"]],
            on=["match_id", "exchange_id"],
            how="left",
        )
        d["set_phase_detail"] = _set_phase_detail_series(
            d.get("set_number"),
            d.get("team_score_before"),
            d.get("opp_score_before"),
        )
    else:
        d["set_phase_detail"] = "Inne"
    d["direction_family"] = [
        _attack_direction_family(sz, ez)
        for sz, ez in zip(d["start_zone"], d["end_zone"])
    ]

    meta = team_matches.copy()
    meta["match_id"] = meta["match_id"].astype(str).str.strip()
    meta["opponent"] = np.where(
        meta["team_home"].astype(str) == team_txt,
        meta["team_away"],
        meta["team_home"],
    )
    meta = meta[["match_id", "match_date", "opponent"]].drop_duplicates("match_id", keep="first")
    d = d.drop(columns=["match_date", "opponent"], errors="ignore")
    d = d.merge(meta, on="match_id", how="left")
    d["match_date"] = d["match_date"].fillna("").astype(str).str.strip()
    d["opponent"] = d["opponent"].fillna("").astype(str).str.strip()
    d["match_date_dt"] = pd.to_datetime(d["match_date"], errors="coerce")
    d = d.sort_values(["match_date_dt", "match_id"], ascending=[False, False], kind="mergesort")
    return d[cols].copy()


def opponent_attack_player_summary(profile_df: pd.DataFrame) -> pd.DataFrame:
    cols = ["Atakujacy", "Pozycja", "T", "A%", "E%", "Prosta %", "Skos %", "Top kier.", "Top komb."]
    if profile_df is None or profile_df.empty:
        return pd.DataFrame(columns=cols)
    d = profile_df.copy()
    d["player_short"] = d["player_short"].astype(str).str.strip()
    d["player_position"] = d["player_position"].astype(str).str.strip()
    d = d[d["player_short"] != ""].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    agg = (
        d.groupby(["player_short", "player_position"], observed=True)
        .agg(
            T=("effect", "size"),
            kills=("effect", lambda s: int((s.astype(str) == "#").sum())),
            errs=("effect", lambda s: int((s.astype(str) == "=").sum())),
            blocks=("effect", lambda s: int((s.astype(str) == "/").sum())),
            line_n=("direction_family", lambda s: int((s.astype(str) == "Prosta").sum())),
            cross_n=("direction_family", lambda s: int((s.astype(str) == "Skos").sum())),
        )
        .reset_index()
    )
    if agg.empty:
        return pd.DataFrame(columns=cols)

    tops_zone = (
        d.groupby(["player_short", "player_position", "end_zone"], observed=True)
        .size()
        .reset_index(name="n")
        .sort_values(["player_short", "player_position", "n", "end_zone"], ascending=[True, True, False, True], kind="mergesort")
        .drop_duplicates(["player_short", "player_position"], keep="first")
        .rename(columns={"end_zone": "Top kier."})
    )
    tops_combo = (
        d[d["combination"].astype(str).str.strip() != ""]
        .groupby(["player_short", "player_position", "combination"], observed=True)
        .size()
        .reset_index(name="n")
        .sort_values(["player_short", "player_position", "n", "combination"], ascending=[True, True, False, True], kind="mergesort")
        .drop_duplicates(["player_short", "player_position"], keep="first")
        .rename(columns={"combination": "Top komb."})
    )

    out = agg.merge(tops_zone[["player_short", "player_position", "Top kier."]], on=["player_short", "player_position"], how="left")
    out = out.merge(tops_combo[["player_short", "player_position", "Top komb."]], on=["player_short", "player_position"], how="left")
    out["A%"] = np.where(out["T"] > 0, (100.0 * out["kills"] / out["T"]).round(1), np.nan)
    out["E%"] = np.where(out["T"] > 0, (100.0 * (out["kills"] - out["errs"] - out["blocks"]) / out["T"]).round(1), np.nan)
    out["Prosta %"] = np.where(out["T"] > 0, (100.0 * out["line_n"] / out["T"]).round(1), np.nan)
    out["Skos %"] = np.where(out["T"] > 0, (100.0 * out["cross_n"] / out["T"]).round(1), np.nan)
    out = out.rename(columns={"player_short": "Atakujacy", "player_position": "Pozycja"})
    out = out[cols].sort_values(["T", "A%", "Atakujacy"], ascending=[False, False, True], kind="mergesort")
    return out.reset_index(drop=True)


def opponent_attack_direction_summary(profile_df: pd.DataFrame) -> pd.DataFrame:
    cols = ["Kierunek", "T", "Udzial %", "A%", "E%"]
    if profile_df is None or profile_df.empty:
        return pd.DataFrame(columns=cols)
    d = profile_df.copy()
    d["direction_family"] = d["direction_family"].astype(str).str.strip()
    d = d[d["direction_family"] != ""].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)
    agg = _agg_attack_effects(d, ["direction_family"])
    if agg.empty:
        return pd.DataFrame(columns=cols)
    total = float(pd.to_numeric(agg["attempts"], errors="coerce").fillna(0).sum())
    agg["Udzial %"] = np.where(agg["attempts"] > 0, (100.0 * agg["attempts"] / total).round(1), np.nan)
    agg = agg.rename(columns={"direction_family": "Kierunek", "attempts": "T", "skut_pct": "A%", "eff_pct": "E%"})
    order = ["Prosta", "Skos", "Srodek", "Inne"]
    agg["Kierunek"] = pd.Categorical(agg["Kierunek"], categories=order, ordered=True)
    agg = agg.sort_values(["Kierunek"], kind="mergesort")
    return agg[cols].reset_index(drop=True)


def opponent_attack_endzone_summary(profile_df: pd.DataFrame) -> pd.DataFrame:
    cols = ["end_zone", "attempts", "share_pct", "skut_pct", "eff_pct"]
    if profile_df is None or profile_df.empty:
        return pd.DataFrame(columns=cols)
    d = profile_df.copy()
    d["end_zone"] = pd.to_numeric(d["end_zone"], errors="coerce").astype("Int64")
    d = d[d["end_zone"].isin(list(_ATTACK_MAP_ZONES_OUR.keys()))].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)
    agg = _agg_attack_effects(d, ["end_zone"])
    if agg.empty:
        return pd.DataFrame(columns=cols)
    total = float(pd.to_numeric(agg["attempts"], errors="coerce").fillna(0).sum())
    agg["share_pct"] = np.where(agg["attempts"] > 0, (100.0 * agg["attempts"] / total).round(1), np.nan)
    agg["end_zone"] = pd.to_numeric(agg["end_zone"], errors="coerce").astype("Int64")
    agg = agg.sort_values("end_zone", kind="mergesort")
    return agg[cols].reset_index(drop=True)


def opponent_attack_phase_summary(profile_df: pd.DataFrame) -> pd.DataFrame:
    cols = ["Faza", "T", "Udzial %", "A%", "E%"]
    if profile_df is None or profile_df.empty:
        return pd.DataFrame(columns=cols)
    d = profile_df.copy()
    if "set_phase_detail" not in d.columns:
        return pd.DataFrame(columns=cols)
    d["set_phase_detail"] = d["set_phase_detail"].astype(str).str.strip()
    d = d[d["set_phase_detail"] != ""].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)
    agg = _agg_attack_effects(d, ["set_phase_detail"])
    if agg.empty:
        return pd.DataFrame(columns=cols)
    total = float(pd.to_numeric(agg["attempts"], errors="coerce").fillna(0).sum())
    agg["Udzial %"] = np.where(agg["attempts"] > 0, (100.0 * agg["attempts"] / total).round(1), np.nan)
    agg = agg.rename(columns={"set_phase_detail": "Faza", "attempts": "T", "skut_pct": "A%", "eff_pct": "E%"})
    order = ["0-10", "11-19", "20+", "TB 10+", "Inne"]
    agg["Faza"] = pd.Categorical(agg["Faza"], categories=order, ordered=True)
    agg = agg.sort_values(["Faza"], kind="mergesort")
    return agg[cols].reset_index(drop=True)


def opponent_serve_phase_summary(profile_df: pd.DataFrame) -> pd.DataFrame:
    cols = ["Faza", "T", "Udzial %", "Ace%", "Err%", "Eff%"]
    if profile_df is None or profile_df.empty:
        return pd.DataFrame(columns=cols)
    d = profile_df.copy()
    if "set_phase_detail" not in d.columns:
        return pd.DataFrame(columns=cols)
    d["set_phase_detail"] = d["set_phase_detail"].astype(str).str.strip()
    d["effect"] = d["effect"].astype(str).str.strip()
    d = d[d["set_phase_detail"] != ""].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)
    agg = (
        d.groupby("set_phase_detail", observed=True)["effect"]
        .agg(
            T="size",
            aces=lambda s: int(s.astype(str).isin(["#", "A"]).sum()),
            errs=lambda s: int((s.astype(str) == "=").sum()),
        )
        .reset_index()
    )
    if agg.empty:
        return pd.DataFrame(columns=cols)
    total = float(pd.to_numeric(agg["T"], errors="coerce").fillna(0).sum())
    agg["Udzial %"] = np.where(agg["T"] > 0, (100.0 * agg["T"] / total).round(1), np.nan)
    agg["Ace%"] = np.where(agg["T"] > 0, (100.0 * agg["aces"] / agg["T"]).round(1), np.nan)
    agg["Err%"] = np.where(agg["T"] > 0, (100.0 * agg["errs"] / agg["T"]).round(1), np.nan)
    agg["Eff%"] = (pd.to_numeric(agg["Ace%"], errors="coerce") - pd.to_numeric(agg["Err%"], errors="coerce")).round(1)
    agg = agg.rename(columns={"set_phase_detail": "Faza"})
    order = ["0-10", "11-19", "20+", "TB 10+", "Inne"]
    agg["Faza"] = pd.Categorical(agg["Faza"], categories=order, ordered=True)
    agg = agg.sort_values(["Faza"], kind="mergesort")
    return agg[cols].reset_index(drop=True)


def opponent_rotation_profile_rows(
    events_df: pd.DataFrame,
    files_df: pd.DataFrame,
    team_name: str,
    recent_n: int = 0,
) -> pd.DataFrame:
    cols = [
        "season_id",
        "match_id",
        "match_date",
        "opponent",
        "rotation",
        "opp_rotation",
        "exchange_id",
        "so_n",
        "so_wins",
        "bp_n",
        "bp_wins",
    ]
    team_txt = str(team_name).strip()
    if events_df is None or events_df.empty or not team_txt:
        return pd.DataFrame(columns=cols)

    team_matches = _team_recent_match_files(files_df, team_txt, recent_n=recent_n)
    if team_matches.empty:
        return pd.DataFrame(columns=cols)
    match_ids = set(team_matches["match_id"].astype(str).tolist())

    d = events_df.copy()
    d["match_id"] = d["match_id"].astype(str).str.strip()
    d = d[d["match_id"].isin(match_ids)].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    ctx = build_team_exchange_context(d)
    if ctx.empty:
        return pd.DataFrame(columns=cols)
    ctx["team_name"] = ctx["team_name"].map(normalize_team_name).astype(str).str.strip()
    ctx = ctx[ctx["team_name"] == team_txt].copy()
    if ctx.empty:
        return pd.DataFrame(columns=cols)

    meta = team_matches.copy()
    meta["match_id"] = meta["match_id"].astype(str).str.strip()
    meta = meta[["match_id", "match_date"]].drop_duplicates("match_id", keep="first")
    ctx = ctx.drop(columns=["match_date"], errors="ignore")
    ctx = ctx.merge(meta, on="match_id", how="left")
    ctx["match_date"] = ctx["match_date"].fillna("").astype(str).str.strip()
    ctx["rotation"] = pd.to_numeric(ctx["rotation"], errors="coerce").round().astype("Int64")
    ctx["opp_rotation"] = pd.to_numeric(ctx["opp_rotation"], errors="coerce").round().astype("Int64")
    ctx["match_date_dt"] = pd.to_datetime(ctx["match_date"], errors="coerce")
    ctx = ctx.sort_values(["match_date_dt", "match_id", "exchange_id"], ascending=[False, False, True], kind="mergesort")
    return ctx[cols].copy()


def opponent_rotation_summary(profile_df: pd.DataFrame) -> pd.DataFrame:
    cols = ["Rotacja", "Wymiany", "SO N", "SO%", "BP N", "BP%", "SO+BP N", "SO+BP%"]
    if profile_df is None or profile_df.empty:
        return pd.DataFrame(columns=cols)
    d = profile_df.copy()
    d = d[pd.notna(pd.to_numeric(d["rotation"], errors="coerce"))].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)
    d["rotation"] = pd.to_numeric(d["rotation"], errors="coerce").round().astype(int)
    agg = (
        d.groupby("rotation", observed=True)
        .agg(
            Wymiany=("exchange_id", "count"),
            so_n=("so_n", "sum"),
            so_wins=("so_wins", "sum"),
            bp_n=("bp_n", "sum"),
            bp_wins=("bp_wins", "sum"),
        )
        .reset_index()
    )
    agg["SO%"] = np.where(agg["so_n"] > 0, (100.0 * agg["so_wins"] / agg["so_n"]).round(1), np.nan)
    agg["BP%"] = np.where(agg["bp_n"] > 0, (100.0 * agg["bp_wins"] / agg["bp_n"]).round(1), np.nan)
    agg["SO+BP N"] = agg["so_n"] + agg["bp_n"]
    agg["SO+BP%"] = np.where(
        agg["SO+BP N"] > 0,
        (100.0 * (agg["so_wins"] + agg["bp_wins"]) / agg["SO+BP N"]).round(1),
        np.nan,
    )
    agg["Rotacja"] = agg["rotation"].map(lambda x: f"P{int(x)}")
    agg = agg.rename(columns={"so_n": "SO N", "bp_n": "BP N"})
    out = agg[cols].sort_values("Rotacja", kind="mergesort").reset_index(drop=True)
    return out


def opponent_rotation_match_detail(profile_df: pd.DataFrame) -> pd.DataFrame:
    cols = ["Data", "Rywal", "Rotacja", "Wymiany", "SO N", "SO%", "BP N", "BP%", "SO+BP%"]
    if profile_df is None or profile_df.empty:
        return pd.DataFrame(columns=cols)
    d = profile_df.copy()
    d = d[pd.notna(pd.to_numeric(d["rotation"], errors="coerce"))].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)
    d["rotation"] = pd.to_numeric(d["rotation"], errors="coerce").round().astype(int)
    agg = (
        d.groupby(["match_date", "opponent", "rotation"], observed=True)
        .agg(
            Wymiany=("exchange_id", "count"),
            so_n=("so_n", "sum"),
            so_wins=("so_wins", "sum"),
            bp_n=("bp_n", "sum"),
            bp_wins=("bp_wins", "sum"),
        )
        .reset_index()
    )
    agg["SO%"] = np.where(agg["so_n"] > 0, (100.0 * agg["so_wins"] / agg["so_n"]).round(1), np.nan)
    agg["BP%"] = np.where(agg["bp_n"] > 0, (100.0 * agg["bp_wins"] / agg["bp_n"]).round(1), np.nan)
    agg["SO+BP%"] = np.where(
        (agg["so_n"] + agg["bp_n"]) > 0,
        (100.0 * (agg["so_wins"] + agg["bp_wins"]) / (agg["so_n"] + agg["bp_n"])).round(1),
        np.nan,
    )
    agg["Rotacja"] = agg["rotation"].map(lambda x: f"P{int(x)}")
    out = agg.rename(columns={"match_date": "Data", "opponent": "Rywal", "so_n": "SO N", "bp_n": "BP N"})[cols]
    out = out.sort_values(["Data", "Rotacja"], ascending=[False, True], kind="mergesort").reset_index(drop=True)
    return out


def build_opponent_profiler_bundle(
    events_scope: pd.DataFrame,
    files_scope: pd.DataFrame,
    team_name: str,
    recent_n: int = 0,
) -> dict[str, object]:
    team_txt = str(team_name).strip()
    match_files_df = _team_recent_match_files(files_scope, team_txt, recent_n=recent_n)
    setter_rows_df = opponent_setter_profile_rows(events_scope, files_scope, team_txt, recent_n=recent_n)
    setter_options = sorted([x for x in setter_rows_df["setter_name"].dropna().astype(str).unique().tolist() if str(x).strip()])
    serve_rows_df = opponent_serve_profile_rows(events_scope, files_scope, team_txt, recent_n=recent_n)
    serve_player_options = sorted([x for x in serve_rows_df["server_name"].dropna().astype(str).unique().tolist() if str(x).strip()])
    serve_receiver_options = sorted([x for x in serve_rows_df["receiver_name"].dropna().astype(str).unique().tolist() if str(x).strip()])
    attack_rows_df = opponent_attack_profile_rows(events_scope, files_scope, team_txt, recent_n=recent_n)
    attack_player_options = sorted([x for x in attack_rows_df["player_name"].dropna().astype(str).unique().tolist() if str(x).strip()])
    rotation_rows_df = opponent_rotation_profile_rows(events_scope, files_scope, team_txt, recent_n=recent_n)
    return {
        "team_name": team_txt,
        "recent_n": int(recent_n),
        "match_files_df": match_files_df,
        "setter_rows_df": setter_rows_df,
        "setter_options": setter_options,
        "serve_rows_df": serve_rows_df,
        "serve_player_options": serve_player_options,
        "serve_receiver_options": serve_receiver_options,
        "attack_rows_df": attack_rows_df,
        "attack_player_options": attack_player_options,
        "rotation_rows_df": rotation_rows_df,
    }


def get_opponent_profiler_bundle(
    analysis_scope_key: tuple[object, ...],
    events_scope: pd.DataFrame,
    files_scope: pd.DataFrame,
    team_name: str,
    recent_n: int = 0,
) -> dict[str, object]:
    cache_key = (
        int(OPPONENT_PROFILER_CACHE_SCHEMA_VERSION),
        tuple(analysis_scope_key),
        str(team_name).strip(),
        int(recent_n),
    )
    cache = st.session_state.get("_opponent_profiler_cache")
    if not isinstance(cache, dict):
        cache = {}
    bundle = cache.get(cache_key)
    if bundle is not None:
        return bundle

    bundle = build_opponent_profiler_bundle(
        events_scope,
        files_scope,
        team_name=team_name,
        recent_n=int(recent_n),
    )
    cache[cache_key] = bundle
    while len(cache) > 24:
        try:
            cache.pop(next(iter(cache)))
        except Exception:
            break
    st.session_state["_opponent_profiler_cache"] = cache
    return bundle


TACTICAL_SIM_FEATURES: list[dict[str, object]] = [
    {"key": "setter_base_k1_share", "label": "Rozegranie K1", "block": "Rozegranie", "signed": False, "style": True},
    {"key": "setter_base_k7_share", "label": "Rozegranie K7", "block": "Rozegranie", "signed": False, "style": True},
    {"key": "setter_base_k2_share", "label": "Rozegranie K2", "block": "Rozegranie", "signed": False, "style": True},
    {"key": "setter_base_ke_share", "label": "Rozegranie KE", "block": "Rozegranie", "signed": False, "style": True},
    {"key": "setter_rx_good_share", "label": "Wejscie dobre", "block": "Rozegranie", "signed": False, "style": True},
    {"key": "setter_rx_bad_share", "label": "Wejscie odrzucone", "block": "Rozegranie", "signed": False, "style": True},
    {"key": "setter_rx_free_share", "label": "Wejscie freeball", "block": "Rozegranie", "signed": False, "style": True},
    {"key": "setter_rx_def_share", "label": "Wejscie po obronie/bloku", "block": "Rozegranie", "signed": False, "style": True},
    {"key": "serve_jump_share", "label": "Serwis JUMP", "block": "Zagrywka", "signed": False, "style": True},
    {"key": "serve_float_share", "label": "Serwis FLOAT", "block": "Zagrywka", "signed": False, "style": True},
    {"key": "serve_hybrid_share", "label": "Serwis HYBRYD", "block": "Zagrywka", "signed": False, "style": True},
    {"key": "serve_var_share", "label": "Serwis VAR", "block": "Zagrywka", "signed": False, "style": True},
    {"key": "serve_ace_pct", "label": "Ace%", "block": "Zagrywka", "signed": False, "style": False},
    {"key": "serve_err_pct", "label": "Err% serwisu", "block": "Zagrywka", "signed": False, "style": False},
    {"key": "serve_eff_pct", "label": "Eff% serwisu", "block": "Zagrywka", "signed": True, "style": False},
    {"key": "serve_zone_1_share", "label": "Serwis do z1", "block": "Zagrywka", "signed": False, "style": True},
    {"key": "serve_zone_5_share", "label": "Serwis do z5", "block": "Zagrywka", "signed": False, "style": True},
    {"key": "serve_zone_6_share", "label": "Serwis do z6", "block": "Zagrywka", "signed": False, "style": True},
    {"key": "attack_h_share", "label": "Atak H", "block": "Atak", "signed": False, "style": True},
    {"key": "attack_p_share", "label": "Atak P", "block": "Atak", "signed": False, "style": True},
    {"key": "attack_t_share", "label": "Atak T", "block": "Atak", "signed": False, "style": True},
    {"key": "attack_block0_share", "label": "Atak vs 0 blok", "block": "Atak", "signed": False, "style": True},
    {"key": "attack_block1_share", "label": "Atak vs 1 blok", "block": "Atak", "signed": False, "style": True},
    {"key": "attack_block2_share", "label": "Atak vs 2 blok", "block": "Atak", "signed": False, "style": True},
    {"key": "attack_block3_share", "label": "Atak vs 3 blok", "block": "Atak", "signed": False, "style": True},
    {"key": "attack_line_share", "label": "Atak prosta", "block": "Atak", "signed": False, "style": True},
    {"key": "attack_cross_share", "label": "Atak skos", "block": "Atak", "signed": False, "style": True},
    {"key": "attack_middle_share", "label": "Atak srodek", "block": "Atak", "signed": False, "style": True},
    {"key": "attack_eff_pct", "label": "Atak Eff%", "block": "Atak", "signed": True, "style": False},
    {"key": "rotation_p1_sb_pct", "label": "P1 SO+BP%", "block": "Rotacje", "signed": False, "style": False},
    {"key": "rotation_p2_sb_pct", "label": "P2 SO+BP%", "block": "Rotacje", "signed": False, "style": False},
    {"key": "rotation_p3_sb_pct", "label": "P3 SO+BP%", "block": "Rotacje", "signed": False, "style": False},
    {"key": "rotation_p4_sb_pct", "label": "P4 SO+BP%", "block": "Rotacje", "signed": False, "style": False},
    {"key": "rotation_p5_sb_pct", "label": "P5 SO+BP%", "block": "Rotacje", "signed": False, "style": False},
    {"key": "rotation_p6_sb_pct", "label": "P6 SO+BP%", "block": "Rotacje", "signed": False, "style": False},
    {"key": "clutch_so_pct", "label": "Clutch SO%", "block": "Presja", "signed": False, "style": False},
    {"key": "clutch_bp_pct", "label": "Clutch BP%", "block": "Presja", "signed": False, "style": False},
    {"key": "clutch_attack_eff_pct", "label": "Clutch atak Eff%", "block": "Presja", "signed": True, "style": False},
    {"key": "clutch_serve_eff_pct", "label": "Clutch serwis Eff%", "block": "Presja", "signed": True, "style": False},
]

TACTICAL_SIM_BLOCK_WEIGHTS: dict[str, float] = {
    "Rozegranie": 0.30,
    "Zagrywka": 0.20,
    "Atak": 0.25,
    "Rotacje": 0.15,
    "Presja": 0.10,
}

SETTER_TACTICAL_SIM_FEATURES: list[dict[str, object]] = [
    {"key": "setter_base_k1_share", "label": "Baza K1", "block": "Rozegranie", "signed": False, "style": True, "sample_col": "setter_n", "alpha": 80.0},
    {"key": "setter_base_k7_share", "label": "Baza K7", "block": "Rozegranie", "signed": False, "style": True, "sample_col": "setter_n", "alpha": 80.0},
    {"key": "setter_base_k2_share", "label": "Baza K2", "block": "Rozegranie", "signed": False, "style": True, "sample_col": "setter_n", "alpha": 80.0},
    {"key": "setter_base_ke_share", "label": "Baza KE", "block": "Rozegranie", "signed": False, "style": True, "sample_col": "setter_n", "alpha": 80.0},
    {"key": "setter_rx_good_share", "label": "Wejscie dobre", "block": "Rozegranie", "signed": False, "style": True, "sample_col": "setter_n", "alpha": 80.0},
    {"key": "setter_rx_bad_share", "label": "Wejscie odrzucone", "block": "Rozegranie", "signed": False, "style": True, "sample_col": "setter_n", "alpha": 80.0},
    {"key": "setter_rx_free_share", "label": "Wejscie freeball", "block": "Rozegranie", "signed": False, "style": True, "sample_col": "setter_n", "alpha": 80.0},
    {"key": "setter_rx_def_share", "label": "Wejscie po obronie", "block": "Rozegranie", "signed": False, "style": True, "sample_col": "setter_n", "alpha": 80.0},
    {"key": "setter_target_mb_share", "label": "Target MB", "block": "Target", "signed": False, "style": True, "sample_col": "setter_n", "alpha": 70.0},
    {"key": "setter_target_oh_share", "label": "Target OH", "block": "Target", "signed": False, "style": True, "sample_col": "setter_n", "alpha": 70.0},
    {"key": "setter_target_opp_share", "label": "Target OPP", "block": "Target", "signed": False, "style": True, "sample_col": "setter_n", "alpha": 70.0},
    {"key": "setter_so_share", "label": "SO share", "block": "Faza", "signed": False, "style": True, "sample_col": "setter_n", "alpha": 50.0},
    {"key": "setter_bp_share", "label": "BP share", "block": "Faza", "signed": False, "style": True, "sample_col": "setter_n", "alpha": 50.0},
    {"key": "setter_attack_eff_pct", "label": "Atak po wystawie Eff%", "block": "Jakosc", "signed": True, "style": False, "sample_col": "attack_n", "alpha": 60.0},
    {"key": "setter_clutch_mb_share", "label": "Clutch MB", "block": "Presja", "signed": False, "style": True, "sample_col": "clutch_n", "alpha": 30.0},
    {"key": "setter_clutch_opp_share", "label": "Clutch OPP", "block": "Presja", "signed": False, "style": True, "sample_col": "clutch_n", "alpha": 30.0},
]

SETTER_TACTICAL_SIM_BLOCK_WEIGHTS: dict[str, float] = {
    "Rozegranie": 0.40,
    "Target": 0.25,
    "Faza": 0.10,
    "Jakosc": 0.10,
    "Presja": 0.15,
}

ATTACKER_TACTICAL_SIM_FEATURES: list[dict[str, object]] = [
    {"key": "attacker_skill_h_share", "label": "H share", "block": "Atak", "signed": False, "style": True, "sample_col": "attack_n", "alpha": 70.0},
    {"key": "attacker_skill_p_share", "label": "P share", "block": "Atak", "signed": False, "style": True, "sample_col": "attack_n", "alpha": 70.0},
    {"key": "attacker_skill_t_share", "label": "T share", "block": "Atak", "signed": False, "style": True, "sample_col": "attack_n", "alpha": 70.0},
    {"key": "attacker_block0_share", "label": "Vs 0 blok", "block": "Atak", "signed": False, "style": True, "sample_col": "attack_n", "alpha": 70.0},
    {"key": "attacker_block1_share", "label": "Vs 1 blok", "block": "Atak", "signed": False, "style": True, "sample_col": "attack_n", "alpha": 70.0},
    {"key": "attacker_block2_share", "label": "Vs 2 blok", "block": "Atak", "signed": False, "style": True, "sample_col": "attack_n", "alpha": 70.0},
    {"key": "attacker_block3_share", "label": "Vs 3 blok", "block": "Atak", "signed": False, "style": True, "sample_col": "attack_n", "alpha": 70.0},
    {"key": "attacker_line_share", "label": "Prosta", "block": "Kierunki", "signed": False, "style": True, "sample_col": "attack_n", "alpha": 60.0},
    {"key": "attacker_cross_share", "label": "Skos", "block": "Kierunki", "signed": False, "style": True, "sample_col": "attack_n", "alpha": 60.0},
    {"key": "attacker_middle_share", "label": "Srodek", "block": "Kierunki", "signed": False, "style": True, "sample_col": "attack_n", "alpha": 60.0},
    {"key": "attacker_combo_right_share", "label": "Prawe skrzydlo", "block": "Kombinacje", "signed": False, "style": True, "sample_col": "attack_n", "alpha": 60.0},
    {"key": "attacker_combo_pipe_share", "label": "Pipe/Back", "block": "Kombinacje", "signed": False, "style": True, "sample_col": "attack_n", "alpha": 60.0},
    {"key": "attacker_combo_quick_share", "label": "Quick", "block": "Kombinacje", "signed": False, "style": True, "sample_col": "attack_n", "alpha": 60.0},
    {"key": "attacker_zone1_share", "label": "EndZone 1", "block": "Strefy", "signed": False, "style": True, "sample_col": "attack_n", "alpha": 50.0},
    {"key": "attacker_zone5_share", "label": "EndZone 5", "block": "Strefy", "signed": False, "style": True, "sample_col": "attack_n", "alpha": 50.0},
    {"key": "attacker_zone6_share", "label": "EndZone 6", "block": "Strefy", "signed": False, "style": True, "sample_col": "attack_n", "alpha": 50.0},
    {"key": "attacker_eff_pct", "label": "Atak Eff%", "block": "Jakosc", "signed": True, "style": False, "sample_col": "attack_n", "alpha": 60.0},
    {"key": "attacker_clutch_eff_pct", "label": "Clutch Eff%", "block": "Presja", "signed": True, "style": False, "sample_col": "clutch_n", "alpha": 30.0},
]

ATTACKER_TACTICAL_SIM_BLOCK_WEIGHTS: dict[str, float] = {
    "Atak": 0.35,
    "Kierunki": 0.20,
    "Kombinacje": 0.15,
    "Strefy": 0.10,
    "Jakosc": 0.10,
    "Presja": 0.10,
}

RECEIVER_TACTICAL_SIM_FEATURES: list[dict[str, object]] = [
    {"key": "receiver_jump_share", "label": "Rec. vs JUMP", "block": "Przyjecie", "signed": False, "style": True, "sample_col": "rec_n", "alpha": 70.0},
    {"key": "receiver_float_share", "label": "Rec. vs FLOAT", "block": "Przyjecie", "signed": False, "style": True, "sample_col": "rec_n", "alpha": 70.0},
    {"key": "receiver_hybrid_share", "label": "Rec. vs HYBRYD", "block": "Przyjecie", "signed": False, "style": True, "sample_col": "rec_n", "alpha": 70.0},
    {"key": "receiver_var_share", "label": "Rec. vs VAR", "block": "Przyjecie", "signed": False, "style": True, "sample_col": "rec_n", "alpha": 70.0},
    {"key": "receiver_pos_pct", "label": "Rec. +/#%", "block": "Przyjecie", "signed": False, "style": False, "sample_col": "rec_n", "alpha": 70.0},
    {"key": "receiver_exc_pct", "label": "Rec. #%", "block": "Przyjecie", "signed": False, "style": False, "sample_col": "rec_n", "alpha": 70.0},
    {"key": "receiver_slash_pct", "label": "Rec. /%", "block": "Przyjecie", "signed": False, "style": False, "sample_col": "rec_n", "alpha": 70.0},
    {"key": "receiver_err_pct", "label": "Rec. =%", "block": "Przyjecie", "signed": False, "style": False, "sample_col": "rec_n", "alpha": 70.0},
    {"key": "receiver_zone1_share", "label": "Rec. strefa 1", "block": "Strefy", "signed": False, "style": True, "sample_col": "rec_n", "alpha": 60.0},
    {"key": "receiver_zone5_share", "label": "Rec. strefa 5", "block": "Strefy", "signed": False, "style": True, "sample_col": "rec_n", "alpha": 60.0},
    {"key": "receiver_zone6_share", "label": "Rec. strefa 6", "block": "Strefy", "signed": False, "style": True, "sample_col": "rec_n", "alpha": 60.0},
    {"key": "receiver_attack_line_share", "label": "Atak prosta", "block": "Atak", "signed": False, "style": True, "sample_col": "attack_n", "alpha": 60.0},
    {"key": "receiver_attack_cross_share", "label": "Atak skos", "block": "Atak", "signed": False, "style": True, "sample_col": "attack_n", "alpha": 60.0},
    {"key": "receiver_attack_middle_share", "label": "Atak srodek", "block": "Atak", "signed": False, "style": True, "sample_col": "attack_n", "alpha": 60.0},
    {"key": "receiver_attack_eff_pct", "label": "Atak Eff%", "block": "Atak", "signed": True, "style": False, "sample_col": "attack_n", "alpha": 60.0},
    {"key": "receiver_clutch_attack_eff_pct", "label": "Clutch Atak Eff%", "block": "Presja", "signed": True, "style": False, "sample_col": "clutch_n", "alpha": 30.0},
]

RECEIVER_TACTICAL_SIM_BLOCK_WEIGHTS: dict[str, float] = {
    "Przyjecie": 0.45,
    "Strefy": 0.15,
    "Atak": 0.25,
    "Presja": 0.15,
}

MIDDLE_TACTICAL_SIM_FEATURES: list[dict[str, object]] = [
    {"key": "middle_combo_x1_share", "label": "X1", "block": "Kombinacje", "signed": False, "style": True, "sample_col": "attack_n", "alpha": 70.0},
    {"key": "middle_combo_xc_share", "label": "XC", "block": "Kombinacje", "signed": False, "style": True, "sample_col": "attack_n", "alpha": 70.0},
    {"key": "middle_combo_x7_share", "label": "X7", "block": "Kombinacje", "signed": False, "style": True, "sample_col": "attack_n", "alpha": 70.0},
    {"key": "middle_combo_x2_share", "label": "X2", "block": "Kombinacje", "signed": False, "style": True, "sample_col": "attack_n", "alpha": 70.0},
    {"key": "middle_attack_line_share", "label": "Atak prosta", "block": "Kierunki", "signed": False, "style": True, "sample_col": "attack_n", "alpha": 60.0},
    {"key": "middle_attack_cross_share", "label": "Atak skos", "block": "Kierunki", "signed": False, "style": True, "sample_col": "attack_n", "alpha": 60.0},
    {"key": "middle_attack_middle_share", "label": "Atak srodek", "block": "Kierunki", "signed": False, "style": True, "sample_col": "attack_n", "alpha": 60.0},
    {"key": "middle_attack_eff_pct", "label": "Atak Eff%", "block": "Atak", "signed": True, "style": False, "sample_col": "attack_n", "alpha": 60.0},
    {"key": "middle_block_quick_share", "label": "Blok vs QUICK", "block": "Blok", "signed": False, "style": True, "sample_col": "block_n", "alpha": 70.0},
    {"key": "middle_block_mb_share", "label": "Blok vs MB", "block": "Blok", "signed": False, "style": True, "sample_col": "block_n", "alpha": 70.0},
    {"key": "middle_block_high_share", "label": "Blok vs HIGH", "block": "Blok", "signed": False, "style": True, "sample_col": "block_n", "alpha": 70.0},
    {"key": "middle_block_point_pct", "label": "B#%", "block": "Blok", "signed": False, "style": False, "sample_col": "block_n", "alpha": 60.0},
    {"key": "middle_block_pos_pct", "label": "B+%", "block": "Blok", "signed": False, "style": False, "sample_col": "block_n", "alpha": 60.0},
    {"key": "middle_block_err_pct", "label": "B=%", "block": "Blok", "signed": False, "style": False, "sample_col": "block_n", "alpha": 60.0},
    {"key": "middle_clutch_attack_eff_pct", "label": "Clutch atak Eff%", "block": "Presja", "signed": True, "style": False, "sample_col": "clutch_n", "alpha": 30.0},
    {"key": "middle_clutch_block_point_pct", "label": "Clutch B#%", "block": "Presja", "signed": False, "style": False, "sample_col": "clutch_n", "alpha": 30.0},
]

MIDDLE_TACTICAL_SIM_BLOCK_WEIGHTS: dict[str, float] = {
    "Kombinacje": 0.25,
    "Kierunki": 0.10,
    "Atak": 0.15,
    "Blok": 0.35,
    "Presja": 0.15,
}


def _tactical_feature_defs(profile_type: str = "Zespol") -> list[dict[str, object]]:
    kind = str(profile_type or "Zespol").strip()
    if kind == "Setter":
        return [dict(x) for x in SETTER_TACTICAL_SIM_FEATURES]
    if kind == "Atakujacy":
        return [dict(x) for x in ATTACKER_TACTICAL_SIM_FEATURES]
    if kind == "Przyjmujacy":
        return [dict(x) for x in RECEIVER_TACTICAL_SIM_FEATURES]
    if kind == "Srodkowy":
        return [dict(x) for x in MIDDLE_TACTICAL_SIM_FEATURES]

    defs: list[dict[str, object]] = []
    for feat in TACTICAL_SIM_FEATURES:
        item = dict(feat)
        key = str(item.get("key", ""))
        if key.startswith("setter_"):
            item["sample_col"] = "setter_n"
            item["alpha"] = 80.0
        elif key.startswith("serve_"):
            item["sample_col"] = "serve_n"
            item["alpha"] = 60.0
        elif key.startswith("attack_"):
            item["sample_col"] = "attack_n"
            item["alpha"] = 70.0
        elif key.startswith("rotation_"):
            item["sample_col"] = "rotation_n"
            item["alpha"] = 40.0
        elif key.startswith("clutch_"):
            item["sample_col"] = "clutch_n"
            item["alpha"] = 30.0
        defs.append(item)
    return defs


def _tactical_block_weights(profile_type: str = "Zespol") -> dict[str, float]:
    kind = str(profile_type or "Zespol").strip()
    if kind == "Setter":
        return dict(SETTER_TACTICAL_SIM_BLOCK_WEIGHTS)
    if kind == "Atakujacy":
        return dict(ATTACKER_TACTICAL_SIM_BLOCK_WEIGHTS)
    if kind == "Przyjmujacy":
        return dict(RECEIVER_TACTICAL_SIM_BLOCK_WEIGHTS)
    if kind == "Srodkowy":
        return dict(MIDDLE_TACTICAL_SIM_BLOCK_WEIGHTS)
    return dict(TACTICAL_SIM_BLOCK_WEIGHTS)


def _normalize_tactical_block_weights(
    profile_type: str = "Zespol",
    block_weights_override: dict[str, float] | None = None,
) -> dict[str, float]:
    base = _tactical_block_weights(profile_type)
    override = dict(block_weights_override or {})
    out: dict[str, float] = {}
    for block, default_weight in base.items():
        val = pd.to_numeric(override.get(block, default_weight), errors="coerce")
        out[str(block)] = max(0.0, float(val)) if pd.notna(val) else max(0.0, float(default_weight))
    total = float(sum(out.values()))
    if total <= 0:
        total = float(sum(max(0.0, float(v)) for v in base.values()))
        if total <= 0:
            return {str(k): 0.0 for k in base}
        return {str(k): max(0.0, float(v)) / total for k, v in base.items()}
    return {str(k): float(v) / total for k, v in out.items()}


def _tactical_feature_weights(
    mode: str = "Styl + jakosc",
    profile_type: str = "Zespol",
    block_weights_override: dict[str, float] | None = None,
) -> dict[str, float]:
    feats = [
        f for f in _tactical_feature_defs(profile_type)
        if str(mode) != "Styl" or bool(f.get("style"))
    ]
    block_weights = _normalize_tactical_block_weights(profile_type, block_weights_override=block_weights_override)
    block_counts: dict[str, int] = {}
    for feat in feats:
        block = str(feat.get("block"))
        block_counts[block] = block_counts.get(block, 0) + 1
    weights: dict[str, float] = {}
    for feat in feats:
        block = str(feat.get("block"))
        key = str(feat.get("key"))
        block_w = float(block_weights.get(block, 0.0))
        cnt = int(block_counts.get(block, 1))
        weights[key] = block_w / max(1, cnt)
    return weights


def _shrink_feature_series(values: pd.Series, sample_sizes: pd.Series, alpha: float) -> pd.Series:
    vals = pd.to_numeric(values, errors="coerce")
    sizes = pd.to_numeric(sample_sizes, errors="coerce").fillna(0.0)
    mu = float(vals.mean()) if vals.notna().any() else 0.0
    vals_fill = vals.fillna(mu)
    a = float(max(0.0, alpha))
    if a <= 0:
        return vals_fill
    return ((sizes * vals_fill) + (a * mu)) / (sizes + a)


def _safe_pct(num: float | int, den: float | int) -> float:
    den_f = float(pd.to_numeric(den, errors="coerce")) if pd.notna(den) else 0.0
    num_f = float(pd.to_numeric(num, errors="coerce")) if pd.notna(num) else 0.0
    if den_f <= 0:
        return np.nan
    return round(100.0 * num_f / den_f, 1)


def _effect_eff_pct(series: pd.Series) -> float:
    if series is None or len(series) == 0:
        return np.nan
    eff = series.astype(str).str.strip()
    n = int(len(eff))
    if n <= 0:
        return np.nan
    kills = int((eff == "#").sum())
    errs = int((eff == "=").sum())
    blocks = int((eff == "/").sum())
    return round(100.0 * (kills - errs - blocks) / n, 1)


def _series_share_pct(series: pd.Series, value: object, valid_mask: pd.Series | None = None) -> float:
    if series is None or len(series) == 0:
        return np.nan
    ser = series.astype(str).str.strip()
    mask = pd.Series(True, index=ser.index) if valid_mask is None else valid_mask.reindex(ser.index).fillna(False)
    den = int(mask.sum())
    if den <= 0:
        return np.nan
    num = int((ser[mask] == str(value)).sum())
    return round(100.0 * num / den, 1)


def _setter_target_bucket_from_position(position: object) -> str:
    pos = _normalize_position(position)
    if pos == "srodkowy":
        return "MB"
    if pos == "przyjmujacy":
        return "OH"
    if pos == "atakujacy":
        return "OPP"
    return "OTHER"


def _attacker_combo_bucket(combination: object) -> str:
    combo = str(combination or "").strip().upper()
    if combo in {"PP", "V6"}:
        return "RIGHT"
    if combo in {"XP", "XB"}:
        return "PIPE"
    if combo in {"X1", "X2", "X5", "X6", "X7", "X8", "XC"}:
        return "QUICK"
    return "OTHER"


def opponent_middle_block_profile_rows(
    events_df: pd.DataFrame,
    files_df: pd.DataFrame,
    team_name: str,
    recent_n: int = 0,
) -> pd.DataFrame:
    cols = [
        "match_id",
        "player_name",
        "family",
        "effect",
        "phase",
    ]
    team_txt = str(team_name).strip()
    if events_df is None or events_df.empty or not team_txt:
        return pd.DataFrame(columns=cols)

    team_matches = _team_recent_match_files(files_df, team_txt, recent_n=recent_n)
    if team_matches.empty:
        return pd.DataFrame(columns=cols)
    match_ids = set(team_matches["match_id"].astype(str).tolist())

    d = events_df.copy()
    need = [
        "match_id",
        "exchange_id",
        "team_symbol",
        "team_name",
        "player_fullname",
        "player_position",
        "skill",
        "effect",
        "start_zone",
        "play_in_exchange",
        "_rowid",
        "combination",
    ]
    for c in need:
        if c not in d.columns:
            d[c] = pd.NA
    d["match_id"] = d["match_id"].astype(str).str.strip()
    d["exchange_id"] = d["exchange_id"].astype(str).str.strip()
    d["team_symbol"] = d["team_symbol"].astype(str).str.strip()
    d["team_name"] = d["team_name"].map(normalize_team_name).astype(str).str.strip()
    d["player_fullname"] = d["player_fullname"].map(normalize_player_name_value).astype(str).str.strip()
    d["player_position"] = d["player_position"].map(_normalize_position)
    d["skill"] = d["skill"].astype(str).str.strip().str.upper()
    d["effect"] = d["effect"].astype(str).str.strip()
    d["start_zone"] = pd.to_numeric(d["start_zone"], errors="coerce")
    d["play_in_exchange"] = pd.to_numeric(d["play_in_exchange"], errors="coerce").fillna(0)
    d["_rowid"] = pd.to_numeric(d["_rowid"], errors="coerce")
    d["_ord"] = np.where(d["_rowid"].notna(), d["_rowid"], np.arange(len(d), dtype=float))
    d = d[
        (d["match_id"].isin(match_ids))
        & (d["player_fullname"] != "")
        & (d["exchange_id"] != "")
    ].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    middle_names = set(
        d.loc[
            (d["team_name"] == team_txt) & (d["player_position"].astype(str) == "srodkowy"),
            "player_fullname",
        ].astype(str).tolist()
    )
    blocks = d[d["skill"] == "B"].copy()
    blocks = blocks[blocks["team_name"] == team_txt].copy()
    if not middle_names:
        blocks = blocks[blocks["player_position"].astype(str) == "srodkowy"].copy()
    else:
        blocks = blocks[blocks["player_fullname"].isin(middle_names)].copy()
    if blocks.empty:
        return pd.DataFrame(columns=cols)
    blocks = blocks.reset_index(drop=True)
    blocks["block_id"] = np.arange(len(blocks), dtype=int)

    opp_attacks = ensure_combo_columns(d[d["skill"] == "A"].copy())
    if opp_attacks.empty:
        return pd.DataFrame(columns=cols)
    opp_attacks["combination"] = opp_attacks["combination"].astype(str).str.strip().str.upper()

    link = blocks[
        ["block_id", "match_id", "exchange_id", "team_symbol", "team_name", "player_fullname", "effect", "_ord", "play_in_exchange"]
    ].merge(
        opp_attacks[
            ["match_id", "exchange_id", "team_symbol", "start_zone", "combination", "_ord", "play_in_exchange"]
        ],
        on=["match_id", "exchange_id"],
        how="left",
        suffixes=("_blk", "_att"),
    )
    link = link[
        (link["team_symbol_blk"].astype(str) != link["team_symbol_att"].astype(str))
        & (
            (link["_ord_att"] < link["_ord_blk"])
            | (
                (link["_ord_att"] == link["_ord_blk"])
                & (link["play_in_exchange_att"] < link["play_in_exchange_blk"])
            )
        )
    ].copy()
    if link.empty:
        return pd.DataFrame(columns=cols)
    link = (
        link.sort_values(["block_id", "_ord_att", "play_in_exchange_att"], kind="mergesort")
        .groupby("block_id", observed=True)
        .tail(1)
        .copy()
    )
    link["attack_zone"] = pd.to_numeric(link["start_zone"], errors="coerce")
    link["family"] = link.apply(lambda r: _attack_family_from_combo_zone(r.get("combination"), r.get("attack_zone")), axis=1)

    ctx = build_team_exchange_context(d)
    if ctx is not None and not ctx.empty:
        ctx = ctx.copy()
        ctx["match_id"] = ctx["match_id"].astype(str).str.strip()
        ctx["exchange_id"] = ctx["exchange_id"].astype(str).str.strip()
        ctx["team_name"] = ctx["team_name"].map(normalize_team_name).astype(str).str.strip()
        ctx = ctx[ctx["team_name"] == team_txt][["match_id", "exchange_id", "team_name", "phase"]].drop_duplicates(
            ["match_id", "exchange_id", "team_name"],
            keep="first",
        )
        link = link.merge(
            ctx,
            left_on=["match_id", "exchange_id", "team_name"],
            right_on=["match_id", "exchange_id", "team_name"],
            how="left",
        )
    else:
        link["phase"] = pd.NA
    link["phase"] = link["phase"].astype(str).replace({"nan": "", "<NA>": ""}).str.strip()
    link["player_name"] = link["player_fullname"].astype(str).str.strip()
    return link[cols].copy()


def build_team_tactical_snapshot(
    events_scope: pd.DataFrame,
    files_scope: pd.DataFrame,
    team_name: str,
    recent_n: int = 0,
    scope_label: str = "Aktualny zakres",
) -> dict[str, object]:
    team_txt = normalize_team_name(team_name)
    match_files_df = _team_recent_match_files(files_scope, team_txt, recent_n=int(recent_n))
    feature_keys = [str(f["key"]) for f in _tactical_feature_defs("Zespol")]
    row: dict[str, object] = {
        "snapshot_id": f"Zespol|{team_txt}|{scope_label}",
        "profile_type": "Zespol",
        "profile_label": team_txt,
        "entity_name": team_txt,
        "team_name": team_txt,
        "scope_label": str(scope_label),
        "recent_n": int(recent_n),
        "matches_n": 0,
        "exchanges_n": 0,
        "coverage_pct": 0.0,
        "setter_n": 0,
        "serve_n": 0,
        "attack_n": 0,
        "rotation_n": 0,
        "clutch_n": 0,
    }
    for key in feature_keys:
        row[key] = np.nan
    if match_files_df.empty:
        return row

    match_ids = match_files_df["match_id"].astype(str).dropna().unique().tolist()
    if not match_ids:
        return row
    events_local = events_scope[events_scope["match_id"].astype(str).isin(set(match_ids))].copy()
    if events_local.empty:
        return row

    setter_rows = opponent_setter_profile_rows(events_local, match_files_df, team_txt, recent_n=0)
    serve_rows = opponent_serve_profile_rows(events_local, match_files_df, team_txt, recent_n=0)
    attack_rows = opponent_attack_profile_rows(events_local, match_files_df, team_txt, recent_n=0)
    rotation_rows = opponent_rotation_profile_rows(events_local, match_files_df, team_txt, recent_n=0)
    ctx = build_team_exchange_context(events_local)
    if ctx is None or ctx.empty:
        ctx = pd.DataFrame()
    else:
        ctx = ctx.copy()
        ctx["team_name"] = ctx["team_name"].map(normalize_team_name).astype(str).str.strip()
        ctx = ctx[ctx["team_name"] == team_txt].copy()

    row["matches_n"] = int(len(match_ids))
    row["exchanges_n"] = int(len(ctx))
    row["setter_n"] = int(len(setter_rows))
    row["serve_n"] = int(len(serve_rows))
    row["attack_n"] = int(len(attack_rows))
    row["rotation_n"] = int(len(rotation_rows))

    if not setter_rows.empty:
        base_ser = setter_rows["base"].astype(str).str.strip()
        rxq_ser = setter_rows["rx_quality"].astype(str).str.strip()
        row["setter_base_k1_share"] = _series_share_pct(base_ser, "K1")
        row["setter_base_k7_share"] = _series_share_pct(base_ser, "K7")
        row["setter_base_k2_share"] = _series_share_pct(base_ser, "K2")
        row["setter_base_ke_share"] = _series_share_pct(base_ser, "KE")
        row["setter_rx_good_share"] = _series_share_pct(rxq_ser, "Dobre (+/#)")
        row["setter_rx_bad_share"] = _series_share_pct(rxq_ser, "Odrzucone (-/!)")
        row["setter_rx_free_share"] = _series_share_pct(rxq_ser, "Freeball")
        row["setter_rx_def_share"] = _series_share_pct(rxq_ser, "Po obronie/bloku")

    if not serve_rows.empty:
        serve_type_ser = serve_rows["serve_type"].astype(str).str.strip().str.upper()
        effect_ser = serve_rows["effect"].astype(str).str.strip()
        row["serve_jump_share"] = _series_share_pct(serve_type_ser, "SQ")
        row["serve_float_share"] = _series_share_pct(serve_type_ser, "SM")
        row["serve_hybrid_share"] = _series_share_pct(serve_type_ser, "ST")
        row["serve_var_share"] = _series_share_pct(serve_type_ser, "SO")
        row["serve_ace_pct"] = _safe_pct(int(effect_ser.isin(["#", "A"]).sum()), len(effect_ser))
        row["serve_err_pct"] = _safe_pct(int((effect_ser == "=").sum()), len(effect_ser))
        ace_val = pd.to_numeric(row["serve_ace_pct"], errors="coerce")
        err_val = pd.to_numeric(row["serve_err_pct"], errors="coerce")
        row["serve_eff_pct"] = round(float(ace_val) - float(err_val), 1) if pd.notna(ace_val) and pd.notna(err_val) else np.nan
        zone_ser = pd.to_numeric(serve_rows["end_zone"], errors="coerce").astype("Int64")
        zone_valid = zone_ser.isin(list(_ATTACK_MAP_ZONES_OUR.keys()))
        row["serve_zone_1_share"] = _series_share_pct(zone_ser.astype(str), "1", valid_mask=zone_valid)
        row["serve_zone_5_share"] = _series_share_pct(zone_ser.astype(str), "5", valid_mask=zone_valid)
        row["serve_zone_6_share"] = _series_share_pct(zone_ser.astype(str), "6", valid_mask=zone_valid)

    if not attack_rows.empty:
        skill_ser = attack_rows["skill_type_norm"].astype(str).str.strip().str.upper()
        block_ser = pd.to_numeric(attack_rows["blockers_n"], errors="coerce").astype("Int64")
        dir_ser = attack_rows["direction_family"].astype(str).str.strip()
        row["attack_h_share"] = _series_share_pct(skill_ser, "H", valid_mask=skill_ser.isin(["H", "P", "T"]))
        row["attack_p_share"] = _series_share_pct(skill_ser, "P", valid_mask=skill_ser.isin(["H", "P", "T"]))
        row["attack_t_share"] = _series_share_pct(skill_ser, "T", valid_mask=skill_ser.isin(["H", "P", "T"]))
        block_valid = block_ser.isin([0, 1, 2, 3])
        for n in [0, 1, 2, 3]:
            row[f"attack_block{n}_share"] = _series_share_pct(block_ser.astype(str), str(n), valid_mask=block_valid)
        dir_valid = dir_ser.isin(["Prosta", "Skos", "Srodek", "Inne"])
        row["attack_line_share"] = _series_share_pct(dir_ser, "Prosta", valid_mask=dir_valid)
        row["attack_cross_share"] = _series_share_pct(dir_ser, "Skos", valid_mask=dir_valid)
        row["attack_middle_share"] = _series_share_pct(dir_ser, "Srodek", valid_mask=dir_valid)
        row["attack_eff_pct"] = _effect_eff_pct(attack_rows["effect"])

    if not rotation_rows.empty:
        rot_sum = opponent_rotation_summary(rotation_rows)
        if not rot_sum.empty:
            for p in range(1, 7):
                one = rot_sum[rot_sum["Rotacja"].astype(str) == f"P{p}"].head(1)
                row[f"rotation_p{p}_sb_pct"] = float(pd.to_numeric(one.iloc[0]["SO+BP%"], errors="coerce")) if not one.empty and pd.notna(pd.to_numeric(one.iloc[0]["SO+BP%"], errors="coerce")) else np.nan

    if not ctx.empty:
        clutch_ctx = ctx[ctx["phase"].astype(str).isin(["20+", "TB 10+"])]
        if not clutch_ctx.empty:
            row["clutch_n"] = int(len(clutch_ctx))
            row["clutch_so_pct"] = _safe_pct(
                pd.to_numeric(clutch_ctx["so_wins"], errors="coerce").fillna(0).sum(),
                pd.to_numeric(clutch_ctx["so_n"], errors="coerce").fillna(0).sum(),
            )
            row["clutch_bp_pct"] = _safe_pct(
                pd.to_numeric(clutch_ctx["bp_wins"], errors="coerce").fillna(0).sum(),
                pd.to_numeric(clutch_ctx["bp_n"], errors="coerce").fillna(0).sum(),
            )
    if not attack_rows.empty:
        clutch_attack = attack_rows[attack_rows["set_phase_detail"].astype(str).isin(["20+", "TB 10+"])]
        if not clutch_attack.empty:
            row["clutch_attack_eff_pct"] = _effect_eff_pct(clutch_attack["effect"])
    if not serve_rows.empty:
        clutch_serve = serve_rows[serve_rows["set_phase_detail"].astype(str).isin(["20+", "TB 10+"])]
        if not clutch_serve.empty:
            ce = clutch_serve["effect"].astype(str).str.strip()
            ace_pct = _safe_pct(int(ce.isin(["#", "A"]).sum()), len(ce))
            err_pct = _safe_pct(int((ce == "=").sum()), len(ce))
            row["clutch_serve_eff_pct"] = round(float(ace_pct) - float(err_pct), 1) if pd.notna(ace_pct) and pd.notna(err_pct) else np.nan

    valid_features = [k for k in feature_keys if pd.notna(pd.to_numeric(row.get(k), errors="coerce"))]
    row["coverage_pct"] = round(100.0 * len(valid_features) / max(1, len(feature_keys)), 1)
    return row


def build_tactical_similarity_snapshots(
    events_scope: pd.DataFrame,
    files_scope: pd.DataFrame,
    recent_n: int = 0,
    profile_type: str = "Zespol",
) -> pd.DataFrame:
    teams = sorted([x for x in events_scope.get("team_name", pd.Series(dtype=object)).dropna().astype(str).unique().tolist() if str(x).strip()])
    rows: list[dict[str, object]] = []
    scope_label = "Aktualny zakres" if int(recent_n) <= 0 else f"Ostatnie {int(recent_n)}"
    kind = str(profile_type or "Zespol").strip()

    if kind == "Zespol":
        for team in teams:
            row = build_team_tactical_snapshot(events_scope, files_scope, str(team), recent_n=int(recent_n), scope_label=scope_label)
            if int(row.get("matches_n", 0) or 0) > 0:
                rows.append(row)
        return pd.DataFrame(rows)

    if kind == "Setter":
        feature_keys = [str(f["key"]) for f in _tactical_feature_defs("Setter")]
        for team in teams:
            prof = opponent_setter_profile_rows(events_scope, files_scope, str(team), recent_n=int(recent_n))
            if prof.empty:
                continue
            prof["setter_name"] = prof["setter_name"].map(normalize_player_name_value).astype(str).str.strip()
            prof = prof[prof["setter_name"] != ""].copy()
            for setter_name, src in prof.groupby("setter_name", observed=True):
                src = src.copy()
                row: dict[str, object] = {
                    "snapshot_id": f"Setter|{setter_name}|{team}|{scope_label}",
                    "profile_type": "Setter",
                    "profile_label": f"{setter_name} | {team}",
                    "entity_name": setter_name,
                    "team_name": str(team).strip(),
                    "scope_label": scope_label,
                    "recent_n": int(recent_n),
                    "matches_n": int(src["match_id"].astype(str).nunique()),
                    "exchanges_n": int(len(src)),
                    "coverage_pct": 0.0,
                    "setter_n": int(len(src)),
                    "attack_n": int(_non_empty_text_mask(src["attack_effect"]).sum()),
                    "clutch_n": int(src["set_phase_detail"].astype(str).isin(["20+", "TB 10+"]).sum()),
                }
                for key in feature_keys:
                    row[key] = np.nan
                base_ser = src["base"].astype(str).str.strip()
                rxq_ser = src["rx_quality"].astype(str).str.strip()
                pos_ser = src["attack_player_position"].map(_setter_target_bucket_from_position)
                phase_ser = src["possession_phase"].astype(str).str.strip()
                row["setter_base_k1_share"] = _series_share_pct(base_ser, "K1")
                row["setter_base_k7_share"] = _series_share_pct(base_ser, "K7")
                row["setter_base_k2_share"] = _series_share_pct(base_ser, "K2")
                row["setter_base_ke_share"] = _series_share_pct(base_ser, "KE")
                row["setter_rx_good_share"] = _series_share_pct(rxq_ser, "Dobre (+/#)")
                row["setter_rx_bad_share"] = _series_share_pct(rxq_ser, "Odrzucone (-/!)")
                row["setter_rx_free_share"] = _series_share_pct(rxq_ser, "Freeball")
                row["setter_rx_def_share"] = _series_share_pct(rxq_ser, "Po obronie/bloku")
                row["setter_target_mb_share"] = _series_share_pct(pos_ser, "MB")
                row["setter_target_oh_share"] = _series_share_pct(pos_ser, "OH")
                row["setter_target_opp_share"] = _series_share_pct(pos_ser, "OPP")
                row["setter_so_share"] = _series_share_pct(phase_ser, "SO", valid_mask=phase_ser.isin(["SO", "BP"]))
                row["setter_bp_share"] = _series_share_pct(phase_ser, "BP", valid_mask=phase_ser.isin(["SO", "BP"]))
                att_eff_src = src[_non_empty_text_mask(src["attack_effect"])].copy()
                if not att_eff_src.empty:
                    row["setter_attack_eff_pct"] = _effect_eff_pct(att_eff_src["attack_effect"])
                clutch_src = src[src["set_phase_detail"].astype(str).isin(["20+", "TB 10+"])].copy()
                if not clutch_src.empty:
                    clutch_pos = clutch_src["attack_player_position"].map(_setter_target_bucket_from_position)
                    row["setter_clutch_mb_share"] = _series_share_pct(clutch_pos, "MB")
                    row["setter_clutch_opp_share"] = _series_share_pct(clutch_pos, "OPP")
                valid_features = [k for k in feature_keys if pd.notna(pd.to_numeric(row.get(k), errors="coerce"))]
                row["coverage_pct"] = round(100.0 * len(valid_features) / max(1, len(feature_keys)), 1)
                rows.append(row)
        return pd.DataFrame(rows)

    if kind == "Atakujacy":
        feature_keys = [str(f["key"]) for f in _tactical_feature_defs("Atakujacy")]
        for team in teams:
            prof = opponent_attack_profile_rows(events_scope, files_scope, str(team), recent_n=int(recent_n))
            if prof.empty:
                continue
            prof["player_name"] = prof["player_name"].map(normalize_player_name_value).astype(str).str.strip()
            prof["player_position"] = prof["player_position"].map(_normalize_position)
            prof = prof[(prof["player_name"] != "") & (prof["player_position"].astype(str) == "atakujacy")].copy()
            if prof.empty:
                continue
            for player_name, src in prof.groupby("player_name", observed=True):
                src = src.copy()
                row = {
                    "snapshot_id": f"Atakujacy|{player_name}|{team}|{scope_label}",
                    "profile_type": "Atakujacy",
                    "profile_label": f"{player_name} | {team}",
                    "entity_name": player_name,
                    "team_name": str(team).strip(),
                    "scope_label": scope_label,
                    "recent_n": int(recent_n),
                    "matches_n": int(src["match_id"].astype(str).nunique()),
                    "exchanges_n": int(len(src)),
                    "coverage_pct": 0.0,
                    "attack_n": int(len(src)),
                    "clutch_n": int(src["set_phase_detail"].astype(str).isin(["20+", "TB 10+"]).sum()),
                }
                for key in feature_keys:
                    row[key] = np.nan
                skill_ser = src["skill_type_norm"].astype(str).str.strip().str.upper()
                block_ser = pd.to_numeric(src["blockers_n"], errors="coerce").astype("Int64")
                dir_ser = src["direction_family"].astype(str).str.strip()
                combo_ser = src["combination"].apply(_attacker_combo_bucket)
                zone_ser = pd.to_numeric(src["end_zone"], errors="coerce").astype("Int64")
                row["attacker_skill_h_share"] = _series_share_pct(skill_ser, "H", valid_mask=skill_ser.isin(["H", "P", "T"]))
                row["attacker_skill_p_share"] = _series_share_pct(skill_ser, "P", valid_mask=skill_ser.isin(["H", "P", "T"]))
                row["attacker_skill_t_share"] = _series_share_pct(skill_ser, "T", valid_mask=skill_ser.isin(["H", "P", "T"]))
                block_valid = block_ser.isin([0, 1, 2, 3])
                for n in [0, 1, 2, 3]:
                    row[f"attacker_block{n}_share"] = _series_share_pct(block_ser.astype(str), str(n), valid_mask=block_valid)
                dir_valid = dir_ser.isin(["Prosta", "Skos", "Srodek", "Inne"])
                row["attacker_line_share"] = _series_share_pct(dir_ser, "Prosta", valid_mask=dir_valid)
                row["attacker_cross_share"] = _series_share_pct(dir_ser, "Skos", valid_mask=dir_valid)
                row["attacker_middle_share"] = _series_share_pct(dir_ser, "Srodek", valid_mask=dir_valid)
                row["attacker_combo_right_share"] = _series_share_pct(combo_ser, "RIGHT")
                row["attacker_combo_pipe_share"] = _series_share_pct(combo_ser, "PIPE")
                row["attacker_combo_quick_share"] = _series_share_pct(combo_ser, "QUICK")
                zone_valid = zone_ser.isin(list(_ATTACK_MAP_ZONES_OUR.keys()))
                row["attacker_zone1_share"] = _series_share_pct(zone_ser.astype(str), "1", valid_mask=zone_valid)
                row["attacker_zone5_share"] = _series_share_pct(zone_ser.astype(str), "5", valid_mask=zone_valid)
                row["attacker_zone6_share"] = _series_share_pct(zone_ser.astype(str), "6", valid_mask=zone_valid)
                row["attacker_eff_pct"] = _effect_eff_pct(src["effect"])
                clutch_src = src[src["set_phase_detail"].astype(str).isin(["20+", "TB 10+"])].copy()
                if not clutch_src.empty:
                    row["attacker_clutch_eff_pct"] = _effect_eff_pct(clutch_src["effect"])
                valid_features = [k for k in feature_keys if pd.notna(pd.to_numeric(row.get(k), errors="coerce"))]
                row["coverage_pct"] = round(100.0 * len(valid_features) / max(1, len(feature_keys)), 1)
                rows.append(row)
        return pd.DataFrame(rows)

    if kind == "Przyjmujacy":
        feature_keys = [str(f["key"]) for f in _tactical_feature_defs("Przyjmujacy")]
        for team in teams:
            team_txt = str(team).strip()
            match_files_df = _team_recent_match_files(files_scope, team_txt, recent_n=int(recent_n))
            if match_files_df.empty:
                continue
            match_ids = set(match_files_df["match_id"].astype(str).tolist())
            events_local = events_scope[events_scope["match_id"].astype(str).isin(match_ids)].copy()
            if events_local.empty:
                continue

            rx = events_local.copy()
            for c in ["match_id", "exchange_id", "team_name", "player_fullname", "player_position", "skill", "effect", "code", "hit_type", "play_in_exchange", "_rowid", "start_zone"]:
                if c not in rx.columns:
                    rx[c] = pd.NA
            rx["match_id"] = rx["match_id"].astype(str).str.strip()
            rx["exchange_id"] = rx["exchange_id"].astype(str).str.strip()
            rx["team_name"] = rx["team_name"].map(normalize_team_name).astype(str).str.strip()
            rx["player_fullname"] = rx["player_fullname"].map(normalize_player_name_value).astype(str).str.strip()
            rx["player_position"] = rx["player_position"].map(_normalize_position)
            rx["skill"] = rx["skill"].astype(str).str.strip().str.upper()
            rx["effect"] = rx["effect"].astype(str).str.strip()
            rx["play_in_exchange"] = pd.to_numeric(rx["play_in_exchange"], errors="coerce").fillna(0)
            rx["_rowid"] = pd.to_numeric(rx["_rowid"], errors="coerce")
            rx["_ord"] = np.where(rx["_rowid"].notna(), rx["_rowid"], np.arange(len(rx), dtype=float))
            rx["start_zone"] = pd.to_numeric(rx["start_zone"], errors="coerce").astype("Int64")
            rx = rx[
                (rx["team_name"] == team_txt)
                & (rx["player_position"].astype(str) == "przyjmujacy")
                & (rx["skill"] == "R")
                & (rx["player_fullname"] != "")
            ].copy()
            if rx.empty:
                continue

            serves = events_local.copy()
            for c in ["match_id", "exchange_id", "skill", "code", "hit_type", "play_in_exchange", "_rowid"]:
                if c not in serves.columns:
                    serves[c] = pd.NA
            serves["match_id"] = serves["match_id"].astype(str).str.strip()
            serves["exchange_id"] = serves["exchange_id"].astype(str).str.strip()
            serves["skill"] = serves["skill"].astype(str).str.strip().str.upper()
            serves["play_in_exchange"] = pd.to_numeric(serves["play_in_exchange"], errors="coerce").fillna(0)
            serves["_rowid"] = pd.to_numeric(serves["_rowid"], errors="coerce")
            serves["_ord"] = np.where(serves["_rowid"].notna(), serves["_rowid"], np.arange(len(serves), dtype=float))
            serves = serves[serves["skill"] == "S"].copy()
            if not serves.empty:
                serves["serve_type"] = _extract_serve_type_series(serves["code"], serves.get("hit_type"))
                serves = (
                    serves.sort_values(["match_id", "exchange_id", "_ord", "play_in_exchange"], kind="mergesort")
                    .drop_duplicates(["match_id", "exchange_id"], keep="first")
                    [["match_id", "exchange_id", "serve_type"]]
                )
                rx = rx.merge(serves, on=["match_id", "exchange_id"], how="left")
            else:
                rx["serve_type"] = pd.NA
            rx["serve_type"] = rx["serve_type"].astype(str).replace({"": "ALL", "nan": "ALL"})
            rx["serve_type"] = rx["serve_type"].where(rx["serve_type"].isin(["SQ", "SM", "ST", "SO"]), "UNK")

            att = opponent_attack_profile_rows(events_local, match_files_df, team_txt, recent_n=0)
            if not att.empty:
                att["player_name"] = att["player_name"].map(normalize_player_name_value).astype(str).str.strip()
                att["player_position"] = att["player_position"].map(_normalize_position)
                att = att[att["player_position"].astype(str) == "przyjmujacy"].copy()

            for player_name, src in rx.groupby("player_fullname", observed=True):
                src = src.copy()
                row = {
                    "snapshot_id": f"Przyjmujacy|{player_name}|{team_txt}|{scope_label}",
                    "profile_type": "Przyjmujacy",
                    "profile_label": f"{player_name} | {team_txt}",
                    "entity_name": player_name,
                    "team_name": team_txt,
                    "scope_label": scope_label,
                    "recent_n": int(recent_n),
                    "matches_n": int(src["match_id"].astype(str).nunique()),
                    "exchanges_n": int(len(src)),
                    "coverage_pct": 0.0,
                    "rec_n": int(len(src)),
                    "attack_n": 0,
                    "clutch_n": 0,
                }
                for key in feature_keys:
                    row[key] = np.nan
                stype = src["serve_type"].astype(str).str.strip().str.upper()
                eff = src["effect"].astype(str).str.strip()
                zone = pd.to_numeric(src["start_zone"], errors="coerce").astype("Int64")
                row["receiver_jump_share"] = _series_share_pct(stype, "SQ", valid_mask=stype.isin(["SQ", "SM", "ST", "SO"]))
                row["receiver_float_share"] = _series_share_pct(stype, "SM", valid_mask=stype.isin(["SQ", "SM", "ST", "SO"]))
                row["receiver_hybrid_share"] = _series_share_pct(stype, "ST", valid_mask=stype.isin(["SQ", "SM", "ST", "SO"]))
                row["receiver_var_share"] = _series_share_pct(stype, "SO", valid_mask=stype.isin(["SQ", "SM", "ST", "SO"]))
                row["receiver_pos_pct"] = _safe_pct(int(((eff == "#") | (eff == "+")).sum()), len(eff))
                row["receiver_exc_pct"] = _safe_pct(int((eff == "#").sum()), len(eff))
                row["receiver_slash_pct"] = _safe_pct(int((eff == "/").sum()), len(eff))
                row["receiver_err_pct"] = _safe_pct(int((eff == "=").sum()), len(eff))
                zone_valid = zone.isin([1, 5, 6])
                row["receiver_zone1_share"] = _series_share_pct(zone.astype(str), "1", valid_mask=zone_valid)
                row["receiver_zone5_share"] = _series_share_pct(zone.astype(str), "5", valid_mask=zone_valid)
                row["receiver_zone6_share"] = _series_share_pct(zone.astype(str), "6", valid_mask=zone_valid)

                if not att.empty:
                    att_src = att[att["player_name"].astype(str) == str(player_name).strip()].copy()
                    if not att_src.empty:
                        row["attack_n"] = int(len(att_src))
                        dir_ser = att_src["direction_family"].astype(str).str.strip()
                        dir_valid = dir_ser.isin(["Prosta", "Skos", "Srodek", "Inne"])
                        row["receiver_attack_line_share"] = _series_share_pct(dir_ser, "Prosta", valid_mask=dir_valid)
                        row["receiver_attack_cross_share"] = _series_share_pct(dir_ser, "Skos", valid_mask=dir_valid)
                        row["receiver_attack_middle_share"] = _series_share_pct(dir_ser, "Srodek", valid_mask=dir_valid)
                        row["receiver_attack_eff_pct"] = _effect_eff_pct(att_src["effect"])
                        clutch_att = att_src[att_src["set_phase_detail"].astype(str).isin(["20+", "TB 10+"])]
                        row["clutch_n"] = int(len(clutch_att))
                        if not clutch_att.empty:
                            row["receiver_clutch_attack_eff_pct"] = _effect_eff_pct(clutch_att["effect"])

                valid_features = [k for k in feature_keys if pd.notna(pd.to_numeric(row.get(k), errors="coerce"))]
                row["coverage_pct"] = round(100.0 * len(valid_features) / max(1, len(feature_keys)), 1)
                rows.append(row)
        return pd.DataFrame(rows)

    if kind == "Srodkowy":
        feature_keys = [str(f["key"]) for f in _tactical_feature_defs("Srodkowy")]
        for team in teams:
            team_txt = str(team).strip()
            att = opponent_attack_profile_rows(events_scope, files_scope, team_txt, recent_n=int(recent_n))
            if not att.empty:
                att["player_name"] = att["player_name"].map(normalize_player_name_value).astype(str).str.strip()
                att["player_position"] = att["player_position"].map(_normalize_position)
                att = att[(att["player_name"] != "") & (att["player_position"].astype(str) == "srodkowy")].copy()
            blk = opponent_middle_block_profile_rows(events_scope, files_scope, team_txt, recent_n=int(recent_n))
            if not blk.empty:
                blk["player_name"] = blk["player_name"].map(normalize_player_name_value).astype(str).str.strip()
                blk = blk[blk["player_name"] != ""].copy()

            player_names = sorted(
                set(att["player_name"].astype(str).tolist()) if not att.empty else set()
            )
            if not blk.empty:
                player_names = sorted(set(player_names) | set(blk["player_name"].astype(str).tolist()))
            if not player_names:
                continue

            for player_name in player_names:
                att_src = att[att["player_name"].astype(str) == str(player_name).strip()].copy() if not att.empty else pd.DataFrame()
                blk_src = blk[blk["player_name"].astype(str) == str(player_name).strip()].copy() if not blk.empty else pd.DataFrame()
                match_ids = set()
                if not att_src.empty:
                    match_ids.update(att_src["match_id"].astype(str).tolist())
                if not blk_src.empty:
                    match_ids.update(blk_src["match_id"].astype(str).tolist())
                if not match_ids:
                    continue

                row = {
                    "snapshot_id": f"Srodkowy|{player_name}|{team_txt}|{scope_label}",
                    "profile_type": "Srodkowy",
                    "profile_label": f"{player_name} | {team_txt}",
                    "entity_name": player_name,
                    "team_name": team_txt,
                    "scope_label": scope_label,
                    "recent_n": int(recent_n),
                    "matches_n": int(len(match_ids)),
                    "exchanges_n": int(len(att_src) + len(blk_src)),
                    "coverage_pct": 0.0,
                    "attack_n": int(len(att_src)),
                    "block_n": int(len(blk_src)),
                    "clutch_n": int(
                        (
                            att_src["set_phase_detail"].astype(str).isin(["20+", "TB 10+"]).sum()
                            if not att_src.empty and "set_phase_detail" in att_src.columns
                            else 0
                        )
                        + (
                            blk_src["phase"].astype(str).isin(["20+", "TB 10+"]).sum()
                            if not blk_src.empty and "phase" in blk_src.columns
                            else 0
                        )
                    ),
                }
                for key in feature_keys:
                    row[key] = np.nan

                if not att_src.empty:
                    combo_ser = att_src["combination"].astype(str).str.strip().str.upper()
                    row["middle_combo_x1_share"] = _series_share_pct(combo_ser, "X1", valid_mask=combo_ser.isin(["X1", "XC", "X7", "X2"]))
                    row["middle_combo_xc_share"] = _series_share_pct(combo_ser, "XC", valid_mask=combo_ser.isin(["X1", "XC", "X7", "X2"]))
                    row["middle_combo_x7_share"] = _series_share_pct(combo_ser, "X7", valid_mask=combo_ser.isin(["X1", "XC", "X7", "X2"]))
                    row["middle_combo_x2_share"] = _series_share_pct(combo_ser, "X2", valid_mask=combo_ser.isin(["X1", "XC", "X7", "X2"]))
                    dir_ser = att_src["direction_family"].astype(str).str.strip()
                    dir_valid = dir_ser.isin(["Prosta", "Skos", "Srodek", "Inne"])
                    row["middle_attack_line_share"] = _series_share_pct(dir_ser, "Prosta", valid_mask=dir_valid)
                    row["middle_attack_cross_share"] = _series_share_pct(dir_ser, "Skos", valid_mask=dir_valid)
                    row["middle_attack_middle_share"] = _series_share_pct(dir_ser, "Srodek", valid_mask=dir_valid)
                    row["middle_attack_eff_pct"] = _effect_eff_pct(att_src["effect"])
                    clutch_att = att_src[att_src["set_phase_detail"].astype(str).isin(["20+", "TB 10+"])].copy()
                    if not clutch_att.empty:
                        row["middle_clutch_attack_eff_pct"] = _effect_eff_pct(clutch_att["effect"])

                if not blk_src.empty:
                    fam_ser = blk_src["family"].astype(str).str.strip().str.upper()
                    fam_valid = fam_ser.isin(["QUICK", "MB", "HIGH"])
                    row["middle_block_quick_share"] = _series_share_pct(fam_ser, "QUICK", valid_mask=fam_valid)
                    row["middle_block_mb_share"] = _series_share_pct(fam_ser, "MB", valid_mask=fam_valid)
                    row["middle_block_high_share"] = _series_share_pct(fam_ser, "HIGH", valid_mask=fam_valid)
                    eff_ser = blk_src["effect"].astype(str).str.strip()
                    row["middle_block_point_pct"] = _safe_pct(int((eff_ser == "#").sum()), len(eff_ser))
                    row["middle_block_pos_pct"] = _safe_pct(int(eff_ser.isin(["+", "!"]).sum()), len(eff_ser))
                    row["middle_block_err_pct"] = _safe_pct(int((eff_ser == "=").sum()), len(eff_ser))
                    clutch_blk = blk_src[blk_src["phase"].astype(str).isin(["20+", "TB 10+"])].copy()
                    if not clutch_blk.empty:
                        clutch_eff = clutch_blk["effect"].astype(str).str.strip()
                        row["middle_clutch_block_point_pct"] = _safe_pct(int((clutch_eff == "#").sum()), len(clutch_eff))

                valid_features = [k for k in feature_keys if pd.notna(pd.to_numeric(row.get(k), errors="coerce"))]
                row["coverage_pct"] = round(100.0 * len(valid_features) / max(1, len(feature_keys)), 1)
                rows.append(row)
        return pd.DataFrame(rows)

    return pd.DataFrame()


def get_tactical_similarity_snapshots(
    analysis_scope_key: tuple[object, ...],
    events_scope: pd.DataFrame,
    files_scope: pd.DataFrame,
    recent_n: int = 0,
    profile_type: str = "Zespol",
) -> pd.DataFrame:
    db_token = _db_cache_token()
    scope_hash = _tactical_similarity_scope_hash(
        analysis_scope_key,
        recent_n=int(recent_n),
        profile_type=str(profile_type or "Zespol"),
    )
    cache_key = (
        int(TACTICAL_SIM_CACHE_SCHEMA_VERSION),
        tuple(analysis_scope_key),
        int(recent_n),
        str(profile_type or "Zespol"),
        str(db_token),
    )
    cache = st.session_state.get("_tactical_similarity_cache")
    if not isinstance(cache, dict):
        cache = {}
    out = cache.get(cache_key)
    if out is not None:
        return out.copy()
    out_db = _load_tactical_similarity_cache_db(
        scope_hash=scope_hash,
        db_token=db_token,
        profile_type=str(profile_type or "Zespol"),
        recent_n=int(recent_n),
    )
    if isinstance(out_db, pd.DataFrame):
        cache[cache_key] = out_db.copy()
        while len(cache) > 12:
            try:
                cache.pop(next(iter(cache)))
            except Exception:
                break
        st.session_state["_tactical_similarity_cache"] = cache
        return out_db.copy()

    out = build_tactical_similarity_snapshots(
        events_scope,
        files_scope,
        recent_n=int(recent_n),
        profile_type=str(profile_type or "Zespol"),
    )
    _store_tactical_similarity_cache_db(
        scope_hash=scope_hash,
        db_token=db_token,
        profile_type=str(profile_type or "Zespol"),
        recent_n=int(recent_n),
        snapshots_df=out,
    )
    cache[cache_key] = out.copy()
    while len(cache) > 12:
        try:
            cache.pop(next(iter(cache)))
        except Exception:
            break
    st.session_state["_tactical_similarity_cache"] = cache
    return out.copy()


def build_tactical_feature_matrix(
    snapshots_df: pd.DataFrame,
    mode: str = "Styl + jakosc",
    profile_type: str = "Zespol",
    block_weights_override: dict[str, float] | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    if snapshots_df is None or snapshots_df.empty:
        return pd.DataFrame(), pd.DataFrame()
    meta_use = pd.DataFrame([f for f in _tactical_feature_defs(profile_type) if str(mode) != "Styl" or bool(f.get("style"))])
    if meta_use.empty:
        return pd.DataFrame(), pd.DataFrame()
    feature_cols = meta_use["key"].astype(str).tolist()
    meta_cols = [c for c in ["snapshot_id", "profile_type", "profile_label", "entity_name", "team_name", "scope_label", "matches_n", "exchanges_n", "coverage_pct"] if c in snapshots_df.columns]
    sample_cols = [c for c in meta_use.get("sample_col", pd.Series(dtype=object)).dropna().astype(str).unique().tolist() if c in snapshots_df.columns]
    raw = snapshots_df[meta_cols + sample_cols + feature_cols].copy()
    X = pd.DataFrame(index=raw.index)
    for _, feat in meta_use.iterrows():
        key = str(feat["key"])
        sample_col = str(feat.get("sample_col") or "").strip()
        alpha = float(pd.to_numeric(feat.get("alpha"), errors="coerce")) if pd.notna(pd.to_numeric(feat.get("alpha"), errors="coerce")) else 0.0
        sizes = raw[sample_col] if sample_col and sample_col in raw.columns else pd.Series(0.0, index=raw.index)
        X[key] = _shrink_feature_series(raw[key], sizes, alpha)
    meta_idx = meta_use.set_index("key")
    norm = pd.DataFrame(index=X.index)
    for col in feature_cols:
        signed = bool(meta_idx.loc[col, "signed"])
        vals = pd.to_numeric(X[col], errors="coerce").fillna(0.0)
        if signed:
            norm[col] = vals.clip(-100.0, 100.0) / 100.0
        else:
            norm[col] = vals.clip(0.0, 100.0) / 100.0
    weights = pd.Series(
        _tactical_feature_weights(
            mode,
            profile_type=profile_type,
            block_weights_override=block_weights_override,
        ),
        dtype=float,
    )
    for col in feature_cols:
        norm[col] = pd.to_numeric(norm[col], errors="coerce").fillna(0.0) * float(weights.get(col, 0.0))
    return raw, norm


def compute_tactical_similarity(
    snapshots_df: pd.DataFrame,
    query_label: str,
    mode: str = "Styl + jakosc",
    top_k: int = 5,
    min_matches: int = 1,
    profile_type: str = "Zespol",
    min_sample: int = 0,
    exclude_same_team: bool = False,
    block_weights_override: dict[str, float] | None = None,
) -> pd.DataFrame:
    cols = ["Profil", "Zespol", "Similarity", "Confidence", "Mecze", "Proba"]
    if snapshots_df is None or snapshots_df.empty or not str(query_label).strip():
        return pd.DataFrame(columns=cols)
    d = snapshots_df.copy()
    d["team_name"] = d.get("team_name", pd.Series(index=d.index, dtype=object)).map(normalize_team_name).astype(str).str.strip()
    d["profile_label"] = d.get("profile_label", d["team_name"]).astype(str).str.strip()
    d["matches_n"] = pd.to_numeric(d["matches_n"], errors="coerce").fillna(0).round(0).astype(int)
    d["exchanges_n"] = pd.to_numeric(d["exchanges_n"], errors="coerce").fillna(0).round(0).astype(int)
    d = d[d["matches_n"] >= int(max(1, min_matches))].copy()
    if int(min_sample) > 0:
        d = d[d["exchanges_n"] >= int(min_sample)].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)
    raw, Xw = build_tactical_feature_matrix(
        d,
        mode=mode,
        profile_type=profile_type,
        block_weights_override=block_weights_override,
    )
    if raw.empty or Xw.empty:
        return pd.DataFrame(columns=cols)
    query_mask = raw["profile_label"].astype(str) == str(query_label).strip()
    if not query_mask.any():
        query_mask = raw["team_name"].astype(str) == str(query_label).strip()
    if not query_mask.any():
        return pd.DataFrame(columns=cols)
    q_idx = raw[query_mask].index[0]
    X = Xw.to_numpy(dtype=float)
    q = Xw.loc[q_idx].to_numpy(dtype=float)
    norms = np.linalg.norm(X, axis=1)
    q_norm = float(np.linalg.norm(q))
    sims = np.zeros(len(raw), dtype=float)
    if q_norm > 0:
        denom = norms * q_norm
        valid = denom > 0
        sims[valid] = (X[valid] @ q) / denom[valid]
    coverage = pd.to_numeric(raw["coverage_pct"], errors="coerce").fillna(0.0) / 100.0
    if str(profile_type) == "Zespol":
        match_target = 10.0
        sample_target = 800.0
    elif str(profile_type) == "Setter":
        match_target = 8.0
        sample_target = 120.0
    else:
        match_target = 8.0
        sample_target = 120.0
    matches_score = np.minimum(pd.to_numeric(raw["matches_n"], errors="coerce").fillna(0.0) / match_target, 1.0)
    exchanges_score = np.minimum(pd.to_numeric(raw["exchanges_n"], errors="coerce").fillna(0.0) / sample_target, 1.0)
    conf = (100.0 * np.sqrt(np.clip(coverage * matches_score * exchanges_score, 0.0, 1.0))).round(1)
    out = raw[["profile_label", "team_name", "matches_n", "exchanges_n"]].copy()
    out["Similarity"] = (100.0 * sims).round(1)
    out["Confidence"] = conf
    out = out[raw["profile_label"].astype(str) != str(query_label).strip()].copy()
    if bool(exclude_same_team):
        query_team = str(raw.loc[q_idx, "team_name"] or "").strip()
        if query_team:
            out = out[raw.loc[out.index, "team_name"].astype(str) != query_team].copy()
    out = out.sort_values(["Similarity", "Confidence", "profile_label"], ascending=[False, False, True], kind="mergesort")
    out = out.rename(columns={"profile_label": "Profil", "team_name": "Zespol", "matches_n": "Mecze", "exchanges_n": "Proba"})
    return out[cols].head(max(1, int(top_k))).reset_index(drop=True)


def explain_tactical_similarity(
    snapshots_df: pd.DataFrame,
    query_label: str,
    candidate_label: str,
    mode: str = "Styl + jakosc",
    top_n: int = 5,
    profile_type: str = "Zespol",
    block_weights_override: dict[str, float] | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    cols = ["Blok", "Cecha", "Bazowy", "Porownywany", "Roznica", "Zgodnosc"]
    block_cols = ["Blok", "Similarity"]
    if snapshots_df is None or snapshots_df.empty:
        return pd.DataFrame(columns=cols), pd.DataFrame(columns=cols), pd.DataFrame(columns=block_cols)
    d = snapshots_df.copy()
    d["team_name"] = d.get("team_name", pd.Series(index=d.index, dtype=object)).map(normalize_team_name).astype(str).str.strip()
    d["profile_label"] = d.get("profile_label", d["team_name"]).astype(str).str.strip()
    raw, Xw = build_tactical_feature_matrix(
        d,
        mode=mode,
        profile_type=profile_type,
        block_weights_override=block_weights_override,
    )
    if raw.empty or Xw.empty:
        return pd.DataFrame(columns=cols), pd.DataFrame(columns=cols), pd.DataFrame(columns=block_cols)
    q_raw = raw[raw["profile_label"].astype(str) == str(query_label).strip()].head(1)
    c_raw = raw[raw["profile_label"].astype(str) == str(candidate_label).strip()].head(1)
    if q_raw.empty:
        q_raw = raw[raw["team_name"].astype(str) == str(query_label).strip()].head(1)
    if c_raw.empty:
        c_raw = raw[raw["team_name"].astype(str) == str(candidate_label).strip()].head(1)
    if q_raw.empty or c_raw.empty:
        return pd.DataFrame(columns=cols), pd.DataFrame(columns=cols), pd.DataFrame(columns=block_cols)
    meta_use = pd.DataFrame([f for f in _tactical_feature_defs(profile_type) if str(mode) != "Styl" or bool(f.get("style"))])
    feat_weights = _tactical_feature_weights(
        mode,
        profile_type=profile_type,
        block_weights_override=block_weights_override,
    )
    rows: list[dict[str, object]] = []
    block_rows: list[dict[str, object]] = []
    for _, feat in meta_use.iterrows():
        key = str(feat["key"])
        block = str(feat["block"])
        label = str(feat["label"])
        signed = bool(feat["signed"])
        qv = float(pd.to_numeric(q_raw.iloc[0].get(key), errors="coerce")) if pd.notna(pd.to_numeric(q_raw.iloc[0].get(key), errors="coerce")) else np.nan
        cv = float(pd.to_numeric(c_raw.iloc[0].get(key), errors="coerce")) if pd.notna(pd.to_numeric(c_raw.iloc[0].get(key), errors="coerce")) else np.nan
        qn = float(pd.to_numeric(Xw.loc[q_raw.index[0], key], errors="coerce")) if key in Xw.columns else np.nan
        cn = float(pd.to_numeric(Xw.loc[c_raw.index[0], key], errors="coerce")) if key in Xw.columns else np.nan
        if pd.isna(qv) or pd.isna(cv) or pd.isna(qn) or pd.isna(cn):
            continue
        divisor = 2.0 * float(feat_weights.get(key, 0.0)) if signed else 1.0 * float(feat_weights.get(key, 0.0))
        raw_diff = abs(qv - cv)
        weighted_diff = abs(qn - cn)
        if divisor <= 0:
            closeness = np.nan
        else:
            closeness = max(0.0, 1.0 - (weighted_diff / divisor))
        rows.append(
            {
                "Blok": block,
                "Cecha": label,
                "Bazowy": qv,
                "Porownywany": cv,
                "Roznica": round(raw_diff, 1),
                "Zgodnosc": round(100.0 * closeness, 1) if pd.notna(closeness) else np.nan,
                "_weighted_diff": weighted_diff,
            }
        )
    if not rows:
        return pd.DataFrame(columns=cols), pd.DataFrame(columns=cols), pd.DataFrame(columns=block_cols)
    all_df = pd.DataFrame(rows)
    for block, part in all_df.groupby("Blok", observed=True):
        agree = pd.to_numeric(part["Zgodnosc"], errors="coerce").mean()
        block_rows.append({"Blok": str(block), "Similarity": round(float(agree), 1) if pd.notna(agree) else np.nan})
    sim_df = all_df.sort_values(["_weighted_diff", "Cecha"], ascending=[True, True], kind="mergesort").head(max(1, int(top_n))).drop(columns=["_weighted_diff"])
    diff_df = all_df.sort_values(["_weighted_diff", "Cecha"], ascending=[False, True], kind="mergesort").head(max(1, int(top_n))).drop(columns=["_weighted_diff"])
    block_df = pd.DataFrame(block_rows).sort_values(["Similarity", "Blok"], ascending=[False, True], kind="mergesort").reset_index(drop=True)
    return sim_df[cols].reset_index(drop=True), diff_df[cols].reset_index(drop=True), block_df[block_cols]

def build_team_lineup_exchange_context(events_df: pd.DataFrame) -> pd.DataFrame:
    cols = [
        "match_id",
        "season_id",
        "match_date",
        "exchange_id",
        "set_number",
        "order_idx",
        "team_symbol",
        "team_name",
        "opponent",
        "rotation",
        "opp_rotation",
        "winner_symbol",
        "so_n",
        "so_wins",
        "bp_n",
        "bp_wins",
        "team_score_before",
        "opp_score_before",
        "lineup_key",
        "lineup_json",
    ]
    if events_df is None or events_df.empty:
        return pd.DataFrame(columns=cols)

    ctx = build_team_exchange_context(events_df)
    if ctx is None or ctx.empty:
        return pd.DataFrame(columns=cols)

    d = events_df.copy()
    for c in ["match_id", "exchange_id", "_rowid", "home_lineup_key", "away_lineup_key", "home_lineup_json", "away_lineup_json"]:
        if c not in d.columns:
            d[c] = pd.NA
    d["match_id"] = d["match_id"].astype(str).str.strip()
    d["exchange_id"] = d["exchange_id"].astype(str).str.strip()
    d["_rowid"] = pd.to_numeric(d["_rowid"], errors="coerce")
    d["_ord"] = np.where(d["_rowid"].notna(), d["_rowid"], np.arange(len(d), dtype=float))
    d = d[(d["match_id"] != "") & (d["exchange_id"] != "")].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    lu = (
        d.sort_values(["match_id", "exchange_id", "_ord"], kind="mergesort")
        .drop_duplicates(["match_id", "exchange_id"], keep="last")
        [["match_id", "exchange_id", "home_lineup_key", "away_lineup_key", "home_lineup_json", "away_lineup_json"]]
        .copy()
    )

    out = ctx.merge(lu, on=["match_id", "exchange_id"], how="left")
    out["lineup_key"] = np.where(
        out["team_symbol"].astype(str) == "*",
        out["home_lineup_key"],
        np.where(out["team_symbol"].astype(str) == "a", out["away_lineup_key"], ""),
    )
    out["lineup_json"] = np.where(
        out["team_symbol"].astype(str) == "*",
        out["home_lineup_json"],
        np.where(out["team_symbol"].astype(str) == "a", out["away_lineup_json"], ""),
    )

    if "match_date" not in out.columns:
        out["match_date"] = pd.NA
    if "match_date" in d.columns:
        md = (
            d[["match_id", "match_date"]]
            .drop_duplicates("match_id", keep="last")
            .astype({"match_id": str})
        )
        out = out.drop(columns=["match_date"], errors="ignore").merge(md, on="match_id", how="left")
    out["match_date"] = out["match_date"].fillna("").astype(str).str.strip()
    out["team_name"] = out["team_name"].map(normalize_team_name).astype(str).str.strip()
    out["opponent"] = out["opponent"].map(normalize_team_name).astype(str).str.strip()
    out["lineup_key"] = out["lineup_key"].fillna("").astype(str).str.strip()
    out["lineup_json"] = out["lineup_json"].fillna("").astype(str).str.strip()
    return out[cols].copy()


def build_lineup_member_rows(lineup_ctx_df: pd.DataFrame) -> pd.DataFrame:
    cols = [
        "match_id",
        "season_id",
        "match_date",
        "exchange_id",
        "set_number",
        "order_idx",
        "team_symbol",
        "team_name",
        "opponent",
        "rotation",
        "opp_rotation",
        "lineup_key",
        "player_number",
        "player_name",
        "player_position",
    ]
    if lineup_ctx_df is None or lineup_ctx_df.empty:
        return pd.DataFrame(columns=cols)

    rows: list[dict[str, object]] = []
    for _, r in lineup_ctx_df.iterrows():
        members = _parse_lineup_json_text(r.get("lineup_json"))
        if not members:
            continue
        for member in members:
            rows.append(
                {
                    "match_id": str(r.get("match_id", "") or ""),
                    "season_id": str(r.get("season_id", "") or ""),
                    "match_date": str(r.get("match_date", "") or ""),
                    "exchange_id": str(r.get("exchange_id", "") or ""),
                    "set_number": pd.to_numeric(r.get("set_number"), errors="coerce"),
                    "order_idx": pd.to_numeric(r.get("order_idx"), errors="coerce"),
                    "team_symbol": str(r.get("team_symbol", "") or ""),
                    "team_name": str(r.get("team_name", "") or ""),
                    "opponent": str(r.get("opponent", "") or ""),
                    "rotation": pd.to_numeric(r.get("rotation"), errors="coerce"),
                    "opp_rotation": pd.to_numeric(r.get("opp_rotation"), errors="coerce"),
                    "lineup_key": str(r.get("lineup_key", "") or ""),
                    "player_number": _normalize_jersey_text(member.get("number")),
                    "player_name": normalize_player_name_value(member.get("name")),
                    "player_position": _normalize_position(member.get("pos")),
                }
            )
    if not rows:
        return pd.DataFrame(columns=cols)
    out = pd.DataFrame(rows)
    out["team_name"] = out["team_name"].map(normalize_team_name).astype(str).str.strip()
    out["player_name"] = out["player_name"].map(normalize_player_name_value).astype(str).str.strip()
    out["player_position"] = out["player_position"].map(_normalize_position)
    out["lineup_key"] = out["lineup_key"].astype(str).str.strip()
    return out[cols].copy()


def _plus_minus_summary_from_ctx(ctx_df: pd.DataFrame, group_cols: list[str]) -> pd.DataFrame:
    if ctx_df is None or ctx_df.empty:
        return pd.DataFrame(columns=group_cols + ["Wymiany", "Pkt+", "Pkt-", "Net", "NR100", "SO N", "SO%", "BP N", "BP%"])
    d = ctx_df.copy()
    for c in group_cols:
        if c not in d.columns:
            d[c] = pd.NA
    d["winner_symbol"] = d["winner_symbol"].astype(str).str.strip()
    d["team_symbol"] = d["team_symbol"].astype(str).str.strip()
    d["is_win"] = (d["winner_symbol"] == d["team_symbol"]).astype(int)
    agg = (
        d.groupby(group_cols, observed=True)
        .agg(
            Wymiany=("exchange_id", "count"),
            Pkt_plus=("is_win", "sum"),
            so_n=("so_n", "sum"),
            so_wins=("so_wins", "sum"),
            bp_n=("bp_n", "sum"),
            bp_wins=("bp_wins", "sum"),
        )
        .reset_index()
    )
    if agg.empty:
        return pd.DataFrame(columns=group_cols + ["Wymiany", "Pkt+", "Pkt-", "Net", "NR100", "SO N", "SO%", "BP N", "BP%"])
    agg["Pkt-"] = pd.to_numeric(agg["Wymiany"], errors="coerce").fillna(0) - pd.to_numeric(agg["Pkt_plus"], errors="coerce").fillna(0)
    agg["Net"] = pd.to_numeric(agg["Pkt_plus"], errors="coerce").fillna(0) - pd.to_numeric(agg["Pkt-"], errors="coerce").fillna(0)
    agg["NR100"] = np.where(
        pd.to_numeric(agg["Wymiany"], errors="coerce").fillna(0) > 0,
        (100.0 * pd.to_numeric(agg["Net"], errors="coerce").fillna(0) / pd.to_numeric(agg["Wymiany"], errors="coerce").fillna(0)).round(1),
        np.nan,
    )
    agg["SO%"] = np.where(agg["so_n"] > 0, (100.0 * agg["so_wins"] / agg["so_n"]).round(1), np.nan)
    agg["BP%"] = np.where(agg["bp_n"] > 0, (100.0 * agg["bp_wins"] / agg["bp_n"]).round(1), np.nan)
    agg = agg.rename(columns={"Pkt_plus": "Pkt+", "so_n": "SO N", "bp_n": "BP N"})
    return agg[group_cols + ["Wymiany", "Pkt+", "Pkt-", "Net", "NR100", "SO N", "SO%", "BP N", "BP%"]].copy()


def _attack_metrics_by_ctx_group(
    events_df: pd.DataFrame,
    lineup_ctx_df: pd.DataFrame,
    team_name: str,
    group_cols: list[str],
) -> pd.DataFrame:
    cols = group_cols + ["Atak T", "A%", "Atak E%"]
    if events_df is None or events_df.empty or lineup_ctx_df is None or lineup_ctx_df.empty:
        return pd.DataFrame(columns=cols)

    d = events_df.copy()
    for c in ["match_id", "exchange_id", "team_symbol", "team_name", "skill", "effect"]:
        if c not in d.columns:
            d[c] = pd.NA
    d["match_id"] = d["match_id"].astype(str).str.strip()
    d["exchange_id"] = d["exchange_id"].astype(str).str.strip()
    d["team_symbol"] = d["team_symbol"].astype(str).str.strip()
    d["team_name"] = d["team_name"].map(normalize_team_name).astype(str).str.strip()
    d["skill"] = d["skill"].astype(str).str.strip().str.upper()
    d["effect"] = d["effect"].astype(str).str.strip()
    d = d[(d["team_name"] == str(team_name).strip()) & (d["skill"] == "A")].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    base = lineup_ctx_df[["match_id", "exchange_id", "team_symbol"] + [c for c in group_cols if c in lineup_ctx_df.columns]].drop_duplicates(
        ["match_id", "exchange_id", "team_symbol"], keep="last"
    )
    att = d.merge(base, on=["match_id", "exchange_id", "team_symbol"], how="inner")
    if att.empty:
        return pd.DataFrame(columns=cols)
    agg = _agg_attack_effects(att, group_cols)
    if agg.empty:
        return pd.DataFrame(columns=cols)
    agg = agg.rename(columns={"attempts": "Atak T", "skut_pct": "A%", "eff_pct": "Atak E%"})
    return agg[cols].copy()


def _serve_metrics_by_ctx_group(
    events_df: pd.DataFrame,
    lineup_ctx_df: pd.DataFrame,
    team_name: str,
    group_cols: list[str],
) -> pd.DataFrame:
    cols = group_cols + ["Serwis T", "Ace%", "Err%", "Srv Eff%"]
    if events_df is None or events_df.empty or lineup_ctx_df is None or lineup_ctx_df.empty:
        return pd.DataFrame(columns=cols)

    d = events_df.copy()
    for c in ["match_id", "exchange_id", "team_symbol", "team_name", "skill", "effect"]:
        if c not in d.columns:
            d[c] = pd.NA
    d["match_id"] = d["match_id"].astype(str).str.strip()
    d["exchange_id"] = d["exchange_id"].astype(str).str.strip()
    d["team_symbol"] = d["team_symbol"].astype(str).str.strip()
    d["team_name"] = d["team_name"].map(normalize_team_name).astype(str).str.strip()
    d["skill"] = d["skill"].astype(str).str.strip().str.upper()
    d["effect"] = d["effect"].astype(str).str.strip()
    d = d[(d["team_name"] == str(team_name).strip()) & (d["skill"] == "S")].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    base = lineup_ctx_df[["match_id", "exchange_id", "team_symbol"] + [c for c in group_cols if c in lineup_ctx_df.columns]].drop_duplicates(
        ["match_id", "exchange_id", "team_symbol"], keep="last"
    )
    srv = d.merge(base, on=["match_id", "exchange_id", "team_symbol"], how="inner")
    if srv.empty:
        return pd.DataFrame(columns=cols)

    agg = (
        srv.groupby(group_cols, observed=True)
        .agg(
            serves=("effect", "size"),
            aces=("effect", lambda s: int((s.astype(str).str.strip() == "#").sum())),
            errs=("effect", lambda s: int((s.astype(str).str.strip() == "=").sum())),
        )
        .reset_index()
    )
    agg["Ace%"] = np.where(agg["serves"] > 0, (100.0 * agg["aces"] / agg["serves"]).round(1), np.nan)
    agg["Err%"] = np.where(agg["serves"] > 0, (100.0 * agg["errs"] / agg["serves"]).round(1), np.nan)
    agg["Srv Eff%"] = (
        pd.to_numeric(agg["Ace%"], errors="coerce") - pd.to_numeric(agg["Err%"], errors="coerce")
    ).round(1)
    agg = agg.rename(columns={"serves": "Serwis T"})
    return agg[cols].copy()


def _reception_metrics_by_ctx_group(
    events_df: pd.DataFrame,
    lineup_ctx_df: pd.DataFrame,
    team_name: str,
    group_cols: list[str],
) -> pd.DataFrame:
    cols = group_cols + ["Rec. T", "Rec. +/#%", "Rec. #%", "Rec. =%"]
    if events_df is None or events_df.empty or lineup_ctx_df is None or lineup_ctx_df.empty:
        return pd.DataFrame(columns=cols)

    d = events_df.copy()
    for c in ["match_id", "exchange_id", "team_symbol", "team_name", "skill", "effect"]:
        if c not in d.columns:
            d[c] = pd.NA
    d["match_id"] = d["match_id"].astype(str).str.strip()
    d["exchange_id"] = d["exchange_id"].astype(str).str.strip()
    d["team_symbol"] = d["team_symbol"].astype(str).str.strip()
    d["team_name"] = d["team_name"].map(normalize_team_name).astype(str).str.strip()
    d["skill"] = d["skill"].astype(str).str.strip().str.upper()
    d["effect"] = d["effect"].astype(str).str.strip()
    d = d[(d["team_name"] == str(team_name).strip()) & (d["skill"] == "R")].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    base = lineup_ctx_df[["match_id", "exchange_id", "team_symbol"] + [c for c in group_cols if c in lineup_ctx_df.columns]].drop_duplicates(
        ["match_id", "exchange_id", "team_symbol"], keep="last"
    )
    rx = d.merge(base, on=["match_id", "exchange_id", "team_symbol"], how="inner")
    if rx.empty:
        return pd.DataFrame(columns=cols)

    agg = (
        rx.groupby(group_cols, observed=True)
        .agg(
            rec_t=("effect", "size"),
            rec_pos=("effect", lambda s: int(s.astype(str).str.strip().isin(["#", "+"]).sum())),
            rec_exc=("effect", lambda s: int((s.astype(str).str.strip() == "#").sum())),
            rec_err=("effect", lambda s: int((s.astype(str).str.strip() == "=").sum())),
        )
        .reset_index()
    )
    agg["Rec. +/#%"] = np.where(agg["rec_t"] > 0, (100.0 * agg["rec_pos"] / agg["rec_t"]).round(1), np.nan)
    agg["Rec. #%"] = np.where(agg["rec_t"] > 0, (100.0 * agg["rec_exc"] / agg["rec_t"]).round(1), np.nan)
    agg["Rec. =%"] = np.where(agg["rec_t"] > 0, (100.0 * agg["rec_err"] / agg["rec_t"]).round(1), np.nan)
    agg = agg.rename(columns={"rec_t": "Rec. T"})
    return agg[cols].copy()


def _lineup_nr100_bar_figure(df: pd.DataFrame, by_rotation: bool = False):
    if df is None or df.empty or "NR100" not in df.columns:
        return None
    d = df.copy()
    d["NR100"] = pd.to_numeric(d["NR100"], errors="coerce")
    d = d[pd.notna(d["NR100"])].copy()
    if d.empty:
        return None
    d["Label"] = d["Szostka"].astype(str)
    if bool(by_rotation) and "Rotacja" in d.columns:
        d["Label"] = d["Rotacja"].astype(str) + " | " + d["Label"].astype(str)
    d = d.sort_values("NR100", ascending=False, kind="mergesort")
    if len(d) > 12:
        d = pd.concat([d.head(6), d.tail(6)], ignore_index=True).drop_duplicates("Label", keep="first")
        d = d.sort_values("NR100", ascending=True, kind="mergesort")
    else:
        d = d.sort_values("NR100", ascending=True, kind="mergesort")

    import matplotlib.pyplot as plt

    fig_h = max(3.2, 0.45 * len(d) + 1.2)
    fig, ax = plt.subplots(figsize=(9.2, fig_h))
    vals = pd.to_numeric(d["NR100"], errors="coerce").fillna(0.0).tolist()
    colors = ["#15803d" if v >= 0 else "#b91c1c" for v in vals]
    bars = ax.barh(d["Label"].tolist(), vals, color=colors, alpha=0.95)
    ax.axvline(0, color="#cbd5e1", linewidth=1.0, alpha=0.85)
    ax.set_xlabel("NR100")
    ax.set_ylabel("")
    ax.set_facecolor("none")
    fig.patch.set_alpha(0)
    ax.grid(axis="x", color="#475569", alpha=0.18, linewidth=0.8)
    ax.tick_params(colors="#e5e7eb", labelsize=9)
    ax.xaxis.label.set_color("#e5e7eb")
    for spine in ax.spines.values():
        spine.set_visible(False)
    max_abs = max(abs(v) for v in vals) if vals else 1.0
    x_pad = max(1.5, max_abs * 0.03)
    for bar, val in zip(bars, vals):
        x = bar.get_width()
        y = bar.get_y() + bar.get_height() / 2.0
        if val >= 0:
            ax.text(x + x_pad, y, f"{val:.1f}", va="center", ha="left", color="#f8fafc", fontsize=9, fontweight="600")
        else:
            ax.text(x - x_pad, y, f"{val:.1f}", va="center", ha="right", color="#f8fafc", fontsize=9, fontweight="600")
    fig.tight_layout()
    return fig


def lineup_plus_minus_table(
    lineup_ctx_df: pd.DataFrame,
    events_df: pd.DataFrame,
    team_name: str,
    min_rallies: int = 30,
    by_rotation: bool = False,
) -> pd.DataFrame:
    cols = ["Szostka", "Wymiany", "Pkt+", "Pkt-", "Net", "NR100", "SO N", "SO%", "BP N", "BP%", "Atak T", "A%", "Atak E%"]
    if by_rotation:
        cols = ["Szostka", "Rotacja"] + cols[1:]
    if lineup_ctx_df is None or lineup_ctx_df.empty:
        return pd.DataFrame(columns=cols)
    ctx = lineup_ctx_df.copy()
    ctx["team_name"] = ctx["team_name"].map(normalize_team_name).astype(str).str.strip()
    ctx = ctx[(ctx["team_name"] == str(team_name).strip()) & (ctx["lineup_key"].astype(str).str.strip() != "")].copy()
    if ctx.empty:
        return pd.DataFrame(columns=cols)

    group_cols = ["lineup_key", "lineup_json"]
    if by_rotation:
        ctx["rotation"] = pd.to_numeric(ctx["rotation"], errors="coerce").round().astype("Int64")
        ctx = ctx[ctx["rotation"].notna()].copy()
        group_cols.append("rotation")
    out = _plus_minus_summary_from_ctx(ctx, group_cols)
    if out.empty:
        return pd.DataFrame(columns=cols)
    att = _attack_metrics_by_ctx_group(events_df, ctx, team_name, group_cols)
    out = out.merge(att, on=group_cols, how="left")
    out["Szostka"] = out["lineup_json"].map(_lineup_label_from_json)
    if by_rotation:
        out["Rotacja"] = pd.to_numeric(out["rotation"], errors="coerce").map(lambda x: f"P{int(x)}" if pd.notna(x) else "P?")
    out = out[pd.to_numeric(out["Wymiany"], errors="coerce").fillna(0) >= int(max(1, min_rallies))].copy()
    out = out.sort_values(["NR100", "Net", "Wymiany", "Szostka"], ascending=[False, False, False, True], kind="mergesort")
    return out[cols].reset_index(drop=True)


def _lineup_has_player(lineup_json: object, player_name: object) -> bool:
    target = normalize_player_name_value(player_name)
    if not target:
        return False
    return any(normalize_player_name_value(m.get("name")) == target for m in _parse_lineup_json_text(lineup_json))


def lineup_on_off_table(
    lineup_ctx_df: pd.DataFrame,
    events_df: pd.DataFrame,
    team_name: str,
    player_name: str,
) -> pd.DataFrame:
    cols = [
        "Split",
        "Wymiany",
        "Pkt+",
        "Pkt-",
        "Net",
        "NR100",
        "SO N",
        "SO%",
        "BP N",
        "BP%",
        "Atak T",
        "A%",
        "Atak E%",
        "Serwis T",
        "Srv Eff%",
        "Rec. T",
        "Rec. +/#%",
    ]
    if lineup_ctx_df is None or lineup_ctx_df.empty or not str(player_name).strip():
        return pd.DataFrame(columns=cols)
    ctx = lineup_ctx_df.copy()
    ctx["team_name"] = ctx["team_name"].map(normalize_team_name).astype(str).str.strip()
    ctx = ctx[(ctx["team_name"] == str(team_name).strip()) & (ctx["lineup_key"].astype(str).str.strip() != "")].copy()
    if ctx.empty:
        return pd.DataFrame(columns=cols)
    ctx["Split"] = np.where(
        ctx["lineup_json"].map(lambda x: _lineup_has_player(x, player_name)),
        "ON",
        "OFF",
    )
    out = _plus_minus_summary_from_ctx(ctx, ["Split"])
    att = _attack_metrics_by_ctx_group(events_df, ctx, team_name, ["Split"])
    srv = _serve_metrics_by_ctx_group(events_df, ctx, team_name, ["Split"])
    rx = _reception_metrics_by_ctx_group(events_df, ctx, team_name, ["Split"])
    out = out.merge(att, on=["Split"], how="left")
    out = out.merge(srv, on=["Split"], how="left")
    out = out.merge(rx, on=["Split"], how="left")
    order = pd.Categorical(out["Split"], categories=["ON", "OFF"], ordered=True)
    out = out.assign(_ord=order).sort_values(["_ord"], kind="mergesort").drop(columns=["_ord"], errors="ignore")
    return out[cols].reset_index(drop=True)


def lineup_pairings_table(
    lineup_ctx_df: pd.DataFrame,
    member_rows_df: pd.DataFrame,
    pos_a: str,
    pos_b: str,
    min_rallies: int = 30,
    by_rotation: bool = False,
) -> pd.DataFrame:
    cols = ["Para", "Pozycje", "Wymiany", "Pkt+", "Pkt-", "Net", "NR100", "SO N", "SO%", "BP N", "BP%"]
    if by_rotation:
        cols = ["Para", "Pozycje", "Rotacja"] + cols[2:]
    if lineup_ctx_df is None or lineup_ctx_df.empty or member_rows_df is None or member_rows_df.empty:
        return pd.DataFrame(columns=cols)
    mm = member_rows_df.copy()
    mm["player_name"] = mm["player_name"].map(normalize_player_name_value).astype(str).str.strip()
    mm["player_position"] = mm["player_position"].map(_normalize_position)
    mm = mm[(mm["player_name"] != "") & (mm["lineup_key"].astype(str).str.strip() != "")].copy()
    if mm.empty:
        return pd.DataFrame(columns=cols)

    a = mm.rename(
        columns={
            "player_number": "player_number_a",
            "player_name": "player_name_a",
            "player_position": "player_position_a",
        }
    )
    b = mm.rename(
        columns={
            "player_number": "player_number_b",
            "player_name": "player_name_b",
            "player_position": "player_position_b",
        }
    )
    key_cols = ["match_id", "exchange_id", "team_symbol", "team_name", "opponent", "set_number", "rotation", "lineup_key"]
    pair = a.merge(b, on=key_cols, how="inner")
    pair = pair[pair["player_name_a"].astype(str) != pair["player_name_b"].astype(str)].copy()
    if str(pos_a).strip():
        pair = pair[pair["player_position_a"].astype(str) == str(pos_a).strip()].copy()
    if str(pos_b).strip():
        pair = pair[pair["player_position_b"].astype(str) == str(pos_b).strip()].copy()
    if pair.empty:
        return pd.DataFrame(columns=cols)

    if str(pos_a).strip() == str(pos_b).strip():
        ord_a = pair["player_name_a"].astype(str) + "|" + pair["player_number_a"].astype(str)
        ord_b = pair["player_name_b"].astype(str) + "|" + pair["player_number_b"].astype(str)
        pair = pair[ord_a < ord_b].copy()

    if pair.empty:
        return pd.DataFrame(columns=cols)

    pair["Para"] = pair.apply(
        lambda r: f"{str(r['player_name_a']).split()[-1]} + {str(r['player_name_b']).split()[-1]}",
        axis=1,
    )
    pair["Pozycje"] = pair.apply(
        lambda r: f"{_position_short_label(r['player_position_a'])}+{_position_short_label(r['player_position_b'])}",
        axis=1,
    )
    pair = pair.drop_duplicates(["match_id", "exchange_id", "team_symbol", "Para", "Pozycje"], keep="first")

    ctx_base = lineup_ctx_df[
        ["match_id", "exchange_id", "team_symbol", "rotation", "winner_symbol", "so_n", "so_wins", "bp_n", "bp_wins"]
    ].drop_duplicates(["match_id", "exchange_id", "team_symbol"], keep="last")
    pair = pair.merge(ctx_base, on=["match_id", "exchange_id", "team_symbol", "rotation"], how="left")
    group_cols = ["Para", "Pozycje"]
    if by_rotation:
        pair["rotation"] = pd.to_numeric(pair["rotation"], errors="coerce").round().astype("Int64")
        pair = pair[pair["rotation"].notna()].copy()
        group_cols.append("rotation")
    out = _plus_minus_summary_from_ctx(pair, group_cols)
    if by_rotation and not out.empty:
        out["Rotacja"] = pd.to_numeric(out["rotation"], errors="coerce").map(lambda x: f"P{int(x)}" if pd.notna(x) else "P?")
    out = out[pd.to_numeric(out["Wymiany"], errors="coerce").fillna(0) >= int(max(1, min_rallies))].copy()
    sort_cols = ["NR100", "Net", "Wymiany", "Para"]
    if by_rotation:
        sort_cols.append("Rotacja")
    out = out.sort_values(sort_cols, ascending=[False, False, False, True] + ([True] if by_rotation else []), kind="mergesort")
    return out[cols].reset_index(drop=True)


def lineup_double_sub_tables(
    lineup_ctx_df: pd.DataFrame,
    member_rows_df: pd.DataFrame,
    min_rallies: int = 10,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    sum_cols = ["Setter", "OPP", "Segmenty", "Wymiany", "Pkt+", "Pkt-", "Net", "NR100", "SO N", "SO%", "BP N", "BP%"]
    det_cols = ["Data", "Rywal", "Set", "Segment", "Start", "Koniec", "Setter", "OPP", "Wymiany", "Pkt+", "Pkt-", "Net", "NR100", "SO%", "BP%"]
    if lineup_ctx_df is None or lineup_ctx_df.empty or member_rows_df is None or member_rows_df.empty:
        return pd.DataFrame(columns=sum_cols), pd.DataFrame(columns=det_cols)

    ctx = lineup_ctx_df.copy()
    ctx["set_number"] = pd.to_numeric(ctx["set_number"], errors="coerce")
    ctx["order_idx"] = pd.to_numeric(ctx["order_idx"], errors="coerce")
    ctx = ctx[ctx["set_number"].notna()].copy()
    if ctx.empty:
        return pd.DataFrame(columns=sum_cols), pd.DataFrame(columns=det_cols)

    members = member_rows_df.copy()
    members["set_number"] = pd.to_numeric(members["set_number"], errors="coerce")
    members["player_position"] = members["player_position"].map(_normalize_position)
    members["player_name"] = members["player_name"].map(normalize_player_name_value).astype(str).str.strip()
    members = members[members["set_number"].notna() & (members["player_name"] != "")].copy()
    if members.empty:
        return pd.DataFrame(columns=sum_cols), pd.DataFrame(columns=det_cols)

    first_ex = (
        ctx.sort_values(["match_id", "set_number", "order_idx", "exchange_id"], kind="mergesort")
        .drop_duplicates(["match_id", "set_number"], keep="first")
        [["match_id", "set_number", "exchange_id"]]
        .copy()
    )
    starters = members.merge(first_ex, on=["match_id", "set_number", "exchange_id"], how="inner")
    starter_setter = (
        starters[starters["player_position"].astype(str) == "rozgrywajacy"]
        .sort_values(["match_id", "set_number", "player_name"], kind="mergesort")
        .drop_duplicates(["match_id", "set_number"], keep="first")
        [["match_id", "set_number", "player_name"]]
        .rename(columns={"player_name": "starter_setter"})
    )
    starter_opp = (
        starters[starters["player_position"].astype(str) == "atakujacy"]
        .sort_values(["match_id", "set_number", "player_name"], kind="mergesort")
        .drop_duplicates(["match_id", "set_number"], keep="first")
        [["match_id", "set_number", "player_name"]]
        .rename(columns={"player_name": "starter_opp"})
    )

    cur_setter = (
        members[members["player_position"].astype(str) == "rozgrywajacy"]
        .sort_values(["match_id", "set_number", "exchange_id", "player_name"], kind="mergesort")
        .drop_duplicates(["match_id", "set_number", "exchange_id"], keep="first")
        [["match_id", "set_number", "exchange_id", "player_name"]]
        .rename(columns={"player_name": "current_setter"})
    )
    cur_opp = (
        members[members["player_position"].astype(str) == "atakujacy"]
        .sort_values(["match_id", "set_number", "exchange_id", "player_name"], kind="mergesort")
        .drop_duplicates(["match_id", "set_number", "exchange_id"], keep="first")
        [["match_id", "set_number", "exchange_id", "player_name"]]
        .rename(columns={"player_name": "current_opp"})
    )

    active = (
        ctx[["match_id", "match_date", "opponent", "exchange_id", "set_number", "order_idx", "team_symbol", "winner_symbol", "so_n", "so_wins", "bp_n", "bp_wins", "team_score_before", "opp_score_before"]]
        .drop_duplicates(["match_id", "exchange_id", "team_symbol"], keep="last")
        .merge(cur_setter, on=["match_id", "set_number", "exchange_id"], how="left")
        .merge(cur_opp, on=["match_id", "set_number", "exchange_id"], how="left")
        .merge(starter_setter, on=["match_id", "set_number"], how="left")
        .merge(starter_opp, on=["match_id", "set_number"], how="left")
    )
    active = active[
        active["current_setter"].astype(str).str.strip().ne("")
        & active["current_opp"].astype(str).str.strip().ne("")
        & active["starter_setter"].astype(str).str.strip().ne("")
        & active["starter_opp"].astype(str).str.strip().ne("")
    ].copy()
    active = active[
        (active["current_setter"].astype(str) != active["starter_setter"].astype(str))
        & (active["current_opp"].astype(str) != active["starter_opp"].astype(str))
    ].copy()
    if active.empty:
        return pd.DataFrame(columns=sum_cols), pd.DataFrame(columns=det_cols)

    all_ctx = (
        ctx[["match_id", "match_date", "opponent", "exchange_id", "set_number", "order_idx", "team_symbol", "winner_symbol", "so_n", "so_wins", "bp_n", "bp_wins", "team_score_before", "opp_score_before"]]
        .drop_duplicates(["match_id", "exchange_id", "team_symbol"], keep="last")
        .merge(cur_setter, on=["match_id", "set_number", "exchange_id"], how="left")
        .merge(cur_opp, on=["match_id", "set_number", "exchange_id"], how="left")
        .merge(starter_setter, on=["match_id", "set_number"], how="left")
        .merge(starter_opp, on=["match_id", "set_number"], how="left")
    )
    all_ctx["current_setter"] = all_ctx["current_setter"].fillna("").astype(str).str.strip()
    all_ctx["current_opp"] = all_ctx["current_opp"].fillna("").astype(str).str.strip()
    all_ctx["starter_setter"] = all_ctx["starter_setter"].fillna("").astype(str).str.strip()
    all_ctx["starter_opp"] = all_ctx["starter_opp"].fillna("").astype(str).str.strip()
    all_ctx["is_active"] = (
        all_ctx["current_setter"].ne("")
        & all_ctx["current_opp"].ne("")
        & all_ctx["starter_setter"].ne("")
        & all_ctx["starter_opp"].ne("")
        & all_ctx["current_setter"].ne(all_ctx["starter_setter"])
        & all_ctx["current_opp"].ne(all_ctx["starter_opp"])
    )
    all_ctx["Setter"] = all_ctx["current_setter"]
    all_ctx["OPP"] = all_ctx["current_opp"]
    all_ctx["duo_key"] = all_ctx["Setter"] + "||" + all_ctx["OPP"]
    all_ctx["order_idx"] = pd.to_numeric(all_ctx["order_idx"], errors="coerce")
    all_ctx = all_ctx.sort_values(["match_id", "set_number", "order_idx", "exchange_id"], kind="mergesort")
    prev_active = (
        all_ctx.groupby(["match_id", "set_number"], observed=True)["is_active"]
        .shift(1)
        .astype("boolean")
        .fillna(False)
        .astype(bool)
    )
    prev_duo = all_ctx.groupby(["match_id", "set_number"], observed=True)["duo_key"].shift(1).fillna("")
    seg_start = all_ctx["is_active"] & ((~prev_active.astype(bool)) | (all_ctx["duo_key"] != prev_duo))
    all_ctx["segment_no"] = seg_start.groupby([all_ctx["match_id"], all_ctx["set_number"]]).cumsum().astype("Int64")
    active = all_ctx[all_ctx["is_active"]].copy()
    if active.empty:
        return pd.DataFrame(columns=sum_cols), pd.DataFrame(columns=det_cols)
    active["segment_token"] = (
        active["match_id"].astype(str)
        + "|"
        + active["set_number"].astype("Int64").astype(str)
        + "|"
        + active["segment_no"].astype("Int64").astype(str)
    )
    active["team_score_before"] = pd.to_numeric(active["team_score_before"], errors="coerce")
    active["opp_score_before"] = pd.to_numeric(active["opp_score_before"], errors="coerce")
    is_win = (active["winner_symbol"].astype(str).str.strip() == active["team_symbol"].astype(str).str.strip()).astype(int)
    active["team_score_after"] = active["team_score_before"] + is_win
    active["opp_score_after"] = active["opp_score_before"] + (1 - is_win)

    summ = _plus_minus_summary_from_ctx(active, ["Setter", "OPP"])
    seg_counts = active.groupby(["Setter", "OPP"], observed=True)["segment_token"].nunique().rename("Segmenty").reset_index()
    summ = summ.merge(seg_counts, on=["Setter", "OPP"], how="left")
    summ["Segmenty"] = pd.to_numeric(summ["Segmenty"], errors="coerce").fillna(0).round(0).astype(int)
    summ = summ[pd.to_numeric(summ["Wymiany"], errors="coerce").fillna(0) >= int(max(1, min_rallies))].copy()
    summ = summ.sort_values(["NR100", "Net", "Wymiany", "Segmenty", "Setter", "OPP"], ascending=[False, False, False, False, True, True], kind="mergesort")
    if summ.empty:
        return pd.DataFrame(columns=sum_cols), pd.DataFrame(columns=det_cols)

    det = _plus_minus_summary_from_ctx(active, ["match_date", "opponent", "set_number", "segment_no", "Setter", "OPP"])
    seg_meta = (
        active.groupby(["match_date", "opponent", "set_number", "segment_no", "Setter", "OPP"], observed=True)
        .agg(
            start_team=("team_score_before", "first"),
            start_opp=("opp_score_before", "first"),
            end_team=("team_score_after", "last"),
            end_opp=("opp_score_after", "last"),
        )
        .reset_index()
    )
    det = det.merge(seg_meta, on=["match_date", "opponent", "set_number", "segment_no", "Setter", "OPP"], how="left")
    det["Start"] = (
        pd.to_numeric(det["start_team"], errors="coerce").fillna(0).round(0).astype(int).astype(str)
        + ":"
        + pd.to_numeric(det["start_opp"], errors="coerce").fillna(0).round(0).astype(int).astype(str)
    )
    det["Koniec"] = (
        pd.to_numeric(det["end_team"], errors="coerce").fillna(0).round(0).astype(int).astype(str)
        + ":"
        + pd.to_numeric(det["end_opp"], errors="coerce").fillna(0).round(0).astype(int).astype(str)
    )
    det = det.rename(columns={"match_date": "Data", "opponent": "Rywal", "set_number": "Set", "segment_no": "Segment"})
    det = det[pd.to_numeric(det["Wymiany"], errors="coerce").fillna(0) >= int(max(1, min_rallies))].copy()
    det = det.sort_values(["Data", "Set", "Segment"], ascending=[False, True, True], kind="mergesort")
    return summ[sum_cols].reset_index(drop=True), det[det_cols].reset_index(drop=True)


def build_lineup_profiler_bundle(events_scope: pd.DataFrame, team_name: str) -> dict[str, object]:
    ctx_df = build_team_lineup_exchange_context(events_scope)
    ctx_df["team_name"] = ctx_df["team_name"].map(normalize_team_name).astype(str).str.strip()
    ctx_df = ctx_df[ctx_df["team_name"] == str(team_name).strip()].copy()
    member_df = build_lineup_member_rows(ctx_df)
    player_options = sorted([x for x in member_df["player_name"].dropna().astype(str).unique().tolist() if str(x).strip()])
    position_options = [p for p in ROLE_ORDER if p in set(member_df["player_position"].astype(str).tolist())]
    return {
        "ctx_df": ctx_df,
        "member_df": member_df,
        "player_options": player_options,
        "position_options": position_options,
    }


def get_lineup_profiler_bundle(
    analysis_scope_key: tuple[object, ...],
    events_scope: pd.DataFrame,
    team_name: str,
) -> dict[str, object]:
    cache_key = (
        int(LINEUP_PROFILER_CACHE_SCHEMA_VERSION),
        tuple(analysis_scope_key),
        str(team_name).strip(),
    )
    cache = st.session_state.get("_lineup_profiler_cache")
    if not isinstance(cache, dict):
        cache = {}
    bundle = cache.get(cache_key)
    if bundle is not None:
        return bundle
    bundle = build_lineup_profiler_bundle(events_scope, team_name=team_name)
    cache[cache_key] = bundle
    while len(cache) > 18:
        try:
            cache.pop(next(iter(cache)))
        except Exception:
            break
    st.session_state["_lineup_profiler_cache"] = cache
    return bundle


def player_position_context_table(
    player_metrics: pd.DataFrame,
    team_name: str,
    player_name: str,
    min_attack_t: int = 10,
    min_rx_t: int = 10,
    min_serve_t: int = 10,
    min_block_t: int = 5,
) -> pd.DataFrame:
    cols = ["metric", "player_value", "position_avg", "delta_pp", "percentile"]
    if player_metrics is None or player_metrics.empty:
        return pd.DataFrame(columns=cols)

    pm = player_metrics.copy()
    pm["team_name"] = pm["team_name"].astype(str).str.strip()
    pm["player_fullname"] = pm["player_fullname"].map(normalize_player_name_value).astype(str).str.strip()
    pm["player_position"] = pm["player_position"].astype(str).str.strip()
    row = pm[
        (pm["team_name"] == str(team_name).strip())
        & (pm["player_fullname"] == str(player_name).strip())
    ].head(1)
    if row.empty:
        return pd.DataFrame(columns=cols)
    row = row.iloc[0]
    pos = str(row.get("player_position", "") or "").strip()
    if not pos:
        return pd.DataFrame(columns=cols)
    peers = pm[pm["player_position"].astype(str) == pos].copy()
    if peers.empty:
        return pd.DataFrame(columns=cols)

    def _percentile(src: pd.Series, value: float) -> float | None:
        vals = pd.to_numeric(src, errors="coerce").dropna()
        if vals.empty or not np.isfinite(value):
            return np.nan
        return round(100.0 * float((vals <= value).mean()), 0)

    rows: list[dict[str, object]] = []
    specs = [
        ("Atak Skut%", "attack_kill_pct", "attack_kill", "attack_t", max(1, int(min_attack_t))),
        ("Atak Eff%", "attack_eff_pct", None, None, max(1, int(min_attack_t))),
        ("Serwis Ace%", "serve_ace_pct", "serve_ace", "serve_t", max(1, int(min_serve_t))),
        ("Przyjecie +/#%", "rx_pos_pct", "rx_pos", "rx_t", max(1, int(min_rx_t))),
        ("Blok Pkt%", "block_point_pct", "block_point", "block_t", max(1, int(min_block_t))),
    ]
    for label, value_col, num_col, den_col, min_den in specs:
        val = pd.to_numeric(row.get(value_col), errors="coerce")
        if pd.isna(val):
            continue
        peer_src = peers.copy()
        if den_col and den_col in peer_src.columns:
            peer_src = peer_src[pd.to_numeric(peer_src[den_col], errors="coerce").fillna(0) >= int(min_den)].copy()
        if peer_src.empty:
            continue
        avg = np.nan
        if num_col and den_col and num_col in peer_src.columns and den_col in peer_src.columns:
            den = pd.to_numeric(peer_src[den_col], errors="coerce").fillna(0).sum()
            num = pd.to_numeric(peer_src[num_col], errors="coerce").fillna(0).sum()
            if float(den) > 0:
                avg = round(100.0 * float(num) / float(den), 1)
        elif value_col == "attack_eff_pct":
            den = pd.to_numeric(peer_src["attack_t"], errors="coerce").fillna(0).sum()
            num = (
                pd.to_numeric(peer_src["attack_kill"], errors="coerce").fillna(0).sum()
                - pd.to_numeric(peer_src["attack_err"], errors="coerce").fillna(0).sum()
                - pd.to_numeric(peer_src["attack_block"], errors="coerce").fillna(0).sum()
            )
            if float(den) > 0:
                avg = round(100.0 * float(num) / float(den), 1)
        if pd.isna(avg):
            continue
        rows.append(
            {
                "metric": label,
                "player_value": round(float(val), 1),
                "position_avg": avg,
                "delta_pp": round(float(val) - float(avg), 1),
                "percentile": _percentile(peer_src[value_col], float(val)),
            }
        )
    return pd.DataFrame(rows, columns=cols)


def _attack_family_from_combo_zone(combination: object, attack_zone: object) -> str:
    combo = str(combination or "").strip().upper()
    zone = pd.to_numeric(attack_zone, errors="coerce")
    quick_tokens = {"X5", "X6", "X8", "XP", "XB"}
    mb_tokens = {"XC", "X1", "X2", "X7"}
    if combo in quick_tokens:
        return "QUICK"
    if combo in mb_tokens:
        return "MB"
    if combo.startswith("V") and pd.notna(zone) and int(zone) in {2, 3, 4}:
        return "HIGH"
    return "INNE"


def _share_pct(mask: pd.Series, total: int) -> float | None:
    if int(total) <= 0:
        return np.nan
    return round(100.0 * float(mask.sum()) / float(total), 1)


def player_middle_block_tables(
    events_df: pd.DataFrame,
    team_name: str,
    player_name: str,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    summary_cols = ["Rodzaj", "TOT", "B#", "B+", "B="]
    matrix_cols = [
        "Rodzaj",
        "4 B#",
        "4 B+",
        "4 B=",
        "3 B#",
        "3 B+",
        "3 B=",
        "2 B#",
        "2 B+",
        "2 B=",
    ]
    detail_cols = ["Rodzina", "Strefa", "Kombinacja rywala", "TOT", "B#", "B+", "B="]
    if events_df is None or events_df.empty:
        return (
            pd.DataFrame(columns=summary_cols),
            pd.DataFrame(columns=matrix_cols),
            pd.DataFrame(columns=detail_cols),
        )

    d = events_df.copy()
    need = [
        "match_id",
        "exchange_id",
        "team_symbol",
        "team_name",
        "player_fullname",
        "skill",
        "effect",
        "start_zone",
        "play_in_exchange",
        "_rowid",
        "combination",
    ]
    for c in need:
        if c not in d.columns:
            d[c] = pd.NA
    d["match_id"] = d["match_id"].astype(str)
    d["exchange_id"] = d["exchange_id"].astype(str)
    d["team_symbol"] = d["team_symbol"].astype(str)
    d["team_name"] = d["team_name"].astype(str).str.strip()
    d["player_fullname"] = d["player_fullname"].map(normalize_player_name_value).astype(str).str.strip()
    d["skill"] = d["skill"].astype(str).str.strip().str.upper()
    d["effect"] = d["effect"].astype(str).str.strip()
    d["start_zone"] = pd.to_numeric(d["start_zone"], errors="coerce")
    d["play_in_exchange"] = pd.to_numeric(d["play_in_exchange"], errors="coerce").fillna(0)
    d["_rowid"] = pd.to_numeric(d["_rowid"], errors="coerce")
    d["_ord"] = np.where(d["_rowid"].notna(), d["_rowid"], np.arange(len(d), dtype=float))
    d = d[(d["match_id"].str.strip() != "") & (d["exchange_id"].str.strip() != "")].copy()
    if d.empty:
        return (
            pd.DataFrame(columns=summary_cols),
            pd.DataFrame(columns=matrix_cols),
            pd.DataFrame(columns=detail_cols),
        )

    blocks = d[
        (d["team_name"] == str(team_name).strip())
        & (d["player_fullname"] == str(player_name).strip())
        & (d["skill"] == "B")
    ].copy()
    if blocks.empty:
        return (
            pd.DataFrame(columns=summary_cols),
            pd.DataFrame(columns=matrix_cols),
            pd.DataFrame(columns=detail_cols),
        )
    blocks = blocks.reset_index(drop=True)
    blocks["block_id"] = np.arange(len(blocks), dtype=int)

    opp_attacks = ensure_combo_columns(d[d["skill"] == "A"].copy())
    if opp_attacks.empty:
        return (
            pd.DataFrame(columns=summary_cols),
            pd.DataFrame(columns=matrix_cols),
            pd.DataFrame(columns=detail_cols),
        )
    opp_attacks["combination"] = opp_attacks["combination"].astype(str).str.strip().str.upper()

    link = blocks[
        ["block_id", "match_id", "exchange_id", "team_symbol", "effect", "_ord", "play_in_exchange"]
    ].merge(
        opp_attacks[
            [
                "match_id",
                "exchange_id",
                "team_symbol",
                "start_zone",
                "combination",
                "_ord",
                "play_in_exchange",
            ]
        ],
        on=["match_id", "exchange_id"],
        how="left",
        suffixes=("_blk", "_att"),
    )
    link = link[
        (link["team_symbol_blk"].astype(str) != link["team_symbol_att"].astype(str))
        & (
            (link["_ord_att"] < link["_ord_blk"])
            | (
                (link["_ord_att"] == link["_ord_blk"])
                & (link["play_in_exchange_att"] < link["play_in_exchange_blk"])
            )
        )
    ].copy()
    if link.empty:
        return (
            pd.DataFrame(columns=summary_cols),
            pd.DataFrame(columns=matrix_cols),
            pd.DataFrame(columns=detail_cols),
        )
    link = (
        link.sort_values(["block_id", "_ord_att", "play_in_exchange_att"], kind="mergesort")
        .groupby("block_id", observed=True)
        .tail(1)
        .copy()
    )
    link["attack_zone"] = pd.to_numeric(link["start_zone"], errors="coerce")
    link["family"] = link.apply(lambda r: _attack_family_from_combo_zone(r.get("combination"), r.get("attack_zone")), axis=1)
    link["b_point"] = link["effect"].astype(str) == "#"
    link["b_pos"] = link["effect"].astype(str).isin(["+", "!"])
    link["b_err"] = link["effect"].astype(str) == "="

    def _one(src: pd.DataFrame, label: str) -> dict[str, object]:
        tot = int(len(src))
        return {
            "Rodzaj": label,
            "TOT": tot,
            "B#": _share_pct(src["b_point"], tot),
            "B+": _share_pct(src["b_pos"], tot),
            "B=": _share_pct(src["b_err"], tot),
        }

    summary_rows = [_one(link, "TOT")]
    for fam in ["QUICK", "MB", "HIGH"]:
        one = link[link["family"].astype(str) == fam].copy()
        if not one.empty:
            summary_rows.append(_one(one, fam))
    summary_df = pd.DataFrame(summary_rows, columns=summary_cols)

    matrix_rows: list[dict[str, object]] = []
    for fam_label, fam_src in [
        ("TOT", link),
        ("QUICK", link[link["family"].astype(str) == "QUICK"].copy()),
        ("MB", link[link["family"].astype(str) == "MB"].copy()),
        ("HIGH", link[link["family"].astype(str) == "HIGH"].copy()),
    ]:
        if fam_src.empty:
            continue
        row: dict[str, object] = {"Rodzaj": fam_label}
        for zone in [4, 3, 2]:
            one = fam_src[pd.to_numeric(fam_src["attack_zone"], errors="coerce") == int(zone)].copy()
            tot = int(len(one))
            row[f"{zone} B#"] = _share_pct(one["b_point"], tot)
            row[f"{zone} B+"] = _share_pct(one["b_pos"], tot)
            row[f"{zone} B="] = _share_pct(one["b_err"], tot)
        matrix_rows.append(row)
    matrix_df = pd.DataFrame(matrix_rows, columns=matrix_cols)

    det = (
        link.groupby(["family", "attack_zone", "combination"], observed=True)
        .agg(
            TOT=("effect", "size"),
            b_point=("b_point", "sum"),
            b_pos=("b_pos", "sum"),
            b_err=("b_err", "sum"),
        )
        .reset_index()
    )
    if det.empty:
        detail_df = pd.DataFrame(columns=detail_cols)
    else:
        det["B#"] = np.where(det["TOT"] > 0, (100.0 * det["b_point"] / det["TOT"]).round(1), np.nan)
        det["B+"] = np.where(det["TOT"] > 0, (100.0 * det["b_pos"] / det["TOT"]).round(1), np.nan)
        det["B="] = np.where(det["TOT"] > 0, (100.0 * det["b_err"] / det["TOT"]).round(1), np.nan)
        det["attack_zone"] = pd.to_numeric(det["attack_zone"], errors="coerce").fillna(0).round(0).astype(int)
        detail_df = det.rename(
            columns={
                "family": "Rodzina",
                "attack_zone": "Strefa",
                "combination": "Kombinacja rywala",
            }
        )[detail_cols].sort_values(["TOT", "Rodzina", "Strefa"], ascending=[False, True, False], kind="mergesort").head(18)
    return summary_df, matrix_df, detail_df


def player_reception_zone_table(events_df: pd.DataFrame, team_name: str, player_name: str) -> pd.DataFrame:
    cols = ["Strefa", "TOT", "Rec. +/#", "Rec. #", "Rec. !", "Rec. /", "Rec. ="]
    if events_df is None or events_df.empty:
        return pd.DataFrame(columns=cols)
    d = events_df.copy()
    for c in ["team_name", "player_fullname", "skill", "effect", "start_zone"]:
        if c not in d.columns:
            d[c] = pd.NA
    d["team_name"] = d["team_name"].astype(str).str.strip()
    d["player_fullname"] = d["player_fullname"].map(normalize_player_name_value).astype(str).str.strip()
    d["skill"] = d["skill"].astype(str).str.strip().str.upper()
    d["effect"] = d["effect"].astype(str).str.strip()
    d["start_zone"] = pd.to_numeric(d["start_zone"], errors="coerce")
    d = d[
        (d["team_name"] == str(team_name).strip())
        & (d["player_fullname"] == str(player_name).strip())
        & (d["skill"] == "R")
        & pd.notna(d["start_zone"])
    ].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)
    d["start_zone"] = d["start_zone"].round(0).astype(int)
    rows = []
    for zone in sorted(d["start_zone"].unique().tolist()):
        one = d[d["start_zone"] == int(zone)].copy()
        tot = int(len(one))
        eff = one["effect"].astype(str)
        rows.append(
            {
                "Strefa": int(zone),
                "TOT": tot,
                "Rec. +/#": _share_pct((eff == "#") | (eff == "+"), tot),
                "Rec. #": _share_pct(eff == "#", tot),
                "Rec. !": _share_pct(eff == "!", tot),
                "Rec. /": _share_pct(eff == "/", tot),
                "Rec. =": _share_pct(eff == "=", tot),
            }
        )
    return pd.DataFrame(rows, columns=cols).sort_values("TOT", ascending=False, kind="mergesort").reset_index(drop=True)


def player_sideout_after_own_reception_table(events_df: pd.DataFrame, team_name: str, player_name: str) -> pd.DataFrame:
    cols = ["Bucket", "Rec T", "SO Atak T", "SO Skut%", "SO Eff%", "% ZABLK.", "% BLEDOW"]
    if events_df is None or events_df.empty:
        return pd.DataFrame(columns=cols)
    d = events_df.copy()
    need = ["match_id", "exchange_id", "team_symbol", "team_name", "player_fullname", "skill", "effect", "play_in_exchange", "_rowid", "code", "hit_type"]
    for c in need:
        if c not in d.columns:
            d[c] = pd.NA
    d["match_id"] = d["match_id"].astype(str)
    d["exchange_id"] = d["exchange_id"].astype(str)
    d["team_symbol"] = d["team_symbol"].astype(str)
    d["team_name"] = d["team_name"].astype(str).str.strip()
    d["player_fullname"] = d["player_fullname"].map(normalize_player_name_value).astype(str).str.strip()
    d["skill"] = d["skill"].astype(str).str.strip().str.upper()
    d["effect"] = d["effect"].astype(str).str.strip()
    d["play_in_exchange"] = pd.to_numeric(d["play_in_exchange"], errors="coerce").fillna(0)
    d["_rowid"] = pd.to_numeric(d["_rowid"], errors="coerce")
    d["_ord"] = np.where(d["_rowid"].notna(), d["_rowid"], np.arange(len(d), dtype=float))
    d = d[(d["match_id"].str.strip() != "") & (d["exchange_id"].str.strip() != "")].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    rec = d[
        (d["team_name"] == str(team_name).strip())
        & (d["player_fullname"] == str(player_name).strip())
        & (d["skill"] == "R")
    ].copy()
    if rec.empty:
        return pd.DataFrame(columns=cols)
    rec = rec.reset_index(drop=True)
    rec["rec_id"] = np.arange(len(rec), dtype=int)
    rec["bucket"] = rec["effect"].map(
        {
            "#": "R#",
            "+": "R+",
            "!": "R!",
            "-": "R-",
            "/": "R/",
            "=": "R=",
        }
    ).fillna("INNE")

    attacks = d[
        (d["team_symbol"].isin(rec["team_symbol"].astype(str).unique().tolist()))
        & (d["skill"] == "A")
    ][["match_id", "exchange_id", "team_symbol", "effect", "_ord", "play_in_exchange"]].copy()
    if attacks.empty:
        return pd.DataFrame(columns=cols)

    cand = rec[
        ["rec_id", "match_id", "exchange_id", "team_symbol", "bucket", "_ord", "play_in_exchange"]
    ].merge(
        attacks,
        on=["match_id", "exchange_id", "team_symbol"],
        how="left",
        suffixes=("_rec", "_att"),
    )
    cand = cand[
        (cand["_ord_att"] > cand["_ord_rec"])
        | (
            (cand["_ord_att"] == cand["_ord_rec"])
            & (cand["play_in_exchange_att"] > cand["play_in_exchange_rec"])
        )
    ].copy()
    first_att = (
        cand.sort_values(["rec_id", "_ord_att", "play_in_exchange_att"], kind="mergesort")
        .groupby("rec_id", observed=True)
        .head(1)
        .copy()
    )

    rec_counts = (
        rec.groupby("bucket", observed=True)
        .size()
        .rename("Rec T")
        .reset_index()
    )
    rows = []
    first_att["effect"] = first_att["effect"].astype(str).str.strip()
    for label in ["TOT", "R#", "R+", "R!", "R-", "R/", "R="]:
        rec_src = rec.copy() if label == "TOT" else rec[rec["bucket"].astype(str) == label].copy()
        att_src = first_att.copy() if label == "TOT" else first_att[first_att["bucket"].astype(str) == label].copy()
        rec_t = int(len(rec_src))
        att_t = int(len(att_src))
        sm = _attack_effect_summary(att_src)
        rows.append(
            {
                "Bucket": label,
                "Rec T": rec_t,
                "SO Atak T": att_t,
                "SO Skut%": sm["skut_pct"] if att_t > 0 else np.nan,
                "SO Eff%": sm["eff_pct"] if att_t > 0 else np.nan,
                "% ZABLK.": sm["blocked_pct"] if att_t > 0 else np.nan,
                "% BLEDOW": sm["error_pct"] if att_t > 0 else np.nan,
            }
        )
    out = pd.DataFrame(rows, columns=cols)
    out = out[(pd.to_numeric(out["Rec T"], errors="coerce").fillna(0) > 0)].copy()
    return out.reset_index(drop=True)

def team_attack_rx_and_counter_table(events_df: pd.DataFrame) -> pd.DataFrame:
    teams = sorted(
        [x for x in (events_df.get("team_name", pd.Series(dtype=object)).dropna().astype(str).unique().tolist()) if x.strip()]
    )
    if not teams:
        return pd.DataFrame()

    sideout_attacks = _first_sideout_attack_effects(events_df)
    contra_attacks = _full_counter_attack_effects(events_df)
    if sideout_attacks.empty and contra_attacks.empty:
        return pd.DataFrame()

    result = pd.DataFrame({"team_name": teams})
    bucket_specs: list[tuple[str, pd.DataFrame]] = []
    for b in ["#", "+", "!", "-"]:
        bucket_specs.append((b, sideout_attacks[sideout_attacks["bucket"].astype(str) == b].copy()))
    bucket_specs.append(("#+", sideout_attacks[sideout_attacks["bucket"].astype(str).isin(["#", "+"])]))
    bucket_specs.append(("KONTRA", contra_attacks.copy()))

    for label, src in bucket_specs:
        agg = _agg_attack_effects(src, ["team_name"])
        if agg.empty:
            result[f"{label} n"] = 0
            result[f"{label} Skut%"] = np.nan
            result[f"{label} Eff%"] = np.nan
        else:
            agg = agg.rename(
                columns={
                    "attempts": f"{label} n",
                    "skut_pct": f"{label} Skut%",
                    "eff_pct": f"{label} Eff%",
                }
            )[["team_name", f"{label} n", f"{label} Skut%", f"{label} Eff%"]]
            result = result.merge(agg, on="team_name", how="left")
    for c in [x for x in result.columns if x.endswith(" n")]:
        result[c] = pd.to_numeric(result[c], errors="coerce").fillna(0).round(0).astype(int)
    return result.sort_values("team_name", kind="mergesort").reset_index(drop=True)


def team_attack_by_set_table(events_df: pd.DataFrame) -> pd.DataFrame:
    d = events_df.copy()
    d = d[d.get("skill").astype(str) == "A"].copy()
    if d.empty:
        return pd.DataFrame()
    d["set_number"] = pd.to_numeric(d["set_number"], errors="coerce")
    d = d[pd.notna(d["set_number"])].copy()
    if d.empty:
        return pd.DataFrame()
    d["set_number"] = d["set_number"].round(0).astype(int)
    agg = _agg_attack_effects(d, ["team_name", "set_number"])
    if agg.empty:
        return pd.DataFrame()

    teams = sorted(d["team_name"].dropna().astype(str).unique().tolist())
    out = pd.DataFrame({"Zespol": teams})
    for s in [1, 2, 3, 4, 5]:
        x = agg[agg["set_number"] == s].copy()
        if x.empty:
            out[f"S{s} Atak T"] = 0
            out[f"S{s} Skut%"] = np.nan
            out[f"S{s} Eff%"] = np.nan
            continue
        x = x.rename(
            columns={
                "team_name": "Zespol",
                "attempts": f"S{s} Atak T",
                "skut_pct": f"S{s} Skut%",
                "eff_pct": f"S{s} Eff%",
            }
        )[["Zespol", f"S{s} Atak T", f"S{s} Skut%", f"S{s} Eff%"]]
        out = out.merge(x, on="Zespol", how="left")

    attack_cols = [c for c in out.columns if c.endswith("Atak T")]
    out = _fmt_int_cols(out, attack_cols)
    return out.sort_values("Zespol", kind="mergesort").reset_index(drop=True)


def team_attack_score_windows_table(events_df: pd.DataFrame) -> pd.DataFrame:
    ex = build_exchange_summary(events_df)
    if ex.empty:
        return pd.DataFrame()
    ex = ex.copy()
    ex["set_number"] = pd.to_numeric(ex["set_number"], errors="coerce")
    ex = ex[pd.notna(ex["set_number"])].copy()
    if ex.empty:
        return pd.DataFrame()
    ex["set_number"] = ex["set_number"].round(0).astype(int)
    ex["order_idx"] = pd.to_numeric(ex["order_idx"], errors="coerce")
    ex = ex.sort_values(["match_id", "set_number", "order_idx"], kind="mergesort")
    ex["home_win"] = (ex["winner_symbol"].astype(str) == "*").astype(int)
    ex["away_win"] = (ex["winner_symbol"].astype(str) == "a").astype(int)
    ex["home_score_before"] = ex.groupby(["match_id", "set_number"], observed=True)["home_win"].cumsum() - ex["home_win"]
    ex["away_score_before"] = ex.groupby(["match_id", "set_number"], observed=True)["away_win"].cumsum() - ex["away_win"]

    attacks = events_df.copy()
    attacks = attacks[attacks.get("skill").astype(str) == "A"].copy()
    if attacks.empty:
        return pd.DataFrame()
    if "set_number" not in attacks.columns:
        attacks["set_number"] = pd.NA
    attacks["match_id"] = attacks["match_id"].astype(str)
    attacks["exchange_id"] = attacks["exchange_id"].astype(str)
    attacks = attacks.merge(
        ex[
            [
                "match_id",
                "exchange_id",
                "set_number",
                "home_score_before",
                "away_score_before",
            ]
        ].rename(columns={"set_number": "set_number_ex"}),
        on=["match_id", "exchange_id"],
        how="left",
    )
    attacks["set_number"] = pd.to_numeric(attacks["set_number"], errors="coerce")
    attacks["set_number_ex"] = pd.to_numeric(attacks["set_number_ex"], errors="coerce")
    attacks["set_number"] = attacks["set_number"].fillna(attacks["set_number_ex"])
    attacks["team_score_before"] = np.where(
        attacks["team_symbol"].astype(str) == "*",
        attacks["home_score_before"],
        np.where(attacks["team_symbol"].astype(str) == "a", attacks["away_score_before"], np.nan),
    )
    attacks["team_score_before"] = pd.to_numeric(attacks["team_score_before"], errors="coerce")
    attacks = attacks[pd.notna(attacks["team_score_before"]) & pd.notna(attacks["set_number"])].copy()
    if attacks.empty:
        return pd.DataFrame()

    def _score_window(row) -> str:
        sn = int(row["set_number"])
        sc = int(row["team_score_before"])
        if sn == 5 and sc >= 10:
            return "TB 10+"
        if sc <= 10:
            return "0-10"
        if sc <= 19:
            return "11-19"
        return "20+"

    attacks["window"] = attacks.apply(_score_window, axis=1)
    agg = _agg_attack_effects(attacks, ["team_name", "window"])
    if agg.empty:
        return pd.DataFrame()

    out = pd.DataFrame({"team_name": sorted(attacks["team_name"].dropna().astype(str).unique().tolist())})
    windows = ["0-10", "11-19", "20+", "TB 10+"]
    for w in windows:
        x = agg[agg["window"].astype(str) == w].copy()
        if x.empty:
            out[f"{w} T"] = 0
            out[f"{w} Skut%"] = np.nan
            out[f"{w} Eff%"] = np.nan
            continue
        x = x.rename(
            columns={
                "attempts": f"{w} T",
                "skut_pct": f"{w} Skut%",
                "eff_pct": f"{w} Eff%",
            }
        )[["team_name", f"{w} T", f"{w} Skut%", f"{w} Eff%"]]
        out = out.merge(x, on="team_name", how="left")
    for c in [x for x in out.columns if x.endswith(" T")]:
        out[c] = pd.to_numeric(out[c], errors="coerce").fillna(0).round(0).astype(int)
    return out.sort_values("team_name", kind="mergesort").reset_index(drop=True)

def load_match_team_summary(conn: sqlite3.Connection) -> pd.DataFrame:
    return pd.read_sql_query(
        "SELECT season_id, match_id, match_date, team_name, opponent, location, so_n, so_wins, bp_n, bp_wins, sb_n, sb_wins FROM match_team_summary",
        conn,
    )


def available_seasons(conn: sqlite3.Connection) -> list[str]:
    """Sorted distinct season_id from ingested files."""
    try:
        df = pd.read_sql_query(
            "SELECT DISTINCT season_id FROM files_ingested WHERE COALESCE(TRIM(season_id), '') <> '' ORDER BY season_id",
            conn,
        )
        return [str(x).strip() for x in df["season_id"].tolist() if str(x).strip()]
    except Exception:
        return []


def _pct10(wins: float, attempts: float) -> float:
    """Percent helper rounded to 0.1pp (name avoids conflict with existing _pct)."""
    try:
        a = float(attempts)
        w = float(wins)
        if a > 0:
            return round(100.0 * w / a, 1)
    except Exception:
        pass
    return float("nan")


def league_ranking_from_summary(mts: pd.DataFrame, seasons: list[str]) -> pd.DataFrame:
    cols = ["team_name", "matches", "so_n", "so_wins", "so_pct", "bp_n", "bp_wins", "bp_pct", "sb_n", "sb_wins", "sb_pct"]
    if mts is None or mts.empty:
        return pd.DataFrame(columns=cols)

    d = mts.copy()
    d["season_id"] = d.get("season_id", "").astype(str)
    seasons = [str(s).strip() for s in (seasons or []) if str(s).strip()]
    if seasons:
        d = d[d["season_id"].isin(set(seasons))].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    for c in ["so_n", "so_wins", "bp_n", "bp_wins", "sb_n", "sb_wins"]:
        d[c] = pd.to_numeric(d.get(c), errors="coerce").fillna(0).round(0).astype(int)

    out = (
        d.groupby("team_name", observed=True)
        .agg(
            matches=("match_id", "nunique"),
            so_n=("so_n", "sum"),
            so_wins=("so_wins", "sum"),
            bp_n=("bp_n", "sum"),
            bp_wins=("bp_wins", "sum"),
            sb_n=("sb_n", "sum"),
            sb_wins=("sb_wins", "sum"),
        )
        .reset_index()
    )
    out["so_pct"] = [_pct10(w, n) for w, n in zip(out["so_wins"], out["so_n"])]
    out["bp_pct"] = [_pct10(w, n) for w, n in zip(out["bp_wins"], out["bp_n"])]
    out["sb_pct"] = [_pct10(w, n) for w, n in zip(out["sb_wins"], out["sb_n"])]
    out = out.sort_values(["sb_pct", "so_pct", "bp_pct", "matches", "team_name"], ascending=[False, False, False, False, True], kind="mergesort")
    return out[cols].copy()


def league_trends_table(mts: pd.DataFrame, seasons: list[str]) -> pd.DataFrame:
    cols = ["team_name", "season_id", "matches", "so_pct", "bp_pct", "sb_pct", "so_n", "bp_n", "sb_n"]
    if mts is None or mts.empty:
        return pd.DataFrame(columns=cols)

    d = mts.copy()
    d["season_id"] = d.get("season_id", "").astype(str)
    seasons = [str(s).strip() for s in (seasons or []) if str(s).strip()]
    if seasons:
        d = d[d["season_id"].isin(set(seasons))].copy()
    d = d[d["season_id"].astype(str).str.strip() != ""].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    for c in ["so_n", "so_wins", "bp_n", "bp_wins", "sb_n", "sb_wins"]:
        d[c] = pd.to_numeric(d.get(c), errors="coerce").fillna(0).round(0).astype(int)

    g = (
        d.groupby(["team_name", "season_id"], observed=True)
        .agg(
            matches=("match_id", "nunique"),
            so_n=("so_n", "sum"),
            so_wins=("so_wins", "sum"),
            bp_n=("bp_n", "sum"),
            bp_wins=("bp_wins", "sum"),
            sb_n=("sb_n", "sum"),
            sb_wins=("sb_wins", "sum"),
        )
        .reset_index()
    )
    g["so_pct"] = [_pct10(w, n) for w, n in zip(g["so_wins"], g["so_n"])]
    g["bp_pct"] = [_pct10(w, n) for w, n in zip(g["bp_wins"], g["bp_n"])]
    g["sb_pct"] = [_pct10(w, n) for w, n in zip(g["sb_wins"], g["sb_n"])]
    return g[cols].copy()


def _season_sort_key(season_id: object) -> int:
    s = str(season_id or "").strip()
    if not s:
        return -1
    if re.fullmatch(r"\d{4}", s):
        try:
            return int(s)
        except Exception:
            return -1
    m = re.search(r"(\d{2})\D?(\d{2})", s)
    if m:
        try:
            return int(f"{m.group(1)}{m.group(2)}")
        except Exception:
            return -1
    digs = re.findall(r"\d+", s)
    if digs:
        try:
            return int(digs[0])
        except Exception:
            return -1
    return -1


def team_yoy_table(trends_df: pd.DataFrame) -> pd.DataFrame:
    cols = [
        "team_name",
        "season_from",
        "season_to",
        "matches_from",
        "matches_to",
        "so_pct_from",
        "so_pct_to",
        "delta_so_pp",
        "bp_pct_from",
        "bp_pct_to",
        "delta_bp_pp",
        "sb_pct_from",
        "sb_pct_to",
        "delta_sb_pp",
        "from_sort",
        "to_sort",
    ]
    if trends_df is None or trends_df.empty:
        return pd.DataFrame(columns=cols)

    d = trends_df.copy()
    for c in ["matches", "so_pct", "bp_pct", "sb_pct"]:
        d[c] = pd.to_numeric(d.get(c), errors="coerce")
    d["season_id"] = d["season_id"].astype(str)
    d["season_sort"] = d["season_id"].map(_season_sort_key)
    d = d.sort_values(["team_name", "season_sort", "season_id"], kind="mergesort")

    rows: list[dict[str, object]] = []
    for team_name, g in d.groupby("team_name", observed=True):
        g = g.reset_index(drop=True)
        if len(g) < 2:
            continue
        for i in range(1, len(g)):
            prev = g.iloc[i - 1]
            cur = g.iloc[i]
            so_prev = float(prev["so_pct"]) if pd.notna(prev["so_pct"]) else np.nan
            so_cur = float(cur["so_pct"]) if pd.notna(cur["so_pct"]) else np.nan
            bp_prev = float(prev["bp_pct"]) if pd.notna(prev["bp_pct"]) else np.nan
            bp_cur = float(cur["bp_pct"]) if pd.notna(cur["bp_pct"]) else np.nan
            sb_prev = float(prev["sb_pct"]) if pd.notna(prev["sb_pct"]) else np.nan
            sb_cur = float(cur["sb_pct"]) if pd.notna(cur["sb_pct"]) else np.nan
            m_prev = pd.to_numeric(prev.get("matches"), errors="coerce")
            m_cur = pd.to_numeric(cur.get("matches"), errors="coerce")
            fs = pd.to_numeric(prev.get("season_sort"), errors="coerce")
            ts = pd.to_numeric(cur.get("season_sort"), errors="coerce")
            rows.append(
                {
                    "team_name": str(team_name),
                    "season_from": str(prev["season_id"]),
                    "season_to": str(cur["season_id"]),
                    "matches_from": int(m_prev) if pd.notna(m_prev) else 0,
                    "matches_to": int(m_cur) if pd.notna(m_cur) else 0,
                    "so_pct_from": so_prev,
                    "so_pct_to": so_cur,
                    "delta_so_pp": round(so_cur - so_prev, 1) if np.isfinite(so_prev) and np.isfinite(so_cur) else np.nan,
                    "bp_pct_from": bp_prev,
                    "bp_pct_to": bp_cur,
                    "delta_bp_pp": round(bp_cur - bp_prev, 1) if np.isfinite(bp_prev) and np.isfinite(bp_cur) else np.nan,
                    "sb_pct_from": sb_prev,
                    "sb_pct_to": sb_cur,
                    "delta_sb_pp": round(sb_cur - sb_prev, 1) if np.isfinite(sb_prev) and np.isfinite(sb_cur) else np.nan,
                    "from_sort": int(fs) if pd.notna(fs) else -1,
                    "to_sort": int(ts) if pd.notna(ts) else -1,
                }
            )
    if not rows:
        return pd.DataFrame(columns=cols)
    out = pd.DataFrame(rows)
    return out[cols].copy()


def _style_delta_pp_table(df: pd.DataFrame, delta_cols: list[str]) -> object:
    if df is None or df.empty:
        return df
    use_delta = [c for c in delta_cols if c in df.columns]
    sty = _apply_dark_table_style(df.style, df)
    if not use_delta:
        return sty

    vals = pd.to_numeric(df[use_delta].stack(), errors="coerce")
    finite_vals = vals[np.isfinite(vals.to_numpy())]
    max_abs = float(np.max(np.abs(finite_vals))) if len(finite_vals) else 0.0
    if not np.isfinite(max_abs) or max_abs <= 0.0:
        max_abs = 1.0
    try:
        sty = sty.background_gradient(subset=use_delta, cmap="RdYlGn", vmin=-max_abs, vmax=max_abs)
    except Exception:
        pass
    return sty


def main() -> None:
    st.title("VCompare - porownanie statystyk (zespoly, zawodnicy, pozycje)")
    st.caption("MVP: import VSM do bazy SQLite + porownania live/sezonowe.")

    conn = db_connect()
    init_db(conn)
    try:
        _render_main_body(conn)
    finally:
        try:
            conn.close()
        except Exception:
            pass


def backfill_season_ids(conn: sqlite3.Connection) -> dict[str, int]:
    """Uzupełnij season_id dla rekordów gdzie jest NULL/puste."""
    files_updated = 0
    events_updated = 0

    df = pd.read_sql_query(
        """
        SELECT file_sig, source_path, match_id
        FROM files_ingested
        WHERE season_id IS NULL OR TRIM(COALESCE(season_id, '')) = '' OR LOWER(TRIM(COALESCE(season_id, ''))) IN ('none','nan')
        """,
        conn,
    )

    if df.empty:
        return {"files_updated": 0, "events_updated": 0}

    for _, r in df.iterrows():
        sig = str(r.get("file_sig", "")).strip()
        sp  = str(r.get("source_path", "")).strip()
        mid = str(r.get("match_id", "")).strip()
        if not sig:
            continue

        sid = _season_from_path(sp) or _season_from_path(mid)
        if not sid:
            continue

        conn.execute("UPDATE files_ingested SET season_id = ? WHERE file_sig = ?", (sid, sig))
        files_updated += 1

        # uzupełnij też events dla tego pliku
        try:
            conn.execute("UPDATE events SET season_id = ? WHERE file_sig = ?", (sid, sig))
            events_updated += 1
        except Exception:
            pass

        conn.commit()
    return {"files_updated": int(files_updated), "events_updated": int(events_updated)}


def backfill_lineup_metadata(conn: sqlite3.Connection, pls_only: bool = False) -> dict[str, int]:
    df = pd.read_sql_query(
        """
        SELECT source_path
        FROM files_ingested
        WHERE COALESCE(TRIM(source_path), '') <> ''
        ORDER BY match_date DESC, ingested_at DESC
        """,
        conn,
    )
    if df.empty:
        return {"files_total": 0, "files_ok": 0, "files_err": 0, "files_skip": 0}

    ok_n = 0
    err_n = 0
    skip_n = 0
    for _, r in df.iterrows():
        src = str(r.get("source_path", "") or "").strip()
        if not src:
            skip_n += 1
            continue
        res = ingest_one_vsm(conn, src, force=True, pls_only=bool(pls_only))
        if res.status == "ok":
            ok_n += 1
        elif res.status == "skip":
            skip_n += 1
        else:
            err_n += 1

    return {
        "files_total": int(len(df)),
        "files_ok": int(ok_n),
        "files_err": int(err_n),
        "files_skip": int(skip_n),
    }


def _render_main_body(conn: sqlite3.Connection) -> None:
    team_name_fix_stats: dict[str, int] | None = None
    team_name_fix_map = pd.DataFrame(columns=["old_name", "new_name"])
    player_name_fix_stats: dict[str, int] | None = None
    player_name_fix_map = pd.DataFrame(columns=["old_name", "new_name"])
    with st.sidebar:
        st.header("Zasilanie bazy")
        pls_only_mode = st.toggle(
            "Tylko mecze PLS",
            value=True,
            help="Importuje tylko pliki opisane jako PLS. Istniejace rekordy nie-PLS usuniesz przyciskiem ponizej.",
        )
        purge_non_pls_btn = st.button("Usun z bazy nie-PLS")
        vsm_path = st.text_input("Plik VSM", value=DEFAULT_VSM_PATH)
        vsm_path_obj = Path(str(vsm_path or "")).expanduser()
        vsm_match_id = _match_id_from_path(str(vsm_path_obj)) if str(vsm_path or "").strip() else ""
        vsm_season_id = _season_from_path(str(vsm_path_obj)) if str(vsm_path or "").strip() else ""
        if vsm_path_obj.exists() and vsm_path_obj.is_file() and vsm_match_id:
            vsm_sig = _file_signature(str(vsm_path_obj))
            existing_vsm = _existing_match_imports(conn, vsm_season_id, vsm_match_id)
            if not existing_vsm.empty:
                same_file_rows = existing_vsm[existing_vsm["file_sig"].astype(str).str.strip() == str(vsm_sig).strip()].copy()
                other_file_rows = existing_vsm[existing_vsm["file_sig"].astype(str).str.strip() != str(vsm_sig).strip()].copy()
                if not same_file_rows.empty and other_file_rows.empty:
                    st.info(
                        f"Ten plik jest juz w bazie: `{vsm_season_id or 'brak sezonu'} | {vsm_match_id}`. "
                        "Bez `Nadpisz` import zostanie pominiety."
                    )
                else:
                    st.warning(
                        f"Ten mecz juz jest w bazie i przy imporcie zostanie zastapiony: "
                        f"`{vsm_season_id or 'brak sezonu'} | {vsm_match_id}` "
                        f"(istniejace importy: {len(existing_vsm)})"
                    )
                with st.expander("Pokaz istniejace importy tego meczu", expanded=False):
                    st.dataframe(
                        existing_vsm.rename(
                            columns={
                                "source_path": "Sciezka",
                                "rows_count": "Akcje",
                                "ingested_at": "Dodano",
                                "season_id": "Sezon",
                                "match_id": "Mecz",
                            }
                        ),
                        width="stretch",
                        hide_index=True,
                        height=180,
                    )
        col_a, col_b = st.columns(2)
        with col_a:
            ingest_one = st.button("Dodaj plik")
        with col_b:
            force_one = st.toggle("Nadpisz", value=False, help="Przelicz plik nawet jesli byl juz w bazie")

        scout_dir = st.text_input("Folder sezonu", value=DEFAULT_SCOUT_DIR)
        col_c, col_d = st.columns(2)
        with col_c:
            ingest_all = st.button("Dodaj folder")
        with col_d:
            force_all = st.toggle("Nadpisz folder", value=False)
        st.caption("Import folderu zastapi istniejace mecze o tym samym `season_id + match_id`.")

        if ingest_one:
            r = ingest_one_vsm(conn, vsm_path, force=bool(force_one), pls_only=bool(pls_only_mode))
            if r.status == "ok":
                _invalidate_runtime_caches()
                st.success(f"OK: {Path(r.path).name} ({r.rows} akcji)")
                if r.replaced_match:
                    st.warning(r.message or "Zastapiono poprzedni import meczu.")
            elif r.status == "skip":
                st.info(f"SKIP: {Path(r.path).name} ({r.message})")
            else:
                st.error(f"ERR: {Path(r.path).name} ({r.message})")

        if ingest_all:
            files = scan_vsm_files(scout_dir)
            if not files:
                st.warning("Brak plikow .vsm w folderze")
            else:
                progress = st.progress(0.0)
                res: list[IngestResult] = []
                for i, fp in enumerate(files, start=1):
                    res.append(ingest_one_vsm(conn, fp, force=bool(force_all), pls_only=bool(pls_only_mode)))
                    progress.progress(i / len(files))
                ok_n = sum(1 for x in res if x.status == "ok")
                sk_n = sum(1 for x in res if x.status == "skip")
                er_n = sum(1 for x in res if x.status == "error")
                repl_n = sum(1 for x in res if x.replaced_match)
                repl_files_n = sum(int(x.replaced_files) for x in res)
                repl_events_n = sum(int(x.replaced_events) for x in res)
                if ok_n > 0:
                    _invalidate_runtime_caches()
                st.success(f"Folder zasilony. OK/SKIP/ERR = {ok_n}/{sk_n}/{er_n}")
                if repl_n > 0:
                    st.warning(
                        f"Podmieniono istniejace mecze: {repl_n}. "
                        f"Usuniete starsze pliki={repl_files_n}, akcje={repl_events_n}."
                    )

        if purge_non_pls_btn:
            out = purge_non_pls_records(conn)
            _invalidate_runtime_caches()
            st.success(
                f"Usunieto nie-PLS: pliki={int(out['files_removed'])}, akcje={int(out['events_removed'])}"
            )

        st.markdown("---")
        st.header("Higiena danych")
        dedupe_matches_btn = st.button(
            "Usun duplikaty meczow",
            help="Zostawia najnowszy import dla kazdego season_id + match_id i usuwa starsze duplikaty z events/files_ingested.",
        )
        if dedupe_matches_btn:
            dedupe_stats = dedupe_match_records(conn)
            _invalidate_runtime_caches()
            st.success(
                "Duplikaty usuniete: "
                f"mecze={int(dedupe_stats['matches_deduped'])}, "
                f"pliki={int(dedupe_stats['files_removed'])}, "
                f"akcje={int(dedupe_stats['events_removed'])}, "
                f"summary={int(dedupe_stats['summary_rows'])}"
            )

        fix_team_names_btn = st.button(
            "Napraw nazwy zespolow",
            help="Standaryzuje nazwy zespolow (literowki/aliasy) w calej bazie.",
        )
        if fix_team_names_btn:
            team_name_fix_stats, team_name_fix_map = normalize_team_names_in_db(conn)
            _invalidate_runtime_caches()
            st.success(
                "Nazwy poprawione: "
                f"zmian nazw={int(team_name_fix_stats['name_changes'])}, "
                f"events={int(team_name_fix_stats['events_rows_updated'])}, "
                f"files={int(team_name_fix_stats['files_rows_updated'])}, "
                f"summary={int(team_name_fix_stats['summary_rows'])}"
            )
            if not team_name_fix_map.empty:
                st.dataframe(team_name_fix_map, width="stretch", hide_index=True, height=220)

        fix_player_names_btn = st.button(
            "Napraw nazwy zawodnikow",
            help="Standaryzuje player_fullname (literowki/encoding/spacje).",
        )
        if fix_player_names_btn:
            player_name_fix_stats, player_name_fix_map = normalize_player_names_in_db(conn)
            _invalidate_runtime_caches()
            st.success(
                "Zawodnicy poprawieni: "
                f"zmian nazw={int(player_name_fix_stats['name_changes'])}, "
                f"events={int(player_name_fix_stats['events_rows_updated'])}"
            )
            if not player_name_fix_map.empty:
                st.dataframe(player_name_fix_map, width="stretch", hide_index=True, height=220)

        backfill_lineup_btn = st.button(
            "Uzupelnij lineupy VSM",
            help="Przereimportowuje zapisane pliki z files_ingested, aby dopiac pelny lineup z VSM do events.",
        )
        if backfill_lineup_btn:
            lineup_backfill_stats = backfill_lineup_metadata(conn, pls_only=False)
            _invalidate_runtime_caches()
            st.success(
                "Lineupy uzupelnione: "
                f"OK={int(lineup_backfill_stats['files_ok'])}, "
                f"SKIP={int(lineup_backfill_stats['files_skip'])}, "
                f"ERR={int(lineup_backfill_stats['files_err'])} "
                f"z {int(lineup_backfill_stats['files_total'])} plikow."
            )

        health = load_import_health_summary(conn, replace_days=7)
        replace_log_df = load_recent_replacement_log(conn, limit=12)
        st.markdown("---")
        st.markdown("#### Kontrola importu")
        hc1, hc2 = st.columns(2)
        with hc1:
            st.metric("Mecze", f"{int(health['matches_n'])}")
            st.metric("Podmiany 7 dni", f"{int(health['replacements_n'])}")
        with hc2:
            st.metric("Pliki", f"{int(health['files_n'])}")
            st.metric("Akcje", f"{int(health['actions_n'])}")
        if int(health["duplicate_matches_n"]) == 0:
            st.success("Duplikaty meczow: 0")
        else:
            st.error(f"Duplikaty meczow: {int(health['duplicate_matches_n'])}")
        st.markdown("#### Ostatnio zastapione mecze")
        if replace_log_df.empty:
            st.caption("Brak podmian meczow w logu.")
        else:
            show_replace_log = replace_log_df.rename(
                columns={
                    "logged_at": "Kiedy",
                    "season_id": "Sezon",
                    "match_id": "Mecz",
                    "removed_rows_count": "Usuniete akcje",
                    "removed_source_path": "Stara sciezka",
                    "new_source_path": "Nowa sciezka",
                }
            )
            st.dataframe(show_replace_log, width="stretch", hide_index=True, height=260)

    files_df = pd.read_sql_query(
        "SELECT match_id, match_date, season_id, team_home, team_away, rows_count, source_path, ingested_at FROM files_ingested ORDER BY match_date DESC, ingested_at DESC",
        conn,
    )
    if files_df.empty:
        st.info("Baza jest pusta. Dodaj plik lub folder VSM w panelu bocznym.")
        return
    files_df["season_id"] = files_df.get("season_id", "").astype(str).str.strip()
    files_df["match_id"] = files_df.get("match_id", "").astype(str)
    if "team_home" in files_df.columns:
        files_df["team_home"] = files_df["team_home"].map(normalize_team_name)
    if "team_away" in files_df.columns:
        files_df["team_away"] = files_df["team_away"].map(normalize_team_name)
    files_df["phase"] = [
        infer_competition_phase(mid, sp)
        for mid, sp in zip(
            files_df.get("match_id", pd.Series(index=files_df.index, dtype=object)),
            files_df.get("source_path", pd.Series(index=files_df.index, dtype=object)),
        )
    ]

    with st.expander("Mecze w bazie", expanded=False):
        st.dataframe(files_df, width="stretch", hide_index=True)

    files_scope = files_df.copy()
    with st.sidebar:
        st.markdown("---")
        st.header("Panel filtrow")
        season_options = sorted([x for x in files_df["season_id"].dropna().astype(str).unique().tolist() if x], reverse=True)
        default_seasons = ["2526"] if "2526" in season_options else (season_options[:1] if season_options else [])
        selected_seasons = st.multiselect(
            "Sezony",
            options=season_options,
            default=default_seasons,
            help="Filtr globalny dla wszystkich zakladek.",
        )
        if selected_seasons:
            files_scope = files_scope[files_scope["season_id"].astype(str).isin(set(selected_seasons))].copy()

        phase_pick = st.selectbox(
            "Faza rozgrywek",
            options=["Wszystko", "Sezon zasadniczy", "Playoff", "Nieznana"],
            index=0,
            help="Filtr globalny po typie meczu (na podstawie match_id/source_path).",
        )
        if phase_pick == "Sezon zasadniczy":
            files_scope = files_scope[files_scope["phase"].astype(str) == "sezon zasadniczy"].copy()
        elif phase_pick == "Playoff":
            files_scope = files_scope[files_scope["phase"].astype(str) == "playoff"].copy()
        elif phase_pick == "Nieznana":
            files_scope = files_scope[files_scope["phase"].astype(str) == "nieznana"].copy()

        md_series = pd.to_datetime(files_scope.get("match_date"), errors="coerce")
        if md_series.notna().any():
            d_min = md_series.min().date()
            d_max = md_series.max().date()
            picked_dates = st.date_input(
                "Zakres dat",
                value=(d_min, d_max),
                min_value=d_min,
                max_value=d_max,
                help="Filtr globalny po dacie meczu.",
            )
            if isinstance(picked_dates, (list, tuple)):
                if len(picked_dates) >= 2:
                    d_from = picked_dates[0]
                    d_to = picked_dates[1]
                elif len(picked_dates) == 1:
                    d_from = picked_dates[0]
                    d_to = picked_dates[0]
                else:
                    d_from = d_min
                    d_to = d_max
            else:
                d_from = picked_dates
                d_to = picked_dates
            if d_from and d_to:
                if d_from > d_to:
                    d_from, d_to = d_to, d_from
                md_scope = pd.to_datetime(files_scope.get("match_date"), errors="coerce")
                mask_date = md_scope.dt.date.between(d_from, d_to)
                files_scope = files_scope[mask_date.fillna(False)].copy()
        else:
            st.caption("Zakres dat: brak poprawnych dat w aktualnym zakresie.")

        match_options = sorted(files_scope["match_id"].astype(str).dropna().unique().tolist())
        chosen_matches = st.multiselect(
            "Mecze (pusto = wszystkie z aktywnych filtrow)",
            options=match_options,
            default=[],
            help="Filtr globalny dla wszystkich zakladek.",
        )
        if chosen_matches:
            chosen_set = set(str(x) for x in chosen_matches)
            files_scope = files_scope[files_scope["match_id"].astype(str).isin(chosen_set)].copy()

        st.caption(
            f"Zakres: sezonow={len(selected_seasons) if selected_seasons else len(season_options)}, "
            f"faza={phase_pick.lower()}, meczow={int(files_scope['match_id'].astype(str).nunique())}"
        )
        st.markdown("#### Progi prob")
        hide_small_samples = st.toggle(
            "Ukrywaj male proby",
            value=True,
            help="Domyslnie ukrywa rekordy ponizej progow prob.",
        )
        badge_threshold_n = int(
            st.number_input(
                "Badge ostrzegawczy (n <)",
                min_value=1,
                max_value=2000,
                value=30,
                step=1,
            )
        )
        cth1, cth2 = st.columns(2)
        with cth1:
            min_team_actions = int(st.number_input("Min proba zespoly", min_value=1, max_value=50000, value=30, step=1))
            min_player_attacks = int(st.number_input("Min atakow zawodnik", min_value=1, max_value=500, value=8, step=1))
            min_top10_samples = int(st.number_input("TOP10 min prob", min_value=1, max_value=2000, value=25, step=1))
        with cth2:
            min_rank_exchanges = int(st.number_input("Min wymian ranking", min_value=1, max_value=50000, value=30, step=1))
            min_top10_matches = int(st.number_input("TOP10 min meczow", min_value=1, max_value=80, value=3, step=1))

    if files_scope.empty:
        st.warning("Brak meczow po aktywnych filtrach.")
        return

    scope_match_ids = sorted(files_scope["match_id"].astype(str).dropna().unique().tolist())
    events = load_events(
        conn,
        match_ids=scope_match_ids if scope_match_ids else None,
        season_ids=None,
    )
    if events.empty:
        st.warning("Brak akcji dla wybranego zakresu.")
        return
    events_name_scope = events[[c for c in ["team_name", "player_fullname"] if c in events.columns]].copy()
    events["match_id"] = events["match_id"].astype(str)
    events["team_name"] = events["team_name"].map(normalize_team_name).astype(str)
    if "player_fullname" in events.columns:
        events["player_fullname"] = events["player_fullname"].map(normalize_player_name_value).astype(str)
    events["player_position"] = events["player_position"].map(_normalize_position)
    # Rankingi zawodnikow liczymy zawsze z pelnego zakresu sezonowego (wg filtra "Mecze"),
    # niezaleznie od filtrow matchupow bazowego zespolu.
    player_events_scope = events

    teams_all = sorted([x for x in events["team_name"].dropna().astype(str).unique().tolist() if x.strip()])
    if not teams_all:
        st.warning("Brak nazw zespolow w danych.")
        return

    default_base = "Aluron CMC Warta Zawiercie"
    base_idx = teams_all.index(default_base) if default_base in teams_all else 0
    with st.sidebar:
        st.markdown("---")
        st.header("Matchup")
        base_team = st.selectbox("Zespol bazowy", teams_all, index=base_idx)
    opp_pool = [x for x in teams_all if x != base_team]
    default_opp = [x for x in _default_opponents_for_base(opp_pool, base_team) if x in opp_pool]
    with st.sidebar:
        selected_opponents = st.multiselect(
            "Rywale (np. Resovia, LUK, Projekt, Olsztyn)",
            options=opp_pool,
            default=default_opp,
        )
        st.caption("Wybor bazowego zespolu i rywali dotyczy sekcji matchup/H2H.")

    st.caption(
        "Aktywne filtry sa globalne (sidebar): sezon, mecze i progi prob. "
        "Sekcje matchup/H2H korzystaja z wyboru zespolu bazowego i rywali."
    )

    events_scope = events

    if events_scope.empty:
        st.warning("Brak akcji po filtrze meczowym.")
        return

    match_meta_scope = (
        files_scope[["match_id", "match_date", "team_home", "team_away"]]
        .drop_duplicates("match_id", keep="last")
        .copy()
    )
    match_meta_scope["match_id"] = match_meta_scope["match_id"].astype(str)
    match_meta_scope["match_date_dt"] = pd.to_datetime(match_meta_scope["match_date"], errors="coerce")
    match_meta_scope = match_meta_scope.sort_values(
        ["match_date_dt", "match_id"], ascending=[False, False], kind="mergesort"
    ).drop(columns=["match_date_dt"], errors="ignore")

    analysis_scope_key = (
        int(ANALYSIS_CACHE_SCHEMA_VERSION),
        tuple(scope_match_ids),
        str(base_team),
        tuple(sorted(str(x) for x in selected_opponents)),
    )
    analysis_cached = st.session_state.get("_analysis_cache")
    if isinstance(analysis_cached, dict) and analysis_cached.get("key") == analysis_scope_key:
        team_metrics = analysis_cached["team_metrics"]
        player_metrics = analysis_cached["player_metrics"]
        position_metrics = analysis_cached["position_metrics"]
        ranking_df = analysis_cached["ranking_df"]
        variant_rank_df = analysis_cached["variant_rank_df"]
        rotation_df = analysis_cached["rotation_df"]
        xsb_df = analysis_cached["xsb_df"]
        clutch_df = analysis_cached["clutch_df"]
        rot_matchup_df = analysis_cached["rot_matchup_df"]
        team_rx_counter_df = analysis_cached["team_rx_counter_df"]
        team_set_attack_df = analysis_cached["team_set_attack_df"]
        team_window_attack_df = analysis_cached["team_window_attack_df"]
        base_vs_df = analysis_cached["base_vs_df"]
        h2h_match_df = analysis_cached["h2h_match_df"]
        h2h_set_df = analysis_cached["h2h_set_df"]
        lineup_detail_df = analysis_cached["lineup_detail_df"]
        lineup_player_df = analysis_cached["lineup_player_df"]
        oh_matchup_df = analysis_cached["oh_matchup_df"]
        opp_rot_matchup_df = analysis_cached["opp_rot_matchup_df"]
        team_name_variants_summary_df = analysis_cached.get("team_name_variants_summary_df")
        team_name_variants_detail_df = analysis_cached.get("team_name_variants_detail_df")
        player_name_variants_summary_df = analysis_cached.get("player_name_variants_summary_df")
        player_name_variants_detail_df = analysis_cached.get("player_name_variants_detail_df")
        data_quality_overview_df = analysis_cached.get("data_quality_overview_df")
        data_quality_season_df = analysis_cached.get("data_quality_season_df")
        data_quality_match_df = analysis_cached.get("data_quality_match_df")
        if (
            team_name_variants_summary_df is None
            or team_name_variants_detail_df is None
            or player_name_variants_summary_df is None
            or player_name_variants_detail_df is None
        ):
            team_name_variants_summary_df, team_name_variants_detail_df = team_name_variants_report(events_name_scope)
            player_name_variants_summary_df, player_name_variants_detail_df = player_name_variants_report(events_name_scope)
            analysis_cached["team_name_variants_summary_df"] = team_name_variants_summary_df
            analysis_cached["team_name_variants_detail_df"] = team_name_variants_detail_df
            analysis_cached["player_name_variants_summary_df"] = player_name_variants_summary_df
            analysis_cached["player_name_variants_detail_df"] = player_name_variants_detail_df
        if data_quality_overview_df is None or data_quality_season_df is None or data_quality_match_df is None:
            data_quality_overview_df, data_quality_season_df, data_quality_match_df = sub_only_exchange_audit(events_scope)
            analysis_cached["data_quality_overview_df"] = data_quality_overview_df
            analysis_cached["data_quality_season_df"] = data_quality_season_df
            analysis_cached["data_quality_match_df"] = data_quality_match_df
    else:
        team_metrics = _calc_metrics(events_scope, ["team_name"])
        player_metrics = _calc_metrics(player_events_scope, ["team_name", "player_fullname", "player_position"])
        position_metrics = _calc_metrics(events_scope, ["team_name", "player_position"])
        ranking_df = so_bp_ranking(events_scope)
        variant_rank_df = so_bp_variant_ranking(events_scope)
        rotation_df = so_bp_rotation_ranking(events_scope)
        xsb_df = xso_xbp_ranking(events_scope)
        clutch_df = clutch_index_table(events_scope)
        rot_matchup_df = rotation_matchup_table(
            events_scope,
            base_team=base_team,
            opponents=selected_opponents if selected_opponents else None,
        )
        team_rx_counter_df = team_attack_rx_and_counter_table(events_scope)
        team_set_attack_df = team_attack_by_set_table(events_scope)
        team_window_attack_df = team_attack_score_windows_table(events_scope)
        base_vs_df = base_vs_opponents_so_bp(
            events_scope,
            base_team=base_team,
            opponents=selected_opponents if selected_opponents else None,
        )
        h2h_match_df, h2h_set_df = h2h_per_opponent(
            events_scope,
            base_team=base_team,
            opponents=selected_opponents if selected_opponents else None,
        )
        lineup_detail_df, lineup_player_df = substitution_impact_so_bp(
            events_scope,
            team_name=base_team,
            window_size=12,
        )
        oh_matchup_df, opp_rot_matchup_df = positional_matchups(
            events_scope,
            base_team=base_team,
            opponents=selected_opponents if selected_opponents else None,
        )
        team_name_variants_summary_df, team_name_variants_detail_df = team_name_variants_report(events_name_scope)
        player_name_variants_summary_df, player_name_variants_detail_df = player_name_variants_report(events_name_scope)
        data_quality_overview_df, data_quality_season_df, data_quality_match_df = sub_only_exchange_audit(events_scope)
        st.session_state["_analysis_cache"] = {
            "key": analysis_scope_key,
            "team_metrics": team_metrics,
            "player_metrics": player_metrics,
            "position_metrics": position_metrics,
            "ranking_df": ranking_df,
            "variant_rank_df": variant_rank_df,
            "rotation_df": rotation_df,
            "xsb_df": xsb_df,
            "clutch_df": clutch_df,
            "rot_matchup_df": rot_matchup_df,
            "team_rx_counter_df": team_rx_counter_df,
            "team_set_attack_df": team_set_attack_df,
            "team_window_attack_df": team_window_attack_df,
            "base_vs_df": base_vs_df,
            "h2h_match_df": h2h_match_df,
            "h2h_set_df": h2h_set_df,
            "lineup_detail_df": lineup_detail_df,
            "lineup_player_df": lineup_player_df,
            "oh_matchup_df": oh_matchup_df,
            "opp_rot_matchup_df": opp_rot_matchup_df,
            "team_name_variants_summary_df": team_name_variants_summary_df,
            "team_name_variants_detail_df": team_name_variants_detail_df,
            "player_name_variants_summary_df": player_name_variants_summary_df,
            "player_name_variants_detail_df": player_name_variants_detail_df,
            "data_quality_overview_df": data_quality_overview_df,
            "data_quality_season_df": data_quality_season_df,
            "data_quality_match_df": data_quality_match_df,
        }

    st.markdown("### Dashboard KPI")
    render_overview_kpis(
        files_scope=files_scope,
        events_scope=events_scope,
        ranking_df=ranking_df,
        team_metrics=team_metrics,
        base_team=base_team,
    )

    team_metrics_export = _fmt_int_cols(
        team_metrics.sort_values("attack_eff_pct", ascending=False),
        ["actions", "attack_t", "serve_t", "rx_t", "block_t"],
    )
    team_rx_counter_export = _fmt_int_cols(
        team_rx_counter_df.copy(),
        [c for c in team_rx_counter_df.columns if c.endswith(" n")],
    )
    team_set_attack_export = _fmt_int_cols(
        team_set_attack_df.copy(),
        [c for c in team_set_attack_df.columns if c.endswith("Atak T")],
    )
    team_window_attack_export = _fmt_int_cols(
        team_window_attack_df.copy(),
        [c for c in team_window_attack_df.columns if c.endswith(" T")],
    )
    player_metrics_export = _fmt_int_cols(
        player_metrics.sort_values(["attack_eff_pct", "attack_t"], ascending=[False, False]),
        ["actions", "attack_t", "serve_t", "rx_t", "block_t"],
    )
    position_metrics_export = _fmt_int_cols(
        position_metrics.sort_values(["team_name", "player_position"], kind="mergesort"),
        ["actions", "attack_t", "serve_t", "rx_t", "block_t"],
    )
    ranking_export = _fmt_int_cols(
        ranking_df.sort_values(["rank_so", "rank_bp", "team_name"], kind="mergesort"),
        ["exchanges", "so_n", "so_wins", "bp_n", "bp_wins"],
    )
    xsb_export = _fmt_int_cols(
        xsb_df.sort_values(["rank_x", "team_name"], kind="mergesort"),
        ["so_n", "so_wins", "bp_n", "bp_wins", "rank_x"],
    )
    clutch_export = _fmt_int_cols(
        clutch_df.sort_values(["rank_clutch", "team_name"], kind="mergesort"),
        ["20+ n", "TB10+ n", "clutch_n", "rank_clutch"],
    )
    variant_rank_export = _fmt_int_cols(
        variant_rank_df.sort_values(["variant", "rank", "team_name"], kind="mergesort"),
        ["n", "wins"],
    )
    rotation_export = _fmt_int_cols(
        rotation_df.sort_values(["team_name", "rotation"], kind="mergesort"),
        ["exchanges", "so_n", "so_wins", "bp_n", "bp_wins"],
    )
    rot_matchup_export = _fmt_int_cols(
        rot_matchup_df.copy(),
        ["rotation", "opp_rotation", "exchanges", "so_n", "so_wins", "bp_n", "bp_wins", "sb_n", "sb_wins"],
    )
    rot_matchup_matrix_export = rotation_matchup_matrix(rot_matchup_df, "sb_pct").copy()
    if rot_matchup_matrix_export is not None and not rot_matchup_matrix_export.empty:
        rot_matchup_matrix_export = (
            rot_matchup_matrix_export.reset_index()
            .rename(columns={"Base": "Rotacja", "index": "Rotacja"})
        )
    h2h_match_export = _fmt_int_cols(
        h2h_match_df.copy(),
        ["matches_n", "home_n", "away_n", "match_wins", "match_losses"],
    )
    h2h_set_export = _fmt_int_cols(
        h2h_set_df.copy(),
        ["S1_n", "S2_n", "S3_n", "S4_n", "TB_n"],
    )
    lineup_detail_export = _fmt_int_cols(lineup_detail_df.copy(), ["set_number", "window_n"])
    lineup_player_export = _fmt_int_cols(lineup_player_df.copy(), ["changes_n"])
    oh_matchup_export = _fmt_int_cols(oh_matchup_df.copy(), ["attempts", "points", "blocked", "errors"])
    opp_rot_matchup_export = _fmt_int_cols(
        opp_rot_matchup_df.copy(),
        ["opp_rotation", "attempts", "points", "blocked", "errors"],
    )
    base_vs_export = _fmt_int_cols(base_vs_df.copy(), ["matches_n", "so_n", "so_wins", "bp_n", "bp_wins"])
    live_vs_export = pd.DataFrame()
    top10_export = pd.DataFrame()
    serve_team_export = pd.DataFrame()
    serve_player_export = pd.DataFrame()
    serve_effect_team_export = pd.DataFrame()
    serve_effect_player_export = pd.DataFrame()
    serve_run_team_export = pd.DataFrame()
    serve_run_player_export = pd.DataFrame()
    team_yoy_export = pd.DataFrame()
    team_name_variants_export = pd.DataFrame()
    player_name_variants_export = pd.DataFrame()
    tactical_sim_export = pd.DataFrame()
    tactical_sim_near_export = pd.DataFrame()
    tactical_sim_far_export = pd.DataFrame()
    tactical_sim_block_export = pd.DataFrame()

    tab_team, tab_player, tab_pos, tab_rank, tab_live, tab_rot, tab_lineup, tab_opp, tab_sim, tab_serve, tab_trendy, tab_names, tab_export = st.tabs(
    [
        "Zespoly",
        "Zawodnicy",
        "Pozycje",
        "Ranking SO/BP",
        "Live vs Sezon",
        "Rotacje SO/BP",
        "Synergia",
        "Profil Rywala",
        "Podobienstwo",
        "Serwis",
        "Trendy (sezony)",
        "Warianty nazw",
        "Eksport",
    ]
)

    with tab_team:
        st.subheader("Porownanie zespolow")
        if team_metrics.empty:
            st.info("Brak danych zespolowych.")
        else:
            # 1. Sortowanie i zrzucanie typów na INT (formatowanie)
            base_sorted = _fmt_int_cols(
                team_metrics.sort_values("attack_eff_pct", ascending=False),
                ["actions", "attack_t", "serve_t", "rx_t", "block_t"]
            )

            base_sorted["actions"] = pd.to_numeric(base_sorted["actions"], errors="coerce").fillna(0).round(0).astype(int)
            low_team_mask = base_sorted["actions"] < int(min_team_actions)
            hidden_team_n = int(low_team_mask.sum())
            if hide_small_samples:
                base_sorted = base_sorted[~low_team_mask].copy()
                if hidden_team_n > 0:
                    st.caption(f"Ukryto {hidden_team_n} zespol(ow) ponizej progu `actions < {int(min_team_actions)}`.")
            base_sorted["Badge proby"] = np.where(
                pd.to_numeric(base_sorted["actions"], errors="coerce").fillna(0) < int(badge_threshold_n),
                f"⚠ n<{int(badge_threshold_n)}",
                "",
            )

            if base_sorted.empty:
                st.info("Brak zespolow po zastosowaniu progu prob.")
            else:
                # 2. Dodajemy średnią ligową na koniec, żeby zawsze była na dole
                show_team = add_league_average_row(base_sorted, team_col="team_name")

                # 3. Doklejamy delty (punkty procentowe) względem średniej ligowej
                show_team = add_delta_vs_league_average(
                    show_team,
                    team_col="team_name",
                    metric_cols=[
                        "attack_kill_pct",
                        "attack_eff_pct",
                        "serve_ace_pct",
                        "rx_pos_pct",
                        "block_point_pct",
                    ],
                    rename_map={
                        "attack_kill_pct": "Δ Atak Pkt (pp)",
                        "attack_eff_pct": "Δ Atak Eff (pp)",
                        "serve_ace_pct": "Δ Serwis Ace (pp)",
                        "rx_pos_pct": "Δ Przyjecie +/# (pp)",
                        "block_point_pct": "Δ Blok Pkt (pp)",
                    },
                )

                # 4. Kolorowanie: dodatnia delta zielona, ujemna czerwona
                st.caption("Kolumny `Δ` to roznica do sredniej ligowej (w pp).")
                st.dataframe(style_avg_delta_table(show_team, team_col="team_name"), width="stretch", hide_index=True)

                teams = show_team["team_name"].astype(str).tolist()
                if len(teams) >= 2:
                    idx_a = teams.index(base_team) if base_team in teams else 0
                    opp_candidates = [x for x in teams if x != teams[idx_a]]
                    pref_b = next((x for x in selected_opponents if x in opp_candidates), opp_candidates[0])
                    c1, c2 = st.columns(2)
                    with c1:
                        team_a = st.selectbox("Zespol A", teams, index=idx_a)
                    with c2:
                        team_b_options = [x for x in teams if x != team_a]
                        idx_b = team_b_options.index(pref_b) if pref_b in team_b_options else 0
                        team_b = st.selectbox("Zespol B", team_b_options, index=idx_b)
                    cmp_df = compare_two_rows(show_team, "team_name", team_a, team_b)
                    if not cmp_df.empty:
                        st.caption("Delta liczona jako A - B.")
                        st.dataframe(cmp_df, width="stretch", hide_index=True)
            if not base_vs_df.empty:
                st.markdown(f"#### {base_team} vs wybrani rywale (SO/BP)")
                st.dataframe(
                    _fmt_int_cols(base_vs_df, ["matches_n", "so_n", "so_wins", "bp_n", "bp_wins"]),
                    width="stretch",
                    hide_index=True,
                )
            st.markdown("#### Atak po przyjeciu i kontra")
            if team_rx_counter_df.empty:
                st.info("Brak danych do tabeli atak po przyjeciu/kontra.")
            else:
                st.caption(
                    "`#`, `+`, `!`, `-` = pierwszy atak po pierwszym przyjeciu; "
                    "`KONTRA` = wszystkie ataki po D/B/F oraz po freeball/overpass (`R/` lub `E/`)."
                )
                st.dataframe(team_rx_counter_export, width="stretch", hide_index=True)

            st.markdown("#### Skutecznosc i efektywnosc ataku w rozbiciu na sety")
            if team_set_attack_df.empty:
                st.info("Brak danych ataku w setach.")
            else:
                st.dataframe(team_set_attack_export, width="stretch", hide_index=True)

            st.markdown("#### Atak w oknach punktowych (0-10, 11-19, 20+, TB 10+)")
            if team_window_attack_df.empty:
                st.info("Brak danych ataku w oknach punktowych.")
            else:
                st.dataframe(team_window_attack_export, width="stretch", hide_index=True)

            st.markdown("#### Trend skutecznosci ataku (sezon, nakladanie sezonow)")
            team_trend_options = sorted(events_scope["team_name"].dropna().astype(str).unique().tolist())
            if not team_trend_options:
                st.info("Brak zespolow do wykresu trendu.")
            else:
                season_trend_opts = sorted(
                    [x for x in events_scope["season_id"].dropna().astype(str).unique().tolist() if str(x).strip()],
                    key=_season_sort_key,
                    reverse=True,
                )
                default_trend_seasons = [s for s in selected_seasons if s in set(season_trend_opts)] if selected_seasons else season_trend_opts[:2]
                if not default_trend_seasons and season_trend_opts:
                    default_trend_seasons = season_trend_opts[:1]
                c1, c2, c3, c4 = st.columns([1.3, 1.8, 1.0, 1.0])
                with c1:
                    idx_tr_team = team_trend_options.index(base_team) if base_team in team_trend_options else 0
                    trend_team_pick = st.selectbox("Zespol (trend ataku)", team_trend_options, index=idx_tr_team, key="team_attack_trend_team")
                with c2:
                    trend_seasons_pick = st.multiselect(
                        "Sezony (trend ataku)",
                        options=season_trend_opts,
                        default=default_trend_seasons,
                        key="team_attack_trend_seasons",
                    )
                with c3:
                    trend_min_att = int(
                        st.number_input("Min Atak T/mecz", min_value=1, max_value=300, value=10, step=1, key="team_attack_trend_min_t")
                    )
                with c4:
                    trend_roll = int(st.slider("Srednia kroczaca", min_value=1, max_value=8, value=3, step=1, key="team_attack_trend_roll"))

                series_pick = st.radio(
                    "Seria wykresu",
                    options=["Skut% mecz", f"Skut% MA({trend_roll})"],
                    horizontal=True,
                    key="team_attack_trend_series",
                )
                trend_meta = files_scope[["season_id", "match_id", "match_date"]].drop_duplicates(["season_id", "match_id"], keep="last").copy()
                team_trend_df = attack_kill_trend_table(
                    events_scope,
                    trend_meta,
                    team_name=trend_team_pick,
                    position=None,
                    seasons=trend_seasons_pick if trend_seasons_pick else None,
                    min_attempts_per_match=int(trend_min_att),
                    rolling_window=int(trend_roll),
                )
                if team_trend_df.empty:
                    st.info("Brak danych trendu po aktualnych filtrach.")
                else:
                    value_col = "attack_kill_pct" if str(series_pick) == "Skut% mecz" else "attack_kill_pct_ma"
                    plot_df = team_trend_df.copy()
                    plot_df["Sezon"] = plot_df["season_id"].replace({"": "(brak)"})
                    plot = plot_df.pivot_table(index="match_no", columns="Sezon", values=value_col, aggfunc="mean").sort_index()
                    st.caption("X = numer meczu w sezonie (1..N), Y = skutecznosc ataku [%].")
                    st.line_chart(plot, width="stretch", height=320)
                    with st.expander("Szczegoly trendu zespolu", expanded=False):
                        trend_show = _fmt_int_cols(
                            plot_df[
                                [
                                    "Sezon",
                                    "match_no",
                                    "match_date",
                                    "match_id",
                                    "attack_t",
                                    "attack_kill",
                                    "attack_kill_pct",
                                    "attack_kill_pct_ma",
                                ]
                            ].copy(),
                            ["match_no", "attack_t", "attack_kill"],
                        ).rename(
                            columns={
                                "match_no": "Mecz #",
                                "match_date": "Data",
                                "match_id": "Mecz",
                                "attack_t": "Atak T",
                                "attack_kill": "Atak #",
                                "attack_kill_pct": "Skut%",
                                "attack_kill_pct_ma": f"Skut% MA({trend_roll})",
                            }
                        )
                        st.dataframe(zebra_df(trend_show), width="stretch", hide_index=True)

    with tab_player:
        st.subheader("Zawodnicy")
        st.caption("Profil 360 dla wybranego zawodnika oraz ranking liczony z calego zakresu aktualnych filtrow.")
        if player_metrics.empty:
            st.info("Brak danych zawodnikow.")
        else:
            pos_labels = {
                "przyjmujacy": "Przyjmujacy",
                "srodkowy": "Srodkowy",
                "atakujacy": "Atakujacy",
                "rozgrywajacy": "Rozgrywajacy",
                "libero": "Libero",
                "nieznana": "Nieznana",
            }
            pm_all = player_metrics.copy()
            pm_all["team_name"] = pm_all["team_name"].astype(str).str.strip()
            pm_all["player_fullname"] = pm_all["player_fullname"].map(normalize_player_name_value).astype(str).str.strip()
            pm_all["player_position"] = pm_all["player_position"].astype(str).str.strip()
            pm_all["attack_t"] = pd.to_numeric(pm_all["attack_t"], errors="coerce").fillna(0).round(0).astype(int)
            hidden_player_n = int((pm_all["attack_t"] < int(min_player_attacks)).sum())
            if hide_small_samples:
                pm_rank = pm_all[pm_all["attack_t"] >= int(min_player_attacks)].copy()
            else:
                pm_rank = pm_all.copy()
            pm_rank["Badge proby"] = np.where(
                pd.to_numeric(pm_rank["attack_t"], errors="coerce").fillna(0) < int(badge_threshold_n),
                f"⚠ n<{int(badge_threshold_n)}",
                "",
            )
            if pm_rank.empty:
                st.info("Brak zawodnikow po filtrze progu prob.")
            else:
                pm_rank = pm_rank.sort_values(["attack_eff_pct", "attack_t", "player_fullname"], ascending=[False, False, True], kind="mergesort")
                show_pm = _fmt_int_cols(pm_rank, ["attack_t", "serve_t", "rx_t", "block_t", "actions"])

                sub_profile, sub_rank, sub_compare = st.tabs(["Profil 360", "Ranking", "Porownanie"])

                with sub_profile:
                    _inject_player360_css()
                    team_opts_profile = sorted(pm_all["team_name"].dropna().astype(str).unique().tolist())
                    if not team_opts_profile:
                        st.info("Brak zespolow do profilu zawodnika.")
                    else:
                        c_sel1, c_sel2, c_sel3 = st.columns([1.2, 1.8, 0.8])
                        with c_sel1:
                            idx_profile_team = team_opts_profile.index(base_team) if base_team in team_opts_profile else 0
                            profile_team = st.selectbox("Zespol", team_opts_profile, index=idx_profile_team, key="player360_team")
                        player_pool = (
                            pm_all[pm_all["team_name"].astype(str) == str(profile_team)].copy()
                            .sort_values(["attack_t", "player_fullname"], ascending=[False, True], kind="mergesort")
                        )
                        player_opts_profile = player_pool["player_fullname"].dropna().astype(str).tolist()
                        if not player_opts_profile:
                            st.info("Brak zawodnikow w wybranym zespole.")
                        else:
                            with c_sel2:
                                profile_player = st.selectbox("Zawodnik", player_opts_profile, index=0, key="player360_player")
                            with c_sel3:
                                profile_top_n = int(st.slider("Top komb.", min_value=4, max_value=12, value=8, step=1, key="player360_topn"))
                            profile_seasons = player_available_seasons(events_scope, profile_team, profile_player)
                            latest_profile_season = profile_seasons[-1] if profile_seasons else ""
                            st.markdown("#### Filtry sezonow")
                            cmp_sel1, cmp_sel2 = st.columns(2)
                            with cmp_sel1:
                                base_season = st.selectbox(
                                    "Sezon bazowy",
                                    profile_seasons if profile_seasons else ["Brak"],
                                    index=(len(profile_seasons) - 1) if profile_seasons else 0,
                                    key=f"player360_base_{profile_team}_{profile_player}",
                                )
                                if str(base_season) == "Brak":
                                    base_season = ""
                            with cmp_sel2:
                                compare_options = ["Brak"] + [s for s in profile_seasons if str(s) != str(base_season)]
                                compare_season = st.selectbox(
                                    "Porownaj do",
                                    compare_options,
                                    index=0,
                                    key=f"player360_compare_{profile_team}_{profile_player}",
                                )
                            compare_season = "" if str(compare_season) == "Brak" else str(compare_season)
                            combo_scope = events_scope.copy()
                            season_filter_for_combo = {str(x).strip() for x in [base_season, compare_season] if str(x).strip()}
                            if season_filter_for_combo and "season_id" in combo_scope.columns:
                                combo_scope = combo_scope[
                                    combo_scope["season_id"].astype(str).str.strip().isin(season_filter_for_combo)
                                ].copy()
                            attack_combo_options = player_attack_combination_options(combo_scope, profile_team, profile_player)
                            attack_skill_options = ["Wszystkie"] + [ATTACK_SKILL_TYPE_LABELS[k] for k in ["H", "P", "T"]]
                            blockers_options = ["Wszyscy"] + [ATTACK_BLOCKERS_LABELS[k] for k in ["0", "1", "2", "3"]]
                            combo_options_ui = ["Wszystkie"] + attack_combo_options
                            attack_skill_key = f"player360_attack_skill_{profile_team}_{profile_player}"
                            blockers_key = f"player360_attack_blockers_{profile_team}_{profile_player}"
                            combo_key = f"player360_attack_combo_{profile_team}_{profile_player}"
                            if str(st.session_state.get(attack_skill_key, "Wszystkie")) not in attack_skill_options:
                                st.session_state[attack_skill_key] = "Wszystkie"
                            if str(st.session_state.get(blockers_key, "Wszyscy")) not in blockers_options:
                                st.session_state[blockers_key] = "Wszyscy"
                            if str(st.session_state.get(combo_key, "Wszystkie")) not in combo_options_ui:
                                st.session_state[combo_key] = "Wszystkie"
                            attack_skill_pick_label = str(st.session_state.get(attack_skill_key, "Wszystkie"))
                            blockers_pick_label = str(st.session_state.get(blockers_key, "Wszyscy"))
                            attack_combo_pick = str(st.session_state.get(combo_key, "Wszystkie"))
                            attack_skill_type = next(
                                (k for k, v in ATTACK_SKILL_TYPE_LABELS.items() if v == attack_skill_pick_label),
                                "",
                            )
                            blockers_filter = next(
                                (k for k, v in ATTACK_BLOCKERS_LABELS.items() if v == blockers_pick_label),
                                "",
                            )
                            combination_filter = "" if str(attack_combo_pick) == "Wszystkie" else str(attack_combo_pick).strip().upper()
                            display_season = str(base_season).strip() if str(base_season).strip() else latest_profile_season
                            player360_bundle = get_player360_bundle(
                                analysis_scope_key=analysis_scope_key,
                                events_scope=events_scope,
                                files_scope=files_scope,
                                team_name=profile_team,
                                player_name=profile_player,
                                base_season=display_season,
                                compare_season=compare_season,
                                top_n=int(profile_top_n),
                                min_player_attacks=int(min_player_attacks),
                                attack_skill_type=attack_skill_type,
                                blockers_filter=blockers_filter,
                                combination_filter=combination_filter,
                            )
                            profile_summary = player360_bundle["profile_summary"]
                            player_breakdown_df = player360_bundle["player_breakdown_df"]
                            player_combo_df = player360_bundle["player_combo_df"]
                            player_phase_df = player360_bundle["player_phase_df"]
                            player_direction_df = player360_bundle["player_direction_df"]
                            player_rx_df = player360_bundle["player_rx_df"]
                            player_match_log_df = player360_bundle["player_match_log_df"]
                            player_context_df = player360_bundle["player_context_df"]
                            player_pos_code = str(player360_bundle["player_pos_code"])
                            mb_summary_df = player360_bundle["mb_summary_df"]
                            mb_matrix_df = player360_bundle["mb_matrix_df"]
                            mb_detail_df = player360_bundle["mb_detail_df"]
                            rx_zone_df = player360_bundle["rx_zone_df"]
                            rx_sideout_df = player360_bundle["rx_sideout_df"]
                            cmp_enabled = bool(player360_bundle["cmp_enabled"])
                            cmp_metrics_all_df = player360_bundle["cmp_metrics_all_df"]
                            cmp_attack_df = player360_bundle["cmp_attack_df"]
                            cmp_combo_df = player360_bundle["cmp_combo_df"]
                            cmp_phase_df = player360_bundle["cmp_phase_df"]
                            cmp_direction_df = player360_bundle["cmp_direction_df"]
                            cmp_rx_type_df = player360_bundle["cmp_rx_type_df"]
                            rx_t_profile_int = int(player360_bundle["rx_t_profile_int"])

                            position_name = pos_labels.get(player_pos_code, player_pos_code)
                            jersey_txt = f"#{str(profile_summary.get('player_number')).strip()} " if str(profile_summary.get("player_number", "")).strip() else ""
                            season_display_txt = str(display_season).strip() if str(display_season).strip() else ((profile_seasons[-1] if profile_seasons else "") or "biezacy scope")
                            if cmp_enabled:
                                seasons_txt = f"Sezon bazowy: {season_display_txt} | Porownaj do: {str(compare_season)}"
                            else:
                                seasons_txt = f"Sezon bazowy: {season_display_txt}"
                            st.markdown(
                                f"""
                                <div class="player360-title">{jersey_txt}{str(profile_player).upper()}</div>
                                <div class="player360-subtitle">{profile_team} | {position_name} | {seasons_txt}</div>
                                <div class="player360-badge-row"><span class="player360-badge">Sezon bazowy: {season_display_txt}</span></div>
                                """,
                                unsafe_allow_html=True,
                            )

                            k1, k2, k3, k4, k5, k6 = st.columns(6)
                            k1.metric("Mecze", _fmt_display(profile_summary.get("matches_n"), "int"))
                            k2.metric("Sety", _fmt_display(profile_summary.get("sets_n"), "int"))
                            k3.metric("Punkty", _fmt_display(profile_summary.get("points_n"), "int"))
                            k4.metric("Bledy", _fmt_display(profile_summary.get("errors_n"), "int"))
                            k5.metric("Akcje", _fmt_display(profile_summary.get("actions_n"), "int"))
                            k6.metric("Pkt/set", _fmt_display(profile_summary.get("points_per_set"), "float2"))

                            if cmp_enabled:
                                st.caption(f"Delta sezon = {season_display_txt} minus {str(compare_season)}. Tabele pokazuja sezon bazowy i jedna kolumne roznicy.")
                                st.caption("`Vs pozycja`, trend, moduly pozycyjne i match log sa liczone dla sezonu bazowego.")
                            else:
                                st.caption(f"Profil pokazuje sezon bazowy {season_display_txt}. Aby zobaczyc roznice, wybierz sezon w polu `Porownaj do`.")

                            col_left, col_mid, col_right = st.columns([0.95, 1.35, 1.05])
                            with col_left:
                                st.markdown("#### Profil")
                                profile_kv = _kv_table(
                                    [
                                        ("Mecze", profile_summary.get("matches_n"), "int"),
                                        ("Sety", profile_summary.get("sets_n"), "int"),
                                        ("Punkty", profile_summary.get("points_n"), "int"),
                                        ("Bledy", profile_summary.get("errors_n"), "int"),
                                        ("Akcje", profile_summary.get("actions_n"), "int"),
                                        ("Pkt/set", profile_summary.get("points_per_set"), "float2"),
                                    ]
                                )
                                if cmp_enabled:
                                    profile_kv = _kv_table_with_compare_delta(
                                        profile_kv,
                                        cmp_metrics_all_df,
                                        ["Mecze", "Sety", "Punkty", "Bledy", "Akcje", "Pkt/set"],
                                    )
                                st.dataframe(zebra_df(profile_kv), width="stretch", hide_index=True)
                                st.markdown("#### Atak")
                                attack_kv = _kv_table(
                                    [
                                        ("Atak T", profile_summary.get("attack_t"), "int"),
                                        ("Skut%", profile_summary.get("attack_kill_pct"), "pct"),
                                        ("Eff%", profile_summary.get("attack_eff_pct"), "pct"),
                                        ("% Bledow", profile_summary.get("attack_err_pct"), "pct"),
                                        ("% Zablok.", profile_summary.get("attack_block_pct"), "pct"),
                                    ]
                                )
                                if cmp_enabled:
                                    attack_kv = _kv_table_with_compare_delta(
                                        attack_kv,
                                        cmp_metrics_all_df,
                                        ["Atak T", "Atak Skut%", "Atak Eff%", "% Bledow ataku", "% Zablok."],
                                        {
                                            "Atak Skut%": "Skut%",
                                            "Atak Eff%": "Eff%",
                                            "% Bledow ataku": "% Bledow",
                                        },
                                    )
                                st.dataframe(zebra_df(attack_kv), width="stretch", hide_index=True)
                                st.markdown("#### Serwis")
                                serve_kv = _kv_table(
                                    [
                                        ("Serwis T", profile_summary.get("serve_t"), "int"),
                                        ("Ace%", profile_summary.get("serve_ace_pct"), "pct"),
                                        ("% Bledow", profile_summary.get("serve_err_pct"), "pct"),
                                        ("Eff%", profile_summary.get("serve_eff_pct"), "pct"),
                                        ("Sr. km/h", profile_summary.get("serve_speed_avg"), "float2"),
                                    ]
                                )
                                if cmp_enabled:
                                    serve_kv = _kv_table_with_compare_delta(
                                        serve_kv,
                                        cmp_metrics_all_df,
                                        ["Serwis T", "Ace%", "Err% serwisu", "Eff% serwisu", "Sr. km/h"],
                                        {
                                            "Err% serwisu": "% Bledow",
                                            "Eff% serwisu": "Eff%",
                                        },
                                    )
                                st.dataframe(zebra_df(serve_kv), width="stretch", hide_index=True)
                                if rx_t_profile_int > 0:
                                    st.markdown("#### Przyjecie")
                                    rx_kv = _kv_table(
                                        [
                                            ("Przyjecie T", profile_summary.get("rx_t"), "int"),
                                            ("+/#%", profile_summary.get("rx_pos_pct"), "pct"),
                                            ("#%", profile_summary.get("rx_exc_pct"), "pct"),
                                            ("=%", profile_summary.get("rx_err_pct"), "pct"),
                                        ]
                                    )
                                    if cmp_enabled:
                                        rx_kv = _kv_table_with_compare_delta(
                                            rx_kv,
                                            cmp_metrics_all_df,
                                            ["Przyjecie T", "Przyjecie +/#%", "Przyjecie #%", "Przyjecie =%"],
                                            {
                                                "Przyjecie +/#%": "+/#%",
                                                "Przyjecie #%": "#%",
                                                "Przyjecie =%": "=%",
                                            },
                                        )
                                    st.dataframe(zebra_df(rx_kv), width="stretch", hide_index=True)
                                st.markdown("#### Blok")
                                block_kv = _kv_table(
                                    [
                                        ("Blok T", profile_summary.get("block_t"), "int"),
                                        ("Blok pkt", profile_summary.get("block_point"), "int"),
                                        ("Blok pkt%", profile_summary.get("block_point_pct"), "pct"),
                                        ("Blok pkt/set", profile_summary.get("block_points_per_set"), "float2"),
                                    ]
                                )
                                if cmp_enabled:
                                    block_kv = _kv_table_with_compare_delta(
                                        block_kv,
                                        cmp_metrics_all_df,
                                        ["Blok T", "Blok pkt", "Blok pkt%", "Blok pkt/set"],
                                    )
                                st.dataframe(zebra_df(block_kv), width="stretch", hide_index=True)

                            with col_mid:
                                st.caption(f"⚠ = mala proba (n < {int(badge_threshold_n)})")
                                mid_tab_attack, mid_tab_combo, mid_tab_phase, mid_tab_dir = st.tabs(
                                    ["Sytuacje", "Kombinacje", "Fazy", "Kierunki"]
                                )

                                with mid_tab_attack:
                                    st.markdown("#### Atak wg sytuacji")
                                    if player_breakdown_df.empty:
                                        st.info("Brak atakow do profilu sytuacyjnego.")
                                    else:
                                        attack_show = _fmt_int_cols(
                                            player_breakdown_df.rename(
                                                columns={
                                                    "skill": "Skill",
                                                    "attempts": "T",
                                                    "skut_pct": "A%",
                                                    "eff_pct": "E%",
                                                }
                                            )[["Skill", "T", "A%", "E%"]].copy(),
                                            ["T"],
                                        )
                                        attack_show = _with_sample_badge(attack_show, "T", int(badge_threshold_n))
                                        if cmp_enabled:
                                            attack_show = _table_with_delta_text(
                                                attack_show,
                                                cmp_attack_df,
                                                "Skill",
                                                [
                                                    ("Delta T", "T", "int"),
                                                    ("Delta Skut (pp)", "A", "pp"),
                                                    ("Delta Eff (pp)", "E", "pp"),
                                                ],
                                                delta_col="Δ",
                                            )
                                        st.dataframe(
                                            _style_gradient(
                                                attack_show,
                                                [
                                                    (["A%", "E%"], "RdYlGn", 0.0, 100.0),
                                                ],
                                            ),
                                            width="stretch",
                                            hide_index=True,
                                        )

                                with mid_tab_combo:
                                    st.markdown("#### Kombinacje")
                                    if player_combo_df.empty:
                                        st.info("Brak rozpoznanych kombinacji ataku.")
                                    else:
                                        combo_show = _fmt_int_cols(
                                            player_combo_df.rename(
                                                columns={
                                                    "combination": "Kombinacja",
                                                    "attempts": "T",
                                                    "skut_pct": "A%",
                                                    "eff_pct": "E%",
                                                }
                                            )[["Kombinacja", "T", "A%", "E%"]].copy(),
                                            ["T"],
                                        )
                                        combo_show = _with_sample_badge(combo_show, "T", int(badge_threshold_n))
                                        if cmp_enabled:
                                            combo_show = _table_with_delta_text(
                                                combo_show,
                                                cmp_combo_df,
                                                "Kombinacja",
                                                [
                                                    ("Delta T", "T", "int"),
                                                    ("Delta ATAK (pp)", "A", "pp"),
                                                    ("Delta EFF (pp)", "E", "pp"),
                                                ],
                                                delta_col="Δ",
                                            )
                                        st.dataframe(
                                            _style_gradient(
                                                combo_show,
                                                [
                                                    (["A%", "E%"], "RdYlGn", 0.0, 100.0),
                                                ],
                                            ),
                                            width="stretch",
                                            hide_index=True,
                                        )

                                with mid_tab_phase:
                                    st.markdown("#### Fazy seta")
                                    if player_phase_df.empty:
                                        st.info("Brak danych ataku w fazach seta.")
                                    else:
                                        phase_show = _fmt_int_cols(
                                            player_phase_df.rename(
                                                columns={
                                                    "phase": "Faza",
                                                    "attempts": "T",
                                                    "skut_pct": "A%",
                                                    "eff_pct": "E%",
                                                }
                                            )[["Faza", "T", "A%", "E%"]].copy(),
                                            ["T"],
                                        )
                                        phase_show = _with_sample_badge(phase_show, "T", int(badge_threshold_n))
                                        if cmp_enabled:
                                            phase_show = _table_with_delta_text(
                                                phase_show,
                                                cmp_phase_df,
                                                "Faza",
                                                [
                                                    ("Delta T", "T", "int"),
                                                    ("Delta ATAK (pp)", "A", "pp"),
                                                    ("Delta EFF (pp)", "E", "pp"),
                                                ],
                                                delta_col="Δ",
                                            )
                                        st.dataframe(
                                            _style_gradient(
                                                phase_show,
                                                [
                                                    (["A%", "E%"], "RdYlGn", 0.0, 100.0),
                                                ],
                                            ),
                                            width="stretch",
                                            hide_index=True,
                                        )

                                with mid_tab_dir:
                                    st.markdown("#### Kierunki ataku (endZone)")
                                    attf_sel1, attf_sel2, attf_sel3 = st.columns(3)
                                    with attf_sel1:
                                        attack_skill_pick_label = st.selectbox(
                                            "Rodzaj ataku (skillType)",
                                            options=attack_skill_options,
                                            index=attack_skill_options.index(str(st.session_state.get(attack_skill_key, "Wszystkie"))),
                                            key=attack_skill_key,
                                        )
                                    with attf_sel2:
                                        blockers_pick_label = st.selectbox(
                                            "Blok rywala (players)",
                                            options=blockers_options,
                                            index=blockers_options.index(str(st.session_state.get(blockers_key, "Wszyscy"))),
                                            key=blockers_key,
                                        )
                                    with attf_sel3:
                                        attack_combo_pick = st.selectbox(
                                            "Kombinacja ataku",
                                            options=combo_options_ui,
                                            index=combo_options_ui.index(str(st.session_state.get(combo_key, "Wszystkie"))),
                                            key=combo_key,
                                        )
                                    dir_filter_parts = []
                                    if attack_skill_type:
                                        dir_filter_parts.append(_attack_skill_type_label(attack_skill_type))
                                    else:
                                        dir_filter_parts.append("Wszystkie typy")
                                    if blockers_filter:
                                        dir_filter_parts.append(_attack_blockers_label(blockers_filter))
                                    else:
                                        dir_filter_parts.append("Wszyscy blokujacy")
                                    if combination_filter:
                                        dir_filter_parts.append(f"Komb.: {combination_filter}")
                                    else:
                                        dir_filter_parts.append("Wszystkie kombinacje")
                                    st.caption(
                                        " | ".join(dir_filter_parts)
                                        + ". `endZone` = kierunek ataku, `skillType` i `players` z VSM."
                                    )
                                    if player_direction_df.empty:
                                        st.info("Brak danych kierunku ataku po aktualnych filtrach.")
                                    else:
                                        dir_map_col, dir_tbl_col = st.columns([1.12, 0.88])
                                        direction_show = _fmt_int_cols(
                                            player_direction_df.rename(
                                                columns={
                                                    "end_zone": "Kierunek",
                                                    "attempts": "T",
                                                    "skut_pct": "A%",
                                                    "eff_pct": "E%",
                                                }
                                            )[["Kierunek", "T", "A%", "E%"]].copy(),
                                            ["Kierunek", "T"],
                                        )
                                        direction_show = _with_sample_badge(direction_show, "T", int(badge_threshold_n))
                                        if cmp_enabled:
                                            direction_show = _table_with_delta_text(
                                                direction_show,
                                                cmp_direction_df,
                                                "Kierunek",
                                                [
                                                    ("Delta T", "T", "int"),
                                                    ("Delta ATAK (pp)", "A", "pp"),
                                                    ("Delta EFF (pp)", "E", "pp"),
                                                ],
                                                delta_col="Δ",
                                            )
                                        with dir_map_col:
                                            st.caption(f"Mapa dla sezonu bazowego: {season_display_txt}")
                                            fig_dir = build_attack_endzone_heat_figure(
                                                player_direction_df,
                                                title="Heat endZone",
                                                subtitle="Kolor = E%, opis = E% + T + A%",
                                            )
                                            if fig_dir is not None:
                                                st.pyplot(fig_dir, width="stretch")
                                                try:
                                                    import matplotlib.pyplot as plt

                                                    plt.close(fig_dir)
                                                except Exception:
                                                    pass
                                        with dir_tbl_col:
                                            st.dataframe(
                                                _style_gradient(
                                                    direction_show,
                                                    [
                                                        (["A%", "E%"], "RdYlGn", 0.0, 100.0),
                                                    ],
                                                ),
                                                width="stretch",
                                                hide_index=True,
                                            )

                            with col_right:
                                st.markdown("#### Vs pozycja")
                                st.markdown(_player360_base_badge_html(season_display_txt), unsafe_allow_html=True)
                                if player_context_df.empty:
                                    st.info("Brak kontekstu pozycyjnego po aktualnych filtrach.")
                                else:
                                    context_show = player_context_df.rename(
                                        columns={
                                            "metric": "Metryka",
                                            "player_value": "Zawodnik",
                                            "position_avg": "Srednia pozycji",
                                            "delta_pp": "Delta (pp)",
                                            "percentile": "Percentyl",
                                        }
                                    ).copy()
                                    st.dataframe(
                                        _style_gradient(
                                            context_show,
                                            [
                                                (["Delta (pp)"], "RdYlGn", -20.0, 20.0),
                                                (["Percentyl"], "Blues", 0.0, 100.0),
                                            ],
                                        ),
                                        width="stretch",
                                        hide_index=True,
                                    )

                                st.markdown("#### Trend mecz po meczu")
                                if player_match_log_df.empty:
                                    st.info("Brak logu meczowego.")
                                else:
                                    trend_df = player_match_log_df.copy()
                                    trend_df["season_sort"] = trend_df["season_id"].map(_season_sort_key)
                                    trend_df["match_date_dt"] = pd.to_datetime(trend_df["match_date"], errors="coerce")
                                    trend_df = trend_df.sort_values(["season_sort", "season_id", "match_date_dt", "match_id"], kind="mergesort")
                                    trend_labels, trend_specs = _player_trend_view_specs(player_pos_code, trend_df)
                                    if not trend_labels:
                                        st.info("Brak metryk do trendu po aktualnych filtrach.")
                                    else:
                                        trend_key = f"player360_trend_view_{profile_team}_{profile_player}_{season_display_txt}"
                                        default_trend = str(st.session_state.get(trend_key, trend_labels[0]))
                                        if default_trend not in trend_labels:
                                            default_trend = trend_labels[0]
                                        if len(trend_labels) > 1:
                                            trend_pick = st.selectbox(
                                                "Widok trendu",
                                                options=trend_labels,
                                                index=trend_labels.index(default_trend),
                                                key=trend_key,
                                            )
                                        else:
                                            trend_pick = trend_labels[0]
                                            st.caption(f"Widok: {trend_pick}")
                                        plot_cols = trend_specs.get(trend_pick, {})
                                        plot_df = trend_df[["match_no"] + list(plot_cols.values())].copy().set_index("match_no")
                                        plot_df = plot_df.rename(columns={v: k for k, v in plot_cols.items()})
                                        st.line_chart(plot_df, width="stretch", height=260)

                                if not player_rx_df.empty and rx_t_profile_int > 0:
                                    st.markdown(f"#### Przyjecie wg typu zagrywki {_serve_type_tooltip_html()}", unsafe_allow_html=True)
                                    rx_raw_types = set(player_rx_df["serve_type"].astype(str).tolist()) if "serve_type" in player_rx_df.columns else set()
                                    if cmp_enabled and cmp_rx_type_df is not None and not cmp_rx_type_df.empty and "Typ" in cmp_rx_type_df.columns:
                                        rx_raw_types |= set(cmp_rx_type_df["Typ"].astype(str).tolist())
                                    show_unk_rx = False
                                    if "UNK" in rx_raw_types:
                                        show_unk_rx = st.toggle(
                                            "Pokaz UNK (jakosc danych)",
                                            value=False,
                                            key=f"player360_rx_unk_{profile_team}_{profile_player}_{season_display_txt}",
                                        )
                                        if not show_unk_rx:
                                            st.caption("UNK ukryte domyslnie. Wlacz przelacznik, jesli chcesz sprawdzic jakosc tagowania typu zagrywki.")
                                    rx_show = _fmt_int_cols(
                                        player_rx_df.rename(
                                            columns={
                                                "serve_type": "Typ",
                                                "rx_t": "T",
                                                "rx_pos_pct": "Rec. +/#",
                                                "rx_exc_pct": "Rec. #",
                                            }
                                        )[["Typ", "T", "Rec. +/#", "Rec. #"]].copy(),
                                        ["T"],
                                    )
                                    rx_show = _with_sample_badge(rx_show, "T", int(badge_threshold_n))
                                    if not show_unk_rx:
                                        rx_show = rx_show[rx_show["Typ"].astype(str) != "UNK"].copy()
                                    rx_show["Typ"] = rx_show["Typ"].map(_serve_type_label)
                                    if cmp_enabled:
                                        cmp_rx_show = cmp_rx_type_df.copy()
                                        if not show_unk_rx and not cmp_rx_show.empty and "Typ" in cmp_rx_show.columns:
                                            cmp_rx_show = cmp_rx_show[cmp_rx_show["Typ"].astype(str) != "UNK"].copy()
                                        if not cmp_rx_show.empty:
                                            cmp_rx_show["Typ"] = cmp_rx_show["Typ"].map(_serve_type_label)
                                            rx_show = _table_with_delta_text(
                                                rx_show,
                                                cmp_rx_show,
                                                "Typ",
                                                [
                                                    ("Delta TOT", "T", "int"),
                                                    ("Delta Rec. +/# (pp)", "Rec. +/#", "pp"),
                                                    ("Delta Rec. # (pp)", "Rec. #", "pp"),
                                                ],
                                                delta_col="Δ",
                                            )
                                    st.dataframe(
                                        _style_gradient(
                                            rx_show,
                                            [
                                                (["Rec. +/#", "Rec. #"], "RdYlGn", 0.0, 100.0),
                                            ],
                                        ),
                                        width="stretch",
                                        hide_index=True,
                                    )

                            if player_pos_code == "srodkowy":
                                st.markdown("#### Modul pozycyjny: blok srodkowego")
                                st.markdown(_player360_base_badge_html(season_display_txt), unsafe_allow_html=True)
                                mb_col1, mb_col2 = st.columns([0.95, 1.35])
                                with mb_col1:
                                    if mb_summary_df.empty:
                                        st.info("Brak akcji bloku do modulu srodkowego.")
                                    else:
                                        mb_summary_show = _fmt_int_cols(mb_summary_df.copy(), ["TOT"])
                                        mb_summary_show = _with_sample_badge(mb_summary_show, "TOT", int(badge_threshold_n))
                                        st.dataframe(
                                            _style_gradient(
                                                mb_summary_show,
                                                [
                                                    (["B#", "B+"], "RdYlGn", 0.0, 100.0),
                                                    (["B="], "YlOrRd", 0.0, 40.0),
                                                ],
                                            ),
                                            width="stretch",
                                            hide_index=True,
                                        )
                                    if not mb_detail_df.empty:
                                        st.markdown("##### Rywal: kombinacja i strefa")
                                        mb_detail_show = _fmt_int_cols(mb_detail_df.copy(), ["Strefa", "TOT"])
                                        mb_detail_show = _with_sample_badge(mb_detail_show, "TOT", int(badge_threshold_n))
                                        st.dataframe(
                                            _style_gradient(
                                                mb_detail_show,
                                                [
                                                    (["B#", "B+"], "RdYlGn", 0.0, 100.0),
                                                    (["B="], "YlOrRd", 0.0, 40.0),
                                                ],
                                            ),
                                            width="stretch",
                                            hide_index=True,
                                            height=320,
                                        )
                                with mb_col2:
                                    if not mb_matrix_df.empty:
                                        st.markdown("##### Blok wg strefy ataku rywala")
                                        st.dataframe(
                                            _style_gradient(
                                                mb_matrix_df.copy(),
                                                [
                                                    ([c for c in mb_matrix_df.columns if c.endswith("B#") or c.endswith("B+")], "RdYlGn", 0.0, 100.0),
                                                    ([c for c in mb_matrix_df.columns if c.endswith("B=")], "YlOrRd", 0.0, 40.0),
                                                ],
                                            ),
                                            width="stretch",
                                            hide_index=True,
                                        )
                                    st.caption("QUICK: X5/X6/X8/XP/XB | MB: XC/X1/X2/X7 | HIGH: tylko kombinacje V* w strefach 2/3/4. B# = punkt blokiem, B+ = pozytywny dotyk, B= = blad bloku.")

                            if player_pos_code in {"przyjmujacy", "libero"}:
                                st.markdown("#### Modul pozycyjny: przyjecie")
                                st.markdown(_player360_base_badge_html(season_display_txt), unsafe_allow_html=True)
                                rxm_col1, rxm_col2 = st.columns([0.9, 1.1])
                                with rxm_col1:
                                    if rx_zone_df.empty:
                                        st.info("Brak danych przyjecia wg strefy.")
                                    else:
                                        st.caption("Strefa = skad zawodnik przyjmowal (start_zone), nie dokad skierowal pilke.")
                                        rx_zone_show = _fmt_int_cols(rx_zone_df.copy(), ["Strefa", "TOT"])
                                        rx_zone_show = _with_sample_badge(rx_zone_show, "TOT", int(badge_threshold_n))
                                        st.dataframe(
                                            _style_gradient(
                                                rx_zone_show,
                                                [
                                                    (["Rec. +/#", "Rec. #", "Rec. !"], "RdYlGn", 0.0, 100.0),
                                                    (["Rec. /", "Rec. ="], "YlOrRd", 0.0, 30.0),
                                                ],
                                            ),
                                            width="stretch",
                                            hide_index=True,
                                        )
                                with rxm_col2:
                                    if rx_sideout_df.empty:
                                        st.info("Brak danych SO po wlasnym przyjeciu.")
                                    else:
                                        rx_sideout_show = _fmt_int_cols(rx_sideout_df.copy(), ["Rec T", "SO Atak T"])
                                        rx_sideout_show = _with_sample_badge(rx_sideout_show, "SO Atak T", int(badge_threshold_n))
                                        st.dataframe(
                                            _style_gradient(
                                                rx_sideout_show,
                                                [
                                                    (["SO Skut%", "SO Eff%"], "RdYlGn", 0.0, 100.0),
                                                    (["% ZABLK.", "% BLEDOW"], "YlOrRd", 0.0, 35.0),
                                                ],
                                            ),
                                            width="stretch",
                                            hide_index=True,
                                        )
                                    st.caption("SO Atak T = pierwszy atak zespolu po przyjeciu tego zawodnika.")

                            st.markdown("#### Match log")
                            if player_match_log_df.empty:
                                st.info("Brak meczow do logu.")
                            else:
                                match_log_show = _fmt_int_cols(
                                    player_match_log_df[
                                        [
                                            "season_id",
                                            "match_date",
                                            "opponent",
                                            "location",
                                            "sets_n",
                                            "points_n",
                                            "attack_t",
                                            "attack_kill_pct",
                                            "attack_eff_pct",
                                            "serve_t",
                                            "serve_ace_pct",
                                            "rx_t",
                                            "rx_pos_pct",
                                            "block_point",
                                        ]
                                    ].rename(
                                        columns={
                                            "season_id": "Sezon",
                                            "match_date": "Data",
                                            "opponent": "Rywal",
                                            "location": "Miejsce",
                                            "sets_n": "Sety",
                                            "points_n": "Pkt",
                                            "attack_t": "Atak T",
                                            "attack_kill_pct": "Skut%",
                                            "attack_eff_pct": "Eff%",
                                            "serve_t": "Serwis T",
                                            "serve_ace_pct": "Ace%",
                                            "rx_t": "Rec. T",
                                            "rx_pos_pct": "Rec. +/#%",
                                            "block_point": "Blok pkt",
                                        }
                                    ).copy(),
                                    ["Sety", "Pkt", "Atak T", "Serwis T", "Rec. T", "Blok pkt"],
                                )
                                st.dataframe(
                                    zebra_df(match_log_show.sort_values(["Sezon", "Data"], ascending=[False, False], kind="mergesort")),
                                    width="stretch",
                                    hide_index=True,
                                    height=360,
                                )

                with sub_rank:
                    st.markdown("#### Ranking zawodnikow")
                    if hide_small_samples and hidden_player_n > 0:
                        st.caption(f"Ukryto {hidden_player_n} zawodnik(ow) ponizej progu `attack_t < {int(min_player_attacks)}`.")
                    st.dataframe(show_pm, width="stretch", hide_index=True)

                with sub_compare:
                    st.markdown("#### Porownanie 1:1")
                    labels = (
                        show_pm["team_name"].astype(str)
                        + " | "
                        + show_pm["player_fullname"].astype(str)
                        + " | "
                        + show_pm["player_position"].astype(str)
                    ).tolist()
                    if len(labels) < 2:
                        st.info("Za malo zawodnikow do porownania.")
                    else:
                        c1, c2 = st.columns(2)
                        with c1:
                            la = st.selectbox("Zawodnik A", labels, index=0, key="player_compare_a")
                        with c2:
                            lb = st.selectbox("Zawodnik B", [x for x in labels if x != la], index=0, key="player_compare_b")
                        ia = labels.index(la)
                        ib = labels.index(lb)
                        row_a = show_pm.iloc[[ia]].copy().assign(entity=la)
                        row_b = show_pm.iloc[[ib]].copy().assign(entity=lb)
                        cmp_p = compare_two_rows(pd.concat([row_a, row_b], ignore_index=True), "entity", la, lb)
                        if cmp_p.empty:
                            st.info("Brak danych do porownania.")
                        else:
                            st.caption("Delta liczona jako A - B.")
                            st.dataframe(cmp_p, width="stretch", hide_index=True)

    with tab_pos:
        st.subheader("Porownanie pozycji")
        if position_metrics.empty:
            st.info("Brak danych pozycyjnych.")
        else:
            pos = position_metrics.copy()
            pos["player_position"] = pd.Categorical(pos["player_position"], categories=ROLE_ORDER, ordered=True)
            pos = pos.sort_values(["team_name", "player_position"])
            show_pos = _fmt_int_cols(pos, ["attack_t", "serve_t", "rx_t", "block_t", "actions"])
            st.dataframe(show_pos, width="stretch", hide_index=True)

            teams = sorted(show_pos["team_name"].astype(str).unique().tolist())
            pos_list = [p for p in ROLE_ORDER if p in set(show_pos["player_position"].astype(str))]
            if len(teams) >= 2 and pos_list:
                c1, c2, c3 = st.columns(3)
                with c1:
                    p_pick = st.selectbox("Pozycja", pos_list, index=0)
                with c2:
                    ta = st.selectbox("Zespol A (pozycja)", teams, index=0)
                with c3:
                    tb = st.selectbox("Zespol B (pozycja)", [x for x in teams if x != ta], index=0)

                tmp = show_pos[show_pos["player_position"].astype(str) == str(p_pick)].copy()
                cmp_pos = compare_two_rows(tmp, "team_name", ta, tb)
                if not cmp_pos.empty:
                    st.caption("Delta liczona jako A - B dla wybranej pozycji.")
                    st.dataframe(cmp_pos, width="stretch", hide_index=True)

            st.markdown("#### Trend skutecznosci ataku wg pozycji (sezon, nakladanie sezonow)")
            pos_team_options = sorted(events_scope["team_name"].dropna().astype(str).unique().tolist())
            pos_trend_opts = sorted(
                [
                    x
                    for x in events_scope.loc[events_scope["skill"].astype(str) == "A", "player_position"]
                    .dropna()
                    .astype(str)
                    .unique()
                    .tolist()
                    if x in set(ROLE_ORDER)
                ],
                key=lambda x: ROLE_ORDER.index(x) if x in ROLE_ORDER else 999,
            )
            season_trend_opts_pos = sorted(
                [x for x in events_scope["season_id"].dropna().astype(str).unique().tolist() if str(x).strip()],
                key=_season_sort_key,
                reverse=True,
            )
            if not pos_team_options or not pos_trend_opts:
                st.info("Brak danych do trendu pozycyjnego.")
            else:
                default_trend_seasons_pos = (
                    [s for s in selected_seasons if s in set(season_trend_opts_pos)] if selected_seasons else season_trend_opts_pos[:2]
                )
                if not default_trend_seasons_pos and season_trend_opts_pos:
                    default_trend_seasons_pos = season_trend_opts_pos[:1]
                c1, c2, c3, c4, c5 = st.columns([1.2, 1.1, 1.6, 0.9, 0.9])
                with c1:
                    idx_pt = pos_team_options.index(base_team) if base_team in pos_team_options else 0
                    trend_team_pos = st.selectbox("Zespol (trend pozycji)", pos_team_options, index=idx_pt, key="pos_attack_trend_team")
                with c2:
                    trend_pos_pick = st.selectbox("Pozycja (trend)", pos_trend_opts, index=0, key="pos_attack_trend_pos")
                with c3:
                    trend_seasons_pos = st.multiselect(
                        "Sezony (trend pozycji)",
                        options=season_trend_opts_pos,
                        default=default_trend_seasons_pos,
                        key="pos_attack_trend_seasons",
                    )
                with c4:
                    trend_min_att_pos = int(
                        st.number_input("Min Atak T/mecz (poz.)", min_value=1, max_value=300, value=8, step=1, key="pos_attack_trend_min_t")
                    )
                with c5:
                    trend_roll_pos = int(st.slider("MA (poz.)", min_value=1, max_value=8, value=3, step=1, key="pos_attack_trend_roll"))

                series_pick_pos = st.radio(
                    "Seria wykresu (pozycja)",
                    options=["Skut% mecz", f"Skut% MA({trend_roll_pos})"],
                    horizontal=True,
                    key="pos_attack_trend_series",
                )
                trend_meta_pos = files_scope[["season_id", "match_id", "match_date"]].drop_duplicates(["season_id", "match_id"], keep="last").copy()
                pos_trend_df = attack_kill_trend_table(
                    events_scope,
                    trend_meta_pos,
                    team_name=trend_team_pos,
                    position=trend_pos_pick,
                    seasons=trend_seasons_pos if trend_seasons_pos else None,
                    min_attempts_per_match=int(trend_min_att_pos),
                    rolling_window=int(trend_roll_pos),
                )
                if pos_trend_df.empty:
                    st.info("Brak danych trendu pozycyjnego po aktualnych filtrach.")
                else:
                    value_col_pos = "attack_kill_pct" if str(series_pick_pos) == "Skut% mecz" else "attack_kill_pct_ma"
                    plot_df_pos = pos_trend_df.copy()
                    plot_df_pos["Sezon"] = plot_df_pos["season_id"].replace({"": "(brak)"})
                    plot_pos = plot_df_pos.pivot_table(index="match_no", columns="Sezon", values=value_col_pos, aggfunc="mean").sort_index()
                    st.caption(
                        f"Trend dla: {trend_team_pos} | {trend_pos_pick}. "
                        "X = numer meczu w sezonie (1..N), Y = skutecznosc ataku [%]."
                    )
                    st.line_chart(plot_pos, width="stretch", height=320)
                    with st.expander("Szczegoly trendu pozycji", expanded=False):
                        trend_show_pos = _fmt_int_cols(
                            plot_df_pos[
                                [
                                    "Sezon",
                                    "match_no",
                                    "match_date",
                                    "match_id",
                                    "attack_t",
                                    "attack_kill",
                                    "attack_kill_pct",
                                    "attack_kill_pct_ma",
                                ]
                            ].copy(),
                            ["match_no", "attack_t", "attack_kill"],
                        ).rename(
                            columns={
                                "match_no": "Mecz #",
                                "match_date": "Data",
                                "match_id": "Mecz",
                                "attack_t": "Atak T",
                                "attack_kill": "Atak #",
                                "attack_kill_pct": "Skut%",
                                "attack_kill_pct_ma": f"Skut% MA({trend_roll_pos})",
                            }
                        )
                        st.dataframe(zebra_df(trend_show_pos), width="stretch", hide_index=True)

            st.markdown("#### Top 10 zawodnikow dla kazdej pozycji")
            metric_opts = {
                "Atak Eff %": "attack_eff_pct",
                "Atak Pkt %": "attack_kill_pct",
                "Rec. +/# %": "rx_pos_pct",
                "Serwis Ace %": "serve_ace_pct",
                "Blok Pkt %": "block_point_pct",
            }
            sample_col_map = {
                "attack_eff_pct": "attack_t",
                "attack_kill_pct": "attack_t",
                "rx_pos_pct": "rx_t",
                "serve_ace_pct": "serve_t",
                "block_point_pct": "block_t",
            }
            skill_col_map = {
                "attack_eff_pct": "A",
                "attack_kill_pct": "A",
                "rx_pos_pct": "R",
                "serve_ace_pct": "S",
                "block_point_pct": "B",
            }
            pos_labels = {
                "przyjmujacy": "Przyjmujacy",
                "srodkowy": "Srodkowy",
                "atakujacy": "Atakujacy",
                "rozgrywajacy": "Rozgrywajacy",
                "libero": "Libero",
                "nieznana": "Nieznana",
            }

            c1, c2 = st.columns(2)
            with c1:
                top_metric_label = st.selectbox("Metryka TOP10", list(metric_opts.keys()), index=0, key="top10_metric_by_pos")
            with c2:
                team_opts_top = ["Wszystkie"] + sorted(player_metrics["team_name"].dropna().astype(str).unique().tolist())
                team_pick_top = st.selectbox("Zespol TOP10", team_opts_top, index=0, key="top10_team_by_pos")
            top_min_samples_eff = int(min_top10_samples) if hide_small_samples else 1
            top_min_matches_eff = int(min_top10_matches) if hide_small_samples else 1
            st.caption(
                f"Progi TOP10 (globalne): min prob = {int(top_min_samples_eff)}, "
                f"min meczow = {int(top_min_matches_eff)}."
            )

            metric_col = metric_opts[top_metric_label]
            sample_col = sample_col_map[metric_col]
            skill_for_metric = skill_col_map[metric_col]
            pm_top = player_metrics.copy()
            if team_pick_top != "Wszystkie":
                pm_top = pm_top[pm_top["team_name"].astype(str) == str(team_pick_top)].copy()
            ev_match_src = player_events_scope.copy()
            if team_pick_top != "Wszystkie":
                ev_match_src = ev_match_src[ev_match_src["team_name"].astype(str) == str(team_pick_top)].copy()
            ev_match_src = ev_match_src[ev_match_src["skill"].astype(str) == str(skill_for_metric)].copy()
            matches_per_player = (
                ev_match_src.groupby(["team_name", "player_fullname", "player_position"], observed=True)["match_id"]
                .nunique()
                .rename("Mecze")
                .reset_index()
            )
            pm_top = pm_top.merge(
                matches_per_player,
                on=["team_name", "player_fullname", "player_position"],
                how="left",
            )
            pm_top["Mecze"] = pd.to_numeric(pm_top["Mecze"], errors="coerce").fillna(0).round(0).astype(int)

            pos_present = [p for p in ROLE_ORDER if p in set(pm_top["player_position"].astype(str).unique().tolist())]
            if not pos_present:
                st.info("Brak zawodnikow do rankingu TOP10 dla wybranych filtrow.")
            else:
                pos_tabs = st.tabs([pos_labels.get(p, str(p)) for p in pos_present])
                top_parts: list[pd.DataFrame] = []
                for pos_code, pos_tab in zip(pos_present, pos_tabs):
                    with pos_tab:
                        dpos = pm_top[pm_top["player_position"].astype(str) == str(pos_code)].copy()
                        dpos[metric_col] = pd.to_numeric(dpos[metric_col], errors="coerce")
                        dpos[sample_col] = pd.to_numeric(dpos[sample_col], errors="coerce").fillna(0)
                        dpos = dpos[
                            (dpos[sample_col] >= int(top_min_samples_eff))
                            & (pd.to_numeric(dpos["Mecze"], errors="coerce").fillna(0) >= int(top_min_matches_eff))
                        ].copy()
                        if dpos.empty:
                            st.info("Brak zawodnikow dla tej pozycji po progu prob.")
                            continue
                        dpos["Proby_na_mecz"] = np.where(
                            pd.to_numeric(dpos["Mecze"], errors="coerce") > 0,
                            pd.to_numeric(dpos[sample_col], errors="coerce")
                            / pd.to_numeric(dpos["Mecze"], errors="coerce"),
                            np.nan,
                        ).round(1)
                        dpos = dpos.sort_values([metric_col, sample_col, "player_fullname"], ascending=[False, False, True], kind="mergesort").head(10)
                        raw_cols = [
                            "team_name",
                            "player_fullname",
                            "player_position",
                            "Mecze",
                            sample_col,
                            metric_col,
                            "Proby_na_mecz",
                            "attack_t",
                            "rx_t",
                            "serve_t",
                            "block_t",
                        ]
                        select_cols = list(dict.fromkeys(raw_cols))
                        int_cols_top = list(dict.fromkeys(["Mecze", sample_col, "attack_t", "rx_t", "serve_t", "block_t"]))
                        show_top = _fmt_int_cols(
                            dpos[select_cols].copy(),
                            int_cols_top,
                        )
                        show_top["Proby"] = pd.to_numeric(show_top[sample_col], errors="coerce").fillna(0).round(0).astype(int)
                        show_top = show_top.rename(
                            columns={
                                "team_name": "Zespol",
                                "player_fullname": "Zawodnik",
                                "player_position": "Pozycja",
                                "Mecze": "Mecze",
                                metric_col: "Metryka",
                                "Proby_na_mecz": "Proby/mecz",
                                "attack_t": "Atak T",
                                "rx_t": "Rec. T",
                                "serve_t": "Serwis T",
                                "block_t": "Blok T",
                            }
                        )
                        desired_order = ["Zespol", "Zawodnik", "Pozycja", "Mecze", "Proby", "Proby/mecz", "Metryka", "Atak T", "Rec. T", "Serwis T", "Blok T"]
                        show_top = show_top[[c for c in desired_order if c in show_top.columns]].copy()
                        st.dataframe(show_top, width="stretch", hide_index=True)
                        exp = show_top.copy()
                        exp["Metryka nazwa"] = top_metric_label
                        top_parts.append(exp)
                if top_parts:
                    top10_export = pd.concat(top_parts, ignore_index=True)


    with tab_rank:
        st.subheader("Ranking SO i BP")
        if ranking_df.empty:
            st.info("Brak danych do rankingu SO/BP.")
        else:
            # 1. Sortujemy zespoły po miejscach w rankingu i rzutujemy liczby
            base_ranked = _fmt_int_cols(
                ranking_df.sort_values(["rank_so", "rank_bp", "team_name"], kind="mergesort"),
                ["exchanges", "so_n", "so_wins", "bp_n", "bp_wins"]
            )
            base_ranked["exchanges"] = pd.to_numeric(base_ranked["exchanges"], errors="coerce").fillna(0).round(0).astype(int)
            low_rank_mask = base_ranked["exchanges"] < int(min_rank_exchanges)
            hidden_rank_n = int(low_rank_mask.sum())
            if hide_small_samples:
                base_ranked = base_ranked[~low_rank_mask].copy()
                if hidden_rank_n > 0:
                    st.caption(f"Ukryto {hidden_rank_n} zespol(ow) ponizej progu `exchanges < {int(min_rank_exchanges)}`.")
            base_ranked["Badge proby"] = np.where(
                pd.to_numeric(base_ranked["exchanges"], errors="coerce").fillna(0) < int(badge_threshold_n),
                f"⚠ n<{int(badge_threshold_n)}",
                "",
            )

            if base_ranked.empty:
                st.info("Brak danych rankingowych po zastosowaniu progu prob.")
            else:
                # 2. Doklejamy wiersz ze średnią na sam dół
                rank_show = add_league_average_row(base_ranked, team_col="team_name")

                # 3. Dodajemy delty vs średnia ligowa dla SO/BP
                rank_show = add_delta_vs_league_average(
                    rank_show,
                    team_col="team_name",
                    metric_cols=["so_pct", "bp_pct"],
                    rename_map={
                        "so_pct": "Δ SO (pp)",
                        "bp_pct": "Δ BP (pp)",
                    },
                )

                # 4. Wyświetlenie z kolorowaniem delty i podświetleniem średniej
                st.caption("Kolumny `Δ` to roznica do sredniej ligowej (w pp).")
                st.dataframe(style_avg_delta_table(rank_show, team_col="team_name"), width="stretch", hide_index=True)

                c1, c2 = st.columns(2)
                rank_top_base = rank_show[rank_show["team_name"].astype(str) != LEAGUE_AVG_LABEL].copy()
                with c1:
                    st.markdown("#### TOP SO")
                    so_top = rank_top_base.sort_values(["so_pct", "bp_pct"], ascending=[False, False], kind="mergesort").head(10)
                    st.dataframe(so_top[["team_name", "rank_so", "so_pct", "so_n", "so_wins"]], width="stretch", hide_index=True)
                with c2:
                    st.markdown("#### TOP BP")
                    bp_top = rank_top_base.sort_values(["bp_pct", "so_pct"], ascending=[False, False], kind="mergesort").head(10)
                    st.dataframe(bp_top[["team_name", "rank_bp", "bp_pct", "bp_n", "bp_wins"]], width="stretch", hide_index=True)

        st.markdown("#### xSO/xBP (opponent-adjusted)")
        if xsb_df.empty:
            st.info("Brak danych do rankingu xSO/xBP.")
        else:
            xshow = _fmt_int_cols(
                xsb_df.sort_values(["rank_x", "team_name"], kind="mergesort"),
                ["so_n", "so_wins", "bp_n", "bp_wins", "rank_x"],
            )
            st.caption("`so_vs_x_pp` i `bp_vs_x_pp` to roznica punktow procentowych: wynik realny minus oczekiwany.")
            st.dataframe(
                xshow[
                    [
                        "team_name",
                        "rank_x",
                        "so_pct",
                        "xso_pct",
                        "so_vs_x_pp",
                        "bp_pct",
                        "xbp_pct",
                        "bp_vs_x_pp",
                        "net_vs_x_pts",
                        "x_index",
                    ]
                ],
                width="stretch",
                hide_index=True,
            )
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("#### TOP over-performance vs x")
                st.dataframe(
                    xshow.sort_values(["x_index", "net_vs_x_pts"], ascending=[False, False], kind="mergesort").head(6)[
                        ["team_name", "x_index", "net_vs_x_pts", "so_vs_x_pp", "bp_vs_x_pp"]
                    ],
                    width="stretch",
                    hide_index=True,
                )
            with c2:
                st.markdown("#### Najwiekszy under-performance vs x")
                st.dataframe(
                    xshow.sort_values(["x_index", "net_vs_x_pts"], ascending=[True, True], kind="mergesort").head(6)[
                        ["team_name", "x_index", "net_vs_x_pts", "so_vs_x_pp", "bp_vs_x_pp"]
                    ],
                    width="stretch",
                    hide_index=True,
                )

        st.markdown("#### Clutch index (20+ i TB 10+)")
        if clutch_df.empty:
            st.info("Brak danych clutch.")
        else:
            cshow = _fmt_int_cols(
                clutch_df.sort_values(["rank_clutch", "team_name"], kind="mergesort"),
                ["20+ n", "TB10+ n", "clutch_n", "rank_clutch"],
            )
            st.caption("`clutch_index` porownuje clutch do faz nie-clutch i uwzglednia wielkosc proby.")
            st.dataframe(
                cshow[
                    [
                        "team_name",
                        "rank_clutch",
                        "sezon_so_pct",
                        "clutch_so_pct",
                        "so_delta_pp",
                        "sezon_bp_pct",
                        "clutch_bp_pct",
                        "bp_delta_pp",
                        "20+ n",
                        "TB10+ n",
                        "clutch_n",
                        "clutch_index",
                    ]
                ],
                width="stretch",
                hide_index=True,
            )

        st.markdown("#### Ranking wg wariantu")
        if variant_rank_df.empty:
            st.info("Brak danych wariantowych SO/BP.")
        else:
            variant_order = [
                "SO total",
                "SO bez zepsutej zagrywki rywala",
                "SO bez asa serwisowego rywala",
                "SO clean rally (bez asa i bez bledu S rywala)",
                "BP total",
                "BP bez asow serwisowych",
                "BP bez zepsutych zagrywek",
                "BP clean rally (bez asa i bez bledu S)",
            ]
            variant_opts = [v for v in variant_order if v in set(variant_rank_df["variant"].astype(str))]
            if not variant_opts:
                variant_opts = sorted(variant_rank_df["variant"].astype(str).unique().tolist())
            picked_variant = st.selectbox("Wariant", variant_opts, index=0)
            vshow = variant_rank_df[variant_rank_df["variant"].astype(str) == str(picked_variant)].copy()
            vshow = _fmt_int_cols(vshow.sort_values(["rank", "team_name"], kind="mergesort"), ["n", "wins"])
            st.dataframe(
                vshow[["variant", "team_name", "rank", "pct", "n", "wins"]],
                width="stretch",
                hide_index=True,
            )

        if not base_vs_df.empty:
            st.markdown(f"#### Ranking matchup: {base_team} vs rywale")
            bv = base_vs_df.copy()
            bv["rank_so"] = bv["so_pct"].rank(method="min", ascending=False, na_option="bottom").astype("Int64")
            bv["rank_bp"] = bv["bp_pct"].rank(method="min", ascending=False, na_option="bottom").astype("Int64")
            bv = _fmt_int_cols(bv, ["matches_n", "so_n", "so_wins", "bp_n", "bp_wins"])
            st.dataframe(
                bv[["opponent", "matches_n", "rank_so", "so_pct", "so_n", "so_wins", "rank_bp", "bp_pct", "bp_n", "bp_wins"]],
                width="stretch",
                hide_index=True,
            )

    with tab_live:
        st.subheader("Live vs Last 3 / Last 5 / Sezon")
        team_trend_options = sorted(events_scope["team_name"].dropna().astype(str).unique().tolist())
        if not team_trend_options:
            st.info("Brak zespolow do trendu.")
        else:
            idx_team = team_trend_options.index(base_team) if base_team in team_trend_options else 0
            c1, c2 = st.columns([1.2, 1.0])
            with c1:
                trend_team = st.selectbox("Zespol (trend)", team_trend_options, index=idx_team)
            with c2:
                window_pick = st.selectbox("Okno historyczne", ["Last 3", "Last 5", "Sezon"], index=1)

            team_match_ids = (
                events_scope[events_scope["team_name"].astype(str) == str(trend_team)]["match_id"]
                .dropna()
                .astype(str)
                .unique()
                .tolist()
            )
            mm = match_meta_scope[match_meta_scope["match_id"].isin(set(team_match_ids))].copy()
            mm = mm.sort_values(["match_date", "match_id"], ascending=[False, False], kind="mergesort")
            if mm.empty:
                st.info("Brak meczow dla wybranego zespolu.")
            else:
                label_map = _match_label_map(mm, trend_team)
                live_match_id = st.selectbox(
                    "Mecz referencyjny (LIVE)",
                    mm["match_id"].astype(str).tolist(),
                    index=0,
                    format_func=lambda x: label_map.get(str(x), str(x)),
                )
                live_vs_df, hist_ids = live_vs_window_table(
                    events_scope,
                    match_meta_scope,
                    team_name=trend_team,
                    live_match_id=live_match_id,
                    window_pick=window_pick,
                )
                if live_vs_df.empty:
                    st.info("Brak danych do porownania LIVE vs historia.")
                else:
                    st.caption(
                        f"LIVE: {label_map.get(str(live_match_id), live_match_id)} | "
                        f"Historia ({window_pick}): {len(hist_ids)} meczow."
                    )
                    st.dataframe(live_vs_df, width="stretch", hide_index=True)
                    live_vs_export = live_vs_df.copy()

    with tab_rot:
        st.subheader("SO/BP wg rotacji (P1-P6)")
        if rotation_df.empty:
            st.info("Brak danych rotacyjnych.")
        else:
            rot_show = rotation_export.copy()
            rot_wide = rotation_wide_table(rot_show)
            st.markdown("#### Uklad szeroki (1 wiersz = 1 zespol)")
            rot_pct_cols = [c for c in rot_wide.columns if c.endswith("SO%") or c.endswith("BP%")]
            rot_cnt_cols = [c for c in rot_wide.columns if c.endswith("exchanges")]
            rot_wide_styled = _style_gradient(
                rot_wide,
                [
                    (rot_pct_cols, "RdYlGn", 0.0, 100.0),
                    (rot_cnt_cols, "Blues", None, None),
                ],
            )
            st.dataframe(rot_wide_styled, width="stretch", hide_index=True)

            with st.expander("Szczegoly (uklad dlugi)", expanded=False):
                rot_long = rot_show.copy()
                rot_long["Rotacja"] = rot_long["rotation"].map(lambda x: f"P{int(x)}" if pd.notna(x) else "P?")
                st.dataframe(
                    rot_long[
                        [
                            "team_name",
                            "Rotacja",
                            "exchanges",
                            "so_n",
                            "so_wins",
                            "so_pct",
                            "rank_so_team",
                            "bp_n",
                            "bp_wins",
                            "bp_pct",
                            "rank_bp_team",
                        ]
                    ],
                    width="stretch",
                    hide_index=True,
                )

            rot_teams = sorted(rot_show["team_name"].dropna().astype(str).unique().tolist())
            if rot_teams:
                idx_rot = rot_teams.index(base_team) if base_team in rot_teams else 0
                pick_rot_team = st.selectbox("Zespol (rotacje)", rot_teams, index=idx_rot)
                one = rot_show.copy()
                one["Rotacja"] = one["rotation"].map(lambda x: f"P{int(x)}" if pd.notna(x) else "P?")
                one = one[one["team_name"].astype(str) == str(pick_rot_team)].copy()
                if not one.empty:
                    c1, c2 = st.columns(2)
                    with c1:
                        st.markdown(f"#### {pick_rot_team} - TOP SO rotacje")
                        so_one = one.sort_values(["so_pct", "so_n"], ascending=[False, False], kind="mergesort")
                        st.dataframe(
                            so_one[["Rotacja", "rank_so_team", "so_pct", "so_n", "so_wins"]].head(6),
                            width="stretch",
                            hide_index=True,
                        )
                    with c2:
                        st.markdown(f"#### {pick_rot_team} - TOP BP rotacje")
                        bp_one = one.sort_values(["bp_pct", "bp_n"], ascending=[False, False], kind="mergesort")
                        st.dataframe(
                            bp_one[["Rotacja", "rank_bp_team", "bp_pct", "bp_n", "bp_wins"]].head(6),
                            width="stretch",
                            hide_index=True,
                        )

        st.markdown("#### Macierz: nasza rotacja vs rotacja rywala")
        rot_matrix_teams = sorted(events_scope["team_name"].dropna().astype(str).unique().tolist())
        if not rot_matrix_teams:
            st.info("Brak zespolow do macierzy rotacji.")
        else:
            c1, c2, c3 = st.columns([1.3, 2.0, 1.2])
            with c1:
                idx_mx = rot_matrix_teams.index(base_team) if base_team in rot_matrix_teams else 0
                matrix_team = st.selectbox("Zespol bazowy (macierz rotacji)", rot_matrix_teams, index=idx_mx)
            mx_opp_pool = [x for x in rot_matrix_teams if x != matrix_team]
            mx_default = [x for x in selected_opponents if x in mx_opp_pool]
            with c2:
                matrix_opp = st.multiselect("Rywale (macierz rotacji)", mx_opp_pool, default=mx_default)
            with c3:
                matrix_metric = st.selectbox(
                    "Metryka macierzy",
                    ["SO+BP %", "SO %", "BP %", "Liczba wymian"],
                    index=0,
                )

            mx_detail = rotation_matchup_table(
                events_scope,
                base_team=matrix_team,
                opponents=matrix_opp if matrix_opp else None,
            )
            if mx_detail.empty:
                st.info("Brak danych dla wybranej macierzy.")
            else:
                metric_map = {
                    "SO+BP %": "sb_pct",
                    "SO %": "so_pct",
                    "BP %": "bp_pct",
                    "Liczba wymian": "exchanges",
                }
                metric_col = metric_map.get(matrix_metric, "sb_pct")
                mx_piv = rotation_matchup_matrix(mx_detail, metric_col)
                if mx_piv.empty:
                    st.info("Brak danych do pivotu macierzy.")
                else:
                    st.caption("Wiersz = rotacja naszego zespolu, kolumna = rotacja rywala.")
                    is_pct_metric = str(metric_col) in {"so_pct", "bp_pct", "sb_pct"}
                    mx_piv_styled = _style_gradient(
                        mx_piv,
                        [([c for c in mx_piv.columns], "RdYlGn" if is_pct_metric else "Blues", 0.0 if is_pct_metric else None, 100.0 if is_pct_metric else None)],
                    )
                    st.dataframe(mx_piv_styled, width="stretch")

                mx_show = _fmt_int_cols(
                    mx_detail.copy(),
                    ["rotation", "opp_rotation", "exchanges", "so_n", "so_wins", "bp_n", "bp_wins", "sb_n", "sb_wins"],
                )
                mx_show["Rotacja"] = mx_show["rotation"].map(lambda x: f"P{int(x)}" if pd.notna(x) else "P?")
                mx_show["Rotacja rywala"] = mx_show["opp_rotation"].map(lambda x: f"P{int(x)}" if pd.notna(x) else "P?")
                mx_cols = [
                    "team_name",
                    "opponent",
                    "Rotacja",
                    "Rotacja rywala",
                    "exchanges",
                    "so_pct",
                    "bp_pct",
                    "sb_pct",
                ]
                mx_disp = mx_show[mx_cols].copy()
                mx_disp_styled = _style_gradient(
                    mx_disp,
                    [
                        (["so_pct", "bp_pct", "sb_pct"], "RdYlGn", 0.0, 100.0),
                        (["exchanges"], "Blues", None, None),
                    ],
                )
                st.dataframe(mx_disp_styled, width="stretch", hide_index=True)

    with tab_lineup:
        st.subheader("Synergia Składu")
        st.caption("Modul oparty na realnym `lineup` z VSM. Nie zgaduje skladu po samych zmianach, tylko liczy wymiany dla faktycznie zapisanej szostki.")
        with st.expander("Jak czytac NR100", expanded=False):
            st.caption(
                "`NR100 = ((Pkt+ - Pkt-) / Wymiany) * 100`. "
                "`0` = neutralnie, `+10` = sklad lub duet wygrywa srednio 10 pil na 100 wymian, "
                "`-10` = traci 10 pil na 100 wymian. "
                "To metryka tempa punktowego, dlatego pozwala porownywac uklady z rozna liczba wymian."
            )

        lineup_team_options = sorted(events_scope["team_name"].dropna().astype(str).unique().tolist())
        if not lineup_team_options:
            st.info("Brak zespolow do analizy skladu.")
        else:
            lineup_recent_opts = {
                "Wszystkie mecze": 0,
                "Ostatnie 5 meczow": 5,
                "Ostatnie 8 meczow": 8,
                "Ostatnie 10 meczow": 10,
            }
            c1, c2, c3 = st.columns([1.2, 0.9, 1.05])
            with c1:
                idx_lineup_team = lineup_team_options.index(base_team) if base_team in lineup_team_options else 0
                lineup_team_pick = st.selectbox("Zespol (synergia)", lineup_team_options, index=idx_lineup_team, key="lineup_team_pick")
            with c2:
                lineup_badge_min = int(
                    st.number_input(
                        "Prog szumu (n <)",
                        min_value=1,
                        max_value=5000,
                        value=30,
                        step=1,
                        key="lineup_badge_min",
                    )
                )
            with c3:
                lineup_recent_label = st.selectbox(
                    "Zakres meczow",
                    list(lineup_recent_opts.keys()),
                    index=1,
                    key="lineup_recent_pick",
                )
                lineup_recent_n = int(lineup_recent_opts.get(lineup_recent_label, 0))

            lineup_match_files_df = _team_recent_match_files(files_scope, lineup_team_pick, recent_n=lineup_recent_n)
            lineup_match_ids = lineup_match_files_df["match_id"].astype(str).dropna().unique().tolist() if not lineup_match_files_df.empty else []
            lineup_events_scope = (
                events_scope[events_scope["match_id"].astype(str).isin(set(lineup_match_ids))].copy()
                if lineup_match_ids
                else pd.DataFrame(columns=events_scope.columns)
            )
            lineup_scope_key = analysis_scope_key + ("lineup_recent", tuple(lineup_match_ids))
            lineup_bundle = get_lineup_profiler_bundle(lineup_scope_key, lineup_events_scope, lineup_team_pick)
            lineup_ctx_df = lineup_bundle.get("ctx_df", pd.DataFrame())
            lineup_members_df = lineup_bundle.get("member_df", pd.DataFrame())
            lineup_player_options = lineup_bundle.get("player_options", [])
            lineup_pos_options = lineup_bundle.get("position_options", [])

            lineup_total = int(len(lineup_ctx_df))
            lineup_covered = int(lineup_ctx_df["lineup_key"].astype(str).str.strip().ne("").sum()) if not lineup_ctx_df.empty and "lineup_key" in lineup_ctx_df.columns else 0
            lineup_cover_pct = round(100.0 * lineup_covered / lineup_total, 1) if lineup_total > 0 else 0.0
            k1, k2, k3, k4 = st.columns(4)
            k1.metric("Wymiany", f"{lineup_total}")
            k2.metric("Lineup coverage", f"{lineup_cover_pct:.1f}%")
            k3.metric("Wymiany z lineupem", f"{lineup_covered}")
            k4.metric("Zawodnicy w lineup", f"{int(len(lineup_player_options))}")
            st.caption(
                f"Zakres lokalny `Synergia`: {lineup_recent_label.lower()} | "
                f"mecze w probie: {int(len(lineup_match_ids))}."
            )

            if lineup_ctx_df.empty or lineup_covered == 0:
                st.warning("Brak zapisanych lineupow w aktualnym zakresie. Uzyj w sidebarze `Uzupelnij lineupy VSM` i odswiez widok.")
            else:
                sub_lineups, sub_onoff, sub_pairs, sub_dsub = st.tabs(
                    ["Szostki", "On/Off", "Duety", "Podwojna zmiana"]
                )

                with sub_lineups:
                    lf1, lf2 = st.columns([1.0, 1.0])
                    with lf1:
                        lineup_min_rallies = int(
                            st.number_input(
                                "Min wymian (szostki)",
                                min_value=1,
                                max_value=5000,
                                value=30,
                                step=1,
                                key="lineup_min_rallies",
                            )
                        )
                    with lf2:
                        lineup_by_rotation = st.toggle(
                            "Rozbij na rotacje",
                            value=False,
                            key="lineup_by_rotation",
                            help="Ta sama szostka moze miec osobny rekord dla P1-P6.",
                        )

                    lineup_pm_df = lineup_plus_minus_table(
                        lineup_ctx_df,
                        lineup_events_scope,
                        lineup_team_pick,
                        min_rallies=int(lineup_min_rallies),
                        by_rotation=bool(lineup_by_rotation),
                    )
                    if lineup_pm_df.empty:
                        st.info("Brak szostek po aktualnym progu wymian.")
                    else:
                        analyzed_rallies = int(pd.to_numeric(lineup_pm_df["Wymiany"], errors="coerce").fillna(0).sum())
                        avg_nr100 = pd.to_numeric(lineup_pm_df["NR100"], errors="coerce").mean()
                        kc1, kc2 = st.columns(2)
                        kc1.metric("Analizowane wymiany", f"{analyzed_rallies}")
                        kc2.metric("Sredni NR100", "-" if not np.isfinite(avg_nr100) else f"{avg_nr100:.1f}")
                        lineup_pm_show = _fmt_int_cols(
                            lineup_pm_df.copy(),
                            [c for c in ["Wymiany", "Pkt+", "Pkt-", "Net", "SO N", "BP N", "Atak T"] if c in lineup_pm_df.columns],
                        )
                        lineup_pm_show = _with_sample_badge(lineup_pm_show, "Wymiany", int(lineup_badge_min))
                        st.dataframe(
                            _style_gradient(
                                lineup_pm_show,
                                [
                                    ([c for c in ["NR100", "SO%", "BP%", "A%", "Atak E%"] if c in lineup_pm_show.columns], "RdYlGn", -30.0, 100.0),
                                ],
                            ),
                            width="stretch",
                            hide_index=True,
                        )
                        fig_lineup = _lineup_nr100_bar_figure(lineup_pm_df, by_rotation=bool(lineup_by_rotation))
                        if fig_lineup is not None:
                            st.pyplot(fig_lineup, width="stretch")
                            try:
                                import matplotlib.pyplot as plt

                                plt.close(fig_lineup)
                            except Exception:
                                pass

                with sub_onoff:
                    if not lineup_player_options:
                        st.info("Brak zawodnikow z lineup w aktualnym zakresie.")
                    else:
                        onoff_player = st.selectbox("Zawodnik", lineup_player_options, index=0, key="lineup_onoff_player")
                        onoff_df = lineup_on_off_table(lineup_ctx_df, lineup_events_scope, lineup_team_pick, onoff_player)
                        if onoff_df.empty:
                            st.info("Brak danych ON/OFF dla wybranego zawodnika.")
                        else:
                            on_row = onoff_df[onoff_df["Split"].astype(str) == "ON"].head(1)
                            off_row = onoff_df[onoff_df["Split"].astype(str) == "OFF"].head(1)
                            oc1, oc2 = st.columns(2)
                            with oc1:
                                st.markdown("#### ON")
                                if on_row.empty:
                                    st.info("Brak wymian ON.")
                                else:
                                    rr = on_row.iloc[0]
                                    st.metric("NR100", "-" if not np.isfinite(pd.to_numeric(rr.get("NR100"), errors="coerce")) else f"{float(rr['NR100']):.1f}")
                                    st.metric("Atak E%", "-" if not np.isfinite(pd.to_numeric(rr.get("Atak E%"), errors="coerce")) else f"{float(rr['Atak E%']):.1f}%")
                                    st.metric("Srv Eff%", "-" if not np.isfinite(pd.to_numeric(rr.get("Srv Eff%"), errors="coerce")) else f"{float(rr['Srv Eff%']):.1f}%")
                                    st.metric("Rec. +/#%", "-" if not np.isfinite(pd.to_numeric(rr.get("Rec. +/#%"), errors="coerce")) else f"{float(rr['Rec. +/#%']):.1f}%")
                                    st.metric("SO%", "-" if not np.isfinite(pd.to_numeric(rr.get("SO%"), errors="coerce")) else f"{float(rr['SO%']):.1f}%")
                                    st.metric("BP%", "-" if not np.isfinite(pd.to_numeric(rr.get("BP%"), errors="coerce")) else f"{float(rr['BP%']):.1f}%")
                            with oc2:
                                st.markdown("#### OFF")
                                if off_row.empty:
                                    st.info("Brak wymian OFF.")
                                else:
                                    rr = off_row.iloc[0]
                                    st.metric("NR100", "-" if not np.isfinite(pd.to_numeric(rr.get("NR100"), errors="coerce")) else f"{float(rr['NR100']):.1f}")
                                    st.metric("Atak E%", "-" if not np.isfinite(pd.to_numeric(rr.get("Atak E%"), errors="coerce")) else f"{float(rr['Atak E%']):.1f}%")
                                    st.metric("Srv Eff%", "-" if not np.isfinite(pd.to_numeric(rr.get("Srv Eff%"), errors="coerce")) else f"{float(rr['Srv Eff%']):.1f}%")
                                    st.metric("Rec. +/#%", "-" if not np.isfinite(pd.to_numeric(rr.get("Rec. +/#%"), errors="coerce")) else f"{float(rr['Rec. +/#%']):.1f}%")
                                    st.metric("SO%", "-" if not np.isfinite(pd.to_numeric(rr.get("SO%"), errors="coerce")) else f"{float(rr['SO%']):.1f}%")
                                    st.metric("BP%", "-" if not np.isfinite(pd.to_numeric(rr.get("BP%"), errors="coerce")) else f"{float(rr['BP%']):.1f}%")

                            onoff_show = _fmt_int_cols(
                                onoff_df.copy(),
                                [c for c in ["Wymiany", "Pkt+", "Pkt-", "Net", "SO N", "BP N", "Atak T", "Serwis T", "Rec. T"] if c in onoff_df.columns],
                            )
                            st.dataframe(
                                _style_gradient(
                                    onoff_show,
                                    [
                                        ([c for c in ["NR100", "SO%", "BP%", "A%", "Atak E%", "Rec. +/#%"] if c in onoff_show.columns], "RdYlGn", -30.0, 100.0),
                                        ([c for c in ["Srv Eff%"] if c in onoff_show.columns], "RdYlGn", -25.0, 25.0),
                                    ],
                                ),
                                width="stretch",
                                hide_index=True,
                            )

                with sub_pairs:
                    if not lineup_pos_options:
                        st.info("Brak pozycji w lineupach dla aktualnego zakresu.")
                    else:
                        pf1, pf2, pf3, pf4 = st.columns([1.0, 1.0, 0.9, 0.9])
                        with pf1:
                            pair_pos_a = st.selectbox("Pozycja A", lineup_pos_options, index=0, format_func=lambda x: pos_labels.get(str(x), str(x)), key="lineup_pair_pos_a")
                        with pf2:
                            default_b_idx = 0 if len(lineup_pos_options) == 1 else min(1, len(lineup_pos_options) - 1)
                            pair_pos_b = st.selectbox("Pozycja B", lineup_pos_options, index=default_b_idx, format_func=lambda x: pos_labels.get(str(x), str(x)), key="lineup_pair_pos_b")
                        with pf3:
                            pair_min_rallies = int(
                                st.number_input("Min wymian (duety)", min_value=1, max_value=5000, value=30, step=1, key="lineup_pair_min")
                            )
                        with pf4:
                            pair_by_rotation = st.toggle(
                                "Duety + rotacja",
                                value=False,
                                key="lineup_pair_rotation",
                                help="Ten sam duet moze miec osobny rekord dla P1-P6.",
                            )
                        pair_df = lineup_pairings_table(
                            lineup_ctx_df,
                            lineup_members_df,
                            str(pair_pos_a),
                            str(pair_pos_b),
                            min_rallies=int(pair_min_rallies),
                            by_rotation=bool(pair_by_rotation),
                        )
                        if pair_df.empty:
                            st.info("Brak duetow po aktualnych filtrach.")
                        else:
                            pair_show = _fmt_int_cols(
                                pair_df.copy(),
                                [c for c in ["Wymiany", "Pkt+", "Pkt-", "Net", "SO N", "BP N"] if c in pair_df.columns],
                            )
                            pair_show = _with_sample_badge(pair_show, "Wymiany", int(lineup_badge_min))
                            st.dataframe(
                                _style_gradient(
                                    pair_show,
                                    [(["NR100", "SO%", "BP%"], "RdYlGn", -30.0, 100.0)],
                                ),
                                width="stretch",
                                hide_index=True,
                            )

                with sub_dsub:
                    dsub_min = int(
                        st.number_input("Min wymian (podwojna zmiana)", min_value=1, max_value=5000, value=10, step=1, key="lineup_dsub_min")
                    )
                    dsub_sum_df, dsub_det_df = lineup_double_sub_tables(
                        lineup_ctx_df,
                        lineup_members_df,
                        min_rallies=int(dsub_min),
                    )
                    if dsub_sum_df.empty:
                        st.info("Brak aktywnych segmentow podwojnej zmiany w aktualnym zakresie albo za malo wymian.")
                    else:
                        total_dsub = int(pd.to_numeric(dsub_sum_df["Wymiany"], errors="coerce").fillna(0).sum())
                        avg_dsub_nr100 = pd.to_numeric(dsub_sum_df["NR100"], errors="coerce").mean()
                        dc1, dc2 = st.columns(2)
                        dc1.metric("Wymiany double-sub", f"{total_dsub}")
                        dc2.metric("Sredni NR100", "-" if not np.isfinite(avg_dsub_nr100) else f"{avg_dsub_nr100:.1f}")
                        dsub_sum_show = _fmt_int_cols(dsub_sum_df.copy(), ["Wymiany", "Pkt+", "Pkt-", "Net", "SO N", "BP N"])
                        dsub_sum_show = _fmt_int_cols(dsub_sum_show, ["Segmenty"])
                        st.dataframe(
                            _style_gradient(
                                dsub_sum_show,
                                [(["NR100", "SO%", "BP%"], "RdYlGn", -30.0, 100.0)],
                            ),
                            width="stretch",
                            hide_index=True,
                        )
                        with st.expander("Szczegoly podwojnej zmiany", expanded=False):
                            dsub_det_show = _fmt_int_cols(dsub_det_df.copy(), ["Set", "Segment", "Wymiany", "Pkt+", "Pkt-", "Net"])
                            st.dataframe(
                                _style_gradient(
                                    dsub_det_show,
                                    [(["NR100", "SO%", "BP%"], "RdYlGn", -30.0, 100.0)],
                                ),
                                width="stretch",
                                hide_index=True,
                            )

    with tab_opp:
        st.subheader("Profil rywala")
        st.caption("Makro-agregator pod scouting: rozegranie, zagrywka, atak i rotacje. W tej wersji wdrozony jest modul `Rozegranie`.")

        opp_candidates = [x for x in teams_all if x != base_team]
        if not opp_candidates:
            st.info("Brak drugiego zespolu w aktualnym zakresie danych.")
        else:
            default_opp_team = next((x for x in selected_opponents if x in opp_candidates), opp_candidates[0])
            recent_opts = {
                "Wszystkie mecze": 0,
                "Ostatnie 5 meczow": 5,
                "Ostatnie 8 meczow": 8,
                "Ostatnie 10 meczow": 10,
            }
            c_opp1, c_opp2 = st.columns([1.35, 1.0])
            with c_opp1:
                idx_prof_opp = opp_candidates.index(default_opp_team) if default_opp_team in opp_candidates else 0
                profile_opp_team = st.selectbox("Rywal do profilowania", opp_candidates, index=idx_prof_opp, key="opp_prof_team")
            with c_opp2:
                recent_label = st.selectbox("Zakres meczow rywala", list(recent_opts.keys()), index=1, key="opp_prof_recent")
                recent_n = int(recent_opts.get(recent_label, 0))

            opp_bundle = get_opponent_profiler_bundle(
                analysis_scope_key,
                events_scope,
                files_scope,
                team_name=profile_opp_team,
                recent_n=recent_n,
            )
            opp_match_files_df = opp_bundle.get("match_files_df", pd.DataFrame())
            opp_setter_rows_df = opp_bundle.get("setter_rows_df", pd.DataFrame())
            opp_setter_options = opp_bundle.get("setter_options", [])
            opp_serve_rows_df = opp_bundle.get("serve_rows_df", pd.DataFrame())
            opp_serve_player_options = opp_bundle.get("serve_player_options", [])
            opp_serve_receiver_options = opp_bundle.get("serve_receiver_options", [])
            opp_attack_rows_df = opp_bundle.get("attack_rows_df", pd.DataFrame())
            opp_attack_player_options = opp_bundle.get("attack_player_options", [])
            opp_rotation_rows_df = opp_bundle.get("rotation_rows_df", pd.DataFrame())

            matches_n_raw = int(opp_match_files_df["match_id"].astype(str).nunique()) if not opp_match_files_df.empty and "match_id" in opp_match_files_df.columns else 0
            st.caption(
                f"Profil rywala dla `{base_team}`. "
                f"Zakres lokalny: {recent_label.lower()} w ramach aktywnych filtrow globalnych. "
                f"Mecze w probie: {matches_n_raw}."
            )

            sub_setter, sub_opp_serve, sub_opp_attack, sub_opp_rot = st.tabs(["Rozegranie", "Zagrywka", "Atak", "Rotacje"])

            with sub_setter:
                st.markdown("#### Analiza rozgrywajacego")
                st.caption("Baza srodkowego z akcji `E`: `K1` = blisko, `K7` = daleko, `K2` = za plecy, `KE` = srodkowy nie uczestniczy.")

                if opp_setter_rows_df.empty:
                    st.info("Brak danych rozegrania K1/K7/K2/KE dla wybranego rywala.")
                else:
                    rx_opts_present = [x for x in OPPONENT_RX_QUALITY_ORDER if x in set(opp_setter_rows_df["rx_quality"].astype(str).tolist())]
                    if not rx_opts_present:
                        rx_opts_present = OPPONENT_RX_QUALITY_ORDER.copy()

                    f1, f2, f3, f4, f5 = st.columns([1.3, 1.0, 1.0, 1.15, 0.9])
                    with f1:
                        setter_pick = st.selectbox(
                            "Setujacy",
                            ["Wszyscy"] + list(opp_setter_options),
                            index=0,
                            key="opp_prof_setter_pick",
                        )
                    with f2:
                        poss_pick = st.selectbox("Faza wymiany", ["Wszystko", "SO", "BP"], index=0, key="opp_prof_phase_pick")
                    with f3:
                        set_phase_pick = st.selectbox(
                            "Faza seta",
                            ["Wszystko", "0-10", "11-19", "20+", "TB 10+"],
                            index=0,
                            key="opp_prof_set_phase_pick",
                        )
                    with f4:
                        rx_pick = st.selectbox(
                            "Jakosc wejscia",
                            ["Wszystko"] + rx_opts_present,
                            index=0,
                            key="opp_prof_rx_pick",
                        )
                    with f5:
                        rot_pick = st.selectbox(
                            "Rotacja rywala",
                            ["Wszystko"] + [f"P{i}" for i in [1, 2, 3, 4, 5, 6]],
                            index=0,
                            key="opp_prof_rot_pick",
                        )

                    prof_df = opp_setter_rows_df.copy()
                    if setter_pick != "Wszyscy":
                        prof_df = prof_df[prof_df["setter_name"].astype(str) == str(setter_pick)].copy()
                    if poss_pick != "Wszystko":
                        prof_df = prof_df[prof_df["possession_phase"].astype(str) == str(poss_pick)].copy()
                    if set_phase_pick != "Wszystko":
                        prof_df = prof_df[prof_df["set_phase_detail"].astype(str) == str(set_phase_pick)].copy()
                    if rx_pick != "Wszystko":
                        prof_df = prof_df[prof_df["rx_quality"].astype(str) == str(rx_pick)].copy()
                    if rot_pick != "Wszystko":
                        rot_num = int(str(rot_pick).replace("P", ""))
                        prof_df = prof_df[pd.to_numeric(prof_df["rotation"], errors="coerce") == rot_num].copy()

                    if prof_df.empty:
                        st.info("Brak akcji po lokalnych filtrach rozegrania.")
                    else:
                        linked_attacks_n = int(_non_empty_text_mask(prof_df["attack_effect"]).sum())
                        prof_matches_n = int(prof_df["match_id"].astype(str).nunique())
                        prof_setters_n = int(len([x for x in prof_df["setter_name"].dropna().astype(str).unique().tolist() if str(x).strip()]))
                        prof_bases_n = int(prof_df["base"].astype(str).nunique())

                        k1, k2, k3, k4 = st.columns(4)
                        k1.metric("Wystawy E", f"{int(len(prof_df))}")
                        k2.metric("Mecze", f"{prof_matches_n}")
                        k3.metric("Setujacy", f"{prof_setters_n}")
                        k4.metric("Bazy / ataki", f"{prof_bases_n} / {linked_attacks_n}")

                        summary_df = _fmt_int_cols(setter_base_summary_table(prof_df), ["N", "SO N", "BP N", "Atak T"])
                        st.markdown("#### Baza rozgrywajacego")
                        if summary_df.empty:
                            st.info("Brak wierszy podsumowania dla aktualnych filtrow.")
                        else:
                            st.dataframe(
                                _style_gradient(
                                    summary_df,
                                    [(["Udzial %", "SO %", "BP %", "A%", "E%"], "RdYlGn", 0.0, 100.0)],
                                ),
                                width="stretch",
                                hide_index=True,
                            )

                        combo_matrix_df = setter_distribution_matrix(prof_df, "attack_combination", top_n=8)
                        attacker_matrix_df = setter_distribution_matrix(prof_df, "attack_player_short", top_n=6)
                        c_mat1, c_mat2 = st.columns([1.15, 1.0])
                        with c_mat1:
                            st.markdown("#### Baza x kombinacja pierwszego ataku")
                            if combo_matrix_df.empty:
                                st.info("Brak kombinacji po aktualnych filtrach.")
                            else:
                                combo_val_cols = [c for c in combo_matrix_df.columns if c != "Baza"]
                                st.dataframe(
                                    _style_gradient(combo_matrix_df, [(combo_val_cols, "Blues", 0.0, 100.0)]),
                                    width="stretch",
                                    hide_index=True,
                                )
                        with c_mat2:
                            st.markdown("#### Baza x atakujacy")
                            if attacker_matrix_df.empty:
                                st.info("Brak przypietych atakujacych po aktualnych filtrach.")
                            else:
                                attacker_val_cols = [c for c in attacker_matrix_df.columns if c != "Baza"]
                                st.dataframe(
                                    _style_gradient(attacker_matrix_df, [(attacker_val_cols, "Blues", 0.0, 100.0)]),
                                    width="stretch",
                                    hide_index=True,
                                )

                        detail_df = _fmt_int_cols(setter_base_detail_table(prof_df, top_n=24), ["N", "SO N", "BP N"])
                        st.markdown("#### Szczegoly baz -> pierwszy atak")
                        if detail_df.empty:
                            st.info("Brak szczegolow pierwszego ataku po aktualnych filtrach.")
                        else:
                            st.dataframe(
                                _style_gradient(detail_df, [(["A%", "E%"], "RdYlGn", 0.0, 100.0)]),
                                width="stretch",
                                hide_index=True,
                            )

                        with st.expander("Mecze w probie", expanded=False):
                            if opp_match_files_df.empty:
                                st.caption("Brak listy meczow dla tej proby.")
                            else:
                                match_list_df = opp_match_files_df.copy()
                                match_list_df["Rywal"] = np.where(
                                    match_list_df["team_home"].astype(str) == str(profile_opp_team),
                                    match_list_df["team_away"],
                                    match_list_df["team_home"],
                                )
                                match_list_df = match_list_df.rename(
                                    columns={
                                        "match_date": "Data",
                                        "season_id": "Sezon",
                                        "match_id": "Mecz",
                                    }
                                )[["Data", "Sezon", "Rywal", "Mecz"]].copy()
                                st.dataframe(zebra_df(match_list_df), width="stretch", hide_index=True)

            with sub_opp_serve:
                st.markdown(f"#### Charakterystyka zagrywki {_serve_type_tooltip_html()}", unsafe_allow_html=True)
                st.caption("Target Matrix: kto zagrywa na kogo, oraz mapa stref koncowych dla wybranego serwujacego.")

                if opp_serve_rows_df.empty:
                    st.info("Brak danych zagrywki dla wybranego rywala.")
                else:
                    sf1, sf2, sf3, sf4 = st.columns([1.3, 1.0, 1.0, 1.2])
                    with sf1:
                        server_pick = st.selectbox(
                            "Serwujacy",
                            ["Wszyscy"] + list(opp_serve_player_options),
                            index=0,
                            key="opp_prof_server_pick",
                        )
                    with sf2:
                        serve_type_pick = st.selectbox(
                            "Typ zagrywki",
                            ["Wszystkie", "JUMP", "FLOAT", "HYBRYD", "VAR"],
                            index=0,
                            key="opp_prof_serve_type_pick",
                        )
                    with sf3:
                        serve_set_phase_pick = st.selectbox(
                            "Faza seta (serwis)",
                            ["Wszystko", "0-10", "11-19", "20+", "TB 10+"],
                            index=0,
                            key="opp_prof_serve_set_phase_pick",
                        )
                    with sf4:
                        receiver_pick = st.selectbox(
                            "Przyjmujacy rywala",
                            ["Wszyscy"] + list(opp_serve_receiver_options),
                            index=0,
                            key="opp_prof_receiver_pick",
                        )

                    serve_prof_df = opp_serve_rows_df.copy()
                    if server_pick != "Wszyscy":
                        serve_prof_df = serve_prof_df[serve_prof_df["server_name"].astype(str) == str(server_pick)].copy()
                    if receiver_pick != "Wszyscy":
                        serve_prof_df = serve_prof_df[serve_prof_df["receiver_name"].astype(str) == str(receiver_pick)].copy()
                    serve_type_reverse = {v: k for k, v in SERVE_TYPE_DISPLAY.items()}
                    serve_type_code = serve_type_reverse.get(str(serve_type_pick).strip().upper(), "")
                    if serve_type_code:
                        serve_prof_df = serve_prof_df[serve_prof_df["serve_type"].astype(str) == serve_type_code].copy()
                    if serve_set_phase_pick != "Wszystko":
                        serve_prof_df = serve_prof_df[serve_prof_df["set_phase_detail"].astype(str) == str(serve_set_phase_pick)].copy()

                    if serve_prof_df.empty:
                        st.info("Brak zagrywek po lokalnych filtrach.")
                    else:
                        serve_servers_n = int(len([x for x in serve_prof_df["server_name"].dropna().astype(str).unique().tolist() if str(x).strip()]))
                        serve_receivers_n = int(len([x for x in serve_prof_df["receiver_name"].dropna().astype(str).unique().tolist() if str(x).strip()]))
                        serve_aces_n = int(serve_prof_df["effect"].astype(str).isin(["#", "A"]).sum())
                        k1, k2, k3, k4 = st.columns(4)
                        k1.metric("Zagrywki", f"{int(len(serve_prof_df))}")
                        k2.metric("Serwujacy", f"{serve_servers_n}")
                        k3.metric("Przyjmujacy", f"{serve_receivers_n}")
                        k4.metric("Aces", f"{serve_aces_n}")

                        target_df = opponent_serve_target_matrix(serve_prof_df, top_n_receivers=6)
                        server_summary_df = opponent_serve_server_summary(serve_prof_df)
                        serve_phase_df = opponent_serve_phase_summary(serve_prof_df)
                        c_srv1, c_srv2, c_srv3 = st.columns([1.0, 1.1, 0.9])
                        with c_srv1:
                            st.markdown("#### Kto zagrywa na kogo")
                            if target_df.empty:
                                st.info("Brak sparowanych przyjec po aktualnych filtrach.")
                            else:
                                target_val_cols = [c for c in target_df.columns if c != "Serwujacy"]
                                st.dataframe(
                                    _style_gradient(target_df, [(target_val_cols, "Blues", 0.0, 100.0)]),
                                    width="stretch",
                                    hide_index=True,
                                )
                        with c_srv2:
                            st.markdown("#### Profil serwujacych")
                            if server_summary_df.empty:
                                st.info("Brak podsumowania serwisu po aktualnych filtrach.")
                            else:
                                server_show = _fmt_int_cols(
                                    server_summary_df.copy(),
                                    ["Serwis T", "Z predkoscia", "#", "+", "!", "-", "/", "=", "Max km/h"],
                                )
                                st.dataframe(
                                    _style_gradient(
                                        server_show,
                                        [(["Pokrycie %", "Ace%", "Err%", "Eff%"], "RdYlGn", 0.0, 100.0)],
                                    ),
                                    width="stretch",
                                    hide_index=True,
                                )
                        with c_srv3:
                            st.markdown("#### Zagrywka w fazach seta")
                            if serve_phase_df.empty:
                                st.info("Brak faz seta po aktualnych filtrach.")
                            else:
                                serve_phase_show = _fmt_int_cols(serve_phase_df.copy(), ["T"])
                                st.dataframe(
                                    _style_gradient(
                                        serve_phase_show,
                                        [(["Udzial %", "Ace%", "Err%", "Eff%"], "RdYlGn", 0.0, 100.0)],
                                    ),
                                    width="stretch",
                                    hide_index=True,
                                )

                        zone_server_pick = server_pick
                        if zone_server_pick == "Wszyscy":
                            zone_server_pick = next((x for x in opp_serve_player_options if x in set(serve_prof_df["server_name"].astype(str).tolist())), "Wszyscy")
                        zone_scope_df = serve_prof_df.copy()
                        if zone_server_pick != "Wszyscy":
                            zone_scope_df = zone_scope_df[zone_scope_df["server_name"].astype(str) == str(zone_server_pick)].copy()

                        zone_df = opponent_serve_endzone_table(zone_scope_df)
                        zone_show = pd.DataFrame()
                        zone_fig = None
                        if not zone_df.empty:
                            zone_show = _fmt_int_cols(
                                zone_df.rename(
                                    columns={
                                        "end_zone": "Strefa",
                                        "attempts": "T",
                                        "share_pct": "Udzial %",
                                        "ace_pct": "Ace%",
                                        "err_pct": "Err%",
                                        "eff_pct": "Eff%",
                                    }
                                ).copy(),
                                ["Strefa", "T"],
                            )
                            start_info = ""
                            if not zone_scope_df.empty:
                                start_top = (
                                    zone_scope_df["start_zone"]
                                    .dropna()
                                    .astype("Int64")
                                    .astype(str)
                                    .value_counts()
                                    .rename_axis("z")
                                    .reset_index(name="n")
                                    .sort_values(["n", "z"], ascending=[False, True], kind="mergesort")
                                )
                                if not start_top.empty:
                                    top_rows = start_top.head(3)
                                    start_info = "Start z: " + ", ".join([f"{r['z']} ({int(r['n'])})" for _, r in top_rows.iterrows()])
                            zone_fig = build_serve_endzone_heat_figure(
                                zone_df,
                                title=f"Mapa stref koncowych - {zone_server_pick}",
                                subtitle=start_info,
                            )

                        st.markdown("#### Mapa stref zagrywki")
                        if zone_df.empty or zone_fig is None:
                            st.info("Brak stref koncowych po aktualnych filtrach.")
                        else:
                            c_zone1, c_zone2 = st.columns([1.1, 1.0])
                            with c_zone1:
                                st.pyplot(zone_fig, width="stretch")
                            with c_zone2:
                                st.dataframe(
                                    _style_gradient(zone_show, [(["Udzial %", "Ace%", "Err%", "Eff%"], "YlOrRd", 0.0, 100.0)]),
                                    width="stretch",
                                    hide_index=True,
                                )

            with sub_opp_attack:
                st.markdown("#### Profilowanie ataku rywala")
                st.caption("Shot chart skrzydel: line vs cross, skutecznosc kierunkow i mapa stref koncowych ataku.")

                if opp_attack_rows_df.empty:
                    st.info("Brak danych ataku dla wybranego rywala.")
                else:
                    pos_map = {
                        "Skrzydla": {"atakujacy", "przyjmujacy"},
                        "Atakujacy": {"atakujacy"},
                        "Przyjmujacy": {"przyjmujacy"},
                        "Srodkowy": {"srodkowy"},
                        "Wszyscy": set(),
                    }
                    af1, af2, af3, af4, af5 = st.columns([1.0, 1.25, 1.0, 0.9, 1.0])
                    with af1:
                        attack_pos_pick = st.selectbox(
                            "Pozycja atakujacego",
                            ["Skrzydla", "Atakujacy", "Przyjmujacy", "Srodkowy", "Wszyscy"],
                            index=0,
                            key="opp_prof_attack_pos_pick",
                        )
                    attack_scope_df = opp_attack_rows_df.copy()
                    allowed_pos = pos_map.get(str(attack_pos_pick), set())
                    if allowed_pos:
                        attack_scope_df = attack_scope_df[attack_scope_df["player_position"].astype(str).isin(allowed_pos)].copy()

                    attack_player_dyn = sorted([x for x in attack_scope_df["player_name"].dropna().astype(str).unique().tolist() if str(x).strip()])
                    with af2:
                        attack_player_pick = st.selectbox(
                            "Atakujacy",
                            ["Wszyscy"] + attack_player_dyn,
                            index=0,
                            key="opp_prof_attack_player_pick",
                        )
                    with af3:
                        attack_skill_pick = st.selectbox(
                            "Rodzaj ataku",
                            ["Wszystkie", "H - mocny", "P - soft", "T - tips"],
                            index=0,
                            key="opp_prof_attack_skill_pick",
                        )
                    with af4:
                        attack_blockers_pick = st.selectbox(
                            "Blok rywala",
                            ["Wszyscy", "0", "1", "2", "3"],
                            index=0,
                            key="opp_prof_attack_blockers_pick",
                        )
                    combo_scope_df = attack_scope_df.copy()
                    if attack_player_pick != "Wszyscy":
                        combo_scope_df = combo_scope_df[combo_scope_df["player_name"].astype(str) == str(attack_player_pick)].copy()
                    combo_counts = (
                        combo_scope_df["combination"]
                        .astype(str)
                        .str.strip()
                        .str.upper()
                        .replace({"NAN": "", "NONE": "", "<NA>": ""})
                    )
                    combo_counts = combo_counts[combo_counts != ""].value_counts()
                    attack_combo_options = combo_counts.index.astype(str).tolist()
                    with af5:
                        attack_combo_pick = st.selectbox(
                            "Kombinacja",
                            ["Wszystkie"] + attack_combo_options,
                            index=0,
                            key="opp_prof_attack_combo_pick",
                        )

                    if attack_player_pick != "Wszyscy":
                        attack_scope_df = attack_scope_df[attack_scope_df["player_name"].astype(str) == str(attack_player_pick)].copy()
                    skill_reverse = {v: k for k, v in ATTACK_SKILL_TYPE_LABELS.items()}
                    attack_skill_code = skill_reverse.get(str(attack_skill_pick).strip(), "")
                    if attack_skill_code:
                        attack_scope_df = attack_scope_df[attack_scope_df["skill_type_norm"].astype(str) == attack_skill_code].copy()
                    if attack_blockers_pick in {"0", "1", "2", "3"}:
                        attack_scope_df = attack_scope_df[attack_scope_df["blockers_n"].astype(str) == str(attack_blockers_pick)].copy()
                    if attack_combo_pick != "Wszystkie":
                        attack_scope_df = attack_scope_df[attack_scope_df["combination"].astype(str) == str(attack_combo_pick)].copy()

                    if attack_scope_df.empty:
                        st.info("Brak atakow po lokalnych filtrach.")
                    else:
                        attack_players_n = int(len([x for x in attack_scope_df["player_name"].dropna().astype(str).unique().tolist() if str(x).strip()]))
                        attack_kills = int((attack_scope_df["effect"].astype(str) == "#").sum())
                        attack_errs = int((attack_scope_df["effect"].astype(str) == "=").sum())
                        attack_blocks = int((attack_scope_df["effect"].astype(str) == "/").sum())
                        attack_eff = round(100.0 * (attack_kills - attack_errs - attack_blocks) / float(len(attack_scope_df)), 1) if len(attack_scope_df) > 0 else np.nan
                        k1, k2, k3, k4 = st.columns(4)
                        k1.metric("Atak T", f"{int(len(attack_scope_df))}")
                        k2.metric("Atakujacy", f"{attack_players_n}")
                        k3.metric("Skut%", "-" if len(attack_scope_df) == 0 else f"{round(100.0 * attack_kills / float(len(attack_scope_df)), 1):.1f}%")
                        k4.metric("Eff%", "-" if not np.isfinite(attack_eff) else f"{attack_eff:.1f}%")

                        player_summary_df = opponent_attack_player_summary(attack_scope_df)
                        direction_df = opponent_attack_direction_summary(attack_scope_df)
                        phase_df = opponent_attack_phase_summary(attack_scope_df)
                        c_att1, c_att2, c_att3 = st.columns([1.15, 0.8, 0.8])
                        with c_att1:
                            st.markdown("#### Profil atakujacych")
                            if player_summary_df.empty:
                                st.info("Brak profilu atakujacych po aktualnych filtrach.")
                            else:
                                player_summary_show = _fmt_int_cols(player_summary_df.copy(), ["T", "Top kier."])
                                st.dataframe(
                                    _style_gradient(
                                        player_summary_show,
                                        [(["A%", "E%", "Prosta %", "Skos %"], "RdYlGn", 0.0, 100.0)],
                                    ),
                                    width="stretch",
                                    hide_index=True,
                                )
                        with c_att2:
                            st.markdown("#### Prosta vs skos")
                            if direction_df.empty:
                                st.info("Brak rozkladu kierunkow po aktualnych filtrach.")
                            else:
                                direction_show = _fmt_int_cols(direction_df.copy(), ["T"])
                                st.dataframe(
                                    _style_gradient(direction_show, [(["Udzial %", "A%", "E%"], "RdYlGn", 0.0, 100.0)]),
                                    width="stretch",
                                    hide_index=True,
                                )
                        with c_att3:
                            st.markdown("#### Atak w fazach seta")
                            if phase_df.empty:
                                st.info("Brak faz seta po aktualnych filtrach.")
                            else:
                                phase_show = _fmt_int_cols(phase_df.copy(), ["T"])
                                st.dataframe(
                                    _style_gradient(phase_show, [(["Udzial %", "A%", "E%"], "RdYlGn", 0.0, 100.0)]),
                                    width="stretch",
                                    hide_index=True,
                                )

                        heat_player_pick = attack_player_pick
                        if heat_player_pick == "Wszyscy":
                            heat_player_pick = next((x for x in attack_scope_df["player_name"].astype(str).tolist() if str(x).strip()), "Wszyscy")
                        heat_scope_df = attack_scope_df.copy()
                        if heat_player_pick != "Wszyscy":
                            heat_scope_df = heat_scope_df[heat_scope_df["player_name"].astype(str) == str(heat_player_pick)].copy()
                        heat_zone_df = opponent_attack_endzone_summary(heat_scope_df)
                        heat_fig = None
                        heat_table_show = pd.DataFrame()
                        if not heat_zone_df.empty:
                            heat_fig = build_attack_endzone_heat_figure(
                                heat_zone_df[["end_zone", "attempts", "skut_pct", "eff_pct"]],
                                title=f"Kierunki ataku - {heat_player_pick}",
                                subtitle="Mapa dla aktualnych filtrow ataku.",
                            )
                            heat_table_show = _fmt_int_cols(
                                heat_zone_df.rename(
                                    columns={
                                        "end_zone": "Strefa",
                                        "attempts": "T",
                                        "share_pct": "Udzial %",
                                        "skut_pct": "A%",
                                        "eff_pct": "E%",
                                    }
                                ).copy(),
                                ["Strefa", "T"],
                            )

                        st.markdown("#### Heatmapa kierunkow ataku")
                        if heat_fig is None or heat_zone_df.empty:
                            st.info("Brak stref koncowych ataku po aktualnych filtrach.")
                        else:
                            c_heat1, c_heat2 = st.columns([1.1, 0.95])
                            with c_heat1:
                                st.pyplot(heat_fig, width="stretch")
                            with c_heat2:
                                st.dataframe(
                                    _style_gradient(heat_table_show, [(["Udzial %", "A%", "E%"], "RdYlGn", 0.0, 100.0)]),
                                    width="stretch",
                                    hide_index=True,
                                )

            with sub_opp_rot:
                st.markdown("#### Podatnosc rotacji rywala")
                st.caption("SO/BP po P1-P6 dla lokalnej proby meczow rywala.")

                if opp_rotation_rows_df.empty:
                    st.info("Brak danych rotacyjnych dla wybranego rywala.")
                else:
                    rot_summary_df = _fmt_int_cols(
                        opponent_rotation_summary(opp_rotation_rows_df),
                        ["Wymiany", "SO N", "BP N", "SO+BP N"],
                    )
                    rot_detail_df = _fmt_int_cols(
                        opponent_rotation_match_detail(opp_rotation_rows_df),
                        ["Wymiany", "SO N", "BP N"],
                    )
                    if rot_summary_df.empty:
                        st.info("Brak podsumowania rotacji po aktualnych filtrach.")
                    else:
                        worst_row = rot_summary_df.sort_values(["SO+BP%", "Wymiany"], ascending=[True, False], kind="mergesort").head(1)
                        best_row = rot_summary_df.sort_values(["SO+BP%", "Wymiany"], ascending=[False, False], kind="mergesort").head(1)
                        total_ex = int(pd.to_numeric(rot_summary_df["Wymiany"], errors="coerce").fillna(0).sum())
                        k1, k2, k3, k4 = st.columns(4)
                        k1.metric("Wymiany", f"{total_ex}")
                        k2.metric("Rotacji", f"{int(len(rot_summary_df))}")
                        if not worst_row.empty:
                            k3.metric("Najsłabsza", f"{worst_row.iloc[0]['Rotacja']}", f"{float(worst_row.iloc[0]['SO+BP%']):.1f}%")
                        if not best_row.empty:
                            k4.metric("Najmocniejsza", f"{best_row.iloc[0]['Rotacja']}", f"{float(best_row.iloc[0]['SO+BP%']):.1f}%")

                        c_rot1, c_rot2 = st.columns([1.05, 1.15])
                        with c_rot1:
                            st.markdown("#### P1-P6")
                            st.dataframe(
                                _style_gradient(rot_summary_df, [(["SO%", "BP%", "SO+BP%"], "RdYlGn", 0.0, 100.0)]),
                                width="stretch",
                                hide_index=True,
                            )
                        with c_rot2:
                            st.markdown("#### Wykres SO/BP po rotacjach")
                            chart_df = rot_summary_df.set_index("Rotacja")[["SO%", "BP%", "SO+BP%"]]
                            st.bar_chart(chart_df, width="stretch", height=320)

                        st.markdown("#### Szczegoly mecz po meczu")
                        if rot_detail_df.empty:
                            st.info("Brak detalu rotacji po meczach.")
                        else:
                            st.dataframe(
                                _style_gradient(rot_detail_df, [(["SO%", "BP%", "SO+BP%"], "RdYlGn", 0.0, 100.0)]),
                                width="stretch",
                                hide_index=True,
                            )

    with tab_sim:
        st.subheader("Podobienstwo taktyczne")
        st.caption(
            "Silnik podobienstwa profilu taktycznego: jawnie projektowane cechy + weighted cosine similarity. "
            "Obsluguje profile `zespol`, `setter`, `atakujacy`, `przyjmujacy` i `srodkowy`."
        )

        sim_team_options = [x for x in teams_all if str(x).strip()]
        if len(sim_team_options) < 2:
            st.info("Potrzebne sa co najmniej dwa zespoly w aktualnym zakresie filtrow.")
        else:
            sim_recent_opts = {
                "Aktualny zakres": 0,
                "Ostatnie 5 meczow": 5,
                "Ostatnie 10 meczow": 10,
            }
            sc0, sc1, sc2, sc3, sc4 = st.columns([0.95, 1.15, 1.0, 0.8, 0.7])
            with sc0:
                sim_profile_type = st.selectbox(
                    "Profil",
                    ["Zespol", "Setter", "Atakujacy", "Przyjmujacy", "Srodkowy"],
                    index=0,
                    key="tactical_sim_profile_type",
                )
            with sc1:
                sim_scope_label = st.selectbox(
                    "Zakres snapshotu",
                    list(sim_recent_opts.keys()),
                    index=1,
                    key="tactical_sim_scope",
                )
            with sc2:
                sim_mode = st.selectbox(
                    "Tryb",
                    ["Styl", "Styl + jakosc"],
                    index=1,
                    key="tactical_sim_mode",
                )
            with sc3:
                sim_top_k = int(st.number_input("Top K", min_value=3, max_value=20, value=5, step=1, key="tactical_sim_topk"))
            with sc4:
                sim_min_matches = int(
                    st.number_input("Min meczow", min_value=1, max_value=50, value=3, step=1, key="tactical_sim_min_matches")
                )

            sc5, sc6 = st.columns([0.9, 1.1])
            with sc5:
                default_min_sample = 0 if sim_profile_type == "Zespol" else 60
                sim_min_sample = int(
                    st.number_input(
                        "Min proba",
                        min_value=0,
                        max_value=5000,
                        value=int(default_min_sample),
                        step=10,
                        key=f"tactical_sim_min_sample_{sim_profile_type}",
                    )
                )
            with sc6:
                default_exclude_same = bool(sim_profile_type != "Zespol")
                sim_exclude_same_team = st.checkbox(
                    "Wyklucz ten sam zespol",
                    value=default_exclude_same,
                    key=f"tactical_sim_exclude_same_{sim_profile_type}",
                )

            sim_block_weights = _normalize_tactical_block_weights(sim_profile_type)
            with st.expander("Wagi blokow similarity", expanded=False):
                raw_block_weights: dict[str, float] = {}
                base_block_weights = _tactical_block_weights(sim_profile_type)
                bw_cols_n = min(4, max(1, len(base_block_weights)))
                bw_cols = st.columns(bw_cols_n)
                for idx, (block_name, default_weight) in enumerate(base_block_weights.items()):
                    with bw_cols[idx % bw_cols_n]:
                        raw_block_weights[str(block_name)] = float(
                            st.slider(
                                str(block_name),
                                min_value=0,
                                max_value=100,
                                value=int(round(float(default_weight) * 100.0)),
                                step=5,
                                key=f"tactical_sim_block_weight_{sim_profile_type}_{block_name}",
                            )
                        ) / 100.0
                sim_block_weights = _normalize_tactical_block_weights(
                    sim_profile_type,
                    block_weights_override=raw_block_weights,
                )
                st.caption(
                    "Po normalizacji: "
                    + " | ".join(
                        f"{block}: {100.0 * float(weight):.0f}%"
                        for block, weight in sim_block_weights.items()
                    )
                )

            st.caption(
                "Tryb `Styl` ignoruje czesc cech jakosciowych i skupia sie na wyborach taktycznych. "
                "`Styl + jakosc` dorzuca wykonanie. Metryki sa dodatkowo wygładzane do sredniej puli przez shrinkage. "
                "Wagi blokow mozna lokalnie przestawiac bez przebudowy snapshotow."
            )

            sim_recent_n = int(sim_recent_opts.get(sim_scope_label, 0))
            sim_scope_key = tuple(list(analysis_scope_key) + ["tactical_sim", sim_recent_n])
            with st.spinner("Buduje snapshoty taktyczne..."):
                sim_snapshots_df = get_tactical_similarity_snapshots(
                    sim_scope_key,
                    events_scope,
                    files_scope,
                    recent_n=sim_recent_n,
                    profile_type=sim_profile_type,
                )
            if sim_snapshots_df.empty:
                st.info("Brak snapshotow taktycznych po aktualnych filtrach.")
            else:
                sim_snapshots_df = sim_snapshots_df.copy()
                sim_snapshots_df["team_name"] = sim_snapshots_df["team_name"].map(normalize_team_name).astype(str).str.strip()
                sim_snapshots_df["profile_label"] = sim_snapshots_df.get("profile_label", sim_snapshots_df["team_name"]).astype(str).str.strip()
                sim_snapshots_df["matches_n"] = pd.to_numeric(sim_snapshots_df["matches_n"], errors="coerce").fillna(0).round(0).astype(int)
                sim_snapshots_df["exchanges_n"] = pd.to_numeric(sim_snapshots_df["exchanges_n"], errors="coerce").fillna(0).round(0).astype(int)

                if sim_profile_type == "Zespol":
                    query_team_options = sorted(sim_snapshots_df["team_name"].dropna().astype(str).unique().tolist())
                    default_query_team = base_team if str(base_team or "").strip() in query_team_options else query_team_options[0]
                    sim_query_label = st.selectbox(
                        "Profil bazowy",
                        query_team_options,
                        index=query_team_options.index(default_query_team) if default_query_team in query_team_options else 0,
                        key="tactical_sim_query_team",
                    )
                else:
                    query_team_options = sorted(sim_snapshots_df["team_name"].dropna().astype(str).unique().tolist())
                    default_query_team = base_team if str(base_team or "").strip() in query_team_options else query_team_options[0]
                    qc1, qc2 = st.columns([1.0, 1.25])
                    with qc1:
                        query_team_pick = st.selectbox(
                            "Zespol bazowy",
                            query_team_options,
                            index=query_team_options.index(default_query_team) if default_query_team in query_team_options else 0,
                            key=f"tactical_sim_query_team_{sim_profile_type}",
                        )
                    entity_pool = (
                        sim_snapshots_df[sim_snapshots_df["team_name"].astype(str) == str(query_team_pick).strip()]
                        .sort_values(["matches_n", "entity_name"], ascending=[False, True], kind="mergesort")
                    )
                    entity_options = entity_pool["profile_label"].astype(str).tolist()
                    with qc2:
                        sim_query_label = st.selectbox(
                            "Profil bazowy",
                            entity_options,
                            index=0,
                            key=f"tactical_sim_query_entity_{sim_profile_type}",
                        )

                query_row = sim_snapshots_df[sim_snapshots_df["profile_label"].astype(str) == str(sim_query_label).strip()].head(1)
                if query_row.empty:
                    query_row = sim_snapshots_df[sim_snapshots_df["team_name"].astype(str) == str(sim_query_label).strip()].head(1)
                if query_row.empty:
                    st.info("Wybrany profil nie ma snapshotu po aktualnych filtrach.")
                else:
                    q_matches = int(pd.to_numeric(query_row.iloc[0].get("matches_n"), errors="coerce")) if pd.notna(pd.to_numeric(query_row.iloc[0].get("matches_n"), errors="coerce")) else 0
                    q_exchanges = int(pd.to_numeric(query_row.iloc[0].get("exchanges_n"), errors="coerce")) if pd.notna(pd.to_numeric(query_row.iloc[0].get("exchanges_n"), errors="coerce")) else 0
                    q_cov = float(pd.to_numeric(query_row.iloc[0].get("coverage_pct"), errors="coerce")) if pd.notna(pd.to_numeric(query_row.iloc[0].get("coverage_pct"), errors="coerce")) else 0.0
                    pool_n = int((sim_snapshots_df["matches_n"] >= int(sim_min_matches)).sum())
                    if int(sim_min_sample) > 0:
                        pool_n = int(
                            (
                                (sim_snapshots_df["matches_n"] >= int(sim_min_matches))
                                & (sim_snapshots_df["exchanges_n"] >= int(sim_min_sample))
                            ).sum()
                        )
                    sample_label = "Wymiany bazowe" if sim_profile_type == "Zespol" else "Akcje bazowe"

                    kc1, kc2, kc3, kc4 = st.columns(4)
                    kc1.metric("Mecze bazowe", f"{q_matches}")
                    kc2.metric(sample_label, f"{q_exchanges}")
                    kc3.metric("Pokrycie cech", f"{q_cov:.1f}%")
                    kc4.metric("Profile w puli", f"{pool_n}")

                    if q_matches < int(sim_min_matches):
                        st.warning(
                            f"Profil bazowy ma tylko {q_matches} meczow w snapshotcie, a prog wynosi {int(sim_min_matches)}. "
                            "Obniz prog albo wybierz szerszy zakres."
                        )
                    elif int(sim_min_sample) > 0 and q_exchanges < int(sim_min_sample):
                        st.warning(
                            f"Profil bazowy ma probe {q_exchanges}, a prog wynosi {int(sim_min_sample)}. "
                            "Obniz prog proby albo wybierz szerszy zakres."
                        )

                    sim_df = compute_tactical_similarity(
                        sim_snapshots_df,
                        query_label=sim_query_label,
                        mode=sim_mode,
                        top_k=int(sim_top_k),
                        min_matches=int(sim_min_matches),
                        profile_type=sim_profile_type,
                        min_sample=int(sim_min_sample),
                        exclude_same_team=bool(sim_exclude_same_team),
                        block_weights_override=sim_block_weights,
                    )
                    if sim_df.empty:
                        st.info("Brak podobnych profili po progu meczow.")
                    else:
                        sim_show = _fmt_int_cols(sim_df.copy(), ["Mecze", "Proba"])
                        if sim_profile_type == "Zespol":
                            sim_show = sim_show.drop(columns=["Zespol"], errors="ignore")
                        st.markdown(f"#### Najbardziej podobne profile: {sim_profile_type.lower()}")
                        st.dataframe(
                            _style_gradient(
                                sim_show,
                                [(["Similarity", "Confidence"], "RdYlGn", 0.0, 100.0)],
                            ),
                            width="stretch",
                            hide_index=True,
                        )
                        tactical_sim_export = sim_show.copy()

                        sim_candidate_options = sim_df["Profil"].astype(str).tolist()
                        sim_candidate = st.selectbox(
                            "Analizowany podobny profil",
                            sim_candidate_options,
                            index=0,
                            key="tactical_sim_candidate",
                        )
                        cand_row = sim_df[sim_df["Profil"].astype(str) == str(sim_candidate)].head(1)
                        cand_sim = float(pd.to_numeric(cand_row.iloc[0].get("Similarity"), errors="coerce")) if not cand_row.empty and pd.notna(pd.to_numeric(cand_row.iloc[0].get("Similarity"), errors="coerce")) else np.nan
                        cand_conf = float(pd.to_numeric(cand_row.iloc[0].get("Confidence"), errors="coerce")) if not cand_row.empty and pd.notna(pd.to_numeric(cand_row.iloc[0].get("Confidence"), errors="coerce")) else np.nan

                        ec1, ec2 = st.columns([1.15, 1.0])
                        with ec1:
                            st.markdown("#### Dlaczego podobny")
                            if pd.notna(cand_sim) or pd.notna(cand_conf):
                                st.caption(
                                    f"Porownanie `{sim_query_label}` vs `{sim_candidate}`. "
                                    f"Similarity: {cand_sim:.1f} | Confidence: {cand_conf:.1f}"
                                    if pd.notna(cand_sim) and pd.notna(cand_conf)
                                    else f"Porownanie `{sim_query_label}` vs `{sim_candidate}`."
                                )
                            near_df, far_df, block_df = explain_tactical_similarity(
                                sim_snapshots_df,
                                query_label=sim_query_label,
                                candidate_label=sim_candidate,
                                mode=sim_mode,
                                top_n=5,
                                profile_type=sim_profile_type,
                                block_weights_override=sim_block_weights,
                            )
                            if near_df.empty:
                                st.info("Brak explainability dla tej pary.")
                            else:
                                st.markdown("**Najbardziej podobne cechy**")
                                st.dataframe(
                                    _style_gradient(
                                        near_df,
                                        [(["Zgodnosc"], "RdYlGn", 0.0, 100.0)],
                                    ),
                                    width="stretch",
                                    hide_index=True,
                                )
                                tactical_sim_near_export = near_df.copy()
                                st.markdown("**Najbardziej rozne cechy**")
                                st.dataframe(
                                    _style_gradient(
                                        far_df,
                                        [(["Roznica"], "YlOrRd", 0.0, 100.0), (["Zgodnosc"], "RdYlGn", 0.0, 100.0)],
                                    ),
                                    width="stretch",
                                    hide_index=True,
                                )
                                tactical_sim_far_export = far_df.copy()
                        with ec2:
                            st.markdown("#### Similarity blokowa")
                            if block_df.empty:
                                st.info("Brak blokow do porownania.")
                            else:
                                st.dataframe(
                                    _style_gradient(
                                        block_df,
                                        [(["Similarity"], "RdYlGn", 0.0, 100.0)],
                                    ),
                                    width="stretch",
                                    hide_index=True,
                                )
                                tactical_sim_block_export = block_df.copy()
                                try:
                                    block_chart_df = block_df.set_index("Blok")[["Similarity"]]
                                    st.bar_chart(block_chart_df, width="stretch", height=280)
                                except Exception:
                                    pass

    with tab_serve:
        st.markdown(f"### Serwis {_serve_type_tooltip_html()}", unsafe_allow_html=True)
        st.caption("Liczenie jak w v_asist.py: typ zagrywki z code + hit_type, predkosc tylko z serve_speed/custom.")
        c1, c2, c3 = st.columns([1.0, 1.0, 1.0])
        with c1:
            min_team_n = int(st.number_input("Min serwis T (zespoly)", min_value=1, max_value=5000, value=20, step=1))
        with c2:
            min_player_n = int(st.number_input("Min serwis T (zawodnicy)", min_value=1, max_value=5000, value=15, step=1))
        with c3:
            min_run_n = int(st.number_input("Min serwis T (1-4+)", min_value=1, max_value=5000, value=3, step=1))

        serves_all = _prepare_serve_events(events_scope)
        if serves_all.empty:
            st.info("Brak zagrywek po aktywnych filtrach.")
        else:
            serves_spd = serves_all[pd.notna(pd.to_numeric(serves_all["serve_speed"], errors="coerce"))].copy()
            k1, k2, k3 = st.columns(3)
            k1.metric("Serwis T", f"{int(len(serves_all))}")
            k2.metric("Z predkoscia", f"{int(len(serves_spd))}")
            cov_global = round(100.0 * float(len(serves_spd)) / float(len(serves_all)), 1) if len(serves_all) > 0 else 0.0
            k3.metric("Pokrycie predkosci", f"{cov_global:.1f}%")

            serve_effect_team_df = serve_type_effect_table(serves_all, ["team_name"])
            serve_effect_player_df = serve_type_effect_table(serves_all, ["team_name", "player_fullname"])
            serve_team_speed_df = serve_speed_rank_table(serves_all, ["team_name"])
            serve_player_speed_df = serve_speed_rank_table(serves_all, ["team_name", "player_fullname"])
            serve_run_team_df = serve_run_summary_table(serves_all, ["team_name"])
            serve_run_player_df = serve_run_summary_table(serves_all, ["team_name", "player_fullname"])

            def _filter_effect_scope(df_in: pd.DataFrame, key_cols: list[str], min_n: int) -> pd.DataFrame:
                if df_in is None or df_in.empty:
                    return pd.DataFrame(columns=df_in.columns if isinstance(df_in, pd.DataFrame) else [])
                base = df_in[df_in["Typ"].astype(str) == "ALL"].copy()
                if base.empty:
                    return df_in.copy()
                keep = base[pd.to_numeric(base["Serwis T"], errors="coerce").fillna(0) >= int(min_n)][key_cols].drop_duplicates()
                if keep.empty:
                    return df_in.iloc[0:0].copy()
                out = df_in.merge(keep.assign(_keep=1), on=key_cols, how="inner").drop(columns=["_keep"], errors="ignore")
                return out.copy()

            def _format_serve_table(df_in: pd.DataFrame, int_cols: list[str], float_cols: list[str]) -> pd.DataFrame:
                out = _fmt_int_cols(df_in.copy(), [c for c in int_cols if c in df_in.columns])
                for c in [x for x in float_cols if x in out.columns]:
                    out[c] = pd.to_numeric(out[c], errors="coerce").round(1)
                return out

            serve_effect_team_df = _filter_effect_scope(serve_effect_team_df, ["team_name"], int(min_team_n))
            serve_effect_player_df = _filter_effect_scope(serve_effect_player_df, ["team_name", "player_fullname"], int(min_player_n))
            if not serve_team_speed_df.empty:
                serve_team_speed_df = serve_team_speed_df[pd.to_numeric(serve_team_speed_df["Proby (lacznie)"], errors="coerce").fillna(0) >= int(min_team_n)].copy()
            if not serve_player_speed_df.empty:
                serve_player_speed_df = serve_player_speed_df[pd.to_numeric(serve_player_speed_df["Proby (lacznie)"], errors="coerce").fillna(0) >= int(min_player_n)].copy()
            if not serve_run_team_df.empty:
                team_keep = (
                    serve_run_team_df.groupby("team_name", observed=True)["Serwis T"]
                    .sum()
                    .rename("_sum")
                    .reset_index()
                )
                team_keep = team_keep[pd.to_numeric(team_keep["_sum"], errors="coerce").fillna(0) >= int(min_team_n)][["team_name"]]
                serve_run_team_df = serve_run_team_df.merge(team_keep.assign(_keep=1), on=["team_name"], how="inner").drop(columns=["_keep"], errors="ignore")
                serve_run_team_df = serve_run_team_df[pd.to_numeric(serve_run_team_df["Serwis T"], errors="coerce").fillna(0) >= int(min_run_n)].copy()
            if not serve_run_player_df.empty:
                pl_keep = (
                    serve_run_player_df.groupby(["team_name", "player_fullname"], observed=True)["Serwis T"]
                    .sum()
                    .rename("_sum")
                    .reset_index()
                )
                pl_keep = pl_keep[pd.to_numeric(pl_keep["_sum"], errors="coerce").fillna(0) >= int(min_player_n)][["team_name", "player_fullname"]]
                serve_run_player_df = serve_run_player_df.merge(pl_keep.assign(_keep=1), on=["team_name", "player_fullname"], how="inner").drop(columns=["_keep"], errors="ignore")
                serve_run_player_df = serve_run_player_df[pd.to_numeric(serve_run_player_df["Serwis T"], errors="coerce").fillna(0) >= int(min_run_n)].copy()

            sub_eff, sub_speed, sub_run = st.tabs(["Typ + efekt", "Predkosc", "1-4+ w serii"])

            with sub_eff:
                st.markdown("#### Zespoly")
                if serve_effect_team_df.empty:
                    st.info("Brak danych serwisowych dla zespolow po aktywnych filtrach.")
                else:
                    serve_effect_team_show = _format_serve_table(
                        serve_effect_team_df.rename(columns={"team_name": "Zespol", "Typ": "Typ"}).copy(),
                        ["Serwis T", "Z predkoscia", "#", "+", "!", "-", "/", "=", "Max km/h"],
                        ["Pokrycie %", "Sr. km/h", "Ace%", "Err%", "Eff%"],
                    )
                    serve_effect_team_show["Typ"] = serve_effect_team_show["Typ"].map(_serve_type_label)
                    st.dataframe(
                        _style_gradient(
                            serve_effect_team_show,
                            [
                                (["Pokrycie %", "Sr. km/h", "Ace%", "Eff%"], "RdYlGn", None, None),
                                (["Err%"], "YlOrRd", 0.0, 40.0),
                            ],
                        ),
                        width="stretch",
                        hide_index=True,
                        height=380,
                    )
                    serve_effect_team_export = serve_effect_team_show.copy()

                st.markdown("#### Zawodnicy")
                if serve_effect_player_df.empty:
                    st.info("Brak danych zawodnikow po aktywnych filtrach.")
                else:
                    serve_effect_player_show = _format_serve_table(
                        serve_effect_player_df.rename(columns={"team_name": "Zespol", "player_fullname": "Zawodnik"}).copy(),
                        ["Serwis T", "Z predkoscia", "#", "+", "!", "-", "/", "=", "Max km/h"],
                        ["Pokrycie %", "Sr. km/h", "Ace%", "Err%", "Eff%"],
                    )
                    serve_effect_player_show["Typ"] = serve_effect_player_show["Typ"].map(_serve_type_label)
                    st.dataframe(
                        _style_gradient(
                            serve_effect_player_show,
                            [
                                (["Pokrycie %", "Sr. km/h", "Ace%", "Eff%"], "RdYlGn", None, None),
                                (["Err%"], "YlOrRd", 0.0, 40.0),
                            ],
                        ),
                        width="stretch",
                        hide_index=True,
                        height=420,
                    )
                    serve_effect_player_export = serve_effect_player_show.copy()

            with sub_speed:
                st.markdown("#### Zespoly")
                if serve_team_speed_df.empty:
                    st.info("Brak danych predkosci dla zespolow po aktywnych filtrach.")
                else:
                    serve_team_show = _format_serve_table(
                        serve_team_speed_df.rename(columns={"team_name": "Zespol"}).copy(),
                        ["Max km/h", "Proby (z predkoscia)", "Proby (lacznie)"],
                        ["Sr. km/h", "Pokrycie %"],
                    )
                    serve_team_show = _rename_serve_type_display_cols(serve_team_show)
                    st.dataframe(
                        _style_gradient(
                            serve_team_show,
                            [
                                (["Sr. km/h", "Pokrycie %"], "RdYlGn", None, None),
                            ],
                        ),
                        width="stretch",
                        hide_index=True,
                    )
                    serve_team_export = serve_team_show.copy()

                st.markdown("#### Zawodnicy")
                if serve_player_speed_df.empty:
                    st.info("Brak danych predkosci dla zawodnikow po aktywnych filtrach.")
                else:
                    serve_player_show = _format_serve_table(
                        serve_player_speed_df.rename(columns={"team_name": "Zespol", "player_fullname": "Zawodnik"}).copy(),
                        ["Max km/h", "Proby (z predkoscia)", "Proby (lacznie)"],
                        ["Sr. km/h", "Pokrycie %"],
                    )
                    serve_player_show = _rename_serve_type_display_cols(serve_player_show)
                    st.dataframe(
                        _style_gradient(
                            serve_player_show,
                            [
                                (["Sr. km/h", "Pokrycie %"], "RdYlGn", None, None),
                            ],
                        ),
                        width="stretch",
                        hide_index=True,
                        height=420,
                    )
                    serve_player_export = serve_player_show.copy()

            with sub_run:
                st.caption("Zagrywka w serii jak w v_asist.py: 1., 2., 3., 4+ tej samej osoby w kolejnych zagrywkach bez zmiany serwujacego.")
                st.markdown("#### Zespoly")
                if serve_run_team_df.empty:
                    st.info("Brak danych serii zagrywki dla zespolow.")
                else:
                    serve_run_team_show = _format_serve_table(
                        serve_run_team_df.rename(columns={"team_name": "Zespol"}).copy(),
                        ["Serwis T", "Z predkoscia", "Max km/h", "Aces", "Bledy"],
                        ["Pokrycie %", "Sr. km/h", "Ace%", "Err%", "Eff%"],
                    )
                    serve_run_team_show = _rename_serve_type_display_cols(serve_run_team_show)
                    st.dataframe(
                        _style_gradient(
                            serve_run_team_show,
                            [
                                (["Sr. km/h", "Ace%", "Eff%"], "RdYlGn", None, None),
                                (["Err%"], "YlOrRd", 0.0, 40.0),
                            ],
                        ),
                        width="stretch",
                        hide_index=True,
                        height=360,
                    )
                    serve_run_team_export = serve_run_team_show.copy()

                st.markdown("#### Zawodnicy")
                if serve_run_player_df.empty:
                    st.info("Brak danych serii zagrywki dla zawodnikow.")
                else:
                    serve_run_player_show = _format_serve_table(
                        serve_run_player_df.rename(columns={"team_name": "Zespol", "player_fullname": "Zawodnik"}).copy(),
                        ["Serwis T", "Z predkoscia", "Max km/h", "Aces", "Bledy"],
                        ["Pokrycie %", "Sr. km/h", "Ace%", "Err%", "Eff%"],
                    )
                    serve_run_player_show = _rename_serve_type_display_cols(serve_run_player_show)
                    st.dataframe(
                        _style_gradient(
                            serve_run_player_show,
                            [
                                (["Sr. km/h", "Ace%", "Eff%"], "RdYlGn", None, None),
                                (["Err%"], "YlOrRd", 0.0, 40.0),
                            ],
                        ),
                        width="stretch",
                        hide_index=True,
                        height=420,
                    )
                    serve_run_player_export = serve_run_player_show.copy()

    with tab_trendy:
        st.subheader("Trendy (sezony)")
        seasons_all = available_seasons(conn)
        if not seasons_all:
            st.warning("Brak sezonów w bazie (season_id). Zaimportuj pliki lub popraw nazewnictwo plików.")
        else:
            default = "2526" if "2526" in seasons_all else seasons_all[-1]
            default_pick = [s for s in selected_seasons if s in set(seasons_all)] if selected_seasons else [default]
            if not default_pick:
                default_pick = [default]
            pick = st.multiselect(
                "Sezony do analizy",
                options=seasons_all,
                default=default_pick,
            )

            c1, c2, c3 = st.columns([1, 1, 2])
            with c1:
                min_matches = st.number_input("Min. meczów", min_value=0, max_value=200, value=6, step=1)
            with c2:
                min_exchanges = st.number_input("Min. wymian (SB)", min_value=0, max_value=50000, value=0, step=50)
            with c3:
                if st.button("Przelicz match_team_summary"):
                    n_written = rebuild_match_team_summary(conn, season_filter=pick if pick else None)
                    st.success(f"Przeliczono: {n_written} rekordów w match_team_summary")

            mts = load_match_team_summary(conn)
            if mts is None or mts.empty:
                st.info("Tabela match_team_summary jest pusta. Kliknij 'Przelicz...' albo wykonaj import plików.")
            else:
                rank = league_ranking_from_summary(mts, pick)
                if min_matches > 0 and "matches" in rank.columns:
                    rank = rank[rank["matches"] >= int(min_matches)].copy()
                if min_exchanges > 0 and "sb_n" in rank.columns:
                    rank = rank[rank["sb_n"] >= int(min_exchanges)].copy()

                st.markdown("### Ranking (agregacja po wybranych sezonach)")
                st.dataframe(zebra_df(rank), width="stretch", height=520)

                st.markdown("### Trend per sezon")
                tr = league_trends_table(mts, pick)
                if not tr.empty:
                    if min_matches > 0 and "matches" in tr.columns:
                        tr = tr[pd.to_numeric(tr["matches"], errors="coerce").fillna(0) >= int(min_matches)].copy()
                    if min_exchanges > 0 and "sb_n" in tr.columns:
                        tr = tr[pd.to_numeric(tr["sb_n"], errors="coerce").fillna(0) >= int(min_exchanges)].copy()

                    tr["season_sort"] = tr["season_id"].map(_season_sort_key)
                    tr = tr.sort_values(["team_name", "season_sort", "season_id"], kind="mergesort")
                    tr_show = tr.drop(columns=["season_sort"], errors="ignore")
                    st.dataframe(zebra_df(tr_show), width="stretch", height=420)

                    yoy = team_yoy_table(tr)
                    yoy_cols = [
                        "team_name",
                        "season_from",
                        "season_to",
                        "matches_from",
                        "matches_to",
                        "so_pct_from",
                        "so_pct_to",
                        "delta_so_pp",
                        "bp_pct_from",
                        "bp_pct_to",
                        "delta_bp_pp",
                        "sb_pct_from",
                        "sb_pct_to",
                        "delta_sb_pp",
                    ]
                    if yoy.empty:
                        st.info("Brak danych YoY (wymagane min. 2 sezony na zespol po filtrach).")
                    else:
                        yoy = yoy.sort_values(["team_name", "to_sort"], kind="mergesort")
                        latest_yoy = (
                            yoy.groupby("team_name", observed=True, as_index=False)
                            .tail(1)
                            .sort_values(
                                ["delta_sb_pp", "delta_so_pp", "delta_bp_pp", "team_name"],
                                ascending=[False, False, False, True],
                                kind="mergesort",
                            )
                            .reset_index(drop=True)
                        )

                        latest_show = _fmt_int_cols(latest_yoy[yoy_cols].copy(), ["matches_from", "matches_to"])
                        yoy_show = _fmt_int_cols(yoy[yoy_cols].copy(), ["matches_from", "matches_to"])

                        st.markdown("### Trend YoY (ostatni sezon vs poprzedni)")
                        st.caption("`delta_*_pp` = zmiana w punktach procentowych sezon do sezonu.")
                        st.dataframe(
                            _style_delta_pp_table(latest_show, ["delta_so_pp", "delta_bp_pp", "delta_sb_pp"]),
                            width="stretch",
                            height=420,
                            hide_index=True,
                        )

                        st.markdown("### Trend YoY (pelna historia)")
                        st.dataframe(
                            _style_delta_pp_table(yoy_show, ["delta_so_pp", "delta_bp_pp", "delta_sb_pp"]),
                            width="stretch",
                            height=520,
                            hide_index=True,
                        )
                        team_yoy_export = yoy_show.copy()
                else:
                    st.info("Brak danych trendów dla wybranych sezonów.")

    with tab_names:
        st.subheader("Warianty nazw (kontrola jakosci)")
        st.caption(
            "Tabela pokazuje warianty nazw wykryte w aktualnym zakresie filtrow. "
            "Po naprawie (sidebar -> Higiena danych) te listy powinny byc puste."
        )

        c1, c2 = st.columns(2)
        with c1:
            st.markdown("#### Zespoly")
            if team_name_variants_summary_df is None or team_name_variants_summary_df.empty:
                st.success("Brak wykrytych wariantow nazw zespolow.")
            else:
                st.warning(f"Wykryto {len(team_name_variants_summary_df)} grup wariantow nazw zespolow.")
                st.dataframe(team_name_variants_summary_df, width="stretch", hide_index=True)
                with st.expander("Szczegoly wariantow zespolow", expanded=False):
                    st.dataframe(team_name_variants_detail_df, width="stretch", hide_index=True)
                team_name_variants_export = team_name_variants_detail_df.copy()

        with c2:
            st.markdown("#### Zawodnicy")
            if player_name_variants_summary_df is None or player_name_variants_summary_df.empty:
                st.success("Brak wykrytych wariantow nazw zawodnikow.")
            else:
                st.warning(f"Wykryto {len(player_name_variants_summary_df)} grup wariantow nazw zawodnikow.")
                st.dataframe(player_name_variants_summary_df, width="stretch", hide_index=True)
                with st.expander("Szczegoly wariantow zawodnikow", expanded=False):
                    st.dataframe(player_name_variants_detail_df, width="stretch", hide_index=True)
                player_name_variants_export = player_name_variants_detail_df.copy()

    with tab_export:
        st.subheader("Eksport raportu")
        report_sections: list[tuple[str, pd.DataFrame]] = [
            ("Zespoly - metryki", team_metrics_export),
            ("Zespoly - atak po przyjeciu i kontra", team_rx_counter_export),
            ("Zespoly - atak w setach", team_set_attack_export),
            ("Zespoly - atak w oknach punktowych", team_window_attack_export),
            ("Serwis - efekt i typ zespoly", serve_effect_team_export),
            ("Serwis - efekt i typ zawodnicy", serve_effect_player_export.head(200)),
            ("Serwis - predkosc zespoly (JUMP/FLOAT/HYBRYD/VAR)", serve_team_export),
            ("Serwis - predkosc zawodnicy (JUMP/FLOAT/HYBRYD/VAR)", serve_player_export.head(200)),
            ("Serwis - seria 1-4+ zespoly", serve_run_team_export),
            ("Serwis - seria 1-4+ zawodnicy", serve_run_player_export.head(200)),
            ("Zawodnicy - metryki", player_metrics_export.head(120)),
            ("Pozycje - metryki", position_metrics_export),
            ("Top10 zawodnikow per pozycja", top10_export),
            ("Ranking SO/BP", ranking_export),
            ("Ranking xSO/xBP", xsb_export),
            ("Clutch index (20+ i TB10+)", clutch_export),
            ("Ranking SO/BP - warianty", variant_rank_export),
            ("Ranking SO/BP - rotacje P1-P6", rotation_export),
            ("Trend YoY (sezon do sezonu)", team_yoy_export),
            (f"{base_team} vs rywale (SO/BP)", base_vs_export),
        ]
        if team_name_variants_export is not None and not team_name_variants_export.empty:
            report_sections.append(("Higiena nazw - zespoly (warianty)", team_name_variants_export))
        if player_name_variants_export is not None and not player_name_variants_export.empty:
            report_sections.append(("Higiena nazw - zawodnicy (warianty)", player_name_variants_export))
        if live_vs_export is not None and not live_vs_export.empty:
            report_sections.append(("Live vs historia", live_vs_export))
        if tactical_sim_export is not None and not tactical_sim_export.empty:
            report_sections.append(("Podobienstwo taktyczne - ranking", tactical_sim_export))
        if tactical_sim_near_export is not None and not tactical_sim_near_export.empty:
            report_sections.append(("Podobienstwo taktyczne - podobne cechy", tactical_sim_near_export))
        if tactical_sim_far_export is not None and not tactical_sim_far_export.empty:
            report_sections.append(("Podobienstwo taktyczne - rozne cechy", tactical_sim_far_export))
        if tactical_sim_block_export is not None and not tactical_sim_block_export.empty:
            report_sections.append(("Podobienstwo taktyczne - similarity blokowa", tactical_sim_block_export))

        st.caption("Raport zawiera aktualnie przefiltrowane dane z biezacego widoku.")
        csv_bytes = build_report_csv(report_sections)
        st.download_button(
            "Pobierz raport CSV",
            data=csv_bytes,
            file_name=f"vcompare_report_{date.today().isoformat()}.csv",
            mime="text/csv",
        )

        pdf_bytes = build_report_pdf(report_sections, report_title="VCompare - Raport sztabowy")
        if pdf_bytes:
            st.download_button(
                "Pobierz raport PDF",
                data=pdf_bytes,
                file_name=f"vcompare_report_{date.today().isoformat()}.pdf",
                mime="application/pdf",
            )
        else:
            st.caption("PDF niedostepny (brak matplotlib backend PDF w srodowisku).")

    with st.expander("Administracja bazy / debug", expanded=False):
        mm = load_match_meta(conn)
        st.write("Rows in files_ingested:", len(mm))
        st.write("Non-empty season_id:", int((mm["season_id"].astype(str).str.strip() != "").sum()))
        st.dataframe(mm.head(20), width="stretch", hide_index=True)

        st.markdown("#### Jakosc danych: SUB-only exchange")
        st.caption(
            "Kontrola wymian, ktore w surowych danych zawieraly tylko zdarzenia SUB "
            "(bez realnej akcji). Takie wymiany sa odrzucane z liczenia SO/BP."
        )
        if data_quality_overview_df is None or data_quality_overview_df.empty:
            st.info("Brak danych do audytu jakosci.")
        else:
            q = data_quality_overview_df.iloc[0]
            q_ex_total = pd.to_numeric(q.get("exchanges_total"), errors="coerce")
            q_sub_only = pd.to_numeric(q.get("sub_only_exchanges"), errors="coerce")
            q_valid = pd.to_numeric(q.get("valid_exchanges"), errors="coerce")
            q_sub_pct = pd.to_numeric(q.get("sub_only_pct"), errors="coerce")
            q_matches = pd.to_numeric(q.get("matches_affected"), errors="coerce")
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Wymiany surowe", f"{int(q_ex_total) if pd.notna(q_ex_total) else 0}")
            c2.metric(
                "SUB-only odrzucone",
                f"{int(q_sub_only) if pd.notna(q_sub_only) else 0}",
                delta=f"{float(q_sub_pct) if pd.notna(q_sub_pct) else 0.0:.2f}%",
            )
            c3.metric("Wymiany finalne", f"{int(q_valid) if pd.notna(q_valid) else 0}")
            c4.metric("Mecze dotkniete", f"{int(q_matches) if pd.notna(q_matches) else 0}")

            season_show = data_quality_season_df.copy() if data_quality_season_df is not None else pd.DataFrame()
            if season_show.empty:
                st.info("Brak agregacji sezonowej.")
            else:
                season_show["season_id"] = season_show["season_id"].astype(str)
                season_show["season_sort"] = season_show["season_id"].map(_season_sort_key)
                season_show = season_show.sort_values(["season_sort", "season_id"], ascending=[False, False], kind="mergesort")
                season_show = season_show.drop(columns=["season_sort"], errors="ignore")
                season_show["season_id"] = season_show["season_id"].replace({"": "(brak)"})
                season_show = season_show.rename(
                    columns={
                        "season_id": "Sezon",
                        "matches_n": "Mecze",
                        "exchanges_total": "Wymiany surowe",
                        "sub_only_exchanges": "SUB-only odrzucone",
                        "valid_exchanges": "Wymiany finalne",
                        "sub_only_rows_n": "Wiersze SUB-only",
                        "sub_only_pct": "SUB-only %",
                    }
                )
                season_show = _fmt_int_cols(
                    season_show,
                    ["Mecze", "Wymiany surowe", "SUB-only odrzucone", "Wymiany finalne", "Wiersze SUB-only"],
                )
                st.markdown("##### SUB-only per sezon")
                st.dataframe(zebra_df(season_show), width="stretch", hide_index=True)

            match_show = data_quality_match_df.copy() if data_quality_match_df is not None else pd.DataFrame()
            if match_show.empty:
                st.info("Brak agregacji meczowej.")
            else:
                match_show = match_show[pd.to_numeric(match_show["sub_only_exchanges"], errors="coerce").fillna(0) > 0].copy()
                if match_show.empty:
                    st.success("Brak meczow z SUB-only exchange w aktualnym zakresie.")
                else:
                    mm_map = mm[["match_id", "match_date", "team_home", "team_away"]].drop_duplicates("match_id", keep="last").copy()
                    mm_map["match_id"] = mm_map["match_id"].astype(str)
                    match_show["match_id"] = match_show["match_id"].astype(str)
                    match_show = match_show.merge(mm_map, on="match_id", how="left")
                    match_show["season_id"] = match_show["season_id"].astype(str).replace({"": "(brak)"})
                    match_show = match_show.rename(
                        columns={
                            "season_id": "Sezon",
                            "match_id": "Mecz",
                            "match_date": "Data",
                            "team_home": "Gospodarz",
                            "team_away": "Goscie",
                            "exchanges_total": "Wymiany surowe",
                            "sub_only_exchanges": "SUB-only odrzucone",
                            "valid_exchanges": "Wymiany finalne",
                            "sub_only_rows_n": "Wiersze SUB-only",
                            "sub_only_pct": "SUB-only %",
                        }
                    )
                    match_show = _fmt_int_cols(
                        match_show,
                        ["Wymiany surowe", "SUB-only odrzucone", "Wymiany finalne", "Wiersze SUB-only"],
                    )
                    match_show = match_show.sort_values(
                        ["SUB-only odrzucone", "SUB-only %", "Data", "Mecz"],
                        ascending=[False, False, False, True],
                        kind="mergesort",
                    )
                    st.markdown("##### Mecze z SUB-only exchange")
                    st.dataframe(
                        zebra_df(match_show.head(250)),
                        width="stretch",
                        hide_index=True,
                        height=360,
                    )
        if st.button("Uzupełnij season_id"):
            stats = backfill_season_ids(conn)
            _invalidate_runtime_caches()
            st.success(f"Uzupełniono: files={stats['files_updated']}, events={stats['events_updated']}")


if __name__ == "__main__":
    main()
