from __future__ import annotations

import html


LIVE_LABELS = {
    "weak_receiver_target": "Weak Rec. target",
    "worst_receiver_rotation": "Worst Rec. rot",
    "receiver_rotation_short": "Rec. rot",
    "receiver_pos_pct": "Rec. +/#",
    "receiver_group_good": "Rec. #/+",
    "receiver_group_warn": "Rec. !",
    "receiver_group_bad": "Rec. -/=",
    "receiver_group_none": "brak Rec.",
    "receiver_group_unknown": "Rec. ?",
}


LIVE_TABLE_LABELS = {
    "S (T)": "Serve (n)",
    "S (+/−)": "Serve (+/−)",
    "A (T)": "Attack (n)",
    "A (+/−)": "Attack (+/−)",
    "B (T)": "Block (n)",
    "B (+/−)": "Block (+/−)",
    "R (T)": "Rec. (n)",
    "R (+/−)": "Rec. (+/−)",
    "Wybloki": "Block +",
    "RX #": "Rec. #",
    "RX +": "Rec. +",
    "RX !": "Rec. !",
    "RX -": "Rec. -",
    "RX /": "Rec. /",
    "RX =": "Rec. =",
    "RX brak R": "brak Rec.",
}


SEMANTIC_STATE_TEXT = {
    "good": "GOOD",
    "warn": "WATCH",
    "bad": "ALERT",
    "neutral": "LOW SAMPLE",
    "info": "INFO",
}


SEMANTIC_STATE_STYLE = {
    "neutral": {
        "card_bg": "linear-gradient(180deg, rgba(15,23,42,.82), rgba(2,6,23,.88))",
        "card_border": "rgba(100,116,139,.12)",
        "chip_bg": "rgba(71,85,105,.10)",
        "chip_color": "#cbd5e1",
        "chip_border": "rgba(148,163,184,.14)",
    },
    "good": {
        "card_bg": "linear-gradient(180deg, rgba(6,78,59,.96), rgba(2,44,34,.98))",
        "card_border": "rgba(74,222,128,.28)",
        "chip_bg": "rgba(22,163,74,.16)",
        "chip_color": "#86efac",
        "chip_border": "rgba(74,222,128,.22)",
    },
    "warn": {
        "card_bg": "linear-gradient(180deg, rgba(120,53,15,.96), rgba(69,26,3,.98))",
        "card_border": "rgba(251,191,36,.30)",
        "chip_bg": "rgba(245,158,11,.16)",
        "chip_color": "#fde68a",
        "chip_border": "rgba(251,191,36,.22)",
    },
    "bad": {
        "card_bg": "linear-gradient(180deg, rgba(127,29,29,.96), rgba(69,10,10,.98))",
        "card_border": "rgba(248,113,113,.30)",
        "chip_bg": "rgba(220,38,38,.16)",
        "chip_color": "#fca5a5",
        "chip_border": "rgba(248,113,113,.22)",
    },
    "info": {
        "card_bg": "linear-gradient(180deg, rgba(15,23,42,.88), rgba(2,6,23,.92))",
        "card_border": "rgba(56,189,248,.18)",
        "chip_bg": "rgba(14,165,233,.12)",
        "chip_color": "#7dd3fc",
        "chip_border": "rgba(56,189,248,.16)",
    },
}


RECEIVE_EFFECT_BG = {
    "good": "#16a34a",
    "warn": "#f59e0b",
    "bad": "#ef4444",
    "none": "#0ea5e9",
    "unknown": "#9ca3af",
}


RESULT_BORDER = {
    "won": "#22c55e",
    "lost": "#ef4444",
}


def build_semantic_ui_css(
    *,
    card_class: str | None = None,
    chip_class: str | None = None,
    badge_class: str | None = None,
) -> str:
    parts: list[str] = []
    if badge_class:
        neutral = SEMANTIC_STATE_STYLE["neutral"]
        parts.append(
            f"""
.{badge_class} {{
  display:inline-flex; align-items:center; padding:.24rem .66rem; border-radius:9999px;
  background:linear-gradient(135deg, rgba(30,41,59,.92), rgba(15,23,42,.92));
  border:1px solid {neutral['chip_border']}; color:#e2e8f0; font-weight:700;
}}
"""
        )
    if card_class:
        neutral = SEMANTIC_STATE_STYLE["neutral"]
        parts.append(
            f"""
.{card_class} {{
  background:{neutral['card_bg']};
  border:1px solid {neutral['card_border']};
}}
"""
        )
        for state in ["good", "warn", "bad"]:
            cfg = SEMANTIC_STATE_STYLE[state]
            parts.append(
                f"""
.{card_class}-{state} {{
  background:{cfg['card_bg']};
  border-color:{cfg['card_border']};
}}
"""
            )
    if chip_class:
        for state in ["good", "warn", "bad", "info", "neutral"]:
            cfg = SEMANTIC_STATE_STYLE[state]
            parts.append(
                f"""
.{chip_class}-{state} {{
  background:{cfg['chip_bg']}; color:{cfg['chip_color']}; border-color:{cfg['chip_border']};
}}
"""
            )
    return "\n".join(parts)


