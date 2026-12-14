"""Main window, the lobby: the main menu, Bot Arena, the tools and the bankroll.

Each Cash Game, Tournament and Spin & Go opens in a frame of its own
(``GameWindow``) inside the playground (V3.3), one window holding every
table, so several games are played at once, as in the rooms online
(multi-tabling). The lobby lists the open tables, arranges them in the
playground, and brings the table waiting for your decision to the front;
when you act there, the next table waiting for you comes forward.

The settings open from every window, in their own small window, with the
⚙ button at the top left.

V3.4.4: every replay opens in the replayer ground (``ReplayerGround``), a
window of its own beside the playground, several hands at once. The
keyboard shortcuts are the user's (``KEYMAP``); the guide opens from any
window with Ctrl+G.
"""

import math
import random
from collections.abc import Mapping
from pathlib import Path

from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtGui import QCloseEvent, QGuiApplication
from PySide6.QtWidgets import QApplication, QWidget

from backend.application.bankroll import GameAccount, GameMode
from backend.application.hand_records import SessionLibrary, SessionRecord
from backend.application.persistence import SESSION_DIR, new_session_file_path
from backend.application.profile import (
    MAX_VOLUME,
    EquityAccuracy,
    ProfileStore,
    UserSettings,
)
from backend.application.replay_stats import (
    ESTIMATE_EVALUATIONS as REPLAYER_FAST,
)
from backend.application.replay_stats import (
    PRECISE_EVALUATIONS as REPLAYER_PRECISE,
)
from backend.simulation.config import SimulationConfig
from backend.simulation.result import SimulationResult
from backend.simulation.session_stats import ESTIMATE_EVALUATIONS as SESSIONS_FAST
from backend.simulation.session_stats import PRECISE_EVALUATIONS as SESSIONS_PRECISE
from backend.simulation.tournament_runner import (
    TournamentRunConfig,
    TournamentRunResult,
)
from backend.training.charts import Chart
from backend.training.library import range_library
from backend.training.quiz import Answer, Quiz, QuizSettings
from frontend.components.card_widget import CardWidget
from frontend.components.table_widget import FULL_SIZE
from frontend.keybindings import KEYMAP
from frontend.modes import MODES, TOOLS, TRAINER_MODES, Mode, ScreenKey
from frontend.sounds import SoundPlayer

from . import settings_dialog as settings_module
from .arena_progress_screen import ArenaProgressScreen
from .arena_results_screen import ArenaResultsScreen
from .arena_setup_screen import ArenaSetupScreen
from .arena_watch_screen import ArenaWatchScreen
from .bankroll_screen import BankrollScreen
from .equity_screen import EquityScreen
from .game_screen import (
    COLUMN_SPACING,
    COMPACT_HEIGHT,
    COMPACT_WIDTH,
    HISTORY_WIDTH,
)
from .game_window import (
    MIN_WINDOW_SIZE,
    TABLE_CHROME,
    WINDOW_SIZE,
    GameWindow,
)
from .guide_window import close_guide, open_guide
from .main_menu_screen import MainMenuScreen
from .my_stats_screen import MyStatsScreen
from .navigation_window import NavigationWindow
from .playground import FRAME_BORDER, TITLE_BAR_HEIGHT, PlaygroundWindow
from .range_library_screen import RangeLibraryScreen
from .replayer_ground import ReplayerGround
from .replayer_window import ReplayerWindow
from .session_browser_screen import SessionBrowserScreen
from .settings_dialog import SettingsDialog
from .tools_screen import ToolsScreen
from .trainer_quiz_screen import TrainerQuizScreen
from .trainer_setup_screen import TrainerSetupScreen
from .trainer_stats_screen import TrainerStatsScreen

