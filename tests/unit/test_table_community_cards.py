import pytest
from poker_bot.game.card import Card, Rank, Suit
from poker_bot.game.player import PokerPlayer
from poker_bot.game.table import PokerTable, TableState
from poker_bot.game.deck import Deck


@pytest.fixture
def table():
    return PokerTable(
        table_id="test-table",
        host_id=1,
        small_blind=5,
        big_blind=10,
        players=[
            PokerPlayer(user_id=1, stack=100),
            PokerPlayer(user_id=2, stack=100),
        ],
        state=TableState.IN_PROGRESS,
    )


def test_deal_flop_burns_one_card_and_deals_three(table):
    deck = Deck()

    table.deal_flop(deck)

    assert len(table.burn_cards) == 1
    assert len(table.community_cards) == 3


def test_deal_flop_removes_four_cards_from_deck(table):
    deck = Deck()
    initial_count = len(deck.deck)

    table.deal_flop(deck)

    assert len(deck.deck) == initial_count - 4


def test_deal_flop_cards_are_unique(table):
    deck = Deck()

    table.deal_flop(deck)

    dealt_cards = table.burn_cards + table.community_cards

    assert len(dealt_cards) == len(set(dealt_cards))


def test_deal_flop_cards_are_from_deck(table):
    deck = Deck()
    original_cards = set(deck.deck)

    table.deal_flop(deck)

    dealt_cards = table.burn_cards + table.community_cards

    assert all(card in original_cards for card in dealt_cards)


def test_deal_flop_requires_hand_in_progress(table):
    deck = Deck()
    table.state = TableState.WAITING

    with pytest.raises(ValueError):
        table.deal_flop(deck)

    assert table.burn_cards == []
    assert table.community_cards == []


def test_deal_flop_rejects_existing_community_cards(table):
    deck = Deck()
    table.community_cards.append(deck.deal(1)[0])
    original_deck_count = len(deck.deck)

    with pytest.raises(ValueError):
        table.deal_flop(deck)

    assert len(deck.deck) == original_deck_count
    assert table.burn_cards == []
    assert len(table.community_cards) == 1


def test_deal_flop_requires_deck_instance(table):
    with pytest.raises(TypeError):
        table.deal_flop("not a deck")


def test_deal_flop_rejects_insufficient_deck(table):
    deck = Deck()
    deck.deal(49)
    original_deck_count = len(deck.deck)

    with pytest.raises(ValueError):
        table.deal_flop(deck)

    assert len(deck.deck) == original_deck_count
    assert table.burn_cards == []
    assert table.community_cards == []

def test_deal_turn_burns_one_card_and_deals_one(table):
    deck = Deck()
    table.deal_flop(deck)

    table.deal_turn(deck)

    assert len(table.burn_cards) == 2
    assert len(table.community_cards) == 4


def test_deal_turn_removes_two_cards_from_deck(table):
    deck = Deck()
    table.deal_flop(deck)
    initial_count = len(deck.deck)

    table.deal_turn(deck)

    assert len(deck.deck) == initial_count - 2


def test_deal_turn_cards_are_unique(table):
    deck = Deck()
    table.deal_flop(deck)

    table.deal_turn(deck)

    dealt_cards = table.burn_cards + table.community_cards
    assert len(dealt_cards) == len(set(dealt_cards))


def test_deal_turn_requires_hand_in_progress(table):
    deck = Deck()
    table.deal_flop(deck)
    table.state = TableState.WAITING

    original_deck_count = len(deck.deck)

    with pytest.raises(ValueError):
        table.deal_turn(deck)

    assert len(deck.deck) == original_deck_count
    assert len(table.community_cards) == 3
    assert len(table.burn_cards) == 1


def test_deal_turn_requires_flop(table):
    deck = Deck()

    with pytest.raises(ValueError):
        table.deal_turn(deck)

    assert table.community_cards == []
    assert table.burn_cards == []


def test_deal_turn_rejects_already_dealt_turn(table):
    deck = Deck()
    table.deal_flop(deck)
    table.deal_turn(deck)

    original_deck_count = len(deck.deck)

    with pytest.raises(ValueError):
        table.deal_turn(deck)

    assert len(deck.deck) == original_deck_count
    assert len(table.community_cards) == 4
    assert len(table.burn_cards) == 2


def test_deal_turn_requires_deck_instance(table):
    table.community_cards = [Deck().deal(1)[0] for _ in range(3)]

    with pytest.raises(TypeError):
        table.deal_turn("not a deck")


def test_deal_turn_rejects_insufficient_deck(table):
    deck = Deck()
    table.deal_flop(deck)
    deck.deal(47)

    original_deck_count = len(deck.deck)

    with pytest.raises(ValueError):
        table.deal_turn(deck)

    assert len(deck.deck) == original_deck_count
    assert len(table.community_cards) == 3
    assert len(table.burn_cards) == 1

def test_deal_river(table):
    deck = Deck()
    table.deal_flop(deck)
    table.deal_turn(deck)

    original_deck_count = len(deck.deck)
    original_burn_count = len(table.burn_cards)

    table.deal_river(deck)

    assert len(table.community_cards) == 5
    assert len(table.burn_cards) == original_burn_count + 1
    assert len(deck.deck) == original_deck_count - 2


def test_deal_river_cards_are_unique(table):
    deck = Deck()
    table.deal_flop(deck)
    table.deal_turn(deck)
    table.deal_river(deck)

    all_cards = (
        table.community_cards
        + table.burn_cards
    )

    assert len(all_cards) == len(set(all_cards))


def test_deal_river_requires_active_hand(table):
    deck = Deck()

    with pytest.raises(ValueError):
        table.deal_river(deck)


def test_deal_river_requires_four_community_cards(table):
    deck = Deck()
    table.state = TableState.IN_PROGRESS

    with pytest.raises(ValueError):
        table.deal_river(deck)


def test_deal_river_rejects_invalid_deck(table):
    table.state = TableState.IN_PROGRESS
    table.community_cards = [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.KING, Suit.SPADES),
        Card(Rank.QUEEN, Suit.SPADES),
        Card(Rank.JACK, Suit.SPADES),
    ]

    with pytest.raises(TypeError):
        table.deal_river("not a deck")


def test_deal_river_rejects_insufficient_deck(table):
    deck = Deck()
    table.deal_flop(deck)
    table.deal_turn(deck)
    deck.deal(45)  # Leaves one card

    original_deck_count = len(deck.deck)

    with pytest.raises(ValueError):
        table.deal_river(deck)

    assert len(deck.deck) == original_deck_count
    assert len(table.community_cards) == 4
    assert len(table.burn_cards) == 2


def test_deal_river_cannot_be_dealt_twice(table):
    deck = Deck()
    table.deal_flop(deck)
    table.deal_turn(deck)
    table.deal_river(deck)

    with pytest.raises(ValueError):
        table.deal_river(deck)

    assert len(table.community_cards) == 5
