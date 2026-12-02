
import asyncio
import pytest

from poker_bot.persistence.database import Database
from poker_bot.persistence.repositories.player_repository import PlayerRepository
from poker_bot.persistence.repositories.server_repository import ServerRepository
from poker_bot.persistence.repositories.transaction_repository import TransactionRepository
from poker_bot.persistence.repositories.loan_repository import LoanRepository
from poker_bot.application.services.admin_service import AdminService, ServerSummary


GUILD_ID = 12345
USER_ID = 67890
SECOND_USER_ID = 67891
ADMIN_ID = 99999


async def setup_admin_service(tmp_path):
    database = Database(tmp_path / "test.db")
    await database.initialize()

    player_repository = PlayerRepository(database)
    server_repository = ServerRepository(database)
    transaction_repository = TransactionRepository(database)
    loan_repository = LoanRepository(database)

    await server_repository.create_server(GUILD_ID)
    await player_repository.create_player(GUILD_ID, USER_ID, 1000)
    await player_repository.create_player(GUILD_ID, SECOND_USER_ID, 500)
    await database.connection.commit()

    admin_service = AdminService(
        database,
        player_repository,
        server_repository,
        transaction_repository,
        loan_repository,
    )

    return (
        database,
        player_repository,
        server_repository,
        transaction_repository,
        loan_repository,
        admin_service,
    )


# ---------------------------------------------------------
# PlayerRepository aggregate tests
# ---------------------------------------------------------

def test_count_players(tmp_path):
    async def run():
        (
            database,
            player_repository,
            *_,
        ) = await setup_admin_service(tmp_path)

        try:
            count = await player_repository.count_players(GUILD_ID)
            assert count == 2
        finally:
            await database.close()

    asyncio.run(run())


def test_count_players_returns_zero_for_empty_server(tmp_path):
    async def run():
        database = Database(tmp_path / "test.db")
        await database.initialize()

        server_repository = ServerRepository(database)
        player_repository = PlayerRepository(database)

        await server_repository.create_server(GUILD_ID)
        await database.connection.commit()

        try:
            count = await player_repository.count_players(GUILD_ID)
            assert count == 0
        finally:
            await database.close()

    asyncio.run(run())


def test_get_total_balance(tmp_path):
    async def run():
        (
            database,
            player_repository,
            *_,
        ) = await setup_admin_service(tmp_path)

        try:
            total = await player_repository.get_total_balance(GUILD_ID)
            assert total == 1500
        finally:
            await database.close()

    asyncio.run(run())


def test_get_total_balance_returns_zero_for_empty_server(tmp_path):
    async def run():
        database = Database(tmp_path / "test.db")
        await database.initialize()

        server_repository = ServerRepository(database)
        player_repository = PlayerRepository(database)

        await server_repository.create_server(GUILD_ID)
        await database.connection.commit()

        try:
            total = await player_repository.get_total_balance(GUILD_ID)
            assert total == 0
        finally:
            await database.close()

    asyncio.run(run())


def test_player_aggregates_are_isolated_by_guild(tmp_path):
    async def run():
        (
            database,
            player_repository,
            server_repository,
            *_,
        ) = await setup_admin_service(tmp_path)

        try:
            second_guild = 54321
            await server_repository.create_server(second_guild)
            await player_repository.create_player(second_guild, USER_ID, 250)
            await database.connection.commit()

            assert await player_repository.count_players(GUILD_ID) == 2
            assert await player_repository.get_total_balance(GUILD_ID) == 1500

            assert await player_repository.count_players(second_guild) == 1
            assert await player_repository.get_total_balance(second_guild) == 250
        finally:
            await database.close()

    asyncio.run(run())


# ---------------------------------------------------------
# LoanRepository aggregate tests
# ---------------------------------------------------------

def test_get_total_outstanding_debt(tmp_path):
    async def run():
        (
            database,
            _,
            _,
            _,
            loan_repository,
            _,
        ) = await setup_admin_service(tmp_path)

        try:
            loan_one = await loan_repository.create_loan(
                GUILD_ID, USER_ID, 500, 500
            )
            loan_two = await loan_repository.create_loan(
                GUILD_ID, SECOND_USER_ID, 300, 500
            )

            await database.connection.execute(
                "UPDATE loans SET accrued_interest = ? WHERE loan_id = ?",
                (25, loan_one),
            )
            await database.connection.execute(
                "UPDATE loans SET accrued_interest = ? WHERE loan_id = ?",
                (15, loan_two),
            )
            await database.connection.commit()

            total = await loan_repository.get_total_outstanding_debt(GUILD_ID)

            assert total == 840
        finally:
            await database.close()

    asyncio.run(run())


