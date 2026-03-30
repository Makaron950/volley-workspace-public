from __future__ import annotations

import pandas as pd


TIMEOUT_SKILLS = {"TO", "T", "TIMEOUT", "SUB", "SUBSTITUTION"}


def rx_effect_token(eff: object) -> str:
    try:
        if pd.isna(eff):
            return "brak R"
    except (TypeError, ValueError):
        pass
    s = str(eff).strip()
    return s if s in {"#", "+", "!", "-", "/", "="} else "brak R"


def rx_effect_bucket(eff: object) -> str:
    e = str(eff or "").strip()
    if e == "#":
        return "perfect"
    if e == "+":
        return "positive"
    if e == "!":
        return "ok"
    if e == "-":
        return "minus"
    if e == "/":
        return "overpass"
    if e == "=":
        return "error"
    return "other"


def rx_effect_class(eff: object) -> str:
    b = rx_effect_bucket(eff)
    if b in ("perfect", "positive"):
        return "positive"
    if b in ("ok", "minus", "overpass"):
        return "negative"
    if b == "error":
        return "error"
    return "other"


def rx_effect_class_from_effect(eff: object) -> str:
    s = str(eff).strip() if eff is not None and not (isinstance(eff, float) and pd.isna(eff)) else ""
    if s in {"#", "+"}:
        return "positive"
    if s == "!":
        return "exclam"
    if s == "-":
        return "minus"
    if s == "/":
        return "overpass"
    if s == "=":
        return "error"
    return "other"


def team_symbol_from_name(plays_df: pd.DataFrame, team_name: str) -> str:
    if plays_df is None or getattr(plays_df, "empty", True):
        return "*"
    if "team_name" not in plays_df.columns or "team" not in plays_df.columns:
        return "*"
    want = str(team_name or "").strip()
    if not want:
        return "*"
    try:
        mask = plays_df["team_name"].astype(str).str.strip() == want
        s = plays_df.loc[mask, "team"].astype(str).value_counts()
        return s.index[0] if not s.empty else "*"
    except (KeyError, AttributeError, TypeError, ValueError, IndexError):
        return "*"


def bpso_team_symbol(plays_df: pd.DataFrame, team_name: str) -> str:
    try:
        return team_symbol_from_name(plays_df, team_name)
    except (KeyError, AttributeError, TypeError, ValueError):
        return "*"


def build_exchange_context_first_so_attack(
    plays_df: pd.DataFrame,
    *,
    build_events_df_fn,
) -> pd.DataFrame:
    if plays_df is None or getattr(plays_df, "empty", True):
        return pd.DataFrame(
            columns=["exchange_id", "so_team", "rx_play_idx", "rx_effect", "rx_effect_class", "so_attack_idx"]
        )

    d = plays_df.copy()
    for c in ["exchange_id", "team", "skill", "effect", "play_in_exchange"]:
        if c not in d.columns:
            d[c] = pd.NA
    d["play_in_exchange"] = pd.to_numeric(d["play_in_exchange"], errors="coerce")

    ev = build_events_df_fn(d)
    if ev is None or ev.empty or "exchange_id" not in ev.columns or "serving_team" not in ev.columns:
        return pd.DataFrame(
            columns=["exchange_id", "so_team", "rx_play_idx", "rx_effect", "rx_effect_class", "so_attack_idx"]
        )
    evm = ev[["exchange_id", "receiving_team"]].drop_duplicates("exchange_id")

    r = d[d["skill"].astype(str).str.upper() == "R"].copy()
    if r.empty:
        return pd.DataFrame(
            columns=["exchange_id", "so_team", "rx_play_idx", "rx_effect", "rx_effect_class", "so_attack_idx"]
        )
    r = r.merge(evm, on="exchange_id", how="left")
    r = r[r["team"].astype(str) == r["receiving_team"].astype(str)].copy()
    if r.empty:
        return pd.DataFrame(
            columns=["exchange_id", "so_team", "rx_play_idx", "rx_effect", "rx_effect_class", "so_attack_idx"]
        )

    r = r.sort_values(["exchange_id", "play_in_exchange"], kind="mergesort")
    r1 = (
        r.groupby("exchange_id", observed=True)
        .head(1)[["exchange_id", "team", "play_in_exchange", "effect"]]
        .rename(columns={"team": "so_team", "play_in_exchange": "rx_play_idx", "effect": "rx_effect"})
    )

    a = d[d["skill"].astype(str).str.upper() == "A"].copy()
    if a.empty:
        out = r1.copy()
        out["rx_effect_class"] = out["rx_effect"].map(rx_effect_class_from_effect)
        out["so_attack_idx"] = pd.NA
        return out

    a = a.sort_values(["exchange_id", "play_in_exchange"], kind="mergesort")
    grp_a = {ex: g for ex, g in a.groupby("exchange_id", observed=True)}

    so_attack_idx = []
    for _, row in r1.iterrows():
        ex = row.get("exchange_id")
        tm = str(row.get("so_team"))
        rx_i = row.get("rx_play_idx")
        idx = pd.NA
        try:
            g = grp_a.get(ex)
            if g is not None and not g.empty:
                gg = g[g["team"].astype(str) == tm].copy()
                gg["play_in_exchange"] = pd.to_numeric(gg["play_in_exchange"], errors="coerce")
                gg = gg.dropna(subset=["play_in_exchange"]).copy()
                if pd.notna(rx_i):
                    gg = gg[gg["play_in_exchange"] >= float(rx_i)].copy()
                gg = gg.sort_values("play_in_exchange", kind="mergesort")
                if not gg.empty:
                    idx = gg.iloc[0]["play_in_exchange"]
        except (KeyError, TypeError, ValueError, IndexError):
            idx = pd.NA
        so_attack_idx.append(idx)

    out = r1.copy()
    out["rx_effect_class"] = out["rx_effect"].map(rx_effect_class_from_effect)
    out["so_attack_idx"] = pd.to_numeric(so_attack_idx, errors="coerce")
    out["rx_play_idx"] = pd.to_numeric(out["rx_play_idx"], errors="coerce")
    return out


