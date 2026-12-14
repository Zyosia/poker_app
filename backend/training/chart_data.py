"""The deep-stack charts, written from published solver-based charts.

Pre-flop at 100 bb (and at 40 or 25 bb) cannot be solved without the play
after the flop, which takes a commercial solver and a cluster. These charts
are simplified from the shape and frequencies of the charts such solvers
publish (GTO Wizard, Upswing Poker, PokerCoaching, PokerStrategy, Modern
Poker Theory), checked against their published benchmarks:

- cash game, 6-max, 100 bb, opens of 2.5 bb (3 bb from the small blind):
  under the gun opens about 18% of hands, the hijack 22%, the cutoff 28%,
  the button 45% and the small blind (raise or fold) about 40%;
- 3-bets are 3 times the open in position and 4 times out of position;
  4-bets are 2.2 times the 3-bet in position and 2.6 times out of position;
- the big blind defends about 55 to 60% of its hands against a button open
  of 2.5 bb (about 13% of them by a 3-bet); the small blind 3-bets or folds;
- tournaments, 8-max with a big-blind ante: opens of 2.2 bb at 40 bb and
  2 bb at 25 bb, a little wider than in a cash game (the ante is more to
  win) and a big blind defending much wider (a better price);
- Spin & Go, 3-handed without ante, 25 bb: the button min-raises about 60%
  of hands; the big blind defends about three hands in four.

Hands on the edges are mixed (both actions right), as solvers play them.
Each chart: a mapping of an action (``raise``, ``call``, ``allin``,
``limp``) or two (``raise/call``: mixed, ``raise`` the more frequent) to
the hands in range notation (``backend.application.ranges``).
"""

from backend.training.charts import (
    Act,
    Chart,
    Format,
    Situation,
    Source,
    chart_from_notation,
)

Spec = dict[str, str]

# --- Cash game, 6-max, 100 bb --------------------------------------------------------

CASH_DEPTH = 100
CASH_OPEN_SIZE = 2.5
CASH_SB_OPEN_SIZE = 3.0

CASH_OPEN: dict[str, Spec] = {
    "UTG": {
        "raise": "44+, A2s+, K9s+, Q9s+, J9s+, T9s, 98s, ATo+, KJo+",
        "raise/fold": "22, 33, K8s, 87s, 76s, 65s, QJo",
    },
    "HJ": {
        "raise": "33+, A2s+, K7s+, Q9s+, J9s+, T9s, 98s, 87s, A9o+, KTo+, QJo",
        "raise/fold": "22, K6s, Q8s, J8s, T8s, 76s, 65s, A8o, QTo",
    },
    "CO": {
        "raise": "22+, A2s+, K6s+, Q9s+, J9s+, T8s+, 97s+, 87s, 76s, 65s, A9o+, KTo+, QJo",
        "raise/fold": "K5s, K4s, Q8s, J8s, 86s, 75s, 54s, A8o, A5o, QTo, JTo",
    },
    "BTN": {
        "raise": "22+, A2s+, K2s+, Q5s+, J7s+, T7s+, 96s+, 86s+, 75s+, 65s, 54s, A2o+, K8o+, Q9o+, J9o+, T9o",
        "raise/fold": "Q4s, Q3s, J6s, J5s, T6s, 95s, 85s, 64s, 53s, K7o, K6o, Q8o, J8o, T8o, 98o",
    },
    "SB": {
        "raise": "22+, A2s+, K4s+, Q6s+, J7s+, T7s+, 97s+, 86s+, 76s, 65s, A2o+, K9o+, Q9o+, J9o+",
        "raise/fold": "K3s, K2s, Q5s, Q4s, J6s, T6s, 96s, 85s, 75s, 64s, 54s, K8o, K7o, Q8o, J8o, T9o, T8o, 98o",
    },
}
"""Raise first in (raise or fold; the small blind does not limp here)."""

