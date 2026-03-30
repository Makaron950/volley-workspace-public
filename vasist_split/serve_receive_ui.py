from __future__ import annotations

import html
import re
import textwrap

import pandas as pd

from vasist_split.live_ui_theme import (
    LIVE_LABELS,
    receive_chip_label,
    receive_effect_background,
    receive_group_label,
    result_border_color,
)


def srv_token(raw: object) -> str:
    try:
        if pd.isna(raw):
            return ""
    except (TypeError, ValueError):
        pass
    try:
        num = pd.to_numeric(raw, errors="coerce")
        if pd.notna(num):
            fv = float(num)
            if abs(fv - round(fv)) < 1e-9:
                return str(int(round(fv)))
            return f"{fv:.1f}".rstrip("0").rstrip(".")
    except (TypeError, ValueError):
        pass
    s = str(raw).strip()
    return "" if s in {"", "nan", "None", "<NA>", "—"} else s


def srv_short_name(raw: object) -> str:
    s = srv_token(raw)
    return s.split()[-1] if s else ""


def srv_rx_group(raw: object) -> str:
    return receive_group_label(srv_token(raw))


def srv_rx_chip(raw: object) -> str:
    return receive_chip_label(srv_token(raw))


def srv_bg(raw: object) -> str:
    return receive_effect_background(srv_token(raw))


def srv_score_txt(row: pd.Series) -> str:
    sh = pd.to_numeric(row.get("score_home"), errors="coerce")
    sa = pd.to_numeric(row.get("score_away"), errors="coerce")
    if pd.notna(sh) and pd.notna(sa):
        return f"{int(sh)}:{int(sa)}"
    return "—:—"


def srv_speed_txt(raw: object) -> str:
    spd = pd.to_numeric(raw, errors="coerce")
    if pd.notna(spd):
        return f"{int(round(float(spd)))} km/h"
    return ""


def srv_pct_txt(raw: object) -> str:
    pct = pd.to_numeric(raw, errors="coerce")
    if pd.notna(pct):
        return f"{float(pct):.1f}%"
    return "—"


def srv_summary_text(rows_df: pd.DataFrame) -> str:
    if rows_df is None or rows_df.empty:
        return "—"
    won = int(pd.to_numeric(rows_df["point_for_server"], errors="coerce").fillna(0).astype(int).sum())
    total_local = int(len(rows_df))
    parts = [f"Pkt po zagrywce {won}/{total_local} ({(100.0 * won / max(total_local, 1)):.1f}%)"]
    for grp in [
        LIVE_LABELS["receiver_group_good"],
        LIVE_LABELS["receiver_group_warn"],
        LIVE_LABELS["receiver_group_bad"],
        LIVE_LABELS["receiver_group_none"],
    ]:
        grp_df = rows_df[rows_df["_rx_group"] == grp]
        if grp_df.empty:
            continue
        grp_w = int(pd.to_numeric(grp_df["point_for_server"], errors="coerce").fillna(0).astype(int).sum())
        parts.append(f"{grp} {grp_w}/{int(len(grp_df))}")
    return " | ".join(parts)


