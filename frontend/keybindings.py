"""The keyboard shortcuts (V3.4.4): one list, shown and changed in the
settings.

Every shortcut of the application is a ``KeyAction``: what it does, where it
works (its group) and its default keys. The user's own keys are saved with
the profile (``UserSettings.keybindings``: only the ones changed, "" for a
shortcut turned off). ``KEYMAP`` holds the keys in use; the screens bind
their shortcuts through it, so a key changed in the settings works at once,
in every window open, and the tooltips name the new key.

Two shortcuts of the same group cannot share a key, nor a shortcut of the
General group and any other: Qt would run neither (``conflicts``).
"""

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass

import shiboken6
from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QKeyEvent, QKeySequence, QShortcut
from PySide6.QtWidgets import QWidget

GENERAL = "General"
TABLES = "Tables"
REPLAYER = "Replayer"
SESSIONS = "Session browser"
TRAINER = "Trainer"
EQUITY = "Equity calculator"
GROUPS = (GENERAL, TABLES, REPLAYER, SESSIONS, TRAINER, EQUITY)


@dataclass(frozen=True)
class KeyAction:
    """One shortcut: ``name`` identifies it in the profile."""

    name: str
    label: str
    group: str
    default: str
    """In ``QKeySequence`` portable text, such as "Ctrl+G" ("": none)."""


ACTIONS: tuple[KeyAction, ...] = (
    KeyAction("settings", "Open the settings", GENERAL, "Ctrl+,"),
    KeyAction("guide", "Open the guide", GENERAL, "Ctrl+G"),
    KeyAction(
        "tile", "Arrange the tables or the replays side by side", GENERAL, "Ctrl+T"
    ),
    KeyAction("table.fold", "Fold", TABLES, "F"),
    KeyAction("table.call", "Check or call", TABLES, "C"),
    KeyAction("table.raise", "Bet or raise (the amount chosen)", TABLES, "R"),
    KeyAction("table.pause", "Pause the table", TABLES, "P"),
    KeyAction("table.replay", "Replay the last hand", TABLES, "H"),
    KeyAction("replayer.first", "Back to the deal", REPLAYER, "Home"),
    KeyAction("replayer.previous", "Previous step", REPLAYER, "Left"),
    KeyAction("replayer.play", "Play or pause", REPLAYER, "Space"),
    KeyAction("replayer.next", "Next step", REPLAYER, "Right"),
    KeyAction("replayer.last", "End of the hand", REPLAYER, "End"),
    KeyAction("replayer.previous_hand", "Previous hand", REPLAYER, "PgUp"),
    KeyAction("replayer.next_hand", "Next hand", REPLAYER, "PgDown"),
    KeyAction("replayer.stats", "Stats mode on or off", REPLAYER, "S"),
    KeyAction("replayer.show_all", "Show all cards", REPLAYER, "A"),
    KeyAction("replayer.big_blinds", "Amounts in big blinds", REPLAYER, "B"),
    KeyAction(
        "sessions.tab", "Switch between Hands and Statistics", SESSIONS, "Ctrl+Tab"
    ),
    KeyAction("sessions.delete", "Delete the selected sessions", SESSIONS, "Del"),
    KeyAction("trainer.fold", "Fold", TRAINER, "F"),
    KeyAction("trainer.call", "Call", TRAINER, "C"),
    KeyAction("trainer.limp", "Limp", TRAINER, "L"),
    KeyAction("trainer.raise", "Raise", TRAINER, "R"),
    KeyAction("trainer.all_in", "All-in", TRAINER, "A"),
    KeyAction("trainer.size1", "First raise size", TRAINER, "1"),
    KeyAction("trainer.size2", "Second raise size", TRAINER, "2"),
    KeyAction("trainer.size3", "Third raise size", TRAINER, "3"),
    KeyAction("trainer.size4", "Fourth raise size", TRAINER, "4"),
    KeyAction("trainer.next", "Next question (Enter works too)", TRAINER, "Space"),
    KeyAction("equity.calculate", "Calculate (F5 works too)", EQUITY, "Ctrl+Return"),
)
ACTION_BY_NAME = {action.name: action for action in ACTIONS}
DEFAULT_KEYS = {action.name: action.default for action in ACTIONS}


