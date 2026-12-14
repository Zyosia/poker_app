"""V3.4.3: the replayer's Stats mode and the session browser's statistics."""

from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication

from backend.application.game_modes import GameMode
from backend.application.hand_records import SessionLibrary, load_session_record
from frontend.ui.main_window import MainWindow
from frontend.ui.replayer_screen import ReplayerScreen
from frontend.ui.session_browser_screen import SessionBrowserScreen
from tests.session_files import (
    HUMAN,
    cash_session,
    downgrade_to_version_3,
    tournament_session,
)


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    """A cash game, a tournament and a Spin & Go."""
    sessions = tmp_path / "sessions"
    sessions.mkdir()
    cash_session(sessions / "pk_sess_20261110_100000.dat", hands=20, seed=4)
    tournament_session(sessions / "pk_sess_20261111_100000.dat", seed=1)
    tournament_session(sessions / "pk_sess_20261112_100000.dat", spin=True)

    return sessions


def replayer_on(folder: Path, name: str = "20261110", hand: int = 0) -> ReplayerScreen:
    session = load_session_record(next(folder.glob(f"pk_sess_{name}_*.dat")))
    replayer = ReplayerScreen()
    replayer.resize(1200, 760)
    replayer.show_hand(session, hand)

    return replayer


def browser_on(folder: Path) -> SessionBrowserScreen:
    browser = SessionBrowserScreen(SessionLibrary(folder))
    browser.refresh()

    return browser


# --- Replayer: Stats mode ----------------------------------------------------------


def test_stats_mode_shows_every_players_equity(
    qapp: QApplication, folder: Path
) -> None:
    replayer = replayer_on(folder)
    assert replayer.stats_panel.isHidden()

    replayer.stats_check.setChecked(True)

    assert not replayer.stats_panel.isHidden()
    seats = replayer.table_widget.state.seats
    assert all("%" in seat.status for seat in seats), "every player at the deal"
    bars = replayer.stats_panel.equity_bars
    assert set(bars) == {seat.name for seat in seats}
    assert sum(bar.value() for bar in bars.values()) == pytest.approx(1000, abs=5)

    replayer.stats_check.setChecked(False)

    assert replayer.stats_panel.isHidden()
    assert not any("%" in seat.status for seat in replayer.table_widget.state.seats)


def test_the_first_decision_shows_its_pot_odds(
    qapp: QApplication, folder: Path
) -> None:
    replayer = replayer_on(folder)
    replayer.stats_check.setChecked(True)
    decision = replayer.facts[0].decision
    assert decision is not None

    text = replayer.stats_panel.decision_label.text()

    assert f"<b>{decision.player}</b> to act" in text
    assert "to call" in text and "needs" in text


def test_the_step_after_a_decision_judges_it(qapp: QApplication, folder: Path) -> None:
    replayer = replayer_on(folder)
    replayer.stats_check.setChecked(True)

    replayer.go_to(1)

    event = replayer.facts[1].event
    assert event is not None
    assert f"Last: {event.player}" in replayer.stats_panel.decision_label.text()


def test_the_equity_by_street_fills_in_the_background(
    qapp: QApplication, folder: Path
) -> None:
    session = load_session_record(next(folder.glob("pk_sess_20261110_*.dat")))
    index = next(i for i, h in enumerate(session.hands) if len(h.board) == 5)
    replayer = ReplayerScreen()
    replayer.show_hand(session, index)
    replayer.stats_check.setChecked(True)

    assert replayer._pending_states(), "the rest of the hand is still to count"

    replayer.finish_stats()

    assert not replayer._pending_states()
    panel = replayer.stats_panel
    headers = [
        panel.streets_table.horizontalHeaderItem(c).text()  # type: ignore[union-attr]
        for c in range(1, panel.streets_table.columnCount())
    ]
    assert headers == ["Pre", "Flop", "Turn", "River"]
    texts = [
        panel.street_text(row, column)
        for row in range(panel.streets_table.rowCount())
        for column in range(1, 5)
    ]
    assert "…" not in texts
    assert any(text == "—" for text in texts), "someone folded before the river"


def test_the_stats_mode_follows_the_steps(qapp: QApplication, folder: Path) -> None:
    replayer = replayer_on(folder)
    replayer.stats_check.setChecked(True)
    replay = replayer.replay
    assert replay is not None

    replayer.last_button.click()

    view = replayer.current_equity()
    assert view is not None
    assert set(view.shares) == set(replayer.facts[-1].active)
    assert max(view.shares.values()) == pytest.approx(1)


def test_a_hand_that_cannot_be_replayed_has_no_stats(
    qapp: QApplication, tmp_path: Path
) -> None:
    path = cash_session(tmp_path / "old.dat", hands=3)
    downgrade_to_version_3(path)
    replayer = ReplayerScreen()
    replayer.stats_check.setChecked(True)

    replayer.show_hand(load_session_record(path), 0)

    assert replayer.current_equity() is None
    assert "cannot be replayed" in replayer.stats_panel.decision_label.text()


def test_the_stats_mode_is_remembered(qapp: QApplication, folder: Path) -> None:
    window = MainWindow(save_sessions=False, session_dir=folder)
    window.main_menu.card("tools").click()
    window.tools_screen.card("replayer").click()

    replayer = window.replayer_ground.replays[-1].replayer
    replayer.stats_check.setChecked(True)

    assert window.profile.settings.replayer_stats

    replayer.set_stats_mode(False)
    window.apply_settings()
    assert replayer.stats_mode


# --- Replayer: timeline and hand list ----------------------------------------------


