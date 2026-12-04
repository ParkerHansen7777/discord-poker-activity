
import pytest

from poker_bot.game.card import Card, Rank, Suit
from poker_bot.game.deck import Deck


def test_deck_initializes_with_52_cards():
    deck = Deck()

    assert deck.remaining == 52
    assert len(deck.deck) == 52


def test_deck_contains_every_unique_card():
    deck = Deck()

    expected_cards = {
        Card(rank, suit)
        for suit in Suit
        for rank in Rank
    }

    assert set(deck.deck) == expected_cards
    assert len(set(deck.deck)) == 52


def test_shuffle_preserves_all_cards(monkeypatch):
    deck = Deck()
    original_cards = set(deck.deck)

    def reverse_cards(cards):
        cards.reverse()

    monkeypatch.setattr(
        "poker_bot.game.deck.random.shuffle",
        reverse_cards
    )

    deck.shuffle()

    assert set(deck.deck) == original_cards
    assert deck.remaining == 52


def test_shuffle_changes_card_order(monkeypatch):
    deck = Deck()
    original_order = deck.deck.copy()

    monkeypatch.setattr(
        "poker_bot.game.deck.random.shuffle",
        lambda cards: cards.reverse()
    )

    deck.shuffle()

    assert deck.deck == original_order[::-1]


def test_multiple_shuffles_allowed_before_dealing(monkeypatch):
    deck = Deck()

    monkeypatch.setattr(
        "poker_bot.game.deck.random.shuffle",
        lambda cards: None
    )

    deck.shuffle()
    deck.shuffle()

    assert deck.remaining == 52


def test_deal_defaults_to_one_card():
    deck = Deck()

    dealt_cards = deck.deal()

    assert len(dealt_cards) == 1
    assert isinstance(dealt_cards[0], Card)
    assert deck.remaining == 51


def test_deal_multiple_cards():
    deck = Deck()

    dealt_cards = deck.deal(5)

    assert len(dealt_cards) == 5
    assert all(isinstance(card, Card) for card in dealt_cards)
    assert deck.remaining == 47


def test_deal_returns_unique_cards():
    deck = Deck()

    dealt_cards = deck.deal(10)

    assert len(set(dealt_cards)) == 10


def test_cards_cannot_be_dealt_twice():
    deck = Deck()

    first_hand = deck.deal(5)
    second_hand = deck.deal(5)

    assert set(first_hand).isdisjoint(set(second_hand))
    assert len(first_hand + second_hand) == 10
    assert len(set(first_hand + second_hand)) == 10


def test_remaining_decreases_after_multiple_deals():
    deck = Deck()

    deck.deal(2)
    assert deck.remaining == 50

    deck.deal(3)
    assert deck.remaining == 47

    deck.deal(2)
    assert deck.remaining == 45


@pytest.mark.parametrize(
    "count",
    [True, False, 1.5, "2", None]
)
def test_deal_rejects_non_integer_count(count):
    deck = Deck()

    with pytest.raises(TypeError):
        deck.deal(count)

    assert deck.remaining == 52


@pytest.mark.parametrize("count", [0, -1, -10])
def test_deal_rejects_non_positive_count(count):
    deck = Deck()

    with pytest.raises(ValueError):
        deck.deal(count)

    assert deck.remaining == 52


def test_deal_rejects_count_greater_than_remaining():
    deck = Deck()
    deck.deal(50)

    remaining_before = deck.remaining
    cards_before = deck.deck.copy()

    with pytest.raises(ValueError, match="Not enough cards remaining"):
        deck.deal(3)

    assert deck.remaining == remaining_before
    assert deck.deck == cards_before


def test_deal_all_remaining_cards():
    deck = Deck()

    dealt_cards = deck.deal(52)

    assert len(dealt_cards) == 52
    assert len(set(dealt_cards)) == 52
    assert deck.remaining == 0


def test_shuffle_rejected_after_dealing():
    deck = Deck()
    deck.deal(1)

    with pytest.raises(ValueError, match="cards already dealt"):
        deck.shuffle()


def test_reset_restores_all_52_cards():
    deck = Deck()
    deck.deal(10)

    deck.reset()

    assert deck.remaining == 52
    assert len(set(deck.deck)) == 52

    expected_cards = {
        Card(rank, suit)
        for suit in Suit
        for rank in Rank
    }

    assert set(deck.deck) == expected_cards


def test_reset_allows_shuffling_again(monkeypatch):
    deck = Deck()
    deck.deal(5)

    deck.reset()

    monkeypatch.setattr(
        "poker_bot.game.deck.random.shuffle",
        lambda cards: cards.reverse()
    )

    deck.shuffle()

    assert deck.remaining == 52


def test_reset_allows_dealing_again():
    deck = Deck()

    first_hand = deck.deal(5)
    deck.reset()
    second_hand = deck.deal(5)

    assert len(first_hand) == 5
    assert len(second_hand) == 5
    assert deck.remaining == 47
