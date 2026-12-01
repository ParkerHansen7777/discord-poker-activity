from poker_bot.persistence.database import Database
from poker_bot.persistence.repositories.player_repository import PlayerRepository
from poker_bot.persistence.repositories.server_repository import ServerRepository
from poker_bot.persistence.repositories.loan_repository import LoanRepository
from poker_bot.persistence.repositories.transaction_repository import TransactionRepository
from datetime import datetime, timezone, timedelta
import math

class LoanService:

    def __init__(self, database: Database, player_repository: PlayerRepository, server_repository: ServerRepository, loan_repository: LoanRepository, transaction_repository: TransactionRepository):
        self.database = database
        self.player_repository = player_repository
        self.server_repository = server_repository
        self.loan_repository = loan_repository
        self.transaction_repository = transaction_repository

    async def create_loan(self, guild_id: int, user_id: int, amount: int):
        if isinstance(amount, bool) or not isinstance(amount, int):
            raise TypeError("amount must be an integer")

        if amount <= 0:
            raise ValueError("amount must be greater than 0")

        await self.database.connection.execute("BEGIN IMMEDIATE")   

        try:
            if not await self.player_repository.player_exists(guild_id, user_id):
                raise ValueError("player is not registered")

            server = await self.server_repository.get_server(guild_id)
            
            player_debt = await self.get_total_debt(guild_id, user_id)

            if player_debt + amount > server["max_loan_balance"]:
                raise ValueError("Maximum loan balance exceeded")

            await self.loan_repository.create_loan(guild_id, user_id, amount, server["interest_rate_bps"])
            player_balance = await self.player_repository.get_balance(guild_id, user_id) + amount
            await self.player_repository.update_balance(guild_id, user_id, player_balance)

            await self.transaction_repository.create_transaction(guild_id, amount, "loan_disbursement", None, user_id, None, "Loan disbursement", None)

            await self.database.connection.commit()
            
        except Exception:
            await self.database.connection.rollback()
            raise


    async def get_total_debt(self, guild_id: int, user_id: int):
        if not await self.player_repository.player_exists(guild_id, user_id):
            raise ValueError("player not registered")

        loans = await self.loan_repository.get_active_loans(guild_id, user_id)
        
        return sum(
            loan["remaining_principal"] + loan["accrued_interest"]
            for loan in loans
        )

    async def accrue_interest(self):
        timestamp = datetime.now(timezone.utc)
        week = timedelta(weeks=1)
        await self.database.connection.execute("BEGIN IMMEDIATE")

        try:
        
            loans = await self.loan_repository.get_all_active_loans()

            for loan in loans:
                last_interest_at = datetime.fromisoformat(loan["last_interest_at"])
                diff = timestamp - last_interest_at

                weeks_elapsed = diff // week
                if weeks_elapsed == 0:
                    continue

                accrued_interest = loan["accrued_interest"]
                while weeks_elapsed > 0:
                    last_interest_at += week
                    
                    
                    total_debt = loan["remaining_principal"] + accrued_interest
                    weekly_interest = math.ceil(total_debt * loan["interest_rate_bps"] / 10000)
                    accrued_interest += weekly_interest
                    weeks_elapsed -=1

                await self.loan_repository.update_loan(loan["loan_id"], loan["remaining_principal"], accrued_interest, last_interest_at.isoformat())

            await self.database.connection.commit()

        except Exception:
            await self.database.connection.rollback()
            raise
        

    