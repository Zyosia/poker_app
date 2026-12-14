"""Hand ranges: the 169 starting hands, range notation and preset ranges.

A range is a set of starting hands of the 13 × 13 grid: pairs on the
diagonal ("QQ"), suited hands above it ("AKs", 4 combinations each), offsuit
hands below it ("AKo", 12 combinations). Notation, as in common equity tools:

- ``QQ``, ``AKs``, ``AKo``, and ``AK`` for both suited and offsuit;
- ``QQ+`` (QQ to AA), ``A9s+`` (A9s to AKs), ``KTo+``, ``KT+``;
- ``22-55``, ``K9s-K6s``; hands separated by commas or spaces;
- a **weight** after a colon (V3.4.2), as solvers write it: ``AQs:0.5`` or
  ``A5s-A2s:50%`` for hands played only part of the time.

**Weights.** At equilibrium many hands are played two ways, each part of
the time (a mixed strategy): a button calls with A5s half the time and
3-bets it the other half. A range keeps such a hand with a weight from 0 to
1, the share of its combinations that take the line: AQs at 0.5 counts as
2 of its 4 combinations. Every combination of a hand weighs the same.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from functools import cache, cached_property
from itertools import combinations

from backend.poker_engine.constants import RANKS, SUITS, Card

Combo = tuple[Card, Card]

GRID_RANKS = RANKS[::-1]
"""A to 2: the order of the grid's rows and columns."""
TOTAL_COMBOS = 1326


def grid_label(row: int, column: int) -> str:
    """The hand of a grid cell: pairs on the diagonal, suited above it."""
    high, low = GRID_RANKS[min(row, column)], GRID_RANKS[max(row, column)]

    if row == column:
        return high + low

    return high + low + ("s" if row < column else "o")


ALL_LABELS: tuple[str, ...] = tuple(
    grid_label(row, column) for row in range(13) for column in range(13)
)


@cache
def label_combos(label: str) -> tuple[Combo, ...]:
    """The combinations of one starting hand ("AKs": 4, "AKo": 12, "QQ": 6).

    Cached: 169 small tuples, read again and again by the bots' ranges."""
    high, low = label[0], label[1]

    if high == low:
        return tuple(
            (high + first, high + second) for first, second in combinations(SUITS, 2)
        )

    if label.endswith("s"):
        return tuple((high + suit, low + suit) for suit in SUITS)

    return tuple(
        (high + first, low + second)
        for first in SUITS
        for second in SUITS
        if first != second
    )


@dataclass(frozen=True)
class HandRange:
    """A set of starting hands, some of them played only part of the time."""

    labels: frozenset[str]
    partial: frozenset[tuple[str, float]] = field(default=frozenset())
    """The hands of ``labels`` with a weight below 1, and their weight (the
    others weigh 1). Built by ``from_weights`` rather than by hand."""

    @classmethod
    def from_weights(cls, weights: Mapping[str, float]) -> "HandRange":
        """A range from each hand's weight; a weight of 0 leaves it out."""
        kept = {label: min(1.0, w) for label, w in weights.items() if w > 0}

        return cls(
            frozenset(kept),
            frozenset((label, w) for label, w in kept.items() if w < 1.0),
        )

    @classmethod
    def parse(cls, text: str) -> "HandRange":
        return cls.from_weights(parse_weighted_range(text))

    @cached_property
    def weights(self) -> dict[str, float]:
        """Every hand's weight, from 0 (excluded) to 1."""
        weights = dict.fromkeys(self.labels, 1.0)
        weights.update(self.partial)

        return weights

    def weight(self, label: str) -> float:
        return self.weights.get(label, 0.0)

    @property
    def is_weighted(self) -> bool:
        """True when some hand is played only part of the time."""
        return bool(self.partial)

    def combos(self) -> tuple[Combo, ...]:
        return tuple(
            combo
            for label in ALL_LABELS
            if label in self.labels
            for combo in label_combos(label)
        )

    def weighted_combos(self) -> tuple[tuple[Combo, float], ...]:
        """Every combination and the weight of its hand."""
        weights = self.weights

        return tuple(
            (combo, weights[label])
            for label in ALL_LABELS
            if label in weights
            for combo in label_combos(label)
        )

    @property
    def combo_count(self) -> int:
        """The combinations of the hands, whatever their weight."""
        return sum(len(label_combos(label)) for label in self.labels)

    @property
    def weighted_count(self) -> float:
        """The combinations counted with their weight (AQs at 0.5: 2)."""
        return sum(len(label_combos(label)) * w for label, w in self.weights.items())

    @property
    def share(self) -> float:
        """Share of all 1,326 starting combinations, weights included."""
        return self.weighted_count / TOTAL_COMBOS

    @property
    def notation(self) -> str:
        return weighted_notation(self.weights)


