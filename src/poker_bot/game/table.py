from enum import Enum
from dataclasses import dataclass, field
from poker_bot.game.player import PokerPlayer, PlayerStatus
from poker_bot.game.card import Card
from poker_bot.game.deck import Deck

class TableState(Enum):
    WAITING = "waiting"
    IN_PROGRESS = "in_progress"

@dataclass
class PokerTable:
    table_id: str
    host_id: int
    small_blind: int
    big_blind: int
    players: list[PokerPlayer] = field(default_factory=list)
    community_cards: list[Card] = field(default_factory=list)
    burn_cards: list[Card] = field(default_factory=list)
    pot: int = 0
    dealer_position: int = 0
    max_players: int = 9
    state: TableState = TableState.WAITING

    @staticmethod
    def _validate_pos_int(value, name):
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(f"{name} must be a positive integer")

        if value <= 0:
            raise ValueError(f"{name} must be a positive integer")

    @staticmethod
    def _validate_non_negative_int(value, name):
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(f"{name} must be a non-negative integer")

        if value < 0:
            raise ValueError(f"{name} must be a non-negative integer")
    
    def __post_init__(self):

        if not isinstance(self.table_id, str):
            raise TypeError("table_id must be a non-empty string")

        if not self.table_id.strip():
            raise ValueError("table_id must be a non-empty string")
        
        self._validate_pos_int(self.host_id, "host_id")
        self._validate_pos_int(self.small_blind, "small_blind")
        self._validate_pos_int(self.big_blind, "big_blind")

        if self.big_blind < self.small_blind:
            raise ValueError("big_blind must be greater than or equal to small blind")

        if isinstance(self.max_players, bool) or not isinstance(self.max_players, int):
            raise TypeError("max_players must be an integer between 2 and 9")

        if (self.max_players < 2 or self.max_players > 9):
            raise ValueError("max_players must be between 2 and 9")
        
        if not isinstance(self.players, list):
            raise TypeError("players must be a list of PokerPlayer objects")

        if not all(isinstance(player, PokerPlayer) for player in self.players):
            raise TypeError("players must be a list of PokerPlayer objects")

        users_ids = [player.user_id for player in self.players]

        if len(users_ids) != len(set(users_ids)):
            raise ValueError("a player cannot occupy multiple seats")

        if len(self.players) > self.max_players:
            raise ValueError("players must be less than or equal to max_players")

        if not isinstance(self.community_cards, list):
            raise TypeError("community_cards, must be a list containing only Card objects")

        if not all(isinstance(card, Card) for card in self.community_cards):
            raise TypeError("community_cards, must be a list containing only Card objects")

        if not isinstance(self.burn_cards, list):
            raise TypeError("burn_cards, must be a list containing only Card objects")

        if not all(isinstance(card, Card) for card in self.burn_cards):
            raise TypeError("burn_cards, must be a list containing only Card objects")
        
        self._validate_non_negative_int(self.pot, "pot")
        self._validate_non_negative_int(self.dealer_position, "dealer_position")

        if not isinstance(self.state, TableState):
            raise TypeError("state must be of type TableState")

    def add_player(self, player: PokerPlayer):
        if not isinstance(player, PokerPlayer):
            raise TypeError("player must be of type PokerPlayer")

        if len(self.players) >= self.max_players:
            raise ValueError("table is full")

        if any(existing.user_id == player.user_id for existing in self.players):
            raise ValueError("player already seated at table")

        player.status = PlayerStatus.WAITING
        self.players.append(player)

    def sit_out(self, user_id: int):
        self._validate_pos_int(user_id, "user_id")

        player = next(
            (p for p in self.players if p.user_id == user_id),
            None
        )

        if player is None:
            raise ValueError("player is not seated at table")

        player.status = PlayerStatus.SITTING_OUT

    def rejoin(self, user_id: int):
        self._validate_pos_int(user_id, "user_id")

        player = next(
            (p for p in self.players if p.user_id == user_id),
            None
        )

        if player is None:
            raise ValueError("player is not seated at table")

        if player.status == PlayerStatus.ACTIVE:
            raise ValueError("player is active in a hand, status change not allowed")

        player.status = PlayerStatus.WAITING

    def remove_player(self, user_id: int):
        self._validate_pos_int(user_id, "user_id")
        
        player = next(
            (p for p in self.players if p.user_id == user_id),
            None
        )

        if player is None:
            raise ValueError("player is not seated at table")

        if self.state == TableState.IN_PROGRESS:
            raise ValueError("hand is in progress")

        player_idx = self.players.index(player)

        self.players.pop(player_idx)

        if not self.players:
            self.dealer_position = 0

        elif player_idx < self.dealer_position:
            self.dealer_position -= 1

        elif player_idx == self.dealer_position and player_idx >= len(self.players):
            self.dealer_position = 0

    def start_hand(self):
        if self.state is not TableState.WAITING:
            raise ValueError("table already has hand in progress")

        eligible_players = [
            player for player in self.players
            if player.status is PlayerStatus.WAITING and player.stack > 0
        ]
        
        if len(eligible_players) < 2:
            raise ValueError("not enough players ready and seated at the table")

        self.pot = 0
        self.community_cards = []
        self.burn_cards = []
        
        for player in eligible_players:
            if player.status is PlayerStatus.WAITING:
                player.status = PlayerStatus.ACTIVE
                player.hole_cards = []
                player.current_bet = 0
                player.total_contribution = 0
                player.folded = False
                player.all_in = False

        self.state = TableState.IN_PROGRESS
        deck = Deck()
        blind_players = self.assign_positions()
        
        self.post_blinds(blind_players[1], blind_players[2])
        deck.shuffle()
        self.deal_hole_cards(deck, blind_players[1])

    def _assign_helper(self, value):
        value %= len(self.players)

        while self.players[value].status != PlayerStatus.ACTIVE or self.players[value].stack == 0:

            value +=1
            value %= len(self.players)
        return value
    
    def assign_positions(self):
        if self.state is not TableState.IN_PROGRESS:
            raise ValueError("table must be in progress to assign positions")
        
        sb_pos, bb_pos = None, None
        d_pos = self.dealer_position + 1

        eligible_players = [
                    player for player in self.players
                    if player.status is PlayerStatus.ACTIVE and player.stack > 0
                ]

        if len(eligible_players) < 2:
            raise ValueError("not enough eligible players")

        d_pos = self._assign_helper(d_pos)

        if len(eligible_players) > 2:
            sb_pos = d_pos + 1

            sb_pos = self._assign_helper(sb_pos)
            
            bb_pos = sb_pos + 1
        else:
            bb_pos = d_pos + 1
        
        bb_pos = self._assign_helper(bb_pos)
        self.dealer_position = d_pos
        
        if sb_pos is not None:
            return(self.players[d_pos], self.players[sb_pos], self.players[bb_pos])

        else: 
            return(self.players[d_pos], self.players[d_pos], self.players[bb_pos])

    def post_blinds(self, small_blind, big_blind):

        if self.state is not TableState.IN_PROGRESS:
            raise ValueError("table does not have a hand in progress")

        if not isinstance(small_blind, PokerPlayer) or not isinstance(big_blind, PokerPlayer):
            raise TypeError("both blind players must be of type PokerPlayer")

        if small_blind is big_blind:
            raise ValueError("both blind players must be two seperate players")

        if not any(p is small_blind for p in self.players) or not any(p is big_blind for p in self.players):
            raise ValueError("both blind players must both be seated at table")

        if small_blind.status is not PlayerStatus.ACTIVE or big_blind.status is not PlayerStatus.ACTIVE:
            raise ValueError("both blind players must both be active")

        if small_blind.all_in or big_blind.all_in:
            raise ValueError("small_blind and/or big_blind must not be all-in")

        
        
        sb_contribution = min(small_blind.stack, self.small_blind)
        
        small_blind.current_bet += sb_contribution
        small_blind.total_contribution += sb_contribution
        small_blind.stack -= sb_contribution
        if small_blind.stack == 0:
            small_blind.all_in = True 
        
        bb_contribution = min(big_blind.stack, self.big_blind)
                
        big_blind.current_bet += bb_contribution
        big_blind.total_contribution += bb_contribution
        big_blind.stack -= bb_contribution
        if big_blind.stack == 0:
            big_blind.all_in = True 
        
        self.pot += (sb_contribution + bb_contribution)

    def deal_hole_cards(self, deck: Deck, small_blind: PokerPlayer):

        if not isinstance(deck, Deck):
            raise TypeError("deck must be of type Deck")
        
        start_idx = self.players.index(small_blind)
        
        for _ in range(2):
            for offset in range(len(self.players)):
                idx = (start_idx + offset) % len(self.players)
                player = self.players[idx]

                if player.status is PlayerStatus.ACTIVE:
                    player.hole_cards.append(deck.deal(1)[0])

    def deal_flop(self, deck: Deck):

        if self.state is not TableState.IN_PROGRESS:
            raise ValueError("table must have active hand in progress")

        if self.community_cards:
            raise ValueError("community cards must be empty")

        if not isinstance(deck, Deck):
            raise TypeError("deck must be of type Deck")
        
        if len(deck.deck) < 4:
            raise ValueError("not enough cards in deck")

        dealt_cards = deck.deal(4)
        self.burn_cards.append(dealt_cards[0])
        self.community_cards.extend(dealt_cards[1:])
    

    def deal_turn(self, deck: Deck):
    
        if self.state is not TableState.IN_PROGRESS:
            raise ValueError("table must have active hand in progress")

        if len(self.community_cards) != 3:
            raise ValueError("community cards must be empty")

        if not isinstance(deck, Deck):
            raise TypeError("deck must be of type Deck")
        
        if len(deck.deck) < 2:
            raise ValueError("not enough cards in deck")

        dealt_cards = deck.deal(2)
        self.burn_cards.append(dealt_cards[0])
        self.community_cards.extend(dealt_cards[1:])
            
    def deal_river(self, deck: Deck):
        
        if self.state is not TableState.IN_PROGRESS:
            raise ValueError("table must have active hand in progress")

        if len(self.community_cards) != 4:
            raise ValueError("community cards must be empty")

        if not isinstance(deck, Deck):
            raise TypeError("deck must be of type Deck")
        
        if len(deck.deck) < 2:
            raise ValueError("not enough cards in deck")

        dealt_cards = deck.deal(2)
        self.burn_cards.append(dealt_cards[0])
        self.community_cards.extend(dealt_cards[1:])    