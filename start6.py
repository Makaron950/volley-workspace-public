from __future__ import annotations

import html
import json
import os
import re
import unicodedata
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st


ROLE_MAP = {
    0: "L",
    1: "OH",
    2: "OPP",
    3: "MB",
    4: "S",
}

TEAM_DISPLAY_OVERRIDES = {
    "ALU": "ZAWIERCIE",
    "BEL": "BEŁCHATÓW",
    "CHE": "CHEŁM",
    "CZE": "CZĘSTOCHOWA",
    "GDA": "GDAŃSK",
    "GOR": "GORZÓW",
    "JSW": "JASTRZĘBIE",
    "KED": "ZAKSA",
    "LUK": "LUBLIN",
    "LWW": "Lwów",
    "OLS": "Olsztyn",
    "RZE": "RZESZÓW",
    "SUW": "SUWAŁKI",
    "WAR": "WARSZAWA",
}

TEAM_SHORT_OVERRIDES = {
    "KED": "ZAKSA",
}

DEFAULT_VSM_PATHS = [
    line.strip()
    for line in os.environ.get("START6_DEFAULT_VSM_PATHS", "").splitlines()
    if line.strip()
]


@dataclass
class SubstitutionImpact:
    match_date: datetime
    opponent_short: str
    opponent_display: str
    set_number: int
    score_at_change: str
    player_in: str
    player_out: str
    rallies_5: int
    wins_5: int
    losses_5: int
    balance_5: int
    rallies_10: int
    wins_10: int
    losses_10: int
    balance_10: int


@dataclass
class MatchSnapshot:
    source_path: str
    match_date: datetime
    focus_display: str
    opponent_display: str
    opponent_short: str
    scoreline: str
    set_points_focus: list[int]
    set_points_opp: list[int]
    set_won_by_focus: list[bool]
    lineup_by_set: list[dict[int, int]]
    sub_in_by_set: list[set[int]]
    libero_active_by_set: list[set[int]]
    opponent_setter_name: str
    opponent_setter_at: list[int | None]
    focus_served_first_by_set: list[bool]
    opponent_served_first_by_set: list[bool]
    substitution_impacts: list[SubstitutionImpact]
    detailed_sub_events: list[dict]
    double_sub_events: list[dict]
    serve_entry_events: list[dict]
    roster_for_match: dict[int, tuple[str, str]]
    roster_numbers: set[int]


def _norm(text: str) -> str:
    t = unicodedata.normalize("NFD", str(text or ""))
    t = "".join(ch for ch in t if unicodedata.category(ch) != "Mn")
    return re.sub(r"\s+", " ", t).strip().upper()


def _to_int(value) -> int | None:
    if value is None:
        return None
    try:
        return int(str(value).strip())
    except Exception:
        return None


def _safe_sets(data: dict) -> list[dict]:
    sets = (
        data.get("scout", {}).get("sets")
        or data.get("content", {}).get("scout", {}).get("sets")
        or data.get("sets")
        or []
    )
    return [s for s in sets if isinstance(s, dict)]


def _extract_codes_from_filename(path: Path) -> tuple[str | None, str | None]:
    m = re.search(r"([A-Z0-9]{2,4})-([A-Z0-9]{2,4})\.VSM$", path.name.upper())
    if not m:
        return None, None
    return m.group(1), m.group(2)


def _guess_team_code_from_name(team_name: str) -> str:
    n = _norm(team_name)
    checks = [
        ("OLS", ["OLSZTYN"]),
        ("LUK", ["LUBLIN", "LUK"]),
        ("KED", ["KEDZIERZYN", "ZAKSA"]),
        ("WAR", ["WARSZAWA", "PROJEKT"]),
        ("GOR", ["GORZOW", "GORZOW"]),
        ("SUW", ["SUWALKI"]),
        ("ALU", ["ALURON", "ZAWIERCIE"]),
        ("CZE", ["CZESTOCHOWA", "WARTA CZESTOCHOWA", "NORWID"]),
        ("RZE", ["RZESZOW"]),
        ("GDA", ["GDANSK"]),
        ("JSW", ["JASTRZEBSKI", "JASTRZEBIE"]),
        ("BEL", ["BELCHATOW", "SKRA"]),
        ("CHE", ["CHELM"]),
        ("LWW", ["LWOW", "BARKOM"]),
    ]
    for code, words in checks:
        if any(w in n for w in words):
            return code
    # fallback: first 3 alnum chars
    fallback = re.sub(r"[^A-Z0-9]", "", n)[:3]
    return fallback or "???"


def _team_label_from_code_or_name(code: str | None, team_name: str) -> str:
    if code and code in TEAM_DISPLAY_OVERRIDES:
        return TEAM_DISPLAY_OVERRIDES[code]
    nn = _norm(team_name)
    if "OLSZTYN" in nn:
        return "Olsztyn"
    if "LUBLIN" in nn:
        return "LUBLIN"
    if "KEDZIERZYN" in nn or "ZAKSA" in nn:
        return "ZAKSA"
    if "WARSZAWA" in nn or "PROJEKT" in nn:
        return "WARSZAWA"
    if "GORZOW" in nn or "GORZOW" in nn:
        return "GORZÓW"
    if "SUWALKI" in nn:
        return "SUWAŁKI"
    if "CZESTOCHOWA" in nn:
        return "CZĘSTOCHOWA"
    return str(team_name).strip() or (code or "—")


def _setter_display_name(raw_name: str) -> str:
    n = _norm(raw_name)
    if not n:
        return "SETTER"
    parts = n.split()
    if len(parts) == 1:
        return parts[0]
    if len(parts) >= 2 and parts[0] in {"DE", "DI", "VAN", "MC"}:
        return f"{parts[0]} {parts[1]}"
    return parts[0]


