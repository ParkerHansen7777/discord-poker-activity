
import pytest

from poker_bot.game.card import Card, Rank, Suit
from poker_bot.game.hand_evaluator import (
    HandEvaluator,
    HandCategory,
    HandValue,
)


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


# ============================================================
# HAND VALUE
# ============================================================

def test_hand_value_comparison_uses_category():
    straight_flush = HandValue(HandCategory.STRAIGHT_FLUSH, (5,))
    four_of_a_kind = HandValue(HandCategory.FOUR_OF_A_KIND, (14, 13))

    assert straight_flush > four_of_a_kind


def test_hand_value_comparison_uses_tiebreakers():
    higher = HandValue(HandCategory.STRAIGHT_FLUSH, (13,))
    lower = HandValue(HandCategory.STRAIGHT_FLUSH, (12,))

    assert higher > lower


def test_hand_value_equal_hands_are_equal():
    hand_one = HandValue(HandCategory.HIGH_CARD, (14, 13, 12, 11, 9))
    hand_two = HandValue(HandCategory.HIGH_CARD, (14, 13, 12, 11, 9))

    assert hand_one == hand_two


def test_hand_value_detects_royal_flush_display_name():
    hand = HandValue(HandCategory.STRAIGHT_FLUSH, (14,))

    assert hand.display_name == "Royal Flush"


def test_hand_value_returns_category_display_name():
    hand = HandValue(HandCategory.FOUR_OF_A_KIND, (13, 14))

    assert hand.display_name == "Four Of A Kind"


# ============================================================
# INPUT VALIDATION
# ============================================================

def test_evaluate_accepts_five_cards(evaluator, five_cards):
    result = evaluator.evaluate(five_cards)

    assert isinstance(result, HandValue)


def test_evaluate_accepts_six_cards(evaluator, five_cards):
    cards = five_cards + [Card(Rank.TWO, Suit.HEARTS)]

    result = evaluator.evaluate(cards)

    assert isinstance(result, HandValue)


def test_evaluate_accepts_seven_cards(evaluator, five_cards):
    cards = five_cards + [
        Card(Rank.TWO, Suit.HEARTS),
        Card(Rank.THREE, Suit.CLUBS),
    ]

    result = evaluator.evaluate(cards)

    assert isinstance(result, HandValue)


def test_evaluate_accepts_tuple(evaluator, five_cards):
    result = evaluator.evaluate(tuple(five_cards))

    assert isinstance(result, HandValue)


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

    with pytest.raises(ValueError, match="between 5-7"):
        evaluator.evaluate(available_cards[:count])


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


def test_evaluate_does_not_modify_input(evaluator, five_cards):
    original_cards = five_cards.copy()

    evaluator.evaluate(five_cards)

    assert five_cards == original_cards


# ============================================================
# STRAIGHT HELPER
# ============================================================

@pytest.mark.parametrize(
    "ranks, expected",
    [
        ([2, 3, 4, 5, 6], 6),
        ([8, 9, 10, 11, 12], 12),
        ([10, 11, 12, 13, 14], 14),
        ([14, 2, 3, 4, 5], 5),
        ([5, 4, 3, 2, 14], 5),
        ([2, 3, 4, 5, 7], None),
        ([2, 3, 4, 5, 5], None),
        ([2, 3, 4, 5, 8], None),
        ([14, 13, 11, 10, 9], None),
    ],
)
def test_get_straight_high_card(ranks, expected):
    assert HandEvaluator._get_straight_high_card(ranks) == expected


def test_straight_detection_does_not_modify_input():
    ranks = [14, 2, 3, 4, 5]
    original = ranks.copy()

    HandEvaluator._get_straight_high_card(ranks)

    assert ranks == original


@pytest.mark.parametrize(
    "ranks",
    [
        [2, 3, 4, 5],
        [2, 3, 4, 5, 6, 7],
    ],
)
def test_straight_detection_rejects_wrong_number_of_ranks(ranks):
    with pytest.raises(ValueError, match="exactly 5"):
        HandEvaluator._get_straight_high_card(ranks)


