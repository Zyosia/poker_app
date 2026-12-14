"""One replay: a replayer in a frame of the replayer ground (V2.1, V3.4.4).

Opened from the Tools, the session browser or a table. At a table the game
goes on while you replay: the replayer shows the game's hands so far, read
from memory (``live_session_record``), and opens on the last one.
"""

from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QVBoxLayout, QWidget

from backend.application.game_modes import MODE_LABELS
from backend.application.hand_records import SessionRecord

from .replayer_screen import ReplayerScreen

WINDOW_SIZE = (1100, 720)
MIN_WINDOW_SIZE = (760, 520)


def last_replayable_hand(session: SessionRecord) -> int | None:
    """The index of the last finished hand that can be replayed."""
    return next(
        (
            index
            for index in range(len(session.hands) - 1, -1, -1)
            if session.hands[index].finished and session.hands[index].replayable
        ),
        None,
    )


class ReplayerWindow(QWidget):
    """A replayer, titled after the hand it shows."""

    closed = Signal(object)
    """This window, closed."""

    def __init__(self, source: str = "", owner: object | None = None) -> None:
        """``source`` names where the hands come from (a table's name);
        ``owner`` is what reuses this window for its next replays (a table),
        None for a replay of its own."""
        super().__init__()
        self.setObjectName("guideWindow")  # The application's dark background.
        self.resize(*WINDOW_SIZE)
        self.setMinimumSize(*MIN_WINDOW_SIZE)
        self.source = source
        self.owner = owner

        self.replayer = ReplayerScreen()
        self.replayer.back_button.setText("Close")
        self.replayer.back_requested.connect(self.close)
        self.replayer.hand_shown.connect(self._update_title)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.replayer)
        self._update_title()

    def show_hand(self, session: SessionRecord, index: int) -> None:
        self.replayer.show_hand(session, index)

    def shows(self, session: SessionRecord, index: int) -> bool:
        """This window shows hand ``index`` of the session saved at the same
        place as ``session``."""
        shown = self.replayer.session

        return (
            self.owner is None
            and shown is not None
            and shown.path != Path()  # A table's game, read from memory.
            and shown.path == session.path
            and self.replayer.hand_index == index
        )

    def _update_title(self) -> None:
        """For example "Replay · Cash game · Hand #12"."""
        parts = ["Replay"]
        session, record = self.replayer.session, self.replayer.record

        if self.source:
            parts.append(self.source)
        elif session is not None:
            parts.append(MODE_LABELS[session.mode])

        if record is not None:
            parts.append(f"Hand {record.hand_id or f'#{record.number}'}")

        self.setWindowTitle(" · ".join(parts))

    def closeEvent(self, event: QCloseEvent) -> None:
        self.replayer.shut_down()
        self.closed.emit(self)
        super().closeEvent(event)
