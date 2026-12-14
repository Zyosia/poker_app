"""The Guide's "Equity & math" section (V3.4.2).

Every figure here was checked: the hit chances are exact counts (1 − C(misses,
k) ÷ C(unseen, k)), the pot-odds tables follow from their formulas, and the
match-ups were measured with the application's own calculator (exact counts,
or 400,000 random deals: ± 0.15%). They agree with the published tables of
PokerStove-style calculators and the usual training sites.
"""

from frontend.guide_model import Section, Topic, table

EQUITY = Section(
    key="math-equity",
    title="What equity is",
    summary="Your share of the pot, against a hand or a range.",
    intro=(
        "Equity is your share of the pot if every card were dealt and nobody "
        "folded: how often you win, plus your part of the pots you split."
    ),
    topics=(
        Topic(
            "Win, tie and equity",
            (
                "<b>Equity = (pots won + shares of split pots) ÷ deals.</b> A pot "
                "split two ways counts ½ for each player, three ways ⅓. The "
                "equities of all the players add up to 100%.",
                "With A♠K♠ against 7♥7♦ on Q♠5♠2♣, the ace-king wins 56% of the "
                "990 possible turn-and-river pairs: its equity is 56%, the "
                "sevens' 44%.",
            ),
        ),
        Topic(
            "Equity against a range",
            (
                "At the table you never see the other cards. What counts is your "
                "equity against every hand the opponent could hold, their "
                "<b>range</b>, each counted as often as it can be dealt.",
                "A♥K♦ has 43% against a pair of queens, but 39% against a range "
                "of QQ+ and AK (it is crushed by AA and KK and splits with AK), "
                "and 45% against JJ to 22.",
            ),
        ),
        Topic(
            "Equity is not winnings",
            (
                "Equity supposes the hand goes to showdown with no more betting. "
                "Real hands rarely do. The player who acts last (<b>in "
                "position</b>) sees more and bluffs better, so they turn more of "
                "their equity into chips; a hand out of position, or one hard to "
                "keep playing, turns less. This is <b>equity realization</b>: "
                "why the same 40% hand can call on the button and fold in the "
                "small blind.",
                "Equity before the flop, with no more betting, is called "
                "<b>all-in</b> or <b>hot-and-cold</b> equity: the right figure "
                "when someone is all-in, a rough guide otherwise.",
            ),
        ),
    ),
)

PREFLOP = Section(
    key="math-preflop",
    title="Pre-flop match-ups",
    summary="Coin flips, dominations and the numbers to remember.",
    intro=(
        "A handful of match-ups covers most all-ins before the flop. The "
        "figures below are for hands with no suit in common."
    ),
    topics=(
        Topic(
            "The usual match-ups",
            (
                table(
                    ("Match-up", "Example", "Equity"),
                    (
                        ("Pair vs smaller pair", "Q♠Q♥ vs 7♣7♦", "80 / 20"),
                        ("Aces vs kings", "A♠A♥ vs K♣K♦", "81 / 19"),
                        (
                            "Pair vs one over, one under",
                            "9♠9♥ vs A♣8♦",
                            "71 / 29",
                        ),
                        (
                            "Dominated: same card, worse kicker",
                            "A♠K♦ vs A♥Q♣",
                            "74 / 26",
                        ),
                        ("Two overs vs two unders", "A♠K♦ vs J♥T♥", "59 / 41"),
                        (
                            "Pair vs two overs (the coin flip)",
                            "2♣2♦ vs A♠K♥",
                            "53 / 47",
                        ),
                        ("Queens vs ace-king offsuit", "Q♥Q♣ vs A♠K♦", "57 / 43"),
                        ("Queens vs ace-king suited", "Q♥Q♣ vs A♠K♠", "54 / 46"),
                        ("Same hand", "A♠K♦ vs A♥K♣", "50 / 50"),
                    ),
                ),
                "AA, KK and QQ all-in together: AA 67%, KK 18%, QQ 15%.",
            ),
        ),
        Topic(
            "Against a random hand",
            (
                table(
                    ("Hand", "AA", "AKs", "AKo", "JTs", "22", "72o"),
                    (("Equity", "85%", "67%", "65%", "58%", "50%", "34%"),),
                ),
                "Even 72o, often called the worst hand, keeps a third of the "
                "pot against a random one: hands before the flop run much "
                "closer than they feel.",
            ),
        ),
        Topic(
            "What to remember",
            (
                "<b>Pair against two higher cards</b> is a coin flip the pair "
                "wins slightly more often. <b>A pair against one higher "
                "card</b> is about 70/30, <b>against a smaller pair</b> 80/20.",
                "<b>Domination</b> is the worst spot: A-Q against A-K has about "
                "26%, because only three queens help it, and some of them give "
                "the ace-king a straight.",
                "<b>Being suited</b> is worth about 2 to 3 points (AKs 67% "
                "against a random hand, AKo 65%; against QQ, 46% instead of "
                "43%). Nice, never a reason on its own to play a hand.",
            ),
        ),
    ),
)

