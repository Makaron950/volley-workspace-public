from __future__ import annotations

import re

import numpy as np
import pandas as pd

from vasist_split.player_utils import normalize_player_number, norm_lookup_token


def scalar_float(v, default=np.nan):
    try:
        if pd.isna(v):
            return float(default)
    except (TypeError, ValueError):
        pass
    try:
        x = pd.to_numeric(v, errors="coerce")
        return float(x) if pd.notna(x) else float(default)
    except (TypeError, ValueError):
        return float(default)


def parse_int_token_set(
    raw: object,
    *,
    min_v: int,
    max_v: int,
    all_words: set[str] | None = None,
) -> set[int]:
    all_words = all_words or {"all", "any", "*", "wszystkie", "całość", "calosc"}
    try:
        if pd.isna(raw):
            return set()
    except (TypeError, ValueError):
        pass
    s = str(raw).strip().lower()
    if not s:
        return set()
    toks = [t.strip() for t in re.split(r"[,;|/ ]+", s) if t.strip()]
    out: set[int] = set()
    for t in toks:
        if t in all_words:
            return set(range(int(min_v), int(max_v) + 1))
        nums = re.findall(r"\d+", t)
        for n_txt in nums:
            try:
                n = int(n_txt)
            except (TypeError, ValueError):
                continue
            if int(min_v) <= n <= int(max_v):
                out.add(int(n))
    return out


def parse_zone_set(raw: object) -> set[str]:
    z = parse_int_token_set(raw, min_v=1, max_v=9)
    return {str(int(v)) for v in z}


def parse_rotation_set(raw: object) -> set[int]:
    z = parse_int_token_set(raw, min_v=1, max_v=6)
    return z or {1, 2, 3, 4, 5, 6}


def zone_token(raw: object) -> str:
    try:
        v = pd.to_numeric(raw, errors="coerce")
        if pd.notna(v):
            iv = int(v)
            if 1 <= iv <= 9:
                return str(iv)
    except (TypeError, ValueError):
        pass
    s = str(raw).strip()
    if s.isdigit():
        iv = int(s)
        if 1 <= iv <= 9:
            return str(iv)
    return "?"


def serve_plan_template_from_snapshot(snap_df: pd.DataFrame) -> pd.DataFrame:
    cols = ["Nr", "Zawodnik", "Plan stref", "Rotacje", "Min zgodność %", "Uwagi"]
    if snap_df is None or getattr(snap_df, "empty", True):
        return pd.DataFrame(columns=cols)

    d = snap_df.copy()
    for c in ["server_no", "server_player", "target_zone"]:
        if c not in d.columns:
            d[c] = pd.NA
    d["server_no_norm"] = d["server_no"].map(normalize_player_number).fillna("")
    d["target_zone_norm"] = d["target_zone"].map(zone_token)

    grp = (
        d.groupby(["server_no_norm", "server_player"], observed=True)
        .agg(
            attempts=("exchange_id", "count"),
            top_zone=("target_zone_norm", lambda s: s[s != "?"].mode().iloc[0] if (s != "?").any() else ""),
        )
        .reset_index()
        .sort_values(["attempts", "server_player"], ascending=[False, True], kind="mergesort")
    )
    if grp.empty:
        return pd.DataFrame(columns=cols)

    out = grp.rename(
        columns={
            "server_no_norm": "Nr",
            "server_player": "Zawodnik",
            "top_zone": "Plan stref",
        }
    )[["Nr", "Zawodnik", "Plan stref"]].copy()
    out["Nr"] = out["Nr"].fillna("").astype(str)
    out["Plan stref"] = out["Plan stref"].fillna("").astype(str)
    out["Rotacje"] = "all"
    out["Min zgodność %"] = 65
    out["Uwagi"] = ""
    return out[cols]


