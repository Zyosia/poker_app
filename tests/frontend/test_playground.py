"""The playground (V3.3): every table in one window, in frames that move and
resize within it."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from PySide6.QtCore import QPoint, QRect, QSize, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from backend.application.profile import ProfileStore
from frontend.ui.game_window import GameWindow
from frontend.ui.main_window import MainWindow
from frontend.ui.playground import (
    TITLE_BAR_HEIGHT,
    TableFrame,
    clamp_rect,
)
from tests.frontend.windows import (
    ProcessUntil,
    cash_setup,
    open_table,
    played_setup,
    start_test_game,
    tournament_screen,
)

PLAYGROUND = QRect(0, 0, 1600, 1000)


@pytest.fixture
def window(
    qapp: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[MainWindow]:
    window = MainWindow(save_sessions=False, profile=ProfileStore(tmp_path / "p.json"))
    monkeypatch.setattr(window, "_screen_area", lambda: PLAYGROUND)
    yield window
    window.close()


def frame(window: MainWindow, table: GameWindow) -> TableFrame:
    found = window.playground.frame_of(table)
    assert found is not None

    return found


def inside(window: MainWindow, table: GameWindow) -> bool:
    return window.playground.area.rect().contains(frame(window, table).geometry())


# --- Keeping a frame inside ---------------------------------------------------------


def test_a_rect_is_kept_inside_the_area() -> None:
    area = QRect(0, 0, 1000, 600)
    minimum = QSize(300, 200)

    assert clamp_rect(QRect(100, 100, 400, 300), area, minimum) == QRect(
        100, 100, 400, 300
    )
    assert clamp_rect(QRect(900, 500, 400, 300), area, minimum) == QRect(
        600, 300, 400, 300
    ), "moved back in"
    assert clamp_rect(QRect(-50, -80, 400, 300), area, minimum) == QRect(0, 0, 400, 300)
    assert clamp_rect(QRect(0, 0, 2000, 900), area, minimum) == area, "no larger"
    assert clamp_rect(QRect(10, 10, 50, 50), area, minimum).size() == minimum


def test_a_frame_larger_than_the_area_stays_at_its_top_left() -> None:
    rect = clamp_rect(QRect(40, 40, 900, 500), QRect(0, 0, 600, 400), QSize(820, 480))

    assert rect == QRect(0, 0, 820, 480)


# --- Opening a game ---------------------------------------------------------------


@pytest.mark.parametrize("mode", ["cash", "tournament", "spin"])
def test_a_mode_opens_its_setup_inside_the_playground(
    window: MainWindow, mode: str
) -> None:
    assert window.playground.isHidden(), "no table yet: no playground"

    table = open_table(window, mode)

    assert window.playground.isVisible()
    assert window.playground.size() == PLAYGROUND.size(), "over the screen"
    assert isinstance(table.parentWidget(), TableFrame)
    assert frame(window, table).parentWidget() is window.playground.area
    assert not table.isWindow(), "a part of the playground, not a window"
    assert table.isVisible()
    assert table.current_screen in (table.setup_screen, table.quick_screen)
    assert inside(window, table)


def test_the_title_bar_shows_the_tables_name(
    window: MainWindow, process_until: ProcessUntil
) -> None:
    table = open_table(window, "cash")
    bar = frame(window, table)

    assert bar.title == "Cash game — Table 1"

    start_test_game(table, process_until)

    assert bar.title.startswith("Your turn · ")
    assert bar.property("yourTurn") is True

    table.table_screen.action_panel.fold_button.click()

    assert not bar.title.startswith("Your turn")
    assert bar.property("yourTurn") is False


def test_new_tables_open_in_cascade_and_the_last_in_front(window: MainWindow) -> None:
    tables = [open_table(window, "cash") for _ in range(3)]

    assert [frame(window, t).pos() for t in tables] == [
        QPoint(0, 0),
        QPoint(32, 32),
        QPoint(64, 64),
    ]
    assert window.playground.active_table is tables[2]
    assert window.playground.frames[-1] is frame(window, tables[2])
    assert frame(window, tables[2]).property("active") is True
    assert frame(window, tables[0]).property("active") is False


# --- Moving and resizing ------------------------------------------------------------


def test_a_frame_moves_but_never_leaves_the_playground(window: MainWindow) -> None:
    table = open_table(window, "cash")
    table_frame = frame(window, table)

    table_frame.move_to(QPoint(200, 100))
    assert table_frame.pos() == QPoint(200, 100)

    table_frame.move_to(QPoint(5000, 5000))
    area = window.playground.area.rect()
    assert table_frame.geometry().bottomRight() == area.bottomRight()

    table_frame.move_to(QPoint(-300, -300))
    assert table_frame.pos() == QPoint(0, 0)


def test_dragging_the_title_bar_moves_the_frame(window: MainWindow) -> None:
    table = open_table(window, "cash")
    table_frame = frame(window, table)
    bar = table_frame.title_bar
    grab = QPoint(100, TITLE_BAR_HEIGHT // 2)

    QTest.mousePress(bar, Qt.MouseButton.LeftButton, pos=grab)
    QTest.mouseMove(bar, grab + QPoint(150, 80))
    QTest.mouseRelease(bar, Qt.MouseButton.LeftButton, pos=grab + QPoint(150, 80))

    assert table_frame.pos() == QPoint(150, 80)

    QTest.mousePress(bar, Qt.MouseButton.LeftButton, pos=grab)
    QTest.mouseMove(bar, grab + QPoint(-4000, -4000))
    QTest.mouseRelease(bar, Qt.MouseButton.LeftButton, pos=grab)

    assert table_frame.pos() == QPoint(0, 0), "stopped at the edge"


def test_a_frame_resizes_within_the_playground_and_its_minimum(
    window: MainWindow,
) -> None:
    table = open_table(window, "cash")
    table_frame = frame(window, table)
    table_frame.place(QRect(100, 100, 900, 600))

    table_frame.resize_to(QSize(1000, 700))
    assert table_frame.size() == QSize(1000, 700)

    table_frame.resize_to(QSize(9000, 9000))
    assert inside(window, table)
    assert table_frame.geometry().bottomRight() == (
        window.playground.area.rect().bottomRight()
    )

    table_frame.resize_to(QSize(10, 10))
    assert table_frame.size() == table_frame.minimum_frame_size
    assert table.height() >= table.minimumHeight()


def test_maximize_fills_the_playground_and_restores(window: MainWindow) -> None:
    table = open_table(window, "cash")
    table_frame = frame(window, table)
    table_frame.place(QRect(50, 60, 900, 600))

    table_frame.title_bar.maximize_button.click()
    assert table_frame.geometry() == window.playground.area.rect()

    table_frame.move_to(QPoint(30, 30))
    assert table_frame.pos() == QPoint(0, 0), "a full frame stays put"

    QTest.mouseDClick(table_frame.title_bar, Qt.MouseButton.LeftButton)
    assert table_frame.geometry() == QRect(50, 60, 900, 600)


def test_a_smaller_playground_pulls_the_tables_back_in(window: MainWindow) -> None:
    table = open_table(window, "cash")
    table_frame = frame(window, table)
    table_frame.place(QRect(600, 300, 900, 600))

    window.playground.resize(1200, 800)
    QApplication.processEvents()

    assert inside(window, table)
    assert table_frame.size() == QSize(900, 600)


# --- The table in front --------------------------------------------------------------


def test_clicking_a_table_brings_it_to_the_front(window: MainWindow) -> None:
    first, second = open_table(window, "cash"), open_table(window, "cash")
    assert window.playground.active_table is second

    QTest.mouseClick(cash_setup(first), Qt.MouseButton.LeftButton)

    assert window.playground.active_table is first
    assert window.playground.frames[-1] is frame(window, first)


def test_the_lobby_brings_a_table_forward_in_the_playground(
    window: MainWindow,
) -> None:
    first, _second = open_table(window, "cash"), open_table(window, "cash")

    window.main_menu.tables_panel.table_buttons[0].click()

    assert window.playground.active_table is first


# --- Closing ------------------------------------------------------------------------


def test_the_close_button_closes_the_table(window: MainWindow) -> None:
    first, second = open_table(window, "cash"), open_table(window, "cash")

    frame(window, second).title_bar.close_button.click()

    assert window.game_windows == [first]
    assert window.playground.frame_of(second) is None
    assert window.playground.active_table is first, "the next one comes in front"
    assert window.playground.isVisible()

    frame(window, first).title_bar.close_button.click()

    assert window.game_windows == []
    assert window.playground.isHidden(), "no table left"


def test_closing_the_playground_closes_every_table(window: MainWindow) -> None:
    open_table(window, "cash")
    open_table(window, "spin")

    assert window.playground.close()

    assert window.game_windows == []
    assert window.current_screen is window.main_menu, "the lobby stays"


def test_a_tournament_kept_keeps_the_playground_open(
    window: MainWindow, process_until: ProcessUntil
) -> None:
    table = open_table(window, "tournament")
    played_setup(table).start_button.click()
    process_until(lambda: table.table_screen.game is not None)
    tournament_screen(table).confirm_leave = lambda parent: False

    assert not window.playground.close()

    assert window.game_windows == [table]
    assert window.playground.isVisible()
    tournament_screen(table).confirm_leave = lambda parent: True


def test_a_reopened_playground_keeps_the_size_you_gave_it(window: MainWindow) -> None:
    open_table(window, "cash").close()
    window.playground.setGeometry(QRect(100, 100, 1300, 900))

    open_table(window, "cash")

    assert window.playground.geometry() == QRect(100, 100, 1300, 900)
