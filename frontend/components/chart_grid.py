"""A chart's 13 × 13 grid: each starting hand in the colour of its action.

Pairs on the diagonal, suited hands above it, offsuit below (as the range
grid of the equity calculator). A mixed hand is split between its two
actions' colours, the more frequent on the left; a hand the hero cannot
hold in the spot (not opened, facing a 3-bet) is dimmed. One hand can be
highlighted: the hand of a quiz question.
"""

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QMouseEvent, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QGridLayout, QLabel, QWidget

from backend.application.ranges import grid_label
from backend.training.charts import Act, Chart, act_label

CELLS = 13
MIN_CELL = 22
ACT_COLORS: dict[Act, QColor] = {
    Act.FOLD: QColor("#2a313d"),
    Act.CALL: QColor("#3a9b5c"),
    Act.LIMP: QColor("#3f78c0"),
    Act.RAISE: QColor("#d0583d"),
    Act.ALL_IN: QColor("#8e3fb8"),
}
UNREACHABLE = QColor("#15191f")
HIGHLIGHT = QColor("#f2c14e")


class ChartGrid(QWidget):
    """Draws a chart; a click on a hand emits ``hand_clicked``."""

    hand_clicked = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumSize(CELLS * MIN_CELL, CELLS * MIN_CELL)
        self._chart: Chart | None = None
        self._highlight: str | None = None

    @property
    def chart(self) -> Chart | None:
        return self._chart

    @property
    def highlight(self) -> str | None:
        return self._highlight

    def set_chart(self, chart: Chart | None, highlight: str | None = None) -> None:
        self._chart = chart
        self._highlight = highlight
        self.update()

    def set_highlight(self, label: str | None) -> None:
        self._highlight = label
        self.update()

    def sizeHint(self) -> QSize:
        return QSize(CELLS * 34, CELLS * 34)

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return width

    # --- Geometry -----------------------------------------------------------------

    def _cell_size(self) -> float:
        return min(self.width(), self.height()) / CELLS

    def _origin(self) -> QPointF:
        """The grid is centred in the widget."""
        side = self._cell_size() * CELLS

        return QPointF((self.width() - side) / 2, (self.height() - side) / 2)

    def cell_rect(self, label: str) -> QRectF:
        size = self._cell_size()
        origin = self._origin()

        for row in range(CELLS):
            for column in range(CELLS):
                if grid_label(row, column) == label:
                    return QRectF(
                        origin.x() + column * size, origin.y() + row * size, size, size
                    )

        raise ValueError(f"No cell for {label}.")

    def label_at(self, point: QPointF) -> str | None:
        size = self._cell_size()
        origin = self._origin()
        column = int((point.x() - origin.x()) // size)
        row = int((point.y() - origin.y()) // size)

        if 0 <= row < CELLS and 0 <= column < CELLS:
            return grid_label(row, column)

        return None

    def mousePressEvent(self, event: QMouseEvent) -> None:
        label = self.label_at(event.position())

        if label is not None:
            self.hand_clicked.emit(label)

    # --- Painting -----------------------------------------------------------------

    def cell_colors(self, label: str) -> tuple[QColor, ...]:
        """One colour, or two for a mixed hand (the main action first)."""
        chart = self._chart

        if chart is None:
            return (ACT_COLORS[Act.FOLD],)

        if not chart.can_hold(label):
            return (UNREACHABLE,)

        if chart.is_mixed(label):
            first, second = chart.mixed[label]
            return ACT_COLORS[first], ACT_COLORS[second]

        return (ACT_COLORS[chart.action_of(label)],)

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        size = self._cell_size()
        font = QFont(self.font())
        font.setPixelSize(max(8, int(size * 0.34)))
        font.setBold(True)
        painter.setFont(font)
        origin = self._origin()

        for row in range(CELLS):
            for column in range(CELLS):
                label = grid_label(row, column)
                rect = QRectF(
                    origin.x() + column * size, origin.y() + row * size, size, size
                ).adjusted(1, 1, -1, -1)
                colors = self.cell_colors(label)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(colors[0])
                painter.drawRoundedRect(rect, 3, 3)

                if len(colors) == 2:  # Mixed: the right half in the other colour.
                    half = QRectF(
                        rect.center().x(), rect.top(), rect.width() / 2, rect.height()
                    )
                    painter.setBrush(colors[1])
                    painter.drawRoundedRect(half, 3, 3)

                dim = (
                    colors[0] in (UNREACHABLE, ACT_COLORS[Act.FOLD])
                    and len(colors) == 1
                )
                painter.setPen(QPen(QColor("#6d7685" if dim else "#ffffff")))
                painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, label)

        if self._highlight is not None:
            rect = self.cell_rect(self._highlight).adjusted(0.5, 0.5, -0.5, -0.5)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(HIGHLIGHT, 3))
            painter.drawRoundedRect(rect, 4, 4)

        painter.end()


class ChartLegend(QWidget):
    """The chart's actions, their colours and how often each is played.

    They stand ``columns`` to a row: fewer where the legend has little room."""

    def __init__(self, parent: QWidget | None = None, columns: int = 6) -> None:
        super().__init__(parent)
        self._columns = columns
        self._layout = QGridLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setHorizontalSpacing(14)
        self._layout.setVerticalSpacing(4)
        self._layout.setColumnStretch(columns, 1)  # Keeps them on the left.
        self.labels: list[QLabel] = []

    def set_chart(self, chart: Chart | None) -> None:
        while self._layout.count():
            item = self._layout.takeAt(0)
            widget = item.widget() if item is not None else None

            if widget is not None:
                widget.deleteLater()

        self.labels = []

        if chart is None:
            return

        for act in chart.acts:
            color = ACT_COLORS[act].name()
            share = chart.share(act) * 100
            label = QLabel(
                f'<span style="color:{color}; font-size:16px;">■</span> '
                f"{act_label(act, chart.situation)} {share:.1f}%"
            )
            label.setObjectName("chartLegend")
            self.labels.append(label)

        if chart.mixed:
            mixed = QLabel("◧ mixed")
            mixed.setToolTip(
                "Split cells are edge hands: both actions are right "
                "(a solver plays them part of the time)."
            )
            mixed.setObjectName("chartLegend")
            self.labels.append(mixed)

        for index, label in enumerate(self.labels):
            self._layout.addWidget(label, *divmod(index, self._columns))

    def texts(self) -> list[str]:
        return [label.text() for label in self.labels]
