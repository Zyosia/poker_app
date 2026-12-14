"""The playground: one window where every table is played (V3.3).

Each Cash Game, Tournament or Spin & Go opens in a frame of its own inside
the playground, as in the rooms online: its setup screen first, then its
table. A frame is moved by its title bar and resized by its corner, always
within the playground; double-clicking the title bar fills the playground
with it (and back). Clicking a table brings it to the front.

The playground only arranges the frames; the lobby (``MainWindow``) owns
the games, and decides which table comes to the front and when.

V3.4.4: the replayer ground (``ReplayerGround``) is a playground of its own
for the replays, never mixed with the tables: ``noun`` names what its
frames hold in their tooltips, ``empty_hint`` what it shows without any.
"""

from collections.abc import Callable

from PySide6.QtCore import QEvent, QObject, QPoint, QRect, QSize, Qt, Signal
from PySide6.QtGui import (
    QCloseEvent,
    QColor,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QResizeEvent,
    QShortcut,
)
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from frontend import theme
from frontend.keybindings import KEYMAP

TITLE_BAR_HEIGHT = 30
"""The frame's title bar, part of the frame's size."""
FRAME_BORDER = 2
GRIP_SIZE = 16
"""The corner that resizes a frame."""
PLAYGROUND_TITLE = "Poker — Tables"
EMPTY_HINT = "Open a Cash Game, a Tournament or a Spin & Go from the lobby."


def clamp_rect(rect: QRect, area: QRect, minimum: QSize) -> QRect:
    """``rect`` kept inside ``area``: no larger than it (but never below
    ``minimum``), and moved back in where it sticks out. A frame larger than
    the playground (its minimum size) stays at its top left corner."""
    width = max(minimum.width(), min(rect.width(), area.width()))
    height = max(minimum.height(), min(rect.height(), area.height()))
    x = max(area.left(), min(rect.x(), area.right() + 1 - width))
    y = max(area.top(), min(rect.y(), area.bottom() + 1 - height))

    return QRect(x, y, width, height)


class TitleBar(QWidget):
    """The top of a frame: the table's name, Maximize and Close; dragging it
    moves the frame."""

    def __init__(self, frame: "TableFrame") -> None:
        super().__init__(frame)
        self.frame = frame
        self.setObjectName("playgroundTitleBar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setFixedHeight(TITLE_BAR_HEIGHT)
        self.setCursor(Qt.CursorShape.SizeAllCursor)
        self._drag_offset: QPoint | None = None

        self.title_label = QLabel()
        self.title_label.setObjectName("playgroundTitle")
        self.maximize_button = QPushButton("▢")
        self.maximize_button.setObjectName("playgroundButton")
        self.maximize_button.setToolTip("Fill the window (double-click the bar)")
        self.close_button = QPushButton("✕")
        self.close_button.setObjectName("playgroundClose")
        self.close_button.setToolTip(f"Close this {frame.playground.noun}")

        for button in (self.maximize_button, self.close_button):
            button.setFixedSize(TITLE_BAR_HEIGHT - 6, TITLE_BAR_HEIGHT - 6)
            button.setCursor(Qt.CursorShape.ArrowCursor)
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 0, 3, 0)
        layout.setSpacing(4)
        layout.addWidget(self.title_label, stretch=1)
        layout.addWidget(self.maximize_button)
        layout.addWidget(self.close_button)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            # Where the frame was grabbed, in the frame.
            self._drag_offset = self.mapTo(self.frame, event.position().toPoint())
            event.accept()
            return

        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag_offset is None:
            super().mouseMoveEvent(event)
            return

        parent = self.frame.parentWidget()

        if parent is not None:
            # Where the pointer is in the playground, less where it grabbed:
            # the frame's new top left corner.
            at = self.mapTo(parent, event.position().toPoint()) - self._drag_offset
            self.frame.move_to(at)

        event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag_offset = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.frame.toggle_maximized()
            event.accept()
            return

        super().mouseDoubleClickEvent(event)


class SizeGrip(QWidget):
    """The bottom right corner of a frame: dragging it resizes the frame."""

    def __init__(self, frame: "TableFrame") -> None:
        super().__init__(frame)
        self.frame = frame
        self.setFixedSize(GRIP_SIZE, GRIP_SIZE)
        self.setCursor(Qt.CursorShape.SizeFDiagCursor)
        self.setToolTip(f"Drag to resize the {frame.playground.noun}")
        self._start: tuple[QPoint, QSize] | None = None

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._start = (event.globalPosition().toPoint(), self.frame.size())
            event.accept()
            return

        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._start is None:
            super().mouseMoveEvent(event)
            return

        origin, size = self._start
        delta = event.globalPosition().toPoint() - origin
        self.frame.resize_to(QSize(size.width() + delta.x(), size.height() + delta.y()))
        event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._start = None
        super().mouseReleaseEvent(event)

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        color = QColor(theme.MUTED_TEXT)
        color.setAlpha(160)
        painter.setPen(color)
        size = GRIP_SIZE - 3

        for offset in (4, 8, 12):
            painter.drawLine(size, size - offset, size - offset, size)


