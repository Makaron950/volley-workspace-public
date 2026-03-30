from __future__ import annotations

import numpy as np
import pandas as pd


def last_non_timeout_row(df: pd.DataFrame):
    if df is None or getattr(df, "empty", True):
        return None
    try:
        if "skill" in df.columns:
            d = df[
                ~df["skill"]
                .astype(str)
                .str.upper()
                .isin({"TO", "T", "TIMEOUT", "SUB", "SUBSTITUTION"})
            ]
        else:
            d = df
        if d.empty:
            return None
        return d.iloc[-1]
    except (AttributeError, KeyError, TypeError, ValueError, IndexError):
        return df.iloc[-1] if not df.empty else None


def _strip_team_list(df: pd.DataFrame) -> list[str]:
    if df is None or getattr(df, "empty", True) or "team_name" not in df.columns:
        return []
    teams = (
        df["team_name"]
        .dropna()
        .astype(str)
        .str.strip()
        .tolist()
    )
    return sorted([t for t in pd.Series(teams).unique().tolist() if t])


def _build_events_safe(
    d: pd.DataFrame,
    *,
    build_events_df_cached_fn,
    df_json_cached_fn,
    build_events_df_fn,
) -> pd.DataFrame:
    ev = pd.DataFrame()
    try:
        ev = build_events_df_cached_fn(df_json_cached_fn(d))
    except (TypeError, ValueError, KeyError, pd.errors.ParserError):
        try:
            ev = build_events_df_fn(d)
        except (TypeError, ValueError, KeyError):
            ev = pd.DataFrame()
    if isinstance(ev, pd.DataFrame) and not ev.empty:
        try:
            ev = ev.sort_values(["setNumber", "exchange_id"], kind="mergesort").reset_index(drop=True)
        except (KeyError, TypeError, ValueError):
            pass
    return ev


