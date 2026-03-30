from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import traceback
from collections import Counter
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from typing import Any, Callable, Iterable


DEFAULT_TERMINAL_SERVE_EFFECTS = frozenset({"#", "=", "A"})
DEFAULT_RECEIVE_SKILLS = frozenset({"R"})
DEFAULT_ADMIN_SKILLS = frozenset({"", "SUB", "SUBSTITUTION", "T", "TO", "TIMEOUT"})
ROLE_NAME_BY_ID = {
    0: "L",
    1: "OH",
    2: "OPP",
    3: "MB",
    4: "S",
}
ILLEGAL_MIDDLE_BLOCKER_COMBOS = frozenset({"X5", "X6", "X8"})
OPPOSITE_ILLEGAL_X6_SETTER_AT = frozenset({2, 3, 4})
OPPOSITE_ILLEGAL_X8_SETTER_AT = frozenset({1, 5, 6})
DEFAULT_COMBO_TOKENS = (
    "XP",
    "XB",
    "XC",
    "X1",
    "X2",
    "X5",
    "X6",
    "X7",
    "X8",
    "V5",
    "V6",
    "V8",
    "VC",
    "PP",
    "PR",
    "KE",
    "K1",
    "K2",
    "K7",
)


class VsmLintError(Exception):
    """Raised when a VSM file cannot be loaded or parsed."""


@dataclass(frozen=True)
class LinterConfig:
    terminal_serve_effects: frozenset[str] = DEFAULT_TERMINAL_SERVE_EFFECTS
    receive_skills: frozenset[str] = DEFAULT_RECEIVE_SKILLS
    admin_skills: frozenset[str] = DEFAULT_ADMIN_SKILLS
    combo_tokens: tuple[str, ...] = DEFAULT_COMBO_TOKENS


@dataclass(frozen=True)
class ExchangeContext:
    set_number: int
    event_index: int
    exchange_id: str | None
    point: str | None
    score_home: int | None
    score_away: int | None
    plays: tuple[dict[str, Any], ...]
    lineup: dict[str, Any]
    player_roles: dict[tuple[str, str], str]


@dataclass(frozen=True)
class LintIssue:
    rule_id: str
    severity: str
    message: str
    set_number: int | None = None
    event_index: int | None = None
    play_index: int | None = None
    exchange_id: str | None = None
    skill: str = ""
    effect: str = ""
    code: str = ""
    player: str = ""
    team: str = ""
    score_home: int | None = None
    score_away: int | None = None
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class LintResult:
    source: str | None
    issues: tuple[LintIssue, ...]
    sets_checked: int
    exchanges_checked: int

    @property
    def has_issues(self) -> bool:
        return bool(self.issues)

    @property
    def error_count(self) -> int:
        return sum(1 for issue in self.issues if issue.severity in {"ERROR", "CRITICAL"})

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "sets_checked": self.sets_checked,
            "exchanges_checked": self.exchanges_checked,
            "issues": [issue.to_dict() for issue in self.issues],
        }


ExchangeRuleFn = Callable[[ExchangeContext, LinterConfig], list[LintIssue]]
SequenceRuleFn = Callable[[tuple[ExchangeContext, ...], LinterConfig], list[LintIssue]]
DataRuleFn = Callable[[dict[str, Any], LinterConfig], list[LintIssue]]
RuleFn = Callable[..., list[LintIssue]]


def _norm_skill(value: object) -> str:
    return str(value or "").strip().upper()


def _norm_effect(value: object) -> str:
    return str(value or "").strip().upper()


def _stringify(value: object) -> str:
    return str(value or "").strip()


def _opponent_team(team: object) -> str:
    return {"*": "a", "a": "*"}.get(_stringify(team), "")


def _number_variants(value: object) -> list[str]:
    text = _stringify(value)
    if not text:
        return []
    digits = re.sub(r"\D+", "", text)
    if not digits:
        digits = text
    try:
        number = int(digits)
    except Exception:
        number = None
    variants: list[str] = []
    for candidate in (
        digits,
        digits.lstrip("0") or "0",
        str(number) if number is not None else "",
        f"{number:02d}" if number is not None else "",
        f"{number:03d}" if number is not None else "",
    ):
        if candidate and candidate not in variants:
            variants.append(candidate)
    return variants


def _get_in(data: dict[str, Any], path: Iterable[str], default=None):
    cur: Any = data
    for key in path:
        if not isinstance(cur, dict) or key not in cur:
            return default
        cur = cur[key]
    return cur


def _to_int(value: object) -> int | None:
    if value is None:
        return None
    try:
        return int(str(value).strip())
    except Exception:
        return None


def _extract_sets(data: dict[str, Any]) -> list[dict[str, Any]]:
    raw_sets = (
        _get_in(data, ["scout", "sets"], [])
        or _get_in(data, ["content", "scout", "sets"], [])
        or data.get("sets", [])
        or []
    )
    return [set_obj for set_obj in raw_sets if isinstance(set_obj, dict)]


def _build_player_role_lookup(data: dict[str, Any]) -> dict[tuple[str, str], str]:
    lookup: dict[tuple[str, str], str] = {}
    team_root = data.get("team") or data.get("teams") or {}
    for side_name, team_symbol in (("home", "*"), ("away", "a")):
        roster = (team_root.get(side_name) or {}).get("players") or []
        for player in roster:
            if not isinstance(player, dict):
                continue
            role = ROLE_NAME_BY_ID.get(player.get("position"))
            if not role:
                continue
            for variant in _number_variants(player.get("shirtNumber")):
                lookup[(team_symbol, variant)] = role
    return lookup


def _iter_exchanges(data: dict[str, Any]) -> Iterable[ExchangeContext]:
    player_roles = _build_player_role_lookup(data)
    for set_number, set_obj in enumerate(_extract_sets(data), start=1):
        events = set_obj.get("events") or []
        for event_index, event in enumerate(events, start=1):
            if not isinstance(event, dict):
                continue
            exchange = event.get("exchange") or {}
            plays = exchange.get("plays") or event.get("plays") or []
            rally_plays = tuple(play for play in plays if isinstance(play, dict))
            if not rally_plays:
                continue
            score = event.get("score") or {}
            yield ExchangeContext(
                set_number=set_number,
                event_index=event_index,
                exchange_id=_stringify(event.get("_id") or exchange.get("_id") or exchange.get("id")) or None,
                point=_stringify(exchange.get("point") or event.get("point")) or None,
                score_home=_to_int(score.get("home")),
                score_away=_to_int(score.get("away")),
                plays=rally_plays,
                lineup=event.get("lineup") or {},
                player_roles=player_roles,
            )


def _extract_combo_token(play: dict[str, Any], config: LinterConfig) -> str | None:
    combination = _stringify(play.get("combination")).upper()
    if combination:
        return combination

    sorted_tokens = sorted(config.combo_tokens, key=len, reverse=True)
    for field_name in ("code", "custom"):
        raw_value = play.get(field_name)
        if raw_value is None:
            continue
        text = str(raw_value).upper()
        parts = [part for part in re.split(r"[^A-Z0-9]+", text) if part]
        for part in parts:
            for token in sorted_tokens:
                if part.startswith(token):
                    return token
        for token in sorted_tokens:
            if token in text:
                return token
    return None


def _has_combo_metadata(play: dict[str, Any]) -> bool:
    return any(_stringify(play.get(field_name)) for field_name in ("combination", "code", "custom"))


def _team_side_from_symbol(team: object) -> str | None:
    team_symbol = _stringify(team)
    if team_symbol == "*":
        return "home"
    if team_symbol == "a":
        return "away"
    return None


def _format_team_label(team: object) -> str | None:
    team_symbol = _stringify(team)
    if not team_symbol:
        return None
    team_side = _team_side_from_symbol(team_symbol)
    if team_side is None:
        return team_symbol
    return f"{team_side} ({team_symbol})"


def _build_exchange_lookup(data: dict[str, Any]) -> dict[tuple[int, int], ExchangeContext]:
    return {(ctx.set_number, ctx.event_index): ctx for ctx in _iter_exchanges(data)}


def _iter_set_events(data: dict[str, Any]) -> Iterable[tuple[int, int, dict[str, Any]]]:
    for set_number, set_obj in enumerate(_extract_sets(data), start=1):
        for event_index, event in enumerate(set_obj.get("events") or [], start=1):
            if isinstance(event, dict):
                yield set_number, event_index, event


def _symbol_for_side(side: str) -> str | None:
    if side == "home":
        return "*"
    if side == "away":
        return "a"
    return None


