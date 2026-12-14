"""V3.4.1 multi-player all-in solver (the short-stack charts)."""

import pytest

from backend.bots.push_fold_solver import combo_pair_counts
from backend.training.range_solver import (
    HANDS,
    MTT_ANTE,
    SIZE,
    Caller,
    JamGame,
    chart_spec,
    opening_range,
    push_game,
    reshove_game,
    solve_jam,
)

# A made-up equity: the later a hand sorts, the stronger it is.
STRENGTH = {hand: index / SIZE for index, hand in enumerate(sorted(HANDS))}
EQUITY = [[0.5 + 0.4 * (STRENGTH[a] - STRENGTH[b]) for b in HANDS] for a in HANDS]
STRONGEST = max(HANDS, key=STRENGTH.__getitem__)
WEAKEST = min(HANDS, key=STRENGTH.__getitem__)


def heads_up(stack: float) -> JamGame:
    return JamGame(
        stack=stack, pot=1.5, jammer_posted=0.5, callers=(Caller("BB", 1.0),)
    )


def test_the_solver_finds_an_equilibrium() -> None:
    solution = solve_jam(heads_up(10), EQUITY, combo_pair_counts(), iterations=200)
    jam = dict(zip(HANDS, solution.jam, strict=True))
    call = dict(zip(HANDS, solution.calls[0], strict=True))

    assert solution.gap < 0.01  # Nobody gains a hundredth of a big blind.
    assert jam[STRONGEST] == pytest.approx(1.0, abs=0.01)
    assert call[STRONGEST] == pytest.approx(1.0, abs=0.01)
    assert call[WEAKEST] == pytest.approx(0.0, abs=0.01)


def test_shorter_stacks_jam_wider() -> None:
    weights = combo_pair_counts()
    short = solve_jam(heads_up(4), EQUITY, weights, iterations=150)
    deep = solve_jam(heads_up(20), EQUITY, weights, iterations=150)

    assert sum(deep.jam) < sum(short.jam)


def test_the_tournament_games_carry_blinds_ante_and_open() -> None:
    push = push_game("CO", 10)
    assert push.pot == pytest.approx(1.5 + MTT_ANTE)
    assert [c.name for c in push.callers] == ["BTN", "SB", "BB"]
    assert push.callers[2].posted == 1.0

    opening = opening_range("UTG")
    reshove = reshove_game("BTN", "UTG", 15, opening)
    assert [c.name for c in reshove.callers] == ["SB", "BB", "UTG"]
    assert reshove.pot == pytest.approx(1.5 + MTT_ANTE + 2.0)
    prior = dict(zip(HANDS, reshove.callers[-1].prior or (), strict=True))
    assert prior["AA"] == 1.0 and prior["72o"] == 0.0


def test_the_opening_range_of_a_reshove_is_the_25bb_chart() -> None:
    utg, button = opening_range("UTG"), opening_range("BTN")

    assert {"AA", "KK", "AKs"} <= utg
    assert utg < button


def test_strategies_become_chart_notation_with_mixed_hands() -> None:
    strategy = [0.0] * SIZE
    shares = {"AA": 1.0, "KK": 0.9, "QQ": 0.6, "JJ": 0.3, "TT": 0.1}

    for hand, share in shares.items():
        strategy[HANDS.index(hand)] = share

    spec = chart_spec(tuple(strategy), "allin")
    assert spec == {"allin": "KK+", "allin/fold": "QQ", "fold/allin": "JJ"}

    reachable = chart_spec(tuple(strategy), "allin", reachable=frozenset({"AA", "QQ"}))
    assert reachable == {"allin": "AA", "allin/fold": "QQ"}