def build_serve_receive_live_html(
    recent_live: pd.DataFrame,
    *,
    team_pick: str,
    rx_pos_lookup: dict,
    norm_lookup_token_fn,
    html_escape=html.escape,
) -> str:
    tiles_html: list[str] = []
    for _, row in recent_live.iterrows():
        score_txt = srv_score_txt(row)
        set_txt = srv_token(row.get("setNumber")) or "?"
        server_no = srv_token(row.get("server_no"))
        server_short = srv_short_name(row.get("server_player")) or "?"
        zone_txt = srv_token(row.get("target_zone")) or "?"
        serve_eff = srv_token(row.get("serve_effect")) or "?"
        speed_txt = srv_speed_txt(row.get("serve_speed"))
        rx_chip = srv_rx_chip(row.get("rx_effect"))
        receiver_no = srv_token(row.get("receiver_no"))
        receiver_short = srv_short_name(row.get("receiver_player")) or "rywal"
        receiver_team = srv_token(row.get("receiver_team"))
        receiver_pos_pct = rx_pos_lookup.get((receiver_team, srv_token(row.get("receiver_player"))))
        receiver_meta_txt = f"{('#' + receiver_no + ' ') if receiver_no else ''}{receiver_short}".strip()
        receiver_line = f"{receiver_meta_txt or 'rywal'} • {LIVE_LABELS['receiver_pos_pct']} {srv_pct_txt(receiver_pos_pct)}"
        rot_rx = pd.to_numeric(row.get("receiver_setterAt"), errors="coerce")
        rot_rx_txt = f"R{int(rot_rx)}" if pd.notna(rot_rx) else "R?"
        won_raw = pd.to_numeric(row.get("point_for_server"), errors="coerce")
        won = bool(pd.notna(won_raw) and int(won_raw) == 1)
        result_txt = "PUNKT" if won else "BRAK"
        border_hex = result_border_color(won)
        bg_hex = srv_bg(row.get("rx_effect"))
        title_txt = f"{score_txt} • set {set_txt} • {rot_rx_txt}"
        player_txt = f"#{server_no} {server_short}".strip() if server_no else server_short
        meta_parts = [f"strefa {zone_txt}"]
        if speed_txt:
            meta_parts.append(speed_txt)
        meta_parts.append(f"S {serve_eff}")
        meta_txt = " • ".join(meta_parts)
        inner = (
            f"<div style='font-weight:650; opacity:.92'>{html_escape(title_txt)}</div>"
            f"<div class='srvx-badges'>"
            f"<span class='srvx-chip srvx-chip-dark'>{html_escape(rx_chip)}</span>"
            f"<span class='srvx-chip srvx-chip-light'>{html_escape(result_txt)}</span>"
            f"</div>"
            f"<div style='font-size:1.02rem; font-weight:700; margin:.12rem 0 .08rem'>{html_escape(player_txt or '?')}</div>"
            f"<div class='srvx-meta'>{html_escape(meta_txt)}</div>"
            f"<div class='srvx-meta'>{html_escape(receiver_line)}</div>"
        )
        tiles_html.append(
            (
                "<div class='srvx-tile' "
                f"style='background:{bg_hex};border:3px solid {border_hex};"
                "padding:.55rem .7rem;border-radius:.8rem;color:#0a0a0a;'>"
                f"{inner}</div>"
            )
        )

    recent_row_id = f"srvx-row-{re.sub(r'[^a-z0-9]+', '-', norm_lookup_token_fn(team_pick)).strip('-') or 'team'}"
    return textwrap.dedent(
        f"""
<style>
.srvx-row {{
  display:flex;
  gap:.6rem;
  flex-wrap:nowrap;
  overflow-x:auto;
  padding:.35rem 0 .55rem;
  scrollbar-width:thin;
  scrollbar-color:#4b5563 #111827;
}}
.srvx-row::-webkit-scrollbar{{height:8px}}
.srvx-row::-webkit-scrollbar-track{{background:#111827}}
.srvx-row::-webkit-scrollbar-thumb{{background:#4b5563;border-radius:6px}}
.srvx-tile {{
  flex:0 0 auto;
  min-width:220px;
  max-width:220px;
  border-radius:.8rem;
  box-shadow:0 1px 0 rgba(0,0,0,.18) inset;
}}
.srvx-badges{{display:flex; gap:.35rem; margin:.18rem 0 .18rem}}
.srvx-chip{{
  display:inline-block;
  padding:.08rem .38rem;
  border-radius:999px;
  font-size:.76rem;
  font-weight:750;
}}
.srvx-chip-dark{{background:rgba(17,24,39,.88); color:#f8fafc}}
.srvx-chip-light{{background:rgba(255,255,255,.82); color:#111827}}
.srvx-meta{{margin:.04rem 0 .08rem; font-size:.88rem; opacity:.96}}
</style>
<div id="{recent_row_id}" class="srvx-row">{''.join(tiles_html)}</div>
<script>
(function(){{
  const row = document.getElementById('{recent_row_id}');
  if (!row) return;
  row.style.scrollBehavior = 'smooth';
  const scrollToEnd = () => {{
    try {{ row.scrollLeft = row.scrollWidth; }} catch(e) {{}}
  }};
  scrollToEnd();
  const obs = new MutationObserver(() => scrollToEnd());
  obs.observe(row, {{ childList: true }});
  window.addEventListener('load', scrollToEnd);
}})();
</script>
"""
    ).strip()