GAME_WINDOW_MODES = {
    ScreenKey.CASH_SETUP: GameMode.CASH,
    ScreenKey.TOURNAMENT_SETUP: GameMode.TOURNAMENT,
    ScreenKey.SPIN_SETUP: GameMode.SPIN,
}
"""The modes played in a window of their own."""
TRAINING_SAVE_EVERY = 10
"""The Trainer's answers are saved every so many (and at the end of a quiz)."""
DIALOG_SETTINGS = (
    "sound_effects",
    "sound_volume",
    "turn_alert",
    "bot_cards",
    "show_bot_styles",
    "table_speed",
    "auto_next_hand",
    "show_in_big_blinds",
    "show_history",
    "four_color_deck",
    "bankroll_hints",
    "table_to_front",
    "confirm_free_fold",
    "replayer_stats",
    "equity_accuracy",
    "runout_equity",
    "keybindings",
)
"""What Restore defaults resets: the settings window, but not your name."""
EQUITY_EVALUATIONS = {
    EquityAccuracy.FAST: (REPLAYER_FAST, SESSIONS_FAST),
    EquityAccuracy.PRECISE: (REPLAYER_PRECISE, SESSIONS_PRECISE),
}
"""The hand evaluations of an estimate, for each accuracy: in the
replayer's Stats mode, and in the session statistics."""
CASCADE_STEP = 32
"""Pixels between two tables arranged in cascade."""
TABLE_SHAPE = FULL_SIZE.width() / FULL_SIZE.height()
"""Width / height of a tiled table (the felt and the seats): never
stretched to fill the playground."""
WINDOW_EDGE = 4
"""Around a game window's screens (its own margins), in pixels."""
FRAME_EXTRA = QSize(
    2 * FRAME_BORDER + WINDOW_EDGE, TITLE_BAR_HEIGHT + 2 * FRAME_BORDER + WINDOW_EDGE
)
"""A frame around its table's screen: the border, the title bar and the
window's edge."""
MIN_FRAME_SIZE = QSize(
    MIN_WINDOW_SIZE[0] + 2 * FRAME_BORDER, MIN_WINDOW_SIZE[1] + 2 * FRAME_BORDER
)
"""The smallest frame: a table window at its minimum, in its border."""


def is_compact_frame(frame: QSize) -> bool:
    """A frame this size shows a compact table (see ``COMPACT_WIDTH``)."""
    return (
        frame.width() - FRAME_EXTRA.width() < COMPACT_WIDTH
        or frame.height() - FRAME_EXTRA.height() < COMPACT_HEIGHT
    )