def test_total_outstanding_debt_excludes_paid_loans(tmp_path):
    async def run():
        (
            database,
            _,
            _,
            _,
            loan_repository,
            _,
        ) = await setup_admin_service(tmp_path)

        try:
            active_loan = await loan_repository.create_loan(
                GUILD_ID, USER_ID, 500, 500
            )
            paid_loan = await loan_repository.create_loan(
                GUILD_ID, SECOND_USER_ID, 300, 500
            )

            await loan_repository.mark_loan_paid(paid_loan)
            await database.connection.commit()

            total = await loan_repository.get_total_outstanding_debt(GUILD_ID)

            assert total == 500
        finally:
            await database.close()

    asyncio.run(run())


def test_total_outstanding_debt_returns_zero_when_no_loans(tmp_path):
    async def run():
        (
            database,
            _,
            _,
            _,
            loan_repository,
            _,
        ) = await setup_admin_service(tmp_path)

        try:
            total = await loan_repository.get_total_outstanding_debt(GUILD_ID)
            assert total == 0
        finally:
            await database.close()

    asyncio.run(run())


# ---------------------------------------------------------
# AdminService grant tests
# ---------------------------------------------------------

def test_grant_chips_updates_balance_and_records_transaction(tmp_path):
    async def run():
        (
            database,
            player_repository,
            _,
            transaction_repository,
            _,
            admin_service,
        ) = await setup_admin_service(tmp_path)

        try:
            await admin_service.grant_chips(
                GUILD_ID, USER_ID, 250, ADMIN_ID, "Compensation"
            )

            assert await player_repository.get_balance(GUILD_ID, USER_ID) == 1250

            transaction = await transaction_repository.get_transaction(1)

            assert transaction["guild_id"] == GUILD_ID
            assert transaction["amount"] == 250
            assert transaction["transaction_type"] == "admin_grant"
            assert transaction["from_user_id"] is None
            assert transaction["to_user_id"] == USER_ID
            assert transaction["actor_user_id"] == ADMIN_ID
            assert transaction["reason"] == "Compensation"
        finally:
            await database.close()

    asyncio.run(run())


def test_grant_chips_rejects_unregistered_player(tmp_path):
    async def run():
        (
            database,
            _,
            _,
            _,
            _,
            admin_service,
        ) = await setup_admin_service(tmp_path)

        try:
            with pytest.raises(ValueError, match="player is not registered"):
                await admin_service.grant_chips(
                    GUILD_ID, 11111, 250, ADMIN_ID, "Compensation"
                )
        finally:
            await database.close()

    asyncio.run(run())


# ---------------------------------------------------------
# AdminService removal tests
# ---------------------------------------------------------

def test_remove_chips_updates_balance_and_records_transaction(tmp_path):
    async def run():
        (
            database,
            player_repository,
            _,
            transaction_repository,
            _,
            admin_service,
        ) = await setup_admin_service(tmp_path)

        try:
            await admin_service.remove_chips(
                GUILD_ID, USER_ID, 250, ADMIN_ID, "Penalty"
            )

            assert await player_repository.get_balance(GUILD_ID, USER_ID) == 750

            transaction = await transaction_repository.get_transaction(1)

            assert transaction["guild_id"] == GUILD_ID
            assert transaction["amount"] == 250
            assert transaction["transaction_type"] == "admin_removal"
            assert transaction["from_user_id"] == USER_ID
            assert transaction["to_user_id"] is None
            assert transaction["actor_user_id"] == ADMIN_ID
            assert transaction["reason"] == "Penalty"
        finally:
            await database.close()

    asyncio.run(run())


def test_remove_chips_rejects_unregistered_player(tmp_path):
    async def run():
        (
            database,
            _,
            _,
            _,
            _,
            admin_service,
        ) = await setup_admin_service(tmp_path)

        try:
            with pytest.raises(ValueError, match="player is not registered"):
                await admin_service.remove_chips(
                    GUILD_ID, 11111, 250, ADMIN_ID, "Penalty"
                )
        finally:
            await database.close()

    asyncio.run(run())


