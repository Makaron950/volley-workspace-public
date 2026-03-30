from __future__ import annotations

import math

import numpy as np
import pandas as pd

from vasist_split.serve_plan_data import zone_token


def latest_score_from_df(df_in: pd.DataFrame, *, scalar_int) -> tuple[int | None, int | None]:
    if df_in is None or df_in.empty:
        return None, None
    for c in ["score_home", "score_away"]:
        if c not in df_in.columns:
            return None, None
    try:
        tail = df_in[["score_home", "score_away"]].dropna(how="all").tail(1)
        if tail.empty:
            return None, None
        sh = tail.iloc[0].get("score_home")
        sa = tail.iloc[0].get("score_away")
        try:
            sh = scalar_int(sh, default=None)
        except (TypeError, ValueError):
            sh = None
        try:
            sa = scalar_int(sa, default=None)
        except (TypeError, ValueError):
            sa = None
        return sh, sa
    except (KeyError, TypeError, ValueError, IndexError):
        return None, None


def team_name_from_symbol(plays_df: pd.DataFrame, team_sym: object) -> str:
    if plays_df is None or getattr(plays_df, "empty", True):
        return ""
    if "team" not in plays_df.columns or "team_name" not in plays_df.columns:
        return ""
    try:
        vals = (
            plays_df.loc[plays_df["team"].astype(str) == str(team_sym), "team_name"]
            .dropna()
            .astype(str)
            .str.strip()
        )
        vals = vals[vals.ne("")]
        return vals.value_counts().index[0] if not vals.empty else ""
    except (KeyError, AttributeError, TypeError, ValueError, IndexError):
        return ""


def short_player_name(name: object) -> str:
    txt = str(name or "").strip()
    if not txt or txt.lower() == "nan":
        return "—"
    bits = [b for b in txt.split() if b]
    if not bits:
        return "—"
    return bits[-1]


def player_brief_label(no: object, name: object, *, normalize_player_number) -> str:
    no_txt = normalize_player_number(no) or ""
    name_txt = short_player_name(name)
    if no_txt and name_txt != "—":
        return f"#{no_txt} {name_txt}"
    if no_txt:
        return f"#{no_txt}"
    return name_txt


def phase_window_snapshot(ev: pd.DataFrame, mask: pd.Series, team_sym: object, *, recent_window: int) -> tuple[str, str, float, int, int]:
    scope = ev[mask].tail(int(max(1, recent_window))).copy()
    if scope.empty:
        return "—", "", np.nan, 0, 0
    wins = int((scope["point"].astype(str) == str(team_sym)).sum())
    total = int(len(scope))
    pct = round(100.0 * wins / max(total, 1), 1)
    return f"{wins}/{total} ({pct:.0f}%)", f"ostatnie {total}", pct, wins, total


def phase_stats(ev: pd.DataFrame, mask: pd.Series, team_sym: object) -> tuple[int, int, float]:
    scope = ev[mask].copy()
    total = int(len(scope))
    wins = int((scope["point"].astype(str) == str(team_sym)).sum()) if total else 0
    pct = round(100.0 * wins / max(total, 1), 1) if total else np.nan
    return wins, total, pct


def best_runs_from_points(point_series, *, focus_sym: object, opp_sym: object) -> tuple[int, int]:
    best_my = 0
    best_opp = 0
    cur_sym = None
    cur_len = 0
    for pt in pd.Series(point_series).astype(str).tolist():
        if pt == cur_sym:
            cur_len += 1
        else:
            cur_sym = pt
            cur_len = 1
        if pt == str(focus_sym):
            best_my = max(best_my, cur_len)
        elif pt == str(opp_sym):
            best_opp = max(best_opp, cur_len)
    return int(best_my), int(best_opp)


