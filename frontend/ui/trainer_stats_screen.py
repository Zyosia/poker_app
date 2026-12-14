"""The Trainer's statistics: your progress (V3.4.1).

The answers given in every quiz: how many, how many right, the best streak;
the score of each quiz on a chart; the accuracy by kind of spot, position,
stack depth and format; the weakest spots (enough answers, the lowest
scores) and the hands most often missed. A button forgets it all.
"""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from backend.training.charts import FORMAT_NAMES, SITUATION_NAMES, Format, Situation
from backend.training.progress import Tally, TrainingProgress
from frontend.components.line_chart import LineChart


def _accuracy_color(accuracy: float) -> str:
    if accuracy >= 0.85:
        return "#3ddc84"

    if accuracy >= 0.65:
        return "#f2c14e"

    return "#ff7b7b"


def tally_rows(tallies: list[Tally], names: dict[str, str] | None = None) -> str:
    """A small HTML table: group, answers, share right (coloured)."""
    if not tallies:
        return "<i>No answer yet.</i>"

    rows = []

    for tally in tallies:
        name = (names or {}).get(tally.name, tally.name)
        color = _accuracy_color(tally.accuracy)
        rows.append(
            f"<tr><td>{name}</td><td align='right'>&nbsp;&nbsp;{tally.asked}</td>"
            f"<td align='right' style='color:{color}'>&nbsp;&nbsp;"
            f"{tally.accuracy * 100:.0f}%</td></tr>"
        )

    return "<table>" + "".join(rows) + "</table>"


class TrainerStatsScreen(QWidget):
    """Shows a ``TrainingProgress``."""

    back_requested = Signal()
    reset_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.confirm_reset = _confirm_reset
        """Asks before forgetting the progress (replaced in tests)."""

        title = QLabel("MY PROGRESS")
        title.setObjectName("title")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.summary_label = QLabel()
        self.summary_label.setObjectName("subtitle")
        self.summary_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.chart = LineChart()
        self.chart.x_label = "Quizzes"
        self.chart.y_label = "Score (%)"
        self.chart.point_label = "Quiz"
        self.chart.signed_values = False
        self.chart.y_ceiling = 100
        self.chart.show_points = True
        self.chart.setMinimumHeight(220)
        self.section_labels: dict[str, QLabel] = {}

        sections = QGridLayout()
        sections.setSpacing(14)
        names = (
            "BY SPOT",
            "BY POSITION",
            "BY STACK",
            "BY FORMAT",
            "WEAKEST SPOTS",
            "HANDS MOST MISSED",
        )

        for index, name in enumerate(names):
            frame = QFrame()
            frame.setObjectName("panel")
            layout = QVBoxLayout(frame)
            heading = QLabel(name)
            heading.setObjectName("sectionTitle")
            label = QLabel()
            label.setTextFormat(Qt.TextFormat.RichText)
            label.setWordWrap(True)
            label.setAlignment(Qt.AlignmentFlag.AlignTop)
            layout.addWidget(heading)
            layout.addWidget(label, stretch=1)
            self.section_labels[name] = label
            sections.addWidget(frame, index // 3, index % 3)

        self.reset_button = QPushButton("Reset my progress")
        self.reset_button.setObjectName("danger")
        self.reset_button.clicked.connect(self._on_reset)
        self.back_button = QPushButton("Back")
        self.back_button.setFixedWidth(200)
        self.back_button.clicked.connect(self.back_requested)

        content = QWidget()
        content.setObjectName("trainerStatsContent")
        content_layout = QVBoxLayout(content)
        content_layout.addWidget(title)
        content_layout.addWidget(self.summary_label)
        chart_title = QLabel("SCORE OF EACH QUIZ (%)")
        chart_title.setObjectName("sectionTitle")
        content_layout.addWidget(chart_title)
        content_layout.addWidget(self.chart)
        content_layout.addLayout(sections)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(content)

        buttons = QHBoxLayout()
        buttons.addWidget(self.reset_button)
        buttons.addStretch()
        buttons.addWidget(self.back_button)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 20, 40, 20)
        layout.addWidget(scroll, stretch=1)
        layout.addLayout(buttons)

    def show_progress(self, progress: TrainingProgress) -> None:
        total = progress.total

        if total.asked:
            self.summary_label.setText(
                f"{total.asked} answers · {total.accuracy * 100:.0f}% right · "
                f"best streak {progress.best_streak()} · "
                f"{len(progress.quizzes)} quizzes"
            )
        else:
            self.summary_label.setText(
                "No answer yet: start a training to see your progress here."
            )

        quizzes = progress.recent_quizzes()
        first = len(progress.quizzes) - len(quizzes) + 1
        self.chart.set_series(
            ["Score"],
            [(first + i, (round(q.accuracy * 100),)) for i, q in enumerate(quizzes)],
        )

        sections = self.section_labels
        sections["BY SPOT"].setText(
            tally_rows(
                progress.by_situation(),
                {s.value: SITUATION_NAMES[s] for s in Situation},
            )
        )
        sections["BY POSITION"].setText(tally_rows(progress.by_position()))
        sections["BY STACK"].setText(tally_rows(progress.by_depth()))
        sections["BY FORMAT"].setText(
            tally_rows(progress.by_format(), {f.value: FORMAT_NAMES[f] for f in Format})
        )
        weakest = progress.weakest_spots()
        sections["WEAKEST SPOTS"].setText(
            tally_rows(weakest)
            if weakest
            else "<i>Not enough answers yet (5 per spot), or none missed.</i>"
        )
        missed = progress.missed_hands()
        sections["HANDS MOST MISSED"].setText(
            "<br>".join(f"{hand} — {count}×" for hand, count in missed)
            if missed
            else "<i>None missed.</i>"
        )
        self.reset_button.setEnabled(bool(total.asked or progress.quizzes))

    def _on_reset(self) -> None:
        if self.confirm_reset(self):
            self.reset_requested.emit()


def _confirm_reset(parent: QWidget) -> bool:
    answer = QMessageBox.question(
        parent,
        "Reset my progress",
        "Forget every answer and quiz of the Trainer? This cannot be undone.",
    )

    return answer == QMessageBox.StandardButton.Yes
