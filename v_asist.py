# asist.py
import base64
import datetime as _dt
import html
from html import escape as html_escape
import inspect
import json
import os
import re
import warnings
import sys
import importlib.util as _importlib_util
from io import BytesIO, StringIO
from pathlib import Path as _PathFS

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as _components
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from pandas.io.formats.style import Styler as _Styler
from volley_helpers import ensure_combo_columns, set_phase_from_score
from vasist_split.momentum_utils import (
    cell0 as _cell0,
    is_clutch_point as _is_clutch_point,
    point_icon as _point_icon,
    point_reason_text as _point_reason_text,
)
from vasist_split.dashboard_ui import (
    INTERSET_BOX_STYLE as _INTERSET_BOX_STYLE,
    build_top_command_bar_html as _build_top_command_bar_html,
    compact_df_height as _compact_df_height_impl,
    interset_box_html as _interset_box_html_impl,
    top_command_bar_alerts as _top_command_bar_alerts_impl,
    top_command_bar_card_state as _top_command_bar_card_state_impl,
)
from vasist_split.dashboard_data import (
    interset_attack_load_table as _interset_attack_load_table_impl,
    interset_report_snapshot as _interset_report_snapshot_impl,
    last_non_timeout_row as _last_non_timeout_row_impl,
    top_command_bar_snapshot as _top_command_bar_snapshot_impl,
)
from vasist_split.plan_reality_data import (
    build_plan_reality_seed as _build_plan_reality_seed_impl,
    build_plan_reality_summary as _build_plan_reality_summary_impl,
)
from vasist_split.plan_reality_ui import (
    build_plan_reality_html as _build_plan_reality_html_impl,
)
from vasist_split.bench_data import (
    bench_hot_attacker as _bench_hot_attacker_impl,
    bench_metric_state as _bench_metric_state_impl,
    build_bench_coach_call as _build_bench_coach_call_impl,
    build_bench_kpi_cards as _build_bench_kpi_cards_impl,
    current_run as _current_run_impl,
    bench_delta_vs_total_text as _bench_delta_vs_total_text_impl,
    kpi_row_from_df as _kpi_row_from_df_impl,
    momentum_last_points as _momentum_last_points_impl,
    phase_window_summary as _phase_window_summary_impl_bench,
    rotation_order as _rotation_order_impl,
    rotation_strength as _rotation_strength_impl,
    to_rot_map as _to_rot_map_impl,
)
from vasist_split.bench_snapshot import (
    build_bench_view_snapshot as _build_bench_view_snapshot_impl,
)
from vasist_split.bench_context_data import (
    build_bench_context as _build_bench_context_impl,
    build_exchange_view as _build_exchange_view_impl,
    file_signature as _file_signature_impl,
)
from vasist_split.bench_ui import (
    build_bench_coach_call_html as _build_bench_coach_call_html_impl,
    build_bench_momentum_html as _build_bench_momentum_html_impl,
    build_bench_rotation_cards_html as _build_bench_rotation_cards_html_impl,
)
from vasist_split.exchange_data import (
    bpso_team_symbol as _bpso_team_symbol_impl,
    build_exchange_context_first_so_attack as _build_exchange_context_first_so_attack_impl,
    mark_first_attack_after_reception as _mark_first_attack_after_reception_impl,
    rx_effect_bucket as _rx_effect_bucket_impl,
    rx_effect_class as _rx_effect_class_impl,
    rx_effect_class_from_effect as _rx_effect_class_from_effect_impl,
    rx_effect_token as _rx_effect_token_impl,
    serve_vs_receive_snapshot as _serve_vs_receive_snapshot_impl,
    team_symbol_from_name as _team_symbol_from_name_impl,
)
from vasist_split.serve_plan_data import (
    apply_serve_plan_to_snapshot as _apply_serve_plan_to_snapshot_impl,
    parse_int_token_set as _parse_int_token_set_impl,
    parse_rotation_set as _parse_rotation_set_impl,
    parse_zone_set as _parse_zone_set_impl,
    serve_pattern_drift_table as _serve_pattern_drift_table_impl,
    serve_plan_template_from_snapshot as _serve_plan_template_from_snapshot_impl,
    serve_rotation_mismatch_table as _serve_rotation_mismatch_table_impl,
    zone_token as _zone_token_impl,
)
from vasist_split.attack_read_data import (
    top_command_attack_read_snapshot as _top_command_attack_read_snapshot_impl,
)
from vasist_split.attack_map_data import (
    attack_map_short_name as _attack_map_short_name_impl,
    attack_map_target_letter as _attack_map_target_letter_impl,
    build_attack_map_agg as _build_attack_map_agg_impl,
    build_attack_endzone_agg as _build_attack_endzone_agg_impl,
    build_endzone_table as _build_endzone_table_impl,
    build_route_table as _build_route_table_impl,
)
import vasist_split.live_ui_theme as _live_ui_theme
from vasist_split.vsm_loader_utils import (
    build_play_row as _build_play_row_impl,
    build_substitution_row as _build_substitution_row_impl,
    build_timeout_row as _build_timeout_row_impl,
    build_roster_map as _build_roster_map_impl,
    extract_path_endpoints as _extract_path_endpoints_impl,
    get_in as _vsm_get_in_impl,
    norm_jersey_keys as _norm_jersey_keys_impl,
    norm_zone as _norm_zone_impl,
    resolve_team_names as _resolve_team_names_impl,
    sanitize_vsm_path as _sanitize_vsm_path_impl,
    serve_match_id_from_path as _serve_match_id_from_path_impl,
    team_name_from_symbol as _team_name_from_symbol_vsm_impl,
)
from vasist_split.live_config import (
    ATTACK_READ_THRESHOLDS as _ATTACK_READ_THRESHOLDS,
    INTERSET_THRESHOLDS as _INTERSET_THRESHOLDS,
    TOP_BAR_DEFAULTS as _TOP_BAR_DEFAULTS,
)
from vasist_split.live_snapshot_helpers import (
    best_combo_summary as _best_combo_summary_impl,
    best_runs_from_points as _best_runs_from_points_impl,
    dedupe_keep_order as _dedupe_keep_order_impl,
    hot_attack_summary as _hot_attack_summary_impl,
    latest_score_from_df as _latest_score_from_df_impl,
    phase_stats as _phase_stats_impl,
    phase_window_snapshot as _phase_window_snapshot_impl,
    player_brief_label as _player_brief_label_impl,
    serve_zone_summary as _serve_zone_summary_impl,
    short_player_name as _short_player_name_impl,
    team_name_from_symbol as _team_name_from_symbol_impl,
    weak_receiver_summary as _weak_receiver_summary_impl,
)


def _call_html_builder_with_optional_compact(fn, *args, compact: bool = False, **kwargs):
    try:
        sig = inspect.signature(fn)
        if "compact" in sig.parameters:
            return fn(*args, compact=compact, **kwargs)
    except (TypeError, ValueError):
        pass
    return fn(*args, **kwargs)
from vasist_split.serve_receive_ui import (
    build_serve_receive_live_html as _build_serve_receive_live_html,
    srv_rx_group as _srv_rx_group_ui,
    srv_summary_text as _srv_summary_text_ui,
)


def _render_matplotlib_inline(
    fig,
    *,
    dpi: int = 160,
    height: int | None = None,
    max_width_px: int | None = None,
):
    buf = BytesIO()
    fig.savefig(
        buf,
        format="png",
        dpi=int(dpi),
        bbox_inches="tight",
        facecolor=fig.get_facecolor(),
        edgecolor="none",
    )
    payload = base64.b64encode(buf.getvalue()).decode("ascii")
    fig_h = max(240, int(fig.get_size_inches()[1] * 95) + 24)
    width_style = (
        f"max-width:min(100%, {int(max_width_px)}px);"
        if max_width_px is not None
        else "max-width:100%;"
    )
    html_block = (
        "<div style='width:100%;display:flex;justify-content:center;'>"
        f"<img src='data:image/png;base64,{payload}' "
        f"style='{width_style}height:auto;display:block;' />"
        "</div>"
    )
    _components.html(html_block, height=int(height or fig_h))
    plt.close(fig)
from vasist_split.serve_speed_ui import (
    SERVE_EFFECT_LABELS as _SERVE_EFFECT_LABELS,
    SERVE_SPEED_DISTRIBUTION_CAPTION as _SERVE_SPEED_DISTRIBUTION_CAPTION,
    SERVE_SPEED_TREND_CAPTION as _SERVE_SPEED_TREND_CAPTION,
    build_serve_speed_distribution_chart as _build_serve_speed_distribution_chart,
    build_serve_speed_live_chart as _build_serve_speed_live_chart,
    build_serve_speed_raw_chart as _build_serve_speed_raw_chart,
    serve_speed_kpis as _serve_speed_kpis,
)
from vasist_split.quick_insights_ui import (
    INSIGHT_EMOJI as _INSIGHT_EMOJI,
    QUICK_INSIGHTS_STYLE as _QUICK_INSIGHTS_STYLE,
    build_quick_insight_badge_html as _build_quick_insight_badge_html,
    build_quick_insights_export_lines as _build_quick_insights_export_lines,
)
import vasist_split.attack_map_ui as _attack_map_ui
from vasist_split.sideout_ui import (
    build_sideout_tiles_row_html as _build_sideout_tiles_row_html,
    sideout_focus_sentence as _sideout_focus_sentence_ui,
    sideout_summary_text as _sideout_summary_text_ui,
)
from vasist_split.setter_distribution_ui import (
    VS_SHEET_STYLE as _VS_SHEET_STYLE,
    build_vs_meta_card_html as _build_vs_meta_card_html,
    build_vs_sections_html as _build_vs_sections_html,
)
from vasist_split.setter_base_data import (
    map_target_attacker_letter as _map_target_attacker_letter_impl,
    parse_setter_base_signature_text as _parse_setter_base_signature_text_impl,
    reception_group as _reception_group_impl,
    setter_base_signature as _setter_base_signature_impl,
    setter_base_token as _setter_base_token_impl,
    setter_subzone_letter as _setter_subzone_letter_impl,
)
from vasist_split.player_utils import (
    build_player_number_lookup as _build_player_number_lookup_impl,
    norm_lookup_token as _norm_lookup_token_impl,
    normalize_player_number as _normalize_player_number_impl,
    replace_team_col_with_player_number as _replace_team_col_with_player_number_impl,
)
from vasist_split.roles import (
    ROLE3_KEEP,
    ensure_role3 as _ensure_role3_impl,
)

build_semantic_ui_css = getattr(_live_ui_theme, "build_semantic_ui_css", lambda **_: "")
live_table_label = getattr(_live_ui_theme, "live_table_label", lambda raw: str(raw or "").strip())
build_what_now_html = getattr(
    _live_ui_theme,
    "build_what_now_html",
    lambda title, items, html_escape=html_escape: "",
)

_ATTACK_MAP_EFFECT_MODES = getattr(
    _attack_map_ui,
    "ATTACK_MAP_EFFECT_MODES",
    ["Wszystkie", "Tylko punkty (#)", "Tylko błędy/bloki (=/)"],
)
_ATTACK_MAP_TARGET_ORDER = getattr(
    _attack_map_ui,
    "ATTACK_MAP_TARGET_ORDER",
    ["F", "C", "B", "P", "S", "?"],
)
_ATTACK_MAP_VIEW_MODES = getattr(
    _attack_map_ui,
    "ATTACK_MAP_VIEW_MODES",
    ["Flow start→end", "Heat endZone", "AR vs Kontra"],
)
def _attack_map_missing_helper(*args, **kwargs):
    raise AttributeError("attack_map_ui helper missing in loaded module")


_ATTACK_MAP_ZONES_OPP = {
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
_ATTACK_MAP_ZONES_OUR = {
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
_ATTACK_MAP_ZONE_OPP_DISPLAY = {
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
_ATTACK_MAP_ZONE_OPP_PLOT = {v: k for k, v in _ATTACK_MAP_ZONE_OPP_DISPLAY.items()}


def _fallback_build_attack_map_agg(attacks_df: pd.DataFrame) -> pd.DataFrame:
    cols = [
        "startZone",
        "endZone",
        "effect",
        "attempts",
        "points",
        "blocked",
        "errors",
        "success_pct",
        "eff_pct",
        "share_pct",
    ]
    if attacks_df is None or getattr(attacks_df, "empty", True):
        return pd.DataFrame(columns=cols)
    d = attacks_df.copy()
    d["startZone"] = pd.to_numeric(d.get("startZone"), errors="coerce").astype("Int64")
    d["endZone"] = pd.to_numeric(d.get("endZone"), errors="coerce").astype("Int64")
    d = d[
        d["startZone"].isin(list(_ATTACK_MAP_ZONES_OPP.keys()))
        & d["endZone"].isin(list(_ATTACK_MAP_ZONES_OUR.keys()))
    ].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)
    agg = (
        d.groupby(["startZone", "endZone"], observed=True)["effect"]
        .agg(
            attempts="size",
            points=lambda s: (s == "#").sum(),
            blocked=lambda s: (s == "/").sum(),
            errors=lambda s: (s == "=").sum(),
        )
        .reset_index()
    )
    agg["success_pct"] = np.where(
        agg["attempts"] > 0,
        (100.0 * agg["points"] / agg["attempts"]).round(1),
        np.nan,
    )
    agg["eff_pct"] = np.where(
        agg["attempts"] > 0,
        (
            100.0
            * (agg["points"] - agg["errors"] - agg["blocked"])
            / agg["attempts"]
        ).round(1),
        np.nan,
    )
    total_attempts = pd.to_numeric(agg["attempts"], errors="coerce").fillna(0).sum()
    agg["share_pct"] = np.where(
        total_attempts > 0,
        (100.0 * pd.to_numeric(agg["attempts"], errors="coerce") / total_attempts).round(1),
        0.0,
    )
    return agg.sort_values(["attempts", "success_pct"], ascending=[False, False], kind="mergesort")


def _fallback_build_attack_endzone_agg(attacks_df: pd.DataFrame) -> pd.DataFrame:
    cols = [
        "endZone",
        "attempts",
        "points",
        "blocked",
        "errors",
        "success_pct",
        "eff_pct",
        "share_pct",
    ]
    if attacks_df is None or getattr(attacks_df, "empty", True):
        return pd.DataFrame(columns=cols)
    d = attacks_df.copy()
    d["endZone"] = pd.to_numeric(d.get("endZone"), errors="coerce").astype("Int64")
    d = d[d["endZone"].isin(list(_ATTACK_MAP_ZONES_OUR.keys()))].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)
    agg = (
        d.groupby(["endZone"], observed=True)["effect"]
        .agg(
            attempts="size",
            points=lambda s: (s == "#").sum(),
            blocked=lambda s: (s == "/").sum(),
            errors=lambda s: (s == "=").sum(),
        )
        .reset_index()
    )
    agg["success_pct"] = np.where(
        agg["attempts"] > 0,
        (100.0 * agg["points"] / agg["attempts"]).round(1),
        np.nan,
    )
    agg["eff_pct"] = np.where(
        agg["attempts"] > 0,
        (
            100.0
            * (agg["points"] - agg["errors"] - agg["blocked"])
            / agg["attempts"]
        ).round(1),
        np.nan,
    )
    total_attempts = pd.to_numeric(agg["attempts"], errors="coerce").fillna(0).sum()
    agg["share_pct"] = np.where(
        total_attempts > 0,
        (100.0 * pd.to_numeric(agg["attempts"], errors="coerce") / total_attempts).round(1),
        0.0,
    )
    return agg.sort_values(["attempts", "success_pct"], ascending=[False, False], kind="mergesort")


def _fallback_draw_attack_map_court(ax):
    court = patches.Rectangle(
        (0, 0),
        9,
        18,
        linewidth=2.0,
        edgecolor="#e5e7eb",
        facecolor="#f2c4a7",
        zorder=0,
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
    for z, (x, y) in _ATTACK_MAP_ZONES_OPP.items():
        ax.text(
            x,
            y + 0.32,
            str(_ATTACK_MAP_ZONE_OPP_DISPLAY.get(z, z)),
            ha="center",
            va="center",
            fontsize=8,
            color="#374151",
            alpha=0.8,
        )
    for z, (x, y) in _ATTACK_MAP_ZONES_OUR.items():
        ax.text(x, y - 0.32, str(z), ha="center", va="center", fontsize=8, color="#374151", alpha=0.8)


def _fallback_build_attack_map_figure(agg_df: pd.DataFrame, *, title: str, subtitle: str = ""):
    fig, ax = plt.subplots(figsize=(4.6, 8.2))
    fig.patch.set_facecolor("#0f1117")
    ax.set_facecolor("#0f1117")
    _fallback_draw_attack_map_court(ax)
    if agg_df is not None and not agg_df.empty:
        d = agg_df.copy()
        d["attempts"] = pd.to_numeric(d["attempts"], errors="coerce").fillna(0)
        d["success_pct"] = pd.to_numeric(d["success_pct"], errors="coerce").fillna(0.0)
        d = d.sort_values(["attempts", "success_pct"], ascending=[True, True], kind="mergesort")
        max_attempts = max(float(d["attempts"].max()), 1.0)
        for _, row in d.iterrows():
            _start_z = int(row["startZone"])
            sx, sy = _ATTACK_MAP_ZONES_OPP[_ATTACK_MAP_ZONE_OPP_PLOT.get(_start_z, _start_z)]
            ex, ey = _ATTACK_MAP_ZONES_OUR[int(row["endZone"])]
            attempts = float(row["attempts"])
            pct = float(row["success_pct"])
            color = plt.cm.RdYlGn(np.clip(pct / 100.0, 0.0, 1.0))
            lw = 1.2 + 4.8 * (attempts / max_attempts)
            arrow = patches.FancyArrowPatch(
                (sx, sy),
                (ex, ey),
                arrowstyle="-|>",
                mutation_scale=10 + 14 * (attempts / max_attempts),
                linewidth=lw,
                color=color,
                alpha=0.7,
                zorder=3,
                connectionstyle="arc3,rad=0.0",
            )
            ax.add_patch(arrow)
            ax.scatter([ex], [ey], s=70 + 190 * (attempts / max_attempts), color=color, edgecolors="#111827", linewidths=1.1, alpha=0.85, zorder=4)
            ax.text(
                sx + (ex - sx) * 0.55,
                sy + (ey - sy) * 0.55,
                f"{int(round(attempts))} • {pct:.0f}%",
                ha="center",
                va="center",
                fontsize=8,
                color="#f9fafb",
                bbox=dict(boxstyle="round,pad=0.18", facecolor="#111827", edgecolor="#374151", alpha=0.75),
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


def _fallback_build_attack_endzone_heat_figure(
    agg_df: pd.DataFrame, *, title: str, subtitle: str = ""
):
    fig, ax = plt.subplots(figsize=(4.6, 8.2))
    fig.patch.set_facecolor("#0f1117")
    ax.set_facecolor("#0f1117")
    _fallback_draw_attack_map_court(ax)
    if agg_df is not None and not agg_df.empty:
        d = agg_df.copy()
        d["attempts"] = pd.to_numeric(d["attempts"], errors="coerce").fillna(0)
        d["success_pct"] = pd.to_numeric(d["success_pct"], errors="coerce").fillna(0.0)
        d = d.sort_values(["attempts", "success_pct"], ascending=[True, True], kind="mergesort")
        max_attempts = max(float(d["attempts"].max()), 1.0)
        for _, row in d.iterrows():
            end_z = int(row["endZone"])
            ex, ey = _ATTACK_MAP_ZONES_OUR[end_z]
            attempts = float(row["attempts"])
            pct = float(row["success_pct"])
            share = float(pd.to_numeric(row.get("share_pct"), errors="coerce") or 0.0)
            color = plt.cm.RdYlGn(np.clip(pct / 100.0, 0.0, 1.0))
            ax.scatter(
                [ex],
                [ey],
                s=260 + 1400 * (attempts / max_attempts),
                color=color,
                edgecolors="#111827",
                linewidths=1.4,
                alpha=0.8,
                zorder=4,
            )
            ax.text(ex, ey, f"z{end_z}\n{int(round(attempts))} • {pct:.0f}%", ha="center", va="center", fontsize=9, color="#f9fafb", fontweight="bold", zorder=5)
            ax.text(ex, ey - 0.95, f"{share:.0f}%", ha="center", va="center", fontsize=8, color="#e5e7eb", zorder=5)
    ax.text(0.0, 18.7, title, fontsize=14, fontweight="bold", color="#f9fafb", ha="left")
    if subtitle:
        ax.text(0.0, 18.25, subtitle, fontsize=9, color="#cbd5e1", ha="left")
    ax.set_xlim(-0.4, 9.4)
    ax.set_ylim(-0.6, 19.1)
    ax.axis("off")
    fig.tight_layout(pad=1.0)
    return fig


_build_attack_map_agg = _build_attack_map_agg_impl
_build_attack_endzone_agg = _build_attack_endzone_agg_impl
_build_attack_endzone_heat_figure = _fallback_build_attack_endzone_heat_figure
_build_attack_map_figure = _fallback_build_attack_map_figure

# === Global constant: Aluron team name ===
ALURON_NAME = "Aluron CMC Warta Zawiercie"
_coach_radar_rendered = False

try:
    import matplotlib  # noqa: F401

    _HAS_MPL = True
except Exception:
    _HAS_MPL = False

# Suppress repeated UserWarning about mixed-type column names from Streamlit
warnings.filterwarnings(
    "ignore",
    message="The DataFrame has column names of mixed type.",
    module="streamlit.dataframe_util",
)


st.set_page_config(page_title="Volley Live Assistant", layout="wide")


# === Global Theme System (light/dark aware) ===
def _theme_palette():
    """Return a dict of theme colors.

    Streamlit may not reflect the *runtime* theme in `theme.base` (it can be unset).
    We therefore infer dark/light from `theme.textColor` / `theme.backgroundColor` when available.
    """

    def _hex_to_rgb(h: str):
        h = (h or "").strip()
        if not h.startswith("#"):
            return None
        hh = h[1:]
        if len(hh) == 3:
            hh = "".join([c * 2 for c in hh])
        if len(hh) != 6:
            return None
        try:
            r = int(hh[0:2], 16)
            g = int(hh[2:4], 16)
            b = int(hh[4:6], 16)
            return (r, g, b)
        except Exception:
            return None

    def _luma(rgb):
        # relative luminance-ish (0..255)
        r, g, b = rgb
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    # Manual override (Auto/Dark/Light) – helps when Streamlit theme options are not populated
    mode = str(st.session_state.get("THEME_MODE", "auto")).strip().lower()

    base = ""
    try:
        base = (st.get_option("theme.base") or "").strip().lower()
    except Exception:
        base = ""

    # If base is not explicitly set, infer from theme colors (when present)
    inferred_dark = None
    try:
        tc = st.get_option("theme.textColor")
        bc = st.get_option("theme.backgroundColor")
    except Exception:
        tc, bc = None, None

    tc_rgb = _hex_to_rgb(tc) if isinstance(tc, str) else None
    bc_rgb = _hex_to_rgb(bc) if isinstance(bc, str) else None

    if bc_rgb is not None:
        inferred_dark = _luma(bc_rgb) < 128
    elif tc_rgb is not None:
        inferred_dark = _luma(tc_rgb) > 160  # light text usually => dark theme

    if mode in {"dark", "light"}:
        is_dark = mode == "dark"
    elif base in {"dark", "light"}:
        is_dark = base == "dark"
    elif inferred_dark is not None:
        is_dark = bool(inferred_dark)
    else:
        # Fallback: most live dashboards are used in dark mode
        is_dark = True

    if is_dark:
        return {
            "is_dark": True,
            "text": "#e5e7eb",
            "subtext": "#cbd5e1",
            "muted": "#94a3b8",
            "panel": "#111827",
            "panel_soft": "rgba(255,255,255,.06)",
            "panel_border": "rgba(255,255,255,.14)",
            "accent": "#60a5fa",
            "accent2": "#3b82f6",
            "warn": "#fde68a",
            "bad": "#fecaca",
            "good": "#bbf7d0",
        }
    else:
        return {
            "is_dark": False,
            "text": "#111827",
            "subtext": "#374151",
            "muted": "#6b7280",
            "panel": "#f3f4f6",
            "panel_soft": "rgba(17,24,39,.03)",
            "panel_border": "rgba(17,24,39,.12)",
            "accent": "#3b82f6",
            "accent2": "#2563eb",
            "warn": "#fef3c7",
            "bad": "#fee2e2",
            "good": "#dcfce7",
        }


def _inject_theme_vars():
    """Inject CSS variables for the current Streamlit theme (reliable across versions)."""
    pal = _theme_palette()
    st.session_state["_theme"] = pal

    # bar backgrounds tuned per theme
    is_dark = bool(pal.get("is_dark", False))
    bar_bg = "rgba(255,255,255,.14)" if is_dark else "rgba(17,24,39,.07)"
    bar_border = "rgba(255,255,255,.26)" if is_dark else "rgba(17,24,39,.20)"

    st.markdown(
        f"""
<style>
:root {{
  --col-text: {pal['text']};
  --col-subtext: {pal['subtext']};
  --col-muted: {pal['muted']};
  --col-panel: {pal['panel']};
  --col-panel-soft: {pal['panel_soft']};
  --col-panel-border: {pal['panel_border']};
  --col-accent: {pal['accent']};
  --col-accent2: {pal['accent2']};
  --col-warn: {pal['warn']};
  --col-bad: {pal['bad']};
  --col-good: {pal['good']};
  --col-bar-bg: {bar_bg};
  --col-bar-border: {bar_border};
}}

/* Generic utility classes */
.p-panel {{ background: var(--col-panel-soft); border:1px solid var(--col-panel-border); border-radius:.75rem; }}
.p-text {{ color: var(--col-text); }}
.p-subtext {{ color: var(--col-subtext); opacity: .95; }}
</style>
""",
        unsafe_allow_html=True,
    )


def theme_color(key: str, default: str = "#fff"):
    """Helper to read current theme color in code."""
    return st.session_state.get("_theme", {}).get(key, default)


_inject_theme_vars()

# --- Module visibility presets (user-selectable in sidebar) ---
_ANALYSIS_MODULE_OPTIONS: list[tuple[str, str]] = [
    ("coach_radar", "🔎 Coach Radar / Tryb FOKUS"),
    ("plan_vs_reality", "🧭 Plan vs Reality"),
    ("interset_report", "⏸️ Raport między setami"),
    ("serve_speed", "⚡ Prędkość zagrywki"),
    ("player_report", "📋 Raport zawodników"),
    ("attack_map", "🗺️ Attack Map"),
    ("season_trends", "📈 Season Trends"),
    ("so_bp_clean", "🧪 SO/BP Clean"),
    ("setter_base", "🎯 Profil rozgrywającego"),
    ("strategic_bench_s1", "🧠 Strategic Live Bench – Sprint 1"),
    ("player_life_bar", "🫀 Live Player Table"),
    ("top3_pin", "📌 Top3 Pin"),
    ("long_rallies", "🔁 Długie wymiany"),
    ("rotations_momentum", "🔄 Rotacje + Momentum"),
    ("pressure_points", "🧨 Pressure points"),
    ("timeout_assistant", "⏱️ Timeout Assistant"),
    ("substitution_assistant", "🔁 Substitution Assistant"),
    ("serve_vs_receive", "🎯 Serwis vs przyjęcie rywala"),
]
_BENCH_MODULE_OPTIONS: list[tuple[str, str]] = [
    ("bench_kpi", "📊 KPI (Bench)"),
    ("bench_rotations", "🔄 SO/BP wg rotacji"),
    ("bench_momentum", "📈 Momentum (ostatnie 10)"),
]
_ANALYSIS_MODULE_KEYS = [k for k, _ in _ANALYSIS_MODULE_OPTIONS]
_BENCH_MODULE_KEYS = [k for k, _ in _BENCH_MODULE_OPTIONS]

_ANALYSIS_MODULE_PRESETS: dict[str, list[str]] = {
    "Coach": [
        "plan_vs_reality",
        "interset_report",
        "coach_radar",
        "serve_vs_receive",
        "player_report",
        "attack_map",
        "setter_base",
        "rotations_momentum",
        "timeout_assistant",
        "substitution_assistant",
        "pressure_points",
    ],
    "Live": [
        "coach_radar",
        "plan_vs_reality",
        "interset_report",
        "serve_vs_receive",
        "player_report",
        "attack_map",
        "rotations_momentum",
        "timeout_assistant",
        "substitution_assistant",
    ],
    "Players": [
        "player_report",
        "attack_map",
        "serve_speed",
        "season_trends",
        "serve_vs_receive",
        "setter_base",
    ],
    "Post-match": list(_ANALYSIS_MODULE_KEYS),
}
_BENCH_MODULE_PRESETS: dict[str, list[str]] = {
    "Coach": list(_BENCH_MODULE_KEYS),
    "Compact": ["bench_kpi", "bench_rotations"],
    "Momentum": ["bench_kpi", "bench_momentum"],
}


def _sanitize_module_key_list(value, allowed_keys: list[str]) -> list[str]:
    if value is None:
        return list(allowed_keys)
    if not isinstance(value, (list, tuple, set)):
        return list(allowed_keys)
    raw = [str(x) for x in list(value)]
    out = [k for k in raw if k in allowed_keys]
    if raw and not out:
        return list(allowed_keys)
    return out


def _ordered_module_subset(module_keys: list[str] | tuple[str, ...] | set[str], allowed_keys: list[str]) -> list[str]:
    allowed = [str(k) for k in allowed_keys]
    want = {str(k) for k in (module_keys or []) if str(k)}
    return [k for k in allowed if k in want]


def _module_preset_maps(*, bench: bool = False) -> dict[str, list[str]]:
    return _BENCH_MODULE_PRESETS if bench else _ANALYSIS_MODULE_PRESETS


def _module_option_maps(*, bench: bool = False) -> tuple[list[tuple[str, str]], list[str], dict[str, str], dict[str, str]]:
    opts = _BENCH_MODULE_OPTIONS if bench else _ANALYSIS_MODULE_OPTIONS
    keys = _BENCH_MODULE_KEYS if bench else _ANALYSIS_MODULE_KEYS
    label_to_key = {lbl: key for key, lbl in opts}
    key_to_label = {key: lbl for key, lbl in opts}
    return opts, keys, label_to_key, key_to_label


def _detect_module_preset(module_keys: list[str], *, bench: bool = False) -> str:
    _, allowed_keys, _, _ = _module_option_maps(bench=bench)
    current = _ordered_module_subset(module_keys, allowed_keys)
    for preset_name, preset_keys in _module_preset_maps(bench=bench).items():
        if current == _ordered_module_subset(preset_keys, allowed_keys):
            return preset_name
    return "Custom"


def _apply_module_preset(preset_name: str, *, bench: bool = False) -> None:
    _, allowed_keys, _, key_to_label = _module_option_maps(bench=bench)
    preset_map = _module_preset_maps(bench=bench)
    state_key = "VISIBLE_MODULES_BENCH" if bench else "VISIBLE_MODULES_ANALYSIS"
    ui_key = "visible_modules_bench_ui" if bench else "visible_modules_analysis_ui"
    target_keys = _ordered_module_subset(preset_map.get(str(preset_name), []), allowed_keys)
    st.session_state[state_key] = target_keys
    st.session_state[ui_key] = [key_to_label[k] for k in target_keys if k in key_to_label]


def _on_module_preset_change(*, bench: bool = False) -> None:
    preset_key = "module_preset_bench" if bench else "module_preset_analysis"
    preset_name = str(st.session_state.get(preset_key, "Custom"))
    if preset_name == "Custom":
        return
    _apply_module_preset(preset_name, bench=bench)


def _on_module_selection_change(*, bench: bool = False) -> None:
    _, allowed_keys, label_to_key, _ = _module_option_maps(bench=bench)
    state_key = "VISIBLE_MODULES_BENCH" if bench else "VISIBLE_MODULES_ANALYSIS"
    ui_key = "visible_modules_bench_ui" if bench else "visible_modules_analysis_ui"
    preset_key = "module_preset_bench" if bench else "module_preset_analysis"
    selected_labels = st.session_state.get(ui_key, [])
    if not isinstance(selected_labels, list):
        selected_labels = []
    selected_keys = _ordered_module_subset(
        [label_to_key[x] for x in selected_labels if x in label_to_key],
        allowed_keys,
    )
    st.session_state[state_key] = selected_keys
    st.session_state[preset_key] = _detect_module_preset(selected_keys, bench=bench)


def _module_enabled(module_key: str, *, bench: bool = False) -> bool:
    if bench:
        keys = _sanitize_module_key_list(
            st.session_state.get("VISIBLE_MODULES_BENCH"),
            _BENCH_MODULE_KEYS,
        )
    else:
        keys = _sanitize_module_key_list(
            st.session_state.get("VISIBLE_MODULES_ANALYSIS"),
            _ANALYSIS_MODULE_KEYS,
        )
    return str(module_key) in set(keys)

# --- Global debug mode (no more silent failures during dev) ---
if "DEBUG_MODE" not in st.session_state:
    st.session_state.DEBUG_MODE = False

with st.sidebar:
        # === View mode (Bench vs Analysis) ===
    if "VIEW_MODE" not in st.session_state:
        st.session_state.VIEW_MODE = "ONE SCREEN (Bench)"

    st.session_state.VIEW_MODE = st.radio(
        "Widok",
        ["ONE SCREEN (Bench)", "ANALIZA"],
        index=0 if str(st.session_state.get("VIEW_MODE")) == "ONE SCREEN (Bench)" else 1,
        horizontal=True,
        key="view_mode_radio",
        help="ONE SCREEN = bez przewijania (ławka). ANALIZA = pełny widok z tabelami/wykresami.",
    )

    # Convenience flag for the rest of the app
    is_bench_mode = str(st.session_state.get("VIEW_MODE")) == "ONE SCREEN (Bench)"
    st.session_state.DEBUG_MODE = st.toggle(
        "🐞 Debug (pokaż błędy)",
        value=bool(st.session_state.get("DEBUG_MODE", False)),
        help="Gdy włączone, aplikacja pokaże wyjątki zamiast cicho je ignorować.",
        key="dbg_toggle_global",
    )

    # Theme override (fixes readability when Streamlit theme options are missing)
    if "THEME_MODE" not in st.session_state:
        st.session_state.THEME_MODE = "auto"

    _mode_label = st.selectbox(
        "🌗 Motyw (czytelność)",
        ["Auto", "Ciemny", "Jasny"],
        index={"auto": 0, "dark": 1, "light": 2}.get(str(st.session_state.get("THEME_MODE", "auto")).lower(), 0),
        key="theme_mode_override_select",
        help="Gdy aplikacja jest słabo widoczna, ustaw 'Ciemny'. 'Auto' próbuje wykryć motyw Streamlit.",
    )

    st.session_state.THEME_MODE = {"Auto": "auto", "Ciemny": "dark", "Jasny": "light"}.get(
        _mode_label, "auto"
    )

    st.caption(
        "Jeśli kolory są zgaszone na ciemnym tle → przełącz na **Ciemny** (wymusza poprawne zmienne CSS)."
    )

    # === Auto-refresh controls (bench-friendly) ===
    if "AUTO_REFRESH_MODE" not in st.session_state:
        # default: soft rerun only (no full page reload)
        st.session_state.AUTO_REFRESH_MODE = "soft"
    if "AUTO_REFRESH_FREEZE" not in st.session_state:
        st.session_state.AUTO_REFRESH_FREEZE = False

    st.markdown("---")
    st.caption("⏱️ Auto-refresh (LIVE)")

    _mode_label_ar = st.selectbox(
        "Tryb odświeżania",
        ["Soft (rerun)", "Soft + awaryjny reload", "Wyłącz"],
        index={"soft": 0, "soft_hard": 1, "off": 2}.get(str(st.session_state.get("AUTO_REFRESH_MODE", "soft")), 0),
        key="auto_refresh_mode_select",
        help="Soft = tylko rerun (bez przeładowania strony). Awaryjny reload = pełny reload tylko gdy plugin nie działa.",
    )
    st.session_state.AUTO_REFRESH_MODE = {
        "Soft (rerun)": "soft",
        "Soft + awaryjny reload": "soft_hard",
        "Wyłącz": "off",
    }.get(_mode_label_ar, "soft")

    st.session_state.AUTO_REFRESH_FREEZE = st.toggle(
        "⏸️ Zamroź widok (bez odświeżania)",
        value=bool(st.session_state.get("AUTO_REFRESH_FREEZE", False)),
        key="auto_refresh_freeze_toggle",
        help="Włącz, gdy chcesz spokojnie sprawdzić liczby na ławce bez przeskakiwania widoku.",
    )

    st.markdown("---")
    st.caption("🧩 Moduły na ekranie")

    _is_bench = str(st.session_state.get("VIEW_MODE")) == "ONE SCREEN (Bench)"
    _mod_opts = _BENCH_MODULE_OPTIONS if _is_bench else _ANALYSIS_MODULE_OPTIONS
    _mod_keys = _BENCH_MODULE_KEYS if _is_bench else _ANALYSIS_MODULE_KEYS
    _mod_state_key = "VISIBLE_MODULES_BENCH" if _is_bench else "VISIBLE_MODULES_ANALYSIS"
    _mod_ui_key = "visible_modules_bench_ui" if _is_bench else "visible_modules_analysis_ui"
    _mod_preset_key = "module_preset_bench" if _is_bench else "module_preset_analysis"
    _labels = [lbl for _, lbl in _mod_opts]
    _label_to_key = {lbl: key for key, lbl in _mod_opts}
    _key_to_label = {key: lbl for key, lbl in _mod_opts}
    _preset_map = _module_preset_maps(bench=_is_bench)
    _preset_options = list(_preset_map.keys()) + ["Custom"]

    _state_keys = _sanitize_module_key_list(
        st.session_state.get(_mod_state_key),
        _mod_keys,
    )
    st.session_state[_mod_state_key] = _state_keys

    if _mod_preset_key not in st.session_state:
        st.session_state[_mod_preset_key] = _detect_module_preset(_state_keys, bench=_is_bench)

    st.selectbox(
        "Preset widoku",
        options=_preset_options,
        key=_mod_preset_key,
        help="Szybko przełącza gotowy zestaw modułów. Ręczna zmiana listy poniżej przełączy preset na Custom.",
        on_change=_on_module_preset_change,
        kwargs={"bench": _is_bench},
    )

    _state_keys = _sanitize_module_key_list(
        st.session_state.get(_mod_state_key),
        _mod_keys,
    )
    st.session_state[_mod_state_key] = _state_keys

    if _mod_ui_key not in st.session_state:
        st.session_state[_mod_ui_key] = [
            _key_to_label[k] for k in _state_keys if k in _key_to_label
        ]
    else:
        _ui_vals = st.session_state.get(_mod_ui_key)
        if not isinstance(_ui_vals, list):
            st.session_state[_mod_ui_key] = [
                _key_to_label[k] for k in _state_keys if k in _key_to_label
            ]
        else:
            st.session_state[_mod_ui_key] = [x for x in _ui_vals if x in _labels]

    _sel_labels = st.multiselect(
        "Wybierz moduły",
        options=_labels,
        key=_mod_ui_key,
        help="Odznacz moduły, których nie chcesz widzieć podczas meczu.",
        on_change=_on_module_selection_change,
        kwargs={"bench": _is_bench},
    )
    st.session_state[_mod_state_key] = [
        _label_to_key[x] for x in _sel_labels if x in _label_to_key
    ]


def _dbg_exception(e: Exception, where: str = "") -> None:
    """Show exception only when DEBUG_MODE is enabled."""
    if not bool(st.session_state.get("DEBUG_MODE", False)):
        return
    title = f"🐞 Debug: {where}" if where else "🐞 Debug"
    with st.expander(title, expanded=False):
        st.exception(e)


# --- Small helpers for NA safety (for setter base module) ---
def _safe_str(x) -> str | None:
    """Convert pandas NA/NaN to None; otherwise return stripped string."""
    try:
        if x is pd.NA or pd.isna(x):
            return None
    except (AttributeError, KeyError, TypeError, ValueError):
        pass
    s = str(x).strip()
    return s if s else None


def _safe_bool(x) -> bool:
    """Avoid `boolean value of NA is ambiguous` when x is pd.NA/NaN."""
    try:
        if x is pd.NA or pd.isna(x):
            return False
    except (KeyError, TypeError, ValueError):
        pass
    try:
        return bool(x)
    except Exception:
        return False

# === Bench mode layout tightening (no-scroll baseline) ===
def _apply_bench_mode_css() -> None:
    """Tighten spacing so the main view can fit on 10\" iPad / 13\" MacBook without scrolling."""
    st.markdown(
        """
<style>
/* Bench mode: reduce top padding and vertical gaps */
.block-container { padding-top: .6rem !important; padding-bottom: .6rem !important; }
div[data-testid="stVerticalBlock"] { gap: .45rem !important; }

/* Slightly smaller default text in bench mode */
html, body, [class*="css"] { font-size: 14px !important; }

/* Make metric blocks more compact */
div[data-testid="stMetric"] { padding: .25rem .35rem !important; }
</style>
""",
        unsafe_allow_html=True,
    )

# Apply CSS when bench mode is enabled
try:
    if str(st.session_state.get("VIEW_MODE")) == "ONE SCREEN (Bench)":
        _apply_bench_mode_css()
except Exception:
    pass

# -------- Soft auto-refresh utility (plugin first, fallback with reload) --------
def enable_auto_refresh(interval_ms: int, key: str, *, allow_hard_fallback: bool = True) -> None:
    """Prefer streamlit-autorefresh (soft rerun). If unavailable, hard reload is optional (bench-safe).

    IMPORTANT:
    - st_autorefresh triggers Streamlit reruns without reloading the page.
    - components.html is display-only; it cannot push values back to Streamlit reliably.
    """
    interval_ms = int(max(1000, interval_ms))

    # --- Soft mode: plugin ---
    spec = None
    try:
        spec = _importlib_util.find_spec("streamlit_autorefresh")
    except Exception:
        spec = None

    if spec is not None:
        try:
            from streamlit_autorefresh import st_autorefresh  # type: ignore

            cnt = st_autorefresh(interval=interval_ms, key=key)
            st.session_state["_auto_refresh_cnt"] = int(cnt) if cnt is not None else 0
            st.sidebar.caption(
                f"Auto-refresh: tryb miękki (wtyczka) co {int(interval_ms/1000)} s. • tick={st.session_state.get('_auto_refresh_cnt', 0)}"
            )
            return
        except Exception as e:
            # Plugin exists but failed to import/run in this env.
            st.sidebar.warning(
                "Auto-refresh: wtyczka wykryta, ale nie działa w tym środowisku. Używam fallback (reload)."
            )
            st.sidebar.caption(f"Python: {sys.executable}")
            _dbg_exception(e, "Auto-refresh (plugin)")
            # continue to fallback

    else:
        st.sidebar.caption(
            "Auto-refresh: wtyczka streamlit-autorefresh nie jest widoczna w tym interpreterze. Używam fallback (reload)."
        )
        st.sidebar.caption(f"Python: {sys.executable}")
    # If hard fallback is not allowed, stop here (no full reload).
    if not bool(allow_hard_fallback):
        st.sidebar.caption("Auto-refresh: OFF (brak wtyczki, a awaryjny reload wyłączony).")
        return
    # --- Fallback: full page reload (reliable) ---
    key_json = json.dumps(str(key))
    _components.html(
        f"""
        <script>
        (function() {{
            const interval = {interval_ms};
            const storageKey = {key_json};

            const reg = window._stAutoReload = window._stAutoReload || {{}};
            if (reg[storageKey]) {{
                try {{ clearInterval(reg[storageKey]); }} catch(e) {{}}
                reg[storageKey] = null;
            }}

            function doReload() {{
                try {{
                    if (document.hidden) return;

                    // Don't hard-reload while user is interacting (typing/clicking widgets)
                    const ae = window.parent && window.parent.document ? window.parent.document.activeElement : document.activeElement;
                    if (ae) {{
                        const tag = (ae.tagName || '').toUpperCase();
                        const isInput = (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT');
                        const isEditable = !!ae.isContentEditable;
                        if (isInput || isEditable) return;
                    }}

                    const url = new URL(window.parent.location.href);
                    url.searchParams.set('_r', Date.now().toString());
                    window.parent.location.replace(url.toString());
                }} catch(e) {{
                    try {{ window.parent.location.reload(); }} catch(e2) {{}}
                }}
            }}

            reg[storageKey] = setInterval(doReload, interval);
        }})();
        </script>
        """ ,
        height=0,
        width=0,
    )

    st.sidebar.caption(
        f"Auto-refresh: fallback (pełny reload) co {int(interval_ms/1000)} s."
    )


# Ensure TTL exists in session state (default 10s)
if "auto_ttl" not in st.session_state:
    st.session_state.auto_ttl = 10

# Auto-refresh: default SOFT only (no page reload). Hard reload only when explicitly enabled.
try:
    _mode = str(st.session_state.get("AUTO_REFRESH_MODE", "soft"))
    _freeze = bool(st.session_state.get("AUTO_REFRESH_FREEZE", False))
    _season_rebuild_running = bool(st.session_state.get("SEASON_REBUILD_RUNNING", False))
except Exception:
    _mode = "soft"
    _freeze = False
    _season_rebuild_running = False

if _freeze or _mode == "off" or _season_rebuild_running:
    try:
        if _season_rebuild_running:
            st.sidebar.caption("Auto-refresh: wstrzymany (budowa bazy sezonu)")
        else:
            st.sidebar.caption("Auto-refresh: wstrzymany")
    except (RuntimeError, TypeError, ValueError, AttributeError):
        pass
else:
    enable_auto_refresh(
        int(st.session_state.get("auto_ttl", 10)) * 1000,
        key="auto_refresh_live",
        allow_hard_fallback=(_mode == "soft_hard"),
    )


# === Global UI polish for tables & app consistency ===
# 1) CSS for consistent typography, padding, header alignment
st.markdown(
    """
<style>
/* Make all Streamlit tables consistent */
[data-testid="stTable"] table,
[data-testid="dataframe"] table {
  font-size: 14px !important;
  border-collapse: collapse !important;
}
[data-testid="stTable"] th, [data-testid="stTable"] td,
[data-testid="dataframe"] th, [data-testid="dataframe"] td {
  padding: 6px 10px !important;
  text-align: center !important;
  vertical-align: middle !important;
}
/* Header look – zgodne z motywem (light/dark) */
[data-testid="stTable"] thead th,
[data-testid="dataframe"] thead th {
  font-weight: 600 !important;
  background: var(--col-panel, #111827) !important;
  color: var(--col-text, #f9fafb) !important;
  border-bottom: 1px solid var(--col-panel-border, #374151) !important;
}
/* Row zebra stripes for readability (dopasowane do motywu) */
[data-testid="dataframe"] tbody tr:nth-child(odd) td {
  background: var(--col-panel-soft, rgba(255,255,255,.06)) !important;
}
[data-testid="dataframe"] tbody tr:nth-child(even) td {
  background: transparent !important;
}
/* Compact captions spacing */
.block-container {
  padding-top: 1.2rem;
}
/* Wrap long text in cells */
div[data-testid="stDataFrame"] div[role="gridcell"] {
    white-space: normal !important;
    overflow-wrap: anywhere !important;
}
/* Micro-optimization: smoother scroll for large tables */
div[data-testid="stDataFrame"] div[role="grid"] { will-change: transform; }
</style>
""",
    unsafe_allow_html=True,
)

# --- Global CSS for timeline tiles (spacing + single-line scroller) ---
st.markdown(
    """
<style>
/* Timeline row: single horizontal strip with scroll and gaps */
.tl-row{display:flex; gap:.75rem; flex-wrap:nowrap; overflow-x:auto; padding:.25rem .1rem .45rem}
/* Each tile takes a fixed width to avoid merging and wraps to next only when forced */
.tl-tile{flex:0 0 auto; width: 288px; border-radius:.8rem; margin-right:.1rem}
/* Inner reception row inside the tile */
.tile-rec{margin:.05rem 0 .1rem; font-size:.84rem; opacity:.95; display:flex; align-items:center; gap:.35rem}
/* Make sure paragraphs inside tiles don't add extra margins */
.tl-tile p{margin:0}
</style>
""",
    unsafe_allow_html=True,
)



# --- Mini-animations: Count-up helper for KPIs ---
st.markdown(
    """
<style>
/* KPI card (global, reused by all cards to avoid repeated CSS injection) */
.kpi-card{
  position: relative;
  overflow: hidden;
  border:1px solid var(--col-panel-border, rgba(255,255,255,.14));
  border-radius:.9rem;
  padding:.8rem 1rem;
  background: var(--col-panel-soft, rgba(255,255,255,.06));
  box-shadow: 0 6px 18px rgba(0,0,0,.12) inset, 0 2px 10px rgba(0,0,0,.08);
}
.kpi-head{display:flex; align-items:center; justify-content:space-between; gap:.6rem; margin-bottom:.35rem}
.kpi-label{color:var(--col-subtext, #cbd5e1); font-weight:700; font-size:1.02rem; opacity:.95; margin:0}
.kpi-value{color:var(--col-text, #e5e7eb); font-weight:800; font-size:2.1rem; line-height:1.15}
.kpi-sub{color:var(--col-muted, #94a3b8); font-size:.92rem; opacity:.95;}

/* Delta badge */
.kpi-delta{
  display:inline-flex; align-items:center; gap:.35rem;
  padding:.14rem .5rem; border-radius:.7rem;
  font-weight:800; font-size:.82rem; letter-spacing:.2px;
  border:1px solid rgba(255,255,255,.14);
  background: rgba(255,255,255,.06);
  color: var(--col-text, #e5e7eb);
}
.kpi-delta.up{border-color: rgba(34,197,94,.35); background: rgba(34,197,94,.14)}
.kpi-delta.down{border-color: rgba(239,68,68,.35); background: rgba(239,68,68,.14)}

/* Pulse overlay (only when value changed) */
.kpi-pulse{
  position:absolute;
  inset:-1px;
  border-radius:1rem;
  pointer-events:none;
  opacity:0;
}
.kpi-pulse.up{
  background:
    radial-gradient(140px 90px at 22% 25%, rgba(96,165,250,.22), transparent 62%),
    radial-gradient(160px 110px at 78% 40%, rgba(34,197,94,.16), transparent 64%);
  animation:kpiPulseUp 900ms ease-out 1;
}
.kpi-pulse.down{
  background:
    radial-gradient(140px 90px at 22% 25%, rgba(248,113,113,.22), transparent 62%),
    radial-gradient(160px 110px at 78% 40%, rgba(251,191,36,.14), transparent 64%);
  animation:kpiPulseDown 900ms ease-out 1;
}
@keyframes kpiPulseUp{
  0%{opacity:0; transform:scale(.985)}
  25%{opacity:1; transform:scale(1)}
  100%{opacity:0; transform:scale(1.01)}
}
@keyframes kpiPulseDown{
  0%{opacity:0; transform:scale(.985)}
  25%{opacity:1; transform:scale(1)}
  100%{opacity:0; transform:scale(1.01)}
}
</style>
""",
    unsafe_allow_html=True,
)


def countup_metric(
    label: str,
    value: float,
    *,
    suffix: str = "%",
    decimals: int = 1,
    subtext: str = "",
    key: str = "kpi",
):
    """Render a small KPI card with animated count-up value.
    Keeps previous value in session_state[f"countup_prev_{key}"] and animates to `value`.
    """
    prev_key = f"countup_prev_{key}"
    start = st.session_state.get(prev_key, value)
    try:
        start = float(start)
    except Exception:
        start = 0.0
    try:
        end = float(value)
    except Exception:
        end = 0.0

    # Unique DOM id per card instance (prevents duplicate #val-... collisions)
    uid = f"{key}_{abs(hash(label)) % 100000}"

    # --- PRO: pulse + delta badge (up/down) when KPI changes vs previous value ---
    improved = False
    declined = False
    try:
        improved = (end > start + 1e-9)
        declined = (end < start - 1e-9)
    except Exception:
        improved = False
        declined = False

    # pulse overlay only when changed
    pulse_cls = "up" if improved else ("down" if declined else "")
    pulse_div = (
        f"<div class='kpi-pulse {pulse_cls}'></div>" if pulse_cls else ""
    )

    # delta badge (small)
    delta = 0.0
    try:
        delta = float(end - start)
    except Exception:
        delta = 0.0

    show_delta = False
    try:
        show_delta = abs(delta) >= (0.05 if decimals >= 1 else 1.0)
    except Exception:
        show_delta = False

    if show_delta and pulse_cls:
        sign = "+" if delta > 0 else "−"
        dval = abs(delta)
        arrow = "▲" if delta > 0 else "▼"
        delta_div = (
            f"<span class='kpi-delta {pulse_cls}' title='Zmiana vs poprzednia wartość'>"
            f"{arrow} {sign}{dval:.{decimals}f}{suffix}"
            f"</span>"
        )
    else:
        delta_div = ""

    # --- IMPORTANT: _components.html renders inside an iframe.
    # Global CSS injected via st.markdown DOES NOT apply inside that iframe.
    # Therefore we inject the needed CSS + theme colors here to avoid "przygaszone" KPI.
    pal = st.session_state.get("_theme", {}) or {}
    col_text = str(pal.get("text", "#e5e7eb"))
    col_sub = str(pal.get("subtext", "#cbd5e1"))
    col_muted = str(pal.get("muted", "#94a3b8"))
    col_panel_soft = str(pal.get("panel_soft", "rgba(255,255,255,.06)"))
    col_panel_border = str(pal.get("panel_border", "rgba(255,255,255,.14)"))

    css = f"""
<style>
  .kpi-card{{
    position: relative;
    overflow: hidden;
    border:1px solid {col_panel_border};
    border-radius:.9rem; padding:.8rem 1rem;
    background: {col_panel_soft};
    box-shadow: 0 6px 18px rgba(0,0,0,.12) inset, 0 2px 10px rgba(0,0,0,.08);
  }}
  .kpi-head{{display:flex; align-items:center; justify-content:space-between; gap:.6rem; margin-bottom:.35rem}}
  .kpi-label{{color:{col_sub}; font-weight:800; font-size:1.02rem; opacity:.96; margin:0}}
  .kpi-value{{color:{col_text}; font-weight:900; font-size:2.1rem; line-height:1.15}}
  .kpi-sub{{color:{col_muted}; font-size:.92rem; opacity:.95}}

  /* Delta badge */
  .kpi-delta{{
    display:inline-flex; align-items:center; gap:.35rem;
    padding:.14rem .5rem; border-radius:.75rem;
    font-weight:900; font-size:.82rem; letter-spacing:.2px;
    border:1px solid rgba(255,255,255,.14);
    background: rgba(255,255,255,.06);
    color: {col_text};
  }}
  .kpi-delta.up{{border-color: rgba(34,197,94,.35); background: rgba(34,197,94,.14)}}
  .kpi-delta.down{{border-color: rgba(239,68,68,.35); background: rgba(239,68,68,.14)}}

  /* Pulse overlay */
  .kpi-pulse{{
    position:absolute;
    inset:-1px;
    border-radius:1rem;
    pointer-events:none;
    opacity:0;
  }}
  .kpi-pulse.up{{
    background:
      radial-gradient(140px 90px at 22% 25%, rgba(96,165,250,.22), transparent 62%),
      radial-gradient(160px 110px at 78% 40%, rgba(34,197,94,.16), transparent 64%);
    animation:kpiPulse 900ms ease-out 1;
  }}
  .kpi-pulse.down{{
    background:
      radial-gradient(140px 90px at 22% 25%, rgba(248,113,113,.22), transparent 62%),
      radial-gradient(160px 110px at 78% 40%, rgba(251,191,36,.14), transparent 64%);
    animation:kpiPulse 900ms ease-out 1;
  }}
  @keyframes kpiPulse{{
    0%{{opacity:0; transform:scale(.985)}}
    25%{{opacity:1; transform:scale(1)}}
    100%{{opacity:0; transform:scale(1.01)}}
  }}
</style>
"""

    html = f"""{css}
<div class='kpi-card'>
  {pulse_div}
  <div class='kpi-head'>
    <div class='kpi-label'>{label}</div>
    {delta_div}
  </div>
  <div id='val-{uid}' class='kpi-value'>{start:.{decimals}f}{suffix}</div>
  <div class='kpi-sub'>{subtext}</div>
</div>
<script>
(function(){{
  const el = document.getElementById('val-{uid}');
  if(!el) return;
  const start = {start};
  const end = {end};
  const decimals = {decimals};
  const suffix = {suffix!r};
  const dur = 650; // ms
  const t0 = performance.now();
  function fmt(v){{ return v.toFixed(decimals) + suffix; }}
  function tick(t){{
    const k = Math.min(1, (t - t0)/dur);
    const v = start + (end - start)*k;
    el.textContent = fmt(v);
    if(k < 1) requestAnimationFrame(tick);
  }}
  requestAnimationFrame(tick);
}})();
</script>
"""
    _components.html(html, height=110)
    st.session_state[prev_key] = end


# === Render multiple KPI cards in ONE iframe (CSS injected once) ===
def render_countup_kpi_row(
    cards: list[dict],
    *,
    key_prefix: str = "kpi_row",
    cols: int = 4,
    height: int = 130,
) -> None:
    """Render multiple KPI cards in ONE iframe (so CSS is injected once).

    This solves the issue where global CSS (added via st.markdown) does NOT apply
    inside `_components.html` iframes.

    Each card dict supports:
      label, value, suffix (default '%'), decimals (default 1), subtext, key
    """
    if not cards:
        return

    # Theme values must be materialized into the iframe CSS
    pal = st.session_state.get("_theme", {}) or {}
    col_text = str(pal.get("text", "#e5e7eb"))
    col_sub = str(pal.get("subtext", "#cbd5e1"))
    col_muted = str(pal.get("muted", "#94a3b8"))
    col_panel_soft = str(pal.get("panel_soft", "rgba(255,255,255,.06)"))
    col_panel_border = str(pal.get("panel_border", "rgba(255,255,255,.14)"))

    # Store prev->end in session_state (python-side)
    payload = []
    for i, c in enumerate(cards):
        label = str(c.get("label", ""))
        suffix = str(c.get("suffix", "%"))
        decimals = int(c.get("decimals", 1))
        subtext = str(c.get("subtext", ""))
        ckey = str(c.get("key", f"{key_prefix}_{i}"))

        prev_key = f"countup_prev_{ckey}"
        start = st.session_state.get(prev_key, c.get("value", 0.0))
        try:
            start = float(start)
        except Exception:
            start = 0.0
        try:
            end = float(c.get("value", 0.0))
        except Exception:
            end = 0.0

        improved = end > start + 1e-9
        declined = end < start - 1e-9
        pulse_cls = "up" if improved else ("down" if declined else "")

        delta = 0.0
        try:
            delta = float(end - start)
        except Exception:
            delta = 0.0
        try:
            show_delta = abs(delta) >= (0.05 if decimals >= 1 else 1.0)
        except Exception:
            show_delta = False

        uid = f"{key_prefix}_{i}_{abs(hash(label + ckey)) % 100000}"

        payload.append(
            {
                "uid": uid,
                "label": label,
                "suffix": suffix,
                "decimals": decimals,
                "subtext": subtext,
                "start": start,
                "end": end,
                "pulse": pulse_cls,
                "delta": delta,
                "show_delta": bool(show_delta and bool(pulse_cls)),
                "ckey": ckey,
            }
        )

    # Build HTML
    # NOTE: CSS must live INSIDE the iframe
    css = f"""
<style>
.kpi-grid{{display:grid; grid-template-columns: repeat({int(max(1, cols))}, 1fr); gap:.9rem;}}
@media (max-width: 1100px){{ .kpi-grid{{grid-template-columns: repeat(2, 1fr);}} }}
@media (max-width: 650px){{ .kpi-grid{{grid-template-columns: 1fr;}} }}

.kpi-card{{
  position: relative;
  overflow: hidden;
  border:1px solid {col_panel_border};
  border-radius:.95rem;
  padding:.85rem 1.0rem;
  background: {col_panel_soft};
  box-shadow: 0 6px 18px rgba(0,0,0,.12) inset, 0 2px 10px rgba(0,0,0,.08);
}}
.kpi-head{{display:flex; align-items:center; justify-content:space-between; gap:.6rem; margin-bottom:.35rem}}
.kpi-label{{color:{col_sub}; font-weight:800; font-size:1.02rem; opacity:.96; margin:0}}
.kpi-value{{color:{col_text}; font-weight:900; font-size:2.15rem; line-height:1.12}}
.kpi-sub{{color:{col_muted}; font-size:.92rem; opacity:.95}}

.kpi-delta{{
  display:inline-flex; align-items:center; gap:.35rem;
  padding:.14rem .5rem; border-radius:.75rem;
  font-weight:900; font-size:.82rem; letter-spacing:.2px;
  border:1px solid rgba(255,255,255,.14);
  background: rgba(255,255,255,.06);
  color: {col_text};
}}
.kpi-delta.up{{border-color: rgba(34,197,94,.35); background: rgba(34,197,94,.14)}}
.kpi-delta.down{{border-color: rgba(239,68,68,.35); background: rgba(239,68,68,.14)}}

.kpi-pulse{{position:absolute; inset:-1px; border-radius:1.05rem; pointer-events:none; opacity:0;}}
.kpi-pulse.up{{
  background:
    radial-gradient(140px 90px at 22% 25%, rgba(96,165,250,.22), transparent 62%),
    radial-gradient(160px 110px at 78% 40%, rgba(34,197,94,.16), transparent 64%);
  animation:kpiPulse 900ms ease-out 1;
}}
.kpi-pulse.down{{
  background:
    radial-gradient(140px 90px at 22% 25%, rgba(248,113,113,.22), transparent 62%),
    radial-gradient(160px 110px at 78% 40%, rgba(251,191,36,.14), transparent 64%);
  animation:kpiPulse 900ms ease-out 1;
}}
@keyframes kpiPulse{{
  0%{{opacity:0; transform:scale(.985)}}
  25%{{opacity:1; transform:scale(1)}}
  100%{{opacity:0; transform:scale(1.01)}}
}}
</style>
"""

    def _esc(x: str) -> str:
        try:
            return html_escape(str(x))
        except Exception:
            return str(x)

    cards_html = []
    for p in payload:
        pulse_div = f"<div class='kpi-pulse {p['pulse']}'></div>" if p.get("pulse") else ""

        delta_div = ""
        if p.get("show_delta"):
            d = float(p.get("delta", 0.0))
            sign = "+" if d > 0 else "−"
            arrow = "▲" if d > 0 else "▼"
            dval = abs(d)
            decimals = int(p.get("decimals", 1))
            suffix = str(p.get("suffix", "%"))
            cls = "up" if d > 0 else "down"
            delta_div = (
                f"<span class='kpi-delta {cls}' title='Zmiana vs poprzednia wartość'>"
                f"{arrow} {sign}{dval:.{decimals}f}{_esc(suffix)}"
                f"</span>"
            )

        cards_html.append(
            f"""
<div class='kpi-card' data-kpi='1' data-start='{p['start']}' data-end='{p['end']}' data-decimals='{int(p['decimals'])}' data-suffix='{_esc(p['suffix'])}'>
  {pulse_div}
  <div class='kpi-head'>
    <div class='kpi-label'>{_esc(p['label'])}</div>
    {delta_div}
  </div>
  <div id='val-{_esc(p['uid'])}' class='kpi-value'>{p['start']:.{int(p['decimals'])}f}{_esc(p['suffix'])}</div>
  <div class='kpi-sub'>{_esc(p['subtext'])}</div>
</div>
"""
        )

    js = """
<script>
(function(){
  const cards = document.querySelectorAll('[data-kpi="1"]');
  if(!cards || !cards.length) return;
  const dur = 650;
  const t0 = performance.now();

  function fmt(v, decimals, suffix){
    try { return v.toFixed(decimals) + suffix; } catch(e){ return String(v) + suffix; }
  }

  function tick(t){
    const k = Math.min(1, (t - t0)/dur);
    cards.forEach(card => {
      const start = parseFloat(card.getAttribute('data-start') || '0');
      const end = parseFloat(card.getAttribute('data-end') || '0');
      const decimals = parseInt(card.getAttribute('data-decimals') || '1', 10);
      const suffix = card.getAttribute('data-suffix') || '%';
      const v = start + (end - start) * k;
      const valEl = card.querySelector('.kpi-value');
      if(valEl) valEl.textContent = fmt(v, decimals, suffix);
    });
    if(k < 1) requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
})();
</script>
"""

    html_block = css + "<div class='kpi-grid'>" + "".join(cards_html) + "</div>" + js
    _components.html(html_block, height=int(height))

    # Update session_state prev values
    for p in payload:
        try:
            st.session_state[f"countup_prev_{p['ckey']}"] = float(p.get("end", 0.0))
        except Exception:
            st.session_state[f"countup_prev_{p['ckey']}"] = 0.0


# 2) Patch st.dataframe to enforce consistent defaults across the app (opt-in)
def patch_streamlit_dataframe():
    """Apply the dataframe patch once (explicit opt-in)."""
    if getattr(st, "_dataframe_patched", False):
        return
    if not hasattr(st, "_original_dataframe"):
        st._original_dataframe = st.dataframe

    def _patched_dataframe(data=None, **kwargs):
        # Przekonwertuj stary parametr na nowy (wygasza ostrzeżenia)
        if "use_container_width" in kwargs:
            ucw = kwargs.pop("use_container_width")
            if "width" not in kwargs:
                kwargs["width"] = "stretch" if ucw else "content"
        # Domyślnie pełna szerokość + ukryj index
        kwargs.setdefault("width", "stretch")
        kwargs.setdefault("hide_index", True)
        # Mieszane typy nagłówków -> na str, żeby nie marudził pyarrow
        try:
            if isinstance(data, pd.DataFrame):
                data = data.copy()
                data.columns = [str(c) for c in data.columns]
        except (KeyError, TypeError, ValueError):
            pass
        return st._original_dataframe(data, **kwargs)

    st.dataframe = _patched_dataframe
    st._dataframe_patched = True


# Na potrzeby uruchomienia w Streamlicie – świadome opt-in (bez efektu ubocznego przy imporcie)
if __name__ == "__main__":
    patch_streamlit_dataframe()


# ========= uniwersalne kolorowanie i formatowanie % =========
def _fmt_percent_col(s, precision=1):

    s = pd.to_numeric(s, errors="coerce")
    return s.map(lambda v: "" if pd.isna(v) else f"{v:.{precision}f}%")


def _styler_rule(thresholds=None, invert=False):
    """
    thresholds: dict z kluczami (użyj dowolnego podzbioru):
      - good_gte / good_gt, warn_gte / warn_gt, bad_gte / bad_gt,
      - bad_lt / warn_lt / good_lt
    invert=True => im NIŻEJ tym lepiej (np. error_pct)
    """
    thresholds = thresholds or {}

    def _apply(val):
        try:
            v = float(str(val).replace("%", ""))
        except Exception:
            return ""
        if invert:
            # małe = dobre
            if ("bad_gte" in thresholds and v >= thresholds["bad_gte"]) or (
                "bad_gt" in thresholds and v > thresholds["bad_gt"]
            ):
                return "color: #d32f2f; font-weight: 600"  # red
            if "good_lt" in thresholds and v < thresholds["good_lt"]:
                return "color: #2e7d32; font-weight: 600"  # green
            if ("warn_gte" in thresholds and v >= thresholds["warn_gte"]) or (
                "warn_lt" in thresholds and v < thresholds["warn_lt"]
            ):
                return "color: #f9a825"  # amber
        else:
            # duże = dobre
            if ("good_gte" in thresholds and v >= thresholds["good_gte"]) or (
                "good_gt" in thresholds and v > thresholds["good_gt"]
            ):
                return "color: #2e7d32; font-weight: 600"  # green
            if "bad_lt" in thresholds and v < thresholds["bad_lt"]:
                return "color: #d32f2f; font-weight: 600"  # red
            if "warn_lt" in thresholds and v < thresholds["warn_lt"]:
                return "color: #f9a825"  # amber
        return ""

    return _apply


# --- Safe background gradient (skip all-NaN / handle constants to avoid warnings) ---



def _safe_bg(styler: _Styler, df_src: pd.DataFrame, col: str, cmap: str):
    """
    Nakłada gradient tylko gdy kolumna ma jakiekolwiek nie-NaN.
    Przy kolumnie stałej ustawia vmin=vmax, by nie generować ostrzeżeń.
    """
    if not _HAS_MPL:
        return styler
    try:
        if col not in df_src.columns:
            return styler
        s = pd.to_numeric(df_src[col], errors="coerce")
        non_na = s.dropna()
        if non_na.empty:
            return styler  # all-NaN => pomijamy
        vmin = float(non_na.min())
        vmax = float(non_na.max())
        if vmin == vmax:
            return styler.background_gradient(
                cmap=cmap, subset=[col], vmin=vmin, vmax=vmax
            )
        return styler.background_gradient(cmap=cmap, subset=[col])
    except Exception:
        return styler


def colorize_table(
    df,
    *,
    percent_cols=None,
    int_cols=None,
    float_cols=None,
    precision=1,
    rules=None,
    height=320,
    gradient_map=None,
):
    """
    Render a compact styled table with optional percent/int/float formatting,
    threshold color rules, and background gradients per-column.
    NOTE: Percent columns remain numeric; the "%" suffix is added via Styler.format,
    so gradient/background styling still works.
    """
    df2 = df.copy()
    df2.columns = [str(c) for c in df2.columns]

    # Normalize numeric types, but DO NOT convert to strings
    fmt_map = {}
    if percent_cols:
        for c in percent_cols:
            if c in df2.columns:
                df2[c] = pd.to_numeric(df2[c], errors="coerce")
                fmt_map[c] = lambda v: "" if pd.isna(v) else f"{v:.{precision}f}%"
    if int_cols:
        for c in int_cols:
            if c in df2.columns:
                df2[c] = pd.to_numeric(df2[c], errors="coerce").round(0).astype("Int64")
    if float_cols:
        for c in float_cols:
            if c in df2.columns:
                df2[c] = pd.to_numeric(df2[c], errors="coerce")
                fmt_map[c] = f"{{:.{precision}f}}"

    sty = (
        df2.style.format(fmt_map)
        .set_properties(**{"text-align": "center"})
        .set_table_styles([{"selector": "th", "props": [("text-align", "center")]}])
    )

    # Background gradients (e.g., for setter profile heatmaps)
    if gradient_map:
        for col, cmap in (gradient_map or {}).items():
            if col in df2.columns:
                sty = _safe_bg(sty, df2, col, cmap)

    # Threshold-based text coloring rules
    rules = rules or {}
    for col, spec in rules.items():
        if col in df2.columns:
            thr = spec.get("thresholds", {})
            inv = bool(spec.get("invert", False))
            sty = sty.applymap(_styler_rule(thr, invert=inv), subset=[col])

    st.dataframe(sty, hide_index=True, height=height)  # wrapper adds width="stretch"


# domyślne progi (możesz zmieniać globalnie w jednym miejscu)
RULES_DEFAULT = {
    "success_pct": {"thresholds": {"good_gte": 50, "warn_lt": 30, "bad_lt": 20}},
    "error_pct": {
        "thresholds": {"bad_gte": 15, "warn_lt": 8, "good_lt": 5},
        "invert": True,
    },
    "blocked_pct": {
        "thresholds": {"bad_gte": 15, "warn_lt": 8, "good_lt": 5},
        "invert": True,
    },
}


# === Global UI polish for tables & app consistency ===
def gradient_theme(*, green=None, orange=None, red=None):
    """
    Zwraca mapę {kolumna: cmap} do show_compact_df.
    green  -> kolumny 'im więcej tym lepiej' (np. success_pct, SO%, BP%)
    orange -> kolumny informacyjne (np. blocked_pct)
    red    -> kolumny 'im mniej tym lepiej' (np. error_pct)
    """
    green = green or []
    orange = orange or []
    red = red or []
    m = {}
    for c in green:
        m[c] = "Greens"
    for c in orange:
        m[c] = "Oranges"
    for c in red:
        m[c] = "Reds"
    return m


def _norm_lookup_token(v: object) -> str:
    return _norm_lookup_token_impl(v)


def _normalize_player_number(v: object) -> str | None:
    return _normalize_player_number_impl(v)


def _build_player_number_lookup(df_src: pd.DataFrame) -> dict[tuple[str, str], str]:
    return _build_player_number_lookup_impl(df_src)


def _replace_team_col_with_player_number(df_src: pd.DataFrame) -> pd.DataFrame:
    lookup = {}
    try:
        lookup = st.session_state.get("_player_nr_lookup") or {}
    except (AttributeError, KeyError, TypeError, ValueError):
        lookup = {}
    return _replace_team_col_with_player_number_impl(df_src, lookup=lookup)


def _ensure_role3(df_in: pd.DataFrame) -> pd.DataFrame:
    return _ensure_role3_impl(
        df_in,
        players_df=globals().get("players_df"),
        ensure_combo_columns_fn=ensure_combo_columns,
    )


def show_compact_df(
    df,
    *,
    percent_cols=None,
    int_cols=None,
    float_cols=None,
    precision=1,
    height=320,
    rename_map=None,
    highlight_max_cols=None,  # kolumnowo
    highlight_rowwise_max_cols=None,  # WIERSZOWO – max w wierszu (np. najlepszy set per zawodnik)
    gradient_cols=None,
    gradient_map=None,
):
    df2 = df.copy()
    df2.columns = [str(c) for c in df2.columns]

    # --- Auto-kolumna efektywności wg schematu Volleystation ---
    # Zasady (Winning / Losing):
    # S: winning #+/ , losing =
    # R: winning #+ ,  losing /= 
    # A: winning #   ,  losing /= 
    # B: winning #+ ,  losing /= 
    # D: winning #+!, losing /= 
    # E: winning #+ ,  losing /= 
    # F: winning #+ ,  losing /= 
    eff_cfg = {
        "S": {"win": set("#+/"), "lose": set("=")},
        "R": {"win": set("#+"), "lose": set("/=")},
        "A": {"win": set("#"), "lose": set("/=")},
        "B": {"win": set("#+"), "lose": set("/=")},
        "D": {"win": set("#+!"), "lose": set("/=")},
        "E": {"win": set("#+"), "lose": set("/=")},
        "F": {"win": set("#+"), "lose": set("/=")},
    }

    # próbujemy dodać Eff% tylko gdy:
    # 1) są kolumny z liczbami #,+,/ ,= ,!
    # 2) opcjonalnie jest kolumna skill/Zagranie – jak nie ma, zakładamy atak ('A')
    if "Eff%" not in df2.columns:
        skill_col = None
        for cand in ["skill", "Skill", "Zagranie"]:
            if cand in df2.columns:
                skill_col = cand
                break

        effect_cols_available = {c for c in df2.columns if c in ["#", "+", "/", "=", "!"]}
        if effect_cols_available:
            try:
                # upewnij się, że kolumny efektów są liczbowe
                for c in effect_cols_available:
                    df2[c] = pd.to_numeric(df2[c], errors="coerce")

                def _row_eff(row):
                    # jeśli brak kolumny skill – traktuj wiersz jako atak ('A')
                    s = "A"
                    if skill_col is not None:
                        s_raw = row.get(skill_col, "A")
                        s = str(s_raw).strip().upper() or "A"

                    # mapuj polskie nazwy zagrań na kody skill
                    aliases = {
                        "ATAK": "A",
                        "ATAK PO PRZYJĘCIU": "A",
                        "ATAK PO PRZYJECIU": "A",
                        "KONTRATAK": "A",
                        "ATAK NA KONTRZE": "A",
                        "SERW": "S",
                        "ZAGRYWKA": "S",
                        "PRZYJĘCIE": "R",
                        "PRZYJECIE": "R",
                        "BLOK": "B",
                    }
                    s = aliases.get(s, s)

                    cfg = eff_cfg.get(s)
                    if not cfg:
                        return np.nan

                    wins = 0.0
                    losses = 0.0
                    for ch in cfg["win"]:
                        if ch in effect_cols_available:
                            v = row.get(ch, 0)
                            if pd.notna(v):
                                wins += float(v)
                    for ch in cfg["lose"]:
                        if ch in effect_cols_available:
                            v = row.get(ch, 0)
                            if pd.notna(v):
                                losses += float(v)

                    # próby – preferuj istniejącą kolumnę (Próby / Tot / T),
                    # w przeciwnym razie suma wszystkich efektów
                    attempts = None
                    for cand_att in ["Próby", "Proby", "Tot", "T", "Total", "Attempts"]:
                        if cand_att in df2.columns:
                            v = row.get(cand_att, np.nan)
                            if pd.notna(v):
                                try:
                                    attempts = float(v)
                                except Exception:
                                    attempts = None
                                break

                    if attempts is None:
                        attempts = 0.0
                        for c_eff in effect_cols_available:
                            v = row.get(c_eff, 0)
                            if pd.notna(v):
                                attempts += float(v)

                    if attempts <= 0:
                        return np.nan

                    # Efektywność = (winning - losing) / próby
                    return round(100.0 * (wins - losses) / attempts, 1)

                df2["Eff%"] = df2.apply(_row_eff, axis=1)
            except Exception:
                # jeśli coś pójdzie nie tak – nie psujemy tabeli
                pass

    if rename_map:
        df2 = df2.rename(columns=rename_map)
        df2.columns = [str(c) for c in df2.columns]

    # Global rule requested by user:
    # in player tables replace "team" column with player jersey number.
    df2 = _replace_team_col_with_player_number(df2)
    if "Nr" in df2.columns:
        if int_cols is None:
            int_cols = ["Nr"]
        else:
            int_cols = [str(c) for c in int_cols]
            if "Nr" not in int_cols:
                int_cols = ["Nr"] + int_cols

    # --- FAST PATH for big tables: raw dataframe without Styler ---
    if len(df2) > 800:
        if int_cols:
            for c in int_cols:
                if c in df2.columns:
                    df2[c] = (
                        pd.to_numeric(df2[c], errors="coerce").round(0).astype("Int64")
                    )
        if float_cols:
            for c in float_cols:
                if c in df2.columns:
                    df2[c] = pd.to_numeric(df2[c], errors="coerce")
        st.dataframe(df2, height=height)
        return

    # Auto-detect percent columns if not provided
    if percent_cols is None:
        import re as _re

        percent_cols = [
            c
            for c in df2.columns
            if str(c).endswith("%") or _re.match(r"^Set\s+\d+\s+%$", str(c))
        ]
    # --- formatowanie wartości ---
    fmt = {}
    if percent_cols:
        for c in percent_cols:
            if c in df2.columns:
                df2[c] = pd.to_numeric(df2[c], errors="coerce").round(precision)
        fmt.update(
            {
                c: (lambda x: "" if pd.isna(x) else f"{x:.{precision}f}%")
                for c in percent_cols
                if c in df2.columns
            }
        )

    if int_cols:
        for c in int_cols or []:
            if c in df2.columns:
                df2[c] = (
                    pd.to_numeric(df2[c], errors="coerce")
                    .fillna(0).infer_objects(copy=False)
                    .astype("Int64")
                )

    if float_cols:
        for c in float_cols or []:
            if c in df2.columns:
                df2[c] = pd.to_numeric(df2[c], errors="coerce")
                fmt[c] = f"{{:.{precision}f}}"

    # --- styler bazowy ---
    styler = (
        df2.style.format(fmt, na_rep="—")
        .set_properties(**{"text-align": "center"})
        .set_table_styles([{"selector": "th", "props": [("text-align", "center")]}])
    )

    # --- highlight kolumnowy (max w kolumnie) ---
    if highlight_max_cols:
        cols = [c for c in (highlight_max_cols or []) if c in df2.columns]
        if cols:
            styler = styler.highlight_max(subset=cols)

    # --- highlight WIERSZOWY (max w danym wierszu) ---
    if highlight_rowwise_max_cols:
        cols = [c for c in (highlight_rowwise_max_cols or []) if c in df2.columns]
        if cols:
            styler = styler.highlight_max(subset=cols, axis=1)

    # --- gradienty ---
    if gradient_cols:
        for c in [c for c in (gradient_cols or []) if c in df2.columns]:
            styler = _safe_bg(styler, df2, c, "YlGnBu")

    if gradient_map:
        for col, cmap in (gradient_map or {}).items():
            if col in df2.columns:
                styler = _safe_bg(styler, df2, col, cmap)

    st.dataframe(styler, height=height)


# 4) Small utility for percent columns (vectorized)


def render_team_kpis(df_in, team_filter=None):

    if df_in is None or getattr(df_in, "empty", True):
        st.info("Brak danych do KPI per zespół.")
        return

    team_col = (
        "team_name"
        if "team_name" in df_in.columns
        else ("team" if "team" in df_in.columns else None)
    )
    skill_col = "skill" if "skill" in df_in.columns else None
    effect_col = "effect" if "effect" in df_in.columns else None
    if not all([team_col, skill_col, effect_col]):
        st.warning("Brakuje kolumn team/skill/effect.")
        return

    try:
        teams = (
            team_filter
            if team_filter
            else sorted(df_in[team_col].dropna().unique().tolist())
        )
    except Exception:
        teams = sorted(df_in[team_col].dropna().unique().tolist())

    st.subheader("KPI per zespół (live)")
    for t in teams:
        df_team = df_in[df_in[team_col] == t]

        st.markdown(f"### {t}")
        c1, c2, c3, c4 = st.columns(4)

        # Atak – % punktowych
        att = df_team[df_team[skill_col] == "A"]
        att_total = len(att)
        att_kill = int((att[effect_col] == "#").sum()) if att_total else 0
        att_err = int((att["effect"] == "=").sum()) if att_total else 0
        att_eff = round(100 * att_kill / att_total, 1) if att_total else 0.0
        c1.metric(
            "Atak: % punktowych",
            f"{att_eff}%",
            f"{att_kill}/{att_total} | Bł.: {att_err}",
        )

        # Zagrywka – % asów (licz '#' albo 'A')
        srv = df_team[df_team[skill_col] == "S"]
        srv_total = len(srv)
        srv_ace = (
            int(((srv[effect_col] == "#") | (srv[effect_col] == "A")).sum())
            if srv_total
            else 0
        )
        srv_err = int((srv[effect_col] == "=").sum()) if srv_total else 0
        srv_pct = round(100 * srv_ace / srv_total, 1) if srv_total else 0.0
        c2.metric(
            "Zagrywka: % asów",
            f"{srv_pct}%",
            f"Asy: {srv_ace} | Bł.: {srv_err} | Próby: {srv_total}",
        )

        # Przyjęcie – % pozytywne (#/+), osobno błędy (=) i overpass (/)
        rec = df_team[df_team[skill_col] == "R"]
        rec_total = len(rec)
        rec_pos = int(((rec[effect_col] == "#") | (rec[effect_col] == "+")).sum()) if rec_total else 0
        rec_err = int((rec[effect_col] == "=").sum()) if rec_total else 0
        rec_over = int((rec[effect_col] == "/").sum()) if rec_total else 0
        rec_pct = round(100 * rec_pos / rec_total, 1) if rec_total else 0.0 
        c3.metric(
            "Przyjęcie: % pozytywne (#/+)",
            f"{rec_pct}%",
            f"Pos: {rec_pos}/{rec_total} | Over: {rec_over} | Bł.: {rec_err}",
        )

        # Blok – % punktowych
        blk = df_team[df_team[skill_col] == "B"]
        blk_total = len(blk)
        blk_point = int((blk[effect_col] == "#").sum()) if blk_total else 0
        blk_pct = round(100 * blk_point / blk_total, 1) if blk_total else 0.0
        c4.metric(
            "Blok: % punktowych",
            f"{blk_pct}%",
            f"Pkt.: {blk_point} | Próby: {blk_total}",
        )

        st.divider()


def safe_slider_int(label: str, min_v: int, max_v: int, default_v: int):
    """Slider odporny na przypadek min_v >= max_v.
    Jeśli zakres jest pusty/degenerowany, nie renderuje suwaka i zwraca bezpieczną wartość.
    """
    min_v = int(min_v)
    max_v = int(max_v)
    default_v = int(default_v)
    if max_v <= min_v:
        # brak sensownego zakresu – nie pokazuj suwaka
        st.caption(f"{label}: brak zakresu (ustawiono {default_v})")
        return default_v
    # dopnij default w zakres
    default_v = max(min_v, min(default_v, max_v))
    return st.slider(label, min_v, max_v, default_v)


def to_percent(series, precision=1):

    s = pd.to_numeric(series, errors="coerce")
    return (s.round(precision)).astype(float)


# ---- pandas compat helper: apply() bez kolumn grupujących (>=2.2), z fallbackiem
def _to_int_safe(series, default=0):
    """Convert to int safely: coerce non-numeric to NaN, fill with default, cast to int."""
    return pd.to_numeric(series, errors="coerce").fillna(default).astype(int)


def _to_int64_safe(series, default=0):
    """Bezpieczne rzutowanie do Int64 (nullable): NaN→default, zaokrąglenie, Int64."""
    return (
        pd.to_numeric(series, errors="coerce").fillna(default).round(0).astype("Int64")
    )


def _scalar_int(v, default=0):
    """Best-effort scalar to int conversion with explicit default for NaN/None/pd.NA."""
    try:
        n = pd.to_numeric(v, errors="coerce")
    except Exception:
        return default
    return int(n) if pd.notna(n) else default


def _scalar_float(v, default=np.nan):
    """Best-effort scalar to float conversion with explicit default for NaN/None/pd.NA."""
    try:
        n = pd.to_numeric(v, errors="coerce")
    except Exception:
        return default
    if pd.isna(n):
        return default
    try:
        out = float(n)
    except Exception:
        return default
    return out if np.isfinite(out) else default


def _panel_data_ready(
    df_like,
    panel_title: str,
    *,
    required_cols: list[str] | tuple[str, ...] | None = None,
    empty_msg: str = "brak danych w bieżącym zakresie.",
) -> bool:
    """Unified empty-state / missing-column guard for live panels."""
    if df_like is None or getattr(df_like, "empty", True):
        st.info(f"{panel_title}: {empty_msg}")
        return False
    missing = [c for c in (required_cols or []) if c not in df_like.columns]
    if missing:
        st.info(f"{panel_title}: brak kolumn danych: {', '.join(missing)}.")
        return False
    return True


def _decategorize_for_fillna(df: pd.DataFrame) -> pd.DataFrame:
    """Pozwala bezpiecznie użyć fillna('—') na kolumnach kategorialnych."""
    try:
        for _c in df.select_dtypes(include=["category"]).columns:
            df[_c] = df[_c].astype(object)
    except (RuntimeError, TypeError, ValueError, AttributeError):
        pass
    return df


def _apply_no_groups(grouper, func):
    try:
        return grouper.apply(func, include_groups=False)
    except TypeError:
        return grouper.apply(func)


def _df_json_cached(df_in: pd.DataFrame) -> str:
    """
    Cache df.to_json(orient='split') per object id to avoid repeated serialization cost.
    """
    key = "_df_json_cache"
    obj_id = id(df_in)
    cache = st.session_state.get(key, {})
    if cache.get("id") == obj_id and isinstance(cache.get("json"), str):
        return cache["json"]
    s = df_in.to_json(orient="split")
    st.session_state[key] = {"id": obj_id, "json": s}
    return s


# =========================================================
# MODUŁ GRAFICZNY: BOISKO (Wklej to zamiast starej funkcji)
# =========================================================
def render_volley_court(df, team_name, skill="A", mode="end"):
    """
    Rysuje boisko i nanosi punkty akcji.
    df: DataFrame (musi mieć kolumny start_xy lub end_xy)
    """
    if df is None or df.empty:
        st.info("Brak danych do wizualizacji.")
        return

    # 1. Filtrowanie danych dla drużyny i elementu
    d = df[(df["team_name"] == team_name) & (df["skill"] == skill)].copy()
    
    if d.empty:
        st.warning(f"Brak akcji '{skill}' dla zespołu {team_name} w wybranych setach.")
        return

    # 2. Wybór współrzędnych (skąd czy dokąd)
    col_xy = "end_xy" if mode == "end" else "start_xy"

    # Fallback: jeśli nie mamy XY, użyj stref (startZone/endZone) -> środek strefy
    zone_col = "endZone" if mode == "end" else "startZone"

    def _zone_to_xy(z: object):
        """Map volleyball zone (1..9) to approximate (x,y) on 0..100 court.
        This is a fallback when VSM travelPath coords are missing.
        """
        zz = _scalar_int(z, default=None)
        if zz is None:
            return None
        # Approximate centers (x: 0 left .. 100 right, y: 0 bottom .. 100 top)
        # Back row ~ y=15, Front row ~ y=40 on the bottom half (doesn't encode side).
        m = {
            1: (83, 15),
            6: (50, 15),
            5: (17, 15),
            2: (83, 40),
            3: (50, 40),
            4: (17, 40),
            9: (50, 60),
            8: (17, 60),
            7: (83, 60),
        }
        return m.get(zz)

    used_fallback = False

    # 2a) Prefer XY if present and usable
    if col_xy in d.columns:
        try:
            coords = pd.DataFrame(d[col_xy].tolist(), index=d.index)
            if coords.shape[1] >= 2:
                coords.columns = ["x", "y"]
                d = d.join(coords)
            else:
                coords = None
        except Exception:
            coords = None
    else:
        coords = None

    # 2b) If XY missing/broken -> use zone centers
    if ("x" not in d.columns) or ("y" not in d.columns) or d[["x", "y"]].isna().all().all():
        if zone_col in d.columns:
            xy = d[zone_col].apply(_zone_to_xy)
            if xy.notna().any():
                d["x"] = xy.apply(lambda t: t[0] if isinstance(t, tuple) else np.nan)
                d["y"] = xy.apply(lambda t: t[1] if isinstance(t, tuple) else np.nan)
                used_fallback = True

    # 2c) Still no coordinates -> stop gracefully
    if ("x" not in d.columns) or ("y" not in d.columns) or d[["x", "y"]].dropna().empty:
        st.warning(
            "Brak współrzędnych (travelPath) i brak stref (startZone/endZone) – nie da się narysować boiska dla tych akcji."
        )
        return

    if used_fallback:
        st.caption("ℹ️ Boisko zmapowane ze stref (brak travelPath XY w VSM dla tych akcji).")

    # 3. Rysowanie tła boiska (Matplotlib)
    fig, ax = plt.subplots(figsize=(5, 8))
    
    # Kolory dopasowane do trybu (ciemny/jasny w Streamlit)
    is_dark = bool(st.session_state.get("_theme", {}).get("is_dark", True))
    bg_color = "#0e1117" if is_dark else "white"
    line_color = "white" if is_dark else "black"
    
    fig.patch.set_facecolor(bg_color)
    ax.set_facecolor(bg_color)

    # Rysowanie linii boiska (0-100 to standard DataVolley)
    # Obrys
    ax.plot([0, 100], [0, 0], color=line_color, lw=2)
    ax.plot([0, 100], [100, 100], color=line_color, lw=2)
    ax.plot([0, 0], [0, 100], color=line_color, lw=2)
    ax.plot([100, 100], [0, 100], color=line_color, lw=2)
    # Siatka (środek)
    ax.plot([0, 100], [50, 50], color=line_color, lw=3)
    # 3. metr (3m od siatki to ok 16.5 jednostek w skali 100)
    ax.plot([0, 100], [33.5, 33.5], color=line_color, lw=1, ls='--')
    ax.plot([0, 100], [66.5, 66.5], color=line_color, lw=1, ls='--')

    # Ustawienia osi
    ax.set_xlim(-10, 110)
    ax.set_ylim(-10, 110)
    ax.axis('off') # Ukryj osie liczbowe

    # 4. Kolorowanie punktów (Legenda: Zielony=Punkt, Czerwony=Błąd, Szary=Gra)
    colors = d['effect'].map({
        '#': '#00ff00',  # Punkt (Jasny zielony)
        '=': '#ff4b4b',  # Błąd (Czerwony)
        '/': '#ffa500',  # Blok/Półbłąd (Pomarańczowy)
    }).fillna('#555555') # Reszta (Szary)

    # Nanieś kropki
    # --- Robust scaling of DataVolley coordinates ---
    # VSM travelPath often uses a "large" coordinate system (e.g. x~0..1000, y~0..2000 with occasional negatives).
    # If we naively divide by 100, everything collapses to the corner. Instead we normalize to 0..100
    # using robust percentiles (1..99) to avoid outliers.
    x_vals = pd.to_numeric(d['x'], errors='coerce')
    y_vals = pd.to_numeric(d['y'], errors='coerce')

    try:
        if (pd.Series(x_vals).max(skipna=True) or 0) > 200 or (pd.Series(y_vals).max(skipna=True) or 0) > 200:
            x_lo, x_hi = np.nanpercentile(x_vals.values.astype(float), [1, 99])
            y_lo, y_hi = np.nanpercentile(y_vals.values.astype(float), [1, 99])

            # fallback when data is constant / broken
            if not np.isfinite(x_lo) or not np.isfinite(x_hi) or x_hi <= x_lo:
                x_lo, x_hi = float(np.nanmin(x_vals)), float(np.nanmax(x_vals))
            if not np.isfinite(y_lo) or not np.isfinite(y_hi) or y_hi <= y_lo:
                y_lo, y_hi = float(np.nanmin(y_vals)), float(np.nanmax(y_vals))

            # if still degenerate, just keep raw values
            if np.isfinite(x_lo) and np.isfinite(x_hi) and x_hi > x_lo:
                x_vals = (x_vals - x_lo) / (x_hi - x_lo) * 100.0
            if np.isfinite(y_lo) and np.isfinite(y_hi) and y_hi > y_lo:
                y_vals = (y_vals - y_lo) / (y_hi - y_lo) * 100.0

            # clip to the court
            x_vals = x_vals.clip(0, 100)
            y_vals = y_vals.clip(0, 100)
    except (AttributeError, KeyError, TypeError, ValueError):
        pass

    ax.scatter(x_vals, y_vals, c=colors, s=100, edgecolors='white', alpha=0.8)

    # Tytuł
    skill_pl = "Atak" if skill == "A" else "Zagrywka"
    _render_matplotlib_inline(fig)
    
    # Mała legenda pod spodem
    st.caption(f"Mapa: {skill_pl} ({team_name}) | Zielony=Pkt, Czerwony=Błąd")


# === Parse serve speed from 'custom' (e.g. "1_095" -> 95 km/h) ===
def parse_serve_speed_from_custom(val):
    """
    Oczekiwane formy:
      - "1_095"  -> 95
      - "2_105"  -> 105
      - "095" / "95" / "105" (fallback)
    Zwraca int (km/h) lub NaN.
    """
    if val is None:
        return np.nan
    s = str(val).strip()
    if not s:
        return np.nan
    # Preferowana forma z podkreśleniem (np. "1_095")
    m = re.search(r"_(\d{2,3})(?!\d)", s)
    if m:
        try:
            return int(m.group(1).lstrip("0") or "0")
        except Exception:
            return np.nan
    # Fallback: ostatnia grupa 2–3 cyfr
    m2 = re.findall(r"(\d{2,3})(?!\d)", s)
    if m2:
        try:
            return int(m2[-1].lstrip("0") or "0")
        except Exception:
            return np.nan
    return np.nan


_SERVE_TYPE_ORDER = ["SQ", "SM", "ST", "SO"]
_SERVE_TYPE_DISPLAY = {
    "SQ": "Jump",
    "SM": "Float",
    "ST": "Hybryd",
    "SO": "VAR",
}


def _serve_type_label(value: object) -> str:
    token = str(value or "").strip().upper()
    return _SERVE_TYPE_DISPLAY.get(token, str(value))


def _serve_type_display_order(df_in: pd.DataFrame | None = None) -> list[str]:
    cols = [_serve_type_label(tok) for tok in _SERVE_TYPE_ORDER]
    if df_in is None or not isinstance(df_in, pd.DataFrame):
        return cols
    return [c for c in cols if c in df_in.columns]


def _rename_serve_type_display_cols(df_in: pd.DataFrame) -> pd.DataFrame:
    if df_in is None or getattr(df_in, "empty", True):
        return df_in.copy() if isinstance(df_in, pd.DataFrame) else pd.DataFrame()
    out = df_in.copy()
    rename_map = {
        c: _serve_type_label(c)
        for c in out.columns
        if str(c).strip().upper() in _SERVE_TYPE_DISPLAY
    }
    return out.rename(columns=rename_map) if rename_map else out


def parse_serve_type_token(code: object, hit_type: object = None) -> object:
    code_u = str(code or "").strip().upper()
    hit_u = str(hit_type or "").strip().upper()
    if hit_u == "O" or "SO" in code_u:
        return "SO"
    if hit_u == "T" or "ST" in code_u:
        return "ST"
    if hit_u in {"M", "H"} or "SM" in code_u:
        return "SM"
    if hit_u == "Q" or re.search(r"S\d", code_u):
        return "SQ"
    return pd.NA


def _ensure_serve_type(df_in: pd.DataFrame) -> pd.DataFrame:
    if df_in is None or getattr(df_in, "empty", True):
        return df_in.copy() if isinstance(df_in, pd.DataFrame) else pd.DataFrame()
    out = df_in.copy()
    if "serve_type" not in out.columns:
        out["serve_type"] = pd.NA
    mask = pd.Series(True, index=out.index)
    if "skill" in out.columns:
        mask = out["skill"].astype(str).str.upper().eq("S")
    try:
        out.loc[mask, "serve_type"] = out.loc[mask].apply(
            lambda r: parse_serve_type_token(r.get("code"), r.get("hitType")),
            axis=1,
        )
    except (AttributeError, KeyError, TypeError, ValueError):
        pass
    return out


def _serve_type_breakdown_compact(
    serves_df: pd.DataFrame,
    *,
    index_cols: tuple[str, ...] = ("team_name", "player_fullname"),
) -> pd.DataFrame:
    _disp_cols = _serve_type_display_order()
    if serves_df is None or getattr(serves_df, "empty", True):
        return pd.DataFrame(columns=list(index_cols) + _disp_cols)
    d = _ensure_serve_type(serves_df)
    need = set(index_cols) | {"serve_type"}
    if not need.issubset(set(d.columns)):
        return pd.DataFrame(columns=list(index_cols) + _disp_cols)
    if "serve_speed" not in d.columns:
        d["serve_speed"] = np.nan
    d["serve_speed"] = pd.to_numeric(d["serve_speed"], errors="coerce")
    d = d[d["serve_type"].isin(_SERVE_TYPE_ORDER)].copy()
    if d.empty:
        return pd.DataFrame(columns=list(index_cols) + _disp_cols)

    grp = (
        d.groupby(list(index_cols) + ["serve_type"], observed=True)
        .agg(
            próby=("serve_type", "size"),
            avg_kmh=("serve_speed", lambda s: round(float(np.nanmean(s)), 1) if s.notna().any() else np.nan),
        )
        .reset_index()
    )
    grp["wartość"] = grp.apply(
        lambda r: f"{int(r['próby'])}/{'—' if pd.isna(r['avg_kmh']) else round(float(r['avg_kmh']), 1)}",
        axis=1,
    )
    piv = (
        grp.pivot(index=list(index_cols), columns="serve_type", values="wartość")
        .reset_index()
    )
    for token in _SERVE_TYPE_ORDER:
        if token not in piv.columns:
            piv[token] = "—"
    piv = _rename_serve_type_display_cols(piv)
    return piv[list(index_cols) + _disp_cols]


# --- Normalize court zone (handles strings like "Z5", "5", 5, "05") ---
def _norm_zone(z):
    return _norm_zone_impl(z)


# ======== Serve-speed persistence (per player per match) ========
_SERVE_DB_DIR = _PathFS.home() / ".volleystat"
_SERVE_DB_DIR.mkdir(parents=True, exist_ok=True)
_SERVE_DB = _SERVE_DB_DIR / "serve_speeds.csv"


def _serve_match_id_from_path(vsm_path: str) -> str:
    return _serve_match_id_from_path_impl(vsm_path)


def _norm_jersey_keys(k):
    return _norm_jersey_keys_impl(k)


def _vsm_get_in(d, path, default=None):
    return _vsm_get_in_impl(d, path, default)


def _resolve_team_names(data: dict) -> tuple[str, str]:
    return _resolve_team_names_impl(data)


def _build_roster_map(data: dict, side: str):
    return _build_roster_map_impl(data, side)


def _extract_path_endpoints(tpath):
    return _extract_path_endpoints_impl(tpath)


def _build_timeout_row(**kwargs):
    return _build_timeout_row_impl(**kwargs)


def _build_substitution_row(**kwargs):
    return _build_substitution_row_impl(**kwargs)


def _team_name_from_symbol_vsm(team_sym: object, home_name: str, away_name: str) -> str:
    return _team_name_from_symbol_vsm_impl(team_sym, home_name, away_name)


def _build_play_row(**kwargs):
    return _build_play_row_impl(**kwargs)


def _persist_serve_speeds_current(
    df_in: pd.DataFrame,
    vsm_path: str,
    team_scope: list[str] | None = None,
    *,
    min_attempts: int = 1,
) -> pd.DataFrame:
    """
    Build per-player serve-speed summary for current match and append
    (deduplicated) to ~/.volleystat/serve_speeds.csv.

    Returns the per-player summary DataFrame for THIS match with columns:
    ['team_name','player_fullname','avg_kmh','max_kmh','attempts','match_id','date_iso'].
    """
    if df_in is None or df_in.empty or "serve_speed" not in df_in.columns:
        return pd.DataFrame(
            columns=[
                "team_name",
                "player_fullname",
                "avg_kmh",
                "max_kmh",
                "attempts",
                "match_id",
                "date_iso",
            ]
        )

    d = df_in[(df_in["skill"] == "S") & pd.notna(df_in["serve_speed"])].copy()
    if team_scope:
        d = d[d["team_name"].isin(team_scope)]

    if d.empty:
        return pd.DataFrame(
            columns=[
                "team_name",
                "player_fullname",
                "avg_kmh",
                "max_kmh",
                "attempts",
                "match_id",
                "date_iso",
            ]
        )

    try:
        min_attempts = int(max(1, min_attempts))
    except (TypeError, ValueError):
        min_attempts = 1

    g = (
        d.groupby(["team_name", "player_fullname"], observed=True)["serve_speed"]
        .agg(avg_kmh="mean", max_kmh="max", attempts="count")
        .reset_index()
    )
    g["attempts"] = pd.to_numeric(g["attempts"], errors="coerce").fillna(0).round(0).astype(int)
    g = g[g["attempts"] >= min_attempts].copy()
    if g.empty:
        return pd.DataFrame(
            columns=[
                "team_name",
                "player_fullname",
                "avg_kmh",
                "max_kmh",
                "attempts",
                "match_id",
                "date_iso",
            ]
        )
    # add identifiers
    g["match_id"] = _serve_match_id_from_path(vsm_path)
    g["date_iso"] = _dt.date.today().isoformat()

    # upsert to CSV (aktualizuj wiersze dla tego meczu podczas live odświeżeń)
    try:
        key = ["match_id", "team_name", "player_fullname"]
        g = g.drop_duplicates(subset=key, keep="last")

        if _SERVE_DB.exists():
            hist = pd.read_csv(_SERVE_DB)

            # jeśli stara historia ma inny format kolumn – po prostu nadpisz
            if not all(k in hist.columns for k in key):
                g.to_csv(_SERVE_DB, index=False)
            else:
                out = pd.concat([hist, g], ignore_index=True)
                out = out.drop_duplicates(subset=key, keep="last")  # g wygrywa, bo jest “na końcu”
                out.to_csv(_SERVE_DB, index=False)
        else:
            g.to_csv(_SERVE_DB, index=False)
    except (OSError, PermissionError, pd.errors.ParserError, pd.errors.EmptyDataError, ValueError) as e:
        # nie wywalaj aplikacji przez problem z plikiem – tylko pokaż w debug
        try:
            _dbg_exception(e, "Serve speeds: zapis historii")
        except (NameError, AttributeError, TypeError):
            pass

    return g


def _load_serve_speed_history() -> pd.DataFrame:
    """Load ~/.volleystat/serve_speeds.csv if present."""
    if _SERVE_DB.exists():
        try:
            return pd.read_csv(_SERVE_DB)
        except (OSError, PermissionError, pd.errors.ParserError, pd.errors.EmptyDataError, ValueError):
            return pd.DataFrame()
    return pd.DataFrame()


def _lifetime_serve_avg(history_df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute weighted lifetime average km/h per (team, player) across matches:
    sum(avg_kmh * attempts) / sum(attempts). Returns columns:
    ['team_name','player_fullname','lifetime_avg_kmh','matches','attempts_total','lifetime_max_kmh']
    """
    if history_df is None or history_df.empty:
        return pd.DataFrame(
            columns=[
                "team_name",
                "player_fullname",
                "lifetime_avg_kmh",
                "matches",
                "attempts_total",
                "lifetime_max_kmh",
            ]
        )
    d = history_df.copy()
    # Safety: ensure numeric
    d["avg_kmh"] = pd.to_numeric(d.get("avg_kmh"), errors="coerce")
    d["max_kmh"] = pd.to_numeric(d.get("max_kmh"), errors="coerce")
    d["attempts"] = pd.to_numeric(d.get("attempts"), errors="coerce")
    d = d.dropna(subset=["avg_kmh", "attempts"])
    d["w_sum"] = d["avg_kmh"] * d["attempts"]
    g = (
        d.groupby(["team_name", "player_fullname"])
        .agg(
            matches=("match_id", "nunique"),
            attempts_total=("attempts", "sum"),
            w_sum=("w_sum", "sum"),
            lifetime_max_kmh=("max_kmh", "max"),
        )
        .reset_index()
    )
    g["lifetime_avg_kmh"] = (g["w_sum"] / g["attempts_total"]).round(1).fillna(0.0)
    return g[
        [
            "team_name",
            "player_fullname",
            "lifetime_avg_kmh",
            "matches",
            "attempts_total",
            "lifetime_max_kmh",
        ]
    ]


# Helper: Prune serve history file to only allowed teams/players
def _prune_serve_history(
    allowed_teams: list[str], allowed_players: list[str] | None = None
) -> None:
    """
    Trims ~/.volleystat/serve_speeds.csv to only rows where team_name ∈ allowed_teams
    and (if provided) player_fullname ∈ allowed_players.
    Useful when history accidentally contains opponent rows.
    """
    try:
        if not _SERVE_DB.exists():
            return
        dfh = pd.read_csv(_SERVE_DB)
        if "team_name" not in dfh.columns or dfh.empty:
            return
        keep = dfh["team_name"].isin(allowed_teams)
        if allowed_players:
            keep &= dfh["player_fullname"].isin(allowed_players)
        df_new = dfh.loc[keep].copy()
        # Only rewrite if something actually changes
        if len(df_new) != len(dfh):
            df_new.to_csv(_SERVE_DB, index=False)
    except Exception:
        # silent – we don't want to crash the app for file issues
        pass


# ======== Season trends database (all VSM scouts in folder) ========
_SEASON_PLAYER_DB = _SERVE_DB_DIR / "season_players.csv"
_SEASON_ROT_DB = _SERVE_DB_DIR / "season_rotations.csv"
_SEASON_FILES_DB = _SERVE_DB_DIR / "season_files.csv"


def _season_root_norm(root_dir: str) -> str:
    raw = str(root_dir or "").strip().strip('"').strip("'")
    if not raw:
        return ""
    # Common case: pasted folder name without absolute path.
    p0 = _PathFS(raw).expanduser()
    if not p0.is_absolute():
        dsk = _PathFS.home() / "Desktop" / raw
        if dsk.exists():
            p0 = dsk
    # Fuzzy fallback on Desktop when user pasted approximate name.
    if not p0.exists():
        try:
            desk = _PathFS.home() / "Desktop"
            needle = re.sub(r"\s+", " ", p0.name.strip().lower())
            cands = []
            if desk.exists():
                for x in desk.iterdir():
                    if not x.is_dir():
                        continue
                    name_norm = re.sub(r"\s+", " ", x.name.strip().lower())
                    if needle and (needle in name_norm or name_norm in needle):
                        cands.append(x)
            if len(cands) == 1:
                p0 = cands[0]
        except (KeyError, TypeError, ValueError):
            pass
    try:
        return str(p0.resolve())
    except Exception:
        return str(p0)


def _season_match_date_from_path(path: str) -> str:
    """Best-effort match date extraction from filename; fallback to file mtime date."""
    name = ""
    try:
        name = _PathFS(path).stem
    except Exception:
        name = str(path or "")

    # yyyy-mm-dd
    m_iso = re.search(r"(?<!\d)(\d{4}-\d{2}-\d{2})(?!\d)", name)
    if m_iso:
        try:
            return str(pd.to_datetime(m_iso.group(1), errors="coerce").date())
        except (KeyError, TypeError, ValueError):
            pass

    # dd.mm.yyyy
    m_pl = re.search(r"(?<!\d)(\d{1,2})\.(\d{1,2})\.(\d{4})(?!\d)", name)
    if m_pl:
        try:
            d, m, y = int(m_pl.group(1)), int(m_pl.group(2)), int(m_pl.group(3))
            return str(_dt.date(y, m, d))
        except (KeyError, TypeError, ValueError):
            pass

    try:
        ts = _PathFS(path).stat().st_mtime
        return _dt.datetime.fromtimestamp(ts).date().isoformat()
    except Exception:
        return ""


def _season_scan_vsm_files(root_dir: str) -> list[str]:
    root = _PathFS(str(root_dir or "")).expanduser()
    if not root.exists() or not root.is_dir():
        return []
    out: list[str] = []
    try:
        for p in root.rglob("*"):
            try:
                if p.is_file() and p.suffix.lower() == ".vsm":
                    out.append(str(p.resolve()))
            except Exception:
                continue
    except Exception:
        return []
    return sorted(out)


def _season_quick_scan_info(root_dir: str) -> tuple[int, bool]:
    root = _PathFS(str(root_dir or "")).expanduser()
    if not root.exists() or not root.is_dir():
        return 0, False
    n = 0
    try:
        for p in root.rglob("*"):
            try:
                if p.is_file() and p.suffix.lower() == ".vsm":
                    n += 1
            except Exception:
                continue
    except Exception:
        return 0, True
    return int(n), True


def _season_player_summary_from_match(
    match_df: pd.DataFrame,
    *,
    match_id: str,
    match_date: str,
    source_root: str,
    source_path: str,
    file_sig: str,
) -> pd.DataFrame:
    cols = [
        "source_root",
        "source_path",
        "file_sig",
        "match_id",
        "match_date",
        "team_name",
        "player_fullname",
        "player_no",
        "sets_played",
        "actions",
        "attack_t",
        "attack_kill",
        "attack_err",
        "attack_block",
        "serve_t",
        "serve_ace",
        "serve_err",
        "rx_t",
        "rx_pos",
        "rx_exc",
        "rx_err",
        "block_t",
        "block_point",
    ]
    if match_df is None or getattr(match_df, "empty", True):
        return pd.DataFrame(columns=cols)

    d = match_df.copy()
    for c in ["team_name", "player_fullname", "skill", "effect"]:
        if c not in d.columns:
            return pd.DataFrame(columns=cols)

    if "skill" in d.columns:
        d = d[
            ~d["skill"]
            .astype(str)
            .str.upper()
            .isin({"TO", "T", "TIMEOUT", "SUB", "SUBSTITUTION"})
        ].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    d["player_no"] = (
        d.get("player_number")
        if "player_number" in d.columns
        else d.get("player")
    )
    d["player_no"] = d["player_no"].map(_normalize_player_number).fillna("")
    d["player_fullname"] = d["player_fullname"].astype(str).str.strip()
    d = d[d["player_fullname"] != ""].copy()

    d4 = d[d["skill"].astype(str).isin({"A", "S", "R", "B"})].copy()
    if d4.empty:
        return pd.DataFrame(columns=cols)

    keys = ["team_name", "player_fullname", "player_no"]
    base = (
        d4.groupby(keys, observed=True)
        .size()
        .rename("actions")
        .reset_index()
    )

    if "setNumber" in d4.columns:
        sets = (
            d4.groupby(keys, observed=True)["setNumber"]
            .nunique()
            .rename("sets_played")
            .reset_index()
        )
        base = base.merge(sets, on=keys, how="left")
    else:
        base["sets_played"] = 0

    def _cnt(skill_code: str) -> pd.DataFrame:
        x = d4[d4["skill"].astype(str) == str(skill_code)].copy()
        if x.empty:
            return pd.DataFrame(columns=keys + ["t", "kill", "err", "blk", "pos", "exc"])
        return (
            x.groupby(keys, observed=True)["effect"]
            .agg(
                t="size",
                kill=lambda s: int((s.astype(str) == "#").sum()),
                err=lambda s: int((s.astype(str) == "=").sum()),
                blk=lambda s: int((s.astype(str) == "/").sum()),
                pos=lambda s: int(((s.astype(str) == "+") | (s.astype(str) == "#")).sum()),
                exc=lambda s: int((s.astype(str) == "#").sum()),
            )
            .reset_index()
        )

    a = _cnt("A").rename(columns={"t": "attack_t", "kill": "attack_kill", "err": "attack_err", "blk": "attack_block"})
    s = _cnt("S").rename(columns={"t": "serve_t", "kill": "serve_ace", "err": "serve_err"})
    r = _cnt("R").rename(columns={"t": "rx_t", "pos": "rx_pos", "exc": "rx_exc", "err": "rx_err"})
    b = _cnt("B").rename(columns={"t": "block_t", "kill": "block_point"})

    out = base.copy()
    out = out.merge(a[keys + ["attack_t", "attack_kill", "attack_err", "attack_block"]] if not a.empty else pd.DataFrame(columns=keys + ["attack_t", "attack_kill", "attack_err", "attack_block"]), on=keys, how="left")
    out = out.merge(s[keys + ["serve_t", "serve_ace", "serve_err"]] if not s.empty else pd.DataFrame(columns=keys + ["serve_t", "serve_ace", "serve_err"]), on=keys, how="left")
    out = out.merge(r[keys + ["rx_t", "rx_pos", "rx_exc", "rx_err"]] if not r.empty else pd.DataFrame(columns=keys + ["rx_t", "rx_pos", "rx_exc", "rx_err"]), on=keys, how="left")
    out = out.merge(b[keys + ["block_t", "block_point"]] if not b.empty else pd.DataFrame(columns=keys + ["block_t", "block_point"]), on=keys, how="left")

    for c in [
        "sets_played",
        "actions",
        "attack_t",
        "attack_kill",
        "attack_err",
        "attack_block",
        "serve_t",
        "serve_ace",
        "serve_err",
        "rx_t",
        "rx_pos",
        "rx_exc",
        "rx_err",
        "block_t",
        "block_point",
    ]:
        out[c] = pd.to_numeric(out.get(c), errors="coerce").fillna(0).round(0).astype(int)

    out["source_root"] = str(source_root or "")
    out["source_path"] = str(source_path or "")
    out["file_sig"] = str(file_sig or "")
    out["match_id"] = str(match_id or "")
    out["match_date"] = str(match_date or "")
    return out[cols].copy()


def _rotation_row_to_num(rot_txt: object) -> int | None:
    s = str(rot_txt or "").strip().upper()
    m = re.search(r"(\d+)", s)
    if not m:
        return None
    try:
        v = int(m.group(1))
        return v if 1 <= v <= 6 else None
    except Exception:
        return None


def _wins_from_pct_n(pct: object, n: object) -> int:
    try:
        nn = _scalar_float(n, default=np.nan)
        pp = _scalar_float(pct, default=np.nan)
        if not np.isfinite(nn) or nn <= 0 or not np.isfinite(pp):
            return 0
        return int(round(nn * pp / 100.0))
    except Exception:
        return 0


def _rotation_snapshot_to_season_rows(
    rot_df: pd.DataFrame,
    *,
    team_name: str,
    match_id: str,
    match_date: str,
    source_root: str,
    source_path: str,
    file_sig: str,
) -> pd.DataFrame:
    cols = [
        "source_root",
        "source_path",
        "file_sig",
        "match_id",
        "match_date",
        "team_name",
        "rotation",
        "so_n",
        "so_clean_n",
        "so_total_pct",
        "so_clean_pct",
        "so_wins",
        "so_clean_wins",
        "bp_n",
        "bp_clean_n",
        "bp_total_pct",
        "bp_clean_pct",
        "bp_wins",
        "bp_clean_wins",
    ]
    if rot_df is None or getattr(rot_df, "empty", True):
        return pd.DataFrame(columns=cols)

    rows: list[dict] = []
    for _, r in rot_df.iterrows():
        rot = _rotation_row_to_num(r.get("Rotacja"))
        if rot is None:
            continue
        so_n_raw = pd.to_numeric(r.get("SO n"), errors="coerce")
        so_clean_n_raw = pd.to_numeric(r.get("SO clean n"), errors="coerce")
        bp_n_raw = pd.to_numeric(r.get("BP n"), errors="coerce")
        bp_clean_n_raw = pd.to_numeric(r.get("BP clean n"), errors="coerce")
        so_n = int(so_n_raw) if pd.notna(so_n_raw) else 0
        so_clean_n = int(so_clean_n_raw) if pd.notna(so_clean_n_raw) else 0
        bp_n = int(bp_n_raw) if pd.notna(bp_n_raw) else 0
        bp_clean_n = int(bp_clean_n_raw) if pd.notna(bp_clean_n_raw) else 0
        so_total_pct = _scalar_float(r.get("SO total %"), default=np.nan)
        so_clean_pct = _scalar_float(r.get("SO clean %"), default=np.nan)
        bp_total_pct = _scalar_float(r.get("BP total %"), default=np.nan)
        bp_clean_pct = _scalar_float(r.get("BP clean %"), default=np.nan)
        rows.append(
            {
                "source_root": str(source_root or ""),
                "source_path": str(source_path or ""),
                "file_sig": str(file_sig or ""),
                "match_id": str(match_id or ""),
                "match_date": str(match_date or ""),
                "team_name": str(team_name or ""),
                "rotation": int(rot),
                "so_n": so_n,
                "so_clean_n": so_clean_n,
                "so_total_pct": so_total_pct,
                "so_clean_pct": so_clean_pct,
                "so_wins": _wins_from_pct_n(so_total_pct, so_n),
                "so_clean_wins": _wins_from_pct_n(so_clean_pct, so_clean_n),
                "bp_n": bp_n,
                "bp_clean_n": bp_clean_n,
                "bp_total_pct": bp_total_pct,
                "bp_clean_pct": bp_clean_pct,
                "bp_wins": _wins_from_pct_n(bp_total_pct, bp_n),
                "bp_clean_wins": _wins_from_pct_n(bp_clean_pct, bp_clean_n),
            }
        )
    return pd.DataFrame(rows, columns=cols)


def _season_rotation_summary_from_match(
    match_df: pd.DataFrame,
    *,
    match_id: str,
    match_date: str,
    source_root: str,
    source_path: str,
    file_sig: str,
) -> pd.DataFrame:
    cols = [
        "source_root",
        "source_path",
        "file_sig",
        "match_id",
        "match_date",
        "team_name",
        "rotation",
        "so_n",
        "so_clean_n",
        "so_total_pct",
        "so_clean_pct",
        "so_wins",
        "so_clean_wins",
        "bp_n",
        "bp_clean_n",
        "bp_total_pct",
        "bp_clean_pct",
        "bp_wins",
        "bp_clean_wins",
    ]
    if match_df is None or getattr(match_df, "empty", True):
        return pd.DataFrame(columns=cols)

    d = match_df.copy()
    if "team_name" not in d.columns:
        return pd.DataFrame(columns=cols)
    teams = sorted(d["team_name"].dropna().astype(str).unique().tolist())
    if not teams:
        return pd.DataFrame(columns=cols)

    out_parts: list[pd.DataFrame] = []
    for t in teams:
        try:
            rot = so_bp_clean_by_rotation_snapshot(d, t, set_filter=None)
        except Exception:
            rot = pd.DataFrame()
        rr = _rotation_snapshot_to_season_rows(
            rot,
            team_name=t,
            match_id=match_id,
            match_date=match_date,
            source_root=source_root,
            source_path=source_path,
            file_sig=file_sig,
        )
        if not rr.empty:
            out_parts.append(rr)

    if not out_parts:
        return pd.DataFrame(columns=cols)
    return pd.concat(out_parts, ignore_index=True)


def _season_build_database(folder_path: str) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Build season summaries from all .vsm files in folder (recursive)."""
    src_root = _season_root_norm(folder_path)
    files = _season_scan_vsm_files(src_root)

    file_rows: list[dict] = []
    p_parts: list[pd.DataFrame] = []
    r_parts: list[pd.DataFrame] = []

    for i, path in enumerate(files, start=1):
        sig = _file_signature(path)
        match_id = _serve_match_id_from_path(path)
        match_date = _season_match_date_from_path(path)
        status = "ok"
        teams_txt = ""
        rows_n = 0
        try:
            dfm = load_vsm_actions(path)
            rows_n = int(len(dfm)) if dfm is not None else 0
            if dfm is None or dfm.empty:
                status = "empty"
            else:
                try:
                    teams_txt = "|".join(sorted(dfm["team_name"].dropna().astype(str).unique().tolist()))
                except Exception:
                    teams_txt = ""
                pp = _season_player_summary_from_match(
                    dfm,
                    match_id=match_id,
                    match_date=match_date,
                    source_root=src_root,
                    source_path=path,
                    file_sig=sig,
                )
                rr = _season_rotation_summary_from_match(
                    dfm,
                    match_id=match_id,
                    match_date=match_date,
                    source_root=src_root,
                    source_path=path,
                    file_sig=sig,
                )
                if not pp.empty:
                    p_parts.append(pp)
                if not rr.empty:
                    r_parts.append(rr)
        except Exception:
            status = "error"

        file_rows.append(
            {
                "source_root": src_root,
                "source_path": path,
                "file_sig": sig,
                "match_id": match_id,
                "match_date": match_date,
                "plays_rows": rows_n,
                "teams": teams_txt,
                "status": status,
                "scan_idx": i,
                "scanned_at": _dt.datetime.now().isoformat(timespec="seconds"),
            }
        )

    players_df = pd.concat(p_parts, ignore_index=True) if p_parts else pd.DataFrame()
    rots_df = pd.concat(r_parts, ignore_index=True) if r_parts else pd.DataFrame()
    files_df = pd.DataFrame(file_rows)

    if not players_df.empty:
        players_df = players_df.drop_duplicates(
            subset=["source_root", "match_id", "team_name", "player_fullname"],
            keep="last",
        ).reset_index(drop=True)
    if not rots_df.empty:
        rots_df = rots_df.drop_duplicates(
            subset=["source_root", "match_id", "team_name", "rotation"],
            keep="last",
        ).reset_index(drop=True)
    if not files_df.empty:
        files_df = files_df.drop_duplicates(
            subset=["source_root", "source_path", "file_sig"],
            keep="last",
        ).reset_index(drop=True)

    return players_df, rots_df, files_df


def _season_save_database(players_df: pd.DataFrame, rots_df: pd.DataFrame, files_df: pd.DataFrame) -> None:
    try:
        if players_df is None or players_df.empty:
            pd.DataFrame().to_csv(_SEASON_PLAYER_DB, index=False)
        else:
            players_df.to_csv(_SEASON_PLAYER_DB, index=False)
    except (AttributeError, KeyError, TypeError, ValueError):
        pass
    try:
        if rots_df is None or rots_df.empty:
            pd.DataFrame().to_csv(_SEASON_ROT_DB, index=False)
        else:
            rots_df.to_csv(_SEASON_ROT_DB, index=False)
    except (AttributeError, KeyError, TypeError, ValueError):
        pass
    try:
        if files_df is None or files_df.empty:
            pd.DataFrame().to_csv(_SEASON_FILES_DB, index=False)
        else:
            files_df.to_csv(_SEASON_FILES_DB, index=False)
    except Exception:
        pass


def _season_load_database(folder_path: str) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    root_norm = _season_root_norm(folder_path)
    def _load_one(path: _PathFS) -> pd.DataFrame:
        if not path.exists():
            return pd.DataFrame()
        try:
            return pd.read_csv(path)
        except Exception:
            return pd.DataFrame()

    p = _load_one(_SEASON_PLAYER_DB)
    r = _load_one(_SEASON_ROT_DB)
    f = _load_one(_SEASON_FILES_DB)

    if not p.empty and "source_root" in p.columns:
        p_f = p[p["source_root"].astype(str) == str(root_norm)].copy()
        p = p_f if not p_f.empty else p
    if not r.empty and "source_root" in r.columns:
        r_f = r[r["source_root"].astype(str) == str(root_norm)].copy()
        r = r_f if not r_f.empty else r
    if not f.empty and "source_root" in f.columns:
        f_f = f[f["source_root"].astype(str) == str(root_norm)].copy()
        f = f_f if not f_f.empty else f
    return p, r, f


def _season_window_match_ids(df_hist: pd.DataFrame, window_pick: str) -> list[str]:
    if df_hist is None or getattr(df_hist, "empty", True):
        return []
    d = df_hist.copy()
    if "match_id" not in d.columns:
        return []
    d["match_date_dt"] = pd.to_datetime(d.get("match_date"), errors="coerce")
    mx = (
        d[["match_id", "match_date_dt"]]
        .drop_duplicates("match_id", keep="last")
        .sort_values(["match_date_dt", "match_id"], ascending=[False, False], kind="mergesort")
    )
    ids = mx["match_id"].astype(str).tolist()
    if str(window_pick) == "Last 3":
        return ids[:3]
    if str(window_pick) == "Last 5":
        return ids[:5]
    return ids


def _season_aggregate_player_form(player_rows: pd.DataFrame) -> pd.DataFrame:
    cols = [
        "player_fullname",
        "player_no",
        "matches",
        "actions",
        "attack_t",
        "attack_kill",
        "attack_err",
        "attack_block",
        "serve_t",
        "serve_ace",
        "serve_err",
        "rx_t",
        "rx_pos",
        "rx_exc",
        "rx_err",
        "block_t",
        "block_point",
        "attack_kill_pct",
        "attack_eff_pct",
        "rx_pos_pct",
        "serve_ace_pct",
    ]
    if player_rows is None or getattr(player_rows, "empty", True):
        return pd.DataFrame(columns=cols)

    d = player_rows.copy()
    for c in [
        "player_fullname",
        "player_no",
        "match_id",
        "actions",
        "attack_t",
        "attack_kill",
        "attack_err",
        "attack_block",
        "serve_t",
        "serve_ace",
        "serve_err",
        "rx_t",
        "rx_pos",
        "rx_exc",
        "rx_err",
        "block_t",
        "block_point",
    ]:
        if c not in d.columns:
            d[c] = pd.NA

    num_cols = [
        "actions",
        "attack_t",
        "attack_kill",
        "attack_err",
        "attack_block",
        "serve_t",
        "serve_ace",
        "serve_err",
        "rx_t",
        "rx_pos",
        "rx_exc",
        "rx_err",
        "block_t",
        "block_point",
    ]
    for c in num_cols:
        d[c] = pd.to_numeric(d[c], errors="coerce").fillna(0)

    d["player_no"] = d["player_no"].map(_normalize_player_number).fillna("")
    g = (
        d.groupby(["player_fullname"], observed=True)
        .agg(
            matches=("match_id", "nunique"),
            actions=("actions", "sum"),
            attack_t=("attack_t", "sum"),
            attack_kill=("attack_kill", "sum"),
            attack_err=("attack_err", "sum"),
            attack_block=("attack_block", "sum"),
            serve_t=("serve_t", "sum"),
            serve_ace=("serve_ace", "sum"),
            serve_err=("serve_err", "sum"),
            rx_t=("rx_t", "sum"),
            rx_pos=("rx_pos", "sum"),
            rx_exc=("rx_exc", "sum"),
            rx_err=("rx_err", "sum"),
            block_t=("block_t", "sum"),
            block_point=("block_point", "sum"),
            player_no=("player_no", lambda s: next((x for x in s.astype(str).tolist() if str(x).strip()), "")),
        )
        .reset_index()
    )

    g["attack_kill_pct"] = np.where(
        pd.to_numeric(g["attack_t"], errors="coerce") > 0,
        100.0 * pd.to_numeric(g["attack_kill"], errors="coerce") / pd.to_numeric(g["attack_t"], errors="coerce"),
        np.nan,
    ).round(1)
    g["attack_eff_pct"] = np.where(
        pd.to_numeric(g["attack_t"], errors="coerce") > 0,
        100.0
        * (
            pd.to_numeric(g["attack_kill"], errors="coerce")
            - pd.to_numeric(g["attack_err"], errors="coerce")
            - pd.to_numeric(g["attack_block"], errors="coerce")
        )
        / pd.to_numeric(g["attack_t"], errors="coerce"),
        np.nan,
    ).round(1)
    g["rx_pos_pct"] = np.where(
        pd.to_numeric(g["rx_t"], errors="coerce") > 0,
        100.0 * pd.to_numeric(g["rx_pos"], errors="coerce") / pd.to_numeric(g["rx_t"], errors="coerce"),
        np.nan,
    ).round(1)
    g["serve_ace_pct"] = np.where(
        pd.to_numeric(g["serve_t"], errors="coerce") > 0,
        100.0 * pd.to_numeric(g["serve_ace"], errors="coerce") / pd.to_numeric(g["serve_t"], errors="coerce"),
        np.nan,
    ).round(1)

    for c in [
        "matches",
        "actions",
        "attack_t",
        "attack_kill",
        "attack_err",
        "attack_block",
        "serve_t",
        "serve_ace",
        "serve_err",
        "rx_t",
        "rx_pos",
        "rx_exc",
        "rx_err",
        "block_t",
        "block_point",
    ]:
        g[c] = pd.to_numeric(g[c], errors="coerce").fillna(0).round(0).astype("Int64")
    return g[cols].copy()


def _season_aggregate_rotation_form(rot_rows: pd.DataFrame) -> pd.DataFrame:
    cols = [
        "rotation",
        "matches",
        "so_n",
        "so_clean_n",
        "so_total_pct",
        "so_clean_pct",
        "bp_n",
        "bp_clean_n",
        "bp_total_pct",
        "bp_clean_pct",
    ]
    if rot_rows is None or getattr(rot_rows, "empty", True):
        return pd.DataFrame(columns=cols)
    d = rot_rows.copy()
    for c in [
        "rotation",
        "match_id",
        "so_n",
        "so_clean_n",
        "so_wins",
        "so_clean_wins",
        "bp_n",
        "bp_clean_n",
        "bp_wins",
        "bp_clean_wins",
    ]:
        if c not in d.columns:
            d[c] = 0
    for c in ["rotation", "so_n", "so_clean_n", "so_wins", "so_clean_wins", "bp_n", "bp_clean_n", "bp_wins", "bp_clean_wins"]:
        d[c] = pd.to_numeric(d[c], errors="coerce").fillna(0)
    d = d[(d["rotation"] >= 1) & (d["rotation"] <= 6)].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    g = (
        d.groupby("rotation", observed=True)
        .agg(
            matches=("match_id", "nunique"),
            so_n=("so_n", "sum"),
            so_clean_n=("so_clean_n", "sum"),
            so_wins=("so_wins", "sum"),
            so_clean_wins=("so_clean_wins", "sum"),
            bp_n=("bp_n", "sum"),
            bp_clean_n=("bp_clean_n", "sum"),
            bp_wins=("bp_wins", "sum"),
            bp_clean_wins=("bp_clean_wins", "sum"),
        )
        .reset_index()
    )
    g["so_total_pct"] = np.where(g["so_n"] > 0, 100.0 * g["so_wins"] / g["so_n"], np.nan).round(1)
    g["so_clean_pct"] = np.where(g["so_clean_n"] > 0, 100.0 * g["so_clean_wins"] / g["so_clean_n"], np.nan).round(1)
    g["bp_total_pct"] = np.where(g["bp_n"] > 0, 100.0 * g["bp_wins"] / g["bp_n"], np.nan).round(1)
    g["bp_clean_pct"] = np.where(g["bp_clean_n"] > 0, 100.0 * g["bp_clean_wins"] / g["bp_clean_n"], np.nan).round(1)

    for c in ["rotation", "matches", "so_n", "so_clean_n", "bp_n", "bp_clean_n"]:
        g[c] = pd.to_numeric(g[c], errors="coerce").fillna(0).round(0).astype("Int64")
    return g[cols].copy()


def render_season_trends_panel(
    current_df: pd.DataFrame,
    season_players_df: pd.DataFrame,
    season_rot_df: pd.DataFrame,
    *,
    team_list: list[str],
    current_match_id: str,
) -> None:
    st.markdown("### 📈 Season Trends – Last 3 / Last 5 / Sezon")
    st.caption("Porównanie live do bazy sezonowej z folderu scoutów VSM.")

    if not team_list:
        st.info("Season Trends: brak drużyn w bieżących danych.")
        return

    default_idx = team_list.index(ALURON_NAME) if ALURON_NAME in team_list else 0
    c1, c2, c3 = st.columns([1.2, 0.8, 0.8])
    with c1:
        team_pick = st.selectbox("Zespół (trendy)", team_list, index=default_idx, key="season_trends_team")
    with c2:
        win_pick = st.selectbox("Okno", ["Last 3", "Last 5", "Sezon"], index=1, key="season_trends_window")
    with c3:
        min_samples = int(
            st.number_input(
                "Min prób (Atak/Rec.)",
                min_value=1,
                max_value=80,
                value=8,
                step=1,
                key="season_trends_min_samples",
            )
        )

    if season_players_df is None or season_players_df.empty:
        st.info("Baza sezonowa zawodników jest pusta. Użyj w sidebarze: 🔁 Odśwież bazę sezonu.")
        return

    hist_p = season_players_df.copy()
    if "team_name" in hist_p.columns:
        hist_p = hist_p[hist_p["team_name"].astype(str) == str(team_pick)].copy()
    if "match_id" in hist_p.columns and str(current_match_id).strip():
        hist_p = hist_p[hist_p["match_id"].astype(str) != str(current_match_id)].copy()

    match_ids = _season_window_match_ids(hist_p, win_pick)
    if match_ids:
        hist_p = hist_p[hist_p["match_id"].astype(str).isin(match_ids)].copy()
    else:
        hist_p = pd.DataFrame(columns=hist_p.columns)

    curr_match_date = _dt.date.today().isoformat()
    curr_p_rows = _season_player_summary_from_match(
        current_df,
        match_id="__CURRENT__",
        match_date=curr_match_date,
        source_root="__LIVE__",
        source_path="__LIVE__",
        file_sig="__LIVE__",
    )
    curr_p_rows = curr_p_rows[curr_p_rows["team_name"].astype(str) == str(team_pick)].copy()

    cur_form = _season_aggregate_player_form(curr_p_rows)
    hist_form = _season_aggregate_player_form(hist_p)

    if cur_form.empty and hist_form.empty:
        st.info("Season Trends: brak danych dla wybranego zespołu.")
        return

    compare = cur_form.merge(
        hist_form,
        on="player_fullname",
        how="outer",
        suffixes=("_live", "_hist"),
    )
    for c in ["player_no_live", "player_no_hist"]:
        if c not in compare.columns:
            compare[c] = ""
    compare["Nr"] = np.where(
        compare["player_no_live"].astype(str).str.strip() != "",
        compare["player_no_live"],
        compare["player_no_hist"],
    )
    compare["Zawodnik"] = compare["player_fullname"]

    metric_pairs = [
        ("attack_kill_pct", "Atak Pkt %"),
        ("attack_eff_pct", "Atak Eff %"),
        ("rx_pos_pct", "Rec. +/# %"),
        ("serve_ace_pct", "Serwis Ace %"),
    ]
    for key, label in metric_pairs:
        live_c = f"{key}_live"
        hist_c = f"{key}_hist"
        if live_c not in compare.columns:
            compare[live_c] = np.nan
        if hist_c not in compare.columns:
            compare[hist_c] = np.nan
        compare[f"{label} LIVE"] = pd.to_numeric(compare[live_c], errors="coerce").round(1)
        compare[f"{label} {win_pick}"] = pd.to_numeric(compare[hist_c], errors="coerce").round(1)
        compare[f"Δ {label} (pp)"] = (
            pd.to_numeric(compare[f"{label} LIVE"], errors="coerce")
            - pd.to_numeric(compare[f"{label} {win_pick}"], errors="coerce")
        ).round(1)

    for c in ["attack_t_live", "attack_t_hist", "rx_t_live", "rx_t_hist", "matches_hist"]:
        if c not in compare.columns:
            compare[c] = 0
    compare["Atak T LIVE"] = pd.to_numeric(compare["attack_t_live"], errors="coerce").fillna(0).round(0).astype("Int64")
    compare["Atak T HIST"] = pd.to_numeric(compare["attack_t_hist"], errors="coerce").fillna(0).round(0).astype("Int64")
    compare["Rec. T LIVE"] = pd.to_numeric(compare["rx_t_live"], errors="coerce").fillna(0).round(0).astype("Int64")
    compare["Rec. T HIST"] = pd.to_numeric(compare["rx_t_hist"], errors="coerce").fillna(0).round(0).astype("Int64")
    compare["Mecze HIST"] = pd.to_numeric(compare["matches_hist"], errors="coerce").fillna(0).round(0).astype("Int64")

    compare_all = compare.copy()
    sample_mask = (
        (pd.to_numeric(compare["Atak T LIVE"], errors="coerce").fillna(0) >= int(min_samples))
        | (pd.to_numeric(compare["Rec. T LIVE"], errors="coerce").fillna(0) >= int(min_samples))
    )
    excluded_by_threshold = compare_all[~sample_mask].copy()
    compare = compare_all[sample_mask].copy()

    matches_hist_n = int(len(set(match_ids)))
    players_n = int(len(compare))
    worst_txt = "—"
    if not compare.empty:
        try:
            w = compare.sort_values("Δ Rec. +/# % (pp)", ascending=True, kind="mergesort").iloc[0]
            worst_delta = _scalar_float(w.get("Δ Rec. +/# % (pp)"), default=np.nan)
            worst_txt = (
                f"{str(w.get('Zawodnik'))}: {worst_delta:+.1f} pp"
                if np.isfinite(worst_delta)
                else "—"
            )
        except Exception:
            worst_txt = "—"

    k1, k2, k3 = st.columns(3)
    k1.metric("Mecze w bazie (okno)", f"{matches_hist_n}")
    k2.metric("Zawodnicy w trendzie", f"{players_n}")
    k3.metric("Największy spadek Rec.", worst_txt)

    excluded_n = int(len(excluded_by_threshold))
    if excluded_n > 0:
        st.caption(
            f"Pominięto {excluded_n} zawodników przez próg Min prób (Atak/Rec. = {int(min_samples)})."
        )
        with st.expander("Kto został pominięty przez próg", expanded=False):
            show_compact_df(
                excluded_by_threshold[
                    ["Nr", "Zawodnik", "Atak T LIVE", "Rec. T LIVE"]
                ].sort_values(["Atak T LIVE", "Rec. T LIVE"], ascending=[False, False], kind="mergesort"),
                int_cols=["Atak T LIVE", "Rec. T LIVE"],
                height=220,
            )

    if compare.empty:
        st.info("Brak zawodników spełniających próg prób LIVE.")
    else:
        show_compact_df(
            compare[
                [
                    "Nr",
                    "Zawodnik",
                    "Mecze HIST",
                    "Atak T LIVE",
                    "Atak T HIST",
                    "Atak Pkt % LIVE",
                    f"Atak Pkt % {win_pick}",
                    "Δ Atak Pkt % (pp)",
                    "Atak Eff % LIVE",
                    f"Atak Eff % {win_pick}",
                    "Δ Atak Eff % (pp)",
                    "Rec. T LIVE",
                    "Rec. T HIST",
                    "Rec. +/# % LIVE",
                    f"Rec. +/# % {win_pick}",
                    "Δ Rec. +/# % (pp)",
                    "Serwis Ace % LIVE",
                    f"Serwis Ace % {win_pick}",
                    "Δ Serwis Ace % (pp)",
                ]
            ],
            int_cols=["Mecze HIST", "Atak T LIVE", "Atak T HIST", "Rec. T LIVE", "Rec. T HIST"],
            percent_cols=[
                "Atak Pkt % LIVE",
                f"Atak Pkt % {win_pick}",
                "Atak Eff % LIVE",
                f"Atak Eff % {win_pick}",
                "Rec. +/# % LIVE",
                f"Rec. +/# % {win_pick}",
                "Serwis Ace % LIVE",
                f"Serwis Ace % {win_pick}",
            ],
            float_cols=[
                "Δ Atak Pkt % (pp)",
                "Δ Atak Eff % (pp)",
                "Δ Rec. +/# % (pp)",
                "Δ Serwis Ace % (pp)",
            ],
            precision=1,
            height=330,
            gradient_map=gradient_theme(
                green=[
                    "Atak Pkt % LIVE",
                    "Atak Eff % LIVE",
                    "Rec. +/# % LIVE",
                ],
                orange=[
                    "Δ Atak Pkt % (pp)",
                    "Δ Atak Eff % (pp)",
                ],
                red=["Δ Rec. +/# % (pp)"],
            ),
        )

    # Rotation trends
    if season_rot_df is None or season_rot_df.empty:
        st.caption("Rotacje sezonowe: brak danych (zbuduj bazę).")
        return

    hist_r = season_rot_df.copy()
    if "team_name" in hist_r.columns:
        hist_r = hist_r[hist_r["team_name"].astype(str) == str(team_pick)].copy()
    if "match_id" in hist_r.columns and str(current_match_id).strip():
        hist_r = hist_r[hist_r["match_id"].astype(str) != str(current_match_id)].copy()
    if match_ids:
        hist_r = hist_r[hist_r["match_id"].astype(str).isin(match_ids)].copy()
    else:
        hist_r = pd.DataFrame(columns=hist_r.columns)

    cur_rot_snap = so_bp_clean_by_rotation_snapshot(current_df, team_pick, set_filter=None)
    cur_r_rows = _rotation_snapshot_to_season_rows(
        cur_rot_snap,
        team_name=team_pick,
        match_id="__CURRENT__",
        match_date=curr_match_date,
        source_root="__LIVE__",
        source_path="__LIVE__",
        file_sig="__LIVE__",
    )
    cur_r = _season_aggregate_rotation_form(cur_r_rows)
    hist_r_agg = _season_aggregate_rotation_form(hist_r)

    if cur_r.empty and hist_r_agg.empty:
        st.caption("Rotacje: brak danych do porównania.")
        return

    rr = cur_r.merge(hist_r_agg, on="rotation", how="outer", suffixes=("_live", "_hist"))
    rr["Rotacja"] = pd.to_numeric(rr["rotation"], errors="coerce").fillna(0).round(0).astype("Int64")
    rr["Rotacja"] = rr["Rotacja"].map(lambda x: f"P{int(x)}" if pd.notna(x) and int(x) > 0 else "P?")

    for col in [
        "so_clean_pct_live",
        "so_clean_pct_hist",
        "bp_clean_pct_live",
        "bp_clean_pct_hist",
        "so_n_live",
        "so_n_hist",
        "bp_n_live",
        "bp_n_hist",
    ]:
        if col not in rr.columns:
            rr[col] = np.nan if col.endswith("pct_live") or col.endswith("pct_hist") else 0

    rr["SO clean LIVE %"] = pd.to_numeric(rr["so_clean_pct_live"], errors="coerce").round(1)
    rr[f"SO clean {win_pick} %"] = pd.to_numeric(rr["so_clean_pct_hist"], errors="coerce").round(1)
    rr["Δ SO clean (pp)"] = (rr["SO clean LIVE %"] - rr[f"SO clean {win_pick} %"]).round(1)
    rr["BP clean LIVE %"] = pd.to_numeric(rr["bp_clean_pct_live"], errors="coerce").round(1)
    rr[f"BP clean {win_pick} %"] = pd.to_numeric(rr["bp_clean_pct_hist"], errors="coerce").round(1)
    rr["Δ BP clean (pp)"] = (rr["BP clean LIVE %"] - rr[f"BP clean {win_pick} %"]).round(1)
    rr["SO n LIVE"] = pd.to_numeric(rr["so_n_live"], errors="coerce").fillna(0).round(0).astype("Int64")
    rr["SO n HIST"] = pd.to_numeric(rr["so_n_hist"], errors="coerce").fillna(0).round(0).astype("Int64")
    rr["BP n LIVE"] = pd.to_numeric(rr["bp_n_live"], errors="coerce").fillna(0).round(0).astype("Int64")
    rr["BP n HIST"] = pd.to_numeric(rr["bp_n_hist"], errors="coerce").fillna(0).round(0).astype("Int64")
    rr = rr.sort_values("rotation", kind="mergesort")

    st.caption("Rotacje – LIVE vs okno sezonowe")
    show_compact_df(
        rr[
            [
                "Rotacja",
                "SO n LIVE",
                "SO n HIST",
                "SO clean LIVE %",
                f"SO clean {win_pick} %",
                "Δ SO clean (pp)",
                "BP n LIVE",
                "BP n HIST",
                "BP clean LIVE %",
                f"BP clean {win_pick} %",
                "Δ BP clean (pp)",
            ]
        ],
        int_cols=["SO n LIVE", "SO n HIST", "BP n LIVE", "BP n HIST"],
        percent_cols=[
            "SO clean LIVE %",
            f"SO clean {win_pick} %",
            "BP clean LIVE %",
            f"BP clean {win_pick} %",
        ],
        float_cols=["Δ SO clean (pp)", "Δ BP clean (pp)"],
        precision=1,
        height=260,
        gradient_map=gradient_theme(
            green=["SO clean LIVE %", "BP clean LIVE %"],
            orange=["Δ SO clean (pp)", "Δ BP clean (pp)"],
        ),
    )


# === End UI polish ===
# === Cached helpers (for live) ===


# === Cached helpers ===
# === Cached helpers ===
@st.cache_data(show_spinner=False, ttl=10)
def build_events_df_cached(df_json):
    """Cache wrapper around build_events_df; pass df as JSON to make input hashable."""
    df_in = pd.read_json(StringIO(df_json), orient="split")
    return build_events_df(df_in)

@st.cache_data(show_spinner=False, ttl=10)
def rotation_sideout_breakpoint_cached(events_json, team_sym):
    ev = pd.read_json(StringIO(events_json), orient="split")
    return rotation_sideout_breakpoint(ev, team_sym)


# --- Exchange view (1 row per exchange) for bench stability/perf ---
def _build_exchange_view(df_in: pd.DataFrame) -> pd.DataFrame:
    return _build_exchange_view_impl(df_in)


@st.cache_data(show_spinner=False, ttl=10)
def exchange_view_cached(df_json: str) -> pd.DataFrame:
    """Cached 1-row-per-exchange view. Input is df.to_json(orient='split')."""
    df_in = pd.read_json(StringIO(df_json), orient="split")
    return _build_exchange_view_impl(df_in)

# --- Bench context cached by file signature (FAST PATH for bench screen) ---
@st.cache_data(show_spinner=False, ttl=10)
def bench_context_cached(
    file_sig: str,
    vsm_path: str,
    set_filter_key: tuple[int, ...] = (),
    live_n: int = 12,
) -> dict:
    """Bench context cached by file signature.

    Avoids df->json serialization and pd.read_json for every rerun.
    Returns a dict with:
      - d_no_to: plays (filtered by set_filter, without timeout-like rows)
      - exv: 1-row-per-exchange view
      - ev: events df (1-row-per-exchange, richer context)
      - last_exchanges: list of last `live_n` exchange_id

    NOTE: `file_sig` must change when VSM updates (mtime/size).
    """
    df = load_vsm_actions_cached(file_sig, vsm_path)
    return _build_bench_context_impl(
        df,
        set_filter_key=set_filter_key,
        live_n=live_n,
        build_events_df_fn=build_events_df,
        build_exchange_view_fn=_build_exchange_view_impl,
    )

# === End cached helpers ===
# === Live presets & refresh ===
# with st.sidebar:
#   st.subheader("Tryb live / Presety")
# preset = st.selectbox(
#     "Widok",
#     ["Rotacje (SO+BP)", "Tylko SO", "Tylko BP", "Tylko Momentum"],
#        index=0
#   )
#   st.caption(f"Dane odświeżają się automatycznie co {CACHE_TTL_SECONDS}s.")
#    if st.button("🔄 Odśwież teraz"):
#       if hasattr(st, "rerun"):
#            st.rerun()
#       else:
#           st.experimental_rerun()
# === End live presets ===


# ===== USTAWIENIA DOMYŚLNE =====
DEFAULT_VSM_PATH = os.environ.get("VASIST_DEFAULT_VSM_PATH", "").strip()
DEFAULT_SCOUT_DIR = os.environ.get("VASIST_DEFAULT_SCOUT_DIR", "").strip()


def _sanitize_vsm_path(raw_path: str) -> str:
    return _sanitize_vsm_path_impl(raw_path)

# ===== SZYBSZE WCZYTYWANIE – cache po sygnaturze pliku =====
def _file_signature(path: str) -> str:
    return _file_signature_impl(path)


@st.cache_data(show_spinner=False, ttl=10)
def load_vsm_actions_cached(file_sig: str, path: str) -> pd.DataFrame:
    """Cache'owany wrapper – pierwszy argument to sygnatura (hash key), drugi to realna ścieżka."""
    return load_vsm_actions(path)


# ===== POMOCNICZE STATYSTYKI KAFELKÓW =====
def attack_stats(df):
    a = df[df["skill"] == "A"]
    total = len(a)
    pts = (a["effect"] == "#").sum()
    errs = (a["effect"] == "=").sum()
    pct = 100 * pts / total if total else 0.0
    return pct, total, pts, errs


def serve_stats(df):
    s = df[df["skill"] == "S"]
    total = len(s)
    aces = (s["effect"] == "#").sum()
    errs = (s["effect"] == "=").sum()
    pct = 100 * aces / total if total else 0.0
    return pct, total, aces, errs


def receive_stats(df):
    r = df[df["skill"] == "R"]
    total = len(r)

    pos = ((r["effect"] == "+") | (r["effect"] == "#")).sum()
    errs = (r["effect"] == "=").sum()
    over = (r["effect"] == "/").sum()

    pos_pct = 100 * pos / total if total else 0.0
    return float(pos_pct), int(total), int(pos), int(errs), int(over)


def block_stats(df):
    b = df[df["skill"] == "B"]
    total = len(b)
    pts = (b["effect"] == "#").sum()
    pct = 100 * pts / total if total else 0.0
    return pct, total, pts


def player_match_report_table(
    plays_df: pd.DataFrame,
    team_name: str,
    *,
    set_filter: list[int] | None = None,
) -> pd.DataFrame:
    """Per-player match-report-like summary (Points/Serve/Receive/Attack/Block)."""
    out_cols = [
        "Nr",
        "Zawodnik",
        "Sety",
        "Akcje",
        "Pkt TOT",
        "Serwis T",
        "Serwis Err",
        "Serwis Pkt",
        "Rec. T",
        "Rec. Err",
        "Rec. +/# %",
        "Rec. # %",
        "Atak T",
        "Atak Err",
        "Atak Blok",
        "Atak Pkt",
        "Atak Pkt %",
        "Atak Eff %",
        "BK Pkt",
        "BK Wybloki",
    ]
    if plays_df is None or getattr(plays_df, "empty", True):
        return pd.DataFrame(columns=out_cols)

    d = plays_df.copy()
    if set_filter and "setNumber" in d.columns:
        d = d[d["setNumber"].isin(set_filter)].copy()
    if d.empty:
        return pd.DataFrame(columns=out_cols)

    if "team_name" not in d.columns:
        return pd.DataFrame(columns=out_cols)
    d = d[d["team_name"].astype(str) == str(team_name)].copy()
    if d.empty:
        return pd.DataFrame(columns=out_cols)

    if "skill" in d.columns:
        d = d[
            ~d["skill"]
            .astype(str)
            .str.upper()
            .isin({"TO", "T", "TIMEOUT", "SUB", "SUBSTITUTION"})
        ].copy()
    if d.empty:
        return pd.DataFrame(columns=out_cols)

    for c in ["player_fullname", "skill", "effect"]:
        if c not in d.columns:
            return pd.DataFrame(columns=out_cols)

    d["player_use"] = d["player_fullname"].astype(str).str.strip()
    d = d[d["player_use"] != ""].copy()
    if d.empty:
        return pd.DataFrame(columns=out_cols)

    d4 = d[d["skill"].astype(str).isin({"A", "S", "R", "B"})].copy()
    if d4.empty:
        return pd.DataFrame(columns=out_cols)

    keys = ["player_use"]
    players = (
        d4.groupby(keys, observed=True)
        .size()
        .rename("Akcje")
        .reset_index()
    )

    if "setNumber" in d4.columns:
        sets = (
            d4.groupby(keys, observed=True)["setNumber"]
            .nunique()
            .rename("Sety")
            .reset_index()
        )
        players = players.merge(sets, on=keys, how="left")
    else:
        players["Sety"] = 0

    if "player" in d4.columns:
        nr = (
            d4.assign(_nr=pd.to_numeric(d4["player"], errors="coerce"))
            .groupby(keys, observed=True)["_nr"]
            .min()
            .rename("Nr")
            .reset_index()
        )
        players = players.merge(nr, on=keys, how="left")
    else:
        players["Nr"] = pd.NA

    def _skill_counts(skill_code: str) -> pd.DataFrame:
        x = d4[d4["skill"].astype(str) == skill_code].copy()
        if x.empty:
            return pd.DataFrame(columns=keys + ["T", "Err", "Pkt", "Blok", "Pos", "Exc", "Plus"])
        g = x.groupby(keys, observed=True)["effect"]
        out = g.agg(
            T="size",
            Err=lambda s: int((s.astype(str) == "=").sum()),
            Pkt=lambda s: int((s.astype(str) == "#").sum()),
            Blok=lambda s: int((s.astype(str) == "/").sum()),
            Pos=lambda s: int(((s.astype(str) == "+") | (s.astype(str) == "#")).sum()),
            Exc=lambda s: int((s.astype(str) == "#").sum()),
            Plus=lambda s: int((s.astype(str) == "+").sum()),
        ).reset_index()
        return out

    a = _skill_counts("A").rename(
        columns={"T": "Atak T", "Err": "Atak Err", "Pkt": "Atak Pkt", "Blok": "Atak Blok"}
    )
    s = _skill_counts("S").rename(
        columns={"T": "Serwis T", "Err": "Serwis Err", "Pkt": "Serwis Pkt"}
    )
    r = _skill_counts("R").rename(
        columns={"T": "Rec. T", "Err": "Rec. Err", "Pos": "Rec. Pos", "Exc": "Rec. Exc"}
    )
    b = _skill_counts("B").rename(columns={"Pkt": "BK Pkt", "Plus": "BK Wybloki"})

    keep_a = keys + ["Atak T", "Atak Err", "Atak Blok", "Atak Pkt"]
    keep_s = keys + ["Serwis T", "Serwis Err", "Serwis Pkt"]
    keep_r = keys + ["Rec. T", "Rec. Err", "Rec. Pos", "Rec. Exc"]
    keep_b = keys + ["BK Pkt", "BK Wybloki"]

    out = players.copy()
    out = out.merge(a[keep_a] if not a.empty else pd.DataFrame(columns=keep_a), on=keys, how="left")
    out = out.merge(s[keep_s] if not s.empty else pd.DataFrame(columns=keep_s), on=keys, how="left")
    out = out.merge(r[keep_r] if not r.empty else pd.DataFrame(columns=keep_r), on=keys, how="left")
    out = out.merge(b[keep_b] if not b.empty else pd.DataFrame(columns=keep_b), on=keys, how="left")

    int_like = [
        "Sety",
        "Akcje",
        "Atak T",
        "Atak Err",
        "Atak Blok",
        "Atak Pkt",
        "Serwis T",
        "Serwis Err",
        "Serwis Pkt",
        "Rec. T",
        "Rec. Err",
        "Rec. Pos",
        "Rec. Exc",
        "BK Pkt",
        "BK Wybloki",
    ]
    for c in int_like:
        if c not in out.columns:
            out[c] = 0
        out[c] = pd.to_numeric(out[c], errors="coerce").fillna(0).round(0).astype("Int64")

    out["Pkt TOT"] = (
        pd.to_numeric(out["Atak Pkt"], errors="coerce").fillna(0)
        + pd.to_numeric(out["Serwis Pkt"], errors="coerce").fillna(0)
        + pd.to_numeric(out["BK Pkt"], errors="coerce").fillna(0)
    ).round(0).astype("Int64")

    out["Rec. +/# %"] = np.where(
        pd.to_numeric(out["Rec. T"], errors="coerce") > 0,
        (
            100.0
            * pd.to_numeric(out["Rec. Pos"], errors="coerce")
            / pd.to_numeric(out["Rec. T"], errors="coerce")
        ).round(1),
        np.nan,
    )
    out["Rec. # %"] = np.where(
        pd.to_numeric(out["Rec. T"], errors="coerce") > 0,
        (
            100.0
            * pd.to_numeric(out["Rec. Exc"], errors="coerce")
            / pd.to_numeric(out["Rec. T"], errors="coerce")
        ).round(1),
        np.nan,
    )
    out["Atak Pkt %"] = np.where(
        pd.to_numeric(out["Atak T"], errors="coerce") > 0,
        (
            100.0
            * pd.to_numeric(out["Atak Pkt"], errors="coerce")
            / pd.to_numeric(out["Atak T"], errors="coerce")
        ).round(1),
        np.nan,
    )
    out["Atak Eff %"] = np.where(
        pd.to_numeric(out["Atak T"], errors="coerce") > 0,
        (
            100.0
            * (
                pd.to_numeric(out["Atak Pkt"], errors="coerce")
                - pd.to_numeric(out["Atak Err"], errors="coerce")
                - pd.to_numeric(out["Atak Blok"], errors="coerce")
            )
            / pd.to_numeric(out["Atak T"], errors="coerce")
        ).round(1),
        np.nan,
    )

    out["Nr"] = pd.to_numeric(out.get("Nr"), errors="coerce").round(0).astype("Int64")
    out["Zawodnik"] = out["player_use"].astype(str)

    out = out[
        [
            "Nr",
            "Zawodnik",
            "Sety",
            "Akcje",
            "Pkt TOT",
            "Serwis T",
            "Serwis Err",
            "Serwis Pkt",
            "Rec. T",
            "Rec. Err",
            "Rec. +/# %",
            "Rec. # %",
            "Atak T",
            "Atak Err",
            "Atak Blok",
            "Atak Pkt",
            "Atak Pkt %",
            "Atak Eff %",
            "BK Pkt",
            "BK Wybloki",
        ]
    ].copy()

    out = out.sort_values(
        ["Pkt TOT", "Atak Pkt", "Serwis Pkt", "BK Pkt", "Akcje"],
        ascending=[False, False, False, False, False],
        kind="mergesort",
    )
    return out


@st.cache_data(show_spinner=False, ttl=10)
def player_match_report_table_cached(
    df_json: str,
    team_name: str,
    set_filter_key: tuple[int, ...] | None,
) -> pd.DataFrame:
    df_in = pd.read_json(StringIO(df_json), orient="split")
    sf = list(set_filter_key) if set_filter_key else None
    return player_match_report_table(df_in, team_name, set_filter=sf)


def render_player_match_report_panel(
    plays_df: pd.DataFrame,
    team_list: list[str],
    *,
    set_filter: list[int] | None = None,
) -> None:
    """Top quick player summary inspired by official match report table."""
    if plays_df is None or getattr(plays_df, "empty", True) or not team_list:
        st.info("Raport zawodników: brak danych.")
        return

    st.subheader("📋 Raport zawodników – szybkie podsumowanie")
    st.caption(
        "Układ inspirowany raportem meczowym: Punkty / Serwis / Przyjęcie / Atak / Blok."
    )

    default_idx = team_list.index(ALURON_NAME) if ALURON_NAME in team_list else 0
    c1, c2 = st.columns([1.15, 0.85])
    with c1:
        team_pick = st.selectbox(
            "Zespół (raport zawodników)",
            team_list,
            index=default_idx,
            key="player_match_report_team_pick",
        )
    with c2:
        min_actions = int(
            st.number_input(
                "Min akcji zawodnika",
                min_value=1,
                max_value=50,
                value=3,
                step=1,
                key="player_match_report_min_actions",
            )
        )

    _json = _df_json_cached(plays_df)
    _sf_key = tuple(set_filter) if set_filter else None
    try:
        tbl = player_match_report_table_cached(_json, team_pick, _sf_key)
    except Exception:
        tbl = player_match_report_table(plays_df, team_pick, set_filter=set_filter)

    if tbl is None or tbl.empty:
        st.info("Raport zawodników: brak akcji po wybranych filtrach.")
        return

    tbl_all = tbl.copy()
    tbl = tbl_all[
        pd.to_numeric(tbl_all["Akcje"], errors="coerce").fillna(0) >= int(min_actions)
    ].copy()

    # Wiersz zbiorczy dla całego zespołu (liczony na pełnym zbiorze, nie po min akcji)
    total_sets = int(pd.to_numeric(tbl_all["Sety"], errors="coerce").fillna(0).max())
    total_actions = int(pd.to_numeric(tbl_all["Akcje"], errors="coerce").fillna(0).sum())
    total_points = int(pd.to_numeric(tbl_all["Pkt TOT"], errors="coerce").fillna(0).sum())
    total_aces = int(pd.to_numeric(tbl_all["Serwis Pkt"], errors="coerce").fillna(0).sum())
    total_srv_t = int(pd.to_numeric(tbl_all["Serwis T"], errors="coerce").fillna(0).sum())
    total_srv_err = int(pd.to_numeric(tbl_all["Serwis Err"], errors="coerce").fillna(0).sum())
    total_rx_t = int(pd.to_numeric(tbl_all["Rec. T"], errors="coerce").fillna(0).sum())
    total_rx_err = int(pd.to_numeric(tbl_all["Rec. Err"], errors="coerce").fillna(0).sum())
    total_atk_t = int(pd.to_numeric(tbl_all["Atak T"], errors="coerce").fillna(0).sum())
    total_atk_err = int(pd.to_numeric(tbl_all["Atak Err"], errors="coerce").fillna(0).sum())
    total_atk_blk = int(pd.to_numeric(tbl_all["Atak Blok"], errors="coerce").fillna(0).sum())
    total_atk_kill = int(pd.to_numeric(tbl_all["Atak Pkt"], errors="coerce").fillna(0).sum())
    total_blk_pts = int(pd.to_numeric(tbl_all["BK Pkt"], errors="coerce").fillna(0).sum())
    total_blk_plus = int(pd.to_numeric(tbl_all["BK Wybloki"], errors="coerce").fillna(0).sum())

    try:
        total_rx_pos_pct = round(
            pd.to_numeric(tbl_all["Rec. T"], errors="coerce").fillna(0).mul(
                pd.to_numeric(tbl_all["Rec. +/# %"], errors="coerce").fillna(0)
            ).sum()
            / max(total_rx_t, 1),
            1,
        )
    except Exception:
        total_rx_pos_pct = np.nan
    try:
        total_rx_exc_pct = round(
            pd.to_numeric(tbl_all["Rec. T"], errors="coerce").fillna(0).mul(
                pd.to_numeric(tbl_all["Rec. # %"], errors="coerce").fillna(0)
            ).sum()
            / max(total_rx_t, 1),
            1,
        )
    except Exception:
        total_rx_exc_pct = np.nan
    total_atk_kill_pct = round(100.0 * total_atk_kill / total_atk_t, 1) if total_atk_t > 0 else np.nan
    total_atk_eff_pct = (
        round(100.0 * (total_atk_kill - total_atk_err - total_atk_blk) / total_atk_t, 1)
        if total_atk_t > 0
        else np.nan
    )

    team_row = {
        "Nr": "",
        "Zawodnik": "Team total",
        "Sety": total_sets,
        "Akcje": total_actions,
        "Pkt TOT": total_points,
        "Serwis T": total_srv_t,
        "Serwis Err": total_srv_err,
        "Serwis Pkt": total_aces,
        "Rec. T": total_rx_t,
        "Rec. Err": total_rx_err,
        "Rec. +/# %": total_rx_pos_pct,
        "Rec. # %": total_rx_exc_pct,
        "Atak T": total_atk_t,
        "Atak Err": total_atk_err,
        "Atak Blok": total_atk_blk,
        "Atak Pkt": total_atk_kill,
        "Atak Pkt %": total_atk_kill_pct,
        "Atak Eff %": total_atk_eff_pct,
        "BK Pkt": total_blk_pts,
        "BK Wybloki": total_blk_plus,
    }
    tbl_view = pd.concat([pd.DataFrame([team_row]), tbl], ignore_index=True, sort=False)
    if tbl.empty:
        st.info(f"Po filtrze min akcji (>= {int(min_actions)}) brak zawodników; pokazuję tylko sumę zespołu.")
    rx_weighted = np.nan
    try:
        rx_weighted = round(
                pd.to_numeric(tbl_all["Rec. T"], errors="coerce").fillna(0).mul(
                    pd.to_numeric(tbl_all["Rec. +/# %"], errors="coerce").fillna(0)
                ).sum()
                / max(pd.to_numeric(tbl_all["Rec. T"], errors="coerce").fillna(0).sum(), 1),
                1,
            )
    except Exception:
        rx_weighted = np.nan
    attack_weighted = np.nan
    try:
        attack_weighted = round(
                pd.to_numeric(tbl_all["Atak T"], errors="coerce").fillna(0).mul(
                    pd.to_numeric(tbl_all["Atak Pkt %"], errors="coerce").fillna(0)
                ).sum()
                / max(pd.to_numeric(tbl_all["Atak T"], errors="coerce").fillna(0).sum(), 1),
                1,
            )
    except Exception:
        attack_weighted = np.nan

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Pkt zawodników", f"{total_points}")
    m2.metric("Asy", f"{total_aces}")
    m3.metric("Rec. +/# (ważone)", f"{0.0 if pd.isna(rx_weighted) else rx_weighted:.1f}%")
    m4.metric("Atak Pkt% (ważone)", f"{0.0 if pd.isna(attack_weighted) else attack_weighted:.1f}%")

    show_compact_df(
        tbl_view,
        int_cols=[
            "Sety",
            "Akcje",
            "Pkt TOT",
            "Serwis T",
            "Serwis Err",
            "Serwis Pkt",
            "Rec. T",
            "Rec. Err",
            "Atak T",
            "Atak Err",
            "Atak Blok",
            "Atak Pkt",
            "BK Pkt",
            "BK Wybloki",
        ],
        percent_cols=["Rec. +/# %", "Rec. # %", "Atak Pkt %", "Atak Eff %"],
        precision=1,
        height=360,
        gradient_map=gradient_theme(
            green=[
                "Rec. +/# %",
                "Rec. # %",
                "Atak Pkt %",
                "Atak Eff %",
                "Pkt TOT",
                "Serwis Pkt",
                "BK Pkt",
                "BK Wybloki",
            ]
        ),
    )


#
# ==================================================
#  BENCH: ONE SCREEN (no-scroll) – compact live view
# ==================================================
# =======================
# SETTER BASE (K1/K7/K2/KE) MODULE
# =======================

# ... other code ...

def _legacy_render_setter_base_module_unused(filtered: pd.DataFrame):
    """
    Render the Setter Base (K1/K7/K2/KE) profile module.
    """
    # --- Controls row ---
    team_name = st.selectbox("Drużyna", sorted(filtered["team_name"].dropna().unique()), key="setter_base_team")
    setter_pick = st.selectbox("Rozgrywający", sorted(filtered["setter"].dropna().unique()), key="setter_base_setter")
    phase_pick = st.multiselect("Faza", ["SO", "BP"], default=["SO", "BP"], key="setter_base_phase")

    # --- normalize widget outputs (Streamlit can carry pandas.NA through session_state) ---
    team_name = _safe_str(team_name)
    try:
        setter_pick = _safe_str(setter_pick)
    except Exception:
        setter_pick = None

    # phase_pick should always be a list[str]
    try:
        phase_pick = [str(x).strip().upper() for x in (phase_pick or []) if _safe_str(x)]
    except Exception:
        phase_pick = ["SO", "BP"]

    # Defensive: do not continue if no team selected
    if not _safe_str(team_name):
        st.info("Profil rozgrywającego: wybierz drużynę.")
        return

    # --- defensive: drop rows with ambiguous boolean-like NA fields used in filters ---
    # (the error 'boolean value of NA is ambiguous' typically comes from using pd.NA in an `if` or boolean mask)
    if isinstance(filtered, pd.DataFrame) and not filtered.empty:
        for _c in ("success", "point", "is_point", "is_kill", "is_error"):
            if _c in filtered.columns:
                try:
                    filtered[_c] = filtered[_c].fillna(False)
                except (KeyError, TypeError, ValueError):
                    pass

    try:
        # ... heavy computation, e.g. build profile DataFrame ...
        profile_df = build_setter_base_profile(filtered, team_name, setter_pick, phase_pick)
        # ... rest of code ...
    except Exception as e:
        st.warning(f"Profil rozgrywającego (baza K1/K7/K2/KE) pominięty: {e}")
        _dbg_exception(e, "Setter base module")


def build_setter_base_profile(filtered: pd.DataFrame, team_name: str, setter_pick: str, phase_pick: list[str]) -> pd.DataFrame:
    """Build Setter Base profile for K1/K7/K2/KE.

    Assumptions (best-effort, based on Volleystation-style play rows):
      - SET actions are skill == 'E'
      - Combination/base is stored in column `combination` (fallback: `Combination`)
      - Setter name is in `player_fullname` (fallback: `player`)
      - Phase SO/BP is inferred per exchange via build_events_df():
          SO for team when it is receiving_team, BP when it is serving_team.

    Returns a compact table with attempts and (optional) linked first-attack outcomes.
    """

    if filtered is None or filtered.empty:
        return pd.DataFrame(
            columns=[
                "base",
                "n",
                "pct",
                "so_n",
                "so_pct",
                "bp_n",
                "bp_pct",
                "att_n",
                "att_kill_pct",
                "att_err_pct",
                "att_eff_pct",
            ]
        )

    d = filtered.copy()

    # --- columns (robust fallbacks) ---
    comb_col = "combination" if "combination" in d.columns else ("Combination" if "Combination" in d.columns else None)
    setter_col = "player_fullname" if "player_fullname" in d.columns else ("player" if "player" in d.columns else None)

    for c in ["skill", "team", "team_name", "exchange_id", "play_in_exchange", "effect", "setNumber"]:
        if c not in d.columns:
            d[c] = pd.NA

    if comb_col is None or setter_col is None:
        return pd.DataFrame(
            columns=[
                "base",
                "n",
                "pct",
                "so_n",
                "so_pct",
                "bp_n",
                "bp_pct",
                "att_n",
                "att_kill_pct",
                "att_err_pct",
                "att_eff_pct",
            ]
        )

    # Normalize inputs
    tn = _safe_str(team_name)
    sp = _safe_str(setter_pick)
    phases = [str(x).strip().upper() for x in (phase_pick or []) if _safe_str(x)]
    if not phases:
        phases = ["SO", "BP"]

    # Focus to team
    if tn and "team_name" in d.columns:
        try:
            d = d[d["team_name"].astype(str) == str(tn)]
        except (KeyError, TypeError, ValueError):
            pass

    if d.empty:
        return pd.DataFrame(
            columns=[
                "base",
                "n",
                "pct",
                "so_n",
                "so_pct",
                "bp_n",
                "bp_pct",
                "att_n",
                "att_kill_pct",
                "att_err_pct",
                "att_eff_pct",
            ]
        )

    # Determine team symbol for SO/BP inference
    try:
        team_sym = team_symbol_from_name(d, tn) if tn else (str(d["team"].dropna().iloc[0]) if "team" in d.columns and not d["team"].dropna().empty else "*")
    except Exception:
        team_sym = "*"

    # Phase per exchange (SO/BP)
    try:
        ev = build_events_df(d)
        evm = ev[["exchange_id", "serving_team", "receiving_team"]].drop_duplicates("exchange_id")
        d = d.merge(evm, on="exchange_id", how="left")
        d["phase"] = pd.NA
        try:
            d.loc[d["receiving_team"].astype(str) == str(team_sym), "phase"] = "SO"
        except (KeyError, TypeError, ValueError):
            pass
        try:
            d.loc[d["serving_team"].astype(str) == str(team_sym), "phase"] = "BP"
        except (KeyError, TypeError, ValueError):
            pass
    except Exception:
        d["phase"] = pd.NA

    # Keep only requested phases (if phase is missing, keep it as '—' and exclude)
    try:
        d = d[d["phase"].astype(str).isin(phases)]
    except Exception:
        pass

    # --- SET rows ---
    s = d[d["skill"].astype(str).str.upper() == "E"].copy()
    if s.empty:
        return pd.DataFrame(
            columns=[
                "base",
                "n",
                "pct",
                "so_n",
                "so_pct",
                "bp_n",
                "bp_pct",
                "att_n",
                "att_kill_pct",
                "att_err_pct",
                "att_eff_pct",
            ]
        )

    # Setter filter (if provided)
    if sp:
        try:
            s = s[s[setter_col].astype(str).str.strip() == str(sp)]
        except (KeyError, TypeError, ValueError):
            pass

    if s.empty:
        return pd.DataFrame(
            columns=[
                "base",
                "n",
                "pct",
                "so_n",
                "so_pct",
                "bp_n",
                "bp_pct",
                "att_n",
                "att_kill_pct",
                "att_err_pct",
                "att_eff_pct",
            ]
        )

    # Base / combination normalization
    def _norm_base(x: object) -> str | None:
        v = _safe_str(x)
        if not v:
            return None
        vv = v.upper().replace(" ", "")
        # accept variants like 'K1', 'K7', 'K2', 'KE'
        if vv in {"K1", "K7", "K2", "KE"}:
            return vv
        # sometimes stored with prefixes/suffixes
        for tok in ("K1", "K7", "K2", "KE"):
            if tok in vv:
                return tok
        return None

    s["base"] = s[comb_col].apply(_norm_base)
    s = s.dropna(subset=["base"]).copy()
    if s.empty:
        return pd.DataFrame(
            columns=[
                "base",
                "n",
                "pct",
                "so_n",
                "so_pct",
                "bp_n",
                "bp_pct",
                "att_n",
                "att_kill_pct",
                "att_err_pct",
                "att_eff_pct",
            ]
        )

    # --- Link SET -> first ATT in same exchange for the same team (best-effort) ---
    a = d[d["skill"].astype(str).str.upper() == "A"].copy()
    a["play_in_exchange"] = pd.to_numeric(a["play_in_exchange"], errors="coerce")
    s["play_in_exchange"] = pd.to_numeric(s["play_in_exchange"], errors="coerce")

    # Group attacks by exchange for fast lookup
    grp_a: dict = {}
    if not a.empty:
        try:
            a = a.sort_values(["exchange_id", "play_in_exchange"], kind="mergesort")
            for ex, g in a.groupby("exchange_id", observed=True):
                grp_a[ex] = g
        except (KeyError, TypeError, ValueError):
            grp_a = {}

    # Per-base counters
    base_order = ["K1", "K7", "K2", "KE"]
    out_rows = []

    total_n = int(len(s))

    # Precompute phase splits
    def _count_phase(df_in: pd.DataFrame, ph: str) -> int:
        try:
            return int((df_in.get("phase").astype(str) == ph).sum())
        except (AttributeError, TypeError, ValueError):
            return 0

    for b in base_order:
        sb = s[s["base"] == b]
        if sb.empty:
            continue

        n = int(len(sb))
        so_n = _count_phase(sb, "SO")
        bp_n = _count_phase(sb, "BP")

        # Link to attack outcomes
        att_n = 0
        att_kill = 0
        att_err = 0

        if grp_a:
            for _, rr in sb.iterrows():
                ex = rr.get("exchange_id")
                tm = str(rr.get("team"))
                pi = rr.get("play_in_exchange")
                g = grp_a.get(ex)
                if g is None or g.empty:
                    continue
                try:
                    gg = g[g["team"].astype(str) == tm].copy()
                except (KeyError, TypeError, ValueError):
                    gg = g

                # choose first attack after set (>= to be tolerant of tight indexing)
                try:
                    if pd.notna(pi):
                        gg = gg[pd.to_numeric(gg["play_in_exchange"], errors="coerce") >= float(pi)]
                except (KeyError, TypeError, ValueError):
                    pass

                if gg is None or gg.empty:
                    continue

                ar = gg.iloc[0]
                eff = str(ar.get("effect") or "").strip()
                att_n += 1
                if eff == "#":
                    att_kill += 1
                if eff in {"=", "/"}:
                    att_err += 1

        att_kill_pct = round(100.0 * att_kill / att_n, 1) if att_n else np.nan
        att_err_pct = round(100.0 * att_err / att_n, 1) if att_n else np.nan
        att_eff_pct = round(100.0 * (att_kill - att_err) / att_n, 1) if att_n else np.nan

        out_rows.append(
            {
                "base": b,
                "n": n,
                "pct": round(100.0 * n / total_n, 1) if total_n else np.nan,
                "so_n": so_n,
                "so_pct": round(100.0 * so_n / n, 1) if n else np.nan,
                "bp_n": bp_n,
                "bp_pct": round(100.0 * bp_n / n, 1) if n else np.nan,
                "att_n": att_n,
                "att_kill_pct": att_kill_pct,
                "att_err_pct": att_err_pct,
                "att_eff_pct": att_eff_pct,
            }
        )

    out = pd.DataFrame(out_rows)
    if out.empty:
        return out

    # Stable ordering
    try:
        out["base"] = pd.Categorical(out["base"], categories=base_order, ordered=True)
        out = out.sort_values("base")
    except (KeyError, TypeError, ValueError):
        pass

    # Numeric safety
    for c in ["n", "so_n", "bp_n", "att_n"]:
        if c in out.columns:
            out[c] = pd.to_numeric(out[c], errors="coerce").fillna(0).astype(int)

    return out.reset_index(drop=True)

def _latest_score_from_df(df_in: pd.DataFrame):
    return _latest_score_from_df_impl(df_in, scalar_int=_scalar_int)


def _team_name_from_symbol(plays_df: pd.DataFrame, team_sym: object) -> str:
    return _team_name_from_symbol_impl(plays_df, team_sym)


def _short_player_name(name: object) -> str:
    return _short_player_name_impl(name)


def _player_brief_label(no: object, name: object) -> str:
    return _player_brief_label_impl(no, name, normalize_player_number=_normalize_player_number)


def _top_command_attack_read_snapshot(
    plays_df: pd.DataFrame,
    *,
    attack_team: str,
    attack_sym: object,
    context_kind: str,
) -> dict:
    return _top_command_attack_read_snapshot_impl(
        plays_df,
        attack_team=attack_team,
        attack_sym=attack_sym,
        context_kind=context_kind,
        build_events_df_fn=build_events_df,
    )


def top_command_bar_snapshot(
    plays_df: pd.DataFrame,
    *,
    focus_team: str | None = None,
    recent_window: int = _TOP_BAR_DEFAULTS["recent_window"],
    hot_attacks_window: int = _TOP_BAR_DEFAULTS["hot_attacks_window"],
    weak_rx_min: int = _TOP_BAR_DEFAULTS["weak_rx_min"],
) -> dict:
    return _top_command_bar_snapshot_impl(
        plays_df,
        focus_team=focus_team,
        recent_window=recent_window,
        hot_attacks_window=hot_attacks_window,
        weak_rx_min=weak_rx_min,
        aluron_name=ALURON_NAME,
        latest_score_fn=_latest_score_from_df,
        team_name_from_symbol_fn=_team_name_from_symbol,
        scalar_int=_scalar_int,
        scalar_float=_scalar_float,
        rot_label_fn=_rot_label_from_setter_at,
        player_brief_label_fn=_player_brief_label,
        team_symbol_from_name_fn=team_symbol_from_name,
        build_events_df_cached_fn=build_events_df_cached,
        df_json_cached_fn=_df_json_cached,
        build_events_df_fn=build_events_df,
        phase_window_snapshot_fn=_phase_window_snapshot_impl,
        hot_attack_summary_fn=_hot_attack_summary_impl,
        weak_receiver_summary_fn=_weak_receiver_summary_impl,
        top_command_attack_read_snapshot_fn=_top_command_attack_read_snapshot,
    )


def _top_command_bar_card_state(card_key: str, snap: dict) -> str:
    return _top_command_bar_card_state_impl(card_key, snap)


def _top_command_bar_alerts(snap: dict) -> list[tuple[str, str]]:
    return _top_command_bar_alerts_impl(snap)


def _live_panel_mode(
    key: str,
    *,
    compact_help: str | None = None,
    expand_help: str | None = None,
    default: str = "Compact",
) -> str:
    state_key = f"{key}_display_mode"
    current_mode = str(st.session_state.get(state_key, default) or default)
    help_text = expand_help if current_mode == "Expand" and expand_help else compact_help
    c_left, c_right = st.columns([1.0, 0.42])
    with c_left:
        if help_text:
            st.caption(help_text)
    with c_right:
        return st.radio(
            "Widok",
            ["Compact", "Expand"],
            index=0 if str(default) == "Compact" else 1,
            horizontal=True,
            key=state_key,
            label_visibility="collapsed",
        )


def render_top_command_bar(
    plays_df: pd.DataFrame,
    *,
    focus_team: str | None = None,
    recent_window: int = 6,
) -> None:
    mode = _live_panel_mode(
        "top_command_bar",
        compact_help="Widok live: compact pokazuje tylko decyzję i najważniejsze sygnały.",
        expand_help="Widok live: expand pokazuje pełny kontekst z dodatkowymi kartami read rywala.",
        default="Compact",
    )
    compact = str(mode) != "Expand"
    snap = top_command_bar_snapshot(
        plays_df,
        focus_team=focus_team,
        recent_window=recent_window,
    )

    try:
        if plays_df is not None and not getattr(plays_df, "empty", True) and "team_name" in plays_df.columns:
            d_fix = plays_df.copy()
            teams_fix = sorted(
                [
                    t
                    for t in d_fix["team_name"].dropna().astype(str).str.strip().unique().tolist()
                    if t
                ]
            )
            focus_fix = str(focus_team or snap.get("focus_team") or "").strip()
            if focus_fix not in teams_fix and teams_fix:
                focus_fix = ALURON_NAME if ALURON_NAME in teams_fix else teams_fix[0]
            opp_fix = next((t for t in teams_fix if t != focus_fix), "")
            if opp_fix:
                opp_sym_fix = team_symbol_from_name(d_fix, opp_fix)
                focus_sym_fix = team_symbol_from_name(d_fix, focus_fix)
                if str(opp_sym_fix or "") == str(focus_sym_fix or "") and str(focus_sym_fix or "") in {"*", "a"}:
                    opp_sym_fix = "a" if str(focus_sym_fix) == "*" else "*"
                setter_fix = _top_command_attack_read_snapshot(
                    d_fix,
                    attack_team=opp_fix,
                    attack_sym=opp_sym_fix,
                    context_kind="setter_block",
                )
                opp_fix_row = _top_command_attack_read_snapshot(
                    d_fix,
                    attack_team=opp_fix,
                    attack_sym=opp_sym_fix,
                    context_kind="opp_block",
                )
                snap["setter_block_read"] = setter_fix.get("value", "—")
                snap["setter_block_sub"] = setter_fix.get("sub", "")
                snap["opp_block_read"] = opp_fix_row.get("value", "—")
                snap["opp_block_sub"] = opp_fix_row.get("sub", "")
    except (KeyError, TypeError, ValueError, IndexError) as _e_attack_render:
        snap["setter_block_read"] = "ERR"
        snap["setter_block_sub"] = str(type(_e_attack_render).__name__)
        snap["opp_block_read"] = "ERR"
        snap["opp_block_sub"] = str(type(_e_attack_render).__name__)

    if not any(
        str(snap.get(k) or "").strip() not in {"", "—", "—:—"}
        for k in ["score", "my_so", "bp", "hot", "weak_rx"]
    ):
        st.info("Top bar dowodzenia: brak danych live.")
        return

    _components.html(
        _call_html_builder_with_optional_compact(
            _build_top_command_bar_html,
            snap,
            compact=compact,
            html_escape=html_escape,
        ),
        height=420 if compact else 760,
        scrolling=False,
    )


def _build_plan_reality_seed(
    plays_df: pd.DataFrame,
    *,
    focus_team: str | None = None,
    set_filter: list[int] | None = None,
) -> dict:
    return _build_plan_reality_seed_impl(
        plays_df,
        focus_team=focus_team,
        set_filter=set_filter,
        aluron_name=ALURON_NAME,
        serve_vs_receive_snapshot_fn=serve_vs_receive_snapshot,
        top_command_bar_snapshot_fn=top_command_bar_snapshot,
        serve_plan_template_fn=_serve_plan_template_from_snapshot,
    )


def _build_plan_reality_summary(
    snap_plan: pd.DataFrame,
    drift_df: pd.DataFrame,
    mismatch_df: pd.DataFrame,
    *,
    topbar_snap: dict | None,
    focus_team: str,
    opp_team: str,
    scope_label: str = "",
) -> dict:
    return _build_plan_reality_summary_impl(
        snap_plan,
        drift_df,
        mismatch_df,
        topbar_snap=topbar_snap,
        focus_team=focus_team,
        opp_team=opp_team,
        scope_label=scope_label,
    )


def render_plan_vs_reality_panel(
    plays_df: pd.DataFrame,
    *,
    focus_team: str | None = None,
    set_filter: list[int] | None = None,
) -> None:
    mode = _live_panel_mode(
        "plan_vs_reality",
        compact_help="Compact pokazuje tylko summary, call i kluczowe odchylenia.",
        expand_help="Expand pokazuje też edytor planu oraz tabele driftu i mismatchu.",
        default="Compact",
    )
    expanded = str(mode) == "Expand"
    if not _panel_data_ready(
        plays_df,
        "Plan vs Reality",
        required_cols=["team_name", "skill", "exchange_id"],
        empty_msg="Plan vs Reality: brak danych w bieżącym zakresie.",
    ):
        return

    seed = _build_plan_reality_seed(plays_df, focus_team=focus_team, set_filter=set_filter)
    team_list = seed.get("teams") or []
    if not team_list:
        st.info("Plan vs Reality: brak zespołów do analizy.")
        return

    default_ix = team_list.index(seed["focus_team"]) if seed.get("focus_team") in team_list else 0
    col_team, col_info = st.columns([1.25, 1.0])
    with col_team:
        team_pick = st.selectbox(
            "Zespół planu",
            options=team_list,
            index=int(default_ix),
            key="plan_reality_team_pick",
            width="stretch",
        )
    with col_info:
        st.caption("Panel porównuje plan zagrywki z live execution i dokłada read rywala po Rec. #/+.")

    if team_pick != seed.get("focus_team"):
        seed = _build_plan_reality_seed(plays_df, focus_team=team_pick, set_filter=set_filter)

    serve_snap = seed.get("serve_snapshot")
    if serve_snap is None or getattr(serve_snap, "empty", True):
        st.info("Plan vs Reality: brak prób zagrywki dla wybranego zespołu w tym zakresie.")
        return

    scope_vals = []
    try:
        if set_filter:
            scope_vals = [str(int(v)) for v in sorted({int(v) for v in set_filter})]
        elif "setNumber" in plays_df.columns:
            scope_vals = [
                str(int(v))
                for v in sorted(
                    {
                        int(v)
                        for v in pd.to_numeric(plays_df["setNumber"], errors="coerce").dropna().astype(int).tolist()
                    }
                )
            ]
    except (TypeError, ValueError):
        scope_vals = []
    scope_suffix = f"{_norm_lookup_token(seed.get('focus_team'))}_{'-'.join(scope_vals) or 'all'}"
    plan_store_key = f"_plan_reality_plan_{scope_suffix}"
    plan_editor_ver_key = f"_plan_reality_editor_ver_{scope_suffix}"
    if plan_store_key not in st.session_state:
        st.session_state[plan_store_key] = seed.get("plan_template", pd.DataFrame()).copy()
    if plan_editor_ver_key not in st.session_state:
        st.session_state[plan_editor_ver_key] = 0

    current_plan = st.session_state.get(plan_store_key, seed.get("plan_template", pd.DataFrame()).copy())
    editor_key = f"plan_reality_editor_{scope_suffix}_{st.session_state.get(plan_editor_ver_key, 0)}"

    snap_plan = _apply_serve_plan_to_snapshot(serve_snap, current_plan)
    drift_df = _serve_pattern_drift_table(snap_plan, min_n=2)
    mismatch_df = _serve_rotation_mismatch_table(snap_plan, min_n=3)
    summary = _build_plan_reality_summary(
        snap_plan,
        drift_df,
        mismatch_df,
        topbar_snap=seed.get("topbar_snapshot"),
        focus_team=seed.get("focus_team") or "—",
        opp_team=seed.get("opp_team") or "—",
        scope_label=seed.get("scope_label") or "",
    )

    _components.html(
        _call_html_builder_with_optional_compact(
            _build_plan_reality_html_impl,
            summary,
            compact=(not expanded),
            html_escape=html_escape,
        ),
        height=340 if not expanded else 700,
        scrolling=False,
    )

    if expanded:
        with st.expander("Plan zagrywki (editable)", expanded=False):
            c_reset, c_help = st.columns([0.32, 0.68])
            with c_reset:
                if st.button("Przywróć live template", key=f"plan_reality_reset_{scope_suffix}", width="stretch"):
                    st.session_state[plan_store_key] = seed.get("plan_template", pd.DataFrame()).copy()
                    st.session_state[plan_editor_ver_key] = int(st.session_state.get(plan_editor_ver_key, 0)) + 1
                    st.rerun()
            with c_help:
                st.caption("Edytujesz plan stref i rotacji per zagrywający. Zmiany są trzymane osobno dla zespołu i zakresu setów.")

            edited_plan = st.data_editor(
                current_plan,
                key=editor_key,
                hide_index=True,
                num_rows="fixed",
                width="stretch",
                column_config={
                    "Nr": st.column_config.TextColumn(disabled=True),
                    "Zawodnik": st.column_config.TextColumn(disabled=True),
                    "Plan stref": st.column_config.TextColumn(help="Np. 1,5 lub 1/5/6"),
                    "Rotacje": st.column_config.TextColumn(help="Np. all lub 1,6,5"),
                    "Min zgodność %": st.column_config.NumberColumn(min_value=0, max_value=100, step=5),
                    "Uwagi": st.column_config.TextColumn(),
                },
            )
            if isinstance(edited_plan, pd.DataFrame):
                st.session_state[plan_store_key] = edited_plan.copy()

        with st.expander("Drift zagrywki vs plan", expanded=False):
            if drift_df is None or drift_df.empty:
                st.info("Brak wystarczającej liczby prób do oceny driftu per zagrywający.")
            else:
                show_compact_df(
                    drift_df,
                    int_cols=["Próby", "Próby (rot)"],
                    percent_cols=[
                        "Zgodność %",
                        "Odchylenie %",
                        "Δ vs próg (pp)",
                        "Top strefa %",
                        "Rec. słabe %",
                        "Pkt serwującego %",
                    ],
                    precision=1,
                    height=_compact_df_height(len(drift_df), max_height=360),
                )

        with st.expander("Rotation mismatch (Rec.)", expanded=False):
            if mismatch_df is None or mismatch_df.empty:
                st.info("Brak wystarczającej liczby prób do oceny mismatchu rotacji odbioru.")
            else:
                show_compact_df(
                    mismatch_df,
                    int_cols=["Rotacja Rec.", "Próby"],
                    percent_cols=["Zgodność %", "Δ vs całość (pp)", "Rec. słabe %", "Pkt serwującego %"],
                    precision=1,
                    height=_compact_df_height(len(mismatch_df), max_height=280),
                )


def interset_report_snapshot(
    plays_df: pd.DataFrame,
    *,
    focus_team: str | None = None,
    set_no: int | None = None,
) -> dict:
    return _interset_report_snapshot_impl(
        plays_df,
        focus_team=focus_team,
        set_no=set_no,
        aluron_name=ALURON_NAME,
        bpso_team_symbol_fn=_bpso_team_symbol,
        latest_score_fn=_latest_score_from_df,
        build_events_df_cached_fn=build_events_df_cached,
        df_json_cached_fn=_df_json_cached,
        build_events_df_fn=build_events_df,
        phase_stats_fn=_phase_stats_impl,
        best_runs_from_points_fn=_best_runs_from_points_impl,
        serve_vs_receive_snapshot_fn=serve_vs_receive_snapshot,
        serve_zone_summary_fn=_serve_zone_summary_impl,
        hot_attack_summary_fn=_hot_attack_summary_impl,
        best_combo_summary_fn=_best_combo_summary_impl,
        weak_receiver_summary_fn=_weak_receiver_summary_impl,
        dedupe_keep_order_fn=_dedupe_keep_order_impl,
        player_brief_label_fn=_player_brief_label,
        scalar_float=_scalar_float,
        scalar_int=_scalar_int,
        interset_thresholds=_INTERSET_THRESHOLDS,
    )


def interset_attack_load_table(
    plays_df: pd.DataFrame,
    *,
    team_name: str,
    set_no: int,
) -> pd.DataFrame:
    return _interset_attack_load_table_impl(
        plays_df,
        team_name=team_name,
        set_no=set_no,
        player_nr_lookup=st.session_state.get("_player_nr_lookup", {}) or {},
        normalize_player_number_fn=_normalize_player_number,
        short_player_name_fn=_short_player_name,
    )


def _compact_df_height(n_rows: int, *, min_height: int = 120, max_height: int = 260) -> int:
    return _compact_df_height_impl(n_rows, min_height=min_height, max_height=max_height)


def render_interset_report_panel(
    plays_df: pd.DataFrame,
    *,
    team_list: list[str] | None = None,
    set_filter: list[int] | None = None,
) -> None:
    if not _panel_data_ready(
        plays_df,
        "Raport między setami",
        required_cols=["setNumber", "team_name", "exchange_id"],
    ):
        return

    d = plays_df.copy()
    if set_filter and "setNumber" in d.columns:
        d = d[pd.to_numeric(d["setNumber"], errors="coerce").isin([int(x) for x in set_filter if _scalar_int(x, default=None) is not None])].copy()
    if d.empty:
        st.info("Raport między setami: brak danych po filtrze setów.")
        return

    sets_avail = sorted(
        pd.to_numeric(d["setNumber"], errors="coerce").dropna().astype(int).unique().tolist()
    )
    teams_avail = (
        [str(t) for t in (team_list or []) if str(t).strip()]
        or sorted(d["team_name"].dropna().astype(str).unique().tolist())
    )
    teams_avail = [t for t in teams_avail if t in d["team_name"].dropna().astype(str).tolist()] or teams_avail
    if not sets_avail or not teams_avail:
        st.info("Raport między setami: brak setów lub zespołów.")
        return

    default_team = st.session_state.get("bench_focus_team") or ALURON_NAME
    if default_team not in teams_avail:
        default_team = teams_avail[0]

    st.markdown("### ⏸️ Raport między setami")
    c0, c1 = st.columns([1.2, 0.8])
    with c0:
        focus_team = st.selectbox(
            "Zespół raportu",
            teams_avail,
            index=teams_avail.index(default_team),
            key="interset_report_team",
        )
    with c1:
        set_no = st.selectbox(
            "Set raportu",
            sets_avail,
            index=len(sets_avail) - 1,
            key="interset_report_set",
        )

    snap = interset_report_snapshot(d, focus_team=focus_team, set_no=int(set_no))
    head_sub = f"{snap['focus_team']} vs {snap['opp_team']}"
    st.caption(head_sub)

    k1, k2, k3, k4 = st.columns(4)
    k1.metric(f"Set {snap.get('set_no')}", snap.get("score", "—"), snap.get("result", "—"))
    k2.metric("Max run my", f"{int(snap.get('my_run', 0))}")
    k3.metric("Max run opp", f"{int(snap.get('opp_run', 0))}")
    so_txt = (
        f"SO {snap['my_so_pct']:.0f}%"
        if np.isfinite(_scalar_float(snap.get("my_so_pct"), default=np.nan))
        else "SO —"
    )
    bp_txt = (
        f"BP {snap['bp_pct']:.0f}%"
        if np.isfinite(_scalar_float(snap.get("bp_pct"), default=np.nan))
        else "BP —"
    )
    k4.metric("Fazy", f"{so_txt} • {bp_txt}")

    st.markdown(_INTERSET_BOX_STYLE, unsafe_allow_html=True)

    mini_plus_parts = [f"Hot: {snap.get('hot_player', '—')}"]
    if str(snap.get("hot_combo", "—")) not in {"", "—"}:
        mini_plus_parts.append(f"Jego combo: {snap.get('hot_combo', '—')}")
    elif str(snap.get("best_combo", "—")) not in {"", "—"}:
        mini_plus_parts.append(f"Team combo: {snap.get('best_combo', '—')}")
    mini_plus = " • ".join(mini_plus_parts)
    mini_alarm = f"SO rywala: {snap.get('opp_so_wins', 0)}/{snap.get('opp_so_total', 0)} • BP: {snap.get('bp_wins', 0)}/{snap.get('bp_total', 0)}"
    mini_recs = f"Target RX: {snap.get('weak_rx', '—')} • Zagrywka: {snap.get('serve_best_zone', '—')}"

    b1, b2, b3 = st.columns(3)
    with b1:
        st.markdown(
            _interset_box_html_impl("Na plus", snap.get("pluses", []), "good", mini_plus, html_escape=html_escape),
            unsafe_allow_html=True,
        )
    with b2:
        st.markdown(
            _interset_box_html_impl("Alarmy", snap.get("alarms", []), "bad", mini_alarm, html_escape=html_escape),
            unsafe_allow_html=True,
        )
    with b3:
        st.markdown(
            _interset_box_html_impl("Na kolejny set", snap.get("recs", []), "neutral", mini_recs, html_escape=html_escape),
            unsafe_allow_html=True,
        )

    st.markdown("#### Obciążenie atakiem w secie")
    load_left = interset_attack_load_table(
        d,
        team_name=str(snap.get("focus_team") or focus_team),
        set_no=int(set_no),
    )
    load_right = interset_attack_load_table(
        d,
        team_name=str(snap.get("opp_team") or ""),
        set_no=int(set_no),
    )
    _left_h = _compact_df_height(len(load_left))
    _right_h = _compact_df_height(len(load_right))

    lcol, rcol = st.columns(2)
    with lcol:
        st.caption(str(snap.get("focus_team") or focus_team))
        if load_left.empty:
            st.info("Brak ataków w tym secie.")
        else:
            show_compact_df(
                load_left,
                int_cols=["Próby", "Punkty", "Błędy", "Próby zespołu (set)"],
                percent_cols=["Udział prób %", "Skuteczność %", "Efektywność %"],
                precision=1,
                height=_left_h,
                gradient_map=gradient_theme(
                    green=["Skuteczność %", "Efektywność %"],
                    orange=["Udział prób %"],
                ),
            )
    with rcol:
        st.caption(str(snap.get("opp_team") or "Rywal"))
        if load_right.empty:
            st.info("Brak ataków w tym secie.")
        else:
            show_compact_df(
                load_right,
                int_cols=["Próby", "Punkty", "Błędy", "Próby zespołu (set)"],
                percent_cols=["Udział prób %", "Skuteczność %", "Efektywność %"],
                precision=1,
                height=_right_h,
                gradient_map=gradient_theme(
                    green=["Skuteczność %", "Efektywność %"],
                    orange=["Udział prób %"],
                ),
            )

def _kpi_row_from_df(df_in: pd.DataFrame, *, team_name: str | None = None) -> dict:
    return _kpi_row_from_df_impl(
        df_in,
        team_name=team_name,
        attack_stats_fn=attack_stats,
        serve_stats_fn=serve_stats,
        receive_stats_fn=receive_stats,
        block_stats_fn=block_stats,
    )


def _momentum_last_points(df_in: pd.DataFrame, *, n: int = 10) -> pd.DataFrame:
    return _momentum_last_points_impl(
        df_in,
        n=n,
        df_json_cached_fn=_df_json_cached,
        exchange_view_cached_fn=exchange_view_cached,
    )


def render_bench_one_screen(
    plays_df: pd.DataFrame | None,
    *,
    focus_team: str | None = None,
    set_filter: list[int] | None = None,
    title: str = "Strategic Live Bench",
    vsm_path: str | None = None,
    file_sig: str | None = None,
    live_n: int = 12,
    visible_modules: set[str] | list[str] | tuple[str, ...] | None = None,
) -> None:
    """Compact, single-screen bench view (iPad 10" / MB 13").

    Intended use:
      if is_bench_mode:
          render_bench_one_screen(filtered, focus_team=team_name, set_filter=set_filter)
          st.stop()
    """
    LIVE_N = int(max(1, live_n))
    _bench_all = {"bench_kpi", "bench_rotations", "bench_momentum"}
    if visible_modules is None:
        _bench_visible = set(_bench_all)
    else:
        _bench_visible = {str(x) for x in visible_modules if str(x)}
        if not _bench_visible:
            _bench_visible = set()

    def _bench_on(key: str) -> bool:
        return str(key) in _bench_visible

        # --- SINGLE PATH (premium perf + stability): always use bench_context_cached ---
    # Celowo nie utrzymujemy drugiej “fallback” ścieżki, bo powoduje resety widoku i niespójne LIVE okna.
    try:
        if vsm_path is None:
            vsm_path = st.session_state.get("CURRENT_VSM_PATH")
        if not vsm_path:
            vsm_path = DEFAULT_VSM_PATH

        if file_sig is None:
            file_sig = st.session_state.get("CURRENT_VSM_SIG")
        if not file_sig:
            # sygnatura zmienia się, gdy VSM się aktualizuje (mtime/size)
            file_sig = _file_signature(str(vsm_path))

        set_key: tuple[int, ...] = tuple(int(x) for x in (set_filter or []) if x is not None)

        ctx = bench_context_cached(str(file_sig), str(vsm_path), set_key, LIVE_N)
    except (OSError, PermissionError, TypeError, ValueError, KeyError, pd.errors.ParserError):
        ctx = {"d_no_to": pd.DataFrame(), "exv": pd.DataFrame(), "ev": pd.DataFrame(), "last_exchanges": []}

    d_no_to = ctx.get("d_no_to")
    exv = ctx.get("exv")
    ev = ctx.get("ev")
    last_exchanges = ctx.get("last_exchanges") or []

    # Canonical bench scope
    d = d_no_to

    if d is None or getattr(d, "empty", True):
        st.info("Brak danych do widoku Bench.")
        return

    # Auto-pick focus team if not provided
    if focus_team is None and "team_name" in d.columns:
        try:
            focus_team = d["team_name"].dropna().astype(str).value_counts().index[0]
        except (KeyError, AttributeError, TypeError, ValueError, IndexError):
            focus_team = None

    st.subheader(title)

    import html as _html

    def _fmt_pct(v: object) -> str:
        vv = _scalar_float(v, default=np.nan)
        return "—" if not np.isfinite(vv) else f"{int(round(vv, 0))}%"

    def _fmt_score(a: object, b: object) -> str:
        if a is None or b is None:
            return "—:—"
        return f"{_scalar_int(a, default=0)}:{_scalar_int(b, default=0)}"

    def _fmt_player_ref(num: object, name: object) -> str:
        no = _scalar_int(num, default=None)
        nm = str(name or "").strip()
        short = nm.split()[-1] if nm else "—"
        return f"#{no} {short}" if no is not None else short

    _metric_state = _bench_metric_state_impl
    _delta_vs_total_text = _bench_delta_vs_total_text_impl

    _rotation_order = _rotation_order_impl
    _to_rot_map = lambda x: _to_rot_map_impl(x, scalar_int=_scalar_int, scalar_float=_scalar_float)
    _rotation_strength = lambda r, so_map, bp_map: _rotation_strength_impl(
        r,
        so_map,
        bp_map,
        scalar_float=_scalar_float,
    )
    _phase_window_summary = _phase_window_summary_impl_bench
    _current_run = _current_run_impl
    _bench_hot_attacker = lambda df_in, team_name: _bench_hot_attacker_impl(
        df_in,
        team_name,
        scalar_int=_scalar_int,
        scalar_float=_scalar_float,
        player_ref_fn=_fmt_player_ref,
    )

    hdr_left, hdr_right = st.columns([1.25, 1.15])
    with hdr_right:
        if "team_name" in d.columns:
            teams = sorted(
                [
                    t
                    for t in d["team_name"].dropna().astype(str).unique().tolist()
                    if t.strip()
                ]
            )
            if teams:
                idx = teams.index(focus_team) if (focus_team in teams) else 0
                focus_team = st.selectbox(
                    "Zespół (Bench)",
                    teams,
                    index=idx,
                    key="bench_team_pick",
                )
        bench_scope = st.radio(
            "Zakres (Bench)",
            [f"LIVE({LIVE_N})", "TOTAL"],
            horizontal=True,
            index=0,
            key="bench_scope_pick",
        )
        bench_mode = st.radio(
            "Widok (Bench)",
            ["Compact", "Expand"],
            horizontal=True,
            index=0,
            key="bench_display_mode",
        )
    bench_expanded = str(bench_mode) == "Expand"

    bench_snap = _build_bench_view_snapshot_impl(
        d=d,
        d_no_to=d_no_to,
        exv=exv,
        ev=ev,
        last_exchanges=last_exchanges,
        focus_team=focus_team,
        bench_scope=str(bench_scope),
        scalar_int=_scalar_int,
        scalar_float=_scalar_float,
        latest_score_fn=_latest_score_from_df,
        team_symbol_from_name_fn=team_symbol_from_name,
        build_events_df_fn=build_events_df,
        df_json_cached_fn=_df_json_cached,
        build_events_df_cached_fn=build_events_df_cached,
        rotation_sideout_breakpoint_cached_fn=rotation_sideout_breakpoint_cached,
        kpi_row_fn=_kpi_row_from_df,
        momentum_last_points_fn=_momentum_last_points,
        phase_window_summary_fn=_phase_window_summary,
        current_run_fn=_current_run,
        bench_hot_attacker_fn=_bench_hot_attacker,
        rotation_order_fn=_rotation_order,
        rotation_strength_fn=_rotation_strength,
        to_rot_map_fn=_to_rot_map,
    )
    sh = bench_snap.get("sh")
    sa = bench_snap.get("sa")
    last_set = bench_snap.get("last_set")
    last_ex = bench_snap.get("last_ex")
    team_sym = str(bench_snap.get("team_sym") or "*")
    phase_txt = bench_snap.get("phase_txt", "—")
    rot_me = bench_snap.get("rot_me")
    rot_opp = bench_snap.get("rot_opp")
    scope_is_live = bool(bench_snap.get("scope_is_live"))
    k = bench_snap.get("k") or {}
    k_total = bench_snap.get("k_total") or {}
    ev = bench_snap.get("ev")
    so_map = bench_snap.get("so_map") or {}
    bp_map = bench_snap.get("bp_map") or {}
    best_rot = bench_snap.get("best_rot")
    worst_rot = bench_snap.get("worst_rot")
    rot_order = bench_snap.get("rot_order") or [1, 2, 3, 4, 5, 6]
    phase_win = bench_snap.get("phase_win") or {"so_wins": 0, "so_total": 0, "bp_wins": 0, "bp_total": 0}
    mm = bench_snap.get("mm")
    run_txt = bench_snap.get("run_txt", "—")
    hot_att = bench_snap.get("hot_att")
    cur_so_pct = _scalar_float(bench_snap.get("cur_so_pct"), default=np.nan)
    cur_so_n = _scalar_int(bench_snap.get("cur_so_n"), default=0)
    cur_bp_pct = _scalar_float(bench_snap.get("cur_bp_pct"), default=np.nan)
    cur_bp_n = _scalar_int(bench_snap.get("cur_bp_n"), default=0)

    with hdr_left:
        head_parts = [
            _fmt_score(sh, sa),
            f"Set {last_set if last_set is not None else '—'}",
            str(phase_txt),
            (
                f"Rot P{rot_me} vs P{rot_opp}"
                if (rot_me is not None and rot_opp is not None)
                else "Rot —"
            ),
            str(bench_scope),
        ]
        st.markdown(f"**{' | '.join(head_parts)}**")
        if last_ex is not None:
            st.caption(f"Wymiana: {last_ex}")
        bench_summary_parts = []
        if hot_att and str(hot_att.get("label") or "—") not in {"", "—"}:
            bench_summary_parts.append(f"Hot {hot_att.get('label')}")
        if np.isfinite(cur_so_pct):
            bench_summary_parts.append(f"Rot SO {_fmt_pct(cur_so_pct)}")
        if np.isfinite(cur_bp_pct):
            bench_summary_parts.append(f"Rot BP {_fmt_pct(cur_bp_pct)}")
        if str(run_txt or "—") not in {"", "—"}:
            bench_summary_parts.append(f"Run {run_txt}")
        if bench_summary_parts:
            st.caption("Summary: " + " • ".join(bench_summary_parts))

    _show_bench_kpi = _bench_on("bench_kpi")
    _show_bench_rot = _bench_on("bench_rotations")
    _show_bench_mom = _bench_on("bench_momentum")
    if not bench_expanded:
        _show_bench_rot = False
        _show_bench_mom = False

    coach_call, coach_level = _build_bench_coach_call_impl(
        rot_me=rot_me,
        phase_txt=str(phase_txt),
        cur_so_pct=float(cur_so_pct) if np.isfinite(cur_so_pct) else np.nan,
        cur_so_n=int(cur_so_n),
        cur_bp_pct=float(cur_bp_pct) if np.isfinite(cur_bp_pct) else np.nan,
        cur_bp_n=int(cur_bp_n),
        k=k,
        phase_win=phase_win,
        hot_att=hot_att,
        fmt_pct_fn=_fmt_pct,
    )

    panel = theme_color("panel_soft", "rgba(255,255,255,.06)")
    border = theme_color("panel_border", "rgba(255,255,255,.14)")
    accent = theme_color("accent", "#60a5fa")
    text = theme_color("text", "#e5e7eb")
    muted = theme_color("muted", "#94a3b8")
    good_col = theme_color("good", "#22c55e")
    warn_col = theme_color("warn", "#f59e0b")
    bad_col = theme_color("bad", "#ef4444")
    st.markdown(
        _build_bench_coach_call_html_impl(
            coach_call,
            coach_level,
            panel=panel,
            muted=muted,
            text=text,
            accent=accent,
            good_col=good_col,
            warn_col=warn_col,
            bad_col=bad_col,
            html_escape=_html.escape,
        ),
        unsafe_allow_html=True,
    )

    kpi_cards = _build_bench_kpi_cards_impl(
        k=k,
        k_total=k_total,
        scope_is_live=scope_is_live,
        compact=(not bench_expanded),
    )

    if _show_bench_kpi:
        _scope_key = str(bench_scope).replace("(", "_").replace(")", "").replace(" ", "")
        render_countup_kpi_row(
            kpi_cards,
            key_prefix=f"bench_kpi_{_scope_key}",
            cols=4,
            height=144,
        )

    _col_rot = _col_mom = None
    if _show_bench_rot and _show_bench_mom:
        _col_rot, _col_mom = st.columns([1.35, 1.0])
    elif _show_bench_rot:
        _col_rot = st.container()
    elif _show_bench_mom:
        _col_mom = st.container()

    if _show_bench_rot and _col_rot is not None:
        with _col_rot:
            st.caption("SO/BP wg rotacji • układ od bieżącej")
            try:
                _components.html(
                    _build_bench_rotation_cards_html_impl(
                        rot_order=rot_order,
                        so_map=so_map,
                        bp_map=bp_map,
                        rot_me=rot_me,
                        best_rot=best_rot,
                        worst_rot=worst_rot,
                        scalar_float=_scalar_float,
                        scalar_int=_scalar_int,
                        fmt_pct_fn=_fmt_pct,
                        panel=panel,
                        border=border,
                        text=text,
                        muted=muted,
                        accent=accent,
                        good_col=good_col,
                        bad_col=bad_col,
                    ),
                    height=132,
                )
            except (RuntimeError, TypeError, ValueError, KeyError) as e:
                _dbg_exception(e, "Bench: rot cards")
                st.caption("SO/BP: brak danych")

    if _show_bench_mom and _col_mom is not None:
        with _col_mom:
            so6_txt = f"SO {phase_win['so_wins']}/{phase_win['so_total']}"
            bp6_txt = f"BP {phase_win['bp_wins']}/{phase_win['bp_total']}"
            st.caption(f"Momentum (ostatnie 10) • seria {run_txt} • {so6_txt} • {bp6_txt}")
            try:
                _components.html(
                    _build_bench_momentum_html_impl(
                        mm,
                        team_sym=team_sym,
                        html_escape=_html.escape,
                        muted=muted,
                        text=text,
                    ),
                    height=110,
                )
            except (RuntimeError, TypeError, ValueError, KeyError) as e:
                _dbg_exception(e, "Bench: momentum strip")
                st.caption("Momentum: brak danych")

    if not (_show_bench_kpi or _show_bench_rot or _show_bench_mom):
        st.caption("Moduły Bench są ukryte. Włącz je w sidebarze: 🧩 Moduły na ekranie.")

    st.caption(
        "Bench: kompaktowy ekran. KPI liczone na LIVE oknie lub TOTAL, rotacje startują od bieżącej."
    )


# ===== combination z code – bezpieczny parser + kolumny pomocnicze =====


# ===== loader VSM -> plays (w uproszczeniu) =====
# zakładamy klasyczny układ Volleystation: sets -> events -> plays
# i tworzymy wiersz na każde play z dodatkowymi kolumnami pomocniczymi


def load_vsm_actions(vsm_path: str = DEFAULT_VSM_PATH):
    """Wczytuje akcje z pliku .vsm. Obsługuje m.in. schemat:
    scout.sets[*].events[*].exchange.plays oraz warianty.
    Dodaje mapowanie numer→imię nazwisko z team.home/away.players.
    """
    try:
        with open(vsm_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError, TypeError, ValueError) as e:
        st.error(f"Nie udało się otworzyć/parsować VSM: {e}")
        return pd.DataFrame()

    # --- Session state hooks for fast-path bench context ---
    try:
        path = vsm_path
        file_sig = _file_signature(path)
        st.session_state["CURRENT_VSM_PATH"] = str(path)
        st.session_state["CURRENT_VSM_SIG"] = str(file_sig)
    except (OSError, PermissionError, TypeError, ValueError, RuntimeError, AttributeError):
        pass

    # 1) Znajdź 'sets'
    sets = (
        data.get("scout", {}).get("sets")
        or data.get("content", {}).get("scout", {}).get("sets")
        or data.get("sets")
        or []
    )
    if not sets:
        st.warning("Nie znaleziono 'sets' w pliku VSM (inny format?)")
        return pd.DataFrame()

    # 2) Nazwy drużyn i mapy zawodników
    home_name, away_name = _resolve_team_names(data)
    home_roster, home_roster_pos = _build_roster_map(data, "home")
    away_roster, away_roster_pos = _build_roster_map(data, "away")

    actions = []
    for set_idx, s in enumerate(sets, start=1):
        events = s.get("events", []) if isinstance(s, dict) else []
        for ev in events:
            if not isinstance(ev, dict):
                continue
            lineup = ev.get("lineup", {}) or {}
            home_setter_zone = (
                _vsm_get_in(lineup, ["home", "setterAt"])
                or _vsm_get_in(lineup, ["home_setter_zone"])
                or _vsm_get_in(lineup, ["home_setterAt"])
            )
            away_setter_zone = (
                _vsm_get_in(lineup, ["away", "setterAt"])
                or _vsm_get_in(lineup, ["away_setter_zone"])
                or _vsm_get_in(lineup, ["away_setterAt"])
            )

            ex = ev.get("exchange", {}) or {}
            plays = ex.get("plays", []) or ev.get("plays", []) or []
            point = ex.get("point", ev.get("point"))
            score_home = ev.get("score", {}).get("home")
            score_away = ev.get("score", {}).get("away")
            ex_id = ev.get("_id") or ex.get("_id") or ex.get("id")

            # --- TIMEOUT support ---
            # In VSM, timeout is often stored on the event level as: {"timeout": {"team": "*"}} and is NOT a play.
            # We materialize it as a synthetic row so live modules (e.g., Pressure points) can detect it.
            try:
                to_row = _build_timeout_row(
                    ev=ev,
                    set_idx=set_idx,
                    ordinal=len(actions),
                    point=point,
                    score_home=score_home,
                    score_away=score_away,
                    home_setter_zone=home_setter_zone,
                    away_setter_zone=away_setter_zone,
                    home_name=home_name,
                    away_name=away_name,
                )
                if to_row is not None:
                    actions.append(to_row)
            except (AttributeError, TypeError, ValueError, KeyError):
                pass

            # --- SUBSTITUTION support ---
            # In VSM, substitution often lives on event level as: {"substitution":{"team":"*","playerIn":9,"playerOut":15}}
            # We materialize it as a synthetic row for live assistant modules.
            try:
                sub_row = _build_substitution_row(
                    ev=ev,
                    set_idx=set_idx,
                    ordinal=len(actions),
                    point=point,
                    score_home=score_home,
                    score_away=score_away,
                    home_setter_zone=home_setter_zone,
                    away_setter_zone=away_setter_zone,
                    home_name=home_name,
                    away_name=away_name,
                    home_roster=home_roster,
                    away_roster=away_roster,
                    home_roster_pos=home_roster_pos,
                    away_roster_pos=away_roster_pos,
                )
                if sub_row is not None:
                    actions.append(sub_row)
            except (AttributeError, TypeError, ValueError, KeyError):
                pass

            for play_idx, play in enumerate(plays, start=1):
                if not isinstance(play, dict):
                    continue
                row = _build_play_row(
                    play=play,
                    set_idx=set_idx,
                    ex_id=ex_id,
                    play_idx=play_idx,
                    point=point,
                    score_home=score_home,
                    score_away=score_away,
                    home_setter_zone=home_setter_zone,
                    away_setter_zone=away_setter_zone,
                    home_name=home_name,
                    away_name=away_name,
                    home_roster=home_roster,
                    away_roster=away_roster,
                    home_roster_pos=home_roster_pos,
                    away_roster_pos=away_roster_pos,
                )
                actions.append(row)

    df = pd.DataFrame(actions)

    for col in [
        "skill",
        "effect",
        "team",
        "team_name",
        "player_fullname",
        "player_number",
        "player_position",
        "setNumber",
        "exchange_id",
        "play_in_exchange",
        "code",
        "startZone",
        "endZone",
        "home_setterAt",
        "away_setterAt",
        "point",
        "score_home",
        "score_away",
        "custom",
        "targetAttacker",
        "player_in",
        "player_out",
        "player_in_name",
        "player_out_name",
    ]:
        if col not in df.columns:
            df[col] = pd.NA

    # --- Ensure player_fullname is always populated (avoid dropping opponent rows in groupby) ---
    try:
        # Prefer mapped fullname; fallback to jersey number; finally a placeholder
        if "player_fullname" in df.columns:
            # If jersey number exists, use it where fullname is missing/empty
            _pf = df["player_fullname"].astype(object)
            _jn = df.get("player_number")
            if _jn is not None:
                _jn = _jn.astype(object)
                _pf = _pf.where(_pf.notna() & (_pf.astype(str).str.strip() != ""), _jn)
            # Final placeholder
            df["player_fullname"] = _pf.where(
                _pf.notna() & (_pf.astype(str).str.strip() != ""), "—"
            )
    except (AttributeError, TypeError, ValueError):
        pass

    # df = ensure_combo_columns(df)
    # Parse serve speed (km/h) from 'custom' for serves
    try:
        df["serve_speed"] = np.where(
            df["skill"] == "S",
            df["custom"].apply(parse_serve_speed_from_custom),
            np.nan,
        ).astype(float)
    except (KeyError, TypeError, ValueError):
        df["serve_speed"] = np.nan
    try:
        df["serve_type"] = pd.NA
        _srv_mask = df["skill"].astype(str).str.upper().eq("S")
        df.loc[_srv_mask, "serve_type"] = df.loc[_srv_mask].apply(
            lambda r: parse_serve_type_token(r.get("code"), r.get("hitType")),
            axis=1,
        )
    except (KeyError, TypeError, ValueError):
        df["serve_type"] = pd.NA

    # --- PERFORMANCE: normalize dtypes (categoricals) & numeric coercion ---
    try:
        cat_cols = ["skill", "effect", "team", "team_name", "player_fullname", "code", "serve_type"]
        for _c in cat_cols:
            if _c in df.columns:
                df[_c] = df[_c].astype("category")
        num_cols = ["setNumber", "startZone", "endZone", "play_in_exchange"]
        for _n in num_cols:
            if _n in df.columns:
                df[_n] = pd.to_numeric(df[_n], errors="coerce")
    except (KeyError, TypeError, ValueError):
        pass
    return df


# ===== plays -> events (1 wiersz = 1 wymiana) =====


def build_events_df(plays_df: pd.DataFrame) -> pd.DataFrame:
    # Timeout rows are synthetic markers (not rallies) – exclude them from events
    try:
        if "skill" in plays_df.columns:
            plays_df = plays_df[~plays_df["skill"].astype(str).str.upper().isin({"TO", "T", "TIMEOUT", "SUB", "SUBSTITUTION"})].copy()
    except (AttributeError, KeyError, TypeError, ValueError):
        pass

    if plays_df.empty:
        return pd.DataFrame(
            columns=[
                "exchange_id",
                "setNumber",
                "point",
                "home_setterAt",
                "away_setterAt",
                "serving_team",
                "receiving_team",
            ]
        )

    serves = (
        plays_df[plays_df["skill"] == "S"]
        .sort_values(["exchange_id", "play_in_exchange"])
        .drop_duplicates("exchange_id")
    )[["exchange_id", "team"]].rename(columns={"team": "serving_team"})

    base = plays_df.drop_duplicates("exchange_id")[
        ["exchange_id", "setNumber", "point", "home_setterAt", "away_setterAt"]
    ]

    ev = base.merge(serves, on="exchange_id", how="left")
    ev["receiving_team"] = ev["serving_team"].map({"*": "a", "a": "*"})
    return ev

# ===== Exchange context helpers (RX quality + first SO attack) =====

def _rx_effect_class_from_effect(eff: object) -> str:
    return _rx_effect_class_from_effect_impl(eff)


def build_exchange_context_first_so_attack(plays_df: pd.DataFrame) -> pd.DataFrame:
    return _build_exchange_context_first_so_attack_impl(
        plays_df,
        build_events_df_fn=build_events_df,
    )

def team_symbol_from_name(plays_df: pd.DataFrame, team_name: str) -> str:
    return _team_symbol_from_name_impl(plays_df, team_name)


def rotation_sideout_breakpoint(events_df: pd.DataFrame, team_symbol: str):
    if events_df.empty:
        return pd.DataFrame(), pd.DataFrame()

    ev = events_df.copy()

    # Wybór kolumny setterAt dla naszego zespołu
    so_setter_col = "home_setterAt" if team_symbol == "*" else "away_setterAt"
    bp_setter_col = "home_setterAt" if team_symbol == "*" else "away_setterAt"

    # SIDEOUT: zespół zaczyna przyjęciem
    so = ev[ev["receiving_team"] == team_symbol].copy()
    so["setterAt_use"] = so[so_setter_col]
    so["win"] = (so["point"] == team_symbol).astype(int)
    so_stats = (
        so.groupby("setterAt_use", observed=True)["win"]
        .agg(attempts="count", wins="sum")
        .reset_index()
        .rename(columns={"setterAt_use": "setterAt"})
    )

    # BREAKPOINT: zespół zaczyna zagrywką
    bp = ev[ev["serving_team"] == team_symbol].copy()
    bp["setterAt_use"] = bp[bp_setter_col]
    bp["win"] = (bp["point"] == team_symbol).astype(int)
    bp_stats = (
        bp.groupby("setterAt_use", observed=True)["win"]
        .agg(attempts="count", wins="sum")
        .reset_index()
        .rename(columns={"setterAt_use": "setterAt"})
    )

    return so_stats, bp_stats


# ===== Setter profile – "Baza środkowego" (K1/K7/K2/KE) =====
# K1: 1 tempo blisko (middle close to setter)
# K7: 1 tempo daleko (middle farther)
# K2: za plecy (back set to middle)
# KE: middle does NOT participate
# Data source in VSM: set action is usually `skill == 'E'` with `combination` containing 'K1'/'K7'/'K2'/'KE'.

setter_name_pick = None

_SETTER_BASE_CODES = ["K1", "K7", "K2", "KE"]


def _setter_front_row(setter_at) -> bool:
    """Setter is front row when he is in zones 2/3/4."""
    z = _scalar_int(setter_at, default=None)
    if z is None:
        return False
    return z in {2, 3, 4}


def _reception_group(effect: str | None) -> str:
    return _reception_group_impl(effect)


def _parse_setter_base_signature_text(txt: object) -> tuple[str | None, str | None, int | None, str | None]:
    return _parse_setter_base_signature_text_impl(txt)


def _setter_base_token(txt: object) -> str | None:
    return _setter_base_token_impl(txt)


def _map_target_attacker_letter(val: object) -> str | None:
    return _map_target_attacker_letter_impl(val)


def _setter_subzone_letter(val: object) -> str | None:
    return _setter_subzone_letter_impl(val)


def _setter_base_signature(
    *,
    base: object = None,
    target_attacker: object = None,
    start_zone: object = None,
    start_subzone: object = None,
    text_candidates: list[object] | tuple[object, ...] | None = None,
) -> str:
    return _setter_base_signature_impl(
        base=base,
        target_attacker=target_attacker,
        start_zone=start_zone,
        start_subzone=start_subzone,
        text_candidates=text_candidates,
    )


def _link_set_to_next_attack(scope_df: pd.DataFrame) -> pd.DataFrame:
    """Link each set (skill 'E') to the next attack by the same team in the same exchange.

    Returns a DF with one row per set and columns with the linked attack outcome.
    Designed to be resilient: it only uses columns if present.
    """
    if scope_df is None or scope_df.empty:
        return pd.DataFrame()

    base = scope_df.copy()

    # ensure required columns exist
    for c in [
        "setNumber",
        "exchange_id",
        "play_in_exchange",
        "team",
        "skill",
        "effect",
        "combination",
        "targetAttacker",
        "startZone",
        "startSubZone",
        "player_fullname",
        "player_number",
    ]:
        if c not in base.columns:
            base[c] = pd.NA

    # harden types
    base["play_in_exchange"] = pd.to_numeric(base["play_in_exchange"], errors="coerce")

    base = base.sort_values(
        ["setNumber", "exchange_id", "play_in_exchange"],
        kind="mergesort",
        ignore_index=True,
    )

    sets = base[(base["skill"].astype(str) == "E")].copy()
    if sets.empty:
        return pd.DataFrame()

    # candidate attacks
    atts = base[(base["skill"].astype(str) == "A")].copy()

    # for each set, find first attack after it in the same exchange for the same team
    out_rows: list[dict] = []
    # pre-group attacks by exchange+team for speed
    grp_atts = {
        (ex, tm): g
        for (ex, tm), g in atts.groupby(["exchange_id", "team"], observed=True)
    }

    for _, srow in sets.iterrows():
        ex = srow.get("exchange_id")
        tm = srow.get("team")
        pos = srow.get("play_in_exchange")
        g = grp_atts.get((ex, tm))
        linked = None
        if g is not None and not g.empty:
            try:
                cand = g[pd.to_numeric(g["play_in_exchange"], errors="coerce") > float(pos)].sort_values(
                    "play_in_exchange", kind="mergesort"
                )
                if not cand.empty:
                    linked = cand.iloc[0]
            except (KeyError, TypeError, ValueError):
                linked = None

        r = {
            "exchange_id": ex,
            "set_pos": pos,
            "setNumber": srow.get("setNumber"),
            "team": tm,
            "set_effect": srow.get("effect"),
            # keep raw combination; normalization is done upstream
            "set_combination": srow.get("combination"),
            "targetAttacker": srow.get("targetAttacker"),
            "set_startZone": srow.get("startZone"),
            "set_startSubZone": srow.get("startSubZone"),
            "setter_name": srow.get("player_fullname"),
            "setter_number": srow.get("player_number"),
            "attack_pos": (linked.get("play_in_exchange") if linked is not None else pd.NA),
            "attack_effect": (linked.get("effect") if linked is not None else pd.NA),
            "attack_comb": (linked.get("combination") if linked is not None else pd.NA),
            "attack_hitType": (linked.get("hitType") if linked is not None else pd.NA),
            "attack_player_fullname": (linked.get("player_fullname") if linked is not None else pd.NA),
            "attack_player_number": (linked.get("player_number") if linked is not None else pd.NA),
        }
        out_rows.append(r)

    return pd.DataFrame(out_rows)


def setter_base_profile(
    plays_df: pd.DataFrame,
    team_name: str,
    *,
    setter_name: str | None = None,
    set_filter: list[int] | None = None,
) -> pd.DataFrame:
    """Compute a professional setter-base profile (K1/K7/K2/KE) with context.

    Output columns (one row = one SET action):
      - phase: SO / BP (from serving team)
      - setterAt, setter_front
      - base: K1/K7/K2/KE
      - rec_eff, rec_group (best-effort)
      - attack_effect, attack_comb (best-effort)

    Notes:
      • Phase uses events_df serving/receiving. If serving_team == team_sym => BP else SO.
      • Reception effect is the FIRST reception (skill 'R') of our team in the exchange (best-effort).
      • Attack effect is the first attack after the set in the exchange (best-effort).
    """
    if plays_df is None or getattr(plays_df, "empty", True):
        return pd.DataFrame()

    d = plays_df.copy()
    if set_filter and "setNumber" in d.columns:
        d = d[d["setNumber"].isin(set_filter)].copy()

    if d.empty:
        return pd.DataFrame()

    # team symbol
    team_sym = _bpso_team_symbol(d, team_name)

    # candidate set rows (skill E)
    mask_team = (d.get("team_name") == team_name) if "team_name" in d.columns else (d.get("team") == team_sym)
    e = d[mask_team & (d["skill"].astype(str) == "E")].copy()

    if setter_name and "player_fullname" in e.columns:
        e = e[e["player_fullname"].astype(str) == str(setter_name)].copy()

    # keep only our base codes (robust: supports values like 'KE-' or extra tokens)
    if "combination" in e.columns:
        _comb = e["combination"].astype(str).str.strip().str.upper()
        # extract the base token even if it's embedded (e.g. 'KE-' / 'K1 ' / '...K7...')
        e["base"] = _comb.str.extract(r"(K1|K7|K2|KE)", expand=False)
        e = e[e["base"].isin(_SETTER_BASE_CODES)].copy()
    else:
        return pd.DataFrame()

    if e.empty:
        return pd.DataFrame()

    # events mapping for phase
    try:
        ev = build_events_df_cached(_df_json_cached(d))
    except (TypeError, ValueError, KeyError, pd.errors.ParserError):
        ev = build_events_df(d)

    if ev is None or ev.empty:
        return pd.DataFrame()

    evm = ev[["exchange_id", "serving_team", "receiving_team"]].drop_duplicates("exchange_id")
    e = e.merge(evm, on="exchange_id", how="left")
    e["phase"] = np.where(e["serving_team"] == team_sym, "BP", "SO")

    # rotation context (setterAt)
    if team_sym == "*":
        e["setterAt"] = pd.to_numeric(e.get("home_setterAt"), errors="coerce")
    else:
        e["setterAt"] = pd.to_numeric(e.get("away_setterAt"), errors="coerce")
    e["setter_front"] = e["setterAt"].apply(_setter_front_row)
    e["opp_front"] = ~e["setter_front"]

    # reception effect per exchange (best effort)
    rec = d[(d.get("team") == team_sym) & (d["skill"].astype(str) == "R")].copy()
    if not rec.empty:
        rec = rec.sort_values(["exchange_id", "play_in_exchange"], kind="mergesort")
        rec1 = (
            rec.groupby("exchange_id", observed=True)
            .head(1)[["exchange_id", "effect"]]
            .rename(columns={"effect": "rec_eff"})
        )
        e = e.merge(rec1, on="exchange_id", how="left")
    else:
        e["rec_eff"] = pd.NA

    e["rec_group"] = e["rec_eff"].map(lambda x: _reception_group(str(x) if pd.notna(x) else None))

    # link to next attack (merge by exchange_id + set position to avoid cartesian duplication)
    try:
        e["play_in_exchange"] = pd.to_numeric(e.get("play_in_exchange"), errors="coerce")
    except (KeyError, TypeError, ValueError):
        pass

    _scope = d[d["exchange_id"].isin(e["exchange_id"].unique())].copy()
    linked = _link_set_to_next_attack(_scope)

    if linked is not None and not linked.empty:
        e = e.merge(
            linked,
            left_on=["exchange_id", "play_in_exchange", "team"],
            right_on=["exchange_id", "set_pos", "team"],
            how="left",
            suffixes=("", "_lk"),
        )
    else:
        e["attack_effect"] = pd.NA
        e["attack_comb"] = pd.NA

    e["setter_name"] = e.get("setter_name", e.get("player_fullname", pd.NA))
    e["setter_number"] = e.get("setter_number", e.get("player_number", pd.NA))
    e["base_sig"] = e.apply(
        lambda r: _setter_base_signature(
            base=r.get("base"),
            target_attacker=r.get("targetAttacker"),
            start_zone=r.get("set_startZone"),
            start_subzone=r.get("set_startSubZone"),
            text_candidates=[
                r.get("set_combination"),
                r.get("attack_comb"),
                r.get("combination"),
            ],
        ),
        axis=1,
    )

    # Defensive: ensure columns used in the final return always exist
    for _c in [
        "set_pos",
        "attack_pos",
        "attack_effect",
        "attack_comb",
        "play_in_exchange",
        "targetAttacker",
        "setter_name",
        "setter_number",
        "set_startZone",
        "set_startSubZone",
        "attack_player_fullname",
        "attack_player_number",
        "base_sig",
    ]:
        if _c not in e.columns:
            e[_c] = pd.NA

    cols = [
        "setNumber",
        "exchange_id",
        "phase",
        "setterAt",
        "setter_front",
        "opp_front",
        "setter_name",
        "setter_number",
        "base",
        "base_sig",
        "targetAttacker",
        "set_startZone",
        "set_startSubZone",
        "rec_eff",
        "rec_group",
        "attack_effect",
        "attack_comb",
        "attack_player_fullname",
        "attack_player_number",
        "play_in_exchange",
        "set_pos",
        "attack_pos",
    ]
    for _c in cols:
        if _c not in e.columns:
            e[_c] = pd.NA
    return e[cols].copy()



prof_scope = pd.DataFrame()


# ===== Setter profile: RX class filter block (safer version) =====
# (To be inserted where the setter profile is filtered by RX class)

# Example usage:
# _rx_col = (
#     "rx_effect"
#     if "rx_effect" in prof_scope.columns
#     else (
#         "rec_eff"
#         if "rec_eff" in prof_scope.columns
#         else ("effect" if "effect" in prof_scope.columns else None)
#     )
# )
#
# # rx_class_pick can be None (no selection) -> then we do not filter
# _pick = rx_class_pick
# if _pick is None:
#     _pick_list = []
# elif isinstance(_pick, (set, tuple)):
#     _pick_list = list(_pick)
# elif isinstance(_pick, str):
#     _pick_list = [_pick]
# else:
#     # expected: list-like
#     try:
#         _pick_list = list(_pick)
#     except Exception:
#         _pick_list = []
#
# # Apply filter only when we have both a column and a non-empty selection
# if _rx_col is not None and len(_pick_list) > 0:
#     prof_scope = prof_scope[prof_scope[_rx_col].isin(_pick_list)]


def summarize_setter_base_profile(linked_sets: pd.DataFrame) -> pd.DataFrame:
    """Aggregate KPIs per base with attack outcome (kill/err/blocked/eff%)."""
    if linked_sets is None or linked_sets.empty:
        return pd.DataFrame(columns=["base", "attempts", "kill", "err", "blocked", "kill%", "err%", "blk%", "eff%"])

    d = linked_sets.copy()
    d["attack_effect"] = d.get("attack_effect").astype(str)

    d["kill"] = (d["attack_effect"] == "#").astype(int)
    d["err"] = (d["attack_effect"] == "=").astype(int)
    d["blocked"] = (d["attack_effect"] == "/").astype(int)

    g = (
        d.groupby(["phase", "base"], observed=True)
        .agg(
            attempts=("exchange_id", "count"),
            kill=("kill", "sum"),
            err=("err", "sum"),
            blocked=("blocked", "sum"),
        )
        .reset_index()
    )

    g["kill%"] = (100.0 * g["kill"] / g["attempts"]).round(1)
    g["err%"] = (100.0 * g["err"] / g["attempts"]).round(1)
    g["blk%"] = (100.0 * g["blocked"] / g["attempts"]).round(1)
    g["eff%"] = (100.0 * (g["kill"] - g["err"] - g["blocked"]) / g["attempts"]).round(1)

    return g

# ==================================================
#  PANEL: STRATEGIC LIVE (BENCH)
#  Kompaktowy widok dla ławki: wynik + rotacje + SO/BP + szybkie trendy rywala
# ==================================================

def _rot_label_from_setter_at(v) -> str:
    z = _scalar_int(v, default=None)
    if z is None:
        return "P?"
    return {1: "P1", 2: "P2", 3: "P3", 4: "P4", 5: "P5", 6: "P6"}.get(z, "P?")


def _last_non_timeout_row(df: pd.DataFrame):
    return _last_non_timeout_row_impl(df)


def _attack_option_bucket(ta, comb) -> str:
    ta_u = str(ta or "").strip().upper()
    comb_u = str(comb or "").strip().upper()

    # 1) Prefer targetAttacker
    if ta_u in {"C", "M"}:
        return "Middle"
    if ta_u in {"B", "O"}:
        return "Opp"
    if ta_u in {"P"}:
        return "Pipe"
    if ta_u in {"F", "L", "H"}:
        return "OH"

    # 2) Fallback po kombinacji
    if re.search(r"(X6|V6|X8|V8)", comb_u):
        return "Opp"
    if re.search(r"(X5|V5)", comb_u):
        return "OH"
    if re.search(r"(XP|XB|VP|VB)", comb_u):
        return "Pipe"
    if re.search(r"(X7|XC|X1|X2)", comb_u):
        return "Middle"
    return "Other"


def _phase_rates_for_set(events_df: pd.DataFrame, team_sym: str, set_no: int | None) -> dict:
    out = {"SO_att": 0, "SO_w": 0, "SO_pct": 0.0, "BP_att": 0, "BP_w": 0, "BP_pct": 0.0}
    if events_df is None or getattr(events_df, "empty", True):
        return out

    ev = events_df.copy()
    if set_no is not None and "setNumber" in ev.columns:
        ev = ev[pd.to_numeric(ev["setNumber"], errors="coerce") == float(set_no)].copy()
    if ev.empty:
        return out

    so = ev[ev.get("receiving_team") == team_sym].copy()
    if not so.empty:
        out["SO_att"] = int(len(so))
        out["SO_w"] = int((so.get("point") == team_sym).sum())
        out["SO_pct"] = float(np.round(100.0 * out["SO_w"] / max(out["SO_att"], 1), 1))

    bp = ev[ev.get("serving_team") == team_sym].copy()
    if not bp.empty:
        out["BP_att"] = int(len(bp))
        out["BP_w"] = int((bp.get("point") == team_sym).sum())
        out["BP_pct"] = float(np.round(100.0 * out["BP_w"] / max(out["BP_att"], 1), 1))

    return out


def render_strategic_live_bench_panel(
    plays_df: pd.DataFrame,
    *,
    team_list: list[str],
    set_filter: list[int] | None = None,
    window_attacks: int = 12,
) -> None:
    if plays_df is None or getattr(plays_df, "empty", True) or not team_list:
        st.info("Brak danych do Strategic Live (Bench).")
        return

    # wybór zespołu (default: Aluron)
    default_idx = 0
    if ALURON_NAME in team_list:
        default_idx = team_list.index(ALURON_NAME)

    c0, c1 = st.columns([1.25, 1.0])
    with c0:
        focus_team = st.selectbox("🎛️ Zespół (Bench focus)", team_list, index=default_idx, key="bench_focus_team")
    with c1:
        view_mode = st.selectbox("Widok", ["Skan 10s", "Detale"], index=0, key="bench_view_mode")

    # opponent: zawsze wybieralny (filtr rywala), domyślnie pierwszy inny zespół
    _opp_candidates = [t for t in (team_list or []) if str(t) != str(focus_team)]
    opponent = _opp_candidates[0] if _opp_candidates else ""

    if _opp_candidates:
        # zachowaj poprzedni wybór jeśli nadal dostępny
        _prev = st.session_state.get("bench_opponent_team")
        if _prev in _opp_candidates:
            opponent = _prev
        else:
            opponent = _opp_candidates[0]

        opponent = st.selectbox(
            "🆚 Rywal (filtr)",
            _opp_candidates,
            index=_opp_candidates.index(opponent) if opponent in _opp_candidates else 0,
            key="bench_opponent_team",
            help="Wybierz przeciwnika – wszystkie tabelki 'Rywal' będą liczone dla tego zespołu.",
        )
    else:
        # brak przeciwnika (np. dane tylko 1 zespołu)
        opponent = ""

    # --- set_filter: użyj parametru funkcji, a dopiero potem session_state (bez nadpisywania) ---
    def _normalize_set_filter(raw) -> list[int] | None:
        if raw is None:
            return None
        try:
            if isinstance(raw, (list, tuple, set)):
                out = []
                for v in list(raw):
                    iv = pd.to_numeric(v, errors="coerce")
                    if pd.notna(iv):
                        out.append(int(iv))
                return out or None
            if str(raw).strip() == "":
                return None
            iv = pd.to_numeric(raw, errors="coerce")
            return [int(iv)] if pd.notna(iv) else None
        except (TypeError, ValueError):
            return None

    # 1) preferuj argument funkcji
    sf = _normalize_set_filter(set_filter)

    # 2) jeśli brak → spróbuj z session_state
    if sf is None:
        _raw_sf = None
        for _k in ("set_filter", "set_filter_select", "set_select", "sets_select", "selected_sets", "set_numbers"):
            if _k in st.session_state:
                _raw_sf = st.session_state.get(_k)
                break
        sf = _normalize_set_filter(_raw_sf)

    set_filter = sf

    d0 = plays_df.copy()
    if set_filter and "setNumber" in d0.columns:
        d0 = d0[d0["setNumber"].isin(set_filter)].copy()

    # stabilne sortowanie: dzięki temu last_row to faktycznie ostatnia akcja
    try:
        _sort_cols = [c for c in ["setNumber", "exchange_id", "play_in_exchange"] if c in d0.columns]
        if _sort_cols:
            d0 = d0.sort_values(_sort_cols, kind="mergesort").reset_index(drop=True)
    except (KeyError, TypeError, ValueError):
        pass

    last_row = _last_non_timeout_row(d0)
    if last_row is None:
        st.caption("Brak akcji do pokazania (pusto / timeouty).")
        return

    # bieżący set
    cur_set = _scalar_int(last_row.get("setNumber"), default=None)

    # symbole
    try:
        focus_sym = team_symbol_from_name(d0, focus_team)
    except (KeyError, AttributeError, TypeError, ValueError):
        focus_sym = "*"
    try:
        opp_sym = team_symbol_from_name(d0, opponent)
    except (KeyError, AttributeError, TypeError, ValueError):
        opp_sym = "a" if focus_sym == "*" else "*"

    # wynik
    sh = _scalar_int(last_row.get("score_home"), default=0)
    sa = _scalar_int(last_row.get("score_away"), default=0)

    # rotacje (setterAt)
    focus_setter_at = last_row.get("home_setterAt") if focus_sym == "*" else last_row.get("away_setterAt")
    opp_setter_at = last_row.get("home_setterAt") if opp_sym == "*" else last_row.get("away_setterAt")
    focus_rot = _rot_label_from_setter_at(focus_setter_at)
    opp_rot = _rot_label_from_setter_at(opp_setter_at)

    # events + SO/BP
    try:
        ev = build_events_df_cached(_df_json_cached(d0))
    except (TypeError, ValueError, KeyError, pd.errors.ParserError):
        ev = build_events_df(d0)
    rates = _phase_rates_for_set(ev, focus_sym, cur_set)

    # TOP BAR
    t = st.columns([1.2, 1.0, 1.0, 1.0])
    with t[0]:
        st.metric("Wynik", f"{sh} : {sa}")
    with t[1]:
        st.metric("Rotacja (My)", f"{focus_rot}")
    with t[2]:
        st.metric("SO% (set)", f"{rates['SO_pct']:.1f}%", f"{rates['SO_w']}/{rates['SO_att']}")
    with t[3]:
        st.metric("BP% (set)", f"{rates['BP_pct']:.1f}%", f"{rates['BP_w']}/{rates['BP_att']}")

    st.caption(f"Set: {cur_set if cur_set is not None else '—'} • My={focus_rot} | Rywal={opp_rot} • Okno trendów: {window_attacks} ataków")

    # trendy rywala: ataki w secie + (best-effort) w aktualnej rotacji rywala
    dd = d0.copy()
    if cur_set is not None and "setNumber" in dd.columns:
        dd = dd[pd.to_numeric(dd["setNumber"], errors="coerce") == float(cur_set)].copy()

    opp_att = dd[(dd.get("team_name") == opponent) & (dd.get("skill").astype(str) == "A")].copy()

    opp_rot_col = "home_setterAt" if opp_sym == "*" else "away_setterAt"
    try:
        if opp_rot_col in opp_att.columns and pd.notna(opp_setter_at):
            opp_att = opp_att[pd.to_numeric(opp_att[opp_rot_col], errors="coerce") == float(pd.to_numeric(opp_setter_at, errors="coerce"))].copy()
    except (KeyError, TypeError, ValueError):
        pass

    if opp_att.empty:
        st.info("Brak ataków rywala do trendów (w tej rotacji / secie).")
        return

    opp_att["Option"] = opp_att.apply(lambda r: _attack_option_bucket(r.get("targetAttacker"), r.get("combination")), axis=1)
    opp_att["endZone"] = pd.to_numeric(opp_att.get("endZone"), errors="coerce")

    recent = opp_att.sort_values(["exchange_id", "play_in_exchange"], kind="mergesort").tail(int(window_attacks)).copy()

    # ALERTY
    try:
        z_last3 = recent["endZone"].dropna().tail(3).astype(int).tolist()
        if len(z_last3) == 3 and len(set(z_last3)) == 1:
            st.error(f"ALERT: Rywal 3× z rzędu kończy w strefę **{z_last3[0]}** → przesuń obronę.")
    except (TypeError, ValueError, KeyError, IndexError):
        pass

    try:
        z = recent["endZone"].dropna().astype(int)
        if len(z) >= 6:
            topz = z.value_counts().head(1)
            if not topz.empty:
                z0 = int(topz.index[0])
                n0 = int(topz.iloc[0])
                share = n0 / max(len(z), 1)
                if n0 >= 5 and share >= 0.55:
                    st.warning(f"Trend: **{share*100:.0f}%** ostatnich ataków rywala idzie w strefę **{z0}** (n={n0}).")
    except (TypeError, ValueError, KeyError, IndexError):
        pass

    # tabelki kompaktowe
    left, right = st.columns(2)

    # (1) Dystrybucja bucket (jak było)
    opt_tab = (
        recent.groupby("Option", observed=True)
        .size()
        .reset_index(name="n")
        .sort_values("n", ascending=False, kind="mergesort")
    )
    opt_tab["%"] = (100.0 * opt_tab["n"] / max(int(opt_tab["n"].sum()), 1)).round(1)

    with left:
        st.markdown("#### 🎯 Rywal – dystrybucja (bucket)")
        show_compact_df(
            opt_tab.rename(columns={"Option": "Opcja"}),
            int_cols=["n"],
            percent_cols=["%"],
            precision=1,
            height=240,
        )

    # (2) Kierunek (endZone) + zawodnik + kombinacja (z tego samego okna `recent`)
    dir_src = recent.copy()

    # zabezpieczenia kolumn
    if "endZone" not in dir_src.columns:
        dir_src["endZone"] = pd.NA
    if "player_fullname" not in dir_src.columns:
        dir_src["player_fullname"] = dir_src.get("player", pd.NA)
    if "combination" not in dir_src.columns:
        dir_src["combination"] = pd.NA

    dir_src["endZone"] = pd.to_numeric(dir_src["endZone"], errors="coerce").astype("Int64")
    dir_src["player_fullname"] = dir_src["player_fullname"].astype(str).replace({"nan": "—"}).fillna("—")
    dir_src["combination"] = dir_src["combination"].astype(str).replace({"nan": "—"}).fillna("—")

    dir_tbl = (
        dir_src.dropna(subset=["endZone"])
        .groupby(["endZone", "player_fullname", "combination"], observed=True)
        .size()
        .reset_index(name="n")
        .sort_values("n", ascending=False, kind="mergesort")
    )

    if not dir_tbl.empty:
        dir_tbl["endZone"] = dir_tbl["endZone"].astype(int)
        dir_tbl["%"] = (100.0 * dir_tbl["n"] / max(int(dir_tbl["n"].sum()), 1)).round(1)
        dir_tbl = dir_tbl.rename(
            columns={
                "endZone": "Strefa",
                "player_fullname": "Zawodnik",
                "combination": "Kombinacja",
            }
        )
        # top 10 żeby było czytelnie na ławce
        dir_tbl = dir_tbl[["Strefa", "Zawodnik", "Kombinacja", "n", "%"]].head(10).copy()

    with right:
        st.markdown("#### 🧭 Rywal – kierunek (endZone)")
        if dir_tbl is None or dir_tbl.empty:
            st.caption("Brak danych o endZone w oknie.")
        else:
            show_compact_df(dir_tbl, int_cols=["n"], percent_cols=["%"], precision=1, height=240)

    if view_mode == "Detale":
        st.markdown("#### 📌 Ostatnie ataki rywala (surowo)")
        cols = [c for c in ["exchange_id", "play_in_exchange", "player_fullname", "combination", "targetAttacker", "endZone", "effect"] if c in recent.columns]
        show_compact_df(recent[cols].copy(), height=320)


def render_strategic_live_bench_sprint1(
    plays_df: pd.DataFrame,
    *,
    team_list: list[str],
    set_filter: list[int] | None = None,
    live_n_default: int = 12,
) -> None:
    """Sprint 1: Decision Card (Next 3 Rally) + Trigger Engine."""
    if not _panel_data_ready(
        plays_df,
        "Strategic Live Bench (Sprint 1)",
        required_cols=["setNumber", "exchange_id", "play_in_exchange", "team_name"],
    ):
        return

    st.markdown("### 🧠 Strategic Live Bench – Sprint 1")

    d0 = plays_df.copy()
    if set_filter and "setNumber" in d0.columns:
        d0 = d0[d0["setNumber"].isin(set_filter)].copy()
    if d0.empty:
        st.info("Strategic Live Bench (Sprint 1): brak danych po filtrze setów.")
        return

    try:
        d0 = d0.sort_values(["setNumber", "exchange_id", "play_in_exchange"], kind="mergesort")
    except (KeyError, TypeError, ValueError):
        pass

    if "skill" in d0.columns:
        d = d0[
            ~d0["skill"]
            .astype(str)
            .str.upper()
            .isin({"TO", "T", "TIMEOUT", "SUB", "SUBSTITUTION"})
        ].copy()
    else:
        d = d0
    if d.empty:
        st.info("Strategic Live Bench (Sprint 1): brak akcji (po odfiltrowaniu TO/SUB).")
        return

    if "team_name" in d.columns:
        teams_avail = sorted(d["team_name"].dropna().astype(str).unique().tolist())
    else:
        teams_avail = []
    teams_ui = [t for t in (team_list or teams_avail) if str(t) in teams_avail] or teams_avail
    if not teams_ui:
        st.info("Strategic Live Bench (Sprint 1): brak zespołów.")
        return

    default_idx = teams_ui.index(ALURON_NAME) if ALURON_NAME in teams_ui else 0
    c0, c1, c2 = st.columns([1.25, 0.85, 0.9])
    with c0:
        focus_team = st.selectbox(
            "Zespół (Sprint 1)",
            teams_ui,
            index=default_idx,
            key="strategic_s1_team",
        )
    with c1:
        live_n = int(
            st.number_input(
                "Okno live (wymiany)",
                min_value=6,
                max_value=24,
                value=int(max(6, live_n_default)),
                step=1,
                key="strategic_s1_live_n",
            )
        )
    with c2:
        show_details = st.toggle("Pokaż szczegóły", value=False, key="strategic_s1_show_details")

    try:
        st.session_state["bench_focus_team"] = focus_team
    except (RuntimeError, TypeError, ValueError, AttributeError):
        pass

    opp_candidates = [t for t in teams_ui if str(t) != str(focus_team)]
    opponent = opp_candidates[0] if opp_candidates else ""
    if opp_candidates:
        opponent = st.selectbox(
            "Rywal (Sprint 1)",
            opp_candidates,
            index=0,
            key="strategic_s1_opp",
        )

    team_sym = _bpso_team_symbol(d, focus_team)
    opp_sym = "a" if team_sym == "*" else "*"

    ev = _pressure_events_with_order(d)
    if ev is None or ev.empty:
        st.info("Strategic Live Bench (Sprint 1): brak events do oceny live.")
        return
    ev = ev.sort_values(["setNumber", "_ord"], kind="mergesort").copy()
    ev_recent = ev.tail(int(max(1, live_n))).copy()
    if ev_recent.empty:
        st.info("Strategic Live Bench (Sprint 1): brak okna live.")
        return

    # --- live KPIs from rallies ---
    ev_recent["is_win"] = (ev_recent["point"] == team_sym).astype(int)
    so_recent = ev_recent[ev_recent["receiving_team"] == team_sym].copy()
    bp_recent = ev_recent[ev_recent["serving_team"] == team_sym].copy()

    so_n = int(len(so_recent))
    so_w = int(so_recent["is_win"].sum()) if so_n else 0
    so_pct = round(100.0 * so_w / max(so_n, 1), 1)
    bp_n = int(len(bp_recent))
    bp_w = int(bp_recent["is_win"].sum()) if bp_n else 0
    bp_pct = round(100.0 * bp_w / max(bp_n, 1), 1)

    # streaks in last rallies
    wins_seq = ev_recent["is_win"].astype(int).tolist()
    run_won = 0
    run_lost = 0
    for v in reversed(wins_seq):
        if int(v) == 1:
            if run_lost > 0:
                break
            run_won += 1
        else:
            if run_won > 0:
                break
            run_lost += 1

    # --- team/opponent skill slices ---
    pcol = "player_fullname" if "player_fullname" in d.columns else ("player" if "player" in d.columns else None)
    eff_col = "effect" if "effect" in d.columns else None

    d_focus = d[d["team_name"].astype(str) == str(focus_team)].copy()
    d_opp = d[d["team_name"].astype(str) == str(opponent)].copy() if opponent else pd.DataFrame()

    # Opponent receive quality -> serve target
    serve_target_txt = "brak danych"
    opp_rx_pos_pct = np.nan
    if (not d_opp.empty) and ("skill" in d_opp.columns) and (pcol is not None) and (eff_col is not None):
        opp_rx = d_opp[d_opp["skill"].astype(str) == "R"].copy()
        try:
            opp_rx = opp_rx.sort_values(["setNumber", "exchange_id", "play_in_exchange"], kind="mergesort")
        except (KeyError, TypeError, ValueError):
            pass
        opp_rx = opp_rx.tail(max(12, int(live_n * 2))).copy()
        if not opp_rx.empty:
            g_rx = (
                opp_rx.groupby(pcol, observed=True)[eff_col]
                .agg(
                    n="size",
                    pos=lambda s: int(((s.astype(str) == "#") | (s.astype(str) == "+")).sum()),
                )
                .reset_index()
            )
            g_rx["pos_pct"] = np.where(
                pd.to_numeric(g_rx["n"], errors="coerce") > 0,
                (100.0 * pd.to_numeric(g_rx["pos"], errors="coerce") / pd.to_numeric(g_rx["n"], errors="coerce")).round(1),
                np.nan,
            )
            g_rx = g_rx.sort_values(["pos_pct", "n"], ascending=[True, False], kind="mergesort")
            g_rx_pick = g_rx[pd.to_numeric(g_rx["n"], errors="coerce").fillna(0) >= 2].copy()
            if not g_rx_pick.empty:
                rr = g_rx_pick.iloc[0]
                serve_target_txt = f"{rr[pcol]} (Rec. +/# {float(rr['pos_pct']):.1f}%, n={int(rr['n'])})"
            opp_rx_pos_pct = float(
                round(
                    pd.to_numeric(g_rx["n"], errors="coerce").fillna(0).mul(pd.to_numeric(g_rx["pos_pct"], errors="coerce").fillna(0)).sum()
                    / max(pd.to_numeric(g_rx["n"], errors="coerce").fillna(0).sum(), 1),
                    1,
                )
            )

    # Attack priority + overload detection
    attack_priority_txt = "brak danych"
    alt_attack_txt = "brak alternatywy"
    repeat_same_3 = False
    repeat_player = ""
    if (not d_focus.empty) and ("skill" in d_focus.columns) and (pcol is not None) and (eff_col is not None):
        att = d_focus[d_focus["skill"].astype(str) == "A"].copy()
        try:
            att = att.sort_values(["setNumber", "exchange_id", "play_in_exchange"], kind="mergesort")
        except (KeyError, TypeError, ValueError):
            pass
        att_recent = att.tail(max(8, live_n)).copy()
        seq_names = att_recent[pcol].astype(str).replace({"nan": ""}).tolist()
        if len(seq_names) >= 3:
            last3 = [x for x in seq_names[-3:] if str(x).strip()]
            if len(last3) == 3 and len(set(last3)) == 1:
                repeat_same_3 = True
                repeat_player = last3[0]

        if not att.empty:
            g_att = (
                att.groupby(pcol, observed=True)[eff_col]
                .agg(
                    n="size",
                    kill=lambda s: int((s.astype(str) == "#").sum()),
                    err=lambda s: int((s.astype(str) == "=").sum()),
                    blk=lambda s: int((s.astype(str) == "/").sum()),
                )
                .reset_index()
            )
            g_att["kill_pct"] = np.where(
                pd.to_numeric(g_att["n"], errors="coerce") > 0,
                (
                    100.0
                    * pd.to_numeric(g_att["kill"], errors="coerce")
                    / pd.to_numeric(g_att["n"], errors="coerce")
                ).round(1),
                np.nan,
            )
            g_att["eff_pct"] = np.where(
                pd.to_numeric(g_att["n"], errors="coerce") > 0,
                (
                    100.0
                    * (
                        pd.to_numeric(g_att["kill"], errors="coerce")
                        - pd.to_numeric(g_att["err"], errors="coerce")
                        - pd.to_numeric(g_att["blk"], errors="coerce")
                    )
                    / pd.to_numeric(g_att["n"], errors="coerce")
                ).round(1),
                np.nan,
            )
            g_att = g_att.sort_values(["eff_pct", "kill_pct", "n"], ascending=[False, False, False], kind="mergesort")
            g_pick = g_att[pd.to_numeric(g_att["n"], errors="coerce").fillna(0) >= 2].copy()
            if not g_pick.empty:
                top = g_pick.iloc[0]
                attack_priority_txt = f"{top[pcol]} (Eff {float(top['eff_pct']):.1f}%, # {float(top['kill_pct']):.1f}%)"
                g_alt = g_pick[g_pick[pcol].astype(str) != str(repeat_player)].copy() if repeat_same_3 else g_pick.iloc[1:2]
                if not g_alt.empty:
                    alt = g_alt.iloc[0]
                    alt_attack_txt = f"{alt[pcol]} (Eff {float(alt['eff_pct']):.1f}%, # {float(alt['kill_pct']):.1f}%)"

    # Rotation risk (current rotation attack quality)
    rot_risk_label = "Niskie"
    rot_risk_note = "brak ryzyka rotacji"
    last_row = _last_non_timeout_row(d)
    if last_row is not None and "skill" in d.columns and eff_col is not None:
        rot_col = "home_setterAt" if team_sym == "*" else "away_setterAt"
        try:
            cur_rot = _scalar_int(last_row.get(rot_col), default=None)
        except (TypeError, ValueError):
            cur_rot = None
        try:
            cur_set = _scalar_int(last_row.get("setNumber"), default=None)
        except (TypeError, ValueError):
            cur_set = None
        if cur_rot is not None and rot_col in d.columns:
            a_rot = d_focus[d_focus["skill"].astype(str) == "A"].copy()
            if cur_set is not None and "setNumber" in a_rot.columns:
                a_rot = a_rot[pd.to_numeric(a_rot["setNumber"], errors="coerce") == float(cur_set)].copy()
            a_rot = a_rot[pd.to_numeric(a_rot[rot_col], errors="coerce") == float(cur_rot)].copy()
            n_rot = int(len(a_rot))
            if n_rot >= 3:
                k_rot = int((a_rot[eff_col].astype(str) == "#").sum())
                e_rot = int((a_rot[eff_col].astype(str) == "=").sum())
                b_rot = int((a_rot[eff_col].astype(str) == "/").sum())
                kill_pct_rot = round(100.0 * k_rot / max(n_rot, 1), 1)
                risk_pct = round(100.0 * (e_rot + b_rot) / max(n_rot, 1), 1)
                if n_rot >= 4 and (kill_pct_rot < 35.0 or risk_pct > 35.0):
                    rot_risk_label = "Wysokie"
                elif kill_pct_rot < 45.0 or risk_pct > 30.0:
                    rot_risk_label = "Średnie"
                else:
                    rot_risk_label = "Niskie"
                rot_risk_note = f"P{cur_rot}: # {kill_pct_rot:.1f}% | err+blok {risk_pct:.1f}% (n={n_rot})"

    # --- Trigger engine ---
    triggers: list[dict] = []
    if run_lost >= 3:
        triggers.append(
            {
                "Priorytet": "🔴 Wysoki",
                "Trigger": "3+ stracone rallye",
                "Detal": f"Aktualna seria: {run_lost}",
                "Akcja": "TIMEOUT teraz + jedna klarowna akcja SO",
            }
        )
    if so_n >= 6 and so_pct < 45.0:
        triggers.append(
            {
                "Priorytet": "🔴 Wysoki",
                "Trigger": "SO < 45% (live)",
                "Detal": f"{so_w}/{so_n} ({so_pct:.1f}%)",
                "Akcja": "Uprość pierwszy sideout i odciąż najczęściej broniony kierunek",
            }
        )
    if pd.notna(opp_rx_pos_pct) and float(opp_rx_pos_pct) > 55.0:
        triggers.append(
            {
                "Priorytet": "🟠 Średni",
                "Trigger": "Rec. rywala > 55% (+/#)",
                "Detal": f"Rywal Rec. +/#: {float(opp_rx_pos_pct):.1f}%",
                "Akcja": f"Podnieś presję serwisu: cel {serve_target_txt}",
            }
        )
    if repeat_same_3 and repeat_player:
        triggers.append(
            {
                "Priorytet": "🟠 Średni",
                "Trigger": "Powtórzenie atakującego 3x",
                "Detal": f"{repeat_player} x3",
                "Akcja": f"Zmień punkt ciężkości: {alt_attack_txt}",
            }
        )
    if bp_n >= 6 and bp_pct < 35.0:
        triggers.append(
            {
                "Priorytet": "🟡 Niski",
                "Trigger": "BP < 35% (live)",
                "Detal": f"{bp_w}/{bp_n} ({bp_pct:.1f}%)",
                "Akcja": "Zwiększ ryzyko serwisu na słabszego odbiorcę",
            }
        )

    # Decision
    has_high = any(str(x.get("Priorytet", "")).startswith("🔴") for x in triggers)
    if has_high:
        decision_txt = "TIMEOUT teraz"
    elif repeat_same_3 or (pd.notna(opp_rx_pos_pct) and float(opp_rx_pos_pct) > 55.0):
        decision_txt = "Korekta taktyczna bez TO"
    else:
        decision_txt = "Bez zmian (utrzymaj plan)"

    st.markdown("#### 🧭 Decision Card (Next 3 Rally)")
    m1, m2, m3, m4 = st.columns(4)
    streak_txt = f"-{run_lost}" if run_lost > 0 else (f"+{run_won}" if run_won > 0 else "0")
    m1.metric("Streak", streak_txt)
    m2.metric("SO live", f"{so_pct:.1f}%", f"{so_w}/{so_n}")
    m3.metric("BP live", f"{bp_pct:.1f}%", f"{bp_w}/{bp_n}")
    m4.metric("Rywal Rec. +/#", f"{0.0 if pd.isna(opp_rx_pos_pct) else float(opp_rx_pos_pct):.1f}%")

    if decision_txt == "TIMEOUT teraz":
        st.error(f"Decyzja: **{decision_txt}**")
    elif decision_txt == "Korekta taktyczna bez TO":
        st.warning(f"Decyzja: **{decision_txt}**")
    else:
        st.success(f"Decyzja: **{decision_txt}**")

    block_plan = "utrzymaj standard"
    if not d_opp.empty and "skill" in d_opp.columns:
        oatt = d_opp[d_opp["skill"].astype(str) == "A"].copy()
        if not oatt.empty:
            try:
                oatt = oatt.sort_values(["setNumber", "exchange_id", "play_in_exchange"], kind="mergesort")
            except (KeyError, TypeError, ValueError):
                pass
            oatt = oatt.tail(max(8, live_n)).copy()
            oatt["Option"] = oatt.apply(
                lambda r: _attack_option_bucket(r.get("targetAttacker"), r.get("combination")),
                axis=1,
            )
            vc = oatt["Option"].astype(str).value_counts()
            if not vc.empty:
                dom_opt = str(vc.index[0])
                dom_share = 100.0 * float(vc.iloc[0]) / max(int(vc.sum()), 1)
                block_plan = f"priorytet na {dom_opt} ({dom_share:.0f}% ostatnich opcji)"

    st.markdown(
        f"1. **Rally 1 (serwis):** celuj w `{serve_target_txt}`.\n"
        f"2. **Rally 2 (sideout):** priorytet ataku `{attack_priority_txt}`.\n"
        f"3. **Rally 3 (kontra/blok):** {block_plan}."
    )
    st.caption(f"Ryzyko rotacji: {rot_risk_label} • {rot_risk_note}")

    st.markdown("#### 🚨 Trigger Engine")
    if triggers:
        trig_df = pd.DataFrame(triggers)
        show_compact_df(
            trig_df,
            height=250,
            gradient_map=gradient_theme(green=["Akcja"], orange=["Detal"], red=["Priorytet"]),
        )
    else:
        st.caption("Brak aktywnych triggerów (okno live stabilne).")

    if show_details:
        with st.expander("Szczegóły Sprint 1", expanded=False):
            detail_rows = [
                {"KPI": "SO live", "Wartość": f"{so_w}/{so_n} ({so_pct:.1f}%)"},
                {"KPI": "BP live", "Wartość": f"{bp_w}/{bp_n} ({bp_pct:.1f}%)"},
                {"KPI": "Serve target", "Wartość": serve_target_txt},
                {"KPI": "Atak priorytet", "Wartość": attack_priority_txt},
                {"KPI": "Atak alternatywa", "Wartość": alt_attack_txt},
                {"KPI": "Ryzyko rotacji", "Wartość": f"{rot_risk_label} • {rot_risk_note}"},
            ]
            show_compact_df(pd.DataFrame(detail_rows), height=220)

def _grade_action(skill, effect) -> str:
    """
    Zwraca: 'G' (green), 'W' (white), 'R' (red)
    Logika jest celowo prosta i szybka na mecz.
    """
    s = str(skill or "").strip().upper()
    e = str(effect or "").strip()

    # Timeouty / śmieci
    if s in {"TO", "T", "TIMEOUT", "SUB", "SUBSTITUTION"} or s == "":
        return "W"

    # Punktowe / idealne
    if e == "#":
        return "G"

    # Błędy (w tym zablokowany atak)
    if e in {"=", "/"}:
        return "R"

    # Pozytywne / „w grze”
    if e in {"+", "!" , "-"}:
        return "W"

    # Domyślnie neutral
    return "W"


def _grade_icon(g: str) -> str:
    return {"G": "🟢", "W": "⚪", "R": "🔴"}.get(g, "⚪")


def _skill_icon(skill: str) -> str:
    s = str(skill or "").strip().upper()
    return {
        "S": "🎯",  # zagrywka
        "R": "👐",  # przyjęcie
        "A": "💥",  # atak
        "B": "🧱",  # blok
        "D": "🛡️",  # obrona
        "F": "🎁",  # freeball/flake (u Ciebie często F)
        "E": "🧠",  # rozegranie (raczej wyłączamy z trendu graczy)
    }.get(s, "•")


def render_player_life_bar_panel(
    plays_df: pd.DataFrame,
    *,
    team_name: str,
    set_filter: list[int] | None = None,
    window: int = 5,
    skills: list[str] | None = None,
    show_skill_icons: bool = False,
    min_events: int = 1,
) -> None:
    """
    'Pasek życia' – ostatnie N akcji zawodników (mix skills).
    Szybkie na mecz: jedno spojrzenie i wiesz kto ma serię błędów / punktów.

    skills domyślnie: S,R,A,B,D,F (bez E).
    """
    if not _panel_data_ready(
        plays_df,
        "Player Life Bar",
        required_cols=["team_name", "player_fullname", "skill"],
    ):
        return

    d = plays_df.copy()
    if set_filter and "setNumber" in d.columns:
        d = d[d["setNumber"].isin(set_filter)].copy()

    # --- Team filter (allow picking opponent) ---
    try:
        _teams = (
            d["team_name"].dropna().astype(str).unique().tolist()
            if "team_name" in d.columns
            else []
        )
        _teams = [t for t in _teams if t.strip() and t.strip().lower() != "nan"]
        _teams = sorted(list(dict.fromkeys(_teams)))  # stable unique
    except (KeyError, AttributeError, TypeError, ValueError):
        _teams = []

    _default_team = str(team_name or "").strip() if team_name is not None else ""
    if _teams:
        try:
            _idx = _teams.index(_default_team) if _default_team in _teams else 0
        except (ValueError, TypeError):
            _idx = 0
        team_pick = st.selectbox(
            "🏷️ Zespół (Life Bar)",
            _teams,
            index=_idx,
            key=f"life_team_pick_{_default_team}",
        )
    else:
        team_pick = _default_team

    d = d[d["team_name"].astype(str) == str(team_pick)].copy()
    team_name = team_pick
    if d.empty:
        st.caption("Brak akcji dla wybranego zespołu.")
        return

    # skills do trendu
    if skills is None:
        skills = ["S", "R", "A", "B", "D", "F"]  # bez 'E' (rozegranie)
    skills = [str(x).strip().upper() for x in skills]

    # odfiltruj timeouty i puste nazwiska
    try:
        d = d[~d["skill"].astype(str).str.upper().isin({"TO", "T", "TIMEOUT", "SUB", "SUBSTITUTION"})].copy()
    except (AttributeError, KeyError, TypeError, ValueError):
        pass
    d = d[d["player_fullname"].astype(str).str.strip().ne("—")].copy()
    d = d[d["skill"].astype(str).str.upper().isin(skills)].copy()

    if d.empty:
        st.caption("Brak akcji (po filtrach skills/team).")
        return

    # kolejność akcji – ważne, żeby trend był 'ostatnie 5'
    sort_cols = [c for c in ["setNumber", "exchange_id", "play_in_exchange"] if c in d.columns]
    if sort_cols:
        d = d.sort_values(sort_cols, kind="mergesort").copy()

    # --- Nowy Life Bar: 4 kolumny (S/R/A/B) z kółkami i nadrukiem effect ---
    import html as _html

    def _effect_color(effect: object) -> str:
        e = str(effect or "").strip()
        # default neutral
        col = "rgba(148,163,184,.85)"  # gray
        if e == "#":
            col = "rgba(34,197,94,.95)"   # green (point)
        elif e == "+":
            col = "rgba(74,222,128,.95)"  # light green
        elif e in {"!", "-"}:
            col = "rgba(251,191,36,.95)"  # amber
        elif e == "/":
            col = "rgba(248,113,113,.95)" # red-ish (blocked)
        elif e == "=":
            col = "rgba(239,68,68,.95)"   # red (error)
        return col

    def _life_dot(effect: object) -> str:
        e = str(effect or "").strip()
        label = e if e else "·"
        col = _effect_color(e)
        # nadruk effect w środku kółka + tooltip
        _title = _html.escape(e) if e else "—"
        return (
            "<span class='life-dot' "
            f"style='background:{col}' "
            f"title='{_title}'>"
            f"{_html.escape(label)}"
            "</span>"
        )
        
    def _life_row(effects: list) -> str:
        if not effects:
            return "<span class='life-empty'>—</span>"
        return "".join([_life_dot(x) for x in effects])

    # CSS (HTML table, bo st.dataframe nie renderuje HTML)
    st.markdown(
        """
<style>
  .life-table{width:100%; border-collapse:collapse;}
  .life-table th,.life-table td{padding:8px 10px; border-bottom:1px solid rgba(255,255,255,.14); text-align:left; vertical-align:middle;}
  .life-table th{font-weight:700; color:#cbd5e1; background:#111827; position:sticky; top:0;}
  .life-dot{display:inline-flex; align-items:center; justify-content:center; width:16px; height:16px; border-radius:999px; margin-right:4px; border:1px solid rgba(255,255,255,.35); font-size:11px; line-height:1; color:rgba(15,23,42,.95); font-weight:700; box-shadow:0 0 0 1px rgba(0,0,0,.12) inset;}
  .life-empty{opacity:.65;}
  .life-skill-cell{white-space:nowrap;}
  .life-right{text-align:right;}
</style>
""",
        unsafe_allow_html=True,
    )

    # Bezpieczny sort (już zrobiony wyżej), teraz per-player/per-skill
    skill_cols = ["S", "R", "A", "B"]
    skills_set = set([str(x).strip().upper() for x in (skills or [])])

    rows = []
    for pname, gdf in d.groupby("player_fullname", observed=True):
        events_total = int(len(gdf))
        if events_total < int(min_events):
            continue

        per_skill = {}
        for sk in skill_cols:
            if skills and sk not in skills_set:
                per_skill[sk] = []
                continue
            gg = gdf[gdf["skill"].astype(str).str.upper() == sk]
            effs = gg["effect"].tolist() if "effect" in gg.columns else []
            per_skill[sk] = effs[-int(window):] if window else effs[-5:]

        # scoring: więcej czerwieni wyżej (po całym oknie S/R/A/B)
        def _is_red(eff) -> bool:
            e = str(eff or "").strip()
            return e in {"=", "/"}

        red_cnt = sum(_is_red(x) for sk in skill_cols for x in per_skill.get(sk, []))
        amber_cnt = sum(str(x or "").strip() in {"!", "-"} for sk in skill_cols for x in per_skill.get(sk, []))
        score = 3 * red_cnt + 1 * amber_cnt

        rows.append(
            {
                "player": str(pname),
                "S": per_skill.get("S", []),
                "R": per_skill.get("R", []),
                "A": per_skill.get("A", []),
                "B": per_skill.get("B", []),
                "events": events_total,
                "_score": score,
            }
        )

    if not rows:
        st.caption("Brak zawodników spełniających min_events.")
        return

    rows = sorted(rows, key=lambda r: (r.get("_score", 0), r.get("events", 0)), reverse=True)

    # Render HTML table
    html_rows = []
    for r in rows:
        html_rows.append(
            "<tr>"
            f"<td><b>{_html.escape(r['player'])}</b></td>"
            f"<td class='life-skill-cell'>{_life_row(r.get('S', []))}</td>"
            f"<td class='life-skill-cell'>{_life_row(r.get('R', []))}</td>"
            f"<td class='life-skill-cell'>{_life_row(r.get('A', []))}</td>"
            f"<td class='life-skill-cell'>{_life_row(r.get('B', []))}</td>"
            f"<td class='life-right'>{int(r.get('events', 0))}</td>"
            "</tr>"
        )


    # --- Render HTML table (klasyczny pasek życia; bez klik/boiska) ---
    st.markdown("### 🧬 Pasek Życia (Recent Trend)")
    st.caption(
        f"Ostatnie {window} akcji per element • kółko = efekt (# + ! - / =) • szare = brak/inna wartość"
    )

    table_html = (
        "<div style='width:100%; overflow-x:auto;'>"
        "<table class='life-table'>"
        "<thead><tr>"
        "<th>Zawodnik</th><th>Zagrywka</th><th>Przyjęcie</th><th>Atak</th><th>Blok</th><th class='life-right'>Akcje</th>"
        "</tr></thead>"
        f"<tbody>{''.join(html_rows)}</tbody>"
        "</table></div>"
    )
    st.markdown(table_html, unsafe_allow_html=True)
    return

# ==================================================
#  PANEL: DYSTRYBUCJA ROZGRYWAJĄCEGO (integrated)
#  Źródło: decyzje rozgrywającego (E) → następny atak (A)
#  Dzięki temu liczby są spójne z profilem.
# ==================================================
def render_setter_distribution_panel(
    plays_df: pd.DataFrame,
    *,
    team_name: str,
    setter_name: str | None = None,
    set_filter: list[int] | None = None,
    phase_default: list[str] | None = None,
    min_n: int = 5,
) -> None:
    if plays_df is None or getattr(plays_df, "empty", True):
        st.info("Brak danych do dystrybucji.")
        return

    phase_default = phase_default or ["SO", "BP"]

    # Licz na tej samej logice co profil (E -> pierwszy A po secie w tej samej wymianie)
    prof = setter_base_profile(
        plays_df,
        team_name,
        setter_name=setter_name,
        set_filter=set_filter,
    )

    if prof is None or prof.empty:
        st.caption("Brak danych (E z K1/K7/K2/KE) do dystrybucji dla wybranych filtrów.")
        return

    st.markdown("#### 📈 Dystrybucja rozgrywającego (spójna z profilem)")
    st.caption("Źródło: tylko akcje SET (E) → pierwszy atak (A) po secie w tej samej wymianie. To jest ten sam ‘link’, więc liczby nie powinny się rozjeżdżać.")

    c1, c2, c3, c4 = st.columns([1.2, 1.1, 1.1, 0.9])

    with c1:
        phase_pick = st.multiselect(
            "Faza",
            ["SO", "BP"],
            default=[p for p in phase_default if p in {"SO", "BP"}] or ["SO", "BP"],
            key=f"sd_phase_{team_name}_{setter_name}",
        )
    with c2:
        rot_pick = st.multiselect(
            "Rotacje (setterAt)",
            [1, 2, 3, 4, 5, 6],
            default=[1, 2, 3, 4, 5, 6],
            key=f"sd_rot_{team_name}_{setter_name}",
        )
    with c3:
        rec_pick = st.multiselect(
            "Kontekst przyjęcia",
            ["R#+", "R!", "R-/", "R?"],
            default=["R#+", "R!", "R-/", "R?"],
            key=f"sd_rec_{team_name}_{setter_name}",
        )
    with c4:
        show_raw = st.toggle(
            "Pokaż surowe linki",
            value=False,
            key=f"sd_raw_{team_name}_{setter_name}",
        )

    d = prof.copy()
    if phase_pick:
        d = d[d["phase"].isin(phase_pick)].copy()
    if rot_pick and "setterAt" in d.columns:
        d = d[pd.to_numeric(d["setterAt"], errors="coerce").isin(rot_pick)].copy()
    if rec_pick and "rec_group" in d.columns:
        d = d[d["rec_group"].isin(rec_pick)].copy()

    if d.empty:
        st.caption("Po filtrach brak danych.")
        return

    # --- Option classification (best effort) ---
    def _option_bucket(row) -> str:
        # Prefer targetAttacker (często: F=przyjmujący, B=atakujący, C=środek, P=pipe)
        ta = str(row.get("targetAttacker") or "").strip().upper()
        comb = str(row.get("attack_comb") or "").strip().upper()

        if ta in {"C", "M"}:
            return "Middle"
        if ta in {"B", "O"}:
            return "Opp"
        if ta in {"P"}:
            return "Pipe"
        if ta in {"F", "L", "H"}:
            return "OH"

        # Fallback po kombinacji ataku
        # Right side / Opp patterns
        if re.search(r"(X6|V6|X8|V8)", comb):
            return "Opp"
        # Left side patterns
        if re.search(r"(X5|V5)", comb):
            return "OH"
        # Pipe patterns
        if re.search(r"(XP|XB|VP|VB)", comb):
            return "Pipe"
        # Middle patterns
        if re.search(r"(X7|XC|X1|X2)", comb):
            return "Middle"

        return "Other"

    d["Option"] = d.apply(_option_bucket, axis=1)

    # rotation label
    rot_map = {1: "P1", 2: "P2", 3: "P3", 4: "P4", 5: "P5", 6: "P6"}
    d["Rot"] = pd.to_numeric(d.get("setterAt"), errors="coerce").map(rot_map).fillna("P?")

    # outcomes
    ae = d.get("attack_effect")
    d["kill"] = (ae.astype(str) == "#").astype(int)
    d["err"] = (ae.astype(str) == "=").astype(int)
    d["blk"] = (ae.astype(str) == "/").astype(int)

    g = (
        d.groupby(["phase", "Rot", "Option"], observed=True)
        .agg(
            attempts=("exchange_id", "count"),
            kill=("kill", "sum"),
            err=("err", "sum"),
            blk=("blk", "sum"),
        )
        .reset_index()
    )

    # protect against weird zeros
    g["kill_pct"] = np.where(g["attempts"] > 0, 100.0 * g["kill"] / g["attempts"], 0.0)
    g["eff_pct"] = np.where(
        g["attempts"] > 0,
        100.0 * (g["kill"] - g["err"] - g["blk"]) / g["attempts"],
        0.0,
    )

    # distribution inside (phase, Rot)
    g["rot_total"] = g.groupby(["phase", "Rot"], observed=True)["attempts"].transform("sum")
    g["dist_pct"] = np.where(g["rot_total"] > 0, 100.0 * g["attempts"] / g["rot_total"], 0.0)

    # Apply min_n at the cell level
    g2 = g[g["attempts"] >= int(min_n)].copy()
    if g2.empty:
        st.caption(f"Po min prób (>= {min_n}) brak danych.")
        return

    # Build pivots (distribution + effectiveness)
    def _pivot(metric: str, suffix: str) -> pd.DataFrame:
        pv = g2.pivot_table(
            index=["phase", "Rot"],
            columns="Option",
            values=metric,
            aggfunc="mean",
        ).reset_index()
        # rename columns with % suffix to trigger percent formatting in show_compact_df
        ren = {}
        for c in pv.columns:
            if c not in {"phase", "Rot"}:
                ren[c] = f"{c} {suffix}"
        pv = pv.rename(columns=ren)
        return pv

    pv_dist = _pivot("dist_pct", "%")
    pv_eff = _pivot("eff_pct", "%")

    # Add totals per (phase, Rot) for sanity
    totals = (
        g2.groupby(["phase", "Rot"], observed=True)["attempts"]
        .sum()
        .reset_index()
        .rename(columns={"attempts": "N"})
    )
    pv_dist = pv_dist.merge(totals, on=["phase", "Rot"], how="left")
    pv_eff = pv_eff.merge(totals, on=["phase", "Rot"], how="left")

    left, right = st.columns(2)
    with left:
        st.markdown("**Rozkład (w % w ramach rotacji)**")
        show_compact_df(pv_dist, height=360, int_cols=["N"], precision=1)
    with right:
        st.markdown("**Efektywność (Eff%) per kierunek**")
        show_compact_df(pv_eff, height=360, int_cols=["N"], precision=1)

    if show_raw:
        st.markdown("**Surowe linki (SET → ATT)**")
        cols = [
            "setNumber", "phase", "Rot", "base", "rec_group",
            "targetAttacker", "attack_comb", "attack_effect",
            "exchange_id", "play_in_exchange", "attack_pos"
        ]
        cols = [c for c in cols if c in d.columns]
        st.dataframe(d[cols].copy(), height=340)

def render_setter_base_module(
    plays_df: pd.DataFrame,
    *,
    team_list: list[str],
    set_filter: list[int] | None = None,
) -> None:
    """(Disabled) Setter Base profile K1/K7/K2/KE.

    The full module was removed from the ONE SCREEN (Bench) path for stability/perf.
    Keep this stub so legacy call sites do not crash.
    """
    st.caption("🎯 Profil rozgrywającego (K1/K7/K2/KE) – moduł wyłączony.")
    return

#
# (CALL SITE) In your main UI you can add:
# render_setter_base_module(filtered, team_list=teams, set_filter=set_filter)

# --- Player Life Bar Panel ---
# (Add this in the main UI section, near other panel calls)
# --- Life Bar panel input: prefer `filtered`, fallback to other common DF names ---
# --- Player Life Bar Panel ---
# (Add this in the main UI section, near other panel calls)
# --- Life Bar panel input: prefer `filtered`, fallback to other common DF names ---
_base_for_life = None
for _nm in ("filtered", "df", "plays_df", "data"):
    _v = globals().get(_nm)
    if isinstance(_v, pd.DataFrame) and not getattr(_v, "empty", True):
        _base_for_life = _v
        break
if _base_for_life is None:
    _base_for_life = pd.DataFrame()

# --- Ensure set_filter exists in main scope (avoid NameError) ---
_raw_sf = None
for _k in ("set_filter", "set_filter_select", "set_select", "sets_select", "selected_sets", "set_numbers"):
    if _k in st.session_state:
        _raw_sf = st.session_state.get(_k)
        break

set_filter = None
try:
    if isinstance(_raw_sf, (list, tuple, set)):
        _tmp = []
        for _v in list(_raw_sf):
            try:
                _iv = pd.to_numeric(_v, errors="coerce")
                if pd.notna(_iv):
                    _tmp.append(int(_iv))
            except (TypeError, ValueError):
                pass
        set_filter = _tmp or None
    elif _raw_sf is not None and str(_raw_sf).strip() != "":
        _iv = pd.to_numeric(_raw_sf, errors="coerce")
        set_filter = [int(_iv)] if pd.notna(_iv) else None
except (TypeError, ValueError):
    set_filter = None

# Render Player Life Bar only in the dedicated main UI section below.


# ===== BP/SO – rozbicie źródeł punktów =====
# Zgodnie z opisem VSM:
#  - blok punktowy: '#'
#  - wyblok (touch): B '+' oraz często po stronie ataku A '-'
#  - błąd bloku: '/' (dotknięcie siatki) oraz '=' (block-out)
#  - błąd większości akcji: '='
_POINT_WIN_SERVE = {"#",}   # as bywa kodowany jako '#' albo 'A'
_POINT_WIN = {"#"}
_POINT_ERR_GENERIC = {"="}
_POINT_ERR_BLOCK = {"=", "/"}


def _bpso_team_symbol(plays_df: pd.DataFrame, team_name: str) -> str:
    return _bpso_team_symbol_impl(plays_df, team_name)


def bpso_point_source_breakdown(
    plays_df: pd.DataFrame,
    team_name: str,
    *,
    set_filter: list[int] | None = None,
) -> pd.DataFrame:
    """
    Zwraca tabelę rozbicia punktów BP i SO dla danego zespołu.

    BP (punkt na własnej zagrywce):
      - ACE
      - BLOCK_POINT
      - OPP_ERROR
      - TRANS_KILL_after_wyblok
      - TRANS_KILL_after_defense
      - ATTACK_KILL_other
      - OTHER

    SO (punkt po przyjęciu):
      - OPP_SERVE_ERROR
      - K1_KILL
      - EXT_KILL_after_wyblok
      - EXT_KILL_after_defense
      - BLOCK_POINT
      - OPP_ERROR
      - OTHER

    Heurystyki:
      • wyblok/recycle = w tej samej wymianie przed końcem wystąpił:
          - blok tej drużyny z efektem '+' (wyblok), LUB
          - atak przeciwnika z efektem '-' (atak wyblokowany)
      • obrona = jakikolwiek skill 'D' tej drużyny w wymianie przed końcem
    """
    if plays_df is None or getattr(plays_df, "empty", True):
        return pd.DataFrame(columns=["phase", "source", "points", "pct_in_phase"])

    d = plays_df.copy()
    if set_filter and "setNumber" in d.columns:
        d = d[d["setNumber"].isin(set_filter)].copy()
    if d.empty:
        return pd.DataFrame(columns=["phase", "source", "points", "pct_in_phase"])

    need = {"exchange_id", "play_in_exchange", "skill", "effect", "team", "team_name"}
    if not need.issubset(set(d.columns)):
        return pd.DataFrame(columns=["phase", "source", "points", "pct_in_phase"])

    team_sym = _bpso_team_symbol(d, team_name)

    # events (wymiany)
    try:
        ev = build_events_df_cached(_df_json_cached(d))
    except (TypeError, ValueError, KeyError, pd.errors.ParserError):
        ev = build_events_df(d)
    if ev is None or ev.empty:
        return pd.DataFrame(columns=["phase", "source", "points", "pct_in_phase"])

    # last play per rally
    d_sorted = d.sort_values(["exchange_id", "play_in_exchange"], kind="mergesort")
    last = d_sorted.groupby("exchange_id", observed=True).tail(1).copy()
    last = last[["exchange_id", "team", "skill", "effect", "play_in_exchange"]].rename(
        columns={"team": "last_team", "skill": "last_skill", "effect": "last_effect", "play_in_exchange": "last_pos"}
    )

    # obrona
    dig_flag = (
        d_sorted[(d_sorted["team"] == team_sym) & (d_sorted["skill"] == "D")]
        .groupby("exchange_id", observed=True)
        .size()
        .rename("has_defense")
    )

    # wyblok/recycle (wg VSM):
    #  - blok tej drużyny z efektem '+' (wyblok)
    #  - często równolegle po stronie ataku: A '-' (atak wyblokowany) – traktujemy jako sygnał touch
    wb_flag = (
        d_sorted[
            (
                ((d_sorted["team"] == team_sym) & (d_sorted["skill"] == "B") & (d_sorted["effect"] == "+"))
                | ((d_sorted["team"] != team_sym) & (d_sorted["skill"] == "A") & (d_sorted["effect"] == "-"))
            )
        ]
        .groupby("exchange_id", observed=True)
        .size()
        .rename("has_wyblok")
    )

    # pierwszy atak tej drużyny w wymianie (do K1)
    first_att_pos = (
        d_sorted[(d_sorted["team"] == team_sym) & (d_sorted["skill"] == "A")]
        .groupby("exchange_id", observed=True)["play_in_exchange"]
        .min()
        .rename("first_att_pos")
    )

    feat = (
        last.merge(dig_flag, on="exchange_id", how="left")
            .merge(wb_flag, on="exchange_id", how="left")
            .merge(first_att_pos, on="exchange_id", how="left")
    )
    feat["has_defense"] = feat["has_defense"].fillna(0).astype(int) > 0
    feat["has_wyblok"] = feat["has_wyblok"].fillna(0).astype(int) > 0

    ev2 = ev.merge(feat, on="exchange_id", how="left")

    # tylko punkty zdobyte przez team_sym
    ev2 = ev2[ev2["point"] == team_sym].copy()
    if ev2.empty:
        return pd.DataFrame(columns=["phase", "source", "points", "pct_in_phase"])

    ev2["phase"] = np.where(ev2["serving_team"] == team_sym, "BP", "SO")

    is_attack_kill = (ev2["last_skill"] == "A") & (ev2["last_team"] == team_sym) & (ev2["last_effect"].isin(_POINT_WIN))
    is_ace = (ev2["last_skill"] == "S") & (ev2["last_team"] == team_sym) & (ev2["last_effect"].isin(_POINT_WIN_SERVE))
    # blok punktowy: standardowo B '#' po stronie zwycięzcy,
    # ale czasem Volleystation kończy wymianę jako A '/' po stronie atakującego (atak zablokowany) – wspieramy oba.
    is_block_point = (
        ((ev2["last_skill"] == "B") & (ev2["last_team"] == team_sym) & (ev2["last_effect"].isin(_POINT_WIN)))
        | ((ev2["last_skill"] == "A") & (ev2["last_team"] != team_sym) & (ev2["last_effect"] == "/"))
    )

    # błąd przeciwnika: ogólnie '='; dla bloku również '/' (dotknięcie siatki) i '=' (block-out)
    is_opp_error = (
        (ev2["last_team"] != team_sym)
        & (
            (ev2["last_effect"].isin(_POINT_ERR_GENERIC))
            | ((ev2["last_skill"] == "B") & (ev2["last_effect"].isin(_POINT_ERR_BLOCK)))
        )
    )

    # SO: błąd zagrywki rywala
    is_opp_serve_error = (
        (ev2["phase"] == "SO")
        & (ev2["last_skill"] == "S")
        & (ev2["last_team"] != team_sym)
        & (ev2["last_effect"].isin(_POINT_ERR_GENERIC))
    )

    # SO: K1 kill (pierwszy atak = ostatnia akcja)
    is_k1_kill = (ev2["phase"] == "SO") & is_attack_kill & pd.notna(ev2["first_att_pos"]) & (ev2["first_att_pos"] == ev2["last_pos"])

    ev2["source"] = "OTHER"

    # BP priorytety
    bp = ev2["phase"] == "BP"
    ev2.loc[bp & is_ace, "source"] = "ACE"
    ev2.loc[bp & is_block_point, "source"] = "BLOCK_POINT"
    ev2.loc[bp & is_opp_error, "source"] = "OPP_ERROR"
    ev2.loc[bp & is_attack_kill & (ev2["has_wyblok"] == True), "source"] = "TRANS_KILL_after_wyblok"
    ev2.loc[bp & is_attack_kill & (ev2["has_wyblok"] == False) & (ev2["has_defense"] == True), "source"] = "TRANS_KILL_after_defense"
    ev2.loc[bp & is_attack_kill & (ev2["source"] == "OTHER"), "source"] = "ATTACK_KILL_other"

    # SO priorytety
    so = ev2["phase"] == "SO"
    ev2.loc[so & is_opp_serve_error, "source"] = "OPP_SERVE_ERROR"
    ev2.loc[so & is_k1_kill, "source"] = "K1_KILL"
    ev2.loc[so & is_block_point, "source"] = "BLOCK_POINT"
    ev2.loc[so & is_attack_kill & (ev2["source"] == "OTHER") & (ev2["has_wyblok"] == True), "source"] = "EXT_KILL_after_wyblok"
    ev2.loc[so & is_attack_kill & (ev2["source"] == "OTHER") & (ev2["has_wyblok"] == False) & (ev2["has_defense"] == True), "source"] = "EXT_KILL_after_defense"
    ev2.loc[so & (ev2["source"] == "OTHER") & is_opp_error, "source"] = "OPP_ERROR"

    out = ev2.groupby(["phase", "source"], observed=True).size().reset_index(name="points")
    if out.empty:
        return pd.DataFrame(columns=["phase", "source", "points", "pct_in_phase"])

    out["phase_total"] = out.groupby("phase", observed=True)["points"].transform("sum")
    out["pct_in_phase"] = (100.0 * out["points"] / out["phase_total"]).round(1)

    order = [
        "ACE", "BLOCK_POINT", "OPP_SERVE_ERROR", "OPP_ERROR",
        "K1_KILL",
        "TRANS_KILL_after_wyblok", "TRANS_KILL_after_defense", "ATTACK_KILL_other",
        "EXT_KILL_after_wyblok", "EXT_KILL_after_defense",
        "OTHER",
    ]
    out["source"] = pd.Categorical(out["source"], categories=order, ordered=True)
    out = out.sort_values(["phase", "source"], kind="mergesort").reset_index(drop=True)

    return out[["phase", "source", "points", "pct_in_phase"]]

def bpso_point_loss_breakdown(
    plays_df: pd.DataFrame,
    team_name: str,
    *,
    set_filter: list[int] | None = None,
) -> pd.DataFrame:
    """Mirror of bpso_point_source_breakdown, but for LOST points."""
    if plays_df is None or getattr(plays_df, "empty", True):
        return pd.DataFrame(columns=["phase", "source", "points", "pct_in_phase"])

    d = plays_df.copy()
    if set_filter and "setNumber" in d.columns:
        d = d[d["setNumber"].isin(set_filter)].copy()
    if d.empty:
        return pd.DataFrame(columns=["phase", "source", "points", "pct_in_phase"])

    need = {"exchange_id", "play_in_exchange", "skill", "effect", "team", "team_name"}
    if not need.issubset(set(d.columns)):
        return pd.DataFrame(columns=["phase", "source", "points", "pct_in_phase"])

    team_sym = _bpso_team_symbol(d, team_name)
    opp_sym = "a" if team_sym == "*" else "*"

    # events (wymiany)
    try:
        ev = build_events_df_cached(_df_json_cached(d))
    except (TypeError, ValueError, KeyError, pd.errors.ParserError):
        ev = build_events_df(d)
    if ev is None or ev.empty:
        return pd.DataFrame(columns=["phase", "source", "points", "pct_in_phase"])

    d_sorted = d.sort_values(["exchange_id", "play_in_exchange"], kind="mergesort")

    # last play per rally
    last = d_sorted.groupby("exchange_id", observed=True).tail(1).copy()
    last = last[["exchange_id", "team", "skill", "effect", "play_in_exchange"]].rename(
        columns={
            "team": "last_team",
            "skill": "last_skill",
            "effect": "last_effect",
            "play_in_exchange": "last_pos",
        }
    )

    # defense flags (both teams)
    def_team = (
        d_sorted[(d_sorted["team"] == team_sym) & (d_sorted["skill"] == "D")]
        .groupby("exchange_id", observed=True)
        .size()
        .rename("has_defense_team")
    )
    def_opp = (
        d_sorted[(d_sorted["team"] == opp_sym) & (d_sorted["skill"] == "D")]
        .groupby("exchange_id", observed=True)
        .size()
        .rename("has_defense_opp")
    )

    # wyblok flags (both teams): B '+' oraz sygnał A '-' po stronie ataku
    wb_team = (
        d_sorted[
            (
                ((d_sorted["team"] == team_sym) & (d_sorted["skill"] == "B") & (d_sorted["effect"] == "+"))
                | ((d_sorted["team"] != team_sym) & (d_sorted["skill"] == "A") & (d_sorted["effect"] == "-"))
            )
        ]
        .groupby("exchange_id", observed=True)
        .size()
        .rename("has_wyblok_team")
    )
    wb_opp = (
        d_sorted[
            (
                ((d_sorted["team"] == opp_sym) & (d_sorted["skill"] == "B") & (d_sorted["effect"] == "+"))
                | ((d_sorted["team"] != opp_sym) & (d_sorted["skill"] == "A") & (d_sorted["effect"] == "-"))
            )
        ]
        .groupby("exchange_id", observed=True)
        .size()
        .rename("has_wyblok_opp")
    )

    # first attack position for both sides
    first_att_team = (
        d_sorted[(d_sorted["team"] == team_sym) & (d_sorted["skill"] == "A")]
        .groupby("exchange_id", observed=True)["play_in_exchange"]
        .min()
        .rename("first_att_pos_team")
    )
    first_att_opp = (
        d_sorted[(d_sorted["team"] == opp_sym) & (d_sorted["skill"] == "A")]
        .groupby("exchange_id", observed=True)["play_in_exchange"]
        .min()
        .rename("first_att_pos_opp")
    )

    feat = (
        last.merge(def_team, on="exchange_id", how="left")
        .merge(def_opp, on="exchange_id", how="left")
        .merge(wb_team, on="exchange_id", how="left")
        .merge(wb_opp, on="exchange_id", how="left")
        .merge(first_att_team, on="exchange_id", how="left")
        .merge(first_att_opp, on="exchange_id", how="left")
    )

    for c in ["has_defense_team", "has_defense_opp", "has_wyblok_team", "has_wyblok_opp"]:
        feat[c] = feat[c].fillna(0).astype(int) > 0

    ev2 = ev.merge(feat, on="exchange_id", how="left")

    # only LOST rallies for this team
    ev2 = ev2[ev2["point"] != team_sym].copy()
    if ev2.empty:
        return pd.DataFrame(columns=["phase", "source", "points", "pct_in_phase"])

    # phases from our perspective
    ev2["phase"] = np.where(ev2["serving_team"] == team_sym, "BP_LOST", "SO_LOST")

    # base booleans
    is_our_serve_error = (
        (ev2["last_team"] == team_sym)
        & (ev2["last_skill"] == "S")
        & (ev2["last_effect"].isin(_POINT_ERR_GENERIC))
    )
    is_our_reception_error = (
        (ev2["last_team"] == team_sym)
        & (ev2["last_skill"] == "R")
        & (ev2["last_effect"].isin(_POINT_ERR_GENERIC))
    )
    is_our_attack_error = (
        (ev2["last_team"] == team_sym)
        & (ev2["last_skill"] == "A")
        & (ev2["last_effect"].isin(_POINT_ERR_GENERIC))
    )
    is_our_block_net = (
        (ev2["last_team"] == team_sym)
        & (ev2["last_skill"] == "B")
        & (ev2["last_effect"] == "/")
    )

    is_opp_ace = (
        (ev2["last_team"] == opp_sym)
        & (ev2["last_skill"] == "S")
        & (ev2["last_effect"].isin(_POINT_WIN_SERVE))
    )

    # Opp block point: standard B '#', plus fallback when last is our A '/' (blocked)
    is_opp_block_point = (
        ((ev2["last_team"] == opp_sym) & (ev2["last_skill"] == "B") & (ev2["last_effect"].isin(_POINT_WIN)))
        | ((ev2["last_team"] == team_sym) & (ev2["last_skill"] == "A") & (ev2["last_effect"] == "/"))
    )

    is_opp_attack_kill = (
        (ev2["last_team"] == opp_sym)
        & (ev2["last_skill"] == "A")
        & (ev2["last_effect"].isin(_POINT_WIN))
    )

    is_opp_k1_kill = (
        is_opp_attack_kill
        & pd.notna(ev2["first_att_pos_opp"])
        & (ev2["first_att_pos_opp"] == ev2["last_pos"])
    )

    ev2["source"] = "OTHER"

    # Priorities: first our direct errors, then opponent direct points
    ev2.loc[is_our_serve_error, "source"] = "OUR_SERVE_ERROR"
    ev2.loc[(ev2["source"] == "OTHER") & is_our_reception_error, "source"] = "OUR_RECEPTION_ERROR"
    ev2.loc[(ev2["source"] == "OTHER") & is_our_attack_error, "source"] = "OUR_ATTACK_ERROR"
    ev2.loc[(ev2["source"] == "OTHER") & is_our_block_net, "source"] = "OUR_BLOCK_NET"

    ev2.loc[(ev2["source"] == "OTHER") & is_opp_ace, "source"] = "OPP_ACE"
    ev2.loc[(ev2["source"] == "OTHER") & is_opp_block_point, "source"] = "OPP_BLOCK_POINT"

    # Opp attack kills with context (wyblok / defense)
    ev2.loc[(ev2["source"] == "OTHER") & is_opp_attack_kill & is_opp_k1_kill, "source"] = "OPP_K1_KILL"
    ev2.loc[(ev2["source"] == "OTHER") & is_opp_attack_kill & (ev2["has_wyblok_opp"] == True), "source"] = "OPP_TRANS_KILL_after_wyblok"
    ev2.loc[(ev2["source"] == "OTHER") & is_opp_attack_kill & (ev2["has_wyblok_opp"] == False) & (ev2["has_defense_opp"] == True), "source"] = "OPP_TRANS_KILL_after_defense"
    ev2.loc[(ev2["source"] == "OTHER") & is_opp_attack_kill, "source"] = "OPP_ATTACK_KILL_other"

    out = ev2.groupby(["phase", "source"], observed=True).size().reset_index(name="points")
    if out.empty:
        return pd.DataFrame(columns=["phase", "source", "points", "pct_in_phase"])

    out["phase_total"] = out.groupby("phase", observed=True)["points"].transform("sum")
    out["pct_in_phase"] = (100.0 * out["points"] / out["phase_total"]).round(1)

    order = [
        "OUR_SERVE_ERROR",
        "OUR_RECEPTION_ERROR",
        "OUR_ATTACK_ERROR",
        "OUR_BLOCK_NET",
        "OPP_ACE",
        "OPP_BLOCK_POINT",
        "OPP_K1_KILL",
        "OPP_TRANS_KILL_after_wyblok",
        "OPP_TRANS_KILL_after_defense",
        "OPP_ATTACK_KILL_other",
        "OTHER",
    ]
    out["source"] = pd.Categorical(out["source"], categories=order, ordered=True)
    out = out.sort_values(["phase", "source"], kind="mergesort").reset_index(drop=True)

    return out[["phase", "source", "points", "pct_in_phase"]]


@st.cache_data(show_spinner=False, ttl=10)
def bpso_point_loss_breakdown_cached(df_json: str, team_name: str, set_filter_key: tuple[int, ...] | None):
    df_in = pd.read_json(StringIO(df_json), orient="split")
    sf = list(set_filter_key) if set_filter_key else None
    return bpso_point_loss_breakdown(df_in, team_name, set_filter=sf)

# --- Cached wrapper + coach fast renderer for BP/SO breakdown ---
@st.cache_data(show_spinner=False, ttl=10)
def bpso_point_source_breakdown_cached(df_json: str, team_name: str, set_filter_key: tuple[int, ...] | None):
    """Cache wrapper for bpso_point_source_breakdown (live-friendly).
    Use df_json to make inputs hashable; set_filter_key is a tuple for hashing.
    """
    df_in = pd.read_json(StringIO(df_json), orient="split")
    sf = list(set_filter_key) if set_filter_key else None
    return bpso_point_source_breakdown(df_in, team_name, set_filter=sf)


def _render_source_bars(
    df_phase: pd.DataFrame,
    *,
    title: str,
    labels_map: dict | None = None,
    icons_map: dict | None = None,
    top_n: int = 3,
    label_min_width: int = 190,
    bar_height: int = 14,
    font_size_rem: float = 0.92,
) -> None:
    """Compact bar list: source label + points + % bar (coach fast scan)."""
    if df_phase is None or df_phase.empty:
        st.caption("Brak danych")
        return

    # Ensure numeric
    d = df_phase.copy()
    d["points"] = pd.to_numeric(d.get("points"), errors="coerce").fillna(0)
    d["pct_in_phase"] = pd.to_numeric(d.get("pct_in_phase"), errors="coerce").fillna(0)

    # Show TopN + Rest
    d = d.sort_values(["points", "pct_in_phase"], ascending=False, kind="mergesort")
    top = d.head(int(top_n)).copy()
    rest = d.iloc[int(top_n):].copy()
    if not rest.empty:
        rest_row = {
            "source": "OTHER",
            "points": float(rest["points"].sum()),
            "pct_in_phase": float(rest["pct_in_phase"].sum()),
        }
        top = pd.concat([top, pd.DataFrame([rest_row])], ignore_index=True)

    # Build HTML bars
    rows = []
    for _, r in top.iterrows():
        src = str(r.get("source", "OTHER"))
        _lbl = labels_map or _BPSO_SOURCE_LABELS_PL
        _ico = icons_map or _BPSO_SOURCE_ICON
        label = _lbl.get(src, src)
        icon = _ico.get(src, "")
        pts = int(round(float(r.get("points", 0))))
        pct = float(r.get("pct_in_phase", 0.0))
        w = max(2, min(100, pct))
        rows.append(
            f"""
<div style='display:flex; align-items:center; gap:.55rem; margin:.28rem 0;'>
  <div style='min-width: {int(label_min_width)}px; color:var(--col-text,#e5e7eb); font-weight:700; font-size:{float(font_size_rem):.2f}rem; padding:.12rem .45rem; border-radius:.55rem; background: var(--col-panel-soft, rgba(255,255,255,.06)); border:1px solid var(--col-panel-border, rgba(255,255,255,.14));'>
    {icon} {html_escape(label)}
  </div>
  <div style='flex:1; background: var(--col-bar-bg, rgba(255,255,255,.10)); border:1px solid var(--col-bar-border, rgba(255,255,255,.22)); border-radius: 999px; height: {int(bar_height)}px; overflow:hidden; box-shadow: inset 0 1px 2px rgba(0,0,0,.28);'>
    <div style='width:{w:.1f}%; height:100%; background: linear-gradient(90deg, var(--col-accent,#60a5fa), var(--col-accent2,#3b82f6)); box-shadow: 0 0 10px rgba(96,165,250,.35);'></div>
  </div>
  <div style='min-width: 92px; text-align:right; color:var(--col-text,#e5e7eb); font-size:.9rem; opacity:.92;'>
    <span style='font-weight:700; color:var(--col-text,#e5e7eb);'>{pts}</span>  <span style='opacity:.9'>{pct:.1f}%</span>
  </div>
</div>
"""
        )

    st.markdown(f"**{title}**", unsafe_allow_html=True)
    st.markdown("".join(rows), unsafe_allow_html=True)


# --- Pretty labels for BP/SO point sources (coach-friendly) ---
_BPSO_SOURCE_LABELS_PL = {
    "ACE": "As",
    "BLOCK_POINT": "Blok – punkt",
    "OPP_SERVE_ERROR": "Błąd zagrywki rywala",
    "OPP_ERROR": "Błąd rywala (w grze)",
    "K1_KILL": "Sideout: K1 punkt",
    "TRANS_KILL_after_wyblok": "BP: kontra po wybloku",
    "TRANS_KILL_after_defense": "BP: kontra po obronie",
    "ATTACK_KILL_other": "BP: atak (inne)",
    "EXT_KILL_after_wyblok": "SO: gra po wybloku",
    "EXT_KILL_after_defense": "SO: gra po obronie",
    "OTHER": "Inne",
}

_BPSO_SOURCE_ICON = {
    "ACE": "🎯",
    "BLOCK_POINT": "🧱",
    "OPP_SERVE_ERROR": "🎁",
    "OPP_ERROR": "❌",
    "K1_KILL": "⚡",
    "TRANS_KILL_after_wyblok": "♻️",
    "TRANS_KILL_after_defense": "🛡️",
    "ATTACK_KILL_other": "🏹",
    "EXT_KILL_after_wyblok": "♻️",
    "EXT_KILL_after_defense": "🛡️",
    "OTHER": "…",
}

# --- Pretty labels/icons for BP/SO LOST (coach-friendly) ---

_BPSO_LOSS_LABELS_PL = {
    "OUR_SERVE_ERROR": "Nasz błąd zagrywki",
    "OUR_RECEPTION_ERROR": "Nasz błąd przyjęcia",
    "OUR_ATTACK_ERROR": "Nasz błąd ataku",
    "OUR_BLOCK_NET": "Nasz błąd bloku (siatka)",
    "OPP_ACE": "As rywala",
    "OPP_BLOCK_POINT": "Blok rywala – punkt",
    "OPP_K1_KILL": "Rywal: K1 punkt",
    "OPP_TRANS_KILL_after_wyblok": "Rywal: kontra po wybloku",
    "OPP_TRANS_KILL_after_defense": "Rywal: kontra po obronie",
    "OPP_ATTACK_KILL_other": "Rywal: atak (inne)",
    "OTHER": "Inne",
}

_BPSO_LOSS_ICON = {
    "OUR_SERVE_ERROR": "🎾",
    "OUR_RECEPTION_ERROR": "🧤",
    "OUR_ATTACK_ERROR": "💥",
    "OUR_BLOCK_NET": "🕸️",
    "OPP_ACE": "🎯",
    "OPP_BLOCK_POINT": "🧱",
    "OPP_K1_KILL": "⚡",
    "OPP_TRANS_KILL_after_wyblok": "♻️",
    "OPP_TRANS_KILL_after_defense": "🛡️",
    "OPP_ATTACK_KILL_other": "🏹",
    "OTHER": "…",
}


# === BP/SO LOST panel (compact/friendly) ===
def render_bpso_point_losses_panel(
    plays_df: pd.DataFrame,
    team_list: list[str],
    *,
    set_filter: list[int] | None = None,
) -> None:
    """BP/SO LOST – compact, match-bench friendly.

    Shows where we LOSE points:
      - BP_LOST: when WE are serving
      - SO_LOST: when WE are receiving

    Compact mode (default): Top N + Reszta, side-by-side.
    Full mode: detailed BP_LOST and SO_LOST tables.
    """

    if not team_list:
        st.info("Brak danych do rozbicia strat BP/SO.")
        return
    if not _panel_data_ready(
        plays_df,
        "BP/SO – skąd tracimy punkty",
        required_cols=["setNumber", "exchange_id", "team_name"],
    ):
        return

    st.markdown("### 🧯 BP / Sideout – skąd tracimy punkty?")
    st.caption(
        "BP_LOST = tracimy, gdy MY serwujemy • SO_LOST = tracimy, gdy MY przyjmujemy • po lewej BP_LOST, po prawej SO_LOST"
    )

    compact = st.toggle(
        "Tryb ławki (kompakt)",
        value=True,
        key="bpso_losses_compact_mode",
        help="Domyślnie pokazuje Top źródeł + Reszta. Pełna tabela jest pod spodem w expanderze.",
    )
    top_n = 4 if compact else 10

    # Safe maps (avoid NameError if someone removed globals)
    labels_map = dict(globals().get("_BPSO_LOSS_LABELS_PL", {}) or {})
    icons_map = dict(globals().get("_BPSO_LOSS_ICON", {}) or {})
    # Add explicit 'Reszta' row support
    labels_map.setdefault("RESZTA", "Reszta")
    icons_map.setdefault("RESZTA", "…")

    def _top_plus_rest(df_phase: pd.DataFrame, n: int) -> pd.DataFrame:
        if df_phase is None or df_phase.empty:
            return pd.DataFrame(columns=["phase", "source", "points", "pct_in_phase"])

        d = df_phase.copy()
        d["points"] = pd.to_numeric(d.get("points"), errors="coerce").fillna(0)
        d["pct_in_phase"] = pd.to_numeric(d.get("pct_in_phase"), errors="coerce").fillna(0)
        d = d.sort_values(["points", "pct_in_phase"], ascending=False, kind="mergesort")

        if len(d) <= int(n):
            # If pct missing, compute it
            if "pct_in_phase" not in d.columns or d["pct_in_phase"].isna().all():
                tot = float(d["points"].sum())
                d["pct_in_phase"] = np.where(tot > 0, 100.0 * d["points"] / tot, 0.0)
            return d

        head = d.head(int(n)).copy()
        tail = d.iloc[int(n) :].copy()

        rest_pts = float(pd.to_numeric(tail.get("points"), errors="coerce").fillna(0).sum())
        phase = str(head["phase"].iloc[0]) if "phase" in head.columns and not head.empty else ""
        tot = float(d["points"].sum())
        rest_pct = (100.0 * rest_pts / tot) if tot > 0 else 0.0

        rest_row = {
            "phase": phase,
            "source": "RESZTA",
            "points": rest_pts,
            "pct_in_phase": rest_pct,
        }

        return pd.concat([head, pd.DataFrame([rest_row])], ignore_index=True)

    def _nice_total(v) -> int:
        try:
            x = pd.to_numeric(v, errors="coerce")
            return int(x) if pd.notna(x) else 0
        except (TypeError, ValueError):
            return 0

    _json = _df_json_cached(plays_df)
    _sf_key = tuple(set_filter) if set_filter else None

    for t in team_list:
        try:
            tab = bpso_point_loss_breakdown_cached(_json, t, _sf_key)
        except (TypeError, ValueError, KeyError, pd.errors.ParserError):
            tab = bpso_point_loss_breakdown(plays_df, t, set_filter=set_filter)

        st.markdown(f"#### {t}")
        if tab is None or tab.empty:
            st.caption("Brak strat do rozbicia.")
            continue

        bp_df = tab[tab["phase"].astype(str) == "BP_LOST"].copy()
        so_df = tab[tab["phase"].astype(str) == "SO_LOST"].copy()

        tot_bp = _nice_total(bp_df.get("points").sum() if not bp_df.empty else 0)
        tot_so = _nice_total(so_df.get("points").sum() if not so_df.empty else 0)

        # Totals row
        h1, h2, h3 = st.columns([1.6, 0.7, 0.7])
        with h1:
            st.caption("Suma strat")
        with h2:
            st.metric("BP_LOST", tot_bp)
        with h3:
            st.metric("SO_LOST", tot_so)

        cBP, cSO = st.columns(2)

        if compact:
            with cBP:
                st.markdown("**BP_LOST (tracimy na własnej zagrywce)**")
                _render_source_bars(
                    _top_plus_rest(bp_df, top_n),
                    title="",
                    labels_map=labels_map,
                    icons_map=icons_map,
                )
            with cSO:
                st.markdown("**SO_LOST (tracimy po przyjęciu)**")
                _render_source_bars(
                    _top_plus_rest(so_df, top_n),
                    title="",
                    labels_map=labels_map,
                    icons_map=icons_map,
                )

            with st.expander("Pełna tabela (BP_LOST vs SO_LOST)", expanded=False):
                _t = tab.copy()
                _t["source_pl"] = _t["source"].astype(str).map(labels_map).fillna(_t["source"].astype(str))
                _t["icon"] = _t["source"].astype(str).map(icons_map).fillna("")
                _t["Źródło"] = (_t["icon"].astype(str) + " " + _t["source_pl"].astype(str)).str.strip()
                _t["% w fazie"] = pd.to_numeric(_t.get("pct_in_phase"), errors="coerce")

                wide = (
                    _t.pivot_table(
                        index="Źródło",
                        columns="phase",
                        values=["points", "% w fazie"],
                        aggfunc="sum",
                        fill_value=0,
                        observed=True,
                    )
                    .reset_index()
                )
                wide.columns = [
                    "Źródło" if c[0] == "Źródło" else f"{c[0]} {c[1]}".strip()
                    for c in wide.columns.to_flat_index()
                ]

                for col in [
                    "points BP_LOST",
                    "points SO_LOST",
                    "% w fazie BP_LOST",
                    "% w fazie SO_LOST",
                ]:
                    if col not in wide.columns:
                        wide[col] = 0

                wide["points BP_LOST"] = pd.to_numeric(wide["points BP_LOST"], errors="coerce").fillna(0).astype("Int64")
                wide["points SO_LOST"] = pd.to_numeric(wide["points SO_LOST"], errors="coerce").fillna(0).astype("Int64")
                wide["% w fazie BP_LOST"] = pd.to_numeric(wide["% w fazie BP_LOST"], errors="coerce")
                wide["% w fazie SO_LOST"] = pd.to_numeric(wide["% w fazie SO_LOST"], errors="coerce")

                cc1, cc2 = st.columns(2)
                with cc1:
                    st.markdown("**BP_LOST**")
                    bp_view = wide[["Źródło", "points BP_LOST", "% w fazie BP_LOST"]].copy()
                    bp_view = bp_view.rename(columns={"points BP_LOST": "Punkty", "% w fazie BP_LOST": "%"})
                    show_compact_df(bp_view, int_cols=["Punkty"], percent_cols=["%"], precision=1, height=320)

                with cc2:
                    st.markdown("**SO_LOST**")
                    so_view = wide[["Źródło", "points SO_LOST", "% w fazie SO_LOST"]].copy()
                    so_view = so_view.rename(columns={"points SO_LOST": "Punkty", "% w fazie SO_LOST": "%"})
                    show_compact_df(so_view, int_cols=["Punkty"], percent_cols=["%"], precision=1, height=320)

        else:
            # Full mode (always visible)
            _t = tab.copy()
            _t["source_pl"] = _t["source"].astype(str).map(labels_map).fillna(_t["source"].astype(str))
            _t["icon"] = _t["source"].astype(str).map(icons_map).fillna("")
            _t["Źródło"] = (_t["icon"].astype(str) + " " + _t["source_pl"].astype(str)).str.strip()
            _t["% w fazie"] = pd.to_numeric(_t.get("pct_in_phase"), errors="coerce")

            wide = (
                _t.pivot_table(
                    index="Źródło",
                    columns="phase",
                    values=["points", "% w fazie"],
                    aggfunc="sum",
                    fill_value=0,
                    observed=True,
                )
                .reset_index()
            )
            wide.columns = [
                "Źródło" if c[0] == "Źródło" else f"{c[0]} {c[1]}".strip()
                for c in wide.columns.to_flat_index()
            ]

            for col in [
                "points BP_LOST",
                "points SO_LOST",
                "% w fazie BP_LOST",
                "% w fazie SO_LOST",
            ]:
                if col not in wide.columns:
                    wide[col] = 0

            wide["points BP_LOST"] = pd.to_numeric(wide["points BP_LOST"], errors="coerce").fillna(0).astype("Int64")
            wide["points SO_LOST"] = pd.to_numeric(wide["points SO_LOST"], errors="coerce").fillna(0).astype("Int64")
            wide["% w fazie BP_LOST"] = pd.to_numeric(wide["% w fazie BP_LOST"], errors="coerce")
            wide["% w fazie SO_LOST"] = pd.to_numeric(wide["% w fazie SO_LOST"], errors="coerce")

            cBP, cSO = st.columns(2)
            with cBP:
                st.markdown("**BP_LOST (tracimy na własnej zagrywce)**")
                bp_view = wide[["Źródło", "points BP_LOST", "% w fazie BP_LOST"]].copy()
                bp_view = bp_view.rename(columns={"points BP_LOST": "Punkty", "% w fazie BP_LOST": "%"})
                show_compact_df(bp_view, int_cols=["Punkty"], percent_cols=["%"], precision=1, height=360)

            with cSO:
                st.markdown("**SO_LOST (tracimy po przyjęciu)**")
                so_view = wide[["Źródło", "points SO_LOST", "% w fazie SO_LOST"]].copy()
                so_view = so_view.rename(columns={"points SO_LOST": "Punkty", "% w fazie SO_LOST": "%"})
                show_compact_df(so_view, int_cols=["Punkty"], percent_cols=["%"], precision=1, height=360)


# Backward-compatible alias (some snippets used singular 'loss')
render_bpso_point_loss_panel = render_bpso_point_losses_panel

# ===== Pressure points (końcówki >=20 + punkty po przerwie) =====

def _is_timeout_play(row: pd.Series) -> bool:
    """Best-effort detection of timeout rows in VSM-derived plays.
    Volleystation formats may differ; we match on skill/code/custom keywords.
    """
    try:
        sk = str(row.get("skill", "") or "").strip().upper()
        if sk in {"T", "TO", "TIMEOUT"}:
            return True
        code = str(row.get("code", "") or "").strip().upper()
        if "TIMEOUT" in code or code in {"TO", "T"}:
            return True
        cust = str(row.get("custom", "") or "").strip().lower()
        if "timeout" in cust or "przerwa" in cust:
            return True
    except (AttributeError, TypeError, ValueError):
        return False
    return False


def _is_substitution_play(row: pd.Series) -> bool:
    """Best-effort detection of substitution rows in VSM-derived plays."""
    try:
        sk = str(row.get("skill", "") or "").strip().upper()
        if sk in {"SUB", "SUBSTITUTION"}:
            return True
        code = str(row.get("code", "") or "").strip().upper()
        if "SUBSTITUTION" in code or code in {"SUB"}:
            return True
        cust = str(row.get("custom", "") or "").strip().lower()
        if "substitution" in cust or "zmiana" in cust:
            return True
    except (AttributeError, TypeError, ValueError):
        return False
    return False


def _pressure_events_with_order(plays_df: pd.DataFrame) -> pd.DataFrame:
    """Build events DF with serving/receiving + stable order inside sets.

    We rely primarily on score_home/score_away to order rallies because the sum
    typically increases by 1 every rally. If scores are missing, we fall back to
    a dense order by first appearance.
    """
    if plays_df is None or getattr(plays_df, "empty", True):
        return pd.DataFrame()

    # Base events (serving/receiving + point winner)
    try:
        ev = build_events_df_cached(_df_json_cached(plays_df))
    except (TypeError, ValueError, KeyError, pd.errors.ParserError):
        ev = build_events_df(plays_df)

    if ev is None or ev.empty:
        return pd.DataFrame()

    # Attach scores (from first play in exchange)
    base = (
        plays_df.sort_values(["exchange_id", "play_in_exchange"], kind="mergesort")
        .drop_duplicates("exchange_id")
        .loc[:, ["exchange_id", "setNumber", "score_home", "score_away"]]
        .copy()
    )

    out = ev.merge(base, on=["exchange_id", "setNumber"], how="left")

    # Build ordering key
    try:
        sh = pd.to_numeric(out.get("score_home"), errors="coerce")
        sa = pd.to_numeric(out.get("score_away"), errors="coerce")
        out["_score_sum"] = (sh.fillna(0) + sa.fillna(0)).astype(float)
        out["_score_diff"] = (sh.fillna(0) - sa.fillna(0)).astype(float).abs()
        # Within a set, _score_sum should be (almost) strictly increasing
        out = out.sort_values(["setNumber", "_score_sum", "exchange_id"], kind="mergesort")
    except (KeyError, TypeError, ValueError):
        out = out.sort_values(["setNumber", "exchange_id"], kind="mergesort")
        out["_score_sum"] = (
            out.groupby("setNumber", observed=True).cumcount().astype(float)
        )
        out["_score_diff"] = np.nan

    # Dense order index per set
    out["_ord"] = out.groupby("setNumber", observed=True).cumcount().astype(int)
    return out


def pressure_points_endgame(
    plays_df: pd.DataFrame,
    team_name: str,
    *,
    set_filter: list[int] | None = None,
    threshold: int = 20,
) -> pd.DataFrame:
    """Endgame performance (>= threshold) from a team's perspective.

    Returns rows with: segment, phase, rallies, wins, win_pct.
    segment: ALL / TIGHT (<=1)
    phase: ALL / BP / SO
    """
    if plays_df is None or getattr(plays_df, "empty", True):
        return pd.DataFrame(columns=["segment", "phase", "rallies", "wins", "win_pct"])  # noqa: E501

    d = plays_df
    if set_filter and "setNumber" in d.columns:
        d = d[d["setNumber"].isin(set_filter)].copy()
    if d.empty:
        return pd.DataFrame(columns=["segment", "phase", "rallies", "wins", "win_pct"])  # noqa: E501

    team_sym = _bpso_team_symbol(d, team_name)
    ev = _pressure_events_with_order(d)
    if ev is None or ev.empty:
        return pd.DataFrame(columns=["segment", "phase", "rallies", "wins", "win_pct"])  # noqa: E501

    # Endgame filter based on current score BEFORE rally (best effort)
    # threshold == -1 => AUTO: 20 for sets 1–4, 10 for set 5 (tiebreak)
    sh = pd.to_numeric(ev.get("score_home"), errors="coerce")
    sa = pd.to_numeric(ev.get("score_away"), errors="coerce")
    max_score = pd.concat([sh, sa], axis=1).max(axis=1)

    if int(threshold) == -1:
        thr_series = np.where(
            pd.to_numeric(ev.get("setNumber"), errors="coerce") == 5,
            10.0,
            20.0,
        )
        ev = ev[max_score >= thr_series].copy()
    else:
        ev = ev[max_score >= float(threshold)].copy()

    if ev.empty:
        return pd.DataFrame(columns=["segment", "phase", "rallies", "wins", "win_pct"])  # noqa: E501

    ev["phase"] = np.where(ev["serving_team"] == team_sym, "BP", "SO")
    ev["win"] = (ev["point"] == team_sym).astype(int)

    # Tight situations: score diff <= 1 (when score is available)
    if "_score_diff" in ev.columns:
        ev["tight"] = pd.to_numeric(ev["_score_diff"], errors="coerce").fillna(99) <= 1
    else:
        ev["tight"] = False

    rows = []

    def _agg(df_seg: pd.DataFrame, seg_label: str):
        # ALL
        rallies = int(len(df_seg))
        wins = int(df_seg["win"].sum())
        pct = round(100.0 * wins / rallies, 1) if rallies else 0.0
        rows.append({"segment": seg_label, "phase": "ALL", "rallies": rallies, "wins": wins, "win_pct": pct})
        # BP / SO
        for ph in ["BP", "SO"]:
            dd = df_seg[df_seg["phase"] == ph]
            r2 = int(len(dd))
            w2 = int(dd["win"].sum())
            p2 = round(100.0 * w2 / r2, 1) if r2 else 0.0
            rows.append({"segment": seg_label, "phase": ph, "rallies": r2, "wins": w2, "win_pct": p2})

    _agg(ev, "ALL")
    _agg(ev[ev["tight"] == True], "TIGHT")

    out = pd.DataFrame(rows)
    return out


def pressure_points_score_state_matrix(
    plays_df: pd.DataFrame,
    team_name: str,
    *,
    set_filter: list[int] | None = None,
    threshold: int = 20,
) -> pd.DataFrame:
    """Endgame score-state matrix from team perspective.

    States are computed from score BEFORE rally:
      0 (remis), +1, -1, +2 lub więcej, -2 lub mniej
    Returns rows: state, phase, rallies, wins, win_pct.
    """
    cols = ["state", "phase", "rallies", "wins", "win_pct"]
    if plays_df is None or getattr(plays_df, "empty", True):
        return pd.DataFrame(columns=cols)

    d = plays_df
    if set_filter and "setNumber" in d.columns:
        d = d[d["setNumber"].isin(set_filter)].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    team_sym = _bpso_team_symbol(d, team_name)
    ev = _pressure_events_with_order(d)
    if ev is None or ev.empty:
        return pd.DataFrame(columns=cols)

    sh = pd.to_numeric(ev.get("score_home"), errors="coerce")
    sa = pd.to_numeric(ev.get("score_away"), errors="coerce")
    max_score = pd.concat([sh, sa], axis=1).max(axis=1)

    if int(threshold) == -1:
        thr_series = np.where(
            pd.to_numeric(ev.get("setNumber"), errors="coerce") == 5,
            10.0,
            20.0,
        )
        ev = ev[max_score >= thr_series].copy()
    else:
        ev = ev[max_score >= float(threshold)].copy()
    if ev.empty:
        return pd.DataFrame(columns=cols)
    ev = ev.reset_index(drop=True)

    if "score_home" in ev.columns:
        sh2 = pd.to_numeric(ev["score_home"], errors="coerce")
    else:
        sh2 = pd.Series(np.nan, index=ev.index, dtype="float64")
    if "score_away" in ev.columns:
        sa2 = pd.to_numeric(ev["score_away"], errors="coerce")
    else:
        sa2 = pd.Series(np.nan, index=ev.index, dtype="float64")

    if team_sym == "*":
        team_score = sh2
        opp_score = sa2
    else:
        team_score = sa2
        opp_score = sh2
    lead = (
        pd.to_numeric(team_score, errors="coerce").to_numpy()
        - pd.to_numeric(opp_score, errors="coerce").to_numpy()
    )

    state_arr = np.select(
        [
            lead == 0,
            lead == 1,
            lead == -1,
            lead >= 2,
            lead <= -2,
        ],
        [
            "0 (remis)",
            "+1",
            "-1",
            "+2 lub więcej",
            "-2 lub mniej",
        ],
        default="inne",
    )
    if len(state_arr) != len(ev):
        state_arr = np.array(["inne"] * len(ev), dtype=object)
    ev["state"] = state_arr
    ev = ev[ev["state"] != "inne"].copy()
    if ev.empty:
        return pd.DataFrame(columns=cols)

    ev["phase"] = np.where(ev["serving_team"] == team_sym, "BP", "SO")
    ev["win"] = (ev["point"] == team_sym).astype(int)

    rows = []
    order = ["0 (remis)", "+1", "-1", "+2 lub więcej", "-2 lub mniej"]
    for stt in order:
        ds = ev[ev["state"] == stt]
        if ds.empty:
            rows.append({"state": stt, "phase": "ALL", "rallies": 0, "wins": 0, "win_pct": 0.0})
            rows.append({"state": stt, "phase": "BP", "rallies": 0, "wins": 0, "win_pct": 0.0})
            rows.append({"state": stt, "phase": "SO", "rallies": 0, "wins": 0, "win_pct": 0.0})
            continue

        r_all = int(len(ds))
        w_all = int(ds["win"].sum())
        rows.append(
            {
                "state": stt,
                "phase": "ALL",
                "rallies": r_all,
                "wins": w_all,
                "win_pct": round(100.0 * w_all / r_all, 1) if r_all else 0.0,
            }
        )

        for ph in ["BP", "SO"]:
            dd = ds[ds["phase"] == ph]
            r2 = int(len(dd))
            w2 = int(dd["win"].sum())
            rows.append(
                {
                    "state": stt,
                    "phase": ph,
                    "rallies": r2,
                    "wins": w2,
                    "win_pct": round(100.0 * w2 / r2, 1) if r2 else 0.0,
                }
            )

    return pd.DataFrame(rows, columns=cols)


def pressure_points_timeout_impact_curve(
    plays_df: pd.DataFrame,
    team_name: str,
    *,
    set_filter: list[int] | None = None,
    window: int = 3,
) -> pd.DataFrame:
    """Win% for action 1/2/.. after timeout, separately OUR_TO and OPP_TO."""
    cols = ["who", "step", "rallies", "wins", "win_pct"]
    if plays_df is None or getattr(plays_df, "empty", True):
        return pd.DataFrame(columns=cols)

    d = plays_df
    if set_filter and "setNumber" in d.columns:
        d = d[d["setNumber"].isin(set_filter)].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    team_sym = _bpso_team_symbol(d, team_name)
    opp_sym = "a" if team_sym == "*" else "*"

    try:
        d_sorted = d.sort_values(["setNumber", "exchange_id", "play_in_exchange"], kind="mergesort")
    except (KeyError, TypeError, ValueError):
        d_sorted = d.copy()
    tos = d_sorted[d_sorted.apply(_is_timeout_play, axis=1)].copy()
    if tos.empty:
        return pd.DataFrame(columns=cols)

    ev = _pressure_events_with_order(d)
    if ev is None or ev.empty:
        return pd.DataFrame(columns=cols)

    def _for_caller(caller_sym: str, who_label: str) -> list[dict]:
        if "team" not in tos.columns:
            return [
                {"who": who_label, "step": i, "rallies": 0, "wins": 0, "win_pct": 0.0}
                for i in range(1, int(window) + 1)
            ]

        tos_c = tos[tos["team"] == caller_sym].copy()
        if tos_c.empty:
            return [
                {"who": who_label, "step": i, "rallies": 0, "wins": 0, "win_pct": 0.0}
                for i in range(1, int(window) + 1)
            ]

        try:
            tos_base = (
                tos_c.sort_values(
                    ["setNumber", "score_home", "score_away", "exchange_id", "play_in_exchange"],
                    kind="mergesort",
                )
                .drop_duplicates(["setNumber", "exchange_id", "play_in_exchange"])
            )
        except (KeyError, TypeError, ValueError):
            tos_base = tos_c.drop_duplicates(["setNumber", "exchange_id", "play_in_exchange"])

        step_stats = {i: {"rallies": 0, "wins": 0} for i in range(1, int(window) + 1)}

        for _, r in tos_base.iterrows():
            s_no = r.get("setNumber")
            sh = pd.to_numeric(r.get("score_home"), errors="coerce")
            sa = pd.to_numeric(r.get("score_away"), errors="coerce")
            anchor_sum = float(sh + sa) if pd.notna(sh) and pd.notna(sa) else None

            ev_set = ev[ev["setNumber"] == s_no].copy()
            if ev_set.empty:
                continue

            if anchor_sum is not None and "_score_sum" in ev_set.columns:
                cand = ev_set[ev_set["_score_sum"] >= anchor_sum].copy()
            else:
                cand = ev_set.copy()

            cand = cand.sort_values(["_ord"], kind="mergesort")
            nxt = cand.head(int(window)).copy()
            if nxt.empty:
                continue

            for i, rr in enumerate(nxt.itertuples(index=False), start=1):
                step_stats[i]["rallies"] += 1
                step_stats[i]["wins"] += int(getattr(rr, "point", None) == team_sym)

        out_rows = []
        for i in range(1, int(window) + 1):
            n = int(step_stats[i]["rallies"])
            w = int(step_stats[i]["wins"])
            out_rows.append(
                {
                    "who": who_label,
                    "step": i,
                    "rallies": n,
                    "wins": w,
                    "win_pct": round(100.0 * w / n, 1) if n else 0.0,
                }
            )
        return out_rows

    rows = _for_caller(team_sym, "OUR_TO") + _for_caller(opp_sym, "OPP_TO")
    return pd.DataFrame(rows, columns=cols)


def pressure_points_after_timeouts(
    plays_df: pd.DataFrame,
    team_name: str,
    *,
    set_filter: list[int] | None = None,
    window: int = 2,
) -> pd.DataFrame:
    """Points won in the next N rallies after timeouts.

    Computes BOTH perspectives:
      - OUR_TO  : timeouts called by the selected team (team_sym)
      - OPP_TO  : timeouts called by the opponent

    Returns columns: who, timeouts, rallies_after, points_won_after, pct_after.
    If timeout rows cannot be detected in your VSM export, returns empty df.
    """
    if plays_df is None or getattr(plays_df, "empty", True):
        return pd.DataFrame(columns=["who", "timeouts", "rallies_after", "points_won_after", "pct_after"])

    d = plays_df
    if set_filter and "setNumber" in d.columns:
        d = d[d["setNumber"].isin(set_filter)].copy()
    if d.empty:
        return pd.DataFrame(columns=["who", "timeouts", "rallies_after", "points_won_after", "pct_after"])

    team_sym = _bpso_team_symbol(d, team_name)
    opp_sym = "a" if team_sym == "*" else "*"

    # timeout rows (synthetic) => _is_timeout_play must already exist in your module
    try:
        d_sorted = d.sort_values(["setNumber", "exchange_id", "play_in_exchange"], kind="mergesort")
    except (KeyError, TypeError, ValueError):
        d_sorted = d.copy()

    mask_to = d_sorted.apply(_is_timeout_play, axis=1)
    tos = d_sorted[mask_to].copy()
    if tos.empty:
        return pd.DataFrame(columns=["who", "timeouts", "rallies_after", "points_won_after", "pct_after"])

    # ordered events for “next rallies”
    ev = _pressure_events_with_order(d)
    if ev is None or ev.empty:
        return pd.DataFrame(columns=["who", "timeouts", "rallies_after", "points_won_after", "pct_after"])

    def _compute_for(caller_sym: str, who_label: str) -> dict:
        tos_c = tos
        if "team" in tos_c.columns:
            tos_c = tos_c[tos_c["team"] == caller_sym].copy()
        if tos_c.empty:
            return {"who": who_label, "timeouts": 0, "rallies_after": 0, "points_won_after": 0, "pct_after": 0.0}

        points_won = 0
        rallies_seen = 0
        timeouts_count = 0

        try:
            tos_base = (
                tos_c.sort_values(["setNumber", "score_home", "score_away", "exchange_id", "play_in_exchange"], kind="mergesort")
                .drop_duplicates(["setNumber", "exchange_id", "play_in_exchange"])
            )
        except (KeyError, TypeError, ValueError):
            tos_base = tos_c.drop_duplicates(["setNumber", "exchange_id", "play_in_exchange"])

        for _, r in tos_base.iterrows():
            s_no = r.get("setNumber")
            sh = pd.to_numeric(r.get("score_home"), errors="coerce")
            sa = pd.to_numeric(r.get("score_away"), errors="coerce")
            anchor_sum = None
            if pd.notna(sh) and pd.notna(sa):
                anchor_sum = float(sh + sa)

            ev_set = ev[ev["setNumber"] == s_no].copy()
            if ev_set.empty:
                continue

            if anchor_sum is not None and "_score_sum" in ev_set.columns:
                cand = ev_set[ev_set["_score_sum"] >= anchor_sum].copy()
            else:
                cand = ev_set.copy()

            cand = cand.sort_values(["_ord"], kind="mergesort")
            nxt = cand.head(int(window)).copy()
            if nxt.empty:
                continue

            timeouts_count += 1
            rallies_seen += int(len(nxt))
            points_won += int((nxt["point"] == team_sym).sum())

        pct = round(100.0 * points_won / rallies_seen, 1) if rallies_seen else 0.0
        return {
            "who": who_label,
            "timeouts": int(timeouts_count),
            "rallies_after": int(rallies_seen),
            "points_won_after": int(points_won),
            "pct_after": float(pct),
        }

    rows = [
        _compute_for(team_sym, "OUR_TO"),
        _compute_for(opp_sym, "OPP_TO"),
    ]
    return pd.DataFrame(rows)

@st.cache_data(show_spinner=False, ttl=10)
def pressure_points_endgame_cached(df_json: str, team_name: str, set_filter_key: tuple[int, ...] | None, threshold: int):
    df_in = pd.read_json(StringIO(df_json), orient="split")
    sf = list(set_filter_key) if set_filter_key else None
    return pressure_points_endgame(df_in, team_name, set_filter=sf, threshold=threshold)


@st.cache_data(show_spinner=False, ttl=10)
def pressure_points_score_state_matrix_cached(
    df_json: str,
    team_name: str,
    set_filter_key: tuple[int, ...] | None,
    threshold: int,
):
    df_in = pd.read_json(StringIO(df_json), orient="split")
    sf = list(set_filter_key) if set_filter_key else None
    return pressure_points_score_state_matrix(df_in, team_name, set_filter=sf, threshold=threshold)



@st.cache_data(show_spinner=False, ttl=10)
def pressure_points_after_timeouts_cached(df_json: str, team_name: str, set_filter_key: tuple[int, ...] | None, window: int):
    df_in = pd.read_json(StringIO(df_json), orient="split")
    sf = list(set_filter_key) if set_filter_key else None
    return pressure_points_after_timeouts(df_in, team_name, set_filter=sf, window=window)


@st.cache_data(show_spinner=False, ttl=10)
def pressure_points_timeout_impact_curve_cached(
    df_json: str,
    team_name: str,
    set_filter_key: tuple[int, ...] | None,
    window: int,
):
    df_in = pd.read_json(StringIO(df_json), orient="split")
    sf = list(set_filter_key) if set_filter_key else None
    return pressure_points_timeout_impact_curve(df_in, team_name, set_filter=sf, window=window)


# --- Cached wrapper for timeout sequences ---
@st.cache_data(show_spinner=False, ttl=10)
def pressure_points_timeout_sequences_cached(df_json: str, team_name: str, set_filter_key: tuple[int, ...] | None, window: int):
    df_in = pd.read_json(StringIO(df_json), orient="split")
    sf = list(set_filter_key) if set_filter_key else None
    return pressure_points_timeout_sequences(df_in, team_name, set_filter=sf, window=window)

def _pp_rally_end_icon(last_skill: str, last_effect: str, last_team: str, team_sym: str) -> str:
    sk = str(last_skill or "").upper()
    ef = str(last_effect or "")
    lt = str(last_team or "")

    if lt == team_sym and sk == "A" and ef == "#":
        return "⚡"
    if lt == team_sym and sk == "B" and ef == "#":
        return "🧱"
    if lt == team_sym and sk == "S" and ef in {"#", "A"}:
        return "🎯"

    if lt != team_sym and sk == "S" and ef in {"#", "A"}:
        return "🎯"
    if lt != team_sym and sk == "B" and ef == "#":
        return "🧱"

    if lt == team_sym and sk == "S" and ef == "=":
        return "🎾"
    if lt == team_sym and sk == "A" and ef == "=":
        return "💥"
    if lt == team_sym and sk == "R" and ef == "=":
        return "🧤"
    if lt == team_sym and sk == "B" and ef == "/":
        return "🕸️"

    if lt != team_sym and ef == "=":
        return "🎁"

    return "✅" if lt == team_sym else "❌"


def pressure_points_timeout_sequences(
    plays_df: pd.DataFrame,
    team_name: str,
    *,
    set_filter: list[int] | None = None,
    window: int = 2,
) -> pd.DataFrame:
    if plays_df is None or getattr(plays_df, "empty", True):
        return pd.DataFrame(columns=["setNumber", "caller", "score_home", "score_away", "seq", "points_won"])

    d = plays_df
    if set_filter and "setNumber" in d.columns:
        d = d[d["setNumber"].isin(set_filter)].copy()
    if d.empty:
        return pd.DataFrame(columns=["setNumber", "caller", "score_home", "score_away", "seq", "points_won"])

    team_sym = _bpso_team_symbol(d, team_name)
    opp_sym = "a" if team_sym == "*" else "*"

    try:
        d_sorted = d.sort_values(["setNumber", "exchange_id", "play_in_exchange"], kind="mergesort")
    except (KeyError, TypeError, ValueError):
        d_sorted = d.copy()

    tos = d_sorted[d_sorted.apply(_is_timeout_play, axis=1)].copy()
    if tos.empty:
        return pd.DataFrame(columns=["setNumber", "caller", "score_home", "score_away", "seq", "points_won"])

    ev = _pressure_events_with_order(d)
    if ev is None or ev.empty:
        return pd.DataFrame(columns=["setNumber", "caller", "score_home", "score_away", "seq", "points_won"])

    # last play per exchange
    d_sorted2 = d.sort_values(["exchange_id", "play_in_exchange"], kind="mergesort")
    last = d_sorted2.groupby("exchange_id", observed=True).tail(1)
    last = last[["exchange_id", "team", "skill", "effect"]].rename(
        columns={"team": "last_team", "skill": "last_skill", "effect": "last_effect"}
    )

    evx = ev.merge(last, on="exchange_id", how="left")

    rows = []
    tos_base = (
        tos.sort_values(["setNumber", "score_home", "score_away", "exchange_id", "play_in_exchange"], kind="mergesort")
        .drop_duplicates(["setNumber", "exchange_id", "play_in_exchange"])
    )

    for _, r in tos_base.iterrows():
        caller_sym = r.get("team")
        caller = "OUR_TO" if caller_sym == team_sym else ("OPP_TO" if caller_sym == opp_sym else "TO")

        s_no = r.get("setNumber")
        sh = r.get("score_home")
        sa = r.get("score_away")

        anchor_sum = None
        shn = pd.to_numeric(sh, errors="coerce")
        san = pd.to_numeric(sa, errors="coerce")
        if pd.notna(shn) and pd.notna(san):
            anchor_sum = float(shn + san)

        ev_set = evx[evx["setNumber"] == s_no].copy()
        if ev_set.empty:
            continue

        if anchor_sum is not None and "_score_sum" in ev_set.columns:
            cand = ev_set[ev_set["_score_sum"] >= anchor_sum].copy()
        else:
            cand = ev_set.copy()

        cand = cand.sort_values(["_ord"], kind="mergesort")
        nxt = cand.head(int(window)).copy()
        if nxt.empty:
            continue

        icons = []
        pts = 0
        for _, rr in nxt.iterrows():
            icons.append(_pp_rally_end_icon(rr.get("last_skill"), rr.get("last_effect"), rr.get("last_team"), team_sym))
            pts += int(rr.get("point") == team_sym)

        rows.append(
            {
                "setNumber": int(s_no) if pd.notna(s_no) else None,
                "caller": caller,
                "score_home": sh,
                "score_away": sa,
                "seq": " ".join([str(x) for x in icons]),
                "points_won": int(pts),
            }
        )

    return pd.DataFrame(rows)

def render_pressure_points_panel(
    plays_df: pd.DataFrame,
    team_list: list[str],
    *,
    set_filter: list[int] | None = None,
    threshold: int = 20,
    window: int = 2,
) -> None:
    """UI: Pressure points – endgame (>=threshold) + points after timeout."""
    if not team_list:
        st.info("Brak danych do Pressure points.")
        return
    if not _panel_data_ready(
        plays_df,
        "Pressure points",
        required_cols=["setNumber", "exchange_id", "play_in_exchange"],
    ):
        return

    st.markdown("### 🧨 Pressure points")

    # Controls
    cA, cB, cC = st.columns([1, 1, 1])
    with cA:
        auto_thr = st.toggle(
            "Auto próg (20/10)",
            value=True,
            help="Sety 1–4: 20 • Tie-break (set 5): 10",
            key="pp_auto_thr",
        )
        if auto_thr:
            threshold = -1
        else:
            threshold = int(st.number_input("Próg końcówki", min_value=10, max_value=29, value=20, step=1, key="pp_thr"))

    with cB:
        window = int(st.number_input("Ile akcji po czasie", min_value=1, max_value=4, value=int(window), step=1, key="pp_win"))

    with cC:
        show_seq = st.toggle("Pokaż sekwencje", value=True, help="Ikonki z kolejnych akcji po czasie", key="pp_seq")

    thr_note = "AUTO (20/10 w TB)" if int(threshold) == -1 else f"≥ {int(threshold)}"
    st.caption(
        f"Końcówki: akcje gdy wynik {thr_note} (pre-score) • Po przerwie: kolejne {window} akcje po czasie (best-effort wykrycie)."
    )

    _json = _df_json_cached(plays_df)
    _sf_key = tuple(set_filter) if set_filter else None

    for t in team_list:
        st.markdown(f"#### {t}")

        # Endgame summary
        try:
            eg = pressure_points_endgame_cached(_json, t, _sf_key, threshold)
        except (TypeError, ValueError, KeyError, pd.errors.ParserError):
            eg = pressure_points_endgame(plays_df, t, set_filter=set_filter, threshold=threshold)

        if eg is None or eg.empty:
            st.caption("Brak akcji w końcówkach dla wybranego progu.")
        else:
            seg_all = eg[eg["segment"] == "ALL"].set_index("phase")
            m1, m2, m3, m4 = st.columns(4)
            try:
                m1.metric("Końcówka: Win%", f"{float(seg_all.loc['ALL','win_pct']):.1f}%")
                m2.metric("Końcówka: BP Win%", f"{float(seg_all.loc['BP','win_pct']):.1f}%")
                m3.metric("Końcówka: SO Win%", f"{float(seg_all.loc['SO','win_pct']):.1f}%")
                m4.metric("Rallye końcówki", f"{int(seg_all.loc['ALL','rallies'])}")
            except (KeyError, TypeError, ValueError, IndexError):
                pass

            tight = eg[eg["segment"] == "TIGHT"].set_index("phase")
            if not tight.empty:
                cT1, cT2 = st.columns([1, 2])
                with cT1:
                    try:
                        st.metric("Tight (≤1): Win%", f"{float(tight.loc['ALL','win_pct']):.1f}%")
                    except (KeyError, TypeError, ValueError, IndexError):
                        st.metric("Tight (≤1): Win%", "—")
                with cT2:
                    show_compact_df(
                        eg,
                        height=190,
                        float_cols=["win_pct"],
                        precision=1,
                        rename_map={
                            "segment": "Segment",
                            "phase": "Faza",
                            "rallies": "Akcje",
                            "wins": "Pkt",
                            "win_pct": "Win%",
                        },
                        gradient_map=gradient_theme(green=["win_pct"]),
                    )
            else:
                show_compact_df(
                    eg,
                    height=170,
                    float_cols=["win_pct"],
                    precision=1,
                    rename_map={
                        "segment": "Segment",
                        "phase": "Faza",
                        "rallies": "Akcje",
                        "wins": "Pkt",
                        "win_pct": "Win%",
                    },
                    gradient_map=gradient_theme(green=["win_pct"]),
                )

            # Score-state matrix: wejście w końcówkę (remis/+1/-1/+2/-2)
            try:
                ss = pressure_points_score_state_matrix_cached(_json, t, _sf_key, threshold)
            except (TypeError, ValueError, KeyError, pd.errors.ParserError):
                ss = pressure_points_score_state_matrix(plays_df, t, set_filter=set_filter, threshold=threshold)

            if ss is None or ss.empty:
                st.caption("Score-state matrix: brak danych o stanie wejścia w końcówkę.")
            else:
                st.markdown("**Score-state matrix (stan wejścia końcówki)**")
                show_compact_df(
                    ss,
                    height=230,
                    int_cols=["rallies", "wins"],
                    float_cols=["win_pct"],
                    precision=1,
                    rename_map={
                        "state": "Stan",
                        "phase": "Faza",
                        "rallies": "Akcje",
                        "wins": "Pkt",
                        "win_pct": "Win%",
                    },
                    gradient_map=gradient_theme(green=["win_pct"]),
                )

        # After timeout (OUR_TO vs OPP_TO)
        try:
            to = pressure_points_after_timeouts_cached(_json, t, _sf_key, window)
        except (TypeError, ValueError, KeyError, pd.errors.ParserError):
            to = pressure_points_after_timeouts(plays_df, t, set_filter=set_filter, window=window)

        if to is None or to.empty:
            st.caption("Po przerwie: brak danych (timeout nie wykryty w eksporcie VSM).")
        else:
            to2 = to.copy()
            if "who" not in to2.columns:
                to2["who"] = "OUR_TO"
            to2 = to2.set_index("who", drop=False)

            def _row(who: str) -> dict:
                if who in to2.index:
                    return to2.loc[who].to_dict()
                return {"timeouts": 0, "rallies_after": 0, "points_won_after": 0, "pct_after": 0.0}

            r_our = _row("OUR_TO")
            r_opp = _row("OPP_TO")

            st.markdown("**Po przerwie**")
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Nasze TO: czasy", f"{int(r_our.get('timeouts',0))}")
            c2.metric("Nasze TO: Win%", f"{float(r_our.get('pct_after',0.0)):.1f}%")
            c3.metric("TO rywala: czasy", f"{int(r_opp.get('timeouts',0))}")
            c4.metric("TO rywala: Win%", f"{float(r_opp.get('pct_after',0.0)):.1f}%")

            # Timeout Impact Curve: akcja 1/2/3... po czasie
            try:
                tic = pressure_points_timeout_impact_curve_cached(_json, t, _sf_key, window)
            except (TypeError, ValueError, KeyError, pd.errors.ParserError):
                tic = pressure_points_timeout_impact_curve(plays_df, t, set_filter=set_filter, window=window)

            if tic is not None and not tic.empty:
                st.markdown("**Timeout Impact Curve (akcja 1/2/3… po czasie)**")
                tic2 = tic.copy()
                who_map = {"OUR_TO": "Nasza przerwa", "OPP_TO": "Przerwa rywala"}
                tic2["Kto"] = tic2["who"].map(lambda x: who_map.get(str(x), str(x)))

                chart = (
                    alt.Chart(tic2)
                    .mark_line(point=True, strokeWidth=2.3)
                    .encode(
                        x=alt.X("step:O", title="Akcja po TO"),
                        y=alt.Y("win_pct:Q", title="Win%", scale=alt.Scale(domain=[0, 100])),
                        color=alt.Color(
                            "Kto:N",
                            scale=alt.Scale(
                                domain=["Nasza przerwa", "Przerwa rywala"],
                                range=["#2563eb", "#ef4444"],
                            ),
                        ),
                        tooltip=[
                            alt.Tooltip("Kto:N", title="Kto"),
                            alt.Tooltip("step:O", title="Akcja"),
                            alt.Tooltip("rallies:Q", title="Akcje"),
                            alt.Tooltip("wins:Q", title="Pkt"),
                            alt.Tooltip("win_pct:Q", title="Win%"),
                        ],
                    )
                    .properties(height=180)
                    .configure_axis(grid=True, gridOpacity=0.18)
                )
                st.altair_chart(chart, width="stretch")

                show_compact_df(
                    tic2[["Kto", "step", "rallies", "wins", "win_pct"]].copy(),
                    height=210,
                    int_cols=["step", "rallies", "wins"],
                    float_cols=["win_pct"],
                    precision=1,
                    rename_map={
                        "step": "Akcja",
                        "rallies": "Akcje",
                        "wins": "Pkt",
                        "win_pct": "Win%",
                    },
                    gradient_map=gradient_theme(green=["win_pct"]),
                )

            if show_seq:
                try:
                    seq = pressure_points_timeout_sequences_cached(_json, t, _sf_key, window)
                except (TypeError, ValueError, KeyError, pd.errors.ParserError):
                    seq = pressure_points_timeout_sequences(plays_df, t, set_filter=set_filter, window=window)

                if seq is not None and not seq.empty:
                    with st.expander("Sekwencje po przerwach (ikonki)", expanded=False):
                        seq2 = seq.copy()
                        caller_map = {"OUR_TO": "Nasza przerwa", "OPP_TO": "Przerwa rywala", "TO": "Przerwa"}
                        seq2["caller"] = seq2["caller"].map(lambda x: caller_map.get(str(x), str(x)))
                        show_compact_df(
                            seq2,
                            height=240,
                            rename_map={
                                "setNumber": "Set",
                                "caller": "Kto",
                                "score_home": "H",
                                "score_away": "A",
                                "seq": f"Nast. {int(window)} akcje",
                                "points_won": "Pkt",
                            },
                        )

        st.divider()


def timeout_assistant_snapshot(
    plays_df: pd.DataFrame,
    team_name: str,
    *,
    set_filter: list[int] | None = None,
    window: int = 3,
) -> pd.DataFrame:
    """Per-timeout snapshot for bench decisions (OUR_TO / OPP_TO)."""
    cols = [
        "setNumber",
        "caller",
        "score_home",
        "score_away",
        "score_txt",
        "anchor_sum",
        "rallies_after",
        "points_won_after",
        "pct_after",
        "first_point_win",
        "first_phase",
        "clutch",
    ]
    if plays_df is None or getattr(plays_df, "empty", True):
        return pd.DataFrame(columns=cols)

    d = plays_df
    if set_filter and "setNumber" in d.columns:
        d = d[d["setNumber"].isin(set_filter)].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    team_sym = _bpso_team_symbol(d, team_name)
    opp_sym = "a" if team_sym == "*" else "*"

    try:
        d_sorted = d.sort_values(
            ["setNumber", "exchange_id", "play_in_exchange"], kind="mergesort"
        )
    except (KeyError, TypeError, ValueError):
        d_sorted = d.copy()

    tos = d_sorted[d_sorted.apply(_is_timeout_play, axis=1)].copy()
    if tos.empty:
        return pd.DataFrame(columns=cols)

    if "team" in tos.columns:
        tos = tos[tos["team"].astype(str).isin({str(team_sym), str(opp_sym)})].copy()
    if tos.empty:
        return pd.DataFrame(columns=cols)

    ev = _pressure_events_with_order(d)
    if ev is None or ev.empty:
        return pd.DataFrame(columns=cols)

    try:
        tos_base = (
            tos.sort_values(
                ["setNumber", "score_home", "score_away", "exchange_id", "play_in_exchange"],
                kind="mergesort",
            )
            .drop_duplicates(["setNumber", "exchange_id", "play_in_exchange"])
        )
    except (KeyError, TypeError, ValueError):
        tos_base = tos.drop_duplicates(["setNumber", "exchange_id", "play_in_exchange"])

    rows: list[dict] = []
    for _, r in tos_base.iterrows():
        s_no = r.get("setNumber")
        sh = pd.to_numeric(r.get("score_home"), errors="coerce")
        sa = pd.to_numeric(r.get("score_away"), errors="coerce")
        anchor_sum = float(sh + sa) if pd.notna(sh) and pd.notna(sa) else None

        ev_set = ev[ev["setNumber"] == s_no].copy()
        if ev_set.empty:
            continue

        if anchor_sum is not None and "_score_sum" in ev_set.columns:
            cand = ev_set[ev_set["_score_sum"] >= anchor_sum].copy()
        else:
            cand = ev_set.copy()

        nxt = cand.sort_values(["_ord"], kind="mergesort").head(int(max(1, window))).copy()
        if nxt.empty:
            continue

        caller_sym = str(r.get("team", ""))
        caller = "OUR_TO" if caller_sym == str(team_sym) else "OPP_TO"

        won = int((nxt["point"] == team_sym).sum())
        rallies = int(len(nxt))
        pct = round(100.0 * won / rallies, 1) if rallies else 0.0

        first = nxt.iloc[0]
        first_win = int(first.get("point") == team_sym)
        first_phase = (
            "BP"
            if str(first.get("serving_team")) == str(team_sym)
            else ("SO" if str(first.get("receiving_team")) == str(team_sym) else "—")
        )

        set_i = _scalar_int(s_no, default=0)
        clutch_thr = 10 if set_i == 5 else 20
        clutch = bool(pd.notna(sh) and pd.notna(sa) and max(float(sh), float(sa)) >= float(clutch_thr))

        rows.append(
            {
                "setNumber": set_i if set_i else s_no,
                "caller": caller,
                "score_home": sh if pd.notna(sh) else pd.NA,
                "score_away": sa if pd.notna(sa) else pd.NA,
                "score_txt": f"{int(sh)}:{int(sa)}" if pd.notna(sh) and pd.notna(sa) else "—:—",
                "anchor_sum": anchor_sum if anchor_sum is not None else np.nan,
                "rallies_after": rallies,
                "points_won_after": won,
                "pct_after": pct,
                "first_point_win": first_win,
                "first_phase": first_phase,
                "clutch": clutch,
            }
        )

    out = pd.DataFrame(rows, columns=cols)
    if out.empty:
        return out

    try:
        out = out.sort_values(["setNumber", "anchor_sum", "caller"], kind="mergesort")
    except (KeyError, TypeError, ValueError):
        pass
    return out


@st.cache_data(show_spinner=False, ttl=10)
def timeout_assistant_snapshot_cached(
    df_json: str,
    team_name: str,
    set_filter_key: tuple[int, ...] | None,
    window: int,
):
    df_in = pd.read_json(StringIO(df_json), orient="split")
    sf = list(set_filter_key) if set_filter_key else None
    return timeout_assistant_snapshot(df_in, team_name, set_filter=sf, window=window)


def render_timeout_assistant(
    plays_df: pd.DataFrame,
    team_list: list[str],
    *,
    set_filter: list[int] | None = None,
    window_default: int = 3,
) -> None:
    """Bench-oriented timeout assistant with short tactical recommendations."""
    if not team_list:
        st.info("Timeout Assistant: brak danych.")
        return
    if not _panel_data_ready(
        plays_df,
        "Timeout Assistant",
        required_cols=["setNumber", "exchange_id", "play_in_exchange"],
    ):
        return

    st.markdown("### ⏱️ Timeout Assistant")
    st.caption("Ocena reakcji po przerwach: pierwsza akcja + mini-seria po czasie.")

    default_idx = team_list.index(ALURON_NAME) if ALURON_NAME in team_list else 0
    c1, c2 = st.columns([1.2, 1.0])
    with c1:
        team_pick = st.selectbox(
            "Zespół (assistant)",
            team_list,
            index=default_idx,
            key="timeout_assistant_team_pick",
        )
    with c2:
        window = int(
            st.number_input(
                "Akcje po TO",
                min_value=1,
                max_value=4,
                value=int(max(1, window_default)),
                step=1,
                key="timeout_assistant_window",
            )
        )

    _json = _df_json_cached(plays_df)
    _sf_key = tuple(set_filter) if set_filter else None

    try:
        snap = timeout_assistant_snapshot_cached(_json, team_pick, _sf_key, window)
    except (TypeError, ValueError, KeyError, pd.errors.ParserError):
        snap = timeout_assistant_snapshot(
            plays_df, team_pick, set_filter=set_filter, window=window
        )

    if snap is None or snap.empty:
        st.info("Timeout Assistant: brak wykrytych timeoutów w wybranym zakresie.")
        return
    if not _panel_data_ready(
        snap,
        "Timeout Assistant",
        required_cols=["caller", "pct_after", "first_point_win", "anchor_sum"],
        empty_msg="brak wykrytych timeoutów w wybranym zakresie.",
    ):
        return

    snap = snap.copy()

    def _agg(caller: str) -> dict:
        d = snap[snap["caller"].astype(str) == caller].copy()
        if d.empty:
            return {
                "timeouts": 0,
                "first_win_pct": 0.0,
                "pct_after_avg": 0.0,
                "clutch_n": 0,
                "clutch_pct": 0.0,
            }
        clutch_d = d[d["clutch"] == True].copy()
        return {
            "timeouts": int(len(d)),
            "first_win_pct": float(round(100.0 * d["first_point_win"].mean(), 1)),
            "pct_after_avg": float(round(pd.to_numeric(d["pct_after"], errors="coerce").fillna(0).mean(), 1)),
            "clutch_n": int(len(clutch_d)),
            "clutch_pct": float(
                round(pd.to_numeric(clutch_d["pct_after"], errors="coerce").fillna(0).mean(), 1)
            )
            if not clutch_d.empty
            else 0.0,
        }

    our = _agg("OUR_TO")
    opp = _agg("OPP_TO")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Nasze TO: 1. akcja", f"{our['first_win_pct']:.1f}%", f"n={our['timeouts']}")
    m2.metric(f"Nasze TO: Win% po {window}", f"{our['pct_after_avg']:.1f}%")
    m3.metric("TO rywala: 1. akcja", f"{opp['first_win_pct']:.1f}%", f"n={opp['timeouts']}")
    m4.metric(f"TO rywala: Win% po {window}", f"{opp['pct_after_avg']:.1f}%")

    try:
        last = snap.sort_values(["setNumber", "anchor_sum"], kind="mergesort").tail(1).iloc[0]
        caller_txt = "nasz timeout" if str(last.get("caller")) == "OUR_TO" else "timeout rywala"
        last_set_i = _scalar_int(last.get("setNumber"), default=0)
        rallies_after = _scalar_int(last.get("rallies_after"), default=0)
        points_won_after = _scalar_int(last.get("points_won_after"), default=0)
        pct_after = _scalar_float(last.get("pct_after"), default=0.0)
        st.caption(
            f"Ostatni timeout: set {last_set_i} • "
            f"wynik {last.get('score_txt', '—')} • {caller_txt} • "
            f"po {rallies_after} akcjach: "
            f"{points_won_after}/{rallies_after} "
            f"({pct_after:.1f}%)."
        )
    except (KeyError, TypeError, ValueError, IndexError):
        pass

    recs: list[str] = []
    if our["timeouts"] >= 2 and our["first_win_pct"] < 45:
        recs.append("Po naszych TO przegrywamy 1. akcję zbyt często – przygotuj gotowy schemat na pierwszą piłkę po przerwie.")
    if our["timeouts"] >= 2 and our["pct_after_avg"] < 50:
        recs.append(f"Po naszych TO mamy <50% w oknie {window} akcji – rozważ prostszy plan ryzyka (serwis/kierunek ataku).")
    if opp["timeouts"] >= 2 and opp["first_win_pct"] < 45:
        recs.append("Po TO rywala często oddajemy pierwszy punkt – ustaw priorytet na stabilny side-out zaraz po wznowieniu.")
    if opp["timeouts"] >= 2 and opp["pct_after_avg"] >= 55:
        recs.append("Dobra reakcja na TO rywala – utrzymaj obecny pattern, nie dokładaj zbędnych zmian.")

    if our["clutch_n"] >= 1:
        recs.append(
            f"Końcówki po naszych TO (n={our['clutch_n']}): {our['clutch_pct']:.1f}% – "
            "to traktuj jako główny wskaźnik skuteczności przerwy pod presją."
        )

    if not recs:
        recs.append("Brak silnego sygnału z timeoutów – próbka jest mała lub wyrównana.")

    st.markdown("**Sugestie ławki**")
    for i, txt in enumerate(recs[:3], start=1):
        st.markdown(f"{i}. {txt}")

    with st.expander("Szczegóły timeoutów", expanded=False):
        view = snap.copy()
        view["Kto"] = view["caller"].map(
            {"OUR_TO": "Nasza przerwa", "OPP_TO": "Przerwa rywala"}
        ).fillna(view["caller"].astype(str))
        view["1. akcja"] = np.where(
            pd.to_numeric(view["first_point_win"], errors="coerce").fillna(0).astype(int)
            == 1,
            "✅",
            "❌",
        )
        view["Clutch"] = np.where(view["clutch"].astype(bool), "TAK", "")
        show_compact_df(
            view[
                [
                    "setNumber",
                    "Kto",
                    "score_txt",
                    "first_phase",
                    "1. akcja",
                    "points_won_after",
                    "rallies_after",
                    "pct_after",
                    "Clutch",
                ]
            ].rename(
                columns={
                    "setNumber": "Set",
                    "score_txt": "Wynik TO",
                    "first_phase": "Faza 1. akcji",
                    "points_won_after": "Pkt po TO",
                    "rallies_after": "Akcje po TO",
                    "pct_after": f"Win% po {int(window)}",
                }
            ),
            int_cols=["Pkt po TO", "Akcje po TO"],
            percent_cols=[f"Win% po {int(window)}"],
            precision=1,
            height=260,
            gradient_map=gradient_theme(green=[f"Win% po {int(window)}"]),
        )


def substitution_assistant_snapshot(
    plays_df: pd.DataFrame,
    team_name: str,
    *,
    set_filter: list[int] | None = None,
    window: int = 3,
) -> pd.DataFrame:
    """Per-substitution impact snapshot (OUR_SUB / OPP_SUB)."""
    cols = [
        "setNumber",
        "caller",
        "score_home",
        "score_away",
        "score_txt",
        "anchor_sum",
        "player_in_name",
        "player_out_name",
        "rallies_after",
        "points_won_after",
        "pct_after",
        "first_point_win",
        "first_phase",
        "clutch",
    ]
    if plays_df is None or getattr(plays_df, "empty", True):
        return pd.DataFrame(columns=cols)

    d = plays_df
    if set_filter and "setNumber" in d.columns:
        d = d[d["setNumber"].isin(set_filter)].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    team_sym = _bpso_team_symbol(d, team_name)
    opp_sym = "a" if team_sym == "*" else "*"

    try:
        d_sorted = d.sort_values(
            ["setNumber", "exchange_id", "play_in_exchange"], kind="mergesort"
        )
    except (KeyError, TypeError, ValueError):
        d_sorted = d.copy()

    subs = d_sorted[d_sorted.apply(_is_substitution_play, axis=1)].copy()
    if subs.empty:
        return pd.DataFrame(columns=cols)

    if "team" in subs.columns:
        subs = subs[subs["team"].astype(str).isin({str(team_sym), str(opp_sym)})].copy()
    if subs.empty:
        return pd.DataFrame(columns=cols)

    ev = _pressure_events_with_order(d)
    if ev is None or ev.empty:
        return pd.DataFrame(columns=cols)

    try:
        subs_base = (
            subs.sort_values(
                ["setNumber", "score_home", "score_away", "exchange_id", "play_in_exchange"],
                kind="mergesort",
            )
            .drop_duplicates(
                ["setNumber", "exchange_id", "play_in_exchange", "team", "player_in", "player_out"]
            )
        )
    except (KeyError, TypeError, ValueError):
        subs_base = subs.drop_duplicates(["setNumber", "exchange_id", "play_in_exchange"])

    rows: list[dict] = []
    for _, r in subs_base.iterrows():
        s_no = r.get("setNumber")
        sh = pd.to_numeric(r.get("score_home"), errors="coerce")
        sa = pd.to_numeric(r.get("score_away"), errors="coerce")
        anchor_sum = float(sh + sa) if pd.notna(sh) and pd.notna(sa) else None

        ev_set = ev[ev["setNumber"] == s_no].copy()
        if ev_set.empty:
            continue

        if anchor_sum is not None and "_score_sum" in ev_set.columns:
            cand = ev_set[ev_set["_score_sum"] >= anchor_sum].copy()
        else:
            cand = ev_set.copy()

        nxt = cand.sort_values(["_ord"], kind="mergesort").head(int(max(1, window))).copy()
        if nxt.empty:
            continue

        caller_sym = str(r.get("team", ""))
        caller = "OUR_SUB" if caller_sym == str(team_sym) else "OPP_SUB"

        won = int((nxt["point"] == team_sym).sum())
        rallies = int(len(nxt))
        pct = round(100.0 * won / rallies, 1) if rallies else 0.0

        first = nxt.iloc[0]
        first_win = int(first.get("point") == team_sym)
        first_phase = (
            "BP"
            if str(first.get("serving_team")) == str(team_sym)
            else ("SO" if str(first.get("receiving_team")) == str(team_sym) else "—")
        )

        p_in_name = str(r.get("player_in_name") or r.get("player_in") or "—")
        p_out_name = str(r.get("player_out_name") or r.get("player_out") or "—")

        set_i = _scalar_int(s_no, default=0)
        clutch_thr = 10 if set_i == 5 else 20
        clutch = bool(pd.notna(sh) and pd.notna(sa) and max(float(sh), float(sa)) >= float(clutch_thr))

        rows.append(
            {
                "setNumber": set_i if set_i else s_no,
                "caller": caller,
                "score_home": sh if pd.notna(sh) else pd.NA,
                "score_away": sa if pd.notna(sa) else pd.NA,
                "score_txt": f"{int(sh)}:{int(sa)}" if pd.notna(sh) and pd.notna(sa) else "—:—",
                "anchor_sum": anchor_sum if anchor_sum is not None else np.nan,
                "player_in_name": p_in_name,
                "player_out_name": p_out_name,
                "rallies_after": rallies,
                "points_won_after": won,
                "pct_after": pct,
                "first_point_win": first_win,
                "first_phase": first_phase,
                "clutch": clutch,
            }
        )

    out = pd.DataFrame(rows, columns=cols)
    if out.empty:
        return out

    try:
        out = out.sort_values(["setNumber", "anchor_sum", "caller"], kind="mergesort")
    except (KeyError, TypeError, ValueError):
        pass
    return out


@st.cache_data(show_spinner=False, ttl=10)
def substitution_assistant_snapshot_cached(
    df_json: str,
    team_name: str,
    set_filter_key: tuple[int, ...] | None,
    window: int,
):
    df_in = pd.read_json(StringIO(df_json), orient="split")
    sf = list(set_filter_key) if set_filter_key else None
    return substitution_assistant_snapshot(df_in, team_name, set_filter=sf, window=window)


def render_substitution_assistant(
    plays_df: pd.DataFrame,
    team_list: list[str],
    *,
    set_filter: list[int] | None = None,
    window_default: int = 3,
) -> None:
    """Bench assistant for substitution impact."""
    if not team_list:
        st.info("Substitution Assistant: brak danych.")
        return
    if not _panel_data_ready(
        plays_df,
        "Substitution Assistant",
        required_cols=["setNumber", "exchange_id", "play_in_exchange"],
    ):
        return

    st.markdown("### 🔁 Substitution Assistant")
    st.caption("Ocena wpływu zmian: pierwsza akcja i mini-seria po zmianie.")

    default_idx = team_list.index(ALURON_NAME) if ALURON_NAME in team_list else 0
    c1, c2 = st.columns([1.2, 1.0])
    with c1:
        team_pick = st.selectbox(
            "Zespół (sub assistant)",
            team_list,
            index=default_idx,
            key="sub_assistant_team_pick",
        )
    with c2:
        window = int(
            st.number_input(
                "Akcje po zmianie",
                min_value=1,
                max_value=4,
                value=int(max(1, window_default)),
                step=1,
                key="sub_assistant_window",
            )
        )

    _json = _df_json_cached(plays_df)
    _sf_key = tuple(set_filter) if set_filter else None

    try:
        snap = substitution_assistant_snapshot_cached(_json, team_pick, _sf_key, window)
    except (TypeError, ValueError, KeyError, pd.errors.ParserError):
        snap = substitution_assistant_snapshot(
            plays_df, team_pick, set_filter=set_filter, window=window
        )

    if snap is None or snap.empty:
        st.info("Substitution Assistant: brak wykrytych zmian w wybranym zakresie.")
        return
    if not _panel_data_ready(
        snap,
        "Substitution Assistant",
        required_cols=["caller", "pct_after", "first_point_win", "anchor_sum"],
        empty_msg="brak wykrytych zmian w wybranym zakresie.",
    ):
        return

    snap = snap.copy()

    def _agg(caller: str) -> dict:
        d = snap[snap["caller"].astype(str) == caller].copy()
        if d.empty:
            return {"subs": 0, "first_win_pct": 0.0, "pct_after_avg": 0.0}
        return {
            "subs": int(len(d)),
            "first_win_pct": float(round(100.0 * d["first_point_win"].mean(), 1)),
            "pct_after_avg": float(round(pd.to_numeric(d["pct_after"], errors="coerce").fillna(0).mean(), 1)),
        }

    our = _agg("OUR_SUB")
    opp = _agg("OPP_SUB")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Nasze zmiany: 1. akcja", f"{our['first_win_pct']:.1f}%", f"n={our['subs']}")
    m2.metric(f"Nasze zmiany: Win% po {window}", f"{our['pct_after_avg']:.1f}%")
    m3.metric("Zmiany rywala: 1. akcja", f"{opp['first_win_pct']:.1f}%", f"n={opp['subs']}")
    m4.metric(f"Zmiany rywala: Win% po {window}", f"{opp['pct_after_avg']:.1f}%")

    our_pairs = snap[snap["caller"] == "OUR_SUB"].copy()
    if not our_pairs.empty:
        our_pairs["pair"] = (
            our_pairs["player_out_name"].astype(str) + " → " + our_pairs["player_in_name"].astype(str)
        )
        top_pairs = (
            our_pairs.groupby("pair", observed=True)["pct_after"]
            .agg(["count", "mean"])
            .reset_index()
            .sort_values(["mean", "count"], ascending=[False, False], kind="mergesort")
        )
        if not top_pairs.empty:
            st.caption(
                f"Najlepsza para zmian: {top_pairs.iloc[0]['pair']} • "
                f"{float(top_pairs.iloc[0]['mean']):.1f}% po zmianie (n={int(top_pairs.iloc[0]['count'])})."
            )

    recs: list[str] = []
    if our["subs"] >= 2 and our["first_win_pct"] < 45:
        recs.append("Po naszych zmianach często przegrywamy 1. akcję – przygotuj prosty wariant wejścia na pierwszą piłkę.")
    if our["subs"] >= 2 and our["pct_after_avg"] < 50:
        recs.append(f"Po naszych zmianach mamy <50% w oknie {window} akcji – rozważ zmianę timing’u zmian (nie tylko personalia).")
    if opp["subs"] >= 2 and opp["pct_after_avg"] >= 55:
        recs.append("Rywal ma dobre wejścia po zmianach – po ich zmianie dociśnij first-ball side-out i zagrywkę celowaną.")
    if opp["subs"] >= 2 and opp["pct_after_avg"] < 45:
        recs.append("Rywal traci po zmianach – wykorzystaj moment na agresję po ich wejściach.")
    if not recs:
        recs.append("Brak wyraźnego sygnału z wpływu zmian – próbka zbyt mała lub zbalansowana.")

    st.markdown("**Sugestie ławki**")
    for i, txt in enumerate(recs[:3], start=1):
        st.markdown(f"{i}. {txt}")

    with st.expander("Szczegóły zmian", expanded=False):
        view = snap.copy()
        view["Kto"] = view["caller"].map(
            {"OUR_SUB": "Nasza zmiana", "OPP_SUB": "Zmiana rywala"}
        ).fillna(view["caller"].astype(str))
        view["Zmiana"] = view["player_out_name"].astype(str) + " → " + view["player_in_name"].astype(str)
        view["1. akcja"] = np.where(
            pd.to_numeric(view["first_point_win"], errors="coerce").fillna(0).astype(int)
            == 1,
            "✅",
            "❌",
        )
        show_compact_df(
            view[
                [
                    "setNumber",
                    "Kto",
                    "score_txt",
                    "Zmiana",
                    "first_phase",
                    "1. akcja",
                    "points_won_after",
                    "rallies_after",
                    "pct_after",
                ]
            ].rename(
                columns={
                    "setNumber": "Set",
                    "score_txt": "Wynik zmiany",
                    "first_phase": "Faza 1. akcji",
                    "points_won_after": "Pkt po zmianie",
                    "rallies_after": "Akcje po zmianie",
                    "pct_after": f"Win% po {int(window)}",
                }
            ),
            int_cols=["Pkt po zmianie", "Akcje po zmianie"],
            percent_cols=[f"Win% po {int(window)}"],
            precision=1,
            height=280,
            gradient_map=gradient_theme(green=[f"Win% po {int(window)}"]),
        )


def _rx_effect_token(eff: object) -> str:
    return _rx_effect_token_impl(eff)


def serve_vs_receive_snapshot(
    plays_df: pd.DataFrame,
    team_name: str,
    *,
    set_filter: list[int] | None = None,
) -> pd.DataFrame:
    return _serve_vs_receive_snapshot_impl(
        plays_df,
        team_name,
        set_filter=set_filter,
    )


@st.cache_data(show_spinner=False, ttl=10)
def serve_vs_receive_snapshot_cached(
    df_json: str,
    team_name: str,
    set_filter_key: tuple[int, ...] | None,
):
    df_in = pd.read_json(StringIO(df_json), orient="split")
    sf = list(set_filter_key) if set_filter_key else None
    return serve_vs_receive_snapshot(df_in, team_name, set_filter=sf)


def _parse_int_token_set(
    raw: object,
    *,
    min_v: int,
    max_v: int,
    all_words: set[str] | None = None,
) -> set[int]:
    return _parse_int_token_set_impl(
        raw,
        min_v=min_v,
        max_v=max_v,
        all_words=all_words,
    )


def _parse_zone_set(raw: object) -> set[str]:
    return _parse_zone_set_impl(raw)


def _parse_rotation_set(raw: object) -> set[int]:
    return _parse_rotation_set_impl(raw)


def _zone_token(raw: object) -> str:
    return _zone_token_impl(raw)


def _serve_plan_template_from_snapshot(snap_df: pd.DataFrame) -> pd.DataFrame:
    return _serve_plan_template_from_snapshot_impl(snap_df)


def _apply_serve_plan_to_snapshot(snap_df: pd.DataFrame, plan_df: pd.DataFrame) -> pd.DataFrame:
    return _apply_serve_plan_to_snapshot_impl(snap_df, plan_df)


def _serve_pattern_drift_table(snap_plan: pd.DataFrame, *, min_n: int = 2) -> pd.DataFrame:
    return _serve_pattern_drift_table_impl(snap_plan, min_n=min_n)


def _serve_rotation_mismatch_table(snap_plan: pd.DataFrame, *, min_n: int = 3) -> pd.DataFrame:
    return _serve_rotation_mismatch_table_impl(snap_plan, min_n=min_n)


def render_serve_vs_receive_panel(
    plays_df: pd.DataFrame,
    team_list: list[str],
    *,
    set_filter: list[int] | None = None,
) -> None:
    """Panel: kto zagrywa, gdzie celuje, jaki efekt RX i czy akcja kończy się punktem."""
    if not team_list:
        st.info("Serwis vs przyjęcie rywala: brak danych.")
        return
    if not _panel_data_ready(
        plays_df,
        "Serwis vs przyjęcie rywala",
        required_cols=["setNumber", "exchange_id", "team_name"],
    ):
        return

    st.markdown("### 🎯 Serwis vs przyjęcie rywala")
    st.caption("Relacja: zagrywający + strefa celu + efekt pierwszego Rec. rywala + czy wymiana kończy się punktem dla serwującego.")

    default_idx = team_list.index(ALURON_NAME) if ALURON_NAME in team_list else 0
    c1, c2, c3, c4 = st.columns([1.15, 0.7, 0.75, 0.7])
    with c1:
        team_pick = st.selectbox(
            "Zespół serwujący",
            team_list,
            index=default_idx,
            key="serve_rx_team_pick",
        )
    with c2:
        min_n = int(
            st.number_input(
                "Min prób (zaw.+strefa)",
                min_value=1,
                max_value=20,
                value=2,
                step=1,
                key="serve_rx_min_n",
            )
        )
    with c3:
        recent_window = int(
            st.select_slider(
                "Okno live",
                options=[8, 12, 16, 24],
                value=12,
                key="serve_rx_recent_window",
            )
        )
    with c4:
        serve_rx_mode = st.radio(
            "Widok",
            ["Compact", "Expand"],
            horizontal=True,
            index=0,
            key="serve_rx_display_mode",
        )
    serve_rx_expanded = str(serve_rx_mode) == "Expand"

    _json = _df_json_cached(plays_df)
    _sf_key = tuple(set_filter) if set_filter else None

    try:
        snap = serve_vs_receive_snapshot_cached(_json, team_pick, _sf_key)
    except (TypeError, ValueError, KeyError, pd.errors.ParserError):
        snap = serve_vs_receive_snapshot(plays_df, team_pick, set_filter=set_filter)

    if snap is None or snap.empty:
        st.info("Brak zagrywek dla wybranych filtrów.")
        return
    if not _panel_data_ready(
        snap,
        "Serwis vs przyjęcie rywala",
        required_cols=["setNumber", "exchange_id", "point_for_server"],
        empty_msg="brak zagrywek dla wybranych filtrów.",
    ):
        return

    snap = snap.copy()
    try:
        order_scope = plays_df.copy()
        if set_filter and "setNumber" in order_scope.columns:
            order_scope = order_scope[order_scope["setNumber"].isin(set_filter)].copy()
        if "skill" in order_scope.columns:
            order_scope = order_scope[
                ~order_scope["skill"]
                .astype(str)
                .str.upper()
                .isin({"TO", "T", "TIMEOUT", "SUB", "SUBSTITUTION"})
            ].copy()
        if not order_scope.empty and "exchange_id" in order_scope.columns:
            order_scope["_ex_order"] = np.arange(len(order_scope), dtype=int)
            ex_order = (
                order_scope.dropna(subset=["exchange_id"])
                .groupby(["setNumber", "exchange_id"], observed=True)["_ex_order"]
                .min()
                .reset_index()
            )
            snap = snap.merge(ex_order, on=["setNumber", "exchange_id"], how="left")
            snap = snap.sort_values(["setNumber", "_ex_order"], kind="mergesort").reset_index(drop=True)
    except (KeyError, TypeError, ValueError):
        pass

    total = int(len(snap))
    win_pct = float(round(100.0 * snap["point_for_server"].mean(), 1))
    no_rx = int((snap["rx_effect"] == "brak R").sum())
    ace_n = int((snap["serve_effect"].astype(str) == "#").sum())
    live_route_snap = (
        snap.groupby(["server_player", "target_zone"], observed=True)
        .agg(
            attempts=("exchange_id", "count"),
            points=("point_for_server", "sum"),
        )
        .reset_index()
    )
    if not live_route_snap.empty:
        live_route_snap["point_pct"] = np.where(
            pd.to_numeric(live_route_snap["attempts"], errors="coerce") > 0,
            100.0
            * pd.to_numeric(live_route_snap["points"], errors="coerce")
            / pd.to_numeric(live_route_snap["attempts"], errors="coerce"),
            0.0,
        ).round(1)
        live_route_snap = live_route_snap.sort_values(
            ["point_pct", "attempts"],
            ascending=[False, False],
            kind="mergesort",
        )
        best_live_route = live_route_snap.iloc[0]
        best_zone = pd.to_numeric(best_live_route.get("target_zone"), errors="coerce")
        best_zone_txt = str(int(best_zone)) if pd.notna(best_zone) else "?"
        best_route_txt = (
            f"{best_live_route.get('server_player') or '—'} z{best_zone_txt} "
            f"({float(best_live_route.get('point_pct') or 0.0):.0f}%, n={_scalar_int(best_live_route.get('attempts'), default=0)})"
        )
        best_route_value = f"{best_live_route.get('server_player') or '—'} z{best_zone_txt}"
    else:
        best_route_txt = "—"
        best_route_value = "—"

    serve_call_txt = (
        f"Trzymaj {best_route_txt}"
        if str(best_route_txt) not in {"", "—"}
        else "Brak mocnego targetu live."
    )

    if serve_rx_expanded:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Zagrywki", f"{total}")
        m2.metric("Pkt po zagrywce", f"{win_pct:.1f}%")
        m3.metric("Asy", f"{ace_n}", f"{(100.0 * ace_n / max(total, 1)):.1f}%")
        m4.metric("Brak Rec.", f"{no_rx}", f"{(100.0 * no_rx / max(total, 1)):.1f}%")
        st.caption(
            f"Summary: {team_pick} ma {win_pct:.0f}% pkt po zagrywce • najlepszy target {best_route_txt} • brak Rec. {no_rx}/{total}"
        )
    else:
        st.markdown(
            build_what_now_html(
                "What now",
                [
                    ("good", serve_call_txt),
                    ("info", f"Pkt po zagrywce {win_pct:.0f}%"),
                    ("neutral", f"brak Rec. {no_rx}/{total}"),
                ],
                html_escape=html_escape,
            ),
            unsafe_allow_html=True,
        )
        m1, m2, m3 = st.columns(3)
        m1.metric("Target", best_route_value)
        m2.metric("Pkt po zagrywce", f"{win_pct:.1f}%")
        m3.metric("Brak Rec.", f"{no_rx}", f"{(100.0 * no_rx / max(total, 1)):.1f}%")
        st.caption(f"Summary: {team_pick} • pkt po zagrywce {win_pct:.0f}% • brak Rec. {no_rx}/{total}")

    receive_profile = pd.DataFrame()
    try:
        receive_profile = plays_df.copy()
        if set_filter and "setNumber" in receive_profile.columns:
            receive_profile = receive_profile[receive_profile["setNumber"].isin(set_filter)].copy()
        receive_profile = receive_profile[receive_profile.get("skill").astype(str) == "R"].copy()
        if not receive_profile.empty:
            receive_profile = (
                receive_profile.groupby(["team_name", "player_fullname"], observed=True)["effect"]
                .agg(
                    rx_total="count",
                    rx_positive=lambda s: s.isin(["#", "+"]).sum(),
                )
                .reset_index()
            )
            receive_profile["rx_positive_pct"] = np.where(
                receive_profile["rx_total"] > 0,
                (100.0 * receive_profile["rx_positive"] / receive_profile["rx_total"]).round(1),
                np.nan,
            )
    except (AttributeError, KeyError, TypeError, ValueError):
        receive_profile = pd.DataFrame()

    rx_pos_lookup = {}
    if receive_profile is not None and not receive_profile.empty:
        try:
            rx_pos_lookup = {
                (str(r["team_name"]), str(r["player_fullname"])): float(r["rx_positive_pct"])
                for _, r in receive_profile.iterrows()
                if pd.notna(r.get("team_name")) and pd.notna(r.get("player_fullname"))
            }
        except (KeyError, TypeError, ValueError):
            rx_pos_lookup = {}

    snap["_rx_group"] = snap["rx_effect"].map(_srv_rx_group_ui)
    recent_live = snap.tail(int(recent_window)).copy()

    if not recent_live.empty:
        st.caption("Live: tło = efekt Rec. rywala • ramka = punkt po zagrywce • pasek pokazuje prawdziwą kolejność zagrywek.")
        st.caption(_srv_summary_text_ui(recent_live))
        recent_html = _build_serve_receive_live_html(
            recent_live,
            team_pick=team_pick,
            rx_pos_lookup=rx_pos_lookup,
            norm_lookup_token_fn=_norm_lookup_token,
            html_escape=html_escape,
        )
        _components.html(recent_html, height=186)

    rx_order = ["#", "+", "!", "-", "/", "=", "brak R"]
    agg = (
        snap.groupby(["server_player", "target_zone"], observed=True)
        .agg(
            attempts=("exchange_id", "count"),
            points=("point_for_server", "sum"),
        )
        .reset_index()
    )
    for eff in rx_order:
        c = (
            snap[snap["rx_effect"] == eff]
            .groupby(["server_player", "target_zone"], observed=True)
            .size()
            .rename(f"RX {eff}")
            .reset_index()
        )
        agg = agg.merge(c, on=["server_player", "target_zone"], how="left")

    for c in [f"RX {e}" for e in rx_order]:
        if c not in agg.columns:
            agg[c] = 0
        agg[c] = pd.to_numeric(agg[c], errors="coerce").fillna(0).round(0).astype("Int64")

    agg["point_pct"] = np.where(
        pd.to_numeric(agg["attempts"], errors="coerce") > 0,
        100.0 * pd.to_numeric(agg["points"], errors="coerce") / pd.to_numeric(agg["attempts"], errors="coerce"),
        0.0,
    ).round(1)

    agg = agg[pd.to_numeric(agg["attempts"], errors="coerce").fillna(0) >= int(min_n)].copy()
    agg = agg.sort_values(["point_pct", "attempts"], ascending=[False, False], kind="mergesort")

    if serve_rx_expanded:
        if agg.empty:
            st.info(f"Po filtrze min prób (>= {int(min_n)}) brak danych.")
        else:
            with st.expander("Pokaż tabelę zbiorczą zagrywka -> Rec.", expanded=False):
                agg_disp = agg.rename(
                    columns={
                        "server_player": "Zagrywający",
                        "target_zone": "Strefa celu",
                        "attempts": "Próby",
                        "points": "Punkty",
                        "point_pct": "Punkt po zagrywce %",
                    }
                ).copy()
                agg_disp = agg_disp.rename(columns={c: live_table_label(c) for c in agg_disp.columns})
                show_compact_df(
                    agg_disp,
                    int_cols=["Próby", "Punkty"] + [live_table_label(f"RX {e}") for e in rx_order],
                    percent_cols=["Punkt po zagrywce %"],
                    precision=1,
                    height=320,
                    gradient_map=gradient_theme(green=["Punkt po zagrywce %"]),
                )

        with st.expander("Szczegóły akcji S -> Rec.", expanded=False):
            det = snap.copy()
            det["Wynik"] = (
                pd.to_numeric(det["score_home"], errors="coerce").fillna(-1).astype(int).astype(str)
                + ":"
                + pd.to_numeric(det["score_away"], errors="coerce").fillna(-1).astype(int).astype(str)
            ).str.replace("-1:-1", "—:—", regex=False)
            det["Punkt po zagrywce"] = np.where(
                pd.to_numeric(det["point_for_server"], errors="coerce").fillna(0).astype(int) == 1,
                "✅",
                "❌",
            )
            det_disp = det[
                [
                    "setNumber",
                    "exchange_id",
                    "Wynik",
                    "server_player",
                    "target_zone",
                    "serve_effect",
                    "rx_effect",
                    "Punkt po zagrywce",
                ]
            ].rename(
                columns={
                    "setNumber": "Set",
                    "exchange_id": "Wymiana",
                    "server_player": "Zagrywający",
                    "target_zone": "Strefa celu",
                    "serve_effect": "Efekt S",
                    "rx_effect": "Efekt Rec.",
                }
            )
            det_disp = det_disp.rename(columns={c: live_table_label(c) for c in det_disp.columns})
            show_compact_df(
                det_disp,
                height=320,
            )


def so_bp_clean_snapshot(
    plays_df: pd.DataFrame,
    team_name: str,
    *,
    set_filter: list[int] | None = None,
) -> pd.DataFrame:
    """SO/BP variants with serve-effect exclusions (ace/serve error)."""
    cols = ["id", "Wariant", "Wygrane", "Próby", "Win %", "Δ vs total (pp)"]
    if plays_df is None or getattr(plays_df, "empty", True):
        return pd.DataFrame(columns=cols)

    d = plays_df.copy()
    if set_filter and "setNumber" in d.columns:
        d = d[d["setNumber"].isin(set_filter)].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    if "skill" in d.columns:
        d = d[
            ~d["skill"]
            .astype(str)
            .str.upper()
            .isin({"TO", "T", "TIMEOUT", "SUB", "SUBSTITUTION"})
        ].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    team_sym = _bpso_team_symbol(d, team_name)

    try:
        ev = build_events_df(d)
    except (TypeError, ValueError, KeyError, pd.errors.ParserError):
        ev = pd.DataFrame()
    if ev is None or ev.empty:
        return pd.DataFrame(columns=cols)

    for c in ["exchange_id", "point", "serving_team", "receiving_team"]:
        if c not in ev.columns:
            ev[c] = pd.NA

    srv = pd.DataFrame(columns=["exchange_id", "serve_effect"])
    try:
        s = d[d["skill"].astype(str) == "S"].copy()
        if not s.empty:
            s["play_in_exchange"] = pd.to_numeric(s.get("play_in_exchange"), errors="coerce")
            s = s.sort_values(["setNumber", "exchange_id", "play_in_exchange"], kind="mergesort")
            srv = (
                s.drop_duplicates("exchange_id", keep="first")[["exchange_id", "effect"]]
                .rename(columns={"effect": "serve_effect"})
                .copy()
            )
    except (AttributeError, KeyError, TypeError, ValueError):
        srv = pd.DataFrame(columns=["exchange_id", "serve_effect"])

    ev2 = ev.merge(srv, on="exchange_id", how="left")
    sev = ev2.get("serve_effect")
    ev2["_serve_eff"] = sev.astype(str).str.strip().str.upper() if sev is not None else ""
    ev2.loc[ev2["_serve_eff"].isin({"", "NAN", "NONE", "<NA>"}), "_serve_eff"] = pd.NA
    ev2["_serve_known"] = ev2["_serve_eff"].notna()
    ev2["_serve_is_ace"] = ev2["_serve_eff"].isin({"#", "A"})
    ev2["_serve_is_err"] = ev2["_serve_eff"].isin({"="})

    so = ev2[ev2["receiving_team"].astype(str) == str(team_sym)].copy()
    bp = ev2[ev2["serving_team"].astype(str) == str(team_sym)].copy()
    if so.empty and bp.empty:
        return pd.DataFrame(columns=cols)

    def _stat(df_scope: pd.DataFrame) -> tuple[int, int, float]:
        if df_scope is None or df_scope.empty:
            return 0, 0, 0.0
        n = int(len(df_scope))
        w = int((df_scope["point"].astype(str) == str(team_sym)).sum())
        pct = round(100.0 * w / n, 1) if n else 0.0
        return w, n, pct

    rows: list[dict] = []
    so_w, so_n, so_pct = _stat(so)
    bp_w, bp_n, bp_pct = _stat(bp)
    rows.append(
        {
            "id": "SO_TOTAL",
            "Wariant": "SO total",
            "Wygrane": so_w,
            "Próby": so_n,
            "Win %": so_pct,
            "Δ vs total (pp)": 0.0,
        }
    )
    rows.append(
        {
            "id": "SO_NO_SRV_ERR",
            "Wariant": "SO bez zepsutej zagrywki rywala",
            **(
                lambda w, n, pct: {
                    "Wygrane": w,
                    "Próby": n,
                    "Win %": pct,
                    "Δ vs total (pp)": round(pct - so_pct, 1),
                }
            )(*_stat(so[so["_serve_known"] & (~so["_serve_is_err"])])),
        }
    )
    rows.append(
        {
            "id": "SO_NO_ACE",
            "Wariant": "SO bez asa serwisowego rywala",
            **(
                lambda w, n, pct: {
                    "Wygrane": w,
                    "Próby": n,
                    "Win %": pct,
                    "Δ vs total (pp)": round(pct - so_pct, 1),
                }
            )(*_stat(so[so["_serve_known"] & (~so["_serve_is_ace"])])),
        }
    )
    rows.append(
        {
            "id": "SO_CLEAN_RALLY",
            "Wariant": "SO clean rally (bez asa i bez błędu S rywala)",
            **(
                lambda w, n, pct: {
                    "Wygrane": w,
                    "Próby": n,
                    "Win %": pct,
                    "Δ vs total (pp)": round(pct - so_pct, 1),
                }
            )(
                *_stat(
                    so[
                        so["_serve_known"]
                        & (~so["_serve_is_ace"])
                        & (~so["_serve_is_err"])
                    ]
                )
            ),
        }
    )
    rows.append(
        {
            "id": "BP_TOTAL",
            "Wariant": "BP total",
            "Wygrane": bp_w,
            "Próby": bp_n,
            "Win %": bp_pct,
            "Δ vs total (pp)": 0.0,
        }
    )
    rows.append(
        {
            "id": "BP_NO_ACE",
            "Wariant": "BP bez asów serwisowych",
            **(
                lambda w, n, pct: {
                    "Wygrane": w,
                    "Próby": n,
                    "Win %": pct,
                    "Δ vs total (pp)": round(pct - bp_pct, 1),
                }
            )(*_stat(bp[bp["_serve_known"] & (~bp["_serve_is_ace"])])),
        }
    )
    rows.append(
        {
            "id": "BP_NO_SRV_ERR",
            "Wariant": "BP bez zepsutych zagrywek",
            **(
                lambda w, n, pct: {
                    "Wygrane": w,
                    "Próby": n,
                    "Win %": pct,
                    "Δ vs total (pp)": round(pct - bp_pct, 1),
                }
            )(*_stat(bp[bp["_serve_known"] & (~bp["_serve_is_err"])])),
        }
    )
    rows.append(
        {
            "id": "BP_CLEAN_RALLY",
            "Wariant": "BP clean rally (bez asa i bez błędu S)",
            **(
                lambda w, n, pct: {
                    "Wygrane": w,
                    "Próby": n,
                    "Win %": pct,
                    "Δ vs total (pp)": round(pct - bp_pct, 1),
                }
            )(
                *_stat(
                    bp[
                        bp["_serve_known"]
                        & (~bp["_serve_is_ace"])
                        & (~bp["_serve_is_err"])
                    ]
                )
            ),
        }
    )

    out = pd.DataFrame(rows, columns=cols)
    return out


@st.cache_data(show_spinner=False, ttl=10)
def so_bp_clean_snapshot_cached(
    df_json: str,
    team_name: str,
    set_filter_key: tuple[int, ...] | None,
) -> pd.DataFrame:
    df_in = pd.read_json(StringIO(df_json), orient="split")
    sf = list(set_filter_key) if set_filter_key else None
    return so_bp_clean_snapshot(df_in, team_name, set_filter=sf)


def so_bp_clean_by_rotation_snapshot(
    plays_df: pd.DataFrame,
    team_name: str,
    *,
    set_filter: list[int] | None = None,
) -> pd.DataFrame:
    """SO/BP total vs clean-rally by rotation (P1..P6)."""
    cols = [
        "Rotacja",
        "SO n",
        "SO clean n",
        "SO total %",
        "SO clean %",
        "ΔSO clean (pp)",
        "BP n",
        "BP clean n",
        "BP total %",
        "BP clean %",
        "ΔBP clean (pp)",
    ]
    if plays_df is None or getattr(plays_df, "empty", True):
        return pd.DataFrame(columns=cols)

    d = plays_df.copy()
    if set_filter and "setNumber" in d.columns:
        d = d[d["setNumber"].isin(set_filter)].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    if "skill" in d.columns:
        d = d[
            ~d["skill"]
            .astype(str)
            .str.upper()
            .isin({"TO", "T", "TIMEOUT", "SUB", "SUBSTITUTION"})
        ].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    team_sym = _bpso_team_symbol(d, team_name)
    rot_col = "home_setterAt" if str(team_sym) == "*" else "away_setterAt"

    try:
        ev = build_events_df(d)
    except (TypeError, ValueError, KeyError, pd.errors.ParserError):
        ev = pd.DataFrame()
    if ev is None or ev.empty:
        return pd.DataFrame(columns=cols)
    for c in ["exchange_id", "point", "serving_team", "receiving_team", rot_col]:
        if c not in ev.columns:
            ev[c] = pd.NA

    srv = pd.DataFrame(columns=["exchange_id", "serve_effect"])
    try:
        s = d[d["skill"].astype(str) == "S"].copy()
        if not s.empty:
            s["play_in_exchange"] = pd.to_numeric(s.get("play_in_exchange"), errors="coerce")
            s = s.sort_values(["setNumber", "exchange_id", "play_in_exchange"], kind="mergesort")
            srv = (
                s.drop_duplicates("exchange_id", keep="first")[["exchange_id", "effect"]]
                .rename(columns={"effect": "serve_effect"})
                .copy()
            )
    except (AttributeError, KeyError, TypeError, ValueError):
        srv = pd.DataFrame(columns=["exchange_id", "serve_effect"])

    ev2 = ev.merge(srv, on="exchange_id", how="left")
    sev = ev2.get("serve_effect")
    ev2["_serve_eff"] = sev.astype(str).str.strip().str.upper() if sev is not None else ""
    ev2.loc[ev2["_serve_eff"].isin({"", "NAN", "NONE", "<NA>"}), "_serve_eff"] = pd.NA
    ev2["_serve_known"] = ev2["_serve_eff"].notna()
    ev2["_serve_is_ace"] = ev2["_serve_eff"].isin({"#", "A"})
    ev2["_serve_is_err"] = ev2["_serve_eff"].isin({"="})
    ev2["_rotation"] = pd.to_numeric(ev2.get(rot_col), errors="coerce")
    ev2 = ev2[(ev2["_rotation"] >= 1) & (ev2["_rotation"] <= 6)].copy()
    if ev2.empty:
        return pd.DataFrame(columns=cols)

    so = ev2[ev2["receiving_team"].astype(str) == str(team_sym)].copy()
    bp = ev2[ev2["serving_team"].astype(str) == str(team_sym)].copy()

    def _phase_tbl(df_phase: pd.DataFrame, prefix: str) -> pd.DataFrame:
        if df_phase is None or df_phase.empty:
            return pd.DataFrame(
                {
                    "_rotation": list(range(1, 7)),
                    f"{prefix} n": [0] * 6,
                    f"{prefix} clean n": [0] * 6,
                    f"{prefix} total %": [np.nan] * 6,
                    f"{prefix} clean %": [np.nan] * 6,
                    f"Δ{prefix} clean (pp)": [np.nan] * 6,
                }
            )

        base = (
            df_phase.groupby("_rotation", observed=True)
            .agg(
                n=("exchange_id", "count"),
                wins=("point", lambda s: int((s.astype(str) == str(team_sym)).sum())),
            )
            .reset_index()
        )
        clean_df = df_phase[
            df_phase["_serve_known"] & (~df_phase["_serve_is_ace"]) & (~df_phase["_serve_is_err"])
        ].copy()
        clean = (
            clean_df.groupby("_rotation", observed=True)
            .agg(
                n_clean=("exchange_id", "count"),
                wins_clean=("point", lambda s: int((s.astype(str) == str(team_sym)).sum())),
            )
            .reset_index()
            if not clean_df.empty
            else pd.DataFrame(columns=["_rotation", "n_clean", "wins_clean"])
        )

        x = (
            pd.DataFrame({"_rotation": list(range(1, 7))})
            .merge(base, on="_rotation", how="left")
            .merge(clean, on="_rotation", how="left")
        )
        x["n"] = pd.to_numeric(x["n"], errors="coerce").fillna(0).round(0).astype("Int64")
        x["wins"] = pd.to_numeric(x["wins"], errors="coerce").fillna(0).round(0).astype("Int64")
        x["n_clean"] = pd.to_numeric(x["n_clean"], errors="coerce").fillna(0).round(0).astype("Int64")
        x["wins_clean"] = pd.to_numeric(x["wins_clean"], errors="coerce").fillna(0).round(0).astype("Int64")

        x["pct"] = np.where(
            pd.to_numeric(x["n"], errors="coerce") > 0,
            100.0 * pd.to_numeric(x["wins"], errors="coerce") / pd.to_numeric(x["n"], errors="coerce"),
            np.nan,
        ).round(1)
        x["pct_clean"] = np.where(
            pd.to_numeric(x["n_clean"], errors="coerce") > 0,
            100.0
            * pd.to_numeric(x["wins_clean"], errors="coerce")
            / pd.to_numeric(x["n_clean"], errors="coerce"),
            np.nan,
        ).round(1)
        x["delta"] = (pd.to_numeric(x["pct_clean"], errors="coerce") - pd.to_numeric(x["pct"], errors="coerce")).round(1)

        return x.rename(
            columns={
                "n": f"{prefix} n",
                "n_clean": f"{prefix} clean n",
                "pct": f"{prefix} total %",
                "pct_clean": f"{prefix} clean %",
                "delta": f"Δ{prefix} clean (pp)",
            }
        )[
            [
                "_rotation",
                f"{prefix} n",
                f"{prefix} clean n",
                f"{prefix} total %",
                f"{prefix} clean %",
                f"Δ{prefix} clean (pp)",
            ]
        ]

    so_t = _phase_tbl(so, "SO")
    bp_t = _phase_tbl(bp, "BP")
    out = (
        pd.DataFrame({"_rotation": list(range(1, 7))})
        .merge(so_t, on="_rotation", how="left")
        .merge(bp_t, on="_rotation", how="left")
    )
    out["Rotacja"] = out["_rotation"].astype("Int64").map(lambda x: f"P{int(x)}" if pd.notna(x) else "P?")
    out = out[
        [
            "Rotacja",
            "SO n",
            "SO clean n",
            "SO total %",
            "SO clean %",
            "ΔSO clean (pp)",
            "BP n",
            "BP clean n",
            "BP total %",
            "BP clean %",
            "ΔBP clean (pp)",
        ]
    ].copy()
    return out


@st.cache_data(show_spinner=False, ttl=10)
def so_bp_clean_by_rotation_snapshot_cached(
    df_json: str,
    team_name: str,
    set_filter_key: tuple[int, ...] | None,
) -> pd.DataFrame:
    df_in = pd.read_json(StringIO(df_json), orient="split")
    sf = list(set_filter_key) if set_filter_key else None
    return so_bp_clean_by_rotation_snapshot(df_in, team_name, set_filter=sf)


def render_so_bp_clean_panel(
    plays_df: pd.DataFrame,
    team_list: list[str],
    *,
    set_filter: list[int] | None = None,
) -> None:
    """SO/BP clean variants panel (bench-ready)."""
    if not team_list:
        st.info("SO/BP Clean: brak danych.")
        return
    if not _panel_data_ready(
        plays_df,
        "SO/BP Clean",
        required_cols=["setNumber", "exchange_id", "team_name"],
    ):
        return

    st.markdown("### 🧪 SO/BP Clean – total vs clean")
    st.caption(
        "Pokazuje SO/BP total oraz warianty po odjęciu asów i błędów zagrywki."
    )

    default_idx = team_list.index(ALURON_NAME) if ALURON_NAME in team_list else 0
    c1, c2 = st.columns([1.2, 0.8])
    with c1:
        team_pick = st.selectbox(
            "Zespół (SO/BP Clean)",
            team_list,
            index=default_idx,
            key="so_bp_clean_team_pick",
        )
    with c2:
        min_n = int(
            st.number_input(
                "Min prób do oceny",
                min_value=1,
                max_value=40,
                value=8,
                step=1,
                key="so_bp_clean_min_n",
            )
        )

    _json = _df_json_cached(plays_df)
    _sf_key = tuple(set_filter) if set_filter else None
    try:
        snap = so_bp_clean_snapshot_cached(_json, team_pick, _sf_key)
    except (TypeError, ValueError, KeyError, pd.errors.ParserError):
        snap = so_bp_clean_snapshot(plays_df, team_pick, set_filter=set_filter)

    if snap is None or snap.empty:
        st.info("SO/BP Clean: brak danych dla wybranych filtrów.")
        return
    if not _panel_data_ready(
        snap,
        "SO/BP Clean",
        required_cols=["id", "Próby", "Win %"],
        empty_msg="brak danych dla wybranych filtrów.",
    ):
        return

    snap = snap.copy()
    d = snap.set_index("id")

    def _get_pct_n(_id: str) -> tuple[float, int]:
        if _id not in d.index:
            return 0.0, 0
        r = d.loc[_id]
        pct_v = pd.to_numeric(r.get("Win %"), errors="coerce")
        n_v = pd.to_numeric(r.get("Próby"), errors="coerce")
        pct = float(pct_v) if pd.notna(pct_v) else 0.0
        n = int(n_v) if pd.notna(n_v) else 0
        return pct, n

    so_total_pct, so_total_n = _get_pct_n("SO_TOTAL")
    so_clean_pct, so_clean_n = _get_pct_n("SO_NO_SRV_ERR")
    so_rally_pct, so_rally_n = _get_pct_n("SO_CLEAN_RALLY")
    bp_total_pct, bp_total_n = _get_pct_n("BP_TOTAL")
    bp_clean_pct, bp_clean_n = _get_pct_n("BP_NO_SRV_ERR")
    bp_rally_pct, bp_rally_n = _get_pct_n("BP_CLEAN_RALLY")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("SO total", f"{so_total_pct:.1f}%", f"n={so_total_n}")
    m2.metric("SO bez bł. S rywala", f"{so_clean_pct:.1f}%", f"Δ {so_clean_pct - so_total_pct:+.1f} pp")
    m3.metric("BP total", f"{bp_total_pct:.1f}%", f"n={bp_total_n}")
    m4.metric("BP bez bł. S", f"{bp_clean_pct:.1f}%", f"Δ {bp_clean_pct - bp_total_pct:+.1f} pp")
    c5, c6 = st.columns(2)
    c5.metric(
        "SO clean rally",
        f"{so_rally_pct:.1f}%",
        f"Δ {so_rally_pct - so_total_pct:+.1f} pp • n={so_rally_n}",
    )
    c6.metric(
        "BP clean rally",
        f"{bp_rally_pct:.1f}%",
        f"Δ {bp_rally_pct - bp_total_pct:+.1f} pp • n={bp_rally_n}",
    )

    snap["Status próby"] = np.where(
        pd.to_numeric(snap["Próby"], errors="coerce").fillna(0) >= int(min_n),
        "OK",
        f"n<{int(min_n)}",
    )
    show_compact_df(
        snap[["Wariant", "Wygrane", "Próby", "Win %", "Δ vs total (pp)", "Status próby"]],
        int_cols=["Wygrane", "Próby"],
        percent_cols=["Win %"],
        float_cols=["Δ vs total (pp)"],
        precision=1,
        height=300,
        gradient_map=gradient_theme(green=["Win %"], orange=["Δ vs total (pp)"]),
    )

    st.markdown("#### Rotacja x Clean (P1–P6)")
    st.caption("Clean = bez asa i bez błędu zagrywki (clean rally).")
    try:
        rot = so_bp_clean_by_rotation_snapshot_cached(_json, team_pick, _sf_key)
    except (TypeError, ValueError, KeyError, pd.errors.ParserError):
        rot = so_bp_clean_by_rotation_snapshot(plays_df, team_pick, set_filter=set_filter)

    if rot is None or rot.empty:
        st.info("Rotacja x Clean: brak danych.")
        return

    rot = rot.copy()
    rot["SO status"] = np.where(
        pd.to_numeric(rot["SO n"], errors="coerce").fillna(0) >= int(min_n),
        "OK",
        f"n<{int(min_n)}",
    )
    rot["BP status"] = np.where(
        pd.to_numeric(rot["BP n"], errors="coerce").fillna(0) >= int(min_n),
        "OK",
        f"n<{int(min_n)}",
    )
    show_compact_df(
        rot[
            [
                "Rotacja",
                "SO n",
                "SO clean n",
                "SO total %",
                "SO clean %",
                "ΔSO clean (pp)",
                "SO status",
                "BP n",
                "BP clean n",
                "BP total %",
                "BP clean %",
                "ΔBP clean (pp)",
                "BP status",
            ]
        ],
        int_cols=["SO n", "SO clean n", "BP n", "BP clean n"],
        percent_cols=["SO total %", "SO clean %", "BP total %", "BP clean %"],
        float_cols=["ΔSO clean (pp)", "ΔBP clean (pp)"],
        precision=1,
        height=320,
        gradient_map=gradient_theme(
            green=["SO total %", "SO clean %", "BP total %", "BP clean %"],
            orange=["ΔSO clean (pp)", "ΔBP clean (pp)"],
        ),
    )


def render_bpso_point_sources_panel(
    plays_df: pd.DataFrame,
    team_list: list[str],
    *,
    set_filter: list[int] | None = None,
) -> None:
    """BP/SO points sources – match-bench friendly.

    Compact mode (default):
      • per team: BP vs SO side-by-side
      • Top N sources + 'Reszta'
      • full table hidden under expander

    Full mode:
      • detailed BP and SO tables side-by-side
    """

    if plays_df is None or getattr(plays_df, "empty", True) or not team_list:
        st.info("Brak danych do rozbicia BP/SO.")
        return

    # Panel BP/SO (skąd punkty) – wyłączony na ten moment (bez ryzyka dla reszty UI)
    st.caption("🔕 Panel BP/SO (skąd punkty) wyłączony na ten moment.")
    return

    st.markdown("### 🔎 BP / Sideout – skąd są punkty?")
    st.caption(
        "BP = punkt na własnej zagrywce • SO = punkt po przyjęciu • po lewej BP, po prawej SO (skan 1 sek.)"
    )

    # Default: match bench scan mode
    compact = st.toggle(
        "Tryb ławki (kompakt)",
        value=True,
        key="bpso_sources_compact_mode",
        help="Domyślnie pokazuje Top źródła + Reszta. Pełna tabela jest pod spodem w expanderze.",
    )

    # How many top sources to show in compact mode
    top_n = 4 if compact else 10

    # Optional maps (avoid NameError if not defined somewhere else)
    labels_map = globals().get("_BPSO_SOURCE_LABELS_PL", {})
    icons_map = globals().get("_BPSO_SOURCE_ICON", {})

    def _top_plus_rest(df_phase: pd.DataFrame, n: int) -> pd.DataFrame:
        if df_phase is None or df_phase.empty:
            return pd.DataFrame(columns=["phase", "source", "points", "pct_in_phase"])

        d = df_phase.copy()
        d["points"] = pd.to_numeric(d.get("points"), errors="coerce").fillna(0)
        d = d.sort_values(["points"], ascending=False, kind="mergesort")

        if len(d) <= n:
            if "pct_in_phase" not in d.columns:
                tot = float(d["points"].sum())
                d["pct_in_phase"] = np.where(tot > 0, 100.0 * d["points"] / tot, 0.0)
            return d

        head = d.head(n).copy()
        tail = d.iloc[n:].copy()

        rest_pts = float(pd.to_numeric(tail.get("points"), errors="coerce").fillna(0).sum())
        phase = str(head["phase"].iloc[0]) if "phase" in head.columns and not head.empty else ""
        tot = float(d["points"].sum())
        rest_pct = (100.0 * rest_pts / tot) if tot > 0 else 0.0

        rest_row = {
            "phase": phase,
            "source": "RESZTA",
            "points": rest_pts,
            "pct_in_phase": rest_pct,
        }

        return pd.concat([head, pd.DataFrame([rest_row])], ignore_index=True)

    def _nice_total(v) -> int:
        try:
            n = pd.to_numeric(v, errors="coerce")
            return int(n) if pd.notna(n) else 0
        except (TypeError, ValueError):
            return 0

    for t in team_list:
        _json = _df_json_cached(plays_df)
        _sf_key = tuple(set_filter) if set_filter else None
        tab = bpso_point_source_breakdown_cached(_json, t, _sf_key)

        if tab is None or tab.empty:
            st.markdown(f"#### {t}")
            st.caption("Brak punktów do rozbicia.")
            continue

        bp_df = tab[tab["phase"].astype(str) == "BP"].copy()
        so_df = tab[tab["phase"].astype(str) == "SO"].copy()

        tot_bp = _nice_total(bp_df.get("points").sum() if not bp_df.empty else 0)
        tot_so = _nice_total(so_df.get("points").sum() if not so_df.empty else 0)

        # Header row: team + totals
        h1, h2, h3 = st.columns([1.6, 0.7, 0.7])
        with h1:
            st.markdown(f"#### {t}")
        with h2:
            st.metric("BP", tot_bp)
        with h3:
            st.metric("SO", tot_so)

        cBP, cSO = st.columns(2)

        if compact:
            with cBP:
                st.markdown("**BP (na własnej zagrywce)**")
                _render_source_bars(
                    _top_plus_rest(bp_df, top_n),
                    title="",
                    labels_map=labels_map,
                    icons_map=icons_map,
                )
            with cSO:
                st.markdown("**Sideout (po przyjęciu)**")
                _render_source_bars(
                    _top_plus_rest(so_df, top_n),
                    title="",
                    labels_map=labels_map,
                    icons_map=icons_map,
                )

            # Full table hidden
            with st.expander("Pełna tabela (BP vs SO)", expanded=False):
                _t = tab.copy()
                _t["source_pl"] = _t["source"].astype(str).map(labels_map).fillna(_t["source"].astype(str))
                _t["icon"] = _t["source"].astype(str).map(icons_map).fillna("")
                _t["Źródło"] = (_t["icon"].astype(str) + " " + _t["source_pl"].astype(str)).str.strip()
                _t["% w fazie"] = pd.to_numeric(_t.get("pct_in_phase"), errors="coerce")

                wide = (
                    _t.pivot_table(
                        index="Źródło",
                        columns="phase",
                        values=["points", "% w fazie"],
                        aggfunc="sum",
                        fill_value=0,
                        observed=True,
                    )
                    .reset_index()
                )
                wide.columns = [
                    "Źródło" if c[0] == "Źródło" else f"{c[0]} {c[1]}".strip()
                    for c in wide.columns.to_flat_index()
                ]

                for col in ["points BP", "points SO", "% w fazie BP", "% w fazie SO"]:
                    if col not in wide.columns:
                        wide[col] = 0

                wide["points BP"] = pd.to_numeric(wide["points BP"], errors="coerce").fillna(0).astype("Int64")
                wide["points SO"] = pd.to_numeric(wide["points SO"], errors="coerce").fillna(0).astype("Int64")
                wide["% w fazie BP"] = pd.to_numeric(wide["% w fazie BP"], errors="coerce")
                wide["% w fazie SO"] = pd.to_numeric(wide["% w fazie SO"], errors="coerce")

                cc1, cc2 = st.columns(2)
                with cc1:
                    st.markdown("**BP (punkty na własnej zagrywce)**")
                    bp_view = wide[["Źródło", "points BP", "% w fazie BP"]].copy()
                    bp_view = bp_view.rename(columns={"points BP": "Punkty", "% w fazie BP": "%"})
                    show_compact_df(bp_view, int_cols=["Punkty"], percent_cols=["%"], precision=1, height=320)

                with cc2:
                    st.markdown("**Sideout (punkty po przyjęciu)**")
                    so_view = wide[["Źródło", "points SO", "% w fazie SO"]].copy()
                    so_view = so_view.rename(columns={"points SO": "Punkty", "% w fazie SO": "%"})
                    show_compact_df(so_view, int_cols=["Punkty"], percent_cols=["%"], precision=1, height=320)

        else:
            # Full mode (always visible tables)
            _t = tab.copy()
            _t["source_pl"] = _t["source"].astype(str).map(labels_map).fillna(_t["source"].astype(str))
            _t["icon"] = _t["source"].astype(str).map(icons_map).fillna("")
            _t["Źródło"] = (_t["icon"].astype(str) + " " + _t["source_pl"].astype(str)).str.strip()
            _t["% w fazie"] = pd.to_numeric(_t.get("pct_in_phase"), errors="coerce")

            wide = (
                _t.pivot_table(
                    index="Źródło",
                    columns="phase",
                    values=["points", "% w fazie"],
                    aggfunc="sum",
                    fill_value=0,
                    observed=True,
                )
                .reset_index()
            )
            wide.columns = [
                "Źródło" if c[0] == "Źródło" else f"{c[0]} {c[1]}".strip()
                for c in wide.columns.to_flat_index()
            ]

            for col in ["points BP", "points SO", "% w fazie BP", "% w fazie SO"]:
                if col not in wide.columns:
                    wide[col] = 0

            wide["points BP"] = pd.to_numeric(wide["points BP"], errors="coerce").fillna(0).astype("Int64")
            wide["points SO"] = pd.to_numeric(wide["points SO"], errors="coerce").fillna(0).astype("Int64")
            wide["% w fazie BP"] = pd.to_numeric(wide["% w fazie BP"], errors="coerce")
            wide["% w fazie SO"] = pd.to_numeric(wide["% w fazie SO"], errors="coerce")

            cBP, cSO = st.columns(2)
            with cBP:
                st.markdown("**BP (punkty na własnej zagrywce)**")
                bp_view = wide[["Źródło", "points BP", "% w fazie BP"]].copy()
                bp_view = bp_view.rename(columns={"points BP": "Punkty", "% w fazie BP": "%"})
                show_compact_df(bp_view, int_cols=["Punkty"], percent_cols=["%"], precision=1, height=360)

            with cSO:
                st.markdown("**Sideout (punkty po przyjęciu)**")
                so_view = wide[["Źródło", "points SO", "% w fazie SO"]].copy()
                so_view = so_view.rename(columns={"points SO": "Punkty", "% w fazie SO": "%"})
                show_compact_df(so_view, int_cols=["Punkty"], percent_cols=["%"], precision=1, height=360)

# ====== FOKUS: szybkie delty i radar trenera ======
def _chrono_sort_pl(df_in: pd.DataFrame) -> pd.DataFrame:
    return df_in.sort_values(
        ["setNumber", "exchange_id", "play_in_exchange"], kind="mergesort"
    )


def _pct_safe(num: int, den: int) -> float:
    return round(100.0 * num / den, 1) if den else 0.0


def _window_now_prev(
    df_in: pd.DataFrame, team: str, skill: str, n_now: int, n_prev: int
):
    """Zwraca metryki (TERAZ i WCZEŚNIEJ) dla danej umiejętności."""
    d = df_in[(df_in["team_name"] == team) & (df_in["skill"] == skill)].copy()
    if d.empty:
        return {"now": (0, 0, 0.0), "prev": (0, 0, 0.0)}
    d = _chrono_sort_pl(d)
    # TERAZ – ostatnie n_now
    now_df = d.tail(n_now)
    now_tot = len(now_df)
    if skill == "R":
        now_good = int(((now_df["effect"] == "#") | (now_df["effect"] == "+")).sum())
    elif skill == "S":
        now_good = int(((now_df["effect"] == "#") | (now_df["effect"] == "A")).sum())
    elif skill == "B":
        now_good = int(now_df["effect"].isin(["#", "+"]).sum())
    else:  # A
        now_good = int((now_df["effect"] == "#").sum())
    now_pct = _pct_safe(now_good, now_tot)

    # WCZEŚNIEJ – poprzednie n_prev tuż przed TERAZ
    prev_end_idx = max(0, len(d) - n_now)
    prev_start_idx = max(0, prev_end_idx - n_prev)
    prev_df = d.iloc[prev_start_idx:prev_end_idx]
    prev_tot = len(prev_df)
    if skill == "R":
        prev_good = int(((prev_df["effect"] == "#") | (prev_df["effect"] == "+")).sum())
    elif skill == "S":
        prev_good = int(((prev_df["effect"] == "#") | (prev_df["effect"] == "A")).sum())
    elif skill == "B":
        prev_good = int(prev_df["effect"].isin(["#", "+"]).sum())
    else:
        prev_good = int((prev_df["effect"] == "#").sum())
    prev_pct = _pct_safe(prev_good, prev_tot)

    return {
        "now": (now_good, now_tot, now_pct),
        "prev": (prev_good, prev_tot, prev_pct),
    }


def _so_bp_windows(
    events_df: pd.DataFrame, plays_df: pd.DataFrame, team: str, n_now: int, n_prev: int
):
    """SO/BP w oknach wymian; zwraca dict {'SO':(now,prev), 'BP':(now,prev)} w formacie (good,tot,pct)."""
    if events_df is None or events_df.empty:
        return {"SO": ((0, 0, 0.0), (0, 0, 0.0)), "BP": ((0, 0, 0.0), (0, 0, 0.0))}
    sym = team_symbol_from_name(plays_df, team)
    ev = events_df.copy().sort_values(["setNumber", "exchange_id"], kind="mergesort")
    so_df = ev[ev["receiving_team"] == sym]
    bp_df = ev[ev["serving_team"] == sym]

    def _win_series(d):
        if d.empty:
            return (0, 0, 0.0), (0, 0, 0.0)
        # map point -> win(1/0)
        d = d.assign(win=(d["point"] == sym).astype(int))
        # TERAZ
        now = d.tail(n_now)
        now_g = int(now["win"].sum())
        now_t = int(now["win"].count())
        now_p = _pct_safe(now_g, now_t)
        # WCZEŚNIEJ
        prev_end = max(0, len(d) - n_now)
        prev = d.iloc[max(0, prev_end - n_prev) : prev_end]
        prev_g = int(prev["win"].sum())
        prev_t = int(prev["win"].count())
        prev_p = _pct_safe(prev_g, prev_t)
        return (now_g, now_t, now_p), (prev_g, prev_t, prev_p)

    so_now_prev = _win_series(so_df)
    bp_now_prev = _win_series(bp_df)
    return {"SO": so_now_prev, "BP": bp_now_prev}


# ===== ROTACJE: SO/BP sparki + overuse/underuse kombinacji =====


def _rotation_sparklines_html(stats_map: dict, *, title: str) -> str:
    """
    stats_map: {1: (att, wins, pct), ..., 6: (...)}
    Zwraca kompaktowy HTML pasków 1-6 z kolorem i highlightem najgorszej rotacji.
    Używa globalnych CSS variables dla kolorów, automatycznie obsługuje motyw.
    """
    # najgorsza (min %) – obramowanie
    worst_idx = None
    worst_val = 101.0
    for k, (_, _, pct) in stats_map.items():
        v = float(pct or 0.0)
        if v < worst_val:
            worst_val = v
            worst_idx = k

    # zbuduj paski
    cells = []
    for i in [1, 2, 3, 4, 5, 6]:
        att, win, pct = stats_map.get(i, (0, 0, 0.0))
        w = max(6, int((pct or 0.0) * 1.2))  # szerokość paska ~ procent (nieco szersze)
        label = f"{i} • {pct:.1f}% ({win}/{att})"
        hi = (
            "outline: 3px solid #ef4444"
            if i == worst_idx
            else "outline: 1px solid var(--col-panel-border, rgba(255,255,255,.14))"
        )
        cells.append(
            f"<div class='rot-spark'><div class='rot-bar' title='{label}' style='width:{w}px; {hi}'></div><div class='rot-lbl'>{i}</div></div>"
        )

    css = """
<style>
.rot-wrap{
  display:flex; gap:.6rem; align-items:center; flex-wrap:wrap; margin:.25rem 0 .6rem;
}
.rot-title{
  font-weight:700; font-size:.95rem; color:var(--col-text, #e5e7eb); opacity:.95; margin-right:.4rem;
}
.rot-spark{
  display:flex; flex-direction:column; align-items:center; gap:.25rem;
}
.rot-bar{
  height:10px; border-radius:8px;
  background-color: var(--col-accent, #60a5fa);
  background-image: linear-gradient(90deg,
    var(--col-accent, #60a5fa),
    var(--col-accent2, #3b82f6)
  );
  box-shadow:0 0 6px rgba(96,165,250,.4);
}
.rot-lbl{
  font-size:.76rem; color:var(--col-subtext, #d1d5db); opacity:.9;
}
.rot-spark .rot-lbl::after{
  content:"";
  display:block; width:100%; height:1px; margin-top:.12rem;
  background: var(--col-panel-border, rgba(255,255,255,.14));
  opacity:.45;
}
</style>
"""
    html = [css, "<div class='rot-wrap'>", f"<div class='rot-title'>{title}</div>"]
    html.extend(cells)
    html.append("</div>")
    return "".join(html)

# --- CSS for rotation-combo tiles ---
st.markdown(
    """
<style>
.rot-combo-row{
  display:flex; flex-wrap:wrap; gap:.75rem;
  margin:.3rem 0 .8rem;
}
.rot-combo-tile{
  flex:0 0 260px;
  border-radius:.8rem;
  padding:.5rem .7rem;
  background: var(--col-panel-soft, rgba(17,24,39,.06));
  border:1px solid var(--col-panel-border, rgba(148,163,184,.35));
}
.rot-combo-title{
  font-weight:700;
  font-size:.9rem;
  margin-bottom:.25rem;
  color:var(--col-text, #e5e7eb);
}
.rot-combo-body{
  font-size:.82rem;
  color:var(--col-subtext, #cbd5e1);
  line-height:1.3;
}
</style>
""",
    unsafe_allow_html=True,
)


def _rot_stats_for_team(events_df: pd.DataFrame, team_sym: str) -> tuple[dict, dict]:
    """
    Zwraca (so_map, bp_map) gdzie mapy: {setterAt(1-6): (att, wins, pct)}.
    Uwaga: wybór kolumny setterAt zależy od strony (home/away).
    """
    if events_df is None or events_df.empty:
        d = {i: (0, 0, 0.0) for i in range(1, 7)}
        return d, d
    ev = events_df.copy()
    # SO: zespół zaczyna przyjęciem
    so = ev[ev["receiving_team"] == team_sym].copy()
    if team_sym == "*":
        so["setterAt_use"] = so["home_setterAt"]
    else:
        so["setterAt_use"] = so["away_setterAt"]
    # BP: zespół zaczyna zagrywką
    bp = ev[ev["serving_team"] == team_sym].copy()
    if team_sym == "*":
        bp["setterAt_use"] = bp["home_setterAt"]
    else:
        bp["setterAt_use"] = bp["away_setterAt"]

    def _agg(x):
        if x.empty:
            return {i: (0, 0, 0.0) for i in range(1, 7)}
        g = (
            x.assign(win=(x["point"] == team_sym).astype(int))
            .groupby("setterAt_use", observed=True)["win"]
            .agg(att="count", wins="sum")
            .reset_index()
        )
        out = {i: (0, 0, 0.0) for i in range(1, 7)}
        for _, r in g.iterrows():
            try:
                at = int(r["setterAt_use"])
            except (KeyError, TypeError, ValueError):
                continue
            att = int(r["att"])
            w = int(r["wins"])
            pct = round(100.0 * w / att, 1) if att else 0.0
            if 1 <= at <= 6:
                out[at] = (att, w, pct)
        return out

    return _agg(so), _agg(bp)


# ===== New helpers: rotation-combo summary and renderer =====
def _rotation_combo_summary(
    plays_df: pd.DataFrame,
    events_df: pd.DataFrame,
    team_name: str,
    phase: str = "SO",
    min_attempts: int = 1,
) -> pd.DataFrame:
    """
    Zwraca tabelę z kombinacjami per rotacja dla danego zespołu w danej fazie:
    ['rotation','combination','attempts','kills','eff_pct'].

    Logika:
      • budujemy events_df (jeśli trzeba)
      • wybieramy wymiany, w których zespół jest w fazie SO/BP
      • dla każdej takiej wymiany bierzemy PIERWSZY atak tej drużyny jako K1
      • rotacja pochodzi z kolumn home_setterAt/away_setterAt z events_df
      • kombinacja z ensure_combo_columns(df)['combination']
    """
    if plays_df is None or getattr(plays_df, "empty", True):
        st.write("DEBUG rotacje:", team_name, "– plays_df empty")
        return pd.DataFrame()

    # Upewnij się, że mamy kolumnę combination
    d = ensure_combo_columns(plays_df)

    # Zbuduj events_df jeśli nie przyszło z cache
    if events_df is None or getattr(events_df, "empty", True):
        try:
            events_df = build_events_df(d)
        except (TypeError, ValueError, KeyError, pd.errors.ParserError) as e:
            st.write("DEBUG rotacje:", team_name, "– build_events_df error:", e)
            return pd.DataFrame()

    if events_df is None or events_df.empty:
        st.write("DEBUG rotacje:", team_name, "– events_df empty")
        return pd.DataFrame()

    # symbol zespołu: "*" (home) lub "a" (away)
    try:
        team_sym = team_symbol_from_name(d, team_name)
    except (KeyError, AttributeError, TypeError, ValueError, IndexError) as e:
        st.write("DEBUG rotacje:", team_name, "– team_symbol_from_name error:", e)
        team_sym = "*"

    ev = events_df.copy()

    # Wybór fazy: SO – drużyna zaczyna przyjęciem, BP – zagrywką
    phase = (phase or "SO").upper()
    if phase == "BP":
        ev_phase = ev[ev["serving_team"] == team_sym].copy()
    else:
        ev_phase = ev[ev["receiving_team"] == team_sym].copy()

    if ev_phase.empty:
        st.write("DEBUG rotacje:", team_name, phase, "– brak wymian w tej fazie")
        return pd.DataFrame()

    # Rotacja rozgrywającego na poziomie wymiany
    if team_sym == "*":
        ev_phase["rotation"] = ev_phase.get("home_setterAt")
    else:
        ev_phase["rotation"] = ev_phase.get("away_setterAt")

    ev_phase["rotation"] = pd.to_numeric(ev_phase["rotation"], errors="coerce")
    ev_phase = ev_phase[(ev_phase["rotation"] >= 1) & (ev_phase["rotation"] <= 6)]
    if ev_phase.empty:
        st.write("DEBUG rotacje:", team_name, phase, "– brak rotacji 1–6")
        return pd.DataFrame()

    ex_ids = ev_phase["exchange_id"].dropna().unique().tolist()
    if not ex_ids:
        st.write("DEBUG rotacje:", team_name, phase, "– brak exchange_id po filtrze fazy")
        return pd.DataFrame()

    # Ataki tej drużyny w wymianach z wybranej fazy
    dA = d[
        (d["skill"] == "A")
        & (d["team"] == team_sym)
        & (d["exchange_id"].isin(ex_ids))
    ].copy()
    st.write(
        "DEBUG rotacje:", team_name, phase,
        "| ataki w fazie:", len(dA), "| wymiany w fazie:", len(ex_ids)
    )
    if dA.empty:
        return pd.DataFrame()

    # Pierwszy atak w wymianie = K1
    dA = dA.sort_values(
        ["exchange_id", "play_in_exchange"], kind="mergesort"
    )
    dA_first = (
        dA.groupby("exchange_id", observed=True)
        .head(1)
        .reset_index(drop=True)
    )

    # Dołącz rotację z tabeli wymian
    ev_phase_idx = ev_phase[["exchange_id", "rotation"]].drop_duplicates()
    dA_first = dA_first.merge(ev_phase_idx, on="exchange_id", how="left")

    dA_first["rotation"] = pd.to_numeric(dA_first["rotation"], errors="coerce")
    dA_first = dA_first[(dA_first["rotation"] >= 1) & (dA_first["rotation"] <= 6)]
    dA_first = dA_first.dropna(subset=["rotation", "combination"])
    st.write("DEBUG dA_first rows:", team_name, phase, len(dA_first))
    if dA_first.empty:
        return pd.DataFrame()

    # Podgląd danych wejściowych do kafelków (rotacja + kombinacja)
    try:
        st.dataframe(
            dA_first[
                ["setNumber", "exchange_id", "rotation", "combination", "effect"]
            ].head(20),
            height=260,
        )
    except (KeyError, RuntimeError, TypeError, ValueError):
        pass

    g = (
        dA_first.groupby(["rotation", "combination"], observed=True)["effect"]
        .agg(attempts="size", kills=lambda s: int((s == "#").sum()))
        .reset_index()
    )
    if g.empty:
        st.write("DEBUG rotacje:", team_name, phase, "– groupby empty")
        return pd.DataFrame()

    g["eff_pct"] = (100.0 * g["kills"] / g["attempts"]).round(1)
    g = g[g["attempts"] >= min_attempts].copy()
    if g.empty:
        st.write("DEBUG rotacje:", team_name, phase, "– wszystko odrzucone przez min_attempts")
        return pd.DataFrame()

    g = g.sort_values(["rotation", "attempts"], ascending=[True, False])
    st.write("DEBUG summary rows:", team_name, phase, len(g))
    return g


def _render_rotation_combo_tiles(summary_df: pd.DataFrame, phase_label: str) -> None:
    """Rysuje kafelki 'rot X – K1C (próby, skuteczność)' dla podanego zestawienia."""
    if summary_df is None or summary_df.empty:
        st.caption(f"{phase_label}: brak danych kombinacji per rotacja.")
        return
    try:
        rot_vals = (
            summary_df["rotation"].dropna().astype(int).sort_values().unique().tolist()
        )
    except (KeyError, TypeError, ValueError) as e:
        st.caption(f"{phase_label}: problem z danymi rotacji ({e}).")
        return

    parts = ["<div class='rot-combo-row'>"]
    for rot in rot_vals:
        sub = summary_df[summary_df["rotation"] == rot]
        if sub.empty:
            continue
        lines = []
        for _, r in sub.iterrows():
            comb = html_escape(str(r.get("combination", "")))
            att = int(r.get("attempts", 0) or 0)
            eff = float(r.get("eff_pct", 0.0) or 0.0)
            lines.append(f"{comb} • {att} próby • {eff:.1f}%")
        if not lines:
            continue
        body = "<br>".join(lines)
        parts.append(
            f"<div class='rot-combo-tile'>"
            f"<div class='rot-combo-title'>rot {int(rot)} – {phase_label}</div>"
            f"<div class='rot-combo-body'>{body}</div>"
            f"</div>"
        )
    parts.append("</div>")
    html_block = "".join(parts)
    st.markdown(html_block, unsafe_allow_html=True)


def ensure_combo_columns(df_in: pd.DataFrame) -> pd.DataFrame:
    """
    Upewnia się, że w df jest sensownie uzupełniona kolumna 'combination'.

    Źródła (w tej kolejności):
      1) istniejąca kolumna 'combination' (nie nadpisujemy nie-NaN)
      2) 'code'
      3) 'custom'

    W każdym z pól szukamy wzorca kombinacji (X5, V6, PP, PR, K1, K7, itp.).
    """
    if df_in is None or df_in.empty:
        return df_in

    df2 = df_in.copy()

    # Upewnij się, że kolumna istnieje
    if "combination" not in df2.columns:
        df2["combination"] = pd.NA

    # Regex dopasowujący typowe kody: X5, X6, X1, X2, XC, XP, XB, X7, X8, V5, V6, VC, PP, PR, KE, K1, K2, K7
    pat = re.compile(r"(X[12568C]|V[56C]|XP|XB|XC|X7|X8|X1|X2|PP|PR|KE|K1|K2|K7)")

    def _pick_from_row(row):
        # Jeżeli już mamy kombinację – zostaw ją
        existing = row.get("combination", pd.NA)
        if existing is not None and not pd.isna(existing) and str(existing).strip():
            return existing
        # Spróbuj z code, potem custom
        for col_name in ("code", "custom"):
            val = row.get(col_name, None)
            if val is None or (isinstance(val, float) and pd.isna(val)):
                continue
            s = str(val).upper()
            m = pat.search(s)
            if m:
                return m.group(1)
        return pd.NA

    mask = df2["combination"].isna() | (df2["combination"].astype(str).str.strip() == "")
    if mask.any():
        df2.loc[mask, "combination"] = df2.loc[mask].apply(_pick_from_row, axis=1)

    return df2


def combo_overuse_underuse(
    df_in: pd.DataFrame, team_name: str, *, min_attempts: int = 8
) -> tuple[list[str], list[str]]:
    """
    Zwraca (recs_overuse, recs_underuse) jako listy krótkich rekomendacji tekstowych.
    Overuse: udział >= 18% i skuteczność < średnia zespołu - 5pp
    Underuse: udział <= 8% i skuteczność > średnia zespołu + 5pp
    """
    if df_in is None or df_in.empty:
        return [], []
    d = ensure_combo_columns(df_in)
    d = d[(d["team_name"] == team_name) & (d["skill"] == "A")].copy()
    if d.empty:
        return [], []
    tot = len(d)
    team_kill = int((d["effect"] == "#").sum())
    team_pct = round(100.0 * team_kill / tot, 1) if tot else 0.0
    g = (
        d.groupby("combination", observed=True)["effect"]
        .agg(attempts="size", kills=lambda s: int((s == "#").sum()))
        .reset_index()
    )
    if g.empty:
        return [], []
    g["pct"] = (100.0 * g["kills"] / g["attempts"]).round(1)
    g["share"] = (100.0 * g["attempts"] / tot).round(1)
    g = g[g["attempts"] >= min_attempts].copy()
    if g.empty:
        return [], []
    over = g[(g["share"] >= 18.0) & (g["pct"] <= team_pct - 5.0)].sort_values(
        ["share"], ascending=False
    )
    under = (
        g[(g["share"] <= 8.0) & (g["pct"] >= team_pct + 5.0)].sort_values(
            ["pct"], descending=False
        )
        if False
        else g[(g["share"] <= 8.0) & (g["pct"] >= team_pct + 5.0)].sort_values(
            ["pct"], ascending=False
        )
    )
    rec_over = [
        f"Zmniejsz {r['combination']} (udział {r['share']}%, {r['pct']}% < zesp. {team_pct}%)"
        for _, r in over.iterrows()
    ]
    rec_under = [
        f"Rozważ {r['combination']} (udział {r['share']}%, {r['pct']}% > zesp. {team_pct}%)"
        for _, r in under.iterrows()
    ]
    return rec_over[:3], rec_under[:3]


def render_rotation_sparklines(plays_df: pd.DataFrame, team_list: list[str]):
    """Renderuje dwa zestawy sparków (SO i BP) + kafelki kombinacji per rotacja dla każdej drużyny."""
    if plays_df is None or plays_df.empty or not team_list:
        return
    ev = build_events_df_cached(_df_json_cached(plays_df))
    if ev is None or ev.empty:
        st.info("Brak danych wymian do rotacji.")
        return
    for t in team_list:
        sym = team_symbol_from_name(plays_df, t)
        so_map, bp_map = _rot_stats_for_team(ev, sym)
        st.markdown(f"#### {t} – Rotacje")
        _components.html(
            _rotation_sparklines_html(so_map, title="SO% (1–6) – najgorsza obramowana"),
            height=70,
        )
        _components.html(
            _rotation_sparklines_html(bp_map, title="BP% (1–6) – najgorsza obramowana"),
            height=70,
        )
        # Nowe kafelki: jakie kombinacje są grane w SO per rotacja (K1)
        try:
            so_summary = _rotation_combo_summary(
                plays_df, ev, team_name=t, phase="SO"
            )
            _render_rotation_combo_tiles(so_summary, phase_label="SO (K1)")
        except (TypeError, ValueError, KeyError, pd.errors.ParserError, RuntimeError) as e:
            st.caption(f"SO (K1) – błąd przy kafelkach rotacji: {e}")


def render_combo_overuse_panel(
    plays_df: pd.DataFrame, team_list: list[str], *, min_attempts: int = 8
):
    """Pokazuje krótkie rekomendacje overuse/underuse kombinacji dla każdej drużyny."""
    if plays_df is None or plays_df.empty or not team_list:
        return
    dfA = plays_df[plays_df["skill"] == "A"].copy()
    if dfA.empty:
        st.info("Brak ataków do analizy kombinacji.")
        return
    dfA = ensure_combo_columns(dfA)
    st.markdown("### 📊 Overuse / Underuse kombinacji (rekomendacje)")
    for t in team_list:
        over, under = combo_overuse_underuse(dfA, t, min_attempts=min_attempts)
        if not over and not under:
            st.markdown(
                f"**{t}** – brak silnych sygnałów (stabilność prób/min. {min_attempts})."
            )
            continue
        st.markdown(f"**{t}**")
        if over:
            st.markdown("• " + "<br>• ".join(over), unsafe_allow_html=True)
        if under:
            st.markdown(
                "<span style='opacity:.85'>• " + "<br>• ".join(under) + "</span>",
                unsafe_allow_html=True,
            )


# ===== Helper: Analyze long rallies for repeated same-player attack patterns =====
def analyze_long_rally_repeats(
    plays_df: pd.DataFrame,
    team_focus: list[str] | None = None,
    min_length: int = 8,
    min_attacks: int = 2,
) -> pd.DataFrame:
    """
    Szuka długich wymian, w których ten sam zawodnik atakuje powtarzalnie
    w sekwencji SO -> K1 / K1 -> K2 z tą samą kombinacją.

    Zwraca tabelę z kolumnami:
      ['Set','Wymiana','Długość wymiany','Ataki (liczba)','Pattern','Sekwencja (SO/K1/K2)']
    """
    if plays_df is None or getattr(plays_df, "empty", True):
        return pd.DataFrame()

    # Upewnij się, że mamy kombinacje i events (SO/BP) dla określenia drużyny przyjmującej
    d = ensure_combo_columns(plays_df)
    try:
        ev = build_events_df_cached(_df_json_cached(d))
    except (TypeError, ValueError, KeyError, pd.errors.ParserError):
        ev = build_events_df(d)

    if ev is None or ev.empty:
        return pd.DataFrame()

    # Ustal domyślny fokus (np. Aluron) jeśli nie podano nic innego
    if not team_focus:
        team_focus = [ALURON_NAME]
    team_focus = [str(t) for t in team_focus]

    ev_idx = ev.set_index("exchange_id")
    out_rows: list[dict] = []

    for ex_id, g in d.groupby("exchange_id", observed=True):
        if ex_id not in ev_idx.index:
            continue
        g_sorted = g.sort_values(
            ["setNumber", "exchange_id", "play_in_exchange"], kind="mergesort"
        )
        # Filtrowanie po długości wymiany / liczbie ataków
        total_len = int(g_sorted.shape[0])
        atk_cnt = int((g_sorted["skill"] == "A").sum())
        if total_len < min_length and atk_cnt < min_attacks:
            continue

        ev_row = ev_idx.loc[ex_id]
        rec_sym = ev_row.get("receiving_team")

        # Zbierz meta-informacje o atakach dla drużyn z team_focus będących po stronie przyjmującej
        meta = []
        so_used = False
        k_idx = 0
        for _, r in g_sorted[g_sorted["skill"] == "A"].iterrows():
            team_sym = r.get("team")
            tname = str(r.get("team_name") or "")
            if tname not in team_focus:
                continue
            if team_sym != rec_sym:
                continue  # patrzymy tylko na stronę przyjmującą w tej wymianie

            if not so_used:
                lab = "SO"
                so_used = True
            else:
                k_idx += 1
                lab = f"K{k_idx}"

            # Kombinacja rozszerzona o strefę końcową (np. X5 + endZone 5 -> X55)
            comb_base = str(r.get("combination") or "")
            endz = r.get("endZone")
            comb_full = comb_base
            try:
                if comb_base and endz is not None and not pd.isna(endz):
                    comb_full = f"{comb_base}{int(endz)}"
            except (TypeError, ValueError):
                comb_full = comb_base

            meta.append(
                {
                    "label": lab,
                    "team_name": tname,
                    "player": str(r.get("player_fullname") or "—"),
                    "comb": comb_full,
                    "effect": str(r.get("effect") or ""),
                }
            )

        if len(meta) < 2:
            continue

        def _same(a: dict, b: dict) -> bool:
            return (
                a["team_name"] == b["team_name"]
                and a["player"] == b["player"]
                and a["comb"] == b["comb"]
            )

        flags = []
        after_error = False
        after_block = False
        rep_player = None
        rep_team = None
        rep_comb = None

        # SO -> K1 ten sam zawodnik + kombinacja
        if (
            len(meta) >= 2
            and meta[0]["label"] == "SO"
            and meta[1]["label"].startswith("K")
        ):
            if _same(meta[0], meta[1]):
                # kontekst: co było przed powtórką (błąd / blok)
                prev_eff = meta[0].get("effect", "")
                if prev_eff == "=":
                    after_error = True
                elif prev_eff == "/":
                    after_block = True
                if rep_player is None:
                    rep_player = meta[0]["player"]
                    rep_team = meta[0]["team_name"]
                    rep_comb = meta[0]["comb"]
                flags.append(
                    f"SO→{meta[1]['label']}: {meta[0]['player']} {meta[0]['comb']} ({meta[0]['team_name']})"
                )

        # K1 -> K2 ten sam zawodnik + kombinacja
        if (
            len(meta) >= 3
            and meta[1]["label"].startswith("K")
            and meta[2]["label"].startswith("K")
        ):
            if _same(meta[1], meta[2]):
                prev_eff = meta[1].get("effect", "")
                if prev_eff == "=":
                    after_error = True
                elif prev_eff == "/":
                    after_block = True
                if rep_player is None:
                    rep_player = meta[1]["player"]
                    rep_team = meta[1]["team_name"]
                    rep_comb = meta[1]["comb"]
                flags.append(
                    f"{meta[1]['label']}→{meta[2]['label']}: {meta[1]['player']} {meta[1]['comb']} ({meta[1]['team_name']})"
                )

        if not flags:
            continue

        # Kontekst tekstowy: czy powtórka nastąpiła po błędzie lub po bloku
        context_bits = []
        if after_error:
            context_bits.append("po błędzie ataku")
        if after_block:
            context_bits.append("po zablokowanym ataku")
        context = " | ".join(context_bits)

        pattern_note = " | ".join(flags)
        seq = " | ".join(
            f"{m['label']}: {m['player']} {m['comb']}{m['effect']}" for m in meta
        )

        out_rows.append(
            {
                "Set": (
                    int(g_sorted["setNumber"].iloc[0])
                    if "setNumber" in g_sorted.columns
                    else pd.NA
                ),
                "Wymiana": ex_id,
                "Długość wymiany": total_len,
                "Ataki (liczba)": atk_cnt,
                "Pattern": pattern_note,
                "Kontekst": context,
                "Gracz (powtórka)": rep_player or "",
                "Zespół (powtórka)": rep_team or "",
                "Kombinacja (powtórka)": rep_comb or "",
                "AfterError": after_error,
                "AfterBlock": after_block,
                "Sekwencja (SO/K1/K2)": seq,
            }
        )

    if not out_rows:
        return pd.DataFrame()

    return pd.DataFrame(out_rows).sort_values(["Set", "Wymiana"], ignore_index=True)


def render_top3_pin(
    df: pd.DataFrame, teams: list[str], win_now: int = 12, win_prev: int = 12
):
    """Wyświetla pasek #Top3 najważniejszych zmian (pin)."""
    if df.empty or not teams:
        return
    insights = []
    for t in teams:
        # Oblicz kluczowe wskaźniki dla A/R/S/B
        for sk, label in [
            ("A", "atak"),
            ("R", "przyjęcie"),
            ("S", "zagrywka"),
            ("B", "blok"),
        ]:
            d = df[(df["team_name"] == t) & (df["skill"] == sk)].copy()
            if len(d) < (win_now + win_prev):
                continue
            d = d.sort_values(
                ["setNumber", "exchange_id", "play_in_exchange"], kind="mergesort"
            )
            now = d.tail(win_now)
            prev = d.iloc[-(win_now + win_prev) : -win_now]
            if sk == "R":
                now_good = (now["effect"].isin(["#", "+"])).sum()
                prev_good = (prev["effect"].isin(["#", "+"])).sum()
            else:
                now_good = (now["effect"] == "#").sum()
                prev_good = (prev["effect"] == "#").sum()
            now_pct = round(100.0 * now_good / len(now), 1) if len(now) else 0.0
            prev_pct = round(100.0 * prev_good / len(prev), 1) if len(prev) else 0.0
            delta = now_pct - prev_pct
            if abs(delta) >= 8 and len(now) >= 6:
                emoji = "📈" if delta > 0 else "📉"
                insights.append(f"{emoji} {t} {label} {now_pct}% (Δ{delta:+.1f} pp)")
        # Sprawdź SO/BP na poziomie wymian
        try:
            ev = build_events_df_cached(_df_json_cached(df))
            sobp = _so_bp_windows(ev, df, t, win_now, win_prev)
            for key, lab in [("SO", "SO"), ("BP", "BP")]:
                (ng, nt, npct), (pg, pt, ppct) = sobp[key]
                delta = npct - ppct
                if abs(delta) >= 8 and nt >= 6:
                    emoji = "⚡️" if delta > 0 else "🧊"
                    insights.append(f"{emoji} {t} {lab} {npct}% (Δ{delta:+.1f} pp)")
        except (TypeError, ValueError, KeyError, pd.errors.ParserError, AttributeError, IndexError):
            pass
    # Sortuj i wybierz top3 po absolutnej wartości Δ
    scored = sorted(
        insights,
        key=lambda x: abs(float(x.split("Δ")[-1].replace("pp", "").strip()[:-1])),
        reverse=True,
    )
    top3 = scored[:3]
    if not top3:
        return
    st.markdown(
        f"<div style='background:var(--col-panel-soft);border:1px solid var(--col-panel-border);"
        f"padding:0.4rem 0.6rem;border-radius:8px;margin-bottom:0.5rem;"
        f"display:flex;justify-content:space-around;'>"
        + "".join(
            [
                f"<div style='font-size:0.9rem;color:var(--col-text);font-weight:700;'>{t}</div>"
                for t in top3
            ]
        )
        + "</div>",
        unsafe_allow_html=True,
    )


def render_focus_board(
    plays_df: pd.DataFrame, team_list: list[str], n_now: int, n_prev: int, delta_pp: int
):
    """Wypisz na głównej tablicę 'Coach Radar' + dymki zmian (A/R/S/B + SO/BP)."""
    global _coach_radar_rendered
    if plays_df is None or plays_df.empty or not team_list:
        return
    if _coach_radar_rendered:
        return
    _coach_radar_rendered = True

    # Zbuduj events_df raz na potrzeby SO/BP
    try:
        ev = build_events_df_cached(_df_json_cached(plays_df))
    except (TypeError, ValueError, KeyError, pd.errors.ParserError):
        ev = build_events_df(plays_df)

    st.markdown("## 🎯 Coach Radar (ostatnie sekwencje)")
    st.caption(
        f"A/R/S/B = ostatnie {n_now} akcji danej umiejętności, "
        f"SO/BP = ostatnie {n_now} wymian. Porównanie do poprzednich {n_prev}."
    )

    for team in team_list:
        st.markdown(f"### {team}")
        cA, cR, cS, cB = st.columns(4)

        # A / R / S / B – okna TERAZ vs WCZEŚNIEJ
        for sk, label, col in [
            ("A", "Atak", cA),
            ("R", "Przyjęcie", cR),
            ("S", "Zagrywka", cS),
            ("B", "Blok", cB),
        ]:
            try:
                win_map = _window_now_prev(plays_df, team, sk, n_now, n_prev)
                (now_good, now_tot, now_pct) = win_map["now"]
                (prev_good, prev_tot, prev_pct) = win_map["prev"]
            except (KeyError, TypeError, ValueError, IndexError):
                now_good = now_tot = prev_good = prev_tot = 0
                now_pct = prev_pct = 0.0

            delta = now_pct - prev_pct
            delta_txt = f"{delta:+.1f} pp"

            # Podstawowa metryka
            col.metric(label, f"{now_pct:.1f}%", delta_txt)

            # Krótki opis pod metryką
            if now_tot or prev_tot:
                trend = "stabilnie"
                if abs(delta) >= delta_pp:
                    trend = "poprawa" if delta > 0 else "spadek"
                col.caption(
                    f"Teraz: {now_pct:.1f}% ({now_good}/{now_tot}) • "
                    f"Wcześniej: {prev_pct:.1f}% ({prev_good}/{prev_tot}) – {trend}"
                )
            else:
                col.caption("Za mało akcji do wiarygodnej oceny.")

        # SO / BP – okna TERAZ vs WCZEŚNIEJ na poziomie wymian
        try:
            sobp = _so_bp_windows(ev, plays_df, team, n_now, n_prev)
        except (KeyError, TypeError, ValueError, IndexError):
            sobp = {"SO": ((0, 0, 0.0), (0, 0, 0.0)), "BP": ((0, 0, 0.0), (0, 0, 0.0))}

        cSO, cBP = st.columns(2)
        for key, label, col in [
            ("SO", "Side-out", cSO),
            ("BP", "Break point", cBP),
        ]:
            try:
                (ng, nt, npct), (pg, pt, ppct) = sobp.get(
                    key, ((0, 0, 0.0), (0, 0, 0.0))
                )
            except (KeyError, TypeError, ValueError, IndexError):
                ng = nt = pg = pt = 0
                npct = ppct = 0.0

            dlt = npct - ppct
            dlt_txt = f"{dlt:+.1f} pp"
            col.metric(label, f"{npct:.1f}%", dlt_txt)
            if nt or pt:
                trend = "stabilnie"
                if abs(dlt) >= delta_pp:
                    trend = "poprawa" if dlt > 0 else "spadek"
                col.caption(
                    f"Teraz: {npct:.1f}% ({ng}/{nt}) • "
                    f"Wcześniej: {ppct:.1f}% ({pg}/{pt}) – {trend}"
                )
            else:
                col.caption("Brak wystarczającej liczby wymian.")

        st.divider()


# ===== UI – SIDEBAR & DANE =====
st.sidebar.header("Filtry")
vsm_path_raw = st.sidebar.text_input("Ścieżka do pliku .vsm", value=DEFAULT_VSM_PATH)
vsm_path = _sanitize_vsm_path(vsm_path_raw)

_season_default_dir = DEFAULT_SCOUT_DIR
if not _season_default_dir:
    try:
        _season_default_dir = str(_PathFS(vsm_path).expanduser().resolve().parent)
    except (OSError, RuntimeError, ValueError):
        _season_default_dir = str(_PathFS.home())

st.sidebar.markdown("### 📚 Baza sezonu (VSM)")
season_scout_dir = st.sidebar.text_input(
    "Folder scoutów sezonu",
    value=str(st.session_state.get("SEASON_SCOUT_DIR", _season_default_dir)),
    key="season_scout_dir_input",
)
st.session_state["SEASON_SCOUT_DIR"] = season_scout_dir
season_scout_dir_norm = _season_root_norm(season_scout_dir)
_scan_n, _scan_ok = _season_quick_scan_info(season_scout_dir_norm)
if not _scan_ok:
    st.sidebar.warning(f"Folder nie istnieje lub brak dostępu: {season_scout_dir_norm}")
else:
    st.sidebar.caption(f"Wykryte pliki VSM: {_scan_n}")

_rebuild_req_key = "SEASON_REBUILD_REQUESTED"
_bootstrap_key = "SEASON_BOOTSTRAP_DONE"
if (
    _scan_ok
    and _scan_n > 0
    and not bool(st.session_state.get(_rebuild_req_key, False))
    and not bool(st.session_state.get(_bootstrap_key, False))
):
    # First-run self-heal: if there is no season DB yet, request one build automatically.
    try:
        _db_missing = (not _SEASON_PLAYER_DB.exists()) or (not _SEASON_FILES_DB.exists())
    except (OSError, PermissionError, RuntimeError):
        _db_missing = True
    if _db_missing:
        st.session_state[_rebuild_req_key] = True
    st.session_state[_bootstrap_key] = True

if st.sidebar.button("🔁 Odśwież bazę sezonu"):
    st.session_state[_rebuild_req_key] = True

if bool(st.session_state.get(_rebuild_req_key, False)):
    if not _scan_ok or _scan_n <= 0:
        st.sidebar.error("Brak plików .vsm w folderze. Sprawdź ścieżkę folderu scoutów.")
        st.session_state[_rebuild_req_key] = False
    else:
        # Freeze auto-refresh via internal flag (safe; no direct widget-state mutation).
        st.session_state["SEASON_REBUILD_RUNNING"] = True
        try:
            t0 = _dt.datetime.now()
            with st.spinner(f"Buduję bazę sezonową z folderu VSM ({_scan_n} plików)..."):
                _sp, _sr, _sf = _season_build_database(season_scout_dir_norm)
                _season_save_database(_sp, _sr, _sf)
            dt_s = int((_dt.datetime.now() - t0).total_seconds())
            _ok = int((_sf.get("status", pd.Series(dtype=object)).astype(str) == "ok").sum()) if _sf is not None and not _sf.empty else 0
            _err = int((_sf.get("status", pd.Series(dtype=object)).astype(str) == "error").sum()) if _sf is not None and not _sf.empty else 0
            _emp = int((_sf.get("status", pd.Series(dtype=object)).astype(str) == "empty").sum()) if _sf is not None and not _sf.empty else 0
            st.session_state["SEASON_LAST_BUILD_MSG"] = (
                f"Baza gotowa w {dt_s}s: mecze={int(_sf['match_id'].nunique()) if _sf is not None and not _sf.empty and 'match_id' in _sf.columns else 0}, "
                f"zawodnicy={int(len(_sp)) if _sp is not None else 0}, rotacje={int(len(_sr)) if _sr is not None else 0}, "
                f"statusy ok/error/empty={_ok}/{_err}/{_emp}"
            )
            st.session_state[_rebuild_req_key] = False
            if hasattr(st, "rerun"):
                st.rerun()
            elif hasattr(st, "experimental_rerun"):
                st.experimental_rerun()
        finally:
            st.session_state["SEASON_REBUILD_RUNNING"] = False

_season_players_db, _season_rot_db, _season_files_db = _season_load_database(season_scout_dir_norm)
try:
    _m_cnt = int(_season_files_db["match_id"].nunique()) if not _season_files_db.empty and "match_id" in _season_files_db.columns else 0
    _ok_cnt = int((_season_files_db.get("status", pd.Series(dtype=object)).astype(str) == "ok").sum()) if not _season_files_db.empty else 0
    st.sidebar.caption(f"Baza: {_m_cnt} meczów ({_ok_cnt} OK) • folder: {season_scout_dir_norm}")
    _last_msg = str(st.session_state.get("SEASON_LAST_BUILD_MSG", "")).strip()
    if _last_msg:
        st.sidebar.success(_last_msg)
except (KeyError, AttributeError, TypeError, ValueError):
    st.sidebar.caption("Baza sezonu: brak danych (kliknij Odśwież).")

# 1) wczytaj dane -> df (cache po mtime/rozmiarze)
_sig = _file_signature(vsm_path)
df = load_vsm_actions_cached(_sig, vsm_path)
if df.empty:
    st.warning("Brak akcji w pliku VSM lub niepoprawna ścieżka.")
    st.stop()

# Ustal nazwy drużyn na podstawie danych z pliku
try:
    _teams_present = df["team_name"].dropna().astype(str).unique().tolist()
except (KeyError, AttributeError, TypeError, ValueError):
    _teams_present = []

if len(_teams_present) >= 2:
    # zakładamy, że pierwszy to gospodarz, drugi to goście
    name_star = _teams_present[0]
    name_away = _teams_present[1]
elif len(_teams_present) == 1:
    # tylko jedna drużyna w danych (np. fragment meczu lub trening)
    if _teams_present[0] == ALURON_NAME:
        name_star = ALURON_NAME
        name_away = "Przeciwnik"
    else:
        name_star = _teams_present[0]
        name_away = ALURON_NAME
else:
    # fallback – nie powinno się zdarzyć przy poprawnym pliku
    name_star = "HOME"
    name_away = "AWAY"


# --- Tryb FOKUS: szybkie wyłapywanie zmian w formie dymków/Δ ---
with st.sidebar:
    st.markdown("## 🔎 Tryb FOKUS")
    focus_mode = st.checkbox("Włącz tryb FOKUS (skrót wniosków)", value=True)
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        win_now = st.slider(
            "Okno TERAZ", 6, 30, 12, help="Ile ostatnich akcji wliczać do metryk TERAZ."
        )
    with col_f2:
        win_prev = st.slider(
            "Okno WCZEŚNIEJ",
            6,
            30,
            12,
            help="Ile akcji tuż przed TERAZ wliczać do porównania.",
        )
    delta_thresh = st.slider(
        "Próg alarmu Δ (pp)",
        5,
        30,
        12,
        help="Minimalna zmiana w p.p., aby pokazać alert.",
    )

#
# 2) ustaw opcje filtrów na podstawie df
set_options = sorted(df["setNumber"].dropna().unique().tolist())
team_options = sorted(df["team_name"].dropna().unique().tolist())

#
# Proste domyślne filtry (bez synchronizacji z URL)
set_filter = st.sidebar.multiselect("Set", set_options, default=set_options)
team_filter = st.sidebar.multiselect(
    "Team",
    team_options,
    default=team_options,
)
# Przycisk czyszczący historię serwisów do Aluron + aktualny skład
if st.sidebar.button("🧹 Wyczyść historię serwisów (Aluron + aktualny skład)"):
    try:
        _aluron_players = (
            df.loc[df["team_name"] == ALURON_NAME, "player_fullname"]
            .dropna()
            .astype(str)
            .unique()
            .tolist()
        )
        _prune_serve_history([ALURON_NAME], allowed_players=_aluron_players)
        st.sidebar.success(
            "Historia prędkości ograniczona do Aluronu i aktualnego składu."
        )
    except (OSError, PermissionError, KeyError, AttributeError, TypeError, ValueError) as _e_prune:
        st.sidebar.warning(f"Nie udało się wyczyścić historii: {_e_prune}")
player_filter = st.sidebar.selectbox(
    "Zawodnik (opcjonalnie)",
    ["(wszyscy)"] + sorted(df["player_fullname"].dropna().unique().tolist()),
    index=0,
)

# 3) zbuduj filtered
filtered = df[df["setNumber"].isin(set_filter)].copy()
if team_filter:
    filtered = filtered[filtered["team_name"].isin(team_filter)]
if player_filter and player_filter != "(wszyscy)":
    filtered = filtered[filtered["player_fullname"] == player_filter]

# Refresh lookup for global "team -> Nr" replacement in player tables.
try:
    st.session_state["_player_nr_lookup"] = _build_player_number_lookup(df)
except (KeyError, AttributeError, TypeError, ValueError):
    st.session_state["_player_nr_lookup"] = {}

# upewnij się, że 'serve_speed' jest dostępne w filtered
if "serve_speed" not in filtered.columns and "serve_speed" in df.columns:
    try:
        filtered["serve_speed"] = df.loc[filtered.index, "serve_speed"]
    except (KeyError, IndexError, TypeError, ValueError):
        filtered["serve_speed"] = np.nan
        
if str(st.session_state.get("VIEW_MODE")) == "ONE SCREEN (Bench)":
    render_bench_one_screen(
        filtered,
        focus_team=team_name if "team_name" in globals() else None,
        set_filter=set_filter if "set_filter" in globals() else None,
        title="Strategic Live Bench",
        visible_modules=set(
            _sanitize_module_key_list(
                st.session_state.get("VISIBLE_MODULES_BENCH"),
                _BENCH_MODULE_KEYS,
            )
        ),
    )
    st.stop()        

# --- Kogo zapisujemy do historii? Zawsze Aluron ---
_ALLOWED_TEAMS_HISTORY = {ALURON_NAME}

# === Persist serve speeds for this match & prepare lifetime averages ===
_serve_ctx_sig = f"{str(_sig)}::{str(vsm_path)}"
_serve_ctx_sig_key = "SERVE_SPEED_CONTEXT_SIG"
_serve_ctx_curr_key = "SERVE_SPEED_CONTEXT_CURR"
_serve_ctx_life_key = "SERVE_SPEED_CONTEXT_LIFE"
try:
    if st.session_state.get(_serve_ctx_sig_key) != _serve_ctx_sig:
        # Zapisuj TYLKO raz na sygnaturę pliku; kolejny zapis dopiero gdy VSM się zmieni.
        _curr_srv_summary = _persist_serve_speeds_current(
            df, vsm_path, team_scope=list(_ALLOWED_TEAMS_HISTORY)
        )

        _srv_hist = _load_serve_speed_history()
        if not _srv_hist.empty and "team_name" in _srv_hist.columns:
            _srv_hist = _srv_hist[
                _srv_hist["team_name"].isin(_ALLOWED_TEAMS_HISTORY)
            ].copy()

        _srv_lifetime = _lifetime_serve_avg(_srv_hist)
        st.session_state[_serve_ctx_sig_key] = _serve_ctx_sig
        st.session_state[_serve_ctx_curr_key] = _curr_srv_summary.copy()
        st.session_state[_serve_ctx_life_key] = _srv_lifetime.copy()
    else:
        _curr_srv_summary = st.session_state.get(_serve_ctx_curr_key, pd.DataFrame())
        _srv_lifetime = st.session_state.get(_serve_ctx_life_key, pd.DataFrame())
except (OSError, PermissionError, TypeError, ValueError, KeyError, pd.errors.ParserError, RuntimeError, AttributeError):
    _curr_srv_summary = pd.DataFrame()
    _srv_lifetime = pd.DataFrame()

# ===== GÓRA APLIKACJI =====
st.title("Aluron CMC Warta Zawiercie – Live Assistant")
try:
    _topbar_base = df.copy()
    render_top_command_bar(
        _topbar_base,
        focus_team=st.session_state.get("bench_focus_team") or ALURON_NAME,
        recent_window=6,
    )
except (KeyError, AttributeError, TypeError, ValueError, IndexError, RuntimeError, pd.errors.ParserError) as _e_topbar:
    st.info(f"Top bar dowodzenia pominięty: {_e_topbar}")

if _module_enabled("plan_vs_reality"):
    try:
        _plan_base = df[df["setNumber"].isin(set_filter)].copy() if set_filter and "setNumber" in df.columns else df.copy()
        _plan_focus = team_filter[0] if len(team_filter or []) == 1 else (st.session_state.get("bench_focus_team") or ALURON_NAME)
        render_plan_vs_reality_panel(
            _plan_base,
            focus_team=_plan_focus,
            set_filter=set_filter,
        )
        st.divider()
    except (KeyError, AttributeError, TypeError, ValueError, IndexError, RuntimeError, pd.errors.ParserError) as _e_plan:
        st.info(f"Plan vs Reality pominięty: {_e_plan}")

if _module_enabled("interset_report"):
    try:
        _interset_base = df[df["setNumber"].isin(set_filter)].copy()
        _interset_teams = sorted(_interset_base["team_name"].dropna().astype(str).unique().tolist())
        render_interset_report_panel(
            _interset_base,
            team_list=_interset_teams,
            set_filter=set_filter,
        )
        st.divider()
    except (KeyError, AttributeError, TypeError, ValueError, IndexError, RuntimeError, pd.errors.ParserError) as _e_interset:
        st.info(f"Raport między setami pominięty: {_e_interset}")

# === Coach Radar (Tryb FOKUS) ===
try:
    if focus_mode and _module_enabled("coach_radar"):
        _coach_base = df[df["setNumber"].isin(set_filter)].copy()
        if team_filter:
            _coach_base = _coach_base[_coach_base["team_name"].isin(team_filter)].copy()
        _coach_teams = (
            team_filter
            if team_filter
            else sorted(_coach_base["team_name"].dropna().astype(str).unique().tolist())
        )
        render_focus_board(
            _coach_base,
            _coach_teams,
            win_now,
            win_prev,
            delta_thresh,
        )
except (KeyError, AttributeError, TypeError, ValueError, IndexError, RuntimeError, pd.errors.ParserError) as _e_focus:
    st.info(f"Tryb FOKUS chwilowo niedostępny: {_e_focus}")

# --- Główne zakładki widoków ---
_main_tab_specs: list[tuple[str, str]] = []
if _module_enabled("serve_speed"):
    _main_tab_specs.append(("srv", "⚡ Prędkość zagrywki"))
_main_tab_specs.extend(
    [
        ("attack", "💥 Atak"),
        ("receive", "🛡️ Przyjęcie"),
    ]
)
_main_tab_keys = [k for k, _ in _main_tab_specs]
_main_tab_labels = [lbl for _, lbl in _main_tab_specs]
_main_tab_map = dict(zip(_main_tab_keys, st.tabs(_main_tab_labels)))

# === SERWIS – Prędkości: mecz vs. średnia historyczna ===
if "srv" in _main_tab_map:
    with _main_tab_map["srv"]:
        try:
            st.subheader("Prędkość serwisu – bieżący mecz vs. średnia historyczna")

            # build per-match table tylko dla Aluron
            _curr_srv = filtered[
                (filtered["skill"] == "S")
                & pd.notna(filtered["serve_speed"])
                & (filtered["team_name"] == ALURON_NAME)
            ].copy()
            _curr_srv = _ensure_serve_type(_curr_srv)

            _tbl = (
                _curr_srv.groupby(["team_name", "player_fullname"], observed=True)[
                    "serve_speed"
                ]
                .agg(**{"Śr. km/h": "mean", "Max km/h": "max", "Próby (T)": "count"})
                .reset_index()
            )

            if not _srv_lifetime.empty:
                _tbl = _tbl.merge(
                    _srv_lifetime.rename(
                        columns={
                            "lifetime_avg_kmh": "Śr. hist. (km/h)",
                            "matches": "Mecze (hist.)",
                            "attempts_total": "Próby (hist.)",
                            "lifetime_max_kmh": "Max hist. (km/h)",
                        }
                    ),
                    on=["team_name", "player_fullname"],
                    how="left",
                )

            # Usuń wiersze bez historii – to zwykle przeciwnicy omyłkowo przypisani do Aluronu
            if "Śr. hist. (km/h)" in _tbl.columns:
                _tbl = _tbl[_tbl["Śr. hist. (km/h)"].notna()].copy()

            # Dodaj 3 kolumny: endZone 1, 6, 5 -> "próby / śr. km/h" dla bieżącego meczu
            try:
                _zones_want = [1, 6, 5]
                _zstats = (
                    _curr_srv[_curr_srv["endZone"].isin(_zones_want)]
                    .groupby(
                        ["team_name", "player_fullname", "endZone"], observed=True
                    )["serve_speed"]
                    .agg(attempts="count", avg_kmh="mean")
                    .reset_index()
                )
                for _z in _zones_want:
                    _sub = _zstats[_zstats["endZone"] == _z].copy()
                    _sub = _sub.set_index(["team_name", "player_fullname"])
                    label = {1: "Strefa 1", 6: "Strefa 6", 5: "Strefa 5"}[_z]
                    col_attempts = f"{label} – próby"
                    col_avg = f"{label} – śr. km/h"
                    _tbl = _tbl.merge(
                        _sub[["attempts", "avg_kmh"]].rename(
                            columns={
                                "attempts": col_attempts,
                                "avg_kmh": col_avg,
                            }
                        ),
                        on=["team_name", "player_fullname"],
                        how="left",
                    )
            except (KeyError, TypeError, ValueError):
                pass

            # Dodaj kolumny: średnia prędkość na set (dla bieżącego meczu)
            if not _curr_srv.empty and "setNumber" in _curr_srv.columns:
                try:
                    _set_stats = (
                        _curr_srv.groupby(
                            ["team_name", "player_fullname", "setNumber"],
                            observed=True,
                        )["serve_speed"]
                        .mean()
                        .reset_index()
                    )

                    _set_pivot = _set_stats.pivot(
                        index=["team_name", "player_fullname"],
                        columns="setNumber",
                        values="serve_speed",
                    ).reset_index()

                    # Nazwy kolumn w stylu: "Set 1 – km/h"
                    new_cols = {}
                    for c in list(_set_pivot.columns):
                        if isinstance(c, (int, float)) and not pd.isna(c):
                            new_cols[c] = f"Set {int(c)} – km/h"
                        elif isinstance(c, str):
                            try:
                                ci = int(float(c))
                                new_cols[c] = f"Set {ci} – km/h"
                            except (TypeError, ValueError):
                                continue
                    if new_cols:
                        _set_pivot = _set_pivot.rename(columns=new_cols)

                    _tbl = _tbl.merge(
                        _set_pivot,
                        on=["team_name", "player_fullname"],
                        how="left",
                    )
                except (KeyError, TypeError, ValueError):
                    pass
            try:
                _tbl = _tbl.merge(
                    _serve_type_breakdown_compact(_curr_srv),
                    on=["team_name", "player_fullname"],
                    how="left",
                )
            except (KeyError, TypeError, ValueError):
                pass

            if _tbl.empty:
                st.info("Brak serwisów z prędkością dla Aluronu w tym meczu.")
            else:
                base_float_cols = [
                    c for c in ["Śr. km/h", "Śr. hist. (km/h)"] if c in _tbl.columns
                ]
                zone_float_cols = [
                    c
                    for c in [
                        "Strefa 1 – śr. km/h",
                        "Strefa 6 – śr. km/h",
                        "Strefa 5 – śr. km/h",
                    ]
                    if c in _tbl.columns
                ]
                set_float_cols = [
                    c
                    for c in _tbl.columns
                    if isinstance(c, str) and c.startswith("Set ") and "km/h" in c
                ]
                float_cols = base_float_cols + zone_float_cols + set_float_cols

                zone_attempt_cols = [
                    c
                    for c in [
                        "Strefa 1 – próby",
                        "Strefa 6 – próby",
                        "Strefa 5 – próby",
                    ]
                    if c in _tbl.columns
                ]
                int_cols = [
                    c
                    for c in [
                        "Próby (T)",
                        "Mecze (hist.)",
                        "Próby (hist.)",
                        "Max km/h",
                        "Max hist. (km/h)",
                    ]
                    if c in _tbl.columns
                ] + zone_attempt_cols

                _tbl_disp = _tbl.copy()

                for c in float_cols:
                    _tbl_disp[c] = pd.to_numeric(_tbl_disp[c], errors="coerce")

                for c in int_cols:
                    _tbl_disp[c] = pd.to_numeric(
                        _tbl_disp[c], errors="coerce"
                    ).astype("Int64")

                _tbl_disp = _tbl_disp.rename(
                    columns={
                        "team_name": "Zespół",
                        "player_fullname": "Zawodnik",
                    }
                )
                _serve_type_cols = _serve_type_display_order(_tbl_disp)
                _pref_cols = [
                    c
                    for c in [
                        "Zespół",
                        "Zawodnik",
                        "Śr. km/h",
                        "Max km/h",
                        "Próby (T)",
                        "Śr. hist. (km/h)",
                        "Max hist. (km/h)",
                        "Mecze (hist.)",
                        "Próby (hist.)",
                    ]
                    if c in _tbl_disp.columns
                ]
                _ordered_cols = (
                    _pref_cols
                    + _serve_type_cols
                    + zone_attempt_cols
                    + zone_float_cols
                    + set_float_cols
                )
                _rest_cols = [c for c in _tbl_disp.columns if c not in _ordered_cols]
                _tbl_disp = _tbl_disp[_ordered_cols + _rest_cols]

                show_compact_df(
                    _tbl_disp,
                    float_cols=float_cols,
                    int_cols=int_cols,
                    precision=1,
                    height=360,
                    gradient_map=gradient_theme(
                        green=[c for c in base_float_cols if c in _tbl_disp.columns]
                    ),
                )
        except (KeyError, AttributeError, TypeError, ValueError, IndexError, RuntimeError, pd.errors.ParserError) as _e_srv:
            st.warning(f"Nie udało się przygotować tabeli prędkości serwisu: {_e_srv}")

# --- Zakładka ATAK: widoki / tabele ataku ---
with _main_tab_map["attack"]:
    st.subheader("💥 Atak – skuteczność wg zawodnika")

    dfA = filtered[filtered["skill"] == "A"].copy()
    if dfA.empty:
        st.info("Brak ataków w wybranym zakresie filtrów.")
    else:
        # --- 1) Skuteczność całego meczu (baseline) ---
                # --- 1) Skuteczność całego meczu (baseline) ---
        tblA = (
            dfA.groupby(["team_name", "player_fullname"], observed=True)["effect"]
            .agg(
                Próby="size",
                Punkty=lambda s: (s == "#").sum(),
                Błędy=lambda s: (s == "=").sum(),
                Blok=lambda s: (s == "/").sum(),
            )
            .reset_index()
        )
        # Skuteczność: Punkty / Próby (kill%)
        tblA["Skuteczność %"] = np.where(
            tblA["Próby"] > 0,
            (100.0 * tblA["Punkty"] / tblA["Próby"]).round(1),
            np.nan,
        )
        # Efektywność: (Punkty - Błędy - Blok) / Próby
        num_eff = tblA["Punkty"] - tblA["Błędy"] - tblA["Blok"]
        tblA["Efektywność %"] = np.where(
            tblA["Próby"] > 0,
            (100.0 * num_eff / tblA["Próby"]).round(1),
            np.nan,
        )


        st.markdown("#### Skuteczność ataku w meczu (wg zawodnika)")
        show_compact_df(
            tblA.sort_values(["team_name", "Skuteczność %"], ascending=[True, False]),
            percent_cols=["Skuteczność %", "Efektywność %"],
            int_cols=["Próby", "Punkty", "Błędy", "Blok"],
            precision=1,
            height=320,
            rename_map={
                "team_name": "Zespół",
                "player_fullname": "Zawodnik",
            },
        )

        # --- 2) Load management ataku per set ---
        st.markdown("#### Obciążenie atakiem per set")
        dfA_sets = dfA.copy()
        if "setNumber" in dfA_sets.columns:
            # Liczba prób zespołu w danym secie
            team_set_totals = (
                dfA_sets.groupby(["team_name", "setNumber"], observed=True)["effect"]
                .agg(próby_set="size")
                .reset_index()
            )
            load = (
                dfA_sets.groupby(
                    ["team_name", "player_fullname", "setNumber"],
                    observed=True,
                )["effect"]
                .agg(
                    Próby="size",
                    Punkty=lambda s: (s == "#").sum(),
                    Błędy=lambda s: (s == "=").sum(),
                )
                .reset_index()
            )
            load = load.merge(
                team_set_totals, on=["team_name", "setNumber"], how="left"
            )
            load["Udział prób %"] = (100.0 * load["Próby"] / load["próby_set"]).round(1)
            load["Skuteczność %"] = (100.0 * load["Punkty"] / load["Próby"]).round(1)

            show_compact_df(
                load.sort_values(
                    ["team_name", "setNumber", "Udział prób %"],
                    ascending=[True, True, False],
                ),
                percent_cols=["Udział prób %", "Skuteczność %"],
                int_cols=["Próby", "Punkty", "Błędy", "próby_set"],
                precision=1,
                height=300,
                rename_map={
                    "team_name": "Zespół",
                    "player_fullname": "Zawodnik",
                    "setNumber": "Set",
                    "próby_set": "Próby zespołu (set)",
                },
                gradient_map=gradient_theme(
                    green=["Skuteczność %"],
                    orange=["Udział prób %"],
                ),
            )
        else:
            st.caption(
                "Brak informacji o numerze seta – nie można policzyć obciążenia per set."
            )

        # --- 3) Pressure points: atak pod presją (końcówki setów) ---
        st.markdown("#### Atak pod presją (końcówki setów)")
        dfP = dfA.dropna(subset=["score_home", "score_away"]).copy()
        if dfP.empty:
            st.caption(
                "Brak danych o wyniku – nie można wyznaczyć sytuacji pod presją."
            )
        else:
            dfP["score_max"] = dfP[["score_home", "score_away"]].max(axis=1)
            dfP["score_diff"] = (dfP["score_home"] - dfP["score_away"]).abs()
            # Kryterium presji: 20+ punktów w secie i różnica punktowa ≤ 1
            dfP = dfP[(dfP["score_max"] >= 20) & (dfP["score_diff"] <= 1)]

            if dfP.empty:
                st.caption(
                    "Brak ataków spełniających kryteria wysokiej presji "
                    "(20+ punktów i różnica ≤ 1)."
                )
            else:
                press = (
                    dfP.groupby(["team_name", "player_fullname"], observed=True)[
                        "effect"
                    ]
                    .agg(
                        Próby="size",
                        Punkty=lambda s: (s == "#").sum(),
                        Błędy=lambda s: (s == "=").sum(),
                    )
                    .reset_index()
                )
                press["Skuteczność % (presja)"] = (
                    100.0 * press["Punkty"] / press["Próby"]
                ).round(1)

                # baseline z całego meczu
                base = tblA[["team_name", "player_fullname", "Skuteczność %"]].rename(
                    columns={"Skuteczność %": "Skuteczność % (mecz)"}
                )
                press = press.merge(
                    base, on=["team_name", "player_fullname"], how="left"
                )
                press["Δ presja (pp)"] = (
                    press["Skuteczność % (presja)"] - press["Skuteczność % (mecz)"]
                ).round(1)

                # Filtr: minimalna liczba prób pod presją
                press = press[press["Próby"] >= 1].copy()

                if press.empty:
                    st.caption(
                        "Brak zawodników z wystarczającą liczbą ataków pod presją "
                        "(min. 1 próby)."
                    )
                else:
                    show_compact_df(
                        press.sort_values(
                            ["team_name", "Δ presja (pp)"],
                            ascending=[True, False],
                        ),
                        percent_cols=[
                            "Skuteczność % (presja)",
                            "Skuteczność % (mecz)",
                        ],
                        float_cols=["Δ presja (pp)"],
                        int_cols=["Próby", "Punkty", "Błędy"],
                        precision=1,
                        height=320,
                        rename_map={
                            "team_name": "Zespół",
                            "player_fullname": "Zawodnik",
                        },
                        gradient_map=gradient_theme(
                            green=["Skuteczność % (presja)", "Δ presja (pp)"]
                        ),
                    )

# --- Zakładka PRZYJĘCIE: widoki / tabele przyjęcia ---
with _main_tab_map["receive"]:
    st.subheader("🛡️ Przyjęcie – jakość wg zawodnika")

    dfR = filtered[filtered["skill"] == "R"].copy()
    if dfR.empty:
        st.info("Brak przyjęć w wybranym zakresie filtrów.")
    else:
        # Tabela: próby, perfekcyjne, pozytywne, negatywne, błędy
        tblR = (
            dfR.groupby(["team_name", "player_fullname"], observed=True)["effect"]
            .agg(
                Próby="size",
                Perf=lambda s: (s == "#").sum(),
                Poz=lambda s: (s == "+").sum(),
                Neg=lambda s: (s.isin(["-", "!"])).sum(),
                Błędy=lambda s: (s == "=").sum(),
            )
            .reset_index()
        )
        # Perf % oraz Poz+Perf %
        tblR["Perf %"] = (100.0 * tblR["Perf"] / tblR["Próby"]).round(1)
        tblR["Poz+Perf %"] = (
            100.0 * (tblR["Perf"] + tblR["Poz"]) / tblR["Próby"]
        ).round(1)

        show_compact_df(
            tblR.sort_values(["team_name", "Poz+Perf %"], ascending=[True, False]),
            percent_cols=["Perf %", "Poz+Perf %"],
            int_cols=["Próby", "Perf", "Poz", "Neg", "Błędy"],
            precision=1,
            height=380,
            rename_map={"team_name": "Zespół", "player_fullname": "Zawodnik"},
        )
    # build per-match table tylko dla Aluron
    _curr_srv = filtered[
        (filtered["skill"] == "S")
        & pd.notna(filtered["serve_speed"])
        & (filtered["team_name"] == ALURON_NAME)
    ].copy()
    _curr_srv = _ensure_serve_type(_curr_srv)

    _tbl = (
        _curr_srv.groupby(["team_name", "player_fullname"], observed=True)[
            "serve_speed"
        ]
        .agg(**{"Śr. km/h": "mean", "Max km/h": "max", "Próby (T)": "count"})
        .reset_index()
    )

    if not _srv_lifetime.empty:
        _tbl = _tbl.merge(
            _srv_lifetime.rename(
                columns={
                    "lifetime_avg_kmh": "Śr. historyczna (km/h)",
                    "matches": "Mecze (hist.)",
                    "attempts_total": "Próby (hist.)",
                    "lifetime_max_kmh": "Max hist. (km/h)",
                }
            ),
            on=["team_name", "player_fullname"],
            how="left",
        )

    # Usuń wiersze bez historii – to zwykle przeciwnicy omyłkowo przypisani do Aluronu
    if "Śr. historyczna (km/h)" in _tbl.columns:
        _tbl = _tbl[_tbl["Śr. historyczna (km/h)"].notna()].copy()

    # Dodaj 3 kolumny: endZone 1, 6, 5 -> "próby / śr. km/h" dla bieżącego meczu
    try:
        _zones_want = [1, 6, 5]
        _zstats = (
            _curr_srv[_curr_srv["endZone"].isin(_zones_want)]
            .groupby(["team_name", "player_fullname", "endZone"], observed=True)[
                "serve_speed"
            ]
            .agg(attempts="count", avg_kmh="mean")
            .reset_index()
        )
        # formatuj jako "T / Śr"
        _zstats["val"] = _zstats.apply(
            lambda r: f"{int(r['attempts'])} / {pd.to_numeric(r['avg_kmh'], errors='coerce'):.1f}",
            axis=1,
        )
        _zpivot = (
            _zstats.pivot(
                index=["team_name", "player_fullname"], columns="endZone", values="val"
            )
            .rename(columns={1: "endZ1", 6: "endZ6", 5: "endZ5"})
            .reset_index()
        )
        _tbl = _tbl.merge(_zpivot, on=["team_name", "player_fullname"], how="left")
    except (KeyError, TypeError, ValueError):
        # brak danych stref lub błąd – pomijamy kolumny stref
        pass
    try:
        _tbl = _tbl.merge(
            _serve_type_breakdown_compact(_curr_srv),
            on=["team_name", "player_fullname"],
            how="left",
        )
    except (KeyError, TypeError, ValueError):
        pass

    # Round numeric columns nicely
    for c in ["Śr. km/h", "Śr. historyczna (km/h)"]:
        if c in _tbl.columns:
            _tbl[c] = pd.to_numeric(_tbl[c], errors="coerce").round(1)

    # Display
    _tbl = _tbl.rename(
        columns={
            "team_name": "zespół",
            "player_fullname": "zawodnik",
            "endZ1": "Z1: próby / śr. km/h",
            "endZ6": "Z6: próby / śr. km/h",
            "endZ5": "Z5: próby / śr. km/h",
        }
    )
    _serve_type_cols = _serve_type_display_order(_tbl)
    _pref_cols = [
        c
        for c in [
            "zespół",
            "zawodnik",
            "Śr. km/h",
            "Max km/h",
            "Próby (T)",
            "Śr. historyczna (km/h)",
            "Max hist. (km/h)",
            "Mecze (hist.)",
            "Próby (hist.)",
        ]
        if c in _tbl.columns
    ]
    _rest_cols = [c for c in _tbl.columns if c not in (_pref_cols + _serve_type_cols)]
    _tbl = _tbl[_pref_cols + _serve_type_cols + _rest_cols]
    show_compact_df(
        _tbl,
        float_cols=[
            c for c in ["Śr. km/h", "Śr. historyczna (km/h)"] if c in _tbl.columns
        ],
        int_cols=[
            c
            for c in [
                "Próby (T)",
                "Mecze (hist.)",
                "Próby (hist.)",
                "Max km/h",
                "Max hist. (km/h)",
            ]
            if c in _tbl.columns
        ],
        precision=1,
        height=360,
        gradient_map=gradient_theme(
            green=[
                c for c in ["Śr. km/h", "Śr. historyczna (km/h)"] if c in _tbl.columns
            ]
        ),
    )

# === Render KPI per team after data load ===
try:
    _base_for_kpi = filtered.copy()
except (NameError, AttributeError, TypeError, ValueError):
    try:
        _base_for_kpi = df.copy()
    except (NameError, AttributeError, TypeError, ValueError):
        _base_for_kpi = None

if _base_for_kpi is not None and not _base_for_kpi.empty:
    try:
        render_team_kpis(
            _base_for_kpi, team_filter if "team_filter" in globals() else None
        )
    except (KeyError, AttributeError, TypeError, ValueError, IndexError, RuntimeError, pd.errors.ParserError) as _e:
        st.info(f"KPI per zespół pominięte: {_e}")

# === Raport zawodników (quick summary) ===
if _module_enabled("player_report"):
    try:
        _player_quick_base = df[df["setNumber"].isin(set_filter)].copy()
        if team_filter:
            _player_quick_base = _player_quick_base[
                _player_quick_base["team_name"].isin(team_filter)
            ].copy()
        _player_quick_teams = (
            team_filter
            if team_filter
            else sorted(_player_quick_base["team_name"].dropna().unique().tolist())
        )
        if _player_quick_teams:
            render_player_match_report_panel(
                _player_quick_base,
                _player_quick_teams,
                set_filter=set_filter,
            )
    except (KeyError, AttributeError, TypeError, ValueError, IndexError, RuntimeError, pd.errors.ParserError) as _e_player_quick:
        st.info(f"Raport zawodników pominięty: {_e_player_quick}")

# === Season Trends (Last3/Last5/Season) ===
if _module_enabled("season_trends"):
    try:
        _teams_season_trends = (
            team_filter
            if team_filter
            else sorted(filtered["team_name"].dropna().astype(str).unique().tolist())
        )
        render_season_trends_panel(
            filtered,
            _season_players_db if "_season_players_db" in globals() else pd.DataFrame(),
            _season_rot_db if "_season_rot_db" in globals() else pd.DataFrame(),
            team_list=_teams_season_trends,
            current_match_id=_serve_match_id_from_path(vsm_path),
        )
    except (KeyError, AttributeError, TypeError, ValueError, IndexError, RuntimeError, pd.errors.ParserError) as _e_season_trends:
        st.info(f"Season Trends pominięty: {_e_season_trends}")

# === BP / SO point sources breakdown ===
if _module_enabled("so_bp_clean"):
    try:
        # Miejsce po wyłączonym BP/SO: nowy panel jakości faz bez wpływu serwisu.
        _bpso_clean_base = df[df["setNumber"].isin(set_filter)].copy()
        if team_filter:
            _bpso_clean_base = _bpso_clean_base[
                _bpso_clean_base["team_name"].isin(team_filter)
            ].copy()

        _teams_bpso_clean = (
            team_filter
            if team_filter
            else sorted(_bpso_clean_base["team_name"].dropna().unique().tolist())
        )
        if _teams_bpso_clean:
            render_so_bp_clean_panel(
                _bpso_clean_base,
                _teams_bpso_clean,
                set_filter=set_filter,
            )
        else:
            st.caption("🔕 Panel SO/BP Clean: brak zespołów w aktualnych filtrach.")

    except (KeyError, AttributeError, TypeError, ValueError, IndexError, RuntimeError, pd.errors.ParserError) as _e:
        st.info(f"Rozbicie BP/SO pominięte: {_e}")


# === 🎯 Profil rozgrywającego – Baza środkowego (K1/K7/K2/KE) ===
# Render right after BP/SO so coaches see "phase" context first.
if _module_enabled("setter_base"):
    try:
        _setter_base_df = df[df["setNumber"].isin(set_filter)].copy()
        # Do NOT over-filter by team_filter here – the module has its own team selector.
        _teams_for_setter = sorted(_setter_base_df["team_name"].dropna().unique().tolist())
        if _teams_for_setter:
            st.divider()
            render_setter_base_module(
                _setter_base_df,
                team_list=_teams_for_setter,
                set_filter=set_filter,
            )
    except (KeyError, AttributeError, TypeError, ValueError, IndexError, RuntimeError, pd.errors.ParserError) as _e_setter_base:
        st.info(f"Profil rozgrywającego (baza K1/K7/K2/KE) pominięty: {_e_setter_base}")

_focus_team = st.session_state.get("bench_focus_team", ALURON_NAME)

# Player Life Bar – zawsze z 'filtered'
if _module_enabled("player_life_bar"):
    render_player_life_bar_panel(
        filtered,
        team_name=_focus_team,
        set_filter=set_filter,
        window=5,
        skills=["S", "R", "A", "B"],
        show_skill_icons=False,
        min_events=1,
    )

# --- Top3 pin bar BEFORE KPI tiles ---
if _module_enabled("top3_pin"):
    try:
        _teams_pin = (
            team_filter
            if team_filter
            else sorted(df["team_name"].dropna().unique().tolist())
        )
        render_top3_pin(
            df[df["setNumber"].isin(set_filter)].copy(), _teams_pin, win_now, win_prev
        )
    except (KeyError, AttributeError, TypeError, ValueError, IndexError, RuntimeError, pd.errors.ParserError) as _e:
        st.info(f"Top3 pin pominięty: {_e}")

c1, c2, c3, c4 = st.columns(4)

# Atak – % punktowych (pulse gdy wzrost)
apct, atot, apts, aerr = attack_stats(filtered)
prev_apct = st.session_state.get("apct_prev")
with c1:
    if prev_apct is not None and apct > prev_apct:
        st.markdown('<div class="kpi-pulse"></div>', unsafe_allow_html=True)
    sub = f"{apts}/{atot} | Bł.: {aerr}"
    countup_metric("Atak: % punktowych", apct, subtext=sub, key="kpi_apct")
st.session_state["apct_prev"] = apct

# Zagrywka – % asów (pulse gdy wzrost)
spct, stot, saces, serr = serve_stats(filtered)
prev_spct = st.session_state.get("spct_prev")
with c2:
    if prev_spct is not None and spct > prev_spct:
        st.markdown('<div class="kpi-pulse"></div>', unsafe_allow_html=True)
    sub = f"Asy: {saces} | Bł.: {serr} | Próby: {stot}"
    countup_metric("Zagrywka: % asów", spct, subtext=sub, key="kpi_spct")
st.session_state["spct_prev"] = spct

# Przyjęcie – % pozytywne (pulse gdy wzrost)
rpct, rtot, rpos, rerr, rover = receive_stats(filtered)
# rover = liczba overpassów ('/') w przyjęciu
prev_rpct = st.session_state.get("rpct_prev")
with c3:
    if prev_rpct is not None and rpct > prev_rpct:
        st.markdown('<div class="kpi-pulse"></div>', unsafe_allow_html=True)
    sub = f"Pos: {rpos}/{rtot} | Bł.: {rerr}"
    countup_metric("Przyjęcie: % pozytywne (#/+)", rpct, subtext=sub, key="kpi_rpct")
st.session_state["rpct_prev"] = rpct

# Blok – % punktowych (pulse gdy wzrost)
bpct, btot, bpts = block_stats(filtered)
prev_bpct = st.session_state.get("bpct_prev")
with c4:
    if prev_bpct is not None and bpct > prev_bpct:
        st.markdown('<div class="kpi-pulse"></div>', unsafe_allow_html=True)
    sub = f"Pkt: {bpts} | Próby: {btot}"
    countup_metric("Blok: % punktowych", bpct, subtext=sub, key="kpi_bpct")
st.session_state["bpct_prev"] = bpct

def render_long_rally_repeat_panel() -> None:
    if not _module_enabled("long_rallies"):
        return
    try:
        st.markdown("### 🔁 Długie wymiany – powtarzanie tego samego zawodnika (SO→K1/K2)")
        c_long1, c_long2 = st.columns([1.2, 1.2])
        with c_long1:
            _min_len_long = int(
                st.number_input(
                    "Min długość wymiany",
                    min_value=5,
                    max_value=20,
                    value=8,
                    step=1,
                    key="long_rally_min_len",
                )
            )
        with c_long2:
            _min_atk_long = int(
                st.number_input(
                    "Min ataków w wymianie",
                    min_value=2,
                    max_value=8,
                    value=2,
                    step=1,
                    key="long_rally_min_atk",
                )
            )

        _teams_long = team_filter if team_filter else [ALURON_NAME]
        long_df = analyze_long_rally_repeats(
            filtered,
            _teams_long,
            min_length=int(_min_len_long),
            min_attacks=int(_min_atk_long),
        )
        if long_df.empty:
            st.caption(
                "Brak długich wymian z powtórzeniami SO→K1/K2 do tego samego zawodnika (dla wybranych filtrów)."
            )
        else:
            _d = long_df.copy()
            _d["AfterError"] = _d["AfterError"].fillna(False).astype(bool)
            _d["AfterBlock"] = _d["AfterBlock"].fillna(False).astype(bool)
            _d["Sygnał"] = np.select(
                [
                    _d["AfterError"] & _d["AfterBlock"],
                    _d["AfterError"],
                    _d["AfterBlock"],
                ],
                [
                    "⚠️ po błędzie i bloku",
                    "⚠️ po błędzie",
                    "🧱 po bloku",
                ],
                default="",
            )

            total_rep = int(len(_d))
            after_err_n = int(_d["AfterError"].sum())
            after_blk_n = int(_d["AfterBlock"].sum())
            top_player = (
                _d["Gracz (powtórka)"]
                .replace("", pd.NA)
                .dropna()
                .astype(str)
                .value_counts()
            )
            top_player_txt = (
                f"{top_player.index[0]} (n={int(top_player.iloc[0])})"
                if not top_player.empty
                else "—"
            )

            k1, k2, k3, k4 = st.columns(4)
            k1.metric("Powtórki (wymiany)", f"{total_rep}")
            k2.metric("Po błędzie", f"{after_err_n}", f"{(100.0 * after_err_n / max(total_rep, 1)):.1f}%")
            k3.metric("Po bloku", f"{after_blk_n}", f"{(100.0 * after_blk_n / max(total_rep, 1)):.1f}%")
            k4.metric("TOP gracz", top_player_txt)

            _sum = (
                _d.groupby(
                    ["Zespół (powtórka)", "Gracz (powtórka)", "Kombinacja (powtórka)"],
                    observed=True,
                )
                .agg(
                    Powtórki=("Wymiana", "count"),
                    Po_błędzie=("AfterError", "sum"),
                    Po_bloku=("AfterBlock", "sum"),
                    Śr_dł_wymiany=("Długość wymiany", "mean"),
                )
                .reset_index()
                .sort_values(
                    ["Powtórki", "Po_błędzie", "Po_bloku", "Śr_dł_wymiany"],
                    ascending=[False, False, False, False],
                    kind="mergesort",
                )
            )
            _sum["Po błędzie %"] = np.where(
                pd.to_numeric(_sum["Powtórki"], errors="coerce") > 0,
                (
                    100.0
                    * pd.to_numeric(_sum["Po_błędzie"], errors="coerce")
                    / pd.to_numeric(_sum["Powtórki"], errors="coerce")
                ).round(1),
                np.nan,
            )
            _sum["Po bloku %"] = np.where(
                pd.to_numeric(_sum["Powtórki"], errors="coerce") > 0,
                (
                    100.0
                    * pd.to_numeric(_sum["Po_bloku"], errors="coerce")
                    / pd.to_numeric(_sum["Powtórki"], errors="coerce")
                ).round(1),
                np.nan,
            )
            show_compact_df(
                _sum.rename(
                    columns={
                        "Zespół (powtórka)": "Zespół",
                        "Gracz (powtórka)": "Gracz",
                        "Kombinacja (powtórka)": "Kombinacja",
                    }
                ),
                int_cols=["Powtórki", "Po_błędzie", "Po_bloku"],
                float_cols=["Śr_dł_wymiany"],
                percent_cols=["Po błędzie %", "Po bloku %"],
                precision=1,
                height=260,
                gradient_map=gradient_theme(
                    green=["Powtórki", "Po bloku %"],
                    orange=["Po błędzie %", "Śr_dł_wymiany"],
                ),
            )

            with st.expander("Szczegóły wymian (SO→K1/K2)", expanded=False):
                show_compact_df(
                    _d[
                        [
                            "Set",
                            "Wymiana",
                            "Długość wymiany",
                            "Ataki (liczba)",
                            "Sygnał",
                            "Pattern",
                            "Sekwencja (SO/K1/K2)",
                        ]
                    ],
                    int_cols=["Długość wymiany", "Ataki (liczba)"],
                    height=320,
                )
    except (KeyError, AttributeError, TypeError, ValueError, IndexError, RuntimeError, pd.errors.ParserError) as _e_long:
        st.info(f"Długie wymiany (powtarzanie zawodnika) pominięte: {_e_long}")

# Shared momentum scope (must exist even when some modules are hidden)
try:
    df_sets_only = df[df["setNumber"].isin(set_filter)].copy()
except (NameError, KeyError, AttributeError, TypeError, ValueError):
    df_sets_only = pd.DataFrame()
try:
    events_df = build_events_df(df_sets_only) if isinstance(df_sets_only, pd.DataFrame) and not df_sets_only.empty else pd.DataFrame()
except (TypeError, ValueError, KeyError, pd.errors.ParserError):
    events_df = pd.DataFrame()


# ===== Przyjęcie w wymianie – tag pierwszego R i klasę efektu =====

def _rx_effect_bucket(eff: object) -> str:
    return _rx_effect_bucket_impl(eff)


def _rx_effect_class(eff: object) -> str:
    return _rx_effect_class_impl(eff)


def mark_first_attack_after_reception(df_in: pd.DataFrame) -> pd.DataFrame:
    return _mark_first_attack_after_reception_impl(df_in)


def ensure_rx_effect_columns(plays_df: pd.DataFrame) -> pd.DataFrame:
    """
    Dodaje do plays_df kolumny oparte o PIERWSZE przyjęcie (skill='R') w danej wymianie.

    Tworzone kolumny (kopiowane na wszystkie zagrania w tej samej wymianie `exchange_id`):
      - rx_effect_first   : surowy efekt pierwszego R ('#','+','!','-','/','=', itp.)
      - rx_effect_bucket  : szczegółowa kategoria ('perfect','positive','ok','minus','overpass','error','other')
      - rx_effect_class   : agregat dla UI ('positive','negative','error','other')
    """
    if plays_df is None or plays_df.empty:
        return plays_df.copy() if isinstance(plays_df, pd.DataFrame) else pd.DataFrame()

    df = plays_df.copy()
    rec = df[df["skill"] == "R"].copy()
    if rec.empty:
        df["rx_effect_first"] = pd.NA
        df["rx_effect_bucket"] = pd.NA
        df["rx_effect_class"] = pd.NA
        # --- Guarantee raw rx effect + class (used across modules) ---
    if "rx_effect" not in df.columns:
        df["rx_effect"] = pd.NA

    try:
        _skill_u = df.get("skill")
        if _skill_u is None:
            _skill_u = pd.Series([pd.NA] * len(df), index=df.index)
        _skill_u = _skill_u.astype(str).str.upper()
        _is_r = _skill_u.eq("R")

        # raw reception effect only for R rows
        if "effect" in df.columns:
            df.loc[_is_r, "rx_effect"] = df.loc[_is_r, "effect"].astype(str)
        else:
            df.loc[_is_r, "rx_effect"] = pd.NA

        # normalize empty/"nan"
        df["rx_effect"] = df["rx_effect"].astype(object).where(df["rx_effect"].notna(), pd.NA)
        df.loc[df["rx_effect"].astype(str).str.strip().isin({"", "nan", "None"}), "rx_effect"] = pd.NA
    except (AttributeError, KeyError, TypeError, ValueError):
        pass

    if "rx_effect_class" not in df.columns:
        df["rx_effect_class"] = pd.NA

    try:
        def _rx_class(e: object) -> str:
            ee = str(e or "").strip()
            if ee in {"#", "+"}:
                return "positive"
            if ee == "!":
                return "exclam"
            if ee == "-":
                return "minus"
            if ee == "/":
                return "overpass"
            if ee == "=":
                return "error"
            return "other"

        df["rx_effect_class"] = df["rx_effect"].map(_rx_class)
        df.loc[df["rx_effect"].isna(), "rx_effect_class"] = pd.NA
    except (TypeError, ValueError):
        pass    
        return df

    rec = rec.sort_values(["exchange_id", "play_in_exchange"], kind="mergesort")
    first_rec = (
        rec.groupby("exchange_id", observed=True)
        .first()
        .reset_index()[["exchange_id", "effect"]]
        .rename(columns={"effect": "rx_effect_first"})
    )

    df = df.merge(first_rec, on="exchange_id", how="left")
    # Szczegółowe bucket + agregat (kompatybilność wstecz)
    df["rx_effect_bucket"] = df["rx_effect_first"].map(_rx_effect_bucket)
    df["rx_effect_class"] = df["rx_effect_first"].map(_rx_effect_class)
    return df


_DISABLE_LIVE_PLAYER_TABLE = True
if not _DISABLE_LIVE_PLAYER_TABLE:
    st.divider()
    st.header("Live Player Table (+/−)")
if _DISABLE_LIVE_PLAYER_TABLE:
    ld_base = pd.DataFrame()
else:
    ld_base = filtered.copy()

if ld_base.empty:
    if not _DISABLE_LIVE_PLAYER_TABLE:
        st.info("Brak danych do Live Player.")
else:
    st.markdown(
        """
<style>
.lp-chip{display:inline-flex; align-items:center; gap:.35rem; padding:.14rem .50rem; border-radius:999px; border:1px solid var(--col-panel-border, rgba(255,255,255,.14)); margin:.12rem .14rem 0 0; font-size:.82rem; color:var(--col-text,#e5e7eb)}
.lp-chip b{font-weight:800}
.lp-chip-muted{opacity:.82}
.lp-kpi-note{font-size:.80rem; opacity:.85; margin-top:.2rem}
"""
        + build_semantic_ui_css(chip_class="lp-chip")
        + """
</style>
""",
        unsafe_allow_html=True,
    )

    # Bierzemy tylko akcje, które mają sens dla szybkiego +/−
    ld2 = ld_base[ld_base["skill"].isin(["S", "A", "B", "R"])].copy()

    # === Controls (one row) ===
    cL, cM, cR = st.columns([2.3, 1.2, 1.1])
    with cL:
        bench_mode = st.toggle(
            "Tryb ławki (kompakt)",
            value=True,
            key="live_player_bench_mode",
            help="Najkrótszy możliwy widok: per zespół KPI + krótka tabela. Detale w expanderach.",
        )
    with cM:
        only_active = st.checkbox(
            "Tylko z akcjami",
            value=True,
            key="only_active_live",
            help="Ukrywa zawodników bez żadnej akcji (S/A/B/R) w aktualnym zakresie filtrów.",
        )
    with cR:
        only_servers = st.checkbox(
            "Tylko serwujący",
            value=False,
            key="only_servers_live",
            help="Pokazuje tylko tych, którzy wykonali przynajmniej jedną zagrywkę w tym meczu.",
        )

    name_q = (
        st.text_input(
            "Szukaj zawodnika (imię/nazwisko)",
            value="",
            key="live_player_search",
            help="Filtruje listy 'bez akcji' oraz tabelę live.",
        )
        .strip()
        .lower()
    )

    # --- Scoring (spójne reguły dla całej tabeli)
    ef = ld2["effect"]
    sk = ld2["skill"]
    score = np.zeros(len(ld2), dtype=np.int8)

    # S: # / + / =?  (Twoja interpretacja: '/', '+' jako +1; '=' jako -1)
    mS = sk == "S"
    score = np.where(mS & ef.isin(["#", "/", "+"]), 1, score)
    score = np.where(mS & (ef == "="), -1, score)

    # A: # = +1 ; =,/ = -1
    mA = sk == "A"
    score = np.where(mA & (ef == "#"), 1, score)
    score = np.where(mA & ef.isin(["=", "/"]), -1, score)

    # B: #,+ = +1 ; =,/ = -1
    mB = sk == "B"
    score = np.where(mB & ef.isin(["#", "+"]), 1, score)
    score = np.where(mB & ef.isin(["=", "/"]), -1, score)

    # R: #,+ = +1 ; =,/ = -1
    mR = sk == "R"
    score = np.where(mR & ef.isin(["#", "+"]), 1, score)
    score = np.where(mR & ef.isin(["=", "/"]), -1, score)

    ld2["score"] = score.astype(np.int16)

    # Wyblok = blok '+'
    ld2["is_wyblok"] = ((ld2["skill"] == "B") & (ld2["effect"] == "+")).astype(int)

    # --- Filtr: tylko serwujący w meczu (na bazie ld_base, a nie ld2)
    if only_servers:
        _srv_players = (
            ld_base.loc[ld_base["skill"] == "S", "player_fullname"]
            .dropna()
            .astype(str)
            .unique()
            .tolist()
        )
        ld2 = ld2[ld2["player_fullname"].isin(_srv_players)].copy()

    # --- Agregacje: overall + per skill (na score, spójnie)
    def _agg_skill_score(d: pd.DataFrame, skill_code: str, col_total: str, col_pm: str) -> pd.DataFrame:
        sub = d.loc[d["skill"] == skill_code].copy()
        if sub.empty:
            return pd.DataFrame(columns=["team_name", "player_fullname", col_total, col_pm])
        g = sub.groupby(["team_name", "player_fullname"], observed=True)
        out = g.agg(**{col_total: ("skill", "size"), col_pm: ("score", "sum")}).reset_index()
        return out

    g0 = ld2.groupby(["team_name", "player_fullname"], observed=True)
    overall = g0.agg(Akcje=("skill", "size"), **{"+/− (całość)": ("score", "sum")}).reset_index()

    gS = _agg_skill_score(ld2, "S", "S (T)", "S (+/−)")
    gA = _agg_skill_score(ld2, "A", "A (T)", "A (+/−)")
    gB = _agg_skill_score(ld2, "B", "B (T)", "B (+/−)")
    gR = _agg_skill_score(ld2, "R", "R (T)", "R (+/−)")

    # Wyblok (tylko z B)
    if not ld2[ld2["skill"] == "B"].empty:
        gBW = (
            ld2[ld2["skill"] == "B"]
            .groupby(["team_name", "player_fullname"], observed=True)["is_wyblok"]
            .sum()
            .reset_index()
            .rename(columns={"is_wyblok": "Wybloki"})
        )
    else:
        gBW = pd.DataFrame(columns=["team_name", "player_fullname", "Wybloki"])

    tab = (
        overall.merge(gS, on=["team_name", "player_fullname"], how="left")
        .merge(gA, on=["team_name", "player_fullname"], how="left")
        .merge(gB, on=["team_name", "player_fullname"], how="left")
        .merge(gBW, on=["team_name", "player_fullname"], how="left")
        .merge(gR, on=["team_name", "player_fullname"], how="left")
    )

    # Fill NaN -> 0
    num_cols = [c for c in tab.columns if c not in ("team_name", "player_fullname")]
    for c in num_cols:
        tab[c] = pd.to_numeric(tab[c], errors="coerce").fillna(0).astype(int)

    # --- Roster check: kto ma akcje vs kto bez akcji
    roster_rows = []
    teams_live = sorted(ld_base["team_name"].dropna().unique().tolist())
    for _t in teams_live:
        _all = (
            ld_base.loc[ld_base["team_name"] == _t, "player_fullname"]
            .dropna()
            .astype(str)
            .unique()
            .tolist()
        )
        _act = tab.loc[tab["team_name"] == _t, "player_fullname"].astype(str).unique().tolist()
        _act_set = set(_act)
        for p in sorted(_all):
            row = tab[(tab["team_name"] == _t) & (tab["player_fullname"].astype(str) == str(p))]
            if row.empty:
                akcje = s = a = b = r = 0
            else:
                rr = row.iloc[0]
                akcje = int(rr.get("Akcje", 0))
                s = int(rr.get("S (T)", 0))
                a = int(rr.get("A (T)", 0))
                b = int(rr.get("B (T)", 0))
                r = int(rr.get("R (T)", 0))

            roster_rows.append(
                {
                    "Zespół": _t,
                    "Zawodnik": p,
                    "Status": "grał" if p in _act_set else "brak akcji",
                    "Akcje": akcje,
                    "S": s,
                    "A": a,
                    "B": b,
                    "R": r,
                }
            )

    roster_df = pd.DataFrame(roster_rows)
    if name_q:
        try:
            roster_df = roster_df[roster_df["Zawodnik"].astype(str).str.lower().str.contains(name_q)].copy()
        except (KeyError, AttributeError, TypeError, ValueError, re.error):
            pass

    # Filtr: tylko aktywni (po agregacji)
    if only_active:
        tab = tab[tab["Akcje"] > 0].copy()

    # Search
    if name_q:
        try:
            tab = tab[tab["player_fullname"].astype(str).str.lower().str.contains(name_q)].copy()
        except (KeyError, AttributeError, TypeError, ValueError, re.error):
            pass

    # Sortowanie: najpierw zespół, potem +/−, potem Akcje
    tab = tab.sort_values(
        ["team_name", "+/− (całość)", "Akcje"],
        ascending=[True, False, False],
        kind="mergesort",
    )

    # =======================
    #  BENCH VIEW (compact)
    # =======================
    if bench_mode:
        st.caption("Szybki skan: per zespół – kto gra / kto bez akcji + kompaktowa tabela +/−.")
        if not teams_live:
            st.info("Brak zespołów w danych.")
        else:
            tabs_team = st.tabs(teams_live)
            for _t, _tab in zip(teams_live, tabs_team):
                with _tab:
                    r = roster_df[roster_df["Zespół"] == _t]
                    played_df = r[r["Status"] == "grał"].copy()
                    missing_df = r[r["Status"] == "brak akcji"].copy()

                    # KPI scan row
                    ttab = tab[tab["team_name"] == _t].copy()
                    team_pm = int(ttab["+/− (całość)"].sum()) if not ttab.empty else 0
                    noS = played_df[played_df["S"] <= 0]["Zawodnik"].tolist()
                    noA = played_df[played_df["A"] <= 0]["Zawodnik"].tolist()
                    noB = played_df[played_df["B"] <= 0]["Zawodnik"].tolist()
                    noR = played_df[played_df["R"] <= 0]["Zawodnik"].tolist()

                    k1, k2, k3, k4, k5 = st.columns([1, 1, 1, 1, 1])
                    k1.metric("Grało", f"{len(played_df)}")
                    k2.metric("Bez akcji", f"{len(missing_df)}")
                    k3.metric("Σ +/−", f"{team_pm:+d}")
                    k4.metric("Bez A", f"{len(noA)}")
                    k5.metric("Bez Rec.", f"{len(noR)}")
                    st.markdown(
                        f"<div class='lp-kpi-note'>Bez S: <b>{len(noS)}</b> • Bez B: <b>{len(noB)}</b></div>",
                        unsafe_allow_html=True,
                    )

                    # Missing list (collapsed)
                    with st.expander(f"🚫 Bez akcji ({len(missing_df)})", expanded=False):
                        if not missing_df.empty:
                            chips = []
                            for p in missing_df["Zawodnik"].tolist():
                                chips.append(
                                    f"<span class='lp-chip lp-chip-bad'>🚫 <b>{html_escape(str(p))}</b> <span class='lp-chip-muted'>(brak akcji)</span></span>"
                                )
                            st.markdown("".join(chips), unsafe_allow_html=True)
                        else:
                            st.markdown(
                                "<span class='lp-chip lp-chip-good'>✅ Wszyscy mają akcje</span>",
                                unsafe_allow_html=True,
                            )

                    # Quick “played but no X” (collapsed)
                    with st.expander("🧩 Grał, ale bez elementu", expanded=False):
                        def _chips(title: str, icon: str, names: list[str]):
                            if not names:
                                st.markdown(
                                    f"<span class='lp-chip lp-chip-good'>✅ {html_escape(title)}: brak</span>",
                                    unsafe_allow_html=True,
                                )
                                return
                            st.markdown(
                                f"<div class='p-subtext' style='margin:.25rem 0 .15rem 0; font-weight:800'>{html_escape(title)}</div>",
                                unsafe_allow_html=True,
                            )
                            chips2 = [
                                f"<span class='lp-chip lp-chip-warn'>{icon} {html_escape(str(n))}</span>"
                                for n in names
                            ]
                            st.markdown("".join(chips2), unsafe_allow_html=True)

                        _chips("Bez zagrywki", "🎾", noS)
                        _chips("Bez ataku", "🏹", noA)
                        _chips("Bez bloku", "🧱", noB)
                        _chips("Bez Rec.", "🧤", noR)

                    # Compact performance table
                    if ttab.empty:
                        st.info("Brak akcji do tabeli w tym zakresie filtrów.")
                    else:
                        tdisp = ttab.rename(columns={"team_name": "Zespół", "player_fullname": "Zawodnik"}).copy()
                        cols = ["Zawodnik", "Akcje", "+/− (całość)", "S (T)", "A (T)", "B (T)", "Wybloki", "R (T)"]
                        cols = [c for c in cols if c in tdisp.columns]
                        tdisp = tdisp[cols]
                        tdisp = tdisp.rename(columns={c: live_table_label(c) for c in tdisp.columns})
                        orange_cols = [live_table_label(c) for c in ["Akcje", "S (T)", "A (T)", "B (T)", "R (T)"] if c in cols]
                        show_compact_df(
                            tdisp,
                            int_cols=[live_table_label(c) for c in cols if c not in ("Zawodnik",)],
                            height=420,
                            gradient_map=gradient_theme(
                                green=["+/− (całość)", live_table_label("Wybloki")],
                                orange=orange_cols,
                            ),
                        )

                    # Details (only if needed)
                    with st.expander("🔬 Szczegóły (+/− per element)", expanded=False):
                        tdet = tab[tab["team_name"] == _t].rename(columns={"team_name": "Zespół", "player_fullname": "Zawodnik"}).copy()
                        cols2 = [
                            "Zawodnik",
                            "Akcje",
                            "+/− (całość)",
                            "S (T)",
                            "S (+/−)",
                            "A (T)",
                            "A (+/−)",
                            "B (T)",
                            "Wybloki",
                            "B (+/−)",
                            "R (T)",
                            "R (+/−)",
                        ]
                        cols2 = [c for c in cols2 if c in tdet.columns]
                        if cols2:
                            tdet_disp = tdet[cols2].rename(columns={c: live_table_label(c) for c in cols2})
                            green_cols = [
                                live_table_label(c)
                                for c in ["+/− (całość)", "S (+/−)", "A (+/−)", "B (+/−)", "R (+/−)"]
                                if c in cols2
                            ]
                            show_compact_df(
                                tdet_disp,
                                int_cols=[live_table_label(c) for c in cols2 if c not in ("Zawodnik",)],
                                height=460,
                                gradient_map=gradient_theme(green=green_cols),
                            )

        st.divider()

    # =======================
    #  FULL VIEW (fallback)
    # =======================
    else:
        st.markdown("#### 🧾 Skład – szybki przegląd")
        for t in teams_live:
            r = roster_df[roster_df["Zespół"] == t]
            played_df = r[r["Status"] == "grał"].copy()
            missing_df = r[r["Status"] == "brak akcji"].copy()

            noS = played_df[played_df["S"] <= 0]["Zawodnik"].tolist()
            noA = played_df[played_df["A"] <= 0]["Zawodnik"].tolist()
            noB = played_df[played_df["B"] <= 0]["Zawodnik"].tolist()
            noR = played_df[played_df["R"] <= 0]["Zawodnik"].tolist()

            c1, c2 = st.columns([2.2, 1])
            with c1:
                st.markdown(f"**{t}**")
                st.caption(
                    f"Grało: {len(played_df)} • Bez akcji: {len(missing_df)} • "
                    f"Bez S: {len(noS)} • Bez A: {len(noA)} • Bez B: {len(noB)} • Bez Rec.: {len(noR)}"
                )

                if not missing_df.empty:
                    chips = []
                    for p in missing_df["Zawodnik"].tolist():
                        chips.append(
                            f"<span class='lp-chip lp-chip-bad'>🚫 <b>{html_escape(str(p))}</b> "
                            f"<span class='lp-chip-muted'>(brak akcji)</span></span>"
                        )
                    st.markdown("".join(chips), unsafe_allow_html=True)
                else:
                    st.markdown(
                        "<span class='lp-chip lp-chip-good'>✅ Brak 'bez akcji'</span>",
                        unsafe_allow_html=True,
                    )

                def _chips(title: str, icon: str, names: list[str]):
                    if not names:
                        return
                    st.markdown(
                        f"<div class='p-subtext' style='margin-top:.35rem; font-weight:800'>{html_escape(title)}</div>",
                        unsafe_allow_html=True,
                    )
                    chips2 = [
                        f"<span class='lp-chip lp-chip-warn'>{icon} {html_escape(str(n))}</span>"
                        for n in names
                    ]
                    st.markdown("".join(chips2), unsafe_allow_html=True)

                _chips("Grał, ale bez zagrywki", "🎾", noS)
                _chips("Grał, ale bez ataku", "🏹", noA)
                _chips("Grał, ale bez bloku", "🧱", noB)
                _chips("Grał, ale bez Rec.", "🧤", noR)

            with c2:
                try:
                    served = int((tab[(tab["team_name"] == t)]["S (T)"] > 0).sum()) if "S (T)" in tab.columns else 0
                except (KeyError, TypeError, ValueError):
                    served = 0
                try:
                    attacked = int((tab[(tab["team_name"] == t)]["A (T)"] > 0).sum()) if "A (T)" in tab.columns else 0
                except (KeyError, TypeError, ValueError):
                    attacked = 0
                try:
                    blocked = int((tab[(tab["team_name"] == t)]["B (T)"] > 0).sum()) if "B (T)" in tab.columns else 0
                except (KeyError, TypeError, ValueError):
                    blocked = 0
                try:
                    received = int((tab[(tab["team_name"] == t)]["R (T)"] > 0).sum()) if "R (T)" in tab.columns else 0
                except (KeyError, TypeError, ValueError):
                    received = 0

                st.metric("Zagrywających", f"{served}")
                st.metric("Atakujących", f"{attacked}")
                st.metric("Blokujących", f"{blocked}")
                st.metric("Przyjmujących", f"{received}")

        st.divider()
        # Full table – keep it readable
        tab_disp = tab.rename(columns={"team_name": "Zespół", "player_fullname": "Zawodnik"}).copy()
        cols = [
            "Zespół",
            "Zawodnik",
            "Akcje",
            "+/− (całość)",
            "S (T)",
            "S (+/−)",
            "A (T)",
            "A (+/−)",
            "B (T)",
            "Wybloki",
            "B (+/−)",
            "R (T)",
            "R (+/−)",
        ]
        cols = [c for c in cols if c in tab_disp.columns]
        tab_disp = tab_disp[cols].rename(columns={c: live_table_label(c) for c in cols})
        green_cols = [
            live_table_label(c)
            for c in ["+/− (całość)", "S (+/−)", "A (+/−)", "B (+/−)", "R (+/−)", "Wybloki"]
            if c in cols
        ]
        orange_cols = [live_table_label(c) for c in ["Akcje", "S (T)", "A (T)", "B (T)", "R (T)"] if c in cols]
        show_compact_df(
            tab_disp,
            int_cols=[live_table_label(c) for c in cols if c not in ("Zespół", "Zawodnik")],
            height=520,
            gradient_map=gradient_theme(
                green=green_cols,
                orange=orange_cols,
            ),
        )

        st.divider()
    # --- Alert: streak błędów na zagrywce (2/3/4+ pod rząd) ---
    # (Zostawiamy, ale chowamy w expander, żeby nie zjadało ekranu.)
    with st.expander("🚨 Alerty serwisowe – błędy pod rząd", expanded=False):
        try:
            srv_seq = ld_base[ld_base["skill"] == "S"][
                ["setNumber", "exchange_id", "play_in_exchange", "team_name", "player_fullname", "effect"]
            ].copy()
            srv_seq = srv_seq.sort_values(["setNumber", "exchange_id", "play_in_exchange"], kind="mergesort")

            def _tail_error_streak(df_team: pd.DataFrame):
                if df_team.empty:
                    return 0, []
                eff = df_team["effect"].tolist()
                ply = df_team["player_fullname"].tolist()
                streak = 0
                who = []
                for e, p in zip(reversed(eff), reversed(ply)):
                    if e == "=":
                        streak += 1
                        who.append(p)
                    else:
                        break
                who.reverse()
                return streak, who

            teams_in = srv_seq["team_name"].dropna().unique().tolist()
            alerts = []
            for t in teams_in:
                s = srv_seq[srv_seq["team_name"] == t]
                k, who = _tail_error_streak(s)
                if k >= 2:
                    who = [w for w in who if isinstance(w, str) and w.strip()][:4]
                    who_txt = ", ".join(who) if who else "—"
                    lvl = "⚠️" if k in (2, 3) else "⛔️"
                    alerts.append((t, k, who_txt, lvl))

            if alerts:
                for t, k, who_txt, lvl in alerts:
                    st.warning(
                        f"{lvl} **{t}**: {k} błędy serwisu pod rząd. Ostatni ciąg: {who_txt}",
                        icon="⚠️",
                    )
            else:
                st.caption("Brak błędów serwisu pod rząd (2+).")
        except (KeyError, AttributeError, TypeError, ValueError, IndexError):
            st.caption("Alerty chwilowo niedostępne.")

    st.divider()

# ==============================
# 🔔 SMART ALERT OVERLAY (live pop-upy)
# ==============================
try:
    alerts = []
    # (A) 3+ błędy serwisu pod rząd per zespół – na podstawie chronologii akcji S
    srv_seq = df[(df["skill"] == "S") & (df["setNumber"].isin(set_filter))][
        ["setNumber", "exchange_id", "play_in_exchange", "team_name", "effect"]
    ].copy()
    if not srv_seq.empty:
        srv_seq = srv_seq.sort_values(
            ["setNumber", "exchange_id", "play_in_exchange"], kind="mergesort"
        )
        for team_n, grp in srv_seq.groupby("team_name", observed=True):
            eff = grp["effect"].tolist()
            streak = 0
            for e in reversed(eff):
                if e == "=":
                    streak += 1
                else:
                    break
            if streak >= 3:
                alerts.append(("bad", f"{team_n}: {streak} błędy serwisu z rzędu"))

    # (B) 3+ punkty z rzędu przez jeden zespół – z events (point winner)
    ev_scope2 = build_events_df(df[df["setNumber"].isin(set_filter)].copy())
    if not ev_scope2.empty:
        ev_scope2 = ev_scope2.sort_values(
            ["setNumber", "exchange_id"], kind="mergesort"
        )
        w = ev_scope2["point"].tolist()
        if w:
            last = w[-1]
            run = 0
            for x in reversed(w):
                if x == last:
                    run += 1
                else:
                    break
            if run >= 3:
                who = name_star if last == "*" else name_away
                alerts.append(("warn", f"{who}: {run} punkty z rzędu"))

    # Render overlay tylko jeśli są alerty
    if alerts:
        # ogranicz liczbę dymków, najpierw BAD, potem WARN
        prio = {"bad": 0, "warn": 1, "info": 2}
        alerts = sorted(alerts, key=lambda x: prio.get(x[0], 9))[:3]
        css = """
<style>
.alert-wrap{position:fixed; right:18px; top:18px; z-index:9999; display:flex; flex-direction:column; gap:.5rem}
.alert-badge{padding:.55rem .7rem; border-radius:.7rem; font-weight:700; box-shadow:0 10px 24px rgba(0,0,0,.14)}
@keyframes slideIn{from{opacity:0; transform: translateY(-6px)} to{opacity:1; transform:none}}
.alert-badge{animation: slideIn .35s ease-out}
""" + build_semantic_ui_css(chip_class="alert-badge") + """
</style>
"""
        html = [css, "<div class='alert-wrap'>"]
        for lvl, txt in alerts:
            cls = "alert-badge-bad" if lvl == "bad" else "alert-badge-warn"
            html.append(f"<div class='alert-badge {cls}'>🔔 {txt}</div>")
        html.append("</div>")
        _components.html("".join(html), height=10)
except (KeyError, AttributeError, TypeError, ValueError, IndexError, RuntimeError, pd.errors.ParserError) as _e:
    st.info(f"Alert overlay: {_e}")

if _module_enabled("serve_speed"):
    st.divider()

    # ===== SERVE SPEED (Prędkość zagrywki) =====
    st.subheader("Prędkość zagrywki (km/h)")
    st.caption("Jump / Float / Hybryd / VAR = próby / śr. km/h wg rodzaju zagrywki.")

    serves_spd = filtered[(filtered["skill"] == "S")].copy()
    # Wszystkie zagrywki (do pokrycia: z wpisaną prędkością vs bez)
    serves_all = serves_spd.copy()
    serves_spd = _ensure_serve_type(serves_spd)
    serves_all = _ensure_serve_type(serves_all)
    if "serve_speed" not in serves_spd.columns and "serve_speed" in df.columns:
        try:
            serves_spd["serve_speed"] = df.loc[serves_spd.index, "serve_speed"]
        except (KeyError, IndexError, TypeError, ValueError):
            serves_spd["serve_speed"] = np.nan

    serves_spd = serves_spd[serves_spd["serve_speed"].notna()].copy()

    if serves_spd.empty:
        st.info(
            "Brak prędkości zagrywki w danych (sprawdź, czy w polu 'custom' masz wpisy w formacie 1_095, 2_105, itp.)."
        )
    else:
        if team_filter and len(team_filter) == 1:
            tname = team_filter[0]
            tdf = serves_spd[serves_spd["team_name"] == tname]
            avg_v, max_v, min_v = _serve_speed_kpis(tdf)
            c1, c2, c3 = st.columns(3)
            c1.metric(f"{tname} – średnia", f"{avg_v} km/h")
            c2.metric("Maksimum", f"{max_v} km/h")
            c3.metric("Minimum", f"{min_v} km/h")
        else:
            avg_v, max_v, min_v = _serve_speed_kpis(serves_spd)
            c1, c2, c3 = st.columns(3)
            c1.metric("Średnia (globalnie)", f"{avg_v} km/h")
            c2.metric("Maksimum", f"{max_v} km/h")
            c3.metric("Minimum", f"{min_v} km/h")

        # Wykres prędkości – tryby prezentacji (bardziej czytelne meczowo)
        try:
            serves_spd = serves_spd.sort_values(
                ["setNumber", "exchange_id", "play_in_exchange"], kind="mergesort"
            ).reset_index(drop=True)
            serves_spd["seq"] = np.arange(1, len(serves_spd) + 1)
            serves_spd["serve_speed"] = pd.to_numeric(
                serves_spd["serve_speed"], errors="coerce"
            )

            color_field = (
                "team_name"
                if (not team_filter or len(team_filter) > 1)
                else "player_fullname"
            )
            tooltip_base = [
                alt.Tooltip("team_name:N", title="Zespół"),
                alt.Tooltip("player_fullname:N", title="Zawodnik"),
                alt.Tooltip("setNumber:Q", title="Set"),
                alt.Tooltip("serve_speed:Q", title="km/h", format=".1f"),
            ]

            chart_mode = st.radio(
                "Widok wykresu",
                ["Surowy trend", "Trend live (mediana 5)", "Rozkład zawodników"],
                horizontal=True,
                index=1,
                key="serve_speed_chart_mode",
            )

            if chart_mode == "Surowy trend":
                chart = _build_serve_speed_raw_chart(
                    serves_spd,
                    color_field=color_field,
                    tooltip_base=tooltip_base,
                )
                st.altair_chart(chart, width="stretch")

            elif chart_mode == "Trend live (mediana 5)":
                chart = _build_serve_speed_live_chart(
                    serves_spd,
                    color_field=color_field,
                    tooltip_base=tooltip_base,
                    window=5,
                )
                st.altair_chart(
                    chart,
                    width="stretch",
                )
                st.caption(_SERVE_SPEED_TREND_CAPTION)

            else:  # Rozkład zawodników
                dist = serves_spd.copy()
                teams_dist = sorted(
                    dist["team_name"].dropna().astype(str).unique().tolist()
                )
                if len(teams_dist) > 1:
                    pick_team = st.selectbox(
                        "Zespół (rozkład)",
                        teams_dist,
                        index=0,
                        key="serve_speed_dist_team_pick",
                    )
                    dist = dist[dist["team_name"].astype(str) == str(pick_team)].copy()

                if dist.empty:
                    st.info("Brak danych do rozkładu prędkości.")
                else:
                    cnt = (
                        dist.groupby("player_fullname", observed=True)
                        .size()
                        .rename("n")
                        .reset_index()
                        .sort_values("n", ascending=False, kind="mergesort")
                    )
                    max_top = int(max(1, cnt.shape[0]))
                    top_n = int(
                        st.slider(
                            "Top zawodników wg liczby prób",
                            min_value=1,
                            max_value=max_top,
                            value=min(8, max_top),
                            step=1,
                            key="serve_speed_dist_topn",
                        )
                    )
                    keep = cnt.head(top_n)["player_fullname"].astype(str).tolist()
                    dist = dist[dist["player_fullname"].astype(str).isin(keep)].copy()
                    order = keep

                    chart = _build_serve_speed_distribution_chart(
                        dist,
                        order=order,
                        tooltip_base=tooltip_base,
                    )
                    st.altair_chart(
                        chart,
                        width="stretch",
                    )
                    st.caption(_SERVE_SPEED_DISTRIBUTION_CAPTION)
        except (KeyError, AttributeError, TypeError, ValueError, RuntimeError) as e:
            st.info(f"Nie udało się narysować wykresu prędkości: {e}")

        # Ranking zawodników: średnia / max + próby + pokrycie + średnia per set
        rank_speed = (
            serves_spd.groupby(["team_name", "player_fullname"], observed=True)[
                "serve_speed"
            ]
            .agg(
                avg_kmh=lambda s: round(float(np.nanmean(s)), 1),
                max_kmh=lambda s: int(np.nanmax(s)),
                attempts_spd="count",
            )
            .reset_index()
        )

        rank_all = (
            serves_all.groupby(["team_name", "player_fullname"], observed=True)
            .size()
            .rename("attempts_all")
            .reset_index()
        )

        rank_players = rank_speed.merge(
            rank_all, on=["team_name", "player_fullname"], how="left"
        )
        rank_players["attempts_all"] = (
            pd.to_numeric(rank_players["attempts_all"], errors="coerce")
            .fillna(rank_players["attempts_spd"])
            .astype(int)
        )
        rank_players["attempts_spd"] = (
            pd.to_numeric(rank_players["attempts_spd"], errors="coerce")
            .fillna(0)
            .astype(int)
        )
        rank_players["Pokrycie %"] = np.where(
            rank_players["attempts_all"] > 0,
            (100.0 * rank_players["attempts_spd"] / rank_players["attempts_all"]).round(
                1
            ),
            np.nan,
        )

        # Średnia prędkość per set (kolumny: "Set 1 – km/h", ...)
        try:
            if "setNumber" in serves_spd.columns:
                _set_spd = (
                    serves_spd.groupby(
                        ["team_name", "player_fullname", "setNumber"], observed=True
                    )["serve_speed"]
                    .mean()
                    .reset_index()
                )
                _pivot = (
                    _set_spd.pivot(
                        index=["team_name", "player_fullname"],
                        columns="setNumber",
                        values="serve_speed",
                    )
                    .reset_index()
                )

                _new_cols = {}
                for _c in list(_pivot.columns):
                    if _c in ("team_name", "player_fullname"):
                        continue
                    try:
                        _ci = int(float(_c))
                        _new_cols[_c] = f"Set {_ci} – km/h"
                    except (TypeError, ValueError):
                        _new_cols[_c] = f"Set {_c} – km/h"
                if _new_cols:
                    _pivot = _pivot.rename(columns=_new_cols)

                rank_players = rank_players.merge(
                    _pivot, on=["team_name", "player_fullname"], how="left"
                )
        except (KeyError, TypeError, ValueError, pd.errors.ParserError) as e:
            try:
                _dbg_exception(e, "Serve speed: średnia per set w rankingu")
            except (NameError, AttributeError, TypeError, ValueError):
                pass
        try:
            rank_players = rank_players.merge(
                _serve_type_breakdown_compact(serves_spd),
                on=["team_name", "player_fullname"],
                how="left",
            )
        except (KeyError, TypeError, ValueError):
            pass

        rank_players = rank_players.sort_values(
            ["team_name", "avg_kmh", "max_kmh"], ascending=[True, False, False]
        )

        _rank_disp = rank_players.rename(
            columns={
                "team_name": "Zespół",
                "player_fullname": "Zawodnik",
                "avg_kmh": "Śr. km/h",
                "max_kmh": "Max km/h",
                "attempts_spd": "Próby (z prędkością)",
                "attempts_all": "Próby (łącznie)",
            }
        )

        _set_cols = [
            c
            for c in _rank_disp.columns
            if isinstance(c, str) and c.startswith("Set ") and "km/h" in c
        ]

        # Wymuś typy liczbowe (żeby nie było 103.300000 i żeby None -> NaN -> "—")
        try:
            _rank_disp["Śr. km/h"] = pd.to_numeric(
                _rank_disp["Śr. km/h"], errors="coerce"
            )
            _rank_disp["Max km/h"] = (
                pd.to_numeric(_rank_disp["Max km/h"], errors="coerce")
                .round(0)
                .astype("Int64")
            )
            _rank_disp["Próby (z prędkością)"] = (
                pd.to_numeric(
                    _rank_disp["Próby (z prędkością)"], errors="coerce"
                )
                .round(0)
                .astype("Int64")
            )
            _rank_disp["Próby (łącznie)"] = (
                pd.to_numeric(_rank_disp["Próby (łącznie)"], errors="coerce")
                .round(0)
                .astype("Int64")
            )
            _rank_disp["Pokrycie %"] = pd.to_numeric(
                _rank_disp["Pokrycie %"], errors="coerce"
            )
            for _c in _set_cols:
                _rank_disp[_c] = pd.to_numeric(_rank_disp[_c], errors="coerce")
        except (KeyError, TypeError, ValueError):
            pass
        _serve_type_cols = _serve_type_display_order(_rank_disp)
        _pref_cols = [
            c
            for c in [
                "Zespół",
                "Zawodnik",
                "Śr. km/h",
                "Max km/h",
                "Próby (z prędkością)",
                "Próby (łącznie)",
                "Pokrycie %",
            ]
            if c in _rank_disp.columns
        ]
        _ordered_cols = _pref_cols + _serve_type_cols + _set_cols
        _rest_cols = [c for c in _rank_disp.columns if c not in _ordered_cols]
        _rank_disp = _rank_disp[_ordered_cols + _rest_cols]

        show_compact_df(
            _rank_disp,
            float_cols=["Śr. km/h"] + _set_cols,
            int_cols=["Max km/h", "Próby (z prędkością)", "Próby (łącznie)"],
            percent_cols=["Pokrycie %"],
            precision=1,
            height=360,
            gradient_map=gradient_theme(
                green=["Śr. km/h", "Pokrycie %"] + _set_cols,
                orange=["Próby (z prędkością)", "Próby (łącznie)"],
            ),
        )
    st.divider()

    # 4️⃣ PORÓWNANIE ZAWODNIKÓW – EFEKT SERWISU (PRÓBY / ŚR. KM/H)
    st.markdown("#### Efekt zagrywki – próby / śr. prędkość (km/h)")
    try:
        base = serves_spd.copy()
        # Upewnij się, że mamy kolumnę z prędkością
        if "serve_speed" not in base.columns:
            base["serve_speed"] = np.nan
        base["serve_speed"] = pd.to_numeric(base["serve_speed"], errors="coerce")

        # Mapowanie efektów na czytelne etykiety kolumn
        # Agregacja: ile prób i jaka średnia prędkość dla każdego efektu
        agg = (
            base.groupby(["team_name", "player_fullname", "effect"], observed=True)
            .agg(
                próby=("effect", "size"),
                avg_kmh=(
                    "serve_speed",
                    lambda s: float(np.nanmean(s)) if len(s) else np.nan,
                ),
            )
            .reset_index()
        )
        # Zbuduj wartość komórki w formacie "próby/śr_km/h"
        agg["kolumna"] = agg["effect"].map(_SERVE_EFFECT_LABELS).fillna(
            agg["effect"].astype(str)
        )
        agg["wartość"] = agg.apply(
            lambda r: f"{int(r['próby'])}/{0 if pd.isna(r['avg_kmh']) else round(r['avg_kmh'], 1)}",
            axis=1,
        )

        # Pivot: każda kolumna to efekt serwisu (Punkt, As, Błąd, ...)
        pivot_eff = (
            agg.pivot(
                index=["team_name", "player_fullname"],
                columns="kolumna",
                values="wartość",
            )
            .fillna("—")
            .reset_index()
        )

        # Dodaj kolumnę ze średnią prędkością ogółem i liczbą wszystkich serwisów
        overall = (
            base.groupby(["team_name", "player_fullname"], observed=True)
            .agg(
                Śr_km_h=(
                    "serve_speed",
                    lambda s: round(float(np.nanmean(s)), 1) if len(s) else np.nan,
                ),
                Próby_łącznie=("effect", "size"),
            )
            .reset_index()
        )
        table = pivot_eff.merge(overall, on=["team_name", "player_fullname"], how="left")
        try:
            table = table.merge(
                _serve_type_breakdown_compact(base),
                on=["team_name", "player_fullname"],
                how="left",
            )
        except (KeyError, TypeError, ValueError):
            pass

        # Dodaj kolumny Z1/Z6/Z5 (próby/śr_km/h) na podstawie endZone w bieżącym meczu
        try:
            _zones_want = [1, 6, 5]
            z = (
                base[base.get("endZone").isin(_zones_want)]
                .groupby(["team_name", "player_fullname", "endZone"], observed=True)[
                    "serve_speed"
                ]
                .agg(
                    próby="size",
                    avg_kmh=lambda s: float(np.nanmean(s)) if len(s) else np.nan,
                )
                .reset_index()
            )
            z["wartość"] = z.apply(
                lambda r: f"{int(r['próby'])}/{0 if pd.isna(r['avg_kmh']) else round(r['avg_kmh'], 1)}",
                axis=1,
            )
            zpiv = (
                z.pivot(
                    index=["team_name", "player_fullname"],
                    columns="endZone",
                    values="wartość",
                )
                .rename(columns={1: "Zone_1", 6: "Zone_6", 5: "Zone_5"})
                .reset_index()
            )
            table = table.merge(zpiv, on=["team_name", "player_fullname"], how="left")
        except (KeyError, TypeError, ValueError):
            pass

        # Kolejność kolumn (jeśli niektórych efektów brak w danych, są pomijane)
        preferred_order = [
            "Punkt (#)",
            "As (A)",
            "Błąd (=)",
            "Overpass (/)",
            "High ball (+)",
            "Esclam. (!)",
            "Minus (-)",
        ]
        serve_type_cols = _serve_type_display_order(table)
        effect_cols = [c for c in preferred_order if c in table.columns]
        zone_cols = [c for c in ["Z1", "Z6", "Z5"] if c in table.columns]
        other_cols = [
            c
            for c in table.columns
            if c
            not in (
                ["team_name", "player_fullname"]
                + serve_type_cols
                + effect_cols
                + ["Śr_km_h", "Próby_łącznie"]
                + zone_cols
            )
        ]

        table = table[
            ["team_name", "player_fullname"]
            + serve_type_cols
            + effect_cols
            + ["Śr_km_h", "Próby_łącznie"]
            + zone_cols
            + other_cols
        ]

        # Sortowanie: najpierw zespół, potem liczba prób malejąco
        table = table.sort_values(["team_name", "Próby_łącznie"], ascending=[True, False])

        # Render
        show_compact_df(
            table.rename(
                columns={
                    "team_name": "Zespół",
                    "player_fullname": "Zawodnik",
                    "Śr_km_h": "Śr. km/h",
                    "Próby_łącznie": "Próby",
                }
            ),
            int_cols=["Próby"],
            float_cols=["Śr. km/h"],
            height=360,
        )
    except (KeyError, AttributeError, TypeError, ValueError, RuntimeError, pd.errors.ParserError) as e:
        st.warning(f"Błąd przy tabeli efektów serwisu: {e}")

    st.divider()


# ================================================
#  QUICK INSIGHTS – live kolejka dla trenera
# ================================================
st.sidebar.markdown("## ⚡️ Quick Insights (live)")

# --- Ustawienia UI
with st.sidebar:
    col_q1, col_q2 = st.columns(2)
    with col_q1:
        max_items = st.slider(
            "Ile wniosków", 3, 20, 8, help="Maksymalna liczba dymków do pokazania."
        )
    with col_q2:
        winN = st.slider(
            "Okno live",
            6,
            30,
            12,
            help="Ile ostatnich akcji danego zespołu liczyć w insightach live.",
        )
    sev_filter = st.multiselect(
        "Pokaż kategorie",
        options=["good", "warn", "bad", "info"],
        default=["good", "warn", "bad", "info"],
        help="Filtruj bąbelki po ważności",
    )

# --- Mini-styl dla dymków
st.sidebar.markdown(_QUICK_INSIGHTS_STYLE, unsafe_allow_html=True)


# --- Pomocnicze
def _chrono_sort(df_in):
    return df_in.sort_values(
        ["setNumber", "exchange_id", "play_in_exchange"], kind="mergesort"
    )


def _team_list_in_scope(df_in):
    t = df_in["team_name"].dropna().unique().tolist()
    # jeśli user wybrał w filtrze – trzymaj kolejność filtra
    if team_filter:
        ordered = [x for x in team_filter if x in t]
        rest = [x for x in t if x not in ordered]
        return ordered + rest
    return t


def _pct(num, den):
    return round(100 * num / den, 1) if den else 0.0


def _latest_window(df_in, team, skill, n):
    d = df_in[(df_in["team_name"] == team) & (df_in["skill"] == skill)].copy()
    if d.empty:
        return pd.DataFrame()
    d = _chrono_sort(d).tail(n)
    return d


def _emit(bag, severity, msg, meta=None):
    bag.append({"sev": severity, "msg": msg, "meta": meta or ""})


# --- Dane bazowe w zakresie widoku
df_scope = df[df["setNumber"].isin(set_filter)].copy()
if df_scope.empty:
    st.sidebar.info("Brak danych w aktualnych filtrach.")
else:
    df_scope = _chrono_sort(df_scope)

    # Events + SO/BP (cache)
    try:
        df_json = df_scope.to_json(orient="split")
        events_df = build_events_df_cached(df_json)
    except (TypeError, ValueError, KeyError, pd.errors.ParserError):
        events_df = None

    insights = []
    teams = _team_list_in_scope(df_scope)

    # ============ Reguły per zespół ============
    for team in teams:
        # --- okna live
        wA = _latest_window(df_scope, team, "A", winN)
        wR = _latest_window(df_scope, team, "R", winN)
        wS = _latest_window(df_scope, team, "S", winN)

        # Atak – live skuteczność i błędy
        if not wA.empty:
            a_pts = int((wA["effect"] == "#").sum())
            a_tot = len(wA)
            a_err = int((wA["effect"] == "=").sum())
            a_pct = _pct(a_pts, a_tot)
            if a_tot >= max(6, winN // 2) and a_pct <= 28:
                _emit(
                    insights,
                    "bad",
                    f"**{team}**: Atak spadł do **{a_pct}%** w ostatnich {a_tot} akcjach (#{a_pts}/{a_tot}, bł.: {a_err}).",
                    "live • A",
                )
            elif a_tot >= max(6, winN // 2) and a_pct >= 52:
                _emit(
                    insights,
                    "good",
                    f"**{team}**: Atak w formie **{a_pct}%** (#{a_pts}/{a_tot}, bł.: {a_err}) w ostatnim oknie.",
                    "live • A",
                )

        # Przyjęcie – live pozytywne %
        if not wR.empty:
            r_tot = len(wR)
            r_pos = int(((wR["effect"] == "#") | (wR["effect"] == "+")).sum())
            r_pct = _pct(r_pos, r_tot)
            if r_tot >= max(6, winN // 2) and r_pct <= 42:
                _emit(
                    insights,
                    "warn",
                    f"**{team}**: Przyjęcie tylko **{r_pct}%** (+/# {r_pos}/{r_tot}) w ostatnich {r_tot} akcjach.",
                    "live • R",
                )
            elif r_tot >= max(6, winN // 2) and r_pct >= 62:
                _emit(
                    insights,
                    "good",
                    f"**{team}**: Przyjęcie stabilne **{r_pct}%** (+/# {r_pos}/{r_tot}).",
                    "live • R",
                )

        # Serwis – live błędy
        if not wS.empty:
            s_tot = len(wS)
            s_err = int((wS["effect"] == "=").sum())
            s_ace = int((wS["effect"] == "#").sum())
            if s_err >= 3 and s_tot >= max(6, winN // 2):
                _emit(
                    insights,
                    "bad",
                    f"**{team}**: **{s_err}** błędy serwisu w ostatnich {s_tot} zagrywkach (asy: {s_ace}).",
                    "live • S",
                )
            elif s_ace >= 2 and s_tot >= max(6, winN // 2):
                _emit(
                    insights,
                    "good",
                    f"**{team}**: **{s_ace}** asy w ostatnich {s_tot} zagrywkach.",
                    "live • S",
                )

        # SO/BP – ogółem z cache (jeżeli mamy events)
        if isinstance(events_df, pd.DataFrame) and not events_df.empty:
            try:
                sym = team_symbol_from_name(df_scope, team)
                ev_json = events_df.to_json(orient="split")
                so_stats, bp_stats = rotation_sideout_breakpoint_cached(ev_json, sym)

                so_att = int(so_stats["attempts"].sum()) if not so_stats.empty else 0
                so_win = int(so_stats["wins"].sum()) if not so_stats.empty else 0
                bp_att = int(bp_stats["attempts"].sum()) if not bp_stats.empty else 0
                bp_win = int(bp_stats["wins"].sum()) if not bp_stats.empty else 0

                so_pct = _pct(so_win, so_att)
                bp_pct = _pct(bp_win, bp_att)

                if so_att >= 8 and so_pct <= 45:
                    _emit(
                        insights,
                        "warn",
                        f"**{team}**: Sideout **{so_pct}%** ({so_win}/{so_att}).",
                        "SO • rotacje",
                    )
                if bp_att >= 8 and bp_pct >= 45:
                    _emit(
                        insights,
                        "good",
                        f"**{team}**: Break Point **{bp_pct}%** ({bp_win}/{bp_att}).",
                        "BP • rotacje",
                    )
            except (KeyError, AttributeError, TypeError, ValueError, pd.errors.ParserError):
                pass

        # HOT/COLD – zawodnicy w oknie vs średnia meczu
        team_att = df_scope[
            (df_scope["team_name"] == team) & (df_scope["skill"] == "A")
        ].copy()
        if not team_att.empty:
            # średnia meczu per zawodnik
            agg_total = (
                team_att.groupby("player_fullname", observed=True)["effect"]
                .agg(tot="count", pts=lambda s: (s == "#").sum())
                .reset_index()
            )
            agg_total["pct"] = (agg_total["pts"] / agg_total["tot"] * 100).round(1)

            # ostatnie okno per zawodnik
            team_att = _chrono_sort(team_att)
            last_idx = team_att.groupby("player_fullname", observed=True).tail(winN)
            hot = []
            cold = []
            for p, grp in last_idx.groupby("player_fullname", observed=True):
                tot = len(grp)
                pts = int((grp["effect"] == "#").sum())
                pct = _pct(pts, tot)
                base = agg_total.loc[agg_total["player_fullname"] == p]
                if base.empty:
                    continue
                base_tot = int(base["tot"].values[0])
                base_pct = float(base["pct"].values[0])
                if tot >= 5 and base_tot >= 8 and pct >= base_pct + 12:
                    hot.append((p, pct, tot, base_pct))
                if tot >= 5 and base_tot >= 8 and pct <= max(0, base_pct - 15):
                    cold.append((p, pct, tot, base_pct))
            # emitiruj skrócone TOPY
            if hot:
                p, pct, tot, base_pct = sorted(hot, key=lambda x: x[1], reverse=True)[0]
                _emit(
                    insights,
                    "good",
                    f"**{team} – {p}**: 🔥 {pct}% w ostatnich {tot} atakach (śr. mecz {base_pct}%).",
                    "HOT • A",
                )
            if cold:
                p, pct, tot, base_pct = sorted(cold, key=lambda x: x[1])[0]
                _emit(
                    insights,
                    "warn",
                    f"**{team} – {p}**: 🧊 {pct}% w ostatnich {tot} atakach (śr. mecz {base_pct}%).",
                    "COLD • A",
                )

        # Kombinacje: overuse low-succ
        try:
            combos = ensure_combo_columns(
                df_scope[
                    (df_scope["team_name"] == team) & (df_scope["skill"] == "A")
                ].copy()
            )
            if not combos.empty:
                combos = _chrono_sort(combos)
                last = combos.tail(max(winN, 12))
                if not last.empty:
                    tok = "comb_token" if "comb_token" in last.columns else None
                    if tok:
                        use = (
                            last.groupby("comb_token", observed=True)["effect"]
                            .agg(tot="count", pts=lambda s: (s == "#").sum())
                            .reset_index()
                        )
                        use["pct"] = (use["pts"] / use["tot"] * 100).round(1)
                        total_last = int(use["tot"].sum())
                        use["share"] = (use["tot"] / max(1, total_last) * 100).round(1)
                        flag = use[(use["share"] >= 50) & (use["pct"] <= 30)]
                        if not flag.empty:
                            row = flag.sort_values("share", ascending=False).iloc[0]
                            _emit(
                                insights,
                                "bad",
                                f"**{team}**: {row[tok]} grane **{row['share']}%** w oknie, skuteczność tylko **{row['pct']}%**.",
                                "decyzje • combo",
                            )
        except (KeyError, AttributeError, TypeError, ValueError):
            pass

    # ----------- Prezentacja -----------
    # Filtruj, przytnij, nadaj emoji
    insights = [i for i in insights if i["sev"] in sev_filter][:max_items]

    # Render
    if not insights:
        st.sidebar.info("Brak wniosków dla bieżących progów/filtrów.")
    else:
        for it in insights:
            st.sidebar.markdown(
                _build_quick_insight_badge_html(it, emoji_map=_INSIGHT_EMOJI),
                unsafe_allow_html=True,
            )
        export_lines = _build_quick_insights_export_lines(
            insights, emoji_map=_INSIGHT_EMOJI
        )

        st.sidebar.download_button(
            "⬇️ Zapisz wnioski (.txt)",
            ("\n".join(export_lines)).encode("utf-8"),
            file_name="quick_insights.txt",
        )
    st.divider()

st.subheader("Skuteczność ataku zawodników – porównanie setów")

att_sets = df.copy()
att_sets = att_sets[
    (att_sets.get("skill") == "A") & (att_sets.get("setNumber").isin(set_filter))
]
if team_filter:
    att_sets = att_sets[att_sets.get("team_name").isin(team_filter)]
if "player_filter" in globals() and player_filter and player_filter != "(wszyscy)":
    att_sets = att_sets[att_sets.get("player_fullname") == player_filter]

if att_sets.empty:
    st.info("Brak ataków dla wybranych filtrów.")
else:
    c_as1, c_as2, c_as3 = st.columns([1.45, 0.8, 0.8])
    with c_as1:
        min_attempts_total = st.slider(
            "Minimalna łączna liczba ataków zawodnika (we wszystkich setach)",
            0,
            int(att_sets.shape[0]),
            2,
            key="attack_sets_min_attempts_total",
        )
    with c_as2:
        attack_sets_metric = st.selectbox(
            "Metryka",
            ["Pkt%", "Eff%"],
            index=0,
            key="attack_sets_metric_mode",
        )
    with c_as3:
        attack_sets_only_drops = st.checkbox(
            "Tylko spadki",
            value=False,
            key="attack_sets_only_drops",
            help="Pokaż tylko zawodników, których ostatni set jest słabszy niż TOTAL z meczu.",
        )
    grp = (
        att_sets.groupby(["player_fullname", "setNumber"], observed=True)["effect"]
        .agg(
            total="count",
            points=lambda s: (s == "#").sum(),
            errors=lambda s: (s == "=").sum(),
            blocked=lambda s: (s == "/").sum(),
        )
        .reset_index()
    )
    grp["success_pct"] = (grp["points"] / grp["total"] * 100).round(1)
    grp["eff_pct"] = np.where(
        grp["total"] > 0,
        (100.0 * (grp["points"] - grp["errors"] - grp["blocked"]) / grp["total"]).round(1),
        np.nan,
    )

    totals = (
        grp.groupby("player_fullname", observed=True)
        .agg(
            sum_total=("total", "sum"),
            sum_points=("points", "sum"),
            sum_errors=("errors", "sum"),
            sum_blocked=("blocked", "sum"),
        )
        .reset_index()
    )
    totals["success_pct"] = np.where(
        totals["sum_total"] > 0,
        (100.0 * totals["sum_points"] / totals["sum_total"]).round(1),
        np.nan,
    )
    totals["eff_pct"] = np.where(
        totals["sum_total"] > 0,
        (
            100.0
            * (totals["sum_points"] - totals["sum_errors"] - totals["sum_blocked"])
            / totals["sum_total"]
        ).round(1),
        np.nan,
    )
    totals["TOTAL T/P"] = (
        totals["sum_total"].fillna(0).astype(int).astype(str)
        + "/"
        + totals["sum_points"].fillna(0).astype(int).astype(str)
    )

    grp = grp.merge(totals[["player_fullname", "sum_total"]], on="player_fullname", how="left")
    grp = grp[grp["sum_total"] >= min_attempts_total].copy()
    totals = totals[totals["sum_total"] >= min_attempts_total].copy()

    if grp.empty:
        st.info("Brak zawodników spełniających minimalną liczbę prób.")
    else:
        metric_col = "success_pct" if attack_sets_metric == "Pkt%" else "eff_pct"
        pivot_metric = (
            grp.pivot(index="player_fullname", columns="setNumber", values=metric_col)
            .fillna(0)
            .round(1)
        )
        pivot_tot = (
            grp.pivot(index="player_fullname", columns="setNumber", values="total")
            .fillna(0)
            .astype(int)
        )

        last_set_rows = (
            grp.sort_values(["player_fullname", "setNumber"], kind="mergesort")
            .groupby("player_fullname", observed=True)
            .tail(1)[["player_fullname", "setNumber", metric_col]]
            .rename(columns={"setNumber": "Ost. set nr", metric_col: "Ost. set metr."})
        )
        best_set_rows = (
            grp.sort_values(
                ["player_fullname", metric_col, "total", "setNumber"],
                ascending=[True, False, False, True],
                kind="mergesort",
            )
            .groupby("player_fullname", observed=True)
            .head(1)[["player_fullname", "setNumber", metric_col, "total", "points"]]
            .rename(
                columns={
                    "setNumber": "Best set nr",
                    metric_col: "Best set metr.",
                    "total": "Best set total",
                    "points": "Best set points",
                }
            )
        )
        worst_set_rows = (
            grp.sort_values(
                ["player_fullname", metric_col, "total", "setNumber"],
                ascending=[True, True, False, True],
                kind="mergesort",
            )
            .groupby("player_fullname", observed=True)
            .head(1)[["player_fullname", "setNumber", metric_col, "total", "points"]]
            .rename(
                columns={
                    "setNumber": "Worst set nr",
                    metric_col: "Worst set metr.",
                    "total": "Worst set total",
                    "points": "Worst set points",
                }
            )
        )
        totals = totals.merge(last_set_rows, on="player_fullname", how="left")
        totals = totals.merge(best_set_rows, on="player_fullname", how="left")
        totals = totals.merge(worst_set_rows, on="player_fullname", how="left")
        totals["Δ Ost. vs TOTAL (pp)"] = (
            pd.to_numeric(totals["Ost. set metr."], errors="coerce")
            - pd.to_numeric(totals[metric_col], errors="coerce")
        ).round(1)
        totals["Ost. set"] = np.where(
            pd.notna(pd.to_numeric(totals["Ost. set nr"], errors="coerce")),
            "S" + pd.to_numeric(totals["Ost. set nr"], errors="coerce").round(0).astype("Int64").astype(str),
            "—",
        )
        totals["Best set"] = np.where(
            pd.notna(pd.to_numeric(totals["Best set nr"], errors="coerce")),
            "S"
            + pd.to_numeric(totals["Best set nr"], errors="coerce").round(0).astype("Int64").astype(str)
            + " "
            + pd.to_numeric(totals["Best set metr."], errors="coerce").round(1).astype(str)
            + "% ("
            + pd.to_numeric(totals["Best set total"], errors="coerce").fillna(0).astype(int).astype(str)
            + "/"
            + pd.to_numeric(totals["Best set points"], errors="coerce").fillna(0).astype(int).astype(str)
            + ")",
            "—",
        )
        totals["Worst set"] = np.where(
            pd.notna(pd.to_numeric(totals["Worst set nr"], errors="coerce")),
            "S"
            + pd.to_numeric(totals["Worst set nr"], errors="coerce").round(0).astype("Int64").astype(str)
            + " "
            + pd.to_numeric(totals["Worst set metr."], errors="coerce").round(1).astype(str)
            + "% ("
            + pd.to_numeric(totals["Worst set total"], errors="coerce").fillna(0).astype(int).astype(str)
            + "/"
            + pd.to_numeric(totals["Worst set points"], errors="coerce").fillna(0).astype(int).astype(str)
            + ")",
            "—",
        )

        if attack_sets_only_drops:
            keep_players = totals[
                pd.to_numeric(totals["Δ Ost. vs TOTAL (pp)"], errors="coerce") < 0
            ]["player_fullname"].astype(str)
            grp = grp[grp["player_fullname"].astype(str).isin(keep_players)].copy()
            totals = totals[totals["player_fullname"].astype(str).isin(keep_players)].copy()
            if grp.empty:
                st.info("Brak zawodników ze spadkiem w ostatnim secie vs TOTAL.")
                grp = pd.DataFrame()

    if not grp.empty:
        pivot_metric = (
            grp.pivot(index="player_fullname", columns="setNumber", values=metric_col)
            .fillna(0)
            .round(1)
        )
        pivot_tot = (
            grp.pivot(index="player_fullname", columns="setNumber", values="total")
            .fillna(0)
            .astype(int)
        )
        pivot_pts = (
            grp.pivot(index="player_fullname", columns="setNumber", values="points")
            .fillna(0)
            .astype(int)
        )

        order_metric = pd.to_numeric(
            totals.set_index("player_fullname")[metric_col].reindex(pivot_metric.index),
            errors="coerce",
        ).fillna(-999.0)
        sum_tot = pivot_tot.sum(axis=1)
        order_idx = (
            pd.DataFrame({"total_metric": order_metric, "sum_tot": sum_tot})
            .sort_values(["total_metric", "sum_tot"], ascending=[False, False], kind="mergesort")
            .index
        )

        # Zbuduj tabelę: TOTAL + delta + per set (metryka | T/P)
        sets_cols = list(pivot_metric.columns)
        total_metric_col = f"TOTAL {attack_sets_metric}"
        display_tbl = pd.DataFrame(index=pivot_metric.index)
        totals_idx = totals.set_index("player_fullname")
        display_tbl[total_metric_col] = pd.to_numeric(
            totals_idx[metric_col].reindex(display_tbl.index),
            errors="coerce",
        ).round(1)
        display_tbl["TOTAL T/P"] = totals_idx["TOTAL T/P"].reindex(display_tbl.index)
        display_tbl["Ost. set"] = totals_idx["Ost. set"].reindex(display_tbl.index)
        display_tbl["Δ Ost. vs TOTAL (pp)"] = pd.to_numeric(
            totals_idx["Δ Ost. vs TOTAL (pp)"].reindex(display_tbl.index),
            errors="coerce",
        ).round(1)
        display_tbl["Best set"] = totals_idx["Best set"].reindex(display_tbl.index)
        display_tbl["Worst set"] = totals_idx["Worst set"].reindex(display_tbl.index)
        for s in sets_cols:
            display_tbl[f"Set {s} {attack_sets_metric}"] = pivot_metric[s]
            display_tbl[f"Set {s} T/P"] = (
                pivot_tot[s].astype(str)
                + "/"
                + pivot_pts[s].astype(str)
                + np.where(pivot_tot[s] < 3, " !", "")
            )

        # Kolejność
        display_tbl = (
            display_tbl.loc[order_idx]
            .reset_index()
            .rename(columns={"player_fullname": "zawodnik"})
        )

        st.caption(
            f"Metryka: **{attack_sets_metric}**. `TOTAL` = cały mecz, `Δ Ost. vs TOTAL` = ostatni set minus TOTAL (w pp), `Best/Worst set` = najlepszy i najsłabszy set zawodnika. W `T/P` znak `!` oznacza małą próbkę (<3 ataki)."
        )

        percent_cols_hl = [c for c in display_tbl.columns if str(c).endswith("%")]
        set_metric_cols = [f"Set {s} {attack_sets_metric}" for s in sets_cols]

        show_compact_df(
            display_tbl,
            height=320,
            percent_cols=percent_cols_hl,
            float_cols=["Δ Ost. vs TOTAL (pp)"],
            highlight_rowwise_max_cols=set_metric_cols,
            gradient_map=gradient_theme(
                green=[total_metric_col] + set_metric_cols,
                orange=["Δ Ost. vs TOTAL (pp)"],
            ),
        )

        with st.expander("Pokaż same pivoty (debug / eksport)"):
            st.write(f"Metryka ({attack_sets_metric}):")
            st.dataframe(
                pivot_metric.rename(columns=lambda c: str(c))
                .loc[order_idx]
                .reset_index()
                .rename(columns={"player_fullname": "zawodnik"}),
                width="stretch",
            )
            st.write("Próby (T):")
            st.dataframe(
                pivot_tot.rename(columns=lambda c: str(c))
                .loc[order_idx]
                .reset_index()
                .rename(columns={"player_fullname": "zawodnik"}),
                width="stretch",
            )
            st.write("Punkty (P):")
            st.dataframe(
                pivot_pts.rename(columns=lambda c: str(c))
                .loc[order_idx]
                .reset_index()
                .rename(columns={"player_fullname": "zawodnik"}),
                width="stretch",
            )
            st.write("TOTAL / delta:")
            st.dataframe(
                totals.set_index("player_fullname")
                .reindex(order_idx)
                .reset_index()[["player_fullname", metric_col, "TOTAL T/P", "Ost. set", "Δ Ost. vs TOTAL (pp)", "Best set", "Worst set"]]
                .rename(
                    columns={
                        "player_fullname": "zawodnik",
                        metric_col: total_metric_col,
                    }
                ),
                width="stretch",
            )
if _module_enabled("serve_vs_receive"):
    try:
        _serve_rx_teams_inline = sorted(
            filtered["team_name"].dropna().astype(str).unique().tolist()
        )
    except (KeyError, AttributeError, TypeError, ValueError):
        _serve_rx_teams_inline = []
    render_serve_vs_receive_panel(
        filtered,
        team_list=_serve_rx_teams_inline,
        set_filter=set_filter,
    )
st.divider()

# ==============================
# ▶️ Chronologia po przyjęciu (kolor wg jakości R)
#   Zielony: + / #
#   Pomarańczowy: !
#   Czerwony: - / /
#   Kafelek: wynik, baza (K1/K7/K2/KE), typ (F/B/C/P/S), rotacja, atakujący, kombinacja + efekt
# ==============================
st.subheader("Sideout – ostatnie wymiany")

try:
    base_scope = df.copy() if isinstance(df, pd.DataFrame) else pd.DataFrame()
    if set_filter and "setNumber" in base_scope.columns:
        base_scope = base_scope[base_scope["setNumber"].isin(set_filter)].copy()
    sideout_scope_ready = _panel_data_ready(
        base_scope,
        "Sideout – ostatnie wymiany",
        required_cols=["setNumber", "exchange_id", "team_name"],
        empty_msg="brak wymian po filtrach.",
    )
    if not sideout_scope_ready:
        base_scope = pd.DataFrame(columns=["setNumber", "exchange_id", "team_name"])
    team_names_so = sorted(base_scope["team_name"].dropna().astype(str).unique().tolist())
    if not team_names_so:
        if sideout_scope_ready:
            st.info("Brak danych wymian do chronologii.")
    else:
        _focus_default = str(
            st.session_state.get("sideout_recent_focus_team")
            or st.session_state.get("bench_focus_team")
            or ALURON_NAME
        )
        if _focus_default not in team_names_so:
            _focus_default = ALURON_NAME if ALURON_NAME in team_names_so else team_names_so[0]

        c_so1, c_so2, c_so3 = st.columns([1.2, 0.7, 0.7])
        with c_so1:
            focus_team_sideout = st.selectbox(
                "Zespół (My SO)",
                team_names_so,
                index=team_names_so.index(_focus_default),
                key="sideout_recent_focus_team",
            )
        with c_so2:
            N = st.select_slider(
                "Okno",
                options=[8, 12, 16, 24],
                value=12,
                key="sideout_recent_window",
            )
        with c_so3:
            sideout_mode = st.radio(
                "Widok",
                ["Compact", "Expand"],
                horizontal=True,
                index=0,
                key="sideout_display_mode",
            )
        sideout_expanded = str(sideout_mode) == "Expand"
        st.caption("Tło = jakość przyjęcia • ramka = wynik sideoutu • pasek pokazuje prawdziwą kolejność wymian z meczu.")

        ev_scope = build_events_df(base_scope.copy())
        if ev_scope.empty:
            st.info("Brak danych wymian do chronologii.")
        else:
            base_scope["_ex_order"] = np.arange(len(base_scope), dtype=int)
            ex_order = (
                base_scope.dropna(subset=["exchange_id"])
                .groupby(["setNumber", "exchange_id"], observed=True)["_ex_order"]
                .min()
                .reset_index()
            )
            ev_scope = ev_scope.merge(ex_order, on=["setNumber", "exchange_id"], how="left")
            ev_scope = ev_scope.sort_values(["setNumber", "_ex_order"], kind="mergesort")

            focus_sym = team_symbol_from_name(base_scope, focus_team_sideout)
            opp_team_sideout = next((t for t in team_names_so if str(t) != str(focus_team_sideout)), None)
            opp_sym = team_symbol_from_name(base_scope, opp_team_sideout) if opp_team_sideout else None

            ev_all_recent = ev_scope.tail(int(N)).copy()
            ev_focus_recent = (
                ev_scope[ev_scope["receiving_team"].astype(str) == str(focus_sym)].tail(int(N)).copy()
                if focus_sym
                else pd.DataFrame()
            )
            ev_opp_recent = (
                ev_scope[ev_scope["receiving_team"].astype(str) == str(opp_sym)].tail(int(N)).copy()
                if opp_sym
                else pd.DataFrame()
            )

            recent_ids_parts = [
                x[["exchange_id"]].copy()
                for x in [ev_all_recent, ev_focus_recent, ev_opp_recent]
                if x is not None and not x.empty and "exchange_id" in x.columns
            ]
            if not recent_ids_parts:
                st.info("Brak danych do narysowania paska.")
            else:
                recent_ids = (
                    pd.concat(recent_ids_parts, ignore_index=True)["exchange_id"]
                    .dropna()
                    .astype(str)
                    .unique()
                    .tolist()
                )
                plays_scope = base_scope[base_scope["exchange_id"].astype(str).isin(recent_ids)].copy()
                plays_scope = plays_scope.sort_values(
                    ["setNumber", "_ex_order", "play_in_exchange"], kind="mergesort"
                )
                play_groups = {
                    str(ex): g.sort_values("play_in_exchange", kind="mergesort")
                    for ex, g in plays_scope.groupby("exchange_id", observed=True)
                }

                import re as _re

                def _first_text(row_like, cols):
                    try:
                        for c in cols:
                            if (
                                c in row_like.columns
                                and not row_like.empty
                                and pd.notna(row_like[c].iloc[0])
                            ):
                                v = row_like[c].iloc[0]
                                if isinstance(v, str) and v.strip():
                                    return v
                    except (AttributeError, KeyError, IndexError, TypeError, ValueError):
                        pass
                    return None

                def _parse_base_typ_from_text(txt: str):
                    if not isinstance(txt, str):
                        return None, None
                    u = txt.upper()
                    base = None
                    if _re.search(r"\bK\s*E\b", u):
                        base = "KE"
                    else:
                        m = _re.search(r"\bK\s*([127])\b", u)
                        if m:
                            base = f"K{m.group(1)}"
                    typ = None
                    m = _re.search(r"\b([FBCPS])\b", u) or _re.search(r"\b([FBCPS])\s*\d", u)
                    if m:
                        typ = m.group(1)
                    return base, typ

                def _map_target_attacker(val):
                    if val is None:
                        return None
                    s = str(val).strip().upper()
                    m = {
                        "F": "F",
                        "FRONT": "F",
                        "B": "B",
                        "BACK": "B",
                        "C": "C",
                        "CENTER": "C",
                        "MIDDLE": "C",
                        "P": "P",
                        "PIPE": "P",
                        "S": "S",
                        "SETTER": "S",
                        "TIP": "S",
                    }
                    return m.get(s)

                def _z_to_int(z):
                    try:
                        if pd.isna(z):
                            return None
                    except (TypeError, ValueError):
                        pass
                    if isinstance(z, (int, np.integer)):
                        return int(z)
                    s = str(z).strip().upper()
                    m = _re.search(r"([1-9])", s)
                    return int(m.group(1)) if m else None

                def _combo_from_text(txt: str):
                    if not isinstance(txt, str) or not txt.strip():
                        return None
                    u = txt.upper()
                    u = _re.sub(r"[\s,\.]+", "", u)
                    m = _re.search(r"X([FBCPS])([1-9])", u)
                    if m:
                        return f"X{m.group(1)}{m.group(2)}"
                    m = _re.search(r"X([1-9])([1-9])", u)
                    if m:
                        return f"X{m.group(1)}{m.group(2)}"
                    m = _re.search(r"X([1-9])", u)
                    if m:
                        return f"X{m.group(1)}"
                    m = _re.search(r"V([1-9P])", u)
                    if m:
                        return f"V{m.group(1)}"
                    m = _re.search(r"\bX?([FBCPS])([1-9])\b", u)
                    if m:
                        return f"X{m.group(1)}{m.group(2)}"
                    return None

                def _compose_combo(Atxt, Rtxt, Etxt, typ_letter, startz, endz):
                    for t in (Atxt, Etxt, Rtxt):
                        c = _combo_from_text(t)
                        if c:
                            return c
                    ez = _z_to_int(endz)
                    sz = _z_to_int(startz)
                    if typ_letter in {"F", "B", "C", "P", "S"} and ez:
                        return f"X{typ_letter}{ez}"
                    if sz and ez:
                        return f"X{sz}{ez}"
                    if ez:
                        return f"X{ez}"
                    return "—"

                def _short_name(name: object) -> str:
                    s = str(name or "").strip()
                    if not s or s in {"nan", "None", "<NA>", "—"}:
                        return ""
                    return s.split()[-1]

                def _rx_group(eff: object) -> str:
                    s = str(eff or "").strip()
                    if s in {"#", "+"}:
                        return "R#+"
                    if s == "!":
                        return "R!"
                    if s in {"-", "/", "="}:
                        return "R-/="
                    return "R?"

                def _status_reason(ex_df: pd.DataFrame, recv_sym: str, rec_eff: str, Arow: pd.DataFrame, won: bool) -> str:
                    att_eff = ""
                    if Arow is not None and not Arow.empty and "effect" in Arow.columns and pd.notna(Arow["effect"].iloc[0]):
                        att_eff = str(Arow["effect"].iloc[0]).strip()
                    if won:
                        if att_eff == "#":
                            return "K1#"
                        if att_eff:
                            return f"K1{att_eff}"
                        return "SO win"
                    if rec_eff == "=":
                        return "R="
                    if att_eff in {"=", "/", "-", "!"}:
                        return f"A{att_eff}"

                    own = ex_df[ex_df["team"].astype(str) == str(recv_sym)].copy()
                    own = own.sort_values("play_in_exchange", kind="mergesort")
                    if not own.empty:
                        last = own.iloc[-1]
                        sk = str(last.get("skill") or "").strip().upper()
                        eff = str(last.get("effect") or "").strip()
                        if sk == "R" and eff == "=":
                            return "R="
                        if sk and eff and eff not in {"nan", "None", "<NA>"}:
                            return f"{sk}{eff}"
                        if sk:
                            return sk
                    return "transition lost"

                def _build_tile_from_event(evr: pd.Series) -> dict | None:
                    ex_id = evr.get("exchange_id")
                    if pd.isna(ex_id):
                        return None
                    ex_df = play_groups.get(str(ex_id))
                    if ex_df is None or ex_df.empty:
                        return None

                    recv_sym = evr.get("receiving_team")
                    if pd.isna(recv_sym):
                        return None
                    recv_sym = str(recv_sym)

                    Rrow = ex_df[
                        (ex_df["team"].astype(str) == recv_sym)
                        & (ex_df["skill"].astype(str) == "R")
                    ].head(1)
                    if Rrow is None or Rrow.empty:
                        return None

                    rec_eff = str(Rrow["effect"].iloc[0]) if pd.notna(Rrow["effect"].iloc[0]) else "?"
                    if rec_eff in {"#", "+"}:
                        bg = "#16a34a"
                    elif rec_eff == "!":
                        bg = "#f59e0b"
                    elif rec_eff in {"-", "/", "="}:
                        bg = "#ef4444"
                    else:
                        bg = "#9ca3af"

                    rec_player = ""
                    try:
                        if "player_fullname" in Rrow.columns and pd.notna(Rrow["player_fullname"].iloc[0]):
                            rec_player = str(Rrow["player_fullname"].iloc[0])
                    except (AttributeError, KeyError, IndexError, TypeError, ValueError):
                        rec_player = ""

                    Erow = ex_df[
                        (ex_df["team"].astype(str) == recv_sym)
                        & (ex_df["skill"].astype(str) == "E")
                    ].head(1)
                    Arow = ex_df[
                        (ex_df["team"].astype(str) == recv_sym)
                        & (ex_df["skill"].astype(str) == "A")
                    ].head(1)

                    Etxt = _first_text(Erow, ["code", "combination", "custom", "_combo_raw"]) or ""
                    Rtxt = _first_text(Rrow, ["code", "combination", "custom", "_combo_raw"]) or ""
                    Atxt = _first_text(Arow, ["code", "combination", "custom", "_combo_raw"]) or ""

                    call_text_primary = Etxt or Rtxt or Atxt
                    base, typ_from_text = _parse_base_typ_from_text(call_text_primary)
                    if not base:
                        b2, _ = _parse_base_typ_from_text(Atxt)
                        base = b2

                    typ = None
                    if Erow is not None and not Erow.empty:
                        if "targetAttacker" in Erow.columns and pd.notna(Erow["targetAttacker"].iloc[0]):
                            typ = _map_target_attacker(Erow["targetAttacker"].iloc[0])
                        if (
                            not typ
                            and "play_phase" in Erow.columns
                            and pd.notna(Erow["play_phase"].iloc[0])
                        ):
                            typ = (
                                _map_target_attacker(Erow["play_phase"].iloc[0])
                                or str(Erow["play_phase"].iloc[0]).strip().upper()[:1]
                            )
                    if not typ and Arow is not None and not Arow.empty:
                        if "targetAttacker" in Arow.columns and pd.notna(Arow["targetAttacker"].iloc[0]):
                            typ = _map_target_attacker(Arow["targetAttacker"].iloc[0])
                        if (
                            not typ
                            and "play_phase" in Arow.columns
                            and pd.notna(Arow["play_phase"].iloc[0])
                        ):
                            typ = (
                                _map_target_attacker(Arow["play_phase"].iloc[0])
                                or str(Arow["play_phase"].iloc[0]).strip().upper()[:1]
                            )
                    if not typ:
                        _, typ_from_text_A = _parse_base_typ_from_text(Atxt)
                        typ = typ_from_text_A or typ_from_text
                    if typ not in {"F", "B", "C", "P", "S"}:
                        typ = None

                    startz_num = None
                    endz_num = None
                    set_startz_num = None
                    set_start_subz = ""
                    if Arow is not None and not Arow.empty:
                        try:
                            if "startZone" in Arow.columns and pd.notna(Arow["startZone"].iloc[0]):
                                startz_num = int(Arow["startZone"].iloc[0])
                        except (TypeError, ValueError):
                            startz_num = None
                        try:
                            if "endZone" in Arow.columns and pd.notna(Arow["endZone"].iloc[0]):
                                endz_num = int(Arow["endZone"].iloc[0])
                        except (TypeError, ValueError):
                            endz_num = None
                    if Erow is not None and not Erow.empty:
                        try:
                            if "startZone" in Erow.columns and pd.notna(Erow["startZone"].iloc[0]):
                                set_startz_num = int(Erow["startZone"].iloc[0])
                        except (TypeError, ValueError):
                            set_startz_num = None
                        try:
                            if "startSubZone" in Erow.columns and pd.notna(Erow["startSubZone"].iloc[0]):
                                set_start_subz = str(Erow["startSubZone"].iloc[0]).strip().upper()
                        except (TypeError, ValueError):
                            set_start_subz = ""
                    if set_startz_num is None and isinstance(startz_num, (int, np.integer)):
                        set_startz_num = int(startz_num)
                        try:
                            if Arow is not None and not Arow.empty and "startSubZone" in Arow.columns and pd.notna(Arow["startSubZone"].iloc[0]):
                                set_start_subz = str(Arow["startSubZone"].iloc[0]).strip().upper()
                        except (AttributeError, KeyError, IndexError, TypeError, ValueError):
                            pass

                    comb_str = _compose_combo(Atxt, Rtxt, Etxt, typ, startz_num, endz_num)
                    comb = comb_str
                    endz = str(endz_num) if isinstance(endz_num, (int, np.integer)) else ""
                    dir_icon = {"1": "↙", "5": "↘", "6": "↓", "4": "↖", "2": "↗"}.get(endz, "")

                    att_eff = "—"
                    if Arow is not None and not Arow.empty and "effect" in Arow.columns and pd.notna(Arow["effect"].iloc[0]):
                        att_eff = str(Arow["effect"].iloc[0]).strip()

                    attacker = ""
                    try:
                        if Arow is not None and not Arow.empty and "player_fullname" in Arow.columns and pd.notna(Arow["player_fullname"].iloc[0]):
                            attacker = str(Arow["player_fullname"].iloc[0])
                    except (AttributeError, KeyError, IndexError, TypeError, ValueError):
                        attacker = ""

                    try:
                        if (
                            isinstance(comb, str)
                            and comb.startswith("X")
                            and typ
                            and not _re.match(r"^X[A-Z]", comb)
                        ):
                            if isinstance(endz_num, (int, np.integer)):
                                comb = f"X{typ}{int(endz_num)}"
                            else:
                                nums = _re.findall(r"\d+", comb or "")
                                if nums:
                                    comb = f"X{typ}{nums[-1]}"
                    except (TypeError, ValueError):
                        pass

                    if not base:
                        b3, _ = _parse_base_typ_from_text(Atxt)
                        base = b3 or "—"

                    try:
                        setter_rot = evr.get("home_setterAt") if recv_sym == "*" else evr.get("away_setterAt")
                    except (AttributeError, KeyError, TypeError, ValueError):
                        setter_rot = "?"

                    try:
                        opp_rot = evr.get("away_setterAt") if recv_sym == "*" else evr.get("home_setterAt")
                    except (AttributeError, KeyError, TypeError, ValueError):
                        opp_rot = None
                    try:
                        opp_rot_int = _scalar_int(opp_rot, default=None)
                    except (TypeError, ValueError):
                        opp_rot_int = None

                    recv_team_name = ""
                    try:
                        recv_team_name = (
                            ex_df.loc[ex_df["team"].astype(str) == recv_sym, "team_name"]
                            .dropna()
                            .astype(str)
                            .iloc[0]
                        )
                    except (KeyError, AttributeError, IndexError, TypeError, ValueError):
                        recv_team_name = ""

                    sh = ex_df["score_home"].dropna()
                    sa = ex_df["score_away"].dropna()
                    try:
                        score_txt = f"{int(sh.iloc[-1])}–{int(sa.iloc[-1])}"
                    except (IndexError, TypeError, ValueError):
                        score_txt = "—"

                    won = str(evr.get("point")) == recv_sym
                    reason = _status_reason(ex_df, recv_sym, rec_eff, Arow, won)
                    status_txt = "SO WIN" if won else "SO LOST"
                    rec_short = _short_name(rec_player)
                    att_short = _short_name(attacker)
                    if rec_short and att_short and rec_short != att_short:
                        flow_txt = f"{rec_short} -> {att_short}"
                    else:
                        flow_txt = att_short or rec_short or "—"

                    return {
                        "bg": bg,
                        "border": "#22c55e" if won else "#ef4444",
                        "score": score_txt,
                        "base": base or "—",
                        "typ": typ or "?",
                        "rot": setter_rot if setter_rot is not None else "?",
                        "att": attacker,
                        "att_short": att_short,
                        "rec": rec_player,
                        "rec_short": rec_short,
                        "flow": flow_txt,
                        "comb": comb,
                        "comb_str": comb_str,
                        "dir": dir_icon,
                        "eff": att_eff,
                        "attack_sig": (
                            f"{(base or '').strip()}"
                            f"{(typ or '').strip()}"
                            f"{str(int(set_startz_num)) if isinstance(set_startz_num, (int, np.integer)) else ''}"
                            f"{set_start_subz if set_start_subz else ''}"
                            if ((base and base != "—") or (typ and typ != "?"))
                            else ""
                        ),
                        "rx_eff": rec_eff,
                        "rx_group": _rx_group(rec_eff),
                        "status_text": status_txt,
                        "status_reason": reason,
                        "won": bool(won),
                        "team_name": recv_team_name,
                        "opp_rot": opp_rot_int,
                    }

                def _tiles_from_events(ev_df: pd.DataFrame) -> list[dict]:
                    out = []
                    if ev_df is None or ev_df.empty:
                        return out
                    for _, evr in ev_df.iterrows():
                        tile = _build_tile_from_event(evr)
                        if tile is not None:
                            out.append(tile)
                    return out

                tiles_all = _tiles_from_events(ev_all_recent)
                tiles_focus = _tiles_from_events(ev_focus_recent)
                tiles_opp = _tiles_from_events(ev_opp_recent)

                OPP_SETTER_FRONT_ROTS = {2, 3, 4}
                OPP_SETTER_BACK_ROTS = {1, 6, 5}
                tiles_focus_opp_setter_front = [
                    t for t in tiles_focus if pd.notna(t.get("opp_rot")) and int(t.get("opp_rot")) in OPP_SETTER_FRONT_ROTS
                ]
                tiles_focus_opp_opp_on_block = [
                    t for t in tiles_focus if pd.notna(t.get("opp_rot")) and int(t.get("opp_rot")) in OPP_SETTER_BACK_ROTS
                ]

                def _render_tiles_row(title: str, tiles_list: list[dict], *, key: str, height: int = 176) -> None:
                    if not tiles_list:
                        st.caption(f"{title}: —")
                        return
                    st.caption(f"{title}: {_sideout_summary_text_ui(tiles_list)}")
                    html_block = _build_sideout_tiles_row_html(
                        tiles_list,
                        key=key,
                        html_escape=html_escape,
                    )
                    _components.html(html_block, height=height)

                if not tiles_all and not tiles_focus and not tiles_opp:
                    st.info("Brak danych do narysowania paska.")
                else:
                    _sideout_focus_txt = _sideout_focus_sentence_ui(
                        tiles_focus,
                        tiles_focus_opp_setter_front,
                        tiles_focus_opp_opp_on_block,
                    )
                    if sideout_expanded:
                        st.caption("Summary: " + _sideout_focus_txt)
                    else:
                        _sideout_items = []
                        _parts = [p.strip() for p in str(_sideout_focus_txt or "").split("•") if p.strip()]
                        for idx, part in enumerate(_parts):
                            if idx == 0 and part.startswith("My SO "):
                                _m = re.search(r"My SO\s+(\d+)\s*/\s*(\d+)", part)
                                if _m:
                                    _w, _t = int(_m.group(1)), int(_m.group(2))
                                    _pct = (100.0 * _w / max(_t, 1)) if _t > 0 else 0.0
                                    _kind = "good" if _pct >= 60.0 else ("warn" if _pct >= 45.0 else "bad")
                                    _sideout_items.append((_kind, part))
                                    continue
                            _sideout_items.append(("warn", part))
                        st.markdown(
                            build_what_now_html(
                                "What now",
                                _sideout_items[:3],
                                html_escape=html_escape,
                            ),
                            unsafe_allow_html=True,
                        )
                    _render_tiles_row(
                        f"{focus_team_sideout} – My SO (ostatnie {N})",
                        tiles_focus,
                        key="my_so",
                    )
                    if sideout_expanded:
                        if opp_team_sideout:
                            _render_tiles_row(
                                f"{opp_team_sideout} – Opp SO (ostatnie {N})",
                                tiles_opp,
                                key="opp_so",
                            )
                        _render_tiles_row(
                            f"Wszystkie sideouty – ostatnie {N} wymian",
                            tiles_all,
                            key="all_so",
                        )
                        _render_tiles_row(
                            f"{focus_team_sideout} vs przeciwnik: SETTER W PRZODZIE (P2,P3,P4)",
                            tiles_focus_opp_setter_front,
                            key="opp_front",
                        )
                        _render_tiles_row(
                            f"{focus_team_sideout} vs przeciwnik: ATAKUJĄCY NA BLOKU (P1,P6,P5)",
                            tiles_focus_opp_opp_on_block,
                            key="opp_oppblock",
                        )
except (
    KeyError,
    AttributeError,
    TypeError,
    ValueError,
    IndexError,
    RuntimeError,
    pd.errors.ParserError,
) as e:
    st.info(f"Chronologia po przyjęciu – błąd: {e}")
st.divider()
# ... (początek pliku bez zmian) ...

st.subheader("Skuteczność ataku zawodników – Total")

_ATTACK_PHASE_K1_LABEL = "AR"
_ATTACK_PHASE_K2_LABEL = "Kontra"

# Licz skuteczność + efektywność
att = df[(df["skill"] == "A") & (df["setNumber"].isin(set_filter))].copy()
if team_filter:
    att = att[att["team_name"].isin(team_filter)]
if "player_filter" in globals() and player_filter and player_filter != "(wszyscy)":
    att = att[att["player_fullname"] == player_filter]

if att.empty:
    st.info("Brak ataków dla wybranych filtrów.")
else:
        # --- NOWOŚĆ: Obliczenie statystyk K1 (Sideout) vs K2 (Kontra) ---
    k1k2_stats = pd.DataFrame()
    try:
        # 1) Kontekst wymian – bierzemy także receiving_team
        ev_ctx = build_events_df(df[df["setNumber"].isin(set_filter)].copy())
        roles = ev_ctx.set_index("exchange_id")[["serving_team", "receiving_team"]]

        # Dociągamy info o serwującym / przyjmującym do ataków
        att = att.merge(roles, left_on="exchange_id", right_index=True, how="left")

        # 2) Znajdź przyjęcie (R) w danej wymianie i dla danej drużyny
        rx = (
            df[
                (df["skill"] == "R")
                & (df["setNumber"].isin(set_filter))
            ][["exchange_id", "team", "play_in_exchange"]]
            .rename(columns={"play_in_exchange": "rec_play_idx"})
        )

        att = att.merge(rx, on=["exchange_id", "team"], how="left")

        # 3) Czy atak jest PO przyjęciu?
        att["is_after_rx"] = (
            att["rec_play_idx"].notna()
            & (att["play_in_exchange"] > att["rec_play_idx"])
        )

        # 4) Pierwszy atak po przyjęciu w danej wymianie dla tej drużyny
        att["first_att_after_rx"] = False
        mask = att["is_after_rx"]
        if mask.any():
            first_idx = (
                att[mask]
                .groupby(["exchange_id", "team"], observed=True)["play_in_exchange"]
                .transform("min")
            )
            att.loc[mask, "first_att_after_rx"] = (
                att.loc[mask, "play_in_exchange"] == first_idx
            )

        # 5) Faza:
        #    K1 = drużyna była przyjmującą i to pierwszy atak po jej przyjęciu
        #    K2 = wszystko inne (kontra / kolejne ataki / freeballe itd.)
        att["phase_type"] = np.where(
            (att["team"] == att["receiving_team"]) & att["first_att_after_rx"],
            "K1",
            "K2",
        )

        # 6) Agregacja per zawodnik
        k_agg = (
            att.groupby(["player_fullname", "phase_type"], observed=True)["effect"]
            .agg(
                attempts="count",
                kills=lambda x: (x == "#").sum(),
            )
            .unstack(fill_value=0)
        )

        # Spłaszczenie kolumn MultiIndex -> K1_attempts, K1_kills, K2_attempts...
        k_agg.columns = [f"{phase}_{metric}" for metric, phase in k_agg.columns]

        k_agg["K1%"] = (
            k_agg.get("K1_kills", 0) / k_agg.get("K1_attempts", 1) * 100
        ).fillna(0).round(0)
        k_agg["K2%"] = (
            k_agg.get("K2_kills", 0) / k_agg.get("K2_attempts", 1) * 100
        ).fillna(0).round(0)

        k1k2_stats = k_agg

    except (
        KeyError,
        AttributeError,
        TypeError,
        ValueError,
        IndexError,
        pd.errors.ParserError,
    ) as e:
        # Jak coś wybuchnie, po prostu nie pokazujemy K1/K2
        pass
    def agg_attack(g):
        attempts = len(g)
        points = (g["effect"] == "#").sum()
        blocked = (g["effect"] == "/").sum()
        errors = (g["effect"] == "=").sum()
        eff = (points - errors - blocked) / attempts * 100 if attempts else 0.0
        return pd.Series(
            {
                "attempts": attempts,
                "points": points,
                "blocked": blocked,
                "errors": errors,
                "success_pct": round(100 * points / attempts, 1) if attempts else 0.0,
                "blocked_pct": round(100 * blocked / attempts, 1) if attempts else 0.0,
                "error_pct": round(100 * errors / attempts, 1) if attempts else 0.0,
                "eff_pct": round(eff, 1),
            }
        )

    # Zbuduj combo_stats_total dla wszystkich kombinacji
    combo_stats_total = pd.DataFrame()
    att_combo = ensure_combo_columns(att.copy())
    if "combination" in att_combo.columns:
        combo_stats_total = (
            att_combo.groupby(
                ["team_name", "player_fullname", "combination"], observed=True
            )["effect"]
            .agg(
                attempts="size",
                points=lambda s: (s == "#").sum(),
                blocked=lambda s: (s == "/").sum(),
                errors=lambda s: (s == "=").sum(),
            )
            .reset_index()
        )
        combo_stats_total["success_pct"] = np.where(
            combo_stats_total["attempts"] > 0,
            (100.0 * combo_stats_total["points"] / combo_stats_total["attempts"]).round(1),
            np.nan,
        )
        combo_stats_total["eff_pct"] = np.where(
            combo_stats_total["attempts"] > 0,
            (100.0 * (combo_stats_total["points"] - combo_stats_total["errors"] - combo_stats_total["blocked"]) / combo_stats_total["attempts"]).round(1),
            np.nan,
        )

    # Baza – statystyki per zawodnik
    attack_stats_tbl = (
        _apply_no_groups(
            att.groupby(["team_name", "player_fullname"], observed=True), agg_attack
        )
        .reset_index()
        .rename(columns={"player_fullname": "player"})
    )

    # Dołączamy statystyki K1/K2
    if not k1k2_stats.empty:
        attack_stats_tbl = attack_stats_tbl.merge(k1k2_stats, left_on="player", right_index=True, how="left")

    def _first_nonempty_text(series: pd.Series) -> str:
        for x in series.astype(str).tolist():
            sx = str(x).strip()
            if sx and sx not in {"nan", "None", "<NA>"}:
                return sx
        return ""

    # Meta zawodnika do kart: numer + skrót pozycji
    try:
        att_meta = _ensure_role3(att.copy())
        if "player_number" in att_meta.columns:
            _nr_src = att_meta["player_number"]
        elif "player" in att_meta.columns:
            _nr_src = att_meta["player"]
        else:
            _nr_src = pd.Series("", index=att_meta.index, dtype="object")
        att_meta["_player_no"] = _nr_src.map(_normalize_player_number).fillna("")
        att_meta["_role_short"] = (
            att_meta.get("role3", pd.Series("", index=att_meta.index, dtype="object"))
            .map(
                {
                    "przyjmujący": "OH",
                    "środkowy": "MB",
                    "atakujący": "OPP",
                }
            )
            .fillna("")
        )
        _pos_src = att_meta.get("player_position", pd.Series("", index=att_meta.index, dtype="object"))
        _pos_mapped = _pos_src.map(
            {
                "0": "L",
                "1": "OH",
                "2": "OPP",
                "3": "MB",
                "4": "S",
                0: "L",
                1: "OH",
                2: "OPP",
                3: "MB",
                4: "S",
            }
        )
        _pos_txt = _pos_src.astype(str).str.lower()
        _pos_mapped = _pos_mapped.where(_pos_mapped.notna(), np.where(_pos_txt.str.contains("rozgryw|setter", na=False), "S", ""))
        _pos_mapped = pd.Series(_pos_mapped, index=att_meta.index, dtype="object").where(
            pd.Series(_pos_mapped, index=att_meta.index, dtype="object").astype(str).str.strip() != "",
            np.where(_pos_txt.str.contains("lib", na=False), "L", ""),
        )
        att_meta["_role_short"] = np.where(
            att_meta["_role_short"].astype(str).str.strip() != "",
            att_meta["_role_short"],
            _pos_mapped,
        )
        player_meta = (
            att_meta.groupby(["team_name", "player_fullname"], observed=True)
            .agg(
                player_no=("_player_no", _first_nonempty_text),
                role_short=("_role_short", _first_nonempty_text),
            )
            .reset_index()
        )
        attack_stats_tbl = attack_stats_tbl.merge(
            player_meta,
            left_on=["team_name", "player"],
            right_on=["team_name", "player_fullname"],
            how="left",
        ).drop(columns=["player_fullname"], errors="ignore")
    except (KeyError, AttributeError, TypeError, ValueError, IndexError):
        attack_stats_tbl["player_no"] = ""
        attack_stats_tbl["role_short"] = ""

    for _c in [
        "attempts",
        "points",
        "blocked",
        "errors",
        "success_pct",
        "blocked_pct",
        "error_pct",
        "eff_pct",
        "K1%",
        "K2%",
        "K1_attempts",
        "K2_attempts",
    ]:
        if _c not in attack_stats_tbl.columns:
            attack_stats_tbl[_c] = 0
        attack_stats_tbl[_c] = pd.to_numeric(attack_stats_tbl[_c], errors="coerce")

    attack_stats_tbl["k1_k2_delta"] = np.where(
        (attack_stats_tbl["K1_attempts"].fillna(0) > 0)
        & (attack_stats_tbl["K2_attempts"].fillna(0) > 0),
        (attack_stats_tbl["K1%"].fillna(0) - attack_stats_tbl["K2%"].fillna(0)).round(1),
        np.nan,
    )
    attack_stats_tbl["neg_pct"] = (
        attack_stats_tbl["blocked_pct"].fillna(0) + attack_stats_tbl["error_pct"].fillna(0)
    ).round(1)

    # Filtr prób
    max_attempts_val = int(attack_stats_tbl["attempts"].max()) if not attack_stats_tbl.empty else 0
    c_at1, c_at2 = st.columns([1.0, 1.0])
    with c_at1:
        min_attempts = safe_slider_int("Minimalna liczba ataków", 0, max_attempts_val, 1)
    with c_at2:
        card_sort_pick = st.selectbox(
            "Sortowanie kafelków",
            ["Próby", "Eff%", "Pkt%", f"{_ATTACK_PHASE_K1_LABEL}%", f"Δ {_ATTACK_PHASE_K1_LABEL}-{_ATTACK_PHASE_K2_LABEL}"],
            index=0,
            key="attack_total_card_sort",
        )

    attack_stats_pool = attack_stats_tbl[attack_stats_tbl["attempts"] >= min_attempts].copy()
    attack_stats_tbl = (
        attack_stats_pool.sort_values(["attempts", "success_pct"], ascending=[False, False], kind="mergesort")
        .head(10)
        .copy()
    )

    # --- Striker cards: top 4–6 atakujących (Total) ---
    if not attack_stats_pool.empty:
        if card_sort_pick == "Eff%":
            top_cards = attack_stats_pool.sort_values(
                ["eff_pct", "attempts", "success_pct"],
                ascending=[False, False, False],
                kind="mergesort",
            ).head(6).copy()
        elif card_sort_pick == "Pkt%":
            top_cards = attack_stats_pool.sort_values(
                ["success_pct", "attempts", "eff_pct"],
                ascending=[False, False, False],
                kind="mergesort",
            ).head(6).copy()
        elif card_sort_pick == f"{_ATTACK_PHASE_K1_LABEL}%":
            top_cards = attack_stats_pool.sort_values(
                ["K1%", "K1_attempts", "attempts"],
                ascending=[False, False, False],
                kind="mergesort",
            ).head(6).copy()
        elif card_sort_pick == f"Δ {_ATTACK_PHASE_K1_LABEL}-{_ATTACK_PHASE_K2_LABEL}":
            top_cards = attack_stats_pool.assign(
                _delta_abs=pd.to_numeric(attack_stats_pool["k1_k2_delta"], errors="coerce").abs()
            ).sort_values(
                ["_delta_abs", "attempts", "eff_pct"],
                ascending=[False, False, False],
                kind="mergesort",
            ).head(6).copy()
        else:
            top_cards = attack_stats_pool.sort_values(
                ["attempts", "success_pct"], ascending=[False, False], kind="mergesort"
            ).head(6).copy()

        # CSS dla kart atakujących
        st.markdown(
            """
            <style>
            .striker-card{
                border-radius:1rem;
                padding:.75rem .85rem;
                margin-bottom:.7rem;
                background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
                border:1px solid var(--col-panel-border, rgba(148,163,184,.7));
                box-shadow:0 10px 24px rgba(0,0,0,.15);
            }
            .striker-top{
                display:flex;
                align-items:flex-start;
                justify-content:space-between;
                gap:.55rem;
                margin-bottom:.35rem;
            }
            .striker-badges{
                display:flex;
                gap:.35rem;
                flex-wrap:wrap;
                margin-top:.1rem;
            }
            .striker-chip{
                display:inline-block;
                padding:.12rem .45rem;
                border-radius:999px;
                font-size:.72rem;
                font-weight:800;
                letter-spacing:.02em;
            }
            .striker-chip-soft{
                background:#e2e8f0;
                color:#0f172a;
            }
            .striker-chip-combo{
                background:#eef2ff;
                color:#1e3a8a;
                border:1px solid rgba(59,130,246,.18);
            }
            .striker-name{
                font-weight:800;
                font-size:1.02rem;
                letter-spacing:.01em;
                color: #111827; 
                margin-bottom:.1rem;
            }
            .striker-sub{
                font-size:.82rem;
                color:#475569;
            }
            .striker-combos-inline{
                margin:.08rem 0 .02rem;
                font-size:.78rem;
                line-height:1.3;
                color:#334155;
                font-weight:700;
            }
            .striker-state{
                padding:.18rem .5rem;
                border-radius:999px;
                font-size:.72rem;
                font-weight:900;
                white-space:nowrap;
                border:1px solid transparent;
            }
            .striker-metric{
                min-width:0;
                background:#ffffff;
                border:1px solid rgba(148,163,184,.38);
                border-radius:.8rem;
                padding:.42rem .48rem;
                box-shadow:0 1px 0 rgba(255,255,255,.65) inset;
            }
            .striker-metric-label{
                font-size:.7rem;
                text-transform:uppercase;
                letter-spacing:.04em;
                color:#64748b;
                margin-bottom:.08rem;
            }
            .striker-metric-value{
                font-size:1.02rem;
                font-weight:900;
                color:#111827;
            }
            .striker-main-grid{
                display:grid;
                grid-template-columns:repeat(3, minmax(0, 1fr));
                gap:.45rem;
                margin:.45rem 0;
            }
            .striker-sub-grid{
                display:grid;
                grid-template-columns:repeat(3, minmax(0, 1fr));
                gap:.4rem;
                margin:.2rem 0 .5rem;
            }
            .striker-sub-metric{
                font-size:.8rem;
                color:#334155;
                background:rgba(255,255,255,.55);
                border-radius:.7rem;
                padding:.24rem .38rem;
                border:1px solid rgba(148,163,184,.28);
            }
            .striker-sub-metric b{
                color:#0f172a;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )

        def _card_state(attempts_v: int, succ_v: float, eff_v: float, neg_v: float, delta_v: float | None):
            if attempts_v >= max(6, int(min_attempts)) and eff_v >= 35 and succ_v >= 50:
                return ("HOT", "#166534", "#dcfce7", "#86efac")
            if neg_v >= 30 or eff_v < 10:
                return ("UWAGA", "#991b1b", "#fee2e2", "#fca5a5")
            if delta_v is not None and np.isfinite(delta_v) and abs(float(delta_v)) >= 18:
                return (f"SPLIT {_ATTACK_PHASE_K1_LABEL}/{_ATTACK_PHASE_K2_LABEL.upper()}", "#92400e", "#fef3c7", "#fcd34d")
            return ("OK", "#334155", "#e2e8f0", "#cbd5e1")

        def _combo_fill_color(pct_c: float) -> str:
            if pct_c >= 55:
                return "#16a34a"
            if pct_c >= 40:
                return "#f59e0b"
            return "#ef4444"

        def _render_card_row(cards_df: pd.DataFrame) -> None:
            cols = st.columns(len(cards_df))
            for col, (_, r) in zip(cols, cards_df.iterrows()):
                with col:
                    def _safe_int(v) -> int:
                        vv = pd.to_numeric(v, errors="coerce")
                        return int(vv) if pd.notna(vv) else 0

                    def _safe_float(v) -> float:
                        vv = pd.to_numeric(v, errors="coerce")
                        return float(vv) if pd.notna(vv) else 0.0

                    player_name_raw = r.get("player", "")
                    team_name_raw = r.get("team_name", "")
                    if isinstance(player_name_raw, list):
                        player_name_raw = " ".join(map(str, player_name_raw))
                    if isinstance(team_name_raw, list):
                        team_name_raw = " ".join(map(str, team_name_raw))

                    player_name = html_escape(str(player_name_raw))
                    attempts_v = _safe_int(r.get("attempts"))
                    points_v = _safe_int(r.get("points"))
                    blocked_v = _safe_int(r.get("blocked"))
                    errors_v = _safe_int(r.get("errors"))
                    succ_v = _safe_float(r.get("success_pct"))
                    eff_v = _safe_float(r.get("eff_pct"))
                    neg_v = _safe_float(r.get("neg_pct"))
                    k1_pct = _safe_float(r.get("K1%"))
                    k2_pct = _safe_float(r.get("K2%"))
                    k1_att = _safe_int(r.get("K1_attempts"))
                    k2_att = _safe_int(r.get("K2_attempts"))
                    delta_v = _scalar_float(r.get("k1_k2_delta"), default=np.nan)

                    player_no = html_escape(str(r.get("player_no") or "").strip())
                    role_short = html_escape(str(r.get("role_short") or "").strip())
                    if not player_no:
                        try:
                            _nr_lookup = st.session_state.get("_player_nr_lookup") or {}
                            player_no = html_escape(
                                str(_nr_lookup.get((str(team_name_raw), str(player_name_raw)), "") or "").strip()
                            )
                        except (KeyError, AttributeError, TypeError, ValueError):
                            player_no = ""
                    nr_role_parts = []
                    if player_no:
                        nr_role_parts.append(f"#{player_no}")
                    if role_short:
                        nr_role_parts.append(role_short)
                    nr_role_txt = " ".join(nr_role_parts)

                    state_label, state_fg, state_bg, state_border = _card_state(
                        attempts_v, succ_v, eff_v, neg_v, delta_v
                    )

                    delta_txt = "—"
                    if np.isfinite(delta_v):
                        delta_txt = f"{delta_v:+.0f} pp"

                    pc = pd.DataFrame()
                    combo_badges_html = ""
                    combo_inline_html = ""
                    if combo_stats_total is not None and not combo_stats_total.empty:
                        pc = combo_stats_total[
                            (combo_stats_total["team_name"] == team_name_raw)
                            & (combo_stats_total["player_fullname"] == player_name_raw)
                        ].copy()
                        pc = pc[pc["attempts"] > 0]
                        if not pc.empty:
                            pc_use = pc[pc["attempts"] >= 2]
                            if not pc_use.empty:
                                pc = pc_use
                            pc = pc.sort_values(
                                ["attempts", "success_pct", "eff_pct"],
                                ascending=[False, False, False],
                                kind="mergesort",
                            ).head(3)
                    if pc is not None and not pc.empty:
                        combo_bits = []
                        combo_txt_bits = []
                        for _, rr in pc.iterrows():
                            combo_label = str(rr.get("combination") or "").strip()
                            if not combo_label:
                                continue
                            att_c_raw = pd.to_numeric(rr.get("attempts"), errors="coerce")
                            att_c = int(att_c_raw) if pd.notna(att_c_raw) else 0
                            pct_c = _scalar_float(rr.get("success_pct"), default=0.0)
                            combo_bits.append(
                                f"<span class='striker-chip striker-chip-combo' style='border-color:{_combo_fill_color(pct_c)}33;color:{_combo_fill_color(pct_c)}'>{html_escape(combo_label)}-{pct_c:.0f}%</span>"
                            )
                            combo_txt_bits.append(f"{html_escape(combo_label)} ({att_c})")
                        combo_badges_html = "".join(combo_bits)
                        if combo_txt_bits:
                            combo_inline_html = (
                                "<div class='striker-combos-inline'>"
                                f"{' | '.join(combo_txt_bits)}"
                                "</div>"
                            )

                    meta_html = f"<div class='striker-sub'>{nr_role_txt}</div>" if nr_role_txt else ""

                    card_html = (
                        "<div class='striker-card'>"
                        "<div class='striker-top'>"
                        "<div>"
                        f"<div class='striker-name'>{player_name}</div>"
                        f"{meta_html}"
                        "</div>"
                        f"<div class='striker-state' style='color:{state_fg}; background:{state_bg}; border-color:{state_border};'>{html_escape(state_label)}</div>"
                        "</div>"
                        "<div class='striker-badges'>"
                        f"<span class='striker-chip striker-chip-soft'>Pkt {points_v}</span>"
                        f"<span class='striker-chip striker-chip-soft'>Blok {blocked_v}</span>"
                        f"<span class='striker-chip striker-chip-soft'>Bł {errors_v}</span>"
                        f"{combo_badges_html}"
                        "</div>"
                        f"{combo_inline_html}"
                        "<div class='striker-main-grid'>"
                        "<div class='striker-metric'>"
                        "<div class='striker-metric-label'>Ataki</div>"
                        f"<div class='striker-metric-value'>{attempts_v}</div>"
                        "</div>"
                        "<div class='striker-metric'>"
                        "<div class='striker-metric-label'>Pkt%</div>"
                        f"<div class='striker-metric-value'>{succ_v:.0f}%</div>"
                        "</div>"
                        "<div class='striker-metric'>"
                        "<div class='striker-metric-label'>Eff</div>"
                        f"<div class='striker-metric-value'>{eff_v:.0f}%</div>"
                        "</div>"
                        "</div>"
                        "<div class='striker-sub-grid'>"
                        f"<div class='striker-sub-metric'><b>{html_escape(_ATTACK_PHASE_K1_LABEL)}</b> {k1_pct:.0f}% ({k1_att})</div>"
                        f"<div class='striker-sub-metric'><b>{html_escape(_ATTACK_PHASE_K2_LABEL)}</b> {k2_pct:.0f}% ({k2_att})</div>"
                        f"<div class='striker-sub-metric'><b>Δ</b> {delta_txt}</div>"
                        "</div>"
                        "</div>"
                    )
                    st.markdown(card_html, unsafe_allow_html=True)

        for _start in range(0, len(top_cards), 3):
            _render_card_row(top_cards.iloc[_start:_start + 3].copy())
                
    # render
    cols_to_show = ["player", "attempts", "points", "success_pct", "eff_pct"]
    p_cols = ["success_pct", "eff_pct", "blocked_pct", "error_pct"]
    if "K1%" in attack_stats_tbl.columns:
        cols_to_show += ["K1%", "K2%"]
        p_cols += ["K1%", "K2%"]
    cols_to_show += ["blocked_pct", "error_pct"]
    cols_to_show = [c for c in cols_to_show if c in attack_stats_tbl.columns]

    attack_stats_view = attack_stats_tbl[cols_to_show].copy()
    attack_stats_view = attack_stats_view.rename(
        columns={
            "K1%": f"{_ATTACK_PHASE_K1_LABEL}%",
            "K2%": f"{_ATTACK_PHASE_K2_LABEL}%",
        }
    )
    p_cols_view = [
        f"{_ATTACK_PHASE_K1_LABEL}%" if c == "K1%" else f"{_ATTACK_PHASE_K2_LABEL}%" if c == "K2%" else c
        for c in p_cols
    ]

    show_compact_df(
        attack_stats_view,
        int_cols=["attempts", "points"],
        percent_cols=p_cols_view,
        height=360,
        gradient_map=gradient_theme(
            green=["success_pct", "eff_pct", f"{_ATTACK_PHASE_K1_LABEL}%", f"{_ATTACK_PHASE_K2_LABEL}%"],
            orange=["blocked_pct"],
            red=["error_pct"],
        ),
    )

# ==================================================
#  MODUŁ: DYSTRYBUCJA ROZGRYWAJĄCEGO (Setter Dist)
# ==================================================
st.divider()
st.subheader("🧠 Dystrybucja Rozgrywającego (Kierunki wystaw)")

# TOP (priorytet kolejności na liście zespołów)
_DIST_TOP_TEAMS = [
    "Aluron CMC Warta Zawiercie",
    "BOGDANKA LUK Lublin",
    "PGE Projekt Warszawa",
    "Asseco Resovia Rzeszów",
    "Indykpol AZS Olsztyn",
]
_DIST_TOP_ALIASES = {
    "Aluron CMC Warta Zawiercie": ["Aluron CMC Warta Zawiercie", "Warta Zawiercie"],
    "BOGDANKA LUK Lublin": ["BOGDANKA LUK Lublin", "LUK Bogdanka Lublin", "LUK Bogadnka Lublin", "LUK Lublin"],
    "PGE Projekt Warszawa": ["PGE Projekt Warszawa", "Projekt Warszawa"],
    "Asseco Resovia Rzeszów": ["Asseco Resovia Rzeszów", "Resovia Rzeszów", "Asseco Resovia Rzeszow"],
    "Indykpol AZS Olsztyn": ["Indykpol AZS Olsztyn", "AZS Olsztyn"],
}


def _dist_team_key(name: object) -> str:
    s = str(name or "").strip().lower()
    repl = str.maketrans("ąćęłńóśźż", "acelnoszz")
    s = s.translate(repl)
    s = re.sub(r"\s+", " ", s)
    return s


def _dist_order_teams_with_top(team_names: list[str]) -> list[str]:
    names = [str(t) for t in (team_names or []) if str(t).strip()]
    if not names:
        return []

    out: list[str] = []
    used: set[str] = set()
    for canonical in _DIST_TOP_TEAMS:
        pats = [_dist_team_key(x) for x in _DIST_TOP_ALIASES.get(canonical, [canonical])]
        hit = None
        for nm in names:
            nk = _dist_team_key(nm)
            if any((p in nk) or (nk in p) for p in pats):
                hit = nm
                break
        if hit is not None and hit not in used:
            out.append(hit)
            used.add(hit)

    for nm in names:
        if nm not in used:
            out.append(nm)
    return out


# 1. Wybór zespołu do analizy (z dostępnych w filtrze)
dist_teams = sorted(df["team_name"].dropna().unique().tolist())
if team_filter:
    # jeśli filtr jest aktywny, ogranicz listę, ale domyślnie pokaż przeciwnika (częstszy use-case)
    dist_teams = [t for t in dist_teams if t in team_filter]
dist_teams = _dist_order_teams_with_top(dist_teams)

if not dist_teams:
    st.info("Brak danych do analizy dystrybucji.")
else:
    # Domyślnie: jeśli jest Aluron i rywal, startowo pokaż rywala
    if ALURON_NAME in dist_teams and len(dist_teams) > 1:
        def_idx = next((i for i, t in enumerate(dist_teams) if t != ALURON_NAME), 0)
    else:
        def_idx = 0
    sel_team_dist = st.selectbox("Wybierz zespół:", dist_teams, index=def_idx, key="dist_team_sel")

    # 2. Filtry kontekstowe: Jakość przyjęcia
    c_d1, c_d2, c_d3 = st.columns([1.1, 1.2, 0.95])
    with c_d1:
        rx_qual = st.radio(
            "Jakość przyjęcia:",
            [
                "Wszystkie",
                "Perfekcyjne/Pozytywne (#/+)",
                "Wykrzyknik (!)" ,
                "Negatywne (-)",
            ],
            horizontal=True,
            key="dist_rx_filter"
        )
    with c_d2:
        # Opcja: tylko po przyjęciu (Sideout) vs wszystkie piłki (np. kontra)
        phase_dist = st.radio(
            "Faza gry:",
            ["Tylko Sideout (po przyjęciu)", "Wszystkie (SO + Kontra)"],
            horizontal=True,
            key="dist_phase_filter"
        )
    with c_d3:
        dist_view_mode = st.radio(
            "Widok:",
            ["Oba", "Kierunki", "Baza"],
            horizontal=True,
            key="dist_view_mode",
        )

    # 3. Przygotowanie danych
    # Bierzemy ataki wybranego zespołu
    d_dist = df[
        (df["setNumber"].isin(set_filter)) & 
        (df["team_name"] == sel_team_dist) & 
        (df["skill"] == "A")
    ].copy()

    # --- Podpięcie jakości przyjęcia do ATAKÓW (po exchange_id + team) + wyliczenie pierwszego ataku po R ---
    # Uwaga: rx_effect_class dotyczy przyjęcia (R), więc nie łączymy po play_in_exchange ataku.
    try:
        # Bierzemy tylko wymiany widoczne w d_dist, żeby było szybciej
        relevant_ex = d_dist["exchange_id"].dropna().unique()
        scope = df[(df["exchange_id"].isin(relevant_ex)) & (df["setNumber"].isin(set_filter))].copy()

        # Gwarancja kolumn rx_effect / rx_effect_class
        scope = ensure_rx_effect_columns(scope)
        scope = mark_first_attack_after_reception(scope)

        # Normalizacja indeksów akcji (ważne: porównania muszą być liczbowe)
        scope["play_in_exchange"] = pd.to_numeric(scope.get("play_in_exchange"), errors="coerce")
        d_dist["play_in_exchange"] = pd.to_numeric(d_dist.get("play_in_exchange"), errors="coerce")

        # Reception per (exchange_id, team): pierwsze R w wymianie dla tej drużyny
        rx_tbl = (
            scope[scope["skill"] == "R"]
            .sort_values(["exchange_id", "team", "play_in_exchange"], kind="mergesort")
            .groupby(["exchange_id", "team"], observed=True)
            .head(1)
            [["exchange_id", "team", "play_in_exchange", "rx_effect_class", "effect", "startZone"]]
            .rename(
                columns={
                    "play_in_exchange": "rx_play_idx",
                    "effect": "rx_effect",
                    "startZone": "rx_from_zone",
                }
            )
        )

        so_tbl = (
            scope[
                (scope["skill"].astype(str).str.upper() == "A")
                & (pd.to_numeric(scope.get("first_attack_after_rx"), errors="coerce").fillna(0).astype(int) == 1)
            ][["exchange_id", "team", "play_in_exchange"]]
            .rename(columns={"play_in_exchange": "so_attack_idx"})
            .drop_duplicates(subset=["exchange_id", "team"], keep="first")
        )

        # Merge RX → ataki (po wymianie i drużynie)
        d_dist = d_dist.merge(rx_tbl, on=["exchange_id", "team"], how="left")
        d_dist = d_dist.merge(so_tbl, on=["exchange_id", "team"], how="left")
        d_dist["first_attack_after_rx"] = (
            d_dist["so_attack_idx"].notna()
            & (d_dist["play_in_exchange"] == d_dist["so_attack_idx"])
        )

    except (
        KeyError,
        AttributeError,
        TypeError,
        ValueError,
        IndexError,
        pd.errors.ParserError,
    ):
        # fallback: brak możliwości podpięcia R (moduł nie ma prawa wybuchać)
        d_dist["rx_effect"] = np.nan
        d_dist["rx_effect_class"] = np.nan
        d_dist["first_attack_after_rx"] = False

    # Filtr rozgrywającego (przydatne przy zmianie setterów w trakcie meczu)
    # Ważne: wykrywamy setterów PRZED filtrami RX/SO, żeby picker był zawsze widoczny.
    setter_pick_name = "Wszyscy"
    try:
        d_dist["setter_name"] = pd.NA
        d_dist["setter_number"] = pd.NA
        d_dist["setter_base_sig"] = pd.NA
        e_src = df[
            (df["setNumber"].isin(set_filter))
            & (df["team_name"] == sel_team_dist)
            & (df["skill"].astype(str).str.upper().str.startswith("E"))
        ].copy()

        setter_col = None
        for _c in ["player_fullname", "player_name", "player_number", "player"]:
            if _c in e_src.columns:
                setter_col = _c
                break
        setter_no_col = None
        for _c in ["player_number", "player"]:
            if _c in e_src.columns:
                setter_no_col = _c
                break

        if not e_src.empty and {"exchange_id", "play_in_exchange"}.issubset(set(e_src.columns)):
            e_src["setter_base_sig"] = e_src.apply(
                lambda r: _setter_base_signature(
                    base=_setter_base_token(r.get("combination")),
                    target_attacker=r.get("targetAttacker"),
                    start_zone=r.get("startZone"),
                    start_subzone=r.get("startSubZone"),
                    text_candidates=[r.get("combination"), r.get("code"), r.get("custom")],
                ),
                axis=1,
            )
            e_src["play_in_exchange"] = pd.to_numeric(e_src["play_in_exchange"], errors="coerce")
            e_src = e_src.dropna(subset=["exchange_id", "play_in_exchange"]).copy()
            e_src = e_src.sort_values(["exchange_id", "play_in_exchange"], kind="mergesort")
            keep_cols = ["exchange_id", "play_in_exchange", "setter_base_sig"]
            if setter_col is not None:
                keep_cols.append(setter_col)
            if setter_no_col is not None and setter_no_col not in keep_cols:
                keep_cols.append(setter_no_col)
            e_src = e_src[keep_cols].rename(columns={"play_in_exchange": "set_play_idx"})
            if setter_col is not None:
                e_src = e_src.rename(columns={setter_col: "setter_name"})
            else:
                e_src["setter_name"] = pd.NA
            if setter_no_col is not None:
                e_src = e_src.rename(columns={setter_no_col: "setter_number"})
            else:
                e_src["setter_number"] = pd.NA
            _setter_by_attack = pd.Series(pd.NA, index=d_dist.index, dtype="object")
            _setter_no_by_attack = pd.Series(pd.NA, index=d_dist.index, dtype="object")
            _setter_base_by_attack = pd.Series(pd.NA, index=d_dist.index, dtype="object")
            e_groups = {
                ex: g.sort_values("set_play_idx", kind="mergesort")
                for ex, g in e_src.groupby("exchange_id", observed=True)
            }
            for ex, g_att in d_dist.groupby("exchange_id", observed=True):
                g_set = e_groups.get(ex)
                if g_set is None or g_set.empty:
                    continue

                att_pos = pd.to_numeric(g_att["play_in_exchange"], errors="coerce").to_numpy(dtype=float)
                set_pos = pd.to_numeric(g_set["set_play_idx"], errors="coerce").to_numpy(dtype=float)
                set_names = g_set["setter_name"].astype(str).to_numpy(dtype=object)
                set_numbers = g_set["setter_number"].astype(str).to_numpy(dtype=object)
                set_bases = g_set["setter_base_sig"].astype(str).to_numpy(dtype=object)
                if set_pos.size == 0:
                    continue

                ord_idx = np.argsort(set_pos, kind="mergesort")
                set_pos = set_pos[ord_idx]
                set_names = set_names[ord_idx]
                set_numbers = set_numbers[ord_idx]
                set_bases = set_bases[ord_idx]

                # bierz najbliższą wcześniejszą/lub równą wystawę (<= play_in_exchange ataku)
                pick = np.searchsorted(set_pos, att_pos, side="right") - 1
                out_vals = []
                out_numbers = []
                out_bases = []
                for i, p_idx in enumerate(pick):
                    if np.isfinite(att_pos[i]) and int(p_idx) >= 0:
                        out_vals.append(set_names[int(p_idx)])
                        out_numbers.append(set_numbers[int(p_idx)])
                        out_bases.append(set_bases[int(p_idx)])
                    else:
                        out_vals.append(pd.NA)
                        out_numbers.append(pd.NA)
                        out_bases.append(pd.NA)
                _setter_by_attack.loc[g_att.index] = out_vals
                _setter_no_by_attack.loc[g_att.index] = out_numbers
                _setter_base_by_attack.loc[g_att.index] = out_bases

            d_dist["setter_name"] = _setter_by_attack
            d_dist["setter_number"] = _setter_no_by_attack
            d_dist["setter_base_sig"] = _setter_base_by_attack

        setter_opts = []
        setter_counts = pd.Series(dtype="int64")
        if "setter_name" in d_dist.columns:
            _setter_series = d_dist["setter_name"].dropna().astype(str).str.strip()
            _setter_series = _setter_series[~_setter_series.isin(["", "nan", "None", "<NA>"])]
            setter_counts = _setter_series.value_counts()
            setter_opts = setter_counts.index.tolist()

        if setter_opts:
            setter_labels = ["Wszyscy"] + [
                f"{nm} ({int(setter_counts.get(nm, 0))})"
                for nm in setter_opts
            ]
            _label_to_name = {
                f"{nm} ({int(setter_counts.get(nm, 0))})": nm
                for nm in setter_opts
            }
            col_s1, col_s2 = st.columns([1.25, 1.9], gap="small")
            with col_s1:
                setter_pick = st.selectbox(
                    "Rozgrywający (filtr):",
                    setter_labels,
                    index=0,
                    key="dist_setter_pick_v2",
                )
            with col_s2:
                st.caption(
                    "Liczba w nawiasie = ile ataków po tej wystawie w aktualnym secie/filtrze zespołu."
                )
            setter_pick_name = _label_to_name.get(setter_pick, "Wszyscy")
        else:
            st.caption("Rozgrywający (filtr): brak wykrytych wystaw E w aktualnym zakresie.")
    except (
        KeyError,
        AttributeError,
        TypeError,
        ValueError,
        IndexError,
        pd.errors.ParserError,
        RuntimeError,
    ):
        setter_pick_name = "Wszyscy"

    # Filtr fazy
    if "Sideout" in phase_dist:
        d_dist = d_dist[d_dist["first_attack_after_rx"] == True]

    # Filtr jakości przyjęcia – precyzyjny (na podstawie symbolu R)
    if rx_qual.startswith("Perf"):
        # tylko # i +
        d_dist = d_dist[d_dist["rx_effect"].isin(["#", "+"])]
    elif rx_qual.startswith("Wykrzyknik"):
        # tylko !
        d_dist = d_dist[d_dist["rx_effect"].isin(["!"])]
    elif rx_qual.startswith("Negatywne"):
        # tylko -
        d_dist = d_dist[d_dist["rx_effect"].isin(["-"])]

    # Filtr po konkretnym setterze
    if setter_pick_name != "Wszyscy" and "setter_name" in d_dist.columns:
        d_dist = d_dist[d_dist["setter_name"].astype(str) == str(setter_pick_name)].copy()
 
    if d_dist.empty:
        st.warning("Brak ataków spełniających kryteria.")
    else:
        # 4. Klasyfikacja stref (Opcje: Lewe, Prawe, Środek, Pipe)
        def _classify_option(row):
            # Fallback dla braku kolumny combination
            comb = str(row.get("combination", "")).upper()
            if comb == "NAN" or comb == "NONE" or not comb:
                 # Spróbuj wyciągnąć z kodu (np. 20XC1.)
                 code = str(row.get("code", "")).upper()
                 if "X" in code or "V" in code:
                     comb = code 

            # Lewe (P4)
            if any(x in comb for x in ["X5", "V5"]): return "Lewe (P4)"
            
            # Prawe (P1/P2)
            if any(x in comb for x in ["X6", "V6", "X8", "V8"]): return "Prawe (P1/P2)"

            # Środek (M3)
            if any(x in comb for x in ["X1", "X2", "X7", "XC"]): return "Środek (M3)"
            
            # Pipe (P6)
            if any(x in comb for x in ["XP", "VP", "XB"]): return "Pipe (P6)"

            # 2. Fallback: Strefy (startZone / endZone)
            try:
                tgt = str(row.get("targetAttacker", "")).upper()
                if tgt in ["F", "4"]: return "Lewe (P4)"
                if tgt in ["B", "2", "1"]: return "Prawe (P1/P2)"
                if tgt in ["C", "3"]: return "Środek (M3)"
                if tgt in ["P", "8"]: return "Pipe (P6)"
            except: pass
            
            return "Inne"

        d_dist["Opcja"] = d_dist.apply(_classify_option, axis=1)
        
        # Rotacja
        d_dist["Rot"] = np.where(d_dist["team"] == "*", d_dist.get("home_setterAt"), d_dist.get("away_setterAt"))
        d_dist["Rot"] = pd.to_numeric(d_dist["Rot"], errors="coerce")
        d_dist = d_dist[d_dist["Rot"].isin([1,2,3,4,5,6])] # tylko poprawne rotacje

        # --- MAPOWANIE NA P1, P6... i SORTOWANIE ---
        # Mapujemy numery rotacji na czytelne etykiety pozycji rozgrywającego
        rot_map = {1: "P1", 2: "P2", 3: "P3", 4: "P4", 5: "P5", 6: "P6"}
        d_dist["Rot_Label"] = d_dist["Rot"].map(rot_map)
        
        # Kolejność sortowania (kolejność przejścia: P1 -> P6 -> P5 -> P4 -> P3 -> P2)
        rot_order = ["P1", "P6", "P5", "P4", "P3", "P2"]
        d_dist["Rot_Label"] = pd.Categorical(d_dist["Rot_Label"], categories=rot_order, ordered=True)


        if d_dist.empty:
             st.info("Brak danych rotacji dla wybranych akcji.")
        else:
            # 5. Agregacja (Pivot: Rotacja x Opcja)

            g_dist = (
                d_dist.groupby(["Rot_Label", "Opcja"], observed=True)["effect"]
                .agg(attempts="count", kills=lambda x: (x == "#").sum())
                .reset_index()
            )

            if g_dist.empty:
                st.info("Brak danych dystrybucji dla wybranych filtrów.")
            else:
                # 2) liczba prób na rotację
                rot_attempts = (
                    g_dist.groupby("Rot_Label", observed=True)["attempts"]
                    .sum()
                    .rename("N prób")
                )

                # Dystrybucja i skuteczność
                rot_totals = g_dist.groupby("Rot_Label", observed=True)["attempts"].transform("sum")
                g_dist["Dystr %"] = (g_dist["attempts"] / rot_totals * 100).round(0)
                g_dist["Skut %"] = (g_dist["kills"] / g_dist["attempts"] * 100).round(0)

                # 8) najlepszy punktujący per (rotacja, opcja)
                killers = (
                    d_dist[d_dist["effect"] == "#"]
                    .groupby(["Rot_Label", "Opcja", "player_fullname"], observed=True)["effect"]
                    .size()
                    .reset_index(name="kills")
                )
                if not killers.empty:
                    killers = killers.sort_values(
                        ["Rot_Label", "Opcja", "kills"],
                        ascending=[True, True, False],
                    )
                    best_killers = (
                        killers.drop_duplicates(subset=["Rot_Label", "Opcja"])
                        .set_index(["Rot_Label", "Opcja"])["player_fullname"]
                    )
                else:
                    best_killers = pd.Series(dtype=object)

                best_bases = pd.Series(dtype=object)
                try:
                    _base_hits = d_dist.copy()
                    _base_hits["setter_base_sig"] = _base_hits["setter_base_sig"].astype(str).str.strip()
                    _base_hits = _base_hits[
                        ~_base_hits["setter_base_sig"].isin(["", "—", "nan", "None", "<NA>"])
                    ].copy()
                    if not _base_hits.empty:
                        best_bases = (
                            _base_hits.groupby(["Rot_Label", "Opcja", "setter_base_sig"], observed=True)
                            .size()
                            .reset_index(name="n")
                            .sort_values(["Rot_Label", "Opcja", "n"], ascending=[True, True, False])
                            .drop_duplicates(subset=["Rot_Label", "Opcja"])
                            .set_index(["Rot_Label", "Opcja"])["setter_base_sig"]
                        )
                except (KeyError, TypeError, ValueError):
                    best_bases = pd.Series(dtype=object)

                def _label_row(r):
                    key = (r["Rot_Label"], r["Opcja"])
                    name = best_killers.get(key, None)
                    base_sig = str(best_bases.get(key, "") or "").strip()
                    lines = [f"{r['Dystr %']:.0f}%", f"({r['Skut %']:.0f}%)"]
                    if name is not None and str(name).strip() != "":
                        lines.append(str(name).split()[-1])
                    if base_sig and base_sig not in {"nan", "None", "<NA>", "—"}:
                        lines.append(base_sig)
                    return "\n".join(lines)

                g_dist["Label"] = g_dist.apply(_label_row, axis=1)

                # Pivot: Rotacja x Opcja
                pivot_view = (
                    g_dist.pivot(index="Rot_Label", columns="Opcja", values="Label")
                    .fillna("0%")
                )

                # 2) kolumna N prób
                pivot_view["N prób"] = rot_attempts

                # 10) CV dystrybucji (stabilność) per rotacja
                stab_map = {}
                for rot, sub in g_dist.groupby("Rot_Label", observed=True):
                    # vals potrafi być float-em, więc zaokrąglenie robimy przez round()
                    vals = pd.to_numeric(sub["Dystr %"], errors="coerce").dropna().astype(float)
                    mean = float(vals.mean()) if len(vals) else 0.0
                    if mean <= 0:
                        cv = np.nan
                    else:
                        cv = round(float(vals.std(ddof=0) / mean), 2)
                    stab_map[rot] = cv
                pivot_view["CV dystr."] = pd.Series(stab_map)

                # Wiersz TOTAL
                total_row = d_dist.groupby("Opcja")["effect"].agg(
                    attempts="count",
                    kills=lambda x: (x == "#").sum(),
                )
                total_attempts = int(total_row["attempts"].sum()) if len(total_row) else 0
                if total_attempts > 0:
                    total_row["Dystr %"] = (
                        total_row["attempts"] / total_attempts * 100
                    ).round(0)
                    total_row["Skut %"] = (
                        total_row["kills"] / total_row["attempts"] * 100
                    ).round(0)
                    total_labels = total_row.apply(
                        lambda r: f"{r['Dystr %']:.0f}% \n({r['Skut %']:.0f}%)",
                        axis=1,
                    )
                else:
                    total_labels = pd.Series(dtype=object)

                pivot_cols = [c for c in pivot_view.columns if c not in ["N prób", "CV dystr."]]
                for col in pivot_cols:
                    if col not in total_labels.index:
                        total_labels[col] = "0%"

                pivot_view.loc["TOTAL"] = ""
                for col in pivot_cols:
                    pivot_view.loc["TOTAL", col] = total_labels.get(col, "0%")
                pivot_view.loc["TOTAL", "N prób"] = total_attempts
                pivot_view.loc["TOTAL", "CV dystr."] = np.nan

                # sortowanie kolumn kierunków
                desired_order = ["Lewe (P4)", "Środek (M3)", "Prawe (P1/P2)", "Pipe (P6)"]
                dir_cols = [c for c in desired_order if c in pivot_view.columns]
                other_dirs = [
                    c
                    for c in pivot_view.columns
                    if c not in dir_cols and c not in ["N prób", "CV dystr."]
                ]
                ordered_cols = ["N prób", "CV dystr."] + dir_cols + other_dirs
                pivot_view = pivot_view[ordered_cols]
                # Upewnij się, że kolumna CV dystr. jest numeryczna – Arrow nie lubi pustych stringów
                if "CV dystr." in pivot_view.columns:
                    pivot_view["CV dystr."] = pd.to_numeric(
                        pivot_view["CV dystr."], errors="coerce"
                    )

                # Rotacja jako zwykła kolumna
                pivot_view = pivot_view.reset_index().rename(columns={"Rot_Label": "Rotacja"})

                # 6) renderowanie z heatmapą
                if dist_view_mode in {"Oba", "Kierunki"}:
                    st.markdown(
                        f"**{sel_team_dist}** – Dystrybucja piłek (1: % wystaw, 2: % skuteczności, 3: najlepszy punktujący, 4: top baza rozegrania)"
                    )

                def _color_dist_table(df):
                    styles = pd.DataFrame("", index=df.index, columns=df.columns)
                    for col in df.columns:
                        if col in ["Rotacja", "N prób", "CV dystr."]:
                            continue
                        base_rgb = "59,130,246"
                        col_name = str(col)
                        # 5) różne palety wg typu opcji
                        if "Lewe" in col_name:
                            base_rgb = "34,197,94"   # green
                        elif "Środek" in col_name or "Srodek" in col_name:
                            base_rgb = "59,130,246"  # blue
                        elif "Prawe" in col_name:
                            base_rgb = "249,115,22"  # orange
                        elif "Pipe" in col_name:
                            base_rgb = "139,92,246"  # purple
                        else:
                            base_rgb = "148,163,184" # grey

                        for idx, val in df[col].items():
                            if not isinstance(val, str) or "%" not in val:
                                continue
                            try:
                                num_str = val.split("%")[0].strip()
                                dist_val = float(num_str)
                            except (TypeError, ValueError):
                                continue
                            if dist_val <= 0:
                                styles.loc[idx, col] = "color: #6b7280;"
                                continue
                            opacity = min(dist_val / 60.0, 1.0)
                            styles.loc[idx, col] = (
                                f"background-color: rgba({base_rgb}, {opacity});"
                                "color: white; font-weight:600"
                            )
                    return styles

                    styled = pivot_view.style.apply(_color_dist_table, axis=None)
                    st.dataframe(styled, height=350)

                    # krótka legenda
                    st.caption(
                        "Lewe (P4) – skrzydło 4 • Środek (M3) – środkowy • Prawe (P1/P2) – prawe skrzydło • Pipe (P6) – ataki z 6. strefy (pipe)."
                    )

                    # wykres ogólnej dystrybucji
                    st.caption("Całkowita dystrybucja w wybranych filtrach (Wykres):")
                    total_dist_chart = (
                        d_dist["Opcja"]
                        .value_counts(normalize=True)
                        .mul(100)
                        .round(1)
                        .reset_index()
                    )
                    total_dist_chart.columns = ["Opcja", "Udział %"]

                    c_chart = (
                        alt.Chart(total_dist_chart)
                        .mark_bar()
                        .encode(
                            x=alt.X("Udział %:Q", title=None),
                            y=alt.Y("Opcja:N", sort="-x", title=None),
                            color=alt.Color(
                                "Udział %:Q",
                                scale=alt.Scale(scheme="blues"),
                                legend=None,
                            ),
                            tooltip=["Opcja", "Udział %"],
                        )
                        .properties(height=150)
                    )
                    st.altair_chart(c_chart, width="stretch")

                    # TOP 3 opcji na rotację
                    try:
                        lines = []
                        for rot in rot_order:
                            sub = g_dist[g_dist["Rot_Label"] == rot]
                            if sub.empty:
                                continue
                            top3 = (
                                sub.sort_values("attempts", ascending=False)
                                .head(3)[["Opcja", "Dystr %", "Skut %"]]
                            )
                            parts = [
                                f"{row['Opcja']}: {row['Dystr %']:.0f}% ({row['Skut %']:.0f}%)"
                                for _, row in top3.iterrows()
                            ]
                            if parts:
                                lines.append(f"**{rot}**: " + " | ".join(parts))
                        if lines:
                            st.caption("TOP 3 opcji na rotację (wg liczby prób):")
                            for ln in lines:
                                st.markdown(ln)
                    except (KeyError, TypeError, ValueError):
                        pass

                # Baza rozegrania z wystawy E: K1C3B / K7F3A / ...
                try:
                    base_src = d_dist.copy()
                    base_src["Baza rozegrania"] = (
                        base_src.get("setter_base_sig")
                        .astype(object)
                        .where(base_src.get("setter_base_sig").notna(), pd.NA)
                    )
                    base_src["Baza rozegrania"] = (
                        base_src["Baza rozegrania"]
                        .astype(str)
                        .str.strip()
                    )
                    base_src = base_src[
                        ~base_src["Baza rozegrania"].isin(["", "—", "nan", "None", "<NA>"])
                    ].copy()

                    if not base_src.empty:
                        g_base = (
                            base_src.groupby(["Rot_Label", "Baza rozegrania"], observed=True)["effect"]
                            .agg(
                                attempts="count",
                                kills=lambda x: (x == "#").sum(),
                            )
                            .reset_index()
                        )
                        g_base["rot_total"] = g_base.groupby("Rot_Label", observed=True)["attempts"].transform("sum")
                        g_base["Dystr %"] = np.where(
                            g_base["rot_total"] > 0,
                            100.0 * g_base["attempts"] / g_base["rot_total"],
                            0.0,
                        ).round(0)
                        g_base["Skut %"] = np.where(
                            g_base["attempts"] > 0,
                            100.0 * g_base["kills"] / g_base["attempts"],
                            0.0,
                        ).round(0)

                        rows_base = []
                        total_base = (
                            g_base.groupby("Baza rozegrania", observed=True)
                            .agg(attempts=("attempts", "sum"), kills=("kills", "sum"))
                            .reset_index()
                        )
                        total_base["Dystr %"] = np.where(
                            total_base["attempts"].sum() > 0,
                            100.0 * total_base["attempts"] / total_base["attempts"].sum(),
                            0.0,
                        ).round(0)
                        total_base["Skut %"] = np.where(
                            total_base["attempts"] > 0,
                            100.0 * total_base["kills"] / total_base["attempts"],
                            0.0,
                        ).round(0)

                        def _fmt_base_line(rr) -> str:
                            return (
                                f"{rr['Baza rozegrania']} "
                                f"{rr['Dystr %']:.0f}% ({int(rr['attempts'])}) • "
                                f"{rr['Skut %']:.0f}%"
                            )

                        total_row_base = {"Rotacja": "TOTAL", "N prób": int(total_base["attempts"].sum())}
                        for i, (_, rr) in enumerate(
                            total_base.sort_values(["attempts", "Skut %"], ascending=[False, False]).head(3).iterrows(),
                            start=1,
                        ):
                            total_row_base[f"Top {i}"] = _fmt_base_line(rr)
                        rows_base.append(total_row_base)

                        for rot in rot_order:
                            sub = g_base[g_base["Rot_Label"] == rot].copy()
                            if sub.empty:
                                continue
                            row = {"Rotacja": rot, "N prób": int(sub["attempts"].sum())}
                            sub = sub.sort_values(["attempts", "Skut %"], ascending=[False, False])
                            for i, (_, rr) in enumerate(sub.head(3).iterrows(), start=1):
                                row[f"Top {i}"] = _fmt_base_line(rr)
                            rows_base.append(row)

                        base_tbl = pd.DataFrame(rows_base)
                        for c in ["Top 1", "Top 2", "Top 3"]:
                            if c not in base_tbl.columns:
                                base_tbl[c] = "—"
                        base_tbl = base_tbl[["Rotacja", "N prób", "Top 1", "Top 2", "Top 3"]]

                        if dist_view_mode in {"Oba", "Baza"}:
                            st.markdown("**Baza rozegrania na rotację (K1C3B / K7F3A)**")
                            st.caption("Format: baza udział% (liczba prób) • skuteczność ataku po tej wystawie.")
                            show_compact_df(
                                base_tbl,
                                int_cols=["N prób"],
                                height=max(180, 58 + 34 * max(1, len(base_tbl))),
                            )

                        vs_src = d_dist.copy()
                        sig_parts = vs_src.get(
                            "setter_base_sig", pd.Series(pd.NA, index=vs_src.index)
                        ).apply(_parse_setter_base_signature_text)
                        vs_src["vs_base"] = sig_parts.apply(
                            lambda x: x[0] if isinstance(x, tuple) else None
                        )
                        vs_src["vs_target"] = sig_parts.apply(
                            lambda x: x[1] if isinstance(x, tuple) else None
                        )
                        vs_src["vs_zone"] = sig_parts.apply(
                            lambda x: x[2] if isinstance(x, tuple) else None
                        )
                        vs_src["vs_sub"] = sig_parts.apply(
                            lambda x: x[3] if isinstance(x, tuple) else None
                        )
                        vs_src = vs_src[vs_src["vs_base"].isin(["K1", "K7", "K2"])].copy()
                        vs_src = vs_src[vs_src["vs_target"].isin(["F", "C", "B", "P"])].copy()

                        if not vs_src.empty:
                            vs_src["opp_rot"] = np.where(
                                vs_src["team"].astype(str) == "*",
                                pd.to_numeric(vs_src.get("away_setterAt"), errors="coerce"),
                                pd.to_numeric(vs_src.get("home_setterAt"), errors="coerce"),
                            )

                            def _team_score_cols(row):
                                side = str(row.get("team") or "").strip()
                                home = _scalar_int(row.get("score_home"), default=None)
                                away = _scalar_int(row.get("score_away"), default=None)
                                if side == "*":
                                    return home, away
                                if side == "a":
                                    return away, home
                                return None, None

                            _score_pairs = vs_src.apply(_team_score_cols, axis=1)
                            vs_src["team_score"] = _score_pairs.apply(
                                lambda x: x[0] if isinstance(x, tuple) else None
                            )
                            vs_src["opp_score"] = _score_pairs.apply(
                                lambda x: x[1] if isinstance(x, tuple) else None
                            )
                            vs_src["score_diff"] = (
                                pd.to_numeric(vs_src["team_score"], errors="coerce")
                                - pd.to_numeric(vs_src["opp_score"], errors="coerce")
                            )

                            with st.expander("🗂️ Arkusz settera (Volleystation-style)", expanded=False):
                                st.caption(
                                    "Live odpowiednik arkusza VS. Liczenie opiera się o link wystawa E -> pierwszy atak A. "
                                    "Obejmuje: R#+, Zone 2/3/4, VS SETTER, VS OPPOSITE, R from 1/6/5 oraz score buckets."
                                )
                                st.markdown(_VS_SHEET_STYLE, unsafe_allow_html=True)

                                rot_present = [
                                    rot for rot in rot_order
                                    if rot in vs_src["Rot_Label"].astype(str).tolist()
                                ]
                                if not rot_present:
                                    rot_present = sorted(
                                        vs_src["Rot_Label"].dropna().astype(str).unique().tolist()
                                    )

                                for rot in rot_present:
                                    sub_rot = vs_src[
                                        vs_src["Rot_Label"].astype(str) == str(rot)
                                    ].copy()
                                    if sub_rot.empty:
                                        continue
                                    st.markdown(f"**{sel_team_dist} • {rot}**")
                                    sub_rot["_set_ord"] = pd.to_numeric(sub_rot["setNumber"], errors="coerce")
                                    sub_rot["_ex_ord"] = pd.to_numeric(sub_rot["exchange_id"], errors="coerce")
                                    sub_rot["_play_ord"] = pd.to_numeric(sub_rot["play_in_exchange"], errors="coerce")
                                    latest_rot = sub_rot.sort_values(
                                        ["_set_ord", "_ex_ord", "_play_ord"],
                                        kind="mergesort",
                                    ).iloc[-1]

                                    setter_numbers = (
                                        sub_rot.get("setter_number", pd.Series(dtype=object))
                                        .dropna()
                                        .astype(str)
                                        .str.strip()
                                    )
                                    setter_numbers = setter_numbers[
                                        ~setter_numbers.isin(["", "nan", "None", "<NA>"])
                                    ]
                                    setter_no_txt = (
                                        setter_numbers.mode().iloc[0] if not setter_numbers.empty else "—"
                                    )

                                    setter_names = (
                                        sub_rot.get("setter_name", pd.Series(dtype=object))
                                        .dropna()
                                        .astype(str)
                                        .str.strip()
                                    )
                                    setter_names = setter_names[
                                        ~setter_names.isin(["", "nan", "None", "<NA>", setter_no_txt])
                                    ]
                                    setter_name_txt = (
                                        setter_names.mode().iloc[0] if not setter_names.empty else "—"
                                    )

                                    sets_here = sorted(
                                        pd.to_numeric(sub_rot["setNumber"], errors="coerce")
                                        .dropna()
                                        .astype(int)
                                        .unique()
                                        .tolist()
                                    )
                                    if not sets_here:
                                        set_txt = "—"
                                    elif len(sets_here) == 1:
                                        set_txt = str(sets_here[0])
                                    else:
                                        set_txt = f"{sets_here[0]}-{sets_here[-1]}"

                                    team_score_latest = _scalar_int(latest_rot.get("team_score"), default=None)
                                    opp_score_latest = _scalar_int(latest_rot.get("opp_score"), default=None)
                                    if team_score_latest is None or opp_score_latest is None:
                                        score_txt = "—"
                                        diff_txt = "—"
                                    else:
                                        score_txt = f"{team_score_latest}:{opp_score_latest}"
                                        diff_txt = f"{team_score_latest - opp_score_latest:+d}"

                                    meta_rows = [
                                        ("Rotacja", str(rot)),
                                        ("Setter", f"#{setter_no_txt}" if setter_no_txt != "—" else "—"),
                                        ("Nazwa", setter_name_txt),
                                        ("Set", set_txt),
                                        ("Score", score_txt),
                                        ("Point diff", diff_txt),
                                    ]
                                    meta_html = _build_vs_meta_card_html(
                                        sel_team_dist,
                                        meta_rows,
                                        html_escape=html_escape,
                                    )

                                    zone_series = pd.to_numeric(sub_rot["vs_zone"], errors="coerce")
                                    opp_rot_series = pd.to_numeric(sub_rot["opp_rot"], errors="coerce")
                                    rx_from_series = pd.to_numeric(sub_rot["rx_from_zone"], errors="coerce")
                                    team_score_series = pd.to_numeric(sub_rot["team_score"], errors="coerce")
                                    score_diff_series = pd.to_numeric(sub_rot["score_diff"], errors="coerce")

                                    context_groups = [
                                        (
                                            "2SO TOTAL R#+",
                                            [
                                                ("TOTAL", sub_rot[sub_rot["rx_effect"].isin(["#", "+"])].copy()),
                                                ("ZONE 3", sub_rot[(sub_rot["rx_effect"].isin(["#", "+"])) & (zone_series == 3)].copy()),
                                                ("ZONE 2", sub_rot[(sub_rot["rx_effect"].isin(["#", "+"])) & (zone_series == 2)].copy()),
                                                ("ZONE 4", sub_rot[(sub_rot["rx_effect"].isin(["#", "+"])) & (zone_series == 4)].copy()),
                                            ],
                                        ),
                                        (
                                            "VS SETTER",
                                            [
                                                ("TOTAL", sub_rot[opp_rot_series.isin([4, 3, 2])].copy()),
                                                ("ZONE 3", sub_rot[(opp_rot_series.isin([4, 3, 2])) & (zone_series == 3)].copy()),
                                                ("ZONE 2", sub_rot[(opp_rot_series.isin([4, 3, 2])) & (zone_series == 2)].copy()),
                                                ("ZONE 4", sub_rot[(opp_rot_series.isin([4, 3, 2])) & (zone_series == 4)].copy()),
                                            ],
                                        ),
                                        (
                                            "VS OPPOSITE",
                                            [
                                                ("TOTAL", sub_rot[opp_rot_series.isin([1, 6, 5])].copy()),
                                                ("ZONE 3", sub_rot[(opp_rot_series.isin([1, 6, 5])) & (zone_series == 3)].copy()),
                                                ("ZONE 2", sub_rot[(opp_rot_series.isin([1, 6, 5])) & (zone_series == 2)].copy()),
                                                ("ZONE 4", sub_rot[(opp_rot_series.isin([1, 6, 5])) & (zone_series == 4)].copy()),
                                            ],
                                        ),
                                        (
                                            "R FROM",
                                            [
                                                ("1", sub_rot[rx_from_series == 1].copy()),
                                                ("6", sub_rot[rx_from_series == 6].copy()),
                                                ("5", sub_rot[rx_from_series == 5].copy()),
                                            ],
                                        ),
                                        (
                                            "SCORE",
                                            [
                                                ("do 10 pkt", sub_rot[team_score_series <= 10].copy()),
                                                ("Od 11 do 19 pkt", sub_rot[team_score_series.between(11, 19, inclusive="both")].copy()),
                                                ("po 20 pkt", sub_rot[team_score_series >= 20].copy()),
                                                ("-1 do 1", sub_rot[score_diff_series.abs() <= 1].copy()),
                                            ],
                                        ),
                                    ]

                                    html_parts = _build_vs_sections_html(
                                        context_groups,
                                        html_escape=html_escape,
                                    )
                                    meta_col, sheet_col = st.columns([0.17, 0.83], gap="small")
                                    with meta_col:
                                        st.markdown(meta_html, unsafe_allow_html=True)
                                    with sheet_col:
                                        st.markdown(html_parts, unsafe_allow_html=True)
                except (
                    KeyError,
                    AttributeError,
                    TypeError,
                    ValueError,
                    IndexError,
                    RuntimeError,
                    pd.errors.ParserError,
                ):
                    pass
st.divider()
st.subheader("Atak w oknach punktowych – zespół i zawodnicy")


def _find_col_scoring(cols, prefer_exact, prefer_contains=()):
    for p in prefer_exact:
        if p in cols:
            return p
    for c in cols:
        lc = c.lower()
        for frag in prefer_contains:
            if frag in lc:
                return c
    return None


def _safe_cols_scoring(df):
    cols = list(df.columns)
    team = _find_col_scoring(cols, ["team_name", "team"], ("team",))
    player = _find_col_scoring(cols, ["player_fullname", "player"], ("player",))
    skill = _find_col_scoring(cols, ["skill"], ("skill",))
    effect = _find_col_scoring(cols, ["effect"], ("effect",))
    home_s = _find_col_scoring(
        cols,
        ["home_score_before", "home_score", "home_points", "home_pts", "home"],
        ("home", "gospod", "host"),
    )
    away_s = _find_col_scoring(
        cols,
        ["away_score_before", "away_score", "away_points", "away_pts", "away"],
        ("away", "gość", "gosc", "visitor", "guest"),
    )
    return team, player, skill, effect, home_s, away_s


def _bucket(score):
    if score is None or pd.isna(score):
        return np.nan
    try:
        s = int(score)
    except (TypeError, ValueError):
        return np.nan
    if s <= 10:
        return "0–10"
    if 11 <= s <= 19:
        return "11–19"
    return "20+"


# dane bazowe
try:
    _base = filtered.copy()
except (NameError, AttributeError, TypeError, ValueError):
    try:
        _base = df.copy()
    except (NameError, AttributeError, TypeError, ValueError):
        _base = pd.DataFrame()

if _base.empty:
    st.info("Brak danych do analizy okien punktowych.")
else:
    team_col, player_col, skill_col, effect_col, home_col, away_col = (
        _safe_cols_scoring(_base)
    )
    if not all([team_col, skill_col, effect_col]) or not all([home_col, away_col]):
        st.info(
            "Brak kolumn ze stanem punktowym (home/away) lub team/skill/effect – nie mogę policzyć okien punktowych."
        )
    else:
        teams2 = _base[team_col].dropna().value_counts().index.tolist()[:2]
        if len(teams2) < 2:
            st.info("Potrzebne są dane dla dwóch drużyn, by policzyć okna punktowe.")
        else:
            home_team, away_team = teams2[0], teams2[1]

            # tylko ataki + koszyk punktowy po stronie zespołu atakującego
            tmp = _base[_base[skill_col] == "A"].copy()

            def _score_row(row):
                """
                Zwróć aktualny wynik danego zespołu w akcji.
                Preferujemy kolumnę 'team' (strona: '*' = home, 'a' = away),
                bo score_home / score_away odnoszą się do stron meczu,
                a nie do nazw zespołów w kolumnie team_name.
                """
                # 1) Jeśli mamy kolumnę 'team' ze stroną, użyj jej jako źródła prawidłowego wyniku
                try:
                    if "team" in row.index:
                        side = row["team"]
                        if side == "*":
                            return row.get(home_col, np.nan)
                        if side == "a":
                            return row.get(away_col, np.nan)
                except (KeyError, AttributeError, TypeError, ValueError):
                    pass

                # 2) Fallback: stare zachowanie oparte o team_name
                try:
                    if row[team_col] == home_team:
                        return row.get(home_col, np.nan)
                    if row[team_col] == away_team:
                        return row.get(away_col, np.nan)
                except (KeyError, AttributeError, TypeError, ValueError):
                    pass

                return np.nan

            tmp["team_score"] = tmp.apply(_score_row, axis=1)
            tmp["bucket"] = tmp["team_score"].map(_bucket)
            tmp = tmp[tmp["bucket"].notna()].copy()

            # agregator jednej grupy (zwraca też eff_pct)
            def _agg(dframe):
                tot = len(dframe)
                k = int((dframe[effect_col] == "#").sum()) if tot else 0
                err = int((dframe[effect_col] == "=").sum()) if tot else 0
                blk = (
                    int((dframe[effect_col] == "!").sum()) if tot else 0
                )  # usuń, jeśli „!” nie oznacza bloku
                eff = round(100 * k / tot, 1) if tot else 0.0
                return pd.Series(
                    dict(total=tot, kills=k, errors=err, blocked=blk, eff_pct=eff)
                )

            order = ["0–10", "11–19", "20+"]

            # === 1) Zespoły
            by_team = _apply_no_groups(
                tmp.groupby([team_col, "bucket"], observed=True), _agg
            ).reset_index()

            # K/T (kills / total) – bezpieczna konwersja
            for _c in ["kills", "total"]:
                if _c not in by_team.columns:
                    by_team[_c] = 0

                by_team[_c] = (
                    pd.to_numeric(by_team[_c], errors="coerce").fillna(0).astype(int)
                )

            by_team["K/T"] = (
                by_team["kills"].astype(str) + "/" + by_team["total"].astype(str)
            )

            # Pivoty: % i K/T (bezpiecznie: upewnij się, że mamy eff_pct)
            if "eff_pct" not in by_team.columns:
                # spróbuj wyliczyć skuteczność (%) z kills/total, jeśli to możliwe
                if ("kills" in by_team.columns) and ("total" in by_team.columns):
                    _kills = pd.to_numeric(by_team["kills"], errors="coerce").fillna(0)
                    _tot = pd.to_numeric(by_team["total"], errors="coerce").fillna(0)
                    by_team["eff_pct"] = np.where(_tot > 0, (100.0 * _kills / _tot).round(1), np.nan)
                else:
                    st.error(
                        "Brak kolumny 'eff_pct' (i brak danych do jej wyliczenia). "
                        f"Dostępne kolumny w by_team: {list(by_team.columns)}"
                    )
                    st.stop()

            team_pvt_pct = (
                by_team.pivot(index=team_col, columns="bucket", values="eff_pct")
                .reindex(columns=order)
            )
            team_pvt_kt = (
                by_team.pivot(index=team_col, columns="bucket", values="K/T")
                .reindex(columns=order)
            )

            # Widok końcowy: % + K/T obok
            out_team = team_pvt_pct.copy()
            out_team.columns = [f"{c} %" for c in out_team.columns]
            for c in order:
                out_team[f"{c} K/T"] = team_pvt_kt[c]

            # Usuń zespoły bez prób w sumie
            totals_per_team = by_team.groupby(team_col, observed=True)["total"].sum()
            keep_teams = totals_per_team[totals_per_team > 0].index
            out_team = out_team.reset_index()
            out_team = out_team[out_team[team_col].isin(keep_teams)].copy()
            out_team = _decategorize_for_fillna(out_team)
            out_team = out_team.fillna("—")

            # Wysokość tabeli dynamiczna
            row_h, header_h = 34, 58
            tbl_h = max(120, header_h + row_h * max(1, len(out_team)))

            st.markdown("**Atak w oknach punktowych – Zespoły**")
            show_compact_df(
                out_team,
                percent_cols=["0–10 %", "11–19 %", "20+ %"],
                height=tbl_h,
                gradient_map=gradient_theme(
                    green=["0–10 %", "11–19 %", "20+ %"]  # zielony na % skuteczności
                ),
            )

            # === 2) Zawodnicy
            by_player = _apply_no_groups(
                tmp.groupby([team_col, player_col, "bucket"], observed=True), _agg
            ).reset_index()

            # ensure required numeric columns exist and are safe for K/T + pivots
            for _c in ["kills", "total"]:
                if _c not in by_player.columns:
                    by_player[_c] = 0
                by_player[_c] = (
                    pd.to_numeric(by_player[_c], errors="coerce").fillna(0).astype(int)
                )

            if "eff_pct" not in by_player.columns:
                _kills = pd.to_numeric(by_player["kills"], errors="coerce").fillna(0)
                _tot = pd.to_numeric(by_player["total"], errors="coerce").fillna(0)
                by_player["eff_pct"] = np.where(
                    _tot > 0, (100.0 * _kills / _tot).round(1), np.nan
                )

            # K/T label (kills / total)
            by_player["K/T"] = (
                by_player["kills"].astype(str) + "/" + by_player["total"].astype(str)
            )

            pvt_pct = by_player.pivot(
                index=[team_col, player_col], columns="bucket", values="eff_pct"
            ).reindex(columns=order)
            pvt_kt = by_player.pivot(
                index=[team_col, player_col], columns="bucket", values="K/T"
            ).reindex(columns=order)

            out_player = pvt_pct.copy()
            out_player.columns = [f"{c} %" for c in out_player.columns]
            for c in order:
                out_player[f"{c} K/T"] = pvt_kt[c]

            # usuń zawodników bez prób
            totals_per_player = by_player.groupby(
                [team_col, player_col], observed=True
            )["total"].sum()
            keep_idx = totals_per_player[totals_per_player > 0].index
            out_player = out_player.reset_index()
            out_player = (
                out_player.set_index([team_col, player_col]).loc[keep_idx].reset_index()
            )
            out_player = out_player.copy()
            # Zmień kolumny kategoryczne na 'object' zanim zrobisz fillna, żeby uniknąć TypeError
            for _c in out_player.select_dtypes(include=["category"]).columns:
                out_player[_c] = out_player[_c].astype(object)
            out_player = _decategorize_for_fillna(out_player.copy())
            out_player = out_player.fillna("—")

        if "out_player" in locals():
            st.markdown("**Atak w oknach punktowych – Zawodnicy**")
            show_compact_df(
                out_player,
                percent_cols=["0–10 %", "11–19 %", "20+ %"],
                height=420,
                gradient_map=gradient_theme(green=["0–10 %", "11–19 %", "20+ %"]),
            )
        else:
            st.info("Brak danych do tabeli zawodników w oknach punktowych.")

st.divider()

st.subheader("Statystyka przyjęcia zawodników")
# bazujemy na 'filtered', więc set/team/player filtry już działają globalnie
receives = filtered[filtered["skill"] == "R"].copy()

if receives.empty:
    st.info("Brak przyjęć w bieżących filtrach.")
else:

    def cnt(s, sym):
        return (s == sym).sum()

    rec_tbl = (
        receives.groupby(["team_name", "player_fullname"], observed=True)["effect"]
        .agg(
            total="count",
            perfect=lambda x: cnt(x, "#"),
            positive=lambda x: cnt(x, "+"),
            esclamative=lambda x: cnt(x, "!"),
            minus=lambda x: cnt(x, "-"),
            error=lambda x: cnt(x, "="),
            overpass=lambda x: cnt(x, "/"),
        )
        .reset_index()
        .rename(columns={"player_fullname": "zawodnik"})
    )

    # jeśli z jakiegoś powodu po grupowaniu dalej brak wierszy
    if rec_tbl.empty:
        st.info("Brak przyjęć do wyświetlenia po aktualnych filtrach.")
    else:
        # metryki % (liczbowe – sufiks % doda helper)
        rec_tbl["positive_total"] = rec_tbl["perfect"] + rec_tbl["positive"]
        rec_tbl["positive_pct"] = (
            (rec_tbl["positive_total"] / rec_tbl["total"] * 100).round(1).fillna(0)
        )
        rec_tbl["error_pct"] = (
            (rec_tbl["error"] / rec_tbl["total"] * 100).round(1).fillna(0)
        )

        # sort: najpierw po liczbie prób, potem po % pozytywnych
        rec_tbl = rec_tbl.sort_values(
            ["total", "positive_pct"], ascending=[False, False]
        )

        # render z kolorowaniem: zielony dla positive_pct, czerwony dla error_pct
        show_compact_df(
            rec_tbl[
                [
                    "zawodnik",
                    "total",
                    "perfect",
                    "overpass",
                    "positive",
                    "esclamative",
                    "minus",
                    "error",
                    "positive_pct",
                    "error_pct",
                ]
            ],
            int_cols=[
                "total",
                "perfect",
                "positive",
                "esclamative",
                "minus",
                "overpass",
                "error",
            ],
            percent_cols=["positive_pct", "error_pct"],
            height=360,
            gradient_map=gradient_theme(green=["positive_pct"], red=["error_pct"]),
        )

st.divider()


st.subheader("Przyjęcie – rodzaje piłek")

rec_ht = (
    filtered[(filtered["skill"] == "R") & (filtered["hitType"].notna())].copy()
    if "hitType" in filtered.columns
    else pd.DataFrame()
)
if rec_ht.empty:
    st.info("Brak danych hitType dla przyjęcia w bieżących filtrach.")
else:
    # normalizacja hitType do liter Q/M/T/O (resztę odrzuć)
    rec_ht["hitType_norm"] = rec_ht["hitType"].astype(str).str.upper().str[0]
    rec_ht = rec_ht[rec_ht["hitType_norm"].isin(["Q", "M", "T", "O"])]

    if rec_ht.empty:
        st.info("Brak przyjęć z hitType w kategoriach Q/M/T/O dla bieżących filtrów.")
    else:

        def cnt(s, sym):
            return (s == sym).sum()

        group_cols = ["hitType_norm"]
        if not team_filter or len(team_filter) > 1:
            group_cols.append("team_name")
        agg_ht = (
            rec_ht.groupby(group_cols, observed=True)["effect"]
            .agg(
                total="count",
                perfect=lambda x: cnt(x, "#"),
                overpass=lambda x: cnt(x, "/"),
                positive=lambda x: cnt(x, "+"),
                esclamative=lambda x: cnt(x, "!"),
                minus=lambda x: cnt(x, "-"),
                error=lambda x: cnt(x, "="),
            )
            .reset_index()
        )
        # metryki procentowe
        agg_ht["pos_total"] = agg_ht["perfect"] + agg_ht["positive"]
        agg_ht["pos_pct"] = (agg_ht["pos_total"] / agg_ht["total"] * 100).round(1)
        agg_ht["perf_pct"] = (agg_ht["perfect"] / agg_ht["total"] * 100).round(1)
        agg_ht["err_pct"] = (agg_ht["error"] / agg_ht["total"] * 100).round(1)
        # kolejność Q,M,T,O
        order_map = {"Q": 0, "M": 1, "T": 2, "O": 3}
        agg_ht["ord"] = agg_ht["hitType_norm"].map(order_map)
        agg_ht = agg_ht.sort_values(["ord", "pos_pct"], ascending=[True, False]).drop(
            columns=["ord"]
        )
        # mapowanie na czytelne nazwy
        label_map = {"Q": "Jump", "M": "Float", "T": "Hybrid", "O": "Var"}
        agg_ht["hitType_norm"] = (
            agg_ht["hitType_norm"].map(label_map).fillna(agg_ht["hitType_norm"])
        )

        st.markdown("**Przyjęcie wg hitType (Q/M/T/O)**")
        cols_show = group_cols + [
            "total",
            "perfect",
            "overpass",
            "positive",
            "esclamative",
            "minus",
            "error",
            "pos_pct",
            "perf_pct",
            "err_pct",
        ]
        show_compact_df(
            agg_ht[cols_show],  # tak jak masz: group_cols + metryki
            int_cols=[
                "total",
                "perfect",
                "positive",
                "esclamative",
                "minus",
                "overpass",
                "error",
            ],
            percent_cols=["pos_pct", "perf_pct", "err_pct"],
            height=360,
            gradient_map=gradient_theme(green=["pos_pct", "perf_pct"], red=["err_pct"]),
        )

        # opcjonalnie per zawodnik
        with st.expander("Pokaż rozbicie wg zawodnika"):
            agg_ht_player = (
                rec_ht.groupby(
                    ["team_name", "player_fullname", "hitType_norm"], observed=True
                )["effect"]
                .agg(
                    total="count",
                    perfect=lambda x: cnt(x, "#"),
                    positive=lambda x: cnt(x, "+"),
                    error=lambda x: cnt(x, "="),
                )
                .reset_index()
            )
            agg_ht_player["pos_total"] = (
                agg_ht_player["perfect"] + agg_ht_player["positive"]
            )
            agg_ht_player["pos_pct"] = (
                agg_ht_player["pos_total"] / agg_ht_player["total"] * 100
            ).round(1)
            agg_ht_player["perf_pct"] = (
                agg_ht_player["perfect"] / agg_ht_player["total"] * 100
            ).round(1)
            agg_ht_player = agg_ht_player.sort_values(
                ["hitType_norm", "team_name", "pos_pct"], ascending=[True, True, False]
            )
            agg_ht_player["hitType_norm"] = (
                agg_ht_player["hitType_norm"]
                .map(label_map)
                .fillna(agg_ht_player["hitType_norm"])
            )
            show_compact_df(
                agg_ht_player,
                int_cols=["total", "perfect", "positive", "error"],
                percent_cols=["pos_pct", "perf_pct"],
                height=360,
                gradient_map=gradient_theme(green=["pos_pct", "perf_pct"]),
            )

st.divider()
st.subheader("Atak po przyjęciu: (# i +) razem, osobno '!' i osobno '-'")

plays_for_linking = df[df["setNumber"].isin(set_filter)].copy()
if team_filter:
    plays_for_linking = plays_for_linking[
        plays_for_linking["team_name"].isin(team_filter)
    ]

# Upewnij się, że mamy kolumnę kombinacji (X5, K1C itd.)
plays_for_linking = ensure_combo_columns(plays_for_linking.copy())
if plays_for_linking.empty:
    st.info("Brak akcji w bieżących filtrach.")
else:
    # 1) pierwsze PRZYJĘCIE w wymianie dla danej drużyny
    rec = (
        plays_for_linking[plays_for_linking["skill"] == "R"]
        .sort_values(["exchange_id", "team", "play_in_exchange"])
        .groupby(["team", "exchange_id"], observed=True)
        .first()
        .reset_index()[["exchange_id", "team", "play_in_exchange", "effect"]]
    )

    def classify_rec(e):
        if e in ("#", "+"):
            return "Positive"
        if e == "!":
            return "Esclamative"
        if e == "-":
            return "Minus"
        return None

    rec["rec_class"] = rec["effect"].map(classify_rec)
    rec = rec.dropna(subset=["rec_class"]).rename(
        columns={"play_in_exchange": "rec_play_idx"}
    )

    # 2) połącz z ATAKAMI tej samej drużyny po przyjęciu
    attacks = plays_for_linking[plays_for_linking["skill"] == "A"][
        [
            "exchange_id",
            "team",
            "play_in_exchange",
            "effect",
            "team_name",
            "player_fullname",
        ]
    ]

    cand = attacks.merge(
        rec[["exchange_id", "team", "rec_class", "rec_play_idx"]],
        on=["exchange_id", "team"],
        how="inner",
    )
    cand = cand[cand["play_in_exchange"] > cand["rec_play_idx"]]

    # 3) PIERWSZY ATAK po przyjęciu w tej wymianie
    first_attacks = (
        cand.sort_values(["exchange_id", "team", "play_in_exchange"])
        .groupby(["exchange_id", "team"], observed=True)
        .head(1)
    )

    if first_attacks.empty:
        st.info("Brak ataków po przyjęciu w bieżących filtrach.")
    else:
    # --- KAFELKI: kombinacje per rotacja (Sideout K1) ---
        try:
            fa = first_attacks.copy()

            # rotacja rozgrywającego: home_setterAt dla '*' i away_setterAt dla 'a'
            fa["rotation"] = np.where(
                fa["team"] == "*",
                fa.get("home_setterAt"),
                fa.get("away_setterAt"),
            )
            fa["rotation"] = pd.to_numeric(fa["rotation"], errors="coerce")
            fa = fa[(fa["rotation"] >= 1) & (fa["rotation"] <= 6)]

            # jeśli brakuje kombinacji, dociągnij z plays_for_linking (po ensure_combo_columns)
            if "combination" not in fa.columns or fa["combination"].isna().all():
                plays_combo = ensure_combo_columns(plays_for_linking.copy())
                fa = fa.merge(
                    plays_combo[
                        ["exchange_id", "team", "play_in_exchange", "combination"]
                    ],
                    on=["exchange_id", "team", "play_in_exchange"],
                    how="left",
                    suffixes=("", "_combo"),
                )
                if "combination_combo" in fa.columns:
                    fa["combination"] = fa["combination"].fillna(
                        fa["combination_combo"]
                    )
                    fa = fa.drop(columns=["combination_combo"])

            fa = fa.dropna(subset=["rotation", "combination"])
            if not fa.empty:
                rot_combo = (
                    fa.groupby(
                        ["team_name", "rotation", "combination"], observed=True
                    )["effect"]
                    .agg(
                        attempts="size",
                        points=lambda s: (s == "#").sum(),
                    )
                    .reset_index()
                )
                if not rot_combo.empty:
                    rot_combo["success_pct"] = np.where(
                        rot_combo["attempts"] > 0,
                        (
                            100.0
                            * rot_combo["points"]
                            / rot_combo["attempts"]
                        ).round(1),
                        np.nan,
                    )

                    # CSS kafelków
                    st.markdown(
                    """
<style>
.rot-combo-row{
  display:flex;
  flex-wrap:wrap;
  gap:.75rem;
  margin:.35rem 0 .9rem;
}
.rot-combo-tile{
  flex:0 0 260px;
  border-radius:.9rem;
  padding:.55rem .75rem;
  background:var(--col-panel,#020617);
  border:1px solid var(--col-panel-border,rgba(148,163,184,.7));
  box-shadow:0 10px 24px rgba(0,0,0,.32);
}
.rot-combo-title{
  font-weight:700;
  font-size:.9rem;
  margin-bottom:.15rem;
  color:var(--col-text,#e5e7eb);
}
.rot-combo-body{
  font-size:.8rem;
  line-height:1.3;
  color:var(--col-subtext,#d1d5db);
}
</style>
                    """,
                    unsafe_allow_html=True,
                )

                for _team in rot_combo["team_name"].dropna().unique():
                    sub_team = rot_combo[rot_combo["team_name"] == _team].copy()
                    if sub_team.empty:
                        continue

                    team_label = html_escape(str(_team))
                    st.markdown(
                        f"**Sideout – kombinacje per rotacja (K1), {team_label}**",
                        unsafe_allow_html=True,
                    )

                    tiles_html = ["<div class='rot-combo-row'>"]
                    for rot in (
                        sub_team["rotation"]
                        .dropna()
                        .astype(int)
                        .sort_values()
                        .unique()
                    ):
                        sub_rot = sub_team[sub_team["rotation"] == rot]
                        if sub_rot.empty:
                            continue
                        lines = []
                        for _, rr in sub_rot.iterrows():
                            comb_lbl = html_escape(str(rr.get("combination") or ""))
                            att_c = int(rr.get("attempts") or 0)
                            pct_c = rr.get("success_pct", np.nan)
                            if pd.isna(pct_c):
                                lines.append(f"{comb_lbl} • {att_c} próby")
                            else:
                                lines.append(
                                    f"{comb_lbl} • {att_c} próby • {pct_c:.1f}%"
                                )
                        body_html = "<br>".join(lines)
                        tiles_html.append(
                            "<div class='rot-combo-tile'>"
                            f"<div class='rot-combo-title'>rot {int(rot)}</div>"
                            f"<div class='rot-combo-body'>{body_html}</div>"
                            "</div>"
                        )
                    tiles_html.append("</div>")
                    st.markdown("".join(tiles_html), unsafe_allow_html=True)
        except (
            KeyError,
            AttributeError,
            TypeError,
            ValueError,
            IndexError,
            RuntimeError,
            pd.errors.ParserError,
        ) as e:
            st.info(f'Kafle rotacji SO: {e}')

    # ===== wg drużyny =====
    group_cols = ["rec_class"]
    if not team_filter or len(team_filter) > 1:
        group_cols.append("team_name")
    # (tu dalej zostaje Twój obecny kod z agregacją wg rec_class …)
        # ===== wg drużyny =====
        group_cols = ["rec_class"]
        if not team_filter or len(team_filter) > 1:
            group_cols.append("team_name")

        agg = (
            first_attacks.groupby(group_cols, observed=True)["effect"]
            .agg(
                attempts="count",
                points=lambda s: (s == "#").sum(),
                blocked=lambda s: (s == "/").sum(),
                errors=lambda s: (s == "=").sum(),
            )
            .reset_index()
        )

        for c in ["attempts", "points", "blocked", "errors"]:
            agg[c] = agg[c].astype(int)

        agg["success_pct"] = (agg["points"] / agg["attempts"] * 100).round(1)
        agg["blocked_pct"] = (agg["blocked"] / agg["attempts"] * 100).round(1)
        agg["error_pct"] = (agg["errors"] / agg["attempts"] * 100).round(1)

        # Efektywność: (punkty - błędy - blok) / próby
        agg["eff_pct"] = np.where(
            agg["attempts"] > 0,
            (
                100.0
                * (agg["points"] - agg["errors"] - agg["blocked"])
                / agg["attempts"]
            ).round(1),
            np.nan,
        )

        order_rec = {"Positive": 0, "Esclamative": 1, "Minus": 2}
        agg["__ord__"] = agg["rec_class"].map(order_rec).fillna(99)
        second_key = "team_name" if "team_name" in agg.columns else "rec_class"
        agg_sorted = agg.sort_values(
            ["__ord__", second_key, "success_pct"],
            ascending=[True, True, False],
        ).drop(columns="__ord__")

        st.markdown("**Zestawienie wg drużyny**")
        show_compact_df(
            agg_sorted,
            percent_cols=["success_pct", "eff_pct", "blocked_pct", "error_pct"],
            int_cols=["attempts", "points", "blocked", "errors"],
            gradient_map={
                "success_pct": "Greens",
                "eff_pct": "Greens",
                "blocked_pct": "Oranges",
                "error_pct": "Reds",
            },
            height=280,
        )

        # ===== wg zawodnika =====
        agg_player = (
            first_attacks.groupby(
                ["rec_class", "team_name", "player_fullname"], observed=True
            )["effect"]
            .agg(
                attempts="count",
                points=lambda s: (s == "#").sum(),
                blocked=lambda s: (s == "/").sum(),
                errors=lambda s: (s == "=").sum(),
            )
            .reset_index()
        )

        for c in ["attempts", "points", "blocked", "errors"]:
            agg_player[c] = (
                pd.to_numeric(agg_player[c], errors="coerce")
                .fillna(0)
                .astype(int)
            )

        agg_player["success_pct"] = (
            agg_player["points"] / agg_player["attempts"] * 100
        ).round(1)
        agg_player["blocked_pct"] = (
            agg_player["blocked"] / agg_player["attempts"] * 100
        ).round(1)
        agg_player["error_pct"] = (
            agg_player["errors"] / agg_player["attempts"] * 100
        ).round(1)

        # Efektywność per zawodnik
        agg_player["eff_pct"] = np.where(
            agg_player["attempts"] > 0,
            (
                100.0
                * (
                    agg_player["points"]
                    - agg_player["errors"]
                    - agg_player["blocked"]
                )
                / agg_player["attempts"]
            ).round(1),
            np.nan,
        )

        agg_player["__ord__"] = agg_player["rec_class"].map(order_rec).fillna(99)
        agg_player = agg_player.sort_values(
            ["__ord__", "team_name", "player_fullname", "success_pct"],
            ascending=[True, True, True, False],
        ).drop(columns="__ord__")

        st.markdown("**Zestawienie wg zawodnika**")
        show_compact_df(
            agg_player[
                [
                    "rec_class",
                    "team_name",
                    "player_fullname",
                    "attempts",
                    "points",
                    "blocked",
                    "errors",
                    "success_pct",
                    "eff_pct",
                    "blocked_pct",
                    "error_pct",
                ]
            ],
            percent_cols=["success_pct", "eff_pct", "blocked_pct", "error_pct"],
            int_cols=["attempts", "points", "blocked", "errors"],
            gradient_map={
                "success_pct": "Greens",
                "eff_pct": "Greens",
                "blocked_pct": "Oranges",
                "error_pct": "Reds",
            },
            height=320,
        )

st.divider()

st.subheader("Atak w kontrze")

if plays_for_linking.empty:
    st.info("Brak akcji w bieżących filtrach.")
else:
    # źródła kontry: D/B/F oraz freeball/overpass z R lub E (effect '/')
    contra_candidates = plays_for_linking[
        (plays_for_linking["skill"].isin(["D", "B", "F"]))
        | ((plays_for_linking["skill"] == "R") & (plays_for_linking["effect"] == "/"))
        | ((plays_for_linking["skill"] == "E") & (plays_for_linking["effect"] == "/"))
    ]

    contra_src = (
        contra_candidates.sort_values(["exchange_id", "team", "play_in_exchange"])
        .groupby(["exchange_id", "team"], observed=True)
        .first()
        .reset_index()[["exchange_id", "team", "play_in_exchange"]]
        .rename(columns={"play_in_exchange": "src_play_idx"})
    )

    joined_contra = plays_for_linking.merge(
        contra_src, on=["exchange_id", "team"], how="inner"
    )
    attacks_contra = joined_contra[
        (joined_contra["skill"] == "A")
        & (joined_contra["play_in_exchange"] > joined_contra["src_play_idx"])
    ].copy()

    if attacks_contra.empty:
        st.info("Brak ataków w kontrze w bieżących filtrach.")
    else:
        # ===== SUMA WG DRUŻYNY =====
        agg_contra_team = (
            attacks_contra.groupby("team_name", observed=True)["effect"]
            .agg(
                attempts="count",
                points=lambda s: (s == "#").sum(),
                blocked=lambda s: (s == "/").sum(),
                errors=lambda s: (s == "=").sum(),
            )
            .reset_index()
        )

        # typy liczbowe + metryki %
        for col in ["attempts", "points", "blocked", "errors"]:
            agg_contra_team[col] = (
                pd.to_numeric(agg_contra_team[col], errors="coerce")
                .fillna(0)
                .astype(int)
            )

        agg_contra_team["success_pct"] = (
            agg_contra_team["points"] / agg_contra_team["attempts"] * 100
        ).round(1)
        agg_contra_team["blocked_pct"] = (
            agg_contra_team["blocked"] / agg_contra_team["attempts"] * 100
        ).round(1)
        agg_contra_team["error_pct"] = (
            agg_contra_team["errors"] / agg_contra_team["attempts"] * 100
        ).round(1)
        # Efektywność: (punkty - błędy - blok) / próby
        agg_contra_team["eff_pct"] = np.where(
            agg_contra_team["attempts"] > 0,
            (
                100.0
                * (
                    agg_contra_team["points"]
                    - agg_contra_team["errors"]
                    - agg_contra_team["blocked"]
                )
                / agg_contra_team["attempts"]
            ).round(1),
            np.nan,
        )

        # usuń zespoły bez prób
        view_team = agg_contra_team.query("attempts > 0").copy()

        # kompaktowa wysokość
        row_h, header_h = 34, 58
        tbl_h = max(120, header_h + row_h * max(1, len(view_team)))

        st.markdown("**Atak w kontrze – wg drużyny**")
        show_compact_df(
            view_team[
                [
                    "team_name",
                    "attempts",
                    "points",
                    "blocked",
                    "errors",
                    "success_pct",
                    "eff_pct",
                    "blocked_pct",
                    "error_pct",
                ]
            ],
            int_cols=["attempts", "points", "blocked", "errors"],
            percent_cols=["success_pct", "eff_pct", "blocked_pct", "error_pct"],
            height=tbl_h,  # jak już liczysz dynamicznie
            gradient_map=gradient_theme(
                green=["success_pct", "eff_pct"],
                orange=["blocked_pct"],
                red=["error_pct"],
            ),
        )

        st.divider()

        # ===== SUMA wg drużyny =====
        agg_contra_team = (
            attacks_contra.groupby("team_name", observed=True)["effect"]
            .agg(
                attempts="count",
                points=lambda s: (s == "#").sum(),
                blocked=lambda s: (s == "/").sum(),
                errors=lambda s: (s == "=").sum(),
            )
            .reset_index()
        )

        for col in ["attempts", "points", "blocked", "errors"]:
            agg_contra_team[col] = (
                pd.to_numeric(agg_contra_team[col], errors="coerce")
                .fillna(0)
                .astype(int)
            )

        # oblicz % i wytnij zespoły bez prób
        agg_contra_team["success_pct"] = (
            agg_contra_team["points"] / agg_contra_team["attempts"] * 100
        ).round(1)
        agg_contra_team["blocked_pct"] = (
            agg_contra_team["blocked"] / agg_contra_team["attempts"] * 100
        ).round(1)
        agg_contra_team["error_pct"] = (
            agg_contra_team["errors"] / agg_contra_team["attempts"] * 100
        ).round(1)
        view_team = agg_contra_team.query("attempts > 0").copy()

        # wysokość dopasowana do liczby zespołów (najczęściej 2)
        row_h, header_h = 36, 58
        tbl_h = max(160, header_h + row_h * max(1, len(view_team)))

        # ===== SUMA wg zawodnika =====
        agg_contra_player = (
            attacks_contra.groupby(["team_name", "player_fullname"], observed=True)[
                "effect"
            ]
            .agg(
                attempts="count",
                points=lambda s: (s == "#").sum(),
                blocked=lambda s: (s == "/").sum(),
                errors=lambda s: (s == "=").sum(),
            )
            .reset_index()
        )

        for col in ["attempts", "points", "blocked", "errors"]:
            agg_contra_player[col] = (
                pd.to_numeric(agg_contra_player[col], errors="coerce")
                .fillna(0)
                .astype(int)
            )

        agg_contra_player["success_pct"] = (
            agg_contra_player["points"] / agg_contra_player["attempts"] * 100
        ).round(1)
        agg_contra_player["blocked_pct"] = (
            agg_contra_player["blocked"] / agg_contra_player["attempts"] * 100
        ).round(1)
        agg_contra_player["error_pct"] = (
            agg_contra_player["errors"] / agg_contra_player["attempts"] * 100
        ).round(1)
        # Efektywność: (punkty - błędy - blok) / próby
        agg_contra_player["eff_pct"] = np.where(
            agg_contra_player["attempts"] > 0,
            (
                100.0
                * (
                    agg_contra_player["points"]
                    - agg_contra_player["errors"]
                    - agg_contra_player["blocked"]
                )
                / agg_contra_player["attempts"]
            ).round(1),
            np.nan,
        )

        st.markdown("**Atak w kontrze – wg zawodnika**")
        show_compact_df(
            agg_contra_player[
                [
                    "team_name",
                    "player_fullname",
                    "attempts",
                    "points",
                    "blocked",
                    "errors",
                    "success_pct",
                    "eff_pct",
                    "blocked_pct",
                    "error_pct",
                ]
            ],
            int_cols=["attempts", "points", "blocked", "errors"],
            percent_cols=["success_pct", "eff_pct", "blocked_pct", "error_pct"],
            height=320,
            gradient_map=gradient_theme(
                green=["success_pct", "eff_pct"],
                orange=["blocked_pct"],
                red=["error_pct"],
            ),
        )

st.divider()

# ==========================
# ATAK WG KOMBINACJI – kompakt (zespoły + zawodnicy)
# ==========================

st.subheader("Atak wg kombinacji – kompakt")

# --- kolory dla tokenów (dopisz własne, jeśli chcesz) ---
COMBO_COLORS = {
    "X5": "#22c55e",
    "V5": "#10b981",  # pos.4
    "X6": "#3b82f6",
    "V6": "#60a5fa",  # pos.2
    "X8": "#8b5cf6",
    "V8": "#a78bfa",  # pos.1
    "X1": "#eab308",
    "X2": "#f59e0b",
    "XC": "#f97316",
    "X7": "#f43f5e",
    "XP": "#06b6d4",
    "XB": "#0891b2",
    "VP": "#14b8a6",
    "VB": "#0ea5e9",
    "PP": "#94a3b8",
    "PR": "#64748b",
    "P2": "#a3a3a3",
}


def _combo_badge_html_compact(token: str, title: str | None = None) -> str:
    if not isinstance(token, str) or not token:
        return ""
    bg = COMBO_COLORS.get(token, "#334155")  # slate-700
    tip = f' title="{html_escape(str(title))}"' if title else ""
    return (
        f"<span{tip} style=\"display:inline-block; padding:.15rem .45rem; "
        f"border-radius:9999px; font-weight:700; font-size:.80rem; "
        f"background:{bg}; color:#fff; line-height:1;\">{html_escape(token)}</span>"
    )


# Backward-compat alias for older combo modules rendered before the long-rallies helper.
_combo_badge_html = _combo_badge_html_compact


def _apply_combo_badges(df_in: pd.DataFrame, col="combo", label_col="opis") -> pd.DataFrame:
    d = df_in.copy()
    if col in d.columns:
        d[col] = d.apply(lambda r: _combo_badge_html_compact(r[col], r.get(label_col)), axis=1)
    return d


def _render_styled_html_table(
    df_in: pd.DataFrame,
    *,
    percent_cols: list[str] | None = None,
    int_cols: list[str] | None = None,
    gradient_map: dict[str, str] | None = None,
    height: int = 360,
):
    d = df_in.copy()

    if int_cols:
        for c in int_cols:
            if c in d.columns:
                d[c] = pd.to_numeric(d[c], errors="coerce").round(0).astype("Int64")

    if percent_cols:
        for c in percent_cols:
            if c in d.columns:
                d[c] = pd.to_numeric(d[c], errors="coerce")

    fmt = {}
    if percent_cols:
        for c in percent_cols:
            if c in d.columns:
                fmt[c] = lambda v: "" if pd.isna(v) else f"{v:.1f}%"

    styler = (
        d.style.hide(axis="index")
        .format(fmt, na_rep="")
        .set_properties(**{"text-align": "center"})
        .set_table_styles([
            {"selector": "th", "props": [("text-align", "center"), ("position", "sticky"), ("top", "0")]}
        ])
    )

    if isinstance(gradient_map, dict):
        for col, cmap in gradient_map.items():
            if col in d.columns:
                try:
                    styler = styler.background_gradient(cmap=cmap, subset=[col])
                except (KeyError, TypeError, ValueError):
                    pass

    html = styler.to_html(escape=False)
    st.markdown(
        f'<div style="max-height:{height}px; overflow:auto; border:1px solid var(--col-panel-border, rgba(255,255,255,.12)); border-radius:.75rem;">{html}</div>',
        unsafe_allow_html=True,
    )


# === baza danych ===
try:
    _combo_base = filtered.copy()
except (NameError, AttributeError, TypeError, ValueError):
    _combo_base = df.copy()

if _combo_base is None or _combo_base.empty:
    st.info("Brak danych do analizy kombinacji.")
else:
    try:
        _combo_base = ensure_combo_columns(_combo_base)
    except (KeyError, AttributeError, TypeError, ValueError):
        pass

    team_col = "team_name" if "team_name" in _combo_base.columns else ("team" if "team" in _combo_base.columns else None)
    player_col = "player_fullname" if "player_fullname" in _combo_base.columns else ("player" if "player" in _combo_base.columns else None)

    if team_col is None or "skill" not in _combo_base.columns or "effect" not in _combo_base.columns:
        st.warning("Brakuje kolumn (team/skill/effect) – nie mogę policzyć kombinacji.")
    else:
        # --- dane ataków ---
        data = _combo_base[_combo_base["skill"] == "A"].copy()

        # token: preferuj comb_token, fallback: wyciągnij z 'combination'
        if "comb_token" in data.columns:
            data["combo"] = data["comb_token"].astype(str)
        elif "combination" in data.columns:
            data["combo"] = data["combination"].astype(str).str.extract(r"^([A-Z]\d|[A-Z]{1,2})").fillna("")
        else:
            data["combo"] = ""

        # opis (opcjonalnie)
        if "comb_label" in data.columns:
            data["opis"] = data["comb_label"].astype(str)
        else:
            data["opis"] = data["combo"].astype(str)

        data = data[(data["combo"].notna()) & (data["combo"].astype(str).str.len() > 0)].copy()

        if data.empty:
            st.info("Brak ataków z rozpoznaną kombinacją w bieżących filtrach.")
        else:
            # --- kontrolki (kompakt) ---
            teams_all = sorted(data[team_col].dropna().unique().tolist())

            c0, c1, c2, c3 = st.columns([1.2, 1.2, 1.0, 1.0], gap="small")
            with c0:
                topN = st.slider("Top N kombinacji", 5, 30, 12, key="combo_topN")
            with c1:
                min_att = st.slider("Min prób (combo)", 1, int(max(1, data.shape[0])), 5, key="combo_min_att")
            with c2:
                metric = st.selectbox(
                    "Metryka",
                    ["success_pct", "eff_pct", "blocked_pct", "error_pct"],
                    index=0,
                    key="combo_metric",
                )
            with c3:
                quick_mode = st.toggle("Tryb trener (Top + reszta)", value=True, key="combo_quick")

            with st.expander("Legenda kolorów kombinacji", expanded=False):
                chips = [_combo_badge_html(t) for t in sorted(set(data["combo"].tolist()), key=lambda t: (t not in COMBO_COLORS, t))]
                st.markdown(
                    "<div style='display:flex; gap:.35rem; flex-wrap:wrap; padding:.25rem .25rem .5rem;'>" + "".join(chips) + "</div>",
                    unsafe_allow_html=True,
                )

            # filtr tokenów (domyślnie wszystkie)
            tokens_all = sorted(
                [t for t in data["combo"].dropna().astype(str).unique().tolist() if t],
                key=lambda t: (t not in COMBO_COLORS, t),
            )
            sel_tokens = st.multiselect("Filtr kombinacji", options=tokens_all, default=tokens_all, key="combo_tokens")
            data = data[data["combo"].isin(sel_tokens)].copy()

            if data.empty:
                st.info("Brak ataków dla wybranych kombinacji.")
            else:
                # ====== agregacja TEAM ======
                def _agg_team(df_in: pd.DataFrame) -> pd.DataFrame:
                    g = (
                        df_in.groupby([team_col, "combo", "opis"], observed=True)["effect"]
                        .agg(
                            attempts="size",
                            points=lambda s: (s == "#").sum(),
                            blocked=lambda s: (s == "/").sum(),
                            errors=lambda s: (s == "=").sum(),
                        )
                        .reset_index()
                        .rename(columns={team_col: "team"})
                    )
                    for c in ["attempts", "points", "blocked", "errors"]:
                        g[c] = pd.to_numeric(g[c], errors="coerce").fillna(0).astype(int)

                    g = g.query("attempts >= @min_att").copy()
                    g["success_pct"] = (g["points"] / g["attempts"] * 100).round(1)
                    g["blocked_pct"] = (g["blocked"] / g["attempts"] * 100).round(1)
                    g["error_pct"] = (g["errors"] / g["attempts"] * 100).round(1)
                    g["eff_pct"] = np.where(
                        g["attempts"] > 0,
                        (100.0 * (g["points"] - g["errors"] - g["blocked"]) / g["attempts"]).round(1),
                        np.nan,
                    )
                    return g

                agg_team = _agg_team(data)

                # jeżeli mamy 2+ teamy, pokaż porównanie w 3 kolumnach; inaczej pokaż jedną tabelę
                tab_cmp, tab_pl = st.tabs(["Porównanie zespołów", "Zawodnicy"])

                with tab_cmp:
                    if len(teams_all) < 2:
                        st.info("Do porównania potrzebne są dane dla co najmniej dwóch zespołów.")
                    else:
                        cs1, cs2 = st.columns(2)
                        with cs1:
                            _idxA = teams_all.index(ALURON_NAME) if ALURON_NAME in teams_all else 0
                            tA = st.selectbox("Zespół (A)", teams_all, index=_idxA, key="cmp_tA_compact")
                        with cs2:
                            tB = st.selectbox("Zespół (B)", [x for x in teams_all if x != tA], index=0, key="cmp_tB_compact")

                        left = agg_team[agg_team["team"] == tA].copy()
                        right = agg_team[agg_team["team"] == tB].copy()

                        # TopN selekcja: albo wg prób, albo wg |Δ| metryki
                        m = pd.merge(
                            left[["combo", "opis", "attempts", "points", "blocked", "errors", "success_pct", "eff_pct", "blocked_pct", "error_pct"]].rename(
                                columns={
                                    "attempts": "att_A",
                                    "points": "pts_A",
                                    "blocked": "blk_A",
                                    "errors": "err_A",
                                    "success_pct": "success_A",
                                    "eff_pct": "eff_A",
                                    "blocked_pct": "blocked_A",
                                    "error_pct": "error_A",
                                }
                            ),
                            right[["combo", "opis", "attempts", "points", "blocked", "errors", "success_pct", "eff_pct", "blocked_pct", "error_pct"]].rename(
                                columns={
                                    "attempts": "att_B",
                                    "points": "pts_B",
                                    "blocked": "blk_B",
                                    "errors": "err_B",
                                    "success_pct": "success_B",
                                    "eff_pct": "eff_B",
                                    "blocked_pct": "blocked_B",
                                    "error_pct": "error_B",
                                }
                            ),
                            on=["combo", "opis"],
                            how="outer",
                        ).fillna(0)

                        _metric_map = {
                            "success_pct": ("success_A", "success_B"),
                            "eff_pct": ("eff_A", "eff_B"),
                            "blocked_pct": ("blocked_A", "blocked_B"),
                            "error_pct": ("error_A", "error_B"),
                        }
                        a_col, b_col = _metric_map.get(metric, ("success_A", "success_B"))
                        m["Δ (A−B)"] = (pd.to_numeric(m[a_col], errors="coerce") - pd.to_numeric(m[b_col], errors="coerce")).round(1)
                        m["|Δ|"] = m["Δ (A−B)"].abs()

                        if quick_mode:
                            # Tryb trener: bierz TopN po sumie prób + wiersz "RESZTA"
                            m["att_sum"] = pd.to_numeric(m["att_A"], errors="coerce") + pd.to_numeric(m["att_B"], errors="coerce")
                            m = m.sort_values(["att_sum", "|Δ|"], ascending=[False, False])
                            keep = m.head(topN).copy()
                            rest = m.iloc[topN:].copy()
                            if not rest.empty:
                                rest_row = {
                                    "combo": "RESZTA",
                                    "opis": "",
                                    "att_A": int(rest["att_A"].sum()),
                                    "pts_A": int(rest["pts_A"].sum()),
                                    "blk_A": int(rest["blk_A"].sum()),
                                    "err_A": int(rest["err_A"].sum()),
                                    "att_B": int(rest["att_B"].sum()),
                                    "pts_B": int(rest["pts_B"].sum()),
                                    "blk_B": int(rest["blk_B"].sum()),
                                    "err_B": int(rest["err_B"].sum()),
                                }
                                keep = pd.concat([keep, pd.DataFrame([rest_row])], ignore_index=True)
                            view_cmp = keep
                        else:
                            view_cmp = m.sort_values(["|Δ|"], ascending=False).head(max(10, topN)).copy()

                        def _metric_from_counts(att_v, pts_v, blk_v, err_v, which: str) -> float:
                            att_n = _scalar_float(att_v, default=np.nan)
                            pts_n = _scalar_float(pts_v, default=np.nan)
                            blk_n = _scalar_float(blk_v, default=np.nan)
                            err_n = _scalar_float(err_v, default=np.nan)
                            if not np.isfinite(att_n) or att_n <= 0:
                                return np.nan
                            if which == "success_pct":
                                return round(100.0 * pts_n / att_n, 1)
                            if which == "eff_pct":
                                return round(100.0 * (pts_n - err_n - blk_n) / att_n, 1)
                            if which == "blocked_pct":
                                return round(100.0 * blk_n / att_n, 1)
                            if which == "error_pct":
                                return round(100.0 * err_n / att_n, 1)
                            return np.nan

                        # Uzupełnij metryki po agregacji "RESZTA" (żeby nie było NaN)
                        for _side in ["A", "B"]:
                            _att = f"att_{_side}"
                            _pts = f"pts_{_side}"
                            _blk = f"blk_{_side}"
                            _err = f"err_{_side}"
                            for _m_name, (_a_name, _b_name) in _metric_map.items():
                                _col = _a_name if _side == "A" else _b_name
                                if _col not in view_cmp.columns:
                                    view_cmp[_col] = np.nan
                                view_cmp[_col] = pd.to_numeric(view_cmp[_col], errors="coerce")
                                _calc = view_cmp.apply(
                                    lambda r: _metric_from_counts(
                                        r.get(_att),
                                        r.get(_pts),
                                        r.get(_blk),
                                        r.get(_err),
                                        _m_name,
                                    ),
                                    axis=1,
                                )
                                view_cmp[_col] = view_cmp[_col].where(
                                    view_cmp[_col].notna(), _calc
                                )

                        # Przelicz delta po ewentualnym uzupełnieniu
                        view_cmp["Δ (A−B)"] = (
                            pd.to_numeric(view_cmp[a_col], errors="coerce")
                            - pd.to_numeric(view_cmp[b_col], errors="coerce")
                        ).round(1)

                        def _fmt_pct(v) -> str:
                            vv = _scalar_float(v, default=np.nan)
                            return f"{vv:.1f}%" if np.isfinite(vv) else "—"

                        def _fmt_team_cell(v, att_v) -> str:
                            att_i = _scalar_int(att_v, default=0)
                            return (
                                f"{_fmt_pct(v)}"
                                f"<br><span style='opacity:.72; font-size:.76rem'>n={att_i}</span>"
                            )

                        def _fmt_delta(v) -> str:
                            vv = _scalar_float(v, default=np.nan)
                            if not np.isfinite(vv):
                                return "—"
                            col = "#16a34a" if vv > 0 else ("#dc2626" if vv < 0 else "#f59e0b")
                            return f"<span style='font-weight:800; color:{col}'>{vv:+.1f} p.p.</span>"

                        metric_labels = {
                            "success_pct": "Skut%",
                            "eff_pct": "Eff%",
                            "blocked_pct": "Blok%",
                            "error_pct": "Bł%",
                        }
                        if view_cmp.empty:
                            st.info("Brak kombinacji do porównania dla bieżących filtrów.")
                        else:
                            st.caption(
                                f"Metryka porównania: **{metric_labels.get(metric, metric)}**. "
                                "Wiersze: Kombinacje / Zespół A / Δ / Zespół B."
                            )

                            _cols = [f"K{i+1}" for i in range(len(view_cmp))]
                            _combo_row = []
                            _a_row = []
                            _d_row = []
                            _b_row = []
                            for _, rr in view_cmp.iterrows():
                                _tok = str(rr.get("combo") or "")
                                _combo_row.append(
                                    _combo_badge_html(_tok, rr.get("opis"))
                                    if _tok != "RESZTA"
                                    else "<b>RESZTA</b>"
                                )
                                _a_row.append(_fmt_team_cell(rr.get(a_col), rr.get("att_A")))
                                _d_row.append(_fmt_delta(rr.get("Δ (A−B)")))
                                _b_row.append(_fmt_team_cell(rr.get(b_col), rr.get("att_B")))

                            one_tbl = pd.DataFrame(
                                [
                                    ["Kombinacje"] + _combo_row,
                                    [tA] + _a_row,
                                    ["Δ (A−B)"] + _d_row,
                                    [tB] + _b_row,
                                ],
                                columns=["Wiersz"] + _cols,
                            )
                            _render_styled_html_table(one_tbl, height=320)

                with tab_pl:
                    if not player_col:
                        st.info("Brak kolumny z nazwą zawodnika – pominąłem tabelę po zawodnikach.")
                    else:
                        cpl1, cpl2, cpl3 = st.columns([1.2, 1.0, 1.0], gap="small")
                        with cpl1:
                            pick_team = st.selectbox("Zespół", teams_all, index=0, key="pl_team_pick")
                        with cpl2:
                            min_att_pl = st.slider("Min prób (zawodnik×combo)", 1, int(max(1, data.shape[0])), 3, key="pl_min_att")
                        with cpl3:
                            q = st.text_input("Szukaj zawodnika", value="", key="pl_search")

                        dpl = data[data[team_col] == pick_team].copy()
                        if q.strip():
                            dpl = dpl[dpl[player_col].astype(str).str.contains(q.strip(), case=False, na=False)]

                        agg_pl = (
                            dpl.groupby([team_col, player_col, "combo", "opis"], observed=True)["effect"]
                            .agg(
                                attempts="size",
                                points=lambda s: (s == "#").sum(),
                                blocked=lambda s: (s == "/").sum(),
                                errors=lambda s: (s == "=").sum(),
                            )
                            .reset_index()
                            .rename(columns={team_col: "team", player_col: "player"})
                        )
                        for c in ["attempts", "points", "blocked", "errors"]:
                            agg_pl[c] = pd.to_numeric(agg_pl[c], errors="coerce").fillna(0).astype(int)
                        agg_pl = agg_pl.query("attempts >= @min_att_pl").copy()
                        agg_pl["success_pct"] = (agg_pl["points"] / agg_pl["attempts"] * 100).round(1)
                        agg_pl["blocked_pct"] = (agg_pl["blocked"] / agg_pl["attempts"] * 100).round(1)
                        agg_pl["error_pct"] = (agg_pl["errors"] / agg_pl["attempts"] * 100).round(1)
                        agg_pl["eff_pct"] = np.where(
                            agg_pl["attempts"] > 0,
                            (100.0 * (agg_pl["points"] - agg_pl["errors"] - agg_pl["blocked"]) / agg_pl["attempts"]).round(1),
                            np.nan,
                        )

                        # TOP: najpierw po próbach, potem po skuteczności
                        agg_pl = agg_pl.sort_values(["attempts", "success_pct"], ascending=[False, False]).head(120)
                        agg_pl = _apply_combo_badges(agg_pl, col="combo", label_col="opis")

                        _render_styled_html_table(
                            agg_pl[[
                                "player",
                                "combo",
                                "attempts",
                                "points",
                                "blocked",
                                "errors",
                                "success_pct",
                                "eff_pct",
                                "blocked_pct",
                                "error_pct",
                            ]].rename(
                                columns={
                                    "player": "Zawodnik",
                                    "combo": "Komb",
                                    "attempts": "Próby",
                                    "points": "Pkt",
                                    "blocked": "Blok",
                                    "errors": "Bł",
                                    "success_pct": "Skut%",
                                    "eff_pct": "Eff%",
                                    "blocked_pct": "Blok%",
                                    "error_pct": "Bł%",
                                }
                            ),
                            int_cols=["Próby", "Pkt", "Blok", "Bł"],
                            percent_cols=["Skut%", "Eff%", "Blok%", "Bł%"],
                            gradient_map={"Skut%": "Greens", "Eff%": "Greens", "Blok%": "Oranges", "Bł%": "Reds"},
                            height=520,
                        )

    st.divider()
# ===============================
# Efektywność ataku wg pozycji – przyjmujący / środkowy / atakujący
# ===============================

st.subheader("Efektywność ataku wg pozycji – przyjmujący / środkowy / atakujący")

# Helpery roli przeniesione do `vasist_split.roles`.


# 1) Baza ataków z aktualnych setów
attacks_pos = df[(df["skill"] == "A") & (df["setNumber"].isin(set_filter))].copy()
if team_filter:
    attacks_pos = attacks_pos[attacks_pos["team_name"].isin(team_filter)]

if attacks_pos.empty:
    st.info("Brak ataków w bieżących filtrach.")
else:
    # 2) Wyprowadź role3 i odfiltruj tylko OH/MB/OPP
    attacks_pos = _ensure_role3(attacks_pos)
    wanted_positions = ROLE3_KEEP
    attacks_pos = attacks_pos[attacks_pos["role3"].isin(wanted_positions)]

    if attacks_pos.empty:
        st.info(
            "Nie udało się ustalić pozycji zawodników (brak kolumny w danych, w rosterze lub niejednoznaczne kombinacje)."
        )
    else:
        # 3) Agregacja wg (team, rola)
        agg = (
            attacks_pos.groupby(["team_name", "role3"], observed=True)["effect"]
            .agg(
                attempts="count",
                points=lambda s: (s == "#").sum(),
                blocked=lambda s: (s == "/").sum(),
                errors=lambda s: (s == "=").sum(),
            )
            .reset_index()
            .rename(columns={"team_name": "team", "role3": "pozycja"})
        )

        for c in ["attempts", "points", "blocked", "errors"]:
            agg[c] = pd.to_numeric(agg[c], errors="coerce").fillna(0).astype(int)

        agg["success_pct"] = (agg["points"] / agg["attempts"] * 100).round(1)
        agg["blocked_pct"] = (agg["blocked"] / agg["attempts"] * 100).round(1)
        agg["error_pct"] = (agg["errors"] / agg["attempts"] * 100).round(1)

        # Ładny porządek ról
        order = pd.CategoricalDtype(
            ["przyjmujący", "środkowy", "atakujący"], ordered=True
        )
        agg["pozycja"] = agg["pozycja"].astype(order)
        agg = agg.sort_values(
            ["team", "pozycja", "success_pct"], ascending=[True, True, False]
        )

        # 4) Prezentacja z kolorami
        try:
            show_compact_df(
                agg[
                    [
                        "team",
                        "pozycja",
                        "attempts",
                        "points",
                        "blocked",
                        "errors",
                        "success_pct",
                        "blocked_pct",
                        "error_pct",
                    ]
                ],
                int_cols=["attempts", "points", "blocked", "errors"],
                percent_cols=["success_pct", "blocked_pct", "error_pct"],
                height=320,
                gradient_map=gradient_theme(
                    green=["success_pct"],
                    orange=["blocked_pct"],
                    red=["error_pct"],
                ),
            )
        except NameError:
            st.dataframe(agg, width="stretch")
st.divider()
# ===== ATAK PO FREEBALLU (F) – kto atakuje pierwszy po F? =====

st.subheader("Atak po freeballu (F) – kto atakuje jako pierwszy?")

base = df[df["setNumber"].isin(set_filter)].copy()
# nie filtrujemy po team_name na wejściu, żeby nie uciąć drugiej drużyny w wymianie
base = base.sort_values(
    ["setNumber", "exchange_id", "play_in_exchange"], kind="mergesort"
)

rows_f = []
for (set_no, ex_id), g in base.groupby(["setNumber", "exchange_id"], observed=True):
    # wszystkie F w tej wymianie (może być kilka)
    f_events = g[g["skill"] == "F"]
    if f_events.empty:
        continue
    for _, frow in f_events.iterrows():
        later_attacks = g[
            (g["skill"] == "A") & (g["play_in_exchange"] > frow["play_in_exchange"])
        ]
        if later_attacks.empty:
            continue
        firstA = later_attacks.iloc[0]
        rows_f.append(
            {
                "set": set_no,
                "exchange_id": ex_id,
                "F_team": frow.get("team_name"),
                "F_player": frow.get("player_fullname"),
                "A_team": firstA.get("team_name"),
                "A_player": firstA.get("player_fullname"),
                "A_effect": firstA.get("effect"),
            }
        )

df_afterF = pd.DataFrame(rows_f)

if df_afterF.empty:
    st.info("Brak wymian z wolną piłką (F) zakończonych późniejszym atakiem.")
else:
    # opcjonalne zawężenie widoku do wybranej drużyny (jeśli jedna wybrana)
    focus_team = (
        team_filter[0]
        if (isinstance(team_filter, list) and len(team_filter) == 1)
        else None
    )
    view = df_afterF.copy()
    if focus_team:
        view = view[(view["F_team"] == focus_team) | (view["A_team"] == focus_team)]

    # relacja: czy atak po F wykonała ta sama drużyna, która posłała F (zwykle nie)
    view["relation"] = np.where(
        view["A_team"] == view["F_team"], "ten sam zespół", "przeciwnik"
    )

    # ================== AGREGACJE ==================
    # (A) Wg zespołu
    agg_team = (
        view.groupby("A_team", observed=True)["A_effect"]
        .agg(
            attempts="count",
            points=lambda s: (s == "#").sum(),
            blocked=lambda s: (s == "/").sum(),
            errors=lambda s: (s == "=").sum(),
        )
        .reset_index()
        .rename(columns={"A_team": "team"})
    )
    for c in ["attempts", "points", "blocked", "errors"]:
        agg_team[c] = _to_int_safe(agg_team[c])

    # tylko zespoły z próbami
    agg_team = agg_team.query("attempts > 0").copy()

    agg_team["success_pct"] = (agg_team["points"] / agg_team["attempts"] * 100).round(1)
    agg_team["blocked_pct"] = (agg_team["blocked"] / agg_team["attempts"] * 100).round(
        1
    )
    agg_team["error_pct"] = (agg_team["errors"] / agg_team["attempts"] * 100).round(1)
    agg_team = agg_team.sort_values(
        ["attempts", "success_pct"], ascending=[False, False]
    )

    # (B) Ranking zawodników
    topN = st.slider("TOP N zawodników (per zespół)", 3, 15, 5, key="top_afterF")
    agg_player = (
        view.groupby(["A_team", "A_player"], observed=True)["A_effect"]
        .agg(
            attempts="count",
            points=lambda s: (s == "#").sum(),
            blocked=lambda s: (s == "/").sum(),
            errors=lambda s: (s == "=").sum(),
        )
        .reset_index()
        .rename(columns={"A_team": "team", "A_player": "player"})
    )
    for c in ["attempts", "points", "blocked", "errors"]:
        agg_player[c] = _to_int_safe(agg_player[c])

    # tylko zawodnicy z próbami
    agg_player = agg_player.query("attempts > 0").copy()

    agg_player["success_pct"] = (
        agg_player["points"] / agg_player["attempts"] * 100
    ).round(1)
    agg_player = (
        agg_player.sort_values(
            ["team", "attempts", "success_pct"], ascending=[True, False, False]
        )
        .groupby("team", observed=True)
        .head(topN)
    )

    # ================== WSPÓLNA WYSOKOŚĆ TABEL ==================
    row_h, header_h = 34, 56
    rows_team = max(1, len(agg_team))
    rows_player = max(1, len(agg_player))
    common_h = max(160, header_h + row_h * max(rows_team, rows_player))

    # ================== RENDER (2 kolumny) ==================
    c1, c2 = st.columns(2)

    with c1:
        st.caption("Kto atakuje po F – wg zespołu (pierwszy atak po F)")
        show_compact_df(
            agg_team[
                [
                    "team",
                    "attempts",
                    "points",
                    "blocked",
                    "errors",
                    "success_pct",
                    "blocked_pct",
                    "error_pct",
                ]
            ],
            int_cols=["attempts", "points", "blocked", "errors"],
            percent_cols=["success_pct", "blocked_pct", "error_pct"],
            height=common_h,
            gradient_map=gradient_theme(
                green=["success_pct"], orange=["blocked_pct"], red=["error_pct"]
            ),
        )

    with c2:
        st.caption("Ranking zawodników – pierwszy atak po F")
        show_compact_df(
            agg_player[
                [
                    "team",
                    "player",
                    "attempts",
                    "points",
                    "blocked",
                    "errors",
                    "success_pct",
                ]
            ],
            int_cols=["attempts", "points", "blocked", "errors"],
            percent_cols=["success_pct"],
            height=common_h,
            gradient_map=gradient_theme(green=["success_pct"]),
        )

    # ================== PODSUMOWANIA W EXPANDERACH (bez zmian) ==================
    with st.expander("Kto częściej atakuje po F – ten sam zespół vs przeciwnik"):
        rel = view.groupby(["relation"], observed=True).size().reset_index(name="count")
        rel["pct"] = (rel["count"] / rel["count"].sum() * 100).round(1)
        show_compact_df(rel, height=160, percent_cols=["pct"], int_cols=["count"])

    with st.expander("Lista wymian: F → pierwszy atak (kto i z jakim efektem)"):
        show_cols = [
            "set",
            "exchange_id",
            "F_team",
            "F_player",
            "A_team",
            "A_player",
            "A_effect",
            "relation",
        ]
        show_compact_df(view[show_cols], height=320)

# ===== ZAGRYWKA – SERIE (1., 2., 3., 4+) =====

st.subheader("Zagrywka – serie zawodników: 1., 2., 3., 4+ z rzędu")

serves = plays_for_linking[plays_for_linking["skill"] == "S"].copy()
if serves.empty:
    st.info("Brak zagrywek w bieżących filtrach.")
else:
    # porządek jak przy momentum
    serves = serves.sort_values(["setNumber", "exchange_id"], kind="mergesort")

    # start nowej serii gdy zmienia się serwujący, drużyna albo set
    new_run = (
        (serves["player_fullname"].ne(serves["player_fullname"].shift(1)))
        | (serves["team"].ne(serves["team"].shift(1)))
        | (serves["setNumber"].ne(serves["setNumber"].shift(1)))
    )
    serves["run_id"] = new_run.cumsum()
    serves["serve_in_run"] = serves.groupby("run_id", observed=True).cumcount() + 1

    # grupujemy 4,5,6... jako "4+"
    serves["serve_step"] = serves["serve_in_run"].apply(
        lambda x: x if x in (1, 2, 3) else 4
    )
    step_labels = {1: "1.", 2: "2.", 3: "3.", 4: "4+"}

    # ===== wg drużyny =====
    agg_srv_team = (
        serves.groupby(["team_name", "serve_step"], observed=True)["effect"]
        .agg(
            attempts="count",
            aces=lambda s: (s == "#").sum(),
            errors=lambda s: (s == "=").sum(),
        )
        .reset_index()
    )
    for c in ["attempts", "aces", "errors"]:
        agg_srv_team[c] = (
            pd.to_numeric(agg_srv_team[c], errors="coerce")
            .fillna(0)
            .round(0)
            .astype("Int64")
        )

    agg_srv_team["ace_pct"] = (
        agg_srv_team["aces"] / agg_srv_team["attempts"] * 100
    ).round(1)
    agg_srv_team["err_pct"] = (
        agg_srv_team["errors"] / agg_srv_team["attempts"] * 100
    ).round(1)
    agg_srv_team["zagrywka_w_serii"] = agg_srv_team["serve_step"].map(step_labels)

    agg_srv_team = (
        agg_srv_team.drop(columns=["serve_step"])
        .sort_values(["team_name", "zagrywka_w_serii"])
        .reset_index(drop=True)
    )

    st.markdown("**Zagrywka wg drużyny (serie z rzędu)**")
    show_compact_df(
        agg_srv_team[
            [
                "team_name",
                "zagrywka_w_serii",
                "attempts",
                "aces",
                "errors",
                "ace_pct",
                "err_pct",
            ]
        ],
        int_cols=["attempts", "aces", "errors"],
        percent_cols=["ace_pct", "err_pct"],
        height=320,
        gradient_map=gradient_theme(
            green=["ace_pct"],  # im więcej asów tym „bardziej zielono”
            red=["err_pct"],  # im więcej błędów tym „bardziej czerwono”
        ),
    )

    # ===== wg zawodnika =====
    min_srv = st.slider(
        "Minimalna liczba zagrywek zawodnika", 1, int(serves.shape[0]), 3
    )
    agg_srv_player = (
        serves.groupby(["team_name", "player_fullname", "serve_step"], observed=True)[
            "effect"
        ]
        .agg(
            attempts="count",
            aces=lambda s: (s == "#").sum(),
            errors=lambda s: (s == "=").sum(),
        )
        .reset_index()
    )
    for c in ["attempts", "aces", "errors"]:
        agg_srv_player[c] = (
            pd.to_numeric(agg_srv_player[c], errors="coerce")
            .fillna(0)
            .round(0)
            .astype("Int64")
        )

    agg_srv_player["ace_pct"] = (
        agg_srv_player["aces"] / agg_srv_player["attempts"] * 100
    ).round(1)
    agg_srv_player["err_pct"] = (
        agg_srv_player["errors"] / agg_srv_player["attempts"] * 100
    ).round(1)

    if "serve_step" not in agg_srv_player.columns:
        agg_srv_player["serve_step"] = pd.Series(pd.NA, index=agg_srv_player.index)

    agg_srv_player["zagrywka_w_serii"] = (
        agg_srv_player["serve_step"].map(step_labels).fillna("—")
    )

    agg_srv_player = (
        agg_srv_player.drop(columns=["serve_step"])
        .query("attempts >= @min_srv", engine="python")
        .sort_values(["team_name", "player_fullname", "zagrywka_w_serii"])
        .reset_index(drop=True)
    )

    st.markdown("**Zagrywka wg zawodnika (serie z rzędu)**")
    show_compact_df(
        agg_srv_player[
            [
                "team_name",
                "player_fullname",
                "zagrywka_w_serii",
                "attempts",
                "aces",
                "errors",
                "ace_pct",
                "err_pct",
            ]
        ],
        int_cols=["attempts", "aces", "errors"],
        percent_cols=["ace_pct", "err_pct"],
        height=360,
        gradient_map=gradient_theme(green=["ace_pct"], red=["err_pct"]),
    )


def _attack_map_target_letter(ta: object, comb: object) -> str:
    return _attack_map_target_letter_impl(ta, comb)


def _attack_map_short_name(name: object) -> str:
    return _attack_map_short_name_impl(name)


if _module_enabled("attack_map"):
    st.divider()
    st.subheader("🗺️ Attack Map")

    attack_map_scope = df.copy() if isinstance(df, pd.DataFrame) else pd.DataFrame()
    if set_filter and "setNumber" in attack_map_scope.columns:
        attack_map_scope = attack_map_scope[
            attack_map_scope["setNumber"].isin(set_filter)
        ].copy()
    if team_filter and "team_name" in attack_map_scope.columns:
        attack_map_scope = attack_map_scope[
            attack_map_scope["team_name"].isin(team_filter)
        ].copy()

    if not _panel_data_ready(
        attack_map_scope,
        "Attack Map",
        required_cols=["skill", "team_name", "effect", "startZone", "endZone"],
        empty_msg="brak ataków w bieżącym zakresie.",
    ):
        attack_map_scope = pd.DataFrame()

    if not attack_map_scope.empty:
        attack_map_scope = mark_first_attack_after_reception(attack_map_scope.copy())
        attack_map_scope = attack_map_scope[
            attack_map_scope["skill"].astype(str).str.upper() == "A"
        ].copy()

        if attack_map_scope.empty:
            st.info("Brak ataków do narysowania mapy kierunków.")
        else:
            try:
                attack_map_scope = ensure_combo_columns(attack_map_scope.copy())
            except (KeyError, AttributeError, TypeError, ValueError):
                pass

            attack_map_scope["phase_bucket"] = np.where(
                attack_map_scope.get("first_attack_after_rx", False).fillna(False),
                _ATTACK_PHASE_K1_LABEL,
                _ATTACK_PHASE_K2_LABEL,
            )
            attack_map_scope["target_letter"] = attack_map_scope.apply(
                lambda r: _attack_map_target_letter(
                    r.get("targetAttacker"), r.get("combination")
                ),
                axis=1,
            )

            teams_attack_map = sorted(
                attack_map_scope["team_name"].dropna().astype(str).unique().tolist()
            )
            if not teams_attack_map:
                st.info("Brak drużyn do Attack Map.")
            else:
                default_team_am = (
                    team_filter[0]
                    if team_filter and team_filter[0] in teams_attack_map
                    else ALURON_NAME
                    if ALURON_NAME in teams_attack_map
                    else teams_attack_map[0]
                )

                am1, am2, am3, am4, am5 = st.columns(
                    [1.15, 0.95, 1.0, 0.85, 1.0], gap="small"
                )
                with am1:
                    team_pick_am = st.selectbox(
                        "Zespół",
                        teams_attack_map,
                        index=teams_attack_map.index(default_team_am),
                        key="attack_map_team_pick",
                    )
                players_am = sorted(
                    attack_map_scope.loc[
                        attack_map_scope["team_name"].astype(str) == str(team_pick_am),
                        "player_fullname",
                    ]
                    .dropna()
                    .astype(str)
                    .unique()
                    .tolist()
                )
                with am2:
                    player_pick_am = st.selectbox(
                        "Zawodnik",
                        ["(wszyscy)"] + players_am,
                        index=0,
                        key="attack_map_player_pick",
                    )
                with am3:
                    view_pick_am = st.selectbox(
                        "Widok",
                        _ATTACK_MAP_VIEW_MODES,
                        index=0,
                        key="attack_map_view_pick",
                    )
                with am4:
                    phase_pick_am = st.selectbox(
                        "Faza",
                        ["Wszystkie", _ATTACK_PHASE_K1_LABEL, _ATTACK_PHASE_K2_LABEL],
                        index=0,
                        key="attack_map_phase_pick",
                    )
                with am5:
                    effect_mode_am = st.selectbox(
                        "Efekt",
                        _ATTACK_MAP_EFFECT_MODES,
                        index=0,
                        key="attack_map_effect_mode",
                    )

                am6, am7, am8 = st.columns([1.2, 1.0, 0.8], gap="small")
                target_options_am = [
                    t
                    for t in _ATTACK_MAP_TARGET_ORDER
                    if t in attack_map_scope["target_letter"].astype(str).unique().tolist()
                ]
                with am6:
                    target_pick_am = st.multiselect(
                        "TargetAttacker",
                        options=target_options_am,
                        default=target_options_am,
                        key="attack_map_target_pick",
                    )
                with am7:
                    min_route_attempts = st.slider(
                        "Min prób kierunku",
                        1,
                        int(max(1, attack_map_scope.shape[0])),
                        2,
                        key="attack_map_min_attempts",
                    )
                with am8:
                    top_routes_am = st.slider(
                        "Top kierunki",
                        3,
                        20,
                        10,
                        key="attack_map_top_routes",
                    )

                scoped_am_base = attack_map_scope[
                    attack_map_scope["team_name"].astype(str) == str(team_pick_am)
                ].copy()
                if player_pick_am != "(wszyscy)":
                    scoped_am_base = scoped_am_base[
                        scoped_am_base["player_fullname"].astype(str)
                        == str(player_pick_am)
                    ].copy()
                if target_pick_am:
                    scoped_am_base = scoped_am_base[
                        scoped_am_base["target_letter"].astype(str).isin(target_pick_am)
                    ].copy()
                if effect_mode_am == "Tylko punkty (#)":
                    scoped_am_base = scoped_am_base[
                        scoped_am_base["effect"].astype(str) == "#"
                    ].copy()
                elif effect_mode_am == "Tylko błędy/bloki (=/)":
                    scoped_am_base = scoped_am_base[
                        scoped_am_base["effect"].astype(str).isin(["=", "/"])
                    ].copy()

                scoped_am_base["startZone"] = pd.to_numeric(
                    scoped_am_base.get("startZone"), errors="coerce"
                ).astype("Int64")
                scoped_am_base["endZone"] = pd.to_numeric(
                    scoped_am_base.get("endZone"), errors="coerce"
                ).astype("Int64")
                scoped_am_base = scoped_am_base[
                    scoped_am_base["startZone"].isin(list(range(1, 10)))
                    & scoped_am_base["endZone"].isin(list(range(1, 10)))
                ].copy()

                if scoped_am_base.empty:
                    st.info("Brak ataków dla wybranych filtrów mapy.")
                else:
                    scoped_am_base["comb_token"] = (
                        scoped_am_base.get(
                            "comb_token", pd.Series(pd.NA, index=scoped_am_base.index)
                        )
                        .astype(str)
                        .str.strip()
                    )
                    scoped_am_base.loc[
                        scoped_am_base["comb_token"].isin(["", "nan", "None", "<NA>"]),
                        "comb_token",
                    ] = "—"

                    def _subtitle_parts(phase_label: str | None = None) -> list[str]:
                        parts = [str(team_pick_am)]
                        if player_pick_am != "(wszyscy)":
                            parts.append(str(player_pick_am))
                        if phase_label and phase_label != "Wszystkie":
                            parts.append(str(phase_label))
                        if target_pick_am and len(target_pick_am) < len(target_options_am):
                            parts.append("Targets: " + "/".join(target_pick_am))
                        if effect_mode_am != "Wszystkie":
                            parts.append(effect_mode_am)
                        return parts

                    def _build_route_table(scope_df: pd.DataFrame, agg_df: pd.DataFrame) -> pd.DataFrame:
                        return _build_route_table_impl(
                            scope_df,
                            agg_df,
                            build_player_number_lookup_fn=_build_player_number_lookup,
                        )

                    def _build_endzone_table(scope_df: pd.DataFrame, agg_df: pd.DataFrame) -> pd.DataFrame:
                        return _build_endzone_table_impl(
                            scope_df,
                            agg_df,
                            build_player_number_lookup_fn=_build_player_number_lookup,
                        )

                    if view_pick_am == "AR vs Kontra":
                        cmp_left, cmp_right = st.columns(2, gap="large")
                        for _phase_label, _col in [
                            (_ATTACK_PHASE_K1_LABEL, cmp_left),
                            (_ATTACK_PHASE_K2_LABEL, cmp_right),
                        ]:
                            phase_scope = scoped_am_base[
                                scoped_am_base["phase_bucket"].astype(str)
                                == str(_phase_label)
                            ].copy()
                            with _col:
                                if phase_scope.empty:
                                    st.info(f"Brak ataków dla fazy {_phase_label}.")
                                    continue
                                agg_phase = _build_attack_map_agg(phase_scope)
                                agg_phase = agg_phase[
                                    pd.to_numeric(agg_phase["attempts"], errors="coerce")
                                    >= int(min_route_attempts)
                                ].copy()
                                agg_phase = agg_phase.head(int(top_routes_am)).copy()
                                if agg_phase.empty:
                                    st.info(
                                        f"Brak kierunków spełniających próg dla fazy {_phase_label}."
                                    )
                                    continue
                                top_phase = agg_phase.iloc[0]
                                top_end_phase = (
                                    _build_attack_endzone_agg(phase_scope).head(1)
                                )
                                _delta_top_end = None
                                if not top_end_phase.empty:
                                    _delta_top_end = (
                                        f"{float(top_end_phase.iloc[0]['share_pct']):.0f}% prób"
                                    )
                                cpa, cpb, cpc = st.columns(3)
                                cpa.metric("Próby", f"{int(phase_scope.shape[0])}")
                                cpb.metric(
                                    "Top route",
                                    f"{int(top_phase['startZone'])}→{int(top_phase['endZone'])}",
                                    delta=f"n={int(top_phase['attempts'])} • {float(top_phase['success_pct']):.0f}%",
                                )
                                cpc.metric(
                                    "Top endZone",
                                    f"z{int(top_end_phase.iloc[0]['endZone'])}" if not top_end_phase.empty else "—",
                                    delta=_delta_top_end,
                                )
                                fig_phase = _build_attack_map_figure(
                                    agg_phase,
                                    title=f"Kierunki ataku – {_phase_label}",
                                    subtitle=" • ".join(_subtitle_parts(_phase_label)),
                                )
                                _render_matplotlib_inline(fig_phase, height=700, max_width_px=460)
                                table_phase = _build_route_table(phase_scope, agg_phase)
                                show_compact_df(
                                    table_phase[
                                        [
                                            "Kierunek",
                                            "attempts",
                                            "points",
                                            "success_pct",
                                            "eff_pct",
                                            "Target",
                                            "Top atk.",
                                            "Top combo",
                                        ]
                                    ].rename(
                                        columns={
                                            "attempts": "Próby",
                                            "points": "Pkt",
                                            "success_pct": "Pkt%",
                                            "eff_pct": "Eff%",
                                        }
                                    ),
                                    int_cols=["Próby", "Pkt"],
                                    percent_cols=["Pkt%", "Eff%"],
                                    height=max(220, 58 + 36 * max(1, len(table_phase))),
                                    gradient_map=gradient_theme(
                                        green=["Pkt%", "Eff%"],
                                    ),
                                )
                        st.caption(
                            "Porównanie faz pokazuje dwa niezależne zbiory kierunków: AR vs Kontra."
                        )
                    else:
                        scoped_am = scoped_am_base.copy()
                        if phase_pick_am != "Wszystkie":
                            scoped_am = scoped_am[
                                scoped_am["phase_bucket"].astype(str)
                                == str(phase_pick_am)
                            ].copy()
                        if scoped_am.empty:
                            st.info("Brak ataków dla wybranej fazy mapy.")
                        elif view_pick_am == "Heat endZone":
                            end_agg_am = _build_attack_endzone_agg(scoped_am)
                            end_agg_am = end_agg_am[
                                pd.to_numeric(end_agg_am["attempts"], errors="coerce")
                                >= int(min_route_attempts)
                            ].copy()
                            end_agg_am = end_agg_am.head(int(top_routes_am)).copy()
                            if end_agg_am.empty:
                                st.info("Brak stref końcowych spełniających minimalną liczbę prób.")
                            else:
                                top_end = end_agg_am.iloc[0]
                                mk1, mk2, mk3, mk4 = st.columns(4)
                                mk1.metric("Próby", f"{int(scoped_am.shape[0])}")
                                mk2.metric("Strefy końcowe", f"{int(end_agg_am.shape[0])}")
                                mk3.metric(
                                    "Top endZone",
                                    f"z{int(top_end['endZone'])}",
                                    delta=f"n={int(top_end['attempts'])} • {float(top_end['success_pct']):.0f}%",
                                )
                                mk4.metric(
                                    "Udział top zone",
                                    f"{float(top_end['share_pct']):.0f}%",
                                )

                                fig_end = _build_attack_endzone_heat_figure(
                                    end_agg_am,
                                    title="Heat endZone",
                                    subtitle=" • ".join(_subtitle_parts(phase_pick_am)),
                                )
                                map_col, tbl_col = st.columns([1.05, 0.95], gap="large")
                                with map_col:
                                    _render_matplotlib_inline(fig_end, height=700, max_width_px=460)
                                    st.caption(
                                        "Wielkość koła = liczba prób • kolor = Pkt% • etykieta = strefa / n / %."
                                    )
                                with tbl_col:
                                    table_end = _build_endzone_table(scoped_am, end_agg_am)
                                    show_compact_df(
                                        table_end[
                                            [
                                                "Strefa końcowa",
                                                "attempts",
                                                "points",
                                                "blocked",
                                                "errors",
                                                "share_pct",
                                                "success_pct",
                                                "eff_pct",
                                                "Target",
                                                "Top atk.",
                                                "Top combo",
                                            ]
                                        ].rename(
                                            columns={
                                                "attempts": "Próby",
                                                "points": "Pkt",
                                                "blocked": "Blok",
                                                "errors": "Bł",
                                                "share_pct": "Udział%",
                                                "success_pct": "Pkt%",
                                                "eff_pct": "Eff%",
                                            }
                                        ),
                                        int_cols=["Próby", "Pkt", "Blok", "Bł"],
                                        percent_cols=["Udział%", "Pkt%", "Eff%"],
                                        height=max(220, 58 + 36 * max(1, len(table_end))),
                                        gradient_map=gradient_theme(
                                            green=["Pkt%", "Eff%"],
                                            orange=["Udział%", "Blok"],
                                            red=["Bł"],
                                        ),
                                    )
                        else:
                            agg_am = _build_attack_map_agg(scoped_am)
                            agg_am = agg_am[
                                pd.to_numeric(agg_am["attempts"], errors="coerce")
                                >= int(min_route_attempts)
                            ].copy()
                            agg_am = agg_am.head(int(top_routes_am)).copy()

                            if agg_am.empty:
                                st.info("Brak kierunków spełniających minimalną liczbę prób.")
                            else:
                                table_am = _build_route_table(scoped_am, agg_am)
                                end_counts_am = (
                                    scoped_am.groupby("endZone", observed=True)
                                    .size()
                                    .rename("n")
                                    .reset_index()
                                    .sort_values(["n", "endZone"], ascending=[False, True])
                                )
                                top_route_am = agg_am.iloc[0]
                                top_end_zone = (
                                    int(end_counts_am.iloc[0]["endZone"])
                                    if not end_counts_am.empty
                                    else None
                                )
                                top_end_share = (
                                    round(
                                        100.0
                                        * _scalar_float(end_counts_am.iloc[0]["n"], default=0.0)
                                        / max(float(scoped_am.shape[0]), 1.0),
                                        1,
                                    )
                                    if not end_counts_am.empty
                                    else 0.0
                                )

                                mk1, mk2, mk3, mk4 = st.columns(4)
                                mk1.metric("Próby", f"{int(scoped_am.shape[0])}")
                                mk2.metric("Kierunki", f"{int(agg_am.shape[0])}")
                                mk3.metric(
                                    "Top route",
                                    f"{int(top_route_am['startZone'])}→{int(top_route_am['endZone'])}",
                                    delta=f"n={int(top_route_am['attempts'])} • {float(top_route_am['success_pct']):.0f}%",
                                )
                                mk4.metric(
                                    "Top endZone",
                                    f"z{top_end_zone}" if top_end_zone is not None else "—",
                                    delta=f"{top_end_share:.0f}% prób" if top_end_zone is not None else None,
                                )

                                fig_am = _build_attack_map_figure(
                                    agg_am,
                                    title="Kierunki ataku",
                                    subtitle=" • ".join(_subtitle_parts(phase_pick_am)),
                                )

                                map_col, tbl_col = st.columns([1.05, 0.95], gap="large")
                                with map_col:
                                    _render_matplotlib_inline(fig_am, height=700, max_width_px=460)
                                    st.caption(
                                        "Perspektywa stała: zespół atakuje z górnej połowy na dolną. Kolor = Pkt%, grubość strzałki = liczba prób."
                                    )
                                with tbl_col:
                                    show_compact_df(
                                        table_am[
                                            [
                                                "Kierunek",
                                                "attempts",
                                                "points",
                                                "blocked",
                                                "errors",
                                                "success_pct",
                                                "eff_pct",
                                                "Target",
                                                "Top atk.",
                                                "Top combo",
                                            ]
                                        ].rename(
                                            columns={
                                                "attempts": "Próby",
                                                "points": "Pkt",
                                                "blocked": "Blok",
                                                "errors": "Bł",
                                                "success_pct": "Pkt%",
                                                "eff_pct": "Eff%",
                                            }
                                        ),
                                        int_cols=["Próby", "Pkt", "Blok", "Bł"],
                                        percent_cols=["Pkt%", "Eff%"],
                                        height=max(220, 58 + 36 * max(1, len(table_am))),
                                        gradient_map=gradient_theme(
                                            green=["Pkt%", "Eff%"],
                                            orange=["Blok"],
                                            red=["Bł"],
                                        ),
                                    )
                                    st.caption(
                                        "Tabela pokazuje tylko kierunki z mapy po aktywnych filtrach."
                                    )

if _module_enabled("rotations_momentum"):
    st.divider()

    # ===== ROTACJE + MOMENTUM =====
    st.subheader("Rotacje – Sideout% i Break Point%")

    # Dane z aktualnych setów
    if df_sets_only.empty:
        st.info("Brak danych w wybranych setach.")
    else:
        # Wymagana przynajmniej jedna drużyna (wybieramy pierwszą z filtra)
        if not team_filter:
            st.info("Wybierz w filtrze przynajmniej jedną drużynę.")
        else:
            team_display = team_filter[0]
            team_sym = team_symbol_from_name(df_sets_only, team_display)

            # Policz SO/BP per rotacja rozgrywającego
            so_stats, bp_stats = rotation_sideout_breakpoint(events_df, team_sym)

            # KPI karty
            so_attempts = int(so_stats["attempts"].sum()) if not so_stats.empty else 0
            so_wins = int(so_stats["wins"].sum()) if not so_stats.empty else 0
            so_pct = 100 * so_wins / so_attempts if so_attempts else 0.0

            bp_attempts = int(bp_stats["attempts"].sum()) if not bp_stats.empty else 0
            bp_wins = int(bp_stats["wins"].sum()) if not bp_stats.empty else 0
            bp_pct = 100 * bp_wins / bp_attempts if bp_attempts else 0.0

            c1, c2, c3 = st.columns(3)
            c1.metric("Sideout% (łącznie)", f"{so_pct:.1f}%", f"{so_wins}/{so_attempts}")
            c2.metric(
                "Break Point% (łącznie)", f"{bp_pct:.1f}%", f"{bp_wins}/{bp_attempts}"
            )
            c3.metric("Drużyna", team_display)

            # Zakładki
            tab_rot, tab_mom = st.tabs(["Rotacje (SO/BP)", "Momentum"])

            with tab_rot:
                preset = st.session_state.get("live_preset", "Rotacje (SO+BP)")

                def _render_so_table(df_in: pd.DataFrame):
                    d = df_in.copy()
                    d["SO %"] = (d["wins"] / d["attempts"] * 100).round(1).fillna(0)
                    d = d.rename(
                        columns={
                            "setterAt": "Strefa",
                            "attempts": "Próby",
                            "wins": "Wygrane",
                        }
                    )
                    show_compact_df(
                        d[["Strefa", "Próby", "Wygrane", "SO %"]],
                        int_cols=["Próby", "Wygrane"],
                        percent_cols=["SO %"],
                        height=280,
                        gradient_map=gradient_theme(green=["SO %"]),
                    )

                def _render_bp_table(df_in: pd.DataFrame):
                    d = df_in.copy()
                    d["BP %"] = (d["wins"] / d["attempts"] * 100).round(1).fillna(0)
                    d = d.rename(
                        columns={
                            "setterAt": "Strefa",
                            "attempts": "Próby",
                            "wins": "Wygrane",
                        }
                    )
                    show_compact_df(
                        d[["Strefa", "Próby", "Wygrane", "BP %"]],
                        int_cols=["Próby", "Wygrane"],
                        percent_cols=["BP %"],
                        height=280,
                        gradient_map=gradient_theme(green=["BP %"]),
                    )

                if preset == "Tylko SO":
                    st.subheader("SO wg pozycji rozgrywającego")
                    if not so_stats.empty:
                        _render_so_table(so_stats)
                    else:
                        st.info("Brak danych SO.")
                elif preset == "Tylko BP":
                    st.subheader("BP wg pozycji rozgrywającego")
                    if not bp_stats.empty:
                        _render_bp_table(bp_stats)
                    else:
                        st.info("Brak danych BP.")
                else:
                    col1, col2 = st.columns(2)
                    with col1:
                        st.subheader("SO wg pozycji rozgrywającego")
                        if not so_stats.empty:
                            _render_so_table(so_stats)
                        else:
                            st.info("Brak danych SO.")
                    with col2:
                        st.subheader("BP wg pozycji rozgrywającego")
                        if not bp_stats.empty:
                            _render_bp_table(bp_stats)
                        else:
                            st.info("Brak danych BP.")

            with tab_mom:
                # Minimalny placeholder, żeby nie psuć renderu (pełny momentum masz niżej w kodzie)
                st.caption(
                    "Momentum – przebieg setów (widok szczegółowy w dalszej części aplikacji)."
                )

_pp_teams = []
try:
    if isinstance(teams, list) and teams:
        _pp_teams = [str(t) for t in teams if str(t).strip()]
except (NameError, AttributeError, TypeError, ValueError):
    _pp_teams = []
if not _pp_teams:
    try:
        _pp_teams = sorted(filtered["team_name"].dropna().astype(str).unique().tolist())
    except (KeyError, AttributeError, TypeError, ValueError):
        _pp_teams = []

if _module_enabled("pressure_points"):
    render_pressure_points_panel(
        filtered,                 # albo df – ten sam DF co reszta live
        team_list=_pp_teams,      # lista nazw drużyn jak w app
        set_filter=set_filter,    # jeśli masz filtr setów
        threshold=20,
        window=2,
    )

_timeout_teams = []
try:
    if isinstance(_pp_teams, list) and _pp_teams:
        _timeout_teams = [str(t) for t in _pp_teams if str(t).strip()]
except (NameError, AttributeError, TypeError, ValueError):
    _timeout_teams = []
if not _timeout_teams:
    try:
        _timeout_teams = sorted(
            filtered["team_name"].dropna().astype(str).unique().tolist()
        )
    except (KeyError, AttributeError, TypeError, ValueError):
        _timeout_teams = []

if _module_enabled("timeout_assistant"):
    render_timeout_assistant(
        filtered,
        team_list=_timeout_teams,
        set_filter=set_filter,
        window_default=2,
    )

if _module_enabled("substitution_assistant"):
    render_substitution_assistant(
        filtered,
        team_list=_timeout_teams,
        set_filter=set_filter,
        window_default=2,
    )

# ================== MOMENTUM – przebieg setów (PRO) ==================
st.subheader("Momentum – przebieg setów")

_momentum_scope = (
    df_sets_only.copy()
    if "df_sets_only" in locals() and isinstance(df_sets_only, pd.DataFrame)
    else pd.DataFrame()
)
_momentum_events = (
    events_df.copy()
    if "events_df" in locals() and isinstance(events_df, pd.DataFrame)
    else pd.DataFrame()
)
_momentum_ready = _panel_data_ready(
    _momentum_scope,
    "Momentum – przebieg setów",
    required_cols=["setNumber", "team_name"],
    empty_msg="brak akcji punktowych po filtrach.",
)
if not _momentum_ready:
    _momentum_scope = pd.DataFrame(columns=["setNumber", "team_name"])
    _momentum_events = pd.DataFrame(columns=["setNumber", "exchange_id", "point"])
    st.caption("Momentum: brak danych do wizualizacji.")

# === Momentum Timeline PRO (kafelki + ikony + akcent runów) ===
# CSS dla timeline
st.markdown(
    """
<style>
.mom-wrapper { margin:.25rem 0 .5rem; }
.mom-legend { display:flex; gap:8px; align-items:center; margin:.15rem 0 .35rem; opacity:.9; }
.mom-leg-chip{display:inline-flex; gap:6px; align-items:center; padding:2px 8px; border-radius:9999px; background:#111; color:#fff; font-size:11px}
.mom-leg-chip .dot{width:10px; height:10px; border-radius:9999px; display:inline-block;}

.mom-bar { display:flex; flex-wrap:wrap; gap:4px; align-items:center; }
.mom-cell {
  width:22px; height:22px; border-radius:5px; display:flex; align-items:center; justify-content:center;
  color:#fff; font-size:13px; line-height:1; box-sizing:border-box;
  border: var(--bd,1px) solid rgba(0,0,0,.25); transform: scale(var(--sc,1));
  transition: transform .15s ease, box-shadow .15s ease;
}
.mom-cell:hover { transform: scale(calc(var(--sc,1) + .15)); box-shadow:0 0 6px rgba(0,0,0,.25); }

/* key moments: lead-change / clutch / big-run */
.mom-key { outline: 2px solid rgba(255,255,255,.92); outline-offset: 1px; box-shadow: 0 0 10px rgba(255,255,255,.18); }
.mom-key2 { outline: 2px solid rgba(0,0,0,.45); outline-offset: 1px; box-shadow: 0 0 10px rgba(0,0,0,.18); }
.mom-clutch { box-shadow: 0 0 0 2px rgba(253,230,138,.55) inset; }

/* kolory zespołów (domyślne) */
.mom-home { background:#22c55e; }
.mom-away { background:#ef4444; }

/* klasy run – rosnący kontur + subtelne powiększenie */
.run-1 { --bd:1.5px; --sc:1; }
.run-2 { --bd:2px;   --sc:1.06; }
.run-3 { --bd:3px;   --sc:1.12; }
.run-4 { --bd:4px;   --sc:1.20; } /* 4+ */
</style>
""",
    unsafe_allow_html=True,
)


# Ikonki zdarzeń punktowych (rozszerzone: błędy rywala)
def _last_play_for_exchange(set_no: int, ex_id) -> pd.DataFrame | None:
    """Return 1-row DF of the last play in the rally (overall), or None."""
    try:
        play = df[(df["setNumber"] == set_no) & (df["exchange_id"] == ex_id)]
        if isinstance(play, pd.DataFrame) and not play.empty:
            play = play.sort_values("play_in_exchange", kind="mergesort")
            return play.tail(1)
    except (KeyError, AttributeError, TypeError, ValueError):
        pass
    return None


def _momentum_key_moments(set_no: int, evs_set: pd.DataFrame, *, top: int = 8) -> pd.DataFrame:
    """Return a compact DF of key moments: lead changes, big runs, clutch runs."""
    if evs_set is None or evs_set.empty:
        return pd.DataFrame()

    evs = evs_set.sort_values("exchange_id").copy()
    evs["home_point"] = (evs["point"] == "*").astype(int)
    evs["away_point"] = (evs["point"] == "a").astype(int)
    evs["home_score"] = evs["home_point"].cumsum()
    evs["away_score"] = evs["away_point"].cumsum()
    evs["lead_diff"] = evs["home_score"] - evs["away_score"]
    evs["prev_diff"] = evs["lead_diff"].shift(1).fillna(0)

    # lead change: sign crosses 0
    evs["lead_change"] = (evs["lead_diff"] * evs["prev_diff"] < 0) | (
        (evs["prev_diff"] == 0) & (evs["lead_diff"] != 0)
    )

    # run length (already used in tiles, repeat here)
    grp = (evs["point"] != evs["point"].shift()).cumsum()
    evs["_run_id"] = grp
    evs["run_len"] = evs.groupby("_run_id", observed=True).cumcount() + 1

    rows = []
    for _, r in evs.iterrows():
        ex_id = r.get("exchange_id")
        scorer = r.get("point")
        hs = int(r.get("home_score", 0) or 0)
        as_ = int(r.get("away_score", 0) or 0)
        run = int(r.get("run_len", 1) or 1)

        last = _last_play_for_exchange(int(set_no), ex_id)
        skill = _cell0(last, "skill")
        effect = _cell0(last, "effect")
        play_phase = _cell0(last, "play_phase")
        last_team = _cell0(last, "team")

        reason = _point_reason_text(skill, effect, last_team, scorer, play_phase)

        clutch = _is_clutch_point(hs, as_)
        lead_change = bool(r.get("lead_change", False))
        big_run = run >= 3
        key = lead_change or (clutch and run >= 2) or run >= 4

        if not key:
            continue

        score_txt = f"{hs}–{as_}"
        who = "Home" if scorer == "*" else "Away"

        rows.append(
            {
                "set": int(set_no),
                "exchange_id": ex_id,
                "score": score_txt,
                "who": who,
                "run": run,
                "lead_change": lead_change,
                "clutch": clutch,
                "reason": reason,
                "skill": skill,
                "effect": effect,
            }
        )

    out = pd.DataFrame(rows)
    if out.empty:
        return out

    # sort: clutch first, then lead-change, then run
    out["_rank"] = (
        out["clutch"].astype(int) * 100
        + out["lead_change"].astype(int) * 50
        + out["run"].astype(int)
    )
    out = out.sort_values(["_rank", "run"], ascending=[False, False]).drop(columns=["_rank"])
    return out.head(int(top))


# Budowa HTML dla jednego seta (kafelki z akcentem runów + key moments + tooltip)
def _momentum_cells_for_set(set_no: int, evs_set: pd.DataFrame) -> str:
    if evs_set is None or evs_set.empty:
        return ""
    evs = evs_set.sort_values("exchange_id").copy()

    # Kto zdobył punkt ("*" – home, "a" – away)
    evs["home_point"] = (evs["point"] == "*").astype(int)
    evs["away_point"] = (evs["point"] == "a").astype(int)
    evs["home_score"] = evs["home_point"].cumsum()
    evs["away_score"] = evs["away_point"].cumsum()

    # Długość bieżącej serii dla aktualnie punktującej strony
    grp = (evs["point"] != evs["point"].shift()).cumsum()
    evs["_run_id"] = grp
    evs["run_len"] = evs.groupby("_run_id", observed=True).cumcount() + 1
    evs = evs.drop(columns=["_run_id"])

    cells = []
    for idx, r in evs.iterrows():
        ex_id = r.get("exchange_id")
        scorer = r.get("point")  # "*" lub "a"

        # bierz ostatni play w całej wymianie (to on mówi "dlaczego" był punkt)
        last = _last_play_for_exchange(int(set_no), ex_id)

        skill = _cell0(last, "skill")
        effect = _cell0(last, "effect")
        play_phase = _cell0(last, "play_phase")
        last_team = _cell0(last, "team")

        icon = _point_icon(skill, effect, play_phase)
        reason = _point_reason_text(skill, effect, last_team, scorer, play_phase)

        # styl wg drużyny
        cls_team = "mom-home" if scorer == "*" else "mom-away"
        # klasa run (4+ scalone do run-4)
        run = int(r.get("run_len", 1) or 1)
        run_cls = f"run-{run if run < 4 else 4}"
        # tytuł (tooltip)
        try:
            hs = int(r.get("home_score", 0) or 0)
            as_ = int(r.get("away_score", 0) or 0)
            clutch = _is_clutch_point(hs, as_)
            title_txt = f"Set {set_no} • {hs}–{as_} • run:{run} • {reason}" + (" • KOŃCÓWKA" if clutch else "")
        except (TypeError, ValueError):
            title_txt = f"Set {set_no}"
        # key moment: lead change / clutch / big run
        try:
            clutch = _is_clutch_point(hs, as_)
        except (TypeError, ValueError):
            clutch = False
        lead_change = False
        try:
            # lead change if the score diff crosses 0 at this point
            prev = int(evs.loc[evs.index == idx, "home_score"].shift(1).fillna(0).iloc[0] - evs.loc[evs.index == idx, "away_score"].shift(1).fillna(0).iloc[0])
        except (KeyError, IndexError, TypeError, ValueError):
            prev = None
        try:
            # if at this point lead is not equal and previous point was tie, mark as key-ish
            lead_change = (hs == as_) is False and (abs(hs - as_) == 1)
        except (TypeError, ValueError):
            pass

        key_cls = "mom-key" if (run >= 4 or (clutch and run >= 2) or lead_change) else ""
        clutch_cls = "mom-clutch" if clutch else ""

        cells.append(
            f"<div class='mom-cell {cls_team} {run_cls} {key_cls} {clutch_cls}' title='{title_txt}'>{icon}</div>"
        )
    return "".join(cells)


def _prepare_momentum_set_view(evs_set: pd.DataFrame) -> pd.DataFrame:
    if evs_set is None or evs_set.empty:
        return pd.DataFrame()
    evs_plot = evs_set.sort_values("exchange_id").copy()
    evs_plot["home_point"] = (evs_plot["point"] == "*").astype(int)
    evs_plot["away_point"] = (evs_plot["point"] == "a").astype(int)
    evs_plot["home_score"] = evs_plot["home_point"].cumsum()
    evs_plot["away_score"] = evs_plot["away_point"].cumsum()
    evs_plot["lead_diff"] = evs_plot["home_score"] - evs_plot["away_score"]
    evs_plot["akcja"] = np.arange(1, len(evs_plot) + 1)

    grp = (evs_plot["point"] != evs_plot["point"].shift()).cumsum()
    evs_plot["_run_id"] = grp
    evs_plot["run_size"] = (
        evs_plot.groupby("_run_id", observed=True)["point"].transform("size").fillna(1).astype(int)
    )

    prev = evs_plot["lead_diff"].shift(1).fillna(0)
    evs_plot["lead_change"] = ((evs_plot["lead_diff"] * prev) < 0) | (
        (prev == 0) & (evs_plot["lead_diff"] != 0)
    )
    return evs_plot


def _momentum_runs_df(evs_plot: pd.DataFrame, home_nm: str, away_nm: str) -> pd.DataFrame:
    if evs_plot is None or evs_plot.empty or "_run_id" not in evs_plot.columns:
        return pd.DataFrame(columns=["x0", "x1", "y0", "y1", "team", "run_size"])
    runs = (
        evs_plot.groupby("_run_id", observed=True)
        .agg(
            start=("akcja", "min"),
            end=("akcja", "max"),
            run_size=("run_size", "max"),
            point=("point", "first"),
        )
        .reset_index(drop=True)
    )
    runs = runs[pd.to_numeric(runs["run_size"], errors="coerce").fillna(0) >= 2].copy()
    if runs.empty:
        return runs

    max_abs_raw = pd.to_numeric(evs_plot["lead_diff"], errors="coerce").abs().max()
    max_abs = int(max_abs_raw) if pd.notna(max_abs_raw) else 0
    y_span = max(3, max_abs + 1)
    runs["x0"] = pd.to_numeric(runs["start"], errors="coerce") - 0.5
    runs["x1"] = pd.to_numeric(runs["end"], errors="coerce") + 0.5
    runs["y0"] = -float(y_span)
    runs["y1"] = float(y_span)
    runs["team"] = np.where(runs["point"] == "*", str(home_nm), str(away_nm))
    return runs


def _momentum_coach_plus_swings(
    evs_plot: pd.DataFrame,
    home_nm: str,
    away_nm: str,
    *,
    min_run: int = 3,
) -> pd.DataFrame:
    """Coach+ events: end-of-run points with run>=min_run in clutch (20+)."""
    if evs_plot is None or evs_plot.empty:
        return pd.DataFrame()
    d = evs_plot.copy()
    if "_run_id" not in d.columns or "run_size" not in d.columns:
        return pd.DataFrame()

    d["run_end"] = (d["_run_id"] != d["_run_id"].shift(-1)).fillna(True)
    d["clutch"] = (pd.to_numeric(d["home_score"], errors="coerce").fillna(0) >= 20) | (
        pd.to_numeric(d["away_score"], errors="coerce").fillna(0) >= 20
    )

    swings = d[
        d["run_end"].astype(bool)
        & d["clutch"].astype(bool)
        & (pd.to_numeric(d["run_size"], errors="coerce").fillna(0) >= int(min_run))
    ].copy()
    if swings.empty:
        return swings

    swings["punktuje"] = np.where(swings["point"] == "*", str(home_nm), str(away_nm))
    swings["score_txt"] = swings["home_score"].astype(int).astype(str) + "–" + swings["away_score"].astype(int).astype(str)
    swings["swing_txt"] = "S" + swings["run_size"].astype(int).astype(str)
    return swings[
        ["akcja", "lead_diff", "punktuje", "score_txt", "run_size", "swing_txt"]
    ].copy()


def _render_momentum_coach_chart(
    evs_plot: pd.DataFrame,
    runs_df: pd.DataFrame,
    home_nm: str,
    away_nm: str,
    *,
    coach_plus: bool = False,
    swings_df: pd.DataFrame | None = None,
) -> None:
    if evs_plot is None or evs_plot.empty:
        st.info("Brak danych do wykresu momentum.")
        return

    evs_vis = evs_plot.copy()
    evs_vis["punktuje"] = np.where(evs_vis["point"] == "*", str(home_nm), str(away_nm))
    evs_vis["score_txt"] = evs_vis["home_score"].astype(str) + "–" + evs_vis["away_score"].astype(str)

    max_abs_raw = pd.to_numeric(evs_vis["lead_diff"], errors="coerce").abs().max()
    max_abs = int(max_abs_raw) if pd.notna(max_abs_raw) else 0
    y_span = max(3, max_abs + 1)

    base = alt.Chart(evs_vis)
    zero = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color="#94a3b8", strokeDash=[4, 4]).encode(y="y:Q")

    line = (
        base.mark_line(color="#0f172a", strokeWidth=2.5)
        .encode(
            x=alt.X("akcja:Q", title="Akcja"),
            y=alt.Y(
                "lead_diff:Q",
                title="Różnica punktów (Home - Away)",
                scale=alt.Scale(domain=[-y_span, y_span]),
            ),
            tooltip=[
                alt.Tooltip("akcja:Q", title="Akcja"),
                alt.Tooltip("punktuje:N", title="Punkt"),
                alt.Tooltip("score_txt:N", title="Wynik"),
                alt.Tooltip("lead_diff:Q", title="Diff H-A"),
                alt.Tooltip("run_size:Q", title="Run"),
            ],
        )
    )

    layers = []
    if runs_df is not None and not runs_df.empty:
        run_rect = (
            alt.Chart(runs_df)
            .mark_rect()
            .encode(
                x=alt.X("x0:Q", title="Akcja"),
                x2="x1:Q",
                y=alt.Y("y0:Q", title="Różnica punktów (Home - Away)"),
                y2="y1:Q",
                color=alt.Color(
                    "team:N",
                    scale=alt.Scale(domain=[str(home_nm), str(away_nm)], range=["#22c55e", "#ef4444"]),
                    legend=None,
                ),
                opacity=alt.Opacity(
                    "run_size:Q",
                    scale=alt.Scale(domain=[2, 4], range=[0.10, 0.28]),
                    legend=None,
                ),
                tooltip=[
                    alt.Tooltip("team:N", title="Seria"),
                    alt.Tooltip("run_size:Q", title="Długość runu"),
                    alt.Tooltip("start:Q", title="Start"),
                    alt.Tooltip("end:Q", title="Koniec"),
                ],
            )
        )
        layers.append(run_rect)

    layers.extend([zero, line])

    lead_pts = evs_vis[evs_vis["lead_change"] == True].copy()
    if not lead_pts.empty:
        lead_marks = (
            alt.Chart(lead_pts)
            .mark_point(shape="diamond", size=85, color="#f59e0b", filled=True)
            .encode(
                x=alt.X("akcja:Q", title="Akcja"),
                y=alt.Y("lead_diff:Q", title="Różnica punktów (Home - Away)"),
                tooltip=[
                    alt.Tooltip("akcja:Q", title="Akcja"),
                    alt.Tooltip("score_txt:N", title="Wynik"),
                    alt.Tooltip("punktuje:N", title="Punkt"),
                ],
            )
        )
        layers.append(lead_marks)

    if coach_plus and swings_df is not None and not swings_df.empty:
        plus_marks = (
            alt.Chart(swings_df)
            .mark_point(shape="triangle-up", size=160, color="#7c3aed", filled=True, opacity=0.95)
            .encode(
                x=alt.X("akcja:Q", title="Akcja"),
                y=alt.Y("lead_diff:Q", title="Różnica punktów (Home - Away)"),
                tooltip=[
                    alt.Tooltip("akcja:Q", title="Akcja"),
                    alt.Tooltip("punktuje:N", title="Punktuje"),
                    alt.Tooltip("score_txt:N", title="Wynik"),
                    alt.Tooltip("run_size:Q", title="Swing run"),
                ],
            )
        )
        plus_text = (
            alt.Chart(swings_df)
            .mark_text(dy=-11, color="#7c3aed", fontSize=10, fontWeight="bold")
            .encode(
                x=alt.X("akcja:Q", title="Akcja"),
                y=alt.Y("lead_diff:Q", title="Różnica punktów (Home - Away)"),
                text="swing_txt:N",
            )
        )
        layers.extend([plus_marks, plus_text])

    chart = (
        alt.layer(*layers)
        .resolve_scale(y="shared")
        .properties(height=250)
        .configure_axis(grid=True, gridOpacity=0.18)
    )
    st.altair_chart(chart, width="stretch")


# Mini legenda (home/away + akcent runów)
home_name, away_name = "Home", "Away"
try:
    team_names = _momentum_scope["team_name"].dropna().unique().tolist()
    home_name = (
        team_filter[0]
        if (team_filter and team_filter[0] in team_names)
        else (team_names[0] if team_names else "Home")
    )
    away_name = next((t for t in team_names if t != home_name), "Away")
    st.markdown(
        f"<div class='mom-legend'>"
        f"<span class='mom-leg-chip'><span class='dot' style='background:#22c55e'></span>{home_name}</span>"
        f"<span class='mom-leg-chip'><span class='dot' style='background:#ef4444'></span>{away_name}</span>"
        f"<span class='mom-leg-chip'>Kontur rośnie = dłuższy run</span>"
        f"<span class='mom-leg-chip'>▲ Coach+ = swing 3+ (20+)</span>"
        f"</div>",
        unsafe_allow_html=True,
    )
except (AttributeError, TypeError, ValueError, RuntimeError):
    pass

mom_chart_mode = st.radio(
    "Tryb wykresu momentum",
    ["Coach+", "Coach", "Classic"],
    index=0,
    horizontal=True,
    key="momentum_chart_mode",
)

# Render momentum per set: pasek kafelków + (opcjonalnie) wykres linii
for s in sorted(_momentum_scope["setNumber"].dropna().unique().tolist()):
    evs_set = (
        _momentum_events[_momentum_events["setNumber"] == s].copy()
        if "_momentum_events" in locals()
        else pd.DataFrame()
    )
    if evs_set.empty:
        continue
    evs_plot = _prepare_momentum_set_view(evs_set)
    if evs_plot.empty:
        continue

    st.caption(f"Momentum seta {s}")
    html_bar = _momentum_cells_for_set(int(s), evs_set)
    st.markdown(
        f"<div class='mom-wrapper'><div class='mom-bar'>{html_bar}</div></div>",
        unsafe_allow_html=True,
    )

    # --- Key moments: lead change / big runs / clutch ---
    km = _momentum_key_moments(int(s), evs_set, top=10)
    if not km.empty:
        with st.expander("🔎 Kluczowe momenty seta (dlaczego swing?)", expanded=False):
            view_km = km.copy()

            # czytelne nazwy
            view_km["kto"] = view_km["who"].map({"Home": home_name, "Away": away_name}).fillna(view_km["who"])

            # flaga: lead change / końcówka (pandas Series, żeby działało .str)
            _f1 = pd.Series(
                np.where(view_km["lead_change"], "Lead change", ""),
                index=view_km.index,
                dtype="object",
            )
            _f2 = pd.Series(
                np.where(view_km["clutch"], " • Końcówka", ""),
                index=view_km.index,
                dtype="object",
            )
            view_km["flag"] = (_f1.fillna("") + _f2.fillna("")).astype(str).str.strip(" •")

            # widok tabeli (jeden raz) – używany też do drill-down
            view_disp = view_km[["score", "kto", "run", "reason", "flag", "exchange_id"]].rename(
                columns={
                    "score": "Wynik",
                    "kto": "Punktuje",
                    "run": "Run",
                    "reason": "Dlaczego",
                    "flag": "Flag",
                    "exchange_id": "Rally",
                }
            )

            show_compact_df(
                view_disp,
                height=260,
                int_cols=["Run"],
            )

            # drill-down: wybór wymiany
            try:
                choices = (
                    view_disp.assign(
                        lbl=lambda d: d.apply(
                            lambda r: f"{r['Wynik']} | {r['Punktuje']} | run {r['Run']} | {r['Dlaczego']} | rally {r['Rally']}",
                            axis=1,
                        )
                    )
                    [["lbl", "Rally"]]
                    .drop_duplicates()
                )

                sel = st.selectbox(
                    "Podejrzyj wymianę",
                    choices["lbl"].tolist(),
                    key=f"mom_km_sel_{int(s)}",
                )
                ex_pick = choices.set_index("lbl").loc[sel, "Rally"]
                rally = df[(df["setNumber"] == int(s)) & (df["exchange_id"] == ex_pick)].sort_values(
                    "play_in_exchange", kind="mergesort"
                )
                st.caption("Sekwencja w wymianie (ostatnie zagranie = 'dlaczego punkt')")
                cols_show = [
                    c
                    for c in [
                        "play_in_exchange",
                        "team_name",
                        "player_fullname",
                        "skill",
                        "effect",
                        "comb_token",
                        "comb_label",
                    ]
                    if c in rally.columns
                ]
                st.dataframe(rally[cols_show], width="stretch", height=260)
            except (KeyError, IndexError, TypeError, ValueError, AttributeError) as e:
                _dbg_exception(e, f"Momentum: drill-down kluczowe momenty set {int(s)}")

    # KPI momentum na set (szybki odczyt sztabu)
    max_run_home_raw = pd.to_numeric(
        evs_plot.loc[evs_plot["point"] == "*", "run_size"],
        errors="coerce",
    ).max()
    max_run_away_raw = pd.to_numeric(
        evs_plot.loc[evs_plot["point"] == "a", "run_size"],
        errors="coerce",
    ).max()
    max_run_home = int(max_run_home_raw) if pd.notna(max_run_home_raw) else 0
    max_run_away = int(max_run_away_raw) if pd.notna(max_run_away_raw) else 0
    lead_changes = int(pd.Series(evs_plot["lead_change"]).fillna(False).astype(bool).sum())

    if max_run_home >= max_run_away:
        drought_len = max_run_home
        drought_team = away_name
    else:
        drought_len = max_run_away
        drought_team = home_name

    c_kpi1, c_kpi2, c_kpi3, c_kpi4 = st.columns(4)
    c_kpi1.metric(f"Max run {home_name}", f"{max_run_home}")
    c_kpi2.metric(f"Max run {away_name}", f"{max_run_away}")
    c_kpi3.metric("Lead changes", f"{lead_changes}")
    c_kpi4.metric("Najdłuższy przestój", f"{drought_len} pkt ({drought_team})")

    if mom_chart_mode in {"Coach", "Coach+"}:
        runs_df = _momentum_runs_df(evs_plot, home_name, away_name)
        swings_df = (
            _momentum_coach_plus_swings(evs_plot, home_name, away_name, min_run=3)
            if mom_chart_mode == "Coach+"
            else pd.DataFrame()
        )
        _render_momentum_coach_chart(
            evs_plot,
            runs_df,
            home_name,
            away_name,
            coach_plus=(mom_chart_mode == "Coach+"),
            swings_df=swings_df,
        )
        if mom_chart_mode == "Coach+":
            swing_n = int(len(swings_df))
            if swing_n > 0:
                top_sw = swings_df.sort_values(["run_size", "akcja"], ascending=[False, True]).head(3)
                top_txt = ", ".join(
                    [
                        f"{int(r.get('akcja', 0))}: {r.get('score_txt', '')} ({int(r.get('run_size', 0))} pkt)"
                        for _, r in top_sw.iterrows()
                    ]
                )
                st.caption(f"Coach+ • swingi 3+ w końcówce: {swing_n}. Kluczowe: {top_txt}")
            else:
                st.caption("Coach+ • brak swingów 3+ w końcówce tego seta.")
    else:
        st.line_chart(evs_plot.set_index("akcja")[["home_score", "away_score"]])

st.caption("Autor: 'Makaron'.")

# ================== DŁUGIE WYMIANY – timeline po setach ==================

st.subheader("Długie wymiany – sekwencja ataków (SO, K1, K2, …)")

# --- KOLORY KOMBINACJI (możesz dowolnie zmienić) ---
COMBO_COLOR_MAP = {
    "X5": "#22c55e",  # Quick pos.4 – zielony
    "V5": "#f59e0b",  # High pos.4 – pomarańcz
    "X6": "#10b981",  # Quick pos.2 – zielony/morski
    "V6": "#f97316",  # High pos.2 – pomarańcz/coral
    "X8": "#06b6d4",  # Quick pos.1 – cyjan
    "V8": "#0ea5e9",  # High pos.1 – niebieski
    "X1": "#84cc16",  # Middle quick
    "X2": "#a3e635",  # Middle back
    "XC": "#8b5cf6",  # Haczyk – fiolet
    "X7": "#d946ef",  # Suw – fiolet/róż
    "XP": "#3b82f6",  # Pipe front – niebieski
    "VB": "#ef4444",  # High pipe back – czerwony
    "VP": "#f43f5e",  # High pipe front – róż/czerwony
    "XB": "#ef4444",  # Pipe back – czerwony
    "PP": "#9ca3af",  # Setter tip – szary
    "PR": "#eab308",  # Attack on opponent freeball – żółty
    "P2": "#a855f7",  # Second hit – fiolet
}

# --- CSS dla „badge” + drobne dopieszczenie tabeli długich wymian ---
st.markdown(
    """
<style>
.combo-badge{
  display:inline-block; padding:2px 8px; border-radius:9999px;
  background:var(--cbg,#e5e7eb); color:#fff; font-weight:700;
  font-size:11px; line-height:1.25; margin-left:6px;
}
.combo-badge.small{ padding:1px 6px; font-size:10px; }
.combo-legend{ display:flex; flex-wrap:wrap; gap:6px; margin:.35rem 0 .75rem; }
.combo-legend .combo-badge{ margin:0; }
.long-rallies-wrapper table { width:100%; border-collapse: collapse; table-layout: fixed; font-size:13px; }
.long-rallies-wrapper thead th { position: sticky; top: 0; background:#f6f6f6; z-index:1; }
.long-rallies-wrapper th, .long-rallies-wrapper td {
  border: 1px solid #e6e6e6; padding: 6px 8px; vertical-align: top;
  white-space: normal !important; overflow-wrap: anywhere !important; word-break: break-word;
}
.long-rallies-wrapper td.seq { line-height: 1.28; }
.long-rallies-wrapper .small { width: 70px; }
.long-rallies-wrapper .med { width: 90px; }
.long-rallies-wrapper .wide { width: 180px; }
.set-title { margin: .25rem 0 .35rem; font-weight: 700; }
</style>
""",
    unsafe_allow_html=True,
)


def _combo_badge_html(token: str, label: str | None = None, small=False) -> str:
    """Zwraca HTML badge dla kombinacji (z kolorem)."""
    if not isinstance(token, str) or not token:
        return ""
    color = COMBO_COLOR_MAP.get(token, "#6b7280")  # fallback: szary
    title = html_escape(label or token)
    size_cls = " small" if small else ""
    safe_token = html_escape(token)
    return (
        f"<span class='combo-badge{size_cls}' style='--cbg:{color}' "
        f"title='{title}'>{safe_token}</span>"
    )

# --- parametry UI
min_attacks = st.slider("Pokaż wymiany z co najmniej tyloma atakami", 3, 10, 4)
focus_team = (
    team_filter[0]
    if (isinstance(team_filter, list) and len(team_filter) == 1)
    else None
)

# --- baza i porządek (UWAGA: nie sortujemy exchange_id alfabetycznie – trzymamy kolejność wystąpień)
rallies = df[df["setNumber"].isin(set_filter)].copy()
rallies = rallies.sort_values(
    ["setNumber", "exchange_id", "play_in_exchange"], kind="mergesort"
)  # stabilny sort


def rally_summary(group: pd.DataFrame, set_key=None, ex_key=None):
    """Podsumowanie wymiany z kolorową kombinacją przy każdym ataku."""
    plays = group  # już posortowane

    # pierwszy R (przyjęcie) – jeśli brak, bierzemy wszystkie ataki
    rec = plays[plays["skill"] == "R"].head(1)
    rec_idx = rec["play_in_exchange"].iloc[0] if not rec.empty else None

    attacks = plays[plays["skill"] == "A"].copy()
    if rec_idx is not None:
        attacks = attacks[attacks["play_in_exchange"] > rec_idx]
    if attacks.empty:
        return None

    # etykiety: pierwszy atak po R = SO, kolejne K1, K2...
    seq_labels = ["SO"] + [f"K{i}" for i in range(1, len(attacks))]
    items_html = []
    used_tokens = set()
    meta = []  # tu zbierzemy informacje o każdym ataku

    for lab, (_, a) in zip(seq_labels, attacks.iterrows()):
        team = str(a.get("team_name", "?"))
        player = str(a.get("player_fullname", "?"))
        eff = str(a.get("effect", ""))

        # Spróbuj wziąć gotowe 'comb_token'/'comb_label'; w razie braku z kolumny 'combination'
        comb_token = a.get("comb_token")
        comb_label = a.get("comb_label")
        if not comb_token:
            comb_raw = a.get("combination")
            if isinstance(comb_raw, str) and " - " in comb_raw:
                comb_token, comb_label = comb_raw.split(" - ", 1)
            elif isinstance(comb_raw, str):
                comb_token, comb_label = comb_raw, comb_raw

        comb_token = str(comb_token) if comb_token else ""
        comb_label = str(comb_label) if comb_label else ""

        # zapisz meta-info tego ataku
        meta.append(
            {
                "lab": lab,  # SO / K1 / K2 ...
                "team": team,
                "player": player,
                "token": comb_token,
                "eff": eff,
            }
        )

        # badge HTML (albo puste jeśli brak)
        badge = _combo_badge_html(comb_token, comb_label) if comb_token else ""
        if comb_token:
            used_tokens.add(comb_token)

        part = f"{html_escape(lab)}: {html_escape(team)} — {html_escape(player)} ({html_escape(eff)}) {badge}"
        items_html.append(part)
        # --- wykrywanie powtórek do tego samego zawodnika / kombinacji ---
    pattern_flags = []

    def _same_player_combo(a, b):
        return (
            a["team"] == b["team"]
            and a["player"] == b["player"]
            and a["token"] == b["token"]
        )

    if len(meta) >= 2:
        a0, a1 = meta[0], meta[1]  # SO, K1
        if _same_player_combo(a0, a1):
            pattern_flags.append(f"SO→K1: {a0['player']} {a0['token']} ({a0['team']})")

    if len(meta) >= 3:
        a1, a2 = meta[1], meta[2]  # K1, K2
        if _same_player_combo(a1, a2):
            pattern_flags.append(f"K1→K2: {a1['player']} {a1['token']} ({a1['team']})")

    pattern_note = " | ".join(pattern_flags)

    # zwycięzca po ostatnim ataku
    last = attacks.iloc[-1]
    eff_last = str(last.get("effect", ""))
    atk_team = last.get("team_name")
    teams_in_rally = [t for t in plays["team_name"].dropna().unique().tolist() if t]

    if eff_last == "#":
        winner = atk_team
    elif eff_last in ("/", "="):
        if len(teams_in_rally) == 2:
            winner = (
                teams_in_rally[0]
                if teams_in_rally[1] == atk_team
                else teams_in_rally[1]
            )
        else:
            winner = "opponent"
    else:
        winner = "?"

    sequence_html = " &nbsp; <b>→</b> &nbsp; ".join(items_html)

    return {
        "set": set_key if set_key is not None else plays["setNumber"].iloc[0],
        "exchange_id": ex_key if ex_key is not None else plays["exchange_id"].iloc[0],
        "length_plays": int(plays.shape[0]),
        "attacks_cnt": int(attacks.shape[0]),
        "winner": winner,
        "last_attack_effect": eff_last,
        "sequence_html": sequence_html,
        "used_tokens": used_tokens,  # do legendy
        "pattern_note": pattern_note,  # SO→K1 / K1→K2 ten sam zawodnik+combo
        "attacks_meta": meta,  # dane strukturalne ataków do Flow Matrix / alertów
    }


def _long_rally_eff_score(eff: object) -> float:
    e = str(eff or "").strip()
    score_map = {"#": 2.0, "+": 1.0, "!": 0.5, "-": 0.0, "/": -1.0, "=": -2.0}
    return float(score_map.get(e, 0.0))


def _build_long_rally_flow_matrix(long_rallies_df: pd.DataFrame) -> pd.DataFrame:
    """Agreguje przejścia SO→K1 oraz K1→K2 dla tej samej drużyny."""
    if long_rallies_df is None or long_rallies_df.empty:
        return pd.DataFrame()

    tr_rows: list[dict] = []
    for _, r in long_rallies_df.iterrows():
        meta = r.get("attacks_meta")
        if not isinstance(meta, list) or len(meta) < 2:
            continue

        for phase, i_from, i_to in [("SO→K1", 0, 1), ("K1→K2", 1, 2)]:
            if len(meta) <= i_to:
                continue
            a = meta[i_from]
            b = meta[i_to]
            team_a = str(a.get("team") or "")
            team_b = str(b.get("team") or "")
            if not team_a or not team_b or team_a != team_b:
                continue

            tr_rows.append(
                {
                    "Zespół": team_b,
                    "Przejście": phase,
                    "FROM": str(a.get("player") or "—"),
                    "TO": str(b.get("player") or "—"),
                    "TO Komb.": str(b.get("token") or ""),
                    "TO Eff": str(b.get("eff") or ""),
                    "Koniec Eff": str(r.get("last_attack_effect") or ""),
                    "Punkt": int(str(r.get("winner") or "") == team_b),
                }
            )

    if not tr_rows:
        return pd.DataFrame()

    tr = pd.DataFrame(tr_rows)
    idx_cols = ["Zespół", "Przejście", "FROM", "TO", "TO Komb."]

    core = (
        tr.groupby(idx_cols, observed=True)["Punkt"]
        .agg(N="size", Punkty="sum")
        .reset_index()
    )
    core["Pkt %"] = np.where(
        pd.to_numeric(core["N"], errors="coerce") > 0,
        (
            100.0
            * pd.to_numeric(core["Punkty"], errors="coerce")
            / pd.to_numeric(core["N"], errors="coerce")
        ).round(1),
        np.nan,
    )

    to_eff = pd.crosstab([tr[c] for c in idx_cols], tr["TO Eff"]).reset_index()
    to_eff = to_eff.rename(columns={c: f"TO {c}" for c in to_eff.columns if c not in idx_cols})

    end_eff = pd.crosstab([tr[c] for c in idx_cols], tr["Koniec Eff"]).reset_index()
    end_eff = end_eff.rename(
        columns={c: f"Koniec {c}" for c in end_eff.columns if c not in idx_cols}
    )

    out = core.merge(to_eff, on=idx_cols, how="left")
    out = out.merge(end_eff, on=idx_cols, how="left")

    for eff in ["#", "+", "!", "-", "/", "="]:
        col_to = f"TO {eff}"
        col_end = f"Koniec {eff}"
        if col_to not in out.columns:
            out[col_to] = 0
        if col_end not in out.columns:
            out[col_end] = 0
        out[col_to] = pd.to_numeric(out[col_to], errors="coerce").fillna(0).astype(int)
        out[col_end] = pd.to_numeric(out[col_end], errors="coerce").fillna(0).astype(int)

    out["TO # %"] = np.where(
        pd.to_numeric(out["N"], errors="coerce") > 0,
        (
            100.0
            * pd.to_numeric(out["TO #"], errors="coerce")
            / pd.to_numeric(out["N"], errors="coerce")
        ).round(1),
        np.nan,
    )
    out["Koniec mix #/+/!/-///="] = out.apply(
        lambda x: f"{int(x.get('Koniec #', 0))}/{int(x.get('Koniec +', 0))}/{int(x.get('Koniec !', 0))}/"
        f"{int(x.get('Koniec -', 0))}/{int(x.get('Koniec /', 0))}/{int(x.get('Koniec =', 0))}",
        axis=1,
    )

    out = out.sort_values(
        ["N", "Pkt %", "TO # %"],
        ascending=[False, False, False],
        kind="mergesort",
    )
    return out.reset_index(drop=True)


def _build_long_rally_overload_alerts(
    long_rallies_df: pd.DataFrame,
    rallies_df: pd.DataFrame,
    *,
    focus_team_name: str | None = None,
) -> pd.DataFrame:
    """Wykrywa przeciążenia atakującego (SO→K1/K2) i podpowiada alternatywę."""
    if long_rallies_df is None or long_rallies_df.empty:
        return pd.DataFrame()

    rows: list[dict] = []
    for _, r in long_rallies_df.iterrows():
        meta = r.get("attacks_meta")
        if not isinstance(meta, list) or len(meta) < 2:
            continue

        a0 = meta[0]
        a1 = meta[1]
        team0 = str(a0.get("team") or "")
        player0 = str(a0.get("player") or "")
        if (not team0) or (not player0):
            continue
        if team0 != str(a1.get("team") or ""):
            continue
        if player0 != str(a1.get("player") or ""):
            continue

        run_len = 2
        if (
            len(meta) >= 3
            and team0 == str(meta[2].get("team") or "")
            and player0 == str(meta[2].get("player") or "")
        ):
            run_len = 3

        first_eff = str(a0.get("eff") or "")
        last_eff = str(meta[run_len - 1].get("eff") or "")
        delta = _long_rally_eff_score(last_eff) - _long_rally_eff_score(first_eff)
        rows.append(
            {
                "Zespół": team0,
                "Zawodnik": player0,
                "Kombinacja": str(a0.get("token") or ""),
                "Powtórki 2+": 1,
                "Powtórki 3": int(run_len >= 3),
                "Δ eff (ostatni-pierwszy)": delta,
                "Punkt po sekwencji": int(str(r.get("winner") or "") == team0),
            }
        )

    if not rows:
        return pd.DataFrame()

    rep = pd.DataFrame(rows)
    agg = (
        rep.groupby(["Zespół", "Zawodnik"], observed=True)
        .agg(
            **{
                "Powtórki 2+": ("Powtórki 2+", "sum"),
                "Powtórki 3": ("Powtórki 3", "sum"),
                "Δ eff (ostatni-pierwszy)": ("Δ eff (ostatni-pierwszy)", "mean"),
                "Punkt % po sekwencji": ("Punkt po sekwencji", "mean"),
                "TOP kombinacja": (
                    "Kombinacja",
                    lambda s: (
                        s.astype(str).replace("", pd.NA).dropna().value_counts().index[0]
                        if not s.astype(str).replace("", pd.NA).dropna().empty
                        else "—"
                    ),
                ),
            }
        )
        .reset_index()
    )
    agg["Punkt % po sekwencji"] = (
        pd.to_numeric(agg["Punkt % po sekwencji"], errors="coerce").fillna(0.0) * 100.0
    ).round(1)
    agg["Δ eff (ostatni-pierwszy)"] = pd.to_numeric(
        agg["Δ eff (ostatni-pierwszy)"], errors="coerce"
    ).round(2)

    # kandydaci alertu: minimum 2 sekwencje i średni spadek efektywności
    alerts = agg[
        (pd.to_numeric(agg["Powtórki 2+"], errors="coerce").fillna(0) >= 2)
        & (pd.to_numeric(agg["Δ eff (ostatni-pierwszy)"], errors="coerce").fillna(0) < 0)
    ].copy()
    if alerts.empty:
        return alerts

    attacks = rallies_df[rallies_df["skill"] == "A"].copy()
    if focus_team_name:
        attacks = attacks[attacks["team_name"].astype(str) == str(focus_team_name)].copy()
    if attacks.empty:
        alerts["Sugerowana alternatywa"] = "—"
        return alerts.sort_values(
            ["Powtórki 2+", "Δ eff (ostatni-pierwszy)"],
            ascending=[False, True],
            kind="mergesort",
        ).reset_index(drop=True)

    attacks["eff_score"] = attacks["effect"].map(
        {"#": 2.0, "+": 1.0, "!": 0.5, "-": 0.0, "/": -1.0, "=": -2.0}
    ).fillna(0.0)
    form = (
        attacks.groupby(["team_name", "player_fullname"], observed=True)
        .agg(
            Ataki=("effect", "size"),
            Score=("eff_score", "mean"),
            KillPct=("effect", lambda s: 100.0 * (s.astype(str) == "#").mean()),
        )
        .reset_index()
    )

    def _suggest(row):
        team = str(row.get("Zespół") or "")
        player = str(row.get("Zawodnik") or "")
        cnd = form[
            (form["team_name"].astype(str) == team)
            & (form["player_fullname"].astype(str) != player)
            & (pd.to_numeric(form["Ataki"], errors="coerce").fillna(0) >= 3)
        ].copy()
        if cnd.empty:
            return "brak alternatywy"
        cnd = cnd.sort_values(
            ["Score", "KillPct", "Ataki"],
            ascending=[False, False, False],
            kind="mergesort",
        )
        best = cnd.iloc[0]
        return (
            f"{best['player_fullname']} "
            f"(score {float(best['Score']):.2f}, # {float(best['KillPct']):.1f}%)"
        )

    alerts["Sugerowana alternatywa"] = alerts.apply(_suggest, axis=1)
    alerts = alerts.sort_values(
        ["Powtórki 2+", "Δ eff (ostatni-pierwszy)"],
        ascending=[False, True],
        kind="mergesort",
    )
    return alerts.reset_index(drop=True)


# --- budowa tabeli wymian w KOLEJNOŚCI WYSTĄPIEŃ (po setach, bez sortu po liczbie ataków)
rows = []
for (set_no, ex_id), grp in rallies.groupby(
    ["setNumber", "exchange_id"], observed=True
):
    s = rally_summary(grp, set_key=set_no, ex_key=ex_id)
    if s:
        rows.append(s)

rally_df = pd.DataFrame(rows)

if rally_df.empty:
    st.info("Brak wymian spełniających warunki.")
else:
    # filtr „długich” wymian (próg po liczbie ataków), ale KOLEJNOŚĆ zostaje jak w meczu
    long_rallies = rally_df[rally_df["attacks_cnt"] >= min_attacks].copy()

    # ograniczenie do wybranej drużyny (jeśli 1 drużyna wybrana)
    if focus_team:
        long_rallies = long_rallies[
            long_rallies["sequence_html"].str.contains(
                html_escape(focus_team), na=False
            )
            | (long_rallies["winner"] == focus_team)
        ]

    # ============== histogram długości wymian ==============
    with st.expander("Rozkład długości wymian (liczba ataków wewnątrz wymiany)"):
        hist = rally_df["attacks_cnt"].value_counts().sort_index()
        st.bar_chart(hist.rename_axis("liczba ataków").rename("liczba wymian"))

    # ============== FLOW MATRIX: SO→K1→K2 ==============
    st.markdown("#### 🔀 Flow Matrix SO→K1→K2")
    flow_tbl = _build_long_rally_flow_matrix(long_rallies)
    if flow_tbl.empty:
        st.caption("Flow Matrix: brak przejść SO→K1/K1→K2 dla tej samej drużyny w aktualnych filtrach.")
    else:
        flow_cols_pref = [
            "Zespół",
            "Przejście",
            "FROM",
            "TO",
            "TO Komb.",
            "N",
            "Punkty",
            "Pkt %",
            "TO # %",
            "Koniec #",
            "Koniec +",
            "Koniec !",
            "Koniec -",
            "Koniec /",
            "Koniec =",
            "Koniec mix #/+/!/-///=",
        ]
        flow_cols = [c for c in flow_cols_pref if c in flow_tbl.columns]
        flow_view = flow_tbl[flow_cols].copy()
        show_compact_df(
            flow_view,
            int_cols=[
                "N",
                "Punkty",
                "Koniec #",
                "Koniec +",
                "Koniec !",
                "Koniec -",
                "Koniec /",
                "Koniec =",
            ],
            percent_cols=["Pkt %", "TO # %"],
            precision=1,
            height=280,
            gradient_map=gradient_theme(
                green=["Pkt %", "TO # %", "Punkty", "Koniec #"],
                orange=["Koniec /", "Koniec ="],
            ),
        )

    # ============== ALERT PRZECIĄŻENIA ATAKUJĄCEGO ==============
    st.markdown("#### ⚠️ Alert przeciążenia atakującego (SO→K1/K2)")
    overload_tbl = _build_long_rally_overload_alerts(
        long_rallies,
        rallies,
        focus_team_name=focus_team,
    )
    if overload_tbl.empty:
        st.caption("Brak sygnałów przeciążenia (warunek: min. 2 sekwencje 2+ i spadek efektywności).")
    else:
        top_alerts = overload_tbl.head(2)
        quick_lines = [
            f"{r['Zespół']} | {r['Zawodnik']} | powtórki {int(r['Powtórki 2+'])} | Δeff {float(r['Δ eff (ostatni-pierwszy)']):.2f}"
            for _, r in top_alerts.iterrows()
        ]
        st.warning("Sygnały: " + "  ||  ".join(quick_lines))

        ov_cols_pref = [
            "Zespół",
            "Zawodnik",
            "TOP kombinacja",
            "Powtórki 2+",
            "Powtórki 3",
            "Δ eff (ostatni-pierwszy)",
            "Punkt % po sekwencji",
            "Sugerowana alternatywa",
        ]
        ov_cols = [c for c in ov_cols_pref if c in overload_tbl.columns]
        ov_view = overload_tbl[ov_cols].copy()
        show_compact_df(
            ov_view,
            int_cols=["Powtórki 2+", "Powtórki 3"],
            float_cols=["Δ eff (ostatni-pierwszy)"],
            percent_cols=["Punkt % po sekwencji"],
            precision=1,
            height=240,
            gradient_map=gradient_theme(
                green=["Punkt % po sekwencji", "Powtórki 2+"],
                orange=["Powtórki 3"],
                red=["Δ eff (ostatni-pierwszy)"],
            ),
        )

    # ===== LEGENDA KOLORÓW (tylko wykorzystane w widoku) =====
    used = (
        set().union(*long_rallies["used_tokens"].tolist())
        if not long_rallies.empty
        else set()
    )
    if used:
        legend_html = ["<div class='combo-legend'>"]
        for tok in sorted(used):
            legend_html.append(_combo_badge_html(tok, tok, small=True))
        legend_html.append("</div>")
        st.markdown("".join(legend_html), unsafe_allow_html=True)

    # ============== tabela per set z HTML sekwencji =========
    sections_html = []
    for set_no, chunk in long_rallies.groupby("set", observed=True):
        tbl = chunk[
            [
                "set",
                "exchange_id",
                "attacks_cnt",
                "length_plays",
                "winner",
                "pattern_note",
                "sequence_html",
            ]
        ].copy()

        rows_html = []
        for _, r in tbl.iterrows():
            rows_html.append(
                f"<tr>"
                f"<td class='small'>{html_escape(str(r['set']))}</td>"
                f"<td class='med'>{html_escape(str(r['exchange_id']))}</td>"
                f"<td class='small'>{int(r['attacks_cnt'])}</td>"
                f"<td class='small'>{int(r['length_plays'])}</td>"
                f"<td class='wide'>{html_escape(str(r['winner']))}</td>"
                f"<td class='wide'>{html_escape(str(r['pattern_note']))}</td>"
                f"<td class='seq'>{r['sequence_html']}</td>"
                f"</tr>"
            )

        section_html = (
            f"<div class='set-title'>Set {html_escape(str(set_no))}</div>"
            "<div class='long-rallies-wrapper' style='max-height:420px; overflow:auto; margin-bottom:.75rem;'>"
            "<table>"
            "<thead><tr>"
            "<th class='small'>Set</th>"
            "<th class='med'>Rally</th>"
            "<th class='small'>Ataki</th>"
            "<th class='small'>Zagrania</th>"
            "<th class='wide'>Winner</th>"
            "<th class='wide'>Pattern</th>"
            "<th>Sekwencja (SO, K1, K2, …)</th>"
            "</tr></thead><tbody>" + "\n".join(rows_html) + "</tbody></table></div>"
        )
        sections_html.append(section_html)

    st.markdown("\n".join(sections_html), unsafe_allow_html=True)

    # ============== viewer: wybierz wymianę i pokaż listę kroków ============
    if not long_rallies.empty:
        _choices = long_rallies.assign(
            label=lambda d: d.apply(
                lambda r: f"Set {r['set']} | Rally {r['exchange_id']} | {r['attacks_cnt']} ataków | Winner: {r['winner']}",
                axis=1,
            )
        )[["label", "set", "exchange_id"]]

        choices_list = _choices["label"].tolist()
        sel = st.selectbox(
            "Podgląd wybranej wymiany:", choices_list, index=0 if choices_list else None
        )
        if choices_list:
            row = _choices.set_index("label").loc[sel]
            det = long_rallies[
                (long_rallies["set"] == row["set"])
                & (long_rallies["exchange_id"] == row["exchange_id"])
            ].iloc[0]

            st.caption("Sekwencja (SO, K1, K2, …)")
            # rozdziel po strzałkach w HTML – tutaj pokażemy wersję „czystą” bez HTML
            plain_steps = [s.strip() for s in str(det["sequence_html"]).split("→")]
            for i, s in enumerate(plain_steps, start=1):
                st.markdown(f"{i}. {s}", unsafe_allow_html=True)

            txt = " -> ".join(plain_steps)
            st.text_area("Kopiuj timeline", value=txt, height=140)
            st.download_button(
                "Pobierz timeline .txt",
                txt.encode("utf-8"),
                file_name=f"rally_set{det['set']}_id{det['exchange_id']}.txt",
            )

st.divider()
render_long_rally_repeat_panel()

if _module_enabled("strategic_bench_s1"):
    try:
        _teams_s1 = sorted(filtered["team_name"].dropna().unique().tolist())
        if _teams_s1:
            render_strategic_live_bench_sprint1(
                filtered,
                team_list=_teams_s1,
                set_filter=set_filter,
                live_n_default=12,
            )
        else:
            st.caption("🧠 Strategic Live Bench – Sprint 1: brak zespołów.")
    except (
        KeyError,
        AttributeError,
        TypeError,
        ValueError,
        IndexError,
        RuntimeError,
        pd.errors.ParserError,
    ) as _e_strat_s1:
        st.info(f"Strategic Live Bench – Sprint 1 pominięty: {_e_strat_s1}")

st.divider()

# ================================================
#  AUTO-STORY PO SECIE – OSOBNO DLA DRUŻYN
# ================================================

st.subheader("Auto-story po secie – osobno dla drużyn")

from itertools import groupby

for s in sorted(df["setNumber"].dropna().unique()):
    st.markdown(f"### Set {s}")

    dset = df[df["setNumber"] == s].copy()
    if dset.empty:
        st.info("Brak danych dla tego seta.")
        continue

    for team in dset["team_name"].dropna().unique():
        tdf = dset[dset["team_name"] == team]

        # --- Atak
        att = tdf[tdf["skill"] == "A"]
        att_total = len(att)
        att_pts = (att["effect"] == "#").sum()
        att_err = (att["effect"] == "=").sum()
        att_eff = round(100 * att_pts / att_total, 1) if att_total else 0.0

        # --- Przyjęcie
        rec = tdf[tdf["skill"] == "R"]
        rec_total = len(rec)
        rec_pos = ((rec["effect"] == "+") | (rec["effect"] == "#")).sum()
        rec_eff = round(100 * rec_pos / rec_total, 1) if rec_total else 0.0

        # --- Serwis
        srv = tdf[tdf["skill"] == "S"]
        srv_total = len(srv)
        srv_err = (srv["effect"] == "=").sum()
        srv_ace = (srv["effect"] == "#").sum()

        # --- Blok
        blk = tdf[tdf["skill"] == "B"]
        blk_total = len(blk)
        blk_pos = (blk["effect"] == "+").sum()
        blk_pts = (blk["effect"] == "#").sum()

        # --- Runy punktowe (liczymy tylko punkty TEGO zespołu)
        # kolumna 'point' ma wartości '*' (punkt gospodarzy) albo 'a' (punkt gości)
        team_codes = dset.groupby("team", observed=True)["team_name"].first().to_dict()
        team_code = next(
            (code for code, name in team_codes.items() if name == team), None
        )

        pts = dset["point"].tolist()
        longest_run = max(
            (len(list(g)) for k, g in groupby(pts) if k == team_code), default=0
        )

        # --- Story tekstowe
        story = (
            f"**{team}** → "
            f"Atak {att_eff}% (#{att_pts}/{att_total}, błędy {att_err}), "
            f"Przyjęcie {rec_eff}% (+/# {rec_pos}/{rec_total}), "
            f"Serwis: asy {srv_ace}, błędy {srv_err}, "
            f"Blok:punkt {blk_pts}, wyblok {blk_pos}. "
        )
        st.write(story)
# ==================================================