def _rotate_setter_at(setter_at: int | None) -> int | None:
    if setter_at is None or setter_at < 1 or setter_at > 6:
        return None
    return 6 if setter_at == 1 else setter_at - 1


def _player_role(ctx: ExchangeContext, play: dict[str, Any]) -> str | None:
    team = _stringify(play.get("team"))
    for variant in _number_variants(play.get("player")):
        role = ctx.player_roles.get((team, variant))
        if role:
            return role
    return None


def _setter_at_for_team(ctx: ExchangeContext, team: object) -> int | None:
    side = _team_side_from_symbol(team)
    if side is None:
        return None
    team_lineup = ctx.lineup.get(side) or {}
    raw_value = team_lineup.get("setterAt") or ctx.lineup.get(f"{side}_setterAt")
    try:
        return int(raw_value)
    except Exception:
        return None


def _setter_at_for_side(ctx: ExchangeContext, side: str) -> int | None:
    try:
        return int(((ctx.lineup.get(side) or {}).get("setterAt")))
    except Exception:
        return None


def _serving_team(ctx: ExchangeContext, config: LinterConfig) -> str | None:
    _first_index, first_play = _next_rally_play(ctx, -1, config)
    if first_play is None:
        return None
    if _norm_skill(first_play.get("skill")) != "S":
        return None
    team = _stringify(first_play.get("team"))
    return team or None


def _player_role_from_lookup(
    player_roles: dict[tuple[str, str], str],
    team_symbol: str,
    player_number: object,
) -> str | None:
    for variant in _number_variants(player_number):
        role = player_roles.get((team_symbol, variant))
        if role:
            return role
    return None


def _should_validate_attack_combos(data: dict[str, Any], config: LinterConfig) -> tuple[bool, LintIssue | None]:
    total_attacks = 0
    recognized_attacks = 0
    attacks_with_metadata = 0

    for ctx in _iter_exchanges(data):
        for play in ctx.plays:
            if _norm_skill(play.get("skill")) != "A":
                continue
            total_attacks += 1
            if _has_combo_metadata(play):
                attacks_with_metadata += 1
            if _extract_combo_token(play, config):
                recognized_attacks += 1

    if total_attacks < 10:
        return True, None

    recognition_ratio = recognized_attacks / total_attacks if total_attacks else 0.0
    if attacks_with_metadata == 0 or recognition_ratio < 0.10:
        issue = LintIssue(
            rule_id="attack-combo-validation-skipped",
            severity="INFO",
            message=(
                "Walidacja kombinacji ataku zostala pominieta, bo plik nie zawiera "
                "wystarczajaco rozpoznawalnego kodowania combination/code/custom."
            ),
            details={
                "total_attacks": total_attacks,
                "attacks_with_metadata": attacks_with_metadata,
                "recognized_attacks": recognized_attacks,
                "recognition_ratio": round(recognition_ratio, 4),
            },
        )
        return False, issue
    return True, None


def _issue_with_context(issue: LintIssue, ctx: ExchangeContext) -> LintIssue:
    return replace(
        issue,
        set_number=issue.set_number if issue.set_number is not None else ctx.set_number,
        event_index=issue.event_index if issue.event_index is not None else ctx.event_index,
        exchange_id=issue.exchange_id if issue.exchange_id is not None else ctx.exchange_id,
        score_home=issue.score_home if issue.score_home is not None else ctx.score_home,
        score_away=issue.score_away if issue.score_away is not None else ctx.score_away,
    )


def _next_rally_play(ctx: ExchangeContext, start_index: int, config: LinterConfig) -> tuple[int | None, dict[str, Any] | None]:
    for index in range(start_index + 1, len(ctx.plays)):
        candidate = ctx.plays[index]
        if _norm_skill(candidate.get("skill")) in config.admin_skills:
            continue
        return index, candidate
    return None, None


def rule_serve_followed_by_receive(ctx: ExchangeContext, config: LinterConfig) -> list[LintIssue]:
    issues: list[LintIssue] = []
    for play_index, play in enumerate(ctx.plays, start=1):
        skill = _norm_skill(play.get("skill"))
        effect = _norm_effect(play.get("effect"))
        if skill != "S" or effect in config.terminal_serve_effects:
            continue

        next_index, next_play = _next_rally_play(ctx, play_index - 1, config)
        if next_play is None:
            issues.append(
                LintIssue(
                    rule_id="serve-followed-by-receive",
                    severity="WARNING",
                    message="Nieterminalna zagrywka nie ma kolejnej akcji w wymianie.",
                    set_number=ctx.set_number,
                    event_index=ctx.event_index,
                    play_index=play_index,
                    exchange_id=ctx.exchange_id,
                    skill=skill,
                    effect=effect,
                    code=_stringify(play.get("code")),
                    player=_stringify(play.get("player")),
                    team=_stringify(play.get("team")),
                )
            )
            continue

        next_skill = _norm_skill(next_play.get("skill"))
        same_team = _stringify(play.get("team")) and _stringify(play.get("team")) == _stringify(next_play.get("team"))
        if next_skill not in config.receive_skills or same_team:
            reason = (
                "Po zagrywce oczekiwano przyjecia (R) druzyny przeciwnej, "
                f"a znaleziono '{next_skill or '?'}'."
            )
            if same_team:
                reason += " Kolejna akcja ma tez ten sam znacznik druzyny."
            issues.append(
                LintIssue(
                    rule_id="serve-followed-by-receive",
                    severity="WARNING",
                    message=reason,
                    set_number=ctx.set_number,
                    event_index=ctx.event_index,
                    play_index=play_index,
                    exchange_id=ctx.exchange_id,
                    skill=skill,
                    effect=effect,
                    code=_stringify(play.get("code")),
                    player=_stringify(play.get("player")),
                    team=_stringify(play.get("team")),
                    details={
                        "next_play_index": next_index + 1 if next_index is not None else None,
                        "next_skill": next_skill,
                        "next_team": _stringify(next_play.get("team")),
                    },
                )
            )
    return issues


def rule_exchange_starts_with_serve(ctx: ExchangeContext, config: LinterConfig) -> list[LintIssue]:
    first_index, first_play = _next_rally_play(ctx, -1, config)
    if first_play is None:
        return []

    first_skill = _norm_skill(first_play.get("skill"))
    if first_skill == "S":
        return []

    return [
        LintIssue(
            rule_id="exchange-starts-with-serve",
            severity="WARNING",
            message=f"Wymiana zaczyna sie od '{first_skill or '?'}' zamiast od zagrywki (S).",
            set_number=ctx.set_number,
            event_index=ctx.event_index,
            play_index=(first_index + 1) if first_index is not None else None,
            exchange_id=ctx.exchange_id,
            skill=first_skill,
            effect=_norm_effect(first_play.get("effect")),
            code=_stringify(first_play.get("code")),
            player=_stringify(first_play.get("player")),
            team=_stringify(first_play.get("team")),
        )
    ]


def rule_receive_followed_by_offense(ctx: ExchangeContext, config: LinterConfig) -> list[LintIssue]:
    issues: list[LintIssue] = []
    for play_index, play in enumerate(ctx.plays, start=1):
        skill = _norm_skill(play.get("skill"))
        effect = _norm_effect(play.get("effect"))
        team = _stringify(play.get("team"))
        if skill != "R" or effect in {"=", "/"}:
            continue

        next_index, next_play = _next_rally_play(ctx, play_index - 1, config)
        next_skill = _norm_skill((next_play or {}).get("skill"))
        next_team = _stringify((next_play or {}).get("team"))
        if next_play is not None and next_team == team and next_skill in {"E", "A"}:
            continue

        issues.append(
            LintIssue(
                rule_id="receive-followed-by-offense",
                severity="WARNING",
                message=(
                    "Przyjecie nie przechodzi w wystawe albo atak tej samej druzyny. "
                    f"Nastepna akcja to '{next_skill or '?'}'."
                ),
                set_number=ctx.set_number,
                event_index=ctx.event_index,
                play_index=play_index,
                exchange_id=ctx.exchange_id,
                skill=skill,
                effect=effect,
                code=_stringify(play.get("code")),
                player=_stringify(play.get("player")),
                team=team,
                details={
                    "next_play_index": next_index + 1 if next_index is not None else None,
                    "next_skill": next_skill,
                    "next_team": next_team,
                },
            )
        )
    return issues