# ============================================================
# FLUSH HELPER
# ============================================================

@pytest.mark.parametrize("suit", list(Suit))
def test_is_flush_returns_true_for_same_suit(suit):
    cards = [
        Card(Rank.TWO, suit),
        Card(Rank.FOUR, suit),
        Card(Rank.SIX, suit),
        Card(Rank.EIGHT, suit),
        Card(Rank.TEN, suit),
    ]

    assert HandEvaluator._is_flush(cards) is True


def test_is_flush_returns_false_for_mixed_suits():
    cards = [
        Card(Rank.TWO, Suit.HEARTS),
        Card(Rank.FOUR, Suit.HEARTS),
        Card(Rank.SIX, Suit.HEARTS),
        Card(Rank.EIGHT, Suit.HEARTS),
        Card(Rank.TEN, Suit.SPADES),
    ]

    assert HandEvaluator._is_flush(cards) is False


@pytest.mark.parametrize("count", [0, 1, 4, 6, 7])
def test_is_flush_rejects_invalid_card_count(count):
    available_cards = [
        Card(Rank.TWO, Suit.SPADES),
        Card(Rank.THREE, Suit.SPADES),
        Card(Rank.FOUR, Suit.SPADES),
        Card(Rank.FIVE, Suit.SPADES),
        Card(Rank.SIX, Suit.SPADES),
        Card(Rank.SEVEN, Suit.SPADES),
        Card(Rank.EIGHT, Suit.SPADES),
    ]

    with pytest.raises(ValueError, match="exactly 5"):
        HandEvaluator._is_flush(available_cards[:count])


# ============================================================
# RANK COUNTS
# ============================================================

def test_get_rank_counts_counts_each_rank():
    cards = [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.KING, Suit.SPADES),
        Card(Rank.QUEEN, Suit.SPADES),
        Card(Rank.JACK, Suit.SPADES),
        Card(Rank.TEN, Suit.SPADES),
    ]

    assert HandEvaluator._get_rank_counts(cards) == {
        Rank.ACE: 1,
        Rank.KING: 1,
        Rank.QUEEN: 1,
        Rank.JACK: 1,
        Rank.TEN: 1,
    }


def test_get_rank_counts_counts_pairs():
    cards = [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.ACE, Suit.HEARTS),
        Card(Rank.KING, Suit.SPADES),
        Card(Rank.KING, Suit.HEARTS),
        Card(Rank.TEN, Suit.CLUBS),
    ]

    assert HandEvaluator._get_rank_counts(cards) == {
        Rank.ACE: 2,
        Rank.KING: 2,
        Rank.TEN: 1,
    }


def test_get_rank_counts_counts_three_of_a_kind():
    cards = [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.ACE, Suit.HEARTS),
        Card(Rank.ACE, Suit.DIAMONDS),
        Card(Rank.KING, Suit.SPADES),
        Card(Rank.TEN, Suit.CLUBS),
    ]

    assert HandEvaluator._get_rank_counts(cards) == {
        Rank.ACE: 3,
        Rank.KING: 1,
        Rank.TEN: 1,
    }


def test_get_rank_counts_counts_full_house():
    cards = [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.ACE, Suit.HEARTS),
        Card(Rank.ACE, Suit.DIAMONDS),
        Card(Rank.SEVEN, Suit.SPADES),
        Card(Rank.SEVEN, Suit.HEARTS),
    ]

    assert HandEvaluator._get_rank_counts(cards) == {
        Rank.ACE: 3,
        Rank.SEVEN: 2,
    }


# ============================================================
# STRAIGHT FLUSH
# ============================================================

