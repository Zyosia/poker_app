"""The Guide's "Poker terms" section (V3.4.2): a glossary in three pages.

- **Basics**: what every beginner meets first (positions, actions, cards).
- **Statistics**: the numbers that describe a player (VPIP, PFR, AF...).
- **Strategy**: the ideas behind good play (ranges, EV, GTO, ICM...).

Definitions follow the usual meaning on poker sites and tracking software
(PokerTracker, Hold'em Manager); benchmark figures are rough orders of
magnitude for online 6-max No-Limit Hold'em, not rules.
"""

from frontend.guide_model import Section, Term, TermGroup

POSITIONS = TermGroup(
    "Positions",
    (
        Term(
            "Button (BTN)",
            "The dealer's seat, marked by a disc that moves one seat to the "
            "left each hand. The best seat: after the flop it acts last on every "
            "street.",
            "The button plays the most hands: about 40 to 50% when it is folded to.",
        ),
        Term(
            "Small blind (SB)",
            "Left of the button; posts a forced bet of half the big blind before "
            "the cards. It acts just before the big blind before the flop, and "
            "first on every street after it: the hardest seat.",
        ),
        Term(
            "Big blind (BB)",
            "Posts the full forced bet. It acts last before the flop and gets a "
            "discount on calls, part of the price being already in: it defends "
            "the widest range against a raise.",
        ),
        Term(
            "Under the gun (UTG)",
            "The first to act before the flop, left of the big blind. With the "
            "whole table still to speak, it plays the tightest range.",
        ),
        Term(
            "UTG+1, lojack (LJ), hijack (HJ)",
            "The seats after under the gun. At a full table: UTG, UTG+1, UTG+2, "
            "lojack, hijack, cutoff. At six players (6-max): UTG, hijack, "
            "cutoff, button and the blinds.",
        ),
        Term(
            "Cutoff (CO)",
            "Right of the button: the second-best seat. It 'cuts off' the button "
            "by raising first.",
        ),
        Term(
            "Early, middle and late position",
            "Early position (EP): the under-the-gun seats. Middle (MP): lojack "
            "and hijack. Late (LP): cutoff and button. The later you act, the "
            "more you know, and the more hands you can play.",
        ),
        Term(
            "In position, out of position (IP, OOP)",
            "In position, you act after your opponent on the coming streets and "
            "see what they do first. Out of position, you act first. Position "
            "is worth chips: it is why the button can play so many hands.",
        ),
    ),
)

ACTIONS = TermGroup(
    "Actions",
    (
        Term(
            "Fold, check, bet, call",
            "Fold: give up the hand. Check: pass without betting, when nobody "
            "has bet. Bet: put chips in first. Call: match the current bet.",
        ),
        Term(
            "Raise",
            "Increase the current bet: the others must match the new amount to "
            "stay in. In No-Limit, a raise is at least the size of the last bet "
            "or raise.",
        ),
        Term(
            "Open, open-raise",
            "The first raise before the flop, when everyone before has folded. "
            "Usual sizes: 2 to 3 big blinds.",
        ),
        Term(
            "Limp",
            "Call the big blind before the flop instead of raising. Rarely good "
            "first in, except from the small blind; strong players raise or "
            "fold.",
        ),
        Term(
            "3-bet, 4-bet",
            "The re-raise and the re-re-raise. Before the flop, the big blind "
            "counts as the first bet and the open as the second, so the first "
            "re-raise is the 3-bet, the next one the 4-bet.",
            "Against an open to 2.5 bb: a 3-bet to about 7.5 bb in position (3 ×), "
            "10 to 11 bb out of position.",
        ),
        Term(
            "All-in, shove, jam",
            "Bet every chip you have. A player all-in can win only what they "
            "could match from each opponent; the rest goes to a side pot.",
        ),
        Term(
            "Cold call",
            "Call a raise when you had no chips in yet in the round (a call of "
            "a 3-bet from a player who had not opened, for example).",
        ),
        Term(
            "Isolation raise (iso)",
            "A raise after one or more limpers, to play the pot alone against a "
            "weak player, with the initiative.",
        ),
        Term(
            "Squeeze",
            "A 3-bet after a raise and one or more calls. The callers have shown "
            "they are not very strong; the opener is caught in between.",
        ),
        Term(
            "Steal, re-steal",
            "A raise from the cutoff, the button or the small blind, mostly to "
            "win the blinds. A re-steal is a 3-bet (often all-in) against such "
            "a raise.",
        ),
        Term(
            "Continuation bet (C-bet)",
            "A bet on the flop by the player who made the last raise before it, "
            "whatever the flop brought. A second bet on the turn is a double "
            "barrel, a third on the river a triple barrel.",
        ),
        Term(
            "Check-raise",
            "Check, then raise when the opponent bets: a show of strength, or "
            "a strong bluff out of position.",
        ),
        Term(
            "Donk bet",
            "A bet out of position into the player who had the initiative, "
            "before they could continuation-bet.",
        ),
        Term(
            "Float",
            "Call a bet in position with a weak hand, meaning to take the pot "
            "later when the opponent shows weakness.",
        ),
        Term(
            "Slowplay",
            "Play a very strong hand passively (check, call) to keep weaker "
            "hands in and win more later.",
        ),
    ),
)

