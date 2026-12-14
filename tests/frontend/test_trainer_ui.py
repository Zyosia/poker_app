"""V3.4.1 Trainer: menu, setup, quiz, range library, progress, equity picker."""

import random
from dataclasses import replace
from pathlib import Path

import pytest
from PySide6.QtCore import QPointF, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from backend.application.profile import ProfileStore
from backend.application.ranges import HandRange
from backend.training.charts import Act, Format, Situation
from backend.training.library import range_library
from backend.training.quiz import Difficulty, QuizSettings
from frontend.components.chart_grid import ACT_COLORS, ChartGrid
from frontend.ui.equity_screen import EquityScreen
from frontend.ui.main_window import MainWindow
from frontend.ui.range_library_screen import RangeLibraryWidget, RangePickerDialog
from frontend.ui.trainer_quiz_screen import TrainerQuizScreen, table_state
from frontend.ui.trainer_setup_screen import PRESETS, TrainerSetupScreen
from frontend.ui.trainer_stats_screen import TrainerStatsScreen

LIBRARY = range_library()
CASH_OPENS = QuizSettings(
    formats=frozenset({Format.CASH}),
    situations=frozenset({Situation.OPEN}),
    questions=3,
)


def open_trainer(qapp: QApplication, tmp_path: Path) -> MainWindow:
    window = MainWindow(
        save_sessions=False,
        rng=random.Random(5),
        profile=ProfileStore(tmp_path / "profile.json"),
    )
    window.main_menu.card("trainer").click()
    assert window.current_screen is window.trainer_screen

    return window


def card(window: MainWindow, key: str):
    return next(c for c in window.trainer_screen.cards if c.mode.key == key)


def answer_right(screen: TrainerQuizScreen) -> None:
    question = screen.question
    assert question is not None
    act = sorted(question.right_acts)[0]
    screen.choose(act)

    if screen.answer is None:  # A raise: its size first.
        assert question.chart.raise_to is not None
        screen.choose_size(question.chart.raise_to)


# --- The menu -------------------------------------------------------------------------


def test_the_trainer_sits_between_spin_and_tools(
    qapp: QApplication, tmp_path: Path
) -> None:
    window = open_trainer(qapp, tmp_path)
    keys = [c.mode.key for c in window.main_menu.cards]

    assert keys.index("trainer") == keys.index("spin") + 1
    assert keys.index("tools") == keys.index("trainer") + 1
    assert [c.mode.key for c in window.trainer_screen.cards] == [
        "training",
        "range_library",
        "trainer_stats",
    ]

    window.trainer_screen.back_button.click()
    assert window.current_screen is window.main_menu


# --- Setup ----------------------------------------------------------------------------


def test_presets_fill_the_setup_and_count_the_charts(qapp: QApplication) -> None:
    setup = TrainerSetupScreen(LIBRARY)

    setup.preset_buttons["Cash 100 bb"].click()
    settings = setup.settings()
    assert settings.formats == {Format.CASH}
    assert setup.start_button.isEnabled()
    assert setup.matching_charts() == 27  # 5 opens, 15 defences, 7 vs 3-bets.

    for check in setup.format_checks.values():
        check.setChecked(False)

    assert not setup.start_button.isEnabled()
    assert setup.matching_charts() == 0


def test_the_setup_shows_saved_settings_again(qapp: QApplication) -> None:
    setup = TrainerSetupScreen(LIBRARY)
    saved = QuizSettings(
        formats=frozenset({Format.MTT}),
        situations=frozenset({Situation.PUSH}),
        positions=frozenset({"SB", "BTN"}),
        min_depth=5,
        max_depth=12,
        questions=50,
        difficulty=Difficulty.HARD,
        sizing=False,
        timer_seconds=15,
    )

    setup.set_settings(saved)
    assert setup.settings() == saved
    assert all(name in PRESETS for name in setup.preset_buttons)


# --- The quiz -------------------------------------------------------------------------


def test_the_table_shows_the_hero_at_the_bottom(qapp: QApplication) -> None:
    screen = TrainerQuizScreen()
    screen.start(LIBRARY, CASH_OPENS, random.Random(1))
    question = screen.question
    assert question is not None
    state = table_state(question)

    assert state.seats[0].name == question.chart.hero
    assert state.seats[0].cards == question.cards
    assert state.seats[0].cards_face_up
    assert len(state.seats) == 6
    screen.stop()


def test_a_raise_asks_its_size_before_the_answer(qapp: QApplication) -> None:
    screen = TrainerQuizScreen()
    screen.show()
    screen.start(LIBRARY, CASH_OPENS, random.Random(1))

    screen.choose(Act.RAISE)
    assert screen.answer is None
    assert screen.size_panel.isVisible()
    assert len(screen.size_buttons) == 4

    QTest.keyClick(screen, Qt.Key.Key_1)  # The first size offered.
    assert screen.answer is not None
    assert screen.answer.act == Act.RAISE
    assert screen.grid.isVisible() and screen.next_button.isEnabled()
    screen.stop()


