"""V3.4.4: the settings in pages, the keyboard shortcuts, the equity accuracy,
the replayer ground and deleting several sessions."""

import random
from collections.abc import Iterator
from pathlib import Path

import pytest
from PySide6.QtCore import QObject, QRect, Qt
from PySide6.QtGui import QShortcut
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from backend.application.hand_records import SessionLibrary, load_session_record
from backend.application.profile import EquityAccuracy, ProfileStore
from backend.application.replay_stats import PRECISE_EVALUATIONS as REPLAYER_PRECISE
from backend.poker_engine.actions import LegalAction
from backend.poker_engine.constants import ActionType
from backend.simulation.session_stats import PRECISE_EVALUATIONS as SESSION_PRECISE
from backend.training.library import range_library
from backend.training.quiz import QuizSettings
from frontend.components import action_panel
from frontend.components.action_panel import ActionPanel
from frontend.keybindings import ACTIONS, DEFAULT_KEYS, KEYMAP, conflicts, overrides
from frontend.ui import session_browser_screen, settings_dialog
from frontend.ui.main_window import MainWindow
from frontend.ui.replayer_ground import grid_rects
from frontend.ui.replayer_window import ReplayerWindow
from frontend.ui.session_browser_screen import SessionBrowserScreen, deletion_text
from frontend.ui.settings_dialog import PAGES, SettingsDialog
from frontend.ui.trainer_quiz_screen import TrainerQuizScreen
from tests.frontend.windows import ProcessUntil, open_table, start_test_game
from tests.session_files import cash_session, tournament_session


@pytest.fixture
def store(tmp_path: Path) -> ProfileStore:
    return ProfileStore(tmp_path / "profile" / "profile.json")


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    sessions = tmp_path / "sessions"
    sessions.mkdir()
    cash_session(sessions / "pk_sess_20261110_100000.dat", hands=12, seed=4)
    cash_session(sessions / "pk_sess_20261111_100000.dat", hands=6, seed=2)
    tournament_session(sessions / "pk_sess_20261112_100000.dat", spin=True)

    return sessions


@pytest.fixture
def window(
    qapp: QApplication, store: ProfileStore, folder: Path
) -> Iterator[MainWindow]:
    window = MainWindow(save_sessions=False, profile=store, session_dir=folder)
    yield window


def shortcuts(widget: QObject, keys: str) -> list[QShortcut]:
    return [s for s in widget.findChildren(QShortcut) if s.key().toString() == keys]


def open_replay(window: MainWindow, hand: int = 0) -> ReplayerWindow:
    session = window.library.scan().sessions[-1]  # The first cash game.
    return window.replay_hand(session, hand)


# --- The pages ------------------------------------------------------------------------


def test_the_settings_are_sorted_in_pages(window: MainWindow) -> None:
    dialog = window.open_settings()

    assert [dialog.navigation.item(i).text() for i in range(len(PAGES))] == list(PAGES)
    assert dialog.current_page == "Gameplay"
    assert dialog.bot_cards_combo.isVisibleTo(dialog)

    dialog.navigation.setCurrentRow(PAGES.index("Controls"))
    assert dialog.pages.currentIndex() == PAGES.index("Controls")
    assert dialog.key_edits["guide"].isVisibleTo(dialog)
    assert not dialog.bot_cards_combo.isVisibleTo(dialog)