CARDS = TermGroup(
    "Cards and the board",
    (
        Term(
            "Hand rankings",
            "From best to worst: straight flush (the ace-high one is the royal "
            "flush), four of a kind, full house, flush, straight, three of a "
            "kind, two pair, one pair, high card. Only the best five cards out "
            "of seven count.",
        ),
        Term(
            "Hole cards, board",
            "Your two hidden cards, and the five shared cards face up in the middle.",
        ),
        Term(
            "Flop, turn, river (the streets)",
            "The first three shared cards, the fourth, the fifth. Each brings a "
            "round of betting, as does the deal before the flop (pre-flop).",
        ),
        Term(
            "Showdown",
            "Once the last bets are matched, the remaining players show their "
            "hands and the best one wins.",
        ),
        Term(
            "Kicker",
            "The side card that settles hands of the same rank: A-K and A-Q on "
            "an A-7-2 board both have a pair of aces, the king kicker wins.",
        ),
        Term(
            "Nuts",
            "The best possible hand on the board. The second nuts is the next best.",
        ),
        Term(
            "Pocket pair, suited, offsuit, connectors",
            "A pocket pair: two cards of the same rank (77). Suited: of the same "
            "suit (AKs); offsuit: not (AKo). Connectors are consecutive (98); "
            "suited connectors (98s) make straights and flushes.",
        ),
        Term(
            "Broadway",
            "The cards from ten to ace (T, J, Q, K, A), and the ace-high "
            "straight they make.",
        ),
        Term(
            "Top pair, overpair",
            "Top pair: a pair with the highest board card. Overpair: a pocket "
            "pair higher than every board card (QQ on J-7-3). TPTK: top pair, "
            "top kicker.",
        ),
        Term(
            "Set, trips",
            "Three of a kind. A set uses a pocket pair (77 on 7-K-2), well "
            "hidden; trips use one hole card and a pair on the board.",
        ),
        Term(
            "Draw",
            "A hand that needs more cards: a flush draw (four of a suit), an "
            "open-ended straight draw (four in a row, open at both ends: 8 "
            "outs), a gutshot (one card missing inside: 4 outs).",
        ),
        Term(
            "Backdoor draw",
            "A draw that needs both the turn and the river: three of a suit on "
            "the flop. Worth about one out.",
        ),
        Term(
            "Outs",
            "The unseen cards that would put your hand in front. See the "
            "<i>Equity & math</i> pages for the rule of 2 and 4.",
        ),
        Term(
            "Board texture: dry, wet, paired, monotone, rainbow",
            "Dry: few draws possible (K-7-2 of three suits). Wet: many draws "
            "(9♥8♥6♣). Paired: a pair on the board. Monotone: three cards of "
            "one suit. Rainbow: three different suits.",
        ),
    ),
)