def test_evaluate_five_detects_straight_flush():
    cards = [
        Card(Rank.NINE, Suit.SPADES),
        Card(Rank.TEN, Suit.SPADES),
        Card(Rank.JACK, Suit.SPADES),
        Card(Rank.QUEEN, Suit.SPADES),
        Card(Rank.KING, Suit.SPADES),
    ]

    assert HandEvaluator._evaluate_five(cards) == HandValue(
        HandCategory.STRAIGHT_FLUSH,
        (13,),
    )


def test_evaluate_five_detects_royal_flush():
    cards = [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.KING, Suit.SPADES),
        Card(Rank.QUEEN, Suit.SPADES),
        Card(Rank.JACK, Suit.SPADES),
        Card(Rank.TEN, Suit.SPADES),
    ]

    result = HandEvaluator._evaluate_five(cards)

    assert result == HandValue(HandCategory.STRAIGHT_FLUSH, (14,))
    assert result.display_name == "Royal Flush"


def test_evaluate_five_detects_ace_low_straight_flush():
    cards = [
        Card(Rank.ACE, Suit.HEARTS),
        Card(Rank.TWO, Suit.HEARTS),
        Card(Rank.THREE, Suit.HEARTS),
        Card(Rank.FOUR, Suit.HEARTS),
        Card(Rank.FIVE, Suit.HEARTS),
    ]

    assert HandEvaluator._evaluate_five(cards) == HandValue(
        HandCategory.STRAIGHT_FLUSH,
        (5,),
    )


# ============================================================
# FOUR OF A KIND
# ============================================================

def test_evaluate_five_detects_four_of_a_kind():
    cards = [
        Card(Rank.KING, Suit.SPADES),
        Card(Rank.KING, Suit.HEARTS),
        Card(Rank.KING, Suit.DIAMONDS),
        Card(Rank.KING, Suit.CLUBS),
        Card(Rank.SEVEN, Suit.SPADES),
    ]

    assert HandEvaluator._evaluate_five(cards) == HandValue(
        HandCategory.FOUR_OF_A_KIND,
        (13, 7),
    )


def test_four_of_a_kind_uses_kicker():
    cards = [
        Card(Rank.TWO, Suit.SPADES),
        Card(Rank.TWO, Suit.HEARTS),
        Card(Rank.TWO, Suit.DIAMONDS),
        Card(Rank.TWO, Suit.CLUBS),
        Card(Rank.ACE, Suit.SPADES),
    ]

    result = HandEvaluator._evaluate_five(cards)

    assert result.tiebreakers == (2, 14)


def test_four_of_a_kind_comparison_uses_kicker():
    ace_kicker = HandValue(HandCategory.FOUR_OF_A_KIND, (13, 14))
    queen_kicker = HandValue(HandCategory.FOUR_OF_A_KIND, (13, 12))

    assert ace_kicker > queen_kicker


# ============================================================
# FULL HOUSE
# ============================================================

def test_evaluate_five_detects_full_house():
    cards = [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.ACE, Suit.HEARTS),
        Card(Rank.ACE, Suit.DIAMONDS),
        Card(Rank.KING, Suit.SPADES),
        Card(Rank.KING, Suit.HEARTS),
    ]

    assert HandEvaluator._evaluate_five(cards) == HandValue(
        HandCategory.FULL_HOUSE,
        (14, 13),
    )


def test_full_house_comparison_uses_three_of_a_kind_rank():
    kings_full = HandValue(HandCategory.FULL_HOUSE, (13, 2))
    queens_full = HandValue(HandCategory.FULL_HOUSE, (12, 14))

    assert kings_full > queens_full


def test_full_house_comparison_uses_pair_rank():
    aces_full_of_kings = HandValue(HandCategory.FULL_HOUSE, (14, 13))
    aces_full_of_queens = HandValue(HandCategory.FULL_HOUSE, (14, 12))

    assert aces_full_of_kings > aces_full_of_queens


# ============================================================
# FLUSH
# ============================================================