ANY_TWO = HandRange(frozenset(ALL_LABELS))


# --- Notation --------------------------------------------------------------------


def parse_range(text: str) -> set[str]:
    """The starting hands of a range written in notation, whatever their
    weight; raises ValueError."""
    return set(parse_weighted_range(text))


def parse_weighted_range(text: str) -> dict[str, float]:
    """Each hand of a range in notation and its weight (1 unless written
    "AQs:0.5"); a hand written twice keeps its last weight. Raises
    ValueError."""
    weights: dict[str, float] = {}

    for token in text.replace(",", " ").split():
        hands, colon, written = token.partition(":")
        weight = _parse_weight(written, token) if colon else 1.0

        for label in _parse_token(hands):
            weights[label] = weight

    return {label: weight for label, weight in weights.items() if weight > 0}


def _parse_weight(text: str, token: str) -> float:
    """ "0.5", "50%" or "50" (above 1: a percentage) as a share of 1."""
    percent = text.endswith("%")

    try:
        value = float(text.rstrip("%"))
    except ValueError:
        value = -1.0

    if percent or value > 1:
        value /= 100

    if not 0 <= value <= 1:
        raise ValueError(
            f"“{token}”: a weight goes from 0 to 1 (like AQs:0.5) or 0% to 100%."
        )

    return value


def _parse_token(token: str) -> set[str]:
    original = token
    token = token.upper().replace("10", "T")
    plus = token.endswith("+")
    token = token.rstrip("+")

    if "-" in token:
        first, last = token.split("-", 1)
        return _span(_hand(first, original), _hand(last, original), original)

    hand = _hand(token, original)

    if not plus:
        return _expand(hand)

    high, low, kind = hand

    if high == low:  # QQ+: up to aces.
        return _span(hand, ("A", "A", kind), original)

    top_kicker = GRID_RANKS[GRID_RANKS.index(high) + 1]  # A9s+: up to AKs.

    return _span(hand, (high, top_kicker, kind), original)


def _hand(token: str, original: str) -> tuple[str, str, str]:
    """(high rank, low rank, "s" / "o" / "" for both)."""
    kind = ""

    if len(token) == 3 and token[2] in "SO":
        kind = token[2].lower()
        token = token[:2]

    if len(token) != 2 or token[0] not in RANKS or token[1] not in RANKS:
        raise ValueError(f"“{original}” is not a hand of a range (like AKs or QQ+).")

    high, low = sorted(token, key=GRID_RANKS.index)

    if high == low and kind:
        raise ValueError(f"“{original}”: a pair is neither suited nor offsuit.")

    return high, low, kind


def _expand(hand: tuple[str, str, str]) -> set[str]:
    high, low, kind = hand

    if high == low:
        return {high + low}

    kinds = [kind] if kind else ["s", "o"]

    return {high + low + k for k in kinds}


def _span(
    first: tuple[str, str, str], last: tuple[str, str, str], original: str
) -> set[str]:
    """Every hand from ``first`` to ``last``: pairs, or one high card's kickers."""
    if first[0] == first[1] and last[0] == last[1]:
        ranks = _between(first[0], last[0])
        return {rank + rank for rank in ranks}

    if first[0] != last[0] or first[2] != last[2] or first[0] in (first[1], last[1]):
        raise ValueError(
            f"“{original}” is not a span of hands (like K9s-K6s or 22-55)."
        )

    labels: set[str] = set()

    for kicker in _between(first[1], last[1]):
        labels |= _expand((first[0], kicker, first[2]))

    return labels


def _between(first: str, last: str) -> list[str]:
    start, end = sorted((GRID_RANKS.index(first), GRID_RANKS.index(last)))

    return list(GRID_RANKS[start : end + 1])


def format_weight(weight: float) -> str:
    """0.5 → "0.5", 0.333333 → "0.333"."""
    return f"{round(weight, 3):g}"


def weighted_notation(weights: Mapping[str, float]) -> str:
    """The notation of a weighted range: the full hands first, then each
    weight's hands with their weight ("QQ+, AKs, AQs:0.5, A5s-A2s:0.5")."""
    by_weight: dict[float, set[str]] = {}

    for label, weight in weights.items():
        by_weight.setdefault(round(min(weight, 1.0), 3), set()).add(label)

    parts: list[str] = []

    for weight in sorted(by_weight, reverse=True):
        text = range_notation(by_weight[weight])

        if weight >= 1:
            parts.append(text)
        else:
            suffix = f":{format_weight(weight)}"
            parts.extend(part + suffix for part in text.split(", "))

    return ", ".join(part for part in parts if part and not part.startswith(":"))


