"""The pre-flop quiz: questions from the charts, answers and explanations.

A question is a chart (a spot) and a hand dealt there. The player picks an
action, then, for a raise, its size. The answer is right when the chart
plays the hand that way: for a mixed hand, either of its two actions. The
size is right when it is the chart's (its format's usual size).

**Which hands.** Dealt at random, most hands are clear folds. The
difficulty sets how often a question is a *border* hand instead: a hand
the chart mixes, or one beside a cell of the grid that the chart plays
another way (the decisions players get wrong):

- Easy: hands dealt at random;
- Normal: half border hands;
- Hard: border hands only.
"""

import random
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from enum import StrEnum

from backend.application.ranges import ALL_LABELS, GRID_RANKS, label_combos
from backend.poker_engine.constants import RANKS, SUITS, Card
from backend.poker_engine.hand_evaluator import evaluate_rank
from backend.training.charts import (
    FORMAT_NAMES,
    POSITION_NAMES,
    TABLE_POSITIONS,
    Act,
    Chart,
    Format,
    Situation,
    act_label,
)
from backend.training.library import RangeLibrary

DECK: tuple[Card, ...] = tuple(rank + suit for rank in RANKS for suit in SUITS)
EQUITY_SAMPLES = 3000
"""Random deals for the equity shown in an explanation (about ±1%)."""
NORMAL_BORDER_SHARE = 0.5
RECENT_HANDS = 6
"""A spot does not repeat one of its last hands this soon."""


class Difficulty(StrEnum):
    EASY = "easy"
    NORMAL = "normal"
    HARD = "hard"


DIFFICULTY_NAMES: dict[Difficulty, str] = {
    Difficulty.EASY: "Easy — hands dealt at random",
    Difficulty.NORMAL: "Normal — half close decisions",
    Difficulty.HARD: "Hard — close decisions only",
}


class Verdict(StrEnum):
    RIGHT = "right"
    MIXED = "mixed"
    """Right: a hand played both ways, and this is one of them."""
    WRONG = "wrong"


@dataclass(frozen=True)
class QuizSettings:
    """What the player chose before starting."""

    formats: frozenset[Format] = frozenset(Format)
    situations: frozenset[Situation] = frozenset(Situation)
    positions: frozenset[str] = frozenset(TABLE_POSITIONS[8])
    min_depth: int = 1
    max_depth: int = 100
    questions: int = 20
    """0: endless, until the player stops."""
    difficulty: Difficulty = Difficulty.NORMAL
    sizing: bool = True
    """Ask the size of every raise."""
    timer_seconds: int = 0
    """Time to answer each question (0: no clock)."""

    def matches(self, chart: Chart) -> bool:
        return (
            chart.format in self.formats
            and chart.situation in self.situations
            and chart.hero in self.positions
            and self.min_depth <= chart.depth <= self.max_depth
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "formats": sorted(self.formats),
            "situations": sorted(self.situations),
            "positions": sorted(self.positions),
            "min_depth": self.min_depth,
            "max_depth": self.max_depth,
            "questions": self.questions,
            "difficulty": self.difficulty.value,
            "sizing": self.sizing,
            "timer_seconds": self.timer_seconds,
        }

    @classmethod
    def from_dict(cls, data: object) -> "QuizSettings":
        """The saved settings; anything unreadable keeps its default."""
        default = cls()

        if not isinstance(data, dict):
            return default

        def members(key: str, kind: type, fallback: frozenset) -> frozenset:
            values = data.get(key)

            if not isinstance(values, list):
                return fallback

            try:
                chosen = frozenset(kind(value) for value in values)
            except ValueError:
                return fallback

            return chosen or fallback

        def number(key: str, fallback: int) -> int:
            value = data.get(key)
            return value if isinstance(value, int) and value >= 0 else fallback

        try:
            difficulty = Difficulty(data.get("difficulty", default.difficulty))
        except ValueError:
            difficulty = default.difficulty

        positions = members("positions", str, default.positions) & default.positions

        return cls(
            formats=members("formats", Format, default.formats),
            situations=members("situations", Situation, default.situations),
            positions=positions or default.positions,
            min_depth=number("min_depth", default.min_depth),
            max_depth=number("max_depth", default.max_depth),
            questions=number("questions", default.questions),
            difficulty=difficulty,
            sizing=bool(data.get("sizing", default.sizing)),
            timer_seconds=number("timer_seconds", default.timer_seconds),
        )


