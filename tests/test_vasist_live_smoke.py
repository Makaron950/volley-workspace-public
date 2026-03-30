import unittest
from pathlib import Path
import tempfile

import numpy as np
import pandas as pd

from vasist_split import attack_map_data, attack_read_data, bench_data, bench_snapshot, dashboard_data, exchange_data
from vasist_split import bench_context_data
from vasist_split import plan_reality_data, serve_plan_data
from vasist_split import setter_base_data
from vasist_split import vsm_loader_utils


def _scalar_int(v, default=0):
    try:
        if pd.isna(v):
            return default
    except (TypeError, ValueError):
        pass
    try:
        x = pd.to_numeric(v, errors="coerce")
        return int(float(x)) if pd.notna(x) else default
    except (TypeError, ValueError):
        return default


def _scalar_float(v, default=np.nan):
    try:
        if pd.isna(v):
            return default
    except (TypeError, ValueError):
        pass
    try:
        x = pd.to_numeric(v, errors="coerce")
        return float(x) if pd.notna(x) else default
    except (TypeError, ValueError):
        return default


def _build_events_df_stub(plays_df: pd.DataFrame) -> pd.DataFrame:
    if plays_df is None or plays_df.empty:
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
    d = plays_df.copy()
    d = d.sort_values(["exchange_id", "play_in_exchange"], kind="mergesort")
    serves = (
        d[d["skill"].astype(str) == "S"]
        .drop_duplicates("exchange_id")[["exchange_id", "team"]]
        .rename(columns={"team": "serving_team"})
    )
    base = d.drop_duplicates("exchange_id")[["exchange_id", "setNumber", "point", "home_setterAt", "away_setterAt"]]
    ev = base.merge(serves, on="exchange_id", how="left")
    ev["receiving_team"] = ev["serving_team"].map({"*": "a", "a": "*"})
    return ev


