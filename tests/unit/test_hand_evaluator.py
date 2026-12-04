import pytest

from poker_bot.game.card import Card, Rank, Suit
from poker_bot.game.hand_evaluator import HandEvaluator


@pytest.fixture
def evaluator():
    return HandEvaluator()


@pytest.fixture
def five_cards():
    return [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.KING, Suit.SPADES),
        Card(Rank.QUEEN, Suit.SPADES),
        Card(Rank.JACK, Suit.SPADES),
        Card(Rank.TEN, Suit.SPADES),
    ]


def test_evaluate_accepts_five_cards(evaluator, five_cards):
    assert evaluator.evaluate(five_cards) is None


def test_evaluate_accepts_six_cards(evaluator, five_cards):
    cards = five_cards + [Card(Rank.TWO, Suit.HEARTS)]

    assert evaluator.evaluate(cards) is None


def test_evaluate_accepts_seven_cards(evaluator, five_cards):
    cards = five_cards + [
        Card(Rank.TWO, Suit.HEARTS),
        Card(Rank.THREE, Suit.CLUBS),
    ]

    assert evaluator.evaluate(cards) is None


@pytest.mark.parametrize("cards", ["cards", 123, None, {}, set()])
def test_evaluate_rejects_invalid_input_type(evaluator, cards):
    with pytest.raises(TypeError, match="tuple or list"):
        evaluator.evaluate(cards)


@pytest.mark.parametrize("count", [0, 1, 2, 3, 4])
def test_evaluate_rejects_fewer_than_five_cards(evaluator, count):
    available_cards = [
        Card(Rank.TWO, Suit.SPADES),
        Card(Rank.THREE, Suit.SPADES),
        Card(Rank.FOUR, Suit.SPADES),
        Card(Rank.FIVE, Suit.SPADES),
    ]

    cards = available_cards[:count]

    with pytest.raises(ValueError, match="between 5-7"):
        evaluator.evaluate(cards)


def test_evaluate_rejects_more_than_seven_cards(evaluator):
    cards = [
        Card(rank, suit)
        for suit in Suit
        for rank in Rank
    ][:8]

    with pytest.raises(ValueError, match="between 5-7"):
        evaluator.evaluate(cards)


def test_evaluate_rejects_non_card_items(evaluator, five_cards):
    cards = five_cards.copy()
    cards[0] = "Ace of Spades"

    with pytest.raises(TypeError, match="only contain Cards"):
        evaluator.evaluate(cards)


def test_evaluate_rejects_duplicate_cards(evaluator, five_cards):
    cards = five_cards.copy()
    cards[4] = cards[0]

    with pytest.raises(ValueError, match="duplicate cards"):
        evaluator.evaluate(cards)


def test_evaluate_accepts_tuple(evaluator, five_cards):
    assert evaluator.evaluate(tuple(five_cards)) is None


def test_evaluate_does_not_modify_input(evaluator, five_cards):
    original_cards = five_cards.copy()

    evaluator.evaluate(five_cards)

    assert five_cards == original_cards
