from enum import IntEnum
from dataclasses import dataclass
import itertools
from poker_bot.game.card import Card, Rank

class HandCategory(IntEnum):
    HIGH_CARD = 1
    ONE_PAIR = 2
    TWO_PAIR = 3
    THREE_OF_A_KIND = 4
    STRAIGHT = 5
    FLUSH = 6
    FULL_HOUSE = 7
    FOUR_OF_A_KIND = 8
    STRAIGHT_FLUSH = 9

@dataclass(frozen=True, order=True)
class HandValue:
    category: HandCategory
    tiebreakers: tuple[int, ...]

    @property
    def display_name(self) -> str:
        if (
            self.category == HandCategory.STRAIGHT_FLUSH
            and self.tiebreakers == (14,)
        ):
            return "Royal Flush"
        return self.category.name.replace("_", " ").title()

class HandEvaluator:

    @staticmethod
    def _get_straight_high_card(ranks: list[int]):
        if len(ranks) != 5:
            raise ValueError("straight detection requires exactly 5 ranks")
        
        if len(set(ranks)) != 5:
            return None
        
        sorted_ranks = sorted(ranks, reverse=True)
        if sorted_ranks == [14, 5, 4, 3, 2]:
            return 5

        for i in range(1,5):
            if sorted_ranks[i] + 1 != sorted_ranks[i-1]:
                return None

        return sorted_ranks[0]

    @staticmethod
    def _is_flush(cards: list[Card]) -> bool:
        if len(cards) != 5:
            raise ValueError("flush detection requires exactly 5 cards") 

        return len({card.suit for card in cards}) == 1
            
    @staticmethod
    def _get_rank_counts(cards: list[Card]) -> dict[Rank, int]:
        rank_freq = {}
        for card in cards:
            if card.rank not in rank_freq:
                rank_freq[card.rank] = 0

            rank_freq[card.rank] += 1
        return rank_freq

    @staticmethod
    def _evaluate_five(cards: list[Card]):
        if len(cards) != 5:
            raise ValueError("hand evaluation requires exactly 5 cards")
        
        rank_counts = HandEvaluator._get_rank_counts(cards)
        ranks = [card.rank for card in cards]
        
        #ROYAL FLUSH AND STRAIGHT FLUSH
        if HandEvaluator._is_flush(cards):
            straight_high = HandEvaluator._get_straight_high_card(ranks)

            if straight_high is not None:
                return HandValue(
                    HandCategory.STRAIGHT_FLUSH,
                    (straight_high,)
                )
            
            #FLUSH
            sorted_ranks = sorted(ranks, reverse=True)
            return HandValue(
                HandCategory.FLUSH,
                tuple(sorted_ranks)
            )
        
        #FOUR OF A KIND
        if 4 in rank_counts.values():
            first, second = None, None
            for key, value in rank_counts.items():
                if value == 4:
                    first = key
                elif value == 1:
                    second = key

            if first is not None and second is not None:
                return HandValue(
                    HandCategory.FOUR_OF_A_KIND,
                    (first, second)
                )

        #FULL HOUSE
        if 3 in rank_counts.values():
            first, second = None, None
            for key, value in rank_counts.items():
                if value == 3:
                    first = key
                elif value == 2:
                    second = key
            
            if first is not None and second is not None:
                return HandValue(
                    HandCategory.FULL_HOUSE,
                    (first, second)
                )

        #STRAIGHT
        straight_high = HandEvaluator._get_straight_high_card(ranks)
        if straight_high is not None:
            return HandValue(
                HandCategory.STRAIGHT,
                (straight_high,)
            )

        #THREE OF A KIND
        if 3 in rank_counts.values():
            kickers = []

            for key, value in rank_counts.items():
                if value == 3:
                    trip_rank = key
                elif value == 1:
                    kickers.append(key)
            return HandValue(
                HandCategory.THREE_OF_A_KIND,
                (trip_rank, *sorted(kickers, reverse=True))
            )
        
        #TWO PAIR
        if len(rank_counts) == 3:

            pairs = []
            kicker = None

            for key, value in rank_counts.items():
                if value == 2:
                    pairs.append(key)
                elif value == 1:
                    kicker = key
            if len(pairs) == 2 and kicker is not None:
                return HandValue(
                    HandCategory.TWO_PAIR,
                    (*sorted(pairs, reverse=True), kicker)
                )

        #ONE PAIR
        if 2 in rank_counts.values():
            pair = None
            kickers = []

            for key, value in rank_counts.items():
                if value == 2:
                    pair = key
                elif value == 1:
                    kickers.append(key)

            
            return HandValue(
                HandCategory.ONE_PAIR,
                (pair, *sorted(kickers, reverse=True))
            )
    
        #HIGH CARD
        return HandValue(
            HandCategory.HIGH_CARD,
            tuple(sorted(ranks, reverse=True))
        )


    def evaluate(self, cards: list[Card] | tuple[Card, ...]) -> HandValue:

        if not isinstance(cards, (tuple, list)):
            raise TypeError("cards must be a tuple or list")

        if len(cards) > 7 or len(cards) < 5:
            raise ValueError("cards must contain between 5-7 cards")

        for card in cards:

            if not isinstance(card, Card):
                raise TypeError("cards must only contain Cards")

        if len(cards) != len(set(cards)):
            raise ValueError("duplicate cards not allowed")

        combos = itertools.combinations(cards, 5)
        best_hand = max(
            self._evaluate_five(combo)
            for combo in combos
        )

        return best_hand


        




        
