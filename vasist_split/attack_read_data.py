from __future__ import annotations

import re

import numpy as np
import pandas as pd

from vasist_split.exchange_data import build_exchange_context_first_so_attack, team_symbol_from_name
from vasist_split.live_config import ATTACK_READ_THRESHOLDS
from vasist_split.setter_base_data import (
    map_target_attacker_letter,
    parse_setter_base_signature_text,
    setter_base_token,
)


def top_command_attack_read_snapshot(
    plays_df: pd.DataFrame,
    *,
    attack_team: str,
    attack_sym: object,
    context_kind: str,
    build_events_df_fn,
) -> dict:
    out = {
        "value": "—",
        "sub": "",
        "attempts": 0,
        "top_base": "",
        "top_base_pct": np.nan,
        "top_target": "",
        "top_target_pct": np.nan,
        "hint": "",
    }
    if plays_df is None or getattr(plays_df, "empty", True):
        return out
    if not attack_team or "skill" not in plays_df.columns:
        return out

    d = plays_df.copy()
    attack_team_txt = str(attack_team or "").strip()
    attack_sym_txt = str(attack_sym or "").strip()
    mapped_attack_sym = team_symbol_from_name(d, attack_team_txt)
    if mapped_attack_sym in {"*", "a"}:
        attack_sym_txt = mapped_attack_sym
    if attack_sym_txt not in {"*", "a"}:
        return out

    try:
        so_ctx = build_exchange_context_first_so_attack(d, build_events_df_fn=build_events_df_fn)
    except (KeyError, TypeError, ValueError):
        so_ctx = pd.DataFrame()
    if so_ctx is None or so_ctx.empty:
        return out

    so_ctx = so_ctx[so_ctx["so_team"].astype(str) == str(attack_sym_txt)].copy()
    if so_ctx.empty:
        return out
    if "rx_effect" in so_ctx.columns:
        so_ctx = so_ctx[so_ctx["rx_effect"].astype(str).isin(["#", "+"])].copy()
    if so_ctx.empty:
        return out

    a_src = d[d["skill"].astype(str).str.upper() == "A"].copy()
    if a_src.empty:
        return out
    a_src["play_in_exchange"] = pd.to_numeric(a_src.get("play_in_exchange"), errors="coerce")
    a_src["_team_sym"] = a_src.get("team").astype(str).str.strip()
    a_src = a_src.dropna(subset=["exchange_id", "play_in_exchange"]).copy()

    so_ctx["so_attack_idx"] = pd.to_numeric(so_ctx.get("so_attack_idx"), errors="coerce")
    a = so_ctx.merge(
        a_src,
        left_on=["exchange_id", "so_team", "so_attack_idx"],
        right_on=["exchange_id", "_team_sym", "play_in_exchange"],
        how="inner",
    )
    if a.empty:
        return out
    a = a.sort_values(
        [c for c in ["setNumber_x", "exchange_id", "play_in_exchange"] if c in a.columns],
        kind="mergesort",
    )
    dedupe_cols = [c for c in ["setNumber_x", "exchange_id", "so_team", "so_attack_idx"] if c in a.columns]
    if dedupe_cols:
        a = a.drop_duplicates(subset=dedupe_cols, keep="first").copy()

    rot_pref = "home_setterAt" if attack_sym_txt == "*" else "away_setterAt"
    rot_alt = "away_setterAt" if rot_pref == "home_setterAt" else "home_setterAt"
    rot_need = [2, 3, 4] if str(context_kind) == "setter_block" else [1, 6, 5]

    def _filter_by_rot(df_like: pd.DataFrame, rot_col_name: str) -> pd.DataFrame:
        if rot_col_name not in df_like.columns:
            return pd.DataFrame()
        tmp = df_like.copy()
        tmp["_rot"] = pd.to_numeric(tmp.get(rot_col_name), errors="coerce")
        return tmp[tmp["_rot"].isin(rot_need)].copy()

    a_rot = _filter_by_rot(a, rot_pref)
    if a_rot.empty:
        a_rot = _filter_by_rot(a, rot_alt)
    a = a_rot
    if a.empty:
        return out
    if dedupe_cols:
        a = a.drop_duplicates(subset=dedupe_cols, keep="first").copy()
    if a.empty:
        return out

    e = d[
        (d["skill"].astype(str).str.upper() == "E")
        & (d["team"].astype(str).str.strip() == str(attack_sym_txt))
    ].copy()
    if not e.empty:
        e["_pi"] = pd.to_numeric(e.get("play_in_exchange"), errors="coerce")

    def _clean_txt(v: object) -> str:
        try:
            if pd.isna(v):
                return ""
        except (TypeError, ValueError):
            pass
        s = str(v or "").strip()
        return "" if s.upper() in {"", "NAN", "NONE", "<NA>"} else s

    def _row_base_token(row_like) -> str | None:
        if row_like is None:
            return None
        for c in ["combination", "code", "custom", "_combo_raw"]:
            raw = _clean_txt(row_like.get(c))
            if not raw:
                continue
            tok = setter_base_token(raw)
            if tok in {"K1", "K7", "K2", "KE"}:
                return tok
            m = re.search(r"(K1|K7|K2|KE)", raw.upper())
            tok = m.group(1) if m else None
            if tok in {"K1", "K7", "K2", "KE"}:
                return tok
        return None

    def _row_target_token(row_like) -> str | None:
        if row_like is None:
            return None
        for c in ["targetAttacker", "play_phase"]:
            raw = _clean_txt(row_like.get(c))
            if not raw:
                continue
            tok = map_target_attacker_letter(raw)
            if tok in {"F", "B", "C", "P", "S"}:
                return tok
        for c in ["combination", "code", "custom", "_combo_raw"]:
            raw = _clean_txt(row_like.get(c))
            if not raw:
                continue
            _, typ, _, _ = parse_setter_base_signature_text(raw)
            if typ in {"F", "B", "C", "P", "S"}:
                return typ
        return None

    base_vals: list[object] = []
    target_vals: list[object] = []
    for _, arow in a.iterrows():
        ex_id = arow.get("exchange_id")
        pi = pd.to_numeric(arow.get("play_in_exchange"), errors="coerce")
        g = pd.DataFrame()
        if not e.empty:
            g = e[e["exchange_id"].astype(str) == str(ex_id)].copy()
            if not g.empty and pd.notna(pi):
                g = g[pd.to_numeric(g["_pi"], errors="coerce") <= float(pi)].copy()
        srow = g.iloc[-1] if not g.empty else None
        proxy = {
            "combination": srow.get("combination") if srow is not None else arow.get("combination"),
            "code": srow.get("code") if srow is not None else arow.get("code"),
            "custom": srow.get("custom") if srow is not None else arow.get("custom"),
            "targetAttacker": srow.get("targetAttacker") if srow is not None else arow.get("targetAttacker"),
            "play_phase": srow.get("play_phase") if srow is not None else arow.get("play_phase"),
            "_combo_raw": srow.get("_combo_raw") if srow is not None else arow.get("_combo_raw"),
        }
        base_vals.append(_row_base_token(proxy))
        target_vals.append(_row_target_token(proxy))

    base_s = pd.Series(base_vals).dropna().astype(str)
    target_s = pd.Series(target_vals).dropna().astype(str)
    base_vc = base_s.value_counts()
    target_vc = target_s.value_counts()
    attempts = int(a["exchange_id"].astype(str).nunique()) if "exchange_id" in a.columns else int(len(a))
    out["attempts"] = attempts
    if attempts <= 0:
        return out

    def _fmt_dist(vc: pd.Series, *, top_n: int = 2) -> tuple[str, str, float]:
        if vc is None or vc.empty:
            return "—", "", np.nan
        total_local = int(vc.sum())
        top_label = str(vc.index[0])
        top_pct = round(100.0 * float(vc.iloc[0]) / max(total_local, 1), 1)
        bits = [
            f"{str(lbl)} {round(100.0 * float(cnt) / max(total_local, 1), 1):.0f}%"
            for lbl, cnt in vc.head(int(max(1, top_n))).items()
        ]
        return " | ".join(bits), top_label, top_pct

    base_txt, top_base, top_base_pct = _fmt_dist(base_vc, top_n=2)
    target_txt, top_target, top_target_pct = _fmt_dist(target_vc, top_n=3)

    b_share = (
        round(100.0 * float(target_vc.get("B", 0)) / max(int(target_vc.sum()), 1), 1)
        if target_vc is not None and not target_vc.empty
        else np.nan
    )
    if (
        np.isfinite(b_share)
        and attempts >= int(ATTACK_READ_THRESHOLDS["min_attempts_for_hint"])
        and b_share <= float(ATTACK_READ_THRESHOLDS["avoid_opp_share_pct"])
    ):
        hint = "avoid OPP"
    elif (
        top_target == "B"
        and np.isfinite(top_target_pct)
        and top_target_pct >= float(ATTACK_READ_THRESHOLDS["opp_active_target_pct"])
    ):
        hint = "OPP active"
    elif (
        top_target == "C"
        and np.isfinite(top_target_pct)
        and top_target_pct >= float(ATTACK_READ_THRESHOLDS["mb_first_target_pct"])
    ):
        hint = "MB first"
    elif (
        top_target == "P"
        and np.isfinite(top_target_pct)
        and top_target_pct >= float(ATTACK_READ_THRESHOLDS["pipe_live_target_pct"])
    ):
        hint = "Pipe live"
    elif (
        top_target == "F"
        and np.isfinite(top_target_pct)
        and top_target_pct >= float(ATTACK_READ_THRESHOLDS["f_live_target_pct"])
    ):
        hint = "F live"
    else:
        hint = "balanced"

    out["value"] = f"{top_base or '—'} → {top_target or '—'}"
    sub_bits = []
    if hint:
        sub_bits.append(hint)
    if base_txt != "—":
        sub_bits.append(base_txt)
    if target_txt != "—":
        sub_bits.append(target_txt)
    sub_bits.append(f"n={attempts}")
    out["sub"] = " • ".join(sub_bits)
    out["top_base"] = top_base or ""
    out["top_base_pct"] = top_base_pct
    out["top_target"] = top_target or ""
    out["top_target_pct"] = top_target_pct
    out["hint"] = hint
    return out