def test_evaluate_five_detects_flush():
    cards = [
        Card(Rank.ACE, Suit.HEARTS),
        Card(Rank.JACK, Suit.HEARTS),
        Card(Rank.EIGHT, Suit.HEARTS),
        Card(Rank.FIVE, Suit.HEARTS),
        Card(Rank.TWO, Suit.HEARTS),
    ]

    assert HandEvaluator._evaluate_five(cards) == HandValue(
        HandCategory.FLUSH,
        (14, 11, 8, 5, 2),
    )


def test_flush_comparison_uses_highest_card():
    ace_high = HandValue(HandCategory.FLUSH, (14, 10, 8, 5, 2))
    king_high = HandValue(HandCategory.FLUSH, (13, 12, 9, 6, 3))

    assert ace_high > king_high


def test_flush_comparison_uses_next_highest_card():
    first = HandValue(HandCategory.FLUSH, (14, 11, 8, 5, 2))
    second = HandValue(HandCategory.FLUSH, (14, 10, 9, 6, 3))

    assert first > second


def test_straight_flush_is_not_classified_as_flush():
    cards = [
        Card(Rank.NINE, Suit.SPADES),
        Card(Rank.TEN, Suit.SPADES),
        Card(Rank.JACK, Suit.SPADES),
        Card(Rank.QUEEN, Suit.SPADES),
        Card(Rank.KING, Suit.SPADES),
    ]

    result = HandEvaluator._evaluate_five(cards)

    assert result.category == HandCategory.STRAIGHT_FLUSH


# ============================================================
# STRAIGHT
# ============================================================

def test_evaluate_five_detects_straight():
    cards = [
        Card(Rank.SIX, Suit.SPADES),
        Card(Rank.FIVE, Suit.HEARTS),
        Card(Rank.FOUR, Suit.DIAMONDS),
        Card(Rank.THREE, Suit.CLUBS),
        Card(Rank.TWO, Suit.SPADES),
    ]

    assert HandEvaluator._evaluate_five(cards) == HandValue(
        HandCategory.STRAIGHT,
        (6,),
    )


def test_evaluate_five_detects_ace_high_straight():
    cards = [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.KING, Suit.HEARTS),
        Card(Rank.QUEEN, Suit.DIAMONDS),
        Card(Rank.JACK, Suit.CLUBS),
        Card(Rank.TEN, Suit.SPADES),
    ]

    assert HandEvaluator._evaluate_five(cards) == HandValue(
        HandCategory.STRAIGHT,
        (14,),
    )


def test_evaluate_five_detects_wheel_straight():
    cards = [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.TWO, Suit.HEARTS),
        Card(Rank.THREE, Suit.DIAMONDS),
        Card(Rank.FOUR, Suit.CLUBS),
        Card(Rank.FIVE, Suit.SPADES),
    ]

    assert HandEvaluator._evaluate_five(cards) == HandValue(
        HandCategory.STRAIGHT,
        (5,),
    )


def test_evaluate_five_detects_high_card_instead_of_straight():
    cards = [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.KING, Suit.HEARTS),
        Card(Rank.QUEEN, Suit.DIAMONDS),
        Card(Rank.JACK, Suit.CLUBS),
        Card(Rank.NINE, Suit.SPADES),
    ]

    assert HandEvaluator._evaluate_five(cards) == HandValue(
        HandCategory.HIGH_CARD,
        (14, 13, 12, 11, 9),
    )


def test_straight_comparison_uses_high_card():
    king_high = HandValue(HandCategory.STRAIGHT, (13,))
    six_high = HandValue(HandCategory.STRAIGHT, (6,))

    assert king_high > six_high


# ============================================================
# THREE OF A KIND
# ============================================================

def test_evaluate_five_detects_three_of_a_kind():
    cards = [
        Card(Rank.QUEEN, Suit.SPADES),
        Card(Rank.QUEEN, Suit.HEARTS),
        Card(Rank.QUEEN, Suit.DIAMONDS),
        Card(Rank.ACE, Suit.CLUBS),
        Card(Rank.SEVEN, Suit.SPADES),
    ]

    assert HandEvaluator._evaluate_five(cards) == HandValue(
        HandCategory.THREE_OF_A_KIND,
        (12, 14, 7),
    )