def test_keys_answer_and_move_on_and_the_summary_ends(qapp: QApplication) -> None:
    screen = TrainerQuizScreen()
    screen.show()
    ended = []
    screen.finished.connect(ended.append)
    screen.start(LIBRARY, CASH_OPENS, random.Random(2))

    for _ in range(3):
        QTest.keyClick(screen, Qt.Key.Key_F)  # Fold.
        assert screen.answer is not None
        QTest.keyClick(screen, Qt.Key.Key_Return)

    assert screen.pages.currentIndex() == 1  # The summary.
    assert len(ended) == 1 and len(ended[0].answers) == 3
    screen.stop()  # Already ended: not counted twice.
    assert len(ended) == 1


def test_without_sizing_a_raise_is_answered_at_once(qapp: QApplication) -> None:
    screen = TrainerQuizScreen()
    settings = QuizSettings(
        formats=frozenset({Format.CASH}),
        situations=frozenset({Situation.OPEN}),
        sizing=False,
    )
    screen.start(LIBRARY, settings, random.Random(3))

    screen.choose(Act.RAISE)
    assert screen.answer is not None and screen.answer.size is None
    screen.stop()


def test_the_clock_folds_when_time_is_up(qapp: QApplication) -> None:
    screen = TrainerQuizScreen()
    now = [100.0]
    screen.time_source = lambda: now[0]
    settings = QuizSettings(
        formats=frozenset({Format.CASH}),
        situations=frozenset({Situation.OPEN}),
        timer_seconds=8,
    )
    screen.start(LIBRARY, settings, random.Random(4))

    now[0] += 9
    screen._on_clock_tick()
    assert screen.answer is not None
    assert screen.answer.timed_out and not screen.answer.is_right
    screen.stop()


def test_a_quiz_left_midway_still_counts(qapp: QApplication) -> None:
    screen = TrainerQuizScreen()
    ended = []
    screen.finished.connect(ended.append)
    screen.start(LIBRARY, CASH_OPENS, random.Random(5))
    answer_right(screen)

    screen.stop()
    assert len(ended) == 1 and ended[0].right_count == 1


# --- The whole flow -------------------------------------------------------------------


def test_training_saves_answers_quizzes_and_settings(
    qapp: QApplication, tmp_path: Path
) -> None:
    window = open_trainer(qapp, tmp_path)
    card(window, "training").click()
    setup = window.trainer_setup_screen
    assert window.current_screen is setup

    settings = replace(CASH_OPENS, questions=10)
    setup.set_settings(settings)
    setup.start_button.click()
    quiz = window.trainer_quiz_screen
    assert window.current_screen is quiz

    for _ in range(10):
        answer_right(quiz)
        quiz.next_button.click()

    training = window.profile.training
    assert quiz.pages.currentIndex() == 1
    assert len(training.answers) == 10 and training.total.right == 10
    assert len(training.quizzes) == 1
    assert training.settings == setup.settings()
    assert training.settings.questions == 10

    reopened = ProfileStore(tmp_path / "profile.json")
    assert len(reopened.training.quizzes) == 1  # Saved at the end of the quiz.

    quiz.back_button.click()
    assert window.current_screen is window.trainer_screen


def test_a_chart_opens_in_the_library_from_an_answer(
    qapp: QApplication, tmp_path: Path
) -> None:
    window = open_trainer(qapp, tmp_path)
    window.start_training(CASH_OPENS)
    quiz = window.trainer_quiz_screen
    answer_right(quiz)
    chart = quiz.question.chart if quiz.question else quiz.answer.question.chart  # type: ignore[union-attr]

    quiz.library_button.click()
    assert window.current_screen is window.range_library_screen
    assert window.range_library_screen.library_widget.chart == chart
    quiz.stop()


def test_progress_shows_and_resets(qapp: QApplication, tmp_path: Path) -> None:
    window = open_trainer(qapp, tmp_path)
    window.start_training(CASH_OPENS)
    quiz = window.trainer_quiz_screen

    for _ in range(3):
        answer_right(quiz)
        quiz.next_question()

    window.back_to_trainer()
    card(window, "trainer_stats").click()
    stats = window.trainer_stats_screen
    assert window.current_screen is stats
    assert "3 answers" in stats.summary_label.text()
    assert len(stats.chart.points) == 1
    assert stats.reset_button.isEnabled()

    stats.confirm_reset = lambda parent: True
    stats.reset_button.click()
    assert window.profile.training.answers == []
    assert not stats.reset_button.isEnabled()


