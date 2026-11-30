from poker_bot.persistence.repositories.player_repository import PlayerRepository
from poker_bot.persistence.repositories.server_repository import ServerRepository
from poker_bot.persistence.repositories.transaction_repository import TransactionRepository
from poker_bot.persistence.database import Database


class RegistrationService:

    def __init__(self, database: Database,
                 player_repository: PlayerRepository,
                 server_repository: ServerRepository,
                 transaction_repository: TransactionRepository
    ):
        self.database = database
        self.player_repository = player_repository
        self.server_repository = server_repository
        self.transaction_repository = transaction_repository

    async def register_player(self, guild_id: int, user_id: int):

        await self.database.connection.execute("BEGIN IMMEDIATE")
        try:
            

            if not await self.server_repository.server_exists(guild_id):
                await self.server_repository.create_server(guild_id)

            if await self.player_repository.player_exists(guild_id, user_id):
                raise ValueError("Player already registered")

            server = await self.server_repository.get_server(guild_id)
            starting_allowance = server["starting_allowance"]
            await self.player_repository.create_player(guild_id, user_id, starting_allowance)

            await self.transaction_repository.create_transaction(guild_id, starting_allowance, "starting_allowance", None, user_id, None, "Initial player registration", None)
            
            player = await self.player_repository.get_player(guild_id, user_id)
            await self.database.connection.commit()
            return player

        except Exception:
            await self.database.connection.rollback()
            raise