from __future__ import annotations

import re
from pathlib import Path

import pandas as pd


def get_in(d, path, default=None):
    """Safe nested dict getter."""
    cur = d
    for k in path:
        if not isinstance(cur, dict) or k not in cur:
            return default
        cur = cur[k]
    return cur


def sanitize_vsm_path(raw_path: str) -> str:
    """Normalize accidental launch token suffixes in VSM path input."""
    p = str(raw_path or "").strip().strip('"').strip("'")
    if not p:
        return p
    if "asystent" in p.lower():
        fixed = re.sub(r"asystent(?=\.vsm$)", "", p, flags=re.IGNORECASE)
        if fixed != p:
            return fixed
    return p


def norm_zone(z):
    """Normalize court zone tokens like Z5/05/5 into int 1..9 or pd.NA."""
    if z is None or pd.isna(z):
        return pd.NA
    s = str(z).strip().upper()
    s = re.sub(r"^[^0-9]+", "", s)
    m = re.match(r"^(\d{1,2})", s)
    if not m:
        return pd.NA
    try:
        v = int(m.group(1))
    except (TypeError, ValueError):
        return pd.NA
    if v in {1, 2, 3, 4, 5, 6, 7, 8, 9}:
        return v
    return pd.NA


def serve_match_id_from_path(vsm_path: str) -> str:
    """Stable match id for deduplication (basename without extension)."""
    try:
        return Path(vsm_path).stem
    except (OSError, TypeError, ValueError):
        return str(vsm_path)


def norm_jersey_keys(k) -> list[str]:
    """Return normalized jersey keys to improve roster lookups."""
    if k is None:
        return []
    ks = {str(k)}
    try:
        ki = int(str(k))
        ks.add(str(ki))
        ks.add(f"{ki:02d}")
        ks.add(f"{ki:03d}")
    except (TypeError, ValueError):
        pass
    return list(ks)


def resolve_team_names(data: dict) -> tuple[str, str]:
    """Return (home_name, away_name) from multiple known VSM layouts."""
    home_name = (
        data.get("homeTeamName")
        or get_in(data, ["team", "home", "name"])
        or get_in(data, ["teams", "home", "name"])
        or "HOME"
    )
    away_name = (
        data.get("awayTeamName")
        or get_in(data, ["team", "away", "name"])
        or get_in(data, ["teams", "away", "name"])
        or "AWAY"
    )
    return str(home_name), str(away_name)


def build_roster_map(data: dict, side: str) -> tuple[dict[str, str], dict[str, object]]:
    """Return jersey->fullname and jersey->position maps for one side."""
    roster = get_in(data, ["team", side, "players"]) or []
    name_map: dict[str, str] = {}
    pos_map: dict[str, object] = {}
    for p in roster:
        try:
            num = str(p.get("shirtNumber"))
            fn = (p.get("firstName") or "").strip()
            ln = (p.get("lastName") or "").strip()
            full = (fn + " " + ln).strip() or ln or fn or num
            name_map[num] = full
            pos_map[num] = p.get("position")
        except (AttributeError, TypeError, ValueError):
            pass
    return name_map, pos_map


def extract_path_endpoints(tpath) -> tuple[object, object]:
    """Return first/last numeric xy tuple from a VSM travel path."""
    if not isinstance(tpath, (list, tuple)) or not tpath:
        return None, None

    def _xy(p):
        if isinstance(p, dict):
            x = p.get("x", p.get("X"))
            y = p.get("y", p.get("Y"))
            return (float(x), float(y)) if x is not None and y is not None else None
        if isinstance(p, (list, tuple)) and len(p) >= 2:
            return float(p[0]), float(p[1])
        return None

    xy_first = None
    xy_last = None
    for pp in tpath:
        xy_first = _xy(pp)
        if xy_first:
            break
    for pp in reversed(tpath):
        xy_last = _xy(pp)
        if xy_last:
            break
    return xy_first, xy_last


def team_name_from_symbol(team_sym: object, home_name: str, away_name: str) -> str:
    if team_sym == "*":
        return str(home_name)
    if team_sym == "a":
        return str(away_name)
    return str(team_sym or "")


def roster_lookup(roster_map: dict[str, object], jersey) -> object:
    for k in norm_jersey_keys(jersey):
        if k in roster_map:
            return roster_map[k]
    return None


def build_timeout_row(
    *,
    ev: dict,
    set_idx: int,
    ordinal: int,
    point,
    score_home,
    score_away,
    home_setter_zone,
    away_setter_zone,
    home_name: str,
    away_name: str,
):
    to_obj = ev.get("timeout")
    if not isinstance(to_obj, dict) or to_obj.get("team") not in {"*", "a"}:
        return None
    to_team = to_obj.get("team")
    base_id = ev.get("_id") or ev.get("id") or f"timeout_{set_idx}_{ordinal}"
    return {
        "_id": base_id,
        "setNumber": set_idx,
        "exchange_id": base_id,
        "play_in_exchange": 0,
        "team": to_team,
        "team_name": team_name_from_symbol(to_team, home_name, away_name),
        "player": None,
        "player_number": None,
        "player_position": pd.NA,
        "player_fullname": "TIMEOUT",
        "skill": "TO",
        "hitType": None,
        "effect": None,
        "skillType": None,
        "players": None,
        "code": "TIMEOUT",
        "custom": "timeout",
        "startZone": pd.NA,
        "endZone": pd.NA,
        "startSubZone": pd.NA,
        "endSubZone": pd.NA,
        "travelPath": None,
        "start_xy": None,
        "end_xy": None,
        "point": point,
        "score_home": score_home,
        "score_away": score_away,
        "home_setterAt": home_setter_zone,
        "away_setterAt": away_setter_zone,
    }