def test_three_of_a_kind_comparison_uses_trip_rank():
    kings = HandValue(HandCategory.THREE_OF_A_KIND, (13, 5, 2))
    queens = HandValue(HandCategory.THREE_OF_A_KIND, (12, 14, 10))

    assert kings > queens


def test_three_of_a_kind_comparison_uses_first_kicker():
    first = HandValue(HandCategory.THREE_OF_A_KIND, (10, 14, 5))
    second = HandValue(HandCategory.THREE_OF_A_KIND, (10, 13, 12))

    assert first > second


def test_three_of_a_kind_comparison_uses_second_kicker():
    first = HandValue(HandCategory.THREE_OF_A_KIND, (10, 14, 9))
    second = HandValue(HandCategory.THREE_OF_A_KIND, (10, 14, 8))

    assert first > second


def test_three_of_a_kind_kickers_are_sorted_descending():
    cards = [
        Card(Rank.QUEEN, Suit.SPADES),
        Card(Rank.QUEEN, Suit.HEARTS),
        Card(Rank.QUEEN, Suit.DIAMONDS),
        Card(Rank.SEVEN, Suit.CLUBS),
        Card(Rank.ACE, Suit.SPADES),
    ]

    result = HandEvaluator._evaluate_five(cards)

    assert result.tiebreakers == (12, 14, 7)


def test_full_house_is_not_classified_as_three_of_a_kind():
    cards = [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.ACE, Suit.HEARTS),
        Card(Rank.ACE, Suit.DIAMONDS),
        Card(Rank.KING, Suit.SPADES),
        Card(Rank.KING, Suit.HEARTS),
    ]

    result = HandEvaluator._evaluate_five(cards)

    assert result.category == HandCategory.FULL_HOUSE


# ============================================================
# TWO PAIR
# ============================================================

def test_evaluate_five_detects_two_pair():
    cards = [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.ACE, Suit.HEARTS),
        Card(Rank.KING, Suit.DIAMONDS),
        Card(Rank.KING, Suit.CLUBS),
        Card(Rank.SEVEN, Suit.SPADES),
    ]

    assert HandEvaluator._evaluate_five(cards) == HandValue(
        HandCategory.TWO_PAIR,
        (14, 13, 7),
    )


def test_two_pair_comparison_uses_higher_pair():
    first = HandValue(HandCategory.TWO_PAIR, (14, 2, 3))
    second = HandValue(HandCategory.TWO_PAIR, (13, 12, 14))

    assert first > second


def test_two_pair_comparison_uses_lower_pair():
    first = HandValue(HandCategory.TWO_PAIR, (14, 12, 7))
    second = HandValue(HandCategory.TWO_PAIR, (14, 11, 14))

    assert first > second


def test_two_pair_comparison_uses_kicker():
    first = HandValue(HandCategory.TWO_PAIR, (14, 13, 9))
    second = HandValue(HandCategory.TWO_PAIR, (14, 13, 8))

    assert first > second


def test_two_pair_pairs_are_sorted_descending():
    cards = [
        Card(Rank.KING, Suit.SPADES),
        Card(Rank.KING, Suit.HEARTS),
        Card(Rank.ACE, Suit.DIAMONDS),
        Card(Rank.ACE, Suit.CLUBS),
        Card(Rank.SEVEN, Suit.SPADES),
    ]

    result = HandEvaluator._evaluate_five(cards)

    assert result.tiebreakers == (14, 13, 7)


def test_full_house_is_not_classified_as_two_pair():
    cards = [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.ACE, Suit.HEARTS),
        Card(Rank.ACE, Suit.DIAMONDS),
        Card(Rank.KING, Suit.SPADES),
        Card(Rank.KING, Suit.HEARTS),
    ]

    assert HandEvaluator._evaluate_five(cards).category == HandCategory.FULL_HOUSE


