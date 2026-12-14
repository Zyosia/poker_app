"""The equity calculator (V1.1, cards and ranges V1.1.1, V3.4.2).

Each player holds a **hand** (two cards picked with the mouse, or none for a
random hand) or a **range** (starting hands painted on the 13 × 13 grid,
typed in notation such as "QQ+, AKs", or taken from a preset or the range
library). The board has 0 to 5 cards. Every deal is counted when there are
few enough; otherwise random deals are drawn (Monte Carlo). The counting runs
in small steps on a timer, so the screen stays responsive and the numbers
refine as it goes.

V3.4.2:

- **Weighted ranges**: a hand can be in a range part of the time (a mixed
  strategy), painted at 75, 50 or 25% or written "AQs:0.5".
- **Live results**: the calculation starts again by itself a moment after
  each change (it can be turned off).
- **Equity by hand**: the range grid becomes a heat map of each hand's
  equity against the others.
- **The math**: how the numbers were found (exact count or Monte Carlo and
  its margin, card removal, outs and the rule of 2 and 4).
- **Pot odds**: the equity a call needs, its EV, and the bettor's side
  (alpha, minimum defence frequency).
"""

import math
import random
from collections.abc import Callable

from PySide6.QtCore import QSize, Qt, QTimer, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from backend.application.equity import (
    EquityCalculator,
    EquityResult,
    PlayerHand,
    breakdown_equity,
)
from backend.application.equity_math import CallMath, Outs, count_outs
from backend.application.ranges import PRESET_RANGES, HandRange, preset_range
from backend.poker_engine.constants import MAX_TABLE_SEATS, Card
from frontend.components.card_picker import CardPicker, CardSlot
from frontend.components.range_grid import RangeGrid
from frontend.formatting import format_cards, parse_cards
from frontend.keybindings import KEYMAP, normalized
from frontend.ui.range_library_screen import RangePickerDialog

SLOT_SIZE = QSize(40, 56)
FIXED_CALCULATE_KEYS = ("Ctrl+Enter", "F5")
"""Always calculate too, besides the user's key (unless it is one of them)."""
MIN_HANDS = 2
DEFAULT_HANDS = 2
BOARD_CARDS = 5
MONTE_CARLO_BOARDS = 60_000
"""Random deals drawn for an estimate (about ±0.4% on each equity)."""
EVALUATIONS_PER_TICK = 4_000
"""Hand evaluations per timer tick (about 40 ms), so the screen never stalls."""
LIVE_DELAY_MS = 300
"""Live results: the pause after a change before calculating again."""
HAND_MODE = "Hand"
RANGE_MODE = "Range"
PRESET_PROMPT = "Preset range…"
PAINT_WEIGHTS: tuple[tuple[str, float], ...] = (
    ("Paint at 100%", 1.0),
    ("Paint at 75%", 0.75),
    ("Paint at 50%", 0.5),
    ("Paint at 25%", 0.25),
)
BET_SIZES: tuple[tuple[str, float], ...] = (
    ("⅓ pot", 1 / 3),
    ("½ pot", 0.5),
    ("⅔ pot", 2 / 3),
    ("Pot", 1.0),
    ("2× pot", 2.0),
)
POSITIVE = "#4cc38a"
NEGATIVE = "#e5675f"
MATH_PROMPT = (
    "Calculate to see how the numbers are found: the method, card removal, "
    "and with every hand face up on the flop or the turn, the outs and the "
    "rule of 2 and 4."
)


def plural(count: int, word: str) -> str:
    return f"{count:,} {word}{'' if count == 1 else 's'}".replace(",", " ")


def figure(value: float) -> str:
    """A chip amount without useless decimals: 50, 12.5."""
    return f"{round(value, 1):g}"