def _match_focus_side(home_name: str, away_name: str, focus_query: str) -> str:
    q = _norm(focus_query)
    h = _norm(home_name)
    a = _norm(away_name)
    home_hit = q and (q in h or h in q)
    away_hit = q and (q in a or a in q)
    if home_hit and not away_hit:
        return "home"
    if away_hit and not home_hit:
        return "away"
    # fallback: if ambiguous, prefer away only for literal "OLS" pattern in common filenames
    if q == "OLS" and "OLSZTYN" in a:
        return "away"
    if q == "OLS" and "OLSZTYN" in h:
        return "home"
    raise ValueError(
        f"Nie mogę dopasować drużyny '{focus_query}' do meczu: HOME='{home_name}' AWAY='{away_name}'."
    )


def _parse_match(path: Path, focus_query: str) -> MatchSnapshot:
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    return _parse_match_data(
        data=data,
        source_label=str(path),
        filename_hint=path.name,
        focus_query=focus_query,
    )


def _parse_match_data(
    data: dict,
    source_label: str,
    filename_hint: str,
    focus_query: str,
) -> MatchSnapshot:

    team = data.get("team") or {}
    home = team.get("home") or {}
    away = team.get("away") or {}
    home_name = str(home.get("name") or "HOME")
    away_name = str(away.get("name") or "AWAY")

    focus_side = _match_focus_side(home_name, away_name, focus_query)
    opp_side = "away" if focus_side == "home" else "home"
    focus_team = home if focus_side == "home" else away
    opp_team = home if opp_side == "home" else away
    focus_name = str(focus_team.get("name") or focus_query)
    opp_name = str(opp_team.get("name") or "RYWAL")

    start_date_raw = str(data.get("startDate") or "")
    if not start_date_raw:
        raise ValueError(f"Brak startDate w pliku: {source_label}")
    dt = datetime.fromisoformat(start_date_raw.replace("Z", "+00:00"))

    f_code_left, f_code_right = _extract_codes_from_filename(Path(filename_hint))
    guessed_focus_code = _guess_team_code_from_name(focus_name)
    guessed_opp_code = _guess_team_code_from_name(opp_name)
    opp_short = guessed_opp_code
    if f_code_left and f_code_right:
        if f_code_left == guessed_focus_code:
            opp_short = f_code_right
        elif f_code_right == guessed_focus_code:
            opp_short = f_code_left

    focus_display = _team_label_from_code_or_name(guessed_focus_code, focus_name)
    opp_display = _team_label_from_code_or_name(opp_short, opp_name)

    sets = _safe_sets(data)
    if not sets:
        raise ValueError(f"Brak setów w pliku: {source_label}")

    focus_roster_raw = focus_team.get("players") or []
    opp_roster_raw = opp_team.get("players") or []

    focus_roster: dict[int, tuple[str, str]] = {}
    for p in focus_roster_raw:
        num = _to_int(p.get("shirtNumber"))
        if num is None:
            continue
        pos_id = _to_int(p.get("position"))
        role = ROLE_MAP.get(pos_id if pos_id is not None else -1, "")
        last = str(p.get("lastName") or num).strip()
        focus_roster[num] = (last, role)

    opp_roster: dict[int, dict] = {}
    for p in opp_roster_raw:
        num = _to_int(p.get("shirtNumber"))
        if num is None:
            continue
        opp_roster[num] = p

    focus_symbol = "*" if focus_side == "home" else "a"

    set_points_focus: list[int] = []
    set_points_opp: list[int] = []
    set_won_by_focus: list[bool] = []
    lineup_by_set: list[dict[int, int]] = []
    sub_in_by_set: list[set[int]] = []
    libero_active_by_set: list[set[int]] = []
    opponent_setter_at: list[int | None] = []
    focus_served_first_by_set: list[bool] = []
    opponent_served_first_by_set: list[bool] = []
    substitution_impacts: list[SubstitutionImpact] = []
    detailed_sub_events: list[dict] = []
    double_sub_events: list[dict] = []
    serve_entry_events: list[dict] = []

    focus_liberos = {n for n, (_, r) in focus_roster.items() if r == "L"}
    role_lookup = {n: (r or "?") for n, (_, r) in focus_roster.items()}
    opp_setter_jerseys: list[int | None] = []

    for set_number, s in enumerate(sets, start=1):
        events = s.get("events") or []

        event_points: list[str | None] = []
        all_focus_plays: list[dict] = []
        focus_plays_by_event: dict[int, list[dict]] = {}

        for ev in events:
            if not isinstance(ev, dict):
                event_points.append(None)
                continue
            ex = ev.get("exchange") or {}
            point = ex.get("point", ev.get("point"))
            event_points.append(point if point in {"*", "a"} else None)
        for ev_idx, ev in enumerate(events):
            focus_plays_by_event[ev_idx] = []
            if not isinstance(ev, dict):
                continue
            ex = ev.get("exchange") or {}
            plays = ex.get("plays") or ev.get("plays") or []
            for play_idx, pl in enumerate(plays):
                if not isinstance(pl, dict):
                    continue
                if str(pl.get("team")) != focus_symbol:
                    continue
                rec = {
                    "event_idx": ev_idx,
                    "play_idx": play_idx,
                    "player_num": _to_int(pl.get("player")),
                    "skill": str(pl.get("skill") or "").upper(),
                    "effect": str(pl.get("effect") or ""),
                    "target_attacker": pl.get("targetAttacker"),
                }
                all_focus_plays.append(rec)
                focus_plays_by_event[ev_idx].append(rec)

        sc = s.get("score") or {}
        hp = _to_int(sc.get("home")) or 0
        ap = _to_int(sc.get("away")) or 0

        if focus_side == "home":
            fp, op = hp, ap
        else:
            fp, op = ap, hp

        set_points_focus.append(fp)
        set_points_opp.append(op)
        set_won_by_focus.append(fp > op)

        sl = s.get("startingLineup") or {}
        focus_line = sl.get(focus_side) or {}
        opp_line = sl.get(opp_side) or {}

        # fallback: when startingLineup is missing, use first event lineup
        if not focus_line or not opp_line:
            if events:
                first_ev = events[0] if isinstance(events[0], dict) else {}
                lineup = first_ev.get("lineup") or {}
                focus_line = focus_line or (lineup.get(focus_side) or {})
                opp_line = opp_line or (lineup.get(opp_side) or {})

        pos = focus_line.get("positions") or {}
        mapping: dict[int, int] = {}
        for z_raw, p_raw in pos.items():
            z = _to_int(z_raw)
            p = _to_int(p_raw)
            if z is None or p is None:
                continue
            mapping[p] = z
        lineup_by_set.append(mapping)
        starting_players = set(mapping.keys())

        setter_at = _to_int(opp_line.get("setterAt"))
        opponent_setter_at.append(setter_at)
        setter_jersey = None
        if setter_at is not None:
            opp_pos = opp_line.get("positions") or {}
            setter_jersey = _to_int(
                opp_pos.get(str(setter_at))
                if str(setter_at) in opp_pos
                else opp_pos.get(setter_at)
            )
        opp_setter_jerseys.append(setter_jersey)

        # "Czarne pole" w sekcji rozgrywającego: gdy rywal zaczyna seta na swojej zagrywce.
        first_serve_team = None
        for ev in events:
            if not isinstance(ev, dict):
                continue
            ex = ev.get("exchange") or {}
            plays = ex.get("plays") or ev.get("plays") or []
            for pl in plays:
                if not isinstance(pl, dict):
                    continue
                team_sym = str(pl.get("team"))
                if team_sym not in {"*", "a"}:
                    continue
                skill_sym = str(pl.get("skill") or "").upper()
                if skill_sym == "S":
                    first_serve_team = team_sym
                    break
                if first_serve_team is None:
                    first_serve_team = team_sym
            if first_serve_team is not None:
                break

        opp_symbol = "*" if opp_side == "home" else "a"
        focus_served_first_by_set.append(first_serve_team == focus_symbol)
        opponent_served_first_by_set.append(first_serve_team == opp_symbol)

        def _event_index_after_rallies(start_idx: int, limit: int) -> int:
            seen = 0
            for idx in range(start_idx + 1, len(event_points)):
                if event_points[idx] in {"*", "a"}:
                    seen += 1
                if seen >= limit:
                    return idx
            return max(0, len(event_points) - 1)

        def _window_stats_after(event_idx: int, limit: int) -> tuple[int, int, int, int]:
            wins = 0
            losses = 0
            seen = 0
            for p in event_points[event_idx + 1 :]:
                if p not in {"*", "a"}:
                    continue
                seen += 1
                if p == focus_symbol:
                    wins += 1
                else:
                    losses += 1
                if seen >= limit:
                    break
            return seen, wins, losses, wins - losses

        def _player_tag(jersey: int | None) -> str:
            if jersey is None:
                return "—"
            last = focus_roster.get(jersey, (str(jersey), ""))[0]
            return f"{jersey:02d} {last}"

        def _player_pre_stats(player_num: int | None, before_event_idx: int) -> tuple[str, str, str]:
            if player_num is None:
                return ("—", "—", "—")
            pp = [
                p
                for p in all_focus_plays
                if p.get("player_num") == player_num and int(p.get("event_idx", -1)) < before_event_idx
            ]
            a = [p for p in pp if p.get("skill") == "A"]
            a_n = len(a)
            a_k = sum(1 for p in a if p.get("effect") == "#")
            a_e = sum(1 for p in a if p.get("effect") == "=")
            if a_n > 0:
                a_eff = 100.0 * (a_k - a_e) / a_n
                a_txt = f"{a_k}/{a_n} ({a_eff:.0f}%)"
            else:
                a_txt = "0/0"

            sv = [p for p in pp if p.get("skill") == "S"]
            sv_n = len(sv)
            sv_ace = sum(1 for p in sv if p.get("effect") == "#")
            sv_err = sum(1 for p in sv if p.get("effect") == "=")
            sv_txt = f"A:{sv_ace} B:{sv_err} /{sv_n}"

            rx = [p for p in pp if p.get("skill") == "R"]
            rx_n = len(rx)
            rx_pos = sum(1 for p in rx if p.get("effect") in {"#", "+", "!"})
            rx_err = sum(1 for p in rx if p.get("effect") == "=")
            if rx_n > 0:
                rx_pct = 100.0 * rx_pos / rx_n
                rx_txt = f"+:{rx_pos}/{rx_n} ({rx_pct:.0f}%) B:{rx_err}"
            else:
                rx_txt = "0/0"
            return a_txt, sv_txt, rx_txt

        def _first_action_after(player_num: int | None, start_event_idx: int) -> dict | None:
            if player_num is None:
                return None
            for p in all_focus_plays:
                if p.get("player_num") != player_num:
                    continue
                if int(p.get("event_idx", -1)) >= start_event_idx:
                    return p
            return None

        def _setter_distribution_after(
            start_event_idx: int,
            setter_num: int | None,
            rallies_limit: int = 10,
        ) -> tuple[str, int, str]:
            if setter_num is None:
                return ("brak danych", 0, "—")
            end_idx = _event_index_after_rallies(start_event_idx, rallies_limit)
            role_counts: dict[str, int] = {}
            a_total = 0
            a_kills = 0

            for p in all_focus_plays:
                if p.get("skill") != "E":
                    continue
                if p.get("player_num") != setter_num:
                    continue
                eidx = int(p.get("event_idx", -1))
                if eidx <= start_event_idx or eidx > end_idx:
                    continue

                mapped_role = "?"
                ev_list = focus_plays_by_event.get(eidx, [])
                for nxt in ev_list:
                    if int(nxt.get("play_idx", -1)) <= int(p.get("play_idx", -1)):
                        continue
                    if nxt.get("skill") == "A":
                        a_total += 1
                        if nxt.get("effect") == "#":
                            a_kills += 1
                        mapped_role = role_lookup.get(_to_int(nxt.get("player_num")), "?")
                        break
                if mapped_role == "?":
                    tgt = str(p.get("target_attacker") or "").strip().upper()
                    if tgt:
                        mapped_role = f"TGT:{tgt}"
                role_counts[mapped_role] = role_counts.get(mapped_role, 0) + 1

            if not role_counts:
                return ("brak danych", 0, "—")

            role_order = {"OH": 0, "MB": 1, "OPP": 2, "S": 3}
            parts = sorted(role_counts.items(), key=lambda kv: (role_order.get(kv[0], 99), kv[0]))
            dist_txt = " | ".join(f"{k}:{v}" for k, v in parts)
            atk_txt = f"{a_kills}/{a_total}" if a_total > 0 else "—"
            return (dist_txt, sum(role_counts.values()), atk_txt)

        active_lib = set()
        played_focus = set()
        sub_in_focus = set()
        set_sub_records: list[dict] = []

        for ev_idx, ev in enumerate(events):
            if not isinstance(ev, dict):
                continue
            sub_obj = ev.get("substitution")
            if isinstance(sub_obj, dict) and str(sub_obj.get("team")) == focus_symbol:
                p_in = _to_int(sub_obj.get("playerIn"))
                p_out = _to_int(sub_obj.get("playerOut"))
                if p_in is not None:
                    sub_in_focus.add(p_in)

                role_in = role_lookup.get(p_in, "?")
                role_out = role_lookup.get(p_out, "?")

                score_raw = ev.get("score") or {}
                score_home = _to_int(score_raw.get("home"))
                score_away = _to_int(score_raw.get("away"))
                score_at_change = "—"
                if score_home is not None and score_away is not None:
                    if focus_side == "home":
                        score_at_change = f"{score_home}:{score_away}"
                    else:
                        score_at_change = f"{score_away}:{score_home}"

                r5, w5, l5, b5 = _window_stats_after(ev_idx, 5)
                r10, w10, l10, b10 = _window_stats_after(ev_idx, 10)
                out_a, out_s, out_r = _player_pre_stats(p_out, ev_idx)
                first_action = _first_action_after(p_in, ev_idx)
                first_action_skill = str((first_action or {}).get("skill") or "")
                first_action_effect = str((first_action or {}).get("effect") or "")
                serve_entry = first_action_skill == "S"

                sub_rec = {
                    "match_date": dt,
                    "opponent_display": opp_display,
                    "opponent_short": opp_short,
                    "set_number": set_number,
                    "event_idx": ev_idx,
                    "score_at_change": score_at_change,
                    "player_in_num": p_in,
                    "player_out_num": p_out,
                    "player_in_tag": _player_tag(p_in),
                    "player_out_tag": _player_tag(p_out),
                    "role_in": role_in,
                    "role_out": role_out,
                    "r5": r5,
                    "w5": w5,
                    "l5": l5,
                    "b5": b5,
                    "r10": r10,
                    "w10": w10,
                    "l10": l10,
                    "b10": b10,
                    "out_a": out_a,
                    "out_s": out_s,
                    "out_r": out_r,
                    "first_action_skill": first_action_skill,
                    "first_action_effect": first_action_effect,
                    "first_action_event_idx": int((first_action or {}).get("event_idx", -1)),
                }
                set_sub_records.append(sub_rec)

                substitution_impacts.append(
                    SubstitutionImpact(
                        match_date=dt,
                        opponent_short=opp_short,
                        opponent_display=opp_display,
                        set_number=set_number,
                        score_at_change=score_at_change,
                        player_in=_player_tag(p_in),
                        player_out=_player_tag(p_out),
                        rallies_5=r5,
                        wins_5=w5,
                        losses_5=l5,
                        balance_5=b5,
                        rallies_10=r10,
                        wins_10=w10,
                        losses_10=l10,
                        balance_10=b10,
                    )
                )
                detailed_sub_events.append(
                    {
                        "_sort_date": dt,
                        "_role_in": role_in,
                        "_role_out": role_out,
                        "Data": dt.strftime("%d.%m.%Y"),
                        "Rywal": opp_display,
                        "Set": set_number,
                        "Wynik przy zmianie": score_at_change,
                        "IN": _player_tag(p_in),
                        "OUT": _player_tag(p_out),
                        "Zmiana": f"{role_out}->{role_in}",
                        "Bilans 5": b5,
                        "Bilans 10": b10,
                        "OUT atak przed zmianą": out_a,
                        "OUT zagrywka przed zmianą": out_s,
                        "OUT przyjęcie przed zmianą": out_r,
                        "1. akcja IN": f"{first_action_skill}{first_action_effect}" if first_action_skill else "—",
                    }
                )

                if serve_entry and first_action is not None:
                    se_ev = int(first_action.get("event_idx", -1))
                    se_r3, se_w3, se_l3, se_b3 = _window_stats_after(se_ev, 3)
                    se_r5, se_w5, se_l5, se_b5 = _window_stats_after(se_ev, 5)
                    serve_win = (
                        "W"
                        if 0 <= se_ev < len(event_points) and event_points[se_ev] == focus_symbol
                        else "P"
                    )
                    serve_entry_events.append(
                        {
                            "_sort_date": dt,
                            "Data": dt.strftime("%d.%m.%Y"),
                            "Rywal": opp_display,
                            "Set": set_number,
                            "Wynik przy wejściu": score_at_change,
                            "IN": _player_tag(p_in),
                            "OUT": _player_tag(p_out),
                            "Pozycja IN": role_in,
                            "Efekt 1. zagrywki": first_action_effect or "—",
                            "Punkt po 1. zagrywce": serve_win,
                            "3 akcje (W-P)": f"{se_w3}-{se_l3}",
                            "Bilans 3": se_b3,
                            "5 akcji (W-P)": f"{se_w5}-{se_l5}",
                            "Bilans 5": se_b5,
                            "Liczone akcje 3": se_r3,
                            "Liczone akcje 5": se_r5,
                        }
                    )
            ex = ev.get("exchange") or {}
            plays = ex.get("plays") or ev.get("plays") or []
            for pl in plays:
                if not isinstance(pl, dict):
                    continue
                if str(pl.get("team")) != focus_symbol:
                    continue
                player_num = _to_int(pl.get("player"))
                if player_num is not None:
                    played_focus.add(player_num)
                if player_num in focus_liberos:
                    active_lib.add(player_num)

        used_idx: set[int] = set()
        for i in range(len(set_sub_records)):
            if i in used_idx:
                continue
            r1 = set_sub_records[i]
            for j in range(i + 1, len(set_sub_records)):
                if j in used_idx:
                    continue
                r2 = set_sub_records[j]
                if r1["score_at_change"] != r2["score_at_change"]:
                    continue
                if abs(int(r1["event_idx"]) - int(r2["event_idx"])) > 2:
                    continue
                if {r1["role_in"], r2["role_in"]} != {"S", "OPP"}:
                    continue
                if {r1["role_out"], r2["role_out"]} != {"S", "OPP"}:
                    continue

                setter_in_rec = r1 if r1["role_in"] == "S" else r2
                pair_start_ev = max(int(r1["event_idx"]), int(r2["event_idx"]))
                pr5, pw5, pl5, pb5 = _window_stats_after(pair_start_ev, 5)
                pr10, pw10, pl10, pb10 = _window_stats_after(pair_start_ev, 10)
                dist_txt, set_n, atk_txt = _setter_distribution_after(
                    pair_start_ev, setter_in_rec["player_in_num"], rallies_limit=10
                )

                double_sub_events.append(
                    {
                        "_sort_date": dt,
                        "Data": dt.strftime("%d.%m.%Y"),
                        "Rywal": opp_display,
                        "Set": set_number,
                        "Wynik przy zmianie": r1["score_at_change"],
                        "Zmiana 1": f"{r1['player_out_tag']} ({r1['role_out']}) -> {r1['player_in_tag']} ({r1['role_in']})",
                        "Zmiana 2": f"{r2['player_out_tag']} ({r2['role_out']}) -> {r2['player_in_tag']} ({r2['role_in']})",
                        "Setter po zmianie": setter_in_rec["player_in_tag"],
                        "Co rozgrywa (10 akcji)": dist_txt,
                        "Rozegrania policzone": set_n,
                        "Atak po rozegraniu (K/Próby)": atk_txt,
                        "5 akcji (W-P)": f"{pw5}-{pl5}",
                        "Bilans 5": pb5,
                        "10 akcji (W-P)": f"{pw10}-{pl10}",
                        "Bilans 10": pb10,
                        "Liczone akcje 5": pr5,
                        "Liczone akcje 10": pr10,
                    }
                )
                used_idx.add(i)
                used_idx.add(j)
                break
        # '*' only when a non-starter entered the set.
        # If lineup is missing, trust explicit substitution events only.
        if starting_players:
            sub_in_focus |= (played_focus - starting_players)
        sub_in_by_set.append(sub_in_focus)
        libero_active_by_set.append(active_lib)

    opp_setter_name = "SETTER"
    main_setter_num = next((n for n in opp_setter_jerseys if n is not None), None)
    if main_setter_num is not None and main_setter_num in opp_roster:
        opp_last = str(opp_roster[main_setter_num].get("lastName") or "").strip()
        if opp_last:
            opp_setter_name = _setter_display_name(opp_last)

    opp_sets = sum(1 for w in set_won_by_focus if not w)
    focus_sets = sum(1 for w in set_won_by_focus if w)
    scoreline = f"{opp_sets}:{focus_sets}"

    return MatchSnapshot(
        source_path=source_label,
        match_date=dt,
        focus_display=focus_display,
        opponent_display=opp_display,
        opponent_short=opp_short,
        scoreline=scoreline,
        set_points_focus=set_points_focus,
        set_points_opp=set_points_opp,
        set_won_by_focus=set_won_by_focus,
        lineup_by_set=lineup_by_set,
        sub_in_by_set=sub_in_by_set,
        libero_active_by_set=libero_active_by_set,
        opponent_setter_name=opp_setter_name,
        opponent_setter_at=opponent_setter_at,
        focus_served_first_by_set=focus_served_first_by_set,
        opponent_served_first_by_set=opponent_served_first_by_set,
        substitution_impacts=substitution_impacts,
        detailed_sub_events=detailed_sub_events,
        double_sub_events=double_sub_events,
        serve_entry_events=serve_entry_events,
        roster_for_match=focus_roster,
        roster_numbers=set(focus_roster.keys()),
    )


