"""Every chart of the Trainer: the range library (V3.4.1).

Three sources, each chart saying which (``Chart.source``):

- the deep-stack charts written from published solver charts
  (``chart_data``): cash game 100 bb, tournaments 40 and 25 bb, Spin & Go
  25 bb;
- the tournament short-stack charts solved by ``range_solver``
  (``solved_ranges``): push/fold from 3 to 15 bb by position, the calls
  against those all-ins, the re-shoves over an open from 12 to 25 bb and
  the opener's calls against them;
- the Spin & Go push/fold charts the bots already play
  (``backend.bots.push_fold_solutions``): three-handed and heads-up.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from functools import cache

from backend.bots.push_fold_solutions import HEADS_UP_RANGES, THREE_HANDED_RANGES
from backend.training import solved_ranges
from backend.training.chart_data import authored_charts
from backend.training.charts import (
    TABLE_POSITIONS,
    Act,
    Chart,
    Format,
    Situation,
    Source,
    chart_from_notation,
)
from backend.training.range_solver import MTT_ANTE, RESHOVE_OPEN, opening_range

RESHOVE_DEPTHS: tuple[int, ...] = (12, 15, 20)
"""Re-shoves kept in the library. Deeper, and from the big blind, calling
the open is a big part of the real strategy: an all-in or fold game would
push those calls into the all-in range."""
RESHOVE_HEROES = frozenset({"UTG+1", "LJ", "HJ", "CO", "BTN", "SB"})
SPIN_THREE_HANDED_DEPTHS: tuple[int, ...] = (4, 5, 6, 7, 8, 10, 12, 15)
SPIN_HEADS_UP_DEPTHS: tuple[int, ...] = (2, 3, 4, 5, 6, 8, 10, 12, 15)
SITUATION_ORDER: tuple[Situation, ...] = tuple(Situation)
SOLVED_NOTE = (
    "Solved by this application: chip-EV equilibrium of an all-in or fold "
    "game, overcalls left out."
)
SPIN_NOTE = (
    "Solved by this application (the ranges its Spin & Go bots play): "
    "chip-EV equilibrium, no ante."
)
AUTHORED_NOTE = "Simplified from published solver charts; edge hands are mixed."


def _solved(spec: dict[str, str], note: str = SOLVED_NOTE, **fields: object) -> Chart:
    return chart_from_notation(spec, source=Source.SOLVED, note=note, **fields)


def _pure(notation: str, act: Act) -> dict[str, str]:
    return {act.value: notation}


def _mtt_charts() -> list[Chart]:
    charts: list[Chart] = []
    common = {"format": Format.MTT, "players": 8, "ante": MTT_ANTE}

    for depth, jammers in solved_ranges.MTT_PUSH.items():
        for jammer, spec in jammers.items():
            charts.append(
                _solved(
                    spec,
                    depth=depth,
                    situation=Situation.PUSH,
                    hero=jammer,
                    villain=None,
                    **common,
                )
            )

    for depth, pairs in solved_ranges.MTT_PUSH_CALL.items():
        for (caller, jammer), spec in pairs.items():
            charts.append(
                _solved(
                    spec,
                    depth=depth,
                    situation=Situation.VS_PUSH,
                    hero=caller,
                    villain=jammer,
                    villain_bet=float(depth),
                    **common,
                )
            )

    for depth, pairs in solved_ranges.MTT_RESHOVE.items():
        for (hero, opener), spec in pairs.items():
            if depth not in RESHOVE_DEPTHS or hero not in RESHOVE_HEROES:
                continue

            charts.append(
                _solved(
                    spec,
                    depth=depth,
                    situation=Situation.RESHOVE,
                    hero=hero,
                    villain=opener,
                    villain_bet=RESHOVE_OPEN,
                    **common,
                )
            )

    for depth, pairs in solved_ranges.MTT_RESHOVE_CALL.items():
        for (opener, hero), spec in pairs.items():
            if depth not in RESHOVE_DEPTHS or hero not in RESHOVE_HEROES:
                continue

            charts.append(
                _solved(
                    spec,
                    depth=depth,
                    situation=Situation.VS_PUSH,
                    hero=opener,
                    villain=hero,
                    hero_bet=RESHOVE_OPEN,
                    villain_bet=float(depth),
                    reachable=opening_range(opener),
                    **common,
                )
            )

    return charts


def _spin_charts() -> list[Chart]:
    charts: list[Chart] = []

    for depth in SPIN_THREE_HANDED_DEPTHS:
        (
            button_shoves,
            small_calls_button,
            small_shoves,
            big_calls_button,
            _big_calls_both,
            big_calls_small,
        ) = THREE_HANDED_RANGES["none"][depth]
        common = {"format": Format.SPIN, "players": 3, "depth": depth}
        spots = (
            (button_shoves, Act.ALL_IN, Situation.PUSH, "BTN", None),
            (small_shoves, Act.ALL_IN, Situation.PUSH, "SB", None),
            (small_calls_button, Act.CALL, Situation.VS_PUSH, "SB", "BTN"),
            (big_calls_button, Act.CALL, Situation.VS_PUSH, "BB", "BTN"),
            (big_calls_small, Act.CALL, Situation.VS_PUSH, "BB", "SB"),
        )

        for notation, act, situation, hero, villain in spots:
            charts.append(
                _solved(
                    _pure(notation, act),
                    SPIN_NOTE,
                    situation=situation,
                    hero=hero,
                    villain=villain,
                    villain_bet=float(depth) if villain else None,
                    **common,
                )
            )

    for depth in SPIN_HEADS_UP_DEPTHS:
        shoves, calls = HEADS_UP_RANGES["none"][depth]
        common = {"format": Format.SPIN, "players": 2, "depth": depth}
        charts.append(
            _solved(
                _pure(shoves, Act.ALL_IN),
                SPIN_NOTE,
                situation=Situation.PUSH,
                hero="SB",
                villain=None,
                **common,
            )
        )
        charts.append(
            _solved(
                _pure(calls, Act.CALL),
                SPIN_NOTE,
                situation=Situation.VS_PUSH,
                hero="BB",
                villain="SB",
                villain_bet=float(depth),
                **common,
            )
        )

    return charts


def _sort_key(chart: Chart) -> tuple[object, ...]:
    positions = TABLE_POSITIONS[chart.players]

    return (
        tuple(Format).index(chart.format),
        -chart.players,
        -chart.depth,
        SITUATION_ORDER.index(chart.situation),
        positions.index(chart.hero),
        positions.index(chart.villain) if chart.villain else -1,
    )


@dataclass(frozen=True)
class RangeLibrary:
    """Every chart, sorted: format, table, depth, spot, position."""

    charts: tuple[Chart, ...]

    def __post_init__(self) -> None:
        keys = [chart.key for chart in self.charts]

        if len(keys) != len(set(keys)):
            raise ValueError("Two charts share a key.")

    def __len__(self) -> int:
        return len(self.charts)

    def get(self, key: str) -> Chart | None:
        return next((chart for chart in self.charts if chart.key == key), None)

    def select(
        self,
        format: Format | None = None,
        depth: int | None = None,
        situation: Situation | None = None,
        hero: str | None = None,
        players: int | None = None,
    ) -> tuple[Chart, ...]:
        """The charts matching every criterion given."""
        return tuple(
            chart
            for chart in self.charts
            if (format is None or chart.format == format)
            and (depth is None or chart.depth == depth)
            and (situation is None or chart.situation == situation)
            and (hero is None or chart.hero == hero)
            and (players is None or chart.players == players)
        )

    def formats(self) -> tuple[Format, ...]:
        return _ordered(chart.format for chart in self.charts)

    def tables(self, format: Format) -> tuple[int, ...]:
        """Table sizes of a format, largest first."""
        return tuple(
            sorted({c.players for c in self.select(format=format)}, reverse=True)
        )

    def depths(self, format: Format, players: int | None = None) -> tuple[int, ...]:
        """Stack depths, deepest first."""
        charts = self.select(format=format, players=players)

        return tuple(sorted({c.depth for c in charts}, reverse=True))

    def situations(
        self, format: Format, depth: int, players: int | None = None
    ) -> tuple[Situation, ...]:
        charts = self.select(format=format, depth=depth, players=players)

        return tuple(
            s for s in SITUATION_ORDER if any(c.situation == s for c in charts)
        )

    def positions(self, format: Format | None = None) -> tuple[str, ...]:
        """Every hero position of a format (all formats: None), in table order."""
        order = TABLE_POSITIONS[8]
        heroes = {c.hero for c in self.select(format=format)}

        return tuple(p for p in order if p in heroes)


def _ordered(values: Iterable[Format]) -> tuple[Format, ...]:
    present = set(values)

    return tuple(f for f in Format if f in present)


@cache
def range_library() -> RangeLibrary:
    """The library, built once."""
    charts = [*authored_charts(), *_mtt_charts(), *_spin_charts()]

    return RangeLibrary(tuple(sorted(charts, key=_sort_key)))
