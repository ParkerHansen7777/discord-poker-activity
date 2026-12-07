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
    )


@pytest.fixture
def player():
    return PokerPlayer(user_id=200, stack=1000)


def test_add_player_success(table, player):
    table.add_player(player)

    assert len(table.players) == 1
    assert table.players[0] is player


def test_add_player_sets_waiting_status(table, player):
    player.status = PlayerStatus.SITTING_OUT

    table.add_player(player)

    assert player.status == PlayerStatus.WAITING


def test_add_player_during_hand(table, player):
    table.state = TableState.IN_PROGRESS

    table.add_player(player)

    assert player in table.players
    assert player.status == PlayerStatus.WAITING


def test_add_player_between_hands(table, player):
    table.state = TableState.WAITING

    table.add_player(player)

    assert player in table.players
    assert player.status == PlayerStatus.WAITING


def test_add_player_rejects_invalid_type(table):
    with pytest.raises(TypeError, match="player must be of type PokerPlayer"):
        table.add_player("not a player")


def test_add_player_rejects_duplicate_object(table, player):
    table.add_player(player)

    with pytest.raises(ValueError, match="player already seated"):
        table.add_player(player)


def test_add_player_rejects_duplicate_user_id(table, player):
    table.add_player(player)

    duplicate = PokerPlayer(user_id=player.user_id, stack=500)

    with pytest.raises(ValueError, match="player already seated"):
        table.add_player(duplicate)


def test_add_player_rejects_full_table(table):
    table.max_players = 2

    table.add_player(PokerPlayer(user_id=200, stack=1000))
    table.add_player(PokerPlayer(user_id=201, stack=1000))

    with pytest.raises(ValueError, match="table is full"):
        table.add_player(PokerPlayer(user_id=202, stack=1000))


def test_add_player_does_not_modify_table_when_rejected(table):
    table.add_player(PokerPlayer(user_id=200, stack=1000))

    original_players = table.players.copy()

    with pytest.raises(ValueError):
        table.add_player(PokerPlayer(user_id=200, stack=500))

    assert table.players == original_players


def test_add_player_does_not_change_existing_player_status(table):
    existing = PokerPlayer(
        user_id=200,
        stack=1000,
        status=PlayerStatus.ACTIVE,
    )
    new_player = PokerPlayer(user_id=201, stack=1000)

    table.players.append(existing)
    table.add_player(new_player)

    assert existing.status == PlayerStatus.ACTIVE
    assert new_player.status == PlayerStatus.WAITING