CASH_VS_OPEN: dict[tuple[str, str], Spec] = {
    ("HJ", "UTG"): {
        "raise": "QQ+, AKs, AKo, A5s",
        "raise/call": "JJ, AQs, KQs, A4s",
        "call": "TT-66, AJs, ATs, KJs, QJs, JTs, T9s",
        "raise/fold": "AQo, A3s",
        "call/fold": "55, 44, KTs, 98s",
    },
    ("CO", "UTG"): {
        "raise": "QQ+, AKs, AKo, A5s",
        "raise/call": "JJ, AQs, KQs, A4s",
        "call": "TT-55, AJs, ATs, KJs, KTs, QJs, QTs, JTs, T9s, 98s",
        "raise/fold": "AQo, A3s",
        "call/fold": "44, 33, 87s",
    },
    ("CO", "HJ"): {
        "raise": "JJ+, AQs+, AKo, A5s, A4s",
        "raise/call": "TT, AJs, KQs",
        "call": "99-55, ATs, A9s, KJs, KTs, QJs, QTs, JTs, T9s, 98s, 87s",
        "raise/fold": "AQo, A3s, KJo",
        "call/fold": "44, 33, 76s",
    },
    ("BTN", "UTG"): {
        "raise": "QQ+, AKs, AKo, A5s",
        "raise/call": "JJ, AQs",
        "call": ("TT-22, AJs-A9s, KQs, KJs, KTs, QJs, QTs, JTs, T9s, 98s, 87s, 76s"),
        "raise/fold": "AQo, A4s",
        "call/fold": "K9s, 65s, AJo, KQo",
    },
    ("BTN", "HJ"): {
        "raise": "JJ+, AQs+, AKo, A5s, A4s",
        "raise/call": "TT, AJs, KQs, AQo",
        "call": (
            "99-22, ATs-A7s, KJs, KTs, K9s, QJs, QTs, Q9s, JTs, J9s, T9s, 98s, "
            "87s, 76s, 65s, AJo, KQo"
        ),
        "raise/fold": "A3s, KJo",
        "call/fold": "A6s, 54s, ATo",
    },
    ("BTN", "CO"): {
        "raise": "TT+, AJs+, AQo+, A5s, A4s, KQs",
        "raise/call": "99, ATs, KJs, AJo, KQo",
        "call": (
            "88-22, A9s-A6s, KTs, K9s, QJs, QTs, Q9s, JTs, J9s, T9s, T8s, 98s, "
            "87s, 76s, 65s, 54s, ATo, KJo, QJo"
        ),
        "raise/fold": "A3s, A2s, K8s, KTo",
        "call/fold": "97s, 86s, QTo, JTo",
    },
    ("SB", "UTG"): {
        "raise": "TT+, AJs+, KQs, AQo+, A5s, A4s",
        "raise/fold": "99, ATs, KJs, QJs",
    },
    ("SB", "HJ"): {
        "raise": "TT+, ATs+, KJs+, QJs, AQo+, A5s, A4s",
        "raise/fold": "99, 88, A3s, KTs, AJo, KQo",
    },
    ("SB", "CO"): {
        "raise": "99+, A9s+, A5s-A3s, KTs+, QTs+, JTs, AJo+, KQo",
        "raise/fold": "88, 77, A8s, A2s, K9s, T9s, ATo, KJo",
    },
    ("SB", "BTN"): {
        "raise": "88+, A7s+, A5s-A2s, K9s+, QTs+, J9s+, T9s, ATo+, KJo+",
        "raise/fold": "77, 66, A6s, K8s, Q9s, 98s, 87s, A9o, KTo, QJo",
    },
    ("BB", "UTG"): {
        "raise": "QQ+, AKs, AKo, A5s",
        "raise/call": "JJ, AQs, A4s",
        "call": (
            "TT-22, AJs-A6s, A3s, A2s, KQs-K8s, Q9s+, J9s+, T8s+, 97s+, 86s+, "
            "75s+, 65s, 54s, AQo, AJo, KQo"
        ),
        "call/fold": "K7s, K6s, 64s, ATo, KJo, QJo",
    },
    ("BB", "HJ"): {
        "raise": "JJ+, AQs+, AKo, A5s, A4s",
        "raise/call": "TT, AJs, KQs, AQo",
        "call": (
            "99-22, ATs-A6s, A3s, A2s, KJs-K6s, Q8s+, J8s+, T8s+, 97s+, 86s+, "
            "75s+, 64s+, 54s, AJo, ATo, KQo, KJo, QJo"
        ),
        "call/fold": "K5s, Q7s, 53s, KTo, QTo, JTo",
    },
    ("BB", "CO"): {
        "raise": "TT+, AJs+, AQo+, A5s, A4s, KQs",
        "raise/call": "99, ATs, KJs, AJo, KQo, 76s",
        "call": (
            "88-22, A9s-A6s, A3s, A2s, KTs-K4s, Q6s+, J7s+, T7s+, 96s+, 85s+, "
            "75s, 74s, 64s, 65s, 53s, 54s, 43s, ATo-A8o, KJo, KTo, QTo+, JTo"
        ),
        "call/fold": ("K3s, K2s, Q5s, J6s, 63s, A7o, A5o, K9o, Q9o, J9o, T9o"),
    },
    ("BB", "BTN"): {
        "raise": "99+, ATs+, A5s-A3s, KTs+, QJs, AJo+, KQo",
        "raise/call": "88, A9s, K9s, QTs, JTs, T9s, 65s, ATo, KJo",
        "call": (
            "77-22, A8s-A6s, A2s, K8s-K2s, Q9s-Q2s, J9s-J4s, T8s-T6s, 98s-95s, "
            "87s-85s, 76s-74s, 64s, 63s, 54s, 53s, 43s, A9o-A2o, KTo-K7o, "
            "QJo-Q8o, JTo-J8o, T9o, T8o, 98o, 97o, 87o, 76o"
        ),
        "call/fold": "52s, 42s, 32s, K6o, Q7o, J7o, 86o, 65o",
    },
    ("BB", "SB"): {
        "raise": "88+, A8s+, A5s-A2s, K9s+, QTs+, JTs, ATo+, KJo+",
        "raise/call": "77, A7s, A6s, K8s, Q9s, J9s, T9s, 98s, A9o, KTo, QJo",
        "call": (
            "66-22, K7s-K2s, Q8s-Q2s, J8s-J4s, T8s-T5s, 97s-95s, 87s-84s, "
            "76s-74s, 65s-63s, 54s, 53s, 43s, A8o-A2o, K9o-K5o, QTo-Q7o, "
            "JTo-J7o, T9o-T7o, 98o, 97o, 87o, 76o"
        ),
        "call/fold": "42s, 32s, K4o, Q6o, J6o, 96o, 86o, 65o",
    },
}
"""Facing an open: (hero, opener). 3-bet (``raise``), call or fold."""