def rule_set_followed_by_attack(ctx: ExchangeContext, config: LinterConfig) -> list[LintIssue]:
    issues: list[LintIssue] = []
    for play_index, play in enumerate(ctx.plays, start=1):
        skill = _norm_skill(play.get("skill"))
        effect = _norm_effect(play.get("effect"))
        team = _stringify(play.get("team"))
        if skill != "E" or effect in {"=", "/"}:
            continue

        next_index, next_play = _next_rally_play(ctx, play_index - 1, config)
        next_skill = _norm_skill((next_play or {}).get("skill"))
        next_team = _stringify((next_play or {}).get("team"))
        if next_play is not None and next_team == team and next_skill in {"A", "F"}:
            continue

        issues.append(
            LintIssue(
                rule_id="set-followed-by-attack",
                severity="WARNING",
                message=(
                    "Wystawa nie przechodzi w atak albo freeball tej samej druzyny. "
                    f"Nastepna akcja to '{next_skill or '?'}'."
                ),
                set_number=ctx.set_number,
                event_index=ctx.event_index,
                play_index=play_index,
                exchange_id=ctx.exchange_id,
                skill=skill,
                effect=effect,
                code=_stringify(play.get("code")),
                player=_stringify(play.get("player")),
                team=team,
                details={
                    "next_play_index": next_index + 1 if next_index is not None else None,
                    "next_skill": next_skill,
                    "next_team": next_team,
                },
            )
        )
    return issues


def rule_middle_blocker_combo_restrictions(ctx: ExchangeContext, config: LinterConfig) -> list[LintIssue]:
    issues: list[LintIssue] = []
    for play_index, play in enumerate(ctx.plays, start=1):
        if _norm_skill(play.get("skill")) != "A":
            continue
        if _player_role(ctx, play) != "MB":
            continue
        combo = _extract_combo_token(play, config)
        if combo not in ILLEGAL_MIDDLE_BLOCKER_COMBOS:
            continue
        issues.append(
            LintIssue(
                rule_id="middle-blocker-illegal-combo",
                severity="ERROR",
                message=f"Srodkowy nie powinien atakowac kombinacja '{combo}'.",
                set_number=ctx.set_number,
                event_index=ctx.event_index,
                play_index=play_index,
                exchange_id=ctx.exchange_id,
                skill="A",
                effect=_norm_effect(play.get("effect")),
                code=_stringify(play.get("code")),
                player=_stringify(play.get("player")),
                team=_stringify(play.get("team")),
                details={"combo": combo, "player_role": "MB"},
            )
        )
    return issues


def rule_opposite_combo_matches_setter_rotation(ctx: ExchangeContext, config: LinterConfig) -> list[LintIssue]:
    issues: list[LintIssue] = []
    for play_index, play in enumerate(ctx.plays, start=1):
        if _norm_skill(play.get("skill")) != "A":
            continue
        if _player_role(ctx, play) != "OPP":
            continue

        combo = _extract_combo_token(play, config)
        setter_at = _setter_at_for_team(ctx, play.get("team"))
        if combo is None or setter_at is None:
            continue

        if combo == "X6" and setter_at in OPPOSITE_ILLEGAL_X6_SETTER_AT:
            issues.append(
                LintIssue(
                    rule_id="opposite-illegal-x6-for-rotation",
                    severity="ERROR",
                    message=f"Atakujacy nie powinien miec '{combo}' przy ustawieniu rozgrywajacego P{setter_at}.",
                    set_number=ctx.set_number,
                    event_index=ctx.event_index,
                    play_index=play_index,
                    exchange_id=ctx.exchange_id,
                    skill="A",
                    effect=_norm_effect(play.get("effect")),
                    code=_stringify(play.get("code")),
                    player=_stringify(play.get("player")),
                    team=_stringify(play.get("team")),
                    details={"combo": combo, "player_role": "OPP", "setter_at": setter_at},
                )
            )
        if combo == "X8" and setter_at in OPPOSITE_ILLEGAL_X8_SETTER_AT:
            issues.append(
                LintIssue(
                    rule_id="opposite-illegal-x8-for-rotation",
                    severity="ERROR",
                    message=f"Atakujacy nie powinien miec '{combo}' przy ustawieniu rozgrywajacego P{setter_at}.",
                    set_number=ctx.set_number,
                    event_index=ctx.event_index,
                    play_index=play_index,
                    exchange_id=ctx.exchange_id,
                    skill="A",
                    effect=_norm_effect(play.get("effect")),
                    code=_stringify(play.get("code")),
                    player=_stringify(play.get("player")),
                    team=_stringify(play.get("team")),
                    details={"combo": combo, "player_role": "OPP", "setter_at": setter_at},
                )
            )
    return issues


def rule_attack_requires_combination(ctx: ExchangeContext, config: LinterConfig) -> list[LintIssue]:
    issues: list[LintIssue] = []
    for play_index, play in enumerate(ctx.plays, start=1):
        if _norm_skill(play.get("skill")) != "A":
            continue
        combo = _extract_combo_token(play, config)
        if combo:
            continue
        has_metadata = _has_combo_metadata(play)
        issues.append(
            LintIssue(
                rule_id="attack-requires-combination",
                severity="WARNING" if has_metadata else "ERROR",
                message=(
                    "Atak nie ma rozpoznanej kombinacji w polach combination/code/custom."
                    if has_metadata
                    else "Atak nie ma zadnych danych combination/code/custom do sprawdzenia kombinacji."
                ),
                set_number=ctx.set_number,
                event_index=ctx.event_index,
                play_index=play_index,
                exchange_id=ctx.exchange_id,
                skill="A",
                effect=_norm_effect(play.get("effect")),
                code=_stringify(play.get("code")),
                player=_stringify(play.get("player")),
                team=_stringify(play.get("team")),
            )
        )
    return issues


def rule_attack_bang_block_defense_chain(ctx: ExchangeContext, config: LinterConfig) -> list[LintIssue]:
    issues: list[LintIssue] = []
    for play_index, play in enumerate(ctx.plays, start=1):
        if _norm_skill(play.get("skill")) != "A" or _norm_effect(play.get("effect")) != "!":
            continue

        attack_team = _stringify(play.get("team"))
        opp_team = _opponent_team(attack_team)
        block_index, block_play = _next_rally_play(ctx, play_index - 1, config)
        block_skill = _norm_skill((block_play or {}).get("skill"))
        block_effect = _norm_effect((block_play or {}).get("effect"))
        block_team = _stringify((block_play or {}).get("team"))

        if block_play is None or block_skill != "B" or block_effect != "!" or block_team != opp_team:
            issues.append(
                LintIssue(
                    rule_id="attack-bang-requires-block-bang",
                    severity="WARNING",
                    message="Po ataku z efektem '!' oczekiwano bloku rywala z efektem '!'.",
                    set_number=ctx.set_number,
                    event_index=ctx.event_index,
                    play_index=play_index,
                    exchange_id=ctx.exchange_id,
                    skill="A",
                    effect="!",
                    code=_stringify(play.get("code")),
                    player=_stringify(play.get("player")),
                    team=attack_team,
                    details={
                        "next_play_index": block_index + 1 if block_index is not None else None,
                        "next_skill": block_skill,
                        "next_effect": block_effect,
                        "next_team": block_team,
                    },
                )
            )
            continue

        defense_index, defense_play = _next_rally_play(ctx, block_index, config)
        defense_skill = _norm_skill((defense_play or {}).get("skill"))
        defense_effect = _norm_effect((defense_play or {}).get("effect"))
        defense_team = _stringify((defense_play or {}).get("team"))
        if defense_play is not None and defense_skill == "D" and defense_team == attack_team and defense_effect in {"!", "/"}:
            continue

        issues.append(
            LintIssue(
                rule_id="attack-bang-requires-defense-bang-or-slash",
                severity="WARNING",
                message="Po sekwencji A ! -> B ! oczekiwano obrony tej samej druzyny z efektem '!' albo '/'.",
                set_number=ctx.set_number,
                event_index=ctx.event_index,
                play_index=play_index,
                exchange_id=ctx.exchange_id,
                skill="A",
                effect="!",
                code=_stringify(play.get("code")),
                player=_stringify(play.get("player")),
                team=attack_team,
                details={
                    "defense_play_index": defense_index + 1 if defense_index is not None else None,
                    "defense_skill": defense_skill,
                    "defense_effect": defense_effect,
                    "defense_team": defense_team,
                },
            )
        )
    return issues


def _expected_point_winner(skill: str, effect: str, team: str) -> str | None:
    if team not in {"*", "a"}:
        return None
    if skill == "S" and effect == "#":
        return team
    if skill == "S" and effect == "=":
        return _opponent_team(team)
    if skill == "A" and effect == "#":
        return team
    if skill == "A" and effect in {"=", "/"}:
        return _opponent_team(team)
    if skill == "B" and effect == "#":
        return team
    if skill == "B" and effect == "=":
        return _opponent_team(team)
    return None