TABLE = TermGroup(
    "The table and the chips",
    (
        Term(
            "Pot, side pot",
            "The chips bet in the hand. When a player is all-in for less, the "
            "chips they cannot match go to a side pot, contested only by the "
            "others.",
        ),
        Term(
            "Stack, effective stack",
            "The chips in front of a player. The effective stack is the smaller "
            "of two stacks: the most either can win or lose against the other.",
        ),
        Term(
            "Big blinds (bb)",
            "The unit of poker: stacks and bets are counted in big blinds, so "
            "the same advice holds at any stake. 100 bb is a full stack in a "
            "cash game.",
        ),
        Term(
            "Ante, big blind ante",
            "A small forced bet from every player, added in tournaments to make "
            "the pots bigger. With a big blind ante, the big blind pays it for "
            "the whole table.",
        ),
        Term(
            "Heads-up, 6-max, full ring",
            "Two players; tables of up to six; tables of nine or ten. The fewer "
            "the players, the more hands each one plays.",
        ),
        Term(
            "Buy-in, rake",
            "Buy-in: what it costs to sit down or to enter a tournament. Rake: "
            "the room's fee taken from the pots (none in this application).",
        ),
        Term(
            "Bankroll",
            "The money set aside for poker. A usual rule: 20 to 50 buy-ins for "
            "a cash-game stake, many more for tournaments, to survive the "
            "swings.",
        ),
    ),
)

PREFLOP_STATS = TermGroup(
    "Before the flop",
    (
        Term(
            "VPIP",
            "Voluntarily Put money In Pot: the share of hands in which a player "
            "calls or raises before the flop (posting a blind does not count). "
            "The first measure of how loose a player is.",
            "A solid 6-max regular: about 20 to 27%. Above 35%: loose.",
        ),
        Term(
            "PFR",
            "Pre-Flop Raise: the share of hands a player raises before the flop. "
            "Read with the VPIP: 24/20 is aggressive, 35/8 calls far too much.",
        ),
        Term(
            "3-bet %",
            "How often a player re-raises when facing a raise before the flop.",
            "Often 6 to 10% at 6-max; above 12%, aggressive.",
        ),
        Term(
            "Fold to 3-bet",
            "How often a player who opened folds to a re-raise. Above about 60%, "
            "they can be 3-bet light.",
        ),
        Term(
            "Steal %, fold to steal",
            "How often a player raises first in from the cutoff, button or small "
            "blind; and how often the blinds fold to such a raise.",
        ),
    ),
)

POSTFLOP_STATS = TermGroup(
    "After the flop",
    (
        Term(
            "Aggression factor (AF)",
            "(Bets + raises) ÷ calls after the flop. Above 3: aggressive; below "
            "1: passive, more calling than betting.",
        ),
        Term(
            "Aggression frequency (AFq)",
            "(Bets + raises) ÷ (bets + raises + calls + folds), in %: how often "
            "a player is aggressive among all their actions after the flop.",
        ),
        Term(
            "C-bet %, fold to C-bet",
            "How often the pre-flop raiser bets the flop when they can; and how "
            "often a player folds to such a bet.",
        ),
        Term(
            "WTSD",
            "Went To ShowDown: of the hands in which a player saw the flop, the "
            "share that reached showdown. High: a calling station.",
            "Often about 25 to 30% for a regular.",
        ),
        Term(
            "W$SD",
            "Won money at ShowDown: the share of showdowns a player wins. Low "
            "with a high WTSD: they call down too light.",
        ),
        Term(
            "WWSF",
            "Won When Saw Flop: the share of hands a player wins after seeing "
            "the flop, showdown or not.",
        ),
    ),
)