def test_remove_chips_rejects_amount_exceeding_balance(tmp_path):
    async def run():
        (
            database,
            player_repository,
            _,
            transaction_repository,
            _,
            admin_service,
        ) = await setup_admin_service(tmp_path)

        try:
            with pytest.raises(ValueError, match="negative balance"):
                await admin_service.remove_chips(
                    GUILD_ID, USER_ID, 1500, ADMIN_ID, "Penalty"
                )

            assert await player_repository.get_balance(GUILD_ID, USER_ID) == 1000

            cursor = await database.connection.execute(
                "SELECT COUNT(*) FROM transactions"
            )
            assert (await cursor.fetchone())[0] == 0
        finally:
            await database.close()

    asyncio.run(run())


# ---------------------------------------------------------
# AdminService validation tests
# ---------------------------------------------------------

@pytest.mark.parametrize("amount", [0, -1])
def test_admin_actions_reject_non_positive_amounts(tmp_path, amount):
    async def run():
        (
            database,
            _,
            _,
            _,
            _,
            admin_service,
        ) = await setup_admin_service(tmp_path)

        try:
            with pytest.raises(ValueError):
                await admin_service.grant_chips(
                    GUILD_ID, USER_ID, amount, ADMIN_ID, "Reason"
                )

            with pytest.raises(ValueError):
                await admin_service.remove_chips(
                    GUILD_ID, USER_ID, amount, ADMIN_ID, "Reason"
                )
        finally:
            await database.close()

    asyncio.run(run())


@pytest.mark.parametrize("amount", [True, 1.5, "100", None])
def test_admin_actions_reject_non_integer_amounts(tmp_path, amount):
    async def run():
        (
            database,
            _,
            _,
            _,
            _,
            admin_service,
        ) = await setup_admin_service(tmp_path)

        try:
            with pytest.raises(TypeError):
                await admin_service.grant_chips(
                    GUILD_ID, USER_ID, amount, ADMIN_ID, "Reason"
                )

            with pytest.raises(TypeError):
                await admin_service.remove_chips(
                    GUILD_ID, USER_ID, amount, ADMIN_ID, "Reason"
                )
        finally:
            await database.close()

    asyncio.run(run())


@pytest.mark.parametrize(
    "guild_id,user_id,actor_user_id",
    [
        (0, USER_ID, ADMIN_ID),
        (GUILD_ID, 0, ADMIN_ID),
        (GUILD_ID, USER_ID, 0),
        (True, USER_ID, ADMIN_ID),
        (GUILD_ID, True, ADMIN_ID),
        (GUILD_ID, USER_ID, True),
    ],
)
def test_admin_actions_reject_invalid_ids(
    tmp_path, guild_id, user_id, actor_user_id
):
    async def run():
        (
            database,
            _,
            _,
            _,
            _,
            admin_service,
        ) = await setup_admin_service(tmp_path)

        try:
            with pytest.raises((TypeError, ValueError)):
                await admin_service.grant_chips(
                    guild_id, user_id, 100, actor_user_id, "Reason"
                )
        finally:
            await database.close()

    asyncio.run(run())


@pytest.mark.parametrize("reason", ["", "   ", "\t\n"])
def test_admin_actions_reject_empty_reasons(tmp_path, reason):
    async def run():
        (
            database,
            _,
            _,
            _,
            _,
            admin_service,
        ) = await setup_admin_service(tmp_path)

        try:
            with pytest.raises(ValueError, match="reason"):
                await admin_service.grant_chips(
                    GUILD_ID, USER_ID, 100, ADMIN_ID, reason
                )
        finally:
            await database.close()

    asyncio.run(run())


@pytest.mark.parametrize("reason", [None, 123, True])
def test_admin_actions_reject_non_string_reasons(tmp_path, reason):
    async def run():
        (
            database,
            _,
            _,
            _,
            _,
            admin_service,
        ) = await setup_admin_service(tmp_path)

        try:
            with pytest.raises(TypeError, match="reason"):
                await admin_service.grant_chips(
                    GUILD_ID, USER_ID, 100, ADMIN_ID, reason
                )
        finally:
            await database.close()

    asyncio.run(run())


# ---------------------------------------------------------
# AdminService transaction rollback tests
# ---------------------------------------------------------

