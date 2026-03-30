from __future__ import annotations

import numpy as np
import pandas as pd

from vasist_split.live_ui_theme import semantic_state_text


def kpi_row_from_df(
    df_in: pd.DataFrame,
    *,
    team_name: str | None = None,
    attack_stats_fn,
    serve_stats_fn,
    receive_stats_fn,
    block_stats_fn,
) -> dict:
    d = df_in
    if d is None or d.empty:
        return {
            "att_kill_pct": 0.0,
            "att_n": 0,
            "srv_ace_pct": 0.0,
            "srv_n": 0,
            "rx_pos_pct": 0.0,
            "rx_n": 0,
            "rx_over": 0,
            "rx_err": 0,
            "blk_pt_pct": 0.0,
            "blk_n": 0,
        }

    if team_name and "team_name" in d.columns:
        d = d[d["team_name"] == team_name]

    apct, atot, apts, aerr = attack_stats_fn(d)
    spct, stot, sace, serr = serve_stats_fn(d)
    rpct, rtot, rpos, rerr, rover = receive_stats_fn(d)
    bpct, btot, bpts = block_stats_fn(d)

    return {
        "att_kill_pct": float(apct),
        "att_n": int(atot),
        "att_pts": int(apts),
        "att_err": int(aerr),
        "srv_ace_pct": float(spct),
        "srv_n": int(stot),
        "srv_ace": int(sace),
        "srv_err": int(serr),
        "rx_pos_pct": float(rpct),
        "rx_n": int(rtot),
        "rx_pos": int(rpos),
        "rx_err": int(rerr),
        "rx_over": int(rover),
        "blk_pt_pct": float(bpct),
        "blk_n": int(btot),
        "blk_pts": int(bpts),
    }


def momentum_last_points(
    df_in: pd.DataFrame,
    *,
    n: int = 10,
    df_json_cached_fn,
    exchange_view_cached_fn,
) -> pd.DataFrame:
    if df_in is None or df_in.empty:
        return pd.DataFrame(columns=["set", "score", "winner"])

    needed = ["setNumber", "exchange_id", "point", "score_home", "score_away"]
    for c in needed:
        if c not in df_in.columns:
            return pd.DataFrame(columns=["set", "score", "winner"])

    try:
        ex_json = df_json_cached_fn(df_in)
        exv = exchange_view_cached_fn(ex_json)
        if exv is None or exv.empty:
            return pd.DataFrame(columns=["set", "score", "winner"])

        x = exv.tail(int(max(1, n))).copy()
        sh = x.get("score_home")
        sa = x.get("score_away")
        x["score"] = sh.fillna("—").astype(str) + "–" + sa.fillna("—").astype(str)
        x["winner"] = x["point"].astype(str)
        return x[["setNumber", "score", "winner"]].rename(columns={"setNumber": "set"})
    except (TypeError, ValueError, KeyError, pd.errors.ParserError, AttributeError):
        return pd.DataFrame(columns=["set", "score", "winner"])


def rotation_order(cur: int | None) -> list[int]:
    base = [1, 2, 3, 4, 5, 6]
    if cur not in base:
        return base
    out = [cur]
    for step in range(1, 6):
        plus = ((cur - 1 + step) % 6) + 1
        minus = ((cur - 1 - step) % 6) + 1
        if plus not in out:
            out.append(plus)
        if len(out) >= 6:
            break
        if minus not in out:
            out.append(minus)
        if len(out) >= 6:
            break
    return out[:6]


def to_rot_map(x: pd.DataFrame | None, *, scalar_int, scalar_float) -> dict[int, dict[str, float | int]]:
    if x is None or x.empty:
        return {}
    t = x.copy()
    t["attempts"] = pd.to_numeric(t.get("attempts"), errors="coerce")
    t["wins"] = pd.to_numeric(t.get("wins"), errors="coerce")
    t = t.dropna(subset=["setterAt"])
    out: dict[int, dict[str, float | int]] = {}
    for _, rr in t.iterrows():
        r = scalar_int(rr.get("setterAt"), default=None)
        if r is None:
            continue
        att = scalar_float(rr.get("attempts"), default=0.0)
        win = scalar_float(rr.get("wins"), default=0.0)
        pct = (100.0 * win / att) if att > 0 else np.nan
        out[int(r)] = {"pct": pct, "n": int(round(att))}
    return out


