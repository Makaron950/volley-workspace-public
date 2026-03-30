from __future__ import annotations

import pandas as pd


def norm_lookup_token(v: object) -> str:
    try:
        if pd.isna(v):
            return ""
    except (KeyError, TypeError, ValueError):
        pass
    return str(v).strip().lower()


def normalize_player_number(v: object) -> str | None:
    try:
        if pd.isna(v):
            return None
    except (RuntimeError, TypeError, ValueError, AttributeError):
        pass
    s = str(v).strip()
    if not s:
        return None
    try:
        n = pd.to_numeric(s, errors="coerce")
        if pd.notna(n):
            return str(int(float(n)))
    except (KeyError, TypeError, ValueError):
        pass
    return s


def build_player_number_lookup(df_src: pd.DataFrame) -> dict[tuple[str, str], str]:
    """Build lookup: (team_name, player_fullname) -> jersey number."""
    if df_src is None or getattr(df_src, "empty", True):
        return {}
    need = {"team_name", "player_fullname", "player"}
    if not need.issubset(set(df_src.columns)):
        return {}

    d = df_src[["team_name", "player_fullname", "player"]].copy()
    d["team_key"] = d["team_name"].map(norm_lookup_token)
    d["player_key"] = d["player_fullname"].map(norm_lookup_token)
    d["nr"] = d["player"].map(normalize_player_number)
    d = d[
        (d["team_key"] != "")
        & (d["player_key"] != "")
        & (d["nr"].notna())
    ].copy()
    if d.empty:
        return {}

    g = (
        d.groupby(["team_key", "player_key", "nr"], observed=True)
        .size()
        .rename("n")
        .reset_index()
        .sort_values(
            ["team_key", "player_key", "n"],
            ascending=[True, True, False],
            kind="mergesort",
        )
    )
    top = g.drop_duplicates(["team_key", "player_key"], keep="first")
    out: dict[tuple[str, str], str] = {}
    for _, r in top.iterrows():
        k = (str(r["team_key"]), str(r["player_key"]))
        out[k] = str(r["nr"])
    return out


def replace_team_col_with_player_number(
    df_src: pd.DataFrame,
    *,
    lookup: dict[tuple[str, str], str] | None = None,
) -> pd.DataFrame:
    """
    For player tables, replace team column with jersey number (Nr) if lookup is available.
    Applies only when both team and player-name columns are present.
    """
    if df_src is None or getattr(df_src, "empty", True):
        return df_src

    out = df_src.copy()
    out.columns = [str(c) for c in out.columns]

    team_col = next(
        (
            c
            for c in ["team_name", "Zespół", "Zespol", "zespół", "zespol", "Team", "team"]
            if c in out.columns
        ),
        None,
    )
    player_col = next(
        (
            c
            for c in ["player_fullname", "Zawodnik", "zawodnik", "Player", "player_name", "gracz"]
            if c in out.columns
        ),
        None,
    )
    if not team_col or not player_col:
        return out

    nr_col = next((c for c in ["Nr", "nr", "Numer", "numer"] if c in out.columns), None)
    if nr_col is None:
        lookup = lookup or {}
        if not isinstance(lookup, dict) or not lookup:
            return out

        nr_vals = [
            lookup.get((norm_lookup_token(t), norm_lookup_token(p)))
            for t, p in zip(out[team_col], out[player_col])
        ]
        coverage = float(sum(1 for x in nr_vals if x is not None)) / float(max(len(nr_vals), 1))
        if coverage < 0.5:
            return out

        insert_loc = int(out.columns.get_loc(team_col))
        out.insert(insert_loc, "Nr", nr_vals)
        nr_col = "Nr"

    try:
        out[nr_col] = out[nr_col].map(normalize_player_number)
    except (RuntimeError, TypeError, ValueError, AttributeError):
        pass

    if nr_col not in out.columns:
        return out

    nr_non_empty = (
        out[nr_col]
        .astype(str)
        .str.strip()
        .replace({"None": "", "nan": "", "<NA>": ""})
    )
    if not (nr_non_empty != "").any():
        return out

    if nr_col != "Nr":
        out = out.rename(columns={nr_col: "Nr"})
        nr_col = "Nr"

    try:
        team_loc = int(out.columns.get_loc(team_col))
        nr_series = out.pop("Nr")
        out.insert(team_loc, "Nr", nr_series)
    except (KeyError, TypeError, ValueError):
        pass

    out = out.drop(columns=[team_col], errors="ignore")
    return out

