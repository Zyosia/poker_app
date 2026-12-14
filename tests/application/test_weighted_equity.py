"""V3.4.2: weighted ranges, the equity of each hand of a range, the math."""

import math

import pytest

from backend.application.equity import EquityCalculator, breakdown_equity
from backend.application.equity_math import CallMath, count_outs, hit_chance
from backend.application.ranges import HandRange, parse_range, parse_weighted_range

# --- Weighted notation ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "weights"),
    [
        ("AQs:0.5", {"AQs": 0.5}),
        ("AQs:50%", {"AQs": 0.5}),
        ("AQs:50", {"AQs": 0.5}),
        ("QQ+:0.25", {"QQ": 0.25, "KK": 0.25, "AA": 0.25}),
        ("AK:1", {"AKs": 1.0, "AKo": 1.0}),
        ("AA, AA:0.5", {"AA": 0.5}),
        ("KK, AA:0", {"KK": 1.0}),
    ],
)
def test_weights_are_read(text: str, weights: dict[str, float]) -> None:
    assert parse_weighted_range(text) == weights


@pytest.mark.parametrize("text", ["AQs:", "AQs:x", "AQs:-1", "AQs:150%"])
def test_wrong_weights_are_refused(text: str) -> None:
    with pytest.raises(ValueError):
        HandRange.parse(text)


def test_a_weighted_range_is_written_back_in_notation() -> None:
    hand_range = HandRange.parse("QQ+, AKs, AQs:0.5, A5s-A2s:50%, KQs:0.25")

    assert hand_range.notation == "QQ+, AKs, AQs:0.5, A5s-A2s:0.5, KQs:0.25"
    assert HandRange.parse(hand_range.notation) == hand_range
    assert parse_range(hand_range.notation) == set(hand_range.labels)


def test_a_weight_counts_part_of_the_combinations() -> None:
    hand_range = HandRange.parse("AA, AKs:0.5")

    assert hand_range.is_weighted
    assert hand_range.combo_count == 6 + 4
    assert hand_range.weighted_count == 6 + 2
    assert hand_range.share == pytest.approx(8 / 1326)
    assert hand_range.weight("AKs") == 0.5 and hand_range.weight("KK") == 0


def test_a_range_without_weights_is_unchanged() -> None:
    plain = HandRange(frozenset({"AA", "KK"}))

    assert not plain.is_weighted
    assert plain == HandRange.parse("KK+") == HandRange.from_weights({"AA": 1, "KK": 1})
    assert plain.weighted_count == plain.combo_count == 12


# --- The calculator with weights ---------------------------------------------------


def test_a_weighted_range_is_the_weighted_average_of_its_hands() -> None:
    hero, board = ("AS", "KD"), ["AH", "7C", "2D"]

    def equity(text: str) -> float:
        calculator = EquityCalculator([hero, HandRange.parse(text)], board)
        calculator.run(calculator.total_boards or 0)
        assert calculator.exact
        return calculator.result().equity[0]

    kings, queens = equity("KK"), equity("QQ")
    # KK has 3 combos left (the K♦ is seen), QQ 6; KK at half weight: 1.5.
    expected = (kings * 1.5 + queens * 6) / 7.5

    assert equity("KK:0.5, QQ") == pytest.approx(expected)


def test_weighted_random_deals_follow_the_weights() -> None:
    calculator = EquityCalculator(
        [("AS", "AH"), HandRange.parse("KK, 72o:0.1")], seed=3
    )
    calculator.run(20_000)
    breakdown = calculator.hand_breakdown(1)

    # KK: 6 combos at 1; 72o: 12 combos at 0.1, 1.2 → 1.2 / 7.2 of the deals.
    assert breakdown["72o"].frequency == pytest.approx(1.2 / 7.2, abs=0.02)
    assert breakdown["KK"].equity < 0.25 and breakdown["72o"].equity < 0.15


def test_the_range_equity_is_the_average_of_its_hands() -> None:
    calculator = EquityCalculator(
        [("JS", "JH"), HandRange.parse("AKs, QQ+, 77:0.5")], ["TC", "5D", "2S"]
    )
    calculator.run(calculator.total_boards or 0)
    breakdown = calculator.hand_breakdown(1)

    assert set(breakdown) == {"AKs", "QQ", "KK", "AA", "77"}
    assert sum(hand.frequency for hand in breakdown.values()) == pytest.approx(1)
    assert breakdown_equity(breakdown) == pytest.approx(calculator.result().equity[1])
    assert calculator.hand_breakdown(0) == {}


def test_card_removal_is_reported() -> None:
    calculator = EquityCalculator(
        [("AS", "KD"), HandRange.parse("AA, KK:0.5")], ["AH", "7C", "2D"]
    )
    info = calculator.range_info[1]

    assert info.combos == 12
    assert info.live == 1 + 3  # One ace pair left, three king pairs.
    assert info.weighted == pytest.approx(1 + 1.5)
    assert calculator.unseen_cards == 45 and calculator.to_come == 2
    assert calculator.boards_per_deal == math.comb(45, 2)


# --- Outs and pot odds ---------------------------------------------------------------


def test_a_flush_draw_with_two_overcards_has_fifteen_outs() -> None:
    (outs,) = count_outs([("AS", "KS"), ("7H", "7D")], ["QS", "5S", "2C"])

    assert outs.player == 0 and outs.count == 15 and outs.to_come == 2
    assert outs.rule_estimate == pytest.approx(0.53)  # 15 × 4 − 7.
    assert outs.hit_chance == pytest.approx(1 - math.comb(30, 2) / math.comb(45, 2))


def test_on_the_turn_the_rule_is_two() -> None:
    (outs,) = count_outs([("9H", "8H"), ("AC", "AD")], ["TC", "7S", "2H", "KD"])

    assert outs.count == 8 and outs.to_come == 1
    assert outs.rule_estimate == pytest.approx(0.16)
    assert outs.hit_chance == pytest.approx(8 / 44)


def test_outs_mean_nothing_before_the_flop_or_on_the_river() -> None:
    hands = [("AS", "KS"), ("7H", "7D")]

    assert count_outs(hands, []) == []
    assert count_outs(hands, ["QS", "5S", "2C", "3D", "4H"]) == []


@pytest.mark.parametrize(
    ("outs", "two_cards", "one_card"),
    [(4, 0.165, 0.085), (8, 0.315, 0.170), (9, 0.350, 0.191), (15, 0.541, 0.319)],
)
def test_the_guides_table_of_draws(
    outs: int, two_cards: float, one_card: float
) -> None:
    assert hit_chance(outs, 47, 2) == pytest.approx(two_cards, abs=0.0005)
    assert hit_chance(outs, 47, 1) == pytest.approx(one_card, abs=0.0005)


def test_the_price_of_a_call() -> None:
    call = CallMath(pot=100, bet=50)

    assert call.odds == 3
    assert call.required_equity == pytest.approx(0.25)
    assert call.ev(0.30) == pytest.approx(10)
    assert call.ev(0.25) == pytest.approx(0)
    assert call.implied_needed(0.20) == pytest.approx(50)
    assert call.alpha == pytest.approx(1 / 3) and call.mdf == pytest.approx(2 / 3)
    assert CallMath(100, 100).required_equity == pytest.approx(1 / 3)
