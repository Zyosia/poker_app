"""The statistics of one or several sessions (V3.4.3): the session browser."""

from pathlib import Path

import pytest

from backend.application.equity import calculate_equity
from backend.application.hand_records import SessionRecord, load_session_record
from backend.poker_engine.constants import Street
from backend.simulation.my_stats import compute_my_stats
from backend.simulation.session_stats import (
    PRECISE_EVALUATIONS,
    STEP_EVALUATIONS,
    AllInJob,
    SessionCounter,
    all_in_expectation,
    combine,
    session_stats,
)
from tests.session_files import HUMAN, cash_session, tournament_session


@pytest.fixture(scope="module")
def sessions(tmp_path_factory: pytest.TempPathFactory) -> list[SessionRecord]:
    folder: Path = tmp_path_factory.mktemp("session_stats")

    return [
        load_session_record(cash_session(folder / "cash.dat", hands=40, seed=5)),
        load_session_record(tournament_session(folder / "mtt.dat", seed=1)),
        load_session_record(tournament_session(folder / "spin.dat", spin=True)),
    ]


def dealt_in(session: SessionRecord) -> list:
    return [h for h in session.hands if h.finished and HUMAN in h.players]


def test_a_session_counts_your_hands_and_results(
    sessions: list[SessionRecord],
) -> None:
    for session in sessions:
        stats = session_stats(session)
        hands = dealt_in(session)

        assert stats.sessions == 1
        assert stats.hands == len(hands) == len(stats.points)
        assert stats.net_chips == sum(h.net_result(HUMAN) for h in hands)
        assert stats.net_bb == pytest.approx(
            sum(h.net_result(HUMAN) / h.big_blind for h in hands)
        )
        assert stats.showdown_bb + stats.no_showdown_bb == pytest.approx(stats.net_bb)
        assert stats.hands_won == sum(h.net_result(HUMAN) > 0 for h in hands)
        assert sum(line.hands for line in stats.positions.values()) == stats.hands


def test_the_tendencies_are_those_of_my_stats(sessions: list[SessionRecord]) -> None:
    for session in sessions:
        expected = compute_my_stats([session]).tendencies

        assert session_stats(session).tendencies == expected


def test_the_all_in_expectation_shares_out_every_pot(
    sessions: list[SessionRecord],
) -> None:
    """Over the players at showdown, the expectations add up to the chips
    the others left in the pot: no chip is created or lost."""
    checked = 0

    for session in sessions:
        for hand in session.hands:
            if hand.revealed_after_action is None:
                continue

            values = [all_in_expectation(hand, name) for name in hand.showdown]

            if any(value is None for value in values):
                continue

            folded = sum(
                hand.contributed(name)
                for name in hand.players
                if name not in hand.showdown
            )
            assert sum(v[0] for v in values if v) == pytest.approx(folded)
            checked += 1

    assert checked > 0


def test_a_heads_up_all_in_is_worth_its_equity_of_the_pot(
    sessions: list[SessionRecord],
) -> None:
    hand = next(
        h
        for s in sessions
        for h in s.hands
        if h.revealed_after_action is not None
        and len(h.showdown) == 2
        and HUMAN in h.showdown
        and len(h.pot_results) == 1
        and all_in_expectation(h, HUMAN) is not None
    )
    value = all_in_expectation(hand, HUMAN)
    assert value is not None
    expected_net, equity = value

    assert 0 <= equity <= 1
    pot = hand.pot_results[0].amount
    assert expected_net == pytest.approx(equity * pot - hand.contributed(HUMAN))


def test_without_an_all_in_there_is_no_luck(sessions: list[SessionRecord]) -> None:
    cash = session_stats(sessions[0])
    folded_hand = next(h for h in sessions[0].hands if HUMAN not in h.showdown)

    assert all_in_expectation(folded_hand, HUMAN) is None
    assert all(p.expected_bb == p.net_bb for p in cash.points if not p.showdown)
    assert cash.expected_bb == pytest.approx(cash.net_bb - cash.luck_bb)


def test_an_all_in_on_the_flop_is_counted_exactly(
    sessions: list[SessionRecord],
) -> None:
    for session in sessions:
        for hand in session.hands:
            value = all_in_expectation(hand, HUMAN)

            if value is None or len(hand.pot_results) != 1:
                continue

            event = next(
                e for e in hand.actions if e.sequence == hand.revealed_after_action
            )
            board = next(
                s.community_cards for s in hand.streets if s.street == event.street
            )

            if len(board) < 3:
                continue

            players = list(hand.showdown)
            cards = [tuple(hand.hole_cards(name) or ()) for name in players]
            shares = calculate_equity(cards, list(board)).shares
            assert value[1] == pytest.approx(shares[players.index(HUMAN)])
            return

    pytest.fail("No all-in on the flop or the turn in these sessions.")


def test_sessions_add_up(sessions: list[SessionRecord]) -> None:
    parts = [session_stats(session) for session in sessions]
    total = combine(parts)

    assert total.sessions == 3
    assert total.hands == sum(part.hands for part in parts)
    assert total.net_bb == pytest.approx(sum(part.net_bb for part in parts))
    assert total.all_ins == sum(part.all_ins for part in parts)
    assert total.points == [p for part in parts for p in part.points]
    assert total.biggest_loss_bb == min(part.biggest_loss_bb for part in parts)
    assert total.tournaments.played == 1 and total.spins.played == 1
    assert total.tendencies.hands == sum(part.tendencies.hands for part in parts)
    assert parts[0].hands == session_stats(sessions[0]).hands, "parts untouched"


def test_a_session_can_be_counted_a_few_hands_at_a_time(
    sessions: list[SessionRecord],
) -> None:
    session = sessions[2]
    counter = SessionCounter(session)

    while not counter.run(3):
        assert counter.counted <= len(counter.hands)

    whole = session_stats(session)
    assert counter.stats.points == whole.points
    assert counter.stats.tendencies == whole.tendencies
    assert counter.stats.spins == whole.spins
    assert counter.run(3), "nothing more to count"


def test_the_win_rate_and_its_range(sessions: list[SessionRecord]) -> None:
    stats = session_stats(sessions[0])
    rate = stats.bb_per_100
    interval = stats.confidence_interval

    assert rate == pytest.approx(stats.net_bb / stats.hands * 100)
    assert rate is not None and interval is not None
    assert interval[0] < rate < interval[1]
    assert stats.win_rate == stats.hands_won / stats.hands


def test_an_all_in_is_counted_in_small_steps(sessions: list[SessionRecord]) -> None:
    hand = next(
        h
        for h in dealt_in(sessions[2])
        if AllInJob(h, HUMAN).applies
        and next(e for e in h.actions if e.sequence == h.revealed_after_action).street
        == Street.PREFLOP
    )
    job = AllInJob(hand, HUMAN, PRECISE_EVALUATIONS)
    steps = 0

    while not job.run(STEP_EVALUATIONS):
        steps += 1

    assert steps >= PRECISE_EVALUATIONS // STEP_EVALUATIONS - 1
    assert job.result() == all_in_expectation(hand, HUMAN, PRECISE_EVALUATIONS)


def test_counting_step_by_step_gives_the_same_stats(
    sessions: list[SessionRecord],
) -> None:
    session = sessions[2]
    counter = SessionCounter(session, PRECISE_EVALUATIONS)

    while not counter.step():
        pass

    whole = session_stats(session, PRECISE_EVALUATIONS)
    assert counter.stats.points == whole.points
    assert counter.stats.all_in_expected_bb == whole.all_in_expected_bb