class VasistLiveSmokeTests(unittest.TestCase):
    def test_best_combo_summary_prefers_quality_with_min_attempts(self):
        combos = pd.DataFrame(
            [
                {"combination": "X5", "effect": "#"},
                {"combination": "X5", "effect": "="},
                {"combination": "X5", "effect": "#"},
                {"combination": "X6", "effect": "#"},
                {"combination": "X6", "effect": "#"},
            ]
        )
        summary = dashboard_data.best_combo_summary_fn if False else None
        out = __import__("vasist_split.live_snapshot_helpers", fromlist=["best_combo_summary"]).best_combo_summary(
            combos,
            combo_col="combination",
            min_attempts=2,
        )
        self.assertEqual(out["best_combo"], "X6")
        self.assertIn("2 at.", out["best_combo_sub"])

    def test_serve_zone_summary_respects_min_attempts(self):
        snap = pd.DataFrame(
            [
                {"target_zone": 1, "point_for_server": 1},
                {"target_zone": 5, "point_for_server": 1},
                {"target_zone": 5, "point_for_server": 0},
                {"target_zone": 5, "point_for_server": 1},
            ]
        )
        out = __import__("vasist_split.live_snapshot_helpers", fromlist=["serve_zone_summary"]).serve_zone_summary(
            snap,
            min_attempts=3,
        )
        self.assertEqual(out["serve_best_zone"], "z5 (67%)")

    def test_plan_reality_summary_smoke(self):
        snap_plan = pd.DataFrame(
            [
                {"in_plan_zone_scoped": 1, "point_for_server": 1, "rx_bad": 1},
                {"in_plan_zone_scoped": 0, "point_for_server": 0, "rx_bad": 0},
                {"in_plan_zone_scoped": 1, "point_for_server": 1, "rx_bad": 1},
                {"in_plan_zone_scoped": 0, "point_for_server": 0, "rx_bad": 0},
            ]
        )
        drift_df = pd.DataFrame(
            [
                {
                    "Nr": "9",
                    "Zagrywający": "Bartosz Kwolek",
                    "Zgodność %": 50.0,
                    "Δ vs próg (pp)": -15.0,
                    "Top strefa": "5",
                    "Próby (rot)": 6,
                    "Status": "ALERT",
                }
            ]
        )
        mismatch_df = pd.DataFrame(
            [
                {
                    "Rotacja Rec.": 1,
                    "Próby": 5,
                    "Zgodność %": 40.0,
                    "Δ vs całość (pp)": -14.0,
                    "Status": "ALERT",
                }
            ]
        )
        summary = plan_reality_data.build_plan_reality_summary(
            snap_plan,
            drift_df,
            mismatch_df,
            topbar_snap={
                "weak_rx": "#2 Henno",
                "weak_rx_sub": "+/# 21% • n=19",
                "weak_rx_pos_pct": 21.0,
                "weak_rx_attempts": 19,
                "setter_block_read": "K1 → B",
                "setter_block_sub": "OPP active • n=12",
                "setter_block_n": 12,
                "setter_block_top_base_pct": 50.0,
                "setter_block_top_target_pct": 44.0,
                "opp_block_read": "K1 → F",
                "opp_block_sub": "F live • n=16",
                "opp_block_n": 16,
                "opp_block_top_base_pct": 50.0,
                "opp_block_top_target_pct": 44.0,
            },
            focus_team="Aluron",
            opp_team="Opp",
            scope_label="Set 3",
        )
        self.assertEqual(summary["focus_team"], "Aluron")
        self.assertEqual(summary["adherence_value"], "50%")
        self.assertEqual(summary["drift_value"], "#9 Kwolek")
        self.assertEqual(summary["rotation_value"], "R1")
        self.assertEqual(summary["weak_rx_value"], "#2 Henno")
        self.assertEqual(summary["setter_block_value"], "K1 → B")
        self.assertGreaterEqual(len(summary["reality_call_lines"]), 3)

    def test_file_signature_existing_and_missing_path(self):
        with tempfile.NamedTemporaryFile(prefix="vasist_sig_", suffix=".txt", delete=False) as tmp:
            tmp.write(b"abc123")
            tmp_path = Path(tmp.name)
        try:
            sig = bench_context_data.file_signature(str(tmp_path))
            self.assertIn(str(tmp_path.resolve()), sig)
            self.assertNotIn("|na", sig)

            missing = bench_context_data.file_signature(str(tmp_path.parent / "missing_sig_file.txt"))
            self.assertTrue(missing.endswith("|na"))
        finally:
            try:
                tmp_path.unlink(missing_ok=True)
            except OSError:
                pass

    def test_interset_report_snapshot_uses_full_set_two_teams(self):
        plays = pd.DataFrame(
            [
                {
                    "setNumber": 3,
                    "exchange_id": "ex1",
                    "play_in_exchange": 1,
                    "skill": "S",
                    "team": "*",
                    "team_name": "Aluron",
                    "point": "*",
                    "score_home": 25,
                    "score_away": 20,
                    "target_zone": 5,
                    "home_setterAt": 1,
                    "away_setterAt": 4,
                },
                {
                    "setNumber": 3,
                    "exchange_id": "ex1",
                    "play_in_exchange": 2,
                    "skill": "R",
                    "team": "a",
                    "team_name": "Opp",
                    "player_number": "2",
                    "player_fullname": "D'heer",
                    "effect": "+",
                    "point": "*",
                    "score_home": 25,
                    "score_away": 20,
                    "home_setterAt": 1,
                    "away_setterAt": 4,
                },
                {
                    "setNumber": 3,
                    "exchange_id": "ex1",
                    "play_in_exchange": 3,
                    "skill": "A",
                    "team": "*",
                    "team_name": "Aluron",
                    "player_number": "3",
                    "player_fullname": "Russell",
                    "effect": "#",
                    "combination": "X6",
                    "point": "*",
                    "score_home": 25,
                    "score_away": 20,
                    "home_setterAt": 1,
                    "away_setterAt": 4,
                },
                {
                    "setNumber": 3,
                    "exchange_id": "ex2",
                    "play_in_exchange": 1,
                    "skill": "S",
                    "team": "a",
                    "team_name": "Opp",
                    "point": "a",
                    "score_home": 25,
                    "score_away": 21,
                    "target_zone": 1,
                    "home_setterAt": 1,
                    "away_setterAt": 4,
                },
                {
                    "setNumber": 3,
                    "exchange_id": "ex2",
                    "play_in_exchange": 2,
                    "skill": "R",
                    "team": "*",
                    "team_name": "Aluron",
                    "player_number": "9",
                    "player_fullname": "Kwolek",
                    "effect": "+",
                    "point": "a",
                    "score_home": 25,
                    "score_away": 21,
                    "home_setterAt": 1,
                    "away_setterAt": 4,
                },
                {
                    "setNumber": 3,
                    "exchange_id": "ex2",
                    "play_in_exchange": 3,
                    "skill": "A",
                    "team": "a",
                    "team_name": "Opp",
                    "player_number": "7",
                    "player_fullname": "Opp OH",
                    "effect": "#",
                    "combination": "X5",
                    "point": "a",
                    "score_home": 25,
                    "score_away": 21,
                    "home_setterAt": 1,
                    "away_setterAt": 4,
                },
            ]
        )
        snap = dashboard_data.interset_report_snapshot(
            plays,
            focus_team="Aluron",
            set_no=3,
            aluron_name="Aluron",
            bpso_team_symbol_fn=exchange_data.bpso_team_symbol,
            latest_score_fn=lambda df: (25, 21),
            build_events_df_cached_fn=lambda _json: _build_events_df_stub(plays),
            df_json_cached_fn=lambda df: df.to_json(orient="split"),
            build_events_df_fn=_build_events_df_stub,
            phase_stats_fn=dashboard_data.phase_stats_fn if False else __import__("vasist_split.live_snapshot_helpers", fromlist=["phase_stats"]).phase_stats,
            best_runs_from_points_fn=__import__("vasist_split.live_snapshot_helpers", fromlist=["best_runs_from_points"]).best_runs_from_points,
            serve_vs_receive_snapshot_fn=exchange_data.serve_vs_receive_snapshot,
            serve_zone_summary_fn=__import__("vasist_split.live_snapshot_helpers", fromlist=["serve_zone_summary"]).serve_zone_summary,
            hot_attack_summary_fn=__import__("vasist_split.live_snapshot_helpers", fromlist=["hot_attack_summary"]).hot_attack_summary,
            best_combo_summary_fn=__import__("vasist_split.live_snapshot_helpers", fromlist=["best_combo_summary"]).best_combo_summary,
            weak_receiver_summary_fn=__import__("vasist_split.live_snapshot_helpers", fromlist=["weak_receiver_summary"]).weak_receiver_summary,
            dedupe_keep_order_fn=__import__("vasist_split.live_snapshot_helpers", fromlist=["dedupe_keep_order"]).dedupe_keep_order,
            player_brief_label_fn=lambda no, name: f"#{no} {str(name).split()[-1]}" if no not in (None, "", pd.NA) else str(name),
            scalar_float=_scalar_float,
            scalar_int=_scalar_int,
            interset_thresholds={
                "plus_so_pct": 55.0,
                "plus_bp_pct": 25.0,
                "plus_hot_eff_pct": 25.0,
                "plus_hot_attempts": 1,
                "plus_serve_pct": 20.0,
                "plus_serve_attempts": 1,
                "serve_zone_min_attempts": 2,
                "plus_weak_rx_pct": 45.0,
                "plus_weak_rx_attempts": 1,
                "combo_min_attempts": 2,
                "alarm_opp_so_pct": 55.0,
                "alarm_opp_so_attempts": 1,
                "alarm_my_so_pct": 45.0,
                "alarm_my_so_attempts": 1,
                "alarm_bp_pct": 17.0,
                "alarm_bp_attempts": 1,
                "alarm_opp_run": 4,
            },
        )
        self.assertEqual(snap["opp_team"], "Opp")
        self.assertEqual(snap["opp_so_total"], 1)
        self.assertEqual(snap["best_combo"], "—")

    def test_top_command_bar_snapshot_partial_columns_stays_safe(self):
        plays = pd.DataFrame(
            [
                {"setNumber": 3, "exchange_id": "ex1", "skill": "S", "team_name": "Aluron"},
                {"setNumber": 3, "exchange_id": "ex1", "skill": "R", "team_name": "Opp"},
                {"setNumber": 3, "exchange_id": "ex1", "skill": "A", "team_name": "Opp"},
            ]
        )
        snap = dashboard_data.top_command_bar_snapshot(
            plays,
            focus_team="Aluron",
            recent_window=6,
            hot_attacks_window=8,
            weak_rx_min=3,
            aluron_name="Aluron",
            latest_score_fn=lambda df: (None, None),
            team_name_from_symbol_fn=lambda df, sym: "",
            scalar_int=_scalar_int,
            scalar_float=_scalar_float,
            rot_label_fn=lambda v: f"P{int(v)}" if v is not None else "P?",
            player_brief_label_fn=lambda no, name: "",
            team_symbol_from_name_fn=lambda df, team_name: "*" if str(team_name) == "Aluron" else "a",
            build_events_df_cached_fn=lambda _json: pd.DataFrame(),
            df_json_cached_fn=lambda df: df.to_json(orient="split"),
            build_events_df_fn=lambda df: pd.DataFrame(),
            phase_window_snapshot_fn=lambda ev, mask, sym, recent_window: ("—", "", np.nan, 0, 0),
            hot_attack_summary_fn=lambda att, **kwargs: {},
            weak_receiver_summary_fn=lambda rx, **kwargs: {},
            top_command_attack_read_snapshot_fn=lambda d, attack_team, attack_sym, context_kind: {},
        )
        self.assertEqual(snap["focus_team"], "Aluron")
        self.assertEqual(snap["opp_team"], "Opp")
        self.assertEqual(snap["score"], "—:—")
        self.assertEqual(snap["rotation"], "P?")
        self.assertEqual(snap["server"], "—")
        self.assertEqual(snap["setter_block_read"], "—")
        self.assertEqual(snap["opp_block_read"], "—")

    def test_top_command_bar_snapshot_empty_scope_defaults(self):
        snap = dashboard_data.top_command_bar_snapshot(
            pd.DataFrame(),
            focus_team="Aluron",
            recent_window=6,
            hot_attacks_window=8,
            weak_rx_min=3,
            aluron_name="Aluron",
            latest_score_fn=lambda df: (None, None),
            team_name_from_symbol_fn=lambda df, sym: "",
            scalar_int=_scalar_int,
            scalar_float=_scalar_float,
            rot_label_fn=lambda v: f"P{int(v)}" if v is not None else "P?",
            player_brief_label_fn=lambda no, name: "",
            team_symbol_from_name_fn=lambda df, team_name: "",
            build_events_df_cached_fn=lambda _json: pd.DataFrame(),
            df_json_cached_fn=lambda df: df.to_json(orient="split"),
            build_events_df_fn=lambda df: pd.DataFrame(),
            phase_window_snapshot_fn=lambda ev, mask, sym, recent_window: ("—", "", np.nan, 0, 0),
            hot_attack_summary_fn=lambda att, **kwargs: {},
            weak_receiver_summary_fn=lambda rx, **kwargs: {},
            top_command_attack_read_snapshot_fn=lambda d, attack_team, attack_sym, context_kind: {},
        )
        self.assertEqual(snap["focus_team"], "—")
        self.assertEqual(snap["score"], "—:—")
        self.assertEqual(snap["setter_block_read"], "—")
        self.assertEqual(snap["opp_block_read"], "—")

    def test_top_command_bar_snapshot_basic(self):
        plays = pd.DataFrame(
            [
                {
                    "setNumber": 3,
                    "exchange_id": "ex1",
                    "play_in_exchange": 1,
                    "skill": "S",
                    "team": "*",
                    "team_name": "Aluron",
                    "player_number": "9",
                    "player_fullname": "Bartosz Kwolek",
                    "point": "*",
                    "score_home": 25,
                    "score_away": 16,
                    "home_setterAt": 2,
                    "away_setterAt": 5,
                    "serving_team": "*",
                },
                {
                    "setNumber": 3,
                    "exchange_id": "ex1",
                    "play_in_exchange": 2,
                    "skill": "R",
                    "team": "a",
                    "team_name": "Opp",
                    "player_number": "2",
                    "player_fullname": "Wilfredo Henno",
                    "effect": "+",
                    "point": "*",
                    "score_home": 25,
                    "score_away": 16,
                    "home_setterAt": 2,
                    "away_setterAt": 5,
                    "serving_team": "*",
                },
                {
                    "setNumber": 3,
                    "exchange_id": "ex1",
                    "play_in_exchange": 3,
                    "skill": "A",
                    "team": "*",
                    "team_name": "Aluron",
                    "player_number": "3",
                    "player_fullname": "Aaron Russell",
                    "effect": "#",
                    "point": "*",
                    "score_home": 25,
                    "score_away": 16,
                    "home_setterAt": 2,
                    "away_setterAt": 5,
                    "serving_team": "*",
                },
            ]
        )
        events = _build_events_df_stub(plays)
        snap = dashboard_data.top_command_bar_snapshot(
            plays,
            focus_team="Aluron",
            recent_window=6,
            hot_attacks_window=8,
            weak_rx_min=3,
            aluron_name="Aluron",
            latest_score_fn=lambda df: (25, 16),
            team_name_from_symbol_fn=lambda df, sym: "Aluron" if str(sym) == "*" else "Opp",
            scalar_int=_scalar_int,
            scalar_float=_scalar_float,
            rot_label_fn=lambda v: f"P{int(v)}" if v is not None else "P?",
            player_brief_label_fn=lambda no, name: f"#{no} {str(name).split()[-1]}" if no not in [None, ""] else str(name).split()[-1],
            team_symbol_from_name_fn=lambda df, team_name: "*" if str(team_name) == "Aluron" else "a",
            build_events_df_cached_fn=lambda _json: events.copy(),
            df_json_cached_fn=lambda df: df.to_json(orient="split"),
            build_events_df_fn=_build_events_df_stub,
            phase_window_snapshot_fn=lambda ev, mask, sym, recent_window: ("4/6 (67%)", "ostatnie 6", 66.7, 4, 6),
            hot_attack_summary_fn=lambda att, **kwargs: {
                "player": "#3 Russell",
                "sub": "2/3 at. • Eff 67%",
                "eff_pct": 67.0,
                "success_pct": 66.7,
                "attempts": 3,
            },
            weak_receiver_summary_fn=lambda rx, **kwargs: {
                "player": "#2 Henno",
                "sub": "+/# 21% • n=19",
                "pos_pct": 21.0,
                "attempts": 19,
            },
            top_command_attack_read_snapshot_fn=lambda d, attack_team, attack_sym, context_kind: {
                "value": "K1 → B" if context_kind == "setter_block" else "K1 → F",
                "sub": "n=12" if context_kind == "setter_block" else "n=16",
                "attempts": 12 if context_kind == "setter_block" else 16,
                "top_base_pct": 50.0,
                "top_target_pct": 44.0 if context_kind == "setter_block" else 41.0,
            },
        )
        self.assertEqual(snap["focus_team"], "Aluron")
        self.assertEqual(snap["opp_team"], "Opp")
        self.assertEqual(snap["score"], "25:16")
        self.assertEqual(snap["set"], "S3")
        self.assertEqual(snap["rotation"], "P2")
        self.assertEqual(snap["server"], "#9 Kwolek")
        self.assertEqual(snap["hot"], "#3 Russell")
        self.assertEqual(snap["weak_rx"], "#2 Henno")
        self.assertEqual(snap["setter_block_read"], "K1 → B")
        self.assertEqual(snap["opp_block_read"], "K1 → F")
        self.assertEqual(snap["setter_block_n"], 12)
        self.assertEqual(snap["opp_block_n"], 16)

    def test_vsm_loader_build_play_row_normalizes_key_fields(self):
        row = vsm_loader_utils.build_play_row(
            play={
                "skill": "A",
                "effect": "#",
                "team": "*",
                "player": "3",
                "startZone": "Z4",
                "endZone": "01",
                "ballType": "jump",
                "trajectory": [{"x": 1, "y": 2}, {"x": 5, "y": 6}],
                "custom": "x",
            },
            set_idx=1,
            ex_id="ex1",
            play_idx=4,
            point="*",
            score_home=10,
            score_away=8,
            home_setter_zone=2,
            away_setter_zone=5,
            home_name="Home",
            away_name="Away",
            home_roster={"3": "Aaron Russell"},
            away_roster={},
            home_roster_pos={"3": "OH"},
            away_roster_pos={},
        )
        self.assertEqual(row["team_name"], "Home")
        self.assertEqual(row["player_fullname"], "Aaron Russell")
        self.assertEqual(row["player_position"], "OH")
        self.assertEqual(row["startZone"], 4)
        self.assertEqual(row["endZone"], 1)
        self.assertEqual(row["hitType"], "jump")
        self.assertEqual(row["start_xy"], (1.0, 2.0))
        self.assertEqual(row["end_xy"], (5.0, 6.0))

    def test_exchange_context_picks_first_attack_after_reception(self):
        plays = pd.DataFrame(
            [
                {"setNumber": 1, "exchange_id": "ex1", "play_in_exchange": 1, "skill": "S", "team": "*", "effect": "", "point": "a", "home_setterAt": 1, "away_setterAt": 2},
                {"setNumber": 1, "exchange_id": "ex1", "play_in_exchange": 2, "skill": "R", "team": "a", "effect": "+", "point": "a", "home_setterAt": 1, "away_setterAt": 2},
                {"setNumber": 1, "exchange_id": "ex1", "play_in_exchange": 3, "skill": "E", "team": "a", "effect": "", "point": "a", "home_setterAt": 1, "away_setterAt": 2},
                {"setNumber": 1, "exchange_id": "ex1", "play_in_exchange": 4, "skill": "A", "team": "a", "effect": "#", "point": "a", "home_setterAt": 1, "away_setterAt": 2},
                {"setNumber": 1, "exchange_id": "ex1", "play_in_exchange": 5, "skill": "A", "team": "a", "effect": "=", "point": "a", "home_setterAt": 1, "away_setterAt": 2},
            ]
        )
        ctx = exchange_data.build_exchange_context_first_so_attack(plays, build_events_df_fn=_build_events_df_stub)
        self.assertEqual(len(ctx), 1)
        self.assertEqual(ctx.iloc[0]["so_team"], "a")
        self.assertEqual(ctx.iloc[0]["rx_effect"], "+")
        self.assertEqual(int(ctx.iloc[0]["so_attack_idx"]), 4)

    def test_exchange_context_handles_timeout_and_sub_inside_exchange(self):
        plays = pd.DataFrame(
            [
                {"setNumber": 1, "exchange_id": "ex1", "play_in_exchange": 1, "skill": "S", "team": "*", "effect": "", "point": "a", "home_setterAt": 1, "away_setterAt": 2},
                {"setNumber": 1, "exchange_id": "ex1", "play_in_exchange": 2, "skill": "R", "team": "a", "effect": "+", "point": "a", "home_setterAt": 1, "away_setterAt": 2},
                {"setNumber": 1, "exchange_id": "ex1", "play_in_exchange": 3, "skill": "TO", "team": "a", "effect": "", "point": "a", "home_setterAt": 1, "away_setterAt": 2},
                {"setNumber": 1, "exchange_id": "ex1", "play_in_exchange": 4, "skill": "SUB", "team": "*", "effect": "", "point": "a", "home_setterAt": 1, "away_setterAt": 2},
                {"setNumber": 1, "exchange_id": "ex1", "play_in_exchange": 5, "skill": "E", "team": "a", "effect": "", "point": "a", "home_setterAt": 1, "away_setterAt": 2},
                {"setNumber": 1, "exchange_id": "ex1", "play_in_exchange": 6, "skill": "A", "team": "a", "effect": "#", "point": "a", "home_setterAt": 1, "away_setterAt": 2},
                {"setNumber": 1, "exchange_id": "ex2", "play_in_exchange": 1, "skill": "S", "team": "a", "effect": "", "point": "*", "home_setterAt": 4, "away_setterAt": 5},
                {"setNumber": 1, "exchange_id": "ex2", "play_in_exchange": 2, "skill": "R", "team": "*", "effect": "#", "point": "*", "home_setterAt": 4, "away_setterAt": 5},
                {"setNumber": 1, "exchange_id": "ex2", "play_in_exchange": 3, "skill": "SUB", "team": "*", "effect": "", "point": "*", "home_setterAt": 4, "away_setterAt": 5},
                {"setNumber": 1, "exchange_id": "ex2", "play_in_exchange": 4, "skill": "A", "team": "*", "effect": "=", "point": "*", "home_setterAt": 4, "away_setterAt": 5},
                {"setNumber": 1, "exchange_id": "ex2", "play_in_exchange": 5, "skill": "A", "team": "*", "effect": "#", "point": "*", "home_setterAt": 4, "away_setterAt": 5},
            ]
        )
        ctx = exchange_data.build_exchange_context_first_so_attack(plays, build_events_df_fn=_build_events_df_stub)
        self.assertEqual(len(ctx), 2)

        ex1 = ctx[ctx["exchange_id"] == "ex1"].iloc[0]
        ex2 = ctx[ctx["exchange_id"] == "ex2"].iloc[0]

        self.assertEqual(ex1["so_team"], "a")
        self.assertEqual(ex1["rx_effect"], "+")
        self.assertEqual(int(ex1["so_attack_idx"]), 6)

        self.assertEqual(ex2["so_team"], "*")
        self.assertEqual(ex2["rx_effect"], "#")
        self.assertEqual(int(ex2["so_attack_idx"]), 4)

    def test_attack_read_counts_only_rec_hash_plus(self):
        plays = pd.DataFrame(
            [
                {"setNumber": 1, "exchange_id": "ex1", "play_in_exchange": 1, "skill": "S", "team": "*", "team_name": "Aluron", "effect": "", "point": "a", "home_setterAt": 5, "away_setterAt": 2},
                {"setNumber": 1, "exchange_id": "ex1", "play_in_exchange": 2, "skill": "R", "team": "a", "team_name": "Opp", "effect": "+", "point": "a", "home_setterAt": 5, "away_setterAt": 2},
                {"setNumber": 1, "exchange_id": "ex1", "play_in_exchange": 3, "skill": "E", "team": "a", "team_name": "Opp", "effect": "", "point": "a", "home_setterAt": 5, "away_setterAt": 2, "combination": "K1C3B", "targetAttacker": "B"},
                {"setNumber": 1, "exchange_id": "ex1", "play_in_exchange": 4, "skill": "A", "team": "a", "team_name": "Opp", "effect": "#", "point": "a", "home_setterAt": 5, "away_setterAt": 2, "combination": "X6", "targetAttacker": "B"},
                {"setNumber": 1, "exchange_id": "ex2", "play_in_exchange": 1, "skill": "S", "team": "*", "team_name": "Aluron", "effect": "", "point": "a", "home_setterAt": 5, "away_setterAt": 3},
                {"setNumber": 1, "exchange_id": "ex2", "play_in_exchange": 2, "skill": "R", "team": "a", "team_name": "Opp", "effect": "!", "point": "a", "home_setterAt": 5, "away_setterAt": 3},
                {"setNumber": 1, "exchange_id": "ex2", "play_in_exchange": 3, "skill": "E", "team": "a", "team_name": "Opp", "effect": "", "point": "a", "home_setterAt": 5, "away_setterAt": 3, "combination": "K1F3A", "targetAttacker": "F"},
                {"setNumber": 1, "exchange_id": "ex2", "play_in_exchange": 4, "skill": "A", "team": "a", "team_name": "Opp", "effect": "#", "point": "a", "home_setterAt": 5, "away_setterAt": 3, "combination": "X5", "targetAttacker": "F"},
            ]
        )
        snap = attack_read_data.top_command_attack_read_snapshot(
            plays,
            attack_team="Opp",
            attack_sym="a",
            context_kind="setter_block",
            build_events_df_fn=_build_events_df_stub,
        )
        self.assertEqual(snap["attempts"], 1)
        self.assertEqual(snap["value"], "K1 → B")
        self.assertEqual(snap["top_target"], "B")

    def test_serve_vs_receive_snapshot_extracts_single_exchange(self):
        plays = pd.DataFrame(
            [
                {"setNumber": 1, "exchange_id": "ex1", "play_in_exchange": 1, "skill": "S", "team": "*", "team_name": "Aluron", "player_number": "9", "player_fullname": "Bartosz Kwolek", "effect": "!", "endZone": 5, "serve_speed": 112.0, "point": "*", "score_home": 1, "score_away": 0, "home_setterAt": 1, "away_setterAt": 2},
                {"setNumber": 1, "exchange_id": "ex1", "play_in_exchange": 2, "skill": "R", "team": "a", "team_name": "Opp", "player_number": "21", "player_fullname": "Receiver", "effect": "+", "point": "*", "score_home": 1, "score_away": 0, "home_setterAt": 1, "away_setterAt": 2},
                {"setNumber": 1, "exchange_id": "ex1", "play_in_exchange": 3, "skill": "A", "team": "*", "team_name": "Aluron", "player_number": "3", "player_fullname": "Attacker", "effect": "#", "point": "*", "score_home": 1, "score_away": 0, "home_setterAt": 1, "away_setterAt": 2},
            ]
        )
        snap = exchange_data.serve_vs_receive_snapshot(plays, "Aluron", set_filter=[1])
        self.assertEqual(len(snap), 1)
        self.assertEqual(str(snap.iloc[0]["target_zone"]), "5")
        self.assertEqual(snap.iloc[0]["rx_effect"], "+")
        self.assertEqual(int(snap.iloc[0]["point_for_server"]), 1)

    def test_serve_vs_receive_snapshot_handles_timeout_sub_and_missing_cols(self):
        plays = pd.DataFrame(
            [
                {"setNumber": 1, "exchange_id": "ex1", "play_in_exchange": 1, "skill": "S", "team": "*", "team_name": "Aluron", "player_number": "9", "endZone": 1, "point": "*", "home_setterAt": 2, "away_setterAt": 5},
                {"setNumber": 1, "exchange_id": "ex1", "play_in_exchange": 2, "skill": "TO", "team": "*", "team_name": "Aluron", "point": "*", "home_setterAt": 2, "away_setterAt": 5},
                {"setNumber": 1, "exchange_id": "ex1", "play_in_exchange": 3, "skill": "R", "team": "a", "team_name": "Opp", "player_number": "21", "effect": "#", "point": "*", "home_setterAt": 2, "away_setterAt": 5},
                {"setNumber": 1, "exchange_id": "ex1", "play_in_exchange": 4, "skill": "SUB", "team": "a", "team_name": "Opp", "point": "*", "home_setterAt": 2, "away_setterAt": 5},
                {"setNumber": 1, "exchange_id": "ex1", "play_in_exchange": 5, "skill": "A", "team": "*", "team_name": "Aluron", "effect": "#", "point": "*", "home_setterAt": 2, "away_setterAt": 5},
            ]
        )
        snap = exchange_data.serve_vs_receive_snapshot(plays, "Aluron", set_filter=[1])
        self.assertEqual(len(snap), 1)
        self.assertEqual(str(snap.iloc[0]["target_zone"]), "1")
        self.assertEqual(snap.iloc[0]["rx_effect"], "#")
        self.assertEqual(int(snap.iloc[0]["point_for_server"]), 1)
        self.assertEqual(int(snap.iloc[0]["server_setterAt"]), 2)
        self.assertEqual(int(snap.iloc[0]["receiver_setterAt"]), 5)
        self.assertTrue(pd.isna(snap.iloc[0]["server_player"]))
        self.assertTrue(pd.isna(snap.iloc[0]["receiver_player"]))

    def test_attack_map_aggregations(self):
        attacks = pd.DataFrame(
            [
                {"startZone": 4, "endZone": 1, "effect": "#"},
                {"startZone": 4, "endZone": 1, "effect": "/"},
                {"startZone": 4, "endZone": 6, "effect": "#"},
                {"startZone": 3, "endZone": 1, "effect": "="},
            ]
        )
        route_agg = attack_map_data.build_attack_map_agg(attacks)
        end_agg = attack_map_data.build_attack_endzone_agg(attacks)
        route_41 = route_agg[(route_agg["startZone"] == 4) & (route_agg["endZone"] == 1)].iloc[0]
        end_1 = end_agg[end_agg["endZone"] == 1].iloc[0]
        self.assertEqual(int(route_41["attempts"]), 2)
        self.assertEqual(float(route_41["success_pct"]), 50.0)
        self.assertEqual(int(end_1["attempts"]), 3)

    def test_bench_context_builds_exchange_view_and_last_exchanges(self):
        d = pd.DataFrame(
            [
                {"setNumber": 1, "exchange_id": "ex1", "play_in_exchange": 1, "skill": "S", "team": "*", "point": "*", "home_setterAt": 2, "away_setterAt": 5},
                {"setNumber": 1, "exchange_id": "ex1", "play_in_exchange": 2, "skill": "TO", "team": "*", "point": "*", "home_setterAt": 2, "away_setterAt": 5},
                {"setNumber": 1, "exchange_id": "ex1", "play_in_exchange": 3, "skill": "A", "team": "*", "point": "*", "home_setterAt": 2, "away_setterAt": 5},
                {"setNumber": 1, "exchange_id": "ex2", "play_in_exchange": 1, "skill": "S", "team": "a", "point": "a", "home_setterAt": 3, "away_setterAt": 4},
                {"setNumber": 1, "exchange_id": "ex2", "play_in_exchange": 2, "skill": "SUB", "team": "a", "point": "a", "home_setterAt": 3, "away_setterAt": 4},
                {"setNumber": 1, "exchange_id": "ex2", "play_in_exchange": 3, "skill": "A", "team": "a", "point": "a", "home_setterAt": 3, "away_setterAt": 4},
            ]
        )
        exv = bench_context_data.build_exchange_view(d)
        self.assertEqual(len(exv), 2)
        self.assertEqual(exv.iloc[0]["exchange_id"], "ex1")
        self.assertEqual(exv.iloc[1]["exchange_id"], "ex2")
        self.assertEqual(exv.iloc[0]["skill"], "A")
        self.assertEqual(exv.iloc[1]["skill"], "A")

        ctx = bench_context_data.build_bench_context(
            d,
            set_filter_key=(1,),
            live_n=2,
            build_events_df_fn=_build_events_df_stub,
        )
        self.assertEqual(len(ctx["d_no_to"]), 4)
        self.assertEqual(len(ctx["exv"]), 2)
        self.assertEqual(len(ctx["ev"]), 2)
        self.assertEqual(ctx["last_exchanges"], ["ex1", "ex2"])

    def test_bench_snapshot_basic(self):
        d = pd.DataFrame(
            [
                {"setNumber": 1, "exchange_id": "ex1", "play_in_exchange": 1, "skill": "S", "team_name": "Aluron", "point": "*", "home_setterAt": 2, "away_setterAt": 5, "score_home": 24, "score_away": 23},
                {"setNumber": 1, "exchange_id": "ex1", "play_in_exchange": 2, "skill": "A", "team_name": "Aluron", "point": "*", "home_setterAt": 2, "away_setterAt": 5, "score_home": 25, "score_away": 23},
            ]
        )
        d_no_to = d.copy()
        exv = d.tail(1).copy()
        ev = pd.DataFrame(
            [
                {"exchange_id": "ex1", "setNumber": 1, "point": "*", "serving_team": "*", "receiving_team": "a", "home_setterAt": 2, "away_setterAt": 5}
            ]
        )
        so_df = pd.DataFrame([{"setterAt": 2, "attempts": 5, "wins": 3}])
        bp_df = pd.DataFrame([{"setterAt": 2, "attempts": 4, "wins": 2}])

        snap = bench_snapshot.build_bench_view_snapshot(
            d=d,
            d_no_to=d_no_to,
            exv=exv,
            ev=ev,
            last_exchanges=["ex1"],
            focus_team="Aluron",
            bench_scope="LIVE(12)",
            scalar_int=_scalar_int,
            scalar_float=_scalar_float,
            latest_score_fn=lambda df: (25, 23),
            team_symbol_from_name_fn=lambda df, team_name: "*" if team_name == "Aluron" else "a",
            build_events_df_fn=_build_events_df_stub,
            df_json_cached_fn=lambda df: df.to_json(orient="split"),
            build_events_df_cached_fn=lambda _json: ev,
            rotation_sideout_breakpoint_cached_fn=lambda _events_json, _team_sym: (so_df, bp_df),
            kpi_row_fn=lambda df_in, team_name=None: {"att_kill_pct": 50.0, "att_n": 4, "att_pts": 2, "att_err": 1, "srv_ace_pct": 5.0, "srv_n": 3, "srv_ace": 0, "srv_err": 1, "rx_pos_pct": 60.0, "rx_n": 5, "rx_pos": 3, "rx_err": 0, "rx_over": 0, "blk_pt_pct": 10.0, "blk_n": 2, "blk_pts": 0},
            momentum_last_points_fn=lambda df_in, n=10: pd.DataFrame([{"set": 1, "score": "25–23", "winner": "*"}]),
            phase_window_summary_fn=lambda ev_in, team_sym, n=6: {"so_wins": 2, "so_total": 3, "bp_wins": 1, "bp_total": 2},
            current_run_fn=lambda mm_df, team_sym: "+1",
            bench_hot_attacker_fn=lambda df_in, team_name: {"label": "#3 Russell", "attempts": 2, "kill_pct": 50.0, "eff_pct": 50.0},
            rotation_order_fn=bench_data.rotation_order,
            rotation_strength_fn=lambda r, so_map, bp_map: bench_data.rotation_strength(r, so_map, bp_map, scalar_float=_scalar_float),
            to_rot_map_fn=lambda x: bench_data.to_rot_map(x, scalar_int=_scalar_int, scalar_float=_scalar_float),
        )
        self.assertEqual(snap["team_sym"], "*")
        self.assertEqual(snap["phase_txt"], "BP")
        self.assertEqual(snap["rot_me"], 2)
        self.assertEqual(snap["rot_order"][0], 2)
        self.assertEqual(snap["hot_att"]["label"], "#3 Russell")

    def test_interset_attack_load_table_returns_top3(self):
        plays = pd.DataFrame(
            [
                {"setNumber": 2, "team_name": "Aluron", "skill": "A", "effect": "#", "player_fullname": "Aaron Russell", "player_number": "3"},
                {"setNumber": 2, "team_name": "Aluron", "skill": "A", "effect": "=", "player_fullname": "Aaron Russell", "player_number": "3"},
                {"setNumber": 2, "team_name": "Aluron", "skill": "A", "effect": "#", "player_fullname": "Bartosz Kwolek", "player_number": "2"},
                {"setNumber": 2, "team_name": "Aluron", "skill": "A", "effect": "#", "player_fullname": "Mateusz Bieniek", "player_number": "20"},
                {"setNumber": 2, "team_name": "Aluron", "skill": "A", "effect": "#", "player_fullname": "Karol Borkowski", "player_number": "5"},
            ]
        )
        tbl = dashboard_data.interset_attack_load_table(
            plays,
            team_name="Aluron",
            set_no=2,
            player_nr_lookup={},
            normalize_player_number_fn=lambda v: str(v),
            short_player_name_fn=lambda name: str(name).split()[-1],
        )
        self.assertEqual(len(tbl), 3)
        self.assertIn("Efektywność %", tbl.columns)

    def test_serve_plan_apply_and_drift_table(self):
        snap = pd.DataFrame(
            [
                {
                    "exchange_id": "ex1",
                    "server_no": "9",
                    "server_player": "Bartosz Kwolek",
                    "target_zone": 5,
                    "receiver_setterAt": 1,
                    "rx_effect": "-",
                    "point_for_server": 1,
                },
                {
                    "exchange_id": "ex2",
                    "server_no": "9",
                    "server_player": "Bartosz Kwolek",
                    "target_zone": 5,
                    "receiver_setterAt": 1,
                    "rx_effect": "+",
                    "point_for_server": 0,
                },
                {
                    "exchange_id": "ex3",
                    "server_no": "9",
                    "server_player": "Bartosz Kwolek",
                    "target_zone": 1,
                    "receiver_setterAt": 2,
                    "rx_effect": "/",
                    "point_for_server": 1,
                },
            ]
        )
        plan = pd.DataFrame(
            [
                {
                    "Nr": "9",
                    "Zawodnik": "Bartosz Kwolek",
                    "Plan stref": "5",
                    "Rotacje": "1",
                    "Min zgodność %": 65,
                    "Uwagi": "",
                }
            ]
        )
        snap_plan = serve_plan_data.apply_serve_plan_to_snapshot(snap, plan)
        drift = serve_plan_data.serve_pattern_drift_table(snap_plan, min_n=2)

        self.assertEqual(int(snap_plan["plan_found"].sum()), 3)
        self.assertEqual(int(pd.to_numeric(snap_plan["in_plan_zone_scoped"], errors="coerce").fillna(-1).eq(1).sum()), 2)
        self.assertEqual(len(drift), 1)
        self.assertEqual(drift.iloc[0]["Nr"], "9")
        self.assertEqual(drift.iloc[0]["Plan stref"], "5")
        self.assertEqual(int(drift.iloc[0]["Próby (rot)"]), 2)
        self.assertEqual(float(drift.iloc[0]["Zgodność %"]), 100.0)
        self.assertEqual(drift.iloc[0]["Status"], "OK")

    def test_serve_rotation_mismatch_table_flags_bad_rotation(self):
        snap = pd.DataFrame(
            [
                {
                    "exchange_id": "ex1",
                    "server_no": "9",
                    "server_player": "Bartosz Kwolek",
                    "target_zone": 5,
                    "receiver_setterAt": 1,
                    "rx_effect": "-",
                    "point_for_server": 1,
                },
                {
                    "exchange_id": "ex2",
                    "server_no": "9",
                    "server_player": "Bartosz Kwolek",
                    "target_zone": 5,
                    "receiver_setterAt": 1,
                    "rx_effect": "+",
                    "point_for_server": 0,
                },
                {
                    "exchange_id": "ex3",
                    "server_no": "9",
                    "server_player": "Bartosz Kwolek",
                    "target_zone": 1,
                    "receiver_setterAt": 2,
                    "rx_effect": "/",
                    "point_for_server": 1,
                },
                {
                    "exchange_id": "ex4",
                    "server_no": "9",
                    "server_player": "Bartosz Kwolek",
                    "target_zone": 1,
                    "receiver_setterAt": 2,
                    "rx_effect": "=",
                    "point_for_server": 1,
                },
            ]
        )
        plan = pd.DataFrame(
            [
                {
                    "Nr": "9",
                    "Zawodnik": "Bartosz Kwolek",
                    "Plan stref": "5",
                    "Rotacje": "1,2",
                    "Min zgodność %": 65,
                    "Uwagi": "",
                }
            ]
        )
        snap_plan = serve_plan_data.apply_serve_plan_to_snapshot(snap, plan)
        mismatch = serve_plan_data.serve_rotation_mismatch_table(snap_plan, min_n=2)

        self.assertEqual(len(mismatch), 2)
        self.assertEqual(int(mismatch.iloc[0]["Rotacja Rec."]), 2)
        self.assertEqual(float(mismatch.iloc[0]["Zgodność %"]), 0.0)
        self.assertEqual(mismatch.iloc[0]["Status"], "ALERT")
        self.assertEqual(int(mismatch.iloc[1]["Rotacja Rec."]), 1)
        self.assertEqual(float(mismatch.iloc[1]["Zgodność %"]), 100.0)
        self.assertEqual(mismatch.iloc[1]["Status"], "OK")

    def test_setter_base_signature_and_parser(self):
        base, typ, zone, sub = setter_base_data.parse_setter_base_signature_text("K1C3B")
        self.assertEqual(base, "K1")
        self.assertEqual(typ, "C")
        self.assertEqual(zone, 3)
        self.assertEqual(sub, "B")
        self.assertEqual(setter_base_data.setter_base_token("K1C3B"), "K1")

        sig_direct = setter_base_data.setter_base_signature(
            base="K1",
            target_attacker="middle",
            start_zone="3",
            start_subzone="B",
        )
        self.assertEqual(sig_direct, "K1C3B")

        sig_from_text = setter_base_data.setter_base_signature(
            base=None,
            target_attacker=None,
            start_zone=None,
            start_subzone=None,
            text_candidates=["noise", "K7F3A"],
        )
        self.assertEqual(sig_from_text, "K7F3A")


if __name__ == "__main__":
    unittest.main()
