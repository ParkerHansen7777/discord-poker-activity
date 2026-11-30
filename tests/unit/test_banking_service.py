
import asyncio
import pytest

from poker_bot.persistence.database import Database
from poker_bot.persistence.repositories.player_repository import PlayerRepository
from poker_bot.persistence.repositories.server_repository import ServerRepository
from poker_bot.persistence.repositories.transaction_repository import TransactionRepository
from poker_bot.application.services.banking_service import BankingService


async def create_service(db_path, players=None, guild_ids=(123,)):
    database = Database(path=str(db_path))
    await database.initialize()

    player_repository = PlayerRepository(database)
    server_repository = ServerRepository(database)
    transaction_repository = TransactionRepository(database)

    for guild_id in guild_ids:
        await server_repository.create_server(guild_id)

    if players:
        for guild_id, user_id, balance in players:
            await player_repository.create_player(
                guild_id, user_id, balance
            )

    await database.connection.commit()

    service = BankingService(
        database,
        player_repository,
        transaction_repository
    )

    return (
        database,
        service,
        player_repository,
        server_repository,
        transaction_repository
    )


def test_get_balance(tmp_path):
    async def run():
        database, service, _, _, _ = await create_service(
            tmp_path / "poker.db",
            [(123, 456, 1500)]
        )

        try:
            balance = await service.get_balance(123, 456)
            assert balance == 1500
        finally:
            await database.close()

    asyncio.run(run())


def test_get_balance_unregistered_player(tmp_path):
    async def run():
        database, service, _, _, _ = await create_service(
            tmp_path / "poker.db"
        )

        try:
            with pytest.raises(ValueError, match="not registered"):
                await service.get_balance(123, 456)
        finally:
            await database.close()

    asyncio.run(run())


def test_successful_transfer_updates_balances(tmp_path):
    async def run():
        database, service, player_repository, _, _ = await create_service(
            tmp_path / "poker.db",
            [
                (123, 456, 1000),
                (123, 789, 500)
            ]
        )

        try:
            await service.transfer(123, 456, 789, 300)

            sender_balance = await player_repository.get_balance(123, 456)
            recipient_balance = await player_repository.get_balance(123, 789)

            assert sender_balance == 700
            assert recipient_balance == 800
        finally:
            await database.close()

    asyncio.run(run())


def test_successful_transfer_records_transaction(tmp_path):
    async def run():
        database, service, _, _, transaction_repository = await create_service(
            tmp_path / "poker.db",
            [
                (123, 456, 1000),
                (123, 789, 500)
            ]
        )

        try:
            await service.transfer(123, 456, 789, 300)

            transactions = await transaction_repository.get_player_transactions(
                123, 456
            )

            assert len(transactions) == 1

            transaction = transactions[0]

            assert transaction["guild_id"] == 123
            assert transaction["from_user_id"] == 456
            assert transaction["to_user_id"] == 789
            assert transaction["transaction_type"] == "player_transfer"
            assert transaction["amount"] == 300
            assert transaction["reason"] == "Player-to-player transfer"
        finally:
            await database.close()

    asyncio.run(run())


def test_transfer_rejects_insufficient_balance(tmp_path):
    async def run():
        database, service, player_repository, _, transaction_repository = (
            await create_service(
                tmp_path / "poker.db",
                [
                    (123, 456, 100),
                    (123, 789, 500)
                ]
            )
        )

        try:
            with pytest.raises(ValueError, match="Insufficient"):
                await service.transfer(123, 456, 789, 200)

            assert await player_repository.get_balance(123, 456) == 100
            assert await player_repository.get_balance(123, 789) == 500

            transactions = await transaction_repository.get_player_transactions(
                123, 456
            )
            assert len(transactions) == 0
        finally:
            await database.close()

    asyncio.run(run())


def test_transfer_rejects_unregistered_sender(tmp_path):
    async def run():
        database, service, _, _, _ = await create_service(
            tmp_path / "poker.db",
            [(123, 789, 500)]
        )

        try:
            with pytest.raises(ValueError, match="Sender is not registered"):
                await service.transfer(123, 456, 789, 100)
        finally:
            await database.close()

    asyncio.run(run())


def test_transfer_rejects_unregistered_recipient(tmp_path):
    async def run():
        database, service, _, _, _ = await create_service(
            tmp_path / "poker.db",
            [(123, 456, 1000)]
        )

        try:
            with pytest.raises(ValueError, match="Recipient is not registered"):
                await service.transfer(123, 456, 789, 100)
        finally:
            await database.close()

    asyncio.run(run())


def test_transfer_rejects_self_transfer(tmp_path):
    async def run():
        database, service, _, _, _ = await create_service(
            tmp_path / "poker.db",
            [(123, 456, 1000)]
        )

        try:
            with pytest.raises(ValueError, match="self transfers"):
                await service.transfer(123, 456, 456, 100)
        finally:
            await database.close()

    asyncio.run(run())


def test_transfer_rejects_invalid_amounts(tmp_path):
    async def run():
        database, service, _, _, _ = await create_service(
            tmp_path / "poker.db"
        )

        try:
            for amount in [0, -1]:
                with pytest.raises(ValueError):
                    await service.transfer(123, 456, 789, amount)

            for amount in [True, False, 1.5, "100", None]:
                with pytest.raises(TypeError):
                    await service.transfer(123, 456, 789, amount)
        finally:
            await database.close()

    asyncio.run(run())


def test_transfer_rolls_back_if_transaction_recording_fails(tmp_path):
    async def run():
        (
            database,
            service,
            player_repository,
            _,
            transaction_repository
        ) = await create_service(
            tmp_path / "poker.db",
            [
                (123, 456, 1000),
                (123, 789, 500)
            ]
        )

        async def fail_create_transaction(*args, **kwargs):
            raise RuntimeError("Simulated transaction failure")

        transaction_repository.create_transaction = fail_create_transaction

        try:
            with pytest.raises(RuntimeError, match="Simulated transaction failure"):
                await service.transfer(123, 456, 789, 300)

            assert await player_repository.get_balance(123, 456) == 1000
            assert await player_repository.get_balance(123, 789) == 500
        finally:
            await database.close()

    asyncio.run(run())


def test_transfer_rejects_player_from_different_server(tmp_path):
    async def run():
        database, service, player_repository, _, _ = await create_service(
            tmp_path / "poker.db",
            [
                (123, 456, 1000),
                (456, 789, 500)
            ],
            guild_ids=(123, 456)
        )

        try:
            with pytest.raises(ValueError, match="Recipient is not registered"):
                await service.transfer(123, 456, 789, 100)

            assert await player_repository.get_balance(123, 456) == 1000
            assert await player_repository.get_balance(456, 789) == 500
        finally:
            await database.close()

    asyncio.run(run())
