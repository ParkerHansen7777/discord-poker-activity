from poker_bot.persistence.database import Database
from datetime import datetime, timezone

class ServerRepository:

    def __init__(self, database: Database):
        self.database = database

    async def create_server(self, guild_id: int):
        timestamp = datetime.now(timezone.utc).isoformat()
        
        await self.database.connection.execute(
            "INSERT INTO servers (guild_id, created_at) VALUES (?, ?)",
            (guild_id, timestamp)
        )

    async def get_server(self, guild_id: int):

        cursor = await self.database.connection.execute(
            "SELECT * FROM servers WHERE guild_id = ?",
            (guild_id,)
        )

        server = await cursor.fetchone()
        return server

    async def server_exists(self, guild_id: int) -> bool:
        
        cursor = await self.database.connection.execute(
            "SELECT EXISTS (SELECT 1 from servers WHERE guild_id = ?)",
            (guild_id,)
        )

        server = await cursor.fetchone()
        return bool(server[0])
    