def _collect_players(matches: list[MatchSnapshot]) -> list[tuple[int, str, str]]:
    merged: dict[int, tuple[str, str]] = {}
    for m in matches:
        for num, (last_name, role) in m.roster_for_match.items():
            if num not in merged:
                merged[num] = (last_name, role)
            else:
                prev_last, prev_role = merged[num]
                merged[num] = (
                    prev_last if prev_last else last_name,
                    prev_role if prev_role else role,
                )
    out = []
    for num in sorted(merged):
        last, role = merged[num]
        out.append((num, f"{num:02d} {last}", role))
    return out


def _value_for_player_set(
    player_num: int,
    role: str,
    match: MatchSnapshot,
    set_idx: int,
) -> str:
    if set_idx >= len(match.lineup_by_set):
        return ""
    if player_num not in match.roster_numbers:
        return ""
    if role == "L":
        return "L" if player_num in match.libero_active_by_set[set_idx] else ""
    z = match.lineup_by_set[set_idx].get(player_num)
    if z is not None:
        return str(z)
    if player_num in match.sub_in_by_set[set_idx]:
        return "*"
    return ""


def _render_start6_html(matches: list[MatchSnapshot], players: list[tuple[int, str, str]]) -> str:
    matches_html_head = []
    set_score_cells = []

    for m in matches:
        short_disp = TEAM_SHORT_OVERRIDES.get(m.opponent_short, m.opponent_short)
        label = f"{m.match_date.strftime('%d/%m')} {short_disp}"
        matches_html_head.append(
            f"<th colspan='5' class='match-head group-end'>{html.escape(label)}</th>"
        )
        for si in range(5):
            if si < len(m.set_points_focus):
                cls = "set-score win" if m.set_won_by_focus[si] else "set-score loss"
                # In start6 header we show losing-side points for each set.
                val = str(min(m.set_points_focus[si], m.set_points_opp[si]))
            else:
                cls = "set-score"
                val = ""
            ge = " group-end" if si == 4 else ""
            set_score_cells.append(
                f"<td class='{cls}{ge}'>{html.escape(val) if val else '&nbsp;'}</td>"
            )

    player_rows = []
    for num, player_label, role in players:
        cells = []
        for m in matches:
            for si in range(5):
                val = _value_for_player_set(num, role, m, si)
                cls = "cell"
                if (
                    role == "S"
                    and val.isdigit()
                    and si < len(m.focus_served_first_by_set)
                    and m.focus_served_first_by_set[si]
                ):
                    cls += " serve-start"
                if val == "L":
                    cls += " libero"
                elif val == "*":
                    cls += " reserve"
                ge = " group-end" if si == 4 else ""
                cells.append(
                    f"<td class='{cls}{ge}'>{html.escape(val) if val else '&nbsp;'}</td>"
                )
        player_rows.append(
            "<tr>"
            f"<td class='player'>{html.escape(player_label)}</td>"
            f"<td class='role'>{html.escape(role)}</td>"
            + "".join(cells)
            + "</tr>"
        )

    setter_names = []
    setter_cells = []
    for m in matches:
        setter_names.append(
            f"<td colspan='5' class='setter-name group-end'>{html.escape(m.opponent_setter_name)}</td>"
        )
        for si in range(5):
            val = ""
            cls = "setter-at"
            if si < len(m.opponent_setter_at) and m.opponent_setter_at[si] is not None:
                val = str(m.opponent_setter_at[si])
                if (
                    si < len(m.opponent_served_first_by_set)
                    and m.opponent_served_first_by_set[si]
                ):
                    cls += " serve-start"
            ge = " group-end" if si == 4 else ""
            setter_cells.append(
                f"<td class='{cls}{ge}'>{html.escape(val) if val else '&nbsp;'}</td>"
            )

    summary_rows = []
    for m in matches:
        summary_rows.append(
            "<tr>"
            f"<td>{m.match_date.strftime('%d.%m.%Y')}</td>"
            f"<td>{html.escape(m.opponent_display)}</td>"
            f"<td>{html.escape(m.scoreline)}</td>"
            f"<td>{html.escape(m.focus_display)}</td>"
            "</tr>"
        )

    focus_title = html.escape(matches[0].focus_display.upper() if matches else "TEAM")

    return f"""
<style>
.s6-wrap {{
  background:#000;
  padding:16px 8px;
  overflow-x:auto;
}}
.s6-sheet {{
  width:fit-content;
  margin:0 auto;
  background:#e9e9e9;
  padding:6px 8px 8px;
  border:2px solid #111;
}}
.s6-title {{
  text-align:center;
  font-family:Arial, sans-serif;
  font-size:30px;
  line-height:1;
  font-weight:900;
  margin:2px 0 8px;
}}
.s6-summary {{
  margin:0 auto 2px;
  border-collapse:collapse;
  font-family:Arial, sans-serif;
  font-size:11px;
}}
.s6-summary td {{
  border:2px solid #222;
  padding:2px 10px;
  text-align:center;
  min-width:72px;
}}
.s6-main {{
  border-collapse:collapse;
  font-family:Arial, sans-serif;
  font-size:12px;
}}
.s6-main td, .s6-main th {{
  border:1px solid #333;
  min-width:33px;
  height:23px;
  text-align:center;
  padding:0;
}}
.s6-main .player {{
  min-width:106px;
  text-align:left;
  padding:0 6px;
  font-size:13px;
}}
.s6-main .role {{
  min-width:28px;
  font-size:13px;
}}
.s6-main .match-head {{
  height:26px;
  font-size:13px;
  border-top:3px solid #111;
  border-bottom:3px solid #111;
  border-left:3px solid #111;
  background:#f0f0f0;
}}
.s6-main .group-end {{
  border-right:3px solid #111 !important;
}}
.s6-main .set-score {{
  height:25px;
  font-size:24px;
  font-weight:800;
  color:#fff;
}}
.s6-main .set-score.win {{
  background:#1ea955;
}}
.s6-main .set-score.loss {{
  background:#e11d24;
}}
.s6-main .cell {{
  font-size:20px;
  font-weight:700;
}}
.s6-main .cell.serve-start {{
  background:#0e0f12;
  color:#fff;
}}
.s6-main .cell.reserve {{
  color:#111;
}}
.s6-main .cell.libero {{
  font-weight:800;
}}
.s6-main .blank {{
  background:#ececec;
}}
.s6-main .setter-name {{
  height:24px;
  font-size:13px;
  border-top:3px solid #111;
}}
.s6-main .setter-at {{
  height:23px;
  font-size:18px;
  font-weight:700;
}}
.s6-main .setter-at.serve-start {{
  background:#0e0f12;
  color:#fff;
}}
</style>
<div class="s6-wrap">
  <div class="s6-sheet">
    <div class="s6-title">{focus_title}</div>
    <table class="s6-summary">
      {''.join(summary_rows)}
    </table>
    <table class="s6-main">
      <tr>
        <td class="blank" colspan="2">&nbsp;</td>
        {''.join(matches_html_head)}
      </tr>
      <tr>
        <td class="blank" colspan="2">&nbsp;</td>
        {''.join(set_score_cells)}
      </tr>
      {''.join(player_rows)}
      <tr>
        <td class="blank" colspan="2">&nbsp;</td>
        {''.join("<td>&nbsp;</td>" for _ in range(5 * len(matches)))}
      </tr>
      <tr>
        <td class="blank" colspan="2">&nbsp;</td>
        {''.join(setter_names)}
      </tr>
      <tr>
        <td class="blank" colspan="2">&nbsp;</td>
        {''.join(setter_cells)}
      </tr>
      <tr>
        <td class="blank" colspan="2">&nbsp;</td>
        {''.join("<td>&nbsp;</td>" for _ in range(5 * len(matches)))}
      </tr>
    </table>
  </div>
</div>
"""


