from __future__ import annotations

import re

import numpy as np
import pandas as pd


POSITION_NUM_MAP = {
    "0": "libero",
    "1": "przyjmujący",
    "2": "atakujący",
    "3": "środkowy",
    "4": "rozgrywający",
    0: "libero",
    1: "przyjmujący",
    2: "atakujący",
    3: "środkowy",
    4: "rozgrywający",
}

ROLE3_KEEP = {"przyjmujący", "środkowy", "atakujący"}

TOKEN_TO_ROLE = {
    "X5": "przyjmujący",
    "V5": "przyjmujący",
    "XP": "przyjmujący",
    "VP": "przyjmujący",
    "XB": "przyjmujący",
    "VB": "przyjmujący",
    "X6": "atakujący",
    "V6": "atakujący",
    "X8": "atakujący",
    "V8": "atakujący",
    "X1": "środkowy",
    "X2": "środkowy",
    "X7": "środkowy",
    "XC": "środkowy",
}

TOKENS_SORTED = sorted(TOKEN_TO_ROLE.keys(), key=len, reverse=True)


def extract_token_strict(val) -> str | None:
    """Wyciąga znany token z napisu (np. 'X5 - Quick pos.4')."""
    if not isinstance(val, str):
        return None
    up = val.upper()
    for t in TOKENS_SORTED:
        if t in up:
            return t
    head = up.split()[0].strip("-–—")
    return head if head in TOKEN_TO_ROLE else None


def find_col(cols, prefer_exact, prefer_contains=()):
    for p in prefer_exact:
        if p in cols:
            return p
    for c in cols:
        lc = c.lower()
        if any(k in lc for k in prefer_contains):
            return c
    return None


def ensure_role3(
    df_in: pd.DataFrame,
    *,
    players_df: pd.DataFrame | None = None,
    ensure_combo_columns_fn=None,
) -> pd.DataFrame:
    """
    Zwraca kopię DF z kolumną 'role3' ('przyjmujący'/'środkowy'/'atakujący').
    Priorytet źródeł:
      1) kolumna pozycji (numery/tekst) w DF,
      2) players_df (jeśli istnieje),
      3) token kombinacji (comb_token/combination/comb_label/code).
    Na końcu stabilizacja per zawodnik (modalna rola).
    """
    df2 = df_in.copy()
    cols = list(df2.columns)
    if "role3" not in df2.columns:
        df2["role3"] = pd.Series(np.nan, index=df2.index, dtype="object")

    def _infer_role_series(src: pd.Series) -> pd.Series:
        mapped = src.map(POSITION_NUM_MAP).fillna(src).astype(str).str.lower()
        out = pd.Series(np.nan, index=src.index, dtype="object")
        out.loc[mapped.str.contains("oh|przyjm|outside|wing", na=False)] = "przyjmujący"
        out.loc[mapped.str.contains("mb|środ|srodk|middle", na=False)] = "środkowy"
        out.loc[mapped.str.contains("opp|atak|opposite|pos\\.2|pos2", na=False)] = "atakujący"
        out.loc[mapped.str.contains("lib", na=False)] = np.nan
        return out

    pos_col = find_col(
        cols,
        ["position", "player_position", "role", "player_role", "position_code"],
        ("position", "role", "poz", "pos_"),
    )
    if pos_col:
        inferred = _infer_role_series(df2[pos_col])
        df2["role3"] = df2["role3"].where(df2["role3"].notna(), inferred)

    if df2["role3"].isna().any() and isinstance(players_df, pd.DataFrame) and not players_df.empty:
        name_c = find_col(list(players_df.columns), ["player_fullname", "player"], ("player",))
        pos_c = find_col(
            list(players_df.columns),
            ["position", "player_position", "role", "player_role"],
            ("position", "role"),
        )
        if name_c and pos_c and "player_fullname" in df2.columns:
            info = players_df[[name_c, pos_c]].copy()
            info.columns = ["player_fullname", "pos_src"]
            df2 = df2.merge(info, on="player_fullname", how="left")
            inferred = _infer_role_series(df2["pos_src"])
            df2["role3"] = df2["role3"].where(df2["role3"].notna(), inferred)
            df2 = df2.drop(columns=["pos_src"], errors="ignore")

    if df2["role3"].isna().any():
        try:
            if ensure_combo_columns_fn is not None:
                df2 = ensure_combo_columns_fn(df2)
        except (KeyError, AttributeError, TypeError, ValueError):
            pass

        tok = pd.Series(pd.NA, index=df2.index, dtype="object")
        for col_try in ["comb_token", "combination", "comb_label", "code"]:
            if col_try in df2.columns:
                tok = tok.where(tok.notna(), df2[col_try].apply(extract_token_strict))
        tok_role = tok.map(TOKEN_TO_ROLE)
        df2["role3"] = df2["role3"].where(df2["role3"].notna(), tok_role)

    if "role3" in df2.columns and "player_fullname" in df2.columns:
        if "team_name" in df2.columns:
            modal = (
                df2.dropna(subset=["role3"])
                .groupby(["team_name", "player_fullname"], observed=True)["role3"]
                .agg(lambda s: s.value_counts().idxmax() if not s.empty else np.nan)
                .to_dict()
            )
            df2["role3"] = df2.apply(
                lambda r: modal.get(
                    (r.get("team_name"), r.get("player_fullname")),
                    r.get("role3", np.nan),
                ),
                axis=1,
            )
        else:
            modal = (
                df2.dropna(subset=["role3"])
                .groupby("player_fullname", observed=True)["role3"]
                .agg(lambda s: s.value_counts().idxmax() if not s.empty else np.nan)
                .to_dict()
            )
            df2["role3"] = df2.apply(
                lambda r: modal.get(r.get("player_fullname"), r.get("role3", np.nan)),
                axis=1,
            )

    return df2


def ensure_position_column(
    df_in: pd.DataFrame,
    *,
    players_df: pd.DataFrame | None = None,
    ensure_combo_columns_fn=None,
) -> pd.DataFrame:
    return ensure_role3(
        df_in,
        players_df=players_df,
        ensure_combo_columns_fn=ensure_combo_columns_fn,
    )