def rotation_strength(r: int, so_map: dict, bp_map: dict, *, scalar_float) -> float:
    vals = []
    so_v = scalar_float(so_map.get(r, {}).get("pct"), default=np.nan)
    bp_v = scalar_float(bp_map.get(r, {}).get("pct"), default=np.nan)
    if np.isfinite(so_v):
        vals.append(so_v)
    if np.isfinite(bp_v):
        vals.append(bp_v)
    return float(np.mean(vals)) if vals else np.nan


def phase_window_summary(ev_in: pd.DataFrame | None, team_sym: str, n: int = 6) -> dict[str, int]:
    out = {"so_wins": 0, "so_total": 0, "bp_wins": 0, "bp_total": 0}
    if ev_in is None or ev_in.empty:
        return out
    x = ev_in.sort_values(["setNumber", "exchange_id"], kind="mergesort").tail(int(max(1, n))).copy()
    if x.empty:
        return out
    so = x[x["receiving_team"].astype(str) == str(team_sym)].copy()
    bp = x[x["serving_team"].astype(str) == str(team_sym)].copy()
    out["so_total"] = int(len(so))
    out["so_wins"] = int((so["point"].astype(str) == str(team_sym)).sum()) if not so.empty else 0
    out["bp_total"] = int(len(bp))
    out["bp_wins"] = int((bp["point"].astype(str) == str(team_sym)).sum()) if not bp.empty else 0
    return out


def current_run(mm_df: pd.DataFrame | None, team_sym: str) -> str:
    if mm_df is None or mm_df.empty or "winner" not in mm_df.columns:
        return "—"
    winners = mm_df["winner"].astype(str).tolist()
    if not winners:
        return "—"
    last = winners[-1]
    if last not in {"*", "a"}:
        return "—"
    run = 1
    for w in reversed(winners[:-1]):
        if str(w) == last:
            run += 1
        else:
            break
    sign = "+" if last == str(team_sym) else "−"
    return f"{sign}{run}"


def bench_hot_attacker(
    df_in: pd.DataFrame | None,
    team_name: str | None,
    *,
    scalar_int,
    scalar_float,
    player_ref_fn,
) -> dict[str, object] | None:
    if df_in is None or df_in.empty or not team_name:
        return None
    req = {"team_name", "skill", "effect", "player_fullname"}
    if not req.issubset(set(df_in.columns)):
        return None
    a = df_in[
        (df_in["team_name"].astype(str) == str(team_name))
        & (df_in["skill"].astype(str).str.upper() == "A")
    ].copy()
    if a.empty:
        return None
    if "player_number" not in a.columns:
        a["player_number"] = pd.NA
    grp = (
        a.groupby(["player_fullname", "player_number"], observed=True)["effect"]
        .agg(
            attempts="size",
            pts=lambda s: int((s.astype(str) == "#").sum()),
            err=lambda s: int((s.astype(str) == "=").sum()),
            blk=lambda s: int((s.astype(str) == "/").sum()),
        )
        .reset_index()
    )
    if grp.empty:
        return None
    grp["kill_pct"] = np.where(grp["attempts"] > 0, 100.0 * grp["pts"] / grp["attempts"], 0.0)
    grp["eff_pct"] = np.where(
        grp["attempts"] > 0,
        100.0 * (grp["pts"] - grp["err"] - grp["blk"]) / grp["attempts"],
        0.0,
    )
    grp = grp.sort_values(
        ["eff_pct", "kill_pct", "attempts", "pts"],
        ascending=[False, False, False, False],
        kind="mergesort",
    )
    rr = grp.iloc[0]
    return {
        "label": player_ref_fn(rr.get("player_number"), rr.get("player_fullname")),
        "attempts": scalar_int(rr.get("attempts"), default=0),
        "kill_pct": round(scalar_float(rr.get("kill_pct"), default=0.0), 1),
        "eff_pct": round(scalar_float(rr.get("eff_pct"), default=0.0), 1),
    }