def _parse_paths(raw: str) -> list[Path]:
    out = []
    for line in raw.splitlines():
        p = line.strip().strip('"').strip("'")
        if not p:
            continue
        out.append(Path(p))
    return out


def _load_snapshots(paths: list[Path], focus_query: str) -> tuple[list[MatchSnapshot], list[str]]:
    matches: list[MatchSnapshot] = []
    errors: list[str] = []
    for p in paths:
        if not p.exists():
            errors.append(f"Brak pliku: {p}")
            continue
        try:
            matches.append(_parse_match(p, focus_query))
        except Exception as exc:
            errors.append(f"{p.name}: {exc}")
    matches.sort(key=lambda m: m.match_date, reverse=True)
    return matches, errors


def _load_snapshots_from_uploads(uploaded_files, focus_query: str) -> tuple[list[MatchSnapshot], list[str]]:
    matches: list[MatchSnapshot] = []
    errors: list[str] = []

    for uf in uploaded_files or []:
        fname = str(getattr(uf, "name", "upload.vsm"))
        try:
            raw = uf.getvalue()
            txt = raw.decode("utf-8-sig")
            data = json.loads(txt)
            matches.append(
                _parse_match_data(
                    data=data,
                    source_label=f"UPLOAD: {fname}",
                    filename_hint=fname,
                    focus_query=focus_query,
                )
            )
        except Exception as exc:
            errors.append(f"{fname}: {exc}")

    matches.sort(key=lambda m: m.match_date, reverse=True)
    return matches, errors