CASH_VS_THREE_BET: dict[tuple[str, str], Spec] = {
    ("UTG", "BTN"): {
        "raise": "KK+, AKs, A5s",
        "raise/call": "QQ, AKo",
        "call": "JJ-77, AQs, AJs, ATs, KQs, KJs, QJs, JTs, T9s",
        "raise/fold": "A4s",
        "call/fold": "66, AQo, KTs, 98s",
    },
    ("HJ", "BTN"): {
        "raise": "KK+, AKs, A5s, A4s",
        "raise/call": "QQ, AKo",
        "call": ("JJ-66, AQs-ATs, KQs, KJs, KTs, QJs, QTs, JTs, T9s, 98s, AQo"),
        "raise/fold": "A3s",
        "call/fold": "55, A9s, 87s, AJo, KQo",
    },
    ("CO", "BTN"): {
        "raise": "QQ+, AKs, AKo, A5s, A4s",
        "raise/call": "JJ, AQs",
        "call": (
            "TT-55, AJs-A8s, KQs-K9s, QJs, QTs, JTs, J9s, T9s, 98s, 87s, AQo, AJo, KQo"
        ),
        "raise/fold": "A3s, A2s, KJo",
        "call/fold": "44, 76s, Q9s",
    },
    ("CO", "BB"): {
        "raise": "QQ+, AKs, AKo, A5s",
        "raise/call": "JJ, AQs, A4s",
        "call": (
            "TT-55, AJs-A8s, KQs-K9s, QJs, QTs, Q9s, JTs, J9s, T9s, T8s, 98s, "
            "87s, 76s, AQo, AJo, KQo"
        ),
        "raise/fold": "A3s",
        "call/fold": "44, 33, 65s, KJo",
    },
    ("BTN", "SB"): {
        "raise": "QQ+, AKs, AKo, A5s, A4s",
        "raise/call": "JJ, TT, AQs",
        "call": (
            "99-33, AJs-A6s, KQs-K8s, QJs-Q9s, JTs, J9s, T9s, T8s, 98s, 97s, "
            "87s, 76s, 65s, 54s, AQo, AJo, ATo, KQo, KJo"
        ),
        "raise/fold": "A3s, A2s, K7s, QJo",
        "call/fold": "22, 86s, 75s, KTo",
    },
    ("BTN", "BB"): {
        "raise": "QQ+, AKs, AKo, A5s",
        "raise/call": "JJ, AQs, A4s",
        "call": (
            "TT-33, AJs-A6s, KQs-K8s, QJs-Q9s, JTs, J9s, T9s, T8s, 98s, 97s, "
            "87s, 76s, 65s, 54s, AQo, AJo, ATo, KQo, KJo"
        ),
        "raise/fold": "A3s, A2s, K7s",
        "call/fold": "22, 86s, QJo, KTo",
    },
    ("SB", "BB"): {
        "raise": "JJ+, AQs+, AKo, A5s, A4s",
        "raise/call": "TT, AJs, AQo",
        "call": (
            "99-22, ATs-A6s, A3s, A2s, KQs-K7s, QJs-Q8s, JTs-J8s, T9s, T8s, "
            "98s, 97s, 87s, 76s, 65s, 54s, AJo, ATo, KQo, KJo, QJo"
        ),
        "call/fold": "K6s, 86s, 75s, A9o, KTo",
    },
}
"""Facing a 3-bet after opening: (hero, 3-bettor). 4-bet, call or fold."""

