"""The replayer ground (V3.4.4): one window where every replay is shown.

Like the playground of the tables, but for the replays alone: a replay
never sits among the tables you play. Each hand replayed from the Tools,
the session browser or a table opens in a frame of its own, so several
hands are studied side by side; a hand already open comes to the front
instead of opening twice, and a table reuses its own frame for its next
replays. The frames move, resize, fill the window and tile (Ctrl+T) as the
tables do; the replay in front has the keyboard.
"""

import math

from PySide6.QtCore import QRect, QSize, Qt, Signal
from PySide6.QtWidgets import QDialog, QWidget

from backend.application.hand_records import SessionRecord
from frontend.keybindings import KEYMAP

from .playground import FRAME_BORDER, TITLE_BAR_HEIGHT, PlaygroundWindow
from .replayer_window import MIN_WINDOW_SIZE, WINDOW_SIZE, ReplayerWindow

GROUND_TITLE = "Poker — Replayer"
GROUND_EMPTY_HINT = "Replay a hand from the Tools, the session browser or a table."
CASCADE_STEP = 32
MIN_FRAME = QSize(
    MIN_WINDOW_SIZE[0] + 2 * FRAME_BORDER,
    MIN_WINDOW_SIZE[1] + TITLE_BAR_HEIGHT + 2 * FRAME_BORDER,
)


def grid_rects(count: int, area: QRect, minimum: QSize = MIN_FRAME) -> list[QRect]:
    """Where to put ``count`` replays side by side: the grid whose cells
    show the largest replays, among those where every cell holds a replay at
    its ``minimum`` size if any does (else they overlap at that size)."""
    if count <= 0:
        return []

    shape = WINDOW_SIZE[0] / WINDOW_SIZE[1]
    best: tuple[bool, float, int] | None = None

    for columns in range(1, count + 1):
        rows = math.ceil(count / columns)
        width, height = area.width() / columns, area.height() / rows
        fits = width >= minimum.width() and height >= minimum.height()
        scale = min(width / shape, height)  # The height of a replay that fits.

        if best is None or (fits, scale) > best[:2]:
            best = (fits, scale, columns)

    assert best is not None
    columns = best[2]
    rows = math.ceil(count / columns)
    width = max(minimum.width(), area.width() // columns)
    height = max(minimum.height(), area.height() // rows)
    step_x = _step(width, columns, area.width())
    step_y = _step(height, rows, area.height())

    return [
        QRect(
            area.left() + index % columns * step_x,
            area.top() + index // columns * step_y,
            width,
            height,
        )
        for index in range(count)
    ]


def _step(size: int, count: int, room: int) -> int:
    if count <= 1 or count * size <= room:
        return size

    return max(0, (room - size) // (count - 1))


class ReplayerGround(PlaygroundWindow):
    """Every replay, each in its own frame."""

    settings_requested = Signal()
    stats_mode_changed = Signal(bool)
    """The Stats mode turned on or off in one replay (every replay follows)."""
    show_in_big_blinds_changed = Signal(bool)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(
            parent, title=GROUND_TITLE, empty_hint=GROUND_EMPTY_HINT, noun="replay"
        )
        self.replays: list[ReplayerWindow] = []
        """The replays open, in the order they were opened."""
        self.show_in_big_blinds = False
        self.stats_mode = False
        self.equity_evaluations: int | None = None
        self.close_tables = self.close_all
        self.set_tile_shortcut(self.tile)
        self.settings_shortcut = KEYMAP.shortcut(
            self, "settings", self.settings_requested.emit
        )

    def open_replay(
        self,
        session: SessionRecord,
        index: int,
        available: QRect,
        source: str = "",
        owner: object | None = None,
    ) -> ReplayerWindow:
        """Show hand ``index`` of ``session`` in front: in the frame of
        ``owner`` or the frame already showing that hand, else a new one.
        ``available`` is the screen's area, for the ground's first opening."""
        window = next(
            (
                replay
                for replay in self.replays
                if (owner is not None and replay.owner is owner)
                or (owner is None and replay.shows(session, index))
            ),
            None,
        )
        self.open(available)

        if window is None:
            window = self._new_replay(source, owner)
            window.show_hand(session, index)
        elif owner is not None:
            window.show_hand(session, index)  # The table's hands so far.

        self.activate(window)

        return window

    def _new_replay(self, source: str, owner: object | None) -> ReplayerWindow:
        window = ReplayerWindow(source, owner)
        window.setFocusProxy(window.replayer)  # The keys go to the replayer.
        replayer = window.replayer
        replayer.set_show_in_big_blinds(self.show_in_big_blinds)
        replayer.set_stats_mode(self.stats_mode)

        if self.equity_evaluations is not None:
            replayer.set_equity_evaluations(self.equity_evaluations)

        replayer.stats_mode_changed.connect(self.stats_mode_changed)
        replayer.show_in_big_blinds_changed.connect(self.show_in_big_blinds_changed)
        window.closed.connect(self._on_replay_closed)
        self.replays.append(window)

        area = self.area.rect()
        offset = CASCADE_STEP * ((len(self.replays) - 1) % 8)
        self.add_table(
            window,
            QRect(
                offset,
                offset,
                min(WINDOW_SIZE[0], area.width()),
                min(WINDOW_SIZE[1] + TITLE_BAR_HEIGHT, area.height()),
            ),
        )

        return window

    def apply(
        self, show_in_big_blinds: bool, stats_mode: bool, equity_evaluations: int
    ) -> None:
        """Show every replay as the settings say (and the ones opened later)."""
        self.show_in_big_blinds = show_in_big_blinds
        self.stats_mode = stats_mode
        self.equity_evaluations = equity_evaluations

        for window in self.replays:
            replayer = window.replayer

            if replayer.show_in_big_blinds != show_in_big_blinds:
                replayer.set_show_in_big_blinds(show_in_big_blinds)

            if replayer.stats_mode != stats_mode:
                replayer.set_stats_mode(stats_mode)

            if replayer.equity_evaluations != equity_evaluations:
                replayer.set_equity_evaluations(equity_evaluations)

    def tile(self) -> None:
        """Arrange the replays side by side."""
        if not self.replays:
            return

        rects = grid_rects(len(self.replays), self.area.rect())
        active = self.active_table

        for window, rect in zip(self.replays, rects, strict=True):
            frame = self.raise_table(window)

            if frame is not None:
                frame.place(rect)

        if active is not None:
            self.activate(active)

    def _on_replay_closed(self, window: ReplayerWindow) -> None:
        if window in self.replays:
            self.replays.remove(window)

        self.remove_table(window)
        dialogs = self.findChildren(
            QDialog, options=Qt.FindChildOption.FindDirectChildrenOnly
        )

        if not self.replays and not any(d.isVisible() for d in dialogs):
            self.hide()  # Kept while its settings are open over it.

    def close_all(self) -> bool:
        """Close every replay (closing the ground does)."""
        for window in list(self.replays):
            window.close()

        return True

    def dispose(self) -> None:
        """The application quits: every replay stops first."""
        self.close_all()
        super().dispose()
