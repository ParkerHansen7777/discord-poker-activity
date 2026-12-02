from dataclasses import dataclass
from poker_bot.persistence.repositories.player_repository import PlayerRepository
from poker_bot.persistence.repositories.server_repository import ServerRepository
from poker_bot.persistence.repositories.transaction_repository import TransactionRepository

@dataclass
class TransactionHistoryPage:
    transactions: list
    page: int
    page_size: int
    has_next: bool

class TransactionService:

    def __init__ (self, player_repository: PlayerRepository, server_repository: ServerRepository, transaction_repository: TransactionRepository):
        self.player_repository = player_repository
        self.server_repository = server_repository
        self.transaction_repository = transaction_repository

    @staticmethod
    def _validate_history_request(page: int, page_size: int, transaction_type: str | None = None) -> None:
        if isinstance(page, bool) or not isinstance(page, int):
            raise TypeError("page must be a positive integer")

        if page <= 0:
            raise ValueError("page must be a positive integer")

        if isinstance(page_size, bool) or not isinstance(page_size, int):
            raise TypeError("page_size must be an integer between 1-50 inclusive")

        if page_size < 1 or page_size > 50:
            raise ValueError("page_size must be an integer between 1-50 inclusive")

        if transaction_type is not None:
            if not isinstance(transaction_type, str):
                raise TypeError("transaction_type must be None or nonempty string")

            if not transaction_type.strip():
                raise ValueError("transaction_type must be None or nonempty string")
            
    async def get_player_history(self, guild_id: int, user_id: int, page: int = 1, page_size: int = 10, transaction_type: str | None = None):
        if isinstance(guild_id, bool) or not isinstance(guild_id, int):
            raise TypeError("guild_id must be a positive integer")

        if guild_id <= 0:
            raise ValueError("guild_id must be a positive integer")

        if isinstance( user_id, bool) or not isinstance( user_id, int):
            raise TypeError("user_id must be a positive integer")

        if user_id <= 0:
            raise ValueError("user_id must be a positive integer")

        self._validate_history_request(page, page_size, transaction_type)

        if not await self.player_repository.player_exists(guild_id, user_id):
            raise ValueError("player is not registered")

        offset = (page - 1) * page_size
        
        cursor = await self.transaction_repository.get_player_transactions(guild_id, user_id, page_size + 1, offset, transaction_type)
        
        transactions = cursor[:page_size]
        has_next = len(cursor) > page_size

        return TransactionHistoryPage(transactions, page, page_size, has_next)
        
    async def get_server_history(self, guild_id: int, page: int = 1, page_size: int = 10, transaction_type: str | None = None):
        if isinstance(guild_id, bool) or not isinstance(guild_id, int):
            raise TypeError("guild_id must be a positive integer")

        if guild_id <= 0:
            raise ValueError("guild_id must be a positive integer")

        self._validate_history_request(page, page_size, transaction_type)

        if not await self.server_repository.server_exists(guild_id):
            raise ValueError("server is not registered")

        offset = (page - 1) * page_size
        
        cursor = await self.transaction_repository.get_server_transactions(guild_id, page_size + 1, offset, transaction_type)
        
        transactions = cursor[:page_size]
        has_next = len(cursor) > page_size

        return TransactionHistoryPage(transactions, page, page_size, has_next)