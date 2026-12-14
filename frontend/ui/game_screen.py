"""The game screen: table, action panel and hand history.

The screen never runs a blocking game loop. Each bot action or street is one
short step triggered by a timer, and the human acts through the action panel.
"""

import math
import time
from collections.abc import Collection, Mapping
from typing import Protocol

from PySide6.QtCore import QEvent, QObject, QRect, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QActionGroup, QResizeEvent
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from backend.application.action_clock import (
    WARNING_SECONDS,
    ActionClock,
    ClockPreset,
    TimeSource,
    record_timeout,
    timeout_action,
)
from backend.application.bankroll import GameAccount, TransactionType
from backend.application.cash_rules import BuyInRange
from backend.application.controllers import HumanController, PlayerController
from backend.application.game import PokerGame
from backend.application.game_modes import betting_short_label
from backend.application.profile import BotCards
from backend.bots.factory import BOT_TYPES
from backend.poker_engine.actions import Action
from backend.poker_engine.betting import IllegalActionError, get_legal_actions
from backend.poker_engine.models import ActionEvent, Hand, Player
from backend.poker_engine.session import GameSession
from frontend import theme
from frontend.components.action_panel import ActionPanel
from frontend.components.hand_history import HandHistoryView, Tone
from frontend.components.seat_widget import SeatHighlight, SeatState
from frontend.components.table_widget import TableState, TableWidget
from frontend.formatting import (
    describe_result,
    format_amount,
    format_cards,
    format_chips,
)
from frontend.guide import BOT_GUIDES
from frontend.keybindings import KEYMAP
from frontend.pacing import DEFAULT_TABLE_SPEED, TABLE_SPEEDS, table_speed
from frontend.runout import (
    RunoutEquity,
    is_running_out,
    revealed_names,
    runout_delay_ms,
)
from frontend.sounds import Sound, SoundPlayer, action_sound

CLOCK_TICK_MS = 100
CLOCK_BAR_STEPS = 1000
CLOCK_COLORS = {"normal": "#3ddc84", "warning": "#f2a33a", "bank": "#5aa9f2"}
HISTORY_WIDTH = 290
COLUMN_SPACING = 14
SIDE_MARGIN = 16
MARGINS = (SIDE_MARGIN, 12, SIDE_MARGIN, 16)
COMPACT_MARGINS = (8, 6, 8, 8)
PANEL_MARGINS = (16, 12, 16, 12)
COMPACT_PANEL_MARGINS = (10, 6, 10, 6)
BOTTOM_HEIGHT = 84
COMPACT_BOTTOM_HEIGHT = 58
TABLE_SPACING = 14
COMPACT_TABLE_SPACING = 6
BUTTON_HEIGHT = 48
COMPACT_BUTTON_HEIGHT = 36
COMPACT_BUTTON_RATIO = 0.7
"""A compact table's big buttons: this share of their usual width."""
COMPACT_WIDTH = 900
COMPACT_HEIGHT = 620
"""Smaller than this (several tables at once), the table is compact: smaller
margins and buttons, and its secondary controls move to the ⋯ menu, so the
table itself keeps the room."""
OVERLAY_PADDING = 8
"""Around the hand history when it shows over the table (multi-tabling)."""


class TableGame(Protocol):
    """A game played step by step at one table: ``PokerGame`` or ``Tournament``."""

    session: GameSession
    hand: Hand | None

    @property
    def controllers(self) -> Mapping[str, PlayerController]: ...

    @property
    def is_hand_in_progress(self) -> bool: ...

    @property
    def is_waiting_for_human(self) -> bool: ...

    def start_hand(self) -> Hand: ...

    def step(self) -> ActionEvent | None: ...


def bot_styles(controllers: Mapping[str, PlayerController]) -> dict[str, str]:
    """The play style of every bot, by name, as the table shows it."""
    return {
        name: BOT_TYPES[controller.style].label
        for name, controller in controllers.items()
        if controller.style in BOT_TYPES
    }


STYLE_TIP_WIDTH = 300
"""Pixels: the explanation of a play style wraps to this width."""


def bot_style_tip(label: str) -> str:
    """What a play style means and how to play against it, for the ⓘ next to
    a bot's style at the table (V3.3); "" for an unknown style."""
    key = next((key for key, bot in BOT_TYPES.items() if bot.label == label), None)

    if key is None:
        return ""

    guide = BOT_GUIDES.get(key)
    lines = [f"<b>{label}</b>"]

    if guide is not None:
        lines[0] += f" — {guide.nickname}"

    lines.append(BOT_TYPES[key].description)

    if guide is not None:
        lines.append(f"<b>How to beat it:</b> {guide.how_to_beat}")

    lines.append("<i>More in the Guide, under Bot styles.</i>")
    body = "<br><br>".join(lines)

    return f'<table width="{STYLE_TIP_WIDTH}"><tr><td>{body}</td></tr></table>'


def hand_big_blind(hand: Hand) -> int:
    """The big blind a hand is played with (the level's, in a tournament)."""
    if hand.blind_level is not None:
        return hand.blind_level.big_blind

    return hand.min_bet


def player_status(player: Player, hand: Hand, big_blind: int | None = None) -> str:
    """Return the short status line shown under a player's stack.

    Amounts are in big blinds of ``big_blind`` when it is set.
    """
    if player.is_eliminated:
        return "Out"

    if hand.finished and player.name in hand.payouts:
        return f"Wins {format_amount(hand.payouts[player.name], big_blind)}"

    if player.folded:
        return "Folded"

    if player.all_in:
        return "All-in"

    return player.position or ""