def apply_serve_plan_to_snapshot(snap_df: pd.DataFrame, plan_df: pd.DataFrame) -> pd.DataFrame:
    if snap_df is None or getattr(snap_df, "empty", True):
        return pd.DataFrame()

    s = snap_df.copy()
    for c in ["server_no", "server_player", "target_zone", "receiver_setterAt", "rx_effect", "point_for_server"]:
        if c not in s.columns:
            s[c] = pd.NA

    s["_nr_key"] = s["server_no"].map(normalize_player_number).fillna("")
    s["_name_key"] = s["server_player"].map(norm_lookup_token)
    s["_target_zone_norm"] = s["target_zone"].map(zone_token)

    cols_req = ["Nr", "Zawodnik", "Plan stref", "Rotacje", "Min zgodność %", "Uwagi"]
    if plan_df is None or getattr(plan_df, "empty", True):
        p = pd.DataFrame(columns=cols_req)
    else:
        p = plan_df.copy()
    p.columns = [str(c) for c in p.columns]
    for c in cols_req:
        if c not in p.columns:
            p[c] = pd.NA
    p = p[cols_req].copy().reset_index(drop=True)

    p["_nr_key"] = p["Nr"].map(normalize_player_number).fillna("")
    p["_name_key"] = p["Zawodnik"].map(norm_lookup_token)
    p["_plan_zones_set"] = p["Plan stref"].map(parse_zone_set)
    p["_plan_rots_set"] = p["Rotacje"].map(parse_rotation_set)
    p["_warn_pct"] = pd.to_numeric(p["Min zgodność %"], errors="coerce").fillna(65.0)

    by_nr: dict[str, int] = {}
    by_name: dict[str, int] = {}
    for i, r in p.iterrows():
        nr_key = str(r.get("_nr_key") or "").strip()
        nm_key = str(r.get("_name_key") or "").strip()
        if nr_key and nr_key not in by_nr:
            by_nr[nr_key] = int(i)
        if nm_key and nm_key not in by_name:
            by_name[nm_key] = int(i)

    plan_idx: list[object] = []
    plan_zones_txt: list[object] = []
    plan_warn_pct: list[float] = []
    plan_rots_txt: list[object] = []
    in_plan_zone: list[object] = []
    in_plan_rotation: list[object] = []
    in_plan_zone_scoped: list[object] = []
    plan_found: list[int] = []

    rx_bad_set = {"-", "/", "=", "brak r"}
    s["rx_bad"] = (
        s["rx_effect"]
        .astype(str)
        .str.strip()
        .str.lower()
        .isin(rx_bad_set)
        .astype(int)
    )

    for nr_key, nm_key, tz, rot_raw in zip(
        s["_nr_key"], s["_name_key"], s["_target_zone_norm"], s["receiver_setterAt"]
    ):
        nr_key = str(nr_key or "").strip()
        nm_key = str(nm_key or "").strip()
        idx = by_nr.get(nr_key)
        if idx is None:
            idx = by_name.get(nm_key)

        if idx is None:
            plan_idx.append(pd.NA)
            plan_zones_txt.append(pd.NA)
            plan_warn_pct.append(np.nan)
            plan_rots_txt.append(pd.NA)
            in_plan_zone.append(pd.NA)
            in_plan_rotation.append(pd.NA)
            in_plan_zone_scoped.append(pd.NA)
            plan_found.append(0)
            continue

        rr = p.iloc[int(idx)]
        zones = rr.get("_plan_zones_set")
        rots = rr.get("_plan_rots_set")
        zones_txt = str(rr.get("Plan stref") or "").strip()
        rots_txt = str(rr.get("Rotacje") or "").strip()
        warn_v = scalar_float(rr.get("_warn_pct"), default=np.nan)

        plan_idx.append(int(idx))
        plan_zones_txt.append(zones_txt if zones_txt else pd.NA)
        plan_warn_pct.append(warn_v if np.isfinite(warn_v) else np.nan)
        plan_rots_txt.append(rots_txt if rots_txt else "all")
        plan_found.append(1)

        if isinstance(zones, set) and len(zones) > 0:
            in_zone = int(str(tz) in zones)
        else:
            in_zone = pd.NA

        rot_num = pd.to_numeric(rot_raw, errors="coerce")
        if isinstance(rots, set) and len(rots) > 0 and pd.notna(rot_num):
            in_rot = int(int(rot_num) in rots)
        elif isinstance(rots, set) and len(rots) > 0 and pd.isna(rot_num):
            in_rot = pd.NA
        else:
            in_rot = 1

        in_plan_zone.append(in_zone)
        in_plan_rotation.append(in_rot)
        if pd.isna(in_zone) or pd.isna(in_rot):
            in_plan_zone_scoped.append(pd.NA)
        elif int(in_rot) == 1:
            in_plan_zone_scoped.append(int(in_zone))
        else:
            in_plan_zone_scoped.append(pd.NA)

    s["plan_idx"] = plan_idx
    s["plan_found"] = pd.to_numeric(pd.Series(plan_found), errors="coerce").fillna(0).astype(int)
    s["plan_zones"] = plan_zones_txt
    s["plan_rots"] = plan_rots_txt
    s["plan_warn_pct"] = pd.to_numeric(pd.Series(plan_warn_pct), errors="coerce")
    s["in_plan_zone"] = in_plan_zone
    s["in_plan_rotation"] = in_plan_rotation
    s["in_plan_zone_scoped"] = in_plan_zone_scoped
    return s


