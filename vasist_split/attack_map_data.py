from __future__ import annotations

import re

import numpy as np
import pandas as pd


def attack_option_bucket(ta, comb) -> str:
    ta_u = str(ta or "").strip().upper()
    comb_u = str(comb or "").strip().upper()

    if ta_u in {"C", "M"}:
        return "Middle"
    if ta_u in {"B", "O"}:
        return "Opp"
    if ta_u in {"P"}:
        return "Pipe"
    if ta_u in {"F", "L", "H"}:
        return "OH"

    if re.search(r"(X6|V6|X8|V8)", comb_u):
        return "Opp"
    if re.search(r"(X5|V5)", comb_u):
        return "OH"
    if re.search(r"(XP|XB|VP|VB)", comb_u):
        return "Pipe"
    if re.search(r"(X7|XC|X1|X2)", comb_u):
        return "Middle"
    return "Other"


def attack_map_target_letter(ta: object, comb: object) -> str:
    ta_u = str(ta or "").strip().upper()
    direct = {
        "F": "F",
        "FRONT": "F",
        "LEFT": "F",
        "OH": "F",
        "H": "F",
        "L": "F",
        "C": "C",
        "M": "C",
        "MIDDLE": "C",
        "CENTER": "C",
        "B": "B",
        "O": "B",
        "OPP": "B",
        "OPPOSITE": "B",
        "P": "P",
        "PIPE": "P",
        "S": "S",
        "SETTER": "S",
    }
    if ta_u in direct:
        return direct[ta_u]
    bucket = attack_option_bucket(ta, comb)
    return {"OH": "F", "Middle": "C", "Opp": "B", "Pipe": "P"}.get(bucket, "?")


def attack_map_short_name(name: object) -> str:
    s = str(name or "").strip()
    if not s or s in {"nan", "None", "<NA>", "—"}:
        return "—"
    return s.split()[-1]


def build_attack_map_agg(attacks_df: pd.DataFrame) -> pd.DataFrame:
    cols = ["startZone", "endZone", "effect"]
    if attacks_df is None or getattr(attacks_df, "empty", True):
        return pd.DataFrame(
            columns=cols + ["attempts", "points", "blocked", "errors", "success_pct", "eff_pct", "share_pct"]
        )

    d = attacks_df.copy()
    d["startZone"] = pd.to_numeric(d.get("startZone"), errors="coerce").astype("Int64")
    d["endZone"] = pd.to_numeric(d.get("endZone"), errors="coerce").astype("Int64")
    d = d[d["startZone"].isin(list(range(1, 10))) & d["endZone"].isin(list(range(1, 10)))].copy()
    if d.empty:
        return pd.DataFrame(
            columns=cols + ["attempts", "points", "blocked", "errors", "success_pct", "eff_pct", "share_pct"]
        )

    agg = (
        d.groupby(["startZone", "endZone"], observed=True)["effect"]
        .agg(
            attempts="size",
            points=lambda s: (s == "#").sum(),
            blocked=lambda s: (s == "/").sum(),
            errors=lambda s: (s == "=").sum(),
        )
        .reset_index()
    )
    agg["success_pct"] = np.where(
        agg["attempts"] > 0,
        (100.0 * agg["points"] / agg["attempts"]).round(1),
        np.nan,
    )
    agg["eff_pct"] = np.where(
        agg["attempts"] > 0,
        (100.0 * (agg["points"] - agg["errors"] - agg["blocked"]) / agg["attempts"]).round(1),
        np.nan,
    )
    total_attempts = pd.to_numeric(agg["attempts"], errors="coerce").fillna(0).sum()
    agg["share_pct"] = np.where(
        total_attempts > 0,
        (100.0 * pd.to_numeric(agg["attempts"], errors="coerce") / total_attempts).round(1),
        0.0,
    )
    return agg.sort_values(["attempts", "success_pct"], ascending=[False, False], kind="mergesort")


def build_attack_endzone_agg(attacks_df: pd.DataFrame) -> pd.DataFrame:
    if attacks_df is None or getattr(attacks_df, "empty", True):
        return pd.DataFrame(
            columns=["endZone", "attempts", "points", "blocked", "errors", "success_pct", "eff_pct", "share_pct"]
        )
    d = attacks_df.copy()
    d["endZone"] = pd.to_numeric(d.get("endZone"), errors="coerce").astype("Int64")
    d = d[d["endZone"].isin(list(range(1, 10)))].copy()
    if d.empty:
        return pd.DataFrame(
            columns=["endZone", "attempts", "points", "blocked", "errors", "success_pct", "eff_pct", "share_pct"]
        )

    agg = (
        d.groupby(["endZone"], observed=True)["effect"]
        .agg(
            attempts="size",
            points=lambda s: (s == "#").sum(),
            blocked=lambda s: (s == "/").sum(),
            errors=lambda s: (s == "=").sum(),
        )
        .reset_index()
    )
    agg["success_pct"] = np.where(
        agg["attempts"] > 0,
        (100.0 * agg["points"] / agg["attempts"]).round(1),
        np.nan,
    )
    agg["eff_pct"] = np.where(
        agg["attempts"] > 0,
        (100.0 * (agg["points"] - agg["errors"] - agg["blocked"]) / agg["attempts"]).round(1),
        np.nan,
    )
    total_attempts = pd.to_numeric(agg["attempts"], errors="coerce").fillna(0).sum()
    agg["share_pct"] = np.where(
        total_attempts > 0,
        (100.0 * pd.to_numeric(agg["attempts"], errors="coerce") / total_attempts).round(1),
        0.0,
    )
    return agg.sort_values(["attempts", "success_pct"], ascending=[False, False], kind="mergesort")