OUTS = Section(
    key="math-outs",
    title="Outs and the rule of 2 and 4",
    summary="Count the cards that save you, then multiply.",
    intro=(
        "On the flop and the turn, a hand behind wins only if the right cards "
        "come: its outs. Counting them gives its chances in a few seconds."
    ),
    topics=(
        Topic(
            "Counting outs",
            (
                "An <b>out</b> is an unseen card that puts your hand in front. "
                "With four hearts after the flop, the nine hearts left are nine "
                "outs to a flush; an open-ended straight draw has eight outs, a "
                "gutshot four.",
                "Leave out the <b>tainted outs</b>, the cards that help you but "
                "help the opponent more. A♥5♥ on K♥7♥2♣ against a set of sevens "
                "has nine hearts, yet only 26% equity, not 35%: the 2♥ gives the "
                "set a full house, and the set fills up on many other rivers.",
            ),
        ),
        Topic(
            "The rule of 2 and 4",
            (
                "<b>On the flop</b>, with the turn and the river to come: outs × "
                "4 ≈ your chance in % to hit by the river. <b>On the turn</b>, "
                "one card to come: outs × 2.",
                "Past 8 outs, the rule of 4 runs high: take away 1 point per out "
                "above 8. Fifteen outs: 15 × 4 − 7 = 53% (exactly 54%).",
                "The × 4 counts on seeing both cards. Facing a bet on the flop "
                "that a turn bet may follow, price the call with the next card "
                "only: outs × 2.",
            ),
        ),
        Topic(
            "The exact chances",
            (
                table(
                    ("Draw", "Outs", "Flop to river", "Next card", "Turn to river"),
                    (
                        ("Pocket pair to a set", "2", "8.4%", "4.3%", "4.3%"),
                        ("Gutshot straight draw", "4", "16.5%", "8.5%", "8.7%"),
                        ("Pair to two pair or trips", "5", "20.4%", "10.6%", "10.9%"),
                        ("Two overcards", "6", "24.1%", "12.8%", "13.0%"),
                        ("Open-ended straight draw", "8", "31.5%", "17.0%", "17.4%"),
                        ("Flush draw", "9", "35.0%", "19.1%", "19.6%"),
                        ("Flush draw + gutshot", "12", "45.0%", "25.5%", "26.1%"),
                        ("Flush draw + open-ender", "15", "54.1%", "31.9%", "32.6%"),
                    ),
                ),
                "<i>Next card</i>: from the flop to the turn (47 unseen cards); "
                "<i>turn to river</i>: 46 unseen cards. A pocket pair flops a "
                "set 11.8% of the time, about 1 in 8.5.",
            ),
        ),
        Topic(
            "Outs are not equity",
            (
                "The chance to hit and the equity differ a little: an out can "
                "also improve the opponent, two running cards can win without "
                "any out (a backdoor flush), and a draw sometimes already wins "
                "with its high card. Big draws are often favourites: A♠K♠ with "
                "the nut flush draw has 54% against QQ on T♠6♠2♣.",
            ),
        ),
    ),
)

