# 🎬 Demo

A tour of the **Poker** desktop app: Texas Hold'em against bots, with cash games, tournaments, Spin & Go, a pre-flop Trainer, a Bot Arena and study tools.

Everything below was captured from the real application (V3.4.4), with real hands played against the bots.

> 📖 Full feature list, rules and version history: [README.md](README.md) · [README.fr.md](README.fr.md)

<p align="center">
  <img src="docs/demo/cash_hand.gif" alt="Two hands played at a 6-max cash game table" width="820">
</p>

---

## Contents

- [The lobby](#the-lobby)
- [Cash games](#cash-games)
- [The playground: multi-tabling](#the-playground-multi-tabling)
- [Tournaments](#tournaments)
- [Spin & Go](#spin--go)
- [Trainer](#trainer)
- [Tools](#tools)
- [Bot Arena](#bot-arena)
- [Bankroll, settings and guide](#bankroll-settings-and-guide)
- [Try it yourself](#try-it-yourself)

---

## The lobby

Pick a mode from the main menu. The tables you have open are listed at the bottom, with **Tile** and **Cascade** to arrange them. The highlighted tables are waiting for your decision.

<p align="center">
  <img src="docs/demo/main_menu.png" alt="Main menu" width="820">
</p>

---

## Cash games

Choose how many opponents to face and each bot's play style, the betting (No Limit, Pot Limit or Fixed Limit), the stack, the blinds, a straddle, rebuys and the action clock.

<p align="center">
  <img src="docs/demo/cash_setup.png" alt="Cash game setup" width="820">
</p>

At the table you get the action clock, bet sizing buttons (Min, ½ Pot, Pot, Max) and a hand history panel. The history shows every action and showdown, with the cards. With **Styles** ticked, the **ⓘ** beside a bot's style explains how it plays and how to beat it.

You can play from the keyboard too: **F** fold, **C** check or call, **R** bet or raise, **P** pause, **H** replay the last hand.

<p align="center">
  <img src="docs/demo/cash_table.png" alt="Cash game table with the hand history" width="820">
</p>

Tables go up to **9 seats** (full ring). This one is a four-way all-in before the flop, won with three of a kind:

<p align="center">
  <img src="docs/demo/full_ring.png" alt="Full ring table, four-way all-in at showdown" width="820">
</p>

---

## The playground: multi-tabling

Every game opens in the **playground**, one window for all your tables. Move and resize them freely, or press **Tile** (`Ctrl+T`) to lay them out side by side without stretching them. Cash games, tournaments and Spin & Go mix as you like. A table waiting for you turns yellow and comes to the front.

<p align="center">
  <img src="docs/demo/multi_tabling.png" alt="Two cash games, a tournament and a Spin &amp; Go tiled in the playground" width="900">
</p>

---

## Tournaments

Set up a tournament with any number of bots: table size, final table, blind structure, levels by hands or by time, payouts, and rebuys with an add-on.

<p align="center">
  <img src="docs/demo/tournament_setup.png" alt="Tournament setup" width="820">
</p>

Larger fields play across several tables, which are rebalanced as players bust. The **Lobby** shows the prize pool, the payouts, the blind levels, every player's stack and every table.

<table>
  <tr>
    <td width="50%"><img src="docs/demo/tournament_table.png" alt="Multi-table tournament, table 1 of 3"></td>
    <td width="50%"><img src="docs/demo/tournament_lobby.png" alt="Tournament lobby"></td>
  </tr>
  <tr>
    <td align="center"><sub>Table 1 of 3, 27 players</sub></td>
    <td align="center"><sub>The tournament lobby</sub></td>
  </tr>
</table>

---

## Spin & Go

Three-player hyper-turbos with a random prize. Pick a buy-in and the game starts straight away, or set up a custom Spin & Go.

<table>
  <tr>
    <td width="50%"><img src="docs/demo/spin_quick.png" alt="Spin & Go buy-in screen"></td>
    <td width="50%"><img src="docs/demo/spin_reveal.gif" alt="Spin & Go prize multiplier reveal"></td>
  </tr>
  <tr>
    <td align="center"><sub>Choose your buy-in</sub></td>
    <td align="center"><sub>The prize multiplier is drawn… × 10!</sub></td>
  </tr>
</table>

<p align="center">
  <img src="docs/demo/spin_table.png" alt="Spin & Go table" width="820">
</p>

---

## Trainer

Practise your pre-flop decisions against **511 charts** for cash games, tournaments and Spin & Go. Choose the formats, spots, positions, stacks and difficulty. Each answer is explained: the right action and its size, the price of a call, and the whole chart with your hand framed.

<p align="center">
  <img src="docs/demo/trainer_answer.png" alt="Trainer: a right answer, explained with its chart" width="820">
</p>

<table>
  <tr>
    <td width="50%"><img src="docs/demo/trainer_setup.png" alt="Trainer settings"></td>
    <td width="50%"><img src="docs/demo/trainer_progress.png" alt="Trainer progress"></td>
  </tr>
  <tr>
    <td align="center"><sub>Choose what to practise</sub></td>
    <td align="center"><sub>Your progress, by spot, position and stack</sub></td>
  </tr>
</table>

The **Range Library** holds every chart. Pick a format, a stack and a spot, then click a hand to see how it is played. The panel on the right gives the raise size, how often each action is played, and the ranges in notation, ready to copy.

<p align="center">
  <img src="docs/demo/range_library.png" alt="Range Library: small blind facing a hijack open" width="820">
</p>

---

## Tools

Every hand you play is saved, and the tools read those saved hands.

### ▶ Hand replayer

Step through any saved hand action by action, drag the timeline, or play it back at the speed you choose. **Stats** mode shows each player's chance of winning at every step, the pot odds of each decision and the equity street by street. Below, pocket aces are only 51% on a connected flop against two opponents.

<p align="center">
  <img src="docs/demo/hand_replayer.png" alt="Hand replayer in Stats mode, on the flop" width="820">
</p>

Each hand opens in its own frame, in a window separate from your tables, so you can study several side by side.

<p align="center">
  <img src="docs/demo/replayer_window.png" alt="Four hands replayed side by side" width="900">
</p>

### % Equity calculator

Hand against hand, or hand against a **range**. Paint the range on the 13×13 grid, start from a preset or take it from the Range Library; a hand can be in the range only part of the time. **Equity by hand** colours each hand by how well it does, **The math** explains how the numbers were found, and **Pot odds** tells you whether a call pays.

<p align="center">
  <img src="docs/demo/equity_calculator.png" alt="Equity calculator with the equity of each hand in the range" width="820">
</p>

### ≡ My stats and ▤ Sessions

Your VPIP, PFR, 3-bet, aggression, WTSD, W$SD and c-bet numbers, your results by position, and a browser for every saved session. Its graph compares your real result with your **all-in expectation**: what you would have won with average luck.

<table>
  <tr>
    <td width="50%"><img src="docs/demo/my_stats.png" alt="My stats"></td>
    <td width="50%"><img src="docs/demo/session_browser.png" alt="Session browser with the chip graph"></td>
  </tr>
  <tr>
    <td align="center"><sub>Your statistics, all sessions together</sub></td>
    <td align="center"><sub>One session: the graph and every hand</sub></td>
  </tr>
</table>

Select several sessions to add up their statistics, or to delete them all at once.

<p align="center">
  <img src="docs/demo/session_stats.png" alt="Statistics of six cash game sessions together" width="820">
</p>

---

## Bot Arena

Seat bots of different styles together (Nit, TAG, LAG, Calling Station, Maniac, Shark, Adaptive…) and simulate thousands of hands or tournaments. The results come with confidence intervals and a chip graph, and you can export them to JSON or CSV.

<table>
  <tr>
    <td width="50%"><img src="docs/demo/bot_arena_setup.png" alt="Bot Arena setup"></td>
    <td width="50%"><img src="docs/demo/bot_arena_results.png" alt="Bot Arena results: TAG against three Maniacs over 20,000 hands"></td>
  </tr>
  <tr>
    <td align="center"><sub>Setup: TAG vs 3 Maniacs</sub></td>
    <td align="center"><sub>20,000 hands later</sub></td>
  </tr>
</table>

---

## Bankroll, settings and guide

<p align="center">
  <img src="docs/demo/bankroll.png" alt="Bankroll history: every buy-in, rebuy, prize and cash-out" width="820">
</p>

The **settings** are sorted in pages: gameplay, audio and display, statistics, controls, and your profile and data. In **Controls**, every keyboard shortcut can be changed.

<table>
  <tr>
    <td width="50%"><img src="docs/demo/settings_gameplay.png" alt="Settings: gameplay"></td>
    <td width="50%"><img src="docs/demo/settings_controls.png" alt="Settings: keyboard shortcuts"></td>
  </tr>
  <tr>
    <td align="center"><sub>Bots' cards, table speed, confirmations…</sub></td>
    <td align="center"><sub>Choose your own keys</sub></td>
  </tr>
</table>

The built-in **Guide** (`Ctrl+G`) covers the game modes, the table, the Trainer, how each bot plays and how to beat it, the math of poker, and a glossary.

<table>
  <tr>
    <td width="50%"><img src="docs/demo/guide.png" alt="Guide: bot styles"></td>
    <td width="50%"><img src="docs/demo/guide_math.png" alt="Guide: outs and the rule of 2 and 4"></td>
  </tr>
  <tr>
    <td align="center"><sub>The bot styles</sub></td>
    <td align="center"><sub>Outs, odds and equity</sub></td>
  </tr>
</table>

---

## Try it yourself

```bash
uv sync
uv run python -m frontend.main
```

---

<sub>This project is licensed under the [PolyForm Noncommercial License 1.0.0](LICENSE.md): free for personal, educational and other noncommercial use. Commercial use is not permitted.</sub>
