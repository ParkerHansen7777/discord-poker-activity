
import pytest

from poker_bot.game.card import Card, Rank, Suit
from poker_bot.game.player import PokerPlayer
from poker_bot.game.table import PokerTable, TableState


@pytest.fixture
def table():
    return PokerTable(
        table_id="table-1",
        host_id=123,
        small_blind=10,
        big_blind=20,
    )


def test_table_initializes_with_valid_values(table):
    assert table.table_id == "table-1"
    assert table.host_id == 123
    assert table.small_blind == 10
    assert table.big_blind == 20
    assert table.players == []
    assert table.community_cards == []
    assert table.pot == 0
    assert table.dealer_position == 0
    assert table.max_players == 9
    assert table.state == TableState.WAITING


def test_table_accepts_empty_player_list():
    table = PokerTable("table-1", 123, 10, 20)
    assert table.players == []


def test_tables_have_independent_player_lists():
    table_one = PokerTable("table-1", 123, 10, 20)
    table_two = PokerTable("table-2", 456, 10, 20)

    table_one.players.append(PokerPlayer(123, 1000))

    assert len(table_one.players) == 1
    assert table_two.players == []


def test_tables_have_independent_community_card_lists():
    table_one = PokerTable("table-1", 123, 10, 20)
    table_two = PokerTable("table-2", 456, 10, 20)

    card = Card(Rank.ACE, Suit.SPADES)
    table_one.community_cards.append(card)

    assert table_one.community_cards == [card]
    assert table_two.community_cards == []


@pytest.mark.parametrize("table_id", [None, 123, []])
def test_table_rejects_invalid_table_id_type(table_id):
    with pytest.raises(TypeError, match="table_id must be a non-empty string"):
        PokerTable(table_id, 123, 10, 20)


@pytest.mark.parametrize("table_id", ["", "   "])
def test_table_rejects_empty_table_id(table_id):
    with pytest.raises(ValueError, match="table_id must be a non-empty string"):
        PokerTable(table_id, 123, 10, 20)


@pytest.mark.parametrize("host_id", [0, -1])
def test_table_rejects_non_positive_host_id(host_id):
    with pytest.raises(ValueError, match="host_id must be a positive integer"):
        PokerTable("table-1", host_id, 10, 20)


@pytest.mark.parametrize("host_id", ["123", 1.5, None, True, False])
def test_table_rejects_invalid_host_id_type(host_id):
    with pytest.raises(TypeError, match="host_id must be a positive integer"):
        PokerTable("table-1", host_id, 10, 20)


@pytest.mark.parametrize("small_blind", [0, -1])
def test_table_rejects_non_positive_small_blind(small_blind):
    with pytest.raises(ValueError, match="small_blind must be a positive integer"):
        PokerTable("table-1", 123, small_blind, 20)


@pytest.mark.parametrize("small_blind", ["10", 1.5, None, True, False])
def test_table_rejects_invalid_small_blind_type(small_blind):
    with pytest.raises(TypeError, match="small_blind must be a positive integer"):
        PokerTable("table-1", 123, small_blind, 20)


@pytest.mark.parametrize("big_blind", [0, -1])
def test_table_rejects_non_positive_big_blind(big_blind):
    with pytest.raises(ValueError, match="big_blind must be a positive integer"):
        PokerTable("table-1", 123, 10, big_blind)


@pytest.mark.parametrize("big_blind", ["20", 1.5, None, True, False])
def test_table_rejects_invalid_big_blind_type(big_blind):
    with pytest.raises(TypeError, match="big_blind must be a positive integer"):
        PokerTable("table-1", 123, 10, big_blind)


def test_table_rejects_big_blind_smaller_than_small_blind():
    with pytest.raises(
        ValueError,
        match="big_blind must be greater than or equal to small blind",
    ):
        PokerTable("table-1", 123, 20, 10)


@pytest.mark.parametrize("max_players", [1, 10, 0, -1])
def test_table_rejects_out_of_range_max_players(max_players):
    with pytest.raises(
        ValueError,
        match="max_players must be between 2 and 9",
    ):
        PokerTable("table-1", 123, 10, 20, max_players=max_players)


@pytest.mark.parametrize("max_players", ["9", 1.5, None, True, False])
def test_table_rejects_invalid_max_players_type(max_players):
    with pytest.raises(
        TypeError,
        match="max_players must be an integer between 2 and 9",
    ):
        PokerTable("table-1", 123, 10, 20, max_players=max_players)