def mark_first_attack_after_reception(df_in: pd.DataFrame) -> pd.DataFrame:
    if df_in is None or getattr(df_in, "empty", True):
        df = df_in.copy() if isinstance(df_in, pd.DataFrame) else pd.DataFrame()
        if isinstance(df, pd.DataFrame) and "first_attack_after_rx" not in df.columns:
            df["first_attack_after_rx"] = False
        return df

    cols_need = {"exchange_id", "play_in_exchange", "skill", "team"}
    missing = [c for c in cols_need if c not in df_in.columns]
    df = df_in.copy()
    if missing:
        for c in missing:
            df[c] = pd.NA
        df["first_attack_after_rx"] = False
        return df

    df = df.sort_values(["exchange_id", "play_in_exchange"], kind="mergesort").reset_index(drop=True)
    df["first_attack_after_rx"] = False

    for ex_id, group in df.groupby("exchange_id", observed=True):
        try:
            r = group[group["skill"] == "R"].sort_values("play_in_exchange", kind="mergesort").head(1)
            if r.empty:
                continue
            rx_team = r["team"].iloc[0]
            rx_idx = r["play_in_exchange"].iloc[0]
            cand = group[
                (group["skill"] == "A")
                & (group["team"] == rx_team)
                & (group["play_in_exchange"] > rx_idx)
            ]
            if cand.empty:
                continue
            first_idx = cand["play_in_exchange"].min()
            mask = (
                (df["exchange_id"] == ex_id)
                & (df["skill"] == "A")
                & (df["team"] == rx_team)
                & (df["play_in_exchange"] == first_idx)
            )
            df.loc[mask, "first_attack_after_rx"] = True
        except (KeyError, TypeError, ValueError, IndexError):
            continue
    return df