def _substitution_impacts_df(matches: list[MatchSnapshot]) -> pd.DataFrame:
    rows: list[dict] = []
    for m in matches:
        for imp in m.substitution_impacts:
            rows.append(
                {
                    "_sort_date": imp.match_date,
                    "Data": imp.match_date.strftime("%d.%m.%Y"),
                    "Rywal": imp.opponent_display,
                    "Set": imp.set_number,
                    "Wynik przy zmianie": imp.score_at_change,
                    "IN": imp.player_in,
                    "OUT": imp.player_out,
                    "5 akcji (W-P)": f"{imp.wins_5}-{imp.losses_5}",
                    "Bilans 5": imp.balance_5,
                    "10 akcji (W-P)": f"{imp.wins_10}-{imp.losses_10}",
                    "Bilans 10": imp.balance_10,
                    "Liczone akcje 5": imp.rallies_5,
                    "Liczone akcje 10": imp.rallies_10,
                }
            )
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows)
    try:
        df["Bilans 5"] = pd.to_numeric(df["Bilans 5"], errors="coerce")
        df["Bilans 10"] = pd.to_numeric(df["Bilans 10"], errors="coerce")
        df = df.sort_values(["_sort_date", "Set"], ascending=[False, True], kind="stable")
        df = df.drop(columns=["_sort_date"])
    except Exception:
        pass
    return df