class PlayerRow:
    """The widgets of one player: a hand or a range, and the results."""

    def __init__(self) -> None:
        self.label = QLabel()
        self.mode_combo = QComboBox()
        self.mode_combo.addItems([HAND_MODE, RANGE_MODE])
        self.slots = [CardSlot(SLOT_SIZE) for _ in range(2)]
        self.range = HandRange(frozenset())
        self.range_edit = QLineEdit()
        self.range_edit.setPlaceholderText("e.g. QQ+, AKs, A5s-A2s:0.5")
        self.range_edit.setFixedWidth(230)
        self.grid_button = QPushButton("Grid")
        self.grid_button.setObjectName("small")
        self.grid_button.setFixedWidth(56)
        self.grid_button.setToolTip("Paint the range on the grid of hands.")
        self.range_info = QLabel("0 combos")
        self.range_info.setObjectName("sectionTitle")

        hand_page = QWidget()
        hand_layout = QHBoxLayout(hand_page)
        hand_layout.setContentsMargins(0, 0, 0, 0)
        hand_layout.setSpacing(4)

        for slot in self.slots:
            hand_layout.addWidget(slot)

        hand_layout.addStretch()
        range_page = QWidget()
        range_layout = QVBoxLayout(range_page)
        range_layout.setContentsMargins(0, 0, 0, 0)
        range_layout.setSpacing(2)
        edit_row = QHBoxLayout()
        edit_row.addWidget(self.range_edit)
        edit_row.addWidget(self.grid_button)
        range_layout.addLayout(edit_row)
        range_layout.addWidget(self.range_info)
        self.content = QStackedWidget()
        self.content.addWidget(hand_page)
        self.content.addWidget(range_page)
        self.content.setFixedHeight(SLOT_SIZE.height() + 4)

        self.equity_label = QLabel("—")
        self.equity_label.setObjectName("resultText")
        self.equity_bar = QProgressBar()
        self.equity_bar.setObjectName("equityBar")
        self.equity_bar.setRange(0, 1000)
        self.equity_bar.setTextVisible(False)
        self.equity_bar.setFixedSize(110, 10)
        self.win_label = QLabel("—")
        self.tie_label = QLabel("—")
        self.remove_button = QPushButton("✕")
        self.remove_button.setObjectName("small")
        self.remove_button.setToolTip("Remove this player")

    @property
    def widgets(self) -> tuple[QWidget, ...]:
        return (
            self.label,
            self.mode_combo,
            self.content,
            self.equity_label,
            self.equity_bar,
            self.win_label,
            self.tie_label,
            self.remove_button,
        )

    @property
    def is_range(self) -> bool:
        return self.mode_combo.currentText() == RANGE_MODE

    @property
    def cards(self) -> list[Card]:
        return [slot.card for slot in self.slots if slot.card is not None]

    def set_range(self, hand_range: HandRange) -> None:
        self.range = hand_range
        self.range_edit.setText(hand_range.notation)
        self.range_edit.setCursorPosition(0)
        self.range_edit.setToolTip(hand_range.notation)

        if hand_range.is_weighted:
            count = f"{round(hand_range.weighted_count, 1):g} of "
        else:
            count = ""

        self.range_info.setText(
            f"{count}{hand_range.combo_count} combos  ·  {hand_range.share:.1%}"
        )

    def clear_results(self) -> None:
        for label in (self.equity_label, self.win_label, self.tie_label):
            label.setText("—")

        self.equity_bar.setValue(0)


