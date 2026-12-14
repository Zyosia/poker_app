"""The statistics of one or several sessions (V3.4.3): the session browser.

Each session is counted once (``session_stats``) and kept by the browser;
a selection of sessions adds those counts up (``combine``), so changing the
selection never counts a hand again.

Results are counted in chips and in big blinds of each hand (the blinds may
differ from one hand or one session to the next). The **all-in expectation**
replaces the result of each hand where you were all-in before the river with
what that all-in was worth on average: each pot you could win, times your
equity against the players who could win it too, at the moment the cards
were turned face up. The gap with the real result is the luck of the cards.
"""

import math
import zlib
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field

from backend.application.equity import EXACT_BOARD_LIMIT, EquityCalculator
from backend.application.game_modes import GameMode
from backend.application.hand_records import HandRecord, SessionRecord
from backend.poker_engine.constants import Card

from .my_stats import YOU, TournamentResults, add_finish, session_tendencies
from .stats import CONFIDENCE_Z, PlayerStats

ESTIMATE_EVALUATIONS = 4000
"""Hand evaluations for a pre-flop all-in (a seeded estimate): 2000 boards
heads-up, about ±2.2% on that all-in; over many all-ins the errors average
out, and a session of all-ins counts in a few seconds at most."""
PRECISE_EVALUATIONS = 20_000
"""The Precise accuracy (V3.4.4): five times as many, about ±1% heads-up."""
STEP_EVALUATIONS = 1000
"""At most this many evaluations in one ``SessionCounter.step`` (about
20 ms), so a screen counting between two frames stays fluid."""


@dataclass(frozen=True)
class HandPoint:
    """Your result in one hand."""

    net_chips: int
    net_bb: float
    expected_chips: float
    """The all-in expectation when you were all-in before the river, else the
    real result."""
    expected_bb: float
    showdown: bool


@dataclass
class PositionLine:
    hands: int = 0
    won: int = 0
    net_bb: float = 0.0

    @property
    def bb_per_100(self) -> float | None:
        return self.net_bb / self.hands * 100 if self.hands else None

    def merge(self, other: "PositionLine") -> None:
        self.hands += other.hands
        self.won += other.won
        self.net_bb += other.net_bb


@dataclass
class SessionStats:
    sessions: int = 0
    hands: int = 0
    hands_won: int = 0
    """Hands where you won chips."""
    net_chips: int = 0
    net_bb: float = 0.0
    bb_squared: float = 0.0
    showdowns: int = 0
    showdown_bb: float = 0.0
    """Big blinds won (or lost) in the hands that reached a showdown."""
    no_showdown_bb: float = 0.0
    biggest_win_bb: float = 0.0
    biggest_loss_bb: float = 0.0
    all_ins: int = 0
    """Hands where you were all-in before the river, cards face up."""
    all_ins_won: int = 0
    all_in_equity: float = 0.0
    """Sum of your equity in those all-ins (their average: equity / all_ins)."""
    all_in_actual_bb: float = 0.0
    all_in_expected_bb: float = 0.0
    positions: dict[str, PositionLine] = field(default_factory=dict)
    tendencies: PlayerStats = field(
        default_factory=lambda: PlayerStats(name=YOU, bot="human")
    )
    tournaments: TournamentResults = field(default_factory=TournamentResults)
    spins: TournamentResults = field(default_factory=TournamentResults)
    points: list[HandPoint] = field(default_factory=list)
    """Every hand, in the order played."""

    @property
    def bb_per_100(self) -> float | None:
        return self.net_bb / self.hands * 100 if self.hands else None

    @property
    def win_rate(self) -> float | None:
        """The share of hands where you won chips."""
        return self.hands_won / self.hands if self.hands else None

    @property
    def confidence_interval(self) -> tuple[float, float] | None:
        """95% confidence interval of the bb/100 win rate."""
        rate = self.bb_per_100

        if rate is None or self.hands < 2:
            return None

        mean = self.net_bb / self.hands
        variance = (self.bb_squared - self.hands * mean * mean) / (self.hands - 1)
        margin = CONFIDENCE_Z * math.sqrt(max(0.0, variance) / self.hands) * 100

        return rate - margin, rate + margin

    @property
    def luck_bb(self) -> float:
        """Real all-in results less their expectation (+: the cards helped)."""
        return self.all_in_actual_bb - self.all_in_expected_bb

    @property
    def expected_bb(self) -> float:
        """Your net result with every all-in at its expectation."""
        return self.net_bb - self.luck_bb

    def merge(self, other: "SessionStats") -> None:
        """Add ``other`` (played after this one) to these stats."""
        for name in (
            "sessions",
            "hands",
            "hands_won",
            "net_chips",
            "net_bb",
            "bb_squared",
            "showdowns",
            "showdown_bb",
            "no_showdown_bb",
            "all_ins",
            "all_ins_won",
            "all_in_equity",
            "all_in_actual_bb",
            "all_in_expected_bb",
        ):
            setattr(self, name, getattr(self, name) + getattr(other, name))

        self.biggest_win_bb = max(self.biggest_win_bb, other.biggest_win_bb)
        self.biggest_loss_bb = min(self.biggest_loss_bb, other.biggest_loss_bb)

        for position, line in other.positions.items():
            self.positions.setdefault(position, PositionLine()).merge(line)

        self.tendencies.merge(other.tendencies)

        for mine, theirs in (
            (self.tournaments, other.tournaments),
            (self.spins, other.spins),
        ):
            for name in ("played", "wins", "in_the_money", "invested", "prizes"):
                setattr(mine, name, getattr(mine, name) + getattr(theirs, name))

            mine.unfinished += theirs.unfinished

        self.points += other.points


