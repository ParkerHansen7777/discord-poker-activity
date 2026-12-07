from dataclasses import dataclass, field
from enum import Enum
from poker_bot.game.card import Card

class PlayerStatus(Enum):
    WAITING = "waiting"
    ACTIVE = "active"
    SITTING_OUT = "sitting_out"

@dataclass
class PokerPlayer:
    user_id: int
    stack: int
    status: PlayerStatus = PlayerStatus.WAITING
    hole_cards: list[Card] = field(default_factory=list)
    current_bet: int = 0
    total_contribution: int = 0
    folded: bool = False
    all_in: bool = False

    def __post_init__(self):

        if isinstance(self.user_id, bool) or not isinstance(self.user_id, int):
            raise TypeError("user_id must be a positive integer")

        if self.user_id <= 0:
            raise ValueError("user_id must be a positive integer")

        if isinstance(self.stack, bool) or not isinstance(self.stack, int):
            raise TypeError("stack must be a non-negative integer")

        if self.stack < 0:
            raise ValueError("stack must be a non-negative integer")
        
        if not isinstance(self.status, PlayerStatus):
            raise TypeError("status must be a PlayerStatus")