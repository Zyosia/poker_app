"""The short-stack charts, solved: push/fold and re-shoves (V3.4.1).

**The game.** One player goes all-in (the *jammer*): first in (push/fold),
or over an open (a re-shove). Then each player still to act, in turn, calls
or folds. Everyone has the same effective stack of ``stack`` big blinds.
The first player who calls plays the hand against the jammer; the others
then fold (overcalls are rare and left out, as in the usual Nash charts).
That small game has an equilibrium: a jamming range and a calling range for
each caller, none of whom gains by changing theirs (chip EV, no ICM).

**Values**, in big blinds, against folding. When everyone folds, the jammer
wins the pot. When caller ``c`` calls, the pot becomes ``2 × stack`` plus
the dead money (antes, other blinds, an open), and each player's share of it
is their all-in equity. Folding loses only what a player had already put in.
A caller who opened (the re-shove) only holds hands of their opening range:
their ``prior``.

**The equities** between starting hands come from a Monte Carlo of random
suits and boards per pair of hands (``EQUITY_SAMPLES``), with this
project's evaluator, and the number of combinations of two hands that share
no card (exact card removal between two players). Between several callers,
card removal is left out.

**The method** is CFR+ (as ``backend.bots.push_fold_solver``): each hand
keeps the regret of not having played each action, plays them in
proportion to their positive regret, and the linearly weighted average
strategy converges to the equilibrium. A hand played at least
``PURE_SHARE`` of the time is played that way; between ``MIXED_SHARE`` and
it, the hand is mixed (both answers right in the quiz).

Regenerate ``solved_ranges`` (a few minutes on many cores) with::

    python -m backend.training.range_solver
"""

import operator
import os
import pickle
import random
import sys
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from backend.application.ranges import ALL_LABELS, label_combos, range_notation
from backend.bots.push_fold_solver import DECK, combo_pair_counts
from backend.poker_engine.hand_evaluator import evaluate_rank

HANDS: tuple[str, ...] = ALL_LABELS
SIZE = len(HANDS)
EQUITY_SAMPLES = 2000
EQUITY_SEED = 20261213
ITERATIONS = 1500
PURE_SHARE = 0.8
MIXED_SHARE = 0.2
SOLVED_MODULE = Path(__file__).with_name("solved_ranges.py")

MTT_PLAYERS = ("UTG", "UTG+1", "LJ", "HJ", "CO", "BTN", "SB", "BB")
MTT_ANTE = 1.0
"""A big-blind ante of one big blind, as in most tournaments today."""
MTT_PUSH_DEPTHS: tuple[int, ...] = (3, 4, 5, 6, 8, 10, 12, 15)
MTT_RESHOVE_DEPTHS: tuple[int, ...] = (12, 15, 20, 25)
RESHOVE_OPEN = 2.0
"""The open re-shoved over, in big blinds (a min-raise)."""
BLINDS = {"SB": 0.5, "BB": 1.0}

Matrix = list[list[float]]
Strategy = tuple[float, ...]


@dataclass(frozen=True)
class Caller:
    """A player who may call the all-in."""

    name: str
    posted: float
    """What they put in before (a blind, an open): lost by folding."""
    prior: Strategy | None = None
    """The hands they can hold (an opening range), None: any."""


@dataclass(frozen=True)
class JamGame:
    stack: float
    pot: float
    """In the middle before the all-in: blinds, antes, an open."""
    jammer_posted: float
    callers: tuple[Caller, ...]
    """In the order they act."""


@dataclass(frozen=True)
class JamSolution:
    jam: Strategy
    calls: tuple[Strategy, ...]
    """One per caller, in the order of ``JamGame.callers``."""
    gap: float
    """What best responses would win, in big blinds (0: an equilibrium)."""


# --- Equities ----------------------------------------------------------------------


def _equity_row(index: int) -> list[float]:
    """The equity of hand ``index`` against every later hand (Monte Carlo)."""
    rng = random.Random(EQUITY_SEED + index)
    combos = [label_combos(hand) for hand in HANDS]
    row = []

    for other in range(index, SIZE):
        pairs = [
            (a, b) for a in combos[index] for b in combos[other] if not set(a) & set(b)
        ]
        points = 0.0

        for _ in range(EQUITY_SAMPLES):
            a, b = rng.choice(pairs)
            used = {*a, *b}
            board = [card for card in rng.sample(DECK, 9) if card not in used][:5]
            mine = evaluate_rank([*a, *board])
            theirs = evaluate_rank([*b, *board])
            points += 1.0 if mine > theirs else 0.5 if mine == theirs else 0.0

        row.append(points / EQUITY_SAMPLES)

    return row