def test_the_data_page_shows_and_opens_the_data_folder(
    window: MainWindow, store: ProfileStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    opened: list[Path] = []
    monkeypatch.setattr(settings_dialog, "open_folder", opened.append)
    dialog = window.open_settings()
    assert store.path is not None

    dialog.show_page("Profile & data")
    dialog.open_folder_button.click()

    assert opened == [store.path.parent]
    assert dialog.folder_label.text().endswith("profile")
    assert dialog.delete_all_button.isVisibleTo(dialog)


def test_restore_defaults_also_restores_the_new_settings(
    window: MainWindow, store: ProfileStore
) -> None:
    dialog = window.open_settings()
    dialog.confirm_fold_check.setChecked(True)
    dialog.runout_check.setChecked(False)
    dialog.set_key("guide", "Ctrl+J")

    dialog.defaults_button.click()

    settings = ProfileStore(store.path).settings
    assert not settings.confirm_free_fold and settings.runout_equity
    assert settings.keybindings == {}
    assert KEYMAP.key("guide") == "Ctrl+G"
    assert dialog.key_edits["guide"].keys == "Ctrl+G"


# --- Keyboard shortcuts ---------------------------------------------------------------


def test_the_default_keys_never_clash() -> None:
    assert conflicts(DEFAULT_KEYS) == []
    assert len({action.name for action in ACTIONS}) == len(ACTIONS)


def test_a_key_changed_works_at_once_everywhere_and_is_kept(
    window: MainWindow, store: ProfileStore
) -> None:
    replay = open_replay(window)
    replayer = replay.replayer
    dialog = window.open_settings()

    assert dialog.set_key("replayer.next", "N")

    assert KEYMAP.key("replayer.next") == "N"
    assert shortcuts(replayer, "N"), "the replay open follows at once"
    assert not shortcuts(replayer, "Right")
    assert replayer.next_button.toolTip() == "Next step (N)"
    assert ProfileStore(store.path).settings.keybindings == {"replayer.next": "N"}
    assert dialog.key_resets["replayer.next"].isEnabled()

    later = MainWindow(save_sessions=False, profile=ProfileStore(store.path))
    assert KEYMAP.key("replayer.next") == "N", "read back at launch"
    later.close()


def test_keys_already_taken_are_refused(window: MainWindow) -> None:
    dialog = window.open_settings()

    assert not dialog.set_key("replayer.next", "S")
    assert "Stats mode" in dialog.keys_error.text()
    assert dialog.key_edits["replayer.next"].keys == "Right"

    assert not dialog.set_key("table.fold", "Ctrl+G"), "the guide works everywhere"
    assert "Open the guide" in dialog.keys_error.text()

    assert dialog.set_key("table.fold", "L"), "the trainer's L is elsewhere"
    assert not dialog.keys_error.isVisibleTo(dialog)


def test_a_shortcut_can_be_turned_off_and_restored(
    window: MainWindow, store: ProfileStore
) -> None:
    dialog = window.open_settings()

    dialog.set_key("table.fold", "")

    assert KEYMAP.key("table.fold") == ""
    assert ProfileStore(store.path).settings.keybindings == {"table.fold": ""}
    assert overrides(KEYMAP.keys) == {"table.fold": ""}

    dialog.key_resets["table.fold"].click()
    assert KEYMAP.key("table.fold") == "F"

    dialog.set_key("replayer.stats", "Q")
    dialog.keys_default_button.click()
    assert KEYMAP.keys == DEFAULT_KEYS


def test_ctrl_g_opens_the_guide_from_any_window(
    window: MainWindow, monkeypatch: pytest.MonkeyPatch
) -> None:
    opened: list[str] = []
    monkeypatch.setattr(
        "frontend.ui.main_window.open_guide", lambda *a: opened.append("guide")
    )
    shortcut = window.guide_shortcut

    assert shortcut.key().toString() == "Ctrl+G"
    assert shortcut.context() == Qt.ShortcutContext.ApplicationShortcut

    shortcut.activated.emit()
    assert opened == ["guide"]


def test_the_table_keys_play_at_the_table_in_front(
    window: MainWindow, process_until: ProcessUntil
) -> None:
    table = open_table(window, "cash")
    game = start_test_game(table, process_until)
    screen = table.table_screen
    fold = shortcuts(table, "F")
    assert len(fold) == 1
    assert fold[0].context() == Qt.ShortcutContext.WidgetWithChildrenShortcut
    assert screen.action_panel.fold_button.toolTip() == "Fold (F)"
    hand = game.hand
    assert hand is not None

    fold[0].activated.emit()

    assert not screen.action_panel.fold_button.isEnabled(), "the hand was folded"
    assert any(e.action == ActionType.FOLD for e in hand.actions)


def test_the_trainer_answers_on_the_users_keys(qapp: QApplication) -> None:
    KEYMAP.set_keys({"trainer.fold": "X", "trainer.next": "N"})
    screen = TrainerQuizScreen()
    screen.show()
    settings = QuizSettings(questions=2)
    screen.start(range_library(), settings, random.Random(2))
    assert any("[X]" in b.text() for b in screen.act_buttons.values())

    QTest.keyClick(screen, Qt.Key.Key_F)
    assert screen.answer is None, "F is no fold any more"

    QTest.keyClick(screen, Qt.Key.Key_X)
    assert screen.answer is not None
    QTest.keyClick(screen, Qt.Key.Key_N)
    assert screen.answer is None, "the next question"
    screen.stop()


def test_the_session_browser_switches_tabs_without_clashing(
    window: MainWindow,
) -> None:
    window.main_menu.card("tools").click()
    window.tools_screen.card("sessions").click()
    browser = window.session_browser_screen
    tab = shortcuts(browser, "Ctrl+Tab")
    assert tab and not shortcuts(browser, "Ctrl+T"), "Ctrl+T tiles the tables"

    tab[0].activated.emit()
    assert browser.tabs.currentIndex() == 1


# --- Gameplay and statistics settings -------------------------------------------------


def test_folding_a_free_check_asks_first(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    answers = [False, True]
    monkeypatch.setattr(action_panel, "confirm_free_fold", lambda _p: answers.pop(0))
    panel = ActionPanel()
    chosen = []
    panel.action_chosen.connect(chosen.append)
    panel.set_legal_actions(
        (LegalAction(ActionType.FOLD), LegalAction(ActionType.CHECK)),
        pot=30,
        current_bet=20,
        player_bet=20,
    )

    panel.fold_button.click()
    assert len(chosen) == 1, "the setting is off: folded, no question"
    assert answers == [False, True]
    chosen.clear()
    panel.confirm_free_fold = True

    panel.fold_button.click()  # No.
    panel.fold_button.click()  # Yes.

    assert [a.type for a in chosen] == [ActionType.FOLD]
    assert not answers


def test_the_statistics_settings_reach_every_replay_and_the_browser(
    window: MainWindow, store: ProfileStore
) -> None:
    replay = open_replay(window)
    browser = window.session_browser_screen
    dialog = window.open_settings()
    dialog.show_page("Statistics")

    dialog.accuracy_combo.setCurrentIndex(
        dialog.accuracy_combo.findData(EquityAccuracy.PRECISE.value)
    )
    dialog.accuracy_combo.activated.emit(dialog.accuracy_combo.currentIndex())
    dialog.replayer_stats_check.setChecked(True)

    assert replay.replayer.equity_evaluations == REPLAYER_PRECISE
    assert replay.replayer.stats_mode
    assert browser.equity_evaluations == SESSION_PRECISE
    settings = ProfileStore(store.path).settings
    assert settings.equity_accuracy == "precise" and settings.replayer_stats
    assert open_replay(window, 1).replayer.stats_mode, "opened later too"


def test_the_runout_equity_can_be_hidden(
    window: MainWindow, process_until: ProcessUntil
) -> None:
    table = open_table(window, "cash")
    start_test_game(table, process_until)
    dialog = window.open_settings()

    dialog.runout_check.setChecked(False)

    assert not table.table_screen.runout_equity_shown
    assert not window.profile.settings.runout_equity


# --- The replayer ground --------------------------------------------------------------


def test_replays_open_in_their_own_window_never_among_the_tables(
    window: MainWindow,
) -> None:
    table = open_table(window, "cash")
    first = open_replay(window, 0)
    second = open_replay(window, 1)

    ground = window.replayer_ground
    assert ground is not window.playground
    assert ground.replays == [first, second]
    assert window.playground.frame_of(first) is None
    assert window.playground.frame_of(table) is not None
    assert ground.active_table is second
    assert second.windowTitle().startswith("Replay · Cash game · Hand #")

    assert open_replay(window, 0) is first, "a hand open comes to the front"
    assert ground.active_table is first


def test_the_replays_tile_side_by_side(window: MainWindow) -> None:
    replays = [open_replay(window, hand) for hand in range(3)]
    ground = window.replayer_ground
    ground.resize(2400, 1300)
    QApplication.processEvents()

    ground.tile()

    frames = [ground.frame_of(replay) for replay in replays]
    rects = [frame.geometry() for frame in frames if frame is not None]
    assert len(rects) == 3
    assert not any(a.intersects(b) for i, a in enumerate(rects) for b in rects[i + 1 :])
    assert shortcuts(ground, "Ctrl+T")


def test_grid_rects_fill_the_area_and_overlap_only_when_too_small() -> None:
    rects = grid_rects(4, QRect(0, 0, 2000, 1400))
    assert len({(r.x(), r.y()) for r in rects}) == 4
    assert all(QRect(0, 0, 2000, 1400).contains(r) for r in rects)

    small = grid_rects(4, QRect(0, 0, 900, 600))
    assert all(r.width() >= 760 for r in small), "the minimum size, overlapping"


def test_the_replay_keys_only_drive_the_replay_in_front(window: MainWindow) -> None:
    first = open_replay(window, 0)
    second = open_replay(window, 1)
    ground = window.replayer_ground
    ground.activateWindow()
    ground.activate(first)
    QApplication.processEvents()

    QTest.keyClick(ground, Qt.Key.Key_Right)

    if QApplication.focusWidget() is None:
        pytest.skip("no keyboard focus on this platform")

    assert first.replayer.step == 1
    assert second.replayer.step == 0


def test_the_ground_opens_the_settings_and_closes_its_replays(
    window: MainWindow,
) -> None:
    replay = open_replay(window)
    ground = window.replayer_ground

    ground.settings_shortcut.activated.emit()
    dialog = window.settings_dialog
    assert dialog is not None and dialog.parent() is ground
    dialog.close_button.click()

    ground.close()
    assert not ground.replays
    assert not replay.replayer._stats_timer.isActive()


# --- Deleting several sessions --------------------------------------------------------


def test_several_sessions_are_deleted_at_once(
    qapp: QApplication, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked: list[int] = []
    monkeypatch.setattr(
        session_browser_screen,
        "confirm_delete",
        lambda _parent, sessions: asked.append(len(sessions)) or True,
    )
    browser = SessionBrowserScreen(SessionLibrary(folder))
    browser.refresh()
    browser.select_sessions([0, 1])
    paths = [s.path for s in browser.selected_sessions]
    assert browser.delete_button.text() == "Delete 2 sessions"

    browser.delete_button.click()

    assert asked == [2]
    assert not any(path.exists() for path in paths)
    assert len(browser.sessions) == 1


def test_sessions_in_play_are_kept_when_deleting_several(
    qapp: QApplication, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(session_browser_screen, "confirm_delete", lambda *_a: True)
    browser = SessionBrowserScreen(SessionLibrary(folder))
    browser.refresh()
    playing = browser.visible_sessions[0].path
    browser.in_use = lambda: {playing}
    browser.select_sessions([0, 1, 2])

    assert browser.delete_button.text() == "Delete 2 sessions"
    assert "1 of the sessions selected cannot be deleted" in (
        browser.delete_button.toolTip()
    )

    browser.delete_selected()
    assert [s.path for s in browser.sessions] == [playing]


def test_the_confirmation_lists_the_sessions(folder: Path) -> None:
    sessions = [load_session_record(path) for path in sorted(folder.glob("*.dat"))]

    text = deletion_text(sessions)

    assert text.startswith("Delete these 3 sessions (")
    assert text.count("• the session of") == 3
    assert "cannot be undone" in deletion_text(sessions[:1])


def test_a_dialog_without_a_folder_cannot_open_it(qapp: QApplication) -> None:
    window = MainWindow(save_sessions=False)
    dialog = SettingsDialog(window.profile.settings, window.sounds)

    assert not dialog.open_folder_button.isEnabled()
    assert dialog.folder_label.text() == "—"


def test_deleting_everything_from_the_replayer_window_keeps_its_settings(
    window: MainWindow, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings_dialog, "confirm_delete_all", lambda _p: True)
    open_replay(window)
    ground = window.replayer_ground
    dialog = window.open_settings(ground)

    dialog.delete_all_button.click()

    assert not ground.replays, "no replay of a deleted hand"
    assert ground.isVisible() and dialog.isVisible()
    dialog.close_button.click()