@dataclass(frozen=True)
class Question:
    chart: Chart
    hand: str
    """The starting hand ("K9s")."""
    cards: tuple[Card, Card]
    """The hand dealt, with suits, for the table."""
    sizes: tuple[float, ...] = ()
    """The sizes offered for a raise (empty: no raise in this spot)."""

    @property
    def acts(self) -> tuple[Act, ...]:
        return self.chart.acts

    @property
    def right_acts(self) -> frozenset[Act]:
        return self.chart.accepted(self.hand)


@dataclass(frozen=True)
class Answer:
    question: Question
    act: Act
    size: float | None
    verdict: Verdict
    size_right: bool | None
    """None when no size was asked."""
    seconds: float = 0.0
    timed_out: bool = False

    @property
    def is_right(self) -> bool:
        return self.verdict != Verdict.WRONG and self.size_right is not False


# --- Questions ------------------------------------------------------------------------


def eligible_charts(library: RangeLibrary, settings: QuizSettings) -> list[Chart]:
    return [chart for chart in library.charts if settings.matches(chart)]


def border_hands(chart: Chart) -> tuple[str, ...]:
    """The mixed hands and those beside a cell played another way."""
    actions = {label: chart.action_of(label) for label in ALL_LABELS}
    border = []

    for row in range(13):
        for column in range(13):
            label = _grid_label(row, column)

            if not chart.can_hold(label):
                continue

            if chart.is_mixed(label):
                border.append(label)
                continue

            neighbours = [
                _grid_label(r, c)
                for r, c in (
                    (row - 1, column),
                    (row + 1, column),
                    (row, column - 1),
                    (row, column + 1),
                )
                if 0 <= r < 13 and 0 <= c < 13
            ]

            if any(
                chart.can_hold(n) and actions[n] != actions[label] for n in neighbours
            ):
                border.append(label)

    return tuple(border)


def _grid_label(row: int, column: int) -> str:
    high, low = GRID_RANKS[min(row, column)], GRID_RANKS[max(row, column)]

    if row == column:
        return high + low

    return high + low + ("s" if row < column else "o")


def deal_hand(hands: Sequence[str], rng: random.Random) -> str:
    """One of ``hands``, as often as it would be dealt (by combinations)."""
    weights = [len(label_combos(hand)) for hand in hands]

    return rng.choices(list(hands), weights=weights)[0]


def suited_cards(hand: str, rng: random.Random) -> tuple[Card, Card]:
    first, second = rng.choice(label_combos(hand))

    return first, second


def sizes_for(chart: Chart) -> tuple[float, ...]:
    """Four sizes to choose from, the chart's among them."""
    target = chart.raise_to

    if target is None or Act.RAISE not in chart.acts:
        return ()

    if chart.situation == Situation.OPEN:
        options = [2.0, 2.2, 2.5, 3.0, 4.0]
    else:
        faced = chart.villain_bet or 1.0
        factors = (
            (2.5, 3.0, 4.0, 5.0)
            if chart.situation == Situation.VS_OPEN
            else (1.8, 2.2, 2.6, 3.2)
        )
        options = [round(faced * factor * 2) / 2 for factor in factors]

    if target not in options:
        closest = min(options, key=lambda size: abs(size - target))
        options[options.index(closest)] = target

    options = sorted(set(options))

    while len(options) > 4:  # Keep the four closest to the right size.
        options.remove(max(options, key=lambda size: abs(size - target)))

    return tuple(options)


