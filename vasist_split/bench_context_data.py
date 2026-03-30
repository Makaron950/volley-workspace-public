from __future__ import annotations

from pathlib import Path

import pandas as pd


def file_signature(path: str) -> str:
    """Stabilna sygnatura do cache: ścieżka + mtime_ns + size."""
    try:
        p = Path(path)
        s = p.stat()
        return f"{p.resolve()}|{s.st_mtime_ns}|{s.st_size}"
    except (OSError, PermissionError, TypeError, ValueError):
        return f"{path}|na"


def build_exchange_view(df_in: pd.DataFrame) -> pd.DataFrame:
    """Return 1 row per exchange using the last play in exchange."""
    if df_in is None or getattr(df_in, "empty", True):
        return pd.DataFrame()

    needed = ["setNumber", "exchange_id"]
    for c in needed:
        if c not in df_in.columns:
            return pd.DataFrame()

    d = df_in
    try:
        if "skill" in d.columns:
            d = d[
                ~d["skill"]
                .astype(str)
                .str.upper()
                .isin({"TO", "T", "TIMEOUT", "SUB", "SUBSTITUTION"})
            ].copy()
        else:
            d = d.copy()
    except (AttributeError, KeyError, TypeError, ValueError):
        d = d.copy()

    if "play_in_exchange" not in d.columns:
        d = d.copy()
        d["play_in_exchange"] = 0

    try:
        out = (
            d.sort_values(["setNumber", "exchange_id", "play_in_exchange"], kind="mergesort")
            .drop_duplicates(subset=["setNumber", "exchange_id"], keep="last")
            .copy()
        )
        return out
    except (KeyError, TypeError, ValueError):
        return pd.DataFrame()


def build_bench_context(
    df: pd.DataFrame,
    *,
    set_filter_key: tuple[int, ...] = (),
    live_n: int = 12,
    build_events_df_fn,
    build_exchange_view_fn=build_exchange_view,
) -> dict:
    live_n = int(max(1, live_n))
    if df is None or getattr(df, "empty", True):
        return {"d_no_to": pd.DataFrame(), "exv": pd.DataFrame(), "ev": pd.DataFrame(), "last_exchanges": []}

    d = df
    if set_filter_key and "setNumber" in d.columns:
        try:
            d = d[d["setNumber"].isin(list(set_filter_key))]
        except (KeyError, TypeError, ValueError):
            pass

    try:
        if "skill" in d.columns:
            d_no_to = d[
                ~d["skill"]
                .astype(str)
                .str.upper()
                .isin({"TO", "T", "TIMEOUT", "SUB", "SUBSTITUTION"})
            ]
        else:
            d_no_to = d
    except (AttributeError, KeyError, TypeError, ValueError):
        d_no_to = d

    exv = build_exchange_view_fn(d_no_to)

    try:
        ev = build_events_df_fn(d_no_to)
    except (TypeError, ValueError, KeyError, pd.errors.ParserError):
        ev = pd.DataFrame()

    last_exchanges: list = []
    try:
        if ev is not None and not getattr(ev, "empty", True) and "exchange_id" in ev.columns:
            ev_sorted = ev.sort_values(["setNumber", "exchange_id"], kind="mergesort")
            last_exchanges = ev_sorted.tail(live_n)["exchange_id"].dropna().tolist()
    except (KeyError, TypeError, ValueError):
        last_exchanges = []

    if not last_exchanges:
        try:
            if exv is not None and not getattr(exv, "empty", True) and "exchange_id" in exv.columns:
                last_exchanges = exv.tail(live_n)["exchange_id"].dropna().tolist()
        except (KeyError, TypeError, ValueError):
            last_exchanges = []

    return {"d_no_to": d_no_to, "exv": exv, "ev": ev, "last_exchanges": last_exchanges}
