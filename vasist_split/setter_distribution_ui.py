from __future__ import annotations

import html

import pandas as pd


VS_SHEET_STYLE = """
<style>
.vs-sheet-section{margin:.55rem 0 1rem;}
.vs-sheet-group-title{font-weight:800;font-size:.92rem;color:#e5e7eb;margin:.15rem 0 .45rem;}
.vs-sheet-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:.75rem;margin:.2rem 0 .6rem;}
.vs-sheet-card{border:1px solid rgba(148,163,184,.55);border-radius:.8rem;overflow:hidden;background:rgba(255,255,255,.02);}
.vs-sheet-title{padding:.45rem .65rem;background:#84aee8;color:#0f172a;font-weight:800;font-size:.9rem;}
.vs-sheet-table{width:100%;border-collapse:collapse;font-size:.82rem;}
.vs-sheet-table th,.vs-sheet-table td{border:1px solid rgba(15,23,42,.25);padding:.28rem .38rem;text-align:center;color:#111827;}
.vs-sheet-table thead th{background:#f3f4f6;font-weight:750;}
.vs-meta-card{border:1px solid rgba(148,163,184,.55);border-radius:.8rem;overflow:hidden;background:rgba(255,255,255,.02);}
.vs-meta-head{padding:.45rem .65rem;background:#f2c48d;color:#111827;font-weight:800;font-size:.9rem;}
.vs-meta-row{display:flex;justify-content:space-between;gap:.5rem;padding:.42rem .6rem;border-top:1px solid rgba(148,163,184,.18);}
.vs-meta-key{color:#cbd5e1;font-size:.82rem;font-weight:650;}
.vs-meta-val{color:#f8fafc;font-size:.84rem;font-weight:750;text-align:right;}
</style>
"""


def _safe_int(value, default=0) -> int:
    try:
        if pd.isna(value):
            return int(default)
    except (TypeError, ValueError):
        pass
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return int(default)


def build_vs_matrix_df(src_df: pd.DataFrame) -> pd.DataFrame:
    row_order = ["F", "C", "B", "P"]
    base_order = ["K1", "K7", "K2"]
    work = src_df.copy()
    if work.empty:
        work = pd.DataFrame(columns=["vs_target", "vs_base"])
    g = (
        work.groupby(["vs_target", "vs_base"], observed=True)
        .size()
        .unstack(fill_value=0)
    )
    g = g.reindex(index=row_order, fill_value=0)
    for bc in base_order:
        if bc not in g.columns:
            g[bc] = 0
    g = g[base_order].copy()
    g.insert(0, "TOT.", g.sum(axis=1))
    g = g.reset_index().rename(columns={"vs_target": ""})
    total_row = {
        "": "TOT.",
        "TOT.": int(g["TOT."].sum()),
        "K1": int(g["K1"].sum()),
        "K7": int(g["K7"].sum()),
        "K2": int(g["K2"].sum()),
    }
    return pd.concat([g, pd.DataFrame([total_row])], ignore_index=True)


def build_vs_matrix_html(src_df: pd.DataFrame, title: str, *, html_escape=html.escape) -> str:
    tbl = build_vs_matrix_df(src_df)
    row_colors = {
        "F": "#dcebd5",
        "C": "#efdfc9",
        "B": "#efcfd0",
        "P": "#d6e8f6",
        "TOT.": "#f2f2f2",
    }
    parts = [
        "<div class='vs-sheet-card'>",
        f"<div class='vs-sheet-title'>{html_escape(title)}</div>",
        "<table class='vs-sheet-table'>",
        "<thead><tr><th></th><th>TOT.</th><th>K1</th><th>K7</th><th>K2</th></tr></thead><tbody>",
    ]
    for _, rr in tbl.iterrows():
        row_key = str(rr.get("") or "").strip()
        bg = row_colors.get(row_key, "#ffffff")
        style = f"background:{bg};"
        if row_key == "TOT.":
            style += "font-weight:700;color:#b91c1c;"
        parts.append(
            "<tr>"
            f"<td style='{style}'>{html_escape(row_key)}</td>"
            f"<td style='{style}'>{_safe_int(rr.get('TOT.'), default=0)}</td>"
            f"<td style='{style}'>{_safe_int(rr.get('K1'), default=0)}</td>"
            f"<td style='{style}'>{_safe_int(rr.get('K7'), default=0)}</td>"
            f"<td style='{style}'>{_safe_int(rr.get('K2'), default=0)}</td>"
            "</tr>"
        )
    parts.append("</tbody></table></div>")
    return "".join(parts)


def build_vs_meta_card_html(team_label: str, meta_rows: list[tuple[str, str]], *, html_escape=html.escape) -> str:
    parts = [
        "<div class='vs-meta-card'>",
        f"<div class='vs-meta-head'>{html_escape(team_label)}</div>",
    ]
    for k, v in meta_rows:
        parts.append(
            "<div class='vs-meta-row'>"
            f"<div class='vs-meta-key'>{html_escape(str(k))}</div>"
            f"<div class='vs-meta-val'>{html_escape(str(v))}</div>"
            "</div>"
        )
    parts.append("</div>")
    return "".join(parts)


def build_vs_sections_html(context_groups: list[tuple[str, list[tuple[str, pd.DataFrame]]]], *, html_escape=html.escape) -> str:
    html_parts: list[str] = []
    for group_title, cards in context_groups:
        html_parts.append("<div class='vs-sheet-section'>")
        html_parts.append(
            f"<div class='vs-sheet-group-title'>{html_escape(group_title)}</div>"
        )
        html_parts.append("<div class='vs-sheet-grid'>")
        for card_title, ctx_df in cards:
            html_parts.append(build_vs_matrix_html(ctx_df, card_title, html_escape=html_escape))
        html_parts.append("</div></div>")
    return "".join(html_parts)
