from __future__ import annotations

import numpy as np
import pandas as pd


def build_bench_view_snapshot(
    *,
    d: pd.DataFrame | None,
    d_no_to: pd.DataFrame | None,
    exv: pd.DataFrame | None,
    ev: pd.DataFrame | None,
    last_exchanges: list | tuple | None,
    focus_team: str | None,
    bench_scope: str,
    scalar_int,
    scalar_float,
    latest_score_fn,
    team_symbol_from_name_fn,
    build_events_df_fn,
    df_json_cached_fn,
    build_events_df_cached_fn,
    rotation_sideout_breakpoint_cached_fn,
    kpi_row_fn,
    momentum_last_points_fn,
    phase_window_summary_fn,
    current_run_fn,
    bench_hot_attacker_fn,
    rotation_order_fn,
    rotation_strength_fn,
    to_rot_map_fn,
) -> dict:
    snap = {
        "sh": None,
        "sa": None,
        "last_set": None,
        "last_ex": None,
        "team_sym": "*",
        "phase_txt": "—",
        "rot_me": None,
        "rot_opp": None,
        "scope_is_live": isinstance(bench_scope, str) and str(bench_scope).startswith("LIVE"),
        "k": {},
        "k_total": {},
        "so_map": {},
        "bp_map": {},
        "best_rot": None,
        "worst_rot": None,
        "rot_order": [1, 2, 3, 4, 5, 6],
        "phase_win": {"so_wins": 0, "so_total": 0, "bp_wins": 0, "bp_total": 0},
        "mm": pd.DataFrame(columns=["set", "score", "winner"]),
        "run_txt": "—",
        "hot_att": None,
        "cur_so_pct": np.nan,
        "cur_so_n": 0,
        "cur_bp_pct": np.nan,
        "cur_bp_n": 0,
        "ev": ev,
    }
    if d is None or getattr(d, "empty", True):
        return snap

    sh, sa = latest_score_fn(
        exv if (exv is not None and not getattr(exv, "empty", True)) else (d_no_to if d_no_to is not None else d)
    )
    snap["sh"] = sh
    snap["sa"] = sa

    last_set = None
    last_ex = None
    try:
        if ev is not None and not getattr(ev, "empty", True):
            last_ev = ev.sort_values(["setNumber", "exchange_id"], kind="mergesort").tail(1)
            if not last_ev.empty:
                last_set = scalar_int(last_ev.iloc[0].get("setNumber"), default=None)
                last_ex = last_ev.iloc[0].get("exchange_id")
    except (KeyError, TypeError, ValueError, IndexError):
        last_set = None
        last_ex = None

    if last_ex is None:
        try:
            if exv is not None and not getattr(exv, "empty", True):
                lx = exv.tail(1)
                if not lx.empty:
                    last_set = scalar_int(lx.iloc[0].get("setNumber"), default=None)
                    last_ex = lx.iloc[0].get("exchange_id")
        except (KeyError, TypeError, ValueError, IndexError):
            pass

    if last_ex is None and d_no_to is not None and not getattr(d_no_to, "empty", True):
        try:
            last_set = scalar_int(d_no_to["setNumber"].dropna().tail(1).iloc[0], default=None)
        except (KeyError, TypeError, ValueError, IndexError):
            last_set = None
        try:
            last_ex = d_no_to["exchange_id"].dropna().tail(1).iloc[0]
        except (KeyError, TypeError, ValueError, IndexError):
            last_ex = None

    snap["last_set"] = last_set
    snap["last_ex"] = last_ex

    try:
        team_sym = (
            team_symbol_from_name_fn(d, focus_team)
            if (focus_team and "team_name" in d.columns)
            else "*"
        )
    except (KeyError, AttributeError, TypeError, ValueError):
        team_sym = "*"
    snap["team_sym"] = team_sym

    if ev is None:
        try:
            ev = build_events_df_fn(d_no_to if d_no_to is not None else d)
        except (TypeError, ValueError, KeyError, pd.errors.ParserError):
            ev = None
    snap["ev"] = ev

    phase_txt = "—"
    rot_me = None
    rot_opp = None
    try:
        if ev is not None and not getattr(ev, "empty", True) and last_ex is not None:
            ev1 = ev[ev["exchange_id"] == last_ex].tail(1)
            if not ev1.empty:
                srv = str(ev1.iloc[0].get("serving_team"))
                rx = str(ev1.iloc[0].get("receiving_team"))
                phase_txt = "SO" if rx == team_sym else ("BP" if srv == team_sym else "—")
                if team_sym == "*":
                    rot_me = scalar_int(ev1.iloc[0].get("home_setterAt"), default=None)
                    rot_opp = scalar_int(ev1.iloc[0].get("away_setterAt"), default=None)
                else:
                    rot_me = scalar_int(ev1.iloc[0].get("away_setterAt"), default=None)
                    rot_opp = scalar_int(ev1.iloc[0].get("home_setterAt"), default=None)
    except (KeyError, TypeError, ValueError, IndexError):
        phase_txt = "—"
        rot_me = None
        rot_opp = None
    snap["phase_txt"] = phase_txt
    snap["rot_me"] = rot_me
    snap["rot_opp"] = rot_opp

    scope_is_live = snap["scope_is_live"]
    if scope_is_live and last_exchanges:
        d_scope = d_no_to[d_no_to["exchange_id"].isin(last_exchanges)].copy()
    else:
        d_scope = d_no_to.copy() if d_no_to is not None else d.copy()
    d_total = d_no_to.copy() if d_no_to is not None else d.copy()

    snap["k"] = kpi_row_fn(d_scope, team_name=focus_team)
    snap["k_total"] = kpi_row_fn(d_total, team_name=focus_team)

    try:
        if ev is None:
            ev_json2 = df_json_cached_fn(d_no_to if d_no_to is not None else d)
            ev = build_events_df_cached_fn(ev_json2)
    except (TypeError, ValueError, KeyError, pd.errors.ParserError):
        ev = ev if ev is not None else pd.DataFrame()
    snap["ev"] = ev

    events_json = ev.to_json(orient="split") if (ev is not None and not getattr(ev, "empty", True)) else "{}"
    so_df, bp_df = rotation_sideout_breakpoint_cached_fn(events_json, team_sym)
    so_map = to_rot_map_fn(so_df)
    bp_map = to_rot_map_fn(bp_df)
    snap["so_map"] = so_map
    snap["bp_map"] = bp_map

    rot_scores = {r: rotation_strength_fn(r, so_map, bp_map) for r in range(1, 7)}
    rot_score_valid = {r: s for r, s in rot_scores.items() if np.isfinite(s)}
    snap["best_rot"] = max(rot_score_valid, key=rot_score_valid.get) if rot_score_valid else None
    snap["worst_rot"] = min(rot_score_valid, key=rot_score_valid.get) if rot_score_valid else None
    snap["rot_order"] = rotation_order_fn(rot_me)

    ev_scope = ev.copy() if ev is not None else pd.DataFrame()
    if scope_is_live and last_exchanges and ev_scope is not None and not getattr(ev_scope, "empty", True):
        ev_scope = ev_scope[ev_scope["exchange_id"].isin(last_exchanges)].copy()
    snap["phase_win"] = phase_window_summary_fn(ev_scope, team_sym, n=6)

    mm_source = d_scope if scope_is_live else d_total
    mm = momentum_last_points_fn(mm_source if mm_source is not None else d, n=10)
    snap["mm"] = mm
    snap["run_txt"] = current_run_fn(mm, team_sym)

    hot_att = bench_hot_attacker_fn(d_scope, focus_team)
    snap["hot_att"] = hot_att
    snap["cur_so_pct"] = scalar_float(so_map.get(rot_me, {}).get("pct"), default=np.nan)
    snap["cur_so_n"] = scalar_int(so_map.get(rot_me, {}).get("n"), default=0)
    snap["cur_bp_pct"] = scalar_float(bp_map.get(rot_me, {}).get("pct"), default=np.nan)
    snap["cur_bp_n"] = scalar_int(bp_map.get(rot_me, {}).get("n"), default=0)

    return snap
