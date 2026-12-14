"""Win probabilities (equity) of poker hands.

Two uses:

- **The run-out** (V1.0.1, ``calculate_equity``): the chances of the hands
  face up while the board is dealt after an all-in. With two cards or fewer
  to come, every possible board is counted, so the result is exact. Before
  the flop (about 1.7 million boards) it is estimated from a capped number
  of random boards, so the table never stalls.
- **The equity calculator** (V1.1, ``EquityCalculator``): hands, ranges
  (V1.1.1) or random hands (the range of any two cards) on any board. Every
  combination of the ranges and every board is counted when there are few
  enough; otherwise random deals (Monte Carlo) are drawn, as many as the
  caller asks for, in steps. Every combination of the ranges that does not
  share a card with another hand or the board counts in proportion to the
  weight of its hand (V3.4.2: a hand played half the time counts half).

The calculator also keeps, for each range, the equity of each of its hands
(``hand_breakdown``) and what card removal left of it (``range_info``): the
figures the equity screen shows to explain a result.

The random boards come from an RNG of their own, so the game's cards are
never affected, and the same seed always gives the same numbers. Only the
cards given are known: anyone else's cards count as unknown.
"""

import math
import random
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from itertools import combinations, product

from backend.poker_engine.constants import MAX_TABLE_SEATS, RANKS, SUITS, Card
from backend.poker_engine.hand_evaluator import evaluate_rank

from .ranges import ALL_LABELS, ANY_TWO, Combo, HandRange, label_combos

FULL_DECK: tuple[Card, ...] = tuple(rank + suit for rank in RANKS for suit in SUITS)
BOARD_SIZE = 5
HOLE_CARDS = 2
MAX_EXACT_CARDS_TO_COME = 2
ESTIMATE_EVALUATIONS = 4000
"""Hand evaluations allowed for a run-out estimate (about 40 ms, so the UI
never stalls): the number of random boards is this divided by the players."""
EXACT_BOARD_LIMIT = 50_000
"""The calculator counts every board up to this many (every hand known)."""
CONFIDENCE_Z = 1.96
"""Normal quantile of a 95% margin of error."""
MAX_SAMPLE_ATTEMPTS = 10_000
"""Random draws of the ranges' combinations allowed for one deal."""

PlayerHand = Sequence[Card] | HandRange | None
"""Two cards, a range, or None (no cards) for a random hand."""
Deal = tuple[list[tuple[Card, ...]], Sequence[Card], float]
"""The hands, the cards to come and the weight of the deal."""

COMBO_LABELS: dict[Combo, str] = {
    combo: label for label in ALL_LABELS for combo in label_combos(label)
}
"""The starting hand of each two-card combination."""


@dataclass(frozen=True)
class Equity:
    """Each player's share of the pot on average, from 0 to 1."""

    shares: tuple[float, ...]
    """In the order of the hands given; ties count as a share of the pot."""
    exact: bool
    """True when every board was counted, False for an estimate."""


@dataclass(frozen=True)
class EquityResult:
    """What the calculator has found so far, hand by hand."""

    equity: tuple[float, ...]
    """Share of the pot on average (a tie counts as a share)."""
    wins: tuple[float, ...]
    """Share of the boards won alone."""
    ties: tuple[float, ...]
    """Share of the boards split with other hands."""
    boards: int
    exact: bool
    margins: tuple[float, ...] | None
    """95% margin of error of each equity; None when exact."""


@dataclass(frozen=True)
class HandEquity:
    """One hand of a range in the results."""

    equity: float
    """The hand's share of the pot on average."""
    frequency: float
    """Its share of the range in the deals counted (weights and card
    removal included)."""


@dataclass(frozen=True)
class RangeInfo:
    """What is left of a range once the known cards are removed."""

    combos: int
    """Combinations of the range."""
    live: int
    """Those that share no card with the board or a hand face up."""
    weighted: float
    """The live ones counted with their weight."""