def rule_terminal_action_matches_point(ctx: ExchangeContext, config: LinterConfig) -> list[LintIssue]:
    del config
    point = _stringify(ctx.point)
    if point not in {"*", "a"}:
        return []

    issues: list[LintIssue] = []
    for play_index, play in enumerate(ctx.plays, start=1):
        skill = _norm_skill(play.get("skill"))
        effect = _norm_effect(play.get("effect"))
        team = _stringify(play.get("team"))
        expected_point = _expected_point_winner(skill, effect, team)
        if expected_point is None or expected_point == point:
            continue

        issues.append(
            LintIssue(
                rule_id="terminal-action-matches-point",
                severity="ERROR",
                message=(
                    "Efekt akcji konczacej nie zgadza sie z exchange.point. "
                    f"Oczekiwano punktu dla '{expected_point}', a w pliku jest '{point}'."
                ),
                set_number=ctx.set_number,
                event_index=ctx.event_index,
                play_index=play_index,
                exchange_id=ctx.exchange_id,
                skill=skill,
                effect=effect,
                code=_stringify(play.get("code")),
                player=_stringify(play.get("player")),
                team=team,
                details={"expected_point": expected_point, "actual_point": point},
            )
        )
    return issues


def rule_attack_block_conflict(ctx: ExchangeContext, config: LinterConfig) -> list[LintIssue]:
    del config
    issues: list[LintIssue] = []
    for play_index, play in enumerate(ctx.plays, start=1):
        if _norm_skill(play.get("skill")) != "A" or _norm_effect(play.get("effect")) != "#":
            continue
        attack_team = _stringify(play.get("team"))
        for later_index in range(play_index, len(ctx.plays)):
            later_play = ctx.plays[later_index]
            later_skill = _norm_skill(later_play.get("skill"))
            later_effect = _norm_effect(later_play.get("effect"))
            later_team = _stringify(later_play.get("team"))
            if later_skill == "B" and later_effect == "#" and later_team and later_team != attack_team:
                issues.append(
                    LintIssue(
                        rule_id="attack-block-conflict",
                        severity="CRITICAL",
                        message=(
                            "W jednej wymianie wykryto punktowy atak i pozniejszy punktowy blok rywala. "
                            "To wskazuje na niespojny zapis."
                        ),
                        set_number=ctx.set_number,
                        event_index=ctx.event_index,
                        play_index=play_index,
                        exchange_id=ctx.exchange_id,
                        skill="A",
                        effect="#",
                        code=_stringify(play.get("code")),
                        player=_stringify(play.get("player")),
                        team=attack_team,
                        details={
                            "conflicting_play_index": later_index + 1,
                            "conflicting_team": later_team,
                            "conflicting_code": _stringify(later_play.get("code")),
                        },
                    )
                )
                break
    return issues


def rule_score_progression(contexts: tuple[ExchangeContext, ...], config: LinterConfig) -> list[LintIssue]:
    del config
    issues: list[LintIssue] = []
    previous_score_by_set: dict[int, tuple[int, int] | None] = {}

    for ctx in contexts:
        current_score = (
            None
            if ctx.score_home is None or ctx.score_away is None
            else (ctx.score_home, ctx.score_away)
        )
        previous_score = previous_score_by_set.get(ctx.set_number, (0, 0))
        point = _stringify(ctx.point)

        if current_score is not None and previous_score is not None and point in {"*", "a"}:
            if previous_score == (0, 0) and current_score == (0, 0):
                previous_score_by_set[ctx.set_number] = current_score
                continue
            actual_delta = (
                current_score[0] - previous_score[0],
                current_score[1] - previous_score[1],
            )
            expected_delta = (1, 0) if point == "*" else (0, 1)
            if actual_delta != expected_delta:
                issues.append(
                    LintIssue(
                        rule_id="score-progression",
                        severity="ERROR",
                        message=(
                            "Wynik nie przeszedl o 1 punkt dla zwyciezcy wymiany. "
                            f"Oczekiwano zmiany {expected_delta[0]}:{expected_delta[1]}, "
                            f"a jest {actual_delta[0]}:{actual_delta[1]}."
                        ),
                        set_number=ctx.set_number,
                        event_index=ctx.event_index,
                        exchange_id=ctx.exchange_id,
                        team=point,
                        score_home=ctx.score_home,
                        score_away=ctx.score_away,
                        details={
                            "previous_score_home": previous_score[0],
                            "previous_score_away": previous_score[1],
                            "current_score_home": current_score[0],
                            "current_score_away": current_score[1],
                            "expected_delta_home": expected_delta[0],
                            "expected_delta_away": expected_delta[1],
                            "actual_delta_home": actual_delta[0],
                            "actual_delta_away": actual_delta[1],
                        },
                    )
                )

        previous_score_by_set[ctx.set_number] = current_score

    return issues


def rule_rotation_consistency(contexts: tuple[ExchangeContext, ...], config: LinterConfig) -> list[LintIssue]:
    issues: list[LintIssue] = []
    previous_by_set: dict[int, ExchangeContext] = {}

    for ctx in contexts:
        previous_ctx = previous_by_set.get(ctx.set_number)
        previous_by_set[ctx.set_number] = ctx
        if previous_ctx is None:
            continue
        if ctx.event_index != previous_ctx.event_index + 1:
            continue

        previous_server = _serving_team(previous_ctx, config)
        current_server = _serving_team(ctx, config)
        previous_point = _stringify(previous_ctx.point)
        if previous_server not in {"*", "a"} or previous_point not in {"*", "a"}:
            continue

        expected_server = previous_server if previous_point == previous_server else _opponent_team(previous_server)
        if current_server in {"*", "a"} and current_server != expected_server:
            issues.append(
                LintIssue(
                    rule_id="rotation-consistency",
                    severity="ERROR",
                    message=(
                        "Serwujaca druzyna w kolejnym evencie nie zgadza sie z wynikiem poprzedniej wymiany. "
                        f"Oczekiwano '{expected_server}', a jest '{current_server}'."
                    ),
                    set_number=ctx.set_number,
                    event_index=ctx.event_index,
                    exchange_id=ctx.exchange_id,
                    team=current_server,
                    score_home=ctx.score_home,
                    score_away=ctx.score_away,
                    details={
                        "previous_event_index": previous_ctx.event_index,
                        "previous_server": previous_server,
                        "previous_point": previous_point,
                        "expected_server": expected_server,
                        "current_server": current_server,
                    },
                )
            )

        for side in ("home", "away"):
            side_symbol = _symbol_for_side(side)
            previous_setter_at = _setter_at_for_side(previous_ctx, side)
            current_setter_at = _setter_at_for_side(ctx, side)
            if side_symbol is None or previous_setter_at is None or current_setter_at is None:
                continue

            expected_setter_at = previous_setter_at
            if previous_point == side_symbol and previous_server != side_symbol:
                expected_setter_at = _rotate_setter_at(previous_setter_at)
            if expected_setter_at is None or current_setter_at == expected_setter_at:
                continue

            issues.append(
                LintIssue(
                    rule_id="rotation-consistency",
                    severity="ERROR",
                    message=(
                        f"setterAt dla {side} nie zgadza sie z oczekiwana rotacja. "
                        f"Oczekiwano P{expected_setter_at}, a jest P{current_setter_at}."
                    ),
                    set_number=ctx.set_number,
                    event_index=ctx.event_index,
                    exchange_id=ctx.exchange_id,
                    team=side_symbol,
                    score_home=ctx.score_home,
                    score_away=ctx.score_away,
                    details={
                        "side": side,
                        "previous_event_index": previous_ctx.event_index,
                        "previous_server": previous_server,
                        "previous_point": previous_point,
                        "previous_setter_at": previous_setter_at,
                        "expected_setter_at": expected_setter_at,
                        "current_setter_at": current_setter_at,
                    },
                )
            )

    return issues


