import asyncio
import pytest
from poker_bot.persistence.database import Database
from poker_bot.persistence.repositories.player_repository import PlayerRepository
from poker_bot.persistence.repositories.server_repository import ServerRepository 
from poker_bot.persistence.repositories.loan_repository import LoanRepository



async def setup_repository(tmp_path):
    db = Database(tmp_path / "test.db")
    await db.initialize()

    # Create a server and player because loans have foreign keys.
    await db.connection.execute(
        """
        INSERT INTO servers (guild_id, created_at)
        VALUES (?, ?)
        """,
        (12345, "2026-01-01T00:00:00+00:00"),
    )

    await db.connection.execute(
        """
        INSERT INTO players (guild_id, user_id, balance, registered_at)
        VALUES (?, ?, ?, ?)
        """,
        (12345, 67890, 1000, "2026-01-01T00:00:00+00:00"),
    )

    await db.connection.commit()

    repository = LoanRepository(db)
    return db, repository


def test_create_loan(tmp_path):
    async def run_test():
        db, repo = await setup_repository(tmp_path)

        loan_id = await repo.create_loan(12345, 67890, 1000, 500)
        await db.connection.commit()

        loan = await repo.get_loan(loan_id)

        assert loan is not None
        assert loan["loan_id"] == loan_id
        assert loan["guild_id"] == 12345
        assert loan["user_id"] == 67890
        assert loan["original_principal"] == 1000
        assert loan["remaining_principal"] == 1000
        assert loan["accrued_interest"] == 0
        assert loan["interest_rate_bps"] == 500
        assert loan["created_at"] is not None
        assert loan["last_interest_at"] is not None
        assert loan["paid_at"] is None
        assert loan["status"] == "active"

        await db.close()

    asyncio.run(run_test())


def test_get_loan_returns_none_when_missing(tmp_path):
    async def run_test():
        db, repo = await setup_repository(tmp_path)

        loan = await repo.get_loan(99999)

        assert loan is None

        await db.close()

    asyncio.run(run_test())


def test_get_active_loans_returns_multiple_loans(tmp_path):
    async def run_test():
        db, repo = await setup_repository(tmp_path)

        first_loan = await repo.create_loan(12345, 67890, 1000, 500)
        second_loan = await repo.create_loan(12345, 67890, 500, 500)

        await db.connection.commit()

        loans = await repo.get_active_loans(12345, 67890)

        assert len(loans) == 2
        assert {loan["loan_id"] for loan in loans} == {
            first_loan,
            second_loan,
        }

        await db.close()

    asyncio.run(run_test())


def test_get_active_loans_excludes_paid_loans(tmp_path):
    async def run_test():
        db, repo = await setup_repository(tmp_path)

        active_loan = await repo.create_loan(12345, 67890, 1000, 500)
        paid_loan = await repo.create_loan(12345, 67890, 500, 500)

        await db.connection.commit()

        await repo.mark_loan_paid(paid_loan)
        await db.connection.commit()

        loans = await repo.get_active_loans(12345, 67890)

        assert len(loans) == 1
        assert loans[0]["loan_id"] == active_loan

        await db.close()

    asyncio.run(run_test())


def test_get_active_loans_returns_empty_list_when_missing(tmp_path):
    async def run_test():
        db, repo = await setup_repository(tmp_path)

        loans = await repo.get_active_loans(12345, 67890)

        assert loans == []

        await db.close()

    asyncio.run(run_test())


def test_update_loan(tmp_path):
    async def run_test():
        db, repo = await setup_repository(tmp_path)

        loan_id = await repo.create_loan(12345, 67890, 1000, 500)
        await db.connection.commit()

        new_interest_timestamp = "2026-02-01T00:00:00+00:00"

        await repo.update_loan(
            loan_id,
            remaining_principal=800,
            accrued_interest=50,
            last_interest_at=new_interest_timestamp,
        )

        await db.connection.commit()

        loan = await repo.get_loan(loan_id)

        assert loan["remaining_principal"] == 800
        assert loan["accrued_interest"] == 50
        assert loan["last_interest_at"] == new_interest_timestamp

        await db.close()

    asyncio.run(run_test())


def test_mark_loan_paid(tmp_path):
    async def run_test():
        db, repo = await setup_repository(tmp_path)

        loan_id = await repo.create_loan(12345, 67890, 1000, 500)
        await db.connection.commit()

        await repo.mark_loan_paid(loan_id)
        await db.connection.commit()

        loan = await repo.get_loan(loan_id)

        assert loan["status"] == "paid"
        assert loan["paid_at"] is not None

        await db.close()

    asyncio.run(run_test())


def test_get_all_active_loans_returns_loans_across_players_and_servers(tmp_path):
    async def run_test():
        db = Database(tmp_path / "test.db")
        await db.initialize()

        server_repository = ServerRepository(db)
        player_repository = PlayerRepository(db)
        loan_repository = LoanRepository(db)

        try:
            await server_repository.create_server(123)
            await server_repository.create_server(456)

            await player_repository.create_player(123, 111, 1000)
            await player_repository.create_player(123, 222, 1000)
            await player_repository.create_player(456, 333, 1000)

            loan_1 = await loan_repository.create_loan(123, 111, 500, 500)
            loan_2 = await loan_repository.create_loan(123, 222, 700, 500)
            loan_3 = await loan_repository.create_loan(456, 333, 900, 500)

            await db.connection.commit()

            loans = await loan_repository.get_all_active_loans()

            loan_ids = {loan["loan_id"] for loan in loans}

            assert loan_ids == {loan_1, loan_2, loan_3}
            assert len(loans) == 3

        finally:
            await db.close()

    asyncio.run(run_test())


def test_get_all_active_loans_excludes_paid_loans(tmp_path):
    async def run_test():
        db = Database(tmp_path / "test.db")
        await db.initialize()

        server_repository = ServerRepository(db)
        player_repository = PlayerRepository(db)
        loan_repository = LoanRepository(db)

        try:
            await server_repository.create_server(123)
            await player_repository.create_player(123, 111, 1000)

            active_loan_id = await loan_repository.create_loan(
                123, 111, 500, 500
            )

            paid_loan_id = await loan_repository.create_loan(
                123, 111, 700, 500
            )

            await loan_repository.mark_loan_paid(paid_loan_id)
            await db.connection.commit()

            loans = await loan_repository.get_all_active_loans()

            loan_ids = {loan["loan_id"] for loan in loans}

            assert loan_ids == {active_loan_id}
            assert len(loans) == 1

        finally:
            await db.close()

    asyncio.run(run_test())


def test_get_all_active_loans_returns_empty_list_when_no_active_loans(tmp_path):
    async def run_test():
        db = Database(tmp_path / "test.db")
        await db.initialize()

        loan_repository = LoanRepository(db)

        try:
            loans = await loan_repository.get_all_active_loans()

            assert loans == []

        finally:
            await db.close()

    asyncio.run(run_test())
