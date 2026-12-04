from enum import IntEnum
from dataclasses import dataclass
from poker_bot.game.card import Card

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

@dataclass(frozen=True)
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

    def evaluate(self, cards):

        if not isinstance(cards, (tuple, list)):
            raise TypeError("cards must be a tuple or list")

        if len(cards) > 7 or len(cards) < 5:
            raise ValueError("cards must contain between 5-7 cards")

        for card in cards:

            if not isinstance(card, Card):
                raise TypeError("cards must only contain Cards")

        if len(cards) != len(set(cards)):
            raise ValueError("duplicate cards not allowed")

        


        
