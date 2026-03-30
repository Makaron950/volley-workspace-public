from __future__ import annotations

import html
import textwrap

from vasist_split.live_ui_theme import LIVE_LABELS, build_semantic_ui_css, build_what_now_html


def build_plan_reality_html(summary: dict, *, compact: bool = False, html_escape=html.escape) -> str:
    def _state(key: str) -> str:
        return html_escape(str(summary.get(f"{key}_state") or "neutral"))

    def _value(key: str) -> str:
        return html_escape(str(summary.get(f"{key}_value") or "—"))

    def _sub(key: str) -> str:
        return html_escape(str(summary.get(f"{key}_sub") or ""))

    cards_all = [
        ("adherence", "Plan adherence"),
        ("drift", "Top drift"),
        ("rotation", LIVE_LABELS["worst_receiver_rotation"]),
        ("weak_rx", LIVE_LABELS["weak_receiver_target"]),
        ("setter_block", "Setter on block"),
        ("opp_block", "Opposite on block"),
    ]
    compact_keys = {"adherence", "drift", "weak_rx"}
    cards = [c for c in cards_all if (c[0] in compact_keys)] if compact else cards_all
    grid_cols = 3 if compact else 3
    responsive_cols = 3
    cards_html = "".join(
        [
            (
                f"<div class='pvr-card pvr-card-{_state(key)}'>"
                f"<div class='pvr-label'>{html_escape(label)}</div>"
                f"<div class='pvr-value'>{_value(key)}</div>"
                f"<div class='pvr-sub'>{_sub(key)}</div>"
                "</div>"
            )
            for key, label in cards
        ]
    )

    call_lines = summary.get("reality_call_lines") or []
    calls_html = "".join([f"<li>{html_escape(str(line))}</li>" for line in call_lines])
    calls_what_now_html = build_what_now_html(
        "What now",
        [("warn", str(line)) for line in call_lines[:3]],
        html_escape=html_escape,
    )
    focus_txt = html_escape(str(summary.get("focus_team") or "—"))
    opp_txt = html_escape(str(summary.get("opp_team") or "—"))
    scope_txt = html_escape(str(summary.get("scope_label") or ""))
    scope_html = f"<span class='pvr-scope'>{scope_txt}</span>" if scope_txt else ""
    summary_parts = []
    if str(summary.get("adherence_value") or "—") not in {"", "—"}:
        summary_parts.append(f"Plan {summary.get('adherence_value')}")
    if str(summary.get("drift_value") or "—") not in {"", "—"}:
        summary_parts.append(f"Drift {summary.get('drift_value')}")
    if str(summary.get("weak_rx_value") or "—") not in {"", "—"}:
        summary_parts.append(f"Target {summary.get('weak_rx_value')}")
    if call_lines:
        summary_parts.append(str(call_lines[0]))
    summary_txt = html_escape(" • ".join(summary_parts[:4]) if summary_parts else "Brak mocnego sygnału live.")

    return textwrap.dedent(
        f"""
    <style>
    .pvr-head {{
      display:flex; align-items:center; gap:.55rem; margin:.1rem 0 .55rem 0;
      font-size:.88rem; opacity:.92; flex-wrap:wrap;
    }}
    .pvr-scope {{
      display:inline-flex; align-items:center; padding:.16rem .5rem; border-radius:9999px;
      background:rgba(148,163,184,.10); border:1px solid rgba(148,163,184,.16); color:#cbd5e1;
    }}
    .pvr-grid {{
      display:grid; grid-template-columns:repeat({grid_cols}, minmax(120px, 1fr)); gap:.55rem; margin:0 0 .8rem 0;
    }}
    .pvr-summary {{
      margin:0 0 .55rem 0; padding:.5rem .7rem; border-radius:12px;
      background:rgba(255,255,255,.04); border:1px solid rgba(148,163,184,.18);
      color:#e2e8f0; font-size:.86rem;
    }}
    .pvr-card {{
      min-height:88px; padding:.72rem .78rem; border-radius:16px;
      box-shadow:0 10px 30px rgba(2,6,23,.18);
    }}
    .pvr-label {{
      font-size:.68rem; text-transform:uppercase; letter-spacing:.06em; color:#94a3b8; font-weight:700;
    }}
    .pvr-value {{
      margin-top:.34rem; font-size:1.08rem; font-weight:800; line-height:1.12; color:#f8fafc;
      word-break:break-word;
    }}
    .pvr-sub {{
      margin-top:.34rem; font-size:.74rem; color:#cbd5e1; min-height:1.05rem;
    }}
    .pvr-call {{
      border:1px solid rgba(148,163,184,.22); border-radius:16px; padding:.8rem .95rem;
      background:rgba(255,255,255,.03); margin:0 0 .35rem 0;
    }}
    .pvr-call-title {{
      font-size:.9rem; font-weight:800; margin:0 0 .35rem 0; color:#f8fafc;
    }}
    .pvr-call ul {{
      margin:.15rem 0 0 0; padding-left:1rem;
    }}
    .pvr-call li {{
      margin:.18rem 0; color:#e2e8f0;
    }}
    {build_semantic_ui_css(card_class="pvr-card", badge_class="pvr-badge")}
    @media (max-width: 1400px) {{
      .pvr-grid {{ grid-template-columns:repeat({responsive_cols}, minmax(150px, 1fr)); }}
    }}
    @media (max-width: 900px) {{
      .pvr-grid {{ grid-template-columns:repeat(2, minmax(150px, 1fr)); }}
    }}
    </style>
    <div class="pvr-head">
      <span class="pvr-badge">Plan vs Reality</span>
      <span>{focus_txt} vs {opp_txt}</span>
      {scope_html}
    </div>
    <div class="pvr-summary"><b>Summary:</b> {summary_txt}</div>
    {calls_what_now_html if compact else ""}
    <div class="pvr-grid">{cards_html}</div>
    {"" if compact else f"<div class='pvr-call'><div class='pvr-call-title'>Reality call</div><ul>{calls_html}</ul></div>"}
        """
    ).strip()


def plan_reality_iframe_height(*, compact: bool = False) -> int:
    return 320 if compact else 620
