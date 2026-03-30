import unittest

from vsm_linter import _build_exchange_lookup, format_issue, format_issue_details, lint_vsm_data


def _wrap_exchange(plays, *, score=None):
    return {
        "scout": {
            "sets": [
                {
                    "events": [
                        {
                            "_id": "ev-1",
                            "score": score or {"home": 0, "away": 0},
                            "exchange": {
                                "point": "*",
                                "plays": plays,
                            },
                        }
                    ]
                }
            ]
        }
    }


def _wrap_set_events(events):
    return {"scout": {"sets": [{"events": events}]}}


def _wrap_set_events_with_team_meta(events, *, home_players=None, away_players=None):
    data = _wrap_set_events(events)
    data["team"] = {
        "home": {"players": home_players or []},
        "away": {"players": away_players or []},
    }
    return data


def _wrap_exchange_with_team_meta(plays, *, home_players=None, away_players=None, lineup=None):
    data = _wrap_exchange(plays)
    data["team"] = {
        "home": {"players": home_players or []},
        "away": {"players": away_players or []},
    }
    if lineup is not None:
        data["scout"]["sets"][0]["events"][0]["lineup"] = lineup
    return data


class VsmLinterTests(unittest.TestCase):
    def _issue_ids(self, result):
        return [issue.rule_id for issue in result.issues]

    def test_warns_when_non_terminal_serve_is_not_followed_by_receive(self):
        data = _wrap_exchange(
            [
                {"team": "*", "skill": "S", "effect": "+", "code": "9SQ"},
                {"team": "a", "skill": "E", "effect": "+", "code": "aE"},
            ]
        )

        result = lint_vsm_data(data)

        self.assertIn("serve-followed-by-receive", self._issue_ids(result))

    def test_accepts_attack_when_combination_is_in_custom_field(self):
        data = _wrap_exchange(
            [
                {"team": "*", "skill": "S", "effect": "+", "code": "9SQ"},
                {"team": "a", "skill": "R", "effect": "+", "code": "aR"},
                {"team": "a", "skill": "A", "effect": "-", "code": "14A", "custom": "tempo X5"},
            ]
        )

        result = lint_vsm_data(data)

        self.assertEqual(result.issues, ())

    def test_warns_when_exchange_does_not_start_with_serve(self):
        data = _wrap_exchange(
            [
                {"team": "a", "skill": "E", "effect": "=", "code": "a11E="},
            ]
        )

        result = lint_vsm_data(data)

        self.assertIn("exchange-starts-with-serve", self._issue_ids(result))

    def test_warns_when_reception_is_followed_by_other_team_action(self):
        data = _wrap_exchange(
            [
                {"team": "*", "skill": "S", "effect": "-", "code": "9SQ"},
                {"team": "a", "skill": "R", "effect": "#", "code": "aR"},
                {"team": "*", "skill": "E", "effect": "+", "code": "*E"},
            ]
        )

        result = lint_vsm_data(data)

        self.assertIn("receive-followed-by-offense", self._issue_ids(result))

    def test_warns_when_set_is_not_followed_by_same_team_attack(self):
        data = _wrap_exchange(
            [
                {"team": "*", "skill": "S", "effect": "-", "code": "9SQ"},
                {"team": "a", "skill": "R", "effect": "+", "code": "aR"},
                {"team": "a", "skill": "E", "effect": "+", "code": "aE"},
                {"team": "*", "skill": "B", "effect": "=", "code": "*B="},
            ]
        )

        result = lint_vsm_data(data)

        self.assertIn("set-followed-by-attack", self._issue_ids(result))

    def test_reports_attack_without_combination(self):
        data = _wrap_exchange(
            [
                {"team": "*", "skill": "S", "effect": "+", "code": "9SQ"},
                {"team": "a", "skill": "R", "effect": "+", "code": "aR"},
                {"team": "a", "skill": "A", "effect": "-", "code": "14A"},
            ]
        )

        result = lint_vsm_data(data)

        self.assertIn("attack-requires-combination", self._issue_ids(result))

    def test_reports_illegal_middle_blocker_combo(self):
        data = _wrap_exchange_with_team_meta(
            [
                {"team": "*", "skill": "S", "effect": "+", "code": "9SQ"},
                {"team": "a", "skill": "R", "effect": "+", "code": "aR"},
                {"team": "a", "skill": "E", "effect": "+", "code": "aE"},
                {"team": "a", "player": "15", "skill": "A", "effect": "#", "code": "15X65."},
            ],
            away_players=[{"shirtNumber": 15, "position": 3}],
            lineup={"away": {"setterAt": 1}, "home": {"setterAt": 4}},
        )
        data["scout"]["sets"][0]["events"][0]["exchange"]["point"] = "a"

        result = lint_vsm_data(data)

        self.assertIn("middle-blocker-illegal-combo", self._issue_ids(result))

    def test_reports_illegal_opposite_rotation_combo(self):
        data = _wrap_exchange_with_team_meta(
            [
                {"team": "*", "skill": "S", "effect": "+", "code": "9SQ"},
                {"team": "a", "skill": "R", "effect": "+", "code": "aR"},
                {"team": "a", "skill": "E", "effect": "+", "code": "aE"},
                {"team": "a", "player": "21", "skill": "A", "effect": "#", "code": "21X81."},
            ],
            away_players=[{"shirtNumber": 21, "position": 2}],
            lineup={"away": {"setterAt": 6}, "home": {"setterAt": 4}},
        )
        data["scout"]["sets"][0]["events"][0]["exchange"]["point"] = "a"

        result = lint_vsm_data(data)

        self.assertIn("opposite-illegal-x8-for-rotation", self._issue_ids(result))

    def test_warns_when_attack_bang_chain_is_broken(self):
        data = _wrap_exchange(
            [
                {"team": "*", "skill": "S", "effect": "+", "code": "9SQ"},
                {"team": "a", "skill": "R", "effect": "+", "code": "aR"},
                {"team": "a", "skill": "E", "effect": "+", "code": "aE"},
                {"team": "a", "skill": "A", "effect": "!", "code": "21X81."},
                {"team": "*", "skill": "B", "effect": "+", "code": "*B+"},
            ]
        )

        result = lint_vsm_data(data)

        self.assertIn("attack-bang-requires-block-bang", self._issue_ids(result))

    def test_scans_whole_exchange_for_attack_block_conflict(self):
        data = _wrap_exchange(
            [
                {"team": "*", "skill": "S", "effect": "+", "code": "9SQ"},
                {"team": "a", "skill": "R", "effect": "+", "code": "aR"},
                {"team": "a", "skill": "E", "effect": "+", "code": "aE"},
                {"team": "a", "skill": "A", "effect": "#", "code": "14X5A"},
                {"team": "*", "skill": "D", "effect": "+", "code": "7D"},
                {"team": "*", "skill": "B", "effect": "#", "code": "7B"},
            ]
        )

        result = lint_vsm_data(data)

        self.assertIn("attack-block-conflict", self._issue_ids(result))

    def test_reports_point_mismatch_for_terminal_attack(self):
        data = _wrap_exchange(
            [
                {"team": "*", "skill": "S", "effect": "+", "code": "9SQ"},
                {"team": "a", "skill": "R", "effect": "+", "code": "aR"},
                {"team": "a", "skill": "E", "effect": "+", "code": "aE"},
                {"team": "a", "skill": "A", "effect": "#", "code": "14X5A"},
            ]
        )
        data["scout"]["sets"][0]["events"][0]["exchange"]["point"] = "*"

        result = lint_vsm_data(data)

        self.assertIn("terminal-action-matches-point", self._issue_ids(result))

    def test_report_line_includes_score(self):
        data = _wrap_set_events(
            [
                {
                    "_id": "ev-0",
                    "score": {"home": 17, "away": 17},
                    "exchange": {
                        "point": "",
                        "plays": [
                            {"team": "*", "player": "9", "skill": "S", "effect": "+", "code": "9SQ"},
                            {"team": "a", "player": "6", "skill": "R", "effect": "+", "code": "6R+"},
                            {"team": "a", "player": "11", "skill": "A", "effect": "-", "code": "11X5A"},
                        ],
                    },
                },
                {
                    "_id": "ev-1",
                    "score": {"home": 18, "away": 17},
                    "exchange": {
                        "point": "*",
                        "plays": [
                            {"team": "a", "player": "15", "skill": "E", "effect": "+", "code": "15E+"},
                        ],
                    },
                },
            ]
        )

        result = lint_vsm_data(data)

        line = format_issue(result.issues[-1])
        self.assertIn("wynik 18:17", line)
        self.assertIn("druzyna away (a)", line)
        self.assertIn("zawodnik 15", line)
        self.assertIn("code 15E+", line)

    def test_issue_details_include_full_exchange_context(self):
        data = _wrap_set_events(
            [
                {
                    "_id": "ev-0",
                    "score": {"home": 17, "away": 17},
                    "exchange": {
                        "point": "",
                        "plays": [
                            {"team": "*", "player": "9", "skill": "S", "effect": "+", "code": "9SQ"},
                            {"team": "a", "player": "6", "skill": "R", "effect": "+", "code": "6R+"},
                            {"team": "a", "player": "11", "skill": "A", "effect": "-", "code": "11X5A"},
                        ],
                    },
                },
                {
                    "_id": "ev-1",
                    "score": {"home": 18, "away": 17},
                    "exchange": {
                        "point": "*",
                        "plays": [
                            {"team": "*", "player": "9", "skill": "S", "effect": "+", "code": "9SQ"},
                            {"team": "a", "player": "6", "skill": "E", "effect": "+", "code": "6E+"},
                        ],
                    },
                },
            ]
        )

        result = lint_vsm_data(data)
        exchange_lookup = _build_exchange_lookup(data)
        details = format_issue_details(result.issues[0], exchange_lookup[(1, 2)])

        self.assertIn("Pelna wymiana:", details)
        self.assertIn("-> [1] | home (*) | nr 9 | skill S | effect + | code 9SQ", details)
        self.assertIn("[2] | away (a) | nr 6 | skill E | effect + | code 6E+", details)

    def test_reports_invalid_score_flow_between_events(self):
        data = _wrap_set_events(
            [
                {
                    "_id": "ev-1",
                    "score": {"home": 1, "away": 0},
                    "lineup": {"home": {"setterAt": 1}, "away": {"setterAt": 6}},
                    "exchange": {
                        "point": "*",
                        "plays": [{"team": "*", "skill": "S", "effect": "#", "code": "9SQ#"}],
                    },
                },
                {
                    "_id": "ev-2",
                    "score": {"home": 1, "away": 2},
                    "lineup": {"home": {"setterAt": 1}, "away": {"setterAt": 5}},
                    "exchange": {
                        "point": "a",
                        "plays": [{"team": "a", "skill": "S", "effect": "#", "code": "a21SQ#"}],
                    },
                },
            ]
        )

        result = lint_vsm_data(data)

        self.assertIn("score-progression", self._issue_ids(result))

    def test_reports_invalid_rotation_consistency(self):
        data = _wrap_set_events(
            [
                {
                    "_id": "ev-1",
                    "score": {"home": 0, "away": 1},
                    "lineup": {"home": {"setterAt": 1}, "away": {"setterAt": 6}},
                    "exchange": {
                        "point": "a",
                        "plays": [{"team": "*", "skill": "S", "effect": "=", "code": "9SQ="}],
                    },
                },
                {
                    "_id": "ev-2",
                    "score": {"home": 0, "away": 2},
                    "lineup": {"home": {"setterAt": 1}, "away": {"setterAt": 6}},
                    "exchange": {
                        "point": "a",
                        "plays": [{"team": "*", "skill": "S", "effect": "#", "code": "9SQ#"}],
                    },
                },
            ]
        )

        result = lint_vsm_data(data)

        self.assertIn("rotation-consistency", self._issue_ids(result))

    def test_reports_wrong_setter_assignment_after_double_substitution(self):
        data = _wrap_set_events_with_team_meta(
            [
                {
                    "_id": "sub-1",
                    "lineup": {"home": {"positions": {"1": 2, "6": 1}, "setterAt": 6}},
                    "substitution": {"team": "*", "playerIn": 11, "playerOut": 2},
                },
                {
                    "_id": "sub-2",
                    "lineup": {"home": {"positions": {"1": 12, "6": 11}, "setterAt": 1}},
                    "score": {"home": 20, "away": 18},
                    "substitution": {"team": "*", "playerIn": 12, "playerOut": 1},
                },
            ],
            home_players=[
                {"shirtNumber": 1, "position": 4},
                {"shirtNumber": 2, "position": 2},
                {"shirtNumber": 11, "position": 4},
                {"shirtNumber": 12, "position": 2},
            ],
        )

        result = lint_vsm_data(data)

        self.assertIn("double-substitution-setter-assignment", self._issue_ids(result))

    def test_accepts_correct_setter_assignment_after_double_substitution(self):
        data = _wrap_set_events_with_team_meta(
            [
                {
                    "_id": "sub-1",
                    "lineup": {"home": {"positions": {"1": 2, "6": 1}, "setterAt": 6}},
                    "substitution": {"team": "*", "playerIn": 11, "playerOut": 2},
                },
                {
                    "_id": "sub-2",
                    "lineup": {"home": {"positions": {"1": 12, "6": 11}, "setterAt": 6}},
                    "score": {"home": 20, "away": 18},
                    "substitution": {"team": "*", "playerIn": 12, "playerOut": 1},
                },
            ],
            home_players=[
                {"shirtNumber": 1, "position": 4},
                {"shirtNumber": 2, "position": 2},
                {"shirtNumber": 11, "position": 4},
                {"shirtNumber": 12, "position": 2},
            ],
        )

        result = lint_vsm_data(data)

        self.assertNotIn("double-substitution-setter-assignment", self._issue_ids(result))

    def test_supports_nested_content_scout_sets_shape(self):
        data = {
            "content": {
                "scout": {
                    "sets": [
                        {
                            "events": [
                                {
                                    "exchange": {
                                        "plays": [
                                            {"team": "*", "skill": "S", "effect": "=", "code": "9SE"}
                                        ]
                                    }
                                }
                            ]
                        }
                    ]
                }
            }
        }

        result = lint_vsm_data(data)

        self.assertEqual(result.issues, ())
        self.assertEqual(result.sets_checked, 1)
        self.assertEqual(result.exchanges_checked, 1)


if __name__ == "__main__":
    unittest.main()