def serve_vs_receive_snapshot(
    plays_df: pd.DataFrame,
    team_name: str,
    *,
    set_filter: list[int] | None = None,
) -> pd.DataFrame:
    cols = [
        "setNumber",
        "exchange_id",
        "server_team",
        "server_no",
        "server_player",
        "receiver_no",
        "receiver_player",
        "target_zone",
        "serve_effect",
        "serve_speed",
        "rx_effect",
        "point_for_server",
        "server_setterAt",
        "receiver_setterAt",
        "receiver_team",
        "score_home",
        "score_away",
    ]
    if plays_df is None or getattr(plays_df, "empty", True):
        return pd.DataFrame(columns=cols)

    d = plays_df.copy()
    if set_filter and "setNumber" in d.columns:
        d = d[d["setNumber"].isin(set_filter)].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    if "skill" in d.columns:
        d = d[~d["skill"].astype(str).str.upper().isin(TIMEOUT_SKILLS)].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    team_sym = bpso_team_symbol(d, team_name)
    if "team" not in d.columns:
        return pd.DataFrame(columns=cols)

    sort_cols = [c for c in ["setNumber", "exchange_id", "play_in_exchange"] if c in d.columns]
    if sort_cols:
        d = d.sort_values(sort_cols, kind="mergesort").copy()

    rows: list[dict] = []
    if "exchange_id" not in d.columns:
        return pd.DataFrame(columns=cols)

    for ex_id, g in d.groupby("exchange_id", observed=True):
        if g.empty:
            continue
        if "play_in_exchange" in g.columns:
            g = g.sort_values(["play_in_exchange"], kind="mergesort").copy()

        serves = (
            g[
                (g["skill"].astype(str) == "S")
                & (g["team"].astype(str) == str(team_sym))
            ].copy()
            if "skill" in g.columns
            else pd.DataFrame()
        )
        if serves.empty:
            continue

        for _, srv in serves.iterrows():
            srv_team = str(srv.get("team") or "")
            try:
                s_idx = float(pd.to_numeric(srv.get("play_in_exchange"), errors="coerce"))
            except (TypeError, ValueError):
                s_idx = pd.NA

            aft = g.copy()
            if pd.notna(s_idx) and "play_in_exchange" in aft.columns:
                aft = aft[pd.to_numeric(aft["play_in_exchange"], errors="coerce") > s_idx].copy()

            rx = pd.DataFrame()
            if not aft.empty and "skill" in aft.columns:
                rx = aft[
                    (aft["skill"].astype(str) == "R")
                    & (aft.get("team").astype(str) != srv_team)
                ].head(1)

            rx_eff = pd.NA
            receiver_no = pd.NA
            receiver_player = pd.NA
            if rx is not None and not rx.empty:
                rx_eff = rx.iloc[0].get("effect")
                receiver_no = rx.iloc[0].get("player_number") or rx.iloc[0].get("player")
                receiver_player = rx.iloc[0].get("player_fullname")

            try:
                ez = pd.to_numeric(srv.get("endZone"), errors="coerce")
                target_zone = str(int(ez)) if pd.notna(ez) else "?"
            except (TypeError, ValueError):
                target_zone = "?"

            point_for_server = int(str(srv.get("point")) == srv_team)

            try:
                home_rot = pd.to_numeric(srv.get("home_setterAt"), errors="coerce")
                away_rot = pd.to_numeric(srv.get("away_setterAt"), errors="coerce")
                if srv_team == "*":
                    server_rot = int(home_rot) if pd.notna(home_rot) else pd.NA
                    receiver_rot = int(away_rot) if pd.notna(away_rot) else pd.NA
                else:
                    server_rot = int(away_rot) if pd.notna(away_rot) else pd.NA
                    receiver_rot = int(home_rot) if pd.notna(home_rot) else pd.NA
            except (TypeError, ValueError):
                server_rot = pd.NA
                receiver_rot = pd.NA

            receiver_team = pd.NA
            try:
                opp = g[g["team"].astype(str) != srv_team]
                if not opp.empty:
                    receiver_team = opp.iloc[0].get("team_name")
            except (AttributeError, KeyError, TypeError, ValueError, IndexError):
                receiver_team = pd.NA

            rows.append(
                {
                    "setNumber": srv.get("setNumber"),
                    "exchange_id": ex_id,
                    "server_team": srv.get("team_name"),
                    "server_no": srv.get("player_number") or srv.get("player"),
                    "server_player": srv.get("player_fullname"),
                    "receiver_no": receiver_no,
                    "receiver_player": receiver_player,
                    "target_zone": target_zone,
                    "serve_effect": str(srv.get("effect") or ""),
                    "serve_speed": pd.to_numeric(srv.get("serve_speed"), errors="coerce"),
                    "rx_effect": rx_effect_token(rx_eff),
                    "point_for_server": point_for_server,
                    "server_setterAt": server_rot,
                    "receiver_setterAt": receiver_rot,
                    "receiver_team": receiver_team,
                    "score_home": srv.get("score_home"),
                    "score_away": srv.get("score_away"),
                }
            )

    out = pd.DataFrame(rows, columns=cols)
    if out.empty:
        return out
    try:
        out = out.sort_values(["setNumber", "exchange_id"], kind="mergesort")
    except (KeyError, TypeError, ValueError):
        pass
    return out