class QuestionPicker:
    """Draws the questions of a quiz from its charts."""

    def __init__(
        self,
        charts: Sequence[Chart],
        difficulty: Difficulty,
        rng: random.Random | None = None,
    ) -> None:
        if not charts:
            raise ValueError("No chart matches these settings.")

        self.charts = list(charts)
        self.by_situation: dict[Situation, list[Chart]] = {}

        for chart in self.charts:
            self.by_situation.setdefault(chart.situation, []).append(chart)

        self.difficulty = difficulty
        self.rng = rng or random.Random()
        self._recent: dict[str, list[str]] = {}
        self._border: dict[str, tuple[str, ...]] = {}

    def next(self) -> Question:
        """A kind of spot first, each as often (there are many more charts
        facing an all-in than opening), then one of its charts."""
        situation = self.rng.choice(list(self.by_situation))
        chart = self.rng.choice(self.by_situation[situation])
        hand = self._pick_hand(chart)
        recent = self._recent.setdefault(chart.key, [])
        recent.append(hand)
        del recent[:-RECENT_HANDS]

        return Question(
            chart=chart,
            hand=hand,
            cards=suited_cards(hand, self.rng),
            sizes=sizes_for(chart),
        )

    def _pick_hand(self, chart: Chart) -> str:
        border = self._border.get(chart.key)

        if border is None:
            border = self._border[chart.key] = border_hands(chart)

        share = {
            Difficulty.EASY: 0.0,
            Difficulty.NORMAL: NORMAL_BORDER_SHARE,
            Difficulty.HARD: 1.0,
        }[self.difficulty]
        pool = border if border and self.rng.random() < share else chart.hands
        recent = self._recent.get(chart.key, [])
        fresh = [hand for hand in pool if hand not in recent] or list(pool)

        return deal_hand(fresh, self.rng)


# --- Answers --------------------------------------------------------------------------


def grade(
    question: Question,
    act: Act,
    size: float | None = None,
    seconds: float = 0.0,
    timed_out: bool = False,
) -> Answer:
    """Whether ``act`` (and ``size``, for a raise) is right."""
    right = question.right_acts

    if timed_out or act not in right:
        verdict = Verdict.WRONG
    elif question.chart.is_mixed(question.hand):
        verdict = Verdict.MIXED
    else:
        verdict = Verdict.RIGHT

    size_right = None

    if size is not None and act == Act.RAISE and verdict != Verdict.WRONG:
        size_right = size == question.chart.raise_to

    return Answer(question, act, size, verdict, size_right, seconds, timed_out)


def format_bb(amount: float) -> str:
    """2.5 bb, 10 bb."""
    text = f"{amount:.1f}".rstrip("0").rstrip(".")

    return f"{text} bb"


def spot_story(chart: Chart) -> str:
    """The action before the hero's decision, in a sentence."""
    hero, villain = chart.hero, chart.villain
    depth = format_bb(chart.depth)

    if chart.situation in (Situation.OPEN, Situation.PUSH):
        folded = (
            "Everyone folds to you" if hero != chart.positions[0] else "You act first"
        )

        return f"{folded} in the {hero}, {depth} deep."

    if chart.situation in (Situation.VS_OPEN, Situation.RESHOVE):
        bet = format_bb(chart.villain_bet or 0)

        return f"The {villain} opens to {bet}; you are in the {hero} with {depth}."

    if chart.situation == Situation.VS_THREE_BET:
        return (
            f"You open to {format_bb(chart.hero_bet or 0)} in the {hero}; the "
            f"{villain} 3-bets to {format_bb(chart.villain_bet or 0)}. {depth} deep."
        )

    if chart.hero_bet:
        return (
            f"You open to {format_bb(chart.hero_bet)} in the {hero}; the {villain} "
            f"goes all-in for {depth}."
        )

    return f"The {villain} goes all-in for {depth}; you are in the {hero}."


def price(chart: Chart) -> float | None:
    """The equity a call needs: what it costs over the pot it makes."""
    cost = chart.to_call

    if cost <= 0:
        return None

    return cost / (chart.pot + cost)


def equity_against(
    hand: str,
    opponents: Iterable[str],
    rng: random.Random,
    samples: int = EQUITY_SAMPLES,
) -> float | None:
    """The all-in equity of ``hand`` against a range (Monte Carlo)."""
    combos = [c for label in opponents for c in label_combos(label)]
    mine = label_combos(hand)

    if not combos:
        return None

    points = 0.0
    counted = 0

    for _ in range(samples):
        a = rng.choice(mine)
        b = rng.choice(combos)

        if set(a) & set(b):
            continue

        used = {*a, *b}
        board = [card for card in rng.sample(DECK, 9) if card not in used][:5]
        ours = evaluate_rank([*a, *board])
        theirs = evaluate_rank([*b, *board])
        points += 1.0 if ours > theirs else 0.5 if ours == theirs else 0.0
        counted += 1

    return points / counted if counted else None


