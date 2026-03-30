from __future__ import annotations

import numpy as np
import pandas as pd

import vasist_split.live_config as _live_config


PLAN_REALITY_THRESHOLDS = getattr(
    _live_config,
    "PLAN_REALITY_THRESHOLDS",
    {
        "good_adherence_pct": 65.0,
        "warn_adherence_pct": 50.0,
        "good_weak_rx_pct": 40.0,
        "warn_weak_rx_pct": 55.0,
        "warn_rotation_delta_pp": -5.0,
        "bad_rotation_delta_pp": -12.0,
        "warn_drift_delta_pp": 0.0,
        "bad_drift_delta_pp": -10.0,
        "min_scoped_attempts": 4,
    },
)
TOP_BAR_THRESHOLDS = getattr(
    _live_config,
    "TOP_BAR_THRESHOLDS",
    {
        "attack_read_base_warn_pct": 55.0,
        "attack_read_target_warn_pct": 45.0,
    },
)


TIMEOUT_SKILLS = {"TO", "T", "TIMEOUT", "SUB", "SUBSTITUTION"}


def _safe_float(value, default=np.nan) -> float:
    try:
        if pd.isna(value):
            return float(default)
    except (TypeError, ValueError):
        pass
    try:
        x = pd.to_numeric(value, errors="coerce")
        return float(x) if pd.notna(x) else float(default)
    except (TypeError, ValueError):
        return float(default)


def _safe_int(value, default=0) -> int:
    try:
        if pd.isna(value):
            return int(default)
    except (TypeError, ValueError):
        pass
    try:
        x = pd.to_numeric(value, errors="coerce")
        return int(float(x)) if pd.notna(x) else int(default)
    except (TypeError, ValueError):
        return int(default)