def bench_metric_state(kind: str, value: float, n: int) -> str:
    if int(n) < 3:
        return "neutral"
    thresholds = {
        "att": (55.0, 40.0),
        "srv": (8.0, 4.0),
        "rx": (55.0, 40.0),
        "blk": (15.0, 8.0),
    }
    good, warn = thresholds.get(kind, (50.0, 35.0))
    if value >= good:
        return "good"
    if value >= warn:
        return "warn"
    return "bad"


def bench_delta_vs_total_text(curr: float, base: float, *, live_scope: bool) -> str:
    if not live_scope or not np.isfinite(base):
        return "TOTAL"
    delta = float(curr) - float(base)
    return f"Δ {delta:+.1f} pp vs TOTAL"


def build_bench_coach_call(
    *,
    rot_me,
    phase_txt: str,
    cur_so_pct: float,
    cur_so_n: int,
    cur_bp_pct: float,
    cur_bp_n: int,
    k: dict,
    phase_win: dict,
    hot_att: dict | None,
    fmt_pct_fn,
) -> tuple[str, str]:
    coach_parts: list[tuple[int, str]] = []
    if rot_me is not None and phase_txt == "SO" and cur_so_n >= 5:
        if np.isfinite(cur_so_pct) and cur_so_pct < 50:
            coach_parts.append((0, f"Uwaga P{rot_me}: SO {fmt_pct_fn(cur_so_pct)}"))
        elif np.isfinite(cur_so_pct) and cur_so_pct >= 65:
            coach_parts.append((2, f"Trzymaj P{rot_me}: SO {fmt_pct_fn(cur_so_pct)}"))
    if rot_me is not None and phase_txt == "BP" and cur_bp_n >= 5:
        if np.isfinite(cur_bp_pct) and cur_bp_pct < 25:
            coach_parts.append((0, f"Uwaga P{rot_me}: BP {fmt_pct_fn(cur_bp_pct)}"))
        elif np.isfinite(cur_bp_pct) and cur_bp_pct >= 40:
            coach_parts.append((2, f"Trzymaj P{rot_me}: BP {fmt_pct_fn(cur_bp_pct)}"))
    if int(k.get("rx_n", 0) or 0) >= 4 and float(k.get("rx_pos_pct", 0.0) or 0.0) < 40.0:
        coach_parts.append((0, "Uspokój przyjęcie"))
    if (
        int(k.get("srv_n", 0) or 0) >= 5
        and float(k.get("srv_ace_pct", 0.0) or 0.0) < 4.0
        and int(phase_win.get("bp_total", 0) or 0) >= 4
        and (100.0 * float(phase_win.get("bp_wins", 0) or 0.0) / float(phase_win.get("bp_total", 1) or 1.0)) < 25.0
    ):
        coach_parts.append((1, "BP nie pracuje - zdejmij ryzyko serwisu"))
    if hot_att is not None and int(hot_att.get("attempts", 0) or 0) >= 3:
        if float(hot_att.get("eff_pct", 0.0) or 0.0) >= 35.0:
            coach_parts.append((2, f"Graj {hot_att.get('label', '—')}"))
        elif float(hot_att.get("kill_pct", 0.0) or 0.0) >= 50.0:
            coach_parts.append((2, f"Szukaj {hot_att.get('label', '—')}"))
    if not coach_parts:
        coach_parts = [(2, "Bez alarmu - trzymaj bieżący układ.")]
    coach_parts = sorted(coach_parts, key=lambda x: x[0])[:3]
    coach_call = " • ".join(txt for _, txt in coach_parts)
    coach_level = "good" if coach_parts[0][0] >= 2 else ("warn" if coach_parts[0][0] == 1 else "bad")
    return coach_call, coach_level