def hot_attack_summary(
    attacks_df: pd.DataFrame,
    *,
    player_label_fn,
    scalar_float,
    scalar_int,
    recent_window: int | None = None,
    min_attempts: int = 2,
) -> dict:
    out = {
        "player": "—",
        "sub": "",
        "eff_pct": np.nan,
        "success_pct": np.nan,
        "attempts": 0,
        "kills": 0,
        "player_fullname": "",
        "player_no_use": "",
        "best_row": None,
    }
    if attacks_df is None or getattr(attacks_df, "empty", True):
        return out
    att = attacks_df.copy()
    if recent_window is not None and "play_in_exchange" in att.columns:
        sort_cols = [c for c in ["setNumber", "exchange_id", "play_in_exchange"] if c in att.columns]
        if sort_cols:
            att = att.sort_values(sort_cols, kind="mergesort")
        att = att.tail(int(max(1, recent_window))).copy()
    if att.empty:
        return out
    att["player_no_use"] = (
        att["player_number"] if "player_number" in att.columns else att.get("player")
    )
    hot = (
        att.groupby(["player_fullname", "player_no_use"], observed=True)["effect"]
        .agg(
            attempts="size",
            kills=lambda s: int((s.astype(str) == "#").sum()),
            errors=lambda s: int((s.astype(str) == "=").sum()),
            blocked=lambda s: int((s.astype(str) == "/").sum()),
        )
        .reset_index()
    )
    if hot.empty:
        return out
    hot["eff_pct"] = np.where(
        hot["attempts"] > 0,
        (100.0 * (hot["kills"] - hot["errors"] - hot["blocked"]) / hot["attempts"]).round(1),
        np.nan,
    )
    hot["success_pct"] = np.where(
        hot["attempts"] > 0,
        (100.0 * hot["kills"] / hot["attempts"]).round(1),
        np.nan,
    )
    hot_use = hot[hot["attempts"] >= int(max(1, min_attempts))].copy()
    if hot_use.empty:
        hot_use = hot.copy()
    if hot_use.empty:
        return out
    best = hot_use.sort_values(
        ["eff_pct", "success_pct", "kills", "attempts"],
        ascending=[False, False, False, False],
        kind="mergesort",
    ).iloc[0]
    out["player"] = player_label_fn(best.get("player_no_use"), best.get("player_fullname"))
    out["sub"] = (
        f"{int(best.get('kills', 0))}/{int(best.get('attempts', 0))} at. • "
        f"Eff {float(best.get('eff_pct', 0.0)):.0f}%"
    )
    out["eff_pct"] = scalar_float(best.get("eff_pct"), default=np.nan)
    out["success_pct"] = scalar_float(best.get("success_pct"), default=np.nan)
    out["attempts"] = scalar_int(best.get("attempts"), default=0)
    out["kills"] = scalar_int(best.get("kills"), default=0)
    out["player_fullname"] = str(best.get("player_fullname") or "").strip()
    out["player_no_use"] = str(best.get("player_no_use") or "").strip()
    out["best_row"] = best
    return out


def weak_receiver_summary(
    rx_df: pd.DataFrame,
    *,
    player_label_fn,
    scalar_float,
    scalar_int,
    min_attempts: int,
) -> dict:
    out = {
        "player": "—",
        "sub": "",
        "pos_pct": np.nan,
        "attempts": 0,
    }
    if rx_df is None or getattr(rx_df, "empty", True):
        return out
    rx = rx_df.copy()
    rx["player_no_use"] = (
        rx["player_number"] if "player_number" in rx.columns else rx.get("player")
    )
    weak = (
        rx.groupby(["player_fullname", "player_no_use"], observed=True)["effect"]
        .agg(
            attempts="size",
            pos=lambda s: int(((s.astype(str) == "#") | (s.astype(str) == "+")).sum()),
        )
        .reset_index()
    )
    if weak.empty:
        return out
    weak["pos_pct"] = np.where(
        weak["attempts"] > 0,
        (100.0 * weak["pos"] / weak["attempts"]).round(1),
        np.nan,
    )
    weak_use = weak[weak["attempts"] >= int(max(1, min_attempts))].copy()
    if weak_use.empty:
        weak_use = weak.copy()
    if weak_use.empty:
        return out
    worst = weak_use.sort_values(
        ["pos_pct", "attempts"],
        ascending=[True, False],
        kind="mergesort",
    ).iloc[0]
    out["player"] = player_label_fn(worst.get("player_no_use"), worst.get("player_fullname"))
    out["sub"] = f"+/# {float(worst.get('pos_pct', 0.0)):.0f}% • n={int(worst.get('attempts', 0))}"
    out["pos_pct"] = scalar_float(worst.get("pos_pct"), default=np.nan)
    out["attempts"] = scalar_int(worst.get("attempts"), default=0)
    return out