def equity_matrix(pool: ProcessPoolExecutor, cache: Path | None = None) -> Matrix:
    """``matrix[i][j]``: the all-in equity of hand ``i`` against hand ``j``."""
    if cache is not None and cache.exists():
        return pickle.loads(cache.read_bytes())

    matrix = [[0.5] * SIZE for _ in range(SIZE)]

    for i, row in enumerate(pool.map(_equity_row, range(SIZE))):
        for offset, share in enumerate(row):
            j = i + offset
            matrix[i][j] = share
            matrix[j][i] = 1.0 - share

    if cache is not None:
        cache.write_bytes(pickle.dumps(matrix))

    return matrix


# --- Solving -------------------------------------------------------------------------


def _dot(row: Sequence[float], vector: Sequence[float]) -> float:
    return sum(map(operator.mul, row, vector))


def _transpose(matrix: Matrix) -> Matrix:
    return [list(column) for column in zip(*matrix, strict=True)]


def solve_jam(
    game: JamGame, equity: Matrix, weights: Matrix, iterations: int = ITERATIONS
) -> JamSolution:
    """The equilibrium of the all-in game (see the module's documentation)."""
    stack = game.stack
    weighted_equity = [
        list(map(operator.mul, w_row, e_row))
        for w_row, e_row in zip(weights, equity, strict=True)
    ]
    weighted_loss = [
        [w - we for w, we in zip(w_row, we_row, strict=True)]
        for w_row, we_row in zip(weights, weighted_equity, strict=True)
    ]
    weights_t = _transpose(weights)
    loss_t = _transpose(weighted_loss)
    priors = [c.prior or (1.0,) * SIZE for c in game.callers]
    prior_mass = [[_dot(row, prior) for row in weights] for prior in priors]
    pots = [2 * stack + game.pot - game.jammer_posted - c.posted for c in game.callers]

    def jam_values(calls: list[list[float]]) -> list[float]:
        before = [1.0] * SIZE
        values = [0.0] * SIZE

        for caller_index, call in enumerate(calls):
            active = list(map(operator.mul, priors[caller_index], call))
            mass = prior_mass[caller_index]
            pot = pots[caller_index]

            for h in range(SIZE):
                if not mass[h] or not before[h]:
                    continue

                called = _dot(weights[h], active)

                if called:
                    won = _dot(weighted_equity[h], active)
                    values[h] += (
                        before[h]
                        * (won * pot - (stack - game.jammer_posted) * called)
                        / mass[h]
                    )
                    before[h] *= 1.0 - called / mass[h]

        return [v + b * game.pot for v, b in zip(values, before, strict=True)]

    def call_values(jam: list[float], caller_index: int) -> list[float]:
        caller = game.callers[caller_index]
        pot = pots[caller_index]
        values = []

        for x in range(SIZE):
            reach = _dot(weights_t[x], jam)

            if not reach:
                values.append(0.0)
                continue

            lost = _dot(loss_t[x], jam)
            values.append((pot * lost - (stack - caller.posted) * reach) / reach)

        return values

    jam_regret = [[0.0, 0.0] for _ in range(SIZE)]
    call_regrets = [[[0.0, 0.0] for _ in range(SIZE)] for _ in game.callers]
    jam_sum = [0.0] * SIZE
    call_sums = [[0.0] * SIZE for _ in game.callers]
    weight_sum = 0.0

    for iteration in range(1, iterations + 1):
        calls = [_matching(regret) for regret in call_regrets]
        values = jam_values(calls)
        jam = _matching(jam_regret)
        _update(jam_regret, jam, values)
        jam = _matching(jam_regret)

        for index, regret in enumerate(call_regrets):
            values = call_values(jam, index)
            _update(regret, calls[index], values)
            calls[index] = _matching(regret)

        weight_sum += iteration

        for h in range(SIZE):
            jam_sum[h] += iteration * jam[h]

        for total, call in zip(call_sums, calls, strict=True):
            for x in range(SIZE):
                total[x] += iteration * call[x]

    jam = [value / weight_sum for value in jam_sum]
    calls = [[value / weight_sum for value in total] for total in call_sums]
    gap = _gap(jam, calls, jam_values, call_values, weights)

    return JamSolution(
        jam=tuple(jam), calls=tuple(tuple(call) for call in calls), gap=gap
    )


