
import asyncio
import pytest

from poker_bot.persistence.database import Database
from poker_bot.persistence.repositories.player_repository import PlayerRepository
from poker_bot.persistence.repositories.server_repository import ServerRepository
from poker_bot.persistence.repositories.transaction_repository import TransactionRepository
from poker_bot.application.services.transaction_service import TransactionService, TransactionHistoryPage


async def setup_service(tmp_path):
    db = Database(tmp_path / "test.db")
    await db.initialize()

    server_repository = ServerRepository(db)
    player_repository = PlayerRepository(db)
    transaction_repository = TransactionRepository(db)

    await server_repository.create_server(12345)

    for user_id in (67890, 67891, 67892):
        await player_repository.create_player(12345, user_id, 1000)

    await db.connection.commit()

    service = TransactionService(
        player_repository,
        server_repository,
        transaction_repository
    )

    return db, service, transaction_repository


def test_get_player_history_returns_transactions(tmp_path):
    async def run_test():
        db, service, repo = await setup_service(tmp_path)

        first_id = await repo.create_transaction(
            12345, 100, "transfer",
            from_user_id=67890,
            to_user_id=67891,
        )

        second_id = await repo.create_transaction(
            12345, 200, "transfer",
            from_user_id=67892,
            to_user_id=67890,
        )

        await db.connection.commit()

        result = await service.get_player_history(12345, 67890)

        assert isinstance(result, TransactionHistoryPage)
        assert len(result.transactions) == 2
        assert result.page == 1
        assert result.page_size == 10
        assert result.has_next is False

        assert {
            transaction["transaction_id"]
            for transaction in result.transactions
        } == {first_id, second_id}

        await db.close()

    asyncio.run(run_test())


def test_get_server_history_returns_transactions(tmp_path):
    async def run_test():
        db, service, repo = await setup_service(tmp_path)

        first_id = await repo.create_transaction(
            12345, 100, "transfer",
            from_user_id=67890,
            to_user_id=67891,
        )

        second_id = await repo.create_transaction(
            12345, 200, "loan_disbursement",
            to_user_id=67890,
        )

        await db.connection.commit()

        result = await service.get_server_history(12345)

        assert isinstance(result, TransactionHistoryPage)
        assert len(result.transactions) == 2
        assert result.page == 1
        assert result.page_size == 10
        assert result.has_next is False

        assert {
            transaction["transaction_id"]
            for transaction in result.transactions
        } == {first_id, second_id}

        await db.close()

    asyncio.run(run_test())


def test_player_history_pagination_has_next(tmp_path):
    async def run_test():
        db, service, repo = await setup_service(tmp_path)

        transaction_ids = []

        for amount in range(1, 6):
            transaction_id = await repo.create_transaction(
                12345, amount, "transfer",
                from_user_id=67890,
                to_user_id=67891,
            )
            transaction_ids.append(transaction_id)

        await db.connection.commit()

        first_page = await service.get_player_history(
            12345, 67890, page=1, page_size=2
        )

        second_page = await service.get_player_history(
            12345, 67890, page=2, page_size=2
        )

        third_page = await service.get_player_history(
            12345, 67890, page=3, page_size=2
        )

        expected_order = list(reversed(transaction_ids))

        assert first_page.page == 1
        assert first_page.has_next is True
        assert len(first_page.transactions) == 2

        assert second_page.page == 2
        assert second_page.has_next is True
        assert len(second_page.transactions) == 2

        assert third_page.page == 3
        assert third_page.has_next is False
        assert len(third_page.transactions) == 1

        assert [
            transaction["transaction_id"]
            for transaction in first_page.transactions
        ] == expected_order[:2]

        assert [
            transaction["transaction_id"]
            for transaction in second_page.transactions
        ] == expected_order[2:4]

        assert [
            transaction["transaction_id"]
            for transaction in third_page.transactions
        ] == expected_order[4:]

        await db.close()

    asyncio.run(run_test())