def receive_group_label(raw: object) -> str:
    s = str(raw or "").strip()
    if s in {"#", "+", "R#+", "Rec. #/+", LIVE_LABELS["receiver_group_good"]}:
        return LIVE_LABELS["receiver_group_good"]
    if s in {"!", "R!", "Rec. !", LIVE_LABELS["receiver_group_warn"]}:
        return LIVE_LABELS["receiver_group_warn"]
    if s in {"-", "/", "=", "R-/=", "Rec. -/=", LIVE_LABELS["receiver_group_bad"]}:
        return LIVE_LABELS["receiver_group_bad"]
    if s in {"brak R", "brak Rec.", LIVE_LABELS["receiver_group_none"]}:
        return LIVE_LABELS["receiver_group_none"]
    return LIVE_LABELS["receiver_group_unknown"]


def receive_chip_label(raw: object) -> str:
    s = str(raw or "").strip()
    if not s:
        return "R?"
    if s == "brak R":
        return LIVE_LABELS["receiver_group_none"]
    return f"R{s}"


def receive_effect_background(raw: object) -> str:
    s = str(raw or "").strip()
    if s in {"#", "+"}:
        return RECEIVE_EFFECT_BG["good"]
    if s == "!":
        return RECEIVE_EFFECT_BG["warn"]
    if s in {"-", "/", "="}:
        return RECEIVE_EFFECT_BG["bad"]
    if s == "brak R":
        return RECEIVE_EFFECT_BG["none"]
    return RECEIVE_EFFECT_BG["unknown"]


def result_border_color(won: bool) -> str:
    return RESULT_BORDER["won"] if bool(won) else RESULT_BORDER["lost"]


def semantic_state_text(state: object) -> str:
    return SEMANTIC_STATE_TEXT.get(str(state or "neutral").strip(), str(state or "neutral").strip().upper())


def live_table_label(raw: object) -> str:
    key = str(raw or "").strip()
    return LIVE_TABLE_LABELS.get(key, key)


def build_what_now_html(title: str, items: list[tuple[str, str]] | list[str], *, html_escape=html.escape) -> str:
    normalized: list[tuple[str, str]] = []
    for item in items or []:
        if isinstance(item, tuple) and len(item) >= 2:
            kind = str(item[0] or "neutral").strip() or "neutral"
            txt = str(item[1] or "").strip()
        else:
            kind = "neutral"
            txt = str(item or "").strip()
        if txt:
            normalized.append((kind, txt))
    if not normalized:
        normalized = [("neutral", "Brak jednej dominującej decyzji live.")]

    chip_html: list[str] = []
    for kind, txt in normalized:
        cfg = SEMANTIC_STATE_STYLE.get(kind, SEMANTIC_STATE_STYLE["neutral"])
        chip_html.append(
            f"<span style=\"display:inline-flex;align-items:center;padding:.28rem .62rem;border-radius:9999px;"
            f"background:{cfg['chip_bg']};border:1px solid {cfg['chip_border']};color:{cfg['chip_color']};"
            f"font-size:.82rem;font-weight:700;\">{html_escape(txt)}</span>"
        )

    return (
        "<div style='display:flex;align-items:flex-start;gap:.55rem;margin:0 0 .75rem 0;padding:.6rem .72rem;"
        "border-radius:14px;background:rgba(255,255,255,.04);border:1px solid rgba(148,163,184,.18);'>"
        f"<div style='flex:0 0 auto;font-size:.72rem;text-transform:uppercase;letter-spacing:.06em;color:#94a3b8;font-weight:800;padding-top:.2rem;'>{html_escape(title)}</div>"
        f"<div style='display:flex;flex-wrap:wrap;gap:.45rem'>{''.join(chip_html)}</div>"
        "</div>"
    )
