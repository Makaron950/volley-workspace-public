from __future__ import annotations

import altair as alt
import numpy as np
import pandas as pd


SERVE_EFFECT_LABELS = {
    "#": "Punkt (#)",
    "A": "As (A)",
    "=": "Błąd (=)",
    "/": "Overpass (/)",
    "+": "High ball (+)",
    "!": "Esclam. (!)",
    "-": "Minus (-)",
}

SERVE_SPEED_TREND_CAPTION = (
    "Pomarańczowa linia: mediana krocząca (okno 5) • zielona przerywana: średnia zakresu."
)
SERVE_SPEED_DISTRIBUTION_CAPTION = (
    "Boxplot + punkty pojedynczych zagrywek • zielona przerywana: średnia zakresu."
)


def serve_speed_kpis(
    df_in: pd.DataFrame, *, speed_col: str = "serve_speed"
) -> tuple[float, int, int]:
    if df_in is None or df_in.empty or speed_col not in df_in.columns:
        return 0.0, 0, 0
    vals = pd.to_numeric(df_in[speed_col], errors="coerce")
    if vals.notna().sum() == 0:
        return 0.0, 0, 0
    return round(float(np.nanmean(vals)), 1), int(np.nanmax(vals)), int(np.nanmin(vals))


def build_serve_speed_raw_chart(
    serves_spd: pd.DataFrame, *, color_field: str, tooltip_base: list
):
    return (
        alt.Chart(serves_spd)
        .mark_line(point=True)
        .encode(
            x=alt.X("seq:Q", title="Kolejne zagrywki (chronologicznie)"),
            y=alt.Y("serve_speed:Q", title="km/h"),
            color=alt.Color(f"{color_field}:N", title="Kolor"),
            tooltip=tooltip_base,
        )
        .properties(height=280, width="container")
    )


def build_serve_speed_live_chart(
    serves_spd: pd.DataFrame,
    *,
    color_field: str,
    tooltip_base: list,
    window: int = 5,
):
    live = serves_spd.copy()
    live["roll_window"] = (
        pd.to_numeric(live["serve_speed"], errors="coerce")
        .rolling(window=window, min_periods=1)
        .median()
        .round(1)
    )

    points = (
        alt.Chart(live)
        .mark_circle(size=48, opacity=0.45)
        .encode(
            x=alt.X("seq:Q", title="Kolejne zagrywki (chronologicznie)"),
            y=alt.Y("serve_speed:Q", title="km/h"),
            color=alt.Color(f"{color_field}:N", title="Kolor"),
            tooltip=tooltip_base,
        )
    )
    trend = (
        alt.Chart(live)
        .mark_line(color="#f59e0b", strokeWidth=2.6)
        .encode(
            x=alt.X("seq:Q", title="Kolejne zagrywki (chronologicznie)"),
            y=alt.Y("roll_window:Q", title="km/h"),
            tooltip=[
                alt.Tooltip("seq:Q", title="Zagrywka"),
                alt.Tooltip(
                    "roll_window:Q", title=f"Mediana {window}", format=".1f"
                ),
            ],
        )
    )
    avg_rule = alt.Chart(
        pd.DataFrame(
            {
                "avg": [
                    float(pd.to_numeric(live["serve_speed"], errors="coerce").mean())
                ]
            }
        )
    ).mark_rule(color="#22c55e", strokeDash=[5, 4]).encode(y="avg:Q")

    return (points + trend + avg_rule).properties(height=300, width="container")


def build_serve_speed_distribution_chart(
    dist: pd.DataFrame, *, order: list[str], tooltip_base: list
):
    base = alt.Chart(dist)
    box = base.mark_boxplot(extent="min-max", size=26).encode(
        x=alt.X(
            "player_fullname:N",
            sort=order,
            title="Zawodnik",
            axis=alt.Axis(labelAngle=-30),
        ),
        y=alt.Y("serve_speed:Q", title="km/h"),
        color=alt.Color("player_fullname:N", legend=None),
    )
    dots = base.mark_circle(size=34, opacity=0.32).encode(
        x=alt.X(
            "player_fullname:N",
            sort=order,
            axis=alt.Axis(labelAngle=-30),
        ),
        y=alt.Y("serve_speed:Q"),
        color=alt.Color("player_fullname:N", legend=None),
        tooltip=tooltip_base,
    )
    avg_rule = alt.Chart(
        pd.DataFrame(
            {
                "avg": [float(pd.to_numeric(dist["serve_speed"], errors="coerce").mean())]
            }
        )
    ).mark_rule(color="#22c55e", strokeDash=[5, 4]).encode(y="avg:Q")

    return (box + dots + avg_rule).properties(height=330, width="container")
