"""The statistics of the sessions selected in the session browser (V3.4.3).

Key figures in tiles, then the results (showdowns, biggest hands, the luck
of the all-ins, tournaments), your playing tendencies (VPIP, PFR, ...) and
your results by position. Everything comes from ``SessionStats``, which the
browser counts once per session and adds up for the selection.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHeaderView,
    QLabel,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from backend.poker_engine.constants import Position
from backend.simulation.session_stats import PositionLine, SessionStats
from frontend.formatting import format_chips

from .arena_results_screen import format_percent
from .my_stats_screen import TENDENCIES, TENDENCY_COLUMNS, tournament_text

POSITION_COLUMNS = ("Position", "Hands", "Won", "Net (bb)", "bb/100")
POSITION_ORDER = tuple(str(position) for position in Position)
TILES = {
    "Hands": "Hands dealt in",
    "Net": "Net result",
    "Win rate": "Win rate (bb/100)",
    "Hands won": "Hands won",
    "All-in luck": "All-in luck",
}
"""Each tile and its caption."""


def signed_bb(value: float) -> str:
    """For example "+12.5 bb" or "−3.0 bb"."""
    if abs(value) < 0.05:
        return "0 bb"

    return f"{value:+.1f} bb".replace("-", "−")


def signed_chips(chips: float) -> str:
    text = format_chips(round(abs(chips)))

    if round(chips) == 0:
        return "0"

    return ("+" if chips > 0 else "−") + text


def tone(value: float | None) -> str:
    if value is None or abs(value) < 0.05:
        return ""

    return "good" if value > 0 else "bad"


class StatTile(QFrame):
    """A key figure: a big value over its caption."""

    def __init__(self, caption: str) -> None:
        super().__init__()
        self.setObjectName("statTile")
        self.value_label = QLabel("—")
        self.value_label.setObjectName("statValue")
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.caption_label = QLabel(caption)
        self.caption_label.setObjectName("statCaption")
        self.caption_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.caption_label.setWordWrap(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(2)
        layout.addWidget(self.value_label)
        layout.addWidget(self.caption_label)

    def set_value(self, text: str, value_tone: str = "", tip: str = "") -> None:
        self.value_label.setText(text)
        self.value_label.setProperty("tone", value_tone)
        self.value_label.style().unpolish(self.value_label)
        self.value_label.style().polish(self.value_label)
        self.setToolTip(tip)


def results_lines(stats: SessionStats, in_chips: bool) -> list[str]:
    """The results of ``stats`` in sentences."""
    if stats.hands == 0:
        return ["No hand where you were dealt in."]

    net = signed_bb(stats.net_bb)

    if in_chips:
        net = f"{signed_chips(stats.net_chips)} chips ({net})"

    lines = [f"Net result: {net} over {stats.hands} hands."]
    interval = stats.confidence_interval

    if interval is not None and stats.hands >= 30:
        low, high = interval
        lines.append(
            f"95% range of your true win rate: {low:+.0f} to {high:+.0f} bb/100 "
            "(it narrows as hands add up)."
        )

    no_showdown = stats.hands - stats.showdowns
    lines.append(
        f"At showdown: {signed_bb(stats.showdown_bb)} in {stats.showdowns} hands"
        f"   ·   without showdown: {signed_bb(stats.no_showdown_bb)} in "
        f"{no_showdown} hands."
    )
    lines.append(
        f"Biggest win {signed_bb(stats.biggest_win_bb)}"
        f"   ·   biggest loss {signed_bb(stats.biggest_loss_bb)}."
    )

    if stats.all_ins:
        average = stats.all_in_equity / stats.all_ins
        luck = stats.luck_bb
        verdict = (
            "the cards gave you" if luck > 0 else "the cards cost you"
        ) + f" {signed_bb(abs(luck)).lstrip('+')}"
        expected = signed_bb(stats.all_in_expected_bb)
        actual = signed_bb(stats.all_in_actual_bb)
        lines.append(
            f"All-ins before the river: {stats.all_ins} (won {stats.all_ins_won}),"
            f" average equity {average:.0%}. Expected {expected}, real {actual}: "
            + (verdict if abs(luck) >= 0.05 else "exactly as expected")
            + "."
        )
    else:
        lines.append("No all-in before the river: no luck to measure.")

    tournaments = (("Tournaments", stats.tournaments), ("Spin & Go", stats.spins))

    for label, results in tournaments:
        if results.played or results.unfinished:
            lines.append(tournament_text(label, results) + ".")

    return lines


class SessionStatsPanel(QScrollArea):
    """The statistics tab of the session browser."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.stats: SessionStats | None = None

        content = QWidget()
        content.setObjectName("statsContent")
        self.setWidget(content)

        self.progress_label = QLabel()
        self.progress_label.setObjectName("hintText")
        self.tiles = {key: StatTile(caption) for key, caption in TILES.items()}
        tiles = QGridLayout()
        tiles.setSpacing(8)

        for column, tile in enumerate(self.tiles.values()):
            tiles.addWidget(tile, 0, column)

        self.results_label = QLabel()
        self.results_label.setObjectName("statsText")
        self.results_label.setWordWrap(True)
        self.results_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )

        tendencies_title = QLabel("YOUR TENDENCIES")
        tendencies_title.setObjectName("sectionTitle")
        self.tendencies_table = self._table(TENDENCY_COLUMNS, len(TENDENCIES))
        positions_title = QLabel("BY POSITION")
        positions_title.setObjectName("sectionTitle")
        self.positions_table = self._table(POSITION_COLUMNS, 0)

        layout = QVBoxLayout(content)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)
        layout.addWidget(self.progress_label)
        layout.addLayout(tiles)
        layout.addWidget(self.results_label)
        layout.addWidget(tendencies_title)
        layout.addWidget(self.tendencies_table)
        layout.addWidget(positions_title)
        layout.addWidget(self.positions_table)
        layout.addStretch()

    @staticmethod
    def _table(columns: tuple[str, ...], rows: int) -> QTableWidget:
        table = QTableWidget(rows, len(columns))
        table.setHorizontalHeaderLabels(columns)
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        header = table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setStretchLastSection(True)

        return table

    @staticmethod
    def _fit_height(table: QTableWidget) -> None:
        """Show every row: the panel scrolls, not the table."""
        height = table.horizontalHeader().height() + 4
        height += sum(table.rowHeight(row) for row in range(table.rowCount()))
        table.setFixedHeight(height)

    def show_progress(self, counted: int, total: int) -> None:
        self.progress_label.setText(
            f"Counting the hands… {counted} / {total}" if counted < total else ""
        )
        self.progress_label.setVisible(counted < total)

    def show_stats(self, stats: SessionStats | None, in_chips: bool) -> None:
        """Show ``stats``; amounts in chips too when ``in_chips`` (one session:
        chips of different games do not add up)."""
        self.stats = stats

        if stats is None:
            for tile in self.tiles.values():
                tile.set_value("—")

            self.results_label.setText("Select one or more sessions.")
            self.tendencies_table.clearContents()
            self.positions_table.setRowCount(0)
            return

        rate = stats.bb_per_100
        won = stats.win_rate
        net = signed_chips(stats.net_chips) if in_chips else signed_bb(stats.net_bb)
        self.tiles["Hands"].set_value(str(stats.hands))
        self.tiles["Net"].set_value(
            net,
            tone(stats.net_bb),
            f"{signed_bb(stats.net_bb)} in big blinds of each hand",
        )
        self.tiles["Win rate"].set_value(
            "—" if rate is None else f"{rate:+.1f}".replace("-", "−"),
            tone(rate),
            "Big blinds won per 100 hands (bb/100).",
        )
        self.tiles["Hands won"].set_value(
            format_percent(won), "", "The share of hands where you won chips."
        )
        self.tiles["All-in luck"].set_value(
            signed_bb(stats.luck_bb) if stats.all_ins else "—",
            tone(stats.luck_bb) if stats.all_ins else "",
            "Real results of your all-ins before the river less what they were "
            "worth on average (your equity × the pot).",
        )
        self.results_label.setText("\n".join(results_lines(stats, in_chips)))
        self._fill_tendencies(stats)
        self._fill_positions(stats.positions)

    def _fill_tendencies(self, stats: SessionStats) -> None:
        for row, (name, value, counted, meaning) in enumerate(TENDENCIES):
            cells = (name, value(stats.tendencies), counted(stats.tendencies), meaning)

            for column, text in enumerate(cells):
                item = QTableWidgetItem(text)

                if column in (1, 2):
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

                self.tendencies_table.setItem(row, column, item)

        self._fit_height(self.tendencies_table)

    def _fill_positions(self, positions: dict[str, PositionLine]) -> None:
        rows = [p for p in POSITION_ORDER if p in positions]
        rows += sorted(p for p in positions if p not in POSITION_ORDER)
        self.positions_table.setRowCount(len(rows))

        for row, position in enumerate(rows):
            line = positions[position]
            rate = line.bb_per_100
            cells = (
                position,
                str(line.hands),
                format_percent(line.won / line.hands if line.hands else None),
                signed_bb(line.net_bb).removesuffix(" bb"),
                "—" if rate is None else f"{rate:+.1f}".replace("-", "−"),
            )

            for column, text in enumerate(cells):
                item = QTableWidgetItem(text)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.positions_table.setItem(row, column, item)

        self._fit_height(self.positions_table)

    def value(self, key: str) -> str:
        """The value of a tile (for example "Hands")."""
        return self.tiles[key].value_label.text()
