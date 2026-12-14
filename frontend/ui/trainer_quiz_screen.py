"""The Trainer's quiz (V3.4.1): a spot at a table, your answer, the chart.

Each question deals a hand in a spot of the charts and draws it at a poker
table: the positions, the stacks in big blinds, the blinds and bets in
front of the seats, your two cards. Pick an action (keys F, C, L, R, A by
default, changed in the settings), then, for a raise, its size (keys 1 to
4). The answer is graded at once:
right, right on a mixed hand, or wrong, with why, and the chart beside it
with your hand framed. Next question with Enter or Space.

At the end: the score, the score by kind of spot and the hands missed.
"""

import random
import time

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from backend.training.charts import SITUATION_NAMES, Act, Chart, Situation, act_label
from backend.training.library import RangeLibrary
from backend.training.quiz import (
    Answer,
    Question,
    Quiz,
    QuizSettings,
    Verdict,
    explain,
    format_bb,
    spot_story,
)
from frontend.components.chart_grid import ChartGrid, ChartLegend
from frontend.components.seat_widget import SeatHighlight, SeatState
from frontend.components.table_widget import TableState, TableWidget
from frontend.keybindings import KEYMAP

CHIPS_PER_BB = 100
"""The table draws chips: one big blind is 100 of them."""
CLOCK_TICK_MS = 100
ACT_KEYS: dict[Act, str] = {
    Act.FOLD: "trainer.fold",
    Act.CALL: "trainer.call",
    Act.LIMP: "trainer.limp",
    Act.RAISE: "trainer.raise",
    Act.ALL_IN: "trainer.all_in",
}
"""Each answer's shortcut in the keymap (F, C, L, R, A by default)."""
ACT_STYLES: dict[Act, str] = {
    Act.FOLD: "danger",
    Act.CALL: "primary",
    Act.LIMP: "",
    Act.RAISE: "accent",
    Act.ALL_IN: "accent",
}
SIZE_KEYS = ("trainer.size1", "trainer.size2", "trainer.size3", "trainer.size4")
NEXT_KEYS = (Qt.Key.Key_Return, Qt.Key.Key_Enter)
"""Always go to the next question, besides the user's key."""
VERDICT_TEXTS = {
    Verdict.RIGHT: ("✔ Right", "#3ddc84"),
    Verdict.MIXED: ("✔ Right (mixed hand)", "#3ddc84"),
    Verdict.WRONG: ("✘ Wrong", "#ff7b7b"),
}


def key_label(text: str, name: str) -> str:
    """A button's text and its shortcut, as in "Fold  [F]"."""
    keys = KEYMAP.text(name) if name else ""

    return f"{text}  [{keys.replace('&', '&&')}]" if keys else text


def table_state(question: Question) -> TableState:
    """The spot as the table draws it: the hero at the bottom."""
    chart = question.chart
    positions = chart.positions
    hero_index = positions.index(chart.hero)
    order = positions[hero_index:] + positions[:hero_index]
    folded = _folded(chart)
    seats = []
    bets = []

    for position in order:
        posted = chart.posted(position)
        bet = min(posted, chart.depth)
        is_hero = position == chart.hero
        seats.append(
            SeatState(
                name=position,
                stack=round((chart.depth - bet) * CHIPS_PER_BB),
                cards=question.cards if is_hero or position not in folded else (),
                cards_face_up=is_hero,
                status=_status(chart, position, folded),
                highlight=SeatHighlight.ACTING if is_hero else SeatHighlight.NONE,
                dimmed=position in folded,
                big_blind=CHIPS_PER_BB,
            )
        )
        bets.append(round(bet * CHIPS_PER_BB))

    dealer = "SB" if chart.players == 2 else "BTN"

    return TableState(
        seats=tuple(seats),
        bets=tuple(bets),
        dealer_seat=order.index(dealer),
        community_cards=(),
        pot=round(chart.ante * CHIPS_PER_BB),
        big_blind=CHIPS_PER_BB,
    )