def _double_sub_df(matches: list[MatchSnapshot]) -> pd.DataFrame:
    rows: list[dict] = []
    for m in matches:
        rows.extend(m.double_sub_events)
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows)
    try:
        df["Bilans 5"] = pd.to_numeric(df["Bilans 5"], errors="coerce")
        df["Bilans 10"] = pd.to_numeric(df["Bilans 10"], errors="coerce")
        df = df.sort_values(["_sort_date", "Set"], ascending=[False, True], kind="stable")
        df = df.drop(columns=["_sort_date"])
    except Exception:
        pass
    return df


def _same_role_sub_df(matches: list[MatchSnapshot]) -> pd.DataFrame:
    rows: list[dict] = []
    for m in matches:
        rows.extend(m.detailed_sub_events)
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows)
    try:
        df = df[
            (df["_role_in"] == df["_role_out"])
            & (df["_role_in"].isin(["MB", "OH", "OPP"]))
        ].copy()
        if df.empty:
            return pd.DataFrame()
        df["Bilans 5"] = pd.to_numeric(df["Bilans 5"], errors="coerce")
        df["Bilans 10"] = pd.to_numeric(df["Bilans 10"], errors="coerce")
        df = df.sort_values(["_sort_date", "Set"], ascending=[False, True], kind="stable")
        keep_cols = [
            "Data",
            "Rywal",
            "Set",
            "Wynik przy zmianie",
            "IN",
            "OUT",
            "Zmiana",
            "OUT atak przed zmianą",
            "OUT zagrywka przed zmianą",
            "OUT przyjęcie przed zmianą",
            "Bilans 5",
            "Bilans 10",
            "1. akcja IN",
        ]
        df = df[keep_cols]
    except Exception:
        pass
    return df


