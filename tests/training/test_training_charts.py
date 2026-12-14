"""V3.4.1 range charts: the chart model, the authored data, the library."""

import pytest

from backend.application.ranges import ALL_LABELS
from backend.training.chart_data import authored_charts
from backend.training.charts import (
    TABLE_POSITIONS,
    Act,
    Chart,
    Format,
    Situation,
    Source,
    act_label,
    chart_from_notation,
)
from backend.training.library import RangeLibrary, range_library


def open_chart(**fields: object) -> Chart:
    spec = {"raise": "QQ+, AKs", "raise/fold": "JJ"}
    defaults: dict[str, object] = {
        "format": Format.CASH,
        "players": 6,
        "depth": 100,
        "situation": Situation.OPEN,
        "hero": "UTG",
        "villain": None,
        "raise_to": 2.5,
    }

    return chart_from_notation(spec, **(defaults | fields))


# --- The chart model ------------------------------------------------------------


def test_a_chart_reads_its_notation_with_mixed_hands() -> None:
    chart = open_chart()

    assert chart.action_of("AA") == Act.RAISE
    assert chart.action_of("72o") == Act.FOLD
    assert chart.accepted("KK") == {Act.RAISE}
    assert chart.accepted("JJ") == {Act.RAISE, Act.FOLD}
    assert chart.is_mixed("JJ") and not chart.is_mixed("QQ")
    assert chart.labels_for(Act.RAISE) == {"AA", "KK", "QQ", "AKs", "JJ"}
    assert chart.labels_for(Act.RAISE, mixed=False) == {"AA", "KK", "QQ", "AKs"}


def test_a_hand_listed_twice_is_refused() -> None:
    with pytest.raises(ValueError):
        chart_from_notation(
            {"raise": "AA", "call": "AA"},
            format=Format.CASH,
            players=6,
            depth=100,
            situation=Situation.OPEN,
            hero="UTG",
        )


def test_the_pot_and_the_price_of_a_spot() -> None:
    chart = chart_from_notation(
        {"call": "22+"},
        format=Format.CASH,
        players=6,
        depth=100,
        situation=Situation.VS_OPEN,
        hero="BB",
        villain="BTN",
        villain_bet=2.5,
        raise_to=11.0,
    )

    assert chart.posted("BB") == 1.0
    assert chart.posted("BTN") == 2.5
    assert chart.pot == pytest.approx(4.0)  # 0.5 + 1 + 2.5
    assert chart.to_call == pytest.approx(1.5)


def test_raise_labels_follow_the_spot() -> None:
    assert act_label(Act.RAISE, Situation.OPEN) == "Raise"
    assert act_label(Act.RAISE, Situation.VS_OPEN) == "3-bet"
    assert act_label(Act.RAISE, Situation.VS_THREE_BET) == "4-bet"


# --- The authored charts --------------------------------------------------------


def test_authored_charts_never_list_a_hand_twice_and_open_sensibly() -> None:
    charts = authored_charts()
    opens = {
        (c.format, c.depth, c.hero): c for c in charts if c.situation == Situation.OPEN
    }

    for chart in charts:
        assert chart.source == Source.AUTHORED
        assert set(chart.hands) <= set(ALL_LABELS)

    cash = [opens[(Format.CASH, 100, p)].share(Act.RAISE) for p in ("UTG", "CO")]
    assert 0.14 < cash[0] < cash[1] < 0.32  # Later seats open wider.
    assert 0.38 < opens[(Format.CASH, 100, "BTN")].share(Act.RAISE) < 0.52


def test_vs_three_bet_charts_only_hold_hands_the_hero_opened() -> None:
    charts = authored_charts()
    opens = {
        (c.format, c.depth, c.hero): c for c in charts if c.situation == Situation.OPEN
    }

    for chart in charts:
        if chart.situation != Situation.VS_THREE_BET:
            continue

        opened = opens[(chart.format, chart.depth, chart.hero)].labels_for(Act.RAISE)
        played = chart.labels_for(Act.CALL) | chart.labels_for(Act.RAISE)
        assert played <= opened, chart.title


# --- The library ------------------------------------------------------------------


def test_the_library_covers_every_format_and_many_stacks() -> None:
    library = range_library()

    assert len(library) > 400
    assert library.formats() == (Format.CASH, Format.MTT, Format.SPIN)
    assert library.tables(Format.SPIN) == (3, 2)
    mtt_depths = library.depths(Format.MTT)
    assert {3, 5, 10, 15, 20, 25, 40} <= set(mtt_depths)
    assert library.depths(Format.CASH) == (100,)


def test_every_chart_key_is_unique_and_found_again() -> None:
    library = range_library()

    for chart in library.charts:
        assert library.get(chart.key) is chart

    with pytest.raises(ValueError):
        RangeLibrary((library.charts[0], library.charts[0]))


def test_select_filters_by_format_stack_spot_and_seat() -> None:
    library = range_library()
    pushes = library.select(format=Format.MTT, depth=10, situation=Situation.PUSH)

    assert [c.hero for c in pushes] == list(TABLE_POSITIONS[8][:-1])  # Not the BB.
    assert library.select(
        format=Format.MTT, depth=10, hero="SB", situation=Situation.PUSH
    )


def test_short_stack_pushes_widen_by_seat_and_as_stacks_shrink() -> None:
    library = range_library()

    def push(hero: str, depth: int) -> float:
        (chart,) = library.select(
            format=Format.MTT, depth=depth, situation=Situation.PUSH, hero=hero
        )
        return chart.share(Act.ALL_IN)

    assert push("UTG", 10) < push("CO", 10) < push("BTN", 10) < push("SB", 10)
    assert push("UTG", 15) < push("UTG", 10) < push("UTG", 5)
    assert 0.12 < push("UTG", 10) < 0.24  # Published Nash charts: about 17%.


def test_the_spin_charts_are_the_ranges_the_bots_play() -> None:
    library = range_library()
    (button,) = library.select(
        format=Format.SPIN, depth=10, situation=Situation.PUSH, hero="BTN", players=3
    )
    (heads_up,) = library.select(
        format=Format.SPIN, depth=10, situation=Situation.PUSH, hero="SB", players=2
    )

    assert button.share(Act.ALL_IN) < heads_up.share(Act.ALL_IN)
    assert heads_up.share(Act.ALL_IN) > 0.5  # Heads-up at 10 bb: most hands.


def test_facing_an_all_in_the_bigger_the_stack_the_tighter_the_call() -> None:
    library = range_library()

    def call(depth: int) -> float:
        charts = library.select(
            format=Format.MTT, depth=depth, situation=Situation.VS_PUSH, hero="BB"
        )
        (chart,) = [c for c in charts if c.villain == "SB"]
        return chart.share(Act.CALL)

    assert call(15) < call(5)