def _folded(chart: Chart) -> set[str]:
    """The players out of the hand when the hero decides."""
    positions = chart.positions
    hero = positions.index(chart.hero)
    everyone_else = set(positions) - {chart.hero, chart.villain}

    if chart.situation == Situation.VS_THREE_BET or chart.hero_bet:
        return everyone_else  # The hand is down to the two of them.

    return {p for p in positions[:hero] if p != chart.villain}


def _status(chart: Chart, position: str, folded: set[str]) -> str:
    if position == chart.hero:
        return "Your turn"

    if position in folded:
        return "Fold"

    if position == chart.villain:
        if chart.situation == Situation.VS_THREE_BET:
            return "3-bet"

        if chart.situation == Situation.VS_PUSH:
            return "All-in"

        return "Raise"

    return ""


class TrainerQuizScreen(QWidget):
    """Asks the questions of a quiz and shows the answers."""

    answered = Signal(object)
    """An ``Answer``, to keep in the statistics."""
    finished = Signal(object)
    """The ``Quiz``, over (its last question answered, or ended early)."""
    library_requested = Signal(object)
    """A ``Chart`` to open in the range library."""
    back_requested = Signal()
    settings_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.quiz: Quiz | None = None
        self.answer: Answer | None = None
        self._ended = True
        """The quiz's results were shown (``finished`` emitted)."""
        self.rng = random.Random()
        self.time_source = time.monotonic
        """Where the clock reads the time (a fake one in tests)."""
        self._asked_at = 0.0
        self._clock = QTimer(self)
        self._clock.setInterval(CLOCK_TICK_MS)
        self._clock.timeout.connect(self._on_clock_tick)

        self.progress_label = QLabel()
        self.progress_label.setObjectName("sectionTitle")
        self.score_label = QLabel()
        self.score_label.setObjectName("sectionTitle")
        self.clock_bar = QProgressBar()
        self.clock_bar.setTextVisible(False)
        self.clock_bar.setFixedHeight(8)
        self.end_button = QPushButton("End quiz")
        self.end_button.setObjectName("small")
        self.end_button.clicked.connect(self.end_quiz)

        self.table = TableWidget()
        self.spot_label = QLabel()
        self.spot_label.setObjectName("resultText")
        self.spot_label.setWordWrap(True)
        self.context_label = QLabel()
        self.context_label.setObjectName("sectionTitle")
        self.act_buttons: dict[Act, QPushButton] = {}
        self.act_row = QHBoxLayout()
        self.size_buttons: list[QPushButton] = []
        self.size_row = QHBoxLayout()
        self.size_panel = QWidget()
        self.size_title = QLabel()
        self.size_title.setObjectName("sectionTitle")

        self.verdict_label = QLabel()
        self.verdict_label.setObjectName("verdict")
        self.explanation_label = QLabel()
        self.explanation_label.setWordWrap(True)
        self.explanation_label.setTextFormat(Qt.TextFormat.PlainText)
        self.grid = ChartGrid()
        self.legend = ChartLegend()
        self.waiting_label = QLabel("The chart shows once you have answered.")
        self.waiting_label.setObjectName("sectionTitle")
        self.waiting_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.next_button = QPushButton("Next question  ⏎")
        self.next_button.setObjectName("primary")
        self.next_button.clicked.connect(self.next_question)
        self.library_button = QPushButton("Open in the library")
        self.library_button.setObjectName("small")
        self.library_button.clicked.connect(self._open_library)

        self.summary_title = QLabel()
        self.summary_title.setObjectName("title")
        self.summary_label = QLabel()
        self.summary_label.setObjectName("subtitle")
        self.summary_label.setWordWrap(True)
        self.summary_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.breakdown_label = QLabel()
        self.breakdown_label.setWordWrap(True)
        self.breakdown_label.setMinimumWidth(320)
        self.missed_label = QLabel()
        self.missed_label.setMinimumWidth(320)
        self.missed_label.setWordWrap(True)
        self.missed_label.setTextFormat(Qt.TextFormat.RichText)
        self.again_button = QPushButton("Train again")
        self.again_button.setObjectName("primary")
        self.again_button.clicked.connect(self.restart)
        self.change_button = QPushButton("Change the settings")
        self.change_button.clicked.connect(self.settings_requested)
        self.back_button = QPushButton("Back to the Trainer")
        self.back_button.clicked.connect(self.back_requested)

        self.pages = QStackedWidget()
        self.pages.addWidget(self._quiz_page())
        self.pages.addWidget(self._summary_page())
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 16, 24, 16)
        layout.addWidget(self.pages)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def _quiz_page(self) -> QWidget:
        top = QHBoxLayout()
        top.addSpacing(36)  # Clear of the window's settings button.
        top.addWidget(self.progress_label)
        top.addSpacing(20)
        top.addWidget(self.score_label, stretch=1)
        top.addWidget(self.end_button)

        size_layout = QHBoxLayout(self.size_panel)
        size_layout.setContentsMargins(0, 0, 0, 0)
        size_layout.addWidget(self.size_title)
        size_layout.addLayout(self.size_row)
        size_layout.addStretch()
        self.size_panel.hide()

        left = QVBoxLayout()
        left.addWidget(self.table, stretch=1)
        left.addWidget(self.spot_label)
        left.addWidget(self.context_label)
        left.addLayout(self.act_row)
        left.addWidget(self.size_panel)

        feedback = QFrame()
        feedback.setObjectName("panel")
        feedback.setMinimumWidth(380)
        feedback_layout = QVBoxLayout(feedback)
        feedback_layout.addWidget(self.verdict_label)
        feedback_layout.addWidget(self.explanation_label)
        feedback_layout.addWidget(self.waiting_label, stretch=1)
        feedback_layout.addWidget(self.grid, stretch=1)
        feedback_layout.addWidget(self.legend)
        buttons = QHBoxLayout()
        buttons.addWidget(self.library_button)
        buttons.addStretch()
        buttons.addWidget(self.next_button)
        feedback_layout.addLayout(buttons)

        body = QHBoxLayout()
        body.addLayout(left, stretch=3)
        body.addWidget(feedback, stretch=2)

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(top)
        layout.addWidget(self.clock_bar)
        layout.addLayout(body, stretch=1)

        return page

    def _summary_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addStretch()
        layout.addWidget(self.summary_title, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.summary_label)
        layout.addSpacing(12)
        details = QHBoxLayout()
        details.addStretch()
        details.addWidget(self.breakdown_label, alignment=Qt.AlignmentFlag.AlignTop)
        details.addSpacing(60)
        details.addWidget(self.missed_label, alignment=Qt.AlignmentFlag.AlignTop)
        details.addStretch()
        layout.addLayout(details)
        layout.addSpacing(16)
        buttons = QHBoxLayout()
        buttons.addStretch()

        for button in (self.back_button, self.change_button, self.again_button):
            button.setMinimumWidth(180)
            buttons.addWidget(button)

        buttons.addStretch()
        layout.addLayout(buttons)
        layout.addStretch()

        return page

    # --- The quiz -------------------------------------------------------------------

    def start(
        self,
        library: RangeLibrary,
        settings: QuizSettings,
        rng: random.Random | None = None,
    ) -> Quiz:
        """A new quiz with these settings; raises ValueError when no chart
        matches them."""
        if rng is not None:
            self.rng = rng

        self.library = library
        self.quiz = Quiz(library, settings, self.rng)
        self._ended = False
        self.pages.setCurrentIndex(0)
        self.next_question()

        return self.quiz

    def restart(self) -> None:
        if self.quiz is not None:
            self.start(self.library, self.quiz.settings)

    @property
    def question(self) -> Question | None:
        return self.quiz.question if self.quiz is not None else None

    def next_question(self) -> None:
        quiz = self.quiz

        if quiz is None:
            return

        if quiz.finished:
            self.end_quiz()
            return

        question = quiz.next_question()
        self.answer = None
        self._show_question(question)
        self._asked_at = self.time_source()
        seconds = quiz.settings.timer_seconds
        self.clock_bar.setVisible(seconds > 0)

        if seconds > 0:
            self.clock_bar.setRange(0, seconds * 1000)
            self.clock_bar.setValue(seconds * 1000)
            self._clock.start()

        self.setFocus()

    def _show_question(self, question: Question) -> None:
        chart = question.chart
        self.table.set_state(table_state(question))
        self.spot_label.setText(spot_story(chart))
        self.context_label.setText(
            f"{chart.description} · {SITUATION_NAMES[chart.situation]}"
        )
        self._update_header()
        self._make_act_buttons(question)
        self.size_panel.hide()
        self.verdict_label.setText("What do you do?")
        self.verdict_label.setStyleSheet("")
        self.explanation_label.setText("")
        self.grid.set_chart(None)
        self.grid.hide()
        self.legend.set_chart(None)
        self.waiting_label.show()
        self.next_button.setEnabled(False)
        self.library_button.setEnabled(False)

    def _make_act_buttons(self, question: Question) -> None:
        for button in self.act_buttons.values():
            self.act_row.removeWidget(button)
            button.deleteLater()

        self.act_buttons = {}
        situation = question.chart.situation
        sizing = self.quiz is not None and self.quiz.settings.sizing

        for act in question.acts:
            text = act_label(act, situation)

            if (
                act == Act.RAISE
                and question.chart.raise_to
                and not (question.sizes and sizing)
            ):
                text += f" {format_bb(question.chart.raise_to)}"
            elif act == Act.ALL_IN:
                text += f" {format_bb(question.chart.depth)}"
            elif act == Act.CALL and question.chart.to_call:
                text += f" {format_bb(question.chart.to_call)}"

            button = QPushButton(key_label(text, ACT_KEYS[act]))
            button.setObjectName(ACT_STYLES[act])
            button.setMinimumHeight(48)
            button.clicked.connect(lambda _=False, a=act: self.choose(a))
            self.act_buttons[act] = button
            self.act_row.addWidget(button)

    def _update_header(self) -> None:
        quiz = self.quiz

        if quiz is None:
            return

        number = len(quiz.answers) + (0 if self.answer else 1)
        total = f" / {quiz.total}" if quiz.total else ""
        self.progress_label.setText(f"QUESTION {number}{total}")
        asked = len(quiz.answers)
        accuracy = f" ({quiz.accuracy * 100:.0f}%)" if asked else ""
        self.score_label.setText(
            f"Right {quiz.right_count} of {asked}{accuracy} · Streak {quiz.streak}"
        )

    # --- Answering --------------------------------------------------------------------

    def choose(self, act: Act) -> None:
        """An action button: a raise asks its size first, when sizes are."""
        question = self.question

        if question is None or self.answer is not None:
            return

        quiz = self.quiz
        assert quiz is not None

        if act == Act.RAISE and question.sizes and quiz.settings.sizing:
            self._ask_size(question)
            return

        self._submit(act, None)  # Sizes not asked: the action alone counts.

    def _ask_size(self, question: Question) -> None:
        for button in self.size_buttons:
            self.size_row.removeWidget(button)
            button.deleteLater()

        self.size_buttons = []
        self.size_title.setText(
            f"{act_label(Act.RAISE, question.chart.situation).upper()} TO:"
        )

        for index, size in enumerate(question.sizes):
            name = SIZE_KEYS[index] if index < len(SIZE_KEYS) else ""
            button = QPushButton(key_label(format_bb(size), name))
            button.setObjectName("accent")
            button.setMinimumHeight(40)
            button.clicked.connect(lambda _=False, s=size: self.choose_size(s))
            self.size_buttons.append(button)
            self.size_row.addWidget(button)

        self.size_panel.show()

    def choose_size(self, size: float) -> None:
        if self.question is not None and self.answer is None:
            self._submit(Act.RAISE, size)

    def _submit(self, act: Act, size: float | None, timed_out: bool = False) -> Answer:
        quiz = self.quiz
        assert quiz is not None
        self._clock.stop()
        seconds = self.time_source() - self._asked_at
        answer = quiz.answer(act, size, seconds, timed_out)
        self.answer = answer
        self._show_answer(answer)
        self.answered.emit(answer)

        return answer

    def _show_answer(self, answer: Answer) -> None:
        question = answer.question
        explanation = explain(answer, self.rng)
        text, color = VERDICT_TEXTS[answer.verdict]

        if answer.verdict != Verdict.WRONG and answer.size_right is False:
            text, color = ("✔ Right action, wrong size", "#f2a33a")

        self.verdict_label.setText(text)
        self.verdict_label.setStyleSheet(
            f"color: {color}; font-size: 20px; font-weight: 700;"
        )
        self.explanation_label.setText(explanation.text)
        self.waiting_label.hide()
        self.grid.set_chart(question.chart, question.hand)
        self.grid.show()
        self.legend.set_chart(question.chart)
        self.size_panel.hide()

        for act, button in self.act_buttons.items():
            button.setEnabled(False)

            if act in question.right_acts:
                button.setText("✔ " + button.text())

        self.next_button.setEnabled(True)
        self.library_button.setEnabled(True)
        self.next_button.setText(
            "See the results  ⏎"
            if self.quiz is not None and self.quiz.finished
            else "Next question  ⏎"
        )
        self._update_header()
        self.next_button.setFocus()

    def _on_clock_tick(self) -> None:
        quiz = self.quiz

        if quiz is None or self.answer is not None:
            self._clock.stop()
            return

        limit = quiz.settings.timer_seconds
        left = limit - (self.time_source() - self._asked_at)
        self.clock_bar.setValue(max(0, int(left * 1000)))

        if left <= 0:
            self._submit(Act.FOLD, None, timed_out=True)

    def _open_library(self) -> None:
        if self.answer is not None:
            self.library_requested.emit(self.answer.question.chart)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        """The answers from the keyboard, on the user's keys (V3.4.4)."""
        if self.answer is not None and (
            event.key() in NEXT_KEYS or KEYMAP.matches(["trainer.next"], event)
        ):
            self.next_question()
            return

        if self.answer is None and self.question is not None:
            size = KEYMAP.matches(SIZE_KEYS, event)

            if self.size_panel.isVisible() and size is not None:
                index = SIZE_KEYS.index(size)
                sizes = self.question.sizes

                if index < len(sizes):
                    self.choose_size(sizes[index])
                    return

            name = KEYMAP.matches(ACT_KEYS.values(), event)

            for act, act_key in ACT_KEYS.items():
                if name == act_key and act in self.act_buttons:
                    self.choose(act)
                    return

        super().keyPressEvent(event)

    # --- The end ----------------------------------------------------------------------

    def end_quiz(self) -> None:
        """Show the results (the question left unanswered does not count)."""
        quiz = self.quiz
        self._clock.stop()

        if quiz is None:
            return

        quiz.question = None
        self._show_summary(quiz)
        self.pages.setCurrentIndex(1)

        if not self._ended:
            self._ended = True
            self.finished.emit(quiz)

    def stop(self) -> None:
        """Leaving the screen: the clock stops, and a quiz left midway is
        over (its answers count)."""
        self._clock.stop()

        if self.quiz is not None and not self._ended:
            self._ended = True
            self.quiz.question = None
            self.finished.emit(self.quiz)

    def _show_summary(self, quiz: Quiz) -> None:
        asked = len(quiz.answers)

        if not asked:
            self.summary_title.setText("NO ANSWER")
            self.summary_label.setText("Nothing answered this time.")
            self.breakdown_label.setText("")
            self.missed_label.setText("")
            return

        self.summary_title.setText(f"{quiz.right_count} / {asked}")
        self.summary_label.setText(
            f"{quiz.accuracy * 100:.0f}% right · best streak {quiz.best_streak}"
        )
        lines = ["<b>BY SPOT</b>"]

        for situation, (right, count) in quiz.by_situation().items():
            lines.append(
                f"{SITUATION_NAMES[situation]}: {right} / {count} "
                f"({right / count * 100:.0f}%)"
            )

        self.breakdown_label.setText("<br>".join(lines))
        missed = quiz.missed()

        if not missed:
            self.missed_label.setText("<b>NO HAND MISSED</b><br>Well played.")
            return

        rows = ["<b>MISSED</b>"]

        for answer in missed[:12]:
            chart = answer.question.chart
            right = " or ".join(
                act_label(a, chart.situation)
                for a in sorted(answer.question.right_acts)
            )
            rows.append(
                f"{answer.question.hand} — {chart.title}, {format_bb(chart.depth)}: "
                f"{right}"
            )

        if len(missed) > 12:
            rows.append(f"… and {len(missed) - 12} more")

        self.missed_label.setText("<br>".join(rows))