def test_an_empty_progress_says_so(qapp: QApplication) -> None:
    from backend.training.progress import TrainingProgress

    stats = TrainerStatsScreen()
    stats.show_progress(TrainingProgress())

    assert "No answer yet" in stats.summary_label.text()
    assert not stats.reset_button.isEnabled()


# --- The range library ----------------------------------------------------------------


def test_the_library_browses_format_stack_and_spot(qapp: QApplication) -> None:
    widget = RangeLibraryWidget(LIBRARY)
    assert widget.chart is not None and widget.chart.format == Format.CASH

    widget.format_combo.setCurrentIndex(widget.format_combo.findData(Format.MTT))
    widget.depth_combo.setCurrentIndex(widget.depth_combo.findText("10 bb"))
    spots = [
        widget.situation_combo.itemText(i)
        for i in range(widget.situation_combo.count())
    ]
    assert spots == ["Push or fold", "Facing an all-in"]
    assert widget.chart is not None
    assert widget.chart.depth == 10 and widget.chart.situation == Situation.PUSH
    assert "All-in" in widget.notation_text.toPlainText()

    widget.grid.hand_clicked.emit("AA")
    assert "AA" in widget.hand_label.text()


def test_show_chart_selects_every_combo(qapp: QApplication) -> None:
    widget = RangeLibraryWidget(LIBRARY)
    target = LIBRARY.select(format=Format.SPIN, players=2, depth=8)[0]

    widget.show_chart(target)
    assert widget.chart == target
    assert widget.format == Format.SPIN


def test_the_grid_colours_actions_and_splits_mixed_hands(qapp: QApplication) -> None:
    grid = ChartGrid()
    chart = LIBRARY.select(format=Format.CASH, situation=Situation.OPEN, hero="UTG")[0]
    grid.set_chart(chart)
    mixed = next(h for h in chart.hands if chart.is_mixed(h))

    assert grid.cell_colors("AA") == (ACT_COLORS[Act.RAISE],)
    assert len(grid.cell_colors(mixed)) == 2
    assert grid.label_at(grid.cell_rect("KQs").center()) == "KQs"
    assert grid.label_at(QPointF(-5, -5)) is None


# --- The equity calculator ------------------------------------------------------------


def test_the_picker_builds_a_range_from_the_ticked_actions(qapp: QApplication) -> None:
    dialog = RangePickerDialog(LIBRARY)
    chart = LIBRARY.select(format=Format.CASH, situation=Situation.OPEN, hero="UTG")[0]
    dialog.library_widget.show_chart(chart)

    assert dialog.hand_range().labels == chart.labels_for(Act.RAISE)
    dialog.mixed_combo.setCurrentIndex(2)  # Edge hands left out.
    assert dialog.hand_range().labels == chart.labels_for(Act.RAISE, mixed=False)
    assert "UTG open" in dialog.range_name()


@pytest.mark.parametrize("accepted", [True, False])
def test_the_equity_calculator_takes_a_library_range(
    qapp: QApplication, accepted: bool
) -> None:
    screen = EquityScreen()
    row = screen.rows[1]
    row.mode_combo.setCurrentIndex(1)  # Range mode: the range page opens.
    assert screen.range_row is row
    chosen = HandRange(frozenset({"AA", "KK", "AKs"}))

    class FakePicker:
        def __init__(self, parent: object) -> None:
            pass

        def exec(self) -> int:
            return 1 if accepted else 0

        def hand_range(self) -> HandRange:
            return chosen

        def range_name(self) -> str:
            return "Test range"

    screen.make_range_picker = FakePicker  # type: ignore[assignment]
    screen.library_button.click()

    if accepted:
        assert row.range.labels == chosen.labels
        assert set(screen.range_grid.labels()) == chosen.labels
    else:
        assert row.range.labels != chosen.labels
    screen.stop()


def test_the_library_panel_wraps_its_text(qapp: QApplication) -> None:
    """It is narrow: the legend takes several rows, the description too."""
    widget = RangeLibraryWidget(LIBRARY)
    widget.resize(1200, 560)
    widget.show()
    charts = LIBRARY.select(format=Format.CASH, situation=Situation.VS_OPEN, hero="SB")
    chart = next(chart for chart in charts if chart.villain == "HJ")
    widget.show_chart(chart)
    qapp.processEvents()

    rows = [label.y() for label in widget.legend.labels]
    assert len(rows) == 4  # Fold, call, 3-bet and "mixed".
    assert max(rows.count(y) for y in rows) == 2

    description = widget.description_label
    assert description.wordWrap()
    assert description.height() >= description.heightForWidth(description.width())
    widget.close()
