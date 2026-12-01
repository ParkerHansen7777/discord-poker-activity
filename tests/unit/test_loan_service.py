
import asyncio
import pytest

from poker_bot.persistence.database import Database
from poker_bot.persistence.repositories.player_repository import PlayerRepository
from poker_bot.persistence.repositories.server_repository import ServerRepository
from poker_bot.persistence.repositories.loan_repository import LoanRepository
from poker_bot.persistence.repositories.transaction_repository import TransactionRepository
from poker_bot.application.services.loan_service import LoanService


GUILD_ID = 123
USER_ID = 456


async def create_service(tmp_path):
    db = Database(tmp_path / "test.db")
    await db.initialize()

    player_repository = PlayerRepository(db)
    server_repository = ServerRepository(db)
    loan_repository = LoanRepository(db)
    transaction_repository = TransactionRepository(db)

    service = LoanService(
        db,
        player_repository,
        server_repository,
        loan_repository,
        transaction_repository
    )

    await server_repository.create_server(GUILD_ID)
    await player_repository.create_player(GUILD_ID, USER_ID, 1000)
    await db.connection.commit()

    return (
        db,
        service,
        player_repository,
        server_repository,
        loan_repository,
        transaction_repository
    )


def test_create_loan(tmp_path):
    async def run_test():
        (
            db, service, players, servers, loans, transactions
        ) = await create_service(tmp_path)

        try:
            await service.create_loan(GUILD_ID, USER_ID, 500)

            active_loans = await loans.get_active_loans(GUILD_ID, USER_ID)

            assert len(active_loans) == 1
            assert active_loans[0]["original_principal"] == 500
            assert active_loans[0]["remaining_principal"] == 500
            assert active_loans[0]["accrued_interest"] == 0
            assert active_loans[0]["interest_rate_bps"] == 500
            assert active_loans[0]["status"] == "active"
        finally:
            await db.close()

    asyncio.run(run_test())


def test_create_loan_increases_player_balance(tmp_path):
    async def run_test():
        db, service, players, *_ = await create_service(tmp_path)

        try:
            await service.create_loan(GUILD_ID, USER_ID, 500)

            balance = await players.get_balance(GUILD_ID, USER_ID)

            assert balance == 1500
        finally:
            await db.close()

    asyncio.run(run_test())


def test_create_loan_records_transaction(tmp_path):
    async def run_test():
        (
            db, service, players, servers, loans, transactions
        ) = await create_service(tmp_path)

        try:
            await service.create_loan(GUILD_ID, USER_ID, 500)

            records = await transactions.get_player_transactions(
                GUILD_ID, USER_ID
            )

            loan_transactions = [
                record for record in records
                if record["transaction_type"] == "loan_disbursement"
            ]

            assert len(loan_transactions) == 1
            assert loan_transactions[0]["amount"] == 500
            assert loan_transactions[0]["from_user_id"] is None
            assert loan_transactions[0]["to_user_id"] == USER_ID
            assert loan_transactions[0]["reason"] == "Loan disbursement"
        finally:
            await db.close()

    asyncio.run(run_test())


def test_create_multiple_loans(tmp_path):
    async def run_test():
        db, service, players, servers, loans, transactions = (
            await create_service(tmp_path)
        )

        try:
            await service.create_loan(GUILD_ID, USER_ID, 500)
            await service.create_loan(GUILD_ID, USER_ID, 700)

            active_loans = await loans.get_active_loans(GUILD_ID, USER_ID)

            assert len(active_loans) == 2
            assert await service.get_total_debt(GUILD_ID, USER_ID) == 1200
        finally:
            await db.close()

    asyncio.run(run_test())


def test_get_total_debt_includes_accrued_interest(tmp_path):
    async def run_test():
        db, service, players, servers, loans, transactions = (
            await create_service(tmp_path)
        )

        try:
            loan_id = await loans.create_loan(
                GUILD_ID, USER_ID, 500, 500
            )

            await loans.update_loan(
                loan_id,
                remaining_principal=400,
                accrued_interest=75,
                last_interest_at="2026-12-01T00:00:00+00:00"
            )
            await db.connection.commit()

            debt = await service.get_total_debt(GUILD_ID, USER_ID)

            assert debt == 475
        finally:
            await db.close()

    asyncio.run(run_test())


