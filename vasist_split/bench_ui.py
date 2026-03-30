from __future__ import annotations

import numpy as np
import textwrap

from vasist_split.live_ui_theme import build_semantic_ui_css, build_what_now_html


def build_bench_coach_call_html(
    coach_call: str,
    coach_level: str,
    *,
    panel: str,
    muted: str,
    text: str,
    accent: str,
    good_col: str,
    warn_col: str,
    bad_col: str,
    html_escape,
) -> str:
    chip_parts = [p.strip() for p in str(coach_call or "").split("•") if p.strip()]
    return build_what_now_html(
        "What now",
        [(coach_level, part) for part in (chip_parts[:3] or [str(coach_call or "—").strip()])],
        html_escape=html_escape,
    )


def build_bench_rotation_cards_html(
    *,
    rot_order: list[int],
    so_map: dict,
    bp_map: dict,
    rot_me,
    best_rot,
    worst_rot,
    scalar_float,
    scalar_int,
    fmt_pct_fn,
    panel: str,
    border: str,
    text: str,
    muted: str,
    accent: str,
    good_col: str,
    bad_col: str,
) -> str:
    cards = []
    for r in rot_order:
        so = so_map.get(r, {})
        bp = bp_map.get(r, {})
        so_pct = scalar_float(so.get("pct"), default=np.nan)
        so_n = scalar_int(so.get("n"), default=0)
        bp_pct = scalar_float(bp.get("pct"), default=np.nan)
        bp_n = scalar_int(bp.get("n"), default=0)

        badges = []
        if r == rot_me:
            badges.append("<span class='rot-badge now'>NOW</span>")
        if r == best_rot:
            badges.append("<span class='rot-badge rot-badge-good'>BEST</span>")
        if r == worst_rot:
            badges.append("<span class='rot-badge rot-badge-bad'>WARN</span>")

        if r == rot_me:
            bcol = accent
            bwidth = "2px"
        elif r == best_rot:
            bcol = good_col
            bwidth = "2px"
        elif r == worst_rot:
            bcol = bad_col
            bwidth = "2px"
        else:
            bcol = border
            bwidth = "1px"

        cards.append(
            textwrap.dedent(
                f"""
            <div class='rot-card' style='border:{bwidth} solid {bcol}; background:{panel};'>
              <div class='rot-head'>
                <div class='rot-title' style='color:{text};'>P{r}</div>
                <div class='rot-badges'>{"".join(badges)}</div>
              </div>
              <div class='rot-line' style='color:{muted};'>SO <b style='color:{text};'>{fmt_pct_fn(so_pct)}</b> <span class='rot-n'>(n={so_n})</span></div>
              <div class='rot-line' style='color:{muted};'>BP <b style='color:{text};'>{fmt_pct_fn(bp_pct)}</b> <span class='rot-n'>(n={bp_n})</span></div>
            </div>
                """
            ).strip()
        )

    css = textwrap.dedent(
        f"""
<style>
.rot-grid{{display:grid; grid-template-columns: repeat(6, 1fr); gap:.45rem;}}
.rot-card{{border-radius:.85rem; padding:.55rem .55rem .5rem; min-height:88px; box-shadow: 0 6px 16px rgba(0,0,0,.10) inset;}}
.rot-head{{display:flex; align-items:flex-start; justify-content:space-between; gap:.35rem; margin-bottom:.18rem;}}
.rot-title{{font-weight:800; font-size:1.0rem;}}
.rot-badges{{display:flex; gap:.2rem; flex-wrap:wrap; justify-content:flex-end;}}
.rot-badge{{display:inline-flex; align-items:center; padding:.08rem .34rem; border-radius:.6rem; font-size:.62rem; font-weight:900; border:1px solid rgba(255,255,255,.14);}}
.rot-badge.now{{background:rgba(14,165,233,.16); color:{text}; border-color:rgba(56,189,248,.22);}}
.rot-line{{font-size:.82rem; line-height:1.15;}}
.rot-n{{opacity:.9; font-size:.78rem;}}
{build_semantic_ui_css(chip_class="rot-badge")}
</style>
"""
    ).strip()
    return css + "<div class='rot-grid'>" + "".join(cards) + "</div>"


def build_bench_momentum_html(
    mm,
    *,
    team_sym: str,
    html_escape,
    muted: str,
    text: str,
) -> str:
    items = []
    if mm is not None and not getattr(mm, "empty", True):
        for _, rr in mm.iterrows():
            w = str(rr.get("winner", "")).strip()
            score = str(rr.get("score", "—"))
            if w in {"*", "a"}:
                cls = "win" if w == team_sym else "loss"
                lbl = "W" if w == team_sym else "L"
            else:
                cls = "unk"
                lbl = "?"
            items.append(
                f"<div class='mom-item {cls}' title='{html_escape(score)}'><div class='mom-dot'>{lbl}</div><div class='mom-score'>{html_escape(score)}</div></div>"
            )

    css = textwrap.dedent(
        f"""
<style>
.mom-wrap{{border:1px solid var(--col-panel-border, rgba(255,255,255,.14)); border-radius:.9rem; background: var(--col-panel-soft, rgba(255,255,255,.06)); padding:.55rem .55rem .45rem;}}
.mom-row{{display:flex; gap:.35rem; flex-wrap:nowrap; overflow-x:auto; padding-bottom:.2rem;}}
.mom-item{{flex:0 0 auto; width:54px; text-align:center;}}
.mom-dot{{border-radius:.65rem; padding:.32rem 0; font-weight:900; font-size:.95rem; border:1px solid rgba(255,255,255,.16);}}
.mom-score{{font-size:.68rem; opacity:.92; margin-top:.22rem; color:{muted};}}
.mom-item.win .mom-dot{{background: rgba(22,163,74,.16); color:{text}; border-color:rgba(74,222,128,.22);}}
.mom-item.loss .mom-dot{{background: rgba(220,38,38,.16); color:{text}; border-color:rgba(248,113,113,.22);}}
.mom-item.unk .mom-dot{{background: rgba(156,163,175,.18); color:{text};}}
.mom-row::-webkit-scrollbar{{height:6px}}
.mom-row::-webkit-scrollbar-thumb{{background:#4b5563;border-radius:6px}}
</style>
"""
    ).strip()
    return css + "<div class='mom-wrap'><div class='mom-row'>" + "".join(items) + "</div></div>"
