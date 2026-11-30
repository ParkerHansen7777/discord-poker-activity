
import asyncio

import pytest

from poker_bot.persistence.database import Database
from poker_bot.persistence.repositories.player_repository import PlayerRepository
from poker_bot.persistence.repositories.server_repository import ServerRepository
from poker_bot.persistence.repositories.transaction_repository import TransactionRepository
from poker_bot.application.services.registration_service import RegistrationService


async def create_service(db_path):
    database = Database(path=str(db_path))
    await database.initialize()

    player_repository = PlayerRepository(database)
    server_repository = ServerRepository(database)
    transaction_repository = TransactionRepository(database)

    service = RegistrationService(
        database,
        player_repository,
        server_repository,
        transaction_repository
    )

    return database, service, player_repository, server_repository, transaction_repository


def test_register_player_creates_server(tmp_path):
    async def run():
        database, service, player_repository, server_repository, _ = (
            await create_service(tmp_path / "poker.db")
        )

        try:
            await service.register_player(123, 456)

            assert await server_repository.server_exists(123)
            assert await player_repository.player_exists(123, 456)
        finally:
            await database.close()

    asyncio.run(run())


def test_register_player_uses_server_starting_allowance(tmp_path):
    async def run():
        database, service, player_repository, server_repository, _ = (
            await create_service(tmp_path / "poker.db")
        )

        try:
            await server_repository.create_server(123)

            await database.connection.execute(
                "UPDATE servers SET starting_allowance = ? WHERE guild_id = ?",
                (2500, 123)
            )
            await database.connection.commit()

            await service.register_player(123, 456)

            player = await player_repository.get_player(123, 456)

            assert player["balance"] == 2500
        finally:
            await database.close()

    asyncio.run(run())


def test_register_player_records_starting_allowance_transaction(tmp_path):
    async def run():
        database, service, _, _, transaction_repository = (
            await create_service(tmp_path / "poker.db")
        )

        try:
            await service.register_player(123, 456)

            transactions = await transaction_repository.get_player_transactions(
                123, 456
            )

            assert len(transactions) == 1

            transaction = transactions[0]

            assert transaction["from_user_id"] is None
            assert transaction["to_user_id"] == 456
            assert transaction["transaction_type"] == "starting_allowance"
            assert transaction["amount"] == 1000
            assert transaction["reason"] == "Initial player registration"
        finally:
            await database.close()

    asyncio.run(run())


def test_register_player_rejects_duplicate_registration(tmp_path):
    async def run():
        database, service, player_repository, _, transaction_repository = (
            await create_service(tmp_path / "poker.db")
        )

        try:
            await service.register_player(123, 456)

            with pytest.raises(ValueError, match="already registered"):
                await service.register_player(123, 456)

            player = await player_repository.get_player(123, 456)
            transactions = await transaction_repository.get_player_transactions(
                123, 456
            )

            assert player["balance"] == 1000
            assert len(transactions) == 1
        finally:
            await database.close()

    asyncio.run(run())


def test_register_player_rolls_back_on_transaction_failure(tmp_path):
    async def run():
        database, service, player_repository, server_repository, transaction_repository = (
            await create_service(tmp_path / "poker.db")
        )

        async def fail_create_transaction(*args, **kwargs):
            raise RuntimeError("Simulated transaction failure")

        transaction_repository.create_transaction = fail_create_transaction

        try:
            with pytest.raises(RuntimeError, match="Simulated transaction failure"):
                await service.register_player(123, 456)

            assert not await server_repository.server_exists(123)
            assert not await player_repository.player_exists(123, 456)
        finally:
            await database.close()

    asyncio.run(run())


def test_multiple_players_can_register_in_same_server(tmp_path):
    async def run():
        database, service, player_repository, server_repository, transaction_repository = (
            await create_service(tmp_path / "poker.db")
        )

        try:
            await service.register_player(123, 456)
            await service.register_player(123, 789)

            assert await server_repository.server_exists(123)
            assert await player_repository.player_exists(123, 456)
            assert await player_repository.player_exists(123, 789)

            transactions_1 = await transaction_repository.get_player_transactions(
                123, 456
            )
            transactions_2 = await transaction_repository.get_player_transactions(
                123, 789
            )

            assert len(transactions_1) == 1
            assert len(transactions_2) == 1
        finally:
            await database.close()

    asyncio.run(run())
