"""The hand replayer (V1.1): a saved hand, step by step, on the table.

The hand is dealt again through the engine (``backend.application.replay``),
so the table shows exactly what it showed while the hand was played: your
cards, the bets, the pot, the cards turned face up after an all-in with each
player's chance of winning, and the showdown. "Show all cards" also shows
the cards nobody saw. Hands saved before V1.1 cannot be replayed (their
cards were not recorded): their history is shown as text.

V3.4.3: the **Stats** mode (S) shows each player's equity at every step,
on the table and in a panel under the history, with the pot odds of every
decision and the equity by street (``backend.application.replay_stats``).
The equity of the step shown is counted at once; the rest of the hand is
counted in the background, one situation per frame. A timeline slider and
a list of the session's hands move around faster.

V3.4.4: every replayer opens in a frame of the replayer ground
(``ReplayerGround``), several at once. Its shortcuts are the user's
(``KEYMAP``) and only work on the replay in front (the one with the focus),
so the replays never steal each other's keys. With the Precise accuracy the
equity shown refines in the background, the margin shrinking as it goes.
"""

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from backend.application.game_modes import MODE_LABELS
from backend.application.hand_records import HandRecord, SessionRecord
from backend.application.replay import HandReplay, ReplayError
from backend.application.replay_stats import (
    ESTIMATE_EVALUATIONS,
    EquityView,
    ReplayEquity,
    StateKey,
    StepFacts,
    replay_facts,
    street_starts,
)
from backend.poker_engine.constants import Card
from backend.poker_engine.models import ActionEvent, Hand
from frontend import theme
from frontend.components.hand_history import (
    HISTORY_WIDTH,
    HandHistoryView,
    HistoryEntry,
    Tone,
)
from frontend.components.table_widget import TableWidget
from frontend.formatting import describe_result, format_cards, format_chips
from frontend.keybindings import KEYMAP
from frontend.pacing import DEFAULT_TABLE_SPEED, TABLE_SPEEDS, table_speed
from frontend.runout import RunoutEquity

from .game_screen import build_table_state
from .replay_stats_panel import ReplayStatsPanel, percent


def action_entry(event: ActionEvent, timed_out: tuple[int, ...]) -> HistoryEntry:
    suffix = " (ran out of time)" if event.sequence in timed_out else ""

    return lambda view: view.add_action(event, suffix=suffix)


def street_entry(street: str, board: tuple[Card, ...]) -> HistoryEntry:
    return lambda view: view.add_section(
        street.capitalize(), board, line=f"*** {street} *** {format_cards(board)}"
    )


def revealed_entry() -> HistoryEntry:
    return lambda view: view.add_section(
        "Cards revealed", line="*** Cards revealed ***"
    )


def cards_entry(
    player: str, cards: tuple[Card, ...], detail: str, line: str
) -> HistoryEntry:
    return lambda view: view.add_cards(player, cards, detail, line=line)


def note_entry(text: str, tone: Tone = Tone.NOTE) -> HistoryEntry:
    return lambda view: view.add_note(text, tone)


def hand_header(session: SessionRecord, record: HandRecord) -> list[HistoryEntry]:
    """The hand's number and blinds, and your cards."""
    blinds = record.blind_level.describe()
    entries: list[HistoryEntry] = [
        lambda view: view.start_hand(
            record.number, blinds, line=f"── Hand #{record.number} — blinds {blinds} ──"
        )
    ]
    cards = record.hole_cards(session.human)

    if cards and session.human not in record.hidden:
        line = f"Dealt to {session.human}: {format_cards(cards)}"
        entries.append(lambda view: view.add_section("Your cards", cards, line=line))

    return entries


def record_history(session: SessionRecord, record: HandRecord) -> list[HistoryEntry]:
    """The history of a hand from its record alone (no replay needed)."""
    entries = hand_header(session, record)
    streets = iter(record.streets[1:])
    street = record.streets[0].street if record.streets else None

    for event in record.actions:
        while event.street != street:
            dealt = next(streets)
            street = dealt.street
            entries.append(street_entry(street, dealt.community_cards))

        entries.append(action_entry(event, record.timed_out_actions))

        if event.sequence == record.revealed_after_action:
            entries.append(revealed_entry())

    for dealt in streets:
        entries.append(street_entry(dealt.street, dealt.community_cards))

    for name, evaluation in record.showdown.items():
        entries.append(note_entry(f"{name} shows {evaluation.name}"))

    entries += [
        note_entry(f"{name} wins {amount}", Tone.RESULT)
        for name, amount in record.payouts.items()
    ]

    return entries


