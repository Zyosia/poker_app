"""V3.4.1 Trainer quiz: settings, questions, grading, explanations, progress."""

import random
from collections import Counter
from datetime import datetime
from pathlib import Path

import pytest

from backend.application.profile import ProfileStore
from backend.training.charts import Act, Format, Situation
from backend.training.library import range_library
from backend.training.progress import MAX_ANSWERS, TrainingProgress
from backend.training.quiz import (
    Difficulty,
    Question,
    QuestionPicker,
    Quiz,
    QuizSettings,
    Verdict,
    border_hands,
    eligible_charts,
    explain,
    grade,
    price,
    sizes_for,
    spot_story,
)

LIBRARY = range_library()


def chart(key_part: str, **criteria: object):
    """The one chart of the library whose title contains ``key_part``."""
    charts = [c for c in LIBRARY.select(**criteria) if key_part in c.title]  # type: ignore[arg-type]
    assert len(charts) == 1, [c.title for c in charts]
    return charts[0]


def cash_open(hero: str = "UTG"):
    return chart(f"{hero} open", format=Format.CASH, situation=Situation.OPEN)


def question(chart_, hand: str) -> Question:
    return Question(chart_, hand, ("As", "Ah"), sizes_for(chart_))


# --- Settings -----------------------------------------------------------------------


def test_settings_survive_a_round_trip_and_bad_data() -> None:
    settings = QuizSettings(
        formats=frozenset({Format.MTT}),
        situations=frozenset({Situation.PUSH, Situation.VS_PUSH}),
        positions=frozenset({"SB", "BB"}),
        min_depth=3,
        max_depth=15,
        questions=0,
        difficulty=Difficulty.HARD,
        sizing=False,
        timer_seconds=8,
    )

    assert QuizSettings.from_dict(settings.to_dict()) == settings
    assert QuizSettings.from_dict("nonsense") == QuizSettings()
    damaged = QuizSettings.from_dict(
        {"formats": ["poker"], "positions": ["XX"], "questions": -4, "difficulty": 7}
    )
    assert damaged == QuizSettings()


def test_the_settings_choose_the_charts() -> None:
    settings = QuizSettings(
        formats=frozenset({Format.MTT}),
        situations=frozenset({Situation.PUSH}),
        positions=frozenset({"SB"}),
        min_depth=5,
        max_depth=10,
    )
    charts = eligible_charts(LIBRARY, settings)

    assert sorted(c.depth for c in charts) == [5, 6, 8, 10]
    assert all(c.hero == "SB" and c.situation == Situation.PUSH for c in charts)


# --- Questions ----------------------------------------------------------------------


def test_border_hands_are_the_mixed_ones_and_the_edge_of_the_range() -> None:
    utg = cash_open()
    border = set(border_hands(utg))

    assert {h for h in utg.hands if utg.is_mixed(h)} <= border
    assert "AA" not in border and "72o" not in border
    assert "ATo" in border  # Raised, next to a folded A9o.


def test_the_size_choices_hold_the_chart_size() -> None:
    utg = cash_open()
    sizes = sizes_for(utg)

    assert len(sizes) == 4 and utg.raise_to in sizes
    assert sizes == tuple(sorted(sizes))

    push = chart("SB push", format=Format.MTT, depth=10, situation=Situation.PUSH)
    assert sizes_for(push) == ()  # All-in: no size to choose.


def test_each_kind_of_spot_comes_up_about_as_often() -> None:
    picker = QuestionPicker(list(LIBRARY.charts), Difficulty.EASY, random.Random(3))
    counts = Counter(picker.next().chart.situation for _ in range(1200))

    assert set(counts) == set(Situation)
    assert min(counts.values()) > 120  # 200 each on average.


def test_hard_questions_only_ask_border_hands() -> None:
    utg = cash_open()
    picker = QuestionPicker([utg], Difficulty.HARD, random.Random(1))
    border = set(border_hands(utg))

    assert all(picker.next().hand in border for _ in range(60))


def test_a_question_deals_the_cards_of_its_hand() -> None:
    picker = QuestionPicker([cash_open()], Difficulty.NORMAL, random.Random(2))

    for _ in range(30):
        asked = picker.next()
        ranks = sorted(card[0] for card in asked.cards)
        assert ranks == sorted(asked.hand[:2])
        assert (asked.cards[0][1] == asked.cards[1][1]) == asked.hand.endswith("s")


def test_no_chart_is_refused() -> None:
    with pytest.raises(ValueError):
        QuestionPicker([], Difficulty.EASY)


# --- Grading ------------------------------------------------------------------------


def test_grading_right_mixed_wrong_and_the_size() -> None:
    utg = cash_open()
    mixed = next(h for h in utg.hands if utg.is_mixed(h))

    assert grade(question(utg, "AA"), Act.RAISE).verdict == Verdict.RIGHT
    assert grade(question(utg, "72o"), Act.RAISE).verdict == Verdict.WRONG
    assert grade(question(utg, mixed), Act.FOLD).verdict == Verdict.MIXED
    assert grade(question(utg, mixed), Act.RAISE).is_right

    good = grade(question(utg, "AA"), Act.RAISE, size=utg.raise_to)
    bad = grade(question(utg, "AA"), Act.RAISE, size=4.0)
    assert good.size_right is True and good.is_right
    assert bad.size_right is False and not bad.is_right
    assert not grade(question(utg, "AA"), Act.RAISE, timed_out=True).is_right