class EquityCalculator:
    """Equity of 2 to 9 hands or ranges, on a board of 0 to 5 cards."""

    def __init__(
        self,
        hands: Sequence[PlayerHand],
        board: Sequence[Card] = (),
        seed: int | None = None,
        exact_limit: float = EXACT_BOARD_LIMIT,
    ) -> None:
        """Each hand is two cards, a ``HandRange``, or None (or no cards) for
        a random hand. ``seed`` drives the random deals; up to
        ``exact_limit`` deals (combinations × boards), every deal is counted.
        """
        if not 2 <= len(hands) <= MAX_TABLE_SEATS:
            raise ValueError(f"Equity needs 2 to {MAX_TABLE_SEATS} hands.")

        if len(board) > BOARD_SIZE:
            raise ValueError("A board has at most five cards.")

        fixed: list[tuple[Card, ...] | None] = []
        ranges: list[HandRange] = []

        for hand in hands:
            if isinstance(hand, HandRange):
                ranges.append(hand)
                fixed.append(None)
            elif hand:
                if len(hand) != HOLE_CARDS:
                    raise ValueError("A hand has two cards, or none for a random hand.")

                fixed.append(tuple(hand))
            else:
                ranges.append(ANY_TWO)
                fixed.append(None)

        known = [card for hand in fixed if hand for card in hand] + list(board)
        known_set = set(known)

        if not known_set <= set(FULL_DECK):
            raise ValueError("Unknown card.")

        if len(known_set) != len(known):
            raise ValueError("A card appears twice.")

        self._fixed = fixed
        self._ranged = [index for index, hand in enumerate(fixed) if hand is None]
        self._choices: list[list[Combo]] = []
        self._weights: list[list[float]] = []
        self._cumulative: list[list[float] | None] = []
        """Running totals of the weights, None when every weight is 1."""
        self.range_info: dict[int, RangeInfo] = {}
        """For each hand given as a range (by its index)."""

        for index, hand_range in zip(self._ranged, ranges, strict=True):
            pairs = [
                (combo, weight)
                for combo, weight in hand_range.weighted_combos()
                if combo[0] not in known_set and combo[1] not in known_set
            ]

            if not pairs:
                raise ValueError(
                    f"Hand {index + 1}: no combination of its range is left "
                    "with the cards chosen."
                )

            combos = [combo for combo, _ in pairs]
            weights = [weight for _, weight in pairs]
            self._choices.append(combos)
            self._weights.append(weights)
            self._cumulative.append(
                None if min(weights) == 1.0 else list(_running_totals(weights))
            )
            self.range_info[index] = RangeInfo(
                combos=hand_range.combo_count, live=len(combos), weighted=sum(weights)
            )

        self._board = list(board)
        self._remaining = [card for card in FULL_DECK if card not in known_set]
        self._to_come = BOARD_SIZE - len(board)
        self.to_come = self._to_come
        """Board cards still to come."""
        self.unseen_cards = len(self._remaining) - HOLE_CARDS * len(self._ranged)
        """Cards the board can come from, once every hand is dealt."""
        boards = math.comb(self.unseen_cards, self._to_come)
        bound = math.prod(len(choices) for choices in self._choices) * boards
        self.exact = bound <= exact_limit
        self.total_boards: int | None = None
        """Every possible deal, when they are all counted."""
        self._deals: Iterator[Deal] = iter(())

        self.boards_per_deal = boards
        """Boards to come for one set of hands: C(cards left, cards to come)."""

        if self.exact:
            weighted = [
                (picked, math.prod(weights))
                for picked, weights in zip(
                    product(*self._choices), product(*self._weights), strict=True
                )
                if _disjoint(picked)
            ]

            if not weighted:
                raise ValueError("The ranges have no combination left together.")

            self.total_boards = len(weighted) * boards
            self._deals = self._exact_deals(weighted)
        elif not self._has_assignment(0, set()):
            raise ValueError("The ranges have no combination left together.")

        self._rng = random.Random(seed)

        count = len(hands)
        self._equity = [0.0] * count
        self._squares = [0.0] * count
        self._wins = [0.0] * count
        self._ties = [0.0] * count
        self._boards = 0
        self._weight = 0.0
        """Total weight of the deals counted (their number when unweighted)."""
        self._by_hand: dict[int, dict[str, list[float]]] = {
            index: {} for index in self._ranged
        }
        """Per range, per starting hand: [equity × weight, weight]."""

    @property
    def boards(self) -> int:
        """Boards counted so far."""
        return self._boards

    @property
    def finished(self) -> bool:
        """True once every board of an exact calculation was counted."""
        return self.exact and self._boards == self.total_boards

    def run(self, boards: int) -> int:
        """Count up to ``boards`` more boards; returns how many were counted.

        An exact calculation stops after its last board.
        """
        evaluate = evaluate_rank  # Looked up once per call (tests replace it).
        board = self._board
        equity, squares, wins, ties = (
            self._equity,
            self._squares,
            self._wins,
            self._ties,
        )
        by_hand = self._by_hand
        labels = COMBO_LABELS
        counted = 0
        total_weight = 0.0

        for _ in range(boards):
            dealt = self._deal()

            if dealt is None:
                break

            hands, full_board, weight = dealt
            strengths = [evaluate([*hand, *board, *full_board]) for hand in hands]
            best = max(strengths)
            winners = [index for index, value in enumerate(strengths) if value == best]
            share = 1 / len(winners)

            for index in winners:
                equity[index] += share * weight
                squares[index] += share * share * weight

                if len(winners) == 1:
                    wins[index] += weight
                else:
                    ties[index] += weight

            for index, tally in by_hand.items():
                label = labels[hands[index]]  # type: ignore[index]
                won = share * weight if index in winners else 0.0
                entry = tally.get(label)

                if entry is None:
                    tally[label] = [won, weight]
                else:
                    entry[0] += won
                    entry[1] += weight

            total_weight += weight
            counted += 1

        self._boards += counted
        self._weight += total_weight

        return counted

    def _deal(self) -> Deal | None:
        """The hands and the cards to come of the next deal; None at the end."""
        if self.exact:
            return next(self._deals, None)

        if not self._ranged:
            return (
                self._hands_with(()),
                self._rng.sample(self._remaining, self._to_come),
                1.0,
            )

        picked = self._sample_assignment()
        used = {card for combo in picked for card in combo}
        rest = [card for card in self._remaining if card not in used]

        return self._hands_with(picked), self._rng.sample(rest, self._to_come), 1.0

    def _hands_with(self, picked: Sequence[Combo]) -> list[tuple[Card, ...]]:
        """Every hand, the ranges' ones taken from ``picked`` in order."""
        chosen = iter(picked)

        return [hand if hand is not None else next(chosen) for hand in self._fixed]

    def _exact_deals(
        self, assignments: list[tuple[tuple[Combo, ...], float]]
    ) -> Iterator[Deal]:
        for picked, weight in assignments:
            used = {card for combo in picked for card in combo}
            rest = [card for card in self._remaining if card not in used]
            hands = self._hands_with(picked)

            for runout in combinations(rest, self._to_come):
                yield hands, runout, weight

    def _sample_assignment(self) -> tuple[Combo, ...]:
        """One combination per range, drawn in proportion to its weight among
        those that do not share a card (a draw that shares one is drawn
        again)."""
        choice = self._rng.choice
        choices = self._rng.choices

        def draw(combos: list[Combo], cumulative: list[float] | None) -> Combo:
            if cumulative is None:
                return choice(combos)

            return choices(combos, cum_weights=cumulative)[0]

        for _ in range(MAX_SAMPLE_ATTEMPTS):
            picked = tuple(
                draw(combos, cumulative)
                for combos, cumulative in zip(
                    self._choices, self._cumulative, strict=True
                )
            )

            if _disjoint(picked):
                return picked

        raise RuntimeError("The ranges hardly ever fit together; narrow them down.")

    def _has_assignment(self, index: int, used: set[Card]) -> bool:
        """True if the ranges from ``index`` on can avoid ``used`` and
        each other."""
        if index == len(self._choices):
            return True

        return any(
            self._has_assignment(index + 1, used | set(combo))
            for combo in self._choices[index]
            if not used & set(combo)
        )

    def result(self) -> EquityResult:
        boards = self._boards
        total = self._weight

        if boards == 0 or total <= 0:
            raise RuntimeError("No board has been counted yet.")

        equity = tuple(value / total for value in self._equity)
        margins = None

        if not self.exact:
            margins = tuple(
                CONFIDENCE_Z * math.sqrt(max(0.0, square / total - mean**2) / boards)
                for square, mean in zip(self._squares, equity, strict=True)
            )

        return EquityResult(
            equity=equity,
            wins=tuple(count / total for count in self._wins),
            ties=tuple(count / total for count in self._ties),
            boards=boards,
            exact=self.exact,
            margins=margins,
        )

    def hand_breakdown(self, index: int) -> dict[str, HandEquity]:
        """The equity of each starting hand of the range of hand ``index``,
        in the deals counted so far (empty for a hand face up)."""
        tally = self._by_hand.get(index, {})
        total = sum(weight for _, weight in tally.values())

        return {
            label: HandEquity(equity=won / weight, frequency=weight / total)
            for label, (won, weight) in tally.items()
            if weight > 0
        }