def build_route_table(
    scope_df: pd.DataFrame,
    agg_df: pd.DataFrame,
    *,
    build_player_number_lookup_fn,
) -> pd.DataFrame:
    num_lookup = build_player_number_lookup_fn(scope_df)
    route_players = (
        scope_df.groupby(
            ["team_name", "startZone", "endZone", "player_fullname"],
            observed=True,
        )
        .size()
        .rename("player_n")
        .reset_index()
        .sort_values(
            ["startZone", "endZone", "player_n", "player_fullname"],
            ascending=[True, True, False, True],
            kind="mergesort",
        )
        .drop_duplicates(["startZone", "endZone"])
    )
    route_players["Top atk."] = route_players.apply(
        lambda r: (
            f"#{num_lookup.get((str(r.get('team_name')), str(r.get('player_fullname')).strip()), '')} "
            f"{attack_map_short_name(r.get('player_fullname'))}"
        ).strip(),
        axis=1,
    )
    route_targets = (
        scope_df.groupby(
            ["startZone", "endZone", "target_letter"], observed=True
        )
        .size()
        .rename("target_n")
        .reset_index()
        .sort_values(
            ["startZone", "endZone", "target_n", "target_letter"],
            ascending=[True, True, False, True],
            kind="mergesort",
        )
        .drop_duplicates(["startZone", "endZone"])
        .rename(columns={"target_letter": "Target"})
    )
    route_combos = (
        scope_df.groupby(
            ["startZone", "endZone", "comb_token"], observed=True
        )
        .size()
        .rename("combo_n")
        .reset_index()
        .sort_values(
            ["startZone", "endZone", "combo_n", "comb_token"],
            ascending=[True, True, False, True],
            kind="mergesort",
        )
        .drop_duplicates(["startZone", "endZone"])
        .rename(columns={"comb_token": "Top combo"})
    )
    out = agg_df.merge(
        route_players[["startZone", "endZone", "Top atk."]],
        on=["startZone", "endZone"],
        how="left",
    ).merge(
        route_targets[["startZone", "endZone", "Target"]],
        on=["startZone", "endZone"],
        how="left",
    ).merge(
        route_combos[["startZone", "endZone", "Top combo"]],
        on=["startZone", "endZone"],
        how="left",
    )
    out["Kierunek"] = (
        out["startZone"].astype("Int64").astype(str)
        + "→"
        + out["endZone"].astype("Int64").astype(str)
    )
    return out


def build_endzone_table(
    scope_df: pd.DataFrame,
    agg_df: pd.DataFrame,
    *,
    build_player_number_lookup_fn,
) -> pd.DataFrame:
    num_lookup = build_player_number_lookup_fn(scope_df)
    zone_players = (
        scope_df.groupby(
            ["team_name", "endZone", "player_fullname"], observed=True
        )
        .size()
        .rename("player_n")
        .reset_index()
        .sort_values(
            ["endZone", "player_n", "player_fullname"],
            ascending=[True, False, True],
            kind="mergesort",
        )
        .drop_duplicates(["endZone"])
    )
    zone_players["Top atk."] = zone_players.apply(
        lambda r: (
            f"#{num_lookup.get((str(r.get('team_name')), str(r.get('player_fullname')).strip()), '')} "
            f"{attack_map_short_name(r.get('player_fullname'))}"
        ).strip(),
        axis=1,
    )
    zone_targets = (
        scope_df.groupby(["endZone", "target_letter"], observed=True)
        .size()
        .rename("target_n")
        .reset_index()
        .sort_values(
            ["endZone", "target_n", "target_letter"],
            ascending=[True, False, True],
            kind="mergesort",
        )
        .drop_duplicates(["endZone"])
        .rename(columns={"target_letter": "Target"})
    )
    zone_combos = (
        scope_df.groupby(["endZone", "comb_token"], observed=True)
        .size()
        .rename("combo_n")
        .reset_index()
        .sort_values(
            ["endZone", "combo_n", "comb_token"],
            ascending=[True, False, True],
            kind="mergesort",
        )
        .drop_duplicates(["endZone"])
        .rename(columns={"comb_token": "Top combo"})
    )
    out = agg_df.merge(
        zone_players[["endZone", "Top atk."]],
        on=["endZone"],
        how="left",
    ).merge(
        zone_targets[["endZone", "Target"]],
        on=["endZone"],
        how="left",
    ).merge(
        zone_combos[["endZone", "Top combo"]],
        on=["endZone"],
        how="left",
    )
    out["Strefa końcowa"] = "z" + out["endZone"].astype("Int64").astype(str)
    return out
