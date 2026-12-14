"""The V1.1 tools: replayer, My stats and sessions (equity: test_equity_screen)."""

import json
from pathlib import Path

import pytest
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from backend.application.game_modes import GameMode
from backend.application.hand_records import load_session_record
from backend.simulation.my_stats import compute_my_stats
from frontend.ui.main_window import MainWindow
from frontend.ui.replayer_screen import ReplayerScreen
from tests.frontend.windows import cash_setup, open_table
from tests.hand_history_text import POKERSTARS_FILE
from tests.session_files import (
    HUMAN,
    cash_session,
    downgrade_to_version_3,
    tournament_session,
)


@pytest.fixture
def sessions(tmp_path: Path) -> Path:
    """A folder with a cash game, a tournament and a Spin & Go."""
    folder = tmp_path / "sessions"
    folder.mkdir()
    cash_session(folder / "pk_sess_20261110_100000.dat", hands=8)
    tournament_session(folder / "pk_sess_20261111_100000.dat", seed=3)
    tournament_session(folder / "pk_sess_20261112_100000.dat", spin=True)

    return folder


def open_window(qapp: QApplication, folder: Path) -> MainWindow:
    window = MainWindow(save_sessions=False, session_dir=folder)
    window.main_menu.card("tools").click()
    assert window.current_screen is window.tools_screen

    return window


# --- Tools screen ----------------------------------------------------------------


def test_the_tools_screen_offers_four_tools(qapp: QApplication, tmp_path: Path) -> None:
    window = open_window(qapp, tmp_path)

    assert [card.mode.key for card in window.tools_screen.cards] == [
        "replayer",
        "equity",
        "my_stats",
        "sessions",
    ]
    assert all(card.isEnabled() for card in window.tools_screen.cards)

    window.tools_screen.back_button.click()
    assert window.current_screen is window.main_menu


def test_the_replayer_needs_a_saved_hand(qapp: QApplication, tmp_path: Path) -> None:
    window = open_window(qapp, tmp_path)

    window.tools_screen.card("replayer").click()

    assert window.current_screen is window.tools_screen
    assert "No saved hand yet" in window.tools_screen.message_label.text()


def test_the_replayer_opens_the_last_hand_of_the_latest_session(
    qapp: QApplication, sessions: Path
) -> None:
    window = open_window(qapp, sessions)

    window.tools_screen.card("replayer").click()

    ground = window.replayer_ground
    assert ground.isVisible() and len(ground.replays) == 1
    replayer = ground.replays[0].replayer
    assert window.current_screen is window.tools_screen, "the lobby stays"
    assert replayer.session is not None
    assert replayer.session.mode == GameMode.SPIN, "the latest session"
    assert replayer.hand_index == len(replayer.session.hands) - 1
    assert replayer.step == 0

    replayer.back_button.click()
    assert not ground.replays and not ground.isVisible()


# --- Replayer ----------------------------------------------------------------------


def replayer_on(folder: Path, hand: int = 0) -> ReplayerScreen:
    session = load_session_record(next(folder.glob("pk_sess_20261110_*.dat")))
    replayer = ReplayerScreen()
    replayer.resize(1200, 760)
    replayer.show_hand(session, hand)

    return replayer


def test_the_replayer_steps_through_a_hand(qapp: QApplication, sessions: Path) -> None:
    replayer = replayer_on(sessions)
    replay = replayer.replay
    assert replay is not None and replayer.hand is not None
    record = replay.record
    first_lines = replayer.history_view.text().splitlines()

    assert first_lines[0].startswith(f"── Hand #{record.number}")
    assert f"Dealt to {HUMAN}" in first_lines[1]
    assert not replayer.previous_button.isEnabled()
    assert replayer.step_label.text() == f"Step 0 / {replay.step_count}"
    seats = {s.name: s for s in replayer.table_widget.state.seats}
    assert seats[HUMAN].cards_face_up, "your own cards"

    replayer.next_button.click()
    assert replayer.step == 1
    assert len(replayer.history_view.text().splitlines()) > len(first_lines)

    replayer.last_button.click()
    assert replayer.hand.finished
    assert not replayer.next_button.isEnabled()
    assert "wins" in replayer.history_view.text().splitlines()[-1]

    replayer.first_button.click()
    assert replayer.step == 0
    assert replayer.history_view.text().splitlines() == first_lines


def test_show_all_cards_turns_every_hand_face_up(
    qapp: QApplication, sessions: Path
) -> None:
    replayer = replayer_on(sessions)
    hidden = [s.cards_face_up for s in replayer.table_widget.state.seats]

    replayer.show_all_check.setChecked(True)

    shown = [s.cards_face_up for s in replayer.table_widget.state.seats]
    assert all(shown)
    assert not all(hidden), "the others' cards were face down"