def rule_double_substitution_setter_assignment(data: dict[str, Any], config: LinterConfig) -> list[LintIssue]:
    del config
    issues: list[LintIssue] = []
    player_roles = _build_player_role_lookup(data)
    events_by_set: dict[int, list[tuple[int, dict[str, Any]]]] = {}
    for set_number, event_index, event in _iter_set_events(data):
        events_by_set.setdefault(set_number, []).append((event_index, event))

    for set_number, set_events in events_by_set.items():
        for offset in range(len(set_events) - 1):
            event_index, event = set_events[offset]
            next_event_index, next_event = set_events[offset + 1]
            sub_a = event.get("substitution")
            sub_b = next_event.get("substitution")
            if not isinstance(sub_a, dict) or not isinstance(sub_b, dict):
                continue

            team_symbol = _stringify(sub_a.get("team"))
            if team_symbol not in {"*", "a"} or team_symbol != _stringify(sub_b.get("team")):
                continue

            sub_pairs = []
            known_roles: list[str] = []
            for sub in (sub_a, sub_b):
                player_in = sub.get("playerIn")
                player_out = sub.get("playerOut")
                role_in = _player_role_from_lookup(player_roles, team_symbol, player_in)
                role_out = _player_role_from_lookup(player_roles, team_symbol, player_out)
                sub_pairs.append(
                    {
                        "player_in": _stringify(player_in),
                        "player_out": _stringify(player_out),
                        "role_in": role_in,
                        "role_out": role_out,
                    }
                )
                if role_in:
                    known_roles.append(role_in)
                if role_out:
                    known_roles.append(role_out)

            if "S" not in known_roles or "OPP" not in known_roles:
                continue

            side = _team_side_from_symbol(team_symbol)
            if side is None:
                continue
            team_lineup = (next_event.get("lineup") or {}).get(side) or {}
            positions = team_lineup.get("positions") or {}
            setter_at = _to_int(team_lineup.get("setterAt"))
            score = next_event.get("score") or {}
            if setter_at is None or not isinstance(positions, dict):
                issues.append(
                    LintIssue(
                        rule_id="double-substitution-setter-assignment",
                        severity="WARNING",
                        message="Po podwojnej zmianie brakuje lineup.positions albo setterAt do weryfikacji rozgrywajacego.",
                        set_number=set_number,
                        event_index=next_event_index,
                        exchange_id=_stringify(next_event.get("_id")) or None,
                        team=team_symbol,
                        score_home=_to_int(score.get("home")),
                        score_away=_to_int(score.get("away")),
                        details={"substitutions": sub_pairs},
                    )
                )
                continue

            designated_player = positions.get(str(setter_at))
            designated_role = _player_role_from_lookup(player_roles, team_symbol, designated_player)
            setter_positions = sorted(
                int(position)
                for position, player in positions.items()
                if _player_role_from_lookup(player_roles, team_symbol, player) == "S"
            )
            if designated_role == "S":
                continue

            issues.append(
                LintIssue(
                    rule_id="double-substitution-setter-assignment",
                    severity="ERROR",
                    message=(
                        "Po podwojnej zmianie setterAt wskazuje zawodnika, ktory nie jest rozgrywajacym. "
                        f"setterAt=P{setter_at}, zawodnik {designated_player or '?'} ma role '{designated_role or '?'}'."
                    ),
                    set_number=set_number,
                    event_index=next_event_index,
                    exchange_id=_stringify(next_event.get("_id")) or None,
                    player=_stringify(designated_player),
                    team=team_symbol,
                    score_home=_to_int(score.get("home")),
                    score_away=_to_int(score.get("away")),
                    details={
                        "setter_at": setter_at,
                        "designated_player": _stringify(designated_player),
                        "designated_role": designated_role,
                        "setter_positions": setter_positions,
                        "positions": positions,
                        "substitutions": sub_pairs,
                    },
                )
            )

    return issues


RULE_SPECS: tuple[tuple[RuleFn, str], ...] = (
    (rule_exchange_starts_with_serve, "Start wymiany od zagrywki"),
    (rule_serve_followed_by_receive, "Zagrywka -> przyjecie"),
    (rule_receive_followed_by_offense, "Przyjecie -> wystawa lub atak"),
    (rule_set_followed_by_attack, "Wystawa -> atak lub freeball"),
    (rule_middle_blocker_combo_restrictions, "Srodkowy bez X5/X6/X8"),
    (rule_opposite_combo_matches_setter_rotation, "Atakujacy vs setterAt"),
    (rule_attack_requires_combination, "Atak ma kombinacje"),
    (rule_attack_bang_block_defense_chain, "Lancuch po ataku !"),
    (rule_terminal_action_matches_point, "exchange.point zgodny z akcja"),
    (rule_attack_block_conflict, "Konflikt atak punkt / blok punkt"),
    (rule_score_progression, "Score flow"),
    (rule_rotation_consistency, "Spojnosc rotacji"),
    (rule_double_substitution_setter_assignment, "Podwojna zmiana: setterAt"),
)
DEFAULT_RULES: tuple[RuleFn, ...] = tuple(rule for rule, _ in RULE_SPECS)
SEQUENCE_RULES: frozenset[RuleFn] = frozenset({rule_score_progression, rule_rotation_consistency})
DATA_RULES: frozenset[RuleFn] = frozenset({rule_double_substitution_setter_assignment})


def load_vsm_file(file_path: str | Path) -> dict[str, Any]:
    path = Path(file_path)
    try:
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
    except FileNotFoundError as exc:
        raise VsmLintError(f"Nie znaleziono pliku: {path}") from exc
    except json.JSONDecodeError as exc:
        raise VsmLintError(f"Plik nie jest poprawnym JSON-em: {path}") from exc
    except OSError as exc:
        raise VsmLintError(f"Nie mozna otworzyc pliku: {path}") from exc

    if not isinstance(data, dict):
        raise VsmLintError("Glowny dokument VSM musi byc obiektem JSON.")
    return data


def lint_vsm_data(
    data: dict[str, Any],
    *,
    source: str | None = None,
    config: LinterConfig | None = None,
    rules: Iterable[RuleFn] | None = None,
) -> LintResult:
    active_config = config or LinterConfig()
    active_rules = list(rules or DEFAULT_RULES)
    data_rules = [rule for rule in active_rules if rule in DATA_RULES]
    exchange_rules = [rule for rule in active_rules if rule not in SEQUENCE_RULES]
    sequence_rules = [rule for rule in active_rules if rule in SEQUENCE_RULES]
    exchange_rules = [rule for rule in exchange_rules if rule not in DATA_RULES]
    sets = _extract_sets(data)

    if not sets:
        issue = LintIssue(
            rule_id="schema-missing-sets",
            severity="ERROR",
            message="Nie znaleziono listy setow w scout.sets/content.scout.sets/sets.",
        )
        return LintResult(source=source, issues=(issue,), sets_checked=0, exchanges_checked=0)

    issues: list[LintIssue] = []
    combo_validation_enabled, combo_issue = _should_validate_attack_combos(data, active_config)
    if not combo_validation_enabled:
        exchange_rules = [rule for rule in exchange_rules if rule is not rule_attack_requires_combination]
        if combo_issue is not None:
            issues.append(combo_issue)

    contexts = tuple(_iter_exchanges(data))
    exchanges_checked = 0
    for ctx in contexts:
        exchanges_checked += 1
        for rule in exchange_rules:
            issues.extend(_issue_with_context(issue, ctx) for issue in rule(ctx, active_config))
    for rule in sequence_rules:
        issues.extend(rule(contexts, active_config))
    for rule in data_rules:
        issues.extend(rule(data, active_config))

    severity_rank = {"CRITICAL": 0, "ERROR": 1, "WARNING": 2, "INFO": 3}
    issues_sorted = tuple(
        sorted(
            issues,
            key=lambda issue: (
                severity_rank.get(issue.severity, 99),
                issue.set_number or 0,
                issue.event_index or 0,
                issue.play_index or 0,
                issue.rule_id,
            ),
        )
    )
    return LintResult(
        source=source,
        issues=issues_sorted,
        sets_checked=len(sets),
        exchanges_checked=exchanges_checked,
    )


def lint_vsm_file(
    file_path: str | Path,
    *,
    config: LinterConfig | None = None,
    rules: Iterable[RuleFn] | None = None,
) -> LintResult:
    data = load_vsm_file(file_path)
    return lint_vsm_data(data, source=str(file_path), config=config, rules=rules)


def format_issue(issue: LintIssue) -> str:
    location = []
    if issue.set_number is not None:
        location.append(f"Set {issue.set_number}")
    if issue.event_index is not None:
        location.append(f"event {issue.event_index}")
    if issue.play_index is not None:
        location.append(f"play {issue.play_index}")
    if issue.score_home is not None and issue.score_away is not None:
        location.append(f"wynik {issue.score_home}:{issue.score_away}")
    team_label = _format_team_label(issue.team)
    if team_label:
        location.append(f"druzyna {team_label}")
    if issue.player:
        location.append(f"zawodnik {issue.player}")
    if issue.code:
        location.append(f"code {issue.code}")
    location_txt = f"[{' | '.join(location)}] " if location else ""
    return f"{location_txt}{issue.severity}: {issue.message}"


