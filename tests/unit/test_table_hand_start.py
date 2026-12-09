
import pytest

from poker_bot.game.player import PokerPlayer, PlayerStatus
from poker_bot.game.table import PokerTable, TableState
from poker_bot.game.deck import Deck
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


def create_table(player_stacks=None, small_blind=5, big_blind=10):
    if player_stacks is None:
        player_stacks = [100, 100, 100]

    players = [
        PokerPlayer(user_id=index + 1, stack=stack)
        for index, stack in enumerate(player_stacks)
    ]

    return PokerTable(
        table_id="test-table",
        host_id=1,
        small_blind=small_blind,
        big_blind=big_blind,
        players=players,
    )


def make_next_hand_possible(table):
    """Simulate the end of a hand so another hand can start."""
    table.state = TableState.WAITING

    for player in table.players:
        if player.status is PlayerStatus.ACTIVE:
            player.status = PlayerStatus.WAITING


# ---------------------------------------------------------
# Basic hand startup
# ---------------------------------------------------------

def test_start_hand_success(table):
    table.start_hand()

    assert table.state is TableState.IN_PROGRESS
    assert all(
        player.status is PlayerStatus.ACTIVE
        for player in table.players
    )


def test_start_hand_sets_table_in_progress():
    table = create_table()

    table.start_hand()

    assert table.state is TableState.IN_PROGRESS


def test_start_hand_rejects_already_active_table(table):
    table.start_hand()

    with pytest.raises(ValueError, match="already has hand in progress"):
        table.start_hand()


def test_start_hand_requires_at_least_two_eligible_players():
    table = create_table(player_stacks=[100, 0, 0])

    with pytest.raises(ValueError, match="not enough players"):
        table.start_hand()

    assert table.state is TableState.WAITING


def test_start_hand_rejects_fewer_than_two_players_ready(table):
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

    assert table.players[0].status is PlayerStatus.WAITING
    assert table.players[1].status is PlayerStatus.WAITING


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


def test_failed_start_hand_does_not_modify_table(table):
    table.players[0].status = PlayerStatus.SITTING_OUT
    table.players[1].status = PlayerStatus.SITTING_OUT

    table.pot = 100
    table.community_cards = [
        Card(Rank.ACE, Suit.SPADES)
    ]

    original_cards = table.community_cards.copy()

    with pytest.raises(ValueError):
        table.start_hand()

    assert table.state is TableState.WAITING
    assert table.pot == 100
    assert table.community_cards == original_cards


def test_failed_start_hand_does_not_change_player_statuses():
    table = create_table(player_stacks=[100, 0, 0])

    with pytest.raises(ValueError):
        table.start_hand()

    assert all(
        player.status is PlayerStatus.WAITING
        for player in table.players
    )


# ---------------------------------------------------------
# Resetting previous hand state
# ---------------------------------------------------------

def test_start_hand_resets_previous_hand_state():
    table = create_table()

    player = table.players[0]
    player.current_bet = 15
    player.total_contribution = 20
    player.folded = True
    player.all_in = True

    table.start_hand()

    assert len(player.hole_cards) == 2
    assert player.current_bet == 10
    assert player.total_contribution == 10
    assert player.folded is False
    assert player.all_in is False


def test_start_hand_resets_pot():
    table = create_table()

    table.pot = 150

    table.start_hand()

    assert table.pot == 15


def test_start_hand_clears_community_cards():
    table = create_table()

    table.community_cards = [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.KING, Suit.SPADES),
    ]

    table.start_hand()

    assert table.community_cards == []


def test_start_hand_resets_all_active_player_hand_state(table):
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
        assert len(player.hole_cards) == 2
        assert player.folded is False
        assert player.all_in is False

    # Player 0 is big blind; player 1 is dealer;
    # player 2 is small blind.
    assert table.players[0].current_bet == 20
    assert table.players[1].current_bet == 0
    assert table.players[2].current_bet == 10

    assert table.players[0].total_contribution == 20
    assert table.players[1].total_contribution == 0
    assert table.players[2].total_contribution == 10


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


# ---------------------------------------------------------
# Dealer and blind positions
# ---------------------------------------------------------

def test_start_hand_assigns_correct_positions_three_players():
    table = create_table()

    table.start_hand()

    # Initial dealer_position is 0.
    # Next dealer is index 1, SB index 2, BB index 0.
    assert table.dealer_position == 1

    assert table.players[2].current_bet == 5
    assert table.players[0].current_bet == 10


def test_start_hand_assigns_correct_positions_heads_up():
    table = create_table(player_stacks=[100, 100])

    table.start_hand()

    # Heads-up: dealer is also the small blind.
    assert table.dealer_position == 1
    assert table.players[1].current_bet == 5
    assert table.players[0].current_bet == 10


def test_dealer_rotates_between_hands():
    table = create_table()

    table.start_hand()

    assert table.dealer_position == 1

    make_next_hand_possible(table)
    table.start_hand()

    assert table.dealer_position == 2


