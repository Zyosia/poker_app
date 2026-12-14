"""The session browser (V1.1): saved games, their result, chip graph and hands.

Every game played in the application is saved in the sessions folder. The
browser lists them, most recent first; a session shows your result, your
chips hand after hand, and every hand, which the replayer opens.

PokerStars and Winamax hand histories opened here are kept in the library
(V2.1), and a session can be deleted, after a confirmation.

V3.4.3: several sessions can be selected together (Ctrl+click, Shift+click,
Ctrl+A): their hands, their graph and their **statistics** add up. Each
session is counted once, a few hands at a time between two frames, and kept:
changing the selection afterwards is instant. The graph also draws the
all-in expectation, and the hands can be filtered (won, lost, showdowns,
all-ins, ...).

V3.4.4: several sessions are deleted at once (Delete key), after one
confirmation; the hands replay in the replayer ground. The all-in
expectation is counted at the accuracy chosen in the settings, a little at
a time whatever it is.
"""

import time
from collections.abc import Callable, Sequence
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from backend.application.game_modes import MODE_LABELS, GameMode
from backend.application.hand_records import (
    FORCED_ACTIONS,
    HandRecord,
    SessionLibrary,
    SessionRecord,
)
from backend.application.persistence import SessionFileError
from backend.poker_engine.blinds import BlindLevel
from backend.poker_engine.constants import ActionType, Street
from backend.simulation.session_stats import (
    ESTIMATE_EVALUATIONS,
    SessionCounter,
    SessionStats,
    combine,
)
from frontend import theme
from frontend.components.line_chart import ChartPoint, LineChart
from frontend.formatting import format_cards, format_chips
from frontend.keybindings import KEYMAP

from .arena_results_screen import SortableItem
from .session_stats_panel import SessionStatsPanel

SESSION_COLUMNS = ("Date", "Mode", "Hands", "Result", "Replays")
HAND_COLUMNS = ("Hand", "Blinds", "Position", "Cards", "Board", "Result", "Pot")
ORDINALS = {1: "1st", 2: "2nd", 3: "3rd"}
COUNT_BUDGET_S = 0.03
"""Counting runs this long between two frames, so the screen stays fluid."""
VOLUNTARY = (ActionType.CALL, ActionType.RAISE, ActionType.ALL_IN)

HandFilter = Callable[[HandRecord, str], bool]


def played(hand: HandRecord, human: str) -> bool:
    """You put chips in before the flop of your own will (VPIP)."""
    return any(
        e.player == human
        and e.street == Street.PREFLOP
        and e.action in VOLUNTARY
        and e.action not in FORCED_ACTIONS
        for e in hand.actions
    )


def all_in(hand: HandRecord, human: str) -> bool:
    """You were in the pot when the betting closed with an all-in."""
    return hand.revealed_after_action is not None and human in hand.showdown


HAND_FILTERS: dict[str, HandFilter] = {
    "All hands": lambda hand, human: True,
    "Hands you played": played,
    "Hands won": lambda hand, human: hand.net_result(human) > 0,
    "Hands lost": lambda hand, human: hand.net_result(human) < 0,
    "Showdowns": lambda hand, human: human in hand.showdown,
    "All-ins": all_in,
}


LISTED_IN_CONFIRMATION = 6
"""Sessions named one by one when asking before deleting several."""


def session_name(session: SessionRecord) -> str:
    if session.imported:
        return f"the {session.source} hand history {session.path.name}"

    return f"the session of {session.started:%d %b %Y %H:%M}"


def deletion_text(sessions: Sequence[SessionRecord]) -> str:
    """What deleting ``sessions`` is about to do, to confirm."""
    hands = sum(len(session.hands) for session in sessions)

    if len(sessions) == 1:
        return (
            f"Delete {session_name(sessions[0])} ({hands} hands)?\n\n"
            "Its hands will no longer be listed, replayed or counted in your "
            "stats. This cannot be undone."
        )

    names = [f"• {session_name(s)}" for s in sessions[:LISTED_IN_CONFIRMATION]]

    if len(sessions) > LISTED_IN_CONFIRMATION:
        names.append(f"• and {len(sessions) - LISTED_IN_CONFIRMATION} more")

    return (
        f"Delete these {len(sessions)} sessions ({hands} hands)?\n\n"
        + "\n".join(names)
        + "\n\nTheir hands will no longer be listed, replayed or counted in "
        "your stats. This cannot be undone."
    )