def _format_play_for_details(play: dict[str, Any], play_index: int, selected: bool = False) -> str:
    prefix = "->" if selected else "  "
    parts = [f"{prefix} [{play_index}]"]
    team_label = _format_team_label(play.get("team"))
    if team_label:
        parts.append(team_label)
    player = _stringify(play.get("player"))
    if player:
        parts.append(f"nr {player}")
    skill = _norm_skill(play.get("skill"))
    if skill:
        parts.append(f"skill {skill}")
    effect = _norm_effect(play.get("effect"))
    if effect:
        parts.append(f"effect {effect}")
    code = _stringify(play.get("code"))
    if code:
        parts.append(f"code {code}")
    combination = _stringify(play.get("combination"))
    if combination:
        parts.append(f"combination {combination}")
    custom = _stringify(play.get("custom"))
    if custom:
        parts.append(f"custom {custom}")
    return " | ".join(parts)


def format_issue_details(issue: LintIssue, exchange_ctx: ExchangeContext | None = None) -> str:
    lines = [format_issue(issue), ""]
    lines.append(f"Regula: {issue.rule_id}")
    lines.append(f"Poziom: {issue.severity}")
    if issue.exchange_id:
        lines.append(f"exchange_id: {issue.exchange_id}")
    point_label = _format_team_label(exchange_ctx.point) if exchange_ctx else None
    if point_label:
        lines.append(f"exchange.point: {point_label}")

    if exchange_ctx is not None:
        for side in ("home", "away"):
            setter_at = (exchange_ctx.lineup.get(side) or {}).get("setterAt")
            if setter_at is not None:
                lines.append(f"setterAt {side}: P{setter_at}")

    if issue.details:
        lines.append("")
        lines.append("Szczegoly reguly:")
        for key, value in sorted(issue.details.items()):
            lines.append(f"- {key}: {value}")

    if exchange_ctx is None:
        lines.append("")
        lines.append("Brak pelnego kontekstu wymiany dla tego bledu.")
        return "\n".join(lines)

    lines.append("")
    lines.append("Pelna wymiana:")
    for play_index, play in enumerate(exchange_ctx.plays, start=1):
        lines.append(_format_play_for_details(play, play_index, selected=(issue.play_index == play_index)))
    return "\n".join(lines)


def _format_issue_score(issue: LintIssue) -> str:
    if issue.score_home is None or issue.score_away is None:
        return ""
    return f"{issue.score_home}:{issue.score_away}"


def format_report(result: LintResult) -> str:
    header_source = result.source or "<in-memory>"
    lines = [f"--- VSM Linter: {header_source} ---"]
    lines.append(f"Sprawdzone sety: {result.sets_checked}, wymiany: {result.exchanges_checked}")
    if not result.issues:
        lines.append("OK: Nie znaleziono bledow logicznych.")
        return "\n".join(lines)

    lines.append(f"Znaleziono {len(result.issues)} problemow:")
    lines.extend(format_issue(issue) for issue in result.issues)
    return "\n".join(lines)


def format_severity_breakdown(result: LintResult) -> str:
    if not result.issues:
        return "CRITICAL: 0 | ERROR: 0 | WARNING: 0 | INFO: 0"
    counts = Counter(issue.severity for issue in result.issues)
    order = ("CRITICAL", "ERROR", "WARNING", "INFO")
    return " | ".join(f"{severity}: {counts.get(severity, 0)}" for severity in order)


def format_rule_breakdown(result: LintResult) -> str:
    if not result.issues:
        return "Typy problemow: brak."
    counts = Counter(issue.rule_id for issue in result.issues)
    parts = [f"{rule_id}: {count}" for rule_id, count in counts.most_common()]
    return "Typy problemow: " + " | ".join(parts)


def run_vsm_linter(file_path: str | Path) -> LintResult:
    """Compatibility wrapper for the original API shape."""
    result = lint_vsm_file(file_path)
    print(format_report(result))
    return result


def _choose_file_with_osascript(initial_path: str | None = None) -> str | None:
    base_path = Path(initial_path).expanduser() if initial_path else Path.home()
    default_dir = base_path.parent if base_path.suffix else base_path
    default_dir = default_dir if default_dir.exists() else Path.home()

    script_lines = [
        f'set defaultFolder to POSIX file "{str(default_dir).replace(chr(34), chr(92) + chr(34))}"',
        'try',
        'set chosenFile to choose file with prompt "Wybierz plik VSM do sprawdzenia" default location defaultFolder',
        'return POSIX path of chosenFile',
        'on error number -128',
        'return ""',
        'end try',
    ]
    try:
        proc = subprocess.run(
            ["osascript", *[arg for line in script_lines for arg in ("-e", line)]],
            check=False,
            capture_output=True,
            text=True,
        )
    except OSError as exc:
        raise VsmLintError(f"Nie mozna uruchomic systemowego wyboru pliku: {exc}") from exc

    if proc.returncode != 0:
        stderr = (proc.stderr or proc.stdout or "").strip()
        raise VsmLintError(f"Systemowy wybor pliku nie udal sie: {stderr or 'nieznany blad'}")

    selected = (proc.stdout or "").strip()
    return selected or None


def _launch_native_file_picker(initial_path: str | None = None) -> int:
    if sys.platform != "darwin":
        print("ERROR: Ten interpreter nie ma tkinter, a fallback okienkowy jest przygotowany tylko dla macOS.")
        return 2

    try:
        selected_path = initial_path or _choose_file_with_osascript(initial_path)
    except VsmLintError as exc:
        print(f"ERROR: {exc}")
        return 2

    if not selected_path:
        print("Anulowano wybor pliku.")
        return 0

    try:
        result = lint_vsm_file(selected_path)
    except VsmLintError as exc:
        print(f"ERROR: {exc}")
        return 2

    print(format_report(result))
    return 1 if result.error_count else 0