def test_dealer_rotation_wraps_around_table():
    table = create_table()
    table.dealer_position = 2

    table.start_hand()

    assert table.dealer_position == 0


def test_dealer_assignment_skips_sitting_out_player():
    table = create_table()

    table.players[1].status = PlayerStatus.SITTING_OUT

    table.start_hand()

    # Eligible players are indices 0 and 2.
    # Dealer/SB = index 2; BB = index 0.
    assert table.dealer_position == 2
    assert table.players[2].current_bet == 5
    assert table.players[0].current_bet == 10


def test_dealer_assignment_skips_zero_stack_player():
    table = create_table(player_stacks=[100, 0, 100])

    table.start_hand()

    assert table.dealer_position == 2
    assert table.players[2].current_bet == 5
    assert table.players[0].current_bet == 10


# ---------------------------------------------------------
# Blind deductions
# ---------------------------------------------------------

def test_start_hand_deducts_small_and_big_blinds():
    table = create_table()

    table.start_hand()

    assert table.players[2].stack == 95
    assert table.players[0].stack == 90
    assert table.pot == 15


def test_start_hand_tracks_blind_contributions():
    table = create_table()

    table.start_hand()

    assert table.players[2].total_contribution == 5
    assert table.players[0].total_contribution == 10


def test_short_stack_posts_available_chips_only():
    table = create_table(
        player_stacks=[100, 100, 3],
        small_blind=5,
        big_blind=10,
    )

    table.start_hand()

    small_blind = table.players[2]

    assert small_blind.stack == 0
    assert small_blind.current_bet == 3
    assert small_blind.total_contribution == 3
    assert small_blind.all_in is True
    assert table.pot == 13


def test_short_big_blind_posts_available_chips_only():
    table = create_table(
        player_stacks=[4, 100, 100],
        small_blind=5,
        big_blind=10,
    )

    table.start_hand()

    big_blind = table.players[0]

    assert big_blind.stack == 0
    assert big_blind.current_bet == 4
    assert big_blind.total_contribution == 4
    assert big_blind.all_in is True
    assert table.pot == 9


# ---------------------------------------------------------
# Hole-card dealing
# ---------------------------------------------------------

def test_each_active_player_receives_two_hole_cards():
    table = create_table()

    table.start_hand()

    for player in table.players:
        assert len(player.hole_cards) == 2


def test_all_hole_cards_are_unique():
    table = create_table()

    table.start_hand()

    all_cards = [
        card
        for player in table.players
        for card in player.hole_cards
    ]

    assert len(all_cards) == len(set(all_cards))


def test_hole_cards_are_dealt_clockwise_starting_with_small_blind(monkeypatch):
    monkeypatch.setattr(Deck, "shuffle", lambda self: None)

    table = create_table()

    expected_deck = Deck()
    expected_cards = [
        expected_deck.deal(1)[0]
        for _ in range(6)
    ]

    table.start_hand()

    # Dealer = index 1
    # Small blind = index 2
    # Big blind = index 0
    #
    # First round: 2, 0, 1
    # Second round: 2, 0, 1

    assert table.players[2].hole_cards == [
        expected_cards[0],
        expected_cards[3],
    ]

    assert table.players[0].hole_cards == [
        expected_cards[1],
        expected_cards[4],
    ]

    assert table.players[1].hole_cards == [
        expected_cards[2],
        expected_cards[5],
    ]


def test_all_in_players_still_receive_hole_cards():
    table = create_table(
        player_stacks=[100, 100, 3],
        small_blind=5,
        big_blind=10,
    )

    table.start_hand()

    small_blind = table.players[2]

    assert small_blind.all_in is True
    assert small_blind.status is PlayerStatus.ACTIVE
    assert len(small_blind.hole_cards) == 2


def test_sitting_out_player_does_not_receive_hole_cards():
    table = create_table()

    table.players[1].status = PlayerStatus.SITTING_OUT

    table.start_hand()

    assert table.players[1].hole_cards == []
    assert len(table.players[0].hole_cards) == 2
    assert len(table.players[2].hole_cards) == 2


def test_zero_stack_player_does_not_receive_hole_cards():
    table = create_table(player_stacks=[100, 0, 100])

    table.start_hand()

    assert table.players[1].status is PlayerStatus.WAITING
    assert table.players[1].hole_cards == []
    assert len(table.players[0].hole_cards) == 2
    assert len(table.players[2].hole_cards) == 2


# ---------------------------------------------------------
# Different table sizes
# ---------------------------------------------------------

@pytest.mark.parametrize("player_count", range(2, 10))
def test_start_hand_supports_different_player_counts(player_count):
    table = create_table(
        player_stacks=[100] * player_count
    )

    table.start_hand()

    assert table.state is TableState.IN_PROGRESS

    for player in table.players:
        assert player.status is PlayerStatus.ACTIVE
        assert len(player.hole_cards) == 2
