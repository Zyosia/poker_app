"""The Trainer's settings, before a quiz (V3.4.1).

Quick presets fill the form; everything can then be tuned: the formats,
the kinds of spot, the hero's positions, the stack depths, the number of
questions, the difficulty (how many close decisions), the raise sizes and a
clock. The form tells how many charts match, and Start needs at least one.
"""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from backend.training.charts import (
    FORMAT_NAMES,
    SITUATION_NAMES,
    TABLE_POSITIONS,
    Format,
    Situation,
)
from backend.training.library import RangeLibrary, range_library
from backend.training.quiz import (
    DIFFICULTY_NAMES,
    Difficulty,
    QuizSettings,
    eligible_charts,
    format_bb,
)

QUESTION_COUNTS: tuple[int, ...] = (10, 20, 30, 50, 0)
TIMERS: tuple[int, ...] = (0, 30, 15, 8)
ALL_POSITIONS = frozenset(TABLE_POSITIONS[8])
SHORT_SPOTS = frozenset({Situation.PUSH, Situation.VS_PUSH, Situation.RESHOVE})

PRESETS: dict[str, QuizSettings] = {
    "Cash 100 bb": QuizSettings(
        formats=frozenset({Format.CASH}),
        situations=frozenset(
            {Situation.OPEN, Situation.VS_OPEN, Situation.VS_THREE_BET}
        ),
    ),
    "Tournament push/fold": QuizSettings(
        formats=frozenset({Format.MTT}),
        situations=SHORT_SPOTS,
        max_depth=25,
    ),
    "Spin & Go": QuizSettings(formats=frozenset({Format.SPIN})),
    "Everything": QuizSettings(),
}