def launch_gui(initial_path: str | None = None) -> int:
    try:
        import tkinter as tk
        from tkinter import filedialog, font, messagebox, scrolledtext, ttk
    except Exception as exc:  # pragma: no cover - depends on local desktop runtime
        print(f"INFO: tkinter niedostepny w tym interpreterze ({exc}). Uzywam systemowego wyboru pliku.")
        return _launch_native_file_picker(initial_path)

    root = tk.Tk()
    root.title("VSM Linter")
    root.geometry("1240x820")
    root.minsize(1100, 720)

    result_state: dict[str, LintResult | None] = {"result": None}
    exchange_lookup_state: dict[str, dict[tuple[int, int], ExchangeContext]] = {"lookup": {}}
    issue_line_map: dict[int, LintIssue] = {}
    issue_line_lookup: dict[int, int] = {}
    issue_tree_map: dict[str, LintIssue] = {}
    issue_tree_lookup: dict[int, str] = {}
    selected_issue_state: dict[str, LintIssue | None] = {"issue": None}
    sync_state: dict[str, bool] = {"tree_selection": False}
    path_var = tk.StringVar(value=initial_path or "")
    summary_var = tk.StringVar(value="Wybierz plik .vsm i uruchom sprawdzanie.")
    severity_var = tk.StringVar(value="")
    breakdown_var = tk.StringVar(value="")
    table_summary_var = tk.StringVar(value="Tabela bledow pojawi sie po sprawdzeniu pliku.")
    rule_vars = {rule: tk.BooleanVar(value=True) for rule, _ in RULE_SPECS}

    def report_callback_exception(exc_type, exc_value, exc_tb) -> None:
        traceback_text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb)).strip()
        print(traceback_text, file=sys.stderr)
        messagebox.showerror("VSM Linter", f"Wystapil blad w GUI:\n\n{exc_value}")

    root.report_callback_exception = report_callback_exception

    def choose_file() -> None:
        current_path = Path(path_var.get()).expanduser() if path_var.get().strip() else Path.home()
        initial_dir = str(current_path.parent if current_path.exists() else current_path)
        selected = filedialog.askopenfilename(
            title="Wybierz plik VSM",
            initialdir=initial_dir,
            filetypes=[("VolleyStation VSM", "*.vsm"), ("JSON", "*.json"), ("Wszystkie pliki", "*.*")],
        )
        if selected:
            path_var.set(selected)

    def selected_rules() -> tuple[RuleFn, ...]:
        return tuple(rule for rule, _label in RULE_SPECS if rule_vars[rule].get())

    def set_all_rules(value: bool) -> None:
        for rule_var in rule_vars.values():
            rule_var.set(value)

    def update_export_buttons() -> None:
        has_result = result_state["result"] is not None
        has_issues = bool(result_state["result"] and result_state["result"].issues)
        export_txt_btn.configure(state="normal" if has_result else "disabled")
        export_json_btn.configure(state="normal" if has_result else "disabled")
        copy_issue_btn.configure(state="normal" if has_issues else "disabled")
        prev_issue_btn.configure(state="normal" if has_issues else "disabled")
        next_issue_btn.configure(state="normal" if has_issues else "disabled")

    def render_issue_details(issue: LintIssue | None, *, focus_tab: bool = False) -> None:
        details_box.configure(state="normal")
        details_box.delete("1.0", tk.END)
        if issue is None:
            details_box.insert("1.0", "Kliknij blad w raporcie, aby zobaczyc pelny kontekst wymiany.", ("placeholder",))
            details_box.configure(state="disabled")
            return

        exchange_ctx = exchange_lookup_state["lookup"].get((issue.set_number or 0, issue.event_index or 0))
        details_box.insert("1.0", format_issue_details(issue, exchange_ctx))
        details_box.configure(state="disabled")
        if focus_tab:
            notebook.select(details_tab)

    def render_issue_table(result: LintResult | None) -> None:
        issue_tree_map.clear()
        issue_tree_lookup.clear()
        for item_id in issue_tree.get_children():
            issue_tree.delete(item_id)

        if result is None:
            table_summary_var.set("Tabela bledow pojawi sie po sprawdzeniu pliku.")
            return
        if not result.issues:
            table_summary_var.set("Brak bledow logicznych.")
            return

        table_summary_var.set("Kliknij wiersz, aby zaznaczyc blad. Dwuklik otwiera szczegoly.")
        for issue in result.issues:
            item_id = issue_tree.insert(
                "",
                "end",
                values=(
                    issue.severity,
                    issue.set_number or "",
                    _format_issue_score(issue),
                    issue.player,
                    issue.rule_id,
                    issue.message,
                ),
                tags=(issue.severity,),
            )
            issue_tree_map[item_id] = issue
            issue_tree_lookup[id(issue)] = item_id

    def select_issue(issue: LintIssue | None, *, focus_tab: bool = False) -> None:
        selected_issue_state["issue"] = issue
        report_box.configure(state="normal")
        report_box.tag_remove("selected_issue", "1.0", tk.END)
        if issue is not None:
            line_number = issue_line_lookup.get(id(issue))
            if line_number is not None:
                report_box.tag_add("selected_issue", f"{line_number}.0", f"{line_number}.end")
                report_box.see(f"{line_number}.0")
        report_box.configure(state="disabled")
        sync_state["tree_selection"] = True
        try:
            current_selection = issue_tree.selection()
            if issue is not None:
                item_id = issue_tree_lookup.get(id(issue))
                if item_id is not None:
                    if current_selection != (item_id,):
                        issue_tree.selection_set(item_id)
                    issue_tree.focus(item_id)
                    issue_tree.see(item_id)
                elif current_selection:
                    issue_tree.selection_remove(*current_selection)
            elif current_selection:
                issue_tree.selection_remove(*current_selection)
        finally:
            sync_state["tree_selection"] = False
        render_issue_details(issue, focus_tab=focus_tab)

    def issue_from_text_event(event) -> LintIssue | None:
        try:
            index = report_box.index(f"@{event.x},{event.y}")
            line_number = int(index.split(".", 1)[0])
        except Exception:
            return None
        return issue_line_map.get(line_number)

    def issue_from_tree_selection() -> LintIssue | None:
        selection = issue_tree.selection()
        if not selection:
            return None
        return issue_tree_map.get(selection[0])

    def on_tree_selection(_event) -> None:
        if sync_state["tree_selection"]:
            return
        issue = issue_from_tree_selection()
        if issue is None or issue is selected_issue_state["issue"]:
            return
        select_issue(issue)

    def navigate_issue(offset: int) -> None:
        result = result_state["result"]
        if result is None or not result.issues:
            return

        selected_issue = selected_issue_state["issue"]
        if selected_issue is None:
            next_index = 0 if offset >= 0 else len(result.issues) - 1
            select_issue(result.issues[next_index])
            return

        try:
            current_index = next(index for index, issue in enumerate(result.issues) if issue is selected_issue)
        except StopIteration:
            current_index = 0
        next_index = (current_index + offset) % len(result.issues)
        select_issue(result.issues[next_index])

    def render_report(result: LintResult | None) -> None:
        issue_line_map.clear()
        issue_line_lookup.clear()
        report_box.configure(state="normal")
        selected_issue_state["issue"] = None
        report_box.tag_remove("selected_issue", "1.0", tk.END)
        report_box.delete("1.0", tk.END)
        if result is None:
            report_box.insert("1.0", "Raport pojawi sie tutaj.", ("placeholder",))
            report_box.configure(state="disabled")
            render_issue_table(None)
            render_issue_details(None)
            return

        line_number = 1
        header_source = result.source or "<in-memory>"
        report_box.insert(tk.END, f"--- VSM Linter: {header_source} ---\n", ("header",))
        line_number += 1
        report_box.insert(
            tk.END,
            f"Sprawdzone sety: {result.sets_checked}, wymiany: {result.exchanges_checked}\n",
            ("summary",),
        )
        line_number += 1

        if not result.issues:
            report_box.insert(tk.END, "OK: Nie znaleziono bledow logicznych.", ("ok",))
            report_box.configure(state="disabled")
            render_issue_table(result)
            render_issue_details(None)
            return

        report_box.insert(tk.END, f"Znaleziono {len(result.issues)} problemow:\n", ("summary",))
        line_number += 1
        for issue in result.issues:
            severity_tag = issue.severity if issue.severity in {"CRITICAL", "ERROR", "WARNING", "INFO"} else ""
            line_tags = tuple(tag for tag in ("issue_line", severity_tag) if tag)
            report_box.insert(tk.END, format_issue(issue), line_tags)
            issue_line_map[line_number] = issue
            issue_line_lookup[id(issue)] = line_number
            if line_number < len(result.issues) + 3:
                report_box.insert(tk.END, "\n")
            line_number += 1
        report_box.configure(state="disabled")
        render_issue_table(result)
        select_issue(result.issues[0] if result.issues else None)

    def export_report(as_json: bool) -> None:
        result = result_state["result"]
        if result is None:
            messagebox.showwarning("VSM Linter", "Najpierw uruchom sprawdzanie pliku.")
            return

        source_path = Path(result.source) if result.source else Path("vsm_linter_report")
        suffix = ".json" if as_json else ".txt"
        default_name = f"{source_path.stem}_lint_report{suffix}"
        output_path = filedialog.asksaveasfilename(
            title="Zapisz raport",
            initialdir=str(source_path.parent if source_path.parent.exists() else Path.home()),
            initialfile=default_name,
            defaultextension=suffix,
            filetypes=[("JSON", "*.json")] if as_json else [("Text", "*.txt")],
        )
        if not output_path:
            return

        try:
            with open(output_path, "w", encoding="utf-8") as handle:
                if as_json:
                    json.dump(result.to_dict(), handle, ensure_ascii=False, indent=2)
                else:
                    handle.write(format_report(result))
        except OSError as exc:
            messagebox.showerror("VSM Linter", f"Nie udalo sie zapisac raportu: {exc}")
            return

        messagebox.showinfo("VSM Linter", f"Raport zapisany do:\n{output_path}")

    def copy_issue_line() -> None:
        result = result_state["result"]
        if result is None or not result.issues:
            messagebox.showwarning("VSM Linter", "Brak bledow do skopiowania.")
            return

        try:
            text_to_copy = report_box.selection_get().strip()
        except tk.TclError:
            text_to_copy = ""

        if not text_to_copy:
            current_line = report_box.get("insert linestart", "insert lineend").strip()
            if any(token in current_line for token in ("CRITICAL:", "ERROR:", "WARNING:", "INFO:")):
                text_to_copy = current_line

        if not text_to_copy:
            selected_issue = selected_issue_state["issue"]
            if selected_issue is not None:
                text_to_copy = format_issue(selected_issue)
            elif len(result.issues) == 1:
                text_to_copy = format_issue(result.issues[0])
            else:
                messagebox.showwarning(
                    "VSM Linter",
                    "Ustaw kursor na linii bledu albo zaznacz tekst, ktory chcesz skopiowac.",
                )
                return

        root.clipboard_clear()
        root.clipboard_append(text_to_copy)
        root.update()
        messagebox.showinfo("VSM Linter", "Skopiowano blad do schowka.")

    def run_check() -> None:
        selected_path = path_var.get().strip()
        if not selected_path:
            messagebox.showwarning("VSM Linter", "Najpierw wybierz plik do sprawdzenia.")
            return
        active_rules = selected_rules()
        if not active_rules:
            messagebox.showwarning("VSM Linter", "Wlacz przynajmniej jedna regule sprawdzania.")
            return
        summary_var.set("Sprawdzam plik...")
        severity_var.set("")
        breakdown_var.set("")
        root.configure(cursor="watch")
        root.update_idletasks()
        try:
            data = load_vsm_file(selected_path)
            result = lint_vsm_data(data, source=selected_path, rules=active_rules)
        except VsmLintError as exc:
            root.configure(cursor="")
            messagebox.showerror("VSM Linter", str(exc))
            return
        except Exception:
            root.configure(cursor="")
            raise

        result_state["result"] = result
        exchange_lookup_state["lookup"] = _build_exchange_lookup(data)
        summary_var.set(
            f"Sety: {result.sets_checked} | wymiany: {result.exchanges_checked} | problemy: {len(result.issues)}"
        )
        severity_var.set(format_severity_breakdown(result))
        breakdown_var.set(format_rule_breakdown(result))
        render_report(result)
        update_export_buttons()
        notebook.select(report_tab)
        root.configure(cursor="")

    controls = tk.Frame(root, padx=12, pady=12)
    controls.pack(fill="x")

    tk.Label(controls, text="Plik VSM:").pack(anchor="w")
    entry_row = tk.Frame(controls)
    entry_row.pack(fill="x", pady=(4, 8))
    tk.Entry(entry_row, textvariable=path_var).pack(side="left", fill="x", expand=True)
    tk.Button(entry_row, text="Wybierz plik...", command=choose_file).pack(side="left", padx=(8, 0))
    tk.Button(entry_row, text="Sprawdz", command=run_check).pack(side="left", padx=(8, 0))
    prev_issue_btn = tk.Button(entry_row, text="Poprzedni blad", command=lambda: navigate_issue(-1), state="disabled")
    prev_issue_btn.pack(side="left", padx=(8, 0))
    next_issue_btn = tk.Button(entry_row, text="Nastepny blad", command=lambda: navigate_issue(1), state="disabled")
    next_issue_btn.pack(side="left", padx=(8, 0))
    copy_issue_btn = tk.Button(entry_row, text="Kopiuj blad", command=copy_issue_line, state="disabled")
    copy_issue_btn.pack(side="left", padx=(8, 0))
    export_txt_btn = tk.Button(entry_row, text="Eksport TXT", command=lambda: export_report(False), state="disabled")
    export_txt_btn.pack(side="left", padx=(8, 0))
    export_json_btn = tk.Button(entry_row, text="Eksport JSON", command=lambda: export_report(True), state="disabled")
    export_json_btn.pack(side="left", padx=(8, 0))

    tk.Label(controls, textvariable=summary_var, anchor="w", justify="left").pack(fill="x")
    tk.Label(controls, textvariable=severity_var, anchor="w", justify="left").pack(fill="x", pady=(2, 0))
    tk.Label(controls, textvariable=breakdown_var, anchor="w", justify="left", wraplength=1180).pack(fill="x", pady=(2, 0))

    content = tk.Frame(root, padx=12, pady=0)
    content.pack(fill="both", expand=True, pady=(0, 12))

    options_panel = tk.LabelFrame(content, text="Aktywne reguly", padx=10, pady=10)
    options_panel.pack(side="left", fill="y", padx=(0, 12))

    actions_row = tk.Frame(options_panel)
    actions_row.pack(fill="x", pady=(0, 8))
    tk.Button(actions_row, text="Wszystkie", command=lambda: set_all_rules(True)).pack(side="left")
    tk.Button(actions_row, text="Zadne", command=lambda: set_all_rules(False)).pack(side="left", padx=(8, 0))

    for rule, label in RULE_SPECS:
        tk.Checkbutton(options_panel, text=label, variable=rule_vars[rule], anchor="w", justify="left").pack(
            fill="x", anchor="w"
        )

    report_panel = tk.LabelFrame(content, text="Raport", padx=0, pady=0)
    report_panel.pack(side="left", fill="both", expand=True)

    report_font = font.Font(family="Menlo", size=11)
    bold_font = font.Font(family="Menlo", size=11, weight="bold")
    notebook = ttk.Notebook(report_panel)
    notebook.pack(fill="both", expand=True)
    table_tab = tk.Frame(notebook)
    report_tab = tk.Frame(notebook)
    details_tab = tk.Frame(notebook)
    notebook.add(table_tab, text="Tabela")
    notebook.add(report_tab, text="Raport")
    notebook.add(details_tab, text="Szczegoly")

    tk.Label(table_tab, textvariable=table_summary_var, anchor="w", justify="left").pack(fill="x", padx=8, pady=(8, 4))
    table_frame = tk.Frame(table_tab)
    table_frame.pack(fill="both", expand=True, padx=8, pady=(0, 8))
    issue_tree = ttk.Treeview(
        table_frame,
        columns=("severity", "set", "score", "player", "rule", "message"),
        show="headings",
    )
    issue_tree.heading("severity", text="Poziom")
    issue_tree.heading("set", text="Set")
    issue_tree.heading("score", text="Wynik")
    issue_tree.heading("player", text="Zawodnik")
    issue_tree.heading("rule", text="Regula")
    issue_tree.heading("message", text="Opis")
    issue_tree.column("severity", width=90, anchor="center", stretch=False)
    issue_tree.column("set", width=55, anchor="center", stretch=False)
    issue_tree.column("score", width=80, anchor="center", stretch=False)
    issue_tree.column("player", width=90, anchor="center", stretch=False)
    issue_tree.column("rule", width=220, anchor="w", stretch=False)
    issue_tree.column("message", width=680, anchor="w", stretch=True)
    issue_tree_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=issue_tree.yview)
    issue_tree.configure(yscrollcommand=issue_tree_scroll.set)
    issue_tree.pack(side="left", fill="both", expand=True)
    issue_tree_scroll.pack(side="right", fill="y")

    report_box = scrolledtext.ScrolledText(report_tab, wrap="word", font=report_font)
    report_box.pack(fill="both", expand=True)
    details_box = scrolledtext.ScrolledText(details_tab, wrap="word", font=report_font)
    details_box.pack(fill="both", expand=True)
    issue_tree.tag_configure("INFO", foreground="#5f6368")
    issue_tree.tag_configure("WARNING", foreground="#b26a00")
    issue_tree.tag_configure("ERROR", foreground="#b00020")
    issue_tree.tag_configure("CRITICAL", foreground="#7f0000")
    issue_tree.bind("<<TreeviewSelect>>", on_tree_selection)
    issue_tree.bind("<Double-1>", lambda _event: select_issue(issue_from_tree_selection(), focus_tab=True))
    report_box.tag_configure("placeholder", foreground="#666666")
    report_box.tag_configure("header", foreground="#174ea6", font=bold_font)
    report_box.tag_configure("summary", foreground="#333333", font=bold_font)
    report_box.tag_configure("ok", foreground="#1b7f3b", font=bold_font)
    report_box.tag_configure("INFO", foreground="#5f6368")
    report_box.tag_configure("WARNING", foreground="#b26a00")
    report_box.tag_configure("ERROR", foreground="#b00020")
    report_box.tag_configure("CRITICAL", foreground="#7f0000", font=bold_font)
    report_box.tag_configure("selected_issue", background="#f6e8b1")
    report_box.bind("<ButtonRelease-1>", lambda event: select_issue(issue_from_text_event(event)))
    report_box.bind("<Double-Button-1>", lambda event: select_issue(issue_from_text_event(event), focus_tab=True))
    details_box.tag_configure("placeholder", foreground="#666666")
    render_report(None)
    update_export_buttons()

    root.mainloop()
    result = result_state["result"]
    return 1 if result and result.error_count else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Rule-based linter for VolleyStation VSM files.")
    parser.add_argument("file_path", nargs="?", help="Path to the .vsm file")
    parser.add_argument("--gui", action="store_true", help="Launch a small desktop window for choosing and linting a file")
    parser.add_argument("--json", action="store_true", dest="json_output", help="Print machine-readable JSON output")
    args = parser.parse_args(argv)

    if args.gui or not args.file_path:
        return launch_gui(initial_path=args.file_path)

    try:
        result = lint_vsm_file(args.file_path)
    except VsmLintError as exc:
        print(f"ERROR: {exc}")
        return 2

    if args.json_output:
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    else:
        print(format_report(result))
    return 1 if result.error_count else 0


if __name__ == "__main__":
    raise SystemExit(main())