def confirm_delete(parent: QWidget, sessions: Sequence[SessionRecord]) -> bool:
    """Ask before deleting sessions: it cannot be undone. No is the default."""
    answer = QMessageBox.question(
        parent,
        "Delete the session" if len(sessions) == 1 else "Delete the sessions",
        deletion_text(sessions),
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        QMessageBox.StandardButton.No,
    )

    return answer == QMessageBox.StandardButton.Yes


def signed(chips: int) -> str:
    return ("+" if chips > 0 else "") + format_chips(chips)


def short_blinds(level: BlindLevel) -> str:
    """For example "30/60, ante 60"."""
    text = f"{level.small_blind}/{level.big_blind}"

    return f"{text}, ante {level.ante}" if level.ante else text


def stored_index(table: QTableWidget, row: int) -> int:
    """The list index kept in the first cell of a row (rows can be sorted)."""
    item = table.item(row, 0)
    assert item is not None

    return item.data(Qt.ItemDataRole.UserRole)


def selected_index(table: QTableWidget) -> int | None:
    rows = table.selectionModel().selectedRows()

    return stored_index(table, rows[0].row()) if rows else None


def select_index(table: QTableWidget, index: int) -> None:
    """Select the row holding list item ``index``, wherever sorting put it."""
    for row in range(table.rowCount()):
        if stored_index(table, row) == index:
            table.selectRow(row)
            return


def session_result(session: SessionRecord) -> tuple[str, float]:
    """The result shown for a session, and the value it is sorted by."""
    if session.mode == GameMode.CASH or session.imported:
        return signed(session.net_chips), session.net_chips

    finish = session.finish

    if finish is None:
        return "Not finished", float("-inf")

    place = ORDINALS.get(finish.place, f"{finish.place}th")
    text = f"{place} of {finish.entrants}  ({signed(finish.profit)})"

    return text, finish.profit


def colour_result(item: QTableWidgetItem, value: float) -> None:
    if value > 0:
        item.setForeground(theme.POSITIVE)
    elif value < 0:
        item.setForeground(theme.NEGATIVE)


