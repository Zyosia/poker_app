"""The settings window, opened from any window with the ⚙ button (or Ctrl+,).

V3.4.4: the settings are sorted in pages, listed on the left as in the
guide: **Gameplay**, **Audio & display**, **Statistics**, **Controls** (every
keyboard shortcut, shown and changed) and **Profile & data**.

Every change applies at once and is saved with the profile; closing the
window returns to the screen it was opened from.
"""

from pathlib import Path

from PySide6.QtCore import QDir, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QKeySequence
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QKeySequenceEdit,
    QLabel,
    QLayout,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSlider,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from backend.application.profile import (
    MAX_VOLUME,
    BotCards,
    EquityAccuracy,
    UserSettings,
)
from backend.application.setup import MAX_PLAYER_NAME_LENGTH, check_player_name
from frontend.keybindings import (
    ACTION_BY_NAME,
    ACTIONS,
    DEFAULT_KEYS,
    GROUPS,
    conflicts,
    normalized,
    overrides,
    shown,
)
from frontend.pacing import DEFAULT_TABLE_SPEED, TABLE_SPEEDS
from frontend.sounds import SOUND_DIR, Sound, SoundPlayer

BOT_CARDS_LABELS = {
    BotCards.SHOWDOWN: "At showdown only (as in a real game)",
    BotCards.HAND_END: "At the end of every hand",
    BotCards.ALWAYS: "Always (to study the bots)",
}
ACCURACY_LABELS = {
    EquityAccuracy.FAST: "Fast: the numbers at once",
    EquityAccuracy.PRECISE: "Precise: about twice as precise",
}
ACCURACY_NOTE = (
    "Before the flop, an equity is estimated from random boards (every "
    "board is counted once the flop is dealt).<br>"
    "<b>Fast</b>: the replayer within about ±1.5% heads-up (±2.2% six-handed),"
    " each all-in of the session statistics within about ±2.2%.<br>"
    "<b>Precise</b>: five times as many boards, about ±0.7% (±1%) and ±1%. "
    "The replayer shows a first estimate at once and refines it as you "
    "watch; the session statistics take about five times as long to count. "
    "The screens stay fluid either way."
)
PAGES = ("Gameplay", "Audio & display", "Statistics", "Controls", "Profile & data")
NAVIGATION_WIDTH = 190
WINDOW_SIZE = (860, 600)
PREVIEW_SOUND = Sound.BET
"""Played when the volume is set, to hear it."""
DELETE_ALL_TEXT = (
    "Delete all your data?\n\n"
    "• every saved session and imported hand history (your stats start again "
    "from zero)\n"
    "• your bankroll and its history: back to 100,000\n"
    "• your name: back to the default\n\n"
    "Your other settings are kept. This cannot be undone."
)


def confirm_delete_all(parent: QWidget) -> bool:
    """Ask before deleting everything; No is the default answer."""
    answer = QMessageBox.warning(
        parent,
        "Delete all data",
        DELETE_ALL_TEXT,
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        QMessageBox.StandardButton.No,
    )

    return answer == QMessageBox.StandardButton.Yes


def tell(parent: QWidget, title: str, text: str) -> None:
    QMessageBox.information(parent, title, text)


def open_folder(folder: Path) -> None:
    """Show a folder in the system's file manager (created if missing)."""
    folder.mkdir(parents=True, exist_ok=True)
    QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))


def page(*parts: QWidget | QLayout) -> QScrollArea:
    """A page of settings: its groups one under the other, scrolling."""
    content = QWidget()
    content.setObjectName("settingsPageContent")
    layout = QVBoxLayout(content)
    layout.setContentsMargins(20, 12, 20, 16)
    layout.setSpacing(12)

    for part in parts:
        if isinstance(part, QLayout):
            layout.addLayout(part)
        else:
            layout.addWidget(part)

    layout.addStretch()
    scroll = QScrollArea()
    scroll.setObjectName("settingsPage")
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QScrollArea.Shape.NoFrame)
    scroll.setWidget(content)

    return scroll


def group(title: str, layout: QLayout) -> QGroupBox:
    box = QGroupBox(title)
    box.setLayout(layout)

    return box