class TrainerSetupScreen(QWidget):
    """Chooses the quiz; ``start_requested`` carries the ``QuizSettings``."""

    start_requested = Signal(object)
    back_requested = Signal()

    def __init__(
        self, library: RangeLibrary | None = None, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.library = library or range_library()

        self.format_checks = {
            format: QCheckBox(FORMAT_NAMES[format].replace("&", "&&"))
            for format in Format
        }
        self.situation_checks = {
            situation: QCheckBox(SITUATION_NAMES[situation]) for situation in Situation
        }
        self.position_checks = {
            position: QCheckBox(position) for position in TABLE_POSITIONS[8]
        }
        depths = sorted({chart.depth for chart in self.library.charts})
        self.min_depth_combo = QComboBox()
        self.max_depth_combo = QComboBox()

        for depth in depths:
            self.min_depth_combo.addItem(format_bb(depth), depth)
            self.max_depth_combo.addItem(format_bb(depth), depth)

        self.questions_combo = QComboBox()

        for count in QUESTION_COUNTS:
            self.questions_combo.addItem(str(count) if count else "Endless", count)

        self.difficulty_combo = QComboBox()

        for difficulty in Difficulty:
            self.difficulty_combo.addItem(DIFFICULTY_NAMES[difficulty], difficulty)

        self.timer_combo = QComboBox()

        for seconds in TIMERS:
            self.timer_combo.addItem(
                f"{seconds} s per question" if seconds else "No clock", seconds
            )

        self.sizing_check = QCheckBox("Ask the size of every raise")
        self.match_label = QLabel()
        self.match_label.setObjectName("sectionTitle")
        self.start_button = QPushButton("Start training")
        self.start_button.setObjectName("primary")
        self.start_button.setMinimumHeight(46)
        self.start_button.clicked.connect(self._on_start)
        self.back_button = QPushButton("Back")
        self.back_button.clicked.connect(self.back_requested)
        self.preset_buttons: dict[str, QPushButton] = {}

        for name, settings in PRESETS.items():
            button = QPushButton(name.replace("&", "&&"))
            button.setObjectName("small")
            button.clicked.connect(lambda _=False, s=settings: self.set_settings(s))
            self.preset_buttons[name] = button

        for check in (
            *self.format_checks.values(),
            *self.situation_checks.values(),
            *self.position_checks.values(),
        ):
            check.toggled.connect(self._count)

        for combo in (self.min_depth_combo, self.max_depth_combo):
            combo.currentIndexChanged.connect(self._count)

        self._build_layout()
        self.set_settings(QuizSettings())

    def _build_layout(self) -> None:
        title = QLabel("TRAINING")
        title.setObjectName("title")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle = QLabel(
            "A spot, a hand: what do you do? Answers checked against the charts."
        )
        subtitle.setObjectName("subtitle")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)

        presets = QHBoxLayout()
        caption = QLabel("QUICK START")
        caption.setObjectName("sectionTitle")
        presets.addWidget(caption)

        for button in self.preset_buttons.values():
            presets.addWidget(button)

        presets.addStretch()

        def group(name: str, checks: list[QCheckBox], columns: int) -> QFrame:
            frame = QFrame()
            frame.setObjectName("panel")
            layout = QGridLayout(frame)
            heading = QLabel(name)
            heading.setObjectName("sectionTitle")
            layout.addWidget(heading, 0, 0, 1, columns)

            for index, check in enumerate(checks):
                layout.addWidget(check, 1 + index // columns, index % columns)

            return frame

        options = QFrame()
        options.setObjectName("panel")
        form = QGridLayout(options)
        heading = QLabel("QUIZ")
        heading.setObjectName("sectionTitle")
        form.addWidget(heading, 0, 0, 1, 2)
        rows = (
            ("Stacks from", self.min_depth_combo),
            ("to", self.max_depth_combo),
            ("Questions", self.questions_combo),
            ("Difficulty", self.difficulty_combo),
            ("Clock", self.timer_combo),
        )

        for row, (name, widget) in enumerate(rows, start=1):
            form.addWidget(QLabel(name), row, 0)
            form.addWidget(widget, row, 1)

        form.addWidget(self.sizing_check, len(rows) + 1, 0, 1, 2)

        grid = QGridLayout()
        grid.setSpacing(14)
        grid.addWidget(group("FORMATS", list(self.format_checks.values()), 1), 0, 0)
        grid.addWidget(group("SPOTS", list(self.situation_checks.values()), 2), 0, 1)
        grid.addWidget(
            group("YOUR POSITION", list(self.position_checks.values()), 4), 1, 0, 1, 2
        )
        grid.addWidget(options, 0, 2, 2, 1)

        buttons = QHBoxLayout()
        buttons.addWidget(self.back_button)
        buttons.addStretch()
        buttons.addWidget(self.match_label)
        buttons.addSpacing(16)
        buttons.addWidget(self.start_button)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(60, 30, 60, 30)
        layout.addStretch()
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(16)
        layout.addLayout(presets)
        layout.addLayout(grid)
        layout.addSpacing(10)
        layout.addLayout(buttons)
        layout.addStretch()

    # --- The settings -----------------------------------------------------------------

    def settings(self) -> QuizSettings:
        low = self.min_depth_combo.currentData()
        high = self.max_depth_combo.currentData()

        return QuizSettings(
            formats=frozenset(
                f for f, c in self.format_checks.items() if c.isChecked()
            ),
            situations=frozenset(
                s for s, c in self.situation_checks.items() if c.isChecked()
            ),
            positions=frozenset(
                p for p, c in self.position_checks.items() if c.isChecked()
            ),
            min_depth=min(low, high),
            max_depth=max(low, high),
            questions=self.questions_combo.currentData(),
            difficulty=Difficulty(self.difficulty_combo.currentData()),
            sizing=self.sizing_check.isChecked(),
            timer_seconds=self.timer_combo.currentData(),
        )

    def set_settings(self, settings: QuizSettings) -> None:
        for checks, chosen in (
            (self.format_checks, settings.formats),
            (self.situation_checks, settings.situations),
            (self.position_checks, settings.positions),
        ):
            for key, check in checks.items():
                check.blockSignals(True)
                check.setChecked(key in chosen)
                check.blockSignals(False)

        self._select(self.min_depth_combo, settings.min_depth, lowest=True)
        self._select(self.max_depth_combo, settings.max_depth, lowest=False)
        self._select_data(self.questions_combo, settings.questions)
        self._select_data(self.difficulty_combo, settings.difficulty)
        self._select_data(self.timer_combo, settings.timer_seconds)
        self.sizing_check.setChecked(settings.sizing)
        self._count()

    @staticmethod
    def _select(combo: QComboBox, depth: int, lowest: bool) -> None:
        """The depth, or the nearest one inside the bounds."""
        depths = [combo.itemData(i) for i in range(combo.count())]
        inside = [d for d in depths if (d >= depth if lowest else d <= depth)]
        chosen = (min(inside) if lowest else max(inside)) if inside else depths[0]
        combo.setCurrentIndex(depths.index(chosen))

    @staticmethod
    def _select_data(combo: QComboBox, value: object) -> None:
        index = combo.findData(value)
        combo.setCurrentIndex(max(0, index))

    def matching_charts(self) -> int:
        return len(eligible_charts(self.library, self.settings()))

    def _count(self) -> None:
        count = self.matching_charts()
        self.match_label.setText(
            f"{count} chart{'s' if count != 1 else ''} match"
            if count
            else "No chart matches: tick more formats, spots or positions"
        )
        self.start_button.setEnabled(count > 0)

    def _on_start(self) -> None:
        if self.matching_charts():
            self.start_requested.emit(self.settings())
