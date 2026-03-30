from __future__ import annotations

import html
import math
import textwrap

from vasist_split.live_config import TOP_BAR_THRESHOLDS
from vasist_split.live_ui_theme import LIVE_LABELS, build_semantic_ui_css, build_what_now_html


def _safe_float(value, default=float("nan")) -> float:
    try:
        if value is None:
            return float(default)
        if isinstance(value, str):
            txt = value.strip()
            if txt == "":
                return float(default)
            value = txt
        num = float(value)
        if math.isnan(num):
            return float(default)
        return num
    except (TypeError, ValueError):
        return float(default)


def _safe_int(value, default=0) -> int:
    try:
        if value is None:
            return int(default)
        if isinstance(value, str):
            txt = value.strip()
            if txt == "":
                return int(default)
            value = txt
        num = float(value)
        if math.isnan(num):
            return int(default)
        return int(num)
    except (TypeError, ValueError):
        return int(default)


def _isfinite(value) -> bool:
    try:
        return math.isfinite(float(value))
    except (TypeError, ValueError):
        return False


def top_command_bar_card_state(card_key: str, snap: dict) -> str:
    score_margin = _safe_float(snap.get("score_margin"), default=float("nan"))
    my_so_pct = _safe_float(snap.get("my_so_pct"), default=float("nan"))
    opp_so_pct = _safe_float(snap.get("opp_so_pct"), default=float("nan"))
    bp_pct = _safe_float(snap.get("bp_pct"), default=float("nan"))
    hot_eff_pct = _safe_float(snap.get("hot_eff_pct"), default=float("nan"))
    hot_success_pct = _safe_float(snap.get("hot_success_pct"), default=float("nan"))
    hot_attempts = _safe_int(snap.get("hot_attempts"), default=0)
    weak_rx_pct = _safe_float(snap.get("weak_rx_pos_pct"), default=float("nan"))
    setter_block_n = _safe_int(snap.get("setter_block_n"), default=0)
    setter_block_base_pct = _safe_float(snap.get("setter_block_top_base_pct"), default=float("nan"))
    setter_block_target_pct = _safe_float(snap.get("setter_block_top_target_pct"), default=float("nan"))
    opp_block_n = _safe_int(snap.get("opp_block_n"), default=0)
    opp_block_base_pct = _safe_float(snap.get("opp_block_top_base_pct"), default=float("nan"))
    opp_block_target_pct = _safe_float(snap.get("opp_block_top_target_pct"), default=float("nan"))

    if card_key == "score":
        if _isfinite(score_margin):
            if score_margin > 0:
                return "good"
            if score_margin < 0:
                return "bad"
        return "neutral"
    if card_key in {"set", "rotation"}:
        return "neutral"
    if card_key == "server":
        if snap.get("server_team") == snap.get("focus_team"):
            return "good"
        if snap.get("server_team") == snap.get("opp_team"):
            return "bad"
        return "neutral"
    if card_key == "my_so":
        if _isfinite(my_so_pct):
            if my_so_pct >= TOP_BAR_THRESHOLDS["my_so_good_pct"]:
                return "good"
            if my_so_pct >= TOP_BAR_THRESHOLDS["my_so_warn_pct"]:
                return "warn"
            return "bad"
        return "neutral"
    if card_key == "opp_so":
        if _isfinite(opp_so_pct):
            if opp_so_pct <= TOP_BAR_THRESHOLDS["opp_so_good_pct"]:
                return "good"
            if opp_so_pct <= TOP_BAR_THRESHOLDS["opp_so_warn_pct"]:
                return "warn"
            return "bad"
        return "neutral"
    if card_key == "bp":
        if _isfinite(bp_pct):
            if bp_pct >= TOP_BAR_THRESHOLDS["bp_good_pct"]:
                return "good"
            if bp_pct >= TOP_BAR_THRESHOLDS["bp_warn_pct"]:
                return "warn"
            return "bad"
        return "neutral"
    if card_key == "hot":
        if hot_attempts <= 0:
            return "neutral"
        if (_isfinite(hot_eff_pct) and hot_eff_pct >= TOP_BAR_THRESHOLDS["hot_eff_good_pct"]) or (
            _isfinite(hot_success_pct) and hot_success_pct >= TOP_BAR_THRESHOLDS["hot_success_good_pct"]
        ):
            return "good"
        if (_isfinite(hot_eff_pct) and hot_eff_pct >= TOP_BAR_THRESHOLDS["hot_eff_warn_pct"]) or hot_attempts >= 2:
            return "warn"
        return "bad"
    if card_key == "weak_rx":
        if _isfinite(weak_rx_pct):
            if weak_rx_pct <= TOP_BAR_THRESHOLDS["weak_rx_good_pct"]:
                return "good"
            if weak_rx_pct <= TOP_BAR_THRESHOLDS["weak_rx_warn_pct"]:
                return "warn"
            return "bad"
        return "neutral"
    if card_key in {"setter_block", "opp_block"}:
        if (card_key == "setter_block" and setter_block_n <= 0) or (card_key == "opp_block" and opp_block_n <= 0):
            return "neutral"
        top_base_pct = setter_block_base_pct if card_key == "setter_block" else opp_block_base_pct
        top_target_pct = setter_block_target_pct if card_key == "setter_block" else opp_block_target_pct
        if (_isfinite(top_base_pct) and top_base_pct >= TOP_BAR_THRESHOLDS["attack_read_base_warn_pct"]) or (
            _isfinite(top_target_pct) and top_target_pct >= TOP_BAR_THRESHOLDS["attack_read_target_warn_pct"]
        ):
            return "warn"
        return "neutral"
    return "neutral"