def test_the_replayer_moves_between_hands(qapp: QApplication, sessions: Path) -> None:
    replayer = replayer_on(sessions, hand=0)
    session = replayer.session
    assert session is not None
    assert not replayer.previous_hand_button.isEnabled()

    replayer.next_hand_button.click()

    assert replayer.hand_index == 1
    assert replayer.replay is not None
    assert replayer.replay.record is session.hands[1]

    replayer.show_hand(session, len(session.hands) - 1)
    assert not replayer.next_hand_button.isEnabled()


def test_play_runs_the_hand_to_the_end(qapp: QApplication, sessions: Path) -> None:
    replayer = replayer_on(sessions)
    replayer.speed_combo.setCurrentIndex(replayer.speed_combo.findData("Turbo"))

    replayer.play_button.click()
    assert replayer.is_playing

    for _ in range(400):
        if not replayer.is_playing:
            break

        QTest.qWait(20)

    assert replayer.at_end and not replayer.is_playing
    assert replayer.play_button.text() == "Play"


def test_a_hand_saved_before_v1_1_shows_its_history_as_text(
    qapp: QApplication, tmp_path: Path
) -> None:
    path = cash_session(tmp_path / "old.dat", hands=3)
    downgrade_to_version_3(path)
    session = load_session_record(path)
    replayer = ReplayerScreen()

    replayer.show_hand(session, 1)

    assert replayer.replay is None
    assert replayer.view_stack.currentWidget() is replayer.message_label
    assert "saved before V1.1" in replayer.message_label.text()
    history = replayer.history_view.text()
    assert "posts small blind" in history and " wins " in history
    assert not replayer.play_button.isEnabled()
    assert not replayer.next_button.isEnabled()
    assert replayer.next_hand_button.isEnabled()


def test_the_replayer_follows_the_show_in_bb_setting(
    qapp: QApplication, sessions: Path
) -> None:
    window = open_window(qapp, sessions)
    window.tools_screen.card("replayer").click()
    replayer = window.replayer_ground.replays[-1].replayer

    table = open_table(window, "cash")

    replayer.big_blinds_check.setChecked(True)

    assert table.table_screen.show_in_big_blinds
    assert window.profile.settings.show_in_big_blinds
    assert replayer.table_widget.pot_label.text().endswith("BB")


# --- Session browser ---------------------------------------------------------------


def test_the_browser_lists_the_sessions_most_recent_first(
    qapp: QApplication, sessions: Path
) -> None:
    window = open_window(qapp, sessions)
    window.tools_screen.card("sessions").click()
    browser = window.session_browser_screen

    assert window.current_screen is browser
    assert [s.mode for s in browser.visible_sessions] == [
        GameMode.SPIN,
        GameMode.TOURNAMENT,
        GameMode.CASH,
    ]
    assert browser.sessions_table.rowCount() == 3
    assert browser.session is browser.visible_sessions[0]
    assert browser.notice_label.text() == ""


def test_the_browser_filters_by_mode_and_shows_a_session(
    qapp: QApplication, sessions: Path
) -> None:
    window = open_window(qapp, sessions)
    window.tools_screen.card("sessions").click()
    browser = window.session_browser_screen

    browser.filter_combo.setCurrentIndex(browser.filter_combo.findData(GameMode.CASH))

    assert len(browser.visible_sessions) == 1
    session = browser.session
    assert session is not None and session.mode == GameMode.CASH
    assert browser.hands_table.rowCount() == 8
    assert browser.chart.points[-1] == (8, (session.net_chips,))
    assert f"{HUMAN} against" in browser.summary_label.text()


def test_the_browser_opens_the_replayer_on_the_chosen_hand(
    qapp: QApplication, sessions: Path
) -> None:
    window = open_window(qapp, sessions)
    window.tools_screen.card("sessions").click()
    browser = window.session_browser_screen
    browser.filter_combo.setCurrentIndex(browser.filter_combo.findData(GameMode.CASH))

    browser.select_hand(4)
    browser.replay_button.click()

    replays = window.replayer_ground.replays
    assert window.current_screen is browser, "the browser stays open"
    assert len(replays) == 1 and replays[0].replayer.hand_index == 4

    browser.select_hand(5)
    browser.replay_button.click()
    assert len(replays) == 2, "each hand in a frame of its own"
    assert replays[1].replayer.hand_index == 5

    browser.select_hand(4)
    browser.replay_button.click()
    assert len(replays) == 2, "a hand open already comes to the front"
    assert window.replayer_ground.active_table is replays[0]

    replays[0].replayer.back_button.click()
    assert len(replays) == 1


def test_the_browser_reports_unreadable_files_and_opens_any_file(
    qapp: QApplication, sessions: Path, tmp_path: Path
) -> None:
    (sessions / "pk_sess_20261113_100000.dat").write_text("{", encoding="utf-8")
    elsewhere = cash_session(tmp_path / "elsewhere.dat", hands=2, seed=9)
    window = open_window(qapp, sessions)
    window.tools_screen.card("sessions").click()
    browser = window.session_browser_screen

    assert browser.notice_label.text() == "1 file could not be read."

    browser.open_file(elsewhere)

    assert browser.session is not None and browser.session.path == elsewhere
    assert len(browser.visible_sessions) == 4


