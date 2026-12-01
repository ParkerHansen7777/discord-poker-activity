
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

        transactions = await repo.get_player_transactions(
            12345, 67890, limit=10
        )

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

        transactions = await repo.get_player_transactions(
            12345, 67890, limit=10
        )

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

        transactions = await repo.get_server_transactions(
            12345, limit=10
        )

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

        transactions = await repo.get_server_transactions(
            12345, limit=10
        )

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

        transactions = await repo.get_player_transactions(
            12345, 67890, limit=10
        )

        assert transactions[0]["transaction_id"] == second_id
        assert transactions[1]["transaction_id"] == first_id

        await db.close()

    asyncio.run(run_test())


def test_player_transactions_support_limit_and_offset(tmp_path):
    async def run_test():
        db, repo = await setup_repository(tmp_path)

        transaction_ids = []

        for amount in range(1, 6):
            transaction_id = await repo.create_transaction(
                12345,
                amount,
                "transfer",
                from_user_id=67890,
                to_user_id=67891,
            )
            transaction_ids.append(transaction_id)

        await db.connection.commit()

        # Newest first, so the last inserted transaction comes first.
        expected_order = list(reversed(transaction_ids))

        first_page = await repo.get_player_transactions(
            12345, 67890, limit=2, offset=0
        )

        second_page = await repo.get_player_transactions(
            12345, 67890, limit=2, offset=2
        )

        assert [
            transaction["transaction_id"] for transaction in first_page
        ] == expected_order[:2]

        assert [
            transaction["transaction_id"] for transaction in second_page
        ] == expected_order[2:4]

        assert len(first_page) == 2
        assert len(second_page) == 2

        await db.close()

    asyncio.run(run_test())


def test_server_transactions_support_limit_and_offset(tmp_path):
    async def run_test():
        db, repo = await setup_repository(tmp_path)

        transaction_ids = []

        for amount in range(1, 6):
            transaction_id = await repo.create_transaction(
                12345,
                amount,
                "transfer",
                from_user_id=67890,
                to_user_id=67891,
            )
            transaction_ids.append(transaction_id)

        await db.connection.commit()

        expected_order = list(reversed(transaction_ids))

        transactions = await repo.get_server_transactions(
            12345, limit=2, offset=1
        )

        assert [
            transaction["transaction_id"] for transaction in transactions
        ] == expected_order[1:3]

        await db.close()

    asyncio.run(run_test())


def test_player_transactions_filter_by_type(tmp_path):
    async def run_test():
        db, repo = await setup_repository(tmp_path)

        transfer_id = await repo.create_transaction(
            12345, 100, "transfer",
            from_user_id=67890,
            to_user_id=67891,
        )

        loan_id = await repo.create_transaction(
            12345, 200, "loan_disbursement",
            to_user_id=67890,
        )

        await db.connection.commit()

        transactions = await repo.get_player_transactions(
            12345,
            67890,
            limit=10,
            transaction_type="loan_disbursement",
        )

        assert len(transactions) == 1
        assert transactions[0]["transaction_id"] == loan_id
        assert transactions[0]["transaction_id"] != transfer_id

        await db.close()

    asyncio.run(run_test())


def test_server_transactions_filter_by_type(tmp_path):
    async def run_test():
        db, repo = await setup_repository(tmp_path)

        await repo.create_transaction(
            12345, 100, "transfer",
            from_user_id=67890,
            to_user_id=67891,
        )

        loan_id = await repo.create_transaction(
            12345, 200, "loan_disbursement",
            to_user_id=67890,
        )

        await repo.create_transaction(
            12345, 300, "loan_repayment",
            from_user_id=67890,
        )

        await db.connection.commit()

        transactions = await repo.get_server_transactions(
            12345,
            limit=10,
            transaction_type="loan_disbursement",
        )

        assert len(transactions) == 1
        assert transactions[0]["transaction_id"] == loan_id

        await db.close()

    asyncio.run(run_test())


def test_player_transactions_combine_filtering_and_pagination(tmp_path):
    async def run_test():
        db, repo = await setup_repository(tmp_path)

        transaction_ids = []

        for amount in range(1, 6):
            transaction_id = await repo.create_transaction(
                12345,
                amount,
                "transfer",
                from_user_id=67890,
                to_user_id=67891,
            )
            transaction_ids.append(transaction_id)

        # This transaction should not appear in the filtered results.
        await repo.create_transaction(
            12345,
            999,
            "loan_disbursement",
            to_user_id=67890,
        )

        await db.connection.commit()

        expected_order = list(reversed(transaction_ids))

        transactions = await repo.get_player_transactions(
            12345,
            67890,
            limit=2,
            offset=1,
            transaction_type="transfer",
        )

        assert [
            transaction["transaction_id"] for transaction in transactions
        ] == expected_order[1:3]

        await db.close()

    asyncio.run(run_test())


def test_transactions_are_isolated_by_guild(tmp_path):
    async def run_test():
        db, repo = await setup_repository(tmp_path)

        # Create another server and the same user in that server.
        await db.connection.execute(
            """
            INSERT INTO servers (guild_id, created_at)
            VALUES (?, ?)
            """,
            (54321, "2026-01-01T00:00:00+00:00"),
        )

        await db.connection.execute(
            """
            INSERT INTO players (guild_id, user_id, balance, registered_at)
            VALUES (?, ?, ?, ?)
            """,
            (54321, 67890, 1000, "2026-01-01T00:00:00+00:00"),
        )

        await db.connection.execute(
            """
            INSERT INTO players (guild_id, user_id, balance, registered_at)
            VALUES (?, ?, ?, ?)
            """,
            (54321, 67891, 1000, "2026-01-01T00:00:00+00:00"),
        )

        other_guild_transaction_id = await repo.create_transaction(
            54321,
            500,
            "transfer",
            from_user_id=67890,
            to_user_id=67891,
        )

        original_guild_transaction_id = await repo.create_transaction(
            12345,
            100,
            "transfer",
            from_user_id=67890,
            to_user_id=67891,
        )

        await db.connection.commit()

        player_transactions = await repo.get_player_transactions(
            12345, 67890, limit=10
        )

        server_transactions = await repo.get_server_transactions(
            12345, limit=10
        )

        player_ids = {
            transaction["transaction_id"]
            for transaction in player_transactions
        }

        server_ids = {
            transaction["transaction_id"]
            for transaction in server_transactions
        }

        assert player_ids == {original_guild_transaction_id}
        assert server_ids == {original_guild_transaction_id}
        assert other_guild_transaction_id not in player_ids
        assert other_guild_transaction_id not in server_ids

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
