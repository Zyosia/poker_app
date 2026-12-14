"""Fixtures for the PySide6 interface tests, run without a display."""

import gc
import os
import sys
from collections.abc import Callable, Iterator
from types import TracebackType

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QCoreApplication, QEvent  # noqa: E402
from PySide6.QtWidgets import QApplication, QWidget  # noqa: E402

from frontend.keybindings import KEYMAP  # noqa: E402
from frontend.ui import tournament_screen  # noqa: E402
from frontend.ui.arena_progress_screen import ArenaProgressScreen  # noqa: E402
from frontend.ui.arena_watch_screen import ArenaWatchScreen  # noqa: E402
from frontend.ui.equity_screen import EquityScreen  # noqa: E402
from frontend.ui.game_screen import GameScreen  # noqa: E402
from frontend.ui.game_window import GameWindow  # noqa: E402
from frontend.ui.guide_window import close_guide  # noqa: E402
from frontend.ui.replayer_screen import ReplayerScreen  # noqa: E402

MAX_EVENT_LOOP_TURNS = 5000


@pytest.fixture(scope="session")
def qapp() -> QApplication:
    """Return the application instance shared by every UI test."""
    existing = QApplication.instance()

    if isinstance(existing, QApplication):
        return existing

    return QApplication([])


def tear_down(widget: QWidget) -> None:
    """Stop a screen's timers and background work before it is destroyed."""
    if isinstance(
        widget, GameScreen | ArenaWatchScreen | ReplayerScreen | EquityScreen
    ):
        widget.stop()
    elif isinstance(widget, GameWindow):
        widget.table_screen.stop()  # Closing it then asks nothing.
    elif isinstance(widget, ArenaProgressScreen):
        widget.cancel()
        widget.wait()


def destroy_top_level_widgets() -> None:
    """Destroy every window a test left behind, while the application exists.

    Screens created without a parent are often kept alive by reference
    cycles (slots that capture ``self``), so Python would only free them at
    interpreter exit, in no particular order with the ``QApplication``: a
    segmentation fault. Here each one is stopped, closed and deleted by Qt,
    and the pending deletions are processed at once.
    """
    for widget in QApplication.topLevelWidgets():
        if widget.parentWidget() is None:  # Not a combo box's own popup.
            tear_down(widget)
            widget.close()
            widget.deleteLater()

    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    QCoreApplication.processEvents()
    gc.collect()


@pytest.fixture(autouse=True)
def never_ask_to_leave(monkeypatch: pytest.MonkeyPatch) -> None:
    """Leaving a running tournament (closing its window) never waits for a
    click on a message box; the tests about that question set their own."""
    monkeypatch.setattr(tournament_screen, "confirm_leave", lambda parent: True)


@pytest.fixture(autouse=True)
def clean_up_widgets(qapp: QApplication) -> Iterator[None]:
    """After each UI test: no window, timer or pending deletion survives."""
    yield
    close_guide()  # The guide is one window kept by its module.
    destroy_top_level_widgets()
    KEYMAP.set_keys({})  # One keymap for the application: the defaults again.


@pytest.fixture(autouse=True)
def no_error_in_a_slot(
    clean_up_widgets: None, monkeypatch: pytest.MonkeyPatch
) -> Iterator[None]:
    """PySide6 only prints an exception raised in a slot or an event handler:
    the test would pass. Here it fails."""
    errors: list[BaseException] = []

    def record(
        kind: type[BaseException], error: BaseException, trace: TracebackType | None
    ) -> None:
        errors.append(error)
        sys.__excepthook__(kind, error, trace)

    monkeypatch.setattr(sys, "excepthook", record)
    yield
    assert not errors, f"raised in a slot: {errors!r}"


@pytest.fixture
def process_until(qapp: QApplication) -> Callable[[Callable[[], bool]], None]:
    """Return a helper running the Qt event loop until a condition holds."""

    def run(condition: Callable[[], bool]) -> None:
        for _ in range(MAX_EVENT_LOOP_TURNS):
            if condition():
                return

            qapp.processEvents()

        raise AssertionError("The expected condition was never reached.")

    return run
