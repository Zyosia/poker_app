"""The arithmetic behind equity decisions (V3.4.2), for the equity screen.

- **Outs** (``count_outs``): with every hand face up on the flop or the turn,
  the cards that would put a trailing hand in front on the next card, and how
  the quick **rule of 2 and 4** compares with the exact odds of hitting them.
- **Calling** (``CallMath``): the pot odds of a call, the equity it needs,
  what it wins on average (EV) and, from the bettor's side, how often a bluff
  must work (alpha) and how much of a range must keep going (MDF).

Pure functions, no randomness: everything is counted exactly.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass

from backend.poker_engine.constants import Card
from backend.poker_engine.hand_evaluator import evaluate_rank

from .equity import FULL_DECK

BOARD_SIZE = 5
RULE_OF_FOUR_CORRECTION = 8
"""Past 8 outs the rule of 4 overestimates: take away 1 point per extra out."""


@dataclass(frozen=True)
class Outs:
    """The cards that bring one trailing hand in front on the next card."""

    player: int
    """Index of the hand."""
    winning: tuple[Card, ...]
    """Next cards after which it wins alone."""
    splitting: tuple[Card, ...]
    """Next cards after which it shares the best hand."""
    unseen: int
    """Cards not seen: the deck less the hands and the board."""
    to_come: int
    """Cards still to come: 2 on the flop, 1 on the turn."""

    @property
    def count(self) -> int:
        return len(self.winning)

    @property
    def rule_estimate(self) -> float:
        """The rule of 2 and 4, as a share: outs × 4 % with two cards to come
        (less the excess over 8 outs), outs × 2 % with one."""
        outs = self.count

        if self.to_come == 1:
            return min(1.0, outs * 2 / 100)

        estimate = outs * 4 - max(0, outs - RULE_OF_FOUR_CORRECTION)

        return min(1.0, estimate / 100)

    @property
    def hit_chance(self) -> float:
        """The exact chance that at least one out comes by the river."""
        return hit_chance(self.count, self.unseen, self.to_come)

    @property
    def next_card_chance(self) -> float:
        """The exact chance that the very next card is an out."""
        return self.count / self.unseen if self.unseen else 0.0


def hit_chance(outs: int, unseen: int, to_come: int) -> float:
    """1 − C(unseen − outs, to_come) / C(unseen, to_come)."""
    if unseen <= 0 or to_come <= 0:
        return 0.0

    missing = math.comb(max(0, unseen - outs), to_come)

    return 1 - missing / math.comb(unseen, to_come)


def count_outs(hands: Sequence[Sequence[Card]], board: Sequence[Card]) -> list[Outs]:
    """The outs of every hand behind on the flop or the turn (every hand face
    up). Empty before the flop and on the river, where outs mean nothing."""
    if len(board) not in (3, 4) or len(hands) < 2:
        return []

    known = {card for hand in hands for card in hand} | set(board)
    unseen = [card for card in FULL_DECK if card not in known]
    now = [evaluate_rank([*hand, *board]) for hand in hands]
    best_now = max(now)
    found: list[Outs] = []

    for player, strength in enumerate(now):
        if strength == best_now:
            continue

        winning: list[Card] = []
        splitting: list[Card] = []

        for card in unseen:
            values = [evaluate_rank([*hand, *board, card]) for hand in hands]
            best = max(values)

            if values[player] == best:
                if values.count(best) == 1:
                    winning.append(card)
                else:
                    splitting.append(card)

        found.append(
            Outs(
                player=player,
                winning=tuple(winning),
                splitting=tuple(splitting),
                unseen=len(unseen),
                to_come=BOARD_SIZE - len(board),
            )
        )

    return found


@dataclass(frozen=True)
class CallMath:
    """Facing a bet: the pot was ``pot``, then ``bet`` was put in."""

    pot: float
    bet: float

    @property
    def final_pot(self) -> float:
        """The pot once the call is in: pot + bet + call."""
        return self.pot + 2 * self.bet

    @property
    def odds(self) -> float:
        """Pot odds as "x to 1": what the call can win (pot + bet) per chip
        it costs."""
        return (self.pot + self.bet) / self.bet if self.bet > 0 else math.inf

    @property
    def required_equity(self) -> float:
        """The equity a call needs to break even: call / final pot."""
        return self.bet / self.final_pot if self.final_pot > 0 else 0.0

    def ev(self, equity: float) -> float:
        """What the call wins on average this hand: equity × final pot − call
        (no betting afterwards)."""
        return equity * self.final_pot - self.bet

    def implied_needed(self, equity: float) -> float:
        """What must be won later, on average when the hand gets there, for a
        call short of odds to break even: call / equity − final pot."""
        if equity <= 0:
            return math.inf

        return max(0.0, self.bet / equity - self.final_pot)

    @property
    def alpha(self) -> float:
        """How often a pure bluff of this size must make the opponent fold to
        break even: bet / (pot + bet)."""
        total = self.pot + self.bet

        return self.bet / total if total > 0 else 0.0

    @property
    def mdf(self) -> float:
        """Minimum defence frequency: the share of a range that must call (or
        raise) so that a bluff cannot profit at once: pot / (pot + bet)."""
        return 1 - self.alpha
