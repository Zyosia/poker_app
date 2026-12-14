"""Pre-flop charts: what to do with each starting hand in one spot.

A chart is one spot of one format at one stack depth: "CO open, cash game,
6-max, 100 bb", "BB facing a BTN all-in, MTT, 10 bb". It gives each of the
169 starting hands an action; a hand that is not listed folds.

**Mixed hands.** At equilibrium, hands on the edge of a range are played two
ways, each part of the time (a solver raises 22 under the gun of a 6-max
table some of the time, folds it the rest). A chart lists them with both
actions: both are right answers in the quiz, the first being the more
frequent. Every other hand has exactly one right action.

**Amounts** are in big blinds. ``depth`` is the effective stack before the
hand: what the shortest of the players involved has in front of them.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum

from backend.application.ranges import ALL_LABELS, HandRange, label_combos, parse_range

TOTAL_COMBOS = 1326


class Format(StrEnum):
    CASH = "cash"
    MTT = "mtt"
    SPIN = "spin"


FORMAT_NAMES: dict[Format, str] = {
    Format.CASH: "Cash game",
    Format.MTT: "Tournament (MTT)",
    Format.SPIN: "Spin & Go",
}

TABLE_POSITIONS: dict[int, tuple[str, ...]] = {
    2: ("SB", "BB"),
    3: ("BTN", "SB", "BB"),
    6: ("UTG", "HJ", "CO", "BTN", "SB", "BB"),
    8: ("UTG", "UTG+1", "LJ", "HJ", "CO", "BTN", "SB", "BB"),
}
"""The seats of a table, in the order they act pre-flop. Heads-up, the small
blind is the button."""

POSITION_NAMES: dict[str, str] = {
    "UTG": "Under the gun",
    "UTG+1": "Under the gun + 1",
    "LJ": "Lojack",
    "HJ": "Hijack",
    "CO": "Cutoff",
    "BTN": "Button",
    "SB": "Small blind",
    "BB": "Big blind",
}


class Situation(StrEnum):
    OPEN = "open"
    """Folded to the hero, stacks deep enough to raise: fold, limp or raise."""
    VS_OPEN = "vs_open"
    """Facing a raise: fold, call or 3-bet."""
    VS_THREE_BET = "vs_3bet"
    """The hero opened and faces a 3-bet: fold, call or 4-bet."""
    PUSH = "push"
    """Folded to a short stack: all-in or fold."""
    VS_PUSH = "vs_push"
    """Facing an all-in: call or fold."""
    RESHOVE = "reshove"
    """Facing an open with a short stack: all-in (a re-steal) or fold."""


SITUATION_NAMES: dict[Situation, str] = {
    Situation.OPEN: "Open (first in)",
    Situation.VS_OPEN: "Facing an open",
    Situation.VS_THREE_BET: "Facing a 3-bet",
    Situation.PUSH: "Push or fold",
    Situation.VS_PUSH: "Facing an all-in",
    Situation.RESHOVE: "Re-shove over an open",
}


class Act(StrEnum):
    FOLD = "fold"
    CALL = "call"
    LIMP = "limp"
    RAISE = "raise"
    ALL_IN = "allin"


BASE_ACTS: dict[Situation, tuple[Act, ...]] = {
    Situation.OPEN: (Act.FOLD, Act.RAISE),
    Situation.VS_OPEN: (Act.FOLD, Act.CALL, Act.RAISE),
    Situation.VS_THREE_BET: (Act.FOLD, Act.CALL, Act.RAISE),
    Situation.PUSH: (Act.FOLD, Act.ALL_IN),
    Situation.VS_PUSH: (Act.FOLD, Act.CALL),
    Situation.RESHOVE: (Act.FOLD, Act.ALL_IN),
}
"""The answers offered in each situation, whatever the chart."""
ACT_ORDER: tuple[Act, ...] = (Act.FOLD, Act.LIMP, Act.CALL, Act.RAISE, Act.ALL_IN)


def act_label(act: Act, situation: Situation) -> str:
    """ "3-bet" rather than "Raise" when facing an open, and so on."""
    if act == Act.RAISE:
        return {
            Situation.VS_OPEN: "3-bet",
            Situation.VS_THREE_BET: "4-bet",
        }.get(situation, "Raise")

    return {
        Act.FOLD: "Fold",
        Act.CALL: "Call",
        Act.LIMP: "Limp",
        Act.ALL_IN: "All-in",
    }[act]


class Source(StrEnum):
    SOLVED = "solved"
    """Computed by this project (``range_solver``)."""
    AUTHORED = "authored"
    """Written from published solver-based charts (``chart_data``)."""


BLINDS: dict[str, float] = {"SB": 0.5, "BB": 1.0}


@dataclass(frozen=True)
class Chart:
    """One spot of one format at one stack depth, and its answers."""

    format: Format
    players: int
    """The table's size: 6 (cash), 8 (MTT), 3 or 2 (Spin & Go)."""
    depth: int
    situation: Situation
    hero: str
    villain: str | None
    """The opener, the 3-bettor or the player all-in (None: folded to you)."""
    actions: Mapping[Act, frozenset[str]]
    """The hands played one way only (folds are not listed)."""
    mixed: Mapping[str, tuple[Act, Act]] = field(default_factory=dict)
    """Hands played both ways; the first action is the more frequent."""
    raise_to: float | None = None
    """The size of a raise (open, 3-bet or 4-bet), in big blinds."""
    villain_bet: float | None = None
    """What the villain put in: the open, the 3-bet or the all-in."""
    hero_bet: float | None = None
    """What the hero put in before: the open facing a 3-bet."""
    ante: float = 0.0
    """Antes in the pot, in big blinds (a big-blind ante: 1)."""
    source: Source = Source.AUTHORED
    note: str = ""
    reachable: frozenset[str] | None = None
    """The hands the hero can hold here (facing a 3-bet: the hands they
    opened), None: any hand."""

    # --- Identity ---------------------------------------------------------------

    @property
    def key(self) -> str:
        return "-".join(
            (
                self.format,
                str(self.players),
                str(self.depth),
                self.situation,
                self.hero,
                self.villain or "",
            )
        )

    @property
    def positions(self) -> tuple[str, ...]:
        return TABLE_POSITIONS[self.players]

    @property
    def title(self) -> str:
        """ "CO open", "BB vs BTN open", "UTG vs BTN 3-bet"..."""
        hero, villain = self.hero, self.villain

        return {
            Situation.OPEN: f"{hero} open",
            Situation.VS_OPEN: f"{hero} vs {villain} open",
            Situation.VS_THREE_BET: f"{hero} vs {villain} 3-bet",
            Situation.PUSH: f"{hero} push",
            Situation.VS_PUSH: f"{hero} vs {villain} all-in",
            Situation.RESHOVE: f"{hero} re-shove vs {villain} open",
        }[self.situation]

    @property
    def table_name(self) -> str:
        if self.players == 2:
            return "heads-up"

        if self.players == 3:
            return "3-handed"

        return f"{self.players}-max"

    @property
    def description(self) -> str:
        """ "Cash game · 6-max · 100 bb"."""
        return f"{FORMAT_NAMES[self.format]} · {self.table_name} · {self.depth} bb"

    # --- Answers ----------------------------------------------------------------

    def action_of(self, label: str) -> Act:
        """The main action of a hand (the more frequent one when mixed)."""
        if label in self.mixed:
            return self.mixed[label][0]

        for act, labels in self.actions.items():
            if label in labels:
                return act

        return Act.FOLD

    def accepted(self, label: str) -> frozenset[Act]:
        """Every right answer for a hand: two for a mixed hand."""
        if label in self.mixed:
            return frozenset(self.mixed[label])

        return frozenset((self.action_of(label),))

    def is_mixed(self, label: str) -> bool:
        return label in self.mixed

    def can_hold(self, label: str) -> bool:
        """The hero can reach this spot with the hand."""
        return self.reachable is None or label in self.reachable

    @property
    def hands(self) -> tuple[str, ...]:
        """The hands the hero can hold here, in grid order."""
        return tuple(label for label in ALL_LABELS if self.can_hold(label))

    @property
    def acts(self) -> tuple[Act, ...]:
        """The answers offered for this chart, in display order."""
        present = set(BASE_ACTS[self.situation]) | set(self.actions)

        for pair in self.mixed.values():
            present |= set(pair)

        return tuple(act for act in ACT_ORDER if act in present)

    def labels_for(self, act: Act, mixed: bool = True) -> frozenset[str]:
        """The hands played ``act``: always, or also part of the time."""
        if act == Act.FOLD:
            played = set(self.mixed)

            for labels in self.actions.values():
                played |= labels

            folded = set(ALL_LABELS) - played

            if mixed:
                folded |= {h for h, pair in self.mixed.items() if Act.FOLD in pair}

            return frozenset(folded)

        labels = set(self.actions.get(act, frozenset()))

        if mixed:
            labels |= {h for h, pair in self.mixed.items() if act in pair}

        return frozenset(labels)

    def hand_range(self, act: Act, mixed: bool = True) -> HandRange:
        return HandRange(self.labels_for(act, mixed))

    def share(self, act: Act) -> float:
        """The share of all starting hands played ``act``; a mixed hand
        counts half for each of its two actions."""
        combos = 0.0

        for label in ALL_LABELS:
            count = len(label_combos(label))

            if label in self.mixed:
                combos += count / 2 * self.mixed[label].count(act)
            elif self.action_of(label) == act:
                combos += count

        return combos / TOTAL_COMBOS

    def played_share(self) -> float:
        """The share of hands not folded."""
        return 1.0 - self.share(Act.FOLD)

    # --- The pot --------------------------------------------------------------

    def posted(self, position: str) -> float:
        """What a seat has in front of it as the hero acts."""
        if position == self.hero and self.hero_bet is not None:
            return self.hero_bet

        if position == self.villain and self.villain_bet is not None:
            return self.villain_bet

        return BLINDS.get(position, 0.0)

    @property
    def pot(self) -> float:
        """Everything in the middle as the hero acts, antes included."""
        return self.ante + sum(self.posted(p) for p in self.positions)

    @property
    def to_call(self) -> float:
        """What the hero adds to call (0 when nobody raised)."""
        facing = max(self.posted(p) for p in self.positions)

        return max(0.0, min(facing, self.depth) - self.posted(self.hero))


def chart_from_notation(
    spec: Mapping[str, str],
    **fields: object,
) -> Chart:
    """A chart from ranges in notation: ``{"raise": "QQ+, AKs", "call":
    "JJ-22", "raise/call": "AQs"}``. A key with a slash lists mixed hands,
    the more frequent action first. Raises ValueError when a hand is listed
    twice: each hand has one entry."""
    actions: dict[Act, frozenset[str]] = {}
    mixed: dict[str, tuple[Act, Act]] = {}
    seen: dict[str, str] = {}

    for key, notation in spec.items():
        labels = parse_range(notation) if notation.strip() else set()

        for label in labels:
            if label in seen:
                raise ValueError(f"{label} is listed in both {seen[label]} and {key}.")

            seen[label] = key

        if "/" in key:
            first, second = (Act(part) for part in key.split("/"))

            for label in labels:
                mixed[label] = (first, second)
        else:
            act = Act(key)

            if act == Act.FOLD:
                continue

            actions[act] = frozenset(labels)

    return Chart(actions=actions, mixed=mixed, **fields)  # type: ignore[arg-type]