def build_substitution_row(
    *,
    ev: dict,
    set_idx: int,
    ordinal: int,
    point,
    score_home,
    score_away,
    home_setter_zone,
    away_setter_zone,
    home_name: str,
    away_name: str,
    home_roster: dict[str, object],
    away_roster: dict[str, object],
    home_roster_pos: dict[str, object],
    away_roster_pos: dict[str, object],
):
    sub_obj = ev.get("substitution")
    if not isinstance(sub_obj, dict) or sub_obj.get("team") not in {"*", "a"}:
        return None

    sub_team = sub_obj.get("team")
    p_in_raw = sub_obj.get("playerIn")
    p_out_raw = sub_obj.get("playerOut")
    p_in = str(p_in_raw) if p_in_raw is not None else None
    p_out = str(p_out_raw) if p_out_raw is not None else None

    roster_map = home_roster if sub_team == "*" else away_roster
    roster_pos_map = home_roster_pos if sub_team == "*" else away_roster_pos
    p_in_name = roster_lookup(roster_map, p_in)
    p_out_name = roster_lookup(roster_map, p_out)
    p_in_pos = roster_lookup(roster_pos_map, p_in)

    base_id = ev.get("_id") or ev.get("id") or f"sub_{set_idx}_{ordinal}"
    return {
        "_id": base_id,
        "setNumber": set_idx,
        "exchange_id": base_id,
        "play_in_exchange": 0,
        "team": sub_team,
        "team_name": team_name_from_symbol(sub_team, home_name, away_name),
        "player": p_in,
        "player_number": p_in,
        "player_position": p_in_pos if p_in_pos is not None else pd.NA,
        "player_fullname": p_in_name or p_in or "SUB",
        "player_in": p_in,
        "player_out": p_out,
        "player_in_name": p_in_name or p_in or "—",
        "player_out_name": p_out_name or p_out or "—",
        "skill": "SUB",
        "hitType": None,
        "effect": None,
        "skillType": None,
        "players": None,
        "code": "SUBSTITUTION",
        "custom": "substitution",
        "startZone": pd.NA,
        "endZone": pd.NA,
        "startSubZone": pd.NA,
        "endSubZone": pd.NA,
        "travelPath": None,
        "start_xy": None,
        "end_xy": None,
        "point": point,
        "score_home": score_home,
        "score_away": score_away,
        "home_setterAt": home_setter_zone,
        "away_setterAt": away_setter_zone,
    }


def build_play_row(
    *,
    play: dict,
    set_idx: int,
    ex_id,
    play_idx: int,
    point,
    score_home,
    score_away,
    home_setter_zone,
    away_setter_zone,
    home_name: str,
    away_name: str,
    home_roster: dict[str, object],
    away_roster: dict[str, object],
    home_roster_pos: dict[str, object],
    away_roster_pos: dict[str, object],
) -> dict:
    row = dict(play)
    row["setNumber"] = set_idx
    row["exchange_id"] = ex_id
    row["play_in_exchange"] = play_idx
    row["point"] = point
    row["score_home"] = score_home
    row["score_away"] = score_away
    row["home_setterAt"] = home_setter_zone
    row["away_setterAt"] = away_setter_zone

    row["skill"] = row.get("skill")
    row["effect"] = row.get("effect")
    row["team"] = row.get("team")
    row["team_name"] = team_name_from_symbol(row.get("team"), home_name, away_name) or (
        row.get("team_name") or row.get("team")
    )

    jersey_raw = row.get("player")
    jersey = str(jersey_raw) if jersey_raw is not None else None
    row["player_number"] = jersey

    roster = home_roster if row.get("team") == "*" else away_roster
    roster_pos = home_roster_pos if row.get("team") == "*" else away_roster_pos
    fullname = roster_lookup(roster, jersey)
    player_pos = roster_lookup(roster_pos, jersey)
    row["player_fullname"] = fullname or row.get("player_fullname") or jersey
    row["player_position"] = player_pos if player_pos is not None else pd.NA

    row["code"] = row.get("code")
    row["startZone"] = norm_zone(
        row.get("startZone")
        or row.get("start_zone")
        or row.get("fromZone")
        or row.get("from_zone")
    )
    row["endZone"] = norm_zone(
        row.get("endZone")
        or row.get("end_zone")
        or row.get("toZone")
        or row.get("to_zone")
    )
    row["hitType"] = (
        row.get("hitType")
        or row.get("ballType")
        or row.get("receiveType")
        or row.get("receptionType")
        or row.get("r_type")
    )

    tpath = row.get("travelPath") or row.get("ballPath") or row.get("trajectory")
    row["travelPath"] = tpath
    try:
        if isinstance(tpath, (list, tuple)) and tpath:
            row["start_xy"], row["end_xy"] = extract_path_endpoints(tpath)
        else:
            row["start_xy"], row["end_xy"] = None, None
    except (TypeError, ValueError):
        row["start_xy"], row["end_xy"] = None, None

    row["custom"] = row.get("custom")
    return row