class SessionCounter:
    """Counts the hands of one session a little at a time, so that a screen
    can count between two frames: a hand at a time, and an all-in before the
    river (the costly part) ``STEP_EVALUATIONS`` at a time."""

    def __init__(
        self, session: SessionRecord, evaluations: int = ESTIMATE_EVALUATIONS
    ) -> None:
        self.session = session
        self.evaluations = evaluations
        self.hands = [
            hand
            for hand in session.hands
            if hand.finished and session.human in hand.players
        ]
        self.counted = 0
        self.stats = SessionStats(sessions=1)
        self.finished = False
        self._job: AllInJob | None = None
        """The all-in of the next hand, being counted."""

    def step(self, evaluations: int | None = STEP_EVALUATIONS) -> bool:
        """Count the next hand, or up to ``evaluations`` more of its all-in
        (None: all of it); True once the session is done."""
        if self.counted < len(self.hands):
            hand = self.hands[self.counted]
            human = self.session.human

            if self._job is None:
                self._job = AllInJob(hand, human, self.evaluations)

            if not self._job.run(evaluations):
                return False

            _count_hand(self.stats, hand, human, self._job.result())
            self._job = None
            self.counted += 1

        if self.counted == len(self.hands) and not self.finished:
            self._finish()

        return self.finished

    def run(self, hands: int) -> bool:
        """Count up to ``hands`` more hands at once; True once done."""
        target = min(len(self.hands), self.counted + hands)

        while self.counted < target:
            self.step(None)

        return self.step(0) if self.counted == len(self.hands) else False

    def _finish(self) -> None:
        session = self.session
        self.stats.tendencies.merge(session_tendencies(session, self.hands))

        if session.mode == GameMode.TOURNAMENT:
            add_finish(self.stats.tournaments, session)
        elif session.mode == GameMode.SPIN:
            add_finish(self.stats.spins, session)

        self.finished = True


def session_stats(
    session: SessionRecord, evaluations: int = ESTIMATE_EVALUATIONS
) -> SessionStats:
    """Count every hand of one session."""
    counter = SessionCounter(session, evaluations)
    counter.run(len(counter.hands))

    return counter.stats


def _count_hand(
    stats: SessionStats,
    hand: HandRecord,
    human: str,
    expected: tuple[float, float] | None,
) -> None:
    """Count one hand; ``expected`` is its all-in expectation, if any."""
    net = hand.net_result(human)
    big_blind = hand.big_blind or 1
    net_bb = net / big_blind
    showdown = human in hand.showdown

    stats.hands += 1
    stats.hands_won += net > 0
    stats.net_chips += net
    stats.net_bb += net_bb
    stats.bb_squared += net_bb * net_bb
    stats.biggest_win_bb = max(stats.biggest_win_bb, net_bb)
    stats.biggest_loss_bb = min(stats.biggest_loss_bb, net_bb)

    if showdown:
        stats.showdowns += 1
        stats.showdown_bb += net_bb
    else:
        stats.no_showdown_bb += net_bb

    if expected is not None:
        expected_net, equity = expected
        stats.all_ins += 1
        stats.all_ins_won += net > 0
        stats.all_in_equity += equity
        stats.all_in_actual_bb += net_bb
        stats.all_in_expected_bb += expected_net / big_blind
    else:
        expected_net = float(net)

    position = hand.position_of(human)

    if position is not None:
        line = stats.positions.setdefault(str(position), PositionLine())
        line.hands += 1
        line.won += net > 0
        line.net_bb += net_bb

    stats.points.append(
        HandPoint(
            net_chips=net,
            net_bb=net_bb,
            expected_chips=expected_net,
            expected_bb=expected_net / big_blind,
            showdown=showdown,
        )
    )