# --- Tournaments (MTT), 8-max, big-blind ante -----------------------------------------

MTT_ANTE = 1.0
MTT_OPEN_SIZE: dict[int, float] = {40: 2.2, 25: 2.0}
MTT_SB_OPEN_SIZE = 2.5

MTT_OPEN: dict[int, dict[str, Spec]] = {
    40: {
        "UTG": {
            "raise": "55+, A3s+, K9s+, QTs+, JTs, T9s, ATo+, KJo+",
            "raise/fold": "22, 33, 44, A2s, K8s, Q9s, J9s, 98s, 87s, 76s, QJo",
        },
        "UTG+1": {
            "raise": "44+, A2s+, K8s+, Q9s+, J9s+, T9s, 98s, ATo+, KJo+",
            "raise/fold": "22, 33, K7s, Q8s, 87s, 76s, 65s, A9o, QJo",
        },
        "LJ": {
            "raise": (
                "33+, A2s+, K7s+, Q9s+, J9s+, T8s+, 98s, 87s, 76s, A9o+, KTo+, QJo"
            ),
            "raise/fold": "22, K6s, Q8s, J8s, 97s, 65s, 54s, A8o, QTo",
        },
        "HJ": {
            "raise": "22+, A2s+, K7s+, Q9s+, J9s+, T8s+, 98s, 87s, 76s, A9o+, KTo+, QJo",
            "raise/fold": "K6s, K5s, Q8s, J8s, 97s, 65s, 54s, A8o, A5o, QTo, JTo",
        },
        "CO": {
            "raise": "22+, A2s+, K5s+, Q8s+, J8s+, T8s+, 97s+, 87s, 76s, 65s, A8o+, A5o, KTo+, QTo+, JTo",
            "raise/fold": "K4s, K3s, Q7s, J7s, T7s, 86s, 75s, 54s, A7o, A4o, K9o, Q9o, J9o",
        },
        "BTN": {
            "raise": "22+, A2s+, K2s+, Q4s+, J6s+, T6s+, 96s+, 85s+, 75s+, 64s+, 54s, A2o+, K7o+, Q9o+, J9o+, T8o+, 98o",
            "raise/fold": "Q3s, Q2s, J5s, J4s, T5s, 95s, 74s, 63s, 53s, 43s, K6o, K5o, Q8o, J8o, 97o, 87o",
        },
        "SB": {
            "raise": "22+, A2s+, K3s+, Q5s+, J7s+, T7s+, 97s+, 86s+, 75s+, 65s, 54s, A2o+, K8o+, Q9o+, J9o+, T9o",
            "raise/fold": "K2s, Q4s, Q3s, J6s, T6s, 96s, 85s, 64s, 53s, 43s, K7o, K6o, Q8o, J8o, T8o, 98o",
        },
    },
    25: {
        "UTG": {
            "raise": "55+, A4s+, K9s+, QTs+, JTs, ATo+, KJo+",
            "raise/fold": "22, 33, 44, A3s, A2s, Q9s, T9s, 98s, QJo",
        },
        "UTG+1": {
            "raise": "44+, A2s+, K9s+, QTs+, J9s+, T9s, ATo+, KJo+",
            "raise/fold": "22, 33, K8s, Q9s, 98s, 87s, A9o, QJo",
        },
        "LJ": {
            "raise": "33+, A2s+, K8s+, Q9s+, J9s+, T9s, 98s, A9o+, KTo+, QJo",
            "raise/fold": "22, K7s, T8s, 87s, 76s, A8o, QTo",
        },
        "HJ": {
            "raise": "22+, A2s+, K7s+, Q9s+, J9s+, T9s, 98s, A9o+, KTo+, QJo",
            "raise/fold": "K6s, K5s, Q8s, J8s, T8s, 87s, 76s, A8o, A5o, QTo",
        },
        "CO": {
            "raise": "22+, A2s+, K5s+, Q8s+, J8s+, T8s+, 98s, 87s, 76s, A7o+, A5o, KTo+, QTo+, JTo",
            "raise/fold": "K4s, K3s, Q7s, J7s, T7s, 97s, 65s, 54s, A6o, A4o, K9o, Q9o, J9o",
        },
        "BTN": {
            "raise": "22+, A2s+, K2s+, Q5s+, J7s+, T7s+, 96s+, 86s+, 75s+, 65s, 54s, A2o+, K7o+, Q9o+, J9o+, T9o",
            "raise/fold": "Q4s, Q3s, J6s, J5s, T6s, 95s, 85s, 64s, 53s, K6o, K5o, Q8o, J8o, T8o, 98o",
        },
    },
}
"""Raise first in, by stack depth. At 25 bb the small blind mostly limps (a
strategy of its own, not charted yet); from 15 bb down, see the push/fold
charts."""

