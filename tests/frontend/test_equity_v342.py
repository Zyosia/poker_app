"""V3.4.2: the equity calculator's weights, heat map, math, pot odds and live
results, the library's edge hands, and the guide's new pages."""

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from backend.application.ranges import HandRange
from backend.training.charts import Act, Format, Situation
from backend.training.library import range_library
from frontend.components.range_grid import heat_color
from frontend.guide import ALL_SECTIONS, section
from frontend.guide_math import MATH
from frontend.guide_terms import TERMS
from frontend.ui.equity_screen import EquityScreen
from frontend.ui.guide_window import open_guide
from frontend.ui.range_library_screen import RangePickerDialog


def shown_screen() -> EquityScreen:
    screen = EquityScreen()
    screen.live_check.setChecked(False)
    screen.resize(1280, 800)
    screen.show()

    return screen


# --- Weights on the grid ---------------------------------------------------------------


def test_hands_are_painted_at_a_weight(qapp: QApplication) -> None:
    screen = shown_screen()
    row = screen.rows[1]
    row.mode_combo.setCurrentText("Range")
    grid = screen.range_grid
    screen.weight_combo.setCurrentIndex(2)  # 50%.

    QTest.mouseClick(
        grid, Qt.MouseButton.LeftButton, pos=grid.cell_rect("AQs").center().toPoint()
    )

    assert row.range.weight("AQs") == 0.5
    assert row.range_edit.text() == "AQs:0.5"
    assert row.range_info.text() == "2 of 4 combos  ·  0.2%"

    screen.weight_combo.setCurrentIndex(0)  # 100%: the same click raises it.
    QTest.mouseClick(
        grid, Qt.MouseButton.LeftButton, pos=grid.cell_rect("AQs").center().toPoint()
    )
    assert row.range.weight("AQs") == 1.0

    QTest.mouseClick(
        grid, Qt.MouseButton.LeftButton, pos=grid.cell_rect("AQs").center().toPoint()
    )
    assert not row.range.labels
    screen.close()


def test_a_weighted_range_is_typed(qapp: QApplication) -> None:
    screen = shown_screen()
    screen.set_range(1, "KK")
    row = screen.rows[1]
    row.range_edit.setText("QQ+, AKs:25%")
    row.range_edit.editingFinished.emit()

    assert screen.range_grid.weight("AKs") == 0.25
    assert "AKs" in screen.range_grid.tooltip("AKs")
    assert "1 of 4 combos" in screen.range_grid.tooltip("AKs")
    screen.close()


# --- Results and explanations -----------------------------------------------------------


def test_the_math_explains_an_exact_count_and_the_outs(qapp: QApplication) -> None:
    screen = shown_screen()
    screen.set_hand(0, "As Ks")
    screen.set_hand(1, "7h 7d")
    screen.set_board("Qs 5s 2c")
    screen.calculate()
    screen.run_to_end()
    text = screen.math_label.text()

    assert "Exact count" in text and "C(45, 2) = 990 boards" in text
    assert "15 outs" in text and "15 × 4 = 60% − 7" in text
    assert "<b>56.0%</b>" in text
    assert screen.rows[0].equity_bar.value() == 560
    screen.close()


def test_the_math_explains_an_estimate_and_card_removal(qapp: QApplication) -> None:
    screen = shown_screen()
    screen.seed = 2
    screen.set_hand(0, "Ah Kd")
    screen.set_range(1, "QQ+, AKs:0.5")
    screen.calculate()
    screen.run_to_end()
    text = screen.math_label.text()

    assert "Monte Carlo" in text and "1.96" in text
    assert "Player 2's range: 22 combos" in text
    assert "card removal" in text and "weight" in text
    screen.close()


def test_pot_odds_compare_the_price_with_the_equity(qapp: QApplication) -> None:
    screen = shown_screen()
    screen.set_hand(0, "As Ks")
    screen.set_hand(1, "7h 7d")
    screen.set_board("Qs 5s 2c")

    assert "Calculate to compare" in screen.odds_label.text()
    screen.calculate()
    screen.run_to_end()
    screen.pot_spin.setValue(100)
    screen.size_buttons[3].click()  # A pot-sized bet.

    assert screen.bet_spin.value() == 100
    text = screen.odds_label.text()
    assert "33.3%" in text and "+0.0" not in text
    assert "EV = 56.0% × 300 − 100" in text
    assert "alpha" in text and "50.0%" in text

    screen.odds_player.setCurrentIndex(1)  # The sevens: 44%, enough for 33%.
    assert "+" in screen.odds_label.text() and "implied" not in screen.odds_label.text()
    screen.bet_spin.setValue(1000)  # Now 47.6% is needed.
    assert "implied odds" in screen.odds_label.text()
    screen.close()


