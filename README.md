# Poker Engine

A **Texas Hold'em No-Limit** session engine developed in Python.

The goal of this project is to progressively build a reliable and extensible poker engine capable of managing a complete multi-hand session, from card dealing to winner determination and pot distribution.

> 🎬 **See the app in action: [DEMO.md](DEMO.md)**, with screenshots and animations of every mode and tool.
>
> 📜 **License:** [PolyForm Noncommercial 1.0.0](LICENSE.md). Commercial use is not permitted.

<p align="center">
  <a href="DEMO.md"><img src="docs/demo/cash_hand.gif" alt="A hand played against the bots" width="720"></a>
</p>

---

# Table of Contents

- [Alpha - 1.0](#alpha---10)
  - [Features](#features)

- [Hand Flow](#hand-flow)

- [Action Order](#action-order)

- [All-ins](#all-ins)

- [Hand Evaluation](#hand-evaluation)

- [Main Pots and Side Pots](#main-pots-and-side-pots)
- [Split Pots](#split-pots)

- [Chip Conservation](#chip-conservation)

- [Architecture](#architecture)

- [Session](#session)

- [Current Interface](#current-interface)

- [Alpha 1.1 — Robustness and Testing](#alpha-11--robustness-and-testing)

- [Alpha 1.2 — History and Observability](#alpha-12--history-and-observability)

- [Alpha 1.3 — Player Abstraction](#alpha-13--player-abstraction)

- [Alpha 2.0 — Desktop Application](#alpha-20--desktop-application)

- [Remaining Alpha 1.x Limitations](#remaining-alpha-1x-limitations)

- [Beta 1.0 — Simulation](#beta-10--simulation)

- [Beta 1.1 — Performance](#beta-11--performance)

- [V1.0 — Tournaments](#v10--tournaments)

- [V1.0.1 — Quality of Life](#v101--quality-of-life)

- [V1.1 — Tools](#v11--tools)

- [V1.1.1 — Tools Improvements](#v111--tools-improvements)

- [V1.2 — Settings and Sound](#v12--settings-and-sound)

- [V1.3 — Multi-tabling and Full Ring](#v13--multi-tabling-and-full-ring)

- [V1.4 — Hand History and Tiling](#v14--hand-history-and-tiling)

- [V2.0 — AI, Strategies and Guide](#v20--ai-strategies-and-guide)

- [V2.1 — Your Data, Replay at the Table](#v21--your-data-replay-at-the-table)

- [V2.x — AI Improvements](#v2x--ai-improvements)

- [V3.0 — Cash Game Extras](#v30--cash-game-extras)

- [V3.1 — Multi-table Tournaments](#v31--multi-table-tournaments)

- [V3.1.1 — Limit Hold'em, Live Tables](#v311--limit-holdem-live-tables)

- [V3.2 — Quick Spin & Go, Bot Styles](#v32--quick-spin--go-bot-styles)

- [V3.3 — Playground, Bot Style Tips](#v33--playground-bot-style-tips)

- [V3.4.1 — Trainer and Range Library](#v341--trainer-and-range-library)

- [V3.4.2 — Equity Calculator, Equity & Math Guide](#v342--equity-calculator-equity--math-guide)

- [V3.4.3 — Replayer Stats Mode, Session Statistics](#v343--replayer-stats-mode-session-statistics)

- [V3.4.4 — Settings in Pages, Keyboard Shortcuts, Replayer Window](#v344--settings-in-pages-keyboard-shortcuts-replayer-window)

- [Later / Maybe](#later--maybe)

- [Development Principles](#development-principles)

- [Project Goal](#project-goal)

- [License](#license)

---

# Alpha - 1.0

The **Alpha - 1.0** is the first functional and robust version of the poker engine core.

It covers a Texas Hold'em session with **2 to 6 players**, including betting rounds, all-ins, short all-ins, showdown, side pots, splits, and automatic chip distribution.

## Features

### 👥 Player & Table Management

| Feature | Alpha - 1.0 |
| --- | :---: |
| 2–6 players | ✅ |
| Table positions | ✅ |
| Dealer rotation | ✅ |
| Player elimination | ✅ |
| Multi-hand sessions | ✅ |

### 🃏 Hand Management

| Feature | Alpha - 1.0 |
| --- | :---: |
| Small Blind / Big Blind | ✅ |
| Hole card dealing | ✅ |
| Flop / Turn / River | ✅ |
| Community board management | ✅ |
| All-in | ✅ |
| Short all-in | ✅ |
| Auto-runout | ✅ |

### 💰 Betting System

| Feature | Alpha - 1.0 |
| --- | :---: |
| Fold | ✅ |
| Check | ✅ |
| Call | ✅ |
| Raise | ✅ |
| Re-raise | ✅ |
| Direct all-in | ✅ |
| Short all-in | ✅ |
| Minimum raise | ✅ |
| Circular action order | ✅ |
| Correct action resumption after a raise | ✅ |
| Reopening after a re-raise | ✅ |
| Tracking of the last player to act | ✅ |

The engine respects Texas Hold'em action order and does not arbitrarily restart action from the beginning of the player list after a raise.

Reopening rules are also handled when an all-in does or does not constitute a full raise.

### 🏆 Hand Evaluation

| Feature | Alpha - 1.0 |
| --- | :---: |
| Best five-card combination evaluation | ✅ |
| 9 hand categories | ✅ |
| Kicker comparison | ✅ |
| Hand comparison | ✅ |
| Tie detection | ✅ |
| Ace-low straight | ✅ |
| Ace-low straight flush | ✅ |

The hand rankings implemented in Alpha - 1.0 are:

1. High Card
2. Pair
3. Two Pair
4. Three of a Kind
5. Straight
6. Flush
7. Full House
8. Four of a Kind
9. Straight Flush

### 🏦 Pot Management

| Feature | Alpha - 1.0 |
| --- | :---: |
| Main pot | ✅ |
| Side pots | ✅ |
| Multiple side pots | ✅ |
| Contributions from folded players are accounted for | ✅ |
| Player eligibility for different pots | ✅ |
| All-in players at showdown | ✅ |
| Split pot | ✅ |
| Indivisible chip handling | ✅ |
| Automatic payout distribution | ✅ |
| Pot consistency verification | ✅ |

Each player's contribution is tracked throughout the hand so that the different pots can be reconstructed.

### 🔄 Session Flow

| Feature | Alpha - 1.0 |
| --- | :---: |
| Multiple hands in sequence | ✅ |
| Hand completion handling | ✅ |
| Automatic showdown | ✅ |
| Pot distribution | ✅ |
| Dealer rotation | ✅ |
| Automatic elimination of players without chips | ✅ |
| Session stops when only one player remains | ✅ |

[↑ Back to table of contents](#table-of-contents)

---

# Hand Flow

A hand follows the general cycle below:

```text
New hand

    │

    ├── Position assignment

    │

    ├── Small Blind / Big Blind

    │

    ├── Hole card dealing

    │

    ▼

 PREFLOP

    │

    ├── Betting round

    │

    ├── Fold?

    │     └── Yes → remaining player wins

    │

    ├── Are all players still in the hand all-in?

    │     └── Yes → Auto-runout

    │

    ▼

  FLOP

    │

    ├── Betting round

    │

    ├── Auto-runout if necessary

    │

    ▼

  TURN

    │

    ├── Betting round

    │

    ├── Auto-runout if necessary

    │

    ▼

  RIVER

    │

    ├── Betting round

    │

    ▼

 SHOWDOWN

    │

    ├── Hand Evaluation

    │

    ├── Pot construction

    │

    ├── Winner determination

    │

    ├── Split handling

    │

    └── Pot distribution

    │

    ▼

End of hand

    │

    └── Dealer rotation
```

[↑ Back to table of contents](#table-of-contents)

---

# Action Order

The engine maintains the state required to preserve a consistent circular action order.

When a player raises, action is reopened for the other players who are still able to act.

Action resumes **immediately after the raiser**, rather than from the beginning of the player list.

Example:

```text
Player1

Player2

Player3

Player2 → RAISE

Player3

   ↓

Player1
```

If Player3 then re-raises:

```text
Player2 → RAISE

    ↓

Player3 → RAISE

    ↓

Player1

    ↓

Player2
```

This mechanism handles raise and re-raise sequences without depending on the players' positions in the Python list.

The engine also tracks the last player to act, the last raiser, and the size of the last raise when required by the betting round.

[↑ Back to table of contents](#table-of-contents)

---

# All-ins

An all-in player remains **in the hand**, but can no longer act.

The engine distinguishes between:

- player still in the hand
- player able to act
- all-in player
- folded player
- eliminated player

An all-in player remains eligible for showdown and for the pots to which they contributed.

The engine also handles **short all-ins**.

A short all-in can increase the amount committed without necessarily constituting a full raise. In that case, it must not automatically reopen action for players who have already acted.

Conversely, an all-in that constitutes a full raise can reopen action.

These behaviors are covered by the engine's tests.

If all players still in the hand are all-in, no further action is requested.

The engine automatically deals the remaining board cards.

### Example

If all players are all-in preflop:

```text
PREFLOP

   ↓

ALL-IN

   ↓

FLOP

   ↓

TURN

   ↓

RIVER

   ↓

SHOWDOWN
```

If players are all-in on the flop:

```text
FLOP

   ↓

ALL-IN

   ↓

TURN

   ↓

RIVER

   ↓

SHOWDOWN
```

[↑ Back to table of contents](#table-of-contents)

---

# Hand Evaluation

The engine evaluates the best possible five-card combination from:

- the player's 2 hole cards
- the available community cards

The supported hand categories are:

1. High Card
2. Pair
3. Two Pair
4. Three of a Kind
5. Straight
6. Flush
7. Full House
8. Four of a Kind
9. Straight Flush

Ties are resolved using **tiebreakers / kickers**.

The engine also handles cases where multiple players have exactly the same best hand.

In that case, the pot is split between the relevant players.

[↑ Back to table of contents](#table-of-contents)

---

# Main Pots and Side Pots

Each player's contribution is tracked throughout the hand.

The engine can therefore reconstruct the different pots from total contributions.

### Example

```text
Player1 : 100

Player2 : 300

Player3 : 500
```

The engine builds:

```text
Main Pot

100 × 3

= 300


Side Pot #1

(300 - 100) × 2

= 400


Side Pot #2

(500 - 300) × 1

= 200
```

Each pot has its own set of eligible players.

A folded player may have contributed to a pot, but **can never win that pot**.

All-in players remain eligible for pots corresponding to their contribution level.

[↑ Back to table of contents](#table-of-contents)

---

# Split Pots

When at least two players have exactly the same hand value, the relevant pot is split between them.

Example:

```text
Pot = 200

Player1 → best hand

Player2 → best hand
```

Result:

```text
Player1 : +100

Player2 : +100
```

Any indivisible chips are awarded deterministically according to table order.

[↑ Back to table of contents](#table-of-contents)

---

# Chip Conservation

The engine verifies that chip movements remain consistent throughout a hand.

The main invariant is:

```text
Sum of player stacks

+

hand pot

=

total number of chips before the hand
```

Player contributions are included in the pot and must therefore not be counted a second time.

This property is covered by dedicated chip-conservation tests.

[↑ Back to table of contents](#table-of-contents)

---

# Architecture

The project is split into three layers with a single dependency direction:
the interface talks to the application layer, the application layer talks to
the poker engine, and the engine depends on nothing else.

```text
backend/
├── poker_engine/          Texas Hold'em rules (no UI, no bots)
│   ├── constants.py       Card, Street, ActionType and Position types
│   ├── deck.py            52-card deck
│   ├── models.py          Player, Table, Hand and history events
│   ├── actions.py         Actions and chip movements
│   ├── betting.py         Action order, legal actions, action execution
│   ├── hand.py            Hand lifecycle (start, streets, showdown)
│   ├── hand_evaluator.py  Hand evaluation and comparison
│   ├── pots.py            Main pot and side pots
│   ├── showdown.py        Winners and payouts
│   ├── history.py         Hand history recording
│   ├── blinds.py          BlindLevel (blinds, ante), BlindStructure
│   └── session.py         Session configuration, players, blind level
├── application/           Coordination between engine, controllers and UI
│   ├── controllers.py     PlayerController, HumanController, DecisionContext
│   ├── game.py            PokerGame: plays a session step by step
│   ├── setup.py           Game, tournament and Spin & Go creation
│   ├── cash_rules.py      Buy-in limits, rebuys and top-ups (V3.0)
│   ├── tournament.py      Tournaments on one table or several, rebuys, Spin & Go
│   ├── payouts.py         Payout structures, Spin & Go multipliers
│   ├── structures.py      Default blind structures
│   ├── hand_summary.py    A player's stats from the hand history
│   ├── action_clock.py    Action clock, time bank, clock presets (V1.0.1)
│   ├── equity.py          Run-out equity (V1.0.1), equity calculator (V1.1),
│   │                      weights and equity by hand (V3.4.2)
│   ├── equity_math.py     Outs, rule of 2 and 4, pot odds, EV, alpha, MDF (V3.4.2)
│   ├── replay_stats.py    The replayer's Stats mode: equity, pot odds (V3.4.3)
│   ├── ranges.py          Starting hands, range notation, preset ranges (V1.1.1),
│   │                      weighted ranges "AQs:0.5" (V3.4.2)
│   ├── game_modes.py      Cash game, tournament, Spin & Go
│   ├── bankroll.py        Bankroll, ledger, game accounts (V1.0.1)
│   ├── profile.py         User profile file: settings, bankroll, training
│   ├── persistence.py     Session saving and loading (JSON, format 4)
│   ├── hand_records.py    Saved sessions read back as records (V1.1)
│   ├── replay.py          A recorded hand dealt again, step by step (V1.1)
│   └── hand_import.py     PokerStars and Winamax hand histories (V1.1.1)
├── bots/                  Computer-controlled players
│   ├── random_bot.py      Random legal actions
│   ├── basic_bot.py       Hand strength and pot odds heuristics
│   ├── profiles.py        BotProfile and the play-style presets
│   ├── short_stack.py     Stack-aware tournament play
│   ├── push_fold.py       Push/fold ranges by depth and position
│   ├── preflop_charts.py  Opening and answering ranges by position (V2.0)
│   ├── opponent_model.py  Opponents' live stats and ranges (V2.0)
│   ├── monte_carlo.py     Random showdowns against those ranges (V2.0)
│   ├── strategy_bot.py    Shark and Adaptive: charts, M ratio, EV (V2.0)
│   ├── push_fold_solver.py  Heads-up push/fold solved by CFR+ (V2.0)
│   ├── three_handed_solver.py  Three-handed push/fold by Monte Carlo CFR (V2.x)
│   ├── push_fold_solutions.py  Their solutions, generated (V2.x)
│   └── factory.py         Bot creation from a name (nit, tag, lag, …)
├── training/              The Trainer: charts, quiz, progress (V3.4.1)
│   ├── charts.py          Chart, formats, spots, actions, range notation
│   ├── chart_data.py      Deep-stack charts (cash 100 bb, MTT 40 / 25 bb, Spin)
│   ├── range_solver.py    Multi-player all-in solver (CFR+) for short stacks
│   ├── solved_ranges.py   Its solutions, generated
│   ├── library.py         RangeLibrary: every chart, by format, stack, spot
│   ├── quiz.py            Settings, questions, grading, explanations
│   └── progress.py        Answers and quizzes kept in the profile
└── simulation/            Headless bot simulations (Beta 1.0)
    ├── config.py          SimulationConfig, SeatSpec, StackPolicy, seeds
    ├── table.py           ArenaTable: bots playing hands step by step
    ├── runner.py          Batches, stack policies, workers, replay
    ├── events.py          Observer notified of every step of a hand
    ├── stats.py           Mergeable player and Engine Lab statistics
    ├── invariants.py      Chip checks run after every hand
    ├── result.py          SimulationResult, JSON and CSV export
    ├── summary.py         Plain-language reading of a result
    ├── matchup.py         Heads-up matchup matrix and parameter sweep
    ├── engine_lab.py      7-card frequencies against the theory
    ├── bench.py           Single-core benchmark (Beta 1.1)
    ├── tournament_runner.py  Tournament and Spin & Go runs (V1.0)
    ├── tournament_stats.py   Finishes, ITM and ROI statistics
    ├── my_stats.py        The human's stats from saved sessions (V1.1)
    ├── session_stats.py   Stats of a selection of sessions, all-in luck (V3.4.3)
    └── cli.py             python -m backend.simulation …

frontend/
├── main.py                PySide6 application entry point
├── terminal_ui.py         Terminal front-end
├── theme.py               Colors and stylesheet
├── formatting.py          Texts for cards, amounts (chips or BB), actions
├── runout.py              Cards face up and equity after an all-in is called
├── modes.py               Modes listed by the main menu
├── guide.py               The content of the Guide (V2.0)
├── guide_model.py         Its pages: sections, sub-sections, terms (V3.4.2)
├── guide_math.py          The Guide's "Equity & math" pages (V3.4.2)
├── guide_terms.py         The Guide's poker terms: basics, statistics, strategy
├── keybindings.py         Every keyboard shortcut, the user's keys (V3.4.4)
├── sounds.py              Sound effects and the player (V1.2)
├── sound_synthesis.py     Makes the sound files (python -m frontend.sound_synthesis)
├── assets/sounds/         The sound effects (WAV)
├── ui/
│   ├── navigation_window.py  Navigation stack (Back works everywhere), ⚙ button
│   ├── main_window.py     The lobby: menu, tools, Bot Arena, settings, tables
│   ├── game_window.py     One game at a table of its own (V1.3)
│   ├── playground.py      The window holding every table (V3.3)
│   ├── settings_dialog.py The settings window, in pages (V1.2, V3.4.4)
│   ├── guide_window.py    The Guide: a tree of pages, term cards (V2.0, V3.4.2)
│   ├── replayer_ground.py The window holding every replay (V3.4.4)
│   ├── replayer_window.py One replay, in a frame of it (V2.1, V3.4.4)
│   ├── tournament_lobby.py, bot_manager_dialog.py  Lobby and bots (V3.1)
│   ├── table_spectator_window.py  Watch another table (V3.1.1)
│   ├── spin_quick_screen.py  Spin & Go in one click (V3.2)
│   ├── main_menu_screen.py, bankroll_screen.py         Menu and bankroll
│   ├── cash_setup_screen.py, game_screen.py            Cash game
│   ├── tournament_setup_screen.py, tournament_screen.py,
│   │   tournament_results_screen.py         Tournament and Spin & Go
│   ├── arena_setup_screen.py, arena_progress_screen.py,
│   │   arena_results_screen.py, arena_watch_screen.py  Bot Arena
│   ├── trainer_setup_screen.py, trainer_quiz_screen.py,
│   │   trainer_stats_screen.py, range_library_screen.py  Trainer (V3.4.1)
│   ├── tools_screen.py, replayer_screen.py, equity_screen.py,
│   │   my_stats_screen.py, session_browser_screen.py   Tools (V1.1)
│   └── replay_stats_panel.py, session_stats_panel.py  Their stats (V3.4.3)
└── components/            Card, seat, table, action panel, line and bar charts,
                           clock choice, buy-in and bankroll line, card picker,
                           range grid, bankroll bar, settings button, bot
                           picker and hand history (V1.4), chart grid (V3.4.1)

tests/                     Engine, application, bots, simulation and UI tests
```

The engine is driven **one step at a time**, which lets any front-end keep
control between two steps (a graphical interface never blocks):

```python
hand = start_hand(session)  # blinds, hole cards, pre-flop round

while not hand.finished:
    if hand.current_player is None:
        advance_hand(hand)  # next street, or showdown
    else:
        apply_action(hand, action)  # validated against get_legal_actions()
```

`PokerGame` (application layer) wraps this loop: each `game.step()` asks the
controller of the player to act — a bot or the human — and executes its
decision, or deals the next street.

Inside the engine, responsibilities stay separated:

```text
BETTING          "Who acts next, and what may they do?"
   ▼
HAND EVALUATOR   "What is the value of their hand?"
   ▼
SHOWDOWN         "Who wins each pot?"
   ▼
POTS             "How much does each player receive?"
```

[↑ Back to table of contents](#table-of-contents)

---

# Session

A session can contain multiple hands.

The dealer rotates among players who still have chips.

The session continues as long as at least two players still have chips.

When a player has no chips left after a hand, they can be eliminated from the session.

The session ends when only one player with chips remains.

The dealer is determined by an index corresponding to player creation order.

For example:

```python
session = make_session(alice, bob, charlie)

session.table.dealer_index = 0
```

means that **Alice is on the button**.

The dealer then rotates clockwise, skipping players who can no longer participate in the session.

[↑ Back to table of contents](#table-of-contents)

---

# Current Interface

The application is a **PySide6 desktop application**. It opens on a **main
menu** listing the modes: **Cash Game**, **Tournament**, **Spin & Go** and
**Bot Arena**, and **Tools**. The Cash Game, the Tournament and the Spin &
Go each open in a **window of their own**, so several games are played at
once (multi-tabling, see [V1.3](#v13--multi-tabling-and-full-ring)). The
menu and the setup screens of the paid modes show your **bankroll** and open
the **Bankroll** screen. Every screen has a Back button, and the **⚙**
button at the top left opens the **settings** (your name, sounds, table
options) from any window, see [V1.2](#v12--settings-and-sound).

```bash
uv sync                        # install the dependencies
uv run python -m frontend.main # start the desktop application
```

**Cash Game** — one human player against 1 to 8 bots, from heads-up to a
full-ring table:

- **Setup**: number of opponents and the play style of each bot, starting
  stack (the buy-in, paid from the bankroll), blinds and action clock; you
  play under the name chosen in the settings.
- **Table**: seats, hole cards, community cards, bets, pot and dealer button;
  **Show in BB** switches every amount to big blinds. Once an all-in is
  called, the cards are turned face up with each player's chance of winning.
- **Action panel**: only the actions the engine reports as legal are enabled,
  with a slider and presets (Min, 1/2 Pot, Pot, Max) to size a bet or raise,
  and the **action clock** with its time bank; **Pause** freezes it.
- **Hand history**: every hand of the session in a block of its own, the
  cards drawn and the actions coloured by kind; the **History** button shows
  or hides it, see [V1.4](#v14--hand-history-and-tiling).
- **Sound effects** for the cards, the chips and every action, and the
  **bots' cards** shown at showdown, at the end of each hand or always, as
  chosen in the settings.
- **Between hands**: the next hand starts on its own after the result is
  shown (**Auto next hand**, can be switched off), or rebuy when the player
  is out of chips. A **Speed** choice (Slow, Normal, Fast, Turbo) sets how
  fast the bots act and the next hand comes. Leaving the table cashes your
  stack out to the bankroll.

See [V1.0.1](#v101--quality-of-life) for the BB display, the all-in reveal,
the action clock and the bankroll.

**Tournament** and **Spin & Go** — you against bots with rising blinds, see
[V1.0](#v10--tournaments).

**Bot Arena** — bots against bots (cash tables, tournaments and Spin & Go),
see [Beta 1.0](#beta-10--simulation) and [V1.0](#v10--tournaments).

**Guide** — the **Guide** button of the main menu explains the
application, each bot style (with how to beat it) and the poker terms; the
**?** next to the play styles opens it on the bots, see
[V2.0](#v20--ai-strategies-and-guide).

**Tools** — the hand replayer, the equity calculator, your stats across
sessions and the session browser, see [V1.1](#v11--tools); cards picked with
the mouse, ranges, and PokerStars and Winamax hand histories, see
[V1.1.1](#v111--tools-improvements).

A minimal terminal front-end using the same application layer is also
available:

```bash
uv run python -m frontend.terminal_ui
```

[↑ Back to table of contents](#table-of-contents)

---

# Alpha 1.1 — Robustness and Testing

**Alpha 1.1** is dedicated to engine robustness and test coverage.

## Tests

The engine core currently has an automated test suite covering the main Texas Hold'em rules.

The tests cover:

```text
Hand evaluator

    ├── 9 hand categories

    ├── Kickers

    ├── Straights

    ├── Ace-low

    └── Comparison


Betting

    ├── Fold

    ├── Check

    ├── Call

    ├── Raise

    ├── Re-raise

    ├── Action order

    └── Reopening


All-ins

    ├── Full all-in

    ├── Short all-in

    ├── Minimum raise

    └── Reopening


Pots

    ├── Main pot

    ├── Side pots

    ├── Multiple side pots

    └── Eligibility


Showdown

    ├── Best hand

    ├── Fold resolution

    ├── Split pots

    └── Pot accounting


Session

    ├── Dealer rotation

    └── Eliminations


Chip integrity

    └── Chip conservation
```

Test suite status at the end of Alpha 1.1 (the current count is given in
[V1.0](#v10--tournaments)):

```text
883 passed
```

### Current Status

- [x] Complete hand evaluator tests
- [x] Side pot tests
- [x] Split pot tests
- [x] All-in tests
- [x] Action order tests
- [x] Re-raise tests
- [x] Elimination tests
- [x] Chip conservation tests
- [x] Short all-in handling
- [x] User action validation
- [x] Pot integrity verification
- [x] Correct action resumption after a raise
- [x] Dealer rotation

### Integration Tests

Integration tests now cover complete hands and sessions:

- [x] Complete hand through showdown
- [x] Hand ending by fold
- [x] Hand with all-in and auto-runout
- [x] Hand with side pot
- [x] Multiple consecutive hands
- [x] Dealer rotation between multiple hands
- [x] Chip conservation across a complete session

### Stress Tests

The main integration scenarios are also executed repeatedly to detect inconsistent states and non-deterministic behavior:

```text
Complete hand       → 100 runs
Fold hand           → 100 runs
All-in auto-runout  → 100 runs
Side pot            → 100 runs
Multiple hands      → 100 runs
Raise / re-raise    → 100 runs
```

The full suite currently passes, including the Alpha 1.2 history and persistence tests.

Goal:

> Ensure that a complete Texas Hold'em session can run without producing inconsistent game or financial state, including across repeated executions of critical scenarios.

[↑ Back to table of contents](#table-of-contents)

---

# Alpha 1.2 — History and Observability

**Alpha 1.2 is complete.**

The engine now maintains a structured history for every completed hand and persists the complete session history to a `.dat` file.

Example:

```text
Hand #42

PREFLOP

Player1 → POST SB 5

Player2 → POST BB 10

Player3 → CALL 10

Player1 → RAISE 30

Player2 → CALL 20

Player3 → FOLD

FLOP

...

SHOWDOWN

...

PAYOUT

...
```

Implemented features:

- [x] `ActionEvent`
- [x] Action history
- [x] Street history
- [x] Pot history
- [x] Payout history
- [x] Identification of the player who initiated each bet
- [x] Session history containing completed hands
- [x] Session persistence to `.dat`
- [x] Persistence tests

The saved session contains the information required to reconstruct the progression of a hand and provides the foundation for the hand replayer ([V1.1](#v11--tools)).

[↑ Back to table of contents](#table-of-contents)

# Alpha 1.3 — Player Abstraction

✅ **Complete.** The poker engine is fully decoupled from any interface.

```text
PlayerController            choose_action(DecisionContext) -> Action
       │
       ├── HumanController  the interface submits the user's decision
       │
       ├── RandomBot        random legal actions
       │
       └── BasicBot         heuristics, parameterized by a BotProfile
                            (Nit, TAG, LAG, Calling Station, Maniac, …)
```

The application asks *"What action should Player3 take?"* without knowing
whether the answer comes from the desktop interface, the terminal or a bot.
A controller only receives a `DecisionContext`: its own hole cards and the
public state of the hand (stacks, bets, board, public action history), never
the opponents' hole cards.

- [x] `PlayerController`
- [x] `HumanController`
- [x] Bot controllers (`RandomBot`, `BasicBot` and its profiles)
- [x] `DecisionContext` without hidden information

[↑ Back to table of contents](#table-of-contents)

---

# Alpha 2.0 — Desktop Application

**Alpha 2.0** turns the engine into a playable desktop application.

## What changed

- **Step-driven engine**: the engine no longer prompts a terminal. It exposes
  `start_hand`, `get_legal_actions`, `apply_action` and `advance_hand`, and can
  run a complete hand without any interface.
- **Application layer**: `PokerGame` coordinates the engine and the player
  controllers, saves the session after each hand and eliminates busted bots.
- **Bots**: `RandomBot` (random legal actions) and `BasicBot` (hand strength,
  pot odds, occasional bluffs). Bots only receive a `DecisionContext`, which
  never contains the opponents' hole cards.
- **PySide6 interface**: menu, table, action panel and hand history.
- **Project layout**: `backend/poker_engine`, `backend/application`,
  `backend/bots` and `frontend`.

## Rule corrections

- A **short all-in** above the current bet is now the amount to call. Players
  who already acted may only call or fold; players who have not acted yet, or
  who face at least a full raise in total, may still raise.
- The **minimum opening bet** is the big blind.
- A **short big blind** still requires a full big blind to call.
- A player who is **all-in from a blind** is dealt cards.
- **All-ins are recorded** in the hand history.
- A raise is not offered when **no opponent can respond**.
- Players without chips are **not dealt in** and can no longer affect a hand.

## Tooling

```bash
uv run pytest            # tests
uv run ruff check .      # lint
uv run ruff format .     # format
uv run pyright           # static analysis
```

[↑ Back to table of contents](#table-of-contents)

---

# Remaining Alpha 1.x Limitations

Some features are intentionally excluded from this first version.

The goal is to stabilize the engine core before adding more advanced mechanics.

## Antes

✅ Classic and big-blind antes since [V1.0](#v10--tournaments).

## Straddle

Straddles are not supported.

## Betting Cap

The engine does not yet have a configurable limit on the number of raises per street.
(Added in V3.1.1, with Pot Limit and Fixed Limit.)

## Tournament Blinds

✅ Blind structures with levels by hands or by time since
[V1.0](#v10--tournaments). Cash games keep fixed blinds.

## Rebuy

Partially supported. In the cash game, a busted human player is offered a
rebuy of the starting stack between hands; busted bots are eliminated. The Bot
Arena has an automatic rebuy policy. Tournaments have optional rebuys
during the first levels and an add-on ([V1.0](#v10--tournaments)).

## Cash-game Rebuy

Partially supported: a busted player can rebuy, but a player who still has
chips cannot top up their stack.

## Action Abstraction for Bots

✅ Resolved in Alpha 1.3 / 2.0: the engine is driven step by step and the
application asks a `PlayerController` (desktop interface, bot, or any future
AI or API) for each decision. See [Alpha 1.3](#alpha-13--player-abstraction).

## Complete Action History

A structured history is now available for every completed hand.

The engine records:

- every player action, including blinds
- action order and street
- player position
- bet state before and after the action
- pot state after the action
- bet initiators
- community cards for each street
- pot results and payouts
- showdown evaluations

Completed hands are stored in the session history and persisted to a session `.dat` file.

## Event Sourcing

The engine does not yet use an event-sourced architecture.

State changes are currently applied directly to the `Player`, `Hand`, and `Table` objects.

## Simulation

✅ Available since [Beta 1.0](#beta-10--simulation).

## AI

No poker AI is integrated into Alpha 1.x.

[↑ Back to table of contents](#table-of-contents)

---

# Beta 1.0 — Simulation

**Beta 1.0** adds a headless simulation engine, the **Bot Arena** and the
**main menu**.

## Features

### 🤖 Simulation engine (`backend/simulation`)

- Plays thousands to millions of hands between bots, without any interface,
  by driving the engine directly (`start_hand` / `get_legal_actions` /
  `apply_action` / `advance_hand`). Nothing is saved to disk unless asked.
- **Reproducible**: the deck and every bot draw from seeded random generators.
  The budget is split into fixed-size batches whose seed derives from
  `(seed, batch index)`, so the same configuration and seed give
  **bit-identical results whatever the number of workers**. A run without a
  seed draws one and reports it.
- **Parallel**: a `multiprocessing` pool runs the batches, with progress
  reporting and cancellation.
- **Stack policies**:
  - `reset`: everyone starts every hand with the starting stack (the default,
    and the cleanest way to compare bots);
  - `rebuy`: busted players are topped back up and rebuys are counted. Stacks
    carry over inside a batch only: every batch starts from fresh stacks, and
    the starting button rotates from one batch to the next;
  - `elimination`: the budget is a number of complete sessions, each played
    until one player has every chip. A session reaching
    `max_hands_per_session` (default 5000) ranks the survivors by stack and
    is reported as capped.
- **Invariants**: chip conservation is checked after every hand. A failure
  stops the run with the seed and the hand index, and `replay_hand()` replays
  that exact hand.
- **Duplicate mode** (reset policy only): every deal is played once per cyclic
  rotation of the seats, so every bot plays every deal from every seat.

### 📊 Statistics

Every statistic is mergeable, so the results of parallel workers combine
exactly.

- **Per player**: hands, net chips, **bb/100** with its standard deviation and
  **95% confidence interval**, **VPIP**, **PFR**, **3-bet %**, **aggression
  factor** and frequency, **WTSD**, **W$SD**, c-bet and fold to c-bet, action
  frequencies per street, results by position, rebuys and finishing positions
  (win %, average finish).
- **Chip graph**: cumulative net chips, down-sampled to at most 300 points.
- **Engine Lab**: showdown hand categories, split pots, side pots per hand,
  all-in and auto run-out frequencies, hands per second, plus a check of the
  evaluator against the theoretical 7-card category frequencies.
- **Export**: JSON (everything, including the configuration and the seed) and
  CSV (one row per player).

### 🎭 Play styles

`BasicBot` is parameterized by a `BotProfile` (hand-strength thresholds, pot
odds, bet and bluff probabilities, c-bets, sizing). The default profile is
exactly the Alpha 2.0 `BasicBot`, and the cash game "Bot level" keeps its
behaviour.

| Bot             | Style                        |
| --------------- | ---------------------------- |
| Nit             | Very tight and passive       |
| TAG             | Tight-aggressive             |
| LAG             | Loose-aggressive             |
| Calling Station | Loose-passive, rarely folds  |
| Maniac          | Very loose, very aggressive  |
| Basic           | The Alpha 2.0 heuristic bot  |
| Random          | Random legal actions         |

### 🏟️ Bot Arena

- **Setup**: 2 to 6 seats (play style and optional name), presets such as
  *TAG vs 3 Maniacs* or *Full styles table (6-max)*, hands, blinds, starting
  stack, stack policy, seed, workers and duplicate mode.
- **Fast mode**: simulates in the background with a progress bar, speed,
  time remaining and Cancel, then shows the **results**: a sortable ranking,
  the chip graph, a plain-language summary based on the confidence intervals,
  an *Advanced* tab (action frequencies, results by position, Engine Lab,
  seed and configuration), JSON / CSV export and *Run again (same seed)*.
- **Watch mode**: the same hands as a fast run of the configuration, played
  on the table at an adjustable speed (slow / normal / fast, pause, step),
  with the hand history and an optional view of every player's cards.

> 📸 *Screenshot placeholder: Bot Arena results.*

## Command line

```bash
# A table of bots: prints a summary table and exports JSON + CSV
uv run python -m backend.simulation run --seats tag,maniac,maniac,maniac --hands 100000 --seed 42

# Elimination sessions, or duplicate mode
uv run python -m backend.simulation run --seats nit,tag,lag --policy elimination --sessions 500
uv run python -m backend.simulation run --seats tag,lag --hands 100000 --duplicate

# Heads-up matchup matrix, and a parameter sweep
uv run python -m backend.simulation matchup --bots nit,tag,lag,station,maniac --hands 20000
uv run python -m backend.simulation sweep --bot tag --param bluff_probability --values 0,0.1,0.2,0.3 --field station,maniac

# Engine validation, and the list of bots
uv run python -m backend.simulation engine-lab --samples 500000
uv run python -m backend.simulation bots
```

Common options: `--hands`, `--sessions`, `--blinds 5/10`, `--stack`,
`--policy reset|rebuy|elimination`, `--seed`, `--workers`, `--batch-size`,
`--max-hands-per-session`, `--duplicate`, `--history`, `--no-invariants`,
`--output DIR` and `--no-export`. Exports go to `backend/data/simulations/`
by default (ignored by git).

## Engine change

The hand evaluator now computes the best hand of 7 cards directly instead of
comparing the 21 five-card combinations: about **12× faster**, with exactly
the same results, checked against the previous algorithm (kept as
`evaluate_best_of_combinations`). No poker rule changed.

## Objectives

- [x] Automatically play thousands of hands
- [x] Measure statistics
- [x] Calculate action frequencies
- [x] Test hand distribution
- [x] Statistically test equity (7-card category frequencies)
- [x] Test split frequency
- [x] Test side pots
- [x] Benchmark the engine

## Tests

```text
1102 passed
```

[↑ Back to table of contents](#table-of-contents)

---

# Beta 1.1 — Performance

**Beta 1.1** makes the simulator faster **without changing a single result**:
the same seed still plays exactly the same cards, actions and payouts.

## Safety net

- **Golden tests** (`tests/simulation/test_golden.py`) pin six seeded
  simulations (6 BasicBots, the 6-style table with hand histories, heads-up,
  duplicate mode, auto rebuy, elimination). Each one is fingerprinted twice:
  a hash of every hand (hole cards, board, actions, pots, payouts, stacks) and
  a hash of the exported result. They were recorded before any optimization
  and have not changed since.
- **Benchmark**: fixed seeded tables played on one core, with the default
  checks (chip invariants on, no history).

```bash
uv run python -m backend.simulation bench --hands 20000 --repeat 3
```

`--repeat` plays each table several times and keeps the fastest run, which
filters out the noise of the rest of the machine.

## Results

Hands per second on one core, best of three runs of 20,000 hands, measured
alternately on the same machine:

| Table               | Beta 1.0 | Beta 1.1 | Speed-up |
| ------------------- | -------: | -------: | -------: |
| 6 BasicBots         |    1,070 |    1,500 |    ×1.40 |
| 6-style table       |      775 |    1,190 |    ×1.54 |
| Heads-up TAG vs LAG |    3,704 |    5,084 |    ×1.37 |

## Optimizations

- **Legal actions computed once per decision**: they are cached on the hand
  (`betting.get_current_legal_actions`), keyed by every value they depend on,
  and shared by the decision context and `apply_action`.
- **Cheaper decision context**: `PlayerView` and `DecisionContext` are
  immutable named tuples, several times cheaper to build than frozen
  dataclasses (one view per seat for every decision).
- **Cheaper history**: the pot history is derived from the actions, which
  already record the pot after each one, instead of being stored twice.
- **Faster hand reading for the bots**: `evaluate_rank` returns the category
  and tiebreaker without picking the five cards, a card → rank table replaces
  per-card parsing, and the bot's strength functions (pure functions of the
  cards) are cached, since a hand is read once per decision and every player
  reads the same board.
- **Engine micro-costs**: shared constants for the fold and check actions,
  and fewer passes over the seats when looking for the next player.

## What is left

The ~2,000 hands/s target on 6 BasicBots is **not reached** (about 1,500 on
this machine). No single hot spot is left: the remaining time is spread over
the pure-Python state model itself.

- **Deck shuffling** (~6%) cannot change: the same random numbers must be
  drawn to keep every result identical.
- **Event records**: `ActionEvent` stays a frozen dataclass (~4%), because it
  is the persisted history format.
- **The rest** is the betting logic, the bots' heuristics and the statistics
  collectors, each a few percent. Going further would need a different state
  representation (for example arrays instead of player objects), which is a
  redesign of the engine rather than an optimization.

Parallel workers still scale with the number of cores.

[↑ Back to table of contents](#table-of-contents)

---

# V1.0 — Tournaments

**V1.0** adds single-table **tournaments**, **Spin & Go**, **antes**,
stack-aware bots, and tournament runs in the Bot Arena.

## Features

### ⏫ Blinds and antes (engine)

- `BlindLevel` (small blind, big blind, ante, ante type) and `BlindStructure`
  (ordered levels). Levels go up **by number of hands** (always in simulations
  and tests, fully deterministic) or **by time** when you play: the time is
  measured by the application, never by the engine, and a level only changes
  between two hands. After the last level, play stays on the last level.
- **Classic antes** (every player posts) and **big-blind antes** (the big
  blind posts one ante for the whole table).
- Antes are recorded in the hand history (`post_ante`), shown in the history
  panel and in the pot.

### 🏆 Tournaments

- 2 to 6 players, starting stack, blind structure, buy-in (fictional
  currency), payout structure, optional rebuys and add-on.
- Played **until one player holds every chip**, with finishing places,
  prizes, the hand each player was knocked out on, the number of hands and
  the level reached.
- **Payout presets**: winner takes all, 65 / 35, 50 / 30 / 20. Default:
  winner takes all with 2–3 players, 65 / 35 with 4–6. Prizes are whole
  units; rounding remainders go to the higher places.
- **Rebuys** during the first 3 levels at or below the starting stack, then
  one **add-on**; both add a buy-in to the prize pool and to what the player
  invested. Bots always rebuy when allowed and take the add-on at or below
  the starting stack.

### 🎰 Spin & Go

- 3 players, hyper-turbo structure, 500 chips (25 big
  blinds at the first level).
- A **prize multiplier** is drawn from a configurable table *before* the
  first hand, with the seeded random generator; the prize pool is that many
  buy-ins. Winner takes all, 80 / 10 / 10 from ×100.

### 🧠 Short-stack bots

In a tournament, bots measure their **effective stack in big blinds** (the
smaller of their stack and the biggest opponent stack still in the hand):

- **Push/fold** at 12 big blinds or less (13 for the LAG, 15 for the
  Maniac): open-shove or fold, call shoves, using **ranges by stack depth and
  position** (`backend/bots/push_fold.py`). Never a small raise.
- **Short stack** up to 25 big blinds: 2.2 big-blind opens, all-in
  re-raises, flat calls of a raise only with a strong hand.
- A raise committing 40% of the stack becomes an all-in.
- Each profile keeps its style by widening or narrowing the base ranges. At
  8 big blinds on the button: Nit 23%, Calling Station 31%, TAG 35%, Basic
  39%, LAG 48%, Maniac 65% of hands shoved.
- Cash games are unchanged: the Beta 1.0 golden results still hold.

The 169 starting hands are ordered by all-in equity against a random hand,
computed with the project's evaluator (Monte Carlo); the percentages are
simplified approximations of Nash push/fold charts for 6-max tables.

### 🏟️ Bot Arena: tournaments

- Run types **Tournament** and **Spin & Go** next to cash runs. The budget is
  a number of tournaments; batches hold complete tournaments, each seeded from
  `(seed, tournament index)`, with a hand cap per tournament (capped
  tournaments are ranked by stack and counted in the results).
- **Seat fairness**: in tournament *t*, the bot listed at index *i* sits in
  seat *(i + t) mod n*.
- **Stats**: win %, ITM %, average place, finishing-place distribution,
  **ROI** = (prizes − invested) / invested with its 95% confidence interval,
  average length (hands, level). For Spin & Go: the multipliers drawn, the
  ROI including them, and the **ROI without the multiplier draw** (every game
  paying its expected prize pool), which compares bots on their play only.
- Results screen: finishing-place bar chart, ROI ranking, and a summary in
  finishes and ROI. Identical results on 1 and N workers.

### 🖥️ In the app

- **Tournament setup**: your name, 1 to 5 opponents (one style for all or one
  per seat), starting stack, structure (Turbo / Regular / Deep), level speed
  (by hands or by time), buy-in, payout, rebuys and add-on.
- **Spin & Go setup**: your name, 2 opponents, buy-in, level speed and
  multiplier table; a short **multiplier reveal** shows the prize pool before
  the first hand.
- **At the table**: current level and the next one with the hands or time
  left, players left, your place, average stack in big blinds, prize pool;
  short elimination notices with place and prize; rebuy and add-on prompts;
  **Pause** freezes the level clock and the table.
- **When you bust**: your place and prize, then **Watch** (the table keeps
  playing at an adjustable speed), **Skip to results** (the rest is played
  instantly, with the same hands as watching) or **Back to menu**.
- **Results**: final standings with prizes and the hand each player went
  out on, your stats (hands, VPIP / PFR, showdowns, all-ins, biggest pot),
  **Play again** and **Back to menu**. The session file is saved with the
  tournament results.

> 📸 *Screenshot placeholder: tournament table and Spin & Go reveal.*

## Rules choices

- **Antes are dead money**: they go into the pot, but never count toward the
  amount to call or toward the size of a raise.
- **Posting order with a short stack**:
  - classic ante: **ante first, then the blind**. A player who cannot cover
    the ante posts what they have and is all-in; they are still dealt in and
    can win what every other player matched of their ante;
  - big-blind ante: **blind first, then the ante** (TDA rule). The ante goes
    into the **main pot**, which every player dealt in can win, even when the
    big blind is all-in for less or folds.
- **Dead money above every remaining player**: chips that only folded
  players put in, above the contribution of every player still in, join the
  highest pot that can still be won.
- **Simultaneous eliminations**: the player who started the hand with more
  chips finishes higher. Exactly equal stacks share the best place of their
  group and split the prizes of the places they cover; an indivisible unit
  goes to the first of them clockwise from the left of the button.
- **Moving button, no dead button**: before each hand the button moves to
  the next player with chips. When the table goes from 3 to 2 players, the
  heads-up rules apply: the button posts the small blind, acts first
  pre-flop and last after the flop.
- **Levels by time**: the clock keeps running while a player thinks or is
  idle; only the explicit Pause freezes it.

## Blind structures

Tournaments start with 1500 chips. Turbo, Regular and
Deep share their levels and differ by their pace: **Turbo** 6 hands / 3 min, **Regular** 10 hands / 6 min, **Deep** 15 hands / 10 min. A big-blind ante
equal to the big blind starts at level 4 (classic antes of a tenth of the big
blind are available with `with_classic_antes`). All structures live in
`backend/application/structures.py`.

| Level | Blinds | Ante |
| ----: | -----: | ---: |
| 1 | 10 / 20 | — |
| 2 | 15 / 30 | — |
| 3 | 25 / 50 | — |
| 4 | 50 / 100 | 100 (big blind) |
| 5 | 75 / 150 | 150 (big blind) |
| 6 | 100 / 200 | 200 (big blind) |
| 7 | 150 / 300 | 300 (big blind) |
| 8 | 200 / 400 | 400 (big blind) |
| 9 | 300 / 600 | 600 (big blind) |
| 10 | 400 / 800 | 800 (big blind) |
| 11 | 500 / 1000 | 1000 (big blind) |
| 12 | 750 / 1500 | 1500 (big blind) |
| 13 | 1000 / 2000 | 2000 (big blind) |

**Spin & Go hyper-turbo** (5 hands or
2 minutes per level, 500 chips):

| Level | Blinds | Ante |
| ----: | -----: | ---: |
| 1 | 10 / 20 | — |
| 2 | 15 / 30 | — |
| 3 | 20 / 40 | — |
| 4 | 25 / 50 | 50 (big blind) |
| 5 | 30 / 60 | 60 (big blind) |
| 6 | 40 / 80 | 80 (big blind) |
| 7 | 50 / 100 | 100 (big blind) |
| 8 | 60 / 120 | 120 (big blind) |
| 9 | 80 / 160 | 160 (big blind) |
| 10 | 100 / 200 | 200 (big blind) |
| 11 | 150 / 300 | 300 (big blind) |
| 12 | 200 / 400 | 400 (big blind) |

## Spin & Go multipliers

The default table is **fair**: the expected prize pool is exactly the three
buy-ins paid. Probabilities are exact (integer weights out of 10,000).

| Multiplier | Prize pool | Probability | Payout |
| ---: | ---: | ---: | --- |
| ×2 | 2 buy-ins | 53.00% | Winner takes all |
| ×3 | 3 buy-ins | 39.00% | Winner takes all |
| ×5 | 5 buy-ins | 6.00% | Winner takes all |
| ×10 | 10 buy-ins | 1.80% | Winner takes all |
| ×100 | 100 buy-ins | 0.19% | 80 / 10 / 10 |
| ×1000 | 1000 buy-ins | 0.01% | 80 / 10 / 10 |
| **Expected** | **3 buy-ins** | | |

The **Realistic (~7% rake)** preset is close to real sites:

| Multiplier | Prize pool | Probability | Payout |
| ---: | ---: | ---: | --- |
| ×2 | 2 buy-ins | 75.00% | Winner takes all |
| ×3 | 3 buy-ins | 17.00% | Winner takes all |
| ×5 | 5 buy-ins | 6.00% | Winner takes all |
| ×10 | 10 buy-ins | 1.80% | Winner takes all |
| ×100 | 100 buy-ins | 0.19% | 80 / 10 / 10 |
| ×1000 | 1000 buy-ins | 0.01% | 80 / 10 / 10 |
| **Expected** | **2.78 buy-ins** | | |

## Command line

```bash
# 1,000 tournaments between six styles, with rebuys and a 50/30/20 payout
uv run python -m backend.simulation tournament --seats nit,tag,lag,station,maniac,basic \
    --tournaments 1000 --structure turbo --payout 50-30-20 --rebuys

# 1,000 Spin & Go games, with the realistic multiplier table
uv run python -m backend.simulation spin --seats tag,lag,maniac --tournaments 1000 \
    --multipliers realistic
```

Options: `--seats`, `--tournaments`, `--structure turbo|regular|deep`,
`--payout wta|65-35|50-30-20`, `--rebuys`, `--multipliers fair|realistic`,
`--stack`, `--buy-in`, `--seed`, `--workers`, `--batch-size` (tournaments per
batch), `--max-hands-per-tournament`, `--no-invariants`, `--output` and
`--no-export`. A chip check runs after every hand; a failure names the
tournament and the hand to replay with `replay_tournament()`.

## Session files

Session files are now **format version 2**: the blind level of the session
and of every hand, the big-blind ante of every hand (`dead_money`), and the
tournament results. `load_session_file()` reads versions 1 and 2 (a version 1
file is upgraded in memory) and rejects unknown versions with a clear message.

## Engine changes

- Antes (`post_ante`, `Hand.dead_money`) and the blind level of a session.
- The pot builder merges chips only folded players put in, above every
  remaining player, into the highest pot still contested (with a folded
  big-blind ante, this used to raise "A pot has no eligible players").
- No other rule changed; the cash-game golden results are unchanged.

## Objectives

Engine & application:

- [x] Blind levels (by hands or by time) with configurable structures
- [x] Antes (including big-blind ante)
- [x] Elimination tracking and finishing positions
- [x] Payout structures (prize pool, places paid)
- [x] Add-on and tournament rebuy (optional per structure)

Modes:

- [x] Tournament mode (single table, 2–6 players)
- [x] Spin & Go: 3 players, hyper-turbo structure, random prize multiplier

Bots & simulation:

- [x] Short-stack play (push/fold based on stack in big blinds)
- [x] Bot Arena support for tournament structures (finish %, ROI, average place)

## Tests

```text
1309 passed
```

[↑ Back to table of contents](#table-of-contents)

---

# V1.0.1 — Quality of Life

**V1.0.1** is a small update before V1.1: amounts in **big blinds**, cards
turned **face up as soon as no more betting is possible**, an **action clock**
with a **time bank**, and a persistent **bankroll**. No poker rule changed:
the cash-game and tournament golden results, and every Bot Arena result, are
unchanged, and headless simulations never use any of it.

## Features

### 🔢 Amounts in big blinds

- A **Show in BB** checkbox on every table: cash game, tournament, Spin & Go
  and Bot Arena Watch mode. It is one setting for all of them, remembered
  between launches.
- In big blinds: stacks, bets, the pot, the "Wins …" status, the amount to
  call, the raise labels, the amount box and its presets (Min, 1/2 Pot, Pot,
  Max). One decimal at most: `42.5 BB`, `20 BB`. In a tournament, the big
  blind of the level the hand is played at (a new level shows from the next
  hand); the average stack was already in big blinds.
- **Display only**: the engine and every action stay in chips. An amount
  typed in big blinds becomes the nearest chip amount within the legal range;
  the highest value of the box is the exact all-in.
- The **hand history stays in chips**: it is the record of the hand, and a
  log never mixes two units.

### 👀 Cards face up once an all-in is called

- **When**: as soon as the betting is over for the rest of the hand, that is
  when at least two players are still in the hand and **at most one of them
  can act, with nothing to call**: everyone is all-in, or the only player
  with chips has called the last all-in. The engine knows this moment (it is
  when it starts dealing the streets without decisions): `is_betting_closed(hand)`
  says so, and the engine records the action after which it happened in
  `Hand.revealed_after_action`. The interface never re-derives the rule.
- **What you see**: the cards of every player still in the hand are turned
  face up at once ("*** Cards revealed ***" in the history), then each
  remaining street is dealt about **1 s** apart (1.25 normal steps), then the
  usual showdown and payout.
- **Win %** under each player's cards during the run-out: **exact** from the
  flop (every possible board is counted), and an **estimate "≈ 38%"** before
  the flop (about 1.7 million boards: a capped sample of about 4,000 hand
  evaluations, roughly 40 ms, so the table never stalls). The estimate uses
  an RNG of its own, seeded from the cards on the table: the game's and the
  deck's RNG are never touched. Only the cards face up are known; folded
  cards count as unknown. The code (`backend/application/equity.py`) also
  runs the V1.1 equity calculator.
- The same in **Bot Arena Watch mode** (with "Show all cards" off) and when
  **watching a tournament after you bust**.
- No information leaks: nothing is shown while any player can still act.

### ⏱️ Action clock and time bank

As on online poker sites, each of your decisions has a **time to act**, shown
as a bar that runs down (orange for the last 5 seconds). When it runs out, a
**time bank** starts automatically (blue, "Time bank 34 s"). The time bank is
shared by the whole session or tournament, is topped up slowly, and unused
time to act is not added to it.

| Preset | Time to act | Starting time bank | Top-up |
| --- | ---: | ---: | --- |
| Off | — | — | — |
| Relaxed | 30 s | 120 s | +10 s every 25 hands, max 120 s |
| Standard | 20 s | 60 s | +10 s every 25 hands, max 120 s |
| Fast | 15 s | 30 s | +5 s every 25 hands, max 60 s |
| Hyper | 10 s | 20 s | +5 s every 25 hands, max 40 s |

- **Defaults**: Cash Game → Standard, Tournament → Standard (Fast for the
  Turbo structure), Spin & Go → Fast. Each setup screen has an **Action
  clock** choice, including **Off**; your choice is remembered per mode. The
  presets live in `backend/application/action_clock.py`.
- **Time out**: when both run out, the hand is dead: you **check** if
  checking is free, and **fold** otherwise (the usual online behaviour). The
  action is recorded as timed out in the hand history
  (`Hand.timed_out_actions`) and shown as "Hero ran out of time — folds".
- **Pause** freezes the action clock and the time bank, and restarts them
  exactly where they were. It also freezes the bots, levels by time and the
  next hand; the Pause button is on every table you play at.
- Bots have no clock. Headless simulations, Bot Arena results and "Skip to
  results" never use it. Time is measured in the application layer
  (`ActionClock`, with a time source tests replace); the engine never knows
  about time.

### ⏩ Table speed and auto next hand

- **Auto next hand** (on by default): once a hand is over, its result stays
  on screen for a moment, then the next hand is dealt on its own; the **Next
  hand** button still deals at once. The table waits for you when there is a
  choice to make: a rebuy when you are out of chips, or a tournament add-on.
- **Speed**, chosen at the table: how long a bot takes to act and how long
  the result stays on screen. The default, Normal, is close to online
  clients such as PokerStars or Winamax (about a second per action, about
  three seconds between hands). The board of an all-in run-out comes a
  little slower than an action. The presets live in `frontend/pacing.py`.

| Speed | Bot action / street | Result shown before the next hand |
| --- | ---: | ---: |
| Slow | 1.5 s | 5 s |
| **Normal** (default) | 0.9 s | 3 s |
| Fast | 0.45 s | 1.5 s |
| Turbo | 0.15 s | 0.6 s |

- One setting for the cash game, tournament and Spin & Go tables (also used
  when you watch a tournament after busting), remembered between launches.
  Bot Arena Watch mode keeps its own speed choice.

### 💰 Bankroll

An offline bankroll in a **fictional currency** (there is no real money
anywhere in the application), starting at **100,000**. One unit is one chip.

| Mode | Paid from the bankroll | Credited to the bankroll |
| --- | --- | --- |
| Cash game | the starting stack, when the session starts; every rebuy | your stack when you leave the table |
| Tournament | the buy-in at the start; every rebuy and the add-on | your prize, when the tournament is over |
| Spin & Go | the buy-in at the start | your prize, when it is over (high multipliers included) |
| Bot Arena | — | — |

- **Buy-in presets**, so the stakes are comparable across modes: tournaments
  100 / 500 / 1,000 / 5,000 / 10,000, Spin & Go 100 / 500 / 1,000 / 5,000
  (default 1,000 for both); custom amounts and **0-cost freerolls** are still
  allowed. The presets live in `backend/application/setup.py`. Bot Arena and
  the command line keep their own defaults (100 and 10): their exported
  results would change otherwise, and ROI does not depend on the buy-in size.
- **Not enough money**: each setup screen shows the buy-in and your bankroll;
  a mode you cannot pay for cannot be started (Play is disabled, with a
  message). Rebuys and add-ons you cannot pay for are not offered.
- **Bankroll hint** (can be turned off on the Bankroll screen): a soft
  warning when a buy-in is a large share of the bankroll, by the usual rules
  of thumb: about **20 buy-ins** for cash games, **50** for tournaments and
  Spin & Go (`RECOMMENDED_BUY_INS`). It never blocks.
- **Reload**: below **1,000** (`RELOAD_THRESHOLD`), the main menu offers a
  reload back to 100,000.
- **Bankroll screen**: the balance, the net result overall and by mode, a
  **graph** of the bankroll over time, and the **ledger** (date and time,
  type, mode, amount, balance after, description; most recent first,
  filterable by mode). **Set bankroll…** and **Reset to 100,000** are
  recorded as **adjustments**, so the history stays honest; adjustments never
  count as results.

> 📸 *Screenshot placeholder: the all-in reveal with win %, the action clock
> in the time bank, and the Bankroll screen.*

## Leaving or closing during a game

- **Cash game**: your **stack behind** (the chips not in the pot) is saved
  at the start of each hand, after each of your actions and after each hand.
  Leaving the table or quitting the application cashes it out. If the
  application closes unexpectedly, it is cashed out at the next launch, with
  a ledger entry and a message saying so. Chips already in the pot are lost,
  as with a fold.
- **Tournament and Spin & Go**: leaving while you are still in asks for
  confirmation, then **forfeits** the tournament (the buy-in is lost, and a
  "Forfeit" entry is recorded). Once you are out, leaving plays the rest of
  the tournament instantly (the same hands as watching), so your prize is
  known and credited. Closing the application during a tournament forfeits
  it too (recorded at the next launch).
- The prize is credited when the tournament is over, not when you bust:
  bots may still rebuy and make the prize pool grow.

## User profile

The settings (BB display, clock per mode, bankroll hints) and the bankroll
(balance, ledger, the game being played) are saved in `profile.json`, in the
operating system's application data folder:

| System | Location |
| --- | --- |
| Windows | `%APPDATA%\Poker\profile.json` |
| macOS | `~/Library/Application Support/Poker/profile.json` |
| Linux | `~/.local/share/Poker/profile.json` |

Run from the sources; a built application uses a `PokerApp` folder of its
own (see [V3.2](#v32--quick-spin--go-bot-styles)).

The file has a `format_version`. Each save writes a temporary file, keeps the
previous version as `profile.bak`, then renames the new file into place. A
damaged file is restored from the backup; the damaged file is kept aside
(`profile.damaged_<date>.json`) and you are told at launch. The application
never crashes on a bad profile and never silently loses the balance. Tests
use a temporary folder, never your profile.

## Session files

Session files are now **format version 3**: every hand also records
`revealed_after_action` (the action after which the cards were turned face
up, null if never) and `timed_out_actions` (the actions the clock decided).
`load_session_file()` reads versions 1 to 3. These two fields join the
golden tests' `ADDED_HISTORY_FIELDS`, so the golden hashes stay exactly the
same; separate tests check that both are recorded at the right point.

## Engine changes

- `is_betting_closed(hand)` and `Hand.revealed_after_action`, set by the
  engine when the betting closes; `Hand.timed_out_actions`, filled by the
  application. Nothing else changed in the engine, and the benchmark is
  unchanged (1,623 / 1,210 / 5,120 hands per second).

## Objectives

- [x] Amounts in big blinds on every table, remembered
- [x] Cards face up once no more betting is possible, streets dealt one by one, win %
- [x] Action clock and time bank, timeouts recorded, Pause freezes them
- [x] Persistent bankroll in all three modes: view, set, reset, reload
- [x] Time bank for the human player (moved from V1.2)
- [x] Auto next hand and a table speed chosen at the table

## Tests

```text
1421 passed
```

[↑ Back to table of contents](#table-of-contents)

---

# V1.1 — Tools

**V1.1** opens the **Tools** card of the main menu: four tools to study your
games, a **hand replayer**, an **equity calculator**, **My stats** and a
**session browser**. No poker rule changed: the golden results and every Bot
Arena result are unchanged.

## Features

### ▶ Hand replayer

- **Tools → Hand Replayer** opens the **last hand of your latest session**;
  the session browser opens any other hand.
- The hand is **dealt again through the engine**: the players sit down with
  the stacks they had, the deck is stacked with the recorded cards, and every
  recorded decision is played again with `apply_action`. The table shows
  exactly what it showed during the game (your cards, the bets, the pot, the
  cards turned face up after an all-in with each player's win %, the
  showdown), and the engine checks the record: a replay that does not end
  with the recorded payouts is refused (`backend/application/replay.py`).
- **Steps**: one decision, or one street dealt, as at the table. Buttons
  **|◀ ◀ Play ▶ ▶|** (keyboard: Home, Left, Space, Right, End), the table
  speeds for Play, and **◀ Hand / Hand ▶** (Page Up / Page Down) to move
  through the session. The hand history follows the step; timeouts are
  marked "(ran out of time)".
- **Show all cards** also shows the cards nobody saw; **Show in BB** is the
  setting shared by every table.
- Hands saved **before V1.1** cannot be replayed: their hole cards were not
  recorded hand by hand (see [format 4](#saved-sessions-format-4)). Their
  history is shown as text instead.

### % Equity calculator

- 2 to 6 hands, each of two cards (`AsKd`, `A♠ K♦`, `10h 9h`) or **empty for
  a random hand**, on a board of 0 to 5 cards.
- **Exact** when every hand is known and there are at most 50,000 possible
  boards (always from the flop on: 990 boards heads-up). Otherwise **Monte
  Carlo**: 60,000 random boards, with a **95% margin of error** on each
  equity (about ±0.4%).
- For each hand: its **equity** (a tie counts as a share of the pot), its
  **win %** and its **tie %**.
- The counting runs in small steps on a timer (about 40 ms each): the screen
  stays responsive, the numbers refine as it goes, and **Stop** ends it. The
  random boards come from an RNG of their own.
- The run-out win % of V1.0.1 uses the same calculator now, with the same
  numbers to the last bit (checked on 300 random situations before and
  after the change).

| Example | Equity |
| --- | ---: |
| A♥ A♦ against K♣ K♠ on 2♣ 7♦ 9♥ (exact, 990 boards) | 91.6% / 8.4% |
| A♥ A♦ against K♣ K♠ before the flop (estimate) | about 82% / 18% |
| A♠ A♦ against a random hand (estimate) | about 85% / 15% |

### ≡ My stats

- Your stats over **every saved session**, for every mode or one of them:
  sessions, hands, and **VPIP, PFR, 3-bet, aggression factor and frequency,
  flops seen, WTSD, W$SD, c-bet and fold to c-bet**, each with what was
  counted ("22 / 107") and what it measures.
- Computed by the **Bot Arena's own collectors** (`StatsCollector`, Beta
  1.0): every saved hand is rebuilt from its record and fed to them
  (`backend/simulation/my_stats.py`), so a VPIP means the same thing in My
  stats and in the Bot Arena. A test plays seeded simulations and checks that
  the stats rebuilt from the saved hands equal the live ones, field by field.
- **Results**, kept apart by mode: cash games in chips and in **bb/100** with
  its 95% confidence interval (each hand counts in its own big blinds, so
  sessions at different stakes add up), and **by position**; tournaments and
  Spin & Go: played, won, in the money, profit and ROI, with the unfinished
  ones counted apart.
- Files saved before V1.1 count too: these stats only need the actions, the
  board and the payouts, which every format records.

### ▤ Session browser

- Every game you play is saved (`backend/data/sessions/`). The browser lists
  the sessions, most recent first, for every mode or one of them: date,
  mode, hands, result (net chips, or "2nd of 6 (+1 500)") and replayable
  hands.
- A session shows a summary, the **chip graph** (your net chips, hand after
  hand) and **every hand**: blinds, your position and cards, the board, your
  result and the pot, sortable. **Replay hand** (or a double click) opens the
  replayer on that hand.
- **Open file…** shows a session file from anywhere. A file that cannot be
  read is reported, never fatal; files are read again only when they change.

> 📸 *Screenshot placeholder: the Tools screen, the replayer during an all-in
> run-out, and the session browser.*

## Saved sessions: format 4

A bug is fixed: the `Player` objects are reused from one hand to the next,
and every save wrote all the hands again from them. So the `players` of
every hand (hole cards, stacks, positions) and its `dealer` were in fact the
latest hand's, and the cards of the earlier hands were lost.

- The engine now records each hand's own **seats** when the hand starts
  (`Hand.seats`: name, stack before the antes and blinds, position, hole
  cards), and a hand's dealer is its Button.
- Session files are **format version 4**: every hand records its `seats`,
  the session the `human` player and the `mode` (cash, tournament or spin).
  `load_session_file()` reads versions 1 to 4.
- Older files work everywhere except in the replayer: the human is the first
  seat (the application always seats the human first), the mode is guessed
  (tournament results with a multiplier: Spin & Go; results or rising
  blinds: tournament; otherwise a cash game), and each hand's dealer is read
  from its Button position.
- `seats` joins the golden tests' `ADDED_HISTORY_FIELDS`: the golden hashes
  stay exactly the same.

## Engine changes

- `SeatRecord` and `Hand.seats`, recorded by `start_hand`.
- `Deck.stacked(cards)`: a deck dealing the given cards first (replayer).
- Nothing else changed in the engine. The benchmark is unchanged within
  measurement noise: run back to back on the same machine, 1,654 / 1,217 /
  5,139 hands per second against 1,747 / 1,212 / 4,641 for V1.0.1.

## Objectives

- [x] Hand replayer (built on the Alpha 1.2 history)
- [x] Equity calculator (Monte Carlo, hands vs hands / vs random, any board)
- [x] "My stats": the human player's stats across sessions (reuses the Beta 1.0 stats collectors)
- [x] Session browser (saved sessions, results, chip graph)

## Tests

```text
1516 passed
```

[↑ Back to table of contents](#table-of-contents)

---

# V1.1.1 — Tools Improvements

**V1.1.1** improves the V1.1 tools before V1.2: in the equity calculator,
cards are **picked with the mouse** and a player can hold a **range**
(painted on a grid, typed, or taken from a preset); the session browser
**opens PokerStars and Winamax hand histories** for the replayer. No poker
rule changed: the golden results and every Bot Arena result are unchanged.

## Features

### 🖱️ Picking cards

- Every hand and the board are card places: click a place, then a card of
  the **picker** (the 52 cards, one row per suit). The next empty place is
  selected at once, so a hand takes two clicks.
- Cards already used are dimmed and cannot be picked twice; a right click
  empties a place. A hand left empty is still a random hand.

### 🎯 Ranges

- Every player is a **Hand** or a **Range**. A range is painted on the
  **13 × 13 grid** (pairs on the diagonal, suited hands above it, offsuit
  below; click a hand, or drag to paint several), typed in the usual
  notation (`QQ+, AKs, A5s-A2s, KTo+, 22-55, K9s-K6s`), or taken from a
  **preset**. The number of combinations and the share of all starting
  hands are shown (`backend/application/ranges.py`).
- **Presets**, approximations of common 100 BB 6-max cash-game charts, as a
  starting point to adjust:

| Preset | Combinations | Share |
| --- | ---: | ---: |
| UTG open | 234 | 17.6% |
| HJ open | 318 | 24.0% |
| CO open | 442 | 33.3% |
| BTN open | 658 | 49.6% |
| SB open | 542 | 40.9% |
| BB vs BTN open — call | 608 | 45.9% |
| BB vs BTN open — 3-bet | 98 | 7.4% |
| SB vs BTN open — 3-bet | 140 | 10.6% |
| BTN vs CO open — 3-bet | 90 | 6.8% |
| BTN vs CO open — call | 200 | 15.1% |
| Premium (top 3%) | 34 | 2.6% |
| Any two | 1,326 | 100% |

- **How a range counts**: every combination of a range that shares no card
  with another hand or the board counts the same, as in common equity tools.
  Card removal is exact: QQ+ against AK is about 69%, because with an AK out
  only 3 AA and 3 KK combinations are left beside the 6 QQ.
- **Exact or estimated**: every combination of the ranges is counted with
  every board when there are at most 50,000 deals (AA against KK on the
  turn: 6 × 44 = 264 deals); otherwise 60,000 random deals, with the 95%
  margin of error. A random hand is the range of any two cards, so a hand
  against a random hand on the river is now exact too.
- The win % shown at the tables after an all-in is unchanged to the last
  bit (300 situations checked before and after).

### 📥 PokerStars and Winamax hand histories

- **Sessions → Open file…** reads `.txt` hand histories of **PokerStars**
  (one or more hands per file) and **Winamax** (a whole session per file).
  The file joins the list of sessions, and its hands open in the replayer.
- **Checked by the engine** (`backend/application/hand_import.py`): every
  hand is dealt again with the players, stacks, cards and decisions of the
  history, and the forced bets, the order of action, every amount, the board
  and the winners (with the rake and the uncalled bets) must be exactly
  those of the history. A hand the engine does not play as the site did is
  left out, with the reason (in the session's summary): another game than No
  Limit Hold'em, run it twice, a dead or missed blind, a straddle, a dead
  button.
- **Unknown cards**: a history only shows your cards and those shown at
  showdown. The other players get cards nobody holds, which always stay face
  down, even with "Show all cards"; a player who mucked at showdown gets the
  weakest hand left, so the winner stays the same. No win % is shown during
  an all-in run-out with an unknown hand.
- **Amounts**: real-money amounts are counted in cents (0.25 € becomes 25;
  "Show in BB" gives the usual reading), tournament chips stay chips. The
  results are before the rake.
- **Full ring**: up to 9 players dealt in. The application's own tables stay
  2 to 6 players.
- The formats were read from published sample hands and open-source parsers,
  and are tested on handwritten histories of both sites (rake, uncalled bet,
  a player sitting out, chat lines, a muck at showdown, names with spaces, a
  7-player tournament hand with antes) and on hands played by the engine,
  written as PokerStars and Winamax write them, in chips and in cents, and
  read back identically. The sites change their formats from time to time: a
  hand that cannot be read is reported, never imported wrongly.

> 📸 *Screenshot placeholder: a hand against a range on the grid, and an
> imported PokerStars hand in the replayer.*

## Engine changes

- Positions for 7, 8 and 9 players dealt in (UTG+1, UTG+2 and LJ are added;
  `MAX_HAND_PLAYERS = 9`), for full-ring histories. Hands of 2 to 6 players,
  the order of action and every rule are unchanged.

## Objectives

- [x] Cards picked with the mouse in the equity calculator
- [x] Ranges: grid, notation and presets; hands and ranges against ranges
- [x] PokerStars and Winamax hand histories in the session browser and the replayer

## Tests

```text
1575 passed
```

[↑ Back to table of contents](#table-of-contents)

---

# V1.2 — Settings and Sound

**V1.2** adds a **settings window** reachable from every screen, **sound
effects**, the **bots' cards** on demand, and the **bankroll on the setup
screens**. No poker rule changed: the engine is untouched, and the golden
results and every Bot Arena result are unchanged.

## Features

### ⚙️ Settings

- The **⚙ button** at the top left of every screen (or **Ctrl+,**) opens the
  settings in a small window over the current screen; closing it returns to
  that screen. At a table you are playing, the game **waits** while the
  window is open (as with Pause: the action clock and the level clock stop)
  and goes on when it closes; a table you paused yourself stays paused.
- Every change applies at once and is **saved in the profile**, like the
  bankroll.

| Section | Setting |
| --- | --- |
| Player | **Your name** (1 to 12 characters), used by the Cash Game, the Tournament and the Spin & Go from your next game; the setup screens show it |
| Sound | **Sound effects** on or off, **volume** (a chip sound lets you hear it), a **sound when it is your turn** |
| Tables | **Bots' cards** (below), **table speed**, **auto next hand**, **amounts in big blinds**, **four-colour deck** (♦ blue, ♣ green, on every card), **bankroll-management hints** |

- **Restore defaults** resets every setting of the window except your name.
- Speed, Auto next hand and Show in BB stay on the tables as quick switches:
  they are the same settings, so the window and the tables always agree.

### 🃏 The bots' cards

| Choice | The bots' cards are face up |
| --- | --- |
| At showdown only (default) | at showdown, or once an all-in is called, as in a real game |
| At the end of every hand | once the hand is over, folded hands included (dimmed) |
| Always | during the whole hand, to study or tune the bots |

- **Only what you see changes.** The bots still decide from their own two
  cards and the public information (`DecisionContext`): a test plays hands
  with every card face up on the screen and checks that each bot was never
  given another player's card.
- With the last two choices, the hand history lists the cards nobody showed
  at the end of the hand ("Alex had K♠ Q♦ (folded)").
- The replayer keeps its own "Show all cards" switch.

### 🔊 Sound effects

| Moment | Sound |
| --- | --- |
| The hole cards are dealt | two cards sliding |
| Flop, turn, river | a card turned over |
| Check | two knocks on the table |
| Fold | cards pushed away |
| Call / bet or raise / all-in | chips, more of them for a raise, a pile for an all-in |
| The pot goes to the winner | chips swept across the table |
| Your turn | a soft chime (can be switched off) |
| Spin & Go draw | a tick for every value flashed, then a chime for the prize, a fanfare from × 10 up |

- The sounds are **made by the project** (`frontend/sound_synthesis.py`:
  filtered noise for the cards, short ringing tones for the chips, a damped
  low tone for the knocks, bell tones for the alerts): no recorded or
  downloaded asset. `python -m frontend.sound_synthesis` writes them again in
  `frontend/assets/sounds/` (fixed seed, same sounds every time).
- They play with Qt's `QSoundEffect` (several can overlap: a call while the
  flop is dealt). The tests never open an audio device: they check what a
  silent player was asked to play.
- Nothing plays while the rest of a tournament is played instantly (skip to
  the results).

### 💰 The bankroll on the setup screens

- The **Cash Game**, **Tournament** and **Spin & Go** setup screens show the
  bankroll at the top right, with the **Bankroll** button (and **Reload**
  when it is nearly empty), as the main menu does.
- **Back** from the Bankroll screen returns to the screen it was opened from
  (the setup screen, or the menu), with the balance up to date.

> 📸 *Screenshot placeholder: the settings window over a table, with the
> bots' cards face up and the four-colour deck.*

## New dependency

- **PySide6-Addons** (the same Qt version as PySide6-Essentials) for Qt's
  multimedia module; `uv sync` installs it.
- For a PyInstaller build, the sounds folder must be copied next to the
  code: `datas=[("frontend/assets/sounds", "frontend/assets/sounds")]` in
  the `.spec` file.

## Engine changes

- None.

## Objectives

- [x] The bankroll and its button on the Cash Game, Tournament and Spin & Go setup screens; Back returns to the screen it was opened from
- [x] The bots' cards: at showdown, at the end of the hand or always (display only, the bots see nothing more)
- [x] Sound effects: cards, chips, every action, your turn, the Spin & Go draw
- [x] A settings window from every screen, even at a table: your name, sound and volume, table options

## Tests

```text
1631 passed
```

[↑ Back to table of contents](#table-of-contents)

---

# V1.3 — Multi-tabling and Full Ring

**V1.3** plays **several games at once**, each in its own window, as in the
online rooms (multi-tabling). It seats up to **nine players** at the Cash
Game and Tournament tables, and gives the Cash Game the same **choice of
opponents** as the Tournament. In the engine only the table size changed (6
to 9 seats): the golden results and every Bot Arena result of 2 to 6 seats
are unchanged.

## Features

### 🪟 Multi-tabling

- **Cash Game**, **Tournament** and **Spin & Go** open their setup in a
  **new window**; the main menu stays as it is and becomes the lobby. Open
  as many games as you like, of any mode: two cash games, a tournament and a
  Spin & Go at the same time, for example.
- Each window plays its game from the setup to the table (and to the results
  for a tournament: Play again, or back to the setup). **Back** on the setup
  screen closes the window. Closing a table's window cashes a cash game out;
  a running tournament asks first (it is forfeited).
- **Your turn**, as on Winamax:
  - the window's title starts with **"Your turn"**, its table gets a **gold
    frame**, and its taskbar button flashes;
  - the table waiting for you **comes to the front**, unless you are
    deciding at another table; once you act, the **next table waiting** for
    you (the one waiting longest) comes forward;
  - the setting **"Bring the table where it is your turn to the front"**
    (Tables) turns this off; the highlights stay.
- **Your tables** on the main menu (shown once a table is open): one button
  per table, gold while it waits for you, brings it to the front. **Tile**
  arranges the tables side by side to fill the screen; **Cascade** stacks
  them, each a little lower.
- A table's window can be **made small**: four tables fit side by side on a
  full HD screen. The table, its seats and its cards **shrink** with the
  window, the hand history hides when the window is narrow, and the setup
  forms scroll.
- **Shared by every window:**
  - **The bankroll.** Each game has its own account (buy-in, rebuys,
    cash-out or prize), and every window shows the new balance at once.
  - **The settings.** There is one settings window, and every running table
    waits while it is open.
  - **The sounds.**
  - **The table switches.** Speed, Auto next hand and Show in BB changed at
    one table apply to all of them.
- **Quitting** closes every table. A running tournament asks first, and
  staying at it cancels the quit. If the application closes during several
  games, each one is settled at the next launch: cash games are cashed out,
  tournaments forfeited.

### 👥 Full-ring tables (9 seats)

- **Cash Game** and **Tournament**: **1 to 8 opponents**, from heads-up to
  6-max to full ring. The Spin & Go stays a three-player game.
- **Positions** from 7 players: UTG, UTG+1, UTG+2, LJ, HJ, CO, BTN, SB, BB.
  The engine already dealt them for hands imported from other sites.
- **Seat layout**: the seats are spaced evenly along the rim, so a wide
  table puts more seats on its long sides than at its ends. From 7 seats
  they are a little smaller, so nine seats never overlap, even in a small
  window.
- **Short stacks**: at a full ring, the early seats (UTG+1, UTG+2, LJ) shove
  the tightest range, UTG's.
- **Tournament payout** by default:

| Players | Payout |
| --- | --- |
| 2 to 3 | Winner takes all |
| 4 to 6 | 65 / 35 |
| 7 to 9 | 50 / 30 / 20 (new) |

- The **Bot Arena** (cash tables and tournaments) and the **equity
  calculator** also go up to 9 seats or hands.
- Three more bot names (Gus, Hana, Ivo): a bot never takes your name.

### 🤖 Cash Game opponents

- The Cash Game setup works like the Tournament's: the **number of
  opponents** (1 to 8) and **a play style for each bot**: Nit, TAG, LAG,
  Calling Station, Maniac, Basic or Random. Each style's description shows as
  a tooltip, or tick **Same style for every bot**.
- This replaces the old **Bot level** choice. Normal was the Basic bot and
  Easy the Random bot; both are still in the list.
- Default: three bots, TAG, LAG and Calling Station.

> 📸 *Screenshot placeholder: four tables tiled, one of them waiting for
> you (gold frame), with the lobby's "Your tables".*

## Engine changes

- `MAX_TABLE_SEATS`: 6 → 9. It replaces `MAX_HAND_PLAYERS`, which allowed 9
  players only for imported hands; there is now a single limit.

## Bankroll and profile

- The bankroll keeps a list of **open games** (`open_games`) instead of a
  single one. Profiles saved by an older version are read as before.
- New setting: `table_to_front` (default on).

## Objectives

- [x] Cash Game opponents chosen like the Tournament's: number of bots, a play style for each
- [x] Tables of up to 9 seats in the Cash Game and the Tournament (and the Bot Arena)
- [x] Multi-tabling: every Cash Game, Tournament and Spin & Go in its own window, several at once
- [x] Winamax-like mechanics: your turn highlighted, the waiting table brought to the front, the next one after you act, Tile and Cascade, the tables listed in the lobby

## Tests

```text
1667 passed
```

[↑ Back to table of contents](#table-of-contents)

---

# V1.4 — Hand History and Tiling

**V1.4** redraws the **hand history** beside the tables you play, so it
reads at a glance (as on Winamax), lets you **show or hide** it, and makes
**Tile** keep each table's shape. It also adds a **Tile** button on the
tables. No poker rule changed.

## Features

### 📜 The hand history

- **One block per hand**: its number and blinds, the blinds posted, **your
  cards**, then every street (**Pre-flop**, **Flop**, **Turn**, **River**)
  with **the board so far drawn as cards**, and the **showdown** with each
  player's cards and hand.
- **Two columns**: who acted, and what they did. Your name stands out.
- **Colours by kind**: folds and blinds are grey, checks and calls white,
  bets and raises orange, all-ins red. The result is green; eliminations and
  timeouts are orange.
- With the bots' cards shown at the end of the hand (V1.2), their hands are
  drawn in the showdown block, marked "folded".
- The latest action stays in view. Scroll up to read an earlier hand; the
  history stops following until you are back at the bottom. The last 40
  hands stay in the view; the session file keeps them all.
- Every history of the application uses it: the tables you play (Cash
  Game, Tournament, Spin & Go), the **hand replayer** and the **Bot Arena**
  viewer.
  - The **replayer** writes it step by step as you move through the hand:
    stepping forward adds the new lines, stepping back writes the hand
    again up to that step.
  - The **Bot Arena** viewer draws every bot's hole cards at the start of
    each hand (a spectator sees them all), then the streets and the
    showdown.

### 👁️ Show or hide it

- A **History** button at the right end of the table's top bar (gold while
  the history is shown) shows or hides it; the table takes the room.
- It is one setting for every table, remembered in the profile, and also in
  the settings window (Tables). Restore defaults shows it again.
- When the window is too narrow for the table **and** the history, the
  history steps aside and the button is greyed out. The table's controls
  need about 1 060 pixels with the history, so a table tiled at half a full
  HD screen shows it without the history.
- The top bar now spans the whole window, above the table and the history,
  so its buttons stay readable in a small window. The action buttons are a
  little narrower (120 pixels at least), to make room for the history.

### 🪟 Tiling

- **Tile** no longer stretches the windows to fill the screen. Every table
  keeps **a table's shape** (16:10) and is as large as the screen allows,
  never larger than a new table window (1 180 pixels wide):

| Tables (1080p screen) | Arrangement |
| --- | --- |
| 1 | 1 180 × 737, at the top, centred |
| 2 | side by side, 960 × 600 each |
| 3 or 4 | 2 × 2, 832 × 520 each, centred |
| More | a grid at the minimum size (820 × 480), overlapping to fit |

- The grid (columns and rows) is the one giving the largest tables. The
  tables start at the top of the screen and are centred across it.
- A **Tile** button on every table's top bar, and **Ctrl+T** in any window
  (the lobby too), tile every open table without going back to the lobby.

> 📸 *Screenshot placeholder: a table with the new hand history, and two
> tables tiled side by side.*

## Engine changes

- None.

## Objectives

- [x] A button to show or hide the hand history, remembered for every table
- [x] A hand history that reads like Winamax's: blocks per hand, cards drawn, actions in columns and colours
- [x] The same history in the hand replayer and the Bot Arena viewer
- [x] Tile keeps the tables' proportions instead of stretching them
- [x] Tile from the tables' windows (button and Ctrl+T)

## Tests

```text
1681 passed
```

[↑ Back to table of contents](#table-of-contents)

---

# V2.0 — AI, Strategies and Guide

**V2.0** adds two stronger bots, **Shark** and **Adaptive**, built on every
item of the V2.x list: Monte Carlo equity, pre-flop ranges by position,
opponents' ranges read from their actions, expected-value decisions, live
statistics of the opponents, the M ratio and a push/fold strategy solved by
**CFR**. A **Guide** window explains the application, each bot style and the
poker terms, so a newcomer finds their way without this file. No poker rule
changed, and the existing bots play exactly as before (the golden tests are
unchanged).

## Features

### 🦈 Shark: the strategy bot

- **Pre-flop, by charts** (`backend/bots/preflop_charts.py`). It opens a
  range that depends on **how many players are still to act**: about 10% of
  hands under the gun of a full ring, 17% under the gun of 6-max, 45% on the
  button, 76% for the small blind heads-up. Against a raise it reads the
  **width of the raiser's range**: it re-raises about a quarter of it and
  calls more of it in position; the big blind defends wider, and the small
  blind re-raises or folds (no flat call out of position). Facing a re-raise,
  QQ+ and AK go on, JJ–77, AQs–ATs, KQs and AQo call with deep stacks.
- **Opponents' ranges** (`opponent_model.py`). Every opponent starts with all
  the hands they could hold, then each action narrows it: a raise keeps an
  opening range, a re-raise the best 6%, a call a middle band (the best hands
  would have re-raised), a check by the big blind any hand. After the flop,
  each hand of the range is rated on the board of the time: a bet keeps the
  made hands and a few bluffs, a call drops most of the air, a check makes the
  strongest hands less likely.
- **Monte Carlo equity** (`monte_carlo.py`). 200 random deals per decision
  after the flop, from those ranges (never a card it can see) and the rest of
  the board, with the project's hand evaluator and an RNG of the bot's own.
  Each deal also records how strong each opponent's hand is now, which
  decides whether they would call a bet.
- **Expected value**. It compares, in chips from now on: fold (0), check
  (equity × pot), call (equity × (pot + call) − call), and bets or raises of
  half the pot, three quarters, the pot and all-in. For a bet, each opponent
  calls with the hands strong enough for the price they get (the share of the
  pot they pay, plus 5 points) and folds the others; a deal where everyone
  folds wins the pot, otherwise the bot wins its share of the bigger pot
  against the callers, minus its bet. The best value wins, the passive option
  on a tie. An all-in is only considered when the stack is at most 1.5 times
  the pot, or when it is the only raise left.
- **Tournaments: the M ratio**. M is the effective stack divided by the cost
  of a round of blinds and antes. At **M ≤ 7** the bot shoves or folds (the
  V1.0 push/fold ranges, for 1.5 × M big blinds: antes make the ranges
  wider); up to **M 15** it opens to 2.2 big blinds and re-raises all-in or
  folds. **Heads-up with 20 big blinds or less**, it plays the push/fold
  equilibrium solved by CFR (below).
- Like every bot, it only reads what a player may know: the public actions,
  the board and its own cards.

### 🧠 Adaptive: it learns its opponents

- **Every controller now sees each finished hand**: `PlayerController.observe_hand`
  receives its public actions (folds after the player's last decision
  included). `PokerGame`, the tournament and the Bot Arena table call it; the
  other bots ignore it.
- The Adaptive bot counts, per opponent, the **VPIP**, the **PFR**, the
  **aggression factor** after the flop and the **folds to a bet**. Until an
  opponent has played enough hands, the figures lean on those of a typical
  player (20 imaginary hands at VPIP 28%, PFR 18%, AF 2, 45% folds to a bet).
- It plays the Shark's game with those figures:
  - an opponent who raises more than usual has a **wider opening range**,
    re-raised and called wider; one who plays more hands has wider calls;
  - **aggressive players are expected to bluff more**: their bets keep more
    weak hands;
  - against players who **fold to bets** more than usual it bluffs more, and
    against **calling stations** it stops bluffing and bets thinner for value;
  - it **steals the blinds** more often when the players left are tight.
- The Shark uses the typical player for everyone and never learns: the two
  bots differ only by this.

### ♟️ CFR: heads-up push/fold solved

- **The game**: heads-up, no ante, an effective stack of S big blinds; the
  small blind shoves or folds, the big blind calls or folds. It is the end of
  every heads-up tournament (the last two players of a Spin & Go).
- **The method** (`backend/bots/push_fold_solver.py`): **CFR+**
  (counterfactual regret minimization). The two strategies play each other
  over and over; each hand adds to its *regret* what the other action would
  have won, and plays its actions in proportion to their positive regret. The
  average strategy converges to a **Nash equilibrium**; `exploitability`
  measures what a best response would still win.
- **The equities** of the 169 × 169 pairs of starting hands come from a Monte
  Carlo (400 random suits and boards per pair, seed 20261117); card removal
  is exact (each pair weighs the combinations that share no card).
- **The solution**: 600 iterations for every stack from 1 to 20 big blinds,
  each with an exploitability below 0.0001 big blind per hand, written as
  ranges (since V2.x in `push_fold_solutions.py`, with antes; generated by
  `python -m backend.bots.push_fold_solver`). It matches the published
  heads-up charts:

| Effective stack | Small blind shoves | Big blind calls |
| ---: | ---: | ---: |
| 5 BB | 72% | 62% |
| 10 BB | 58% | 38% |
| 15 BB | 45% | 28% |
| 20 BB | 40% | 22% |

### 📊 Measured in the Bot Arena

Duplicate heads-up matchups, 3,000 hands per pair (bb/100 of the row bot,
95% margin):

| | TAG | LAG | Calling Station | Maniac | Nit |
| --- | ---: | ---: | ---: | ---: | ---: |
| **Shark** | +34 ±25 | +9 ±49 | +466 ±88 | +265 ±112 | +49 ±13 |
| **Adaptive** | +42 ±31 | +41 ±52 | +570 ±93 | +362 ±121 | — |

- **Adaptive against Shark**: +2 ±54, even: they only differ against
  players who are not typical.
- **6-max**, every deal from every seat (12,000 hands): Adaptive +259 ±65
  bb/100, Shark +197 ±54, TAG +175, LAG +166, Maniac −368, Calling
  Station −428.
- **Tournaments** (120 six-player games): Shark +29% ROI, Adaptive +26%,
  LAG +9%, TAG −1%. **Spin & Go** (600 games against TAG and LAG): the Shark
  wins 36% of them and has the best ROI without the multiplier draw (+7%).
- **The limit**: at a full 9-seat table with a Random bot giving its chips
  away, the looser styles (LAG, TAG) win more than the Shark and the
  Adaptive, which keep to tight full-ring charts and do not open wider
  against very loose players yet.
- **Speed**: about 15 ms per hand for a table with strategy bots, against
  about 1 ms with heuristic bots only: the Bot Arena runs those tables
  slower.

### 📖 The Guide

- A **Guide** button on the main menu, beside Quit, opens one window for the
  whole application, with five pages:
  - **Welcome**: what the application is and how to start, in three steps,
    and where a newcomer to poker should begin;
  - **Game modes**: Cash Game, Tournament, Spin & Go, Bot Arena and Tools;
  - **At the table**: acting, the action clock, Show in BB, the hand
    history, several tables (Tile, Cascade, Ctrl+T), settings and bankroll;
  - **Bot styles**: a card per bot with how it plays, five meters (hands
    played, aggression, bluffs, calls down, strength), its VPIP, PFR and
    aggression factor measured in the Bot Arena, and **how to beat it**;
  - **Poker terms**: positions, actions, statistics (VPIP, PFR, AF, WTSD,
    bb/100, ROI) and strategy (range, equity, pot odds, EV, M ratio,
    push/fold, CFR).
- A **?** button next to the play styles of the Cash Game and Tournament
  setups, and on each Bot Arena seat, opens the Bot styles page (on that
  bot's card from the Bot Arena).
- The content lives in `frontend/guide.py`; a test checks that every bot has
  a card.

> 📸 *Screenshot placeholder: the Guide on the Bot styles page.*

## Engine changes

- None. In the application layer, `PlayerController.observe_hand` (does
  nothing by default) is called at the end of every hand.

## Objectives

- [x] Monte Carlo equity inside bot decisions
- [x] Range-based bot (pre-flop ranges by position)
- [x] Hand range modelling (narrowing opponents' ranges from their actions)
- [x] Expected value–based decisions
- [x] Adaptive / exploitative bot (opponents' live stats: VPIP, PFR, AF, folds to a bet)
- [x] Poker AI: heads-up push/fold solved by CFR+, evaluated in the Bot Arena
- [x] M ratio in short-stack decisions
- [x] A Guide: the application, the bot styles and the poker terms

## Tests

```text
1722 passed
```

[↑ Back to table of contents](#table-of-contents)

---

# V2.1 — Your Data, Replay at the Table

**V2.1** lets you clean up your data and replay a hand without leaving the
table, and keeps the hand histories you import. No poker rule changed.

## Features

### 🗑️ Delete all data

- A **Delete all data…** button in the settings (group *Your data*) deletes
  every saved session and imported hand history, resets the bankroll to
  **100,000 with an empty history**, and gives your name back its default.
  The other settings (sound, tables) are kept.
- A **confirmation** comes first, with **No** as the default answer, and
  lists what will be deleted.
- It is refused while tables are open ("Close your tables first"): their
  games are still being saved and paid for. The profile's backup file, which
  holds the previous profile, is deleted too.

### ▶️ Replay at the table

- A **Replay** button on every table (Cash Game, Tournament, Spin & Go),
  enabled once a hand is over, opens the **hand replayer in a window of its
  own** on the last hand; the table goes on meanwhile.
- The replayer reads the game's hands from memory, so it works even when
  nothing is saved; the hand buttons move to the earlier hands of the game.
  Closing the table closes its replayer.

### 📂 The session browser

- **Imported hand histories are kept**: a PokerStars or Winamax file opened
  in the browser is copied to the `imports` folder of the sessions, and is
  listed again the next time (and after a restart). A file imported twice
  is kept once; two different files of the same name never clash.
- **Delete session**, with a confirmation: the session file (or the imported
  copy) is deleted, and its hands leave the list, the replayer and **My
  stats**.
  - The session of a game still being played cannot be deleted, nor a file
    opened from outside the session folder (it is only shown there).
- Imported hands are not counted in My stats or by "replay the last hand":
  they were not played in this application.

> 📸 *Screenshot placeholder: the Replay button on a table and its
> replayer window; the settings with Delete all data.*

## Engine changes

- None. `SessionLibrary` (application layer) imports, lists and deletes
  files; `live_session_record` builds a replayable record of a game in
  memory; `ProfileStore.reset_data` resets the bankroll and the name.

## Objectives

- [x] Delete all data from the settings, after a confirmation
- [x] A Replay button at the table, replaying the last hand
- [x] Imported hand histories kept in the session browser
- [x] Delete a session; its hands leave the stats

## Tests

```text
1751 passed
```

[↑ Back to table of contents](#table-of-contents)

---

# V2.x — AI Improvements

The milestones left by V2.0, done after V2.1.

### 🎯 Isolating loose players

- The **Adaptive** bot now opens wider when a **loose player** (VPIP 45% or
  more) is still to act or has limped: it counts two players fewer behind,
  and a loose limper no longer narrows its range.
- A **re-raise by a player who raises a lot** (PFR 35% or more) is answered
  like an open raise, not with premium hands only, and a loose player's
  all-in is called wider (in proportion to how often they raise).
- At the 9-seat table where it lagged (every style, Random and Maniac
  included, 9,000 duplicate hands), the Adaptive went from **+175 to +394
  bb/100**, from fifth to first, ahead of the TAG (+315) and the LAG (+258).

### ⚡ Faster Monte Carlo decisions

- **100 deals first**, and the other 100 only when the two best options are
  within a tenth of the pot of each other: the rest would not change the
  choice.
- The ratings of an opponent's hands are computed **once per street** (they
  were rated again at every decision), the combinations of each starting
  hand are cached, the board is drawn from the cards left (not the whole
  deck), and on the river each hand is evaluated once.
- Ranges hold 100 hands after the flop (160 before).
- The same 6-max table plays **600 hands in 6.6 s instead of 9.4 s**, and the
  heads-up results did not move beyond the noise (Shark +32 bb/100 against
  the TAG, +488 against the Calling Station).

### ♟️ Push/fold with antes, and three-handed

- The heads-up solver takes **antes**: none, **classic** (a tenth of the big
  blind each, as the application's classic antes) and a **big-blind ante**
  (the big blind posts one big blind, the application's default from level
  4).
- A **three-handed** solver (`three_handed_solver.py`): the button shoves or
  folds, the small blind calls or shoves, the big blind calls one or two
  all-ins. Tabulating the equities of every trio of hands would take too
  long, so it uses **Monte Carlo CFR**: each of 1,000,000 iterations deals
  real cards and updates the six decisions on that deal. Two seeds agree
  within about two points of range.
- Every solution is in `push_fold_solutions.py` (generated in about 11
  minutes on 12 cores: `python -m backend.bots.push_fold_solver`): heads-up
  from 1 to 20 big blinds, three-handed at 2–8, 10, 12, 15 and 20 big blinds.
- The strategy bots play them in tournaments, with **20 big blinds or less**,
  for the antes of the hand; a raise counts as a shove, a limp as a fold.

Three-handed at 10 big blinds (share of hands):

| Antes | Button shoves | SB calls the button | SB shoves | BB calls the button | BB calls both | BB calls the SB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| None | 33% | 24% | 55% | 31% | 25% | 40% |
| Classic | 36% | 28% | 60% | 34% | 25% | 45% |
| Big-blind ante | 39% | 31% | 59% | 48% | 47% | 59% |

- With a big-blind ante the big blind has two big blinds in: it calls far
  wider (every hand at 5 big blinds heads-up), so the small blind does not
  always shove wider.
- **Spin & Go** (600 games against TAG and LAG): the Shark wins 37% of them,
  and its ROI without the multiplier draw went from +7% to **+11%**.

## Objectives

- [x] Strategy bots that open wider against very loose players (full ring)
- [x] Faster Monte Carlo decisions for long Bot Arena runs
- [x] Push/fold equilibria with antes, and for three players

[↑ Back to table of contents](#table-of-contents)

---

# V3.0 — Cash Game Extras

**V3.0** gives the cash game the buy-in rules of online rooms (a minimum and
a maximum buy-in, rebuys, top-ups, bots that rebuy) and the **straddle**.

## Features

### 💵 Buy-in, rebuy and top-up

- A seat is bought for **40 to 100 big blinds** (`cash_rules.py`). The
  starting stack of the Cash Game setup stays within those limits, and keeps
  its size in big blinds when the blinds change (1 000 at 5/10 becomes 2 000
  at 10/20).
- **Rebuy**: once busted, choose the amount between the minimum and the
  maximum (the maximum by default) before paying it from the bankroll.
- **Top up**: between two hands, **Top up +X** brings your stack back to the
  maximum buy-in, paid from the bankroll (a *Top-up* line in the ledger). It
  never goes above the maximum.
- **Auto top-up** (setup option): your stack goes back to the maximum before
  every hand, as long as the bankroll pays.
- **Bots rebuy and top up** (setup option, on by default): a busted bot buys
  the maximum again and a bot below the minimum tops up to the maximum, so
  the table stays full; the hand history shows it ("Bella rebuys 1000").
  Off, busted bots leave the table as before.

### 🎲 The straddle

- A **Straddle** option of the setup: every hand, the player under the gun
  posts a **blind raise of two big blinds** before the cards are dealt.
- It works as a third blind: the bet to call is two big blinds, the next
  raise is to at least four, the action starts **left of the straddler**, and
  the straddler acts **last before the flop**, with the option to check or
  raise. After the flop the order is unchanged.
- With three players the button straddles; heads-up there is no straddle,
  and a player who could only straddle all-in does not.
- Straddled hands are saved, replayed and counted like the others; the
  straddle is a forced bet, not a voluntary one (no VPIP), and the history
  shows "Straddles 20".

> 📸 *Screenshot placeholder: the setup with the table options, and the Top
> up button between two hands.*

## Engine changes

- `GameConfig.straddle` (off by default): the straddle is posted at the start
  of the hand (`post_straddle` action) and moves the first player to act
  pre-flop. Without it every hand plays exactly as before (golden tests
  unchanged).
- `GameSession.add_chips` (a top-up) and `rebuy_player(player, amount)`: chips
  are only added between hands.

## Objectives

- [x] Full rebuy / top-up rules (human and bots, min/max buy-in)
- [x] Straddle

## Tests

```text
1773 passed
```

[↑ Back to table of contents](#table-of-contents)

---

# V3.1 — Multi-table Tournaments

**V3.1** turns the Tournament mode into multi-table tournaments, like the
ones of online rooms: up to **500 players**, tables that break and balance,
a final table, a **lobby** that follows the whole tournament, and a window
to **manage the bots** (or draw a whole field at random, by difficulty).
Tournaments stay offline: no late registration.

## Features

### 🏆 Several tables

- **1 to 499 bots.** With more players than the final table seats, the
  tournament starts on several tables: the players are dealt round-robin to
  as few tables as needed (44 players at 6 per table: 8 tables).
- **Table size and final table** are chosen in the setup (3 to 9 seats; the
  final table seats at least as many). A hint tells how the players will be
  seated: "44 players: 8 tables of up to 6, then a final table of 7."
- **You play table 1**, step by step as before. Every other table plays one
  hand for each of yours, at once when your hand ends: the blind levels
  follow the rounds, and players busted in the same round on different
  tables are ranked together by their starting stack (as in hand-for-hand
  play).
- **Breaking and balancing**, between two hands: the players out leave their
  table, tables break from the highest number down (their players fill the
  emptiest tables), and the tables stay within one player of each other. The
  player moved to balance is the one due to post the next big blind. Your
  table is never broken and you are never moved: it becomes the **final
  table**, announced at the table ("FINAL TABLE — 7 players left").
- At your table, the history tells who **joins** and who **moves** to another
  table; the eliminations logged are those of your table, and every player
  out in the money.
- **Payouts** of a large field: about 15% of the entrants are paid, in
  proportion to 1, 1/2, 1/3... (the winner takes about 26% with 20 places
  paid; the last paid place still wins more than its buy-in). Payout shares
  can now be finer than a whole percent (`PayoutStructure.scale`).

### 📋 The lobby

- A window beside the table, opened when a multi-table tournament starts and
  from the table's **Lobby** button: the prize pool, the players left, the
  average stack, your place, the tables left, the hands (or time) played,
  and the blind level with the next one.
- **Payouts** and **Levels** tabs; **Players**: everyone still in, sorted by
  stack (chips and big blinds) with their table, then the players out by
  place with their prize, and a **search**; **Tables**: each table's number
  of players and biggest and smallest stacks, and, for the table selected,
  its players and the button.
- It follows the tournament between hands while the table goes on.

### 🤖 Managing the bots

- The setup shows how many bots play and a summary of their styles
  ("43 bots: TAG ×10 · LAG ×7 · ..."). More bots get a style at random;
  fewer drop the last ones.
- **Random bots**: *Easy* (no Shark or Adaptive), *Normal* (every style, a
  few strong bots) or *Hard* (mostly Sharks and Adaptives), and **Draw at
  random** restyles the whole field.
- **Manage bots…** opens the list of every bot: rename a bot or change its
  style (double-click), add bots of a style, restyle or remove a selection,
  or draw a new field of any size and difficulty. Names must be distinct and
  different from yours.

### 🚪 Once you are out

- **Skip to results** plays the rest in short steps ("Finishing the
  tournament: 37 players left…"): the window stays responsive, even for a
  field of strong bots, whose rest can take tens of seconds to play.
- **Back to menu** keeps your place and prize without playing the rest, once
  nothing can change them (no rebuy can still add to the prize pool); the
  standings so far are saved with the session.

> 📸 *Screenshot placeholder: the setup with 43 bots, the bot manager, and the
> lobby beside table 1.*

## Engine and application changes

- `GameSession.reseat(players, dealer_index)`: a table seats a new list of
  players, between hands only; the finished hands keep the table they were
  played at (saves and replays unchanged).
- `Tournament` plays one table or several (`TournamentConfig.table_size`,
  `final_table_size`, `Tournament(featured=...)`); with one table it plays
  exactly as before (same results for the same seed).
- `TournamentSettings.bot_names`, `table_size`, `final_table_size`;
  `bot_names()` names any number of bots; `random_styles()` draws a field
  for a `Difficulty`.

## Objectives

- [x] Multi-table tournaments: table balancing, breaking, final table
- [x] Table size and final table size
- [x] Tournament lobby: info, players by stack, tables, payouts, levels
- [x] Bot manager: add and configure bots, random fields by difficulty

## Tests

```text
1803 passed
```

[↑ Back to table of contents](#table-of-contents)

---

# V3.1.1 — Limit Hold'em, Live Tables

**V3.1.1** fixes the sound of the packaged application, adds **Pot Limit**,
**Fixed Limit** and a **betting cap** to every mode, makes the other tables
of a multi-table tournament play **live**, and lets you **watch** them.

## Fixes

- **No sound in a PyInstaller build**: the sound effects are WAV files read
  from `frontend/assets/sounds`, and PyInstaller does not copy data files on
  its own. Build with the folder added:

  ```bash
  uv run pyinstaller --noconfirm --clean --windowed --onedir --name PokerApp \
      --paths . --add-data "frontend/assets/sounds:frontend/assets/sounds" \
      frontend/main.py
  ```

  The same `--add-data` works with `--onefile`. Checked on a frozen build:
  the 12 sounds are found and load. A build made without them now says so in
  the **Settings** window (Sound) instead of staying silent.
- **Levels by time** are now the default of the Tournament and Spin & Go
  setups (levels by hands remain available).

## Features

### 🃏 No Limit, Pot Limit, Fixed Limit

- A **Game** choice on the Cash Game, Tournament, Spin & Go and Bot Arena
  setups, and `--betting nl|pl|fl` on the simulation command line.
- **Pot Limit**: the largest raise is the call plus the pot after the call
  (with blinds of 5/10, the first raise goes to 35). An all-in is only
  possible when the stack fits within the pot.
- **Fixed Limit**: every bet and raise is one size, the big blind pre-flop
  and on the flop (the small bet), twice the big blind on the turn and the
  river (the big bet), with **four bets** per round (a bet and three raises).
  An all-in of **half a bet or more** is a full raise and reopens the
  betting; a smaller one is not, and the next player may only complete the
  bet. A straddle counts as the first raise (the next raise is to 3 BB).
- **Betting cap** (`Cap` box, `--cap N`): the most bets and raises in one
  round in any game, the big blind being the pre-flop bet; once reached,
  players may only call or fold. A short all-in does not count. As in online
  rooms, the cap also applies heads-up.
- At the table, the top line shows the game ("HAND #12 · FL · BLINDS
  10/20"); in Fixed Limit the size buttons and the slider are off and the
  button reads "Raise to 20". The window title and the menu say Texas
  Hold'em.
- The bots play every game: they only choose among the legal actions, and a
  shove becomes the largest raise allowed when the limit forbids an all-in.
  Their strategy is still tuned for No Limit.
- Saved hands remember their game, so the replayer deals them again in the
  same structure; hand histories imported from other sites stay No Limit
  only.

### ⏱ Live tables

- The other tables of a multi-table tournament no longer wait for your hand:
  they play **at their own pace**, at your table speed with some variety, a
  hand in progress at every table.
- A player out is ranked as soon as their table's hand ends; a player moved
  to another table sits down at its next hand; tables break and balance
  between their own hands.
- **Hand-for-hand** one player away from the money (the bubble) and one
  player away from the final table: every table plays one hand, together,
  the players out in that round are ranked together, and your table waits
  for the others ("Hand-for-hand: waiting for the other tables to finish
  their hand…"). The status line shows HAND-FOR-HAND.
- Before the final table, your table waits for the last tables to finish
  their hand, then everyone sits down at the final table.
- **Pause** freezes every table; once you are out, the tables wait for your
  choice: watch, skip to the results, or leave.

### 👀 Watching another table

- In the lobby's **Tables** tab, **Watch table** (or a double-click) opens a
  table in a window of its own, beside yours: the hand as it is played, with
  its history. The cards stay as at your table ("Bots' cards" setting).
- The window says when the table breaks up; it closes with your table.

> 📸 *Screenshot placeholder: a Fixed Limit table, and a watched table beside
> the lobby.*

## Engine and application changes

- `BettingStructure` (`NO_LIMIT`, `POT_LIMIT`, `FIXED_LIMIT`) and
  `BettingRules(structure, cap)`; `GameConfig.betting`. The hand counts its
  full bets and raises (`bets_this_street`) and the last full bet
  (`full_bet`); `get_maximum_raise_to`, `get_fixed_limit_bet`,
  `counts_as_full_raise`. No Limit plays exactly as before (same golden
  fingerprints).
- The settings of every mode, `TournamentConfig`, `SpinConfig`,
  `SimulationConfig` and `TournamentRunConfig` take `betting`; exports and
  saved hands only record it when it is not plain No Limit, so No Limit
  files are unchanged.
- `Tournament(live=True)` (multi-table tournaments of the application):
  `step_table`, `ready_to_deal`, `hand_for_hand`, `final_table_forming`,
  `stop_live`. Simulations and tests keep the rounds.

## Objectives

- [x] Sound in the PyInstaller build
- [x] Levels by time by default
- [x] Configurable betting cap / Limit Hold'em (Pot Limit, Fixed Limit, cap)
- [x] Live tables, hand-for-hand at the bubble and before the final table
- [x] Watch the other tables of a tournament

## Tests

```text
1864 passed
```

[↑ Back to table of contents](#table-of-contents)

---

# V3.2 — Quick Spin & Go, Bot Styles

**V3.2** starts a Spin & Go in one click, can show the bots' play styles at
the table, and gives the packaged application a data folder of its own.

## Features

### ♥ Spin & Go in one click

- The Spin & Go window now opens on a **buy-in** grid: 1, 2, 5, 10, 20, 25,
  50, 100, 500, 1,000, 2,000, 2,500, 5,000, 10,000, 25,000, 50,000 and
  100,000. A click pays the buy-in and starts the game: No Limit, no cap,
  levels by time, the fair multipliers and the Standard action clock.
- **Opponents**: *Easy* (the default), *Normal* or *Hard*. The two bots are
  drawn at random for the difficulty, as for a tournament field (*Easy*
  never draws a Shark or an Adaptive).
- A buy-in the bankroll cannot pay is disabled; a large one warns in its
  tooltip (bankroll hints).
- **Play again** keeps the buy-in and draws two new bots.
- **Custom Spin & Go…** opens the setup of earlier versions (bots, buy-in,
  game, multipliers, clock); **Back** returns to the buy-ins.

### 🎭 The bots' play styles

- **Styles**, a box in the top bar of every table (and in the Settings
  window, Tables), writes each bot's style under its name: TAG, Calling
  Station, Shark... It is **off by default**, so you can try to spot the
  styles first, then check. The choice is remembered and applies to every
  table, and to the tables you watch.

### 💾 A data folder for the built application

What is saved, and where:

| Data | Run from the sources | Built application (PyInstaller) |
| --- | --- | --- |
| Profile: name, settings, bankroll and its history | `%APPDATA%\Poker\profile.json` | `%APPDATA%\PokerApp\profile.json` |
| Saved sessions (the hands of every game) | `backend/data/sessions/` | `%APPDATA%\PokerApp\sessions\` |
| Imported hand histories | `backend/data/sessions/imports/` | `%APPDATA%\PokerApp\sessions\imports\` |

(macOS: `~/Library/Application Support/PokerApp`; Linux:
`~/.local/share/PokerApp`.) The Bot Arena exports go where you choose, and
the simulation command line writes to `backend/data/simulations/`.

- Before V3.2, a build shared the profile of the development copy (same
  bankroll, same name), and kept its sessions inside its own folder; a
  `--onefile` build even lost them at exit, since it unpacks to a temporary
  folder.
- A build now uses **its own folder**, so it starts fresh for a new user: a
  100,000 bankroll, the name Hero, the default settings and no sessions. The
  development copy keeps its data where they were.
- **Delete all data…** (Settings) clears the folder of the copy in use.

> 📸 *Screenshot placeholder: the Spin & Go buy-ins, and a table showing the
> styles.*

## Application changes

- `PlayerController.style`: the bot type key a bot was created with (None
  for a human), set by `BotType.create`.
- `QUICK_SPIN_BUY_INS`, `QUICK_SPIN_CLOCK`, `DEFAULT_QUICK_SPIN_DIFFICULTY`
  and `quick_spin_settings(buy_in, difficulty, player_name, rng)` in
  `backend/application/setup.py`.
- `UserSettings.show_bot_styles` (false by default); older profiles load
  unchanged.
- `frontend/main.py`: `is_built()`, `data_folder()`, `session_folder()`; the
  application is named `PokerApp` when built, `Poker` from the sources.
- No change to the engine.

## Objectives

- [x] Spin & Go started in one click, 17 buy-ins, Easy / Normal / Hard
- [x] Custom Spin & Go kept
- [x] The bots' play styles at the table, on demand
- [x] A data folder of its own for the built application

## Tests

```text
1906 passed
```

[↑ Back to table of contents](#table-of-contents)

---

# V3.3 — Playground, Bot Style Tips

**V3.3** gathers every table in one window, the **playground**, and explains
each bot's play style at the table.

## Features

### 🎪 The playground

- Every **Cash Game**, **Tournament** and **Spin & Go** now opens inside the
  **playground**, one window for all your tables, as in the online rooms. A
  mode opens its setup screen (or the Spin & Go buy-ins) in a frame of its
  own there, then its table, its results and its bankroll screen, as before.
- A table **moves** by its title bar and **resizes** by its bottom right
  corner, always **inside the playground**: it stops at its edges, and never
  gets smaller than a table's minimum size. If the playground is made
  smaller, the tables are pulled back in.
- **Double-clicking** the title bar (or its ▢ button) fills the playground
  with the table, and back. **✕** closes the table (a running tournament
  still asks first).
- **Clicking a table** brings it to the front. The table in front has a
  lighter frame; the table waiting for your decision has a **yellow** frame
  and title bar, and still comes to the front on its own (setting *Bring the
  table where it is your turn to the front*).
- **Tile** (Ctrl+T) and **Cascade**, from the main menu or a table, arrange
  the tables inside the playground; the table you were playing stays in
  front.
- The playground opens over the screen the first time, then keeps the size
  and place you give it. It hides once its last table is closed, and closing
  it closes its tables. The lobby, the tournament lobby, the replayer and the
  watched tables keep windows of their own.

### 🧩 Comfortable multi-tabling

- **Tile** sizes each table for the number of tables and the playground: as
  large as its share allows, but always in a **table's shape**, never
  stretched. Two tables on a full HD screen sit side by side at 960 × 859;
  three to six share the screen without overlapping; one table takes the
  screen's height, with its hand history beside it.
- The table itself (felt and seats) always **keeps its proportions**: in a
  frame too wide or too tall, it stays centred instead of being stretched or
  squashed.
- A small table is **compact**: thinner margins, smaller buttons, and its
  secondary controls (Speed, Auto next hand, Show in BB, Styles, Tile,
  Replay) move to a **⋯** menu, so the table keeps the room. Tables can now
  be as small as 630 × 440.
- With **several tables open**, each table's **hand history is hidden** by
  default. The **History** button shows it **over the table's right side**,
  between the top bar and the buttons, instead of pushing the table aside; it
  is for that table only and does not change the setting. Back to one table,
  the history shows beside it again, as the setting says.

### ⓘ What a play style means

- With **Styles** ticked, each bot's style at the table now has an **ⓘ**
  beside it. Pointing at it (or clicking it) explains the style in a few
  lines: its nickname, how it plays, and **how to beat it** (from the Guide's
  *Bot styles* page).
- The tables you watch in a tournament show it too.

> 📸 *Screenshot placeholder: the playground with two tables, and the ⓘ
> explanation of a style.*

## Application changes

- `frontend/ui/playground.py`: `PlaygroundWindow` (the window, the table in
  front, one Ctrl+T shortcut), `PlaygroundArea`, `TableFrame` (title bar,
  maximize, corner grip) and `clamp_rect(rect, area, minimum)`, which keeps a
  frame inside the playground.
- `MainWindow.playground`; `open_game_window`, `bring_to_front`,
  `tile_tables` and `cascade_tables` work in the playground;
  `close_all_tables()` is shared by quitting and by closing the playground.
- A `GameWindow` is no longer a top-level window but a part of its frame. Its
  Ctrl+, shortcut works on its own table (shared shortcuts would clash), and
  the per-table Ctrl+T moved to the playground.
- `tile_rects(count, area, chrome)` sizes each frame from its table's shape
  (`TABLE_SHAPE`) plus the frame's controls (`TABLE_CHROME`, usual or
  compact); `is_compact_frame(size)`.
- `stage_rect(width, height)` (`frontend/components/table_widget.py`): where
  the table is drawn, its shape kept between `MIN_ASPECT` and `MAX_ASPECT`.
- `GameScreen.set_compact()` (below `COMPACT_WIDTH` × `COMPACT_HEIGHT`) and
  its ⋯ menu; `GameScreen.set_history_overlay()`, switched by
  `MainWindow._show_histories()` as tables open and close.
  `MIN_WINDOW_SIZE` is now 630 × 440.
- `SeatState.style_tip`, `bot_style_tip(label)` (`frontend/ui/game_screen.py`)
  and the seat's `InfoBadge`.
- No change to the engine, the bots or the saved data.

## Objectives

- [x] One playground window for every table, the setup screens included
- [x] Tables moved and resized only within the playground
- [x] Bring to front, maximize, tile and cascade inside the playground
- [x] Tiled tables sized for their number, in a table's shape, never stretched
- [x] Compact tables, and the hand history over its table when multi-tabling
- [x] An ⓘ explaining each bot's play style at the table

## Tests

```text
1939 passed
```

[↑ Back to table of contents](#table-of-contents)

---

# V3.4.1 — Trainer and Range Library

**V3.4.1** is the first of the learning updates: a **Trainer** to practise
the pre-flop decisions, a **Range Library** of 511 charts, and a progress
screen. The equity calculator can take its ranges from the library.

## Features

### ✎ The Trainer menu

- A new **Trainer** button on the main menu, between Spin & Go and Tools,
  opens its own menu: **Training**, **Range Library** and **My Progress**.

### ? Training: the quiz

- **Before starting**, choose what to practise, or start from a preset
  (*Cash 100 bb*, *Tournament push/fold*, *Spin & Go*, *Everything*):
  - the **formats**: cash game, tournament (MTT), Spin & Go;
  - the **spots**: open (first in), facing an open, facing a 3-bet, push or
    fold, facing an all-in, re-shove over an open;
  - **your seats** (UTG to BB) and a **range of stacks** (2 to 100 bb);
  - the **number of questions** (10 to 50, or endless), the **difficulty**
    (*Easy*: any hand; *Normal*: half close decisions; *Hard*: only hands on
    the edge of a range), a **clock** (30, 15 or 8 s) and whether to ask the
    **size** of every raise.
  The screen counts the charts that match, and Start needs at least one.
- **Each question** deals you a hand at a table showing the action so far
  (blinds, ante, the open or the all-in you face, the players who folded),
  with the spot in a sentence: *"The UTG opens to 2.2 bb; you are in the BB
  with 40 bb."* Answer with the buttons or the keys **F** fold, **C** call,
  **L** limp, **R** raise / 3-bet / 4-bet, **A** all-in. A raise then asks its
  **size** among four (keys **1**–**4**).
- **The answer** says right, wrong or *mixed* (an edge hand solvers play both
  ways: both answers count), and explains it:
  - the whole **chart** with your hand framed, and its frequencies;
  - the **price** of a call: the equity it needs;
  - facing an all-in, your hand's **equity against the shoving range**
    (Monte Carlo);
  - the right **size** and why (3× in position, 4× out of position…).
  **Open in the library** shows the chart there. **Enter** goes on.
- The **results** give the score, the best streak, the score by spot and
  every hand missed; *Train again* or *Change the settings*.
- The questions come as often from every kind of spot (there are many more
  all-in charts than opening ones), with a hand dealt as often as it would be
  at the table, and not the same hand twice in a row for a chart.

### ▦ The Range Library

- Every chart, chosen by **format**, **table** (Spin & Go: three-handed or
  heads-up), **stack** and **spot**, then the seat in a list. The grid shows
  each hand's action in colour (fold, call, limp, raise, all-in); a mixed hand
  is split in two, and the hands a seat cannot hold in that spot are dimmed.
- **Clicking a hand** says how it is played. The chart is also written **in
  notation** (`Raise: 44+, A2s+, K9s+…`), with its frequencies and where it
  comes from.

| Format | Table | Stacks | Spots |
|---|---|---|---|
| Cash game | 6-max | 100 bb | open, facing an open (15 seat pairs), facing a 3-bet |
| Tournament | 8-max, ante 1 bb | 40, 25 bb | open, BB defence (40 bb) |
| Tournament | 8-max, ante 1 bb | 3 to 15 bb | push or fold, facing an all-in |
| Tournament | 8-max, ante 1 bb | 12, 15, 20 bb | re-shove over an open |
| Spin & Go | 3-handed | 25 bb | button open, big blind defence |
| Spin & Go | 3-handed, heads-up | 2 to 15 bb | push or fold, facing an all-in |

### ↗ My Progress

- Your answers are kept in your profile: the **score of each quiz** on a
  graph, and your accuracy **by spot**, **by seat**, **by stack** and **by
  format**, the **weakest spots** (at least 5 answers) and the **hands most
  missed**. **Reset my progress** forgets them, after a confirmation.

### 🧮 Equity calculator

- On the range page of a player, **Range library…** opens the library: pick a
  chart, tick the actions to take (for example only the 3-bets) and whether
  to include the mixed hands, and **Use this range**.

## Where the charts come from

- **Deep stacks** (cash game 100 bb; tournaments 40 and 25 bb; the Spin &
  Go 25 bb button open and defence): written for this project from published
  solver charts and simplified (*"edge hands are mixed"*), then checked
  against their usual frequencies. A cash game UTG open is about 19% of
  hands, the CO 26%, the button 45%; the vs 3-bet charts only hold hands
  their seat opens.
- **Short stacks** (tournaments 3 to 20 bb): **solved by this application**
  (`backend/training/range_solver.py`). The game: one player goes all-in
  (first in, or over a 2 bb open), each player behind calls or folds; the
  first caller plays the hand, the others fold. Its equilibrium is found by
  **CFR+** (1,500 iterations, every spot below 0.0001 bb from an equilibrium)
  on an equity table of every pair of hands (Monte Carlo, exact card removal
  between two players). 10 bb pushes: UTG 17%, CO 33%, button 43%, small
  blind 71%, in line with the published Nash charts.
- **Spin & Go** push/fold: the solutions the Spin & Go bots already play
  (V2.0 and V2.x solvers), three-handed and heads-up, without ante.
- **Not covered yet**: play after the flop, ICM (prize pressure near the
  money and at final tables: short-stack charts are chip-EV, call tighter
  there), limping strategies, the small blind at 25 bb in tournaments.

## Application changes

- `backend/training/` (new):
  - `charts.py`: `Chart` and its spots, actions, posted chips, pot and price;
    `chart_from_notation`;
  - `chart_data.py`: the deep-stack charts;
  - `range_solver.py` and `solved_ranges.py` (generated by
    `python -m backend.training.range_solver`);
  - `library.py`: `RangeLibrary` and `range_library()`;
  - `quiz.py`: `QuizSettings`, `QuestionPicker`, `grade`, `explain`, `Quiz`;
  - `progress.py`: `TrainingProgress`, with its tallies.
- `UserProfile.training`: the answers, quizzes and last settings, saved in the
  profile file (older profiles load with an empty progress). *Delete all
  data* clears it too.
- `frontend/ui/`: `trainer_setup_screen.py`, `trainer_quiz_screen.py`,
  `range_library_screen.py` (the library, and `RangePickerDialog` for the
  equity calculator), `trainer_stats_screen.py`;
  `frontend/components/chart_grid.py` (`ChartGrid`, `ChartLegend`).
- `frontend/modes.py`: the Trainer mode and `TRAINER_MODES`; `ToolsScreen`
  takes a title, a subtitle and a number of columns, to serve as the
  Trainer's menu. `LineChart.y_ceiling` and `show_points`.
- The Guide: the Trainer in *Game modes*, and a *Trainer* page.

## Objectives

- [x] A Trainer menu between Spin & Go and Tools
- [x] Quiz settings: formats, spots, seats, stacks, length, difficulty,
      clock, sizing, presets
- [x] Quiz: fold, call, raise, all-in, and the size of a raise, checked
      against the charts, with an explanation
- [x] A range library by format, seat and stack depth
- [x] The library in the equity calculator
- [x] A progress screen
- [ ] Post-flop spots, ICM, more stacks and formats (next learning updates)

## Tests

```text
1991 passed
```

[↑ Back to table of contents](#table-of-contents)

---

# V3.4.2 — Equity Calculator, Equity & Math Guide

**V3.4.2** continues the learning updates: the **equity calculator** takes
mixed strategies into account and explains its numbers, and the **Guide**
gains an *Equity & math* section and a poker glossary in three pages.

## Features

### % Equity calculator

- **Weighted ranges (mixed strategies).** At equilibrium, hands on the edge
  of a range are played two ways, each part of the time. A hand can now be in
  a range at a **weight**: painted at 100, 75, 50 or 25% (*Paint at…*), its
  cell filled in proportion, or written as solvers write it, `AQs:0.5`,
  `A5s-A2s:50%`. A hand at 0.5 is dealt half as often as a full one: the
  calculator draws each combination in proportion to its weight (exact
  counts weigh every deal). The range line reads *"46.5 of 64 combos"*.
- **The Range library brings mixed hands in at half weight**: taking only the
  3-bets of a chart counts its hands that 3-bet or call at 0.5. *Edge hands:
  at half weight / in full / left out*.
- **Equity by hand.** After a calculation, the range grid becomes a **heat
  map**: each hand coloured by its equity against the others (red loses,
  green wins), its equity under its name, and the **range's equity** above
  the grid. Hovering a hand gives its combos, weight, equity and how often it
  was dealt.
- **The math** tab shows how the numbers were found:
  - the method: an **exact count** (*"C(45, 2) = 990 boards"*, the sets of
    hands that fit together) or a **Monte Carlo estimate**, with its margin
    (1.96 × √(variance ÷ deals)) and the number of deals it would take to
    count everything;
  - each player's equity as **won + share of split pots**;
  - **card removal**: each range's combos, those left once the cards seen
    are removed, and their weighted count;
  - with every hand face up on the flop or the turn, the **outs** of each
    hand behind (listed), the **rule of 2 and 4** (with its correction past 8
    outs) next to the **exact chance** to hit, and why it differs from the
    equity.
- **Pot odds** tab: the pot and the bet to call (or a bet of ⅓, ½, ⅔ pot,
  pot, 2× pot in one click) give the **odds**, the **equity needed**, the
  **EV of the call** for the chosen player (green or red), the **implied
  odds** a short call needs, and the bettor's side: **alpha** (how often a
  bluff must work) and the **minimum defence frequency**.
- **Smoother**: **live results** (the calculation starts again by itself a
  moment after each change, unless turned off), **Ctrl+Enter** or **F5** to
  calculate, an equity bar per player, an incomplete input waits quietly
  instead of showing an error.
- It stays light: the counting still runs in ~40 ms steps on a timer, the
  outs are counted once per calculation, the hand tallies cost one dictionary
  update per range per deal.

### ? The Guide

- The list of sections is now a **tree**: a section can hold pages.
- **Equity & math** (new), eight pages: *What equity is*, *Pre-flop
  match-ups*, *Outs and the rule of 2 and 4*, *Pot odds and implied odds*,
  *Expected value and fold equity*, *Combinations and blockers*,
  *Estimating at the table*, *How the calculator works*. Tables of draws,
  bet sizes and match-ups, worked examples.
- **Poker terms**, now three pages of **term cards** (87 terms, up from about
  twenty), each with its meaning and often an example:
  - **Basics**: positions, actions, cards and the board, the table and the
    chips;
  - **Statistics**: before the flop, after the flop, results (VPIP, PFR,
    3-bet, AF, AFq, WTSD, W$SD, WWSF, bb/100, ROI, variance, all-in EV…);
  - **Strategy**: ranges and equity, betting, theory (EV, GTO, alpha, MDF,
    SPR…), tournaments (M ratio, push/fold, ICM, bubble).
- A parent page lists its pages as links.

## Where the numbers come from

- Hit chances are **exact counts**: 1 − C(misses, k) ÷ C(unseen, k).
- Pot odds, alpha and MDF follow from their formulas (call ÷ final pot,
  bet ÷ (pot + bet), pot ÷ (pot + bet)).
- Pre-flop match-ups were **measured with the calculator** (exact count for
  A♠A♥ vs K♣K♦: 81.3%; 400,000 random deals, ±0.15%, for the others) and
  agree with the published tables of PokerStove-style calculators.
- Definitions follow the usual meaning on poker training sites and in
  tracking software (PokerTracker, Hold'em Manager); benchmarks such as *"a
  solid 6-max regular plays 20 to 27% of hands"* are orders of magnitude,
  not rules. The M-ratio zones are Harrington's.

## Application changes

- `HandRange.partial`, `from_weights`, `weights`, `weight`, `is_weighted`,
  `weighted_combos`, `weighted_count`; `share` counts the weights;
  `parse_weighted_range`, `weighted_notation`, `format_weight`. A range
  without weights is unchanged.
- `EquityCalculator`: weighted draws and exact counts; `hand_breakdown`
  (`HandEquity`), `range_info` (`RangeInfo`), `boards_per_deal`,
  `unseen_cards`, `to_come`; `breakdown_equity`.
- `backend/application/equity_math.py` (new): `count_outs` (`Outs`),
  `hit_chance`, `CallMath`.
- `RangeGrid`: painting weight, heat map, tooltips.
- `RangePickerDialog.mixed_combo` replaces the mixed-hands check box.
- The Guide: `frontend/guide_model.py` (`Section.children`, `groups`,
  `Term`, `TermGroup`, `table`), `guide_math.py`, `guide_terms.py`; the
  window's navigation is a `QTreeWidget`, with `TermCard`s and links.

## Objectives

- [x] Mixed decisions in the equity calculator: weighted ranges
- [x] Show the math behind a result
- [x] Pot odds, EV, implied odds, alpha and MDF next to the equity
- [x] Equity of each hand of a range
- [x] Live results and shortcuts, without slowing the application
- [x] An *Equity & math* section in the Guide
- [x] Poker terms in three pages (basics, statistics, strategy), as a tree
- [ ] Post-flop spots in the Trainer, ICM (next learning updates)

## Tests

```text
2033 passed
```

[↑ Back to table of contents](#table-of-contents)

---

# V3.4.3 — Replayer Stats Mode, Session Statistics

**V3.4.3** turns the replayer and the session browser into study tools: the
replayer shows each player's **equity** at every step, and the session
browser adds up the **statistics** of any selection of sessions.

## Features

### ▶ Hand replayer (the Tools screen and the replayer beside a table)

- **Stats mode** (*Stats* check box, or **S**; remembered):
  - each player's **equity** (chance of winning the pot with the cards they
    really held) on the table under their stack, at every step;
  - a **statistics panel** under the history: an equity bar per player
    still in the hand, with their made hand (*"Alex · pair"*), and how it
    was counted (*"Exact: every one of the 990 possible boards"*, or an
    estimate with its margin);
  - **the math of each decision**: facing a bet, *"200 to call for a pot of
    650 after the call: needs 30.8%, has 41% → a call wins 67 on
    average"*, and the decision just played judged against it (*"Alex
    folded with 31%, needing 25%: calling was worth +12 on average"*);
  - **equity by street**: each player's equity when the flop, turn and
    river came (— once folded).
- A hand nobody saw (imported histories) counts as a random hand.
- **Timeline slider** to drag to any step, and a **list of the session's
  hands** (*"#12  A♠ K♦  +120"*) to jump to any hand.
- Smooth: the step shown is counted at once (about 10 to 60 ms), the rest
  of the hand in the background, one situation per frame, and each
  situation only once (equity changes only when a card comes or a player
  folds).

### ☰ Session browser

- **Several sessions at once**: Ctrl+click, Shift+click, Ctrl+A or *Select
  all*. Their hands, graph and statistics add up (in big blinds: chips of
  different games do not add up).
- **Statistics** tab (Ctrl+Tab since V3.4.4): tiles (hands, net, win rate in bb/100, hands
  won, all-in luck), the results (95% range of the win rate, at showdown and
  without, biggest win and loss, all-ins, tournaments and Spin & Go), your
  tendencies (VPIP, PFR, 3-bet, aggression, WTSD, W$SD, c-bet…) and your
  results by position.
- **All-in expectation**: each all-in before the river also counts at its
  expected value: every pot you could win × your equity against the players
  who could win it too, less what you put in. The graph draws it beside the
  real line; the gap is the luck of the cards.
- **Hand filters**: all hands, hands you played, won, lost, showdowns,
  all-ins. Results in green and red; Enter replays the hand selected.
- **Counted once, in the background**: each session is counted a few hands
  at a time (30 ms between two frames) and kept, so changing the selection
  afterwards is instant.

### ? The Guide

- *How the calculator works* explains the replayer's Stats mode and the
  all-in expectation; the Tools page mentions both.

## Where the numbers come from

- Equity comes from the equity calculator: from the flop, every board is
  counted when every hand is known; before it, a seeded estimate (8,000
  hand evaluations: ±1.5% heads-up, ±2.2% six-handed, measured).
- The equity a call needs is call ÷ (pot after the call), counting only the
  chips the caller can win (what goes beyond their stack is a side pot).
- The all-in expectation shares out every pot exactly: over the players at
  showdown, the expectations add up to the chips in the pot (tested on
  every all-in of the test sessions). A pre-flop all-in is estimated with
  4,000 hand evaluations (about ±2.2% heads-up, errors averaging out over
  many all-ins): 40 sessions and 1,600 hands count in under 4 seconds, in
  the background.

## Application changes

- `backend/application/replay_stats.py` (new): `replay_facts` (`StepFacts`),
  `Decision`, `ReplayEquity` (`EquityView`), `street_starts`, `made_hand`.
- `backend/simulation/session_stats.py` (new): `SessionStats`,
  `SessionCounter`, `session_stats`, `combine`, `all_in_expectation`.
- `my_stats.session_tendencies` and `add_finish` are public.
- `ReplayerScreen`: `stats_check`, `stats_panel` (`ReplayStatsPanel`),
  `step_slider`, `hand_combo`, `stats_mode_changed`; the
  `replayer_stats` setting.
- `SessionBrowserScreen`: several sessions (`selected_sessions`,
  `select_sessions`), `tabs`, `stats_panel` (`SessionStatsPanel`),
  `hand_filter_combo`, counting on a timer (`finish_counting`).
- `LineChart` values can be decimals (big blinds).

## Objectives

- [x] The replayer's Stats mode: equity at every step
- [x] The math of each decision in the replayer
- [x] Statistics of one or several sessions, counted live and kept
- [x] All-in expectation (luck) in the statistics and the graph
- [x] Replayer and session browser easier to use (slider, hand list,
      filters, tabs)

## Tests

```text
2066 passed
```

[↑ Back to table of contents](#table-of-contents)

---

# V3.4.4 — Settings in Pages, Keyboard Shortcuts, Replayer Window

**V3.4.4** reorganises the settings in pages, makes every keyboard shortcut
visible and changeable, lets you choose between speed and accuracy for the
equity estimates, opens every replay in a window of its own, and deletes
several sessions at once.

## Features

### ⚙ Settings in pages

The settings window lists its pages on the left, as the guide does:

- **Gameplay**: the bots' cards, the table speed, the play styles, the next
  hand dealt on its own, the table waiting for you brought to the front,
  the bankroll hints, and (new) **ask before folding a hand that could
  check for free** (off by default).
- **Audio & display**: sound effects, volume, the sound when it is your
  turn; the four-colour deck, amounts in big blinds, the hand history.
- **Statistics** (new):
  - **equity accuracy**: *Fast* (the numbers at once) or *Precise* (five
    times as many random boards, about twice as precise, refined in the
    background);
  - open the replayer in Stats mode;
  - (new) show each player's chance of winning after an all-in at the tables
    (on by default).
- **Controls** (new): every keyboard shortcut, by where it works (General,
  Tables, Replayer, Session browser, Trainer, Equity calculator).
  - To change a shortcut, click it and press the new keys.
  - ✕ turns a shortcut off; ↺ gives it back its default keys; *Restore the
    default keys* resets them all.
  - Keys already taken where the shortcut works are refused, with what they
    are used for.
  - A change works at once in every window open, the tooltips included.
- **Profile & data**: your name, the folder your data is kept in (*Open the
  data folder*, to back it up), and *Delete all data…*.
- *Restore defaults* resets every page (the keys included) except your name.

### ⌨ Keyboard

| Where | Default keys |
|---|---|
| Everywhere | **Ctrl+G** opens the guide (new), Ctrl+, the settings, Ctrl+T tiles the tables or the replays |
| At the table in front (new) | **F** fold, **C** check or call, **R** bet or raise the amount chosen, **P** pause, **H** replay the last hand |
| In the replay in front | Home, ←, Space, →, End, PgUp, PgDown, **S** Stats, **A** show all cards (new), **B** amounts in BB (new) |
| Session browser | **Ctrl+Tab** Hands or Statistics, **Del** delete the selected sessions (new) |
| Trainer | F, C, L, R, A, then 1 to 4 for a size; Space (or Enter) for the next question |
| Equity calculator | Ctrl+Return (Ctrl+Enter and F5 work too) |

- The keys of a table only act on the table in front (the one with the
  focus), and the keys of a replay only on the replay in front: tables and
  replays never take each other's keys.
- Fixed: the session browser's Ctrl+T (V3.4.3) clashed with the lobby's
  Ctrl+T (tile the tables), so neither worked there; switching tabs is now
  Ctrl+Tab.

### ▶ The replayer window

- Every replay opens in the **replayer window**, a window of its own beside
  the playground: a replay is never mixed with the tables you play.
- Each hand replayed opens in a **frame of its own**, so several hands are
  studied side by side. This applies to the Tools, the session browser's
  *Replay hand* and a table's *Replay*.
- A hand already open comes to the front instead of opening twice; a table
  reuses its own frame for its next replays (the frame stays open when the
  table closes).
- Frames move, resize, fill the window (double-click) and tile (**Ctrl+T**)
  as the tables do.
- The Stats mode and the amounts in big blinds follow the settings in every
  replay.
- The lobby stays where it was: replaying a hand from the session browser
  no longer leaves the browser.

### ≈ Accuracy or speed

- With **Precise**, the replayer shows a first estimate at once, then
  refines it in steps of at most about 20 ms; the margin shown shrinks as it
  goes.
- The session statistics count each all-in a step at a time (1,000 hand
  evaluations, about 20 ms), whatever the accuracy. The longest pause while
  counting fell from 86 ms (V3.4.3) to about 10 ms (Fast), about 20 ms
  (Precise).
- Changing the accuracy counts the sessions shown again, and refines the
  replays open.

### ☰ Session browser

- **Several sessions deleted at once**: select them, then *Delete N
  sessions* (or **Del**). One confirmation lists them (the first six by
  name).
- A session still being played, or a file outside the session folder, is
  kept; the button says how many of the selection cannot be deleted.

### ? The Guide

- *At the table* explains the pages of the settings, the keys and Ctrl+G.
- The Tools page explains the replayer window.
- *How the calculator works* gives the margins of both accuracies.

## Where the numbers come from

Measured with the equity calculator (seeded estimates, 95% margins):

| | Fast | Precise |
|---|---|---|
| Replayer, heads-up before the flop | ±1.5% (4,000 boards) | ±0.7% (20,000 boards) |
| Replayer, six-handed before the flop | ±2.2% (1,333 boards) | ±1.0% (6,666 boards) |
| Session statistics, one heads-up all-in | ±2.2% (2,000 boards) | ±1.0% (10,000 boards) |
| 20 sessions, 538 hands, counted | 0.8 s | 3.9 s |
| Longest pause while counting | about 10 ms | about 20 ms |

Once the flop is dealt with every hand known, every board is counted
(exact) at both accuracies. A replay shows its first estimate in about
50 ms either way.

## Application changes

- `frontend/keybindings.py` (new): `ACTIONS` (`KeyAction`), `KEYMAP`
  (`Keymap`: `shortcut`, `tooltip`, `matches`, `set_keys`), `conflicts`,
  `overrides`.
- `frontend/ui/replayer_ground.py` (new): `ReplayerGround` (`open_replay`,
  `apply`, `tile`), `grid_rects`.
- `ReplayerWindow`: a frame of the ground, titled after its hand (`owner`,
  `shows`).
- `PlaygroundWindow`: a title, an empty hint and a noun of its own.
- `SettingsDialog`: pages (`show_page`); the Controls page (`set_key`,
  `restore_default_keys`), the data folder (`open_folder_requested`).
- `UserSettings`: `equity_accuracy` (`EquityAccuracy`), `runout_equity`,
  `confirm_free_fold`, `keybindings` (only the keys changed).
- `ReplayEquity`: `refine`, `done`, `set_evaluations`.
- `SessionCounter.step`, `AllInJob`: counting in steps.
- `MainWindow`: the lobby's replayer screen is gone; `replayer_ground`,
  `replay_hand` opens a frame there.

## Objectives

- [x] Settings sorted in pages, with a left panel like the guide's
- [x] Every keyboard shortcut shown and changeable; Ctrl+G opens the guide
- [x] Statistics settings: accuracy or speed, Stats mode, all-in chances
- [x] Several sessions deleted at once
- [x] Every replay in a window of its own, several hands side by side,
      never among the tables

## Tests

```text
2107 passed
```

[↑ Back to table of contents](#table-of-contents)

---

# Later / Maybe

- [ ] Watch mode for Bot Arena tournament runs: moved from V1.0, a tournament
      can be watched by playing it from the main menu and busting out

---

# Development Principles

The engine should remain:

### Deterministic whenever possible

Poker rules should produce a predictable result from a given state.

### Typed

The code should maintain clean **Pylance** compatibility and use type annotations wherever they provide value.

### Modular

Betting rules, hand evaluation, pot management, and the user interface should remain independent.

### Testable

Important business rules should be testable without going through the terminal interface.

### Extensible

Future graphical interfaces, bots, simulations, and APIs should be able to use the engine without modifying its fundamental rules.

[↑ Back to table of contents](#table-of-contents)

---

# Project Goal

The **Alpha - 1.0** is the **foundation of the poker engine**.

The goal is not yet to provide a complete poker application, but to have an engine capable of correctly reproducing a standard Texas Hold'em No-Limit session:

```text
Players

   ↓

Table

   ↓

Hands

   ↓

Betting

   ↓

Community Cards

   ↓

Showdown

   ↓

Pots

   ↓

Payouts

   ↓

Updated Stacks

   ↓

Next Hand
```

The engine core now has substantial test coverage, and the main rules for betting, hand evaluation, pot management, and chip management are covered by tests.

**Alpha 1.1** continues this stabilization with integration and stress tests covering complete hands and sessions.

The suite now contains **2107 passing tests** (`uv run pytest`), covering the settings pages and keyboard shortcuts, the replayer window, the replayer's Stats mode and the session statistics, the equity calculator's weighted ranges and math, the Trainer, the simulation and the Bot Arena on top of betting rules, all-ins, re-raises, side pots, splits, showdown, eliminations, dealer rotation, chip conservation, and several complete-hand scenarios executed 100 times.

The engine core now has sufficient coverage to move to the next stage: improving the engine architecture and introducing player abstraction before implementing simulation.

Once this architecture is stabilized, advanced features can be added without compromising the engine's fundamental rules.

[↑ Back to table of contents](#table-of-contents)

---

# License

This project is licensed under the **[PolyForm Noncommercial License 1.0.0](LICENSE.md)**.

- ✅ Personal use, study, hobby projects, research and teaching are allowed, and so are changes and redistribution for those purposes.
- ❌ **Commercial use is not permitted**: you may not sell the app or use it in a paid product or service.

Anyone who redistributes the software must include the license and its `Required Notice` line.

[↑ Back to table of contents](#table-of-contents)