MTT_BB_DEFENSE: dict[int, dict[str, Spec]] = {
    40: {
        "UTG": {
            "raise": "QQ+, AKs, AKo, A5s",
            "raise/call": "JJ, AQs, A4s",
            "call": (
                "TT-22, AJs-A6s, A3s, A2s, KQs-K6s, QJs-Q8s, JTs-J8s, T9s, T8s, "
                "98s, 97s, 87s, 86s, 76s, 75s, 65s, 54s, AQo, AJo, ATo, KQo, "
                "KJo, QJo"
            ),
            "call/fold": "K5s, 64s, 53s, A9o, KTo, QTo, JTo",
        },
        "HJ": {
            "raise": "JJ+, AQs+, AKo, A5s, A4s",
            "raise/call": "TT, AJs, KQs, AQo",
            "call": (
                "99-22, ATs-A6s, A3s, A2s, KJs-K4s, QJs-Q6s, JTs-J7s, T9s-T7s, "
                "98s-96s, 87s-85s, 76s, 75s, 65s, 64s, 54s, 53s, 43s, AJo-A8o, "
                "KQo, KJo, KTo, QJo, QTo, JTo"
            ),
            "call/fold": ("K3s, K2s, Q5s, 74s, 63s, A7o, A5o, K9o, Q9o, J9o, T9o"),
        },
        "CO": {
            "raise": "TT+, AJs+, A5s-A3s, KQs, AQo+",
            "raise/call": "99, ATs, KJs, QJs, AJo, KQo",
            "call": (
                "88-22, A9s-A6s, A2s, KTs-K2s, QTs-Q4s, JTs-J6s, T9s-T6s, "
                "98s-95s, 87s-84s, 76s-74s, 65s-63s, 54s, 53s, 43s, ATo-A5o, "
                "KJo-K8o, QJo-Q9o, JTo-J9o, T9o, T8o, 98o, 87o"
            ),
            "call/fold": (
                "Q3s, Q2s, J5s, 52s, 42s, A4o, A3o, A2o, K7o, Q8o, J8o, 97o, 76o"
            ),
        },
        "BTN": {
            "raise": "99+, ATs+, A5s-A2s, KTs+, QJs, AJo+, KQo",
            "raise/call": "88, 77, A9s, K9s, QTs, JTs, T9s, ATo, KJo",
            "call": (
                "66-22, A8s-A6s, K8s-K2s, Q9s-Q2s, J9s-J2s, T8s-T3s, 98s-94s, "
                "87s-84s, 76s-73s, 65s-63s, 54s-52s, 43s, 42s, 32s, A9o-A2o, "
                "KTo-K4o, QJo-Q6o, JTo-J7o, T9o-T7o, 98o-96o, 87o, 86o, 76o, "
                "75o, 65o, 54o"
            ),
            "call/fold": (
                "T2s, 93s, 92s, 83s, 82s, 72s, K3o, K2o, Q5o, J6o, T6o, 95o, 85o, 64o"
            ),
        },
        "SB": {
            "raise": "88+, A7s+, A5s-A2s, K9s+, QTs+, JTs, ATo+, KJo+",
            "raise/call": "77, 66, A6s, K8s, Q9s, J9s, T9s, 98s, A9o, KTo, QJo",
            "call": (
                "55-22, K7s-K2s, Q8s-Q2s, J8s-J3s, T8s-T4s, 97s-94s, 87s-84s, "
                "76s-73s, 65s-63s, 54s-52s, 43s, 42s, 32s, A8o-A2o, K9o-K4o, "
                "QTo-Q6o, JTo-J7o, T9o-T7o, 98o-96o, 87o, 86o, 76o, 75o, 65o"
            ),
            "call/fold": ("J2s, T3s, 93s, 83s, K3o, K2o, Q5o, J6o, 85o, 64o, 54o"),
        },
    },
}
"""The big blind facing an open, by depth: 3-bet, call or fold."""