def _matching(regrets: list[list[float]]) -> list[float]:
    """The probability of the first action (all-in, or call)."""
    return [
        first / (first + second) if first + second > 0 else 0.5
        for first, second in regrets
    ]


def _update(regrets: list[list[float]], strategy: list[float], values: list[float]):
    """CFR+: the action's value against folding (0), regrets never below 0."""
    for regret, share, value in zip(regrets, strategy, values, strict=True):
        average = share * value
        regret[0] = max(0.0, regret[0] + value - average)
        regret[1] = max(0.0, regret[1] - average)


def _gap(jam, calls, jam_values, call_values, weights) -> float:  # noqa: ANN001
    """Average gain of a best response, over the jammer and the callers."""
    hand_weights = [sum(row) for row in weights]
    total = sum(hand_weights)
    values = jam_values(calls)
    gaps = [
        sum(
            w * (max(v, 0.0) - p * v)
            for w, v, p in zip(hand_weights, values, jam, strict=True)
        )
        / total
    ]

    for index, call in enumerate(calls):
        values = call_values(jam, index)
        gaps.append(
            sum(
                w * (max(v, 0.0) - p * v)
                for w, v, p in zip(hand_weights, values, call, strict=True)
            )
            / total
        )

    return max(gaps)


# --- The tournament spots ----------------------------------------------------------


def push_game(jammer: str, stack: float) -> JamGame:
    """Folded to ``jammer``, who goes all-in; the players behind call or fold."""
    behind = MTT_PLAYERS[MTT_PLAYERS.index(jammer) + 1 :]

    return JamGame(
        stack=stack,
        pot=BLINDS["SB"] + BLINDS["BB"] + MTT_ANTE,
        jammer_posted=BLINDS.get(jammer, 0.0),
        callers=tuple(Caller(name, BLINDS.get(name, 0.0)) for name in behind),
    )


def reshove_game(
    hero: str, opener: str, stack: float, opening_range: frozenset[str]
) -> JamGame:
    """``opener`` min-raises, ``hero`` goes all-in over it; the players
    behind, then the opener, call or fold."""
    behind = MTT_PLAYERS[MTT_PLAYERS.index(hero) + 1 :]
    prior = tuple(1.0 if hand in opening_range else 0.0 for hand in HANDS)
    callers = [Caller(name, BLINDS.get(name, 0.0)) for name in behind]
    callers.append(Caller(opener, RESHOVE_OPEN, prior))

    return JamGame(
        stack=stack,
        pot=BLINDS["SB"] + BLINDS["BB"] + MTT_ANTE + RESHOVE_OPEN,
        jammer_posted=BLINDS.get(hero, 0.0),
        callers=tuple(callers),
    )


def chart_spec(
    strategy: Strategy, act: str, reachable: frozenset[str] | None = None
) -> dict[str, str]:
    """A solved strategy as chart notation: ``act``, mixed, fold."""
    pure: set[str] = set()
    mostly: set[str] = set()
    sometimes: set[str] = set()

    for hand, share in zip(HANDS, strategy, strict=True):
        if reachable is not None and hand not in reachable:
            continue

        if share >= PURE_SHARE:
            pure.add(hand)
        elif share >= 0.5:
            mostly.add(hand)
        elif share > MIXED_SHARE:
            sometimes.add(hand)

    spec = {act: range_notation(pure)}

    if mostly:
        spec[f"{act}/fold"] = range_notation(mostly)

    if sometimes:
        spec[f"fold/{act}"] = range_notation(sometimes)

    return spec


def _solve_push(
    args: tuple[str, int, Matrix, Matrix],
) -> tuple[str, int, JamSolution]:
    jammer, depth, equity, weights = args
    return jammer, depth, solve_jam(push_game(jammer, depth), equity, weights)


def _solve_reshove(
    args: tuple[str, str, int, frozenset[str], Matrix, Matrix],
) -> tuple[str, str, int, JamSolution]:
    hero, opener, depth, opening, equity, weights = args
    game = reshove_game(hero, opener, depth, opening)

    return hero, opener, depth, solve_jam(game, equity, weights)


def opening_range(opener: str) -> frozenset[str]:
    """The opener's range: the 25 bb tournament chart, mixed hands included."""
    from backend.training.chart_data import MTT_OPEN
    from backend.training.charts import Act, chart_from_notation

    chart = chart_from_notation(
        MTT_OPEN[25][opener],
        format="mtt",
        players=8,
        depth=25,
        situation="open",
        hero=opener,
        villain=None,
    )

    return chart.labels_for(Act.RAISE)