RESULT_STATS = TermGroup(
    "Results",
    (
        Term(
            "bb/100",
            "Big blinds won per 100 hands: the win rate of a cash-game player, "
            "the same at any stake.",
            "A few bb/100 over a large sample is a good win rate.",
        ),
        Term(
            "ROI, ITM",
            "Return On Investment: (winnings − buy-ins) ÷ buy-ins, the "
            "tournament win rate. In The Money: the share of tournaments "
            "finished in the paid places.",
        ),
        Term(
            "Variance, standard deviation",
            "How much results swing around the win rate. In cash games, the "
            "standard deviation is often near 100 bb per 100 hands: losing "
            "stretches of thousands of hands happen to winning players.",
        ),
        Term(
            "Sample size",
            "Statistics need many hands: VPIP and PFR settle after a few hundred, "
            "a win rate needs tens of thousands.",
        ),
        Term(
            "All-in EV (EV-adjusted results)",
            "Results with each all-in counted at its equity rather than at who "
            "won: luck taken out. Above the real results: you have been unlucky.",
        ),
    ),
)

RANGE_TERMS = TermGroup(
    "Ranges and equity",
    (
        Term(
            "Range",
            "All the hands a player could hold, given what they did. Think in "
            "ranges, not in single hands: 'he has AK' becomes 'his range is "
            "QQ+ and AK, and a few bluffs'.",
        ),
        Term(
            "Mixed strategy, weighted range",
            "Playing the same hand in two ways, each part of the time (calling "
            "A5s half the time, 3-betting it the rest). A weighted range keeps "
            "such hands at their frequency: AQs:0.5.",
        ),
        Term(
            "Equity",
            "Your share of the pot on average if every card were dealt: your "
            "wins plus your part of split pots.",
        ),
        Term(
            "Equity realization",
            "The part of its equity a hand turns into chips once betting goes "
            "on. In position and with playable hands, more; out of position, "
            "less.",
        ),
        Term(
            "Range advantage, nut advantage",
            "Range advantage: more equity overall on a board than the opponent. "
            "Nut advantage: more of the very best hands. The player with them "
            "can bet more often and bigger.",
        ),
        Term(
            "Polarized, linear, capped range",
            "Polarized: very strong hands and bluffs, nothing in between (for "
            "big bets). Linear (merged): the best hands down to a point (for "
            "small bets and calls). Capped: a range without the strongest "
            "hands, they would have raised earlier.",
        ),
        Term(
            "Blockers, card removal",
            "Cards you hold or see make some hands of the opponent impossible "
            "or rarer: holding an ace leaves AA only 3 combos.",
        ),
    ),
)

BETTING_TERMS = TermGroup(
    "Betting",
    (
        Term(
            "Value bet, thin value",
            "A bet hoping to be called by worse. Thin value: a bet with a hand "
            "only a little ahead of the calling range.",
        ),
        Term(
            "Bluff, semi-bluff",
            "A bluff bets a hand that cannot win at showdown, to make better "
            "fold. A semi-bluff bets a draw: it can win by a fold now or by "
            "hitting later.",
        ),
        Term(
            "Pot odds",
            "The price of a call: call ÷ (pot after the call) is the equity it "
            "needs. Half a pot to call: 25%.",
        ),
        Term(
            "Implied odds, reverse implied odds",
            "Implied: what you expect to win later when you hit. Reverse: what "
            "you lose when you hit and are still beaten.",
        ),
        Term(
            "Fold equity",
            "The value a bet gets from the folds it causes. A shove wins the pot "
            "at once when called less, so it can be right with a hand that could "
            "not call.",
        ),
        Term(
            "Overbet, block bet",
            "An overbet is bigger than the pot (polarized: the nuts or a "
            "bluff). A block bet is small, to see the next card or a showdown "
            "cheaply.",
        ),
        Term(
            "Pot control",
            "Checking or calling with a medium hand to keep the pot small, "
            "rather than building a pot it cannot stand.",
        ),
        Term(
            "Protection, equity denial",
            "Betting so that the opponent's draws or overcards pay to see more, "
            "or fold their equity away.",
        ),
    ),
)

