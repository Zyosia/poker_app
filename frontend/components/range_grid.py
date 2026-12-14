"""The 13 × 13 grid of starting hands, painted with the mouse.

V3.4.2: hands can be painted at a **weight** (a hand played part of the
time): its cell is filled in proportion, from the bottom, as in solver
tools. The grid can also show the result of a calculation as a **heat
map**: each hand of the range coloured by its equity, from red (it loses) to
green (it wins), its equity written under its name. Hovering a cell tells
its combinations, weight and, after a calculation, its equity.
"""

from collections.abc import Collection, Mapping

from PySide6.QtCore import QEvent, QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QHelpEvent,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QPen,
)
from PySide6.QtWidgets import QToolTip, QWidget

from backend.application.ranges import (
    HandRange,
    format_weight,
    grid_label,
    label_combos,
)

CELLS = 13
MIN_CELL = 26
SELECTED = {"pair": QColor("#d9a530"), "s": QColor("#2f8f5b"), "o": QColor("#3f6fb8")}
EMPTY = QColor("#232a36")
HEAT_STOPS = (
    (0.0, QColor("#b8433f")),
    (0.5, QColor("#c9a227")),
    (1.0, QColor("#2f9a5c")),
)
"""Equity 0 → red, 50% → amber, 100% → green."""


def cell_kind(label: str) -> str:
    return "pair" if len(label) == 2 else label[2]


def heat_color(equity: float) -> QColor:
    """The colour of an equity, between the stops of ``HEAT_STOPS``."""
    equity = min(1.0, max(0.0, equity))

    for (low, start), (high, end) in zip(HEAT_STOPS, HEAT_STOPS[1:], strict=False):
        if equity <= high:
            t = (equity - low) / (high - low)

            return QColor(
                round(start.red() + (end.red() - start.red()) * t),
                round(start.green() + (end.green() - start.green()) * t),
                round(start.blue() + (end.blue() - start.blue()) * t),
            )

    return HEAT_STOPS[-1][1]