def top_command_bar_snapshot(
    plays_df: pd.DataFrame,
    *,
    focus_team: str | None = None,
    recent_window: int,
    hot_attacks_window: int,
    weak_rx_min: int,
    aluron_name: str,
    latest_score_fn,
    team_name_from_symbol_fn,
    scalar_int,
    scalar_float,
    rot_label_fn,
    player_brief_label_fn,
    team_symbol_from_name_fn,
    build_events_df_cached_fn,
    df_json_cached_fn,
    build_events_df_fn,
    phase_window_snapshot_fn,
    hot_attack_summary_fn,
    weak_receiver_summary_fn,
    top_command_attack_read_snapshot_fn,
) -> dict:
    out = {
        "focus_team": "—",
        "opp_team": "—",
        "focus_sym": "",
        "score": "—:—",
        "score_sub": "",
        "score_margin": np.nan,
        "set": "—",
        "rotation": "—",
        "rotation_sub": "",
        "server": "—",
        "server_sub": "",
        "server_team": "",
        "server_is_focus": False,
        "my_so": "—",
        "my_so_sub": "",
        "my_so_wins": 0,
        "my_so_total": 0,
        "my_so_pct": np.nan,
        "opp_so": "—",
        "opp_so_sub": "",
        "opp_so_wins": 0,
        "opp_so_total": 0,
        "opp_so_pct": np.nan,
        "bp": "—",
        "bp_sub": "",
        "bp_wins": 0,
        "bp_total": 0,
        "bp_pct": np.nan,
        "hot": "—",
        "hot_sub": "",
        "hot_eff_pct": np.nan,
        "hot_success_pct": np.nan,
        "hot_attempts": 0,
        "weak_rx": "—",
        "weak_rx_sub": "",
        "weak_rx_pos_pct": np.nan,
        "weak_rx_attempts": 0,
        "setter_block_read": "—",
        "setter_block_sub": "",
        "setter_block_n": 0,
        "setter_block_top_base_pct": np.nan,
        "setter_block_top_target_pct": np.nan,
        "opp_block_read": "—",
        "opp_block_sub": "",
        "opp_block_n": 0,
        "opp_block_top_base_pct": np.nan,
        "opp_block_top_target_pct": np.nan,
    }
    if plays_df is None or getattr(plays_df, "empty", True):
        return out
    if "team_name" not in plays_df.columns:
        return out

    d = plays_df.copy()
    try:
        if "skill" in d.columns:
            d = d[
                ~d["skill"]
                .astype(str)
                .str.upper()
                .isin({"TO", "T", "TIMEOUT", "SUB", "SUBSTITUTION"})
            ].copy()
    except (AttributeError, KeyError, TypeError, ValueError):
        pass
    if d.empty:
        return out

    sort_cols = [c for c in ["setNumber", "exchange_id", "play_in_exchange"] if c in d.columns]
    if sort_cols:
        try:
            d = d.sort_values(sort_cols, kind="mergesort").reset_index(drop=True)
        except (KeyError, TypeError, ValueError):
            pass

    teams = _strip_team_list(d)
    if not teams:
        return out

    focus_pref = str(focus_team or "").strip()
    if focus_pref not in teams:
        focus_pref = aluron_name if aluron_name in teams else teams[0]
    opp_team = next((t for t in teams if t != focus_pref), "")
    out["focus_team"] = focus_pref
    out["opp_team"] = opp_team or "—"

    sh, sa = latest_score_fn(d)
    if sh is not None and sa is not None:
        out["score"] = f"{sh}:{sa}"
        home_nm = team_name_from_symbol_fn(d, "*")
        away_nm = team_name_from_symbol_fn(d, "a")
        if home_nm or away_nm:
            out["score_sub"] = f"{home_nm or 'Home'} vs {away_nm or 'Away'}"

    last_row = last_non_timeout_row(d)
    if last_row is None:
        return out

    set_i = scalar_int(last_row.get("setNumber"), default=None)
    out["set"] = f"S{set_i}" if set_i is not None else "—"

    focus_sym = team_symbol_from_name_fn(d, focus_pref)
    opp_sym = team_symbol_from_name_fn(d, opp_team) if opp_team else None
    if str(opp_sym or "") == str(focus_sym or "") and str(focus_sym or "") in {"*", "a"}:
        opp_sym = "a" if str(focus_sym) == "*" else "*"
    out["focus_sym"] = str(focus_sym or "")
    if sh is not None and sa is not None:
        out["score_margin"] = float((sh - sa) if str(focus_sym) == "*" else (sa - sh))

    rot_col = "home_setterAt" if str(focus_sym) == "*" else "away_setterAt"
    rot_i = scalar_int(last_row.get(rot_col), default=None)
    out["rotation"] = rot_label_fn(rot_i) if rot_i is not None else "P?"
    out["rotation_sub"] = focus_pref

    current_serving_sym = str(last_row.get("point") or last_row.get("serving_team") or "")
    last_serving_sym = str(last_row.get("serving_team") or "")
    current_serving_team = team_name_from_symbol_fn(d, current_serving_sym)
    ex_id = last_row.get("exchange_id")
    out["server"] = current_serving_team or "—"
    out["server_sub"] = "po sideoucie" if current_serving_sym and current_serving_sym != last_serving_sym else ""
    out["server_team"] = current_serving_team or ""
    out["server_is_focus"] = str(current_serving_team) == str(focus_pref)
    try:
        if (
            ex_id is not None
            and current_serving_sym
            and "exchange_id" in d.columns
            and "skill" in d.columns
            and "team" in d.columns
        ):
            srv_rows = d[
                (d["exchange_id"] == ex_id)
                & (d["skill"].astype(str) == "S")
                & (d["team"].astype(str) == str(current_serving_sym))
            ].copy()
            if not srv_rows.empty and "play_in_exchange" in srv_rows.columns:
                srv_rows = srv_rows.sort_values("play_in_exchange", kind="mergesort")
            if current_serving_sym == last_serving_sym and not srv_rows.empty:
                srv = srv_rows.tail(1).iloc[0]
                no_val = srv.get("player_number") if "player_number" in srv.index else srv.get("player")
                out["server"] = player_brief_label_fn(no_val, srv.get("player_fullname"))
                out["server_sub"] = current_serving_team
    except (KeyError, TypeError, ValueError, IndexError):
        pass

    ev = _build_events_safe(
        d,
        build_events_df_cached_fn=build_events_df_cached_fn,
        df_json_cached_fn=df_json_cached_fn,
        build_events_df_fn=build_events_df_fn,
    )
    if isinstance(ev, pd.DataFrame) and not ev.empty:
        (
            out["my_so"],
            out["my_so_sub"],
            out["my_so_pct"],
            out["my_so_wins"],
            out["my_so_total"],
        ) = phase_window_snapshot_fn(
            ev,
            ev["receiving_team"].astype(str) == str(focus_sym),
            focus_sym,
            recent_window=recent_window,
        )
        if opp_sym:
            (
                out["opp_so"],
                out["opp_so_sub"],
                out["opp_so_pct"],
                out["opp_so_wins"],
                out["opp_so_total"],
            ) = phase_window_snapshot_fn(
                ev,
                ev["receiving_team"].astype(str) == str(opp_sym),
                opp_sym,
                recent_window=recent_window,
            )
        (
            out["bp"],
            out["bp_sub"],
            out["bp_pct"],
            out["bp_wins"],
            out["bp_total"],
        ) = phase_window_snapshot_fn(
            ev,
            ev["serving_team"].astype(str) == str(focus_sym),
            focus_sym,
            recent_window=recent_window,
        )

    try:
        att = d[
            (d["team_name"].astype(str) == str(focus_pref))
            & (d["skill"].astype(str) == "A")
        ].copy()
        hot = hot_attack_summary_fn(
            att,
            player_label_fn=player_brief_label_fn,
            scalar_float=scalar_float,
            scalar_int=scalar_int,
            recent_window=int(max(3, hot_attacks_window)),
            min_attempts=2,
        )
        if str(hot.get("player", "—")) != "—":
            out["hot"] = hot["player"]
            out["hot_sub"] = hot["sub"]
            out["hot_eff_pct"] = hot["eff_pct"]
            out["hot_success_pct"] = hot["success_pct"]
            out["hot_attempts"] = hot["attempts"]
    except (KeyError, TypeError, ValueError, IndexError):
        pass

    try:
        if opp_team:
            rx = d[
                (d["team_name"].astype(str) == str(opp_team))
                & (d["skill"].astype(str) == "R")
            ].copy()
            weak = weak_receiver_summary_fn(
                rx,
                player_label_fn=player_brief_label_fn,
                scalar_float=scalar_float,
                scalar_int=scalar_int,
                min_attempts=int(max(1, weak_rx_min)),
            )
            if str(weak.get("player", "—")) != "—":
                out["weak_rx"] = weak["player"]
                out["weak_rx_sub"] = weak["sub"]
                out["weak_rx_pos_pct"] = weak["pos_pct"]
                out["weak_rx_attempts"] = weak["attempts"]
    except (KeyError, TypeError, ValueError, IndexError):
        pass

    try:
        if opp_team:
            opp_sym_use = opp_sym if opp_sym else team_symbol_from_name_fn(d, opp_team)
            setter_block = top_command_attack_read_snapshot_fn(
                d,
                attack_team=str(opp_team),
                attack_sym=opp_sym_use,
                context_kind="setter_block",
            )
            out["setter_block_read"] = setter_block.get("value", "—")
            out["setter_block_sub"] = setter_block.get("sub", "")
            out["setter_block_n"] = scalar_int(setter_block.get("attempts"), default=0)
            out["setter_block_top_base_pct"] = scalar_float(setter_block.get("top_base_pct"), default=np.nan)
            out["setter_block_top_target_pct"] = scalar_float(setter_block.get("top_target_pct"), default=np.nan)

            opp_block = top_command_attack_read_snapshot_fn(
                d,
                attack_team=str(opp_team),
                attack_sym=opp_sym_use,
                context_kind="opp_block",
            )
            out["opp_block_read"] = opp_block.get("value", "—")
            out["opp_block_sub"] = opp_block.get("sub", "")
            out["opp_block_n"] = scalar_int(opp_block.get("attempts"), default=0)
            out["opp_block_top_base_pct"] = scalar_float(opp_block.get("top_base_pct"), default=np.nan)
            out["opp_block_top_target_pct"] = scalar_float(opp_block.get("top_target_pct"), default=np.nan)
    except (KeyError, TypeError, ValueError, IndexError) as exc:
        out["setter_block_read"] = "ERR"
        out["opp_block_read"] = "ERR"
        out["setter_block_sub"] = str(type(exc).__name__)
        out["opp_block_sub"] = str(type(exc).__name__)

    return out


