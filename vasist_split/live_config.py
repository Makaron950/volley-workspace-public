from __future__ import annotations


TOP_BAR_DEFAULTS = {
    "recent_window": 6,
    "hot_attacks_window": 8,
    "weak_rx_min": 3,
}


TOP_BAR_THRESHOLDS = {
    "my_so_good_pct": 55.0,
    "my_so_warn_pct": 40.0,
    "opp_so_good_pct": 40.0,
    "opp_so_warn_pct": 55.0,
    "bp_good_pct": 34.0,
    "bp_warn_pct": 17.0,
    "hot_eff_good_pct": 35.0,
    "hot_eff_warn_pct": 20.0,
    "hot_success_good_pct": 55.0,
    "weak_rx_good_pct": 40.0,
    "weak_rx_warn_pct": 55.0,
    "attack_read_base_warn_pct": 55.0,
    "attack_read_target_warn_pct": 45.0,
    "alert_min_total": 4,
    "alert_min_rx_attempts": 3,
    "alert_min_hot_attempts": 3,
    "alert_my_so_bad_pct": 40.0,
    "alert_opp_so_bad_pct": 55.0,
    "alert_bp_bad_pct": 17.0,
    "alert_weak_rx_good_pct": 45.0,
    "alert_hot_eff_good_pct": 30.0,
}


ATTACK_READ_THRESHOLDS = {
    "min_attempts_for_hint": 4,
    "avoid_opp_share_pct": 12.0,
    "opp_active_target_pct": 30.0,
    "mb_first_target_pct": 30.0,
    "pipe_live_target_pct": 25.0,
    "f_live_target_pct": 35.0,
}


INTERSET_THRESHOLDS = {
    "plus_so_pct": 55.0,
    "plus_bp_pct": 25.0,
    "plus_hot_eff_pct": 25.0,
    "plus_hot_attempts": 3,
    "plus_serve_pct": 20.0,
    "plus_serve_attempts": 4,
    "serve_zone_min_attempts": 3,
    "plus_weak_rx_pct": 45.0,
    "plus_weak_rx_attempts": 3,
    "combo_min_attempts": 2,
    "alarm_opp_so_pct": 55.0,
    "alarm_opp_so_attempts": 4,
    "alarm_my_so_pct": 45.0,
    "alarm_my_so_attempts": 4,
    "alarm_bp_pct": 17.0,
    "alarm_bp_attempts": 4,
    "alarm_opp_run": 4,
}


PLAN_REALITY_THRESHOLDS = {
    "good_adherence_pct": 65.0,
    "warn_adherence_pct": 50.0,
    "good_weak_rx_pct": 40.0,
    "warn_weak_rx_pct": 55.0,
    "warn_rotation_delta_pp": -5.0,
    "bad_rotation_delta_pp": -12.0,
    "warn_drift_delta_pp": 0.0,
    "bad_drift_delta_pp": -10.0,
    "min_scoped_attempts": 4,
}
