"""The replayer's statistics panel (V3.4.3), under the hand history.

- **Now**: each player still in the hand, their equity (chance of winning
  the pot with the cards they really hold) as a bar, and their made hand.
- **Decision**: the bet the next player faces, the equity a call needs (pot
  odds) against the equity they have, and what calling wins on average; and
  the same for the decision the step just played.
- **By street**: each player's equity when the cards of each street came.
"""

from collections.abc import Mapping, Sequence

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QGridLayout,
    QHeaderView,
    QLabel,
    QProgressBar,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from backend.application.replay_stats import (
    Decision,
    EquityView,
    StepFacts,
    made_hand,
)
from backend.poker_engine.constants import ActionType, Card
from frontend import theme
from frontend.formatting import format_chips

STREET_NAMES = {
    "PREFLOP": "Pre",
    "FLOP": "Flop",
    "TURN": "Turn",
    "RIVER": "River",
}
PANEL_HEIGHT = 300


def percent(share: float, exact: bool = True) -> str:
    """For example "41%", or "≈ 41%" for an estimate."""
    return f"{'' if exact else '≈ '}{share * 100:.0f}%"


def chips(amount: float) -> str:
    sign = "+" if amount > 0 else "−" if amount < 0 else ""

    return sign + format_chips(round(abs(amount)))


def decision_text(decision: Decision, equity: float, exact: bool) -> str:
    """The math of facing ``decision`` with ``equity``."""
    ev = decision.ev(equity)
    verdict = "a call wins" if ev >= 0 else "a call loses"

    return (
        f"{format_chips(decision.to_call)} to call for a pot of "
        f"{format_chips(decision.winnable)} after the call: needs "
        f"{percent(decision.required)}, has {percent(equity, exact)}"
        f" → {verdict} {chips(abs(ev)).lstrip('+')} on average"
    )


def played_text(
    action: str, player: str, decision: Decision, equity: float, exact: bool = True
) -> str:
    """Judges the decision just played against the pot odds."""
    ev = decision.ev(equity)
    needed = percent(decision.required)
    had = percent(equity, exact)

    if action == ActionType.FOLD:
        if ev > 0:
            return (
                f"{player} folded with {had}, needing {needed}: calling was "
                f"worth {chips(ev)} on average (no later betting)."
            )

        return f"{player} folded with {had}, needing {needed}: a sound fold."

    if action == ActionType.CALL:
        outcome = "a profitable call" if ev >= 0 else "short of the odds"

        return (
            f"{player} called with {had}, needing {needed}: {outcome} "
            f"({chips(ev)} on average, before any later betting)."
        )

    return f"{player} raised with {had} (a call needed {needed})."