class AllInJob:
    """The all-in expectation of one hand, counted in steps (``run``).

    Each pot counts with the equity of ``human`` among the players who can
    win it: alone, the pot is theirs (an uncalled bet comes back). Pots won
    by the same players share one count.
    """

    def __init__(
        self, hand: HandRecord, human: str, evaluations: int = ESTIMATE_EVALUATIONS
    ) -> None:
        self.hand = hand
        self.human = human
        self.applies = False
        """``human`` was all-in (or called one) before the river, every hand
        face up: there is an expectation to count."""
        self._counts: dict[tuple[str, ...], tuple[EquityCalculator, int]] = {}
        """The equity count of each group of players sharing a pot, and the
        boards it is to count."""
        board = _board_at_reveal(hand)

        if board is None or human not in hand.showdown:
            return

        contenders = tuple(hand.showdown)
        cards = {name: hand.hole_cards(name) for name in contenders}

        if any(not cards[name] or name in hand.hidden for name in contenders):
            return

        self.applies = True

        for pot in hand.pot_results:
            players = tuple(n for n in contenders if n in pot.eligible_players)

            if human in players and len(players) > 1 and players not in self._counts:
                self._counts[players] = _calculator(
                    [tuple(cards[n] or ()) for n in players], board, evaluations
                )

    @property
    def finished(self) -> bool:
        return all(calc.boards >= target for calc, target in self._counts.values())

    def run(self, evaluations: int | None = None) -> bool:
        """Count up to ``evaluations`` more (None: all); True once done."""
        for players, (calculator, target) in self._counts.items():
            left = target - calculator.boards

            if left <= 0:
                continue

            if evaluations is None:
                calculator.run(left)
                continue

            calculator.run(min(left, max(1, evaluations // len(players))))
            break

        return self.finished

    def result(self) -> tuple[float, float] | None:
        """What the all-in was worth on average (net chips) and the equity
        of ``human`` in the main pot; None when it does not apply."""
        if not self.applies:
            return None

        self.run()
        expected = 0.0
        main_equity: float | None = None

        for pot in self.hand.pot_results:
            if self.human not in pot.eligible_players:
                continue

            players = tuple(n for n in self.hand.showdown if n in pot.eligible_players)
            entry = self._counts.get(players)

            if entry is None:
                share = 1.0
            else:
                share = entry[0].result().equity[players.index(self.human)]

            expected += share * pot.amount

            if main_equity is None:
                main_equity = share

        return expected - self.hand.contributed(self.human), main_equity or 0.0


def all_in_expectation(
    hand: HandRecord, human: str, evaluations: int = ESTIMATE_EVALUATIONS
) -> tuple[float, float] | None:
    """What ``human``'s all-in was worth on average (net chips), and their
    equity in the main pot; None when they were not all-in (or called one)
    before the river with every hand face up."""
    return AllInJob(hand, human, evaluations).result()


def _board_at_reveal(hand: HandRecord) -> tuple[Card, ...] | None:
    """The board when the cards were turned face up, if before the river."""
    reveal = hand.revealed_after_action

    if reveal is None:
        return None

    event = next((e for e in hand.actions if e.sequence == reveal), None)

    if event is None:
        return None

    board = next(
        (s.community_cards for s in hand.streets if s.street == event.street), None
    )

    return board if board is not None and len(board) < 5 else None


def _calculator(
    hands: Sequence[Sequence[Card]], board: Sequence[Card], evaluations: int
) -> tuple[EquityCalculator, int]:
    """A seeded equity count of ``hands`` and the boards it is to count:
    every board when few enough, else ``evaluations`` shared by the hands."""
    known = [card for cards in hands for card in cards] + list(board)
    calculator = EquityCalculator(
        [tuple(cards) for cards in hands],
        board,
        seed=zlib.crc32("".join(known).encode()),
        exact_limit=EXACT_BOARD_LIMIT,
    )
    target = calculator.total_boards or max(1, evaluations // len(hands))

    return calculator, target


def combine(parts: Iterable[SessionStats]) -> SessionStats:
    """The stats of several sessions together (give them in the order played)."""
    total = SessionStats()

    for part in parts:
        total.merge(part)

    return total