def test_three_of_a_kind_is_not_classified_as_two_pair():
    cards = [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.ACE, Suit.HEARTS),
        Card(Rank.ACE, Suit.DIAMONDS),
        Card(Rank.KING, Suit.SPADES),
        Card(Rank.SEVEN, Suit.HEARTS),
    ]

    assert HandEvaluator._evaluate_five(cards).category == HandCategory.THREE_OF_A_KIND


# ============================================================
# ONE PAIR
# ============================================================

def test_evaluate_five_detects_one_pair():
    cards = [
        Card(Rank.KING, Suit.SPADES),
        Card(Rank.KING, Suit.HEARTS),
        Card(Rank.ACE, Suit.DIAMONDS),
        Card(Rank.NINE, Suit.CLUBS),
        Card(Rank.FOUR, Suit.SPADES),
    ]

    assert HandEvaluator._evaluate_five(cards) == HandValue(
        HandCategory.ONE_PAIR,
        (13, 14, 9, 4),
    )


def test_one_pair_kickers_are_sorted_descending():
    cards = [
        Card(Rank.EIGHT, Suit.SPADES),
        Card(Rank.EIGHT, Suit.HEARTS),
        Card(Rank.THREE, Suit.DIAMONDS),
        Card(Rank.ACE, Suit.CLUBS),
        Card(Rank.TEN, Suit.SPADES),
    ]

    result = HandEvaluator._evaluate_five(cards)

    assert result.tiebreakers == (8, 14, 10, 3)


def test_one_pair_higher_pair_wins():
    lower_pair = HandValue(HandCategory.ONE_PAIR, (10, 14, 9, 7))
    higher_pair = HandValue(HandCategory.ONE_PAIR, (11, 14, 9, 7))

    assert higher_pair > lower_pair


def test_one_pair_first_kicker_breaks_tie():
    hand_one = HandValue(HandCategory.ONE_PAIR, (10, 14, 9, 7))
    hand_two = HandValue(HandCategory.ONE_PAIR, (10, 13, 9, 7))

    assert hand_one > hand_two


def test_one_pair_second_kicker_breaks_tie():
    hand_one = HandValue(HandCategory.ONE_PAIR, (10, 14, 9, 7))
    hand_two = HandValue(HandCategory.ONE_PAIR, (10, 14, 8, 7))

    assert hand_one > hand_two


def test_one_pair_third_kicker_breaks_tie():
    hand_one = HandValue(HandCategory.ONE_PAIR, (10, 14, 9, 7))
    hand_two = HandValue(HandCategory.ONE_PAIR, (10, 14, 9, 6))

    assert hand_one > hand_two


def test_two_pair_is_not_classified_as_one_pair():
    cards = [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.ACE, Suit.HEARTS),
        Card(Rank.KING, Suit.DIAMONDS),
        Card(Rank.KING, Suit.CLUBS),
        Card(Rank.SEVEN, Suit.SPADES),
    ]

    assert HandEvaluator._evaluate_five(cards).category == HandCategory.TWO_PAIR


# ============================================================
# HIGH CARD
# ============================================================

def test_evaluate_five_detects_high_card():
    cards = [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.JACK, Suit.HEARTS),
        Card(Rank.NINE, Suit.DIAMONDS),
        Card(Rank.FIVE, Suit.CLUBS),
        Card(Rank.TWO, Suit.SPADES),
    ]

    assert HandEvaluator._evaluate_five(cards) == HandValue(
        HandCategory.HIGH_CARD,
        (14, 11, 9, 5, 2),
    )


def test_high_card_ranks_are_sorted_descending():
    cards = [
        Card(Rank.FOUR, Suit.SPADES),
        Card(Rank.ACE, Suit.HEARTS),
        Card(Rank.SEVEN, Suit.DIAMONDS),
        Card(Rank.KING, Suit.CLUBS),
        Card(Rank.NINE, Suit.SPADES),
    ]

    result = HandEvaluator._evaluate_five(cards)

    assert result.tiebreakers == (14, 13, 9, 7, 4)