def build_table_state(
    hand: Hand,
    human_name: str | None,
    show_all_cards: bool = False,
    in_big_blinds: bool = False,
    equities: Mapping[str, str] | None = None,
    hidden: Collection[str] = (),
    bot_cards: BotCards = BotCards.SHOWDOWN,
    styles: Mapping[str, str] | None = None,
) -> TableState:
    """Translate the engine state into what the table displays.

    Seats are rotated so the human sits at the bottom; a spectator (no human)
    sees the first seat at the bottom. Other players' cards stay face down
    unless they reached the showdown or the betting is over (an all-in
    called), or ``show_all_cards`` is set. ``bot_cards`` may show them
    earlier: once the hand is over, or always. With ``in_big_blinds``,
    amounts are shown in big blinds of the hand. ``equities`` adds each
    player's chance of winning to their status during the run-out. The cards
    of the ``hidden`` players (nobody saw them) always stay face down.
    ``styles`` shows the play styles of the bots under their names.
    """
    big_blind = hand_big_blind(hand) if in_big_blinds else None
    show_others = (
        show_all_cards
        or bot_cards == BotCards.ALWAYS
        or (bot_cards == BotCards.HAND_END and hand.finished)
    )
    revealed = revealed_names(hand)
    equities = equities or {}
    styles = styles or {}
    players = hand.table.players
    human_index = next((i for i, p in enumerate(players) if p.name == human_name), 0)
    ordered = players[human_index:] + players[:human_index]

    seats = []

    for player in ordered:
        if hand.finished and player.name in hand.payouts:
            highlight = SeatHighlight.WINNER
        elif player is hand.current_player:
            highlight = SeatHighlight.ACTING
        else:
            highlight = SeatHighlight.NONE

        shows_cards = player.name not in hidden and (
            show_others
            or player.name == human_name
            or player.name in hand.showdown_evaluations
            or player.name in revealed
        )
        status = player_status(player, hand, big_blind)

        if player.name in equities:
            equity = equities[player.name]
            status = f"{status} · {equity}" if status else equity

        seats.append(
            SeatState(
                name=player.name,
                stack=player.stack,
                cards=tuple(player.hand),
                cards_face_up=shows_cards,
                status=status,
                highlight=highlight,
                dimmed=player.folded,
                big_blind=big_blind,
                style=styles.get(player.name, ""),
                style_tip=bot_style_tip(styles.get(player.name, "")),
            )
        )

    return TableState(
        seats=tuple(seats),
        bets=tuple(player.current_bet for player in ordered),
        dealer_seat=ordered.index(hand.table.dealer),
        community_cards=tuple(hand.community_cards),
        pot=hand.pot,
        big_blind=big_blind,
    )