def _running_totals(weights: Sequence[float]) -> Iterator[float]:
    total = 0.0

    for weight in weights:
        total += weight
        yield total


def breakdown_equity(breakdown: Mapping[str, HandEquity]) -> float:
    """The range's equity from its hands: their equities, weighted by how
    often each was dealt."""
    return sum(hand.equity * hand.frequency for hand in breakdown.values())


def _disjoint(combos: Sequence[Combo]) -> bool:
    cards = [card for combo in combos for card in combo]

    return len(set(cards)) == len(cards)


def calculate_equity(
    hands: list[tuple[Card, ...]], board: list[Card], seed: int = 0
) -> Equity:
    """Return the equity of each hand face up on ``board`` (0 to 5 cards).

    Exact with two cards or fewer to come; otherwise an estimate from an RNG
    seeded with ``seed``, so the same situation always shows the same numbers.
    """
    if len(hands) < 2:
        raise ValueError("Equity needs at least two hands.")

    exact = BOARD_SIZE - len(board) <= MAX_EXACT_CARDS_TO_COME
    calculator = EquityCalculator(
        hands, board, seed=seed, exact_limit=math.inf if exact else 0
    )
    estimate_boards = max(1, ESTIMATE_EVALUATIONS // len(hands))
    calculator.run(calculator.total_boards or estimate_boards)

    return Equity(shares=calculator.result().equity, exact=calculator.exact)