def top_command_bar_alerts(snap: dict) -> list[tuple[str, str]]:
    alerts: list[tuple[str, str]] = []

    my_so_pct = _safe_float(snap.get("my_so_pct"), default=float("nan"))
    my_so_wins = _safe_int(snap.get("my_so_wins"), default=0)
    my_so_total = _safe_int(snap.get("my_so_total"), default=0)
    opp_so_pct = _safe_float(snap.get("opp_so_pct"), default=float("nan"))
    opp_so_wins = _safe_int(snap.get("opp_so_wins"), default=0)
    opp_so_total = _safe_int(snap.get("opp_so_total"), default=0)
    bp_pct = _safe_float(snap.get("bp_pct"), default=float("nan"))
    bp_wins = _safe_int(snap.get("bp_wins"), default=0)
    bp_total = _safe_int(snap.get("bp_total"), default=0)
    hot_eff_pct = _safe_float(snap.get("hot_eff_pct"), default=float("nan"))
    hot_attempts = _safe_int(snap.get("hot_attempts"), default=0)
    weak_rx_pct = _safe_float(snap.get("weak_rx_pos_pct"), default=float("nan"))
    weak_rx_attempts = _safe_int(snap.get("weak_rx_attempts"), default=0)

    if (
        _isfinite(my_so_pct)
        and my_so_total >= TOP_BAR_THRESHOLDS["alert_min_total"]
        and my_so_pct < TOP_BAR_THRESHOLDS["alert_my_so_bad_pct"]
    ):
        alerts.append(("bad", f"Nasz SO alarm: {my_so_wins}/{my_so_total}"))
    if (
        _isfinite(opp_so_pct)
        and opp_so_total >= TOP_BAR_THRESHOLDS["alert_min_total"]
        and opp_so_pct > TOP_BAR_THRESHOLDS["alert_opp_so_bad_pct"]
    ):
        alerts.append(("bad", f"Rywal sideoutuje: {opp_so_wins}/{opp_so_total}"))
    if (
        _isfinite(bp_pct)
        and bp_total >= TOP_BAR_THRESHOLDS["alert_min_total"]
        and bp_pct < TOP_BAR_THRESHOLDS["alert_bp_bad_pct"]
    ):
        alerts.append(("bad", f"BP nie pracuje: {bp_wins}/{bp_total}"))
    if (
        _isfinite(weak_rx_pct)
        and weak_rx_attempts >= TOP_BAR_THRESHOLDS["alert_min_rx_attempts"]
        and weak_rx_pct <= TOP_BAR_THRESHOLDS["alert_weak_rx_good_pct"]
    ):
        alerts.append(("good", f"Celuj w {snap.get('weak_rx', '—')}: {LIVE_LABELS['receiver_pos_pct']} {weak_rx_pct:.0f}%"))
    if (
        _isfinite(hot_eff_pct)
        and hot_attempts >= TOP_BAR_THRESHOLDS["alert_min_hot_attempts"]
        and hot_eff_pct >= TOP_BAR_THRESHOLDS["alert_hot_eff_good_pct"]
    ):
        alerts.append(("good", f"Graj {snap.get('hot', '—')}: Eff {hot_eff_pct:.0f}%"))
    if snap.get("server_team") == snap.get("focus_team") and str(snap.get("server") or "—") != "—":
        alerts.append(("info", f"Serwuje {snap.get('server')}"))

    if not alerts:
        return [("neutral", "Brak mocnego sygnału live.")]
    priority = {"bad": 0, "good": 1, "warn": 2, "info": 3, "neutral": 4}
    alerts = sorted(alerts, key=lambda x: priority.get(x[0], 99))
    return alerts[:4]


