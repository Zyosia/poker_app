"""The Trainer's memory: every answer and quiz, for the statistics (V3.4.1).

Saved in the user's profile (``"training"``). Each answer keeps its spot
(format, depth, situation, positions), the hand, what was answered and
whether it was right; each finished quiz its score. The statistics are
computed from them: accuracy overall and by kind of spot, position, stack
depth and format, the weakest spots, the hands most often missed, the
progress from quiz to quiz.
"""

from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any

from backend.training.charts import Act, Format, Situation
from backend.training.quiz import Answer, Quiz, QuizSettings

MAX_ANSWERS = 20_000
"""The oldest answers are forgotten beyond this."""
MAX_QUIZZES = 1_000
WEAK_MIN_ANSWERS = 5
"""A spot needs this many answers to be called weak."""


@dataclass(frozen=True)
class AnswerRecord:
    when: str
    """ISO date and time."""
    chart: str
    """The chart's key."""
    format: str
    players: int
    depth: int
    situation: str
    hero: str
    villain: str
    hand: str
    act: str
    right_acts: tuple[str, ...]
    right: bool
    size_right: bool | None = None
    seconds: float = 0.0

    @classmethod
    def from_answer(cls, answer: Answer, when: datetime) -> "AnswerRecord":
        chart = answer.question.chart

        return cls(
            when=when.isoformat(timespec="seconds"),
            chart=chart.key,
            format=chart.format.value,
            players=chart.players,
            depth=chart.depth,
            situation=chart.situation.value,
            hero=chart.hero,
            villain=chart.villain or "",
            hand=answer.question.hand,
            act=answer.act.value,
            right_acts=tuple(sorted(a.value for a in answer.question.right_acts)),
            right=answer.is_right,
            size_right=answer.size_right,
            seconds=round(answer.seconds, 1),
        )

    @property
    def spot_title(self) -> str:
        """ "BB vs BTN open · MTT 40 bb"."""
        hero, villain = self.hero, self.villain
        base = {
            Situation.OPEN: f"{hero} open",
            Situation.VS_OPEN: f"{hero} vs {villain} open",
            Situation.VS_THREE_BET: f"{hero} vs {villain} 3-bet",
            Situation.PUSH: f"{hero} push",
            Situation.VS_PUSH: f"{hero} vs {villain} all-in",
            Situation.RESHOVE: f"{hero} re-shove vs {villain}",
        }[Situation(self.situation)]
        short = {Format.CASH: "Cash", Format.MTT: "MTT", Format.SPIN: "Spin"}

        return f"{base} · {short[Format(self.format)]} {self.depth} bb"


@dataclass(frozen=True)
class QuizRecord:
    when: str
    questions: int
    right: int
    best_streak: int
    difficulty: str

    @property
    def accuracy(self) -> float:
        return self.right / self.questions if self.questions else 0.0


@dataclass(frozen=True)
class Tally:
    """Answers of one group: how many, how many right."""

    name: str
    asked: int
    right: int

    @property
    def accuracy(self) -> float:
        return self.right / self.asked if self.asked else 0.0


