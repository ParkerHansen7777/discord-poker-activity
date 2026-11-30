
import asyncio
import sqlite3

import pytest

from poker_bot.persistence.database import Database
from poker_bot.persistence.repositories.transaction_repository import TransactionRepository


async def setup_repository(tmp_path):
    db = Database(tmp_path / "test.db")
    await db.initialize()

    # Create a server.
    await db.connection.execute(
        """
        INSERT INTO servers (guild_id, created_at)
        VALUES (?, ?)
        """,
        (12345, "2026-01-01T00:00:00+00:00"),
    )

    # Create three players.
    for user_id in (67890, 67891, 67892):
        await db.connection.execute(
            """
            INSERT INTO players (guild_id, user_id, balance, registered_at)
            VALUES (?, ?, ?, ?)
            """,
            (12345, user_id, 1000, "2026-01-01T00:00:00+00:00"),
        )

    await db.connection.commit()

    repository = TransactionRepository(db)
    return db, repository


def test_create_transaction(tmp_path):
    async def run_test():
        db, repo = await setup_repository(tmp_path)

        transaction_id = await repo.create_transaction(
            guild_id=12345,
            from_user_id=67890,
            to_user_id=67891,
            actor_user_id=67890,
            transaction_type="transfer",
            amount=250,
            reason="Test transfer",
            reference_id="test-001",
        )

        await db.connection.commit()

        transaction = await repo.get_transaction(transaction_id)

        assert transaction is not None
        assert transaction["transaction_id"] == transaction_id
        assert transaction["guild_id"] == 12345
        assert transaction["from_user_id"] == 67890
        assert transaction["to_user_id"] == 67891
        assert transaction["actor_user_id"] == 67890
        assert transaction["transaction_type"] == "transfer"
        assert transaction["amount"] == 250
        assert transaction["reason"] == "Test transfer"
        assert transaction["reference_id"] == "test-001"
        assert transaction["created_at"] is not None

        await db.close()

    asyncio.run(run_test())


def test_create_transaction_with_default_values(tmp_path):
    async def run_test():
        db, repo = await setup_repository(tmp_path)

        transaction_id = await repo.create_transaction(
            guild_id=12345,
            amount=1000,
            transaction_type="starting_allowance",
            to_user_id=67890,
        )

        await db.connection.commit()

        transaction = await repo.get_transaction(transaction_id)

        assert transaction["from_user_id"] is None
        assert transaction["to_user_id"] == 67890
        assert transaction["actor_user_id"] is None
        assert transaction["reason"] == ""
        assert transaction["reference_id"] is None

        await db.close()

    asyncio.run(run_test())


def test_get_transaction_returns_none_when_missing(tmp_path):
    async def run_test():
        db, repo = await setup_repository(tmp_path)

        transaction = await repo.get_transaction(99999)

        assert transaction is None

        await db.close()

    asyncio.run(run_test())


def test_get_player_transactions_includes_incoming_and_outgoing(tmp_path):
    async def run_test():
        db, repo = await setup_repository(tmp_path)

        outgoing_id = await repo.create_transaction(
            12345, 100, "transfer",
            from_user_id=67890,
            to_user_id=67891,
        )

        incoming_id = await repo.create_transaction(
            12345, 200, "transfer",
            from_user_id=67892,
            to_user_id=67890,
        )

        # Unrelated transaction.
        await repo.create_transaction(
            12345, 300, "transfer",
            from_user_id=67891,
            to_user_id=67892,
        )

        await db.connection.commit()

        transactions = await repo.get_player_transactions(12345, 67890)

        transaction_ids = {
            transaction["transaction_id"]
            for transaction in transactions
        }

        assert transaction_ids == {outgoing_id, incoming_id}

        await db.close()

    asyncio.run(run_test())


def test_get_player_transactions_returns_empty_list_when_missing(tmp_path):
    async def run_test():
        db, repo = await setup_repository(tmp_path)

        transactions = await repo.get_player_transactions(12345, 67890)

        assert transactions == []

        await db.close()

    asyncio.run(run_test())


def test_get_server_transactions(tmp_path):
    async def run_test():
        db, repo = await setup_repository(tmp_path)

        first_id = await repo.create_transaction(
            12345, 100, "transfer",
            from_user_id=67890,
            to_user_id=67891,
        )

        second_id = await repo.create_transaction(
            12345, 200, "transfer",
            from_user_id=67891,
            to_user_id=67892,
        )

        await db.connection.commit()

        transactions = await repo.get_server_transactions(12345)

        transaction_ids = {
            transaction["transaction_id"]
            for transaction in transactions
        }

        assert transaction_ids == {first_id, second_id}

        await db.close()

    asyncio.run(run_test())


def test_get_server_transactions_returns_empty_list_when_missing(tmp_path):
    async def run_test():
        db, repo = await setup_repository(tmp_path)

        transactions = await repo.get_server_transactions(12345)

        assert transactions == []

        await db.close()

    asyncio.run(run_test())


def test_transactions_are_ordered_newest_first(tmp_path):
    async def run_test():
        db, repo = await setup_repository(tmp_path)

        first_id = await repo.create_transaction(
            12345, 100, "transfer",
            from_user_id=67890,
            to_user_id=67891,
        )

        second_id = await repo.create_transaction(
            12345, 200, "transfer",
            from_user_id=67890,
            to_user_id=67892,
        )

        await db.connection.commit()

        transactions = await repo.get_player_transactions(12345, 67890)

        assert transactions[0]["transaction_id"] == second_id
        assert transactions[1]["transaction_id"] == first_id

        await db.close()

    asyncio.run(run_test())


def test_transaction_rejects_missing_sender_and_recipient(tmp_path):
    async def run_test():
        db, repo = await setup_repository(tmp_path)

        with pytest.raises(sqlite3.IntegrityError):
            await repo.create_transaction(
                guild_id=12345,
                amount=100,
                transaction_type="invalid",
            )

        await db.close()

    asyncio.run(run_test())


def test_transaction_rejects_same_sender_and_recipient(tmp_path):
    async def run_test():
        db, repo = await setup_repository(tmp_path)

        with pytest.raises(sqlite3.IntegrityError):
            await repo.create_transaction(
                guild_id=12345,
                amount=100,
                transaction_type="invalid",
                from_user_id=67890,
                to_user_id=67890,
            )

        await db.close()

    asyncio.run(run_test())