def test_server_history_pagination_has_next(tmp_path):
    async def run_test():
        db, service, repo = await setup_service(tmp_path)

        for amount in range(1, 6):
            await repo.create_transaction(
                12345, amount, "transfer",
                from_user_id=67890,
                to_user_id=67891,
            )

        await db.connection.commit()

        first_page = await service.get_server_history(
            12345, page=1, page_size=2
        )

        second_page = await service.get_server_history(
            12345, page=2, page_size=2
        )

        third_page = await service.get_server_history(
            12345, page=3, page_size=2
        )

        assert len(first_page.transactions) == 2
        assert first_page.has_next is True

        assert len(second_page.transactions) == 2
        assert second_page.has_next is True

        assert len(third_page.transactions) == 1
        assert third_page.has_next is False

        await db.close()

    asyncio.run(run_test())


def test_player_history_returns_empty_page(tmp_path):
    async def run_test():
        db, service, _ = await setup_service(tmp_path)

        result = await service.get_player_history(12345, 67890)

        assert result.transactions == []
        assert result.page == 1
        assert result.has_next is False

        await db.close()

    asyncio.run(run_test())


def test_server_history_returns_empty_page(tmp_path):
    async def run_test():
        db, service, _ = await setup_service(tmp_path)

        result = await service.get_server_history(12345)

        assert result.transactions == []
        assert result.page == 1
        assert result.has_next is False

        await db.close()

    asyncio.run(run_test())


def test_player_history_filters_by_transaction_type(tmp_path):
    async def run_test():
        db, service, repo = await setup_service(tmp_path)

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

        result = await service.get_player_history(
            12345, 67890, transaction_type="loan_disbursement"
        )

        assert len(result.transactions) == 1
        assert result.transactions[0]["transaction_id"] == loan_id
        assert result.transactions[0]["transaction_id"] != transfer_id

        await db.close()

    asyncio.run(run_test())


def test_server_history_filters_by_transaction_type(tmp_path):
    async def run_test():
        db, service, repo = await setup_service(tmp_path)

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

        result = await service.get_server_history(
            12345, transaction_type="loan_disbursement"
        )

        assert len(result.transactions) == 1
        assert result.transactions[0]["transaction_id"] == loan_id

        await db.close()

    asyncio.run(run_test())


def test_get_player_history_rejects_unregistered_player(tmp_path):
    async def run_test():
        db, service, _ = await setup_service(tmp_path)

        with pytest.raises(ValueError, match="player is not registered"):
            await service.get_player_history(12345, 99999)

        await db.close()

    asyncio.run(run_test())


def test_get_player_history_rejects_missing_server(tmp_path):
    async def run_test():
        db, service, _ = await setup_service(tmp_path)

        with pytest.raises(ValueError, match="player is not registered"):
            await service.get_player_history(99999, 67890)

        await db.close()

    asyncio.run(run_test())


def test_get_server_history_rejects_missing_server(tmp_path):
    async def run_test():
        db, service, _ = await setup_service(tmp_path)

        with pytest.raises(ValueError, match="server is not registered"):
            await service.get_server_history(99999)

        await db.close()

    asyncio.run(run_test())


@pytest.mark.parametrize("guild_id", [0, -1])
def test_get_player_history_rejects_invalid_guild_id(tmp_path, guild_id):
    async def run_test():
        db, service, _ = await setup_service(tmp_path)

        with pytest.raises(ValueError, match="guild_id"):
            await service.get_player_history(guild_id, 67890)

        await db.close()

    asyncio.run(run_test())


@pytest.mark.parametrize("user_id", [0, -1])
def test_get_player_history_rejects_invalid_user_id(tmp_path, user_id):
    async def run_test():
        db, service, _ = await setup_service(tmp_path)

        with pytest.raises(ValueError, match="user_id"):
            await service.get_player_history(12345, user_id)

        await db.close()

    asyncio.run(run_test())