@dataclass
class TrainingProgress:
    answers: list[AnswerRecord] = field(default_factory=list)
    quizzes: list[QuizRecord] = field(default_factory=list)
    settings: QuizSettings = field(default_factory=QuizSettings)
    """The settings of the last quiz, offered again."""

    # --- Recording ----------------------------------------------------------------

    def record_answer(self, answer: Answer, when: datetime | None = None) -> None:
        self.answers.append(AnswerRecord.from_answer(answer, when or datetime.now()))
        del self.answers[:-MAX_ANSWERS]

    def record_quiz(self, quiz: Quiz, when: datetime | None = None) -> None:
        """A quiz with at least one answer."""
        if not quiz.answers:
            return

        self.quizzes.append(
            QuizRecord(
                when=(when or datetime.now()).isoformat(timespec="seconds"),
                questions=len(quiz.answers),
                right=quiz.right_count,
                best_streak=quiz.best_streak,
                difficulty=quiz.settings.difficulty.value,
            )
        )
        del self.quizzes[:-MAX_QUIZZES]

    def clear(self) -> None:
        self.answers.clear()
        self.quizzes.clear()

    # --- Statistics -----------------------------------------------------------------

    @property
    def total(self) -> Tally:
        return _tally("All", self.answers)

    def best_streak(self) -> int:
        best = current = 0

        for record in self.answers:
            current = current + 1 if record.right else 0
            best = max(best, current)

        return best

    def by(self, key: Callable[[AnswerRecord], str]) -> list[Tally]:
        """Tallies grouped by ``key``, in order of first appearance."""
        groups: dict[str, list[AnswerRecord]] = defaultdict(list)

        for record in self.answers:
            groups[key(record)].append(record)

        return [_tally(name, records) for name, records in groups.items()]

    def by_situation(self) -> list[Tally]:
        tallies = {t.name: t for t in self.by(lambda r: r.situation)}

        return [tallies[s.value] for s in Situation if s.value in tallies]

    def by_position(self) -> list[Tally]:
        order = ("UTG", "UTG+1", "LJ", "HJ", "CO", "BTN", "SB", "BB")
        tallies = {t.name: t for t in self.by(lambda r: r.hero)}

        return [tallies[p] for p in order if p in tallies]

    def by_format(self) -> list[Tally]:
        tallies = {t.name: t for t in self.by(lambda r: r.format)}

        return [tallies[f.value] for f in Format if f.value in tallies]

    def by_depth(self) -> list[Tally]:
        """Grouped in bands: 1-10, 11-20, 21-30, 31-60, 61+ bb."""
        bands = ((10, "≤ 10 bb"), (20, "11–20 bb"), (30, "21–30 bb"), (60, "31–60 bb"))

        def band(record: AnswerRecord) -> str:
            return next((name for top, name in bands if record.depth <= top), "60+ bb")

        tallies = {t.name: t for t in self.by(band)}
        names = [name for _, name in bands] + ["60+ bb"]

        return [tallies[name] for name in names if name in tallies]

    def weakest_spots(self, count: int = 5) -> list[Tally]:
        """The spots answered least well, with enough answers to tell."""
        tallies = [
            t
            for t in self.by(lambda r: r.spot_title)
            if t.asked >= WEAK_MIN_ANSWERS and t.right < t.asked
        ]

        return sorted(tallies, key=lambda t: (t.accuracy, -t.asked))[:count]

    def missed_hands(self, count: int = 10) -> list[tuple[str, int]]:
        """The hands most often answered wrong, with how many times."""
        missed = Counter(r.hand for r in self.answers if not r.right)

        return missed.most_common(count)

    def recent_quizzes(self, count: int = 30) -> list[QuizRecord]:
        return self.quizzes[-count:]

    # --- Saving ---------------------------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        return {
            "answers": [asdict(r) for r in self.answers],
            "quizzes": [asdict(q) for q in self.quizzes],
            "settings": self.settings.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: object) -> "TrainingProgress":
        """What could be read; a damaged record is skipped, not fatal."""
        if not isinstance(data, dict):
            return cls()

        answers = _records(data.get("answers"), _answer_record)
        quizzes = _records(data.get("quizzes"), _quiz_record)

        return cls(
            answers=answers[-MAX_ANSWERS:],
            quizzes=quizzes[-MAX_QUIZZES:],
            settings=QuizSettings.from_dict(data.get("settings")),
        )


def _tally(name: str, records: Iterable[AnswerRecord]) -> Tally:
    records = list(records)

    return Tally(name, len(records), sum(1 for r in records if r.right))


def _records(items: object, build: Callable[[dict], Any]) -> list[Any]:
    if not isinstance(items, list):
        return []

    records = []

    for item in items:
        if not isinstance(item, dict):
            continue

        try:
            records.append(build(item))
        except (KeyError, TypeError, ValueError):
            continue

    return records


def _answer_record(item: dict) -> AnswerRecord:
    Format(item["format"])
    Situation(item["situation"])
    Act(item["act"])

    return AnswerRecord(
        when=str(item["when"]),
        chart=str(item["chart"]),
        format=item["format"],
        players=int(item["players"]),
        depth=int(item["depth"]),
        situation=item["situation"],
        hero=str(item["hero"]),
        villain=str(item.get("villain", "")),
        hand=str(item["hand"]),
        act=item["act"],
        right_acts=tuple(str(a) for a in item["right_acts"]),
        right=bool(item["right"]),
        size_right=item.get("size_right"),
        seconds=float(item.get("seconds", 0.0)),
    )


def _quiz_record(item: dict) -> QuizRecord:
    return QuizRecord(
        when=str(item["when"]),
        questions=int(item["questions"]),
        right=int(item["right"]),
        best_streak=int(item.get("best_streak", 0)),
        difficulty=str(item.get("difficulty", "normal")),
    )
