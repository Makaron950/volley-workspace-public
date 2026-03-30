from __future__ import annotations


def point_icon(skill, effect, play_phase=None):
    try:
        s = str(skill) if skill is not None else ""
        e = str(effect) if effect is not None else ""
        ph = str(play_phase).strip().upper() if play_phase is not None else ""
    except (TypeError, ValueError):
        s, e, ph = "", "", ""

    if s == "S" and e == "#":
        return "🏐"
    if s == "S" and e == "=":
        return "🎾"
    if s == "R" and e == "=":
        return "🧤"
    if s == "B" and e == "#":
        return "🧱"
    if s == "B" and e == "/":
        return "🕸️"
    if s == "A" and e == "#":
        return "💥"
    if s == "A" and e == "=":
        return "⬇️"
    if s == "A" and ph == "P":
        return "🪡"
    return "•"


def cell0(df_like, col):
    try:
        if df_like is not None and not df_like.empty and col in df_like.columns:
            return df_like[col].iloc[0]
    except (AttributeError, IndexError, KeyError, TypeError, ValueError):
        pass
    return None


def point_reason_text(last_skill, last_effect, last_team, scorer, play_phase=None) -> str:
    s = str(last_skill) if last_skill is not None else ""
    e = str(last_effect) if last_effect is not None else ""
    ph = str(play_phase).strip().upper() if play_phase is not None else ""

    if str(last_team) == str(scorer):
        if s == "S" and e == "#":
            return "As"
        if s == "B" and e == "#":
            return "Blok – punkt"
        if s == "A" and e == "#" and ph == "P":
            return "Atak (pipe) – punkt"
        if s == "A" and e == "#":
            return "Atak – punkt"
        return "Punkt"

    if s == "S" and e == "=":
        return "Błąd zagrywki"
    if s == "R" and e == "=":
        return "Błąd przyjęcia"
    if s == "A" and e == "=":
        return "Błąd ataku"
    if s == "B" and e == "/":
        return "Siatka na bloku"

    return "Błąd rywala / inne"


def is_clutch_point(hs: int, as_: int) -> bool:
    return max(int(hs or 0), int(as_ or 0)) >= 20
