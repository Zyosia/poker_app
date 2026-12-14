"""The range library (V3.4.1): every pre-flop chart of the Trainer.

Pick a format, a table (Spin & Go: three players or heads-up), a stack depth
and a kind of spot; the charts of that selection are listed by position.
The grid shows the chosen chart; a click on a hand tells how it is played.
The ranges are also written in notation, to copy, and the equity
calculator takes them from here (``RangePickerDialog``).
"""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from backend.application.ranges import HandRange, range_notation
from backend.training.charts import (
    FORMAT_NAMES,
    SITUATION_NAMES,
    Act,
    Chart,
    Format,
    Situation,
    Source,
    act_label,
)
from backend.training.library import RangeLibrary, range_library
from backend.training.quiz import format_bb
from frontend.components.chart_grid import ChartGrid, ChartLegend

TABLE_NAMES = {2: "Heads-up", 3: "3-handed", 6: "6-max", 8: "8-max"}
SOURCE_NAMES = {
    Source.SOLVED: "Solved by this application",
    Source.AUTHORED: "From published solver charts (simplified)",
}


def describe_hand(chart: Chart, label: str) -> str:
    """How the chart plays one hand, in a sentence."""
    if not chart.can_hold(label):
        return f"{label}: not in the hands that reach this spot."

    situation = chart.situation

    if chart.is_mixed(label):
        first, second = chart.mixed[label]
        return (
            f"{label}: mixed — {act_label(first, situation)} most of the time, "
            f"{act_label(second, situation)} the rest. Both are right."
        )

    return f"{label}: {act_label(chart.action_of(label), situation)}."