def test_high_card_first_rank_breaks_tie():
    hand_one = HandValue(HandCategory.HIGH_CARD, (14, 13, 12, 11, 9))
    hand_two = HandValue(HandCategory.HIGH_CARD, (13, 12, 11, 10, 9))

    assert hand_one > hand_two


def test_high_card_fifth_rank_breaks_tie():
    hand_one = HandValue(HandCategory.HIGH_CARD, (14, 13, 12, 11, 9))
    hand_two = HandValue(HandCategory.HIGH_CARD, (14, 13, 12, 11, 8))

    assert hand_one > hand_two


def test_equal_high_card_hands_tie():
    hand_one = HandValue(HandCategory.HIGH_CARD, (14, 13, 12, 11, 9))
    hand_two = HandValue(HandCategory.HIGH_CARD, (14, 13, 12, 11, 9))

    assert hand_one == hand_two


# ============================================================
# EVALUATE: FIVE CARDS
# ============================================================

def test_evaluate_five_cards_returns_correct_hand(evaluator):
    cards = [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.KING, Suit.HEARTS),
        Card(Rank.QUEEN, Suit.DIAMONDS),
        Card(Rank.JACK, Suit.CLUBS),
        Card(Rank.NINE, Suit.SPADES),
    ]

    assert evaluator.evaluate(cards) == HandValue(
        HandCategory.HIGH_CARD,
        (14, 13, 12, 11, 9),
    )


# ============================================================
# EVALUATE: SIX CARDS
# ============================================================

def test_evaluate_six_cards_selects_best_five(evaluator):
    cards = [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.KING, Suit.SPADES),
        Card(Rank.QUEEN, Suit.SPADES),
        Card(Rank.JACK, Suit.SPADES),
        Card(Rank.TEN, Suit.SPADES),
        Card(Rank.TWO, Suit.HEARTS),
    ]

    assert evaluator.evaluate(cards) == HandValue(
        HandCategory.STRAIGHT_FLUSH,
        (14,),
    )


def test_evaluate_six_cards_chooses_stronger_category(evaluator):
    cards = [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.ACE, Suit.HEARTS),
        Card(Rank.ACE, Suit.DIAMONDS),
        Card(Rank.KING, Suit.SPADES),
        Card(Rank.KING, Suit.HEARTS),
        Card(Rank.TWO, Suit.CLUBS),
    ]

    assert evaluator.evaluate(cards) == HandValue(
        HandCategory.FULL_HOUSE,
        (14, 13),
    )


def test_evaluate_six_cards_selects_best_kickers(evaluator):
    cards = [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.ACE, Suit.HEARTS),
        Card(Rank.KING, Suit.DIAMONDS),
        Card(Rank.QUEEN, Suit.CLUBS),
        Card(Rank.JACK, Suit.SPADES),
        Card(Rank.TWO, Suit.HEARTS),
    ]

    assert evaluator.evaluate(cards) == HandValue(
        HandCategory.ONE_PAIR,
        (14, 13, 12, 11),
    )


# ============================================================
# EVALUATE: SEVEN CARDS
# ============================================================

def test_evaluate_seven_cards_selects_best_five(evaluator):
    cards = [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.KING, Suit.SPADES),
        Card(Rank.QUEEN, Suit.SPADES),
        Card(Rank.JACK, Suit.SPADES),
        Card(Rank.TEN, Suit.SPADES),
        Card(Rank.TWO, Suit.HEARTS),
        Card(Rank.THREE, Suit.DIAMONDS),
    ]

    assert evaluator.evaluate(cards) == HandValue(
        HandCategory.STRAIGHT_FLUSH,
        (14,),
    )