def range_notation(labels: frozenset[str] | set[str]) -> str:
    """The shortest usual notation of a set of hands ("TT+, A9s+, KQo")."""
    parts = _runs(
        [rank + rank for rank in GRID_RANKS if rank + rank in labels],
        top=f"{GRID_RANKS[0]}{GRID_RANKS[0]}",
    )

    for kind in ("s", "o"):
        for high_index, high in enumerate(GRID_RANKS[:-1]):
            kickers = [
                high + low + kind
                for low in GRID_RANKS[high_index + 1 :]
                if high + low + kind in labels
            ]
            parts += _runs(kickers, top=high + GRID_RANKS[high_index + 1] + kind)

    return ", ".join(parts)


def _runs(labels: list[str], top: str) -> list[str]:
    """Group hands that follow each other in the grid: "QQ+", "K9s-K6s"."""
    if not labels:
        return []

    order = [label for label in ALL_LABELS if label in labels]
    runs: list[list[str]] = []

    for label in order:
        if runs and _follows(runs[-1][-1], label):
            runs[-1].append(label)
        else:
            runs.append([label])

    texts = []

    for run in runs:
        if len(run) == 1:
            texts.append(run[0])
        elif run[0] == top:
            texts.append(_plus(run[-1]))
        else:
            texts.append(f"{run[0]}-{run[-1]}")

    return texts


def _plus(label: str) -> str:
    return f"{label}+"


def _follows(previous: str, label: str) -> bool:
    """True when ``label`` is the next hand down from ``previous``."""
    if previous[0] == previous[1]:
        return (
            label[0] == label[1]
            and GRID_RANKS.index(label[0]) == GRID_RANKS.index(previous[0]) + 1
        )

    return (
        label[0] == previous[0]
        and label[2:] == previous[2:]
        and GRID_RANKS.index(label[1]) == GRID_RANKS.index(previous[1]) + 1
    )


# --- Presets ---------------------------------------------------------------------

PRESET_RANGES: dict[str, str] = {
    "UTG open": "22+, A2s+, KTs+, QTs+, JTs, T9s, 98s, 87s, ATo+, KJo+",
    "HJ open": (
        "22+, A2s+, K8s+, Q9s+, J9s+, T9s, 98s, 87s, 76s, 65s, A9o+, KTo+, QTo+, JTo"
    ),
    "CO open": (
        "22+, A2s+, K5s+, Q8s+, J8s+, T8s+, 97s+, 86s+, 75s+, 65s, 54s, "
        "A7o+, A5o, K9o+, Q9o+, J9o+, T9o"
    ),
    "BTN open": (
        "22+, A2s+, K2s+, Q4s+, J6s+, T6s+, 96s+, 85s+, 74s+, 63s+, 53s+, 43s, "
        "A2o+, K7o+, Q8o+, J8o+, T8o+, 97o+, 87o"
    ),
    "SB open": (
        "22+, A2s+, K2s+, Q5s+, J7s+, T7s+, 96s+, 86s+, 75s+, 64s+, 54s, "
        "A2o+, K8o+, Q9o+, J9o+, T9o"
    ),
    "BB vs BTN open — call": (
        "22-99, A2s-AJs, K2s-KJs, Q2s-QJs, J4s-JTs, T6s-T9s, 96s+, 85s+, 74s+, "
        "63s+, 53s+, 43s, A2o-AJo, K7o-KJo, Q8o-QJo, J8o-JTo, T8o+, 97o+, 87o, 76o"
    ),
    "BB vs BTN open — 3-bet": (
        "TT+, AQs+, A5s-A3s, KQs, K9s, QTs, J9s, T8s, 76s, AQo+"
    ),
    "SB vs BTN open — 3-bet": "99+, ATs+, A5s-A2s, KTs+, QTs+, JTs, AJo+, KQo",
    "BTN vs CO open — 3-bet": "TT+, AJs+, A5s-A4s, KQs, KTs, QJs, JTs, AQo+",
    "BTN vs CO open — call": (
        "22-99, ATs-A6s, K9s-KJs, Q9s+, J9s+, T8s+, 97s+, 86s+, 75s+, 65s, 54s, "
        "AJo-ATo, KJo+, QJo"
    ),
    "Premium (top 3%)": "QQ+, AKs, AKo",
    "Any two": "22+, A2+, K2+, Q2+, J2+, T2+, 92+, 82+, 72+, 62+, 52+, 42+, 32",
}
"""Approximations of common 100 BB 6-max cash-game charts, to start from."""


def preset_range(name: str) -> HandRange:
    return HandRange.parse(PRESET_RANGES[name])
