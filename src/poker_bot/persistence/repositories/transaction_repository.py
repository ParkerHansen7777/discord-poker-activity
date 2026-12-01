from poker_bot.persistence.database import Database
from datetime import datetime, timezone

class TransactionRepository:

    def __init__(self, database: Database):
        self.database = database

    async def create_transaction(
        self,
        guild_id: int,
        amount: int,
        transaction_type: str,
        from_user_id: int | None = None,
        to_user_id: int | None = None,
        actor_user_id: int | None = None, 
        reason: str = "",
        reference_id: str | None = None
    ) -> int:
        timestamp = datetime.now(timezone.utc).isoformat()

        cursor = await self.database.connection.execute(
            """
            INSERT INTO transactions (guild_id, from_user_id, to_user_id, actor_user_id, transaction_type, amount, reason, created_at, reference_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (guild_id, from_user_id, to_user_id, actor_user_id, transaction_type, amount, reason, timestamp, reference_id)
        )

        return cursor.lastrowid

    async def get_transaction(self, transaction_id: int):

        cursor = await self.database.connection.execute(
            "SELECT * FROM transactions WHERE transaction_id = ?",
            (transaction_id,)
        )
        return await cursor.fetchone()

    async def get_player_transactions(
        self,
        guild_id: int,
        user_id: int,
        limit: int = 10,
        offset: int = 0,
        transaction_type: str | None = None
    ):
        query = """
            SELECT * FROM transactions
            WHERE guild_id = ?
            AND (from_user_id = ? OR to_user_id = ?)
        """
        params = [guild_id, user_id, user_id]

        if transaction_type is not None:
            query += " AND transaction_type = ?"
            params.append(transaction_type)

        query += " ORDER BY created_at DESC, transaction_id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        cursor = await self.database.connection.execute(query, params)
        return await cursor.fetchall()

    async def get_server_transactions(
        self,
        guild_id: int,
        limit: int = 10,
        offset: int = 0,
        transaction_type: str | None = None
    ):
        query = """
            SELECT * FROM transactions
            WHERE guild_id = ?
        """
        params = [guild_id]

        if transaction_type is not None:
            query += " AND transaction_type = ?"
            params.append(transaction_type)

        query += " ORDER BY created_at DESC, transaction_id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        cursor = await self.database.connection.execute(query, params)
        return await cursor.fetchall()