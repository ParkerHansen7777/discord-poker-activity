
import pytest
from dataclasses import FrozenInstanceError

from poker_bot.game.card import Card, Rank, Suit


def test_card_creation():
    card = Card(Rank.ACE, Suit.SPADES)

    assert card.rank == Rank.ACE
    assert card.suit == Suit.SPADES


@pytest.mark.parametrize("rank", list(Rank))
def test_card_accepts_all_ranks(rank):
    card = Card(rank, Suit.HEARTS)

    assert card.rank == rank


@pytest.mark.parametrize("suit", list(Suit))
def test_card_accepts_all_suits(suit):
    card = Card(Rank.ACE, suit)

    assert card.suit == suit


def test_card_rejects_invalid_rank():
    with pytest.raises(ValueError, match="Card suit or rank are invalid"):
        Card(15, Suit.SPADES)


def test_card_rejects_invalid_suit():
    with pytest.raises(ValueError, match="Card suit or rank are invalid"):
        Card(Rank.ACE, "SPADES")


def test_card_rejects_invalid_rank_and_suit():
    with pytest.raises(ValueError, match="Card suit or rank are invalid"):
        Card(15, "SPADES")


def test_card_is_immutable():
    card = Card(Rank.ACE, Suit.SPADES)

    with pytest.raises(FrozenInstanceError):
        card.rank = Rank.KING


def test_card_string_representation():
    card = Card(Rank.ACE, Suit.SPADES)

    assert str(card) == "Ace of Spades"


def test_different_cards_are_not_equal():
    first = Card(Rank.ACE, Suit.SPADES)
    second = Card(Rank.KING, Suit.SPADES)

    assert first != second


def test_identical_cards_are_equal():
    first = Card(Rank.ACE, Suit.SPADES)
    second = Card(Rank.ACE, Suit.SPADES)

    assert first == second