def build_bench_kpi_cards(
    *,
    k: dict,
    k_total: dict,
    scope_is_live: bool,
    compact: bool = False,
) -> list[dict]:
    def _kpi_sub(kind: str, curr: dict, total: dict) -> str:
        if kind == "att":
            val = float(curr.get("att_kill_pct", 0.0) or 0.0)
            n = int(curr.get("att_n", 0) or 0)
            state = bench_metric_state("att", val, n)
            delta_txt = bench_delta_vs_total_text(val, float(total.get("att_kill_pct", 0.0) or 0.0), live_scope=scope_is_live)
            if compact:
                return f"{int(curr.get('att_pts',0) or 0)}/{n} • {semantic_state_text(state)}"
            return f"{int(curr.get('att_pts',0) or 0)}/{n} • bł. {int(curr.get('att_err',0) or 0)} • {semantic_state_text(state)} • {delta_txt}"
        if kind == "srv":
            val = float(curr.get("srv_ace_pct", 0.0) or 0.0)
            n = int(curr.get("srv_n", 0) or 0)
            state = bench_metric_state("srv", val, n)
            delta_txt = bench_delta_vs_total_text(val, float(total.get("srv_ace_pct", 0.0) or 0.0), live_scope=scope_is_live)
            if compact:
                return f"asy {int(curr.get('srv_ace',0) or 0)} • {semantic_state_text(state)}"
            return f"asy {int(curr.get('srv_ace',0) or 0)} • bł. {int(curr.get('srv_err',0) or 0)} • {semantic_state_text(state)} • {delta_txt}"
        if kind == "rx":
            val = float(curr.get("rx_pos_pct", 0.0) or 0.0)
            n = int(curr.get("rx_n", 0) or 0)
            state = bench_metric_state("rx", val, n)
            delta_txt = bench_delta_vs_total_text(val, float(total.get("rx_pos_pct", 0.0) or 0.0), live_scope=scope_is_live)
            if compact:
                return f"{int(curr.get('rx_pos',0) or 0)}/{n} +/# • {semantic_state_text(state)}"
            return f"{int(curr.get('rx_pos',0) or 0)}/{n} +/# • / {int(curr.get('rx_over',0) or 0)} • {semantic_state_text(state)} • {delta_txt}"
        val = float(curr.get("blk_pt_pct", 0.0) or 0.0)
        n = int(curr.get("blk_n", 0) or 0)
        state = bench_metric_state("blk", val, n)
        delta_txt = bench_delta_vs_total_text(val, float(total.get("blk_pt_pct", 0.0) or 0.0), live_scope=scope_is_live)
        if compact:
            return f"pkt {int(curr.get('blk_pts',0) or 0)} • {semantic_state_text(state)}"
        return f"pkt {int(curr.get('blk_pts',0) or 0)} • n={n} • {semantic_state_text(state)} • {delta_txt}"

    return [
        {
            "label": "Atak",
            "value": float(k.get("att_kill_pct", 0.0) or 0.0),
            "suffix": "%",
            "decimals": 1,
            "subtext": _kpi_sub("att", k, k_total),
            "key": "bench_att_kpi",
        },
        {
            "label": "Zagrywka",
            "value": float(k.get("srv_ace_pct", 0.0) or 0.0),
            "suffix": "%",
            "decimals": 1,
            "subtext": _kpi_sub("srv", k, k_total),
            "key": "bench_srv_kpi",
        },
        {
            "label": "Przyjęcie",
            "value": float(k.get("rx_pos_pct", 0.0) or 0.0),
            "suffix": "%",
            "decimals": 1,
            "subtext": _kpi_sub("rx", k, k_total),
            "key": "bench_rx_kpi",
        },
        {
            "label": "Blok",
            "value": float(k.get("blk_pt_pct", 0.0) or 0.0),
            "suffix": "%",
            "decimals": 1,
            "subtext": _kpi_sub("blk", k, k_total),
            "key": "bench_blk_kpi",
        },
    ]