@dataclass(frozen=True)
class Explanation:
    verdict_line: str
    lines: tuple[str, ...] = field(default_factory=tuple)

    @property
    def text(self) -> str:
        return "\n".join((self.verdict_line, *self.lines))


def explain(answer: Answer, rng: random.Random | None = None) -> Explanation:
    """Why the answer is right or wrong: the chart, the price, the equity."""
    rng = rng or random.Random()
    question = answer.question
    chart = question.chart
    hand = question.hand
    situation = chart.situation
    right = sorted(question.right_acts, key=lambda a: list(Act).index(a))
    named = " or ".join(act_label(a, situation) for a in right)
    chosen = act_label(answer.act, situation)

    if answer.timed_out:
        verdict = f"Time is up. The chart plays {hand}: {named}."
    elif answer.verdict == Verdict.WRONG:
        verdict = f"Not quite: the chart plays {hand}: {named}, not {chosen}."
    elif answer.verdict == Verdict.MIXED:
        verdict = (
            f"Right. {hand} is on the edge of the range: solvers play it {named}, "
            "each part of the time, so both answers count."
        )
    else:
        verdict = f"Right: {chosen} with {hand}."

    lines = [_range_line(chart)]
    lines += _situation_lines(chart, hand, rng)

    if answer.size_right is not None or (
        Act.RAISE in question.right_acts and chart.raise_to is not None
    ):
        lines.append(_size_line(chart, answer))

    return Explanation(verdict, tuple(line for line in lines if line))


def _range_line(chart: Chart) -> str:
    shares = [
        f"{act_label(act, chart.situation).lower()} {chart.share(act) * 100:.0f}%"
        for act in chart.acts
        if act != Act.FOLD and chart.share(act) > 0
    ]
    where = POSITION_NAMES.get(chart.hero, chart.hero)

    return (
        f"{chart.title} ({FORMAT_NAMES[chart.format]}, {chart.table_name}, "
        f"{format_bb(chart.depth)}): from the {where.lower()} the chart plays "
        f"{', '.join(shares)} of hands."
    )


def _situation_lines(chart: Chart, hand: str, rng: random.Random) -> list[str]:
    situation = chart.situation
    behind = chart.positions[chart.positions.index(chart.hero) + 1 :]

    if situation == Situation.OPEN:
        return [
            f"{len(behind)} player{'s' if len(behind) != 1 else ''} still to act: "
            "the fewer behind you, the fewer who can wake up with a better hand, "
            "and the wider you open."
        ]

    if situation == Situation.PUSH:
        calls = _calling_hands(chart)
        line = (
            f"All-in for {format_bb(chart.depth)} wins the {format_bb(chart.pot)} "
            "in the pot whenever everyone folds; folding loses nothing more."
        )

        if calls:
            equity = equity_against(hand, calls, rng)

            if equity is not None:
                return [
                    line,
                    f"If the big blind calls (about the top {_share(calls):.0f}% "
                    f"of hands), {hand} has {equity * 100:.0f}% equity.",
                ]

        return [line]

    needed = price(chart)
    lines = []

    if needed is not None:
        lines.append(
            f"Calling {format_bb(chart.to_call)} to win a pot of "
            f"{format_bb(chart.pot + chart.to_call)} needs {needed * 100:.0f}% "
            "equity."
        )

    if situation == Situation.VS_PUSH:
        shoves = _shoving_hands(chart)

        if shoves:
            equity = equity_against(hand, shoves, rng)

            if equity is not None:
                lines.append(
                    f"Against the all-in range (about {_share(shoves):.0f}% of "
                    f"hands), {hand} has {equity * 100:.0f}% equity."
                )

    elif situation == Situation.VS_THREE_BET:
        lines.append(
            "Out of the 3-bet, keep the hands that play well or block the "
            "strongest hands (the aces); fold the rest."
        )
    elif situation == Situation.RESHOVE:
        lines.append(
            "A re-shove wins the open, the blinds and the antes when the opener "
            "folds, and their opening range is wide enough that they often must. "
            "(This chart is all-in or fold: calling the open is left out.)"
        )
    elif situation == Situation.VS_OPEN and chart.hero == "BB":
        lines.append(
            "The big blind closes the action and already has a big blind in: "
            "it defends wider than any other seat."
        )

    return lines