class RangeGrid(QWidget):
    """Pairs on the diagonal, suited hands above it, offsuit below.

    A click selects a hand at the painting weight, or removes it when it
    already has that weight; dragging paints the same way over every cell
    the mouse goes over.
    """

    changed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumSize(CELLS * MIN_CELL, CELLS * MIN_CELL)
        self.setMouseTracking(False)
        self._weights: dict[str, float] = {}
        self._painting: bool | None = None
        """While dragging: True adds hands, False removes them."""
        self.paint_weight = 1.0
        """The weight given to the hands painted, from 0 to 1."""
        self._heat: dict[str, float] = {}
        """Equity of each hand after a calculation (the heat map)."""
        self._notes: dict[str, str] = {}
        """Extra lines of each hand's tooltip."""

    # --- The range -----------------------------------------------------------

    def labels(self) -> frozenset[str]:
        return frozenset(self._weights)

    def weights(self) -> dict[str, float]:
        return dict(self._weights)

    def hand_range(self) -> HandRange:
        return HandRange.from_weights(self._weights)

    def set_labels(self, labels: Collection[str]) -> None:
        """Show a range at full weight, without emitting ``changed``."""
        self._weights = dict.fromkeys(labels, 1.0)
        self.update()

    def set_range(self, hand_range: HandRange) -> None:
        """Show a range with its weights, without emitting ``changed``."""
        self._weights = dict(hand_range.weights)
        self.update()

    def weight(self, label: str) -> float:
        return self._weights.get(label, 0.0)

    def toggle(self, label: str) -> None:
        if self.weight(label) == self.paint_weight:
            del self._weights[label]
        else:
            self._weights[label] = self.paint_weight

        self.update()
        self.changed.emit()

    # --- Heat map ------------------------------------------------------------

    @property
    def heat(self) -> dict[str, float]:
        return dict(self._heat)

    @property
    def has_heat(self) -> bool:
        return bool(self._heat)

    def set_heat(
        self, heat: Mapping[str, float] | None, notes: Mapping[str, str] | None = None
    ) -> None:
        """Colour the hands by equity (None: back to the plain range)."""
        self._heat = dict(heat or {})
        self._notes = dict(notes or {})
        self.update()

    # --- Geometry ------------------------------------------------------------

    def _cell_size(self) -> float:
        return min(self.width(), self.height()) / CELLS

    def cell_rect(self, label: str) -> QRectF:
        size = self._cell_size()

        for row in range(CELLS):
            for column in range(CELLS):
                if grid_label(row, column) == label:
                    return QRectF(column * size, row * size, size, size)

        raise ValueError(f"No cell for {label}.")

    def label_at(self, point: QPointF) -> str | None:
        size = self._cell_size()
        row, column = int(point.y() // size), int(point.x() // size)

        if 0 <= row < CELLS and 0 <= column < CELLS:
            return grid_label(row, column)

        return None

    def tooltip(self, label: str) -> str:
        """What hovering a cell tells about its hand."""
        combos = len(label_combos(label))
        weight = self.weight(label)
        lines = [f"<b>{label}</b> · {combos} combos"]

        if weight == 0:
            lines.append("Not in the range")
        elif weight < 1:
            lines.append(
                f"Weight {format_weight(weight)}: {combos * weight:g} of "
                f"{combos} combos (played {weight:.0%} of the time)"
            )

        if label in self._heat:
            lines.append(f"Equity {self._heat[label]:.1%}")

        if label in self._notes:
            lines.append(self._notes[label])

        return "<br>".join(lines)

    # --- Mouse ---------------------------------------------------------------

    def event(self, event: QEvent) -> bool:
        if event.type() == QEvent.Type.ToolTip and isinstance(event, QHelpEvent):
            label = self.label_at(QPointF(event.pos()))

            if label is None:
                QToolTip.hideText()
            else:
                QToolTip.showText(event.globalPos(), self.tooltip(label), self)

            return True

        return super().event(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        label = self.label_at(event.position())

        if label is not None:
            self._painting = self.weight(label) != self.paint_weight
            self._paint(label)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        label = self.label_at(event.position())

        if label is not None and self._painting is not None:
            self._paint(label)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._painting = None

    def _paint(self, label: str) -> None:
        if self._painting:
            if self.weight(label) == self.paint_weight:
                return

            self._weights[label] = self.paint_weight
        else:
            if label not in self._weights:
                return

            del self._weights[label]

        self.update()
        self.changed.emit()

    # --- Painting ------------------------------------------------------------

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        size = self._cell_size()
        heat = self._heat
        font = QFont(self.font())
        font.setPixelSize(max(9, int(size * (0.3 if heat else 0.36))))
        font.setBold(True)
        small = QFont(font)
        small.setBold(False)
        small.setPixelSize(max(8, int(size * 0.26)))

        for row in range(CELLS):
            for column in range(CELLS):
                label = grid_label(row, column)
                rect = QRectF(column * size, row * size, size, size).adjusted(
                    1, 1, -1, -1
                )
                weight = self._weights.get(label, 0.0)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(EMPTY)
                painter.drawRoundedRect(rect, 3, 3)

                if label in heat:
                    color = heat_color(heat[label])
                else:
                    color = SELECTED[cell_kind(label)]

                if weight > 0:
                    filled = QRectF(rect)

                    if label not in heat:  # The heat map fills whole cells.
                        filled.setTop(rect.bottom() - rect.height() * weight)

                    painter.setBrush(color)
                    painter.drawRoundedRect(filled, 3, 3)

                painter.setPen(QPen(QColor("#ffffff" if weight else "#7d8796")))

                if label in heat and weight > 0:
                    top = QRectF(rect.x(), rect.y(), rect.width(), rect.height() * 0.58)
                    bottom = QRectF(
                        rect.x(),
                        rect.y() + rect.height() * 0.5,
                        rect.width(),
                        rect.height() * 0.48,
                    )
                    painter.setFont(font)
                    painter.drawText(top, Qt.AlignmentFlag.AlignCenter, label)
                    painter.setFont(small)
                    painter.drawText(
                        bottom, Qt.AlignmentFlag.AlignCenter, f"{heat[label]:.0%}"
                    )
                else:
                    painter.setFont(font)
                    painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, label)

        painter.end()