def _dedupe_keep_order(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        txt = str(item or "").strip()
        if not txt or txt in seen:
            continue
        seen.add(txt)
        out.append(txt)
    return out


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


def _scope_label(df: pd.DataFrame) -> str:
    if df is None or getattr(df, "empty", True) or "setNumber" not in df.columns:
        return ""
    sets = sorted(
        [
            int(v)
            for v in pd.to_numeric(df["setNumber"], errors="coerce").dropna().astype(int).unique().tolist()
        ]
    )
    if not sets:
        return ""
    if len(sets) == 1:
        return f"Set {sets[0]}"
    if sets == list(range(min(sets), max(sets) + 1)):
        return f"Sety {min(sets)}-{max(sets)}"
    return "Sety " + ", ".join([str(v) for v in sets])


def _team_choice(teams: list[str], focus_team: str | None, aluron_name: str) -> tuple[str, str]:
    if not teams:
        return "", ""
    focus_pref = str(focus_team or "").strip()
    if focus_pref not in teams:
        focus_pref = aluron_name if aluron_name in teams else teams[0]
    opp_team = next((t for t in teams if t != focus_pref), "")
    return focus_pref, opp_team


def _adherence_state(adherence_pct: float, scoped_attempts: int) -> str:
    if not np.isfinite(adherence_pct) or int(scoped_attempts) < int(PLAN_REALITY_THRESHOLDS["min_scoped_attempts"]):
        return "neutral"
    if adherence_pct >= float(PLAN_REALITY_THRESHOLDS["good_adherence_pct"]):
        return "good"
    if adherence_pct >= float(PLAN_REALITY_THRESHOLDS["warn_adherence_pct"]):
        return "warn"
    return "bad"


def _weak_rx_state(pos_pct: float, attempts: int) -> str:
    if not np.isfinite(pos_pct) or int(attempts) <= 0:
        return "neutral"
    if pos_pct <= float(PLAN_REALITY_THRESHOLDS["good_weak_rx_pct"]):
        return "good"
    if pos_pct <= float(PLAN_REALITY_THRESHOLDS["warn_weak_rx_pct"]):
        return "warn"
    return "bad"


def _delta_state(delta_pp: float) -> str:
    if not np.isfinite(delta_pp):
        return "neutral"
    if delta_pp <= float(PLAN_REALITY_THRESHOLDS["bad_rotation_delta_pp"]):
        return "bad"
    if delta_pp <= float(PLAN_REALITY_THRESHOLDS["warn_rotation_delta_pp"]):
        return "warn"
    return "good"


def _drift_state(delta_pp: float) -> str:
    if not np.isfinite(delta_pp):
        return "neutral"
    if delta_pp <= float(PLAN_REALITY_THRESHOLDS["bad_drift_delta_pp"]):
        return "bad"
    if delta_pp < float(PLAN_REALITY_THRESHOLDS["warn_drift_delta_pp"]):
        return "warn"
    return "good"


def _attack_read_state(attempts: int, top_base_pct: float, top_target_pct: float) -> str:
    if int(attempts) <= 0:
        return "neutral"
    if (
        np.isfinite(top_base_pct)
        and top_base_pct >= float(TOP_BAR_THRESHOLDS["attack_read_base_warn_pct"])
    ) or (
        np.isfinite(top_target_pct)
        and top_target_pct >= float(TOP_BAR_THRESHOLDS["attack_read_target_warn_pct"])
    ):
        return "warn"
    return "neutral"


def build_plan_reality_seed(
    plays_df: pd.DataFrame,
    *,
    focus_team: str | None,
    set_filter: list[int] | None,
    aluron_name: str,
    serve_vs_receive_snapshot_fn,
    top_command_bar_snapshot_fn,
    serve_plan_template_fn,
) -> dict:
    out = {
        "plays_df": pd.DataFrame(),
        "teams": [],
        "focus_team": "",
        "opp_team": "",
        "scope_label": "",
        "serve_snapshot": pd.DataFrame(),
        "plan_template": pd.DataFrame(columns=["Nr", "Zawodnik", "Plan stref", "Rotacje", "Min zgodność %", "Uwagi"]),
        "topbar_snapshot": {},
    }
    if plays_df is None or getattr(plays_df, "empty", True):
        return out

    d = plays_df.copy()
    if set_filter and "setNumber" in d.columns:
        try:
            d = d[d["setNumber"].isin(set_filter)].copy()
        except (TypeError, ValueError, KeyError):
            pass
    if d.empty:
        return out

    try:
        if "skill" in d.columns:
            d = d[
                ~d["skill"].astype(str).str.upper().isin(TIMEOUT_SKILLS)
            ].copy()
    except (AttributeError, KeyError, TypeError, ValueError):
        pass
    if d.empty:
        return out

    teams = _strip_team_list(d)
    focus_pick, opp_team = _team_choice(teams, focus_team, aluron_name)
    if not focus_pick:
        return out

    try:
        serve_snapshot = serve_vs_receive_snapshot_fn(d, focus_pick, set_filter=None)
    except (TypeError, ValueError, KeyError, pd.errors.ParserError):
        serve_snapshot = pd.DataFrame()
    try:
        topbar_snapshot = top_command_bar_snapshot_fn(d, focus_team=focus_pick)
    except (TypeError, ValueError, KeyError, pd.errors.ParserError):
        topbar_snapshot = {}
    try:
        plan_template = serve_plan_template_fn(serve_snapshot)
    except (TypeError, ValueError, KeyError, pd.errors.ParserError):
        plan_template = pd.DataFrame(columns=["Nr", "Zawodnik", "Plan stref", "Rotacje", "Min zgodność %", "Uwagi"])

    out.update(
        {
            "plays_df": d,
            "teams": teams,
            "focus_team": focus_pick,
            "opp_team": opp_team,
            "scope_label": _scope_label(d),
            "serve_snapshot": serve_snapshot,
            "plan_template": plan_template,
            "topbar_snapshot": topbar_snapshot,
        }
    )
    return out


def build_plan_reality_summary(
    snap_plan: pd.DataFrame,
    drift_df: pd.DataFrame,
    mismatch_df: pd.DataFrame,
    *,
    topbar_snap: dict | None,
    focus_team: str,
    opp_team: str,
    scope_label: str = "",
) -> dict:
    topbar_snap = topbar_snap or {}
    out = {
        "focus_team": focus_team or "—",
        "opp_team": opp_team or "—",
        "scope_label": scope_label or "",
        "adherence_value": "—",
        "adherence_sub": "",
        "adherence_state": "neutral",
        "drift_value": "—",
        "drift_sub": "",
        "drift_state": "neutral",
        "rotation_value": "—",
        "rotation_sub": "",
        "rotation_state": "neutral",
        "weak_rx_value": str(topbar_snap.get("weak_rx") or "—"),
        "weak_rx_sub": str(topbar_snap.get("weak_rx_sub") or ""),
        "weak_rx_state": _weak_rx_state(
            _safe_float(topbar_snap.get("weak_rx_pos_pct"), default=np.nan),
            _safe_int(topbar_snap.get("weak_rx_attempts"), default=0),
        ),
        "setter_block_value": str(topbar_snap.get("setter_block_read") or "—"),
        "setter_block_sub": str(topbar_snap.get("setter_block_sub") or ""),
        "setter_block_state": _attack_read_state(
            _safe_int(topbar_snap.get("setter_block_n"), default=0),
            _safe_float(topbar_snap.get("setter_block_top_base_pct"), default=np.nan),
            _safe_float(topbar_snap.get("setter_block_top_target_pct"), default=np.nan),
        ),
        "opp_block_value": str(topbar_snap.get("opp_block_read") or "—"),
        "opp_block_sub": str(topbar_snap.get("opp_block_sub") or ""),
        "opp_block_state": _attack_read_state(
            _safe_int(topbar_snap.get("opp_block_n"), default=0),
            _safe_float(topbar_snap.get("opp_block_top_base_pct"), default=np.nan),
            _safe_float(topbar_snap.get("opp_block_top_target_pct"), default=np.nan),
        ),
        "reality_call_lines": [],
    }

    d = snap_plan.copy() if isinstance(snap_plan, pd.DataFrame) else pd.DataFrame()
    if d.empty:
        out["reality_call_lines"] = ["Brak prób zagrywki w aktualnym zakresie."]
        return out

    scoped = pd.to_numeric(d.get("in_plan_zone_scoped"), errors="coerce")
    scoped_n = int(scoped.notna().sum())
    in_plan_n = int((scoped == 1).sum())
    total_n = int(len(d))
    adherence_pct = round(100.0 * in_plan_n / max(scoped_n, 1), 1) if scoped_n > 0 else np.nan
    off_plan_n = max(scoped_n - in_plan_n, 0)
    off_plan_pct = round(100.0 - adherence_pct, 1) if np.isfinite(adherence_pct) else np.nan
    out["adherence_value"] = f"{adherence_pct:.0f}%" if np.isfinite(adherence_pct) else "—"
    out["adherence_sub"] = (
        f"{in_plan_n}/{scoped_n} w planie • off-plan {off_plan_n}/{scoped_n} • n={total_n}"
        if scoped_n > 0
        else f"n={total_n}"
    )
    out["adherence_state"] = _adherence_state(adherence_pct, scoped_n)

    if isinstance(drift_df, pd.DataFrame) and not drift_df.empty:
        drift_row = drift_df.iloc[0]
        nr = str(drift_row.get("Nr") or "").strip()
        name = str(drift_row.get("Zagrywający") or "—").strip()
        short_name = name.split()[-1] if name else "—"
        drift_label = f"#{nr} {short_name}".strip() if nr else short_name
        drift_pct = _safe_float(drift_row.get("Zgodność %"), default=np.nan)
        drift_delta = _safe_float(drift_row.get("Δ vs próg (pp)"), default=np.nan)
        drift_zone = str(drift_row.get("Top strefa") or "—")
        drift_status = str(drift_row.get("Status") or "").strip()
        drift_attempts = _safe_int(drift_row.get("Próby (rot)"), default=0)
        out["drift_value"] = drift_label or "—"
        bits = []
        if np.isfinite(drift_pct):
            bits.append(f"{drift_pct:.0f}% zgodności")
        if np.isfinite(drift_delta):
            bits.append(f"Δ {drift_delta:+.1f} pp")
        if drift_zone and drift_zone != "nan":
            bits.append(f"top z{drift_zone}")
        if drift_attempts > 0:
            bits.append(f"n={drift_attempts}")
        if drift_status:
            bits.append(drift_status)
        out["drift_sub"] = " • ".join(bits)
        out["drift_state"] = _drift_state(drift_delta)
    else:
        drift_delta = np.nan
        drift_status = ""

    if isinstance(mismatch_df, pd.DataFrame) and not mismatch_df.empty:
        rot_row = mismatch_df.iloc[0]
        rot_no = _safe_int(rot_row.get("Rotacja Rec."), default=0)
        rot_delta = _safe_float(rot_row.get("Δ vs całość (pp)"), default=np.nan)
        rot_attempts = _safe_int(rot_row.get("Próby"), default=0)
        rot_adherence = _safe_float(rot_row.get("Zgodność %"), default=np.nan)
        rot_status = str(rot_row.get("Status") or "").strip()
        out["rotation_value"] = f"R{rot_no}" if rot_no > 0 else "—"
        bits = []
        if np.isfinite(rot_delta):
            bits.append(f"{rot_delta:+.1f} pp")
        if np.isfinite(rot_adherence):
            bits.append(f"{rot_adherence:.0f}% zgodności")
        if rot_attempts > 0:
            bits.append(f"n={rot_attempts}")
        if rot_status:
            bits.append(rot_status)
        out["rotation_sub"] = " • ".join(bits)
        out["rotation_state"] = _delta_state(rot_delta)
    else:
        rot_no = 0
        rot_delta = np.nan
        rot_status = ""

    weak_rx_pct = _safe_float(topbar_snap.get("weak_rx_pos_pct"), default=np.nan)
    weak_rx_n = _safe_int(topbar_snap.get("weak_rx_attempts"), default=0)

    calls: list[str] = []
    if str(out["weak_rx_value"]) not in {"", "—"} and np.isfinite(weak_rx_pct) and weak_rx_n > 0:
        calls.append(f"Celuj w {out['weak_rx_value']} (+/# {weak_rx_pct:.0f}% • n={weak_rx_n})")
    if rot_no > 0 and rot_status in {"ALERT", "UWAGA"}:
        calls.append(f"Naciskaj rotację Rec. R{rot_no} ({rot_delta:+.1f} pp vs całość)")
    if str(out["drift_value"]) not in {"", "—"} and drift_status in {"ALERT", "UWAGA"}:
        calls.append(f"Plan odjeżdża u {out['drift_value']} ({out['drift_sub']})")
    if str(out["setter_block_value"]) not in {"", "—"}:
        calls.append(f"Setter on block: {out['setter_block_value']}")
    if str(out["opp_block_value"]) not in {"", "—"}:
        calls.append(f"Opposite on block: {out['opp_block_value']}")

    if not calls:
        if np.isfinite(adherence_pct) and adherence_pct >= float(PLAN_REALITY_THRESHOLDS["good_adherence_pct"]):
            calls.append("Plan serwisu trzyma. Zostaw kierunek i pilnuj wykonania.")
        elif np.isfinite(adherence_pct):
            calls.append("Plan wymaga korekty. Sprawdź zgodność i rotację odbioru.")
        else:
            calls.append("Za mało prób do twardego wniosku live.")

    out["reality_call_lines"] = _dedupe_keep_order(calls)[:5]
    return out
