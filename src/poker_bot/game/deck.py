from poker_bot.game.card import Card, Rank, Suit
import random
class Deck:

    def __init__(self):
        self._cards = []
        self._has_dealt = False

        for suit in Suit:
            for rank in Rank:
                self._cards.append(Card(rank, suit))

        self.deck = self._cards.copy()

    def shuffle(self):
        if self._has_dealt:
            raise ValueError("cards already dealt, deck cannot be shuffled")
        random.shuffle(self.deck)
        


    def deal(self, count: int = 1):
        if isinstance(count, bool) or not isinstance(count, int):
            raise TypeError("count must be a positive integer")

        if count <= 0:
            raise ValueError("count must be a positive integer")
        
        res = []
        if count > self.remaining:
            raise ValueError("Not enough cards remaining")
        
        while count > 0:
            res.append(self.deck.pop())
            count -=1
        
        self._has_dealt = True
        return res

    def reset(self):
        self.deck = self._cards.copy()
        self._has_dealt = False

    @property
    def remaining(self):
        return len(self.deck)