def hint(text: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName("hintText")
    label.setWordWrap(True)

    return label


class KeyEdit(QKeySequenceEdit):
    """The keys of one shortcut: click, then press the new keys."""

    def __init__(self, name: str) -> None:
        super().__init__()
        self.name = name
        self.setMaximumSequenceLength(1)
        self.setClearButtonEnabled(True)
        self.setMinimumWidth(150)

    @property
    def keys(self) -> str:
        return normalized(
            self.keySequence().toString(QKeySequence.SequenceFormat.PortableText)
        )

    def show_keys(self, keys: str) -> None:
        self.blockSignals(True)
        self.setKeySequence(QKeySequence(keys))
        self.blockSignals(False)


class SettingsDialog(QDialog):
    """Every setting of the application, page by page."""

    setting_changed = Signal(str, object)
    """The name of a ``UserSettings`` field and its new value."""
    defaults_requested = Signal()
    delete_all_requested = Signal()
    """Delete the sessions, the bankroll history and the name (V2.1)."""
    open_folder_requested = Signal()
    """Show the data folder in the file manager (V3.4.4)."""

    def __init__(
        self,
        settings: UserSettings,
        sounds: SoundPlayer,
        parent: QWidget | None = None,
        data_folder: Path | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.setObjectName("settingsDialog")
        self.resize(*WINDOW_SIZE)
        self.setMinimumSize(720, 480)
        self.sounds = sounds
        self._saved_name = settings.player_name
        self._keys: dict[str, str] = dict(DEFAULT_KEYS)
        """The keys shown on the Controls page."""

        self.navigation = QListWidget()
        self.navigation.setObjectName("settingsNavigation")
        self.navigation.setFixedWidth(NAVIGATION_WIDTH)
        self.navigation.addItems(PAGES)
        self.pages = QStackedWidget()

        for widget in (
            self._gameplay_page(),
            self._audio_page(sounds),
            self._statistics_page(),
            self._controls_page(),
            self._data_page(data_folder),
        ):
            self.pages.addWidget(widget)

        self.navigation.currentRowChanged.connect(self.pages.setCurrentIndex)
        self.navigation.setCurrentRow(0)

        self.defaults_button = QPushButton("Restore defaults")
        self.defaults_button.setToolTip(
            "Every setting of every page, the keys included, except your name."
        )
        self.defaults_button.clicked.connect(self.defaults_requested)
        self.close_button = QPushButton("Close")
        self.close_button.setObjectName("primary")
        self.close_button.setDefault(True)
        self.close_button.clicked.connect(self.accept)

        buttons = QHBoxLayout()
        buttons.setContentsMargins(16, 10, 16, 12)
        buttons.addWidget(self.defaults_button)
        buttons.addStretch()
        buttons.addWidget(self.close_button)

        right = QVBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(0)
        right.addWidget(self.pages, stretch=1)
        right.addLayout(buttons)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.navigation)
        layout.addLayout(right, stretch=1)
        self.show_settings(settings)

    # --- Pages ----------------------------------------------------------------------

    def show_page(self, title: str) -> None:
        self.navigation.setCurrentRow(PAGES.index(title))

    @property
    def current_page(self) -> str:
        return PAGES[self.navigation.currentRow()]

    def _check(self, text: str, setting: str, tooltip: str = "") -> QCheckBox:
        """A check box saving ``setting`` when it is ticked or not."""
        check = QCheckBox(text)
        check.setToolTip(tooltip)
        check.toggled.connect(
            lambda checked: self.setting_changed.emit(setting, checked)
        )

        return check

    def _gameplay_page(self) -> QScrollArea:
        self.bot_cards_combo = QComboBox()

        for bot_cards, label in BOT_CARDS_LABELS.items():
            self.bot_cards_combo.addItem(label, bot_cards.value)

        self.bot_cards_combo.setToolTip(
            "Only what you see changes: the bots never see your cards or each other's."
        )
        self.bot_cards_combo.activated.connect(
            lambda: self.setting_changed.emit(
                "bot_cards", self.bot_cards_combo.currentData()
            )
        )
        self.styles_check = self._check(
            "Show the bots' play styles at the table",
            "show_bot_styles",
            "Each bot's style under its name. Off: try to spot the styles "
            "from how they play.",
        )
        self.speed_combo = QComboBox()

        for speed in TABLE_SPEEDS:
            self.speed_combo.addItem(speed.name, speed.name)

        self.speed_combo.activated.connect(
            lambda: self.setting_changed.emit(
                "table_speed", self.speed_combo.currentData()
            )
        )
        self.auto_next_check = self._check(
            "Deal the next hand on its own", "auto_next_hand"
        )
        self.to_front_check = self._check(
            "Bring the table where it is your turn to the front",
            "table_to_front",
            "With several tables open: once you act, the next table waiting "
            "for you comes forward.",
        )
        self.confirm_fold_check = self._check(
            "Ask before folding when you could check for free",
            "confirm_free_fold",
            "A slip of the mouse (or of the F key) never throws away a hand "
            "that could see the next card for nothing.",
        )
        self.hints_check = self._check(
            "Bankroll-management hints on the setup screens", "bankroll_hints"
        )

        tables = QFormLayout()
        tables.addRow("Bots' cards", self.bot_cards_combo)
        tables.addRow("Table speed", self.speed_combo)
        tables.addRow(self.styles_check)
        tables.addRow(self.auto_next_check)
        tables.addRow(self.to_front_check)
        tables.addRow(self.confirm_fold_check)

        setup = QVBoxLayout()
        setup.addWidget(self.hints_check)

        return page(group("At the tables", tables), group("Before a game", setup))

    def _audio_page(self, sounds: SoundPlayer) -> QScrollArea:
        self.sound_check = QCheckBox("Sound effects")
        self.sound_check.toggled.connect(self._on_sound_toggled)
        self.volume_slider = QSlider(Qt.Orientation.Horizontal)
        self.volume_slider.setRange(0, MAX_VOLUME)
        self.volume_slider.setSingleStep(5)
        self.volume_slider.setPageStep(10)
        self.volume_label = QLabel()
        self.volume_label.setMinimumWidth(42)
        self.volume_slider.valueChanged.connect(self._on_volume_changed)
        self.volume_slider.sliderReleased.connect(self.play_preview)
        self.missing_sounds_label = QLabel(
            f"{len(sounds.missing)} sound file(s) not found in {SOUND_DIR}: "
            "this copy of the application was built without them."
        )
        self.missing_sounds_label.setObjectName("errorText")
        self.missing_sounds_label.setWordWrap(True)
        self.missing_sounds_label.setVisible(bool(sounds.missing))
        self.turn_alert_check = self._check(
            "A sound when it is your turn", "turn_alert"
        )

        self.four_colors_check = self._check(
            "Four-colour deck (♦ blue, ♣ green)", "four_color_deck"
        )
        self.big_blinds_check = self._check(
            "Show amounts in big blinds", "show_in_big_blinds"
        )
        self.history_check = self._check(
            "Show the hand history beside the tables", "show_history"
        )

        volume = QHBoxLayout()
        volume.addWidget(self.volume_slider, stretch=1)
        volume.addWidget(self.volume_label)
        sound = QFormLayout()
        sound.addRow(self.sound_check)
        sound.addRow("Volume", volume)
        sound.addRow(self.turn_alert_check)
        sound.addRow(self.missing_sounds_label)

        display = QVBoxLayout()
        display.addWidget(self.four_colors_check)
        display.addWidget(self.big_blinds_check)
        display.addWidget(self.history_check)

        return page(group("Sound", sound), group("Display", display))

    def _statistics_page(self) -> QScrollArea:
        self.accuracy_combo = QComboBox()

        for accuracy, label in ACCURACY_LABELS.items():
            self.accuracy_combo.addItem(label, accuracy.value)

        self.accuracy_combo.activated.connect(
            lambda: self.setting_changed.emit(
                "equity_accuracy", self.accuracy_combo.currentData()
            )
        )
        accuracy_note = hint(ACCURACY_NOTE)
        accuracy_note.setTextFormat(Qt.TextFormat.RichText)
        self.replayer_stats_check = self._check(
            "Open the replayer in Stats mode",
            "replayer_stats",
            "Each player's equity at every step, and the math of every "
            "decision (the Stats box of the replayer, S).",
        )
        self.runout_check = self._check(
            "Show each player's chance of winning after an all-in",
            "runout_equity",
            "When the cards are turned face up before the river, at the "
            "tables you play.",
        )

        equity = QFormLayout()
        equity.addRow("Accuracy", self.accuracy_combo)
        equity.addRow(accuracy_note)

        shown_where = QVBoxLayout()
        shown_where.addWidget(self.replayer_stats_check)
        shown_where.addWidget(self.runout_check)

        return page(
            group("Equity estimates", equity), group("Where they show", shown_where)
        )

    def _controls_page(self) -> QScrollArea:
        self.key_edits: dict[str, KeyEdit] = {}
        self.key_resets: dict[str, QPushButton] = {}
        self.keys_error = QLabel()
        self.keys_error.setObjectName("errorText")
        self.keys_error.setWordWrap(True)
        self.keys_error.hide()
        self.keys_default_button = QPushButton("Restore the default keys")
        self.keys_default_button.setObjectName("small")
        self.keys_default_button.clicked.connect(self.restore_default_keys)

        top = QHBoxLayout()
        top.addWidget(
            hint(
                "Click a shortcut, then press its new keys. ✕ turns it off; ↺ "
                "gives it back its default keys. The table keys work on the "
                "table in front, the replayer keys on the replay in front."
            ),
            stretch=1,
        )
        top.addWidget(self.keys_default_button, alignment=Qt.AlignmentFlag.AlignTop)

        groups: list[QWidget | QLayout] = [top, self.keys_error]

        for title in GROUPS:
            grid = QGridLayout()
            grid.setColumnStretch(0, 1)
            grid.setHorizontalSpacing(10)
            actions = [action for action in ACTIONS if action.group == title]

            for row, action in enumerate(actions):
                edit = KeyEdit(action.name)
                edit.editingFinished.connect(
                    lambda edit=edit: self._on_keys_edited(edit)
                )
                edit.keySequenceChanged.connect(
                    lambda _keys, edit=edit: self._on_keys_cleared(edit)
                )
                reset = QPushButton("↺")
                reset.setObjectName("small")
                reset.setFixedWidth(34)
                reset.setToolTip(f"Default: {shown(action.default) or 'none'}")
                reset.clicked.connect(
                    lambda _=False, name=action.name: self.set_key(
                        name, DEFAULT_KEYS[name]
                    )
                )
                self.key_edits[action.name] = edit
                self.key_resets[action.name] = reset
                grid.addWidget(QLabel(action.label), row, 0)
                grid.addWidget(edit, row, 1)
                grid.addWidget(reset, row, 2)

            groups.append(group(title, grid))

        return page(*groups)

    def _data_page(self, data_folder: Path | None) -> QScrollArea:
        self.name_edit = QLineEdit()
        self.name_edit.setMaxLength(MAX_PLAYER_NAME_LENGTH)
        self.name_edit.editingFinished.connect(self._on_name_edited)
        self.name_error = QLabel()
        self.name_error.setObjectName("errorText")
        self.name_error.hide()

        self.folder_label = QLabel(
            QDir.toNativeSeparators(str(data_folder)) if data_folder else "—"
        )
        self.folder_label.setObjectName("hintText")
        self.folder_label.setWordWrap(True)
        self.folder_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        self.open_folder_button = QPushButton("Open the data folder")
        self.open_folder_button.setObjectName("small")
        self.open_folder_button.setEnabled(data_folder is not None)
        self.open_folder_button.setToolTip(
            "Your profile, sessions and imported hand histories, to back them "
            "up or move them to another computer."
        )
        self.open_folder_button.clicked.connect(self.open_folder_requested)

        self.delete_all_button = QPushButton("Delete all data…")
        self.delete_all_button.setObjectName("danger")
        self.delete_all_button.setToolTip(
            "Every session, the bankroll and its history, and your name. "
            "A confirmation is asked first."
        )
        self.delete_all_button.clicked.connect(self.delete_all_requested)

        player = QFormLayout()
        player.addRow("Your name", self.name_edit)
        player.addRow("", self.name_error)
        player.addRow(
            "", hint("Used from your next game, and saved with your profile.")
        )

        folder_row = QHBoxLayout()
        folder_row.addWidget(self.folder_label, stretch=1)
        folder_row.addWidget(self.open_folder_button)
        folder = QVBoxLayout()
        folder.addLayout(folder_row)

        reset = QVBoxLayout()
        reset.addWidget(
            hint(
                "Sessions, imported histories, bankroll (back to 100,000) and "
                "its history, your name."
            )
        )
        reset.addWidget(self.delete_all_button)

        return page(
            group("Player", player),
            group("Where your data is kept", folder),
            group("Start again", reset),
        )

    # --- Showing the settings --------------------------------------------------------

    def show_settings(self, settings: UserSettings) -> None:
        """Show the values, without emitting any change."""
        self._saved_name = settings.player_name
        speed = settings.table_speed or DEFAULT_TABLE_SPEED
        widgets: list[QWidget] = [
            self.name_edit,
            self.sound_check,
            self.volume_slider,
            self.turn_alert_check,
            self.bot_cards_combo,
            self.styles_check,
            self.speed_combo,
            self.auto_next_check,
            self.big_blinds_check,
            self.history_check,
            self.four_colors_check,
            self.hints_check,
            self.to_front_check,
            self.confirm_fold_check,
            self.accuracy_combo,
            self.replayer_stats_check,
            self.runout_check,
        ]

        for widget in widgets:
            widget.blockSignals(True)

        self.name_edit.setText(settings.player_name)
        self.sound_check.setChecked(settings.sound_effects)
        self.volume_slider.setValue(settings.sound_volume)
        self.turn_alert_check.setChecked(settings.turn_alert)
        self.bot_cards_combo.setCurrentIndex(
            self.bot_cards_combo.findData(settings.bot_cards)
        )
        self.styles_check.setChecked(settings.show_bot_styles)
        self.speed_combo.setCurrentIndex(self.speed_combo.findData(speed))
        self.auto_next_check.setChecked(settings.auto_next_hand)
        self.big_blinds_check.setChecked(settings.show_in_big_blinds)
        self.history_check.setChecked(settings.show_history)
        self.four_colors_check.setChecked(settings.four_color_deck)
        self.hints_check.setChecked(settings.bankroll_hints)
        self.to_front_check.setChecked(settings.table_to_front)
        self.confirm_fold_check.setChecked(settings.confirm_free_fold)
        self.accuracy_combo.setCurrentIndex(
            self.accuracy_combo.findData(settings.equity_accuracy)
        )
        self.replayer_stats_check.setChecked(settings.replayer_stats)
        self.runout_check.setChecked(settings.runout_equity)

        for widget in widgets:
            widget.blockSignals(False)

        self._show_keys(settings.keybindings)
        self._show_volume(settings.sound_volume)
        self._enable_sound_widgets(settings.sound_effects)
        self.name_error.hide()

    # --- Controls --------------------------------------------------------------------

    def _show_keys(self, changed: dict[str, str]) -> None:
        self._keys = dict(DEFAULT_KEYS)
        self._keys.update(
            {
                name: normalized(keys)
                for name, keys in changed.items()
                if name in self._keys
            }
        )

        for name, edit in self.key_edits.items():
            edit.show_keys(self._keys[name])
            self._show_reset(name)

        self.keys_error.hide()

    def _show_reset(self, name: str) -> None:
        self.key_resets[name].setEnabled(
            self._keys[name] != normalized(DEFAULT_KEYS[name])
        )

    def set_key(self, name: str, keys: str) -> bool:
        """Give a shortcut new keys ("": none), unless another shortcut
        working in the same windows has them; True once done."""
        keys = normalized(keys)
        wanted = dict(self._keys)
        wanted[name] = keys
        clash = next((pair for pair in conflicts(wanted) if name in pair), None)

        if clash is not None:
            other = ACTION_BY_NAME[clash[0] if clash[1] == name else clash[1]]
            self.keys_error.setText(
                f"{shown(keys)} is already the shortcut of “{other.label}” "
                f"({other.group}): pick other keys, or change that one first."
            )
            self.keys_error.show()
            self.key_edits[name].show_keys(self._keys[name])
            return False

        self.keys_error.hide()
        self.key_edits[name].show_keys(keys)

        if keys != self._keys[name]:
            self._keys = wanted
            self._show_reset(name)
            self.setting_changed.emit("keybindings", overrides(self._keys))

        return True

    def _on_keys_edited(self, edit: KeyEdit) -> None:
        self.set_key(edit.name, edit.keys)

    def _on_keys_cleared(self, edit: KeyEdit) -> None:
        """The ✕ button empties the keys without finishing an edit."""
        if not edit.keys and self._keys[edit.name]:
            self.set_key(edit.name, "")

    def restore_default_keys(self) -> None:
        self._show_keys({})
        self.setting_changed.emit("keybindings", {})

    # --- Profile ---------------------------------------------------------------------

    def play_preview(self) -> None:
        self.sounds.play(PREVIEW_SOUND)

    def _on_name_edited(self) -> None:
        name = self.name_edit.text().strip()

        try:
            check_player_name(name)
        except ValueError as error:
            self.name_error.setText(str(error))
            self.name_error.show()
            return

        self.name_error.hide()

        if name != self._saved_name:
            self._saved_name = name
            self.setting_changed.emit("player_name", name)

    def _on_sound_toggled(self, enabled: bool) -> None:
        self._enable_sound_widgets(enabled)
        self.setting_changed.emit("sound_effects", enabled)

    def _enable_sound_widgets(self, enabled: bool) -> None:
        self.volume_slider.setEnabled(enabled)
        self.turn_alert_check.setEnabled(enabled)

    def _on_volume_changed(self, value: int) -> None:
        self._show_volume(value)
        self.setting_changed.emit("sound_volume", value)

        if not self.volume_slider.isSliderDown():  # Keys or a click on the bar.
            self.play_preview()

    def _show_volume(self, value: int) -> None:
        self.volume_label.setText(f"{value}%")

    def done(self, result: int) -> None:
        """A name left invalid is not kept: the saved one comes back."""
        self._on_name_edited()
        self.name_edit.setText(self._saved_name)
        super().done(result)