def serve_pattern_drift_table(snap_plan: pd.DataFrame, *, min_n: int = 2) -> pd.DataFrame:
    cols = [
        "Nr",
        "Zagrywający",
        "Plan stref",
        "Próby",
        "Próby (rot)",
        "Zgodność %",
        "Odchylenie %",
        "Δ vs próg (pp)",
        "Top strefa",
        "Top strefa %",
        "Rec. słabe %",
        "Pkt serwującego %",
        "Status",
    ]
    if snap_plan is None or getattr(snap_plan, "empty", True):
        return pd.DataFrame(columns=cols)

    d = snap_plan.copy()
    d = d[d["plan_found"] == 1].copy() if "plan_found" in d.columns else pd.DataFrame()
    if d.empty:
        return pd.DataFrame(columns=cols)
    d["server_no"] = d["server_no"].map(normalize_player_number).fillna("")
    d["server_player"] = d["server_player"].astype(str).replace({"": "—"})

    out_rows: list[dict] = []
    gcols = ["server_no", "server_player", "plan_zones", "plan_warn_pct"]
    for _, g in d.groupby(gcols, observed=True):
        attempts = int(len(g))
        scoped = pd.to_numeric(g["in_plan_zone_scoped"], errors="coerce")
        attempts_scoped = int(scoped.notna().sum())
        if attempts_scoped < int(min_n):
            continue
        in_plan = int((scoped == 1).sum())
        adherence = float(round(100.0 * in_plan / max(attempts_scoped, 1), 1))
        drift = float(round(100.0 - adherence, 1))

        warn_v = scalar_float(g["plan_warn_pct"].iloc[0], default=np.nan)
        delta_warn = float(round(adherence - warn_v, 1)) if np.isfinite(warn_v) else np.nan

        tz = g["target_zone"].map(zone_token)
        if tz.empty:
            top_zone = "?"
            top_share = 0.0
        else:
            vc = tz.value_counts(dropna=False)
            top_zone = str(vc.index[0]) if len(vc) else "?"
            top_share = float(round(100.0 * float(vc.iloc[0]) / max(len(tz), 1), 1))

        rx_bad_pct = float(
            round(100.0 * pd.to_numeric(g.get("rx_bad"), errors="coerce").fillna(0).mean(), 1)
        )
        srv_point_pct = float(
            round(100.0 * pd.to_numeric(g.get("point_for_server"), errors="coerce").fillna(0).mean(), 1)
        )

        if np.isfinite(delta_warn) and delta_warn >= 0:
            status = "OK"
        elif np.isfinite(delta_warn) and delta_warn >= -10:
            status = "UWAGA"
        elif np.isfinite(delta_warn):
            status = "ALERT"
        else:
            status = "BRAK PROGU"

        out_rows.append(
            {
                "Nr": normalize_player_number(g["server_no"].iloc[0]) or "—",
                "Zagrywający": g["server_player"].iloc[0],
                "Plan stref": g["plan_zones"].iloc[0],
                "Próby": attempts,
                "Próby (rot)": attempts_scoped,
                "Zgodność %": adherence,
                "Odchylenie %": drift,
                "Δ vs próg (pp)": delta_warn,
                "Top strefa": top_zone,
                "Top strefa %": top_share,
                "Rec. słabe %": rx_bad_pct,
                "Pkt serwującego %": srv_point_pct,
                "Status": status,
            }
        )

    out = pd.DataFrame(out_rows, columns=cols)
    if out.empty:
        return out
    out = out.sort_values(
        ["Δ vs próg (pp)", "Próby (rot)", "Próby"],
        ascending=[True, False, False],
        kind="mergesort",
    ).reset_index(drop=True)
    return out


def serve_rotation_mismatch_table(snap_plan: pd.DataFrame, *, min_n: int = 3) -> pd.DataFrame:
    cols = [
        "Rotacja Rec.",
        "Próby",
        "Zgodność %",
        "Δ vs całość (pp)",
        "Rec. słabe %",
        "Pkt serwującego %",
        "Status",
    ]
    if snap_plan is None or getattr(snap_plan, "empty", True):
        return pd.DataFrame(columns=cols)

    d = snap_plan.copy()
    d = d[d["plan_found"] == 1].copy() if "plan_found" in d.columns else pd.DataFrame()
    if d.empty:
        return pd.DataFrame(columns=cols)

    d["_rot"] = pd.to_numeric(d["receiver_setterAt"], errors="coerce")
    d = d[d["_rot"].between(1, 6, inclusive="both")].copy()
    d["_ok"] = pd.to_numeric(d["in_plan_zone_scoped"], errors="coerce")
    d = d[d["_ok"].notna()].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    overall = float(round(100.0 * (d["_ok"] == 1).mean(), 1))

    rows: list[dict] = []
    for rot, g in d.groupby("_rot", observed=True):
        attempts = int(len(g))
        if attempts < int(min_n):
            continue
        adherence = float(round(100.0 * (pd.to_numeric(g["_ok"], errors="coerce") == 1).mean(), 1))
        delta = float(round(adherence - overall, 1))
        rx_bad_pct = float(
            round(100.0 * pd.to_numeric(g.get("rx_bad"), errors="coerce").fillna(0).mean(), 1)
        )
        srv_point_pct = float(
            round(100.0 * pd.to_numeric(g.get("point_for_server"), errors="coerce").fillna(0).mean(), 1)
        )

        if delta >= -5:
            status = "OK"
        elif delta >= -12:
            status = "UWAGA"
        else:
            status = "ALERT"

        rows.append(
            {
                "Rotacja Rec.": int(rot),
                "Próby": attempts,
                "Zgodność %": adherence,
                "Δ vs całość (pp)": delta,
                "Rec. słabe %": rx_bad_pct,
                "Pkt serwującego %": srv_point_pct,
                "Status": status,
            }
        )

    out = pd.DataFrame(rows, columns=cols)
    if out.empty:
        return out
    out = out.sort_values(
        ["Δ vs całość (pp)", "Próby"],
        ascending=[True, False],
        kind="mergesort",
    ).reset_index(drop=True)
    return out