def _serve_entry_df(matches: list[MatchSnapshot]) -> pd.DataFrame:
    rows: list[dict] = []
    for m in matches:
        rows.extend(m.serve_entry_events)
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows)
    try:
        df["Bilans 3"] = pd.to_numeric(df["Bilans 3"], errors="coerce")
        df["Bilans 5"] = pd.to_numeric(df["Bilans 5"], errors="coerce")
        df = df.sort_values(["_sort_date", "Set"], ascending=[False, True], kind="stable")
        df = df.drop(columns=["_sort_date"])
    except Exception:
        pass
    return df


def main() -> None:
    st.set_page_config(page_title="Start 6 Generator", layout="wide")
    st.title("Start 6 z VSM")

    with st.sidebar:
        st.subheader("Ustawienia")
        focus_query = st.text_input("Drużyna docelowa", value="Olsztyn")
        max_matches = st.number_input(
            "Liczba meczów (kolumn)", min_value=1, max_value=8, value=6, step=1
        )
        input_mode = st.radio(
            "Źródło plików",
            ["Ścieżki lokalne", "Wgraj pliki .vsm"],
            index=0,
            horizontal=False,
        )

        raw_paths = ""
        uploaded_files = []
        if input_mode == "Ścieżki lokalne":
            raw_paths = st.text_area(
                "Pliki .vsm (1 ścieżka na linię)",
                value="\n".join(DEFAULT_VSM_PATHS),
                height=260,
            )
        else:
            uploaded_files = st.file_uploader(
                "Wybierz pliki .vsm",
                type=["vsm", "json"],
                accept_multiple_files=True,
                help="Możesz zaznaczyć wiele plików naraz.",
            )
            st.caption("Po wyborze plików tabela odświeży się automatycznie.")

        st.caption("Układ tabeli odwzorowuje PDF: wyniki setów + startowe ustawienia + setter rywala.")

    if input_mode == "Wgraj pliki .vsm":
        snapshots, errors = _load_snapshots_from_uploads(uploaded_files, focus_query)
    else:
        paths = _parse_paths(raw_paths)
        snapshots, errors = _load_snapshots(paths, focus_query)

    if errors:
        for e in errors:
            st.warning(e)

    if not snapshots:
        st.info("Podaj poprawne ścieżki do plików `.vsm`.")
        return

    selected = snapshots[: int(max_matches)]
    players = _collect_players(selected)

    html_block = _render_start6_html(selected, players)
    st.markdown(html_block, unsafe_allow_html=True)

    debug_rows = []
    for m in selected:
        debug_rows.append(
            {
                "date": m.match_date.strftime("%Y-%m-%d"),
                "opponent": m.opponent_display,
                "score": m.scoreline,
                "source": m.source_path,
            }
        )
    st.caption("Wczytane mecze")
    st.dataframe(debug_rows, width="stretch", hide_index=True)

    st.subheader("Wpływ zmian (*)")
    impact_df = _substitution_impacts_df(selected)
    if impact_df.empty:
        st.info("Brak zmian w wybranych meczach albo brak danych o zmianach w plikach.")
    else:
        st.dataframe(impact_df, width="stretch", hide_index=True)
        st.caption(
            "Opis: każdy wiersz to jedno wejście na zmianę. "
            "`Bilans 5` i `Bilans 10` to różnica wygrane-przegrane akcje "
            "w kolejnych 5/10 wymianach po zmianie."
        )

    st.subheader("Analiza typów zmian")

    st.markdown("**1) Podwójna zmiana `S <-> OPP`**")
    dbl_df = _double_sub_df(selected)
    if dbl_df.empty:
        st.info("Brak wykrytych podwójnych zmian `S <-> OPP` w wybranych meczach.")
    else:
        st.dataframe(dbl_df, width="stretch", hide_index=True)
        st.caption(
            "Opis: para zmian przy tym samym wyniku, gdzie schodzi/ wchodzi `S` i `OPP`. "
            "`Co rozgrywa (10 akcji)` pokazuje rozkład kierunków/pozycji po wejściu setter-a."
        )

    st.markdown("**2) Zmiany 1:1 na pozycji (`MB`, `OH`, `OPP`)**")
    same_df = _same_role_sub_df(selected)
    if same_df.empty:
        st.info("Brak zmian 1:1 (`MB/OH/OPP`) w wybranych meczach.")
    else:
        st.dataframe(same_df, width="stretch", hide_index=True)
        st.caption(
            "Opis: dla schodzącego zawodnika pokazane są liczby przed zmianą "
            "(atak, zagrywka, przyjęcie) oraz bilans po wejściu zmiennika."
        )

    st.markdown("**3) Wejście na zagrywkę i efekt zagrywki**")
    srv_df = _serve_entry_df(selected)
    if srv_df.empty:
        st.info("Brak przypadków, gdzie 1. akcją po wejściu była zagrywka.")
    else:
        st.dataframe(srv_df, width="stretch", hide_index=True)
        st.caption(
            "Opis: przypadki, gdy zawodnik po wejściu pierwszą akcję miał zagrywką. "
            "Pokazany jest efekt 1. zagrywki i bilans kolejnych akcji."
        )


if __name__ == "__main__":
    main()
