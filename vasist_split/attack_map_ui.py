from __future__ import annotations

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd

from vasist_split.attack_map_data import (
    build_attack_endzone_agg,
    build_attack_map_agg,
)


ATTACK_MAP_TARGET_ORDER = ["F", "C", "B", "P", "S", "?"]
ATTACK_MAP_EFFECT_MODES = [
    "Wszystkie",
    "Tylko punkty (#)",
    "Tylko błędy/bloki (=/)",
]
ATTACK_MAP_VIEW_MODES = [
    "Flow start→end",
    "Heat endZone",
    "AR vs Kontra",
]

_ZONES_OPP = {
    1: (7.5, 15.0),
    6: (4.5, 15.0),
    5: (1.5, 15.0),
    9: (7.5, 12.0),
    8: (4.5, 12.0),
    7: (1.5, 12.0),
    2: (7.5, 10.5),
    3: (4.5, 10.5),
    4: (1.5, 10.5),
}

_ZONES_OUR = {
    1: (7.5, 3.0),
    6: (4.5, 3.0),
    5: (1.5, 3.0),
    9: (7.5, 6.0),
    8: (4.5, 6.0),
    7: (1.5, 6.0),
    2: (7.5, 7.5),
    3: (4.5, 7.5),
    4: (1.5, 7.5),
}
_ZONE_OPP_DISPLAY = {
    5: 1,
    6: 6,
    1: 5,
    7: 9,
    8: 8,
    9: 7,
    4: 2,
    3: 3,
    2: 4,
}
_ZONE_OPP_PLOT = {v: k for k, v in _ZONE_OPP_DISPLAY.items()}

def _draw_court(ax):
    court = mpatches.Rectangle(
        (0, 0), 9, 18, linewidth=2.0, edgecolor="#e5e7eb", facecolor="#f2c4a7", zorder=0
    )
    ax.add_patch(court)

    for x in [3, 6]:
        ax.plot([x, x], [0, 18], color="#ffffff", linewidth=1.0, alpha=0.45, zorder=1)
    for y in [3, 6, 9, 12, 15]:
        lw = 2.6 if y == 9 else 1.0
        ax.plot(
            [0, 9],
            [y, y],
            color="#111827" if y == 9 else "#ffffff",
            linewidth=lw,
            alpha=0.95 if y == 9 else 0.45,
            zorder=1,
        )

    for z, (x, y) in _ZONES_OPP.items():
        ax.text(
            x,
            y + 0.32,
            str(_ZONE_OPP_DISPLAY.get(z, z)),
            ha="center",
            va="center",
            fontsize=8,
            color="#374151",
            alpha=0.8,
        )
    for z, (x, y) in _ZONES_OUR.items():
        ax.text(x, y - 0.32, str(z), ha="center", va="center", fontsize=8, color="#374151", alpha=0.8)