def test_the_grid_shows_each_hands_equity(qapp: QApplication) -> None:
    screen = shown_screen()
    screen.set_hand(0, "Jh Jd")
    screen.set_range(1, "AA, 22")
    screen.set_board("Ac 7c 2h")

    assert not screen.heat_button.isEnabled()
    screen.calculate()
    screen.run_to_end()
    assert screen.heat_button.isEnabled()
    screen.heat_button.setChecked(True)
    heat = screen.range_grid.heat

    assert set(heat) == {"AA", "22"}
    assert heat["AA"] > 0.95 and heat["22"] > 0.9  # Sets against jacks.
    assert screen.range_equity_label.text().startswith("Range equity")
    assert "Equity" in screen.range_grid.tooltip("AA")

    screen.set_board("Ac 7c 3h")  # A change: the heat map goes.
    assert screen.range_grid.heat == {}
    screen.close()


def test_heat_runs_from_red_to_green() -> None:
    assert heat_color(0) == QColor("#b8433f")
    assert heat_color(1) == QColor("#2f9a5c")
    assert heat_color(0.5) == QColor("#c9a227")


def test_live_results_calculate_after_a_change(qapp: QApplication) -> None:
    screen = shown_screen()
    screen.live_check.setChecked(True)
    screen.seed = 1
    screen.set_hand(0, "Ah Ad")
    screen.set_hand(1, "Kc Ks")
    screen.set_board("2c 7d 9h")
    assert screen.calculator is None

    QTest.qWait(500)  # The pause after the change, then the exact count.

    assert screen.result is not None
    assert screen.rows[0].equity_label.text() != "—"
    screen.stop()
    screen.close()


def test_live_results_wait_quietly_for_the_cards(qapp: QApplication) -> None:
    screen = shown_screen()
    screen.set_hand(0, "Ah")
    screen.calculate(quiet=True)

    assert screen.error_label.text() == ""
    assert "Waiting" in screen.status_label.text()
    screen.close()


# --- The range library's edge hands -----------------------------------------------------


def test_the_picker_takes_edge_hands_at_half_weight(qapp: QApplication) -> None:
    library = range_library()
    dialog = RangePickerDialog(library)
    chart = next(
        c
        for c in library.select(format=Format.CASH, situation=Situation.VS_OPEN)
        if any(Act.RAISE in pair and Act.CALL in pair for pair in c.mixed.values())
    )
    dialog.library_widget.show_chart(chart)
    mixed = next(
        h for h, pair in chart.mixed.items() if set(pair) == {Act.RAISE, Act.CALL}
    )
    dialog.act_checks[Act.CALL].setChecked(False)

    assert dialog.hand_range().weight(mixed) == 0.5

    dialog.act_checks[Act.CALL].setChecked(True)
    assert dialog.hand_range().weight(mixed) == 1.0

    dialog.act_checks[Act.CALL].setChecked(False)
    dialog.mixed_combo.setCurrentIndex(1)  # In full.
    assert dialog.hand_range().weight(mixed) == 1.0
    assert isinstance(dialog.hand_range(), HandRange)


# --- The guide --------------------------------------------------------------------------


def test_the_terms_are_split_in_three_pages() -> None:
    assert [child.key for child in TERMS.children] == [
        "terms-basics",
        "terms-stats",
        "terms-strategy",
    ]
    names = [
        term.name for child in TERMS.children for g in child.groups for term in g.terms
    ]

    assert len(names) == len(set(names)) >= 70
    assert section("terms-basics").groups[0].title == "Positions"

    for child in TERMS.children:
        for group in child.groups:
            for term in group.terms:
                assert term.text.endswith("."), term.name


def test_the_math_section_has_its_pages() -> None:
    keys = [child.key for child in MATH.children]

    assert "math-outs" in keys and "math-odds" in keys and "math-calculator" in keys
    assert all(child.summary and child.topics for child in MATH.children)
    assert len({s.key for s in ALL_SECTIONS}) == len(ALL_SECTIONS)


def test_a_parent_page_links_to_its_sub_pages(qapp: QApplication) -> None:
    guide = open_guide("terms")
    page = guide.page_by_key["terms"]

    page.links["terms-stats"].click()

    assert guide.current_section == "terms-stats"
    stats = guide.page_by_key["terms-stats"]
    assert len(stats.term_cards) == section("terms-stats").term_count
    assert guide.item_by_key["terms-stats"].parent() is guide.item_by_key["terms"]

    guide.show_section("math-preflop")
    assert guide.current_section == "math-preflop"


@pytest.mark.parametrize("key", ["math", "math-outs", "terms-strategy"])
def test_every_new_page_opens(qapp: QApplication, key: str) -> None:
    guide = open_guide(key)

    assert guide.current_section == key
