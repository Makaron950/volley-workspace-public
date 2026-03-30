from __future__ import annotations

import html

from vasist_split.live_ui_theme import build_semantic_ui_css


QUICK_INSIGHTS_STYLE = """
<style>
.insight-badge{
  display:flex; gap:.5rem; align-items:flex-start; padding:.50rem .65rem; margin:.25rem 0;
  border-radius:.75rem; font-size:.92rem; line-height:1.25; border:1px solid rgba(140,140,160,.18);
  opacity: 0; transform: translateY(4px); animation: insightIn .4s ease-out forwards;
}
.insight-emoji{ font-size:1.05rem; width:1.3rem; text-align:center; margin-top:.05rem; }
.insight-text{ flex:1; }
.insight-meta{ font-size:.78rem; opacity:.8 }
@keyframes insightIn { to { opacity: 1; transform: none; } }
""" + build_semantic_ui_css(chip_class="insight-badge") + """
</style>
"""

INSIGHT_EMOJI = {"good": "✅", "warn": "⚠️", "bad": "⛔️", "info": "ℹ️"}


def build_quick_insight_badge_html(item: dict, *, emoji_map: dict | None = None) -> str:
    emo = (emoji_map or INSIGHT_EMOJI).get(item.get("sev"), "•")
    sev = html.escape(str(item.get("sev", "info")))
    msg = str(item.get("msg", ""))
    meta = html.escape(str(item.get("meta", "")))
    return (
        f"<div class='insight-badge insight-badge-{sev}'>"
        f"<div class='insight-emoji'>{emo}</div>"
        f"<div class='insight-text'>{msg}<div class='insight-meta'>{meta}</div></div>"
        f"</div>"
    )


def build_quick_insights_export_lines(
    insights: list[dict], *, emoji_map: dict | None = None
) -> list[str]:
    emap = emoji_map or INSIGHT_EMOJI
    lines: list[str] = []
    for item in insights:
        emo = emap.get(item.get("sev"), "•")
        msg = str(item.get("msg", ""))
        meta = str(item.get("meta", ""))
        lines.append(f"{emo} {msg}  [{meta}]")
    return lines
