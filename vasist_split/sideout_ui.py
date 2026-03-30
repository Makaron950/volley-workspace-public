from __future__ import annotations

import html
import textwrap
from collections import Counter

from vasist_split.live_ui_theme import LIVE_LABELS


def sideout_summary_text(tiles_list: list[dict]) -> str:
    if not tiles_list:
        return "—"
    total = len(tiles_list)
    wins = int(sum(int(bool(t.get("won"))) for t in tiles_list))
    pct = round(100.0 * wins / total, 1) if total else 0.0
    parts = [f"SO {wins}/{total} ({pct:.1f}%)"]
    grp_map = {
        "R#+": LIVE_LABELS["receiver_group_good"],
        "R!": LIVE_LABELS["receiver_group_warn"],
        "R-/=": LIVE_LABELS["receiver_group_bad"],
        "R?": LIVE_LABELS["receiver_group_unknown"],
    }
    for grp in ["R#+", "R!", "R-/=", "R?"]:
        grp_rows = [t for t in tiles_list if str(t.get("rx_group")) == grp]
        if not grp_rows:
            continue
        grp_w = int(sum(int(bool(t.get("won"))) for t in grp_rows))
        parts.append(f"{grp_map.get(grp, grp)} {grp_w}/{len(grp_rows)}")
    return " | ".join(parts)


def sideout_focus_sentence(
    focus_tiles: list[dict],
    setter_front_tiles: list[dict],
    opposite_block_tiles: list[dict],
) -> str:
    def _top_read(rows: list[dict]) -> str:
        if not rows:
            return "—"
        seq = []
        for row in rows:
            attack_sig = str(row.get("attack_sig") or "").strip()
            if attack_sig:
                seq.append(attack_sig)
                continue
            base = str(row.get("base") or "").strip()
            typ = str(row.get("typ") or "").strip()
            txt = f"{base}{typ}".strip()
            if txt:
                seq.append(txt)
        if not seq:
            return "—"
        top_val, top_n = Counter(seq).most_common(1)[0]
        pct = round(100.0 * top_n / max(len(rows), 1), 1)
        return f"{top_val} ({pct:.0f}%)"

    if not focus_tiles and not setter_front_tiles and not opposite_block_tiles:
        return "—"

    total = len(focus_tiles)
    wins = int(sum(int(bool(t.get("won"))) for t in focus_tiles))
    parts = []
    if total > 0:
        parts.append(f"My SO {wins}/{total}")
    parts.append(f"Setter front: {_top_read(setter_front_tiles)}")
    parts.append(f"Opp block: {_top_read(opposite_block_tiles)}")
    return " • ".join(parts)


def sideout_tile_html(tile: dict, *, html_escape=html.escape) -> str:
    base_typ = f"{tile.get('base', '')}{tile.get('typ', '') or ''}".strip()
    top = f"{tile.get('score', '?')} • {base_typ or '—'} • rot {tile.get('rot', '?')}"
    rx_eff_txt = str(tile.get("rx_eff") or "").strip()
    rx_chip = f"R{rx_eff_txt}" if rx_eff_txt and rx_eff_txt != "nan" else "R?"
    status_txt = str(tile.get("status_text") or "")
    reason_txt = str(tile.get("status_reason") or "")
    flow_txt = str(tile.get("flow") or "—")
    comb = tile.get("comb_str") or tile.get("comb") or "—"
    dir_sym = tile.get("dir") or ""
    eff_txt = str(tile.get("eff") or "").strip()
    rec_txt = str(tile.get("rec_short") or "").strip()
    attack_sig = str(tile.get("attack_sig") or "").strip()
    combo_tail = " ".join(x for x in [comb, dir_sym, eff_txt] if str(x).strip())
    if attack_sig and combo_tail:
        combo_line = (
            f"<div class='tile-rec'><span style='font-weight:750'>{html_escape(attack_sig)}</span>"
            f" <span style='opacity:.92'>• {html_escape(combo_tail)}</span></div>"
        )
    elif attack_sig:
        combo_line = f"<div class='tile-rec'><span style='font-weight:750'>{html_escape(attack_sig)}</span></div>"
    else:
        combo_line = (
            f"<div class='tile-rec'><span style='font-weight:650'>{html_escape(str(comb))}</span>"
            f" <span>{html_escape(str(dir_sym))}</span> <span>{html_escape(str(eff_txt))}</span></div>"
        )

    inner = (
        f"<div style='font-weight:650; opacity:.92'>{html_escape(top)}</div>"
        f"<div class='tile-badges'>"
        f"<span class='tile-chip tile-chip-dark'>{html_escape(rx_chip)}</span>"
        f"<span class='tile-chip tile-chip-light'>{html_escape(status_txt)}</span>"
        f"</div>"
        f"<div style='font-size:1.02rem; font-weight:700; margin:.12rem 0 .08rem'>{html_escape(flow_txt)}</div>"
        f"<div class='tile-rec'>{html_escape(('R: ' + rec_txt) if rec_txt else '')}</div>"
        f"{combo_line}"
        f"<div class='tile-reason'>{html_escape(reason_txt)}</div>"
    )
    bg = tile.get("bg", "#e5e7eb")
    border = tile.get("border", "#6b7280")
    return (
        f"<div class='tl-tile' "
        f"style='background:{bg};border:3px solid {border};"
        f"padding:.55rem .7rem;border-radius:.8rem;color:#0a0a0a;'>"
        f"{inner}</div>"
    )


def build_sideout_tiles_row_html(
    tiles_list: list[dict],
    *,
    key: str,
    html_escape=html.escape,
) -> str:
    def _coerce_tile(item) -> str:
        s = str(item)
        if "class='tl-tile'" in s or 'class="tl-tile"' in s:
            return s
        return f"<div class='tl-tile'>{s}</div>"

    html_tiles = "".join(
        sideout_tile_html(t, html_escape=html_escape) if isinstance(t, dict) else _coerce_tile(t)
        for t in tiles_list
    )
    row_id = f"tl-row-{key}"
    css = textwrap.dedent(
        """
<style>
.tl-row{
  display:flex;
  gap:.6rem;
  flex-wrap:nowrap;
  overflow-x:auto;
  padding:.35rem 0 .55rem;
  scrollbar-width:thin;
  scrollbar-color:#4b5563 #111827;
}
.tl-row::-webkit-scrollbar{height:8px}
.tl-row::-webkit-scrollbar-track{background:#111827}
.tl-row::-webkit-scrollbar-thumb{background:#4b5563;border-radius:6px}
.tl-tile{
  flex:0 0 auto;
  min-width:228px;
  max-width:228px;
  border-radius:.8rem;
  box-shadow:0 1px 0 rgba(0,0,0,.18) inset;
}
.tile-rec{margin:.04rem 0 .08rem; font-size:.88rem; opacity:.96}
.tile-reason{margin-top:.12rem; font-size:.85rem; font-weight:700; opacity:.98}
.tile-badges{display:flex; gap:.35rem; margin:.18rem 0 .18rem}
.tile-chip{
  display:inline-block;
  padding:.08rem .38rem;
  border-radius:999px;
  font-size:.76rem;
  font-weight:750;
}
.tile-chip-dark{background:rgba(17,24,39,.88); color:#f8fafc}
.tile-chip-light{background:rgba(255,255,255,.82); color:#111827}
</style>
"""
    ).strip()
    return textwrap.dedent(
        f"""{css}
<div id=\"{row_id}\" class=\"tl-row\">{html_tiles}</div>
<script>
(function(){{
  const row = document.getElementById('{row_id}');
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