class TableFrame(QFrame):
    """One table in the playground: a title bar above its window."""

    def __init__(self, window: QWidget, playground: "PlaygroundWindow") -> None:
        super().__init__(playground.area)
        self.window_widget = window
        self.playground: PlaygroundWindow = playground
        self.setObjectName("playgroundFrame")
        self._normal_geometry: QRect | None = None
        """Where the frame was before it filled the playground."""

        self.title_bar = TitleBar(self)
        # A top-level widget no more: the window becomes part of the frame.
        window.setParent(self)
        window.setWindowFlags(Qt.WindowType.Widget)
        window.setMinimumSize(
            window.minimumWidth(),
            max(0, window.minimumHeight() - TITLE_BAR_HEIGHT),
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(
            FRAME_BORDER, FRAME_BORDER, FRAME_BORDER, FRAME_BORDER
        )
        layout.setSpacing(0)
        layout.addWidget(self.title_bar)
        layout.addWidget(window, stretch=1)

        self.grip = SizeGrip(self)
        self.title_bar.maximize_button.clicked.connect(self.toggle_maximized)
        self.title_bar.close_button.clicked.connect(window.close)
        window.installEventFilter(self)
        self._show_title()

    # --- What it shows ----------------------------------------------------------

    @property
    def title(self) -> str:
        return self.title_bar.title_label.text()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if (
            watched is self.window_widget
            and event.type() == QEvent.Type.WindowTitleChange
        ):
            self._show_title()

        return super().eventFilter(watched, event)

    def _show_title(self) -> None:
        self.title_bar.title_label.setText(self.window_widget.windowTitle())

    def set_flag(self, name: str, on: bool) -> None:
        """A style property ("active", "yourTurn"), restyled at once."""
        if self.property(name) == on:
            return

        self.setProperty(name, on)

        for widget in (self, self.title_bar, self.title_bar.title_label):
            widget.setProperty(name, on)
            widget.style().unpolish(widget)
            widget.style().polish(widget)

    @property
    def minimum_frame_size(self) -> QSize:
        inner = self.window_widget.minimumSize()

        return QSize(
            inner.width() + 2 * FRAME_BORDER,
            inner.height() + TITLE_BAR_HEIGHT + 2 * FRAME_BORDER,
        )

    # --- Where it is --------------------------------------------------------------

    @property
    def is_maximized(self) -> bool:
        return self._normal_geometry is not None

    def place(self, rect: QRect) -> None:
        """Put the frame at ``rect``, kept within the playground."""
        self._normal_geometry = None
        self._set_geometry(rect)

    def move_to(self, point: QPoint) -> None:
        if self.is_maximized:
            return

        self._set_geometry(QRect(point, self.size()))

    def resize_to(self, size: QSize) -> None:
        if self.is_maximized:
            return

        self._set_geometry(QRect(self.pos(), size))

    def toggle_maximized(self) -> None:
        if self._normal_geometry is not None:
            normal, self._normal_geometry = self._normal_geometry, None
            self._set_geometry(normal)
        else:
            self._normal_geometry = self.geometry()
            self._set_geometry(self.playground.area.rect())

        self.title_bar.maximize_button.setText("❐" if self.is_maximized else "▢")

    def fit(self) -> None:
        """Back within the playground, after the playground was resized."""
        if self.is_maximized:
            self._set_geometry(self.playground.area.rect())
        else:
            self._set_geometry(self.geometry())

    def _set_geometry(self, rect: QRect) -> None:
        self.setGeometry(
            clamp_rect(rect, self.playground.area.rect(), self.minimum_frame_size)
        )

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self.grip.move(
            self.width() - GRIP_SIZE - FRAME_BORDER,
            self.height() - GRIP_SIZE - FRAME_BORDER,
        )
        self.grip.raise_()


class PlaygroundArea(QWidget):
    """Where the frames are: they never leave it."""

    resized = Signal()

    def __init__(self, empty_hint: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("playgroundArea")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.empty_hint = empty_hint

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self.resized.emit()

    def paintEvent(self, event: QPaintEvent) -> None:
        super().paintEvent(event)

        if self.findChildren(
            TableFrame, options=Qt.FindChildOption.FindDirectChildrenOnly
        ):
            return

        painter = QPainter(self)
        painter.setPen(theme.MUTED_TEXT)
        painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self.empty_hint)


class PlaygroundWindow(QMainWindow):
    """The window holding every table."""

    active_table_changed = Signal(object)
    """The window of the table now in front (None: no table)."""

    def __init__(
        self,
        parent: QWidget | None = None,
        title: str = PLAYGROUND_TITLE,
        empty_hint: str = EMPTY_HINT,
        noun: str = "table",
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumSize(640, 420)
        self.noun = noun
        """What a frame holds, in its tooltips ("table", "replay")."""
        self.area = PlaygroundArea(empty_hint)
        self.setCentralWidget(self.area)
        self.area.resized.connect(self._fit_frames)
        self.frames: list[TableFrame] = []
        """Back to front: the last one is in front."""
        self._active: TableFrame | None = None
        self.placed = False
        """Sized to the screen once, at its first opening."""
        self.close_tables: Callable[[], bool] | None = None
        """Closing the playground closes its tables; False keeps it open."""
        self.tile_shortcut: QShortcut | None = None

        app = QApplication.instance()

        if app is not None:
            app.installEventFilter(self)

    def set_tile_shortcut(self, slot: Callable[[], None]) -> None:
        """One shortcut for the whole playground (one per table would clash),
        on the user's keys."""
        self.tile_shortcut = KEYMAP.shortcut(self, "tile", slot)

    # --- The frames ------------------------------------------------------------------

    def add_table(self, window: QWidget, rect: QRect) -> TableFrame:
        """Put ``window`` in a new frame at ``rect``, in front."""
        frame = TableFrame(window, self)
        self.frames.append(frame)
        frame.place(rect)
        frame.show()
        window.show()
        self.activate(window)
        self.area.update()

        return frame

    def remove_table(self, window: QWidget) -> None:
        """Forget the frame of a closed window."""
        frame = self.frame_of(window)

        if frame is None:
            return

        self.frames.remove(frame)
        frame.hide()
        frame.deleteLater()

        if self._active is frame:
            self._active = None
            front = self.frames[-1] if self.frames else None
            self._set_active(front)

        self.area.update()

    def frame_of(self, window: QWidget) -> TableFrame | None:
        return next((f for f in self.frames if f.window_widget is window), None)

    @property
    def active_table(self) -> QWidget | None:
        """The window of the table in front, the one played last."""
        return self._active.window_widget if self._active is not None else None

    def activate(self, window: QWidget) -> None:
        """Bring a table to the front of the playground: the one played."""
        frame = self.raise_table(window)

        if frame is not None:
            self._set_active(frame)

    def raise_table(self, window: QWidget) -> TableFrame | None:
        """Put a table above the others, without making it the one played."""
        frame = self.frame_of(window)

        if frame is not None:
            self.frames.remove(frame)
            self.frames.append(frame)
            frame.raise_()

        return frame

    def _set_active(self, frame: TableFrame | None) -> None:
        if frame is self._active:
            return

        if self._active is not None:
            self._active.set_flag("active", False)

        self._active = frame

        if frame is not None:
            frame.set_flag("active", True)
            frame.window_widget.setFocus()

        self.active_table_changed.emit(self.active_table)

    def set_your_turn(self, window: QWidget, waiting: bool) -> None:
        frame = self.frame_of(window)

        if frame is not None:
            frame.set_flag("yourTurn", waiting)

    def _fit_frames(self) -> None:
        for frame in self.frames:
            frame.fit()

    # --- The window ------------------------------------------------------------------

    def open(self, available: QRect) -> None:
        """Show the playground; the first time, over the screen's ``available``
        area."""
        if not self.placed:
            self.placed = True
            self.setGeometry(available)

        if self.isMinimized():
            self.showNormal()

        self.show()
        self.raise_()
        self.activateWindow()
        # The tables are placed at once, in the playground's real size.
        layout = self.layout()

        if layout is not None:
            layout.activate()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """A click anywhere on a table brings it to the front."""
        if event.type() == QEvent.Type.MouseButtonPress and isinstance(
            watched, QWidget
        ):
            widget: QWidget | None = watched

            while widget is not None and not isinstance(widget, TableFrame):
                widget = widget.parentWidget()

            if (
                isinstance(widget, TableFrame)
                and widget.playground is self
                and widget is not self._active
            ):
                self.activate(widget.window_widget)

        return super().eventFilter(watched, event)

    def dispose(self) -> None:
        """The application quits: no more watching its clicks."""
        app = QApplication.instance()

        if app is not None:
            app.removeEventFilter(self)

        self.close_tables = None
        self.close()
        self.deleteLater()

    def closeEvent(self, event: QCloseEvent) -> None:
        if self.close_tables is not None and not self.close_tables():
            event.ignore()
            return

        super().closeEvent(event)