def test_grant_chips_rolls_back_if_transaction_creation_fails(tmp_path):
    async def run():
        (
            database,
            player_repository,
            _,
            transaction_repository,
            _,
            admin_service,
        ) = await setup_admin_service(tmp_path)

        async def fail_transaction(*args, **kwargs):
            raise RuntimeError("Simulated transaction failure")

        transaction_repository.create_transaction = fail_transaction

        try:
            with pytest.raises(RuntimeError, match="Simulated transaction failure"):
                await admin_service.grant_chips(
                    GUILD_ID, USER_ID, 250, ADMIN_ID, "Compensation"
                )

            assert await player_repository.get_balance(GUILD_ID, USER_ID) == 1000

            cursor = await database.connection.execute(
                "SELECT COUNT(*) FROM transactions"
            )
            assert (await cursor.fetchone())[0] == 0
        finally:
            await database.close()

    asyncio.run(run())


def test_remove_chips_rolls_back_if_transaction_creation_fails(tmp_path):
    async def run():
        (
            database,
            player_repository,
            _,
            transaction_repository,
            _,
            admin_service,
        ) = await setup_admin_service(tmp_path)

        async def fail_transaction(*args, **kwargs):
            raise RuntimeError("Simulated transaction failure")

        transaction_repository.create_transaction = fail_transaction

        try:
            with pytest.raises(RuntimeError, match="Simulated transaction failure"):
                await admin_service.remove_chips(
                    GUILD_ID, USER_ID, 250, ADMIN_ID, "Penalty"
                )

            assert await player_repository.get_balance(GUILD_ID, USER_ID) == 1000

            cursor = await database.connection.execute(
                "SELECT COUNT(*) FROM transactions"
            )
            assert (await cursor.fetchone())[0] == 0
        finally:
            await database.close()

    asyncio.run(run())


# ---------------------------------------------------------
# AdminService server summary tests
# ---------------------------------------------------------

def test_get_server_summary(tmp_path):
    async def run():
        (
            database,
            _,
            _,
            _,
            loan_repository,
            admin_service,
        ) = await setup_admin_service(tmp_path)

        try:
            loan_id = await loan_repository.create_loan(
                GUILD_ID, USER_ID, 500, 500
            )

            await database.connection.execute(
                "UPDATE loans SET accrued_interest = ? WHERE loan_id = ?",
                (25, loan_id),
            )
            await database.connection.commit()

            summary = await admin_service.get_server_summary(GUILD_ID)

            assert summary == ServerSummary(
                player_count=2,
                total_chips=1500,
                total_debt=525,
                net_worth=975,
            )
        finally:
            await database.close()

    asyncio.run(run())


def test_get_server_summary_for_empty_server(tmp_path):
    async def run():
        database = Database(tmp_path / "test.db")
        await database.initialize()

        server_repository = ServerRepository(database)
        player_repository = PlayerRepository(database)
        transaction_repository = TransactionRepository(database)
        loan_repository = LoanRepository(database)

        await server_repository.create_server(GUILD_ID)
        await database.connection.commit()

        admin_service = AdminService(
            database,
            player_repository,
            server_repository,
            transaction_repository,
            loan_repository,
        )

        try:
            summary = await admin_service.get_server_summary(GUILD_ID)

            assert summary == ServerSummary(
                player_count=0,
                total_chips=0,
                total_debt=0,
                net_worth=0,
            )
        finally:
            await database.close()

    asyncio.run(run())


def test_get_server_summary_rejects_unregistered_server(tmp_path):
    async def run():
        (
            database,
            _,
            _,
            _,
            _,
            admin_service,
        ) = await setup_admin_service(tmp_path)

        try:
            with pytest.raises(ValueError, match="server is not registered"):
                await admin_service.get_server_summary(99999)
        finally:
            await database.close()

    asyncio.run(run())


@pytest.mark.parametrize("guild_id", [0, -1, True, 1.5, "12345"])
def test_get_server_summary_rejects_invalid_guild_id(tmp_path, guild_id):
    async def run():
        (
            database,
            _,
            _,
            _,
            _,
            admin_service,
        ) = await setup_admin_service(tmp_path)

        try:
            with pytest.raises((TypeError, ValueError)):
                await admin_service.get_server_summary(guild_id)
        finally:
            await database.close()

    asyncio.run(run())