def test_a_quiz_counts_answers_streaks_and_ends() -> None:
    settings = QuizSettings(
        formats=frozenset({Format.CASH}),
        situations=frozenset({Situation.OPEN}),
        questions=4,
        sizing=False,
    )
    quiz = Quiz(LIBRARY, settings, random.Random(4))

    for index in range(4):
        asked = quiz.next_question()
        right = sorted(asked.right_acts)[0]
        quiz.answer(right if index != 1 else _wrong(asked))

    assert quiz.finished
    assert quiz.right_count == 3 and quiz.accuracy == 0.75
    assert quiz.best_streak == 2 and quiz.streak == 2
    assert len(quiz.missed()) == 1
    assert quiz.by_situation() == {Situation.OPEN: (3, 4)}

    with pytest.raises(RuntimeError):
        quiz.answer(Act.FOLD)  # No question asked.


def _wrong(asked: Question) -> Act:
    return next(a for a in asked.acts if a not in asked.right_acts)


# --- Explanations -------------------------------------------------------------------


def test_the_explanation_gives_the_chart_and_the_price() -> None:
    defend = chart("BB vs BTN open", format=Format.CASH, situation=Situation.VS_OPEN)
    answer = grade(question(defend, "72o"), Act.CALL)
    text = explain(answer, random.Random(1)).text

    assert text.startswith("Not quite")
    assert "BB vs BTN open" in text
    assert "equity" in text
    assert price(defend) == pytest.approx(1.5 / 5.5)
    assert spot_story(defend).startswith("The BTN opens to 2.5 bb")


def test_facing_an_all_in_the_explanation_compares_equity_and_price() -> None:
    facing = [
        c
        for c in LIBRARY.select(
            format=Format.MTT, depth=10, situation=Situation.VS_PUSH, hero="BB"
        )
        if c.villain == "SB"
    ][0]
    text = explain(grade(question(facing, "AA"), Act.CALL), random.Random(1)).text

    assert text.startswith("Right")
    assert "%" in text


# --- Progress -----------------------------------------------------------------------


def played_quiz(seed: int = 5, questions: int = 12) -> Quiz:
    quiz = Quiz(LIBRARY, QuizSettings(questions=questions), random.Random(seed))
    rng = random.Random(seed)

    while not quiz.finished:
        asked = quiz.next_question()
        quiz.answer(rng.choice(asked.acts))

    return quiz


def test_progress_tallies_answers_by_spot_seat_format_and_stack() -> None:
    progress = TrainingProgress()
    quiz = played_quiz()

    for answer in quiz.answers:
        progress.record_answer(answer, datetime(2026, 12, 13, 10))

    progress.record_quiz(quiz, datetime(2026, 12, 13, 10, 5))

    assert progress.total.asked == 12
    assert progress.total.right == quiz.right_count
    assert sum(t.asked for t in progress.by_situation()) == 12
    assert sum(t.asked for t in progress.by_position()) == 12
    assert sum(t.asked for t in progress.by_format()) == 12
    assert sum(t.asked for t in progress.by_depth()) == 12
    assert progress.quizzes[0].right == quiz.right_count
    assert sum(n for _, n in progress.missed_hands()) == 12 - quiz.right_count
    assert progress.best_streak() >= quiz.best_streak


def test_progress_survives_saving_and_damaged_records() -> None:
    progress = TrainingProgress(settings=QuizSettings(questions=50))
    quiz = played_quiz()

    for answer in quiz.answers:
        progress.record_answer(answer)

    progress.record_quiz(quiz)
    data = progress.to_dict()
    data["answers"].append({"hand": "AA"})  # Damaged: skipped.
    data["quizzes"].append("nonsense")
    loaded = TrainingProgress.from_dict(data)

    assert loaded.answers == progress.answers
    assert loaded.quizzes == progress.quizzes
    assert loaded.settings.questions == 50
    assert TrainingProgress.from_dict(None).answers == []


def test_the_history_keeps_only_the_latest_answers() -> None:
    progress = TrainingProgress()
    answer = played_quiz(questions=1).answers[0]

    for _ in range(MAX_ANSWERS + 5):
        progress.record_answer(answer)

    assert len(progress.answers) == MAX_ANSWERS


def test_the_profile_saves_the_training(tmp_path: Path) -> None:
    path = tmp_path / "profile.json"
    store = ProfileStore(path)
    quiz = played_quiz(questions=3)

    for answer in quiz.answers:
        store.training.record_answer(answer)

    store.training.record_quiz(quiz)
    store.training.settings = QuizSettings(difficulty=Difficulty.HARD)
    store.save()

    reopened = ProfileStore(path)
    assert len(reopened.training.answers) == 3
    assert reopened.training.settings.difficulty == Difficulty.HARD

    reopened.reset_data()
    assert reopened.training.answers == [] and reopened.training.quizzes == []
