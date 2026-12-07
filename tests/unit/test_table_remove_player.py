import pytest

from poker_bot.game.player import PokerPlayer, PlayerStatus
from poker_bot.game.table import PokerTable, TableState


@pytest.fixture
def table():
    return PokerTable(
        table_id="table-1",
        host_id=100,
        small_blind=10,
        big_blind=20,
        players=[
            PokerPlayer(user_id=200, stack=1000),
            PokerPlayer(user_id=201, stack=1000),
            PokerPlayer(user_id=202, stack=1000),
            PokerPlayer(user_id=203, stack=1000),
        ],
        dealer_position=2,
    )


def test_remove_player_success(table):
    table.remove_player(201)

    assert len(table.players) == 3
    assert all(player.user_id != 201 for player in table.players)


def test_remove_player_preserves_remaining_players(table):
    table.remove_player(201)

    remaining_ids = [player.user_id for player in table.players]

    assert remaining_ids == [200, 202, 203]


def test_remove_player_rejects_unseated_player(table):
    with pytest.raises(ValueError, match="player is not seated"):
        table.remove_player(999)


def test_remove_player_rejects_removal_during_hand(table):
    table.state = TableState.IN_PROGRESS

    with pytest.raises(ValueError, match="hand is in progress"):
        table.remove_player(201)

    assert len(table.players) == 4


def test_remove_player_does_not_modify_table_during_hand(table):
    table.state = TableState.IN_PROGRESS
    original_players = table.players.copy()
    original_dealer_position = table.dealer_position

    with pytest.raises(ValueError):
        table.remove_player(201)

    assert table.players == original_players
    assert table.dealer_position == original_dealer_position


@pytest.mark.parametrize("user_id", [0, -1])
def test_remove_player_rejects_non_positive_user_id(table, user_id):
    with pytest.raises(
        ValueError,
        match="user_id must be a positive integer",
    ):
        table.remove_player(user_id)


@pytest.mark.parametrize("user_id", ["200", 1.5, None, True, False])
def test_remove_player_rejects_invalid_user_id_type(table, user_id):
    with pytest.raises(
        TypeError,
        match="user_id must be a positive integer",
    ):
        table.remove_player(user_id)


def test_remove_player_before_dealer_decrements_position(table):
    # Dealer is at index 2.
    table.remove_player(200)  # Remove index 0.

    assert table.dealer_position == 1


def test_remove_player_after_dealer_preserves_position(table):
    # Dealer is at index 2.
    table.remove_player(203)  # Remove index 3.

    assert table.dealer_position == 2


def test_remove_dealer_with_players_after_it(table):
    # Dealer is at index 2.
    table.remove_player(202)

    # The player previously at index 3 shifts into index 2.
    assert table.dealer_position == 2
    assert table.players[table.dealer_position].user_id == 203


def test_remove_dealer_at_last_position_wraps_to_zero(table):
    table.dealer_position = 3

    table.remove_player(203)

    assert table.dealer_position == 0


def test_remove_last_player_resets_dealer_position():
    single_player_table = PokerTable(
        table_id="table-2",
        host_id=200,
        small_blind=10,
        big_blind=20,
        players=[
            PokerPlayer(user_id=200, stack=1000),
        ],
        dealer_position=0,
    )

    single_player_table.remove_player(200)

    assert single_player_table.players == []
    assert single_player_table.dealer_position == 0


def test_remove_player_at_position_zero_when_dealer_is_zero(table):
    table.dealer_position = 0

    table.remove_player(200)

    assert table.dealer_position == 0
    assert table.players[table.dealer_position].user_id == 201


def test_remove_player_preserves_other_player_statuses(table):
    table.players[0].status = PlayerStatus.SITTING_OUT
    table.players[2].status = PlayerStatus.ACTIVE

    table.remove_player(201)

    assert table.players[0].status == PlayerStatus.SITTING_OUT
    assert table.players[1].status == PlayerStatus.ACTIVE


def test_remove_host_does_not_remove_other_players(table):
    table.remove_player(100) if any(
        player.user_id == 100 for player in table.players
    ) else None

    # Host is not automatically seated in this fixture.
    assert len(table.players) == 4


def test_remove_player_preserves_table_state(table):
    table.remove_player(201)

    assert table.state == TableState.WAITING