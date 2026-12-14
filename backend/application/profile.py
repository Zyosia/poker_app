"""The user profile: settings and bankroll kept between launches.

The profile is a JSON file with a ``format_version``. It is written to a
temporary file first and then renamed over the previous one, whose last good
version is kept as a backup. A damaged file is never overwritten silently:
the profile is restored from the backup, or the damaged file is kept aside
and the user is told.

The file's location is chosen by the caller (the desktop app uses the OS's
application data folder), so tests use a temporary directory.
"""

import json
import shutil
from dataclasses import dataclass, field, fields
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import Any

from backend.training.progress import TrainingProgress

from .bankroll import Bankroll, BankrollDataError
from .setup import DEFAULT_PLAYER_NAME, check_player_name

PROFILE_FORMAT_VERSION = 1
PROFILE_FILE_NAME = "profile.json"


class ProfileError(ValueError):
    """The profile file cannot be read: invalid JSON or content."""


class BotCards(StrEnum):
    """When the user sees the bots' cards at the tables they play.

    Only the display changes: the bots never see anybody else's cards.
    """

    SHOWDOWN = "showdown"
    """Only the cards shown at showdown (or turned up after an all-in)."""
    HAND_END = "hand_end"
    """Every bot's cards once the hand is over, folded hands included."""
    ALWAYS = "always"
    """Face up during the whole hand (to study or tune the bots)."""


class EquityAccuracy(StrEnum):
    """How many random boards estimate an equity that cannot be counted
    exactly (V3.4.4): the replayer's Stats mode and the session statistics."""

    FAST = "fast"
    """Fewer boards: the numbers come at once (about ±1.5% to ±2%)."""
    PRECISE = "precise"
    """Five times as many: about twice as precise, refined in the
    background."""


MAX_VOLUME = 100


@dataclass
class UserSettings:
    """Preferences of the user."""

    show_in_big_blinds: bool = False
    """Show stacks, bets and the pot in big blinds instead of chips."""
    cash_clock: str = ""
    """The action clock the user chose for cash games ("": the default)."""
    tournament_clock: str = ""
    spin_clock: str = ""
    bankroll_hints: bool = True
    """Warn (without blocking) when a buy-in is a large share of the bankroll."""
    table_speed: str = ""
    """The table speed the user picked ("": the default)."""
    auto_next_hand: bool = True
    player_name: str = DEFAULT_PLAYER_NAME
    """Your name at the tables you play."""
    sound_effects: bool = True
    sound_volume: int = 70
    """0 to ``MAX_VOLUME``."""
    turn_alert: bool = True
    """A sound when it is your turn to act."""
    bot_cards: str = BotCards.SHOWDOWN.value
    """A ``BotCards`` value."""
    show_bot_styles: bool = False
    """Each bot's play style under its name at the table (V3.2): off by
    default, so the user can try to spot the styles first."""
    four_color_deck: bool = False
    """Diamonds blue and clubs green, so the four suits never look alike."""
    table_to_front: bool = True
    """Multi-tabling: the table waiting for you comes to the front."""
    show_history: bool = True
    """The hand history beside the tables you play."""
    replayer_stats: bool = False
    """The replayer's Stats mode (V3.4.3): equity at every step."""
    equity_accuracy: str = EquityAccuracy.FAST.value
    """An ``EquityAccuracy`` value (V3.4.4)."""
    runout_equity: bool = True
    """Each player's chance of winning shown at the tables once the cards
    are turned face up after an all-in (V3.4.4)."""
    confirm_free_fold: bool = False
    """Ask before folding a hand that could check for free (V3.4.4)."""
    keybindings: dict[str, str] = field(default_factory=dict)
    """The keyboard shortcuts the user changed (V3.4.4), by name: only the
    ones that differ from the defaults; "" turns a shortcut off."""

    def to_dict(self) -> dict[str, Any]:
        data = {item.name: getattr(self, item.name) for item in fields(self)}
        data["keybindings"] = dict(self.keybindings)  # A copy, never shared.

        return data

    @classmethod
    def from_dict(cls, data: object) -> "UserSettings":
        """Read the settings; unknown keys are ignored, missing ones default."""
        if not isinstance(data, dict):
            raise ProfileError("The settings are not an object.")

        settings = cls()

        for item in fields(cls):
            if item.name not in data:
                continue

            value = data[item.name]
            expected = type(getattr(settings, item.name))

            if type(value) is not expected:
                raise ProfileError(f"The setting {item.name} has an invalid value.")

            setattr(settings, item.name, value)

        settings._check_values()

        return settings

    def _check_values(self) -> None:
        """The settings whose type alone does not make them valid."""
        try:
            check_player_name(self.player_name)
        except ValueError as error:
            raise ProfileError(str(error)) from error

        if not 0 <= self.sound_volume <= MAX_VOLUME:
            raise ProfileError("The setting sound_volume has an invalid value.")

        if self.bot_cards not in tuple(BotCards):
            raise ProfileError("The setting bot_cards has an invalid value.")

        if self.equity_accuracy not in tuple(EquityAccuracy):
            raise ProfileError("The setting equity_accuracy has an invalid value.")

        if not all(
            isinstance(name, str) and isinstance(keys, str)
            for name, keys in self.keybindings.items()
        ):
            raise ProfileError("The setting keybindings has an invalid value.")