class ReplayStatsPanel(QWidget):
    """Equity, decisions and equity by street for the step shown."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("historyPanel")
        self.setMinimumHeight(PANEL_HEIGHT)

        title = QLabel("STATISTICS")
        title.setObjectName("sectionTitle")
        self.method_label = QLabel()
        self.method_label.setObjectName("hintText")
        self.method_label.setWordWrap(True)
        self.equity_grid = QGridLayout()
        self.equity_grid.setHorizontalSpacing(6)
        self.equity_grid.setVerticalSpacing(3)
        self.decision_label = QLabel()
        self.decision_label.setObjectName("statsText")
        self.decision_label.setWordWrap(True)
        self.decision_label.setTextFormat(Qt.TextFormat.RichText)
        streets_title = QLabel("EQUITY BY STREET")
        streets_title.setObjectName("sectionTitle")
        self.streets_table = QTableWidget(0, 1)
        self.streets_table.verticalHeader().setVisible(False)
        self.streets_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.streets_table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.streets_table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        header = self.streets_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        header.setMinimumSectionSize(40)
        self.streets_table.setToolTip(
            "Each player's equity when the cards of each street came (pre-flop:"
            " at the deal); — once folded."
        )

        self.equity_bars: dict[str, QProgressBar] = {}
        """The equity bar of each player in the "Now" section (tests)."""

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 6, 0, 0)
        layout.setSpacing(6)
        layout.addWidget(title)
        layout.addLayout(self.equity_grid)
        layout.addWidget(self.method_label)
        layout.addWidget(self.decision_label)
        layout.addWidget(streets_title)
        layout.addWidget(self.streets_table, stretch=1)

    # --- Now -----------------------------------------------------------------

    def show_step(
        self,
        facts: StepFacts,
        previous: StepFacts | None,
        view: EquityView,
        before: EquityView | None,
        hole_cards: Mapping[str, Sequence[Card] | None],
    ) -> None:
        """Show the step ``facts`` (``previous``: the step before, whose
        equity ``before`` judges the decision just played)."""
        self._show_equities(facts, view, hole_cards)
        boards = format_chips(view.boards)
        self.method_label.setText(
            f"Exact: every one of the {boards} possible boards counted."
            if view.exact
            else f"Estimate from {boards} random boards (±{view.margin:.1%})."
        )
        lines: list[str] = []

        if facts.decision is not None:
            decision = facts.decision
            equity = view.shares.get(decision.player, 0.0)
            lines.append(
                f"<b>{decision.player}</b> to act: "
                + decision_text(decision, equity, view.exact)
                + "."
            )
        elif facts.actor is not None:
            lines.append(f"<b>{facts.actor}</b> to act: nothing to call.")

        event = facts.event

        if (
            event is not None
            and previous is not None
            and previous.decision is not None
            and before is not None
            and previous.decision.player == event.player
        ):
            equity = before.shares.get(event.player, 0.0)
            judged = played_text(
                event.action, event.player, previous.decision, equity, before.exact
            )
            lines.append(f"Last: {judged}")

        if not lines:
            lines.append(
                "The hand is over." if facts.finished else "Cards are being dealt."
            )

        self.decision_label.setText("<br>".join(lines))

    def _show_equities(
        self,
        facts: StepFacts,
        view: EquityView,
        hole_cards: Mapping[str, Sequence[Card] | None],
    ) -> None:
        grid = self.equity_grid

        while grid.count():
            item = grid.takeAt(0)
            widget = item.widget() if item is not None else None

            if widget is not None:
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()

        self.equity_bars = {}
        leader = max(view.shares.values(), default=0.0)

        for row, name in enumerate(facts.active):
            share = view.shares.get(name, 0.0)
            cards = hole_cards.get(name)
            hand = made_hand(cards, facts.board) if cards else None
            name_label = QLabel(
                name
                if hand is None
                else f"{name} <span style='color: #9aa4b2;"
                f" font-weight: 400;'>· {hand.lower()}</span>"
            )
            name_label.setObjectName("historyName")
            name_label.setTextFormat(Qt.TextFormat.RichText)
            name_label.setToolTip(hand or "")
            bar = QProgressBar()
            bar.setObjectName("equityBar")
            bar.setRange(0, 1000)
            bar.setValue(round(share * 1000))
            bar.setTextVisible(False)
            bar.setFixedHeight(10)
            value = QLabel(percent(share, view.exact))
            value.setMinimumWidth(48)
            value.setAlignment(
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            )

            if share == leader and len(facts.active) > 1:
                value.setStyleSheet(f"color: {theme.GOLD.name()}; font-weight: 700;")

            grid.addWidget(name_label, 2 * row, 0, 1, 2)
            grid.addWidget(value, 2 * row, 1, Qt.AlignmentFlag.AlignRight)
            grid.addWidget(bar, 2 * row + 1, 0, 1, 2)
            self.equity_bars[name] = bar

        grid.setColumnStretch(0, 1)

    # --- By street -----------------------------------------------------------

    def show_streets(
        self,
        players: Sequence[str],
        columns: Sequence[tuple[str, Mapping[str, str]]],
        current: int,
    ) -> None:
        """``columns``: each street and the equity text of each player
        ("" when not counted yet, "—" once folded); ``current``: the column
        of the street shown."""
        table = self.streets_table
        table.setColumnCount(len(columns) + 1)
        table.setRowCount(len(players))
        table.setHorizontalHeaderLabels(
            ["", *(STREET_NAMES.get(str(street), str(street)) for street, _ in columns)]
        )
        table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.ResizeToContents
        )

        for row, name in enumerate(players):
            table.setItem(row, 0, QTableWidgetItem(name))

            for column, (_street, texts) in enumerate(columns, start=1):
                item = QTableWidgetItem(texts.get(name, "") or "…")
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

                if column - 1 == current:
                    font = item.font()
                    font.setBold(True)
                    item.setFont(font)
                    item.setForeground(theme.GOLD)

                table.setItem(row, column, item)

    def street_text(self, row: int, column: int) -> str:
        """The text of a cell of the table by street (tests)."""
        item = self.streets_table.item(row, column)

        return "" if item is None else item.text()
