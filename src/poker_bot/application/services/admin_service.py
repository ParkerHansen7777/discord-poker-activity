from dataclasses import dataclass
from poker_bot.persistence.database import Database
from poker_bot.persistence.repositories.player_repository import PlayerRepository
from poker_bot.persistence.repositories.server_repository import ServerRepository
from poker_bot.persistence.repositories.transaction_repository import TransactionRepository
from poker_bot.persistence.repositories.loan_repository import LoanRepository

@dataclass
class ServerSummary:
    player_count: int
    total_chips: int
    total_debt: int
    net_worth: int

class AdminService:

    def __init__(self, database: Database, player_repository: PlayerRepository, server_repository: ServerRepository, transaction_repository: TransactionRepository, loan_repository: LoanRepository):
        self.database = database
        self.player_repository = player_repository
        self.server_repository = server_repository
        self.transaction_repository = transaction_repository
        self.loan_repository = loan_repository

    @staticmethod
    def _validate_pos_int(value, name):
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(f"{name} must be a positive integer")

        if value <= 0:
            raise ValueError(f"{name} must be a positive integer")
    
    def _validate_params(self, guild_id: int, user_id: int, actor_user_id: int, reason: str):
        self._validate_pos_int(guild_id, "guild_id")
        self._validate_pos_int(user_id, "user_id")
        self._validate_pos_int(actor_user_id, "actor_user_id")

        if not isinstance(reason, str):
            raise TypeError("reason must be a non-empty string")

        if not reason.strip():
            raise ValueError("reason must be a non-empty string")
    
    async def grant_chips(self, guild_id: int, user_id: int, amount:int , actor_user_id: int, reason: str):
        
        self._validate_pos_int(amount, "amount")
        self._validate_params(guild_id, user_id, actor_user_id, reason)

        await self.database.connection.execute("BEGIN IMMEDIATE")

        try:

            if not await self.player_repository.player_exists(guild_id, user_id):
                raise ValueError("player is not registered")

            balance = await self.player_repository.get_balance(guild_id, user_id)
            await self.player_repository.update_balance(guild_id, user_id, balance + amount)

            await self.transaction_repository.create_transaction(guild_id, amount, "admin_grant", None, user_id, actor_user_id, reason)
            await self.database.connection.commit()

        except Exception:
            await self.database.connection.rollback()
            raise

    async def remove_chips(self, guild_id: int, user_id: int, amount:int , actor_user_id: int, reason: str):
        
        self._validate_pos_int(amount, "amount")
        self._validate_params(guild_id, user_id, actor_user_id, reason)

        await self.database.connection.execute("BEGIN IMMEDIATE")

        try:

            if not await self.player_repository.player_exists(guild_id, user_id):
                raise ValueError("player is not registered")

            balance = await self.player_repository.get_balance(guild_id, user_id)
            if balance - amount < 0:
                raise ValueError("negative balance not allowed")

            await self.player_repository.update_balance(guild_id, user_id, balance - amount)

            await self.transaction_repository.create_transaction(guild_id, amount, "admin_removal", user_id, None, actor_user_id, reason)
            await self.database.connection.commit()

        except Exception:
            await self.database.connection.rollback()
            raise
        

    async def get_server_summary(self, guild_id: int):

        self._validate_pos_int(guild_id, "guild_id")

        if not await self.server_repository.server_exists(guild_id):
            raise ValueError("server is not registered")

        player_count = await self.player_repository.count_players(guild_id)
        total_chips = await self.player_repository.get_total_balance(guild_id)
        total_debt = await self.loan_repository.get_total_outstanding_debt(guild_id)
        net_worth = total_chips - total_debt

        return ServerSummary(player_count, total_chips, total_debt, net_worth)
    