def _top_command_bar_what_now(snap: dict) -> list[tuple[str, str]]:
    lines: list[tuple[str, str]] = []

    weak_rx = str(snap.get("weak_rx") or "—").strip()
    weak_rx_pct = _safe_float(snap.get("weak_rx_pos_pct"), default=float("nan"))
    weak_rx_attempts = _safe_int(snap.get("weak_rx_attempts"), default=0)
    hot = str(snap.get("hot") or "—").strip()
    hot_eff_pct = _safe_float(snap.get("hot_eff_pct"), default=float("nan"))
    hot_attempts = _safe_int(snap.get("hot_attempts"), default=0)
    setter_read = str(snap.get("setter_block_read") or "—").strip()
    opp_read = str(snap.get("opp_block_read") or "—").strip()
    my_so_pct = _safe_float(snap.get("my_so_pct"), default=float("nan"))
    bp_pct = _safe_float(snap.get("bp_pct"), default=float("nan"))

    if weak_rx not in {"", "—"} and _isfinite(weak_rx_pct) and weak_rx_attempts >= TOP_BAR_THRESHOLDS["alert_min_rx_attempts"]:
        lines.append(("good", f"Serve: {weak_rx}"))
    if hot not in {"", "—"} and hot_attempts >= TOP_BAR_THRESHOLDS["alert_min_hot_attempts"]:
        eff_txt = f" ({hot_eff_pct:.0f}% Eff)" if _isfinite(hot_eff_pct) else ""
        lines.append(("good", f"Go-to: {hot}{eff_txt}"))
    if setter_read not in {"", "—"}:
        lines.append(("warn", f"Read: Setter on block {setter_read}"))
    elif opp_read not in {"", "—"}:
        lines.append(("warn", f"Read: Opposite on block {opp_read}"))
    if _isfinite(my_so_pct) and my_so_pct < TOP_BAR_THRESHOLDS["alert_my_so_bad_pct"]:
        lines.append(("bad", "Stabilizuj pierwszy sideout"))
    if _isfinite(bp_pct) and bp_pct < TOP_BAR_THRESHOLDS["alert_bp_bad_pct"]:
        lines.append(("warn", "Podnieś presję na zagrywce"))

    deduped: list[tuple[str, str]] = []
    seen: set[str] = set()
    for kind, txt in lines:
        if txt in seen:
            continue
        seen.add(txt)
        deduped.append((kind, txt))
    return deduped[:3] or [("neutral", "Brak jednej dominującej decyzji live.")]