def serve_zone_summary(snap_df: pd.DataFrame, *, min_attempts: int = 1) -> dict:
    out = {
        "serve_total": 0,
        "serve_points": 0,
        "serve_pct": np.nan,
        "serve_best_zone": "—",
    }
    if snap_df is None or getattr(snap_df, "empty", True):
        return out
    out["serve_total"] = int(len(snap_df))
    out["serve_points"] = int(pd.to_numeric(snap_df["point_for_server"], errors="coerce").fillna(0).sum())
    out["serve_pct"] = round(100.0 * out["serve_points"] / max(out["serve_total"], 1), 1)
    zone_g = (
        snap_df.groupby("target_zone", observed=True)["point_for_server"]
        .agg(attempts="count", wins=lambda s: pd.to_numeric(s, errors="coerce").fillna(0).sum())
        .reset_index()
    )
    if not zone_g.empty:
        min_attempts = max(1, int(min_attempts))
        zone_g["pct"] = np.where(
            zone_g["attempts"] > 0,
            100.0 * pd.to_numeric(zone_g["wins"], errors="coerce").fillna(0) / zone_g["attempts"],
            np.nan,
        )
        zone_g = zone_g[pd.to_numeric(zone_g["attempts"], errors="coerce").fillna(0) >= min_attempts].copy()
    if not zone_g.empty:
        zone_g = zone_g.sort_values(["pct", "attempts"], ascending=[False, False], kind="mergesort")
        best_zone = zone_g.iloc[0]
        out["serve_best_zone"] = f"z{zone_token(best_zone.get('target_zone', '?'))} ({float(best_zone.get('pct', 0.0)):.0f}%)"
    return out


def best_combo_summary(
    combos_df: pd.DataFrame,
    *,
    combo_col: str,
    player_fullname: str = "",
    player_no_use: str = "",
    min_attempts: int = 1,
) -> dict:
    out = {
        "hot_combo": "—",
        "hot_combo_sub": "",
        "best_combo": "—",
        "best_combo_sub": "",
    }
    if combos_df is None or getattr(combos_df, "empty", True) or combo_col not in combos_df.columns:
        return out
    combos = combos_df.copy()
    combos[combo_col] = combos[combo_col].astype(str).str.strip()
    combos = combos[~combos[combo_col].isin(["", "nan", "None", "<NA>"])].copy()
    if combos.empty:
        return out

    def _combo_rank(df_like: pd.DataFrame) -> pd.DataFrame:
        ranked = (
            df_like.groupby(combo_col, observed=True)["effect"]
            .agg(attempts="size", kills=lambda s: int((s.astype(str) == "#").sum()))
            .reset_index()
        )
        ranked["pct"] = np.where(
            ranked["attempts"] > 0,
            (100.0 * ranked["kills"] / ranked["attempts"]).round(1),
            np.nan,
        )
        ranked_use = ranked[pd.to_numeric(ranked["attempts"], errors="coerce").fillna(0) >= max(1, int(min_attempts))].copy()
        if ranked_use.empty:
            ranked_use = ranked.copy()
        return ranked_use.sort_values(
            ["pct", "attempts", "kills"],
            ascending=[False, False, False],
            kind="mergesort",
        )

    hot_combo_df = combos.copy()
    if player_fullname:
        hot_combo_df = hot_combo_df[
            hot_combo_df["player_fullname"].astype(str).str.strip() == str(player_fullname).strip()
        ].copy()
    if hot_combo_df.empty and player_no_use and "player_no_use" in combos.columns:
        hot_combo_df = combos[
            combos["player_no_use"].astype(str).str.strip() == str(player_no_use).strip()
        ].copy()
    if not hot_combo_df.empty:
        hot_rank = _combo_rank(hot_combo_df)
        if not hot_rank.empty:
            row = hot_rank.iloc[0]
            out["hot_combo"] = str(row.get(combo_col) or "—")
            out["hot_combo_sub"] = f"{int(row.get('attempts', 0))} at. • {float(row.get('pct', 0.0)):.0f}%"

    combo_rank = _combo_rank(combos)
    if not combo_rank.empty:
        row = combo_rank.iloc[0]
        out["best_combo"] = str(row.get(combo_col) or "—")
        out["best_combo_sub"] = f"{int(row.get('attempts', 0))} at. • {float(row.get('pct', 0.0)):.0f}%"
    return out


def dedupe_keep_order(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out_items: list[str] = []
    for it in items:
        txt = str(it or "").strip()
        if not txt or txt in seen:
            continue
        seen.add(txt)
        out_items.append(txt)
    return out_items