def test_evaluate_seven_cards_selects_best_two_pair(evaluator):
    cards = [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.ACE, Suit.HEARTS),
        Card(Rank.KING, Suit.DIAMONDS),
        Card(Rank.KING, Suit.CLUBS),
        Card(Rank.QUEEN, Suit.SPADES),
        Card(Rank.QUEEN, Suit.HEARTS),
        Card(Rank.TWO, Suit.DIAMONDS),
    ]

    assert evaluator.evaluate(cards) == HandValue(
        HandCategory.TWO_PAIR,
        (14, 13, 12),
    )


def test_evaluate_seven_cards_selects_best_straight(evaluator):
    cards = [
        Card(Rank.TWO, Suit.SPADES),
        Card(Rank.THREE, Suit.HEARTS),
        Card(Rank.FOUR, Suit.DIAMONDS),
        Card(Rank.FIVE, Suit.CLUBS),
        Card(Rank.SIX, Suit.SPADES),
        Card(Rank.KING, Suit.HEARTS),
        Card(Rank.ACE, Suit.DIAMONDS),
    ]

    assert evaluator.evaluate(cards) == HandValue(
        HandCategory.STRAIGHT,
        (6,),
    )


def test_evaluate_seven_cards_uses_best_kickers(evaluator):
    cards = [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.ACE, Suit.HEARTS),
        Card(Rank.KING, Suit.DIAMONDS),
        Card(Rank.QUEEN, Suit.CLUBS),
        Card(Rank.JACK, Suit.SPADES),
        Card(Rank.EIGHT, Suit.HEARTS),
        Card(Rank.TWO, Suit.DIAMONDS),
    ]

    assert evaluator.evaluate(cards) == HandValue(
        HandCategory.ONE_PAIR,
        (14, 13, 12, 11),
    )


def test_evaluate_seven_cards_selects_best_full_house(evaluator):
    cards = [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.ACE, Suit.HEARTS),
        Card(Rank.ACE, Suit.DIAMONDS),
        Card(Rank.KING, Suit.SPADES),
        Card(Rank.KING, Suit.HEARTS),
        Card(Rank.KING, Suit.DIAMONDS),
        Card(Rank.TWO, Suit.CLUBS),
    ]

    assert evaluator.evaluate(cards) == HandValue(
        HandCategory.FULL_HOUSE,
        (14, 13),
    )


# ============================================================
# EVALUATE: COMPARISON AND TIES
# ============================================================

def test_evaluate_returns_stronger_hand_over_weaker_hand(evaluator):
    cards = [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.ACE, Suit.HEARTS),
        Card(Rank.KING, Suit.DIAMONDS),
        Card(Rank.KING, Suit.CLUBS),
        Card(Rank.QUEEN, Suit.SPADES),
        Card(Rank.JACK, Suit.HEARTS),
        Card(Rank.EIGHT, Suit.DIAMONDS),
    ]

    result = evaluator.evaluate(cards)

    assert result == HandValue(
        HandCategory.TWO_PAIR,
        (14, 13, 12),
    )

    assert result > HandValue(
        HandCategory.ONE_PAIR,
        (14, 13, 12, 11),
    )


def test_evaluate_returns_equal_values_for_equal_best_hands(evaluator):
    cards_one = [
        Card(Rank.ACE, Suit.SPADES),
        Card(Rank.KING, Suit.HEARTS),
        Card(Rank.QUEEN, Suit.DIAMONDS),
        Card(Rank.JACK, Suit.CLUBS),
        Card(Rank.NINE, Suit.SPADES),
    ]

    cards_two = [
        Card(Rank.ACE, Suit.HEARTS),
        Card(Rank.KING, Suit.DIAMONDS),
        Card(Rank.QUEEN, Suit.CLUBS),
        Card(Rank.JACK, Suit.SPADES),
        Card(Rank.NINE, Suit.HEARTS),
    ]

    assert evaluator.evaluate(cards_one) == evaluator.evaluate(cards_two)