def test_an_empty_folder_shows_an_empty_browser(
    qapp: QApplication, tmp_path: Path
) -> None:
    window = open_window(qapp, tmp_path)
    window.tools_screen.card("sessions").click()
    browser = window.session_browser_screen

    assert browser.sessions_table.rowCount() == 0
    assert "No saved session yet" in browser.summary_label.text()
    assert not browser.replay_button.isEnabled()


# --- My stats ----------------------------------------------------------------------


def test_my_stats_shows_the_stats_of_every_session(
    qapp: QApplication, sessions: Path
) -> None:
    window = open_window(qapp, sessions)
    window.tools_screen.card("my_stats").click()
    screen = window.my_stats_screen
    expected = compute_my_stats(window.library.scan().sessions)

    assert window.current_screen is screen
    assert screen.stats.hands == expected.hands > 0
    assert screen.summary_label.text() == f"3 sessions   ·   {expected.hands} hands"
    vpip = expected.tendencies.vpip
    assert vpip is not None
    assert screen.tendency("VPIP") == f"{vpip:.0%}"
    results = screen.results_label.text()
    assert "Cash games:" in results and "Tournaments: 1 played" in results
    assert "Spin & Go: 1 played" in results


def test_my_stats_filters_by_mode(qapp: QApplication, sessions: Path) -> None:
    window = open_window(qapp, sessions)
    window.tools_screen.card("my_stats").click()
    screen = window.my_stats_screen

    screen.filter_combo.setCurrentIndex(screen.filter_combo.findData(GameMode.CASH))

    assert screen.stats.sessions == 1
    assert screen.positions_table.rowCount() > 0
    assert "Tournaments: none yet." in screen.results_label.text()


def test_my_stats_without_any_session(qapp: QApplication, tmp_path: Path) -> None:
    window = open_window(qapp, tmp_path)
    window.tools_screen.card("my_stats").click()
    screen = window.my_stats_screen

    assert "No hand played yet" in screen.summary_label.text()
    assert screen.tendency("VPIP") == "—"
    assert screen.positions_table.rowCount() == 0


# --- Saving the games the tools read ----------------------------------------------


def test_a_game_played_is_saved_where_the_tools_read(
    qapp: QApplication, tmp_path: Path
) -> None:
    window = MainWindow(session_dir=tmp_path)
    table = open_table(window, "cash")
    cash_setup(table).play_button.click()
    screen = table.table_screen
    game = screen.game
    assert game is not None

    while game.is_hand_in_progress:
        if game.is_waiting_for_human:
            screen.action_panel.fold_button.click()
        else:
            screen._play_step()  # noqa: SLF001 - the bots, at once

    saved = list(tmp_path.glob("*.dat"))
    assert len(saved) == 1
    data = json.loads(saved[0].read_text(encoding="utf-8"))
    assert (data["human"], data["mode"]) == ("Hero", "cash")
    table.close()

    window.main_menu.card("tools").click()
    window.tools_screen.card("replayer").click()

    assert window.replayer_ground.replays[-1].replayer.replay is not None


# --- Hand histories of other sites -------------------------------------------------


def test_the_browser_opens_a_pokerstars_history(
    qapp: QApplication, tmp_path: Path
) -> None:
    path = tmp_path / "pokerstars.txt"
    path.write_text(POKERSTARS_FILE, encoding="utf-8")
    window = open_window(qapp, tmp_path)
    window.tools_screen.card("sessions").click()
    browser = window.session_browser_screen

    browser.open_file(path)

    session = browser.session
    assert session is not None and session.source == "PokerStars"
    assert browser.hands_table.rowCount() == 2
    summary = browser.summary_label.text()
    assert "Imported from PokerStars" in summary
    assert "2 hands not played by this engine" in summary
    assert "dead or missed blind" in browser.summary_label.toolTip()


def test_unseen_cards_stay_face_down_in_the_replayer(
    qapp: QApplication, tmp_path: Path
) -> None:
    path = tmp_path / "pokerstars.txt"
    path.write_text(POKERSTARS_FILE, encoding="utf-8")
    window = open_window(qapp, tmp_path)
    window.tools_screen.card("sessions").click()
    browser = window.session_browser_screen
    browser.open_file(path)
    browser.select_hand(0)
    browser.replay_button.click()
    replayer = window.replayer_ground.replays[-1].replayer
    replayer.show_all_check.setChecked(True)

    replayer.last_button.click()

    seats = {seat.name: seat for seat in replayer.table_widget.state.seats}
    assert seats["Hero"].cards_face_up
    assert not seats["Bob Smith"].cards_face_up, "he mucked: nobody saw them"
    assert not seats["Dan"].cards_face_up
    history = replayer.history_view.text()
    assert "Bob Smith mucks" in history and "Hero shows" in history
    assert "PokerStars #241234567890" in replayer.info_label.text()