def build_top_command_bar_html(snap: dict, *, compact: bool = False, html_escape=html.escape) -> str:
    cards_main = [
        ("score", "Wynik", snap.get("score"), snap.get("score_sub")),
        ("set", "Set", snap.get("set"), ""),
        ("rotation", "Rotacja", snap.get("rotation"), snap.get("rotation_sub")),
        ("server", "Kto zagrywa", snap.get("server"), snap.get("server_sub")),
        ("my_so", "Nasz SO last 6", snap.get("my_so"), snap.get("my_so_sub")),
        ("opp_so", "Ich SO last 6", snap.get("opp_so"), snap.get("opp_so_sub")),
        ("bp", "BP last 6", snap.get("bp"), snap.get("bp_sub")),
        ("hot", "Hot player", snap.get("hot"), snap.get("hot_sub")),
        ("weak_rx", LIVE_LABELS["weak_receiver_target"], snap.get("weak_rx"), snap.get("weak_rx_sub")),
    ]
    read_cards = [
        ("setter_block", "Setter on block", snap.get("setter_block_read"), snap.get("setter_block_sub")),
        ("opp_block", "Opposite on block", snap.get("opp_block_read"), snap.get("opp_block_sub")),
    ]
    compact_keys = {"score", "set", "rotation", "server", "my_so", "opp_so", "bp", "weak_rx"}
    cards = [c for c in cards_main if (c[0] in compact_keys)] if compact else cards_main
    grid_cols = 4
    responsive_cols = 4
    header_txt = html_escape(str(snap.get("focus_team") or "—"))
    opp_txt = html_escape(str(snap.get("opp_team") or "—"))
    what_now_html = build_what_now_html("What now", _top_command_bar_what_now(snap), html_escape=html_escape)
    alert_html = "".join(
        [
            f"<span class='cmdbar-chip cmdbar-chip-{html_escape(kind)}'>{html_escape(txt)}</span>"
            for kind, txt in top_command_bar_alerts(snap)
        ]
    )
    cards_html = "".join(
        [
            (
                f"<div class='cmdbar-card cmdbar-card-{top_command_bar_card_state(card_key, snap)}'>"
                f"<div class='cmdbar-label'>{html_escape(lbl)}</div>"
                f"<div class='cmdbar-value'>{html_escape(str(val or '—'))}</div>"
                f"<div class='cmdbar-sub'>{html_escape(str(sub or ''))}</div>"
                "</div>"
            )
            for card_key, lbl, val, sub in cards
        ]
    )
    reads_html = ""
    if not compact:
        reads_html = "".join(
            [
                (
                    f"<div class='cmdbar-card cmdbar-card-{top_command_bar_card_state(card_key, snap)} cmdbar-card-read'>"
                    f"<div class='cmdbar-label'>{html_escape(lbl)}</div>"
                    f"<div class='cmdbar-value'>{html_escape(str(val or '—'))}</div>"
                    f"<div class='cmdbar-sub'>{html_escape(str(sub or ''))}</div>"
                    "</div>"
                )
                for card_key, lbl, val, sub in read_cards
            ]
        )
    return textwrap.dedent(
        f"""
        <style>
        .cmdbar-head {{
          display:flex; align-items:center; gap:.5rem; margin:.1rem 0 .55rem 0;
          font-size:.88rem; opacity:.9;
        }}
        .cmdbar-grid {{
          display:grid; grid-template-columns:repeat({grid_cols}, minmax(118px, 1fr)); gap:.55rem; margin:0 0 1rem 0;
        }}
        .cmdbar-card {{
          min-height:74px; padding:.62rem .72rem; border-radius:16px;
          box-shadow:0 10px 30px rgba(2,6,23,.18);
        }}
        .cmdbar-read-grid {{
          display:grid; grid-template-columns:repeat(2, minmax(160px, 1fr)); gap:.55rem; margin:0 0 1rem 0;
        }}
        .cmdbar-card-read {{
          min-height:70px;
        }}
        .cmdbar-label {{
          font-size:.68rem; text-transform:uppercase; letter-spacing:.06em; color:#94a3b8; font-weight:700;
        }}
        .cmdbar-value {{
          margin-top:.28rem; font-size:1rem; font-weight:800; line-height:1.1; color:#f8fafc;
          word-break:break-word;
        }}
        .cmdbar-sub {{
          margin-top:.28rem; font-size:.72rem; color:#cbd5e1; min-height:.95rem;
        }}
        .cmdbar-alerts {{
          display:flex; flex-wrap:wrap; gap:.45rem; margin:0 0 1rem 0;
        }}
        .cmdbar-chip {{
          display:inline-flex; align-items:center; padding:.32rem .62rem; border-radius:9999px;
          font-size:.78rem; font-weight:700; border:1px solid rgba(148,163,184,.2);
        }}
        {build_semantic_ui_css(card_class="cmdbar-card", chip_class="cmdbar-chip", badge_class="cmdbar-badge")}
        @media (max-width: 1400px) {{
          .cmdbar-grid {{ grid-template-columns:repeat({responsive_cols}, minmax(150px, 1fr)); }}
        }}
        @media (max-width: 900px) {{
          .cmdbar-grid {{ grid-template-columns:repeat(2, minmax(150px, 1fr)); }}
        }}
        </style>
        <div class="cmdbar-head">
          <span class="cmdbar-badge">Dowodzenie Live</span>
          <span>{header_txt} vs {opp_txt}</span>
        </div>
        {what_now_html}
        <div class="cmdbar-grid">{cards_html}</div>
        {"<div class='cmdbar-read-grid'>" + reads_html + "</div>" if reads_html else ""}
        <div class="cmdbar-alerts">{alert_html}</div>
        """
    ).strip()