class ReplayerScreen(QWidget):
    """Replays the hands of a saved session."""

    back_requested = Signal()
    show_in_big_blinds_changed = Signal(bool)
    stats_mode_changed = Signal(bool)
    hand_shown = Signal()
    """A new hand is shown (its title changes)."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.session: SessionRecord | None = None
        self.equity_evaluations = ESTIMATE_EVALUATIONS
        """The Stats mode's estimates count this many (the accuracy)."""
        self.hand_index = 0
        self.replay: HandReplay | None = None
        self.hand: Hand | None = None
        self.step = 0
        self._step_entries: list[list[HistoryEntry]] = []
        """What each step adds to the history (step 0: the deal)."""
        self._equity = RunoutEquity()
        self.facts: list[StepFacts] = []
        """What the table holds after each step (the Stats mode)."""
        self.stats_equity: ReplayEquity | None = None
        self._stats_timer = QTimer(self)
        self._stats_timer.setInterval(0)
        self._stats_timer.timeout.connect(self._count_next_state)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._on_timer)

        self.info_label = QLabel()
        self.info_label.setObjectName("sectionTitle")
        self.first_button = QPushButton("|◀")
        self.previous_button = QPushButton("◀")
        self.play_button = QPushButton("Play")
        self.next_button = QPushButton("▶")
        self.last_button = QPushButton("▶|")
        self.step_label = QLabel()
        self.step_slider = QSlider(Qt.Orientation.Horizontal)
        self.step_slider.setToolTip("Drag to any step of the hand.")
        self.step_slider.setPageStep(1)
        self.step_slider.valueChanged.connect(self._on_slider_moved)
        self.hand_combo = QComboBox()
        self.hand_combo.setToolTip("Every hand of the session: pick one to replay it.")
        self.hand_combo.setMinimumContentsLength(18)
        self.hand_combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self.hand_combo.currentIndexChanged.connect(self._on_hand_picked)
        self._listed_session: SessionRecord | None = None
        self.previous_hand_button = QPushButton("◀ Hand")
        self.next_hand_button = QPushButton("Hand ▶")
        self.speed_combo = QComboBox()

        for speed in TABLE_SPEEDS:
            self.speed_combo.addItem(speed.name, speed.name)

        self.speed_combo.setCurrentIndex(self.speed_combo.findData(DEFAULT_TABLE_SPEED))
        self.show_all_check = QCheckBox("Show all cards")
        self.show_all_check.toggled.connect(self._render)
        self.big_blinds_check = QCheckBox("Show in BB")
        self.stats_check = QCheckBox("Stats")
        self.stats_check.toggled.connect(self._on_stats_toggled)
        self.big_blinds_check.toggled.connect(self._on_big_blinds_toggled)
        self.back_button = QPushButton("Back")

        self.first_button.clicked.connect(lambda: self.go_to(0))
        self.previous_button.clicked.connect(lambda: self.go_to(self.step - 1))
        self.play_button.clicked.connect(self.toggle_play)
        self.next_button.clicked.connect(lambda: self.go_to(self.step + 1))
        self.last_button.clicked.connect(self._go_to_end)
        self.previous_hand_button.clicked.connect(lambda: self._show_other_hand(-1))
        self.next_hand_button.clicked.connect(lambda: self._show_other_hand(1))
        self.back_button.clicked.connect(self._on_back_clicked)

        for button in (
            self.first_button,
            self.previous_button,
            self.play_button,
            self.next_button,
            self.last_button,
            self.previous_hand_button,
            self.next_hand_button,
            self.back_button,
        ):
            button.setObjectName("small")

        self._bind_keys()

        self.table_widget = TableWidget()
        self.message_label = QLabel()
        self.message_label.setObjectName("statusText")
        self.message_label.setWordWrap(True)
        self.message_label.setContentsMargins(40, 40, 40, 40)
        self.view_stack = QStackedWidget()
        self.view_stack.addWidget(self.table_widget)
        self.view_stack.addWidget(self.message_label)

        self.history_view = HandHistoryView()
        self.history_view.setFixedWidth(HISTORY_WIDTH)
        self._shown_step = -1
        """The last step written in the history (-1: none)."""

        top = QHBoxLayout()
        top.addSpacing(theme.SETTINGS_BUTTON_ROOM)
        top.addWidget(self.info_label, stretch=1)
        top.addWidget(self.stats_check)
        top.addWidget(self.show_all_check)
        top.addWidget(self.big_blinds_check)
        top.addWidget(self.back_button)

        timeline = QHBoxLayout()
        timeline.addWidget(self.step_slider, stretch=1)
        timeline.addWidget(self.step_label)

        controls = QHBoxLayout()
        controls.addWidget(self.previous_hand_button)
        controls.addWidget(self.hand_combo)
        controls.addStretch()

        for widget in (
            self.first_button,
            self.previous_button,
            self.play_button,
            self.next_button,
            self.last_button,
        ):
            controls.addWidget(widget)

        controls.addStretch()
        controls.addWidget(QLabel("Speed"))
        controls.addWidget(self.speed_combo)
        controls.addWidget(self.next_hand_button)

        left = QVBoxLayout()
        left.addLayout(top)
        left.addWidget(self.view_stack, stretch=1)
        left.addLayout(timeline)
        left.addLayout(controls)

        history_title = QLabel("HAND HISTORY")
        history_title.setObjectName("sectionTitle")
        right = QVBoxLayout()
        right.addWidget(history_title)
        right.addWidget(self.history_view, stretch=3)
        self.stats_panel = ReplayStatsPanel()
        self.stats_panel.setFixedWidth(HISTORY_WIDTH)
        self.stats_panel.hide()
        right.addWidget(self.stats_panel, stretch=2)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 16)
        layout.setSpacing(14)
        layout.addLayout(left, stretch=1)
        layout.addLayout(right)

    def _bind_keys(self) -> None:
        """The user's shortcuts, working only while this replay has the
        focus (several replays share the replayer ground)."""
        context = Qt.ShortcutContext.WidgetWithChildrenShortcut

        for name, button, tooltip in (
            ("replayer.first", self.first_button, "Back to the deal"),
            ("replayer.previous", self.previous_button, "Previous step"),
            ("replayer.play", self.play_button, "Play the hand step by step"),
            ("replayer.next", self.next_button, "Next step"),
            ("replayer.last", self.last_button, "End of the hand"),
            ("replayer.previous_hand", self.previous_hand_button, "Previous hand"),
            ("replayer.next_hand", self.next_hand_button, "Next hand"),
            (
                "replayer.stats",
                self.stats_check,
                "Each player's equity (chance of winning) at every step, "
                "and the math of every decision",
            ),
            (
                "replayer.show_all",
                self.show_all_check,
                "Also show the cards nobody saw",
            ),
            ("replayer.big_blinds", self.big_blinds_check, "Amounts in big blinds"),
        ):
            KEYMAP.tooltip(button, name, tooltip)
            KEYMAP.shortcut(
                self, name, lambda button=button: self._press(button), context
            )

    @staticmethod
    def _press(button: QPushButton | QCheckBox) -> None:
        if button.isEnabled() and button.isVisible():
            button.click()

    # --- Hands ---------------------------------------------------------------

    @property
    def record(self) -> HandRecord | None:
        if self.session is None or not self.session.hands:
            return None

        return self.session.hands[self.hand_index]

    @property
    def is_playing(self) -> bool:
        return self.play_button.text() == "Pause"

    def show_hand(self, session: SessionRecord, index: int) -> None:
        """Show hand ``index`` of ``session``, at the deal."""
        self.stop()
        self.session = session
        self.hand_index = max(0, min(index, len(session.hands) - 1))
        record = self.record
        self.replay = None
        self.hand = None
        self._step_entries = []
        self._shown_step = -1
        self.facts = []
        self.stats_equity = None
        self._stats_timer.stop()
        self.history_view.hero = session.human
        self._list_hands(session)

        if record is None:
            self._show_message("This session has no hands.", [])
            self.hand_shown.emit()
            return

        mode = MODE_LABELS[session.mode].upper()
        number = record.hand_id or f"#{record.number}"
        self.info_label.setText(
            f"HAND {number} ({self.hand_index + 1} OF {len(session.hands)})"
            f"   ·   {mode} {record.blind_level.describe()}"
            f"   ·   {session.started:%d %b %Y %H:%M}"
        )

        try:
            self.replay = HandReplay(record)
        except ReplayError as error:
            self._show_message(str(error), record_history(session, record))
            self.hand_shown.emit()
            return

        self._step_entries = self._history_by_step(session, self.replay)
        self.facts = replay_facts(self.replay)
        self.stats_equity = ReplayEquity(
            {
                seat.name: None if seat.name in record.hidden else seat.hole_cards
                for seat in record.seats or ()
            },
            self.equity_evaluations,
        )
        self.step_slider.setRange(0, self.replay.step_count)
        self.view_stack.setCurrentWidget(self.table_widget)
        self.go_to(0)
        self.hand_shown.emit()

    def _show_message(self, text: str, history: list[HistoryEntry]) -> None:
        self.message_label.setText(text)
        self.view_stack.setCurrentWidget(self.message_label)
        self._write_history(history, clear=True)
        self.step_label.setText("")
        self.step_slider.setRange(0, 0)
        self._update_buttons()
        self._update_stats()

    def _show_other_hand(self, offset: int) -> None:
        if self.session is not None:
            self.show_hand(self.session, self.hand_index + offset)

    def _history_by_step(
        self, session: SessionRecord, replay: HandReplay
    ) -> list[list[HistoryEntry]]:
        """What each step adds to the history (the deal first)."""
        record = replay.record
        hand = replay.start()
        blinds = [action_entry(event, ()) for event in hand.actions]
        steps = [
            hand_header(session, record)
            + blinds
            + [lambda view: view.add_section("Pre-flop")]
        ]

        while not hand.finished:
            streets = len(hand.streets)
            event = replay.advance(hand)
            entries = []

            if event is not None:
                entries.append(action_entry(event, record.timed_out_actions))

            if event is not None and event.sequence == hand.revealed_after_action:
                entries.append(revealed_entry())

            for street in hand.streets[streets:]:
                entries.append(street_entry(street.street, street.community_cards))

            if hand.finished:
                entries += self._result_entries(hand, record.hidden)

            steps.append(entries)

        return steps

    @staticmethod
    def _result_entries(hand: Hand, hidden: frozenset[str]) -> list[HistoryEntry]:
        entries: list[HistoryEntry] = []

        if hand.showdown_evaluations:
            entries.append(lambda view: view.add_section("Showdown"))

        for player in hand.table.players:
            evaluation = hand.showdown_evaluations.get(player.name)

            if evaluation is None:
                continue

            name = player.name

            if name in hidden:
                entries.append(cards_entry(name, (), "mucks", f"{name} mucks"))
            else:
                cards = tuple(player.hand)
                line = f"{name} shows {format_cards(cards)} ({evaluation.name})"
                entries.append(cards_entry(name, cards, evaluation.name, line))

        return entries + [
            note_entry(line, Tone.RESULT) for line in describe_result(hand)
        ]

    def _write_history(self, entries: list[HistoryEntry], clear: bool) -> None:
        if clear:
            self.history_view.clear()

        for entry in entries:
            entry(self.history_view)

    # --- Steps ---------------------------------------------------------------

    def go_to(self, step: int) -> None:
        """Show the hand after ``step`` steps (kept within the hand)."""
        replay = self.replay

        if replay is None:
            return

        self.step = max(0, min(step, replay.step_count))
        self.hand = replay.hand_at(self.step)
        self._show_history_to(self.step)
        self.step_label.setText(f"Step {self.step} / {replay.step_count}")
        self.step_slider.blockSignals(True)
        self.step_slider.setValue(self.step)
        self.step_slider.blockSignals(False)
        self._render()
        self._update_buttons()
        self._update_stats()

    def _show_history_to(self, step: int) -> None:
        """The history up to ``step``: only the new steps when going forward,
        written again when going back."""
        forward = step >= self._shown_step >= 0
        first = self._shown_step + 1 if forward else 0
        entries = [
            entry
            for entries in self._step_entries[first : step + 1]
            for entry in entries
        ]
        self._write_history(entries, clear=not forward)
        self._shown_step = step

    def _go_to_end(self) -> None:
        if self.replay is not None:
            self.go_to(self.replay.step_count)

    @property
    def at_end(self) -> bool:
        return self.replay is None or self.step >= self.replay.step_count

    def toggle_play(self) -> None:
        if self.is_playing:
            self.stop()
            return

        if self.replay is None:
            return

        if self.at_end:
            self.go_to(0)

        self.play_button.setText("Pause")
        self._schedule()

    def stop(self) -> None:
        self._timer.stop()
        self.play_button.setText("Play")

    def shut_down(self) -> None:
        """Stop playing and counting: the replay closes."""
        self.stop()
        self._stats_timer.stop()

    def _schedule(self) -> None:
        speed = table_speed(self.speed_combo.currentData())
        self._timer.start(speed.action_delay_ms)

    def _on_timer(self) -> None:
        self.go_to(self.step + 1)

        if self.at_end:
            self.stop()
        else:
            self._schedule()

    def _update_buttons(self) -> None:
        replayable = self.replay is not None
        hands = len(self.session.hands) if self.session is not None else 0

        self.first_button.setEnabled(replayable and self.step > 0)
        self.previous_button.setEnabled(replayable and self.step > 0)
        self.next_button.setEnabled(replayable and not self.at_end)
        self.last_button.setEnabled(replayable and not self.at_end)
        self.play_button.setEnabled(replayable)
        self.previous_hand_button.setEnabled(self.hand_index > 0)
        self.next_hand_button.setEnabled(self.hand_index < hands - 1)
        self.step_slider.setEnabled(replayable)

    def _on_back_clicked(self) -> None:
        self.shut_down()
        self.back_requested.emit()

    # --- Display -------------------------------------------------------------

    @property
    def show_in_big_blinds(self) -> bool:
        return self.big_blinds_check.isChecked()

    def set_show_in_big_blinds(self, enabled: bool) -> None:
        self.big_blinds_check.blockSignals(True)
        self.big_blinds_check.setChecked(enabled)
        self.big_blinds_check.blockSignals(False)
        self._render()

    def _on_big_blinds_toggled(self, enabled: bool) -> None:
        self._render()
        self.show_in_big_blinds_changed.emit(enabled)

    def _render(self) -> None:
        hand, record = self.hand, self.record

        if hand is None or self.session is None or record is None:
            return

        view = self.current_equity()

        if view is not None:
            equities = {
                name: percent(share, view.exact) for name, share in view.shares.items()
            }
        else:
            # A hand nobody saw has stand-in cards: no chances shown for them.
            active = hand.table.get_active_players()
            unseen = any(p.name in record.hidden for p in active)
            equities = {} if unseen else self._equity.texts(hand)

        self.table_widget.set_state(
            build_table_state(
                hand,
                human_name=self.session.human,
                show_all_cards=self.show_all_check.isChecked(),
                in_big_blinds=self.show_in_big_blinds,
                equities=equities,
                hidden=record.hidden,
            )
        )

    # --- Hands list and timeline ---------------------------------------------

    def _list_hands(self, session: SessionRecord) -> None:
        """Fill the list of hands (once per session) and select the hand."""
        combo = self.hand_combo
        combo.blockSignals(True)

        if session is not self._listed_session:
            self._listed_session = session
            combo.clear()

            for record in session.hands:
                combo.addItem(self._hand_label(session, record))

        combo.setCurrentIndex(self.hand_index)
        combo.blockSignals(False)

    @staticmethod
    def _hand_label(session: SessionRecord, record: HandRecord) -> str:
        """For example "#12  A♠ K♦  +120"."""
        human = session.human
        parts = [f"#{record.number}"]
        cards = record.hole_cards(human)

        if cards and human not in record.hidden:
            parts.append(format_cards(cards))

        if human in record.players:
            net = record.net_result(human)
            parts.append(("+" if net > 0 else "") + format_chips(net) if net else "0")

        return "  ".join(parts)

    def _on_hand_picked(self, index: int) -> None:
        if self.session is not None and index >= 0 and index != self.hand_index:
            self.show_hand(self.session, index)

    def _on_slider_moved(self, step: int) -> None:
        if step != self.step:
            self.stop()
            self.go_to(step)

    # --- Stats mode ----------------------------------------------------------

    @property
    def stats_mode(self) -> bool:
        return self.stats_check.isChecked()

    def set_stats_mode(self, enabled: bool) -> None:
        """Turn the Stats mode on or off without telling the settings."""
        self.stats_check.blockSignals(True)
        self.stats_check.setChecked(enabled)
        self.stats_check.blockSignals(False)
        self._apply_stats_mode()

    def _on_stats_toggled(self, enabled: bool) -> None:
        self._apply_stats_mode()
        self.stats_mode_changed.emit(enabled)

    def _apply_stats_mode(self) -> None:
        self.stats_panel.setVisible(self.stats_mode)
        self._render()
        self._update_stats()

    def current_equity(self) -> EquityView | None:
        """The equity at the step shown, in Stats mode (counted if needed)."""
        if not self.stats_mode or self.stats_equity is None or not self.facts:
            return None

        return self.stats_equity.view(self.facts[self.step].key)

    def set_equity_evaluations(self, evaluations: int) -> None:
        """The accuracy of the Stats mode's estimates (the settings); the
        hand shown is refined up to it, or kept as counted."""
        self.equity_evaluations = evaluations

        if self.stats_equity is not None:
            self.stats_equity.set_evaluations(evaluations)
            self._update_stats()

    def _update_stats(self) -> None:
        """Show the statistics of the step, and count the rest of the hand in
        the background."""
        equity = self.stats_equity

        if not self.stats_mode or equity is None or not self.facts:
            self._stats_timer.stop()

            if self.stats_mode:
                self.stats_panel.decision_label.setText(
                    "No statistics: this hand cannot be replayed."
                )

            return

        self._show_stats()

        if self._pending_states():
            self._stats_timer.start()

    def _shown_keys(self) -> list[StateKey]:
        """The states the panel shows: the step's, and the one before it
        when a decision was made there."""
        keys = [self.facts[self.step].key]

        if self.step > 0 and self.facts[self.step - 1].decision is not None:
            keys.append(self.facts[self.step - 1].key)

        return keys

    def _show_stats(self) -> None:
        equity = self.stats_equity

        if equity is None or not self.facts:
            return

        facts = self.facts[self.step]
        previous = self.facts[self.step - 1] if self.step > 0 else None
        before = (
            equity.view(previous.key)
            if previous is not None and previous.decision is not None
            else None
        )
        self.stats_panel.show_step(
            facts, previous, equity.view(facts.key), before, equity.hole_cards
        )
        self._show_streets()

    def _pending_states(self) -> list[StateKey]:
        """The situations of the hand not counted to the end yet: the ones
        shown first, then the streets, then the rest."""
        equity = self.stats_equity

        if equity is None or not self.facts:
            return []

        starts = [self.facts[step].key for _, step in street_starts(self.facts)]
        keys = list(
            dict.fromkeys(
                self._shown_keys() + starts + [fact.key for fact in self.facts]
            )
        )

        return [key for key in keys if not equity.done(key)]

    def _count_next_state(self) -> None:
        pending = self._pending_states()

        if not pending or self.stats_equity is None:
            self._stats_timer.stop()
            return

        key = pending[0]
        self.stats_equity.refine(key)

        if not self.stats_mode:
            return

        if key in self._shown_keys():
            self._show_stats()  # The numbers shown get more precise.
            self._render()
        else:
            self._show_streets()

    def _show_streets(self) -> None:
        equity = self.stats_equity
        record = self.record

        if equity is None or record is None:
            return

        starts = street_starts(self.facts)
        columns = []
        current = 0

        for index, (street, step) in enumerate(starts):
            fact = self.facts[step]
            view = equity.known(fact.key)
            texts = {
                name: (
                    "—"
                    if name not in fact.active
                    else percent(view.shares[name], view.exact)
                    if view is not None
                    else ""
                )
                for name in record.players
            }
            columns.append((street, texts))

            if step <= self.step:
                current = index

        self.stats_panel.show_streets(record.players, columns, current)

    def finish_stats(self) -> None:
        """Count every situation of the hand at once (tests)."""
        while self._pending_states() and self.stats_equity is not None:
            self.stats_equity.refine(self._pending_states()[0])

        self._stats_timer.stop()
        self._update_stats()