def test_get_total_debt_returns_zero_without_loans(tmp_path):
    async def run_test():
        db, service, *_ = await create_service(tmp_path)

        try:
            debt = await service.get_total_debt(GUILD_ID, USER_ID)

            assert debt == 0
        finally:
            await db.close()

    asyncio.run(run_test())


def test_create_loan_rejects_amount_exceeding_maximum_debt(tmp_path):
    async def run_test():
        db, service, players, servers, loans, transactions = (
            await create_service(tmp_path)
        )

        try:
            with pytest.raises(
                ValueError, match="Maximum loan balance exceeded"
            ):
                await service.create_loan(GUILD_ID, USER_ID, 5001)

            assert await players.get_balance(GUILD_ID, USER_ID) == 1000
            assert await service.get_total_debt(GUILD_ID, USER_ID) == 0
        finally:
            await db.close()

    asyncio.run(run_test())


def test_create_loan_allows_exact_maximum_debt(tmp_path):
    async def run_test():
        db, service, players, servers, loans, transactions = (
            await create_service(tmp_path)
        )

        try:
            await service.create_loan(GUILD_ID, USER_ID, 5000)

            assert await service.get_total_debt(GUILD_ID, USER_ID) == 5000
            assert await players.get_balance(GUILD_ID, USER_ID) == 6000
        finally:
            await db.close()

    asyncio.run(run_test())


def test_create_loan_rejects_unregistered_player(tmp_path):
    async def run_test():
        db, service, *_ = await create_service(tmp_path)

        try:
            with pytest.raises(ValueError, match="not registered"):
                await service.create_loan(GUILD_ID, 999, 500)
        finally:
            await db.close()

    asyncio.run(run_test())


@pytest.mark.parametrize("amount", [1.5, "500", None, True, False])
def test_create_loan_rejects_invalid_amount_type(tmp_path, amount):
    async def run_test():
        db, service, *_ = await create_service(tmp_path)

        try:
            with pytest.raises(TypeError, match="amount must be an integer"):
                await service.create_loan(GUILD_ID, USER_ID, amount)
        finally:
            await db.close()

    asyncio.run(run_test())


@pytest.mark.parametrize("amount", [0, -1, -500])
def test_create_loan_rejects_non_positive_amount(tmp_path, amount):
    async def run_test():
        db, service, *_ = await create_service(tmp_path)

        try:
            with pytest.raises(ValueError, match="greater than 0"):
                await service.create_loan(GUILD_ID, USER_ID, amount)
        finally:
            await db.close()

    asyncio.run(run_test())


def test_create_loan_rolls_back_when_loan_creation_fails(
    tmp_path, monkeypatch
):
    async def run_test():
        db, service, players, servers, loans, transactions = (
            await create_service(tmp_path)
        )

        async def fail_create_loan(*args, **kwargs):
            raise RuntimeError("Loan creation failed")

        monkeypatch.setattr(
            loans, "create_loan", fail_create_loan
        )

        try:
            with pytest.raises(RuntimeError, match="Loan creation failed"):
                await service.create_loan(GUILD_ID, USER_ID, 500)

            assert await players.get_balance(GUILD_ID, USER_ID) == 1000
            assert await service.get_total_debt(GUILD_ID, USER_ID) == 0
        finally:
            await db.close()

    asyncio.run(run_test())


def test_create_loan_rolls_back_when_transaction_creation_fails(
    tmp_path, monkeypatch
):
    async def run_test():
        db, service, players, servers, loans, transactions = (
            await create_service(tmp_path)
        )

        async def fail_create_transaction(*args, **kwargs):
            raise RuntimeError("Transaction creation failed")

        monkeypatch.setattr(
            transactions, "create_transaction", fail_create_transaction
        )

        try:
            with pytest.raises(
                RuntimeError, match="Transaction creation failed"
            ):
                await service.create_loan(GUILD_ID, USER_ID, 500)

            assert await players.get_balance(GUILD_ID, USER_ID) == 1000
            assert await service.get_total_debt(GUILD_ID, USER_ID) == 0

            records = await transactions.get_player_transactions(
                GUILD_ID, USER_ID
            )
            loan_transactions = [
                record for record in records
                if record["transaction_type"] == "loan_disbursement"
            ]
            assert loan_transactions == []
        finally:
            await db.close()

    asyncio.run(run_test())