ODDS = Section(
    key="math-odds",
    title="Pot odds and implied odds",
    summary="The equity a call needs, and when the future pays.",
    intro=(
        "A call is right when your equity is worth more than what it costs. "
        "Pot odds turn the price of a call into the equity it needs."
    ),
    topics=(
        Topic(
            "The price of a call",
            (
                "<b>Equity needed = call ÷ (pot after your call).</b> Facing a "
                "bet of 50 into 100, you call 50 to win 150, odds of 3 to 1: "
                "you need 50 ÷ (100 + 50 + 50) = 25%.",
                table(
                    (
                        "Bet",
                        "¼ pot",
                        "⅓ pot",
                        "½ pot",
                        "⅔ pot",
                        "¾ pot",
                        "Pot",
                        "1.5×",
                        "2×",
                    ),
                    (
                        (
                            "Caller needs",
                            "16.7%",
                            "20%",
                            "25%",
                            "28.6%",
                            "30%",
                            "33.3%",
                            "37.5%",
                            "40%",
                        ),
                        (
                            "A bluff must work",
                            "20%",
                            "25%",
                            "33.3%",
                            "40%",
                            "42.9%",
                            "50%",
                            "60%",
                            "66.7%",
                        ),
                    ),
                ),
            ),
        ),
        Topic(
            "Odds against a draw",
            (
                "Draws are often said as odds: (unseen − outs) to outs. A flush "
                "draw on the turn misses 37 times for 9 hits, about 4.1 to 1 "
                "(19.6%). If the pot offers only 3 to 1 (a half-pot bet), the "
                "call loses chips, unless the implied odds make up for it.",
            ),
        ),
        Topic(
            "Implied odds",
            (
                "The chips you expect to win on later streets when you hit. A "
                "call short of the price can still pay: it must win about "
                "<b>call ÷ equity − final pot</b> more, on average when it gets "
                "there. The flush draw above (19.6%), calling 50 into a final "
                "pot of 200, needs about 55 more.",
                "Implied odds are best with hidden draws and deep stacks, worst "
                "with an obvious draw, short stacks, or an opponent who folds "
                "easily.",
            ),
        ),
        Topic(
            "Reverse implied odds",
            (
                "The chips you lose when you hit but are still beaten: a small "
                "flush against a bigger one, top pair with a weak kicker against "
                "a better kicker. Hands that make second-best hands deserve less "
                "than their raw equity.",
            ),
        ),
    ),
)

EV = Section(
    key="math-ev",
    title="Expected value and fold equity",
    summary="What a decision wins on average, bluffs included.",
    intro=(
        "Every decision has an expected value (EV): what it wins or loses on "
        "average if you made it again and again. Good play is choosing the "
        "highest EV, whatever the result of one hand."
    ),
    topics=(
        Topic(
            "Expected value",
            (
                "<b>EV = Σ chance × result.</b> Calling 50 to win a final pot of "
                "200 with 30% equity: EV = 30% × 200 − 50 = +10 chips. With 20%: "
                "20% × 200 − 50 = −10. Folding is always 0: chips already in the "
                "pot are no longer yours.",
            ),
        ),
        Topic(
            "Fold equity",
            (
                "A bet wins in two ways: the opponent folds, or your hand wins "
                "at showdown. <b>EV = fold % × pot + call % × (equity × final pot "
                "− risk)</b>.",
                "Shoving 20 into a pot of 3 with 40% equity when called: if the "
                "opponent folds half the time, EV = 0.5 × 3 + 0.5 × (40% × 43 − "
                "20) = +0.1. The same shove with no fold equity loses 2.8. Fold "
                "equity is why the first player in can shove hands that could "
                "never call a shove.",
            ),
        ),
        Topic(
            "How often a bluff must work: alpha",
            (
                "<b>Alpha = bet ÷ (pot + bet).</b> A half-pot bluff must win at "
                "once 33% of the time to break even, a pot-sized one 50%.",
            ),
        ),
        Topic(
            "Minimum defence frequency",
            (
                "<b>MDF = pot ÷ (pot + bet)</b>: the share of your range to keep "
                "(call or raise) so that a bluff with any two cards cannot "
                "profit. Half pot: defend 67%; pot: 50%.",
                "A guide, not a law: against a player who rarely bluffs, fold "
                "more; against one who bluffs too much, call more.",
            ),
        ),
    ),
)