class RangeLibraryWidget(QWidget):
    """Browses the charts; ``chart_changed`` tells the chart shown."""

    chart_changed = Signal(object)

    def __init__(
        self, library: RangeLibrary | None = None, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.library = library or range_library()
        self._charts: list[Chart] = []

        self.format_combo = QComboBox()
        self.table_combo = QComboBox()
        self.depth_combo = QComboBox()
        self.situation_combo = QComboBox()

        for format in self.library.formats():
            self.format_combo.addItem(FORMAT_NAMES[format], format)

        self.chart_list = QListWidget()
        self.chart_list.setObjectName("chartList")
        self.chart_list.setMinimumWidth(190)
        self.grid = ChartGrid()
        self.legend = ChartLegend(columns=2)
        self.title_label = QLabel()
        self.title_label.setObjectName("chartTitle")
        self.description_label = QLabel()
        self.description_label.setObjectName("sectionTitle")
        self.description_label.setWordWrap(True)
        self.hand_label = QLabel("Click a hand to see how it is played.")
        self.hand_label.setWordWrap(True)
        self.notation_text = QTextEdit()
        self.notation_text.setReadOnly(True)
        self.notation_text.setObjectName("chartNotation")
        self.source_label = QLabel()
        self.source_label.setObjectName("sectionTitle")
        self.source_label.setWordWrap(True)

        self.format_combo.currentIndexChanged.connect(self._fill_tables)
        self.table_combo.currentIndexChanged.connect(self._fill_depths)
        self.depth_combo.currentIndexChanged.connect(self._fill_situations)
        self.situation_combo.currentIndexChanged.connect(self._fill_charts)
        self.chart_list.currentRowChanged.connect(self._show_row)
        self.grid.hand_clicked.connect(self._show_hand)

        self._build_layout()
        self._fill_tables()

    def _build_layout(self) -> None:
        pickers = QGridLayout()
        pickers.setHorizontalSpacing(10)

        for column, (name, combo) in enumerate(
            (
                ("Format", self.format_combo),
                ("Table", self.table_combo),
                ("Stack", self.depth_combo),
                ("Spot", self.situation_combo),
            )
        ):
            caption = QLabel(name.upper())
            caption.setObjectName("sectionTitle")
            pickers.addWidget(caption, 0, column)
            pickers.addWidget(combo, 1, column)

        details = QFrame()
        details.setObjectName("panel")
        details_layout = QVBoxLayout(details)
        details_layout.addWidget(self.title_label)
        details_layout.addWidget(self.description_label)
        details_layout.addWidget(self.legend)
        details_layout.addWidget(self.hand_label)
        notation_title = QLabel("IN NOTATION")
        notation_title.setObjectName("sectionTitle")
        details_layout.addWidget(notation_title)
        details_layout.addWidget(self.notation_text, stretch=1)
        details_layout.addWidget(self.source_label)
        details.setMinimumWidth(300)

        body = QHBoxLayout()
        body.addWidget(self.chart_list)
        body.addWidget(self.grid, stretch=3)
        body.addWidget(details, stretch=2)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(pickers)
        layout.addLayout(body, stretch=1)

    # --- Selection ----------------------------------------------------------------

    @property
    def format(self) -> Format:
        return Format(self.format_combo.currentData())  # Qt keeps it as a str.

    @property
    def chart(self) -> Chart | None:
        return self.grid.chart

    def _fill_tables(self) -> None:
        tables = self.library.tables(self.format)
        self.table_combo.blockSignals(True)
        self.table_combo.clear()

        for players in tables:
            self.table_combo.addItem(TABLE_NAMES.get(players, f"{players}"), players)

        self.table_combo.blockSignals(False)
        self.table_combo.setEnabled(len(tables) > 1)
        self._fill_depths()

    def _fill_depths(self) -> None:
        players = self.table_combo.currentData()
        self.depth_combo.blockSignals(True)
        self.depth_combo.clear()

        for depth in self.library.depths(self.format, players):
            self.depth_combo.addItem(format_bb(depth), depth)

        self.depth_combo.blockSignals(False)
        self._fill_situations()

    def _fill_situations(self) -> None:
        current = self.situation_combo.currentData()
        situations = self.library.situations(
            self.format, self.depth_combo.currentData(), self.table_combo.currentData()
        )
        self.situation_combo.blockSignals(True)
        self.situation_combo.clear()

        for situation in situations:
            self.situation_combo.addItem(SITUATION_NAMES[situation], situation)

        index = self.situation_combo.findData(current)
        self.situation_combo.setCurrentIndex(max(0, index))
        self.situation_combo.blockSignals(False)
        self._fill_charts()

    def _fill_charts(self) -> None:
        current = self.chart
        self._charts = list(
            self.library.select(
                format=self.format,
                depth=self.depth_combo.currentData(),
                situation=Situation(self.situation_combo.currentData()),
                players=self.table_combo.currentData(),
            )
        )
        self.chart_list.blockSignals(True)
        self.chart_list.clear()

        for chart in self._charts:
            QListWidgetItem(chart.title, self.chart_list)

        self.chart_list.blockSignals(False)
        same = next(
            (
                i
                for i, c in enumerate(self._charts)
                if current is not None
                and (c.hero, c.villain) == (current.hero, current.villain)
            ),
            0,
        )
        self.chart_list.setCurrentRow(same if self._charts else -1)

        if not self._charts:
            self._show(None)

    def _show_row(self, row: int) -> None:
        self._show(self._charts[row] if 0 <= row < len(self._charts) else None)

    def show_chart(self, chart: Chart) -> None:
        """Select a chart's format, table, depth and spot, and show it."""
        for combo, value in (
            (self.format_combo, chart.format),
            (self.table_combo, chart.players),
            (self.depth_combo, chart.depth),
            (self.situation_combo, chart.situation),
        ):
            index = combo.findData(value)

            if index >= 0:
                combo.setCurrentIndex(index)

        for row, listed in enumerate(self._charts):
            if listed.key == chart.key:
                self.chart_list.setCurrentRow(row)

    def _show(self, chart: Chart | None) -> None:
        self.grid.set_chart(chart)
        self.legend.set_chart(chart)

        if chart is None:
            self.title_label.setText("No chart")
            self.description_label.setText("")
            self.notation_text.setPlainText("")
            self.source_label.setText("")
        else:
            self.title_label.setText(chart.title)
            self.description_label.setText(self._describe(chart))
            self.notation_text.setPlainText(self._notation(chart))
            self.source_label.setText(chart.note or SOURCE_NAMES[chart.source])
            self.hand_label.setText("Click a hand to see how it is played.")

        self.chart_changed.emit(chart)

    @staticmethod
    def _describe(chart: Chart) -> str:
        parts = [chart.description]

        if chart.villain_bet and chart.situation != Situation.VS_PUSH:
            parts.append(f"facing {format_bb(chart.villain_bet)}")

        if chart.raise_to:
            parts.append(f"raise to {format_bb(chart.raise_to)}")

        if chart.ante:
            parts.append(f"ante {format_bb(chart.ante)}")

        return " · ".join(parts)

    @staticmethod
    def _notation(chart: Chart) -> str:
        lines = []

        for act in chart.acts:
            if act == Act.FOLD:
                continue

            pure = chart.actions.get(act, frozenset())
            mixed = {h for h, pair in chart.mixed.items() if act in pair}
            name = act_label(act, chart.situation)
            lines.append(f"{name}: {range_notation(set(pure)) or '—'}")

            if mixed:
                lines.append(f"{name}, part of the time: {range_notation(mixed)}")

        return "\n\n".join(lines)

    def _show_hand(self, label: str) -> None:
        chart = self.chart

        if chart is not None:
            self.grid.set_highlight(label)
            self.hand_label.setText(describe_hand(chart, label))


class RangeLibraryScreen(QWidget):
    """The library, from the Trainer's menu."""

    back_requested = Signal()

    def __init__(
        self, library: RangeLibrary | None = None, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        title = QLabel("RANGE LIBRARY")
        title.setObjectName("title")
        subtitle = QLabel(
            "Pre-flop charts by format, stack and position. Click a hand for "
            "its action."
        )
        subtitle.setObjectName("subtitle")
        self.library_widget = RangeLibraryWidget(library)
        self.back_button = QPushButton("Back")
        self.back_button.setFixedWidth(200)
        self.back_button.clicked.connect(self.back_requested)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 24, 40, 24)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(10)
        layout.addWidget(self.library_widget, stretch=1)
        layout.addWidget(self.back_button, alignment=Qt.AlignmentFlag.AlignHCenter)


MIXED_WEIGHTS: tuple[tuple[str, float], ...] = (
    ("at half weight", 0.5),
    ("in full", 1.0),
    ("left out", 0.0),
)
"""How the picker counts a hand played two ways when only one is ticked."""


class RangePickerDialog(QDialog):
    """Takes a range from the library for the equity calculator: the hands
    the chart plays the ticked ways.

    V3.4.2: a hand the chart plays two ways (an edge hand of a mixed
    strategy) comes in at half weight when only one of its ways is ticked,
    so a "3-bet" range counts half of the hands that 3-bet or call."""

    def __init__(
        self, library: RangeLibrary | None = None, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Range library")
        self.setObjectName("settingsDialog")  # The dark dialog background.
        self.resize(1100, 680)
        self.library_widget = RangeLibraryWidget(library)
        self.act_checks: dict[Act, QCheckBox] = {}
        self.acts_row = QHBoxLayout()
        self.mixed_combo = QComboBox()

        for text, weight in MIXED_WEIGHTS:
            self.mixed_combo.addItem(text, weight)

        self.mixed_combo.setToolTip(
            "Edge hands are played two ways, each part of the time. With one of "
            "their ways ticked they count at half weight (as solvers mix them), "
            "in full, or not at all."
        )
        self.count_label = QLabel()
        self.count_label.setObjectName("sectionTitle")
        self.use_button = QPushButton("Use this range")
        self.use_button.setObjectName("primary")
        self.use_button.clicked.connect(self.accept)
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)

        self.mixed_combo.currentIndexChanged.connect(self._count)
        self.library_widget.chart_changed.connect(self._show_acts)

        bottom = QHBoxLayout()
        caption = QLabel("HANDS THAT:")
        caption.setObjectName("sectionTitle")
        bottom.addWidget(caption)
        bottom.addLayout(self.acts_row)
        mixed_caption = QLabel("EDGE HANDS:")
        mixed_caption.setObjectName("sectionTitle")
        bottom.addSpacing(12)
        bottom.addWidget(mixed_caption)
        bottom.addWidget(self.mixed_combo)
        bottom.addStretch()
        bottom.addWidget(self.count_label)
        bottom.addWidget(cancel)
        bottom.addWidget(self.use_button)

        layout = QVBoxLayout(self)
        layout.addWidget(self.library_widget, stretch=1)
        layout.addLayout(bottom)
        self._show_acts(self.library_widget.chart)

    def _show_acts(self, chart: Chart | None) -> None:
        for check in self.act_checks.values():
            self.acts_row.removeWidget(check)
            check.hide()
            check.deleteLater()

        self.act_checks = {}

        if chart is not None:
            for act in chart.acts:
                if act == Act.FOLD:
                    continue

                check = QCheckBox(act_label(act, chart.situation))
                check.setChecked(True)
                check.toggled.connect(self._count)
                self.act_checks[act] = check
                self.acts_row.addWidget(check)

        self._count()

    @classmethod
    def for_parent(cls, parent: QWidget) -> "RangePickerDialog":
        return cls(parent=parent)

    def hand_range(self) -> HandRange:
        chart = self.library_widget.chart

        if chart is None:
            return HandRange(frozenset())

        ticked = {act for act, check in self.act_checks.items() if check.isChecked()}
        partial = float(self.mixed_combo.currentData())
        weights: dict[str, float] = {}

        for act in ticked:
            for label in chart.labels_for(act, mixed=False):
                weights[label] = 1.0

        for label, pair in chart.mixed.items():
            taken = len(ticked & set(pair))

            if taken == len(pair):
                weights[label] = 1.0
            elif taken:
                weights[label] = partial

        return HandRange.from_weights(weights)

    def range_name(self) -> str:
        chart = self.library_widget.chart

        return "" if chart is None else f"{chart.title} · {chart.description}"

    def _count(self) -> None:
        hand_range = self.hand_range()
        self.count_label.setText(
            f"{len(hand_range.labels)} hands · {hand_range.share * 100:.1f}% of all"
            + (" (weighted)" if hand_range.is_weighted else "")
        )
        self.use_button.setEnabled(bool(hand_range.labels))
