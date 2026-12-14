"""The statistics of a replayed hand (V3.4.3): the replayer's "Stats" mode.

- **Equity** (``ReplayEquity``): each player's chance of winning the pot with
  the cards they really held, at any step of the hand. It changes only when a
  card is dealt or a player folds, so it is computed once per such moment and
  kept. A player whose cards nobody saw is given a random hand.
- **Decisions** (``Decision``): facing a bet, what calling costs, what it can
  win, the equity it needs (pot odds) and what it wins on average with the
  equity the player really had, if nobody bets afterwards.

Every figure is counted with the equity calculator: exactly once the flop is
dealt (every board counted), by a seeded estimate before it (the same hand
always shows the same numbers).
"""

import zlib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from backend.poker_engine.constants import Card
from backend.poker_engine.hand_evaluator import evaluate_hand
from backend.poker_engine.models import ActionEvent, Hand

from .equity import EXACT_BOARD_LIMIT, EquityCalculator
from .replay import HandReplay

ESTIMATE_EVALUATIONS = 8000
"""Hand evaluations for an estimate: 4000 boards heads-up (about ±1.5%),
1333 six-handed (about ±2.2%)."""
PRECISE_EVALUATIONS = 40_000
"""The Precise accuracy (V3.4.4): five times as many, about ±0.7%
heads-up and ±1% six-handed."""
FIRST_EVALUATIONS = ESTIMATE_EVALUATIONS
"""Counted at once when a state is first shown (about 50 ms)."""
REFINE_EVALUATIONS = 2000
"""Counted at a time in the background (about 15 ms)."""

StateKey = tuple[tuple[str, ...], tuple[Card, ...]]
"""The players still in the hand and the board: what the equity depends on."""


@dataclass(frozen=True)
class Decision:
    """A player facing a bet: ``to_call`` chips can win ``winnable`` chips."""

    player: str
    to_call: int
    """What a call costs (no more than the player's stack)."""
    winnable: int
    """The pot a call competes for, the call included: every chip in the pot
    up to what the caller will have put in (more goes to a side pot)."""

    @property
    def required(self) -> float:
        """The equity a call needs to break even: call / pot after the call."""
        return self.to_call / self.winnable if self.winnable else 0.0

    def ev(self, equity: float) -> float:
        """What calling wins on average with ``equity``, compared with a fold
        (what is already in the pot is gone either way), if nobody bets
        afterwards: equity × pot after the call − call."""
        return equity * self.winnable - self.to_call


@dataclass(frozen=True)
class StepFacts:
    """The table after one step of a replay."""

    street: str
    board: tuple[Card, ...]
    active: tuple[str, ...]
    """The players still in the hand, in seat order."""
    actor: str | None
    """The player to act next, if any."""
    decision: Decision | None
    """The bet the next player faces, if any."""
    event: ActionEvent | None
    """The action this step played (None: the deal, or cards dealt)."""
    finished: bool

    @property
    def key(self) -> StateKey:
        return self.active, self.board


@dataclass(frozen=True)
class EquityView:
    """Each player's equity (0 to 1) by name, and how it was counted."""

    shares: Mapping[str, float]
    exact: bool
    boards: int
    """Boards counted (exact) or dealt at random (estimate)."""
    margin: float = 0.0
    """The largest 95% margin of error of an estimate (0 when exact)."""


def decision_for(hand: Hand) -> Decision | None:
    """The bet the player to act faces, or None when they can check."""
    player = hand.current_player

    if player is None:
        return None

    to_call = min(hand.current_bet - player.current_bet, player.stack)

    if to_call <= 0:
        return None

    total = player.total_contribution + to_call
    winnable = hand.dead_money + sum(
        min(other.total_contribution, total)
        for other in hand.table.players
        if other is not player
    )

    return Decision(player=player.name, to_call=to_call, winnable=winnable + total)


def facts_of(hand: Hand, event: ActionEvent | None) -> StepFacts:
    return StepFacts(
        street=hand.street,
        board=tuple(hand.community_cards),
        active=tuple(p.name for p in hand.table.players if p.is_active),
        actor=None if hand.current_player is None else hand.current_player.name,
        decision=decision_for(hand),
        event=event,
        finished=hand.finished,
    )


def replay_facts(replay: HandReplay) -> list[StepFacts]:
    """The facts of every step of ``replay``, the deal (step 0) first."""
    hand = replay.start()
    facts = [facts_of(hand, None)]

    while not hand.finished:
        event = replay.advance(hand)
        facts.append(facts_of(hand, event))

    return facts