# --- Spin & Go, 3-handed, no ante --------------------------------------------------

SPIN_DEPTH = 25
SPIN_OPEN_SIZE = 2.0
SPIN_THREE_BET_SIZE = 7.0

SPIN_OPEN: dict[str, Spec] = {
    "BTN": {
        "raise": (
            "22+, A2s+, A2o+, K2s+, K5o+, Q2s+, Q8o+, J4s+, J8o+, T6s+, T8o+, "
            "96s+, 98o, 85s+, 75s+, 64s+, 54s"
        ),
        "raise/fold": (
            "J3s, J2s, T5s, T4s, 95s, 84s, 74s, 63s, 53s, 43s, K4o, K3o, Q7o, "
            "Q6o, J7o, T7o, 97o, 87o"
        ),
    },
}
"""The button, first in at three players: a min-raise or a fold."""

SPIN_BB_DEFENSE: dict[str, Spec] = {
    "BTN": {
        "raise": "JJ+, AQs+, AKo, A5s-A3s, K9s, Q9s, J9s, T8s, 76s, 65s",
        "allin": "88-TT, AJs, ATs, A9s, AQo, AJo, KQs",
        "call": (
            "77-22, A8s-A6s, A2s, KJs, KTs, K8s-K2s, QJs, QTs, Q8s-Q2s, JTs, "
            "J8s-J2s, T9s, T7s-T2s, 98s-93s, 87s-84s, 75s, 74s, 73s, 64s, 63s, "
            "54s, 53s, 43s, ATo-A2o, KQo-K3o, QJo-Q5o, JTo-J7o, T9o-T7o, 98o, "
            "97o, 87o, 86o, 76o"
        ),
        "call/fold": "K2o, Q4o, J6o, T6o, 96o, 75o, 65o, 54o, 52s, 42s, 32s",
    },
}
"""The big blind facing the button's min-raise (the small blind folded):
3-bet small (to 7 bb), all-in, call or fold."""


# --- Building the charts -------------------------------------------------------------


