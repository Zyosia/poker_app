"""The statistics of a replayed hand (V3.4.3): equity at every step, the pot
odds of each decision and the equity by street."""

from pathlib import Path

import pytest

from backend.application.equity import calculate_equity
from backend.application.hand_records import HandRecord, load_session_record
from backend.application.replay import HandReplay
from backend.application.replay_stats import (
    ESTIMATE_EVALUATIONS,
    FIRST_EVALUATIONS,
    PRECISE_EVALUATIONS,
    Decision,
    ReplayEquity,
    made_hand,
    replay_facts,
    street_starts,
)
from tests.session_files import cash_session


@pytest.fixture(scope="module")
def records(tmp_path_factory: pytest.TempPathFactory) -> tuple[HandRecord, ...]:
    folder: Path = tmp_path_factory.mktemp("replay_stats")
    path = cash_session(folder / "cash.dat", hands=30, seed=4)

    return load_session_record(path).hands


def cards_of(record: HandRecord) -> dict[str, tuple[str, ...]]:
    assert record.seats is not None

    return {seat.name: tuple(seat.hole_cards) for seat in record.seats}


def test_a_call_needs_its_share_of_the_final_pot() -> None:
    decision = Decision(player="Hero", to_call=50, winnable=200)

    assert decision.required == 0.25
    assert decision.ev(0.25) == 0
    assert decision.ev(0.5) == 50  # 0.5 × 200 − 50
    assert decision.ev(0.1) == -30


def test_every_step_has_its_facts(records: tuple[HandRecord, ...]) -> None:
    for record in records:
        replay = HandReplay(record)
        facts = replay_facts(replay)

        assert len(facts) == replay.step_count + 1
        assert facts[0].event is None and not facts[0].finished
        assert facts[-1].finished
        assert set(facts[0].active) == set(record.players)


def test_the_first_decision_faces_the_big_blind(
    records: tuple[HandRecord, ...],
) -> None:
    record = records[0]
    facts = replay_facts(HandReplay(record))
    level = record.blind_level
    decision = facts[0].decision

    assert decision is not None and decision.player == facts[0].actor
    assert decision.to_call == level.big_blind
    # Small blind + big blind + the call.
    assert decision.winnable == level.small_blind + 2 * level.big_blind


def test_a_decision_counts_only_what_the_caller_can_win(
    records: tuple[HandRecord, ...],
) -> None:
    decisions = [
        fact.decision
        for record in records
        for fact in replay_facts(HandReplay(record))
        if fact.decision is not None
    ]

    assert decisions
    assert all(0 < d.to_call < d.winnable for d in decisions)
    assert all(0 < d.required < 1 for d in decisions)


def test_equity_matches_the_calculator_and_is_counted_once(
    records: tuple[HandRecord, ...],
) -> None:
    record = next(r for r in records if len(r.board) == 5)
    facts = replay_facts(HandReplay(record))
    flop = next(f for f in facts if len(f.board) == 3 and len(f.active) >= 2)
    equity = ReplayEquity(cards_of(record))

    assert equity.known(flop.key) is None
    view = equity.view(flop.key)

    assert view.exact and view.margin == 0
    hands = [cards_of(record)[name] for name in flop.active]
    expected = calculate_equity(hands, list(flop.board)).shares
    assert tuple(view.shares[name] for name in flop.active) == pytest.approx(expected)
    assert sum(view.shares.values()) == pytest.approx(1)
    assert equity.view(flop.key) is view, "kept, not counted again"


def test_before_the_flop_the_equity_is_a_seeded_estimate() -> None:
    hands = {"A": ("AS", "AH"), "B": ("KC", "KD")}
    key = (("A", "B"), ())
    first = ReplayEquity(hands).view(key)
    again = ReplayEquity(hands).view(key)

    assert not first.exact and first.margin > 0
    assert first.shares == again.shares, "the same situation, the same numbers"
    assert first.shares["A"] == pytest.approx(0.82, abs=0.02)


def test_a_hand_nobody_saw_is_a_random_hand() -> None:
    equity = ReplayEquity({"A": ("AS", "AH"), "B": None})
    view = equity.view((("A", "B"), ()))

    assert view.shares["A"] == pytest.approx(0.85, abs=0.02)


def test_a_player_alone_has_all_the_equity() -> None:
    view = ReplayEquity({"A": ("AS", "AH")}).view((("A",), ()))

    assert view.shares == {"A": 1.0} and view.exact


def test_the_streets_start_where_their_cards_come(
    records: tuple[HandRecord, ...],
) -> None:
    record = next(r for r in records if len(r.board) == 5)
    facts = replay_facts(HandReplay(record))
    starts = street_starts(facts)

    assert [str(street) for street, _ in starts] == ["PREFLOP", "FLOP", "TURN", "RIVER"]
    assert starts[0][1] == 0
    assert [len(facts[step].board) for _, step in starts] == [0, 3, 4, 5]


def test_the_made_hand_needs_a_flop() -> None:
    assert made_hand(("AS", "AH"), ()) is None
    assert made_hand(("AS", "AH"), ("AD", "7C", "2S")) == "Three of a Kind"


def test_a_precise_estimate_is_shown_at_once_then_refined(
    records: tuple[HandRecord, ...],
) -> None:
    record = records[0]
    facts = replay_facts(HandReplay(record))
    key = facts[0].key  # The deal: an estimate.
    players = len(key[0])
    equity = ReplayEquity(cards_of(record), evaluations=PRECISE_EVALUATIONS)

    first = equity.view(key)

    assert not first.exact and first.boards == FIRST_EVALUATIONS // players
    assert not equity.done(key)
    assert equity.known(key) is first

    while not equity.refine(key):
        pass

    final = equity.view(key)
    assert final.boards == PRECISE_EVALUATIONS // players
    assert final.margin < first.margin
    assert sum(final.shares.values()) == pytest.approx(1)


def test_refining_counts_what_one_run_counts(records: tuple[HandRecord, ...]) -> None:
    record = records[0]
    key = replay_facts(HandReplay(record))[0].key
    stepped = ReplayEquity(cards_of(record), evaluations=PRECISE_EVALUATIONS)
    stepped.view(key)

    while not stepped.refine(key):
        pass

    fast = ReplayEquity(cards_of(record))
    assert fast.view(key).boards == ESTIMATE_EVALUATIONS // len(key[0])
    assert fast.done(key), "Fast: counted at once"

    fast.set_evaluations(PRECISE_EVALUATIONS)  # The setting changed.
    assert not fast.done(key)

    while not fast.refine(key):
        pass

    assert fast.view(key) == stepped.view(key), "seeded: the same numbers"
