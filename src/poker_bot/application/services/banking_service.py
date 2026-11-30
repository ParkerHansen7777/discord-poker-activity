from poker_bot.persistence.database import Database
from poker_bot.persistence.repositories.player_repository import PlayerRepository
from poker_bot.persistence.repositories.transaction_repository import TransactionRepository

class BankingService:

    def __init__(self, database: Database, player_repository: PlayerRepository, transaction_repository: TransactionRepository):
        self.database = database
        self.player_repository = player_repository
        self.transaction_repository = transaction_repository

    async def get_balance(self, guild_id: int, user_id: int) -> int:

        balance = await self.player_repository.get_balance(guild_id, user_id)

        if balance is None:
            raise ValueError("Player is not registered")
        return balance

    async def transfer(self, guild_id: int, from_user_id: int, to_user_id: int, amount: int):

        if isinstance(amount, bool) or not isinstance(amount, int):
            raise TypeError("amount must be an integer")

        if amount <= 0:
            raise ValueError("amount must be greater than 0")

        if from_user_id == to_user_id:
            raise ValueError("self transfers are not allowed")

        await self.database.connection.execute("BEGIN IMMEDIATE")

        try:
            if not await self.player_repository.player_exists(guild_id, from_user_id):
                raise ValueError("Sender is not registered")
            sender_bal = await self.player_repository.get_balance(guild_id, from_user_id)

            if not await self.player_repository.player_exists(guild_id, to_user_id):
                raise ValueError("Recipient is not registered")
            recipient_bal = await self.player_repository.get_balance(guild_id, to_user_id)

            if amount > sender_bal:
                raise ValueError("Insufficient sender balance")

            await self.player_repository.update_balance(guild_id, from_user_id, sender_bal - amount)
            await self.player_repository.update_balance(guild_id, to_user_id, recipient_bal + amount)

            await self.transaction_repository.create_transaction(guild_id, amount, "player_transfer", from_user_id, to_user_id, None, "Player-to-player transfer", None)
            await self.database.connection.commit()
            
        except Exception:
            await self.database.connection.rollback()
            raise