def interset_report_snapshot(
    plays_df: pd.DataFrame,
    *,
    focus_team: str | None = None,
    set_no: int | None = None,
    aluron_name: str,
    bpso_team_symbol_fn,
    latest_score_fn,
    build_events_df_cached_fn,
    df_json_cached_fn,
    build_events_df_fn,
    phase_stats_fn,
    best_runs_from_points_fn,
    serve_vs_receive_snapshot_fn,
    serve_zone_summary_fn,
    hot_attack_summary_fn,
    best_combo_summary_fn,
    weak_receiver_summary_fn,
    dedupe_keep_order_fn,
    player_brief_label_fn,
    scalar_float,
    scalar_int,
    interset_thresholds: dict,
) -> dict:
    out = {
        "focus_team": "—",
        "opp_team": "—",
        "focus_sym": "",
        "set_no": None,
        "score": "—:—",
        "result": "—",
        "margin": np.nan,
        "my_run": 0,
        "opp_run": 0,
        "my_so_wins": 0,
        "my_so_total": 0,
        "my_so_pct": np.nan,
        "opp_so_wins": 0,
        "opp_so_total": 0,
        "opp_so_pct": np.nan,
        "bp_wins": 0,
        "bp_total": 0,
        "bp_pct": np.nan,
        "serve_points": 0,
        "serve_total": 0,
        "serve_pct": np.nan,
        "serve_best_zone": "—",
        "hot_player": "—",
        "hot_sub": "",
        "hot_eff_pct": np.nan,
        "hot_attempts": 0,
        "hot_kills": 0,
        "hot_combo": "—",
        "hot_combo_sub": "",
        "best_combo": "—",
        "best_combo_sub": "",
        "weak_rx": "—",
        "weak_rx_sub": "",
        "weak_rx_pct": np.nan,
        "weak_rx_attempts": 0,
        "pluses": [],
        "alarms": [],
        "recs": [],
    }
    if plays_df is None or getattr(plays_df, "empty", True):
        return out
    if "team_name" not in plays_df.columns or "setNumber" not in plays_df.columns:
        return out

    d = plays_df.copy()
    try:
        if "skill" in d.columns:
            d = d[
                ~d["skill"]
                .astype(str)
                .str.upper()
                .isin({"TO", "T", "TIMEOUT", "SUB", "SUBSTITUTION"})
            ].copy()
    except (AttributeError, KeyError, TypeError, ValueError):
        pass
    if d.empty:
        return out

    sets_avail = sorted(
        pd.to_numeric(d["setNumber"], errors="coerce").dropna().astype(int).unique().tolist()
    )
    if not sets_avail:
        return out
    if set_no not in sets_avail:
        set_no = sets_avail[-1]
    out["set_no"] = int(set_no)
    d = d[pd.to_numeric(d["setNumber"], errors="coerce") == int(set_no)].copy()
    if d.empty:
        return out

    teams = _strip_team_list(d)
    if not teams:
        return out
    focus_pref = str(focus_team or "").strip()
    if focus_pref not in teams:
        focus_pref = aluron_name if aluron_name in teams else teams[0]
    opp_team = next((t for t in teams if t != focus_pref), "")
    focus_sym = bpso_team_symbol_fn(d, focus_pref)
    opp_sym = bpso_team_symbol_fn(d, opp_team) if opp_team else ("a" if str(focus_sym) == "*" else "*")

    out["focus_team"] = focus_pref
    out["opp_team"] = opp_team or "—"
    out["focus_sym"] = str(focus_sym or "")

    sh, sa = latest_score_fn(d)
    if sh is not None and sa is not None:
        my_score = sh if str(focus_sym) == "*" else sa
        opp_score = sa if str(focus_sym) == "*" else sh
        out["score"] = f"{int(my_score)}:{int(opp_score)}"
        out["margin"] = float(my_score - opp_score)
        if my_score > opp_score:
            out["result"] = "Wygrany"
        elif my_score < opp_score:
            out["result"] = "Przegrany"
        else:
            out["result"] = "Remis"

    ev = _build_events_safe(
        d,
        build_events_df_cached_fn=build_events_df_cached_fn,
        df_json_cached_fn=df_json_cached_fn,
        build_events_df_fn=build_events_df_fn,
    )
    if isinstance(ev, pd.DataFrame) and not ev.empty:
        (
            out["my_so_wins"],
            out["my_so_total"],
            out["my_so_pct"],
        ) = phase_stats_fn(ev, ev["receiving_team"].astype(str) == str(focus_sym), focus_sym)
        (
            out["opp_so_wins"],
            out["opp_so_total"],
            out["opp_so_pct"],
        ) = phase_stats_fn(ev, ev["receiving_team"].astype(str) == str(opp_sym), opp_sym)
        (
            out["bp_wins"],
            out["bp_total"],
            out["bp_pct"],
        ) = phase_stats_fn(ev, ev["serving_team"].astype(str) == str(focus_sym), focus_sym)
        out["my_run"], out["opp_run"] = best_runs_from_points_fn(
            ev["point"],
            focus_sym=focus_sym,
            opp_sym=opp_sym,
        )

    try:
        srv_snap = serve_vs_receive_snapshot_fn(d, focus_pref, set_filter=[int(set_no)])
        if srv_snap is not None and not srv_snap.empty:
            out.update(
                serve_zone_summary_fn(
                    srv_snap,
                    min_attempts=int(interset_thresholds.get("serve_zone_min_attempts", 1)),
                )
            )
    except (AttributeError, KeyError, TypeError, ValueError, IndexError):
        pass

    try:
        att = d[
            (d["team_name"].astype(str) == str(focus_pref))
            & (d["skill"].astype(str) == "A")
        ].copy()
        hot = hot_attack_summary_fn(
            att,
            player_label_fn=player_brief_label_fn,
            scalar_float=scalar_float,
            scalar_int=scalar_int,
            min_attempts=2,
        )
        if str(hot.get("player", "—")) != "—":
            out["hot_player"] = hot["player"]
            out["hot_sub"] = hot["sub"].replace(" at. •", " •")
            out["hot_eff_pct"] = hot["eff_pct"]
            out["hot_attempts"] = hot["attempts"]
            out["hot_kills"] = hot["kills"]

        combo_col = "combination" if "combination" in att.columns else None
        if combo_col:
            combo_summary = best_combo_summary_fn(
                att,
                combo_col=combo_col,
                player_fullname=str(hot.get("player_fullname") or "").strip(),
                player_no_use=str(hot.get("player_no_use") or "").strip(),
                min_attempts=int(interset_thresholds.get("combo_min_attempts", 1)),
            )
            out.update(combo_summary)
    except (AttributeError, KeyError, TypeError, ValueError, IndexError):
        pass

    try:
        if opp_team:
            rx = d[
                (d["team_name"].astype(str) == str(opp_team))
                & (d["skill"].astype(str) == "R")
            ].copy()
            weak = weak_receiver_summary_fn(
                rx,
                player_label_fn=player_brief_label_fn,
                scalar_float=scalar_float,
                scalar_int=scalar_int,
                min_attempts=2,
            )
            if str(weak.get("player", "—")) != "—":
                out["weak_rx"] = weak["player"]
                out["weak_rx_sub"] = weak["sub"]
                out["weak_rx_pct"] = weak["pos_pct"]
                out["weak_rx_attempts"] = weak["attempts"]
    except (AttributeError, KeyError, TypeError, ValueError, IndexError):
        pass

    pluses: list[str] = []
    alarms: list[str] = []
    recs: list[str] = []

    if (
        np.isfinite(out["my_so_pct"])
        and out["my_so_total"] >= interset_thresholds["alarm_opp_so_attempts"]
        and out["my_so_pct"] >= interset_thresholds["plus_so_pct"]
    ):
        pluses.append(f"SO {out['my_so_wins']}/{out['my_so_total']} ({out['my_so_pct']:.0f}%)")
    if (
        np.isfinite(out["bp_pct"])
        and out["bp_total"] >= interset_thresholds["alarm_bp_attempts"]
        and out["bp_pct"] >= interset_thresholds["plus_bp_pct"]
    ):
        pluses.append(f"BP {out['bp_wins']}/{out['bp_total']} ({out['bp_pct']:.0f}%)")
    if (
        np.isfinite(out["hot_eff_pct"])
        and out["hot_attempts"] >= interset_thresholds["plus_hot_attempts"]
        and out["hot_eff_pct"] >= interset_thresholds["plus_hot_eff_pct"]
    ):
        pluses.append(f"{out['hot_player']} {out['hot_sub']}")
    if (
        np.isfinite(out["serve_pct"])
        and out["serve_total"] >= interset_thresholds["plus_serve_attempts"]
        and out["serve_pct"] >= interset_thresholds["plus_serve_pct"]
    ):
        pluses.append(f"Punkt po zagrywce {out['serve_points']}/{out['serve_total']} ({out['serve_pct']:.0f}%)")
    if (
        np.isfinite(out["weak_rx_pct"])
        and out["weak_rx_attempts"] >= interset_thresholds["plus_weak_rx_attempts"]
        and out["weak_rx_pct"] <= interset_thresholds["plus_weak_rx_pct"]
    ):
        pluses.append(f"Target {out['weak_rx']} {out['weak_rx_sub']}")
    if out["best_combo"] != "—":
        pluses.append(f"Combo zespołu {out['best_combo']} {out['best_combo_sub']}")

    if (
        np.isfinite(out["opp_so_pct"])
        and out["opp_so_total"] >= interset_thresholds["alarm_opp_so_attempts"]
        and out["opp_so_pct"] > interset_thresholds["alarm_opp_so_pct"]
    ):
        alarms.append(f"Rywal sideoutuje {out['opp_so_wins']}/{out['opp_so_total']} ({out['opp_so_pct']:.0f}%)")
    if (
        np.isfinite(out["my_so_pct"])
        and out["my_so_total"] >= interset_thresholds["alarm_my_so_attempts"]
        and out["my_so_pct"] < interset_thresholds["alarm_my_so_pct"]
    ):
        alarms.append(f"Nasz SO tylko {out['my_so_wins']}/{out['my_so_total']} ({out['my_so_pct']:.0f}%)")
    if (
        np.isfinite(out["bp_pct"])
        and out["bp_total"] >= interset_thresholds["alarm_bp_attempts"]
        and out["bp_pct"] < interset_thresholds["alarm_bp_pct"]
    ):
        alarms.append(f"BP tylko {out['bp_wins']}/{out['bp_total']} ({out['bp_pct']:.0f}%)")
    if int(out["opp_run"]) >= interset_thresholds["alarm_opp_run"]:
        alarms.append(f"Rywal miał run {int(out['opp_run'])}")
    if str(out["result"]) == "Przegrany":
        alarms.append(f"Set przegrany {out['score']}")

    if (
        np.isfinite(out["weak_rx_pct"])
        and out["weak_rx_attempts"] >= interset_thresholds["plus_weak_rx_attempts"]
        and out["weak_rx_pct"] <= interset_thresholds["plus_weak_rx_pct"]
    ):
        recs.append(f"Celuj zagrywką w {out['weak_rx']}")
    elif str(out["serve_best_zone"]) not in {"", "—"}:
        recs.append(f"Serwuj częściej {out['serve_best_zone']}")

    if (
        np.isfinite(out["hot_eff_pct"])
        and out["hot_attempts"] >= interset_thresholds["plus_hot_attempts"]
        and out["hot_eff_pct"] >= interset_thresholds["plus_hot_eff_pct"]
    ):
        recs.append(f"Graj {out['hot_player']}")
    elif out["best_combo"] != "—":
        recs.append(f"Wracaj do {out['best_combo']}")

    if (
        np.isfinite(out["my_so_pct"])
        and out["my_so_total"] >= interset_thresholds["alarm_my_so_attempts"]
        and out["my_so_pct"] < interset_thresholds["alarm_my_so_pct"]
    ):
        recs.append("Uprość pierwszy sideout")
    if (
        np.isfinite(out["opp_so_pct"])
        and out["opp_so_total"] >= interset_thresholds["alarm_opp_so_attempts"]
        and out["opp_so_pct"] > interset_thresholds["alarm_opp_so_pct"]
    ):
        recs.append("Dociśnij zagrywką i ustaw blok na 1. opcję")
    if (
        np.isfinite(out["bp_pct"])
        and out["bp_total"] >= interset_thresholds["alarm_bp_attempts"]
        and out["bp_pct"] < interset_thresholds["alarm_bp_pct"]
    ):
        recs.append("Podnieś presję na zagrywce w początku seta")

    out["pluses"] = dedupe_keep_order_fn(pluses)[:4] or ["Brak mocnego plusu w tym secie."]
    out["alarms"] = dedupe_keep_order_fn(alarms)[:4] or ["Brak alarmu krytycznego."]
    out["recs"] = dedupe_keep_order_fn(recs)[:3] or ["Trzymaj bieżący plan."]
    return out


