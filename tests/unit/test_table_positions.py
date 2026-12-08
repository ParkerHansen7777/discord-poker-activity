
import pytest

from poker_bot.game.player import PokerPlayer, PlayerStatus
from poker_bot.game.table import PokerTable, TableState


def make_player(user_id, stack=100, status=PlayerStatus.ACTIVE):
    return PokerPlayer(
        user_id=user_id,
        stack=stack,
        status=status,
    )


def make_table(players, dealer_position=0, state=TableState.IN_PROGRESS):
    return PokerTable(
        table_id="test-table",
        host_id=1,
        small_blind=5,
        big_blind=10,
        players=players,
        dealer_position=dealer_position,
        state=state,
    )


def test_assign_positions_requires_hand_in_progress():
    table = make_table(
        [
            make_player(1),
            make_player(2),
        ],
        state=TableState.WAITING,
    )

    with pytest.raises(ValueError, match="must be in progress"):
        table.assign_positions()


def test_assign_positions_requires_at_least_two_eligible_players():
    table = make_table(
        [
            make_player(1),
            make_player(2, status=PlayerStatus.SITTING_OUT),
            make_player(3, stack=0),
        ]
    )

    with pytest.raises(ValueError, match="not enough eligible players"):
        table.assign_positions()


def test_assign_positions_handles_heads_up():
    player1 = make_player(1)
    player2 = make_player(2)

    table = make_table(
        [player1, player2],
        dealer_position=0,
    )

    dealer, small_blind, big_blind = table.assign_positions()

    assert dealer is player2
    assert small_blind is player2
    assert big_blind is player1


def test_assign_positions_handles_three_players():
    players = [
        make_player(1),
        make_player(2),
        make_player(3),
    ]

    table = make_table(players, dealer_position=0)

    dealer, small_blind, big_blind = table.assign_positions()

    assert dealer is players[1]
    assert small_blind is players[2]
    assert big_blind is players[0]


def test_assign_positions_handles_four_players():
    players = [
        make_player(1),
        make_player(2),
        make_player(3),
        make_player(4),
    ]

    table = make_table(players, dealer_position=0)

    dealer, small_blind, big_blind = table.assign_positions()

    assert dealer is players[1]
    assert small_blind is players[2]
    assert big_blind is players[3]


def test_assign_positions_wraps_around_table():
    players = [
        make_player(1),
        make_player(2),
        make_player(3),
        make_player(4),
    ]

    table = make_table(players, dealer_position=3)

    dealer, small_blind, big_blind = table.assign_positions()

    assert dealer is players[0]
    assert small_blind is players[1]
    assert big_blind is players[2]


def test_assign_positions_skips_sitting_out_players():
    players = [
        make_player(1),
        make_player(2, status=PlayerStatus.SITTING_OUT),
        make_player(3),
        make_player(4),
    ]

    table = make_table(players, dealer_position=0)

    dealer, small_blind, big_blind = table.assign_positions()

    assert dealer is players[2]
    assert small_blind is players[3]
    assert big_blind is players[0]


def test_assign_positions_skips_players_with_zero_stack():
    players = [
        make_player(1),
        make_player(2, stack=0),
        make_player(3),
        make_player(4),
    ]

    table = make_table(players, dealer_position=0)

    dealer, small_blind, big_blind = table.assign_positions()

    assert dealer is players[2]
    assert small_blind is players[3]
    assert big_blind is players[0]


def test_assign_positions_skips_multiple_ineligible_players():
    players = [
        make_player(1),
        make_player(2, status=PlayerStatus.SITTING_OUT),
        make_player(3, stack=0),
        make_player(4),
        make_player(5),
    ]

    table = make_table(players, dealer_position=0)

    dealer, small_blind, big_blind = table.assign_positions()

    assert dealer is players[3]
    assert small_blind is players[4]
    assert big_blind is players[0]


def test_assign_positions_does_not_modify_dealer_position():
    players = [
        make_player(1),
        make_player(2),
        make_player(3),
    ]

    table = make_table(players, dealer_position=1)

    table.assign_positions()

    assert table.dealer_position == 1


def test_assign_positions_does_not_deduct_chips_or_modify_pot():
    players = [
        make_player(1, stack=100),
        make_player(2, stack=200),
        make_player(3, stack=300),
    ]

    table = make_table(players, dealer_position=0)
    table.pot = 50

    original_stacks = [player.stack for player in players]
    original_pot = table.pot

    table.assign_positions()

    assert [player.stack for player in players] == original_stacks
    assert table.pot == original_pot


def test_assign_positions_does_not_modify_player_bets():
    players = [
        make_player(1),
        make_player(2),
        make_player(3),
    ]

    players[0].current_bet = 10
    players[1].current_bet = 20
    players[2].current_bet = 30

    table = make_table(players)

    original_bets = [player.current_bet for player in players]

    table.assign_positions()

    assert [player.current_bet for player in players] == original_bets


def test_assign_helper_returns_wrapped_index():
    players = [
        make_player(1),
        make_player(2),
        make_player(3),
    ]

    table = make_table(players)

    assert table._assign_helper(3) == 0


def test_assign_helper_skips_ineligible_players():
    players = [
        make_player(1, status=PlayerStatus.SITTING_OUT),
        make_player(2, stack=0),
        make_player(3),
    ]

    table = make_table(players)

    assert table._assign_helper(0) == 2