@dataclass
class UserProfile:
    """Everything saved for the user."""

    settings: UserSettings = field(default_factory=UserSettings)
    bankroll: Bankroll = field(default_factory=Bankroll)
    training: TrainingProgress = field(default_factory=TrainingProgress)
    """The Trainer's answers and quizzes (V3.4.1)."""

    def to_dict(self) -> dict[str, Any]:
        return {
            "format_version": PROFILE_FORMAT_VERSION,
            "settings": self.settings.to_dict(),
            "bankroll": self.bankroll.to_dict(),
            "training": self.training.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: object) -> "UserProfile":
        if not isinstance(data, dict):
            raise ProfileError("The profile is not an object.")

        version = data.get("format_version")

        if version != PROFILE_FORMAT_VERSION:
            raise ProfileError(
                f"Unsupported profile format version {version!r}; "
                f"this version of the application reads version "
                f"{PROFILE_FORMAT_VERSION}."
            )

        try:
            bankroll = (
                Bankroll.from_dict(data["bankroll"])
                if "bankroll" in data
                else Bankroll()
            )
        except BankrollDataError as error:
            raise ProfileError(str(error)) from error

        return cls(
            settings=UserSettings.from_dict(data.get("settings", {})),
            bankroll=bankroll,
            training=TrainingProgress.from_dict(data.get("training")),
        )


def read_profile(path: Path) -> UserProfile:
    """Read a profile file; raises ``ProfileError`` if it cannot be used."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ProfileError(f"{path.name} cannot be read: {error}") from error

    return UserProfile.from_dict(data)


class ProfileStore:
    """The user profile and the file it is saved in.

    Without a path the profile only lives in memory: nothing is read or
    written (used by tests and when no data folder is available).
    """

    def __init__(self, path: Path | None = None) -> None:
        self.path = path
        self.warning: str | None = None
        """A message for the user when the saved profile could not be used."""
        self.profile = self._load() if path is not None else UserProfile()

    @property
    def backup_path(self) -> Path | None:
        return None if self.path is None else self.path.with_suffix(".bak")

    @property
    def settings(self) -> UserSettings:
        return self.profile.settings

    @property
    def bankroll(self) -> Bankroll:
        return self.profile.bankroll

    @property
    def training(self) -> TrainingProgress:
        return self.profile.training

    def reset_data(self) -> None:
        """Forget the user's data: a new bankroll of 100,000 with an empty
        ledger, the default name and no Trainer progress. The other settings
        stay. The backup file, which holds the previous profile, is deleted
        too."""
        self.profile.bankroll = Bankroll()
        self.profile.training.clear()
        self.profile.settings.player_name = UserSettings().player_name
        self.save()

        if self.backup_path is not None:
            self.backup_path.unlink(missing_ok=True)

    def save(self) -> None:
        """Write the profile atomically, keeping the previous file as backup."""
        if self.path is None:
            return

        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = self.path.with_suffix(".tmp")
        temporary_path.write_text(
            json.dumps(self.profile.to_dict(), indent=4, ensure_ascii=False),
            encoding="utf-8",
        )

        if self.path.exists():
            assert self.backup_path is not None
            shutil.copyfile(self.path, self.backup_path)

        temporary_path.replace(self.path)

    def _load(self) -> UserProfile:
        path = self.path
        backup = self.backup_path
        assert path is not None and backup is not None

        if not path.exists():
            if backup.exists():  # Interrupted between two steps of a save.
                return self._load_backup(path, reason=f"{path.name} is missing")

            return UserProfile()  # First launch.

        try:
            return read_profile(path)
        except ProfileError as error:
            kept = self._keep_damaged_file(path)
            reason = f"{error} (the damaged file was kept as {kept.name})"

            if backup.exists():
                return self._load_backup(path, reason=reason)

            self.warning = f"Your profile could not be loaded: {reason}."
            return UserProfile()

    def _load_backup(self, path: Path, reason: str) -> UserProfile:
        backup = self.backup_path
        assert backup is not None

        try:
            profile = read_profile(backup)
        except ProfileError as error:
            self.warning = (
                f"Your profile could not be loaded: {reason}; "
                f"the backup is damaged too: {error}."
            )
            return UserProfile()

        self.warning = f"Your profile was restored from its backup: {reason}."
        return profile

    @staticmethod
    def _keep_damaged_file(path: Path) -> Path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        kept = path.with_name(f"{path.stem}.damaged_{timestamp}{path.suffix}")
        path.replace(kept)

        return kept