def _is_in_position(hero: str, villain: str) -> bool:
    """After the flop the blinds act first, then the earliest seat."""
    order = ("SB", "BB", "UTG", "UTG+1", "LJ", "HJ", "CO", "BTN")

    return order.index(hero) > order.index(villain)


def _round_half(value: float) -> float:
    return round(value * 2) / 2


def three_bet_size(hero: str, villain: str, open_size: float) -> float:
    """3 times the open in position, 4 times out of position."""
    factor = 3.0 if _is_in_position(hero, villain) else 4.0

    return _round_half(open_size * factor)


def four_bet_size(hero: str, villain: str, three_bet: float) -> float:
    """2.2 times the 3-bet in position, 2.6 times out of position."""
    factor = 2.2 if _is_in_position(hero, villain) else 2.6

    return _round_half(three_bet * factor)


def authored_charts() -> list[Chart]:
    """Every chart of this module."""
    charts: list[Chart] = []

    def add(spec: Spec, **fields: object) -> None:
        charts.append(chart_from_notation(spec, source=Source.AUTHORED, **fields))

    def cash_open(position: str) -> float:
        return CASH_SB_OPEN_SIZE if position == "SB" else CASH_OPEN_SIZE

    for hero, spec in CASH_OPEN.items():
        add(
            spec,
            format=Format.CASH,
            players=6,
            depth=CASH_DEPTH,
            situation=Situation.OPEN,
            hero=hero,
            villain=None,
            raise_to=cash_open(hero),
        )

    for (hero, villain), spec in CASH_VS_OPEN.items():
        opened = cash_open(villain)
        add(
            spec,
            format=Format.CASH,
            players=6,
            depth=CASH_DEPTH,
            situation=Situation.VS_OPEN,
            hero=hero,
            villain=villain,
            villain_bet=opened,
            raise_to=three_bet_size(hero, villain, opened),
        )

    opens = {c.hero: c for c in charts if c.situation == Situation.OPEN}

    for (hero, villain), spec in CASH_VS_THREE_BET.items():
        opened = cash_open(hero)
        three_bet = three_bet_size(villain, hero, opened)
        add(
            spec,
            format=Format.CASH,
            players=6,
            depth=CASH_DEPTH,
            situation=Situation.VS_THREE_BET,
            hero=hero,
            villain=villain,
            hero_bet=opened,
            villain_bet=three_bet,
            raise_to=four_bet_size(hero, villain, three_bet),
            reachable=opens[hero].labels_for(Act.RAISE),
        )

    for depth, positions in MTT_OPEN.items():
        for hero, spec in positions.items():
            add(
                spec,
                format=Format.MTT,
                players=8,
                depth=depth,
                situation=Situation.OPEN,
                hero=hero,
                villain=None,
                ante=MTT_ANTE,
                raise_to=MTT_SB_OPEN_SIZE if hero == "SB" else MTT_OPEN_SIZE[depth],
            )

    for depth, openers in MTT_BB_DEFENSE.items():
        for villain, spec in openers.items():
            opened = MTT_SB_OPEN_SIZE if villain == "SB" else MTT_OPEN_SIZE[depth]
            add(
                spec,
                format=Format.MTT,
                players=8,
                depth=depth,
                situation=Situation.VS_OPEN,
                hero="BB",
                villain=villain,
                ante=MTT_ANTE,
                villain_bet=opened,
                raise_to=_round_half(opened * (3.0 if villain == "SB" else 4.5)),
            )

    for hero, spec in SPIN_OPEN.items():
        add(
            spec,
            format=Format.SPIN,
            players=3,
            depth=SPIN_DEPTH,
            situation=Situation.OPEN,
            hero=hero,
            villain=None,
            raise_to=SPIN_OPEN_SIZE,
        )

    for villain, spec in SPIN_BB_DEFENSE.items():
        add(
            spec,
            format=Format.SPIN,
            players=3,
            depth=SPIN_DEPTH,
            situation=Situation.VS_OPEN,
            hero="BB",
            villain=villain,
            villain_bet=SPIN_OPEN_SIZE,
            raise_to=SPIN_THREE_BET_SIZE,
        )

    return charts