def test_the_slider_moves_through_the_hand(qapp: QApplication, folder: Path) -> None:
    session = load_session_record(next(folder.glob("pk_sess_20261110_*.dat")))
    index = next(i for i, h in enumerate(session.hands) if len(h.board) == 5)
    replayer = ReplayerScreen()
    replayer.show_hand(session, index)
    replay = replayer.replay
    assert replay is not None and replay.step_count > 4
    assert replayer.step_slider.maximum() == replay.step_count

    replayer.step_slider.setValue(3)
    assert replayer.step == 3

    replayer.next_button.click()
    assert replayer.step_slider.value() == 4


def test_the_hand_list_opens_any_hand(qapp: QApplication, folder: Path) -> None:
    replayer = replayer_on(folder, hand=0)
    session = replayer.session
    assert session is not None
    assert replayer.hand_combo.count() == len(session.hands)
    assert replayer.hand_combo.itemText(0).startswith(f"#{session.hands[0].number}")

    replayer.hand_combo.setCurrentIndex(5)
    assert replayer.hand_index == 5

    replayer.next_hand_button.click()
    assert replayer.hand_combo.currentIndex() == 6


# --- Session browser ---------------------------------------------------------------


def test_several_sessions_add_up(qapp: QApplication, folder: Path) -> None:
    browser = browser_on(folder)

    browser.select_sessions([0, 1, 2])

    assert len(browser.selected_sessions) == 3
    assert [s.mode for s in browser.selected_sessions] == [
        GameMode.CASH,
        GameMode.TOURNAMENT,
        GameMode.SPIN,
    ], "in the order played"
    total = sum(len(s.hands) for s in browser.selected_sessions)
    assert browser.hands_table.rowCount() == total
    assert "3 sessions selected" in browser.summary_label.text()
    assert browser.chart.y_label == "Your net (bb)"
    assert browser.delete_button.text() == "Delete 3 sessions"

    browser.finish_counting()

    stats = browser.stats
    assert stats is not None and stats.sessions == 3
    dealt_in = sum(
        h.finished and HUMAN in h.players
        for s in browser.selected_sessions
        for h in s.hands
    )
    assert stats.hands == dealt_in
    assert browser.stats_panel.value("Hands") == str(dealt_in)
    assert browser.chart.points[-1][1][0] == pytest.approx(stats.net_bb, abs=0.2)


def test_counting_runs_between_frames_and_is_kept(
    qapp: QApplication, folder: Path
) -> None:
    browser = browser_on(folder)
    browser.finish_counting()
    browser.select_sessions([0, 1, 2])

    assert browser.stats is None, "the spin and the tournament are still to count"
    assert browser._count_timer.isActive()

    browser.finish_counting()
    browser.select_sessions([0])
    assert browser.stats is not None, "already counted: at once"

    browser.select_sessions([0, 2])
    assert browser.stats is not None and browser.stats.sessions == 2
    assert not browser._count_timer.isActive()


def test_one_session_shows_chips_and_its_all_in_expectation(
    qapp: QApplication, folder: Path
) -> None:
    browser = browser_on(folder)  # The Spin & Go, the latest, is selected.
    session = browser.session
    assert session is not None and session.mode == GameMode.SPIN

    browser.finish_counting()

    stats = browser.stats
    assert stats is not None and stats.all_ins > 0
    assert browser.chart.series_names == ("Net", "All-in expectation")
    last = browser.chart.points[-1][1]
    assert last[0] == session.net_chips
    assert browser.stats_panel.value("Net").lstrip("+−") != "0"
    assert "All-ins before the river" in browser.stats_panel.results_label.text()


@pytest.mark.parametrize("then", [[1], [0, 1], [0, 2], [1, 2], [2], []])
def test_another_selection_never_draws_with_the_previous_stats(
    qapp: QApplication, folder: Path, then: list[int]
) -> None:
    """The statistics of the previous selection (here the Spin & Go, with
    all-ins) must not be drawn with another session's hands."""
    browser = browser_on(folder)
    browser.finish_counting()
    assert browser.stats is not None and browser.stats.all_ins > 0

    browser.select_sessions(then)  # Raised StopIteration before the fix.

    if len(then) == 1:
        session = browser.selected_sessions[0]
        assert browser.chart.series_names == (session.human,), "until counted"

    browser.finish_counting()

    if then:
        stats = browser.stats
        assert stats is not None and stats.sessions == len(then)
        assert len(stats.points) == stats.hands


def test_the_hands_can_be_filtered(qapp: QApplication, folder: Path) -> None:
    browser = browser_on(folder)
    browser.select_sessions([0, 1, 2])

    browser.hand_filter_combo.setCurrentText("Hands won")

    rows = browser._hand_rows
    assert rows
    assert all(s.hands[i].net_result(s.human) > 0 for s, i in rows)
    assert browser.hand_count_label.text().endswith("hands")
    assert " of " in browser.hand_count_label.text()

    browser.hand_filter_combo.setCurrentText("All-ins")
    assert all(
        s.hands[i].revealed_after_action is not None for s, i in browser._hand_rows
    )


def test_a_hand_of_a_selection_opens_in_the_replayer(
    qapp: QApplication, folder: Path
) -> None:
    browser = browser_on(folder)
    browser.select_sessions([0, 1, 2])
    spin = browser.selected_sessions[-1]
    received = []
    browser.replay_requested.connect(lambda s, i: received.append((s, i)))

    browser.select_hand(3, spin)
    browser.replay_button.click()

    assert received == [(spin, 3)]