@pytest.mark.parametrize("identifier", [True, False, 1.5, "12345", None])
def test_get_player_history_rejects_invalid_identifier_types(tmp_path, identifier):
    async def run_test():
        db, service, _ = await setup_service(tmp_path)

        with pytest.raises(TypeError):
            await service.get_player_history(identifier, 67890)

        with pytest.raises(TypeError):
            await service.get_player_history(12345, identifier)

        await db.close()

    asyncio.run(run_test())


@pytest.mark.parametrize("guild_id", [True, False, 1.5, "12345", None])
def test_get_server_history_rejects_invalid_guild_id_types(tmp_path, guild_id):
    async def run_test():
        db, service, _ = await setup_service(tmp_path)

        with pytest.raises(TypeError):
            await service.get_server_history(guild_id)

        await db.close()

    asyncio.run(run_test())


@pytest.mark.parametrize("page", [0, -1])
def test_history_rejects_invalid_page_values(tmp_path, page):
    async def run_test():
        db, service, _ = await setup_service(tmp_path)

        with pytest.raises(ValueError, match="page"):
            await service.get_player_history(12345, 67890, page=page)

        with pytest.raises(ValueError, match="page"):
            await service.get_server_history(12345, page=page)

        await db.close()

    asyncio.run(run_test())


@pytest.mark.parametrize("page", [True, False, 1.5, "1", None])
def test_history_rejects_invalid_page_types(tmp_path, page):
    async def run_test():
        db, service, _ = await setup_service(tmp_path)

        with pytest.raises(TypeError, match="page"):
            await service.get_player_history(12345, 67890, page=page)

        with pytest.raises(TypeError, match="page"):
            await service.get_server_history(12345, page=page)

        await db.close()

    asyncio.run(run_test())


@pytest.mark.parametrize("page_size", [0, -1, 51])
def test_history_rejects_invalid_page_sizes(tmp_path, page_size):
    async def run_test():
        db, service, _ = await setup_service(tmp_path)

        with pytest.raises(ValueError, match="page_size"):
            await service.get_player_history(
                12345, 67890, page_size=page_size
            )

        with pytest.raises(ValueError, match="page_size"):
            await service.get_server_history(
                12345, page_size=page_size
            )

        await db.close()

    asyncio.run(run_test())


@pytest.mark.parametrize("page_size", [True, False, 1.5, "10", None])
def test_history_rejects_invalid_page_size_types(tmp_path, page_size):
    async def run_test():
        db, service, _ = await setup_service(tmp_path)

        with pytest.raises(TypeError, match="page_size"):
            await service.get_player_history(
                12345, 67890, page_size=page_size
            )

        with pytest.raises(TypeError, match="page_size"):
            await service.get_server_history(
                12345, page_size=page_size
            )

        await db.close()

    asyncio.run(run_test())


@pytest.mark.parametrize("transaction_type", ["", "   "])
def test_history_rejects_empty_transaction_type(tmp_path, transaction_type):
    async def run_test():
        db, service, _ = await setup_service(tmp_path)

        with pytest.raises(ValueError, match="transaction_type"):
            await service.get_player_history(
                12345, 67890, transaction_type=transaction_type
            )

        with pytest.raises(ValueError, match="transaction_type"):
            await service.get_server_history(
                12345, transaction_type=transaction_type
            )

        await db.close()

    asyncio.run(run_test())


@pytest.mark.parametrize("transaction_type", [123, True, False, [], {}])
def test_history_rejects_invalid_transaction_type(tmp_path, transaction_type):
    async def run_test():
        db, service, _ = await setup_service(tmp_path)

        with pytest.raises(TypeError, match="transaction_type"):
            await service.get_player_history(
                12345, 67890, transaction_type=transaction_type
            )

        with pytest.raises(TypeError, match="transaction_type"):
            await service.get_server_history(
                12345, transaction_type=transaction_type
            )

        await db.close()

    asyncio.run(run_test())
