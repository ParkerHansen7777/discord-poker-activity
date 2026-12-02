from poker_bot.persistence.database import Database
from datetime import datetime, timezone

class LoanRepository:

    def __init__(self, database: Database):
        self.database = database

    async def create_loan(self, guild_id: int, user_id: int, principal: int, interest_rate_bps: int) -> int:
        timestamp = datetime.now(timezone.utc).isoformat()

        cursor = await self.database.connection.execute(
            """
            INSERT INTO loans 
            (guild_id,
            user_id,
            original_principal,
            remaining_principal,
            accrued_interest,
            interest_rate_bps,
            created_at,
            last_interest_at,
            status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (guild_id, user_id, principal, principal, 0, interest_rate_bps, timestamp, timestamp, "active")
        )

        return cursor.lastrowid
    async def get_loan(self, loan_id: int):
        cursor = await self.database.connection.execute(
            "SELECT * FROM loans WHERE loan_id = ?",
            (loan_id,)
        )

        return await cursor.fetchone()
        

    async def get_active_loans(self, guild_id: int, user_id: int):
        cursor = await self.database.connection.execute(
            """
            SELECT * FROM loans 
            WHERE guild_id = ? AND user_id = ? AND status = ?
            ORDER BY created_at ASC
            """,
            (guild_id, user_id, "active")
        )

        return await cursor.fetchall()
        

    async def update_loan(self, loan_id: int, remaining_principal: int, accrued_interest: int, last_interest_at: str):
       await self.database.connection.execute(
            "UPDATE loans SET remaining_principal = ?, accrued_interest = ?, last_interest_at = ? WHERE loan_id = ?",
            (remaining_principal, accrued_interest, last_interest_at, loan_id)
        )

        

    async def mark_loan_paid(self, loan_id: int):
        timestamp = datetime.now(timezone.utc).isoformat()

        await self.database.connection.execute(
            "UPDATE loans SET status = ?, paid_at = ? WHERE loan_id = ?",
            ("paid", timestamp, loan_id)
        )

    async def get_all_active_loans(self):
        cursor = await self.database.connection.execute(
            "SELECT * FROM loans WHERE status = ?",
            ("active",)
        )

        return await cursor.fetchall()

    async def get_total_outstanding_debt(self, guild_id: int):
            
        cursor = await self.database.connection.execute(
            """
            SELECT COALESCE(SUM(remaining_principal + accrued_interest), 0)
            FROM loans
            WHERE guild_id = ? AND status = ?
            """,
            (guild_id, "active")
        )
        
        return (await cursor.fetchone())[0]
            