def tile_rects(
    count: int,
    area: QRect,
    chrome: Mapping[bool, QSize] = TABLE_CHROME,
    min_size: QSize | None = None,
) -> list[QRect]:
    """Where to put ``count`` tables side by side (outer frames).

    Each frame is sized for its table to keep a table's shape
    (``TABLE_SHAPE``): the table as large as its share of the area allows,
    plus the frame's ``chrome`` around it (compact in a small frame). The
    grid (columns and rows) is the one giving the largest tables, centred
    in the area. Too many tables for the minimum size overlap rather than
    shrink further.
    """
    if count <= 0:
        return []

    min_size = min_size or MIN_FRAME_SIZE
    best: tuple[float, int, QSize] | None = None

    for columns in range(1, count + 1):
        rows = math.ceil(count / columns)
        frame = _tile_frame(area.width() / columns, area.height() / rows, chrome)

        if frame is not None and (best is None or frame[0] > best[0]):
            best = (frame[0], columns, frame[1])

    if best is None:  # Not even a compact table fits: the minimum, overlapping.
        columns = math.ceil(math.sqrt(count))
        size = QSize(min_size)
    else:
        _, columns, size = best
        size = size.expandedTo(min_size)

    rows = math.ceil(count / columns)
    width, height = size.width(), size.height()
    step_x = _step(width, columns, area.width())
    step_y = _step(height, rows, area.height())
    left = area.left() + max(0, (area.width() - (columns - 1) * step_x - width) // 2)
    top = area.top() + max(0, (area.height() - (rows - 1) * step_y - height) // 2)

    return [
        QRect(
            left + index % columns * step_x,
            top + index // columns * step_y,
            width,
            height,
        )
        for index in range(count)
    ]


def _tile_frame(
    cell_width: float, cell_height: float, chrome: Mapping[bool, QSize]
) -> tuple[float, QSize] | None:
    """The largest frame in a cell whose table keeps a table's shape, with
    its table's width; None when no table fits."""
    best: tuple[float, QSize] | None = None

    for compact in (False, True):
        extra = chrome[compact]
        table_width = min(
            cell_width - extra.width(), (cell_height - extra.height()) * TABLE_SHAPE
        )

        if compact:
            # A compact table only while the frame is small: no wider.
            table_width = min(
                table_width,
                COMPACT_WIDTH + FRAME_EXTRA.width() - 1 - extra.width(),
            )

        if table_width <= 0:
            continue

        frame = QSize(
            int(table_width + extra.width()),
            int(table_width / TABLE_SHAPE + extra.height()),
        )

        if is_compact_frame(frame) == compact and (
            best is None or table_width > best[0]
        ):
            best = (table_width, frame)

    return best


def _step(size: int, count: int, room: int) -> int:
    """From one table to the next: side by side, or overlapping to fit."""
    if count <= 1 or count * size <= room:
        return size

    return max(0, (room - size) // (count - 1))


class MainWindow(NavigationWindow):
    """Top-level window of the application: the lobby."""

    def __init__(
        self,
        save_sessions: bool = True,
        parent: QWidget | None = None,
        rng: random.Random | None = None,
        profile: ProfileStore | None = None,
        session_dir: Path = SESSION_DIR,
        sounds: SoundPlayer | None = None,
    ) -> None:
        """``rng`` draws the tournaments' cards and bots (seeded in tests).

        ``profile`` holds the user's settings; without one they are kept in
        memory only, so tests never touch the user's real profile. Games are
        saved in ``session_dir``, where the tools read them back. ``sounds``
        plays the sound effects; without one nothing is heard (tests).
        """
        super().__init__(parent)
        self.setWindowTitle("Poker — Texas Hold'em")
        self.resize(1280, 800)
        self.setMinimumSize(1100, 700)

        self._save_sessions = save_sessions
        self.session_dir = session_dir
        self.library = SessionLibrary(session_dir)
        self._rng = rng or random.Random()
        self.profile = profile or ProfileStore()
        self.sounds = sounds or SoundPlayer()
        self.sounds.setParent(self)
        self.settings_dialog: SettingsDialog | None = None
        self._paused_for_settings: list[QWidget] = []
        """The tables paused while the settings are open, to restart after."""
        self.game_windows: list[GameWindow] = []
        """The open games, in the order they were opened."""
        self.waiting_tables: list[GameWindow] = []
        """The tables waiting for your decision, the longest waiting first."""
        self.playground = PlaygroundWindow()
        """Where the tables are played (V3.3); shown while a table is open."""
        self.playground.close_tables = self.close_all_tables
        self.playground.set_tile_shortcut(lambda: self.tile_tables())
        self.replayer_ground = ReplayerGround()
        """Where the hands are replayed (V3.4.4); shown while one is."""
        ground = self.replayer_ground
        ground.settings_requested.connect(lambda: self.open_settings(ground))
        ground.stats_mode_changed.connect(self.set_replayer_stats)
        ground.show_in_big_blinds_changed.connect(self.set_show_in_big_blinds)

        self.main_menu = MainMenuScreen(MODES)
        self.arena_setup_screen = ArenaSetupScreen()
        self.arena_progress_screen = ArenaProgressScreen()
        self.arena_results_screen = ArenaResultsScreen()
        self.arena_watch_screen = ArenaWatchScreen()
        self.bankroll_screen = BankrollScreen()
        self.tools_screen = ToolsScreen(TOOLS)
        self.equity_screen = EquityScreen()
        self.my_stats_screen = MyStatsScreen()
        self.session_browser_screen = SessionBrowserScreen(self.library)
        self.session_browser_screen.in_use = self.paths_in_use
        self.trainer_screen = ToolsScreen(
            TRAINER_MODES,
            title_text="TRAINER",
            subtitle_text="Learn the pre-flop charts",
            columns=len(TRAINER_MODES),
        )
        self.training_library = range_library()
        self.trainer_setup_screen = TrainerSetupScreen(self.training_library)
        self.trainer_quiz_screen = TrainerQuizScreen()
        self.range_library_screen = RangeLibraryScreen(self.training_library)
        self.trainer_stats_screen = TrainerStatsScreen()

        recovered = self.profile.bankroll.recover_open_games()
        self.startup_notice: str | None = None
        """Told to the user at launch: the games the last run did not settle."""

        if recovered:
            self.profile.save()
            self.startup_notice = "\n".join(
                f"{t.description} ({t.amount:+,}).".replace(",", " ") for t in recovered
            )

        self.mode_screens: dict[ScreenKey, QWidget] = {
            ScreenKey.ARENA_SETUP: self.arena_setup_screen,
            ScreenKey.TOOLS: self.tools_screen,
            ScreenKey.TRAINER: self.trainer_screen,
        }

        self.add_screens(
            self.main_menu,
            self.arena_setup_screen,
            self.arena_progress_screen,
            self.arena_results_screen,
            self.arena_watch_screen,
            self.bankroll_screen,
            self.tools_screen,
            self.equity_screen,
            self.my_stats_screen,
            self.session_browser_screen,
            self.trainer_screen,
            self.trainer_setup_screen,
            self.trainer_quiz_screen,
            self.range_library_screen,
            self.trainer_stats_screen,
        )
        self.show_first(self.main_menu)
        self.settings_requested.connect(self.open_settings)

        self.table_screens = (self.arena_watch_screen,)
        """The tables of the lobby (watched, not played): amounts in BB."""

        for screen in self.table_screens:
            screen.show_in_big_blinds_changed.connect(self.set_show_in_big_blinds)

        self.main_menu.mode_selected.connect(self.open_mode)
        self.main_menu.quit_requested.connect(self.close)
        self.main_menu.guide_requested.connect(lambda: open_guide())
        self.guide_shortcut = KEYMAP.shortcut(
            self, "guide", self.open_guide, Qt.ShortcutContext.ApplicationShortcut
        )
        """Ctrl+G opens the guide from every window of the application."""
        self.main_menu.bankroll_bar.bankroll_requested.connect(self.open_bankroll)
        self.main_menu.bankroll_bar.reload_requested.connect(self.reload_bankroll)
        self.main_menu.tables_panel.table_selected.connect(
            lambda index: self.bring_to_front(self.game_windows[index])
        )
        self.main_menu.tables_panel.tile_requested.connect(self.tile_tables)
        self.main_menu.tables_panel.cascade_requested.connect(self.cascade_tables)
        self.tile_shortcut = KEYMAP.shortcut(self, "tile", self.tile_tables)

        self.bankroll_screen.back_requested.connect(self.back)
        self.bankroll_screen.changed.connect(
            lambda: self.on_bankroll_screen_changed(self.bankroll_screen)
        )
        self.apply_settings()

        self.arena_setup_screen.run_requested.connect(self.run_arena)
        self.arena_setup_screen.watch_requested.connect(self.watch_arena)
        self.arena_setup_screen.back_requested.connect(self.back)
        self.arena_progress_screen.finished.connect(self.show_arena_result)
        self.arena_progress_screen.cancelled.connect(self.back)
        self.arena_results_screen.back_requested.connect(self.back)
        self.arena_results_screen.rerun_requested.connect(self.rerun_arena)
        self.arena_watch_screen.back_requested.connect(self.back)

        self.tools_screen.tool_selected.connect(self.open_tool)
        self.tools_screen.back_requested.connect(self.back)
        self.equity_screen.back_requested.connect(self.back)
        self.my_stats_screen.back_requested.connect(self.back)
        self.my_stats_screen.refresh_requested.connect(self._show_my_stats)
        self.session_browser_screen.back_requested.connect(self.back)
        self.session_browser_screen.replay_requested.connect(self.replay_hand)
        self._connect_trainer()

    # --- Settings ------------------------------------------------------------

    def apply_settings(self) -> None:
        """Show every window as the user's settings say."""
        settings = self.profile.settings
        KEYMAP.set_keys(settings.keybindings)
        self.sounds.enabled = settings.sound_effects
        self.sounds.set_volume(settings.sound_volume / MAX_VOLUME)

        for screen in self.table_screens:
            screen.set_show_in_big_blinds(settings.show_in_big_blinds)

        replayer, sessions = self.equity_evaluations
        self.replayer_ground.apply(
            settings.show_in_big_blinds, settings.replayer_stats, replayer
        )
        self.session_browser_screen.set_equity_evaluations(sessions)

        for window in self.game_windows:
            window.apply_settings(settings)

        if CardWidget.four_colors != settings.four_color_deck:
            CardWidget.four_colors = settings.four_color_deck

            for window in (self, *self.game_windows):
                window.update()  # Every card is painted again.

        self.refresh_bankroll()

    @property
    def equity_evaluations(self) -> tuple[int, int]:
        """The estimates' evaluations: in the replayer, in the sessions."""
        return EQUITY_EVALUATIONS[EquityAccuracy(self.profile.settings.equity_accuracy)]

    def open_guide(self) -> None:
        open_guide()

    def open_settings(self, parent: QWidget | None = None) -> SettingsDialog:
        """Open the settings over ``parent`` (the lobby by default); the
        tables running are paused meanwhile, and go on once they close."""
        if self.settings_dialog is not None:
            self.settings_dialog.raise_()
            self.settings_dialog.activateWindow()
            return self.settings_dialog

        self._paused_for_settings = []

        for window in self.game_windows:
            table = window.table_to_pause()

            if table is not None:
                table.toggle_pause()
                self._paused_for_settings.append(table)

        dialog = SettingsDialog(
            self.profile.settings,
            self.sounds,
            parent or self,
            data_folder=self.data_folder,
        )
        dialog.setting_changed.connect(self._on_setting_changed)
        dialog.defaults_requested.connect(self.restore_default_settings)
        dialog.delete_all_requested.connect(self.delete_all_data)
        dialog.open_folder_requested.connect(
            lambda: settings_module.open_folder(self.data_folder)
        )
        dialog.finished.connect(self._on_settings_closed)
        self.settings_dialog = dialog
        dialog.open()

        return dialog

    def _on_setting_changed(self, name: str, value: object) -> None:
        self.save_setting(name, value)
        self.apply_settings()

    def restore_default_settings(self) -> None:
        defaults = UserSettings()

        for name in DIALOG_SETTINGS:
            setattr(self.profile.settings, name, getattr(defaults, name))

        self.profile.save()
        self.apply_settings()

        if self.settings_dialog is not None:
            self.settings_dialog.show_settings(self.profile.settings)

    def delete_all_data(self) -> bool:
        """Delete every session and imported history, reset the bankroll and
        its history and the name, once the user confirms. Refused while
        tables are open: their games are being saved and paid for."""
        parent = self.settings_dialog or self

        if self.game_windows:
            settings_module.tell(
                parent,
                "Delete all data",
                "Close your tables first: their games are still being played.",
            )
            return False

        if not settings_module.confirm_delete_all(parent):
            return False

        self.library.delete_all()
        self.profile.reset_data()
        self.replayer_ground.close_all()  # No replay of a deleted hand.
        self.back_to_first()  # No tool keeps showing a deleted session.
        self.apply_settings()

        if self.settings_dialog is not None:
            self.settings_dialog.show_settings(self.profile.settings)

        return True

    @property
    def data_folder(self) -> Path:
        """Where your data is kept: the profile's folder, or the sessions'."""
        path = self.profile.path

        return path.parent if path is not None else self.session_dir

    def paths_in_use(self) -> set[Path]:
        """The session files of the games being played."""
        paths = (window.save_path_in_use() for window in self.game_windows)

        return {path for path in paths if path is not None}

    def _on_settings_closed(self) -> None:
        dialog = self.settings_dialog
        self.settings_dialog = None
        paused, self._paused_for_settings = self._paused_for_settings, []

        if dialog is not None:
            dialog.deleteLater()

        for window in self.game_windows:
            table = window.table_screen

            if table in paused and table.game is not None and table.paused:
                table.toggle_pause()

    def set_show_in_big_blinds(self, enabled: bool) -> None:
        """Show amounts in big blinds on every table, and remember it."""
        for screen in self.table_screens:
            screen.set_show_in_big_blinds(enabled)

        for window in self.game_windows:
            window.table_screen.set_show_in_big_blinds(enabled)

        self.save_setting("show_in_big_blinds", enabled)
        self._apply_to_replays()

    def set_replayer_stats(self, enabled: bool) -> None:
        """The Stats mode on or off in every replay, and remembered."""
        self.save_setting("replayer_stats", enabled)
        self._apply_to_replays()

    def _apply_to_replays(self) -> None:
        settings = self.profile.settings
        self.replayer_ground.apply(
            settings.show_in_big_blinds,
            settings.replayer_stats,
            self.equity_evaluations[0],
        )

    def set_show_bot_styles(self, shown: bool) -> None:
        """Show the bots' play styles at every table, and remember it."""
        for window in self.game_windows:
            window.table_screen.set_show_bot_styles(shown)

        self.save_setting("show_bot_styles", shown)

    def set_table_speed(self, name: str) -> None:
        for window in self.game_windows:
            window.table_screen.set_speed(name)

        self.save_setting("table_speed", name)

    def set_show_history(self, shown: bool) -> None:
        """Show or hide the hand history at every table, and remember it."""
        for window in self.game_windows:
            window.table_screen.set_history_shown(shown)

        self.save_setting("show_history", shown)

    def set_auto_next_hand(self, enabled: bool) -> None:
        for window in self.game_windows:
            window.table_screen.set_auto_next_hand(enabled)

        self.save_setting("auto_next_hand", enabled)

    def save_setting(self, name: str, value: object) -> None:
        setattr(self.profile.settings, name, value)
        self.profile.save()

    # --- What the game windows share ------------------------------------------

    def new_save_path(self) -> Path | None:
        if not self._save_sessions:
            return None

        return new_session_file_path(self.session_dir)

    def new_rng(self) -> random.Random:
        """A generator of its own for a tournament (seeded by the lobby's)."""
        return random.Random(self._rng.getrandbits(64))

    def new_account(self, mode: GameMode, description: str) -> GameAccount:
        return GameAccount(
            self.profile.bankroll, mode, description, save=self.save_bankroll
        )

    # --- Bankroll ------------------------------------------------------------

    def refresh_bankroll(self) -> None:
        """Show the balance on the menu and in every game window."""
        bankroll = self.profile.bankroll
        self.main_menu.bankroll_bar.set_balance(bankroll.balance, bankroll.can_reload)

        if self.history and self.current_screen is self.bankroll_screen:
            self.bankroll_screen.refresh()

        for window in self.game_windows:
            window.refresh_bankroll()

    def save_bankroll(self) -> None:
        self.profile.save()
        self.refresh_bankroll()

    def open_bankroll(self) -> None:
        self.bankroll_screen.show_bankroll(
            self.profile.bankroll, self.profile.settings.bankroll_hints
        )
        self.push(self.bankroll_screen)

    def reload_bankroll(self) -> None:
        if self.profile.bankroll.can_reload:
            self.profile.bankroll.reload()
            self.save_bankroll()

    def on_bankroll_screen_changed(self, screen: BankrollScreen) -> None:
        self.profile.settings.bankroll_hints = screen.hints_enabled
        self.save_bankroll()

    # --- Game windows (multi-tabling) ----------------------------------------------

    def open_mode(self, mode: Mode) -> None:
        if mode.screen is None:
            return

        if mode.screen in GAME_WINDOW_MODES:
            self.open_game_window(GAME_WINDOW_MODES[mode.screen])
        else:
            self.push(self.mode_screens[mode.screen])

    def open_game_window(self, mode: GameMode) -> GameWindow:
        """A new window for a game of ``mode``, starting at its setup screen."""
        taken = {window.number for window in self.game_windows}
        number = next(n for n in range(1, len(taken) + 2) if n not in taken)
        window = GameWindow(mode, self, number)
        window.settings_requested.connect(lambda: self.open_settings(window))
        window.your_turn_changed.connect(self._on_your_turn_changed)
        window.closed.connect(self._on_game_window_closed)
        self.game_windows.append(window)
        self._show_histories()

        self.playground.open(self._screen_area())
        area = self._table_area()
        offset = CASCADE_STEP * ((number - 1) % 8)
        self.playground.add_table(
            window,
            QRect(
                offset,
                offset,
                min(WINDOW_SIZE[0], area.width()),
                min(WINDOW_SIZE[1], area.height()),
            ),
        )
        self.bring_to_front(window)
        self._refresh_tables_panel()

        return window

    def close_all_tables(self) -> bool:
        """Close every table; False when one stays open (a running
        tournament you chose to keep playing)."""
        return all(window.close() for window in list(self.game_windows))

    def _on_game_window_closed(self, window: GameWindow) -> None:
        if window in self.game_windows:
            self.game_windows.remove(window)

        if window in self.waiting_tables:
            self.waiting_tables.remove(window)

        self.playground.remove_table(window)
        self._show_histories()

        if not self.game_windows:
            self.playground.hide()

        dialog = self.settings_dialog

        if dialog is not None and dialog.parent() is window:
            dialog.close()

        self.refresh_bankroll()
        self._refresh_tables_panel()

    def _on_your_turn_changed(self, window: GameWindow, waiting: bool) -> None:
        """The table waiting for you comes to the front, unless you are
        deciding at another table; once you acted, the next one comes."""
        self.playground.set_your_turn(window, waiting)

        if waiting:
            if window not in self.waiting_tables:
                self.waiting_tables.append(window)

            QApplication.alert(self.playground)

            if self._may_bring_forward(window):
                self.bring_to_front(window)
        elif window in self.waiting_tables:
            self.waiting_tables.remove(window)
            active = self.playground.active_table

            if (
                self.waiting_tables
                and active in (window, None)
                and self._may_bring_forward(self.waiting_tables[0])
            ):
                self.bring_to_front(self.waiting_tables[0])

        self._refresh_tables_panel()

    def _may_bring_forward(self, window: GameWindow) -> bool:
        if not self.profile.settings.table_to_front or self.settings_dialog:
            return False

        active = self.playground.active_table

        return not (
            isinstance(active, GameWindow) and active is not window and active.your_turn
        )

    def bring_to_front(self, window: GameWindow) -> None:
        """Show the playground, with ``window``'s table in front."""
        self.playground.open(self._screen_area())
        self.playground.activate(window)

    def _refresh_tables_panel(self) -> None:
        self.main_menu.tables_panel.show_tables(
            [(window.title, window.your_turn) for window in self.game_windows]
        )

    def _show_histories(self) -> None:
        """Several tables at once: each one's hand history shows over it,
        hidden until asked for, so the tables keep their room; a table
        alone shows it beside it again, as the setting says."""
        several = len(self.game_windows) > 1

        for window in self.game_windows:
            window.table_screen.set_history_overlay(several)

    def tile_tables(self) -> None:
        """Arrange the tables side by side in the playground, each as large
        as its share allows while keeping a table's shape."""
        if not self.game_windows:
            return

        self.playground.open(self._screen_area())
        chrome = dict(TABLE_CHROME)

        if len(self.game_windows) == 1 and self.profile.settings.show_history:
            # Alone, the table has its hand history beside it.
            usual = chrome[False]
            chrome[False] = QSize(
                usual.width() + HISTORY_WIDTH + COLUMN_SPACING, usual.height()
            )

        rects = tile_rects(len(self.game_windows), self._table_area(), chrome)
        self._arrange(list(zip(self.game_windows, rects, strict=True)))

    def cascade_tables(self) -> None:
        """Stack the tables in the playground, each a little lower and to the
        right."""
        if not self.game_windows:
            return

        self.playground.open(self._screen_area())
        area = self._table_area()
        width = min(WINDOW_SIZE[0], area.width())
        height = min(WINDOW_SIZE[1], area.height())

        self._arrange(
            [
                (window, QRect(step, step, width, height))
                for index, window in enumerate(self.game_windows)
                for step in (CASCADE_STEP * (index % 10),)
            ]
        )

    def _arrange(self, places: list[tuple[GameWindow, QRect]]) -> None:
        """Put each table at its place, in order, one above the other; the
        table played last stays in front."""
        active = self.playground.active_table

        for window, rect in places:
            frame = self.playground.raise_table(window)

            if frame is not None:
                frame.place(rect)

        if isinstance(active, GameWindow):
            self.playground.activate(active)

    def _table_area(self) -> QRect:
        """Where the tables go: the playground, in its own coordinates."""
        return self.playground.area.rect()

    def _screen_area(self) -> QRect:
        screen = self.screen() or QGuiApplication.primaryScreen()

        return screen.availableGeometry()

    # --- Trainer (V3.4.1) ------------------------------------------------------

    def _connect_trainer(self) -> None:
        self.trainer_screen.tool_selected.connect(self.open_trainer)
        self.trainer_screen.back_requested.connect(self.back)
        setup = self.trainer_setup_screen
        setup.start_requested.connect(self.start_training)
        setup.back_requested.connect(self.back)
        quiz = self.trainer_quiz_screen
        quiz.answered.connect(self._on_training_answer)
        quiz.finished.connect(self._on_training_finished)
        quiz.library_requested.connect(self.show_in_library)
        quiz.settings_requested.connect(self.back)
        quiz.back_requested.connect(self.back_to_trainer)
        self.range_library_screen.back_requested.connect(self.back)
        stats = self.trainer_stats_screen
        stats.back_requested.connect(self.back)
        stats.reset_requested.connect(self.reset_training)

    def open_trainer(self, mode: Mode) -> None:
        if mode.screen == ScreenKey.TRAINING:
            self.trainer_setup_screen.set_settings(self.profile.training.settings)
            self.push(self.trainer_setup_screen)
        elif mode.screen == ScreenKey.RANGE_LIBRARY:
            self.push(self.range_library_screen)
        elif mode.screen == ScreenKey.TRAINER_STATS:
            self.trainer_stats_screen.show_progress(self.profile.training)
            self.push(self.trainer_stats_screen)

    def start_training(self, settings: QuizSettings) -> None:
        """A quiz with these settings, remembered for the next one."""
        self.profile.training.settings = settings
        self.profile.save()
        self.trainer_quiz_screen.start(self.training_library, settings)
        self.push(self.trainer_quiz_screen)

    def _on_training_answer(self, answer: Answer) -> None:
        training = self.profile.training
        training.record_answer(answer)

        if len(training.answers) % TRAINING_SAVE_EVERY == 0:
            self.profile.save()

    def _on_training_finished(self, quiz: Quiz) -> None:
        self.profile.training.record_quiz(quiz)
        self.profile.save()

    def show_in_library(self, chart: Chart) -> None:
        self.range_library_screen.library_widget.show_chart(chart)
        self.push(self.range_library_screen)

    def back_to_trainer(self) -> None:
        """Back to the Trainer's menu, from a quiz's results."""
        while len(self.history) > 1 and self.current_screen is not self.trainer_screen:
            self.back()

    def reset_training(self) -> None:
        self.profile.training.clear()
        self.profile.save()
        self.trainer_stats_screen.show_progress(self.profile.training)

    # --- Navigation ----------------------------------------------------------

    def stop_screen(self, screen: QWidget) -> None:
        if screen is self.trainer_quiz_screen:
            self.trainer_quiz_screen.stop()
        elif screen is self.arena_watch_screen:
            self.arena_watch_screen.stop()
        elif screen is self.equity_screen:
            self.equity_screen.stop()

    # --- Tools ----------------------------------------------------------------

    def open_tool(self, tool: Mode) -> None:
        self.tools_screen.message_label.setText("")

        if tool.screen == ScreenKey.REPLAYER:
            self.replay_last_hand()
        elif tool.screen == ScreenKey.EQUITY:
            self.push(self.equity_screen)
        elif tool.screen == ScreenKey.MY_STATS:
            self._show_my_stats()
            self.push(self.my_stats_screen)
        elif tool.screen == ScreenKey.SESSIONS:
            self.session_browser_screen.refresh()
            self.push(self.session_browser_screen)

    def replay_last_hand(self) -> None:
        """Open the replayer on the last hand of the latest session."""
        latest = next(
            (session for session in self.library.scan().sessions if session.hands),
            None,
        )

        if latest is None:
            self.tools_screen.message_label.setText(
                "No saved hand yet: play a game first, then replay it here."
            )
            return

        self.replay_hand(latest, len(latest.hands) - 1)

    def replay_hand(
        self,
        session: SessionRecord,
        index: int,
        source: str = "",
        owner: object | None = None,
    ) -> ReplayerWindow:
        """Replay a hand in the replayer ground, in front (``owner``, a
        table, reuses its own frame)."""
        return self.replayer_ground.open_replay(
            session, index, self._screen_area(), source=source, owner=owner
        )

    def _show_my_stats(self) -> None:
        self.my_stats_screen.show_scan(self.library.scan())

    # --- Bot Arena -----------------------------------------------------------

    def run_arena(self, config: SimulationConfig | TournamentRunConfig) -> None:
        self.push(self.arena_progress_screen)
        self.arena_progress_screen.start(config)

    def rerun_arena(self, config: SimulationConfig | TournamentRunConfig) -> None:
        self.replace(self.arena_progress_screen)
        self.arena_progress_screen.start(config)

    def show_arena_result(self, result: SimulationResult | TournamentRunResult) -> None:
        assert result.config.seed is not None
        self.arena_setup_screen.show_last_seed(result.config.seed)
        self.arena_results_screen.show_result(result)
        self.replace(self.arena_results_screen)

    def watch_arena(self, config: SimulationConfig) -> None:
        self.push(self.arena_watch_screen)
        self.arena_watch_screen.start(config)

    def closeEvent(self, event: QCloseEvent) -> None:
        """Quitting closes every table first: a running tournament asks, and
        staying at it cancels the quit."""
        if self.settings_dialog is not None:
            self.settings_dialog.close()

        if not self.close_all_tables():
            event.ignore()
            return

        self.playground.dispose()
        self.replayer_ground.dispose()

        # Never leave worker processes behind.
        self.arena_progress_screen.cancel()
        self.arena_progress_screen.wait()
        self.arena_watch_screen.stop()
        self.equity_screen.stop()
        self.trainer_quiz_screen.stop()  # A quiz left midway is saved.
        close_guide()
        super().closeEvent(event)