def made_hand(cards: Sequence[Card], board: Sequence[Card]) -> str | None:
    """The best hand ``cards`` make with ``board`` ("Two pair"), from the flop."""
    if len(board) < 3 or len(cards) != 2:
        return None

    return evaluate_hand(list(cards), list(board)).name


class ReplayEquity:
    """The equity of the players of one hand, counted once per state.

    An estimate is counted in steps (V3.4.4): ``view`` counts the first
    ``FIRST_EVALUATIONS`` at once, so the step shown never waits, and
    ``refine`` counts the rest, ``REFINE_EVALUATIONS`` at a time, up to
    ``evaluations`` (the accuracy chosen in the settings).
    """

    def __init__(
        self,
        hole_cards: Mapping[str, Sequence[Card] | None],
        evaluations: int = ESTIMATE_EVALUATIONS,
    ) -> None:
        """``hole_cards`` by name; None for a hand nobody saw (random)."""
        self.hole_cards = dict(hole_cards)
        self.evaluations = evaluations
        self._calculators: dict[StateKey, tuple[EquityCalculator, int]] = {}
        """Each state's calculator and the boards it is to count."""
        self._views: dict[StateKey, EquityView] = {}

    def set_evaluations(self, evaluations: int) -> None:
        """Count every estimate up to ``evaluations`` (more: ``refine`` goes
        on; fewer: what is counted already is kept)."""
        self.evaluations = evaluations

        for key, (calculator, _) in list(self._calculators.items()):
            if not calculator.exact:
                self._calculators[key] = (calculator, self._target(key))

    def known(self, key: StateKey) -> EquityView | None:
        """The equity of a state counted so far (maybe not to the end)."""
        return self._views.get(key)

    def done(self, key: StateKey) -> bool:
        """The state is counted to the end."""
        entry = self._calculators.get(key)

        if entry is None:
            return key in self._views  # A single player: nothing to count.

        calculator, target = entry

        return calculator.boards >= target

    def view(self, key: StateKey) -> EquityView:
        """The equity of the players ``key`` names on its board: counted at
        once the first time (exactly, or a first estimate)."""
        view = self._views.get(key)

        if view is None:
            view = self._start(key)

        return view

    def refine(self, key: StateKey) -> bool:
        """Count a little more of a state's estimate; True once done."""
        self.view(key)
        entry = self._calculators.get(key)

        if entry is None:
            return True

        calculator, target = entry
        boards = REFINE_EVALUATIONS // max(1, len(key[0]))
        calculator.run(max(1, min(boards, target - calculator.boards)))
        self._views[key] = self._view_of(key, calculator)

        return self.done(key)

    def _target(self, key: StateKey) -> int:
        """The boards an estimate of ``key`` counts in all."""
        return max(1, self.evaluations // max(1, len(key[0])))

    def _start(self, key: StateKey) -> EquityView:
        active, board = key

        if len(active) < 2:
            view = EquityView({name: 1.0 for name in active}, exact=True, boards=1)
            self._views[key] = view
            return view

        hands = [self.hole_cards.get(name) for name in active]
        known = [card for cards in hands if cards for card in cards]
        # Seeded from the cards in sight: the same state, the same numbers.
        seed = zlib.crc32("".join(known + list(board)).encode())
        calculator = EquityCalculator(
            [tuple(cards) if cards else None for cards in hands],
            board,
            seed=seed,
            exact_limit=EXACT_BOARD_LIMIT,
        )

        if calculator.total_boards:
            target = calculator.total_boards
            calculator.run(target)
        else:
            target = self._target(key)
            calculator.run(min(target, FIRST_EVALUATIONS // len(active)))

        self._calculators[key] = (calculator, target)
        view = self._views[key] = self._view_of(key, calculator)

        return view

    @staticmethod
    def _view_of(key: StateKey, calculator: EquityCalculator) -> EquityView:
        result = calculator.result()

        return EquityView(
            dict(zip(key[0], result.equity, strict=True)),
            exact=calculator.exact,
            boards=calculator.boards,
            margin=max(result.margins or (0.0,)),
        )


def street_starts(facts: Sequence[StepFacts]) -> list[tuple[str, int]]:
    """Each street of the hand and the step its cards were dealt (the deal
    for the pre-flop)."""
    starts: list[tuple[str, int]] = []

    for step, fact in enumerate(facts):
        if not starts or starts[-1][0] != fact.street:
            starts.append((fact.street, step))

    return starts