@pytest.mark.parametrize("max_players", [2, 3, 6, 9])
def test_table_accepts_valid_max_players(max_players):
    table = PokerTable("table-1", 123, 10, 20, max_players=max_players)
    assert table.max_players == max_players


@pytest.mark.parametrize("pot", [-1, -100])
def test_table_rejects_negative_pot(pot):
    with pytest.raises(ValueError, match="pot must be a non-negative integer"):
        PokerTable("table-1", 123, 10, 20, pot=pot)


@pytest.mark.parametrize("pot", ["100", 1.5, None, True, False])
def test_table_rejects_invalid_pot_type(pot):
    with pytest.raises(TypeError, match="pot must be a non-negative integer"):
        PokerTable("table-1", 123, 10, 20, pot=pot)


def test_table_accepts_zero_pot():
    table = PokerTable("table-1", 123, 10, 20, pot=0)
    assert table.pot == 0


@pytest.mark.parametrize("dealer_position", [-1, -2])
def test_table_rejects_negative_dealer_position(dealer_position):
    with pytest.raises(
        ValueError,
        match="dealer_position must be a non-negative integer",
    ):
        PokerTable("table-1", 123, 10, 20, dealer_position=dealer_position)


@pytest.mark.parametrize("dealer_position", ["0", 1.5, None, True, False])
def test_table_rejects_invalid_dealer_position_type(dealer_position):
    with pytest.raises(
        TypeError,
        match="dealer_position must be a non-negative integer",
    ):
        PokerTable("table-1", 123, 10, 20, dealer_position=dealer_position)


def test_table_accepts_zero_dealer_position():
    table = PokerTable("table-1", 123, 10, 20, dealer_position=0)
    assert table.dealer_position == 0


def test_table_rejects_non_list_players():
    with pytest.raises(TypeError, match="players must be a list"):
        PokerTable("table-1", 123, 10, 20, players="invalid")


def test_table_rejects_invalid_player_objects():
    with pytest.raises(TypeError, match="players must be a list"):
        PokerTable("table-1", 123, 10, 20, players=["invalid"])


def test_table_rejects_too_many_players():
    players = [
        PokerPlayer(user_id=i, stack=1000)
        for i in range(1, 11)
    ]

    with pytest.raises(
        ValueError,
        match="players must be less than or equal to max_players",
    ):
        PokerTable("table-1", 123, 10, 20, players=players)


def test_table_accepts_maximum_number_of_players():
    players = [
        PokerPlayer(user_id=i, stack=1000)
        for i in range(1, 10)
    ]

    table = PokerTable("table-1", 123, 10, 20, players=players)

    assert len(table.players) == 9


def test_table_rejects_duplicate_players():
    player = PokerPlayer(user_id=123, stack=1000)

    with pytest.raises(
        ValueError,
        match="a player cannot occupy multiple seats",
    ):
        PokerTable(
            "table-1",
            123,
            10,
            20,
            players=[player, player],
        )


def test_table_rejects_two_player_objects_with_same_user_id():
    player_one = PokerPlayer(user_id=123, stack=1000)
    player_two = PokerPlayer(user_id=123, stack=2000)

    with pytest.raises(
        ValueError,
        match="a player cannot occupy multiple seats",
    ):
        PokerTable(
            "table-1",
            123,
            10,
            20,
            players=[player_one, player_two],
        )


def test_table_rejects_non_list_community_cards():
    with pytest.raises(TypeError, match="community_cards"):
        PokerTable("table-1", 123, 10, 20, community_cards="invalid")


def test_table_rejects_invalid_community_card_objects():
    with pytest.raises(TypeError, match="community_cards"):
        PokerTable("table-1", 123, 10, 20, community_cards=["invalid"])


def test_table_accepts_valid_community_cards():
    cards = [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.KING, Suit.HEARTS),
    ]

    table = PokerTable(
        "table-1",
        123,
        10,
        20,
        community_cards=cards,
    )

    assert table.community_cards == cards


@pytest.mark.parametrize("state", ["waiting", "in_progress", None, 1])
def test_table_rejects_invalid_state(state):
    with pytest.raises(TypeError, match="state must be of type TableState"):
        PokerTable("table-1", 123, 10, 20, state=state)


@pytest.mark.parametrize("state", list(TableState))
def test_table_accepts_valid_states(state):
    table = PokerTable("table-1", 123, 10, 20, state=state)
    assert table.state == state