def normalized(keys: str) -> str:
    """The keys in portable text, written one way ("ctrl+g" → "Ctrl+G")."""
    return QKeySequence(keys).toString(QKeySequence.SequenceFormat.PortableText)


def shown(keys: str) -> str:
    """The keys as the user's system writes them ("" stays "")."""
    return QKeySequence(keys).toString(QKeySequence.SequenceFormat.NativeText)


def overlap(first: str, second: str) -> bool:
    """Shortcuts of these groups can be pressed in the same window."""
    return first == second or GENERAL in (first, second)


def conflicts(keys: Mapping[str, str]) -> list[tuple[str, str]]:
    """Pairs of shortcuts (names) given the same keys where both work."""
    pairs = []
    names = [name for name in ACTION_BY_NAME if keys.get(name)]

    for index, first in enumerate(names):
        for second in names[index + 1 :]:
            same = normalized(keys[first]) == normalized(keys[second])

            if same and overlap(
                ACTION_BY_NAME[first].group, ACTION_BY_NAME[second].group
            ):
                pairs.append((first, second))

    return pairs


def overrides(keys: Mapping[str, str]) -> dict[str, str]:
    """What the profile keeps: only the keys that differ from the defaults."""
    return {
        name: normalized(keys[name])
        for name in ACTION_BY_NAME
        if name in keys and normalized(keys[name]) != normalized(DEFAULT_KEYS[name])
    }


class Keymap(QObject):
    """The keys in use, and the shortcuts and tooltips bound to them."""

    changed = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.keys: dict[str, str] = dict(DEFAULT_KEYS)
        self._shortcuts: list[tuple[QShortcut, str]] = []
        self._tooltips: list[tuple[QWidget, str, str]] = []

    def key(self, name: str) -> str:
        """The keys of a shortcut in portable text ("": turned off)."""
        return self.keys[name]

    def text(self, name: str) -> str:
        """The keys of a shortcut, as shown to the user."""
        return shown(self.keys[name])

    def set_keys(self, changed: Mapping[str, str]) -> None:
        """The defaults, with the user's own keys over them (unknown
        shortcuts are ignored); every bound shortcut follows."""
        keys = dict(DEFAULT_KEYS)

        for name, value in changed.items():
            if name in keys and isinstance(value, str):
                keys[name] = normalized(value)

        if keys == self.keys:
            return

        self.keys = keys
        self._shortcuts = [(s, n) for s, n in self._shortcuts if shiboken6.isValid(s)]
        self._tooltips = [t for t in self._tooltips if shiboken6.isValid(t[0])]

        for shortcut, name in self._shortcuts:
            shortcut.setKey(QKeySequence(self.keys[name]))

        for widget, name, tooltip in self._tooltips:
            widget.setToolTip(self.tooltip_text(name, tooltip))

        self.changed.emit()

    def shortcut(
        self,
        parent: QWidget,
        name: str,
        slot: Callable[[], object],
        context: Qt.ShortcutContext = Qt.ShortcutContext.WindowShortcut,
    ) -> QShortcut:
        """A shortcut of ``parent`` running ``slot``, on the keys of ``name``."""
        shortcut = QShortcut(QKeySequence(self.keys[name]), parent)
        shortcut.setContext(context)
        shortcut.activated.connect(slot)
        self._shortcuts.append((shortcut, name))

        return shortcut

    def tooltip(self, widget: QWidget, name: str, tooltip: str) -> None:
        """``tooltip``, followed by the keys of ``name`` while it has some."""
        widget.setToolTip(self.tooltip_text(name, tooltip))
        self._tooltips = [t for t in self._tooltips if t[0] is not widget]
        self._tooltips.append((widget, name, tooltip))

    def tooltip_text(self, name: str, tooltip: str) -> str:
        keys = self.text(name)

        return f"{tooltip} ({keys})" if keys else tooltip

    def matches(self, names: Iterable[str], event: QKeyEvent) -> str | None:
        """Which of ``names`` the key pressed is the shortcut of, if any."""
        pressed = QKeySequence(event.keyCombination())

        for name in names:
            keys = self.keys[name]

            if keys and QKeySequence(keys).matches(pressed) == (
                QKeySequence.SequenceMatch.ExactMatch
            ):
                return name

        return None


KEYMAP = Keymap()
"""The keys of the whole application."""
