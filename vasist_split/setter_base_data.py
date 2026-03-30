from __future__ import annotations

import re

import pandas as pd


def scalar_int(v, default=None):
    try:
        if pd.isna(v):
            return default
    except (TypeError, ValueError):
        pass
    try:
        x = pd.to_numeric(v, errors="coerce")
        return int(float(x)) if pd.notna(x) else default
    except (TypeError, ValueError):
        return default


def reception_group(effect: str | None) -> str:
    e = str(effect or "").strip()
    if e in {"#", "+"}:
        return "R#+"
    if e == "!":
        return "R!"
    if e == "-":
        return "R-"
    if e == "/":
        return "R/"
    if e == "=":
        return "R="
    return "R?"


def parse_setter_base_signature_text(txt: object) -> tuple[str | None, str | None, int | None, str | None]:
    s = str(txt or "").strip().upper()
    if not s or s in {"NAN", "NONE", "<NA>"}:
        return None, None, None, None
    s = re.sub(r"[\s\.\-,_/]+", "", s)
    m = re.search(r"(K1|K7|K2|KE)([FBCPS])?([1-9])?([A-C])?", s)
    if not m:
        return None, None, None, None
    base = m.group(1) or None
    typ = m.group(2) or None
    zone = scalar_int(m.group(3), default=None)
    sub = m.group(4) or None
    return base, typ, zone, sub


def setter_base_token(txt: object) -> str | None:
    base, _, _, _ = parse_setter_base_signature_text(txt)
    return base


def map_target_attacker_letter(val: object) -> str | None:
    s = str(val or "").strip().upper()
    if not s or s in {"NAN", "NONE", "<NA>"}:
        return None
    mapping = {
        "F": "F",
        "FRONT": "F",
        "LEFT": "F",
        "OH": "F",
        "H": "F",
        "L": "F",
        "B": "B",
        "BACK": "B",
        "OPP": "B",
        "O": "B",
        "C": "C",
        "CENTER": "C",
        "M": "C",
        "MIDDLE": "C",
        "P": "P",
        "PIPE": "P",
        "S": "S",
        "SETTER": "S",
        "TIP": "S",
    }
    if s in mapping:
        return mapping[s]
    if s and s[0] in {"F", "B", "C", "P", "S"}:
        return s[0]
    return None


def setter_subzone_letter(val: object) -> str | None:
    s = str(val or "").strip().upper()
    if not s or s in {"NAN", "NONE", "<NA>"}:
        return None
    m = re.search(r"([A-C])", s)
    return m.group(1) if m else None


def setter_base_signature(
    *,
    base: object = None,
    target_attacker: object = None,
    start_zone: object = None,
    start_subzone: object = None,
    text_candidates: list[object] | tuple[object, ...] | None = None,
) -> str:
    parsed = [
        parse_setter_base_signature_text(txt)
        for txt in list(text_candidates or [])
    ]
    base_token = str(base or "").strip().upper() or None
    if not base_token:
        for p_base, _, _, _ in parsed:
            if p_base:
                base_token = p_base
                break

    typ = map_target_attacker_letter(target_attacker)
    if not typ:
        for _, p_typ, _, _ in parsed:
            if p_typ:
                typ = p_typ
                break

    zone = scalar_int(start_zone, default=None)
    if zone is None:
        for _, _, p_zone, _ in parsed:
            if p_zone is not None:
                zone = p_zone
                break

    sub = setter_subzone_letter(start_subzone)
    if not sub:
        for _, _, _, p_sub in parsed:
            if p_sub:
                sub = p_sub
                break

    out = f"{base_token or ''}{typ or ''}{zone or ''}{sub or ''}".strip()
    return out or "—"