class EquityScreen(QWidget):
    """Choose hands, ranges and a board, and see each player's chances."""

    back_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.seed: int | None = None
        """The seed of the random deals; None draws a new one each time."""
        self.calculator: EquityCalculator | None = None
        self.result: EquityResult | None = None
        """The latest numbers of the calculation shown."""
        self.active_slot: CardSlot | None = None
        self.range_row: PlayerRow | None = None
        """The player whose range the grid shows."""
        self._target = 0
        self._chunk = 0
        self._uses_ranges = False
        self._outs: list[Outs] = []

        self._timer = QTimer(self)
        self._timer.setInterval(0)
        self._timer.timeout.connect(self._on_tick)
        self._live_timer = QTimer(self)
        self._live_timer.setSingleShot(True)
        self._live_timer.setInterval(LIVE_DELAY_MS)
        self._live_timer.timeout.connect(self._auto_calculate)

        title = QLabel("EQUITY CALCULATOR")
        title.setObjectName("title")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.rows: list[PlayerRow] = []
        self.grid = QGridLayout()
        self.grid.setHorizontalSpacing(12)
        self.grid.setVerticalSpacing(8)

        for column, header in enumerate(
            ("", "", "Hand or range", "Equity", "", "Win", "Tie")
        ):
            label = QLabel(header)
            label.setObjectName("sectionTitle")
            self.grid.addWidget(label, 0, column)

        self.board_slots = [CardSlot(SLOT_SIZE) for _ in range(BOARD_CARDS)]

        for slot in self.board_slots:
            self._connect_slot(slot)

        self.add_button = QPushButton("Add a player")
        self.add_button.clicked.connect(self.add_player)
        self.live_check = QCheckBox("Live results")
        self.live_check.setChecked(True)
        self.live_check.setToolTip(
            "Calculate again by itself a moment after every change."
        )
        self.live_check.toggled.connect(self._on_live_toggled)
        self.calculate_button = QPushButton("Calculate")
        self.calculate_button.setObjectName("primary")
        KEYMAP.tooltip(self.calculate_button, "equity.calculate", "Calculate")
        self.calculate_button.clicked.connect(self.calculate)
        self.stop_button = QPushButton("Stop")
        self.stop_button.clicked.connect(self.stop)
        self.clear_button = QPushButton("Clear")
        self.clear_button.clicked.connect(self.clear)
        self.back_button = QPushButton("Back")
        self.back_button.clicked.connect(self._on_back_clicked)
        self.status_label = QLabel()
        self.status_label.setObjectName("statusText")
        self.status_label.setWordWrap(True)
        self.error_label = QLabel()
        self.error_label.setObjectName("errorText")
        self.error_label.setWordWrap(True)

        KEYMAP.shortcut(self, "equity.calculate", self.calculate)
        self._fixed_shortcuts = [
            QShortcut(QKeySequence(keys), self, self.calculate)
            for keys in FIXED_CALCULATE_KEYS
        ]
        self._enable_fixed_shortcuts()
        KEYMAP.changed.connect(self._enable_fixed_shortcuts)

        self.picker = CardPicker()
        self.picker.card_chosen.connect(self._on_card_chosen)
        self.range_grid = RangeGrid()
        self.range_grid.changed.connect(self._on_grid_changed)
        self.range_title = QLabel()
        self.range_title.setObjectName("sectionTitle")
        self.preset_combo = QComboBox()
        self.preset_combo.addItem(PRESET_PROMPT)
        self.preset_combo.addItems(list(PRESET_RANGES))
        self.preset_combo.activated.connect(self._on_preset_chosen)
        self.library_button = QPushButton("Range library…")
        self.library_button.setObjectName("small")
        self.library_button.setToolTip(
            "Take a range from the Trainer's library: any format, stack, "
            "position and spot."
        )
        self.library_button.clicked.connect(self.open_range_library)
        self.make_range_picker: Callable[[QWidget], RangePickerDialog] = (
            RangePickerDialog.for_parent
        )
        """Builds the library dialog (replaced in tests)."""
        self.weight_combo = QComboBox()

        for text, weight in PAINT_WEIGHTS:
            self.weight_combo.addItem(text, weight)

        self.weight_combo.setToolTip(
            "The weight of the hands you paint: below 100%, a hand is in the "
            "range only part of the time (a mixed strategy). Its cell fills "
            "in proportion."
        )
        self.weight_combo.currentIndexChanged.connect(self._on_weight_chosen)
        self.heat_button = QPushButton("Equity by hand")
        self.heat_button.setObjectName("small")
        self.heat_button.setCheckable(True)
        self.heat_button.setToolTip(
            "Colour each hand of the range by its equity against the others "
            "(red loses, green wins). Hover a hand for its numbers."
        )
        self.heat_button.toggled.connect(lambda _on: self._update_heat())
        self.range_equity_label = QLabel()
        self.range_equity_label.setObjectName("sectionTitle")
        self.clear_range_button = QPushButton("Clear range")
        self.clear_range_button.setObjectName("small")
        self.clear_range_button.clicked.connect(self._clear_range)
        self.done_button = QPushButton("Done")
        self.done_button.setObjectName("small")
        self.done_button.clicked.connect(self._show_picker)

        self.side_stack = QStackedWidget()
        self.side_stack.addWidget(self._picker_page())
        self.side_stack.addWidget(self._range_page())

        board = QHBoxLayout()
        board_title = QLabel("Board")
        board_title.setObjectName("sectionTitle")
        board.addWidget(board_title)

        for slot in self.board_slots:
            board.addWidget(slot)

        board.addStretch()

        buttons = QHBoxLayout()
        buttons.addWidget(self.add_button)
        buttons.addStretch()
        buttons.addWidget(self.live_check)
        buttons.addSpacing(8)
        buttons.addWidget(self.clear_button)
        buttons.addWidget(self.stop_button)
        buttons.addWidget(self.calculate_button)
        buttons.addWidget(self.back_button)

        self.insights = QTabWidget()
        self.insights.addTab(self._math_page(), "The math")
        self.insights.addTab(self._odds_page(), "Pot odds")
        self.insights.setMinimumHeight(200)
        self.insights.setMaximumHeight(280)

        left = QVBoxLayout()
        left.addLayout(board)
        left.addSpacing(10)
        players = QWidget()
        players.setLayout(self.grid)
        players.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        left.addWidget(players)
        left.addWidget(self.status_label)
        left.addWidget(self.error_label)
        left.addStretch()
        left.addWidget(self.insights, stretch=1)

        body = QHBoxLayout()
        body.addLayout(left, stretch=1)
        body.addSpacing(16)
        body.addWidget(self.side_stack)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 12, 24, 16)
        layout.addWidget(title)
        layout.addLayout(body, stretch=1)
        layout.addLayout(buttons)

        for _ in range(DEFAULT_HANDS):
            self.add_player()

        self._select(self.rows[0].slots[0])

    def _picker_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        hint = QLabel(
            "Click a card place, then a card. Right-click a place to empty it. "
            "A hand left empty is a random hand."
        )
        hint.setObjectName("sectionTitle")
        hint.setWordWrap(True)
        hint.setMaximumWidth(480)
        layout.addWidget(hint)
        layout.addWidget(self.picker)
        layout.addStretch()

        return page

    def _range_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        top = QHBoxLayout()
        top.addWidget(self.range_title, stretch=1)
        top.addWidget(self.preset_combo)
        top.addWidget(self.library_button)
        layout.addLayout(top)
        tools = QHBoxLayout()
        tools.addWidget(self.weight_combo)
        tools.addWidget(self.heat_button)
        tools.addStretch()
        tools.addWidget(self.range_equity_label)
        layout.addLayout(tools)
        layout.addWidget(self.range_grid, stretch=1)
        bottom = QHBoxLayout()
        legend = QLabel(
            "Pairs · suited above · offsuit below. Drag to paint; a part-filled "
            "cell is a hand played part of the time."
        )
        legend.setObjectName("sectionTitle")
        legend.setWordWrap(True)
        bottom.addWidget(legend, stretch=1)
        bottom.addWidget(self.clear_range_button)
        bottom.addWidget(self.done_button)
        layout.addLayout(bottom)

        return page

    def _math_page(self) -> QWidget:
        self.math_label = QLabel(MATH_PROMPT)
        self.math_label.setObjectName("guideText")
        self.math_label.setWordWrap(True)
        self.math_label.setTextFormat(Qt.TextFormat.RichText)
        self.math_label.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.math_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        content = QWidget()
        content.setObjectName("trainerStatsContent")  # Transparent background.
        layout = QVBoxLayout(content)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.addWidget(self.math_label)
        layout.addStretch()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(content)

        return scroll

    def _odds_page(self) -> QWidget:
        self.pot_spin = QDoubleSpinBox()
        self.bet_spin = QDoubleSpinBox()

        for spin, value in ((self.pot_spin, 100.0), (self.bet_spin, 50.0)):
            spin.setRange(0, 10_000_000)
            spin.setDecimals(1)
            spin.setValue(value)
            spin.setFixedWidth(110)
            spin.setObjectName("oddsInput")
            spin.valueChanged.connect(lambda _value: self._update_odds())

        self.odds_player = QComboBox()
        self.odds_player.currentIndexChanged.connect(lambda _i: self._update_odds())
        self.odds_label = QLabel()
        self.odds_label.setObjectName("guideText")
        self.odds_label.setWordWrap(True)
        self.odds_label.setTextFormat(Qt.TextFormat.RichText)
        self.odds_label.setAlignment(Qt.AlignmentFlag.AlignTop)

        inputs = QHBoxLayout()

        for caption, widget in (
            ("Pot before the bet", self.pot_spin),
            ("Bet to call", self.bet_spin),
            ("Equity of", self.odds_player),
        ):
            text = QLabel(caption)
            text.setObjectName("sectionTitle")
            inputs.addWidget(text)
            inputs.addWidget(widget)
            inputs.addSpacing(10)

        inputs.addStretch()
        sizes = QHBoxLayout()
        sizes.setSpacing(4)
        caption = QLabel("Bet of")
        caption.setObjectName("sectionTitle")
        sizes.addWidget(caption)
        self.size_buttons: list[QPushButton] = []

        for text, fraction in BET_SIZES:
            button = QPushButton(text)
            button.setObjectName("small")
            button.clicked.connect(
                lambda _checked=False, f=fraction: self.bet_spin.setValue(
                    round(self.pot_spin.value() * f, 1)
                )
            )
            self.size_buttons.append(button)
            sizes.addWidget(button)

        sizes.addStretch()

        content = QWidget()
        content.setObjectName("trainerStatsContent")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.addLayout(inputs)
        layout.addLayout(sizes)
        layout.addWidget(self.odds_label)
        layout.addStretch()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(content)

        return scroll

    # --- Players ---------------------------------------------------------------

    def add_player(self) -> None:
        if len(self.rows) >= MAX_TABLE_SEATS:
            return

        row = PlayerRow()

        for slot in row.slots:
            self._connect_slot(slot)

        row.mode_combo.currentTextChanged.connect(lambda _text: self._on_mode(row))
        row.grid_button.clicked.connect(lambda: self._show_range(row))
        row.range_edit.editingFinished.connect(lambda: self._on_range_typed(row))
        row.remove_button.clicked.connect(lambda: self.remove_player(row))
        self.rows.append(row)
        self._layout_rows()
        self._changed()

    def remove_player(self, row: PlayerRow) -> None:
        if len(self.rows) <= MIN_HANDS:
            return

        if self.active_slot in row.slots:
            self._select(None)

        if self.range_row is row:
            self._show_picker()

        self.rows.remove(row)

        for widget in row.widgets:
            self.grid.removeWidget(widget)
            widget.deleteLater()

        self._layout_rows()
        self._changed()

    def _layout_rows(self) -> None:
        for index, row in enumerate(self.rows, start=1):
            row.label.setText(f"Player {index}")

            for column, widget in enumerate(row.widgets):
                self.grid.addWidget(widget, index, column)

        chosen = max(0, self.odds_player.currentIndex())
        self.odds_player.blockSignals(True)
        self.odds_player.clear()
        self.odds_player.addItems([f"Player {i}" for i in range(1, len(self.rows) + 1)])
        self.odds_player.setCurrentIndex(min(chosen, len(self.rows) - 1))
        self.odds_player.blockSignals(False)

    def set_hand(self, index: int, text: str) -> None:
        """Give a player two cards ("As Kd"), or none for a random hand."""
        row = self._row(index)
        row.mode_combo.setCurrentText(HAND_MODE)
        cards = parse_cards(text)

        for slot, card in zip(row.slots, [*cards, None, None], strict=False):
            slot.set_card(card)

        self._changed()

    def set_range(self, index: int, text: str) -> None:
        """Give a player a range written in notation ("QQ+, AKs:0.5")."""
        row = self._row(index)
        row.mode_combo.setCurrentText(RANGE_MODE)
        row.set_range(HandRange.parse(text))
        self._show_range(row)
        self._changed()

    def set_board(self, text: str) -> None:
        cards = parse_cards(text)

        for slot, card in zip(
            self.board_slots, [*cards, *[None] * BOARD_CARDS], strict=False
        ):
            slot.set_card(card)

        self._changed()

    def _row(self, index: int) -> PlayerRow:
        while len(self.rows) <= index:
            self.add_player()

        return self.rows[index]

    def clear(self) -> None:
        while len(self.rows) > MIN_HANDS:
            self.remove_player(self.rows[-1])

        for row in self.rows:
            row.mode_combo.setCurrentText(HAND_MODE)
            row.set_range(HandRange(frozenset()))

        for slot in self._all_slots():
            slot.set_card(None)

        self._show_picker()
        self._select(self.rows[0].slots[0])
        self._changed()

    # --- Cards -----------------------------------------------------------------

    def _connect_slot(self, slot: CardSlot) -> None:
        slot.clicked.connect(lambda: self._select(slot))
        slot.cleared.connect(lambda: self._clear_slot(slot))

    def _all_slots(self) -> list[CardSlot]:
        hands = [slot for row in self.rows if not row.is_range for slot in row.slots]

        return hands + self.board_slots

    def _select(self, slot: CardSlot | None) -> None:
        if self.active_slot is not None:
            self.active_slot.set_selected(False)

        self.active_slot = slot

        if slot is not None:
            slot.set_selected(True)
            self._show_picker()

    def _clear_slot(self, slot: CardSlot) -> None:
        slot.set_card(None)
        self._select(slot)
        self._changed()

    def _on_card_chosen(self, card: Card) -> None:
        slot = self.active_slot

        if slot is None:
            return

        slot.set_card(card)
        slots = self._all_slots()
        start = slots.index(slot) if slot in slots else 0
        following = slots[start + 1 :] + slots[: start + 1]
        self._select(next((s for s in following if s.card is None), slot))
        self._changed()

    # --- Ranges ----------------------------------------------------------------

    def _on_mode(self, row: PlayerRow) -> None:
        row.content.setCurrentIndex(1 if row.is_range else 0)

        if row.is_range:
            if self.active_slot in row.slots:
                self._select(None)

            self._show_range(row)
        elif self.range_row is row:
            self._show_picker()

        self._changed()

    def _show_range(self, row: PlayerRow) -> None:
        self.range_row = row
        index = self.rows.index(row) + 1
        self.range_title.setText(f"RANGE OF PLAYER {index}")
        self.range_grid.set_range(row.range)
        self.preset_combo.setCurrentIndex(0)
        self.side_stack.setCurrentIndex(1)
        self._update_heat()

    def _show_picker(self) -> None:
        self.range_row = None
        self.side_stack.setCurrentIndex(0)

    def _on_weight_chosen(self, index: int) -> None:
        self.range_grid.paint_weight = float(self.weight_combo.itemData(index))

    def _on_grid_changed(self) -> None:
        if self.range_row is not None:
            self.range_row.set_range(self.range_grid.hand_range())
            self._changed()

    def _on_preset_chosen(self, index: int) -> None:
        if index > 0 and self.range_row is not None:
            hand_range = preset_range(self.preset_combo.itemText(index))
            self.range_row.set_range(hand_range)
            self.range_grid.set_range(hand_range)
            self._changed()

    def open_range_library(self) -> None:
        """Let the user pick a chart; its range goes to the edited player."""
        if self.range_row is None:
            return

        dialog = self.make_range_picker(self)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.use_library_range(dialog.hand_range(), dialog.range_name())

    def use_library_range(self, hand_range: HandRange, name: str = "") -> None:
        if self.range_row is None or not hand_range.labels:
            return

        self.range_row.set_range(hand_range)
        self.range_grid.set_range(hand_range)
        self.range_title.setToolTip(name)
        self._changed()

    def _clear_range(self) -> None:
        if self.range_row is not None:
            self.range_row.set_range(HandRange(frozenset()))
            self.range_grid.set_labels(())
            self._changed()

    def _on_range_typed(self, row: PlayerRow) -> None:
        try:
            hand_range = HandRange.parse(row.range_edit.text())
        except ValueError as error:
            self.error_label.setText(str(error))
            return

        if hand_range == row.range:
            return

        row.set_range(hand_range)

        if self.range_row is row:
            self.range_grid.set_range(hand_range)

        self._changed()

    # --- Input -----------------------------------------------------------------

    def _changed(self) -> None:
        """A change: the cards used are dimmed, the results become stale (and
        come back by themselves a moment later with live results)."""
        self.stop()
        self.calculator = None
        self.result = None
        self.status_label.setText("")
        self.error_label.setText("")
        used = [slot.card for slot in self._all_slots() if slot.card is not None]
        self.picker.set_used(used)

        for row in self.rows:
            row.clear_results()
            row.remove_button.setEnabled(len(self.rows) > MIN_HANDS)

        self.add_button.setEnabled(len(self.rows) < MAX_TABLE_SEATS)
        self.math_label.setText(MATH_PROMPT)
        self._update_heat()
        self._update_odds()
        self._update_buttons()

        if self.live_check.isChecked():
            self._live_timer.start()

    def _on_live_toggled(self, live: bool) -> None:
        if live and self.calculator is None:
            self._live_timer.start()
        elif not live:
            self._live_timer.stop()

    def _auto_calculate(self) -> None:
        """Live results: calculate again, quietly, when the screen is shown."""
        if self.live_check.isChecked() and self.isVisible() and not self.is_running:
            self.calculate(quiet=True)

    def _read_input(self) -> tuple[list[PlayerHand], list[Card]]:
        """Every player's hand or range, and the board; raises ValueError."""
        hands: list[PlayerHand] = []

        for index, row in enumerate(self.rows, start=1):
            if row.is_range:
                if not row.range.labels:
                    raise ValueError(f"Player {index}: the range is empty.")

                hands.append(row.range)
            elif len(row.cards) == 1:
                raise ValueError(
                    f"Player {index}: choose two cards, or none for a random hand."
                )
            else:
                hands.append(tuple(row.cards) or None)

        board = [slot.card for slot in self.board_slots if slot.card is not None]

        return hands, board

    # --- Calculation -----------------------------------------------------------

    @property
    def is_running(self) -> bool:
        return self._timer.isActive()

    def _enable_fixed_shortcuts(self) -> None:
        """A fixed key given to Calculate by the user too would clash."""
        chosen = KEYMAP.key("equity.calculate")

        for shortcut in self._fixed_shortcuts:
            shortcut.setEnabled(normalized(shortcut.key().toString()) != chosen)

    def calculate(self, quiet: bool = False) -> None:
        """Start counting. ``quiet`` (live results): an incomplete input is
        a hint in the status line rather than an error."""
        self.stop()
        self._live_timer.stop()
        self.error_label.setText("")

        try:
            hands, board = self._read_input()
            seed = self.seed if self.seed is not None else random.getrandbits(32)
            calculator = EquityCalculator(hands, board, seed=seed)
        except ValueError as error:
            self.calculator = None

            if quiet:
                self.status_label.setText(f"Waiting for the input: {error}")
            else:
                self.error_label.setText(str(error))

            return

        self.calculator = calculator
        self._uses_ranges = any(not isinstance(hand, tuple) for hand in hands)
        known = [hand for hand in hands if isinstance(hand, tuple)]
        self._outs = count_outs(known, board) if len(known) == len(hands) else []
        self._target = calculator.total_boards or MONTE_CARLO_BOARDS
        self._chunk = max(1, EVALUATIONS_PER_TICK // len(hands))
        self._timer.start()
        self._update_buttons()

    def run_to_end(self) -> None:
        """Finish the calculation at once (tests)."""
        while self.is_running:
            self._on_tick()

    def stop(self) -> None:
        self._timer.stop()
        self._update_buttons()

    def _on_tick(self) -> None:
        calculator = self.calculator

        if calculator is None:
            self.stop()
            return

        try:
            calculator.run(min(self._chunk, self._target - calculator.boards))
        except RuntimeError as error:
            self.error_label.setText(str(error))
            self.stop()
            return

        self._show_result(calculator.result())

        if calculator.boards >= self._target or calculator.finished:
            self.stop()

    def _show_result(self, result: EquityResult) -> None:
        self.result = result

        for index, row in enumerate(self.rows):
            margin = result.margins[index] if result.margins else None
            equity = f"{result.equity[index]:.1%}"
            row.equity_label.setText(
                equity if margin is None else f"{equity} ± {margin:.1%}"
            )
            row.equity_bar.setValue(round(result.equity[index] * 1000))
            row.win_label.setText(f"{result.wins[index]:.1%}")
            row.tie_label.setText(f"{result.ties[index]:.1%}")

        deals = "deals" if self._uses_ranges else "boards"
        counted = f"{result.boards:,}".replace(",", " ")

        if result.exact:
            total = f"{self._target:,}".replace(",", " ")
            self.status_label.setText(f"Exact: {counted} of {total} {deals} counted")
        else:
            self.status_label.setText(
                f"Estimate: {counted} random {deals} (Monte Carlo, 95% margins)"
            )

        self.math_label.setText(self.math_text(result))
        self._update_odds()
        self._update_heat()

    # --- Insights --------------------------------------------------------------

    def math_text(self, result: EquityResult) -> str:
        """How the numbers were found, step by step (rich text)."""
        calculator = self.calculator

        if calculator is None:
            return MATH_PROMPT

        parts = [self._method_text(calculator, result), self._equity_text(result)]
        ranges = self._ranges_text(calculator)

        if ranges:
            parts.append(ranges)

        outs = self._outs_text(result)
        parts.append(
            outs
            or (
                "<b>Outs.</b> With every hand face up on the flop or the turn, "
                "the cards that save the hand behind and the rule of 2 and 4 "
                "show up here."
            )
        )

        return "<br><br>".join(parts)

    @staticmethod
    def _method_text(calculator: EquityCalculator, result: EquityResult) -> str:
        per_deal = calculator.boards_per_deal
        unseen, to_come = calculator.unseen_cards, calculator.to_come

        if to_come:
            boards = (
                f"C({unseen}, {to_come}) = {plural(per_deal, 'board')} "
                f"(the ways to deal {to_come} card{'s' if to_come > 1 else ''} "
                f"out of {unseen} unseen)"
            )
        else:
            boards = "1 board: it is complete"

        if result.exact:
            total = calculator.total_boards or result.boards
            sets = total // per_deal if per_deal else 1

            if sets > 1:
                return (
                    f"<b>Exact count.</b> Every deal is counted: "
                    f"{plural(sets, 'set')} of hands that fit together × "
                    f"{boards} = {plural(total, 'deal')}."
                )

            return f"<b>Exact count.</b> Every board is counted: {boards}."

        possible = per_deal * math.prod(
            info.live for info in calculator.range_info.values()
        )
        margin = max(result.margins or (0.0,))

        return (
            f"<b>Monte Carlo estimate.</b> Up to {plural(possible, 'deal')} "
            f"({boards} for each set of hands) would take too long to count, "
            f"so {plural(result.boards, 'random deal')} are drawn. Each equity "
            f"is within ± its margin 95 times out of 100: margin = 1.96 × "
            f"√(variance ÷ deals), at most ±{margin:.2%} here. Four times more "
            "deals would halve it."
        )

    def _equity_text(self, result: EquityResult) -> str:
        lines = [
            "<b>Equity</b> = (pots won alone + shares of split pots) ÷ deals: "
            "a pot split two ways counts ½, three ways ⅓."
        ]

        for index, (equity, win, tie) in enumerate(
            zip(result.equity, result.wins, result.ties, strict=True), start=1
        ):
            split = max(0.0, equity - win)
            lines.append(
                f"Player {index}: {win:.1%} won + {split:.1%} from {tie:.1%} "
                f"split = <b>{equity:.1%}</b>"
            )

        total = sum(result.equity)
        lines.append(f"The equities add up to {total:.0%}: the whole pot.")

        return "<br>".join(lines)

    def _ranges_text(self, calculator: EquityCalculator) -> str:
        lines: list[str] = []

        for index, info in calculator.range_info.items():
            row = self.rows[index] if index < len(self.rows) else None
            who = f"Player {index + 1}"

            if row is None or not row.is_range:
                lines.append(
                    f"{who} (random hand): any of {info.live} combinations left."
                )
                continue

            removed = info.combos - info.live
            text = f"{who}'s range: {info.combos} combos"

            if removed:
                text += (
                    f", {info.live} left once the {removed} holding a card "
                    "already seen are removed (card removal)"
                )

            if abs(info.weighted - info.live) > 1e-9:
                text += f", {round(info.weighted, 1):g} counted with their weights"

            lines.append(text + ".")

        if not lines:
            return ""

        if any(row.is_range and row.range.is_weighted for row in self.rows):
            intro = (
                "<b>Ranges.</b> Each combination left is dealt in proportion "
                "to its weight: a hand at 0.5 half as often as a full one."
            )
        else:
            intro = "<b>Ranges.</b> Each combination left is as likely as any other."

        return intro + "<br>" + "<br>".join(lines)

    def _outs_text(self, result: EquityResult) -> str:
        if not self._outs:
            return ""

        lines = ["<b>Outs</b>: the cards that put a hand behind in front."]

        for outs in self._outs:
            who = f"Player {outs.player + 1}"
            equity = result.equity[outs.player]

            if not outs.count:
                tied = (
                    f" ({len(outs.splitting)} cards split the pot)"
                    if outs.splitting
                    else ""
                )
                lines.append(
                    f"{who} is behind with no single card that wins{tied}: "
                    f"equity {equity:.1%}."
                )
                continue

            cards = format_cards(outs.winning[:12]) + (" …" if outs.count > 12 else "")
            count = outs.count

            if outs.to_come == 2:
                rule = f"rule of 4: {count} × 4 = {count * 4}%"

                if count > 8:
                    rule += f" − {count - 8} (past 8 outs) = {count * 3 + 8}%"

                exact = (
                    f"exact: 1 − C({outs.unseen - count}, 2) ÷ C({outs.unseen}, 2) "
                    f"= {outs.hit_chance:.1%} by the river"
                )
            else:
                rule = f"rule of 2: {count} × 2 = {count * 2}%"
                exact = f"exact: {count} ÷ {outs.unseen} = {outs.hit_chance:.1%}"

            lines.append(
                f"{who} is behind with <b>{count} outs</b> ({cards}). Quick "
                f"estimate, {rule}; {exact}. Its equity, {equity:.1%}, differs a "
                "little: some outs also improve an opponent, and two running "
                "cards can win too."
            )

        return "<br>".join(lines)

    def _update_odds(self) -> None:
        pot, bet = self.pot_spin.value(), self.bet_spin.value()

        if bet <= 0:
            self.odds_label.setText("Enter the bet to call.")
            return

        call = CallMath(pot, bet)
        lines = [
            f"<b>Pot odds:</b> call {figure(bet)} to win {figure(pot + bet)}, "
            f"{call.odds:.1f} to 1.",
            f"<b>Equity needed:</b> call ÷ final pot = {figure(bet)} ÷ "
            f"({figure(pot)} + {figure(bet)} + {figure(bet)}) = "
            f"<b>{call.required_equity:.1%}</b>.",
        ]
        index = self.odds_player.currentIndex()
        result = self.result

        if result is not None and 0 <= index < len(result.equity):
            equity = result.equity[index]
            ev = call.ev(equity)
            color = POSITIVE if ev >= 0 else NEGATIVE
            verdict = "the call wins chips" if ev >= 0 else "the call loses chips"
            lines.append(
                f"Player {index + 1} has {equity:.1%}: {verdict} on average. "
                f"EV = {equity:.1%} × {figure(call.final_pot)} − {figure(bet)} = "
                f'<b><span style="color: {color}">{ev:+.1f}</span></b>.'
            )

            if ev < 0:
                needed = call.implied_needed(equity)
                lines.append(
                    f"To call anyway, it must win about {figure(needed)} more on "
                    "later streets when it gets there (implied odds)."
                )
        else:
            lines.append("Calculate to compare with a player's equity.")

        lines.append(
            f"<b>The bettor's side:</b> a bluff of {figure(bet)} into "
            f"{figure(pot)} must make the opponent fold {call.alpha:.1%} of the "
            f"time (alpha); to stop it, the caller must keep going with "
            f"{call.mdf:.1%} of their range (minimum defence frequency)."
        )
        self.odds_label.setText("<br>".join(lines))

    def _update_heat(self) -> None:
        """The heat map of the edited range's hands, after a calculation."""
        row = self.range_row
        calculator = self.calculator
        index = self.rows.index(row) if row in self.rows else -1
        available = (
            calculator is not None
            and index in calculator.range_info
            and calculator.boards > 0
        )
        self.heat_button.setEnabled(available or self.heat_button.isChecked())

        if not available or calculator is None:
            if self.range_grid.has_heat:
                self.range_grid.set_heat(None)

            self.range_equity_label.setText("")
            return

        breakdown = calculator.hand_breakdown(index)
        self.range_equity_label.setText(
            f"Range equity {breakdown_equity(breakdown):.1%}"
        )

        if not self.heat_button.isChecked():
            if self.range_grid.has_heat:
                self.range_grid.set_heat(None)

            return

        self.range_grid.set_heat(
            {label: hand.equity for label, hand in breakdown.items()},
            {
                label: f"Dealt {hand.frequency:.1%} of the time in the range"
                for label, hand in breakdown.items()
            },
        )

    def _update_buttons(self) -> None:
        running = self._timer.isActive()
        self.stop_button.setEnabled(running)
        self.calculate_button.setEnabled(not running)

    def _on_back_clicked(self) -> None:
        self.stop()
        self._live_timer.stop()
        self.back_requested.emit()