def interset_attack_load_table(
    plays_df: pd.DataFrame,
    *,
    team_name: str,
    set_no: int,
    player_nr_lookup: dict | None,
    normalize_player_number_fn,
    short_player_name_fn,
) -> pd.DataFrame:
    if plays_df is None or getattr(plays_df, "empty", True):
        return pd.DataFrame()
    d = plays_df.copy()
    if "setNumber" not in d.columns or "team_name" not in d.columns or "skill" not in d.columns:
        return pd.DataFrame()
    d = d[
        (pd.to_numeric(d["setNumber"], errors="coerce") == int(set_no))
        & (d["team_name"].astype(str) == str(team_name))
        & (d["skill"].astype(str).str.upper() == "A")
    ].copy()
    if d.empty:
        return pd.DataFrame()

    if "player_no_use" not in d.columns:
        if "player_number" in d.columns:
            d["player_no_use"] = d["player_number"]
        elif "player" in d.columns:
            d["player_no_use"] = d["player"]
        else:
            d["player_no_use"] = pd.NA

    load = (
        d.groupby(["player_fullname", "player_no_use"], observed=True)["effect"]
        .agg(
            Próby="size",
            Punkty=lambda s: int((s.astype(str) == "#").sum()),
            Błędy=lambda s: int((s.astype(str) == "=").sum()),
            Bloki=lambda s: int((s.astype(str) == "/").sum()),
        )
        .reset_index()
    )
    if load.empty:
        return pd.DataFrame()

    lookup = player_nr_lookup or {}
    load["Nr"] = load.apply(
        lambda r: normalize_player_number_fn(r.get("player_no_use"))
        or lookup.get((str(team_name), str(r.get("player_fullname") or "")), ""),
        axis=1,
    )
    load["Próby zespołu (set)"] = int(len(d))
    load["Udział prób %"] = (100.0 * load["Próby"] / load["Próby zespołu (set)"]).round(1)
    load["Skuteczność %"] = np.where(
        load["Próby"] > 0,
        (100.0 * load["Punkty"] / load["Próby"]).round(1),
        np.nan,
    )
    load["Efektywność %"] = np.where(
        load["Próby"] > 0,
        (100.0 * (load["Punkty"] - load["Błędy"] - load["Bloki"]) / load["Próby"]).round(1),
        np.nan,
    )
    load["Zawodnik"] = load["player_fullname"].apply(short_player_name_fn)
    load = load[
        [
            "Nr",
            "Zawodnik",
            "Próby",
            "Punkty",
            "Błędy",
            "Próby zespołu (set)",
            "Udział prób %",
            "Skuteczność %",
            "Efektywność %",
        ]
    ].copy()
    load = load.sort_values(
        ["Udział prób %", "Próby", "Skuteczność %", "Zawodnik"],
        ascending=[False, False, False, True],
        kind="mergesort",
    ).head(3).reset_index(drop=True)
    return load