class SessionBrowserScreen(QWidget):
    """Lists the saved sessions and the hands of the ones selected."""

    replay_requested = Signal(object, int)
    """Emitted with a ``SessionRecord`` and the index of the hand to replay."""
    back_requested = Signal()

    def __init__(
        self, library: SessionLibrary | None = None, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.library = library or SessionLibrary()
        self.in_use: Callable[[], set[Path]] = set
        """The session files of the games being played: never deleted."""
        self.sessions: list[SessionRecord] = []
        self.visible_sessions: list[SessionRecord] = []
        self.selected_sessions: list[SessionRecord] = []
        """The sessions selected, in the order played."""
        self.session: SessionRecord | None = None
        """The session of the current row (the one deleted or summarised)."""
        self.stats: SessionStats | None = None
        """The statistics of the selection, once every session is counted."""
        self._counted: dict[Path, tuple[SessionRecord, SessionStats]] = {}
        self._counter: SessionCounter | None = None
        self.equity_evaluations = ESTIMATE_EVALUATIONS
        """An all-in's estimate counts this many (the accuracy setting)."""
        self._hand_rows: list[tuple[SessionRecord, int]] = []
        """The session and hand index of each row of the hands table."""

        self._count_timer = QTimer(self)
        self._count_timer.setInterval(0)
        self._count_timer.timeout.connect(self._count_some)

        title = QLabel("SESSIONS")
        title.setObjectName("title")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.filter_combo = QComboBox()
        self.filter_combo.addItem("All", None)

        for mode, label in MODE_LABELS.items():
            self.filter_combo.addItem(label, mode)

        self.filter_combo.currentIndexChanged.connect(self._fill_sessions)
        self.notice_label = QLabel()
        self.notice_label.setObjectName("errorText")
        self.open_button = QPushButton("Open file…")
        self.open_button.setObjectName("small")
        self.open_button.clicked.connect(self._on_open_clicked)
        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.setObjectName("small")
        self.refresh_button.clicked.connect(self.refresh)

        self.sessions_table = self._table(SESSION_COLUMNS)
        self.sessions_table.setSelectionMode(
            QTableWidget.SelectionMode.ExtendedSelection
        )
        self.sessions_table.sortByColumn(0, Qt.SortOrder.DescendingOrder)
        self.sessions_table.itemSelectionChanged.connect(self._on_sessions_selected)
        self.selection_label = QLabel(
            "Ctrl+click or Shift+click to select several sessions, Ctrl+A for all:"
            " their hands and statistics add up."
        )
        self.selection_label.setObjectName("hintText")
        self.selection_label.setWordWrap(True)
        self.select_all_button = QPushButton("Select all")
        self.select_all_button.setObjectName("small")
        self.select_all_button.clicked.connect(self.sessions_table.selectAll)

        self.summary_label = QLabel()
        self.summary_label.setObjectName("statusText")
        self.summary_label.setWordWrap(True)
        self.chart = LineChart()
        self.chart.setMinimumSize(360, 200)
        self.chart.y_label = "Your net chips"
        self.hand_filter_combo = QComboBox()

        for label in HAND_FILTERS:
            self.hand_filter_combo.addItem(label)

        self.hand_filter_combo.currentIndexChanged.connect(self._fill_hands)
        self.hand_count_label = QLabel()
        self.hand_count_label.setObjectName("hintText")
        self.hands_table = self._table(HAND_COLUMNS)
        header = self.hands_table.horizontalHeader()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(
            HAND_COLUMNS.index("Board"), QHeaderView.ResizeMode.Stretch
        )
        self.hands_table.sortByColumn(0, Qt.SortOrder.AscendingOrder)
        self.hands_table.itemSelectionChanged.connect(self._update_replay_button)
        self.hands_table.itemActivated.connect(lambda _item: self.replay_selected())

        self.stats_panel = SessionStatsPanel()
        hands_page = QWidget()
        hand_filters = QHBoxLayout()
        hand_filters.addWidget(QLabel("Show"))
        hand_filters.addWidget(self.hand_filter_combo)
        hand_filters.addWidget(self.hand_count_label, stretch=1)
        hands_layout = QVBoxLayout(hands_page)
        hands_layout.setContentsMargins(8, 8, 8, 8)
        hands_layout.addWidget(self.chart, stretch=2)
        hands_layout.addLayout(hand_filters)
        hands_layout.addWidget(self.hands_table, stretch=3)
        self.tabs = QTabWidget()
        self.tabs.addTab(hands_page, "Hands")
        self.tabs.addTab(self.stats_panel, "Statistics")

        self.delete_button = QPushButton("Delete session")
        self.delete_button.setObjectName("danger")
        self.delete_button.clicked.connect(self.delete_selected)
        KEYMAP.shortcut(self, "sessions.delete", self._on_delete_key)
        self.replay_button = QPushButton("Replay hand")
        self.replay_button.setObjectName("primary")
        self.replay_button.setToolTip("Replay the selected hand (Enter).")
        self.replay_button.clicked.connect(self.replay_selected)
        self.back_button = QPushButton("Back")
        self.back_button.clicked.connect(self.back_requested)
        KEYMAP.shortcut(self, "sessions.tab", self.switch_tab)
        self._show_tab_tips()
        KEYMAP.changed.connect(self._show_tab_tips)

        filters = QHBoxLayout()
        filters.addWidget(QLabel("Show"))
        filters.addWidget(self.filter_combo)
        filters.addWidget(self.notice_label, stretch=1)
        filters.addWidget(self.open_button)
        filters.addWidget(self.refresh_button)

        selection = QHBoxLayout()
        selection.addWidget(self.selection_label, stretch=1)
        selection.addWidget(self.select_all_button)

        left = QVBoxLayout()
        left.addLayout(filters)
        left.addWidget(self.sessions_table, stretch=1)
        left.addLayout(selection)

        right = QVBoxLayout()
        right.addWidget(self.summary_label)
        right.addWidget(self.tabs, stretch=1)

        body = QHBoxLayout()
        body.addLayout(left, stretch=5)
        body.addLayout(right, stretch=6)

        buttons = QHBoxLayout()
        buttons.addWidget(self.delete_button)
        buttons.addStretch()
        buttons.addWidget(self.replay_button)
        buttons.addWidget(self.back_button)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 16, 24, 16)
        layout.addWidget(title)
        layout.addLayout(body, stretch=1)
        layout.addLayout(buttons)

    def switch_tab(self) -> None:
        """From the hands to the statistics, and back."""
        self.tabs.setCurrentIndex(1 - self.tabs.currentIndex())

    def _show_tab_tips(self) -> None:
        keys = KEYMAP.text("sessions.tab")
        switch = f" ({keys} switches tab)" if keys else ""
        self.tabs.setTabToolTip(0, f"The graph and the hands{switch}.")
        self.tabs.setTabToolTip(1, f"The statistics of the selection{switch}.")

    @staticmethod
    def _table(columns: tuple[str, ...]) -> QTableWidget:
        table = QTableWidget(0, len(columns))
        table.setHorizontalHeaderLabels(columns)
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        table.setSortingEnabled(True)
        table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )
        table.horizontalHeader().setStretchLastSection(True)

        return table

    # --- Sessions ------------------------------------------------------------

    def refresh(self) -> None:
        """Read the sessions folder and the imported histories again
        (unchanged files are not re-read)."""
        scan = self.library.scan(include_imports=True)
        outside = [s for s in self.sessions if not self.library.owns(s.path)]
        self.sessions = outside + list(scan.sessions)
        count = len(scan.unreadable)
        self.notice_label.setText(
            f"{count} file{'s' if count > 1 else ''} could not be read."
            if count
            else ""
        )
        self.notice_label.setToolTip("\n".join(scan.unreadable))
        self._forget_stale_counts()
        self._fill_sessions()

    def open_file(self, path: Path) -> None:
        """Show a session file, or a PokerStars or Winamax hand history, from
        anywhere; it joins the list. A hand history is kept in the library,
        so it is listed again next time."""
        try:
            if path.suffix.lower() == ".dat":
                session = self.library.load(path)
            else:
                session = self.library.import_history(path)
        except (SessionFileError, OSError) as error:
            self.notice_label.setText(str(error))
            return

        self.sessions = [s for s in self.sessions if s.path != session.path]
        self.sessions.insert(0, session)
        self.filter_combo.setCurrentIndex(0)
        self._fill_sessions()

    def _on_open_clicked(self) -> None:
        name, _ = QFileDialog.getOpenFileName(
            self,
            "Open a session file or a hand history",
            str(self.library.directory),
            "Sessions and hand histories (*.dat *.txt);;All files (*)",
        )

        if name:
            self.open_file(Path(name))

    def _fill_sessions(self) -> None:
        wanted = self.filter_combo.currentData()
        self.visible_sessions = [
            session for session in self.sessions if wanted in (None, session.mode)
        ]
        table = self.sessions_table
        table.blockSignals(True)
        table.setSortingEnabled(False)
        table.setRowCount(len(self.visible_sessions))

        for row, session in enumerate(self.visible_sessions):
            result, result_value = session_result(session)
            started = session.started.timestamp()
            cells = (
                SortableItem(f"{session.started:%Y-%m-%d %H:%M}", started),
                QTableWidgetItem(MODE_LABELS[session.mode]),
                SortableItem(str(len(session.hands)), len(session.hands)),
                SortableItem(result, result_value),
                SortableItem(str(session.replayable_hands), session.replayable_hands),
            )
            cells[0].setData(Qt.ItemDataRole.UserRole, row)

            if result_value != float("-inf"):
                colour_result(cells[3], result_value)

            for column, item in enumerate(cells):
                table.setItem(row, column, item)

        table.setSortingEnabled(True)
        table.clearSelection()
        table.blockSignals(False)

        if self.visible_sessions:
            table.selectRow(0)
        else:
            self.show_sessions([])

    def _selected_rows(self) -> list[int]:
        rows = self.sessions_table.selectionModel().selectedRows()

        return [stored_index(self.sessions_table, index.row()) for index in rows]

    def _on_sessions_selected(self) -> None:
        sessions = [self.visible_sessions[index] for index in self._selected_rows()]
        current = self.sessions_table.currentRow()
        focus = (
            self.visible_sessions[stored_index(self.sessions_table, current)]
            if current >= 0
            else None
        )
        self.show_sessions(sessions, focus if focus in sessions else None)

    def select_sessions(self, indexes: list[int]) -> None:
        """Select the visible sessions at ``indexes`` (positions in
        ``visible_sessions``), as Ctrl+click would."""
        table = self.sessions_table
        table.blockSignals(True)
        table.clearSelection()
        model = table.selectionModel()

        for row in range(table.rowCount()):
            if stored_index(table, row) in indexes:
                model.select(
                    table.model().index(row, 0),
                    model.SelectionFlag.Select | model.SelectionFlag.Rows,
                )

        table.blockSignals(False)
        self._on_sessions_selected()

    # --- The selection -------------------------------------------------------

    def show_session(self, session: SessionRecord | None) -> None:
        """Show one session (or none)."""
        self.show_sessions([] if session is None else [session])

    def show_sessions(
        self, sessions: list[SessionRecord], focus: SessionRecord | None = None
    ) -> None:
        """Show the hands, graph and statistics of ``sessions`` together."""
        chosen = sorted(sessions, key=lambda s: s.started)
        self.selected_sessions = chosen
        self.session = focus or (chosen[0] if chosen else None)
        self.stats = None  # The previous selection's: counted again below.

        if not chosen:
            self.summary_label.setText(
                "No saved session yet: every game you play is saved here."
            )
            self.summary_label.setToolTip("")
        elif len(chosen) == 1:
            self.summary_label.setText(self._summary(chosen[0]))
            self.summary_label.setToolTip("\n".join(chosen[0].notes))
        else:
            self.summary_label.setText(self._selection_summary(chosen))
            self.summary_label.setToolTip("")

        self._fill_hands()
        self._draw_chart()
        self._start_counting()

    @staticmethod
    def _selection_summary(sessions: list[SessionRecord]) -> str:
        modes: dict[str, int] = {}

        for session in sessions:
            label = MODE_LABELS[session.mode]
            modes[label] = modes.get(label, 0) + 1

        kinds = ", ".join(f"{count} {label}" for label, count in modes.items())
        first, last = sessions[0].started, sessions[-1].started
        hands = sum(len(session.hands) for session in sessions)

        return (
            f"{len(sessions)} sessions selected ({kinds})"
            f"   ·   {first:%d %b %Y} to {last:%d %b %Y}"
            f"\n{hands} hands   ·   amounts in big blinds: chips of different "
            "games do not add up"
        )

    @staticmethod
    def _summary(session: SessionRecord) -> str:
        players = ", ".join(
            name for name in session.seat_names if name != session.human
        )
        result, _ = session_result(session)
        first = [
            f"{MODE_LABELS[session.mode]} — {session.started:%d %b %Y %H:%M}",
            f"{session.human} against {players}",
        ]

        if session.imported:
            first.insert(0, f"Imported from {session.source}")
        second = [f"{len(session.hands)} hands", f"result {result}"]

        if session.finish is not None and session.finish.multiplier:
            second.append(f"prize multiplier × {session.finish.multiplier}")

        if session.replayable_hands < len(session.hands):
            second.append("hands saved before V1.1 cannot be replayed")

        if session.notes:
            second.append(f"{len(session.notes)} hands not played by this engine")

        return "   ·   ".join(first) + "\n" + "   ·   ".join(second)

    # --- Hands ---------------------------------------------------------------

    def _fill_hands(self) -> None:
        sessions = self.selected_sessions
        several = len(sessions) > 1
        wanted = HAND_FILTERS[self.hand_filter_combo.currentText()]
        rows = [
            (session, index)
            for session in sessions
            for index, hand in enumerate(session.hands)
            if wanted(hand, session.human)
        ]
        self._hand_rows = rows
        table = self.hands_table
        table.blockSignals(True)
        table.setSortingEnabled(False)
        table.setRowCount(len(rows))
        order = {id(session): number for number, session in enumerate(sessions)}

        for row, (session, index) in enumerate(rows):
            hand = session.hands[index]
            cells = self._hand_cells(session, hand)

            if several:
                cells[0] = SortableItem(
                    f"{session.started:%d %b} #{hand.number}",
                    order[id(session)] * 1_000_000 + hand.number,
                )

            cells[0].setData(Qt.ItemDataRole.UserRole, row)

            for column, item in enumerate(cells):
                table.setItem(row, column, item)

        table.setSortingEnabled(True)
        table.clearSelection()
        table.blockSignals(False)
        total = sum(len(session.hands) for session in sessions)
        self.hand_count_label.setText(
            f"{len(rows)} of {total} hands" if len(rows) != total else f"{total} hands"
        )

        if rows:
            table.selectRow(0)

        self._update_replay_button()

    @staticmethod
    def _hand_cells(session: SessionRecord, hand: HandRecord) -> list[QTableWidgetItem]:
        human = session.human
        dealt_in = human in hand.players
        cards = hand.hole_cards(human)
        net = hand.net_result(human)
        result = SortableItem(signed(net) if dealt_in else "—", net)
        colour_result(result, net if dealt_in else 0)

        return [
            SortableItem(f"#{hand.number}", hand.number),
            QTableWidgetItem(short_blinds(hand.blind_level)),
            QTableWidgetItem((hand.position_of(human) or "—") if dealt_in else "out"),
            QTableWidgetItem(format_cards(cards) if cards else "—"),
            QTableWidgetItem(format_cards(hand.board) or "—"),
            result,
            SortableItem(format_chips(hand.pot), hand.pot),
        ]

    def _selected_row(self) -> tuple[SessionRecord, int] | None:
        row = selected_index(self.hands_table)

        return None if row is None else self._hand_rows[row]

    def selected_hand_index(self) -> int | None:
        selected = self._selected_row()

        return None if selected is None else selected[1]

    def select_hand(self, index: int, session: SessionRecord | None = None) -> None:
        """Select hand ``index`` (of ``session``, or of the first session)."""
        session = session or (
            self.selected_sessions[0] if self.selected_sessions else None
        )

        for row, (owner, hand) in enumerate(self._hand_rows):
            if owner is session and hand == index:
                select_index(self.hands_table, row)
                return

    def replay_selected(self) -> None:
        selected = self._selected_row()

        if selected is not None:
            self.replay_requested.emit(*selected)

    def _update_replay_button(self) -> None:
        self.replay_button.setEnabled(self._selected_row() is not None)
        self._update_delete_button()

    # --- Graph ---------------------------------------------------------------

    def _draw_chart(self) -> None:
        """Your net result hand after hand: in chips for one session, in big
        blinds for several; with the all-in expectation once counted."""
        sessions = self.selected_sessions
        stats = self.stats

        if not sessions:
            self.chart.set_series([], [])
            return

        if len(sessions) == 1:
            session = sessions[0]
            self.chart.y_label = "Your net chips"
            chips = session.chart_points()

            # The counted hands are the finished ones you were dealt in.
            counted = [
                hand.finished and session.human in hand.players
                for hand in session.hands
            ]

            if stats is None or not stats.all_ins or len(stats.points) != sum(counted):
                self.chart.set_series([session.human], [(x, (y,)) for x, y in chips])
                return

            expected = iter(stats.points)
            total = 0.0
            series: list[ChartPoint] = [(0, (0, 0))]

            for is_counted, hand, (x, net) in zip(
                counted, session.hands, chips[1:], strict=True
            ):
                if is_counted:
                    total += next(expected).expected_chips
                else:
                    total += hand.net_result(session.human)

                series.append((x, (net, round(total))))

            self.chart.set_series(["Net", "All-in expectation"], series)
            return

        self.chart.y_label = "Your net (bb)"

        if stats is None:  # Until counted: the real results only.
            values = [
                hand.net_result(s.human) / (hand.big_blind or 1)
                for s in sessions
                for hand in s.hands
                if hand.finished and s.human in hand.players
            ]
            expected_values = None
        else:
            values = [point.net_bb for point in stats.points]
            expected_values = (
                [point.expected_bb for point in stats.points] if stats.all_ins else None
            )

        net = expected_total = 0.0
        points: list[ChartPoint] = [
            (0, (0.0,) if expected_values is None else (0.0, 0.0))
        ]

        for number, value in enumerate(values, start=1):
            net += value

            if expected_values is None:
                points.append((number, (round(net, 1),)))
            else:
                expected_total += expected_values[number - 1]
                points.append((number, (round(net, 1), round(expected_total, 1))))

        names = ["Net"] if expected_values is None else ["Net", "All-in expectation"]
        self.chart.set_series(names, points)

    # --- Statistics ----------------------------------------------------------

    def _forget_stale_counts(self) -> None:
        """Forget the counts of sessions read again or gone."""
        current = {session.path: session for session in self.sessions}
        self._counted = {
            path: (session, stats)
            for path, (session, stats) in self._counted.items()
            if current.get(path) is session
        }

    def _counted_stats(self, session: SessionRecord) -> SessionStats | None:
        entry = self._counted.get(session.path)

        return entry[1] if entry is not None and entry[0] is session else None

    def _pending(self) -> list[SessionRecord]:
        return [s for s in self.selected_sessions if self._counted_stats(s) is None]

    def set_equity_evaluations(self, evaluations: int) -> None:
        """Count the all-ins at another accuracy: what was counted at the
        previous one is counted again."""
        if evaluations == self.equity_evaluations:
            return

        self.equity_evaluations = evaluations
        self._counted.clear()
        self._counter = None

        if self.selected_sessions:
            self._start_counting()

    def _start_counting(self) -> None:
        self.stats = None

        if self._pending():
            self._count_timer.start()
            self._show_progress()
        else:
            self._count_timer.stop()
            self._on_counted()

    def _count_some(self) -> None:
        """Count hands for a few milliseconds, then let the screen draw."""
        deadline = time.perf_counter() + COUNT_BUDGET_S

        while time.perf_counter() < deadline:
            if not self._count_one_hand():
                self._count_timer.stop()
                self._on_counted()
                return

        self._show_progress()

    def _count_one_hand(self) -> bool:
        """Count one more hand of the selection; False once all are counted."""
        counter = self._counter

        if counter is None or counter.finished:
            pending = self._pending()

            if not pending:
                return False

            counter = self._counter = SessionCounter(
                pending[0], self.equity_evaluations
            )

        if counter.step():
            self._counted[counter.session.path] = (counter.session, counter.stats)
            self._counter = None

        return True

    def finish_counting(self) -> None:
        """Count what is left at once (tests, or a screen about to close)."""
        while self._count_one_hand():
            pass

        self._count_timer.stop()
        self._on_counted()

    def _show_progress(self) -> None:
        total = counted = 0

        for session in self.selected_sessions:
            hands = sum(
                hand.finished and session.human in hand.players
                for hand in session.hands
            )
            total += hands

            if self._counted_stats(session) is not None:
                counted += hands
            elif self._counter is not None and self._counter.session is session:
                counted += self._counter.counted

        self.stats_panel.show_progress(counted, total)

    def _on_counted(self) -> None:
        sessions = self.selected_sessions
        parts = [self._counted_stats(session) for session in sessions]
        self.stats = (
            combine(part for part in parts if part is not None) if sessions else None
        )
        self.stats_panel.show_progress(1, 1)
        self.stats_panel.show_stats(self.stats, in_chips=len(sessions) == 1)
        self._draw_chart()

    # --- Deleting ------------------------------------------------------------

    def deletable_sessions(self) -> list[SessionRecord]:
        """The sessions selected that can be deleted."""
        return [s for s in self.selected_sessions if self._cannot_delete(s) is None]

    def _update_delete_button(self) -> None:
        selected = self.selected_sessions
        deletable = self.deletable_sessions()
        count = len(deletable)
        self.delete_button.setEnabled(bool(deletable))
        self.delete_button.setText(
            f"Delete {count} sessions" if count > 1 else "Delete session"
        )

        if not deletable:
            first = selected[0] if selected else None
            tooltip = self._cannot_delete(first) or ""
        elif count < len(selected):
            tooltip = (
                f"{len(selected) - count} of the sessions selected cannot be "
                "deleted (still being played, or outside the session folder): "
                "they are kept."
            )
        else:
            tooltip = "Delete for good: their hands leave your stats."

        KEYMAP.tooltip(self.delete_button, "sessions.delete", tooltip)

    def _cannot_delete(self, session: SessionRecord | None) -> str | None:
        if session is None:
            return "No session selected."

        if not self.library.owns(session.path):
            return "This file is outside the session folder: it is only shown here."

        if session.path.resolve() in {p.resolve() for p in self.in_use()}:
            return "This game is still being played."

        return None

    def _on_delete_key(self) -> None:
        if self.delete_button.isEnabled():
            self.delete_selected()

    def delete_selected(self) -> None:
        """Delete the sessions selected that can be, once the user confirms."""
        sessions = self.deletable_sessions()

        if not sessions or not confirm_delete(self, sessions):
            return

        for session in sessions:
            self.library.delete(session)
            self._counted.pop(session.path, None)

        deleted = {session.path for session in sessions}
        self.sessions = [s for s in self.sessions if s.path not in deleted]
        self._fill_sessions()