class GameScreen(QWidget):
    """Plays a game and displays its state."""

    menu_requested = Signal()
    show_in_big_blinds_changed = Signal(bool)
    """Emitted when the user switches between chips and big blinds."""
    show_bot_styles_changed = Signal(bool)
    """Emitted when the user shows or hides the bots' play styles."""
    speed_changed = Signal(str)
    """Emitted with the speed the user picked (see ``frontend.pacing``)."""
    auto_next_hand_changed = Signal(bool)
    history_shown_changed = Signal(bool)
    """Emitted when the user shows or hides the hand history."""
    tile_requested = Signal()
    replay_requested = Signal()
    """The user wants to replay the last hand (in a window of its own)."""
    """Arrange every open table side by side (multi-tabling)."""
    your_turn_changed = Signal(bool)
    """True when the table starts waiting for your decision, False once it
    no longer does (you acted, the table paused or stopped)."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        speed = table_speed(DEFAULT_TABLE_SPEED)
        self.step_delay_ms = speed.action_delay_ms
        """Before each bot action or street."""
        self.hand_pause_ms = speed.hand_pause_ms
        """The result shown before the next hand starts on its own."""
        self._next_hand_due = False
        """A hand is over and the next one may start on its own."""
        self._game: TableGame | None = None
        self._human_name = ""
        self._logged_street_count = 0
        self._reveal_logged = False
        self._runout_equity = RunoutEquity()
        self.runout_equity_shown = True
        """Each player's chance of winning once the cards are turned face up
        after an all-in (the setting, V3.4.4)."""
        self.action_clock: ActionClock | None = None
        self.clock_time_source: TimeSource = time.monotonic
        """Where the action clock reads the time (a fake one in tests)."""
        self._clock_counted_hand: Hand | None = None
        self.paused = False
        self.account: GameAccount | None = None
        """The cash game's money in the bankroll (None: not paid for)."""
        self.sounds = SoundPlayer()
        """Silent until the main window gives the application's player."""
        self.turn_alert = True
        """A sound when it is your turn."""
        self._alerted_turn: tuple[Hand, int] | None = None
        self.bot_cards = BotCards.SHOWDOWN
        """When you see the bots' cards (the display only)."""
        self.your_turn = False
        """The table waits for your decision (see ``your_turn_changed``)."""

        self._step_timer = QTimer(self)
        self._step_timer.setSingleShot(True)
        self._step_timer.timeout.connect(self._play_step)
        self._action_clock_timer = QTimer(self)
        """Refreshes the action clock's bar and detects a time out."""
        self._action_clock_timer.setInterval(CLOCK_TICK_MS)
        self._action_clock_timer.timeout.connect(self._on_clock_tick)
        self._next_hand_timer = QTimer(self)
        self._next_hand_timer.setSingleShot(True)
        self._next_hand_timer.timeout.connect(self._on_next_hand_timer)

        self.pause_button = QPushButton("Pause")
        self.pause_button.setObjectName("small")
        KEYMAP.tooltip(
            self.pause_button, "table.pause", "Freezes the clocks and the table"
        )
        self.pause_button.clicked.connect(self.toggle_pause)

        self.speed_combo = QComboBox()
        self.speed_combo.setToolTip(
            "Speed: how fast the bots act and the next hand comes."
        )

        for table_speed_choice in TABLE_SPEEDS:
            self.speed_combo.addItem(table_speed_choice.name, table_speed_choice.name)

        self.speed_combo.setCurrentIndex(self.speed_combo.findData(speed.name))
        self.speed_combo.activated.connect(self._on_speed_chosen)
        self.auto_next_check = QCheckBox("Auto next hand")
        self.auto_next_check.setToolTip("Deal the next hand on its own.")
        self.auto_next_check.setChecked(True)
        self.auto_next_check.toggled.connect(self._on_auto_next_toggled)

        self.clock_bar = QProgressBar()
        self.clock_bar.setRange(0, CLOCK_BAR_STEPS)
        self.clock_bar.setFixedHeight(16)
        self.clock_bar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.clock_bar.hide()

        self.info_label = QLabel()
        self.info_label.setObjectName("sectionTitle")
        # Cut rather than widen the window when the top bar is full.
        self.info_label.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        self.tile_button = QPushButton("Tile")
        self.tile_button.setObjectName("small")
        KEYMAP.tooltip(
            self.tile_button, "tile", "Arrange every open table side by side"
        )
        self.tile_button.clicked.connect(self.tile_requested)
        self.replay_button = QPushButton("Replay")
        self.replay_button.setObjectName("small")
        KEYMAP.tooltip(
            self.replay_button,
            "table.replay",
            "Replay the last hand in the replayer window; the table goes on",
        )
        self.replay_button.setEnabled(False)
        self.replay_button.clicked.connect(self.replay_requested)
        self.history_button = QPushButton("History")
        self.history_button.setObjectName("toggle")
        self.history_button.setCheckable(True)
        self.history_button.setChecked(True)
        self.history_button.setToolTip("Show or hide the hand history.")
        self.history_button.clicked.connect(self._on_history_clicked)
        self._history_wanted = True
        """The setting: the history beside the table, when it is alone."""
        self._history_overlay = False
        """Several tables are open: the history shows over the table."""
        self._overlay_open = False
        """This table's history shows over it (hidden by default)."""
        self.compact = False
        """A small table (multi-tabling): see ``COMPACT_WIDTH``."""
        self.more_menu = QMenu(self)
        self.more_menu.aboutToShow.connect(self._fill_more_menu)
        self.more_button = QPushButton("⋯")
        self.more_button.setObjectName("small")
        self.more_button.setToolTip(
            "Speed, Auto next hand, Show in BB, Styles, Tile and Replay."
        )
        self.more_button.setMenu(self.more_menu)
        self.more_button.hide()
        self.menu_button = QPushButton("Menu")
        self.menu_button.setObjectName("small")
        self.menu_button.clicked.connect(self._on_menu_clicked)
        self.big_blinds_check = QCheckBox("Show in BB")
        self.big_blinds_check.setToolTip("Show stacks, bets and the pot in big blinds.")
        self.big_blinds_check.toggled.connect(self._on_big_blinds_toggled)
        self.styles_check = QCheckBox("Styles")
        self.styles_check.setToolTip(
            "Show each bot's play style under its name (can you spot them?)."
        )
        self.styles_check.toggled.connect(self._on_styles_toggled)

        self.table_widget = TableWidget()
        self.action_panel = ActionPanel()
        self.action_panel.action_chosen.connect(self._on_action_chosen)

        self.result_label = QLabel()
        self.result_label.setObjectName("resultText")
        self.result_label.setWordWrap(True)
        self.next_hand_button = QPushButton("Next hand")
        self.next_hand_button.setObjectName("primary")
        self.next_hand_button.clicked.connect(self._start_next_hand)
        self.rebuy_button = QPushButton("Rebuy")
        self.rebuy_button.setObjectName("accent")
        self.rebuy_button.clicked.connect(self._on_rebuy_clicked)
        self.rebuy_spin = QSpinBox()
        self.rebuy_spin.setToolTip("The rebuy: from the minimum to the maximum buy-in.")
        self.rebuy_spin.setMinimumHeight(48)
        self.rebuy_spin.valueChanged.connect(self._show_rebuy_amount)
        self.top_up_button = QPushButton("Top up")
        self.top_up_button.setObjectName("accent")
        self.top_up_button.setToolTip(
            "Back to the maximum buy-in for the next hand, paid from the bankroll."
        )
        self.top_up_button.clicked.connect(self.top_up)
        self.auto_top_up = False
        """Top up to the maximum buy-in before every hand (cash games)."""
        self.top_up_button.hide()  # Shown between hands, when it applies.
        self.rebuy_spin.hide()

        self.history_view = HandHistoryView()
        self.history_view.setFixedWidth(HISTORY_WIDTH)

        self.bottom_stack = QStackedWidget()
        self.bottom_stack.addWidget(self.action_panel)
        self.bottom_stack.addWidget(self._build_result_page())
        self.bottom_stack.setFixedHeight(BOTTOM_HEIGHT)

        self._build_layout()

    def _build_result_page(self) -> QWidget:
        page = QWidget()
        layout = QHBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        layout.addWidget(self.result_label, stretch=1)
        layout.addWidget(self.top_up_button)
        layout.addWidget(self.rebuy_spin)
        layout.addWidget(self.rebuy_button)
        layout.addWidget(self.next_hand_button)

        for button in (self.top_up_button, self.rebuy_button, self.next_hand_button):
            button.setMinimumHeight(48)
            button.setMinimumWidth(150)

        return page

    def _build_layout(self) -> None:
        top_bar = QHBoxLayout()
        top_bar.addSpacing(theme.SETTINGS_BUTTON_ROOM)
        top_bar.addWidget(self.info_label, stretch=1)
        top_bar.addWidget(self.speed_combo)
        top_bar.addWidget(self.auto_next_check)
        top_bar.addWidget(self.big_blinds_check)
        top_bar.addWidget(self.styles_check)
        top_bar.addWidget(self.pause_button)
        top_bar.addWidget(self.tile_button)
        top_bar.addWidget(self.replay_button)
        top_bar.addWidget(self.menu_button)
        top_bar.addWidget(self.history_button)
        top_bar.addWidget(self.more_button)

        bottom_panel = QFrame()
        bottom_panel.setObjectName("panel")
        self.bottom_panel = bottom_panel
        bottom_layout = QVBoxLayout(bottom_panel)
        self.bottom_layout = bottom_layout
        bottom_layout.setContentsMargins(*PANEL_MARGINS)
        bottom_layout.addWidget(self.clock_bar)
        bottom_layout.addWidget(self.bottom_stack)

        left_layout = QVBoxLayout()
        left_layout.setSpacing(TABLE_SPACING)
        self.left_layout = left_layout
        """Table and bottom panel; subclasses insert above the table."""
        left_layout.addWidget(self.table_widget, stretch=1)
        left_layout.addWidget(bottom_panel)

        history_title = QLabel("HAND HISTORY")
        history_title.setObjectName("sectionTitle")
        self.history_panel = QWidget()
        self.history_panel.setObjectName("historyPanel")
        self.history_panel.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        right_layout = QVBoxLayout(self.history_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.addWidget(history_title)
        right_layout.addWidget(self.history_view, stretch=1)

        columns = QHBoxLayout()
        self.columns = columns
        columns.setSpacing(COLUMN_SPACING)
        columns.addLayout(left_layout, stretch=1)
        columns.addWidget(self.history_panel)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(*MARGINS)
        layout.addLayout(top_bar)
        layout.addLayout(columns, stretch=1)

        # The history over the table follows the table's room.
        bottom_panel.installEventFilter(self)
        self.table_widget.installEventFilter(self)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self.set_compact(self.width() < COMPACT_WIDTH or self.height() < COMPACT_HEIGHT)
        self._show_history_panel()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if event.type() in (QEvent.Type.Resize, QEvent.Type.Move) and (
            self._history_overlay
        ):
            self._place_history_overlay()

        return super().eventFilter(watched, event)

    # --- Compact (several tables at once) -------------------------------------

    @property
    def secondary_controls(self) -> tuple[QWidget, ...]:
        """What a compact table moves to its ⋯ menu."""
        return (
            self.speed_combo,
            self.auto_next_check,
            self.big_blinds_check,
            self.styles_check,
            self.tile_button,
            self.replay_button,
        )

    def set_compact(self, compact: bool) -> None:
        """Smaller margins and buttons, the secondary controls in the ⋯
        menu: the table keeps its room in a small window."""
        if compact == self.compact:
            return

        self.compact = compact

        for widget in self.secondary_controls:
            widget.setVisible(not compact)

        self.more_button.setVisible(compact)
        layout = self.layout()
        assert layout is not None
        layout.setContentsMargins(*(COMPACT_MARGINS if compact else MARGINS))
        self.bottom_layout.setContentsMargins(
            *(COMPACT_PANEL_MARGINS if compact else PANEL_MARGINS)
        )
        self.bottom_stack.setFixedHeight(
            COMPACT_BOTTOM_HEIGHT if compact else BOTTOM_HEIGHT
        )
        self.left_layout.setSpacing(COMPACT_TABLE_SPACING if compact else TABLE_SPACING)
        height = COMPACT_BUTTON_HEIGHT if compact else BUTTON_HEIGHT

        for widget in self.bottom_stack.findChildren(QWidget):
            if not isinstance(widget, QPushButton | QSpinBox):
                continue

            if widget.objectName() == "small":
                continue  # The bet presets: small already.

            if widget.minimumHeight() in (BUTTON_HEIGHT, COMPACT_BUTTON_HEIGHT):
                widget.setMinimumHeight(height)

            normal = widget.property("normalMinWidth")

            if normal is None:
                normal = widget.minimumWidth()
                widget.setProperty("normalMinWidth", normal)

            widget.setMinimumWidth(
                round(normal * COMPACT_BUTTON_RATIO) if compact else normal
            )

    def _fill_more_menu(self) -> None:
        """The compact table's secondary controls, as they stand."""
        menu = self.more_menu
        menu.clear()
        speeds = menu.addMenu("Speed")
        group = QActionGroup(speeds)

        for index in range(self.speed_combo.count()):
            action = QAction(self.speed_combo.itemText(index), speeds)
            action.setCheckable(True)
            action.setChecked(index == self.speed_combo.currentIndex())
            action.triggered.connect(lambda _=False, i=index: self._choose_speed(i))
            group.addAction(action)
            speeds.addAction(action)

        for check in (self.auto_next_check, self.big_blinds_check, self.styles_check):
            action = menu.addAction(check.text())
            action.setCheckable(True)
            action.setChecked(check.isChecked())
            action.toggled.connect(check.setChecked)

        menu.addSeparator()

        for button in (self.tile_button, self.replay_button):
            action = menu.addAction(button.text())
            action.setEnabled(button.isEnabled())
            action.triggered.connect(button.click)

    def _choose_speed(self, index: int) -> None:
        self.speed_combo.setCurrentIndex(index)
        self._on_speed_chosen(index)

    # --- Hand history -----------------------------------------------------------

    @property
    def history_shown(self) -> bool:
        """The user wants the history (it still hides in a narrow window)."""
        return self._history_wanted

    def set_history_shown(self, shown: bool) -> None:
        """Show or hide the hand history, without emitting the change."""
        self._history_wanted = shown
        self._show_history_panel()

    @property
    def history_overlay(self) -> bool:
        """The history shows over the table (several tables are open)."""
        return self._history_overlay

    @property
    def overlay_open(self) -> bool:
        return self._overlay_open

    def set_history_overlay(self, overlay: bool) -> None:
        """Several tables at once: the history shows over this table's right
        side, hidden until you ask for it, rather than take room beside it.
        Back to one table, it shows beside it again, as the setting says."""
        if overlay == self._history_overlay:
            return

        self._history_overlay = overlay
        self._overlay_open = False
        panel = self.history_panel
        layout = panel.layout()
        assert layout is not None

        if overlay:
            self.columns.removeWidget(panel)
            pad = OVERLAY_PADDING
            layout.setContentsMargins(pad, pad, pad, pad)
        else:
            layout.setContentsMargins(0, 0, 0, 0)
            self.columns.addWidget(panel)

        panel.setProperty("overlay", overlay)
        panel.style().unpolish(panel)
        panel.style().polish(panel)
        self._show_history_panel()

    def _on_history_clicked(self) -> None:
        if self._history_overlay:
            self._overlay_open = not self._overlay_open
            self._show_history_panel()
            return

        self.set_history_shown(not self._history_wanted)
        self.history_shown_changed.emit(self._history_wanted)

    def history_overlay_rect(self) -> QRect:
        """Over the table's right side, from the top of the table to the
        action panel."""
        room = self.columns.geometry()
        bottom = self.bottom_panel.geometry().top() - COLUMN_SPACING // 2
        width = min(HISTORY_WIDTH + 2 * OVERLAY_PADDING, room.width())

        return QRect(
            room.right() + 1 - width,
            room.top(),
            width,
            max(0, bottom - room.top()),
        )

    def _place_history_overlay(self) -> None:
        if self._history_overlay and self._overlay_open:
            self.history_panel.setGeometry(self.history_overlay_rect())
            self.history_panel.raise_()

    @property
    def history_min_width(self) -> int:
        """The width from which the table and its controls still fit beside
        the hand history."""
        table_column = self.left_layout.minimumSize().width()

        return 2 * SIDE_MARGIN + table_column + COLUMN_SPACING + HISTORY_WIDTH

    def _show_history_panel(self) -> None:
        if self._history_overlay:
            self.history_panel.setVisible(self._overlay_open)
            self.history_button.setChecked(self._overlay_open)
            self.history_button.setEnabled(True)
            self.history_button.setToolTip(
                "Show or hide this table's hand history, over the table."
            )
            self._place_history_overlay()
            return

        room = self.width() >= self.history_min_width
        self.history_panel.setVisible(self._history_wanted and room)
        self.history_button.setChecked(self._history_wanted)
        self.history_button.setEnabled(room)
        self.history_button.setToolTip(
            "Show or hide the hand history."
            if room
            else "The window is too narrow for the hand history."
        )

    # ------------------------------------------------------------------
    # Game flow
    # ------------------------------------------------------------------

    @property
    def game(self) -> TableGame | None:
        return self._game

    @property
    def human_name(self) -> str:
        return self._human_name

    def _update_replay_button(self) -> None:
        """Replay is offered once a hand of the game is over."""
        game = self._game
        self.replay_button.setEnabled(
            game is not None and any(hand.finished for hand in game.session.hands)
        )

    @property
    def show_in_big_blinds(self) -> bool:
        return self.big_blinds_check.isChecked()

    def set_show_in_big_blinds(self, enabled: bool) -> None:
        """Show amounts in big blinds or chips, without emitting the change."""
        self.big_blinds_check.blockSignals(True)
        self.big_blinds_check.setChecked(enabled)
        self.big_blinds_check.blockSignals(False)
        self._refresh_amounts()

    def _on_big_blinds_toggled(self, enabled: bool) -> None:
        self._refresh_amounts()
        self.show_in_big_blinds_changed.emit(enabled)

    @property
    def show_bot_styles(self) -> bool:
        return self.styles_check.isChecked()

    def set_show_bot_styles(self, shown: bool) -> None:
        """Show or hide the bots' play styles, without emitting the change."""
        self.styles_check.blockSignals(True)
        self.styles_check.setChecked(shown)
        self.styles_check.blockSignals(False)
        self._refresh_amounts()

    def _on_styles_toggled(self, shown: bool) -> None:
        self._refresh_amounts()
        self.show_bot_styles_changed.emit(shown)

    def table_styles(self) -> dict[str, str]:
        """The play styles to show at the table: none unless asked for."""
        if not self.show_bot_styles or self._game is None:
            return {}

        return bot_styles(self._game.controllers)

    def _refresh_amounts(self) -> None:
        """Redraw the table and the action panel in the current unit."""
        hand = self._game.hand if self._game is not None else None

        if hand is None:
            self.action_panel.set_big_blind(None)
            return

        self._render_table(hand)
        self.action_panel.set_big_blind(
            hand_big_blind(hand) if self.show_in_big_blinds else None
        )

    # --- Speed and next hand ------------------------------------------------------

    @property
    def speed(self) -> str:
        return self.speed_combo.currentData()

    def set_speed(self, name: str) -> None:
        """Use a table speed, without emitting the change."""
        speed = table_speed(name)
        self.speed_combo.setCurrentIndex(self.speed_combo.findData(speed.name))
        self.step_delay_ms = speed.action_delay_ms
        self.hand_pause_ms = speed.hand_pause_ms

    def _on_speed_chosen(self, index: int) -> None:
        name = self.speed_combo.itemData(index)
        self.set_speed(name)
        self.speed_changed.emit(name)

    @property
    def auto_next_hand(self) -> bool:
        return self.auto_next_check.isChecked()

    def set_auto_next_hand(self, enabled: bool) -> None:
        """Deal the next hand on its own or not, without emitting the change."""
        self.auto_next_check.blockSignals(True)
        self.auto_next_check.setChecked(enabled)
        self.auto_next_check.blockSignals(False)
        self._restart_next_hand_timer()

    def _on_auto_next_toggled(self, enabled: bool) -> None:
        self._restart_next_hand_timer()
        self.auto_next_hand_changed.emit(enabled)

    def _schedule_next_hand(self) -> None:
        """The next hand may start on its own, after the result is shown."""
        self._next_hand_due = True
        self._restart_next_hand_timer()

    def _cancel_next_hand(self) -> None:
        self._next_hand_due = False
        self._next_hand_timer.stop()

    def _restart_next_hand_timer(self) -> None:
        if self._next_hand_due and self.auto_next_hand and not self.paused:
            self._next_hand_timer.start(self.hand_pause_ms)
        else:
            self._next_hand_timer.stop()

    def _on_next_hand_timer(self) -> None:
        if self._game is None or self.paused or not self._next_hand_due:
            return

        self._next_hand_due = False
        self._start_next_hand()

    def set_runout_equity(self, shown: bool) -> None:
        """Show the chances of winning after an all-in, or not."""
        if shown != self.runout_equity_shown:
            self.runout_equity_shown = shown
            self._refresh_amounts()

    def set_bot_cards(self, bot_cards: BotCards) -> None:
        """Show the bots' cards at showdown, at the end of the hand or always."""
        self.bot_cards = bot_cards
        self._refresh_amounts()

    def _render_table(self, hand: Hand) -> None:
        self.table_widget.set_state(
            build_table_state(
                hand,
                self._human_name,
                in_big_blinds=self.show_in_big_blinds,
                equities=(
                    self._runout_equity.texts(hand) if self.runout_equity_shown else {}
                ),
                bot_cards=self.bot_cards,
                styles=self.table_styles(),
            )
        )

    def start_game(
        self,
        game: TableGame,
        human_name: str,
        clock: ClockPreset | None = None,
        account: GameAccount | None = None,
    ) -> None:
        """Start playing a new game with the given human player.

        ``clock`` gives the human a time to act and a time bank (None: no
        clock). ``account`` is the cash game's money in the bankroll: its
        stack behind is kept up to date and cashed out when the game stops.
        """
        if not isinstance(game.controllers.get(human_name), HumanController):
            raise ValueError(f"{human_name} is not controlled by a human.")

        self._step_timer.stop()
        self._game = game
        self._human_name = human_name
        self.account = account
        self._set_clock(clock)
        self.history_view.clear()
        self.history_view.hero = human_name
        self._update_replay_button()
        self._start_next_hand()

    def stop(self) -> None:
        """Stop the game in progress, if any; a cash game is cashed out."""
        self._step_timer.stop()
        self._cancel_next_hand()
        self._stop_clock_display()

        if self.account is not None and self._game is not None:
            # Chips already in the pot stay there, as with a fold.
            self.account.cash_out(self._human_player().stack)

        self.account = None
        self._game = None
        self._update_your_turn()
        self._update_replay_button()

    def _set_clock(self, preset: ClockPreset | None) -> None:
        """Give the human a fresh action clock (or none), and reset Pause."""
        self.action_clock = (
            ActionClock(preset, self.clock_time_source) if preset is not None else None
        )
        self._clock_counted_hand = None
        self.paused = False
        self.pause_button.setText("Pause")

    # --- Pause ------------------------------------------------------------------

    def toggle_pause(self) -> None:
        """Freeze (or restart) the clocks and the table."""
        if self._game is None:
            return

        self.paused = not self.paused
        self.pause_button.setText("Resume" if self.paused else "Pause")
        self._on_pause_changed()

    def _on_pause_changed(self) -> None:
        clock = self.action_clock
        game = self._require_game()

        self._restart_next_hand_timer()

        if self.paused:
            self._step_timer.stop()
            self._action_clock_timer.stop()

            if clock is not None:
                clock.pause()

            if game.is_waiting_for_human:
                self.action_panel.set_legal_actions(
                    (), pot=0, current_bet=0, player_bet=0
                )

            self._update_your_turn()
            return

        if clock is not None:
            clock.resume()

        if game.is_hand_in_progress:
            self._after_step()

    # --- Action clock -----------------------------------------------------------

    def _on_clock_tick(self) -> None:
        clock = self.action_clock

        if clock is None or not clock.is_turn_running or self.paused:
            self._action_clock_timer.stop()
            return

        if clock.is_expired:
            self._on_time_out()
        else:
            self._update_clock_bar()

    def _on_time_out(self) -> None:
        """Both the time to act and the time bank ran out: the hand is dead."""
        hand = self._require_hand()
        legal_actions = get_legal_actions(player=self._human_player(), hand=hand)
        self._play_human_action(timeout_action(legal_actions), timed_out=True)

    def _start_clock_display(self) -> None:
        clock = self.action_clock

        if clock is None:
            return

        if not clock.is_turn_running:
            clock.start_turn()

        self.clock_bar.show()
        self._update_clock_bar()
        self._action_clock_timer.start()

    def _stop_clock_display(self) -> None:
        self._action_clock_timer.stop()
        self.clock_bar.hide()

    def _update_clock_bar(self) -> None:
        clock = self.action_clock

        if clock is None:
            return

        if clock.is_in_time_bank:
            left = clock.time_bank_left()
            total = clock.time_bank
            text = f"Time bank  {math.ceil(left)} s"
            state = "bank"
        else:
            left = clock.time_to_act_left()
            total = clock.preset.time_to_act
            text = f"{math.ceil(left)} s"
            state = "warning" if left <= WARNING_SECONDS else "normal"

        self.clock_bar.setValue(round(CLOCK_BAR_STEPS * left / total) if total else 0)
        self.clock_bar.setFormat(text)
        self.clock_bar.setProperty("state", state)
        self.clock_bar.setStyleSheet(
            f"QProgressBar::chunk {{ background-color: {CLOCK_COLORS[state]}; }}"
        )

    # --- Hands ------------------------------------------------------------------

    def _start_next_hand(self) -> None:
        if self.paused:
            return

        game = self._require_game()
        self._cancel_next_hand()

        if game.is_hand_in_progress:  # Already dealt (button and timer both).
            return

        if self.auto_top_up:
            self.top_up()

        hand = game.start_hand()
        level = game.session.blind_level
        self.sounds.play(Sound.DEAL)

        self._logged_street_count = 0
        self._reveal_logged = False
        self.info_label.setText(
            f"HAND #{game.session.hand_number}   ·   "
            f"{betting_short_label(game.session.config.betting)}   ·   "
            f"BLINDS {level.describe()}"
        )
        history = self.history_view
        history.start_hand(game.session.hand_number, level.describe())

        for event in hand.actions:  # The antes and blinds.
            history.add_action(event)

        human = self._human_player()

        if human.hand and not human.is_eliminated:  # Out of a tournament: none.
            history.add_section(
                "Your cards", human.hand, line=f"Your cards: {format_cards(human.hand)}"
            )

        history.add_section("Pre-flop")
        self._after_step()

    def _play_step(self) -> None:
        """Play one bot action or deal one street."""
        game = self._game

        if game is None or not game.is_hand_in_progress or game.is_waiting_for_human:
            return

        event = game.step()

        if event is not None:
            self.history_view.add_action(event)
            self._play_action_sound(event)

        self._after_step()

    def _after_step(self) -> None:
        """Refresh the display and arrange for the next step."""
        game = self._require_game()
        hand = self._require_hand()

        self._log_new_streets(hand)
        self._log_reveal(hand)
        self._refresh_amounts()

        if self.account is not None:
            self.account.update_stack(self._human_player().stack)

        if not self.paused:
            if hand.finished:
                self._count_hand_for_clock(hand)
                self._show_hand_result(hand)
            elif game.is_waiting_for_human:
                self._enable_human_actions(hand)
            else:
                self._disable_human_actions()
                self._step_timer.start(self._next_step_delay(hand))

        self._update_your_turn()
        self._update_replay_button()

    def _update_your_turn(self) -> None:
        """Tell whether the table now waits for you, when that changes."""
        game = self._game
        waiting = (
            game is not None
            and not self.paused
            and game.is_hand_in_progress
            and game.is_waiting_for_human
        )

        if waiting != self.your_turn:
            self.your_turn = waiting
            self.your_turn_changed.emit(waiting)

    def _next_step_delay(self, hand: Hand) -> int:
        """Each street of a run-out is dealt a little slower than an action."""
        if is_running_out(hand) and hand.current_player is None:
            return runout_delay_ms(self.step_delay_ms)

        return self.step_delay_ms

    def _log_reveal(self, hand: Hand) -> None:
        """Log the cards turned face up once the betting is over."""
        if self._reveal_logged or hand.revealed_after_action is None:
            return

        self._reveal_logged = True
        self.history_view.add_section("Cards revealed", line="*** Cards revealed ***")

        for player in hand.table.players:
            if player.is_active and player.hand:
                self.history_view.add_cards(
                    player.name,
                    player.hand,
                    "",
                    line=f"{player.name}: {format_cards(player.hand)}",
                )

    def _count_hand_for_clock(self, hand: Hand) -> None:
        """Count each finished hand once, for the time bank's top-ups."""
        if self.action_clock is not None and self._clock_counted_hand is not hand:
            self._clock_counted_hand = hand
            self.action_clock.on_hand_finished()

    def _enable_human_actions(self, hand: Hand) -> None:
        human = self._human_player()
        turn = (hand, len(hand.actions))

        if self.turn_alert and self._alerted_turn != turn:
            self.sounds.play(Sound.TURN)

        self._alerted_turn = turn

        self.bottom_stack.setCurrentWidget(self.action_panel)
        self.action_panel.set_legal_actions(
            get_legal_actions(player=human, hand=hand),
            pot=hand.pot,
            current_bet=hand.current_bet,
            player_bet=human.current_bet,
        )
        self._start_clock_display()

    def _disable_human_actions(self) -> None:
        self.bottom_stack.setCurrentWidget(self.action_panel)
        self.action_panel.set_legal_actions((), pot=0, current_bet=0, player_bet=0)
        self._stop_clock_display()

    def _on_action_chosen(self, action: Action) -> None:
        self._play_human_action(action)

    def _play_human_action(self, action: Action, timed_out: bool = False) -> None:
        """Play the human's decision; ``timed_out`` when the clock decided."""
        game = self._game

        if game is None or not game.is_waiting_for_human or self.paused:
            return

        hand = self._require_hand()
        controller = game.controllers[self._human_name]
        assert isinstance(controller, HumanController)
        controller.submit(action)

        try:
            event = game.step()
        except IllegalActionError as error:
            # The panel only offers legal actions, so this is unexpected:
            # report it and let the player choose again.
            self._log(f"Action refused: {error}", Tone.ALERT)
            self._after_step()
            return

        if self.action_clock is not None:
            self.action_clock.end_turn()

        self._stop_clock_display()

        if event is not None and timed_out:
            record_timeout(hand, event)
            self.history_view.add_action(event, prefix="ran out of time — ")
        elif event is not None:
            self.history_view.add_action(event)

        if event is not None:
            self._play_action_sound(event)

        self._after_step()

    def _play_action_sound(self, event: ActionEvent) -> None:
        sound = action_sound(event)

        if sound is not None:
            self.sounds.play(sound)

    def _log_hand_result(self, hand: Hand) -> list[str]:
        """Log the showdown and the winners; return the winner lines."""
        if hand.showdown_evaluations:
            self.history_view.add_section("Showdown")

        for name, evaluation in hand.showdown_evaluations.items():
            cards = next(p.hand for p in hand.table.players if p.name == name)
            self.history_view.add_cards(
                name,
                cards,
                evaluation.name,
                line=f"{name} shows {format_cards(cards)} ({evaluation.name})",
            )

        if self.bot_cards != BotCards.SHOWDOWN:
            self._log_bot_cards(hand)

        self.sounds.play(Sound.POT)
        result_lines = describe_result(hand)

        for line in result_lines:
            self._log(line, Tone.RESULT)

        return result_lines

    def _log_bot_cards(self, hand: Hand) -> None:
        """The cards nobody showed, when you chose to see the bots' cards."""
        shown = revealed_names(hand) | set(hand.showdown_evaluations)

        for player in hand.table.players:
            if player.name == self._human_name or player.name in shown:
                continue

            if player.hand:
                folded = " (folded)" if player.folded else ""
                self.history_view.add_cards(
                    player.name,
                    player.hand,
                    "folded" if player.folded else "",
                    line=f"{player.name} had {format_cards(player.hand)}{folded}",
                )

    def _show_hand_result(self, hand: Hand) -> None:
        game = self._require_game()
        session = game.session
        human = self._human_player()
        result_lines = self._log_hand_result(hand)

        for player in hand.table.players:
            if player.is_eliminated and player.total_contribution > 0:
                self._log(f"{player.name} is eliminated", Tone.ALERT)

        opponents_left = sum(
            1 for player in session.get_players_with_chips() if player is not human
        )

        if isinstance(game, PokerGame):
            for refill in game.refills:
                verb = "rebuys" if refill.rebuy else "tops up"
                self._log(f"{refill.player} {verb} {refill.amount}")

        self._prepare_rebuy()
        can_rebuy = self._can_pay_rebuy()

        if opponents_left == 0:
            result_lines.append("You win the game!")
        elif human.is_busted and not can_rebuy:
            result_lines.append("Out of chips: your bankroll cannot pay a rebuy.")
        elif human.is_busted:
            result_lines.append("You are out of chips.")

        self.result_label.setText("   ·   ".join(result_lines))
        rebuy_offered = human.is_busted and opponents_left > 0 and can_rebuy
        self.rebuy_button.setVisible(rebuy_offered)
        self.rebuy_spin.setVisible(rebuy_offered and self._rebuy_range() is not None)
        self._update_top_up_button(opponents_left > 0)
        can_continue = not human.is_busted and opponents_left > 0
        self.next_hand_button.setVisible(can_continue)
        self.bottom_stack.setCurrentIndex(1)

        if can_continue:
            self._schedule_next_hand()

    # --- Rebuys and top-ups (cash games, V3.0) -------------------------------------

    def _rebuy_range(self) -> BuyInRange | None:
        """The buy-in limits of a cash game; None at a tournament table."""
        game = self._game

        return game.buy_in_range if isinstance(game, PokerGame) else None

    def _prepare_rebuy(self) -> None:
        """Offer a rebuy between the buy-in limits (the maximum by default)."""
        limits = self._rebuy_range()

        if limits is None:
            return

        self.rebuy_spin.blockSignals(True)
        self.rebuy_spin.setRange(limits.minimum, limits.maximum)
        self.rebuy_spin.setSingleStep(
            10 * self._require_game().session.blind_level.big_blind
        )
        self.rebuy_spin.setValue(limits.maximum)
        self.rebuy_spin.blockSignals(False)
        self._show_rebuy_amount()

    def rebuy_amount(self) -> int:
        if self._rebuy_range() is None:
            return self._require_game().session.config.rebuy_stack

        return self.rebuy_spin.value()

    def _show_rebuy_amount(self) -> None:
        self.rebuy_button.setText(f"Rebuy {format_chips(self.rebuy_amount())}")

    def _can_pay_rebuy(self) -> bool:
        if self.account is None:
            return True

        return self.account.can_pay(self.rebuy_amount())

    def _on_rebuy_clicked(self) -> None:
        game = self._require_game()
        amount = self.rebuy_amount()

        if self.account is not None:
            self.account.pay(TransactionType.REBUY, amount)

        game.session.rebuy_player(self._human_player(), amount)
        self._log(f"{self._human_name} rebuys {amount}")
        self._start_next_hand()

    def top_up_amount(self) -> int:
        """Chips that bring your stack back to the maximum buy-in, if the
        bankroll pays them; 0 when none can be added now."""
        limits = self._rebuy_range()
        game = self._game

        if limits is None or game is None or game.is_hand_in_progress:
            return 0

        human = self._human_player()

        if human.is_busted:
            return 0

        amount = limits.top_up(human.stack)

        if self.account is not None and not self.account.can_pay(amount):
            return 0

        return amount

    def top_up(self) -> int:
        """Top up to the maximum buy-in between two hands; the chips added."""
        amount = self.top_up_amount()

        if amount <= 0:
            return 0

        if self.account is not None:
            self.account.pay(TransactionType.TOP_UP, amount)

        human = self._human_player()
        self._require_game().session.add_chips(human, amount)

        if self.account is not None:
            self.account.update_stack(human.stack)

        self._log(f"{self._human_name} tops up {amount}")
        self._refresh_amounts()
        self._update_top_up_button(True)

        return amount

    def _update_top_up_button(self, table_goes_on: bool) -> None:
        amount = self.top_up_amount() if table_goes_on else 0
        self.top_up_button.setText(f"Top up +{format_chips(amount)}")
        self.top_up_button.setVisible(amount > 0)

    def _on_menu_clicked(self) -> None:
        self.stop()
        self.menu_requested.emit()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _require_game(self) -> TableGame:
        if self._game is None:
            raise RuntimeError("No game has been started.")

        return self._game

    def _require_hand(self) -> Hand:
        hand = self._require_game().hand

        if hand is None:
            raise RuntimeError("No hand has been started.")

        return hand

    def _human_player(self) -> Player:
        players = self._require_game().session.players

        return next(player for player in players if player.name == self._human_name)

    def _log_new_streets(self, hand: Hand) -> None:
        """Log the streets dealt since the last refresh."""
        new_streets = hand.streets[self._logged_street_count :]

        for street_event in new_streets:
            board = street_event.community_cards

            if board:
                self.history_view.add_section(
                    street_event.street.capitalize(),
                    board,
                    line=f"*** {street_event.street} *** {format_cards(board)}",
                )

        if any(street_event.community_cards for street_event in new_streets):
            self.sounds.play(Sound.STREET)

        self._logged_street_count = len(hand.streets)

    def _log(self, text: str, tone: Tone = Tone.NOTE) -> None:
        self.history_view.add_note(text, tone)