def write_solutions(path: Path = SOLVED_MODULE, cache: Path | None = None) -> None:
    """Solve every tournament spot, in parallel, and write the module."""
    with ProcessPoolExecutor(os.cpu_count()) as pool:
        equity = equity_matrix(pool, cache)
        weights = combo_pair_counts()
        print("equities ready", file=sys.stderr)
        push_jobs = [
            (jammer, depth, equity, weights)
            for depth in MTT_PUSH_DEPTHS
            for jammer in MTT_PLAYERS[:-1]
        ]
        reshove_jobs = [
            (hero, opener, depth, opening_range(opener), equity, weights)
            for depth in MTT_RESHOVE_DEPTHS
            for index, opener in enumerate(MTT_PLAYERS[:-2])
            for hero in MTT_PLAYERS[index + 1 :]
        ]
        pushes = list(pool.map(_solve_push, push_jobs))
        reshoves = list(pool.map(_solve_reshove, reshove_jobs))

    push: dict[int, dict[str, dict[str, str]]] = {}
    push_calls: dict[int, dict[tuple[str, str], dict[str, str]]] = {}

    for jammer, depth, solution in pushes:
        print(
            f"push {jammer:>5} {depth:>2} bb: gap {solution.gap:.4f}", file=sys.stderr
        )
        push.setdefault(depth, {})[jammer] = chart_spec(solution.jam, "allin")
        game = push_game(jammer, depth)

        for caller, call in zip(game.callers, solution.calls, strict=True):
            push_calls.setdefault(depth, {})[(caller.name, jammer)] = chart_spec(
                call, "call"
            )

    reshove: dict[int, dict[tuple[str, str], dict[str, str]]] = {}
    reshove_calls: dict[int, dict[tuple[str, str], dict[str, str]]] = {}

    for hero, opener, depth, solution in reshoves:
        print(
            f"re-shove {hero:>5} vs {opener:>5} {depth:>2} bb: gap {solution.gap:.4f}",
            file=sys.stderr,
        )
        reshove.setdefault(depth, {})[(hero, opener)] = chart_spec(
            solution.jam, "allin"
        )
        reshove_calls.setdefault(depth, {})[(opener, hero)] = chart_spec(
            solution.calls[-1], "call", reachable=opening_range(opener)
        )

    path.write_text(
        solved_source(push, push_calls, reshove, reshove_calls), encoding="utf-8"
    )


def solved_source(push, push_calls, reshove, reshove_calls) -> str:  # noqa: ANN001
    lines = [
        '"""Tournament short-stack charts at equilibrium (chip EV), 8-max with a',
        "big-blind ante of one big blind.",
        "",
        "Generated by ``python -m backend.training.range_solver``; do not edit by",
        f"hand. CFR+, {ITERATIONS} iterations; equities from {EQUITY_SAMPLES} "
        "random boards",
        f"per pair of hands, seed {EQUITY_SEED}. Re-shoves are over a min-raise from",
        "the 25 bb opening ranges.",
        "",
        "MTT_PUSH[depth][jammer], MTT_PUSH_CALL[depth][(caller, jammer)],",
        "MTT_RESHOVE[depth][(hero, opener)] and",
        "MTT_RESHOVE_CALL[depth][(opener, hero)]: chart notation by action.",
        '"""',
        "",
        "Spec = dict[str, str]",
        "",
    ]

    for name, table, keyed in (
        ("MTT_PUSH", push, "str"),
        ("MTT_PUSH_CALL", push_calls, "tuple[str, str]"),
        ("MTT_RESHOVE", reshove, "tuple[str, str]"),
        ("MTT_RESHOVE_CALL", reshove_calls, "tuple[str, str]"),
    ):
        lines.append(f"{name}: dict[int, dict[{keyed}, Spec]] = {{")

        for depth, entries in table.items():
            lines.append(f"    {depth}: {{")

            for key, spec in entries.items():
                lines.append(f"        {key!r}: {{")

                for act, notation in spec.items():
                    lines.append(f"            {act!r}: {notation!r},")

                lines.append("        },")

            lines.append("    },")

        lines.append("}")
        lines.append("")

    return "\n".join(lines)


if __name__ == "__main__":
    cache_arg = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    write_solutions(cache=cache_arg)
