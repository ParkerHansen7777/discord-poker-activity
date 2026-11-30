
import asyncio
import sqlite3

import pytest

from poker_bot.persistence.database import Database
from poker_bot.persistence.repositories.server_repository import ServerRepository


async def setup_repository(tmp_path):
    db = Database(tmp_path / "test.db")
    await db.initialize()

    repository = ServerRepository(db)
    return db, repository


def test_create_server(tmp_path):
    async def run_test():
        db, repo = await setup_repository(tmp_path)

        await repo.create_server(12345)
        await db.connection.commit()

        server = await repo.get_server(12345)

        assert server is not None
        assert server["guild_id"] == 12345
        assert server["starting_allowance"] == 1000
        assert server["interest_rate_bps"] == 500
        assert server["max_loan_balance"] == 5000
        assert server["created_at"] is not None

        await db.close()

    asyncio.run(run_test())


def test_create_duplicate_server_raises_error(tmp_path):
    async def run_test():
        db, repo = await setup_repository(tmp_path)

        await repo.create_server(12345)
        await db.connection.commit()

        with pytest.raises(sqlite3.IntegrityError):
            await repo.create_server(12345)

        await db.close()

    asyncio.run(run_test())


def test_get_server_returns_none_when_missing(tmp_path):
    async def run_test():
        db, repo = await setup_repository(tmp_path)

        server = await repo.get_server(12345)

        assert server is None

        await db.close()

    asyncio.run(run_test())


def test_server_exists(tmp_path):
    async def run_test():
        db, repo = await setup_repository(tmp_path)

        await repo.create_server(12345)
        await db.connection.commit()

        assert await repo.server_exists(12345) is True
        assert await repo.server_exists(99999) is False

        await db.close()

    asyncio.run(run_test())