COMBOS = Section(
    key="math-combos",
    title="Combinations and blockers",
    summary="How many ways a hand can be dealt, and the cards that remove them.",
    intro=(
        "Not every hand is equally likely: what matters is how many ways each "
        "can be dealt, its combinations (combos)."
    ),
    topics=(
        Topic(
            "Counting combos",
            (
                "A <b>pair</b> has 6 combos, a <b>suited</b> hand 4, an "
                "<b>offsuit</b> hand 12: a hand like AK has 16 in all, nearly "
                "three times as many as AA. In all, 1,326 combos make the 169 "
                "starting hands.",
            ),
        ),
        Topic(
            "Card removal",
            (
                "Each card seen removes combos. With an ace on the board, AA has "
                "3 combos left (out of 6) and AK 12 (out of 16); if you also hold "
                "an ace, AA has 1 and AK 8.",
                "The equity calculator removes them for you: its <i>The math</i> "
                "tab shows how many combos of each range are left.",
            ),
        ),
        Topic(
            "Blockers",
            (
                "A card in your hand that the opponent's strong hands need "
                "<b>blocks</b> them. Holding the A♥ on a board of three hearts, "
                "nobody else has the ace-high flush. Blockers make the best "
                "bluffs: they cut the hands that would call you.",
            ),
        ),
        Topic(
            "Weighing value against bluffs",
            (
                "On the river the opponent bets 50 into 100. If their range "
                "holds 3 combos of a set and 12 of missed draws, you beat 12 of "
                "15, 80%: far above the 25% the call needs. Counting combos "
                "turns a feeling into a number.",
            ),
        ),
    ),
)

SHORTCUTS = Section(
    key="math-shortcuts",
    title="Estimating at the table",
    summary="The few numbers that cover most decisions.",
    intro="No calculator at the table: these few numbers cover most spots.",
    topics=(
        Topic(
            "Before the flop",
            (
                "Pair vs two higher cards: <b>about 50/50</b>. Pair vs one "
                "higher card: <b>70/30</b>. Pair vs smaller pair: <b>80/20</b>. "
                "Dominated (same card, worse kicker): <b>about 25%</b>. Two "
                "higher cards vs two lower: <b>60/40</b>.",
            ),
        ),
        Topic(
            "After the flop",
            (
                "Outs × 4 on the flop (less the excess over 8), outs × 2 on the "
                "turn. A flush draw hits about 1 time in 3 by the river, 1 in 5 "
                "on the next card; an open-ended straight draw a little less.",
            ),
        ),
        Topic(
            "Prices",
            (
                "Half-pot bet: the caller needs <b>25%</b>, a bluff must work "
                "<b>33%</b>. Pot-sized bet: <b>33%</b> and <b>50%</b>. Twice "
                "the pot: <b>40%</b> and <b>67%</b>.",
                "Then compare: your outs × 2 against the equity needed. A flush "
                "draw facing a pot-sized bet on the turn (about 20% against "
                "33%) folds, unless the implied odds are big.",
            ),
        ),
    ),
)