def top_command_bar_iframe_height(*, compact: bool = False) -> int:
    return 420 if compact else 720


INTERSET_BOX_STYLE = """
        <style>
        .interset-box{border:1px solid rgba(148,163,184,.22);border-radius:.9rem;padding:.8rem .9rem;background:rgba(255,255,255,.03);height:100%}
        .interset-box.good{box-shadow: inset 0 0 0 1px rgba(74,222,128,.22)}
        .interset-box.bad{box-shadow: inset 0 0 0 1px rgba(248,113,113,.22)}
        .interset-box.neutral{box-shadow: inset 0 0 0 1px rgba(59,130,246,.12)}
        .interset-title{font-weight:800;font-size:.95rem;margin-bottom:.45rem}
        .interset-list{margin:.1rem 0 0 0;padding-left:1rem}
        .interset-list li{margin:.18rem 0;color:var(--col-text,#e5e7eb)}
        .interset-mini{margin:.2rem 0 .6rem 0;font-size:.83rem;color:var(--col-subtext,#cbd5e1)}
        </style>
        """


def interset_box_html(title: str, items: list[str], cls: str, mini: str = "", *, html_escape=html.escape) -> str:
    lis = "".join([f"<li>{html_escape(x)}</li>" for x in items])
    mini_html = f"<div class='interset-mini'>{html_escape(mini)}</div>" if mini else ""
    return (
        f"<div class='interset-box {cls}'>"
        f"<div class='interset-title'>{html_escape(title)}</div>"
        f"{mini_html}"
        f"<ul class='interset-list'>{lis}</ul>"
        "</div>"
    )


def compact_df_height(n_rows: int, *, min_height: int = 120, max_height: int = 260) -> int:
    try:
        n = max(0, int(n_rows))
    except (TypeError, ValueError):
        n = 0
    return max(min_height, min(max_height, 42 + 35 * (n + 1)))