def _size_line(chart: Chart, answer: Answer) -> str:
    size = chart.raise_to
    assert size is not None

    if chart.situation == Situation.OPEN:
        why = {
            Format.CASH: "cash games open to 2.5 bb, 3 bb from the small blind",
            Format.MTT: "tournaments open smaller as stacks get shorter "
            "(2.2 bb at 40 bb, 2 bb at 25 bb)",
            Format.SPIN: "at three players the button min-raises",
        }[chart.format]
    elif chart.situation == Situation.VS_OPEN:
        why = "3-bets are about 3 times the open in position, 4 to 4.5 times out of it"
    else:
        why = "4-bets are about 2.2 times the 3-bet in position, 2.6 times out of it"

    if answer.size_right is False:
        return f"Size: {format_bb(size)}, not {format_bb(answer.size or 0)}: {why}."

    return f"Size: {format_bb(size)} ({why})."


def _share(labels: Iterable[str]) -> float:
    return sum(len(label_combos(label)) for label in labels) / 1326 * 100


def _calling_hands(chart: Chart) -> tuple[str, ...]:
    """The first caller's range against a push: the big blind's, from the
    library's matching chart when there is one."""
    from backend.training.library import range_library

    caller = "BB"
    for other in range_library().select(
        format=chart.format,
        depth=chart.depth,
        situation=Situation.VS_PUSH,
        hero=caller,
        players=chart.players,
    ):
        if other.villain == chart.hero:
            return tuple(sorted(other.labels_for(Act.CALL)))

    return ()


def _shoving_hands(chart: Chart) -> tuple[str, ...]:
    """The all-in range the hero faces."""
    from backend.training.library import range_library

    library = range_library()
    villain = chart.villain

    if chart.hero_bet:  # The opener facing a re-shove.
        candidates = library.select(
            format=chart.format,
            depth=chart.depth,
            situation=Situation.RESHOVE,
            hero=villain,
            players=chart.players,
        )
        candidates = tuple(c for c in candidates if c.villain == chart.hero)
    else:
        candidates = library.select(
            format=chart.format,
            depth=chart.depth,
            situation=Situation.PUSH,
            hero=villain,
            players=chart.players,
        )

    if not candidates:
        return ()

    return tuple(sorted(candidates[0].labels_for(Act.ALL_IN)))


# --- A quiz ---------------------------------------------------------------------------


class Quiz:
    """A run of questions: the current one, the answers, the score."""

    def __init__(
        self,
        library: RangeLibrary,
        settings: QuizSettings,
        rng: random.Random | None = None,
    ) -> None:
        self.settings = settings
        self.rng = rng or random.Random()
        self.picker = QuestionPicker(
            eligible_charts(library, settings), settings.difficulty, self.rng
        )
        self.answers: list[Answer] = []
        self.question: Question | None = None
        self.streak = 0
        self.best_streak = 0

    @property
    def total(self) -> int:
        """Questions of the quiz (0: endless)."""
        return self.settings.questions

    @property
    def finished(self) -> bool:
        return 0 < self.total <= len(self.answers)

    def next_question(self) -> Question:
        self.question = self.picker.next()
        return self.question

    def answer(
        self,
        act: Act,
        size: float | None = None,
        seconds: float = 0.0,
        timed_out: bool = False,
    ) -> Answer:
        question = self.question

        if question is None:
            raise RuntimeError("No question to answer.")

        answer = grade(question, act, size, seconds, timed_out)
        self.answers.append(answer)
        self.question = None

        if answer.is_right:
            self.streak += 1
            self.best_streak = max(self.best_streak, self.streak)
        else:
            self.streak = 0

        return answer

    @property
    def right_count(self) -> int:
        return sum(1 for answer in self.answers if answer.is_right)

    @property
    def accuracy(self) -> float:
        return self.right_count / len(self.answers) if self.answers else 0.0

    def missed(self) -> list[Answer]:
        return [answer for answer in self.answers if not answer.is_right]

    def by_situation(self) -> dict[Situation, tuple[int, int]]:
        """(right, asked) by kind of spot."""
        asked: Counter[Situation] = Counter()
        right: Counter[Situation] = Counter()

        for answer in self.answers:
            situation = answer.question.chart.situation
            asked[situation] += 1
            right[situation] += answer.is_right

        return {s: (right[s], asked[s]) for s in Situation if asked[s]}