THEORY_TERMS = TermGroup(
    "Theory",
    (
        Term(
            "Expected value (EV)",
            "What an action wins or loses on average if repeated: Σ chance × "
            "result. Good decisions have the highest EV, whatever one hand "
            "brings.",
        ),
        Term(
            "GTO, Nash equilibrium",
            "Game Theory Optimal: a strategy no opponent can beat in the long "
            "run, the equilibrium of the game. It does not try to exploit, it "
            "cannot be exploited.",
        ),
        Term(
            "Exploitative play",
            "Moving away from equilibrium to punish an opponent's mistakes: "
            "bluffing more against a player who folds too much, never against a "
            "calling station.",
        ),
        Term(
            "Balance",
            "Having both strong hands and bluffs in a line, in the right ratio, "
            "so that the bet tells nothing.",
        ),
        Term(
            "Alpha, minimum defence frequency (MDF)",
            "Alpha = bet ÷ (pot + bet): how often a bluff must work. MDF = pot ÷ "
            "(pot + bet): the share of a range to keep against it. Half pot: 33% "
            "and 67%.",
        ),
        Term(
            "Solver, CFR",
            "Programs that compute equilibrium strategies. Most use CFR "
            "(counterfactual regret minimization): playing against themselves "
            "and leaning towards the actions they regret not taking.",
        ),
        Term(
            "Stack-to-pot ratio (SPR)",
            "Effective stack ÷ pot on the flop. Low (below about 4): top pair is "
            "glad to get all-in. High (above about 10): it takes a much stronger "
            "hand.",
        ),
    ),
)

TOURNAMENT_TERMS = TermGroup(
    "Tournaments",
    (
        Term(
            "M ratio",
            "Stack ÷ (small blind + big blind + all the antes): how many rounds "
            "you survive without playing. Harrington's zones: green above 20, "
            "yellow 10 to 20, orange 6 to 10, red 1 to 5: shove or fold.",
        ),
        Term(
            "Push/fold",
            "With a short stack (about 15 bb or less), going all-in or folding, "
            "nothing in between: a raise-fold would cost too much of the stack.",
        ),
        Term(
            "Re-shove",
            "An all-in over an opponent's open, with about 12 to 25 bb: the "
            "open money in the pot makes it pay.",
        ),
        Term(
            "Chip EV, ICM",
            "Chip EV counts chips. The Independent Chip Model (ICM) turns stacks "
            "into shares of the prize pool, each player's chance to win being "
            "their share of the chips (the Malmuth-Harville method). Chips lost "
            "are worth more than chips won.",
        ),
        Term(
            "Bubble",
            "The last places before the money. ICM pressure is the strongest "
            "there: calls need much more equity than the pot odds say, and big "
            "stacks can push the short ones around.",
        ),
    ),
)

BASICS = Section(
    key="terms-basics",
    title="Basics",
    summary="Positions, actions, cards and chips: the words of every hand.",
    intro=(
        "The words every beginner needs: where you sit, what you can do, and "
        "what the cards are called."
    ),
    groups=(POSITIONS, ACTIONS, CARDS, TABLE),
)

STATISTICS = Section(
    key="terms-stats",
    title="Statistics",
    summary="VPIP, PFR, AF and the numbers that describe a player.",
    intro=(
        "The numbers that describe how someone plays, as tracking software "
        "shows them. My Stats (Tools) and the Bot Arena use several of them."
    ),
    groups=(PREFLOP_STATS, POSTFLOP_STATS, RESULT_STATS),
)

STRATEGY = Section(
    key="terms-strategy",
    title="Strategy",
    summary="Ranges, EV, GTO, ICM: the ideas behind good play.",
    intro=(
        "The ideas behind good decisions. The <i>Equity & math</i> pages work "
        "through the numbers."
    ),
    groups=(RANGE_TERMS, BETTING_TERMS, THEORY_TERMS, TOURNAMENT_TERMS),
)

TERMS = Section(
    key="terms",
    title="Poker terms",
    intro=(
        "The vocabulary of poker in three pages, from the first words to the "
        "ideas of the strongest players. Pick a page in the tree on the left."
    ),
    children=(BASICS, STATISTICS, STRATEGY),
)