CALCULATOR = Section(
    key="math-calculator",
    title="How the calculator works",
    summary="Exact counts, Monte Carlo, weights, the replayer and luck.",
    intro=(
        "The equity calculator (Tools) deals the cards still unknown every way "
        "it can and counts who wins. Its <i>The math</i> tab shows each step."
    ),
    topics=(
        Topic(
            "Exact or estimated",
            (
                "With few enough deals (up to 50,000) it counts them all: the "
                "result is <b>exact</b>. On the flop with two hands face up, "
                "that is C(45, 2) = 990 turn-and-river pairs.",
                "Otherwise it draws random deals (<b>Monte Carlo</b>): 60,000 of "
                "them, about ±0.4% on each equity. The margin, 1.96 × √(variance "
                "÷ deals), holds 95 times out of 100 and halves when the deals "
                "are multiplied by four.",
            ),
        ),
        Topic(
            "Weighted ranges",
            (
                "Strong players mix: a hand on the edge of a range is played one "
                "way part of the time, another way the rest. Paint such hands at "
                "75, 50 or 25%, or write <b>AQs:0.5</b> (the notation of "
                "solvers): a hand at 0.5 is dealt half as often. A range taken "
                "from the Range library brings its edge hands in at half "
                "weight.",
            ),
        ),
        Topic(
            "Equity by hand",
            (
                "After a calculation, <b>Equity by hand</b> turns the range grid "
                "into a heat map: each hand coloured by its equity against the "
                "others, from red (it loses) to green (it wins). The range's "
                "equity is the average of its hands, each counted as often as "
                "it was dealt.",
            ),
        ),
        Topic(
            "Comfort",
            (
                "<b>Live results</b> calculates again a moment after each change. "
                "<b>Ctrl+Enter</b> or <b>F5</b> calculates at once (the key can "
                "be changed in the settings). The <i>Pot "
                "odds</i> tab compares a player's equity with the price of a "
                "call and gives its EV.",
            ),
        ),
        Topic(
            "In the replayer",
            (
                "The replayer's <b>Stats</b> mode (S) counts each player's "
                "equity with the cards they really held, at every step: on the "
                "table, as bars, and street by street. A hand nobody saw counts "
                "as a random hand. Before the flop it is an estimate (≈, about "
                "±1.5% heads-up, ±2.2% six-handed); from the flop, with every "
                "hand known, every board is counted. With the <b>Precise</b> "
                "accuracy (settings, Statistics) the first estimate is shown at "
                "once, then refined to about ±0.7% heads-up and ±1% six-handed "
                "as you watch.",
                "Facing a bet, it gives the price of the call: the equity needed "
                "is call ÷ (pot after the call), counting only the chips the "
                "caller can win. Then it judges the decision just played: a fold "
                "with more equity than needed gave up chips, a call with less "
                "lost some, before any later betting (implied odds aside).",
            ),
        ),
        Topic(
            "All-in expectation",
            (
                "In <b>Sessions</b>, each all-in before the river is also counted "
                "at its expectation: every pot you could win × your equity "
                "against the players who could win it too, less what you put "
                "in. Real results less expectation is the <b>luck</b> of the "
                "cards; over many all-ins it tends to zero. The graph draws "
                "both lines: the gap between them is luck, not skill. Each "
                "pre-flop all-in is estimated within about ±2.2% heads-up "
                "(Fast), or ±1% (Precise, about five times as long to count).",
            ),
        ),
    ),
)

MATH = Section(
    key="math",
    title="Equity & math",
    intro=(
        "The numbers behind every decision: how often a hand wins, what a call "
        "costs, and how to estimate both at the table. Every figure in these "
        "pages is an exact count or was measured with the equity calculator."
    ),
    children=(EQUITY, PREFLOP, OUTS, ODDS, EV, COMBOS, SHORTCUTS, CALCULATOR),
)
