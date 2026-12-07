
import pytest

from poker_bot.game.player import PokerPlayer, PlayerStatus
from poker_bot.game.table import PokerTable, TableState
from poker_bot.game.card import Card, Rank, Suit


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
        ],
    )


def test_start_hand_success(table):
    table.start_hand()

    assert table.state is TableState.IN_PROGRESS
    assert all(
        player.status is PlayerStatus.ACTIVE
        for player in table.players
    )


def test_start_hand_requires_waiting_table(table):
    table.state = TableState.IN_PROGRESS

    with pytest.raises(ValueError, match="already has hand in progress"):
        table.start_hand()


def test_start_hand_requires_two_eligible_players(table):
    table.players[0].status = PlayerStatus.SITTING_OUT
    table.players[1].status = PlayerStatus.SITTING_OUT

    with pytest.raises(ValueError, match="not enough players"):
        table.start_hand()

    assert table.state is TableState.WAITING


def test_start_hand_ignores_zero_stack_players(table):
    table.players[0].stack = 0
    table.players[1].stack = 0

    with pytest.raises(ValueError, match="not enough players"):
        table.start_hand()


def test_start_hand_requires_two_players_with_positive_stacks(table):
    table.players[0].stack = 0

    table.start_hand()

    assert table.players[0].status is PlayerStatus.WAITING
    assert table.players[1].status is PlayerStatus.ACTIVE
    assert table.players[2].status is PlayerStatus.ACTIVE


def test_start_hand_preserves_sitting_out_players(table):
    table.players[0].status = PlayerStatus.SITTING_OUT

    table.start_hand()

    assert table.players[0].status is PlayerStatus.SITTING_OUT
    assert table.players[1].status is PlayerStatus.ACTIVE
    assert table.players[2].status is PlayerStatus.ACTIVE


def test_start_hand_resets_pot(table):
    table.pot = 150

    table.start_hand()

    assert table.pot == 0


def test_start_hand_clears_community_cards(table):
    table.community_cards = [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.KING, Suit.SPADES),
    ]

    table.start_hand()

    assert table.community_cards == []


def test_start_hand_resets_player_hand_state(table):
    for player in table.players:
        player.hole_cards = [
            Card(Rank.ACE, Suit.SPADES),
            Card(Rank.KING, Suit.SPADES),
        ]
        player.current_bet = 50
        player.total_contribution = 100
        player.folded = True
        player.all_in = True

    table.start_hand()

    for player in table.players:
        assert player.hole_cards == []
        assert player.current_bet == 0
        assert player.total_contribution == 0
        assert player.folded is False
        assert player.all_in is False


def test_start_hand_does_not_reset_sitting_out_player_state(table):
    player = table.players[0]
    player.status = PlayerStatus.SITTING_OUT
    player.hole_cards = [Card(Rank.ACE, Suit.SPADES)]
    player.current_bet = 25
    player.total_contribution = 50
    player.folded = True
    player.all_in = True

    table.start_hand()

    assert player.status is PlayerStatus.SITTING_OUT
    assert player.hole_cards == [Card(Rank.ACE, Suit.SPADES)]
    assert player.current_bet == 25
    assert player.total_contribution == 50
    assert player.folded is True
    assert player.all_in is True


def test_failed_start_does_not_modify_table(table):
    table.players[0].status = PlayerStatus.SITTING_OUT
    table.players[1].status = PlayerStatus.SITTING_OUT

    table.pot = 100
    original_cards = table.community_cards.copy()

    with pytest.raises(ValueError):
        table.start_hand()

    assert table.pot == 100
    assert table.community_cards == original_cards
    assert table.state is TableState.WAITING
