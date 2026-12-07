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
        ],
    )


def test_sit_out_changes_player_status(table):
    table.sit_out(200)

    assert table.players[0].status == PlayerStatus.SITTING_OUT


def test_sit_out_does_not_change_other_players(table):
    table.sit_out(200)

    assert table.players[1].status == PlayerStatus.WAITING


def test_sit_out_during_hand(table):
    table.state = TableState.IN_PROGRESS
    table.players[0].status = PlayerStatus.ACTIVE

    table.sit_out(200)

    assert table.players[0].status == PlayerStatus.SITTING_OUT
    assert table.state == TableState.IN_PROGRESS


def test_sit_out_while_table_waiting(table):
    table.state = TableState.WAITING

    table.sit_out(200)

    assert table.players[0].status == PlayerStatus.SITTING_OUT


def test_sit_out_does_not_remove_player(table):
    table.sit_out(200)

    assert len(table.players) == 2
    assert any(player.user_id == 200 for player in table.players)


def test_sit_out_preserves_player_stack(table):
    original_stack = table.players[0].stack

    table.sit_out(200)

    assert table.players[0].stack == original_stack


def test_sit_out_preserves_player_cards_and_contributions(table):
    player = table.players[0]
    player.current_bet = 50
    player.total_contribution = 100

    original_cards = player.hole_cards.copy()

    table.sit_out(200)

    assert player.hole_cards == original_cards
    assert player.current_bet == 50
    assert player.total_contribution == 100


def test_sit_out_already_sitting_out_player(table):
    table.players[0].status = PlayerStatus.SITTING_OUT

    table.sit_out(200)

    assert table.players[0].status == PlayerStatus.SITTING_OUT


def test_sit_out_rejects_unseated_player(table):
    with pytest.raises(ValueError, match="player is not seated"):
        table.sit_out(999)


@pytest.mark.parametrize("user_id", [0, -1])
def test_sit_out_rejects_non_positive_user_id(table, user_id):
    with pytest.raises(ValueError, match="user_id must be a positive integer"):
        table.sit_out(user_id)


@pytest.mark.parametrize("user_id", ["200", 1.5, None, True, False])
def test_sit_out_rejects_invalid_user_id_type(table, user_id):
    with pytest.raises(TypeError, match="user_id must be a positive integer"):
        table.sit_out(user_id)


def test_sit_out_does_not_modify_table_when_player_not_found(table):
    original_players = table.players.copy()
    original_statuses = [player.status for player in table.players]

    with pytest.raises(ValueError):
        table.sit_out(999)

    assert table.players == original_players
    assert [player.status for player in table.players] == original_statuses