def build_attack_map_figure(
    agg_df: pd.DataFrame,
    *,
    title: str,
    subtitle: str = "",
):
    fig, ax = plt.subplots(figsize=(4.6, 8.2))
    fig.patch.set_facecolor("#0f1117")
    ax.set_facecolor("#0f1117")
    _draw_court(ax)

    if agg_df is not None and not agg_df.empty:
        d = agg_df.copy()
        d["attempts"] = pd.to_numeric(d["attempts"], errors="coerce").fillna(0)
        d["success_pct"] = pd.to_numeric(d["success_pct"], errors="coerce").fillna(0.0)
        d = d.sort_values(["attempts", "success_pct"], ascending=[True, True], kind="mergesort")
        max_attempts = max(float(d["attempts"].max()), 1.0)

        for _, row in d.iterrows():
            start_z = int(row["startZone"])
            end_z = int(row["endZone"])
            sx, sy = _ZONES_OPP[_ZONE_OPP_PLOT.get(start_z, start_z)]
            ex, ey = _ZONES_OUR[end_z]
            attempts = float(row["attempts"])
            pct = float(row["success_pct"])
            color = plt.cm.RdYlGn(np.clip(pct / 100.0, 0.0, 1.0))
            lw = 1.2 + 4.8 * (attempts / max_attempts)
            mscale = 10 + 14 * (attempts / max_attempts)

            arrow = mpatches.FancyArrowPatch(
                (sx, sy),
                (ex, ey),
                arrowstyle="-|>",
                mutation_scale=mscale,
                linewidth=lw,
                color=color,
                alpha=0.7,
                zorder=3,
                connectionstyle="arc3,rad=0.0",
            )
            ax.add_patch(arrow)

            ax.scatter(
                [ex],
                [ey],
                s=70 + 190 * (attempts / max_attempts),
                color=color,
                edgecolors="#111827",
                linewidths=1.1,
                alpha=0.85,
                zorder=4,
            )

            mx = sx + (ex - sx) * 0.55
            my = sy + (ey - sy) * 0.55
            label = f"{int(round(attempts))} • {pct:.0f}%"
            ax.text(
                mx,
                my,
                label,
                ha="center",
                va="center",
                fontsize=8,
                color="#f9fafb",
                bbox=dict(
                    boxstyle="round,pad=0.18",
                    facecolor="#111827",
                    edgecolor="#374151",
                    alpha=0.75,
                ),
                zorder=5,
            )

    ax.text(0.0, 18.7, title, fontsize=14, fontweight="bold", color="#f9fafb", ha="left")
    if subtitle:
        ax.text(0.0, 18.25, subtitle, fontsize=9, color="#cbd5e1", ha="left")

    ax.set_xlim(-0.4, 9.4)
    ax.set_ylim(-0.6, 19.1)
    ax.axis("off")
    fig.tight_layout(pad=1.0)
    return fig


def build_attack_endzone_heat_figure(
    agg_df: pd.DataFrame,
    *,
    title: str,
    subtitle: str = "",
):
    fig, ax = plt.subplots(figsize=(4.6, 8.2))
    fig.patch.set_facecolor("#0f1117")
    ax.set_facecolor("#0f1117")
    _draw_court(ax)

    if agg_df is not None and not agg_df.empty:
        d = agg_df.copy()
        d["attempts"] = pd.to_numeric(d["attempts"], errors="coerce").fillna(0)
        d["success_pct"] = pd.to_numeric(d["success_pct"], errors="coerce").fillna(0.0)
        d = d.sort_values(["attempts", "success_pct"], ascending=[True, True], kind="mergesort")
        max_attempts = max(float(d["attempts"].max()), 1.0)

        for _, row in d.iterrows():
            end_z = int(row["endZone"])
            ex, ey = _ZONES_OUR[end_z]
            attempts = float(row["attempts"])
            pct = float(row["success_pct"])
            share = float(pd.to_numeric(row.get("share_pct"), errors="coerce") or 0.0)
            color = plt.cm.RdYlGn(np.clip(pct / 100.0, 0.0, 1.0))
            size = 260 + 1400 * (attempts / max_attempts)
            ax.scatter(
                [ex],
                [ey],
                s=size,
                color=color,
                edgecolors="#111827",
                linewidths=1.4,
                alpha=0.8,
                zorder=4,
            )
            ax.text(
                ex,
                ey,
                f"z{end_z}\n{int(round(attempts))} • {pct:.0f}%",
                ha="center",
                va="center",
                fontsize=9,
                color="#f9fafb",
                fontweight="bold",
                zorder=5,
            )
            ax.text(
                ex,
                ey - 0.95,
                f"{share:.0f}%",
                ha="center",
                va="center",
                fontsize=8,
                color="#e5e7eb",
                zorder=5,
            )

    ax.text(0.0, 18.7, title, fontsize=14, fontweight="bold", color="#f9fafb", ha="left")
    if subtitle:
        ax.text(0.0, 18.25, subtitle, fontsize=9, color="#cbd5e1", ha="left")

    ax.set_xlim(-0.4, 9.4)
    ax.set_ylim(-0.6, 19.1)
    ax.axis("off")
    fig.tight_layout(pad=1.0)
    return fig
