import asyncio
import pytest

from datetime import datetime, timezone, timedelta

import poker_bot.application.services.loan_service as loan_service_module

from poker_bot.persistence.database import Database
from poker_bot.persistence.repositories.player_repository import PlayerRepository
from poker_bot.persistence.repositories.server_repository import ServerRepository
from poker_bot.persistence.repositories.loan_repository import LoanRepository
from poker_bot.persistence.repositories.transaction_repository import TransactionRepository
from poker_bot.application.services.loan_service import LoanService


GUILD_ID = 123
USER_ID = 456


class FrozenDateTime(datetime):
    current_time = datetime(
        2026, 1, 22, 12, 0, tzinfo=timezone.utc
    )

    @classmethod
    def now(cls, tz=None):
        if tz is None:
            return cls.current_time.replace(tzinfo=None)

        return cls.current_time.astimezone(tz)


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


# --------------------------------------------------
# Loan creation tests
# --------------------------------------------------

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


# --------------------------------------------------
# Interest accrual tests
# --------------------------------------------------

def test_accrue_interest_does_nothing_before_one_week(
    tmp_path, monkeypatch
):
    async def run_test():
        db, service, players, servers, loans, transactions = (
            await create_service(tmp_path)
        )

        try:
            loan_id = await loans.create_loan(
                GUILD_ID, USER_ID, 1000, 500
            )

            start_time = FrozenDateTime.current_time - timedelta(days=6)

            await loans.update_loan(
                loan_id, 1000, 0, start_time.isoformat()
            )
            await db.connection.commit()

            monkeypatch.setattr(
                loan_service_module, "datetime", FrozenDateTime
            )

            await service.accrue_interest()

            loan = await loans.get_loan(loan_id)

            assert loan["accrued_interest"] == 0
            assert loan["last_interest_at"] == start_time.isoformat()

        finally:
            await db.close()

    asyncio.run(run_test())


def test_accrue_interest_for_one_week(tmp_path, monkeypatch):
    async def run_test():
        db, service, players, servers, loans, transactions = (
            await create_service(tmp_path)
        )

        try:
            loan_id = await loans.create_loan(
                GUILD_ID, USER_ID, 1000, 500
            )

            start_time = FrozenDateTime.current_time - timedelta(days=7)

            await loans.update_loan(
                loan_id, 1000, 0, start_time.isoformat()
            )
            await db.connection.commit()

            monkeypatch.setattr(
                loan_service_module, "datetime", FrozenDateTime
            )

            await service.accrue_interest()

            loan = await loans.get_loan(loan_id)

            assert loan["accrued_interest"] == 50
            assert loan["remaining_principal"] == 1000
            assert loan["last_interest_at"] == (
                start_time + timedelta(days=7)
            ).isoformat()

        finally:
            await db.close()

    asyncio.run(run_test())


def test_accrue_interest_compounds_over_multiple_weeks(
    tmp_path, monkeypatch
):
    async def run_test():
        db, service, players, servers, loans, transactions = (
            await create_service(tmp_path)
        )

        try:
            loan_id = await loans.create_loan(
                GUILD_ID, USER_ID, 1000, 500
            )

            start_time = FrozenDateTime.current_time - timedelta(days=14)

            await loans.update_loan(
                loan_id, 1000, 0, start_time.isoformat()
            )
            await db.connection.commit()

            monkeypatch.setattr(
                loan_service_module, "datetime", FrozenDateTime
            )

            await service.accrue_interest()

            loan = await loans.get_loan(loan_id)

            # Week 1: 1000 * 5% = 50
            # Week 2: 1050 * 5% = 52.5, rounded up to 53
            assert loan["accrued_interest"] == 103
            assert loan["remaining_principal"] == 1000

            assert loan["last_interest_at"] == (
                start_time + timedelta(days=14)
            ).isoformat()

        finally:
            await db.close()

    asyncio.run(run_test())


def test_accrue_interest_rounds_fractional_interest_up(
    tmp_path, monkeypatch
):
    async def run_test():
        db, service, players, servers, loans, transactions = (
            await create_service(tmp_path)
        )

        try:
            loan_id = await loans.create_loan(
                GUILD_ID, USER_ID, 101, 500
            )

            start_time = FrozenDateTime.current_time - timedelta(days=7)

            await loans.update_loan(
                loan_id, 101, 0, start_time.isoformat()
            )
            await db.connection.commit()

            monkeypatch.setattr(
                loan_service_module, "datetime", FrozenDateTime
            )

            await service.accrue_interest()

            loan = await loans.get_loan(loan_id)

            # 101 * 5% = 5.05, rounded up to 6.
            assert loan["accrued_interest"] == 6

        finally:
            await db.close()

    asyncio.run(run_test())


def test_accrue_interest_preserves_partial_weeks(
    tmp_path, monkeypatch
):
    async def run_test():
        db, service, players, servers, loans, transactions = (
            await create_service(tmp_path)
        )

        try:
            loan_id = await loans.create_loan(
                GUILD_ID, USER_ID, 1000, 500
            )

            start_time = FrozenDateTime.current_time - timedelta(days=10)

            await loans.update_loan(
                loan_id, 1000, 0, start_time.isoformat()
            )
            await db.connection.commit()

            monkeypatch.setattr(
                loan_service_module, "datetime", FrozenDateTime
            )

            await service.accrue_interest()

            loan = await loans.get_loan(loan_id)

            assert loan["accrued_interest"] == 50

            # Only seven days should have been consumed.
            assert loan["last_interest_at"] == (
                start_time + timedelta(days=7)
            ).isoformat()

            # Three days remain. A second run must not charge again.
            await service.accrue_interest()

            loan = await loans.get_loan(loan_id)

            assert loan["accrued_interest"] == 50
            assert loan["last_interest_at"] == (
                start_time + timedelta(days=7)
            ).isoformat()

        finally:
            await db.close()

    asyncio.run(run_test())


def test_accrue_interest_processes_multiple_players_and_servers(
    tmp_path, monkeypatch
):
    async def run_test():
        db, service, players, servers, loans, transactions = (
            await create_service(tmp_path)
        )

        try:
            await servers.create_server(789)
            await players.create_player(789, 999, 1000)
            await players.create_player(GUILD_ID, 999, 1000)

            loan_1 = await loans.create_loan(
                GUILD_ID, USER_ID, 1000, 500
            )
            loan_2 = await loans.create_loan(
                GUILD_ID, 999, 2000, 500
            )
            loan_3 = await loans.create_loan(
                789, 999, 500, 500
            )

            start_time = FrozenDateTime.current_time - timedelta(days=7)

            for loan_id, principal in [
                (loan_1, 1000),
                (loan_2, 2000),
                (loan_3, 500),
            ]:
                await loans.update_loan(
                    loan_id, principal, 0, start_time.isoformat()
                )

            await db.connection.commit()

            monkeypatch.setattr(
                loan_service_module, "datetime", FrozenDateTime
            )

            await service.accrue_interest()

            loan_1_data = await loans.get_loan(loan_1)
            loan_2_data = await loans.get_loan(loan_2)
            loan_3_data = await loans.get_loan(loan_3)

            assert loan_1_data["accrued_interest"] == 50
            assert loan_2_data["accrued_interest"] == 100
            assert loan_3_data["accrued_interest"] == 25

        finally:
            await db.close()

    asyncio.run(run_test())


def test_accrue_interest_excludes_paid_loans(tmp_path, monkeypatch):
    async def run_test():
        db, service, players, servers, loans, transactions = (
            await create_service(tmp_path)
        )

        try:
            loan_id = await loans.create_loan(
                GUILD_ID, USER_ID, 1000, 500
            )

            start_time = FrozenDateTime.current_time - timedelta(days=14)

            await loans.update_loan(
                loan_id, 1000, 0, start_time.isoformat()
            )
            await loans.mark_loan_paid(loan_id)
            await db.connection.commit()

            monkeypatch.setattr(
                loan_service_module, "datetime", FrozenDateTime
            )

            await service.accrue_interest()

            loan = await loans.get_loan(loan_id)

            assert loan["accrued_interest"] == 0
            assert loan["status"] == "paid"
            assert loan["last_interest_at"] == start_time.isoformat()

        finally:
            await db.close()

    asyncio.run(run_test())


def test_accrue_interest_does_not_charge_twice(
    tmp_path, monkeypatch
):
    async def run_test():
        db, service, players, servers, loans, transactions = (
            await create_service(tmp_path)
        )

        try:
            loan_id = await loans.create_loan(
                GUILD_ID, USER_ID, 1000, 500
            )

            start_time = FrozenDateTime.current_time - timedelta(days=7)

            await loans.update_loan(
                loan_id, 1000, 0, start_time.isoformat()
            )
            await db.connection.commit()

            monkeypatch.setattr(
                loan_service_module, "datetime", FrozenDateTime
            )

            await service.accrue_interest()
            await service.accrue_interest()

            loan = await loans.get_loan(loan_id)

            assert loan["accrued_interest"] == 50

        finally:
            await db.close()

    asyncio.run(run_test())


def test_accrue_interest_rolls_back_all_updates_on_failure(
    tmp_path, monkeypatch
):
    async def run_test():
        db, service, players, servers, loans, transactions = (
            await create_service(tmp_path)
        )

        try:
            loan_1 = await loans.create_loan(
                GUILD_ID, USER_ID, 1000, 500
            )
            loan_2 = await loans.create_loan(
                GUILD_ID, USER_ID, 2000, 500
            )

            start_time = FrozenDateTime.current_time - timedelta(days=7)

            await loans.update_loan(
                loan_1, 1000, 0, start_time.isoformat()
            )
            await loans.update_loan(
                loan_2, 2000, 0, start_time.isoformat()
            )
            await db.connection.commit()

            monkeypatch.setattr(
                loan_service_module, "datetime", FrozenDateTime
            )

            original_update = loans.update_loan
            call_count = 0

            async def fail_on_second_update(*args, **kwargs):
                nonlocal call_count
                call_count += 1

                if call_count == 2:
                    raise RuntimeError("Simulated database failure")

                return await original_update(*args, **kwargs)

            monkeypatch.setattr(
                loans, "update_loan", fail_on_second_update
            )

            with pytest.raises(
                RuntimeError, match="Simulated database failure"
            ):
                await service.accrue_interest()

            # Both loans should remain unchanged after rollback.
            first_loan = await loans.get_loan(loan_1)
            second_loan = await loans.get_loan(loan_2)

            assert first_loan["accrued_interest"] == 0
            assert second_loan["accrued_interest"] == 0

            assert first_loan["last_interest_at"] == start_time.isoformat()
            assert second_loan["last_interest_at"] == start_time.isoformat()

        finally:
            await db.close()

    asyncio.run(run_test())


# --------------------------------------------------
# Loan repayment tests
# --------------------------------------------------

def test_repay_loan_pays_accrued_interest_first(tmp_path):
    async def run_test():
        db, service, players, servers, loans, transactions = (
            await create_service(tmp_path)
        )

        try:
            await service.create_loan(GUILD_ID, USER_ID, 500)
            loan_id = (await loans.get_active_loans(GUILD_ID, USER_ID))[0]["loan_id"]
            await loans.update_loan(
                loan_id, 500, 100, "2026-12-01T00:00:00+00:00"
            )
            await db.connection.commit()

            await service.repay_loan(GUILD_ID, USER_ID, 40)

            loan = await loans.get_loan(loan_id)
            assert loan["accrued_interest"] == 60
            assert loan["remaining_principal"] == 500
            assert loan["status"] == "active"
            assert await players.get_balance(GUILD_ID, USER_ID) == 1460
        finally:
            await db.close()

    asyncio.run(run_test())


def test_repay_loan_pays_interest_then_principal(tmp_path):
    async def run_test():
        db, service, players, servers, loans, transactions = (
            await create_service(tmp_path)
        )

        try:
            await service.create_loan(GUILD_ID, USER_ID, 500)
            loan_id = (await loans.get_active_loans(GUILD_ID, USER_ID))[0]["loan_id"]
            await loans.update_loan(
                loan_id, 500, 100, "2026-12-01T00:00:00+00:00"
            )
            await db.connection.commit()

            await service.repay_loan(GUILD_ID, USER_ID, 150)

            loan = await loans.get_loan(loan_id)
            assert loan["accrued_interest"] == 0
            assert loan["remaining_principal"] == 450
            assert loan["status"] == "active"
            assert await players.get_balance(GUILD_ID, USER_ID) == 1350
        finally:
            await db.close()

    asyncio.run(run_test())


def test_repay_loan_marks_fully_repaid_loan_as_paid(tmp_path):
    async def run_test():
        db, service, players, servers, loans, transactions = (
            await create_service(tmp_path)
        )

        try:
            loan_id = await loans.create_loan(
                GUILD_ID, USER_ID, 400, 500
            )
            await loans.update_loan(
                loan_id, 400, 100, "2026-12-01T00:00:00+00:00"
            )
            await db.connection.commit()

            await service.repay_loan(GUILD_ID, USER_ID, 500)

            loan = await loans.get_loan(loan_id)
            assert loan["accrued_interest"] == 0
            assert loan["remaining_principal"] == 0
            assert loan["status"] == "paid"
            assert loan["paid_at"] is not None
            assert await service.get_total_debt(GUILD_ID, USER_ID) == 0
        finally:
            await db.close()

    asyncio.run(run_test())


def test_repay_loan_processes_multiple_loans_fifo(tmp_path):
    async def run_test():
        db, service, players, servers, loans, transactions = (
            await create_service(tmp_path)
        )

        try:
            first_loan_id = await loans.create_loan(
                GUILD_ID, USER_ID, 300, 500
            )
            second_loan_id = await loans.create_loan(
                GUILD_ID, USER_ID, 400, 500
            )
            await db.connection.commit()

            await service.repay_loan(GUILD_ID, USER_ID, 350)

            first_loan = await loans.get_loan(first_loan_id)
            second_loan = await loans.get_loan(second_loan_id)

            assert first_loan["status"] == "paid"
            assert first_loan["remaining_principal"] == 0
            assert second_loan["status"] == "active"
            assert second_loan["remaining_principal"] == 350
            assert second_loan["accrued_interest"] == 0
        finally:
            await db.close()

    asyncio.run(run_test())


def test_repay_loan_allows_exact_total_debt_repayment(tmp_path):
    async def run_test():
        db, service, players, servers, loans, transactions = (
            await create_service(tmp_path)
        )

        try:
            await service.create_loan(GUILD_ID, USER_ID, 200)
            await service.create_loan(GUILD_ID, USER_ID, 300)

            active_loans = await loans.get_active_loans(GUILD_ID, USER_ID)
            first_loan_id = active_loans[0]["loan_id"]
            second_loan_id = active_loans[1]["loan_id"]
            await db.connection.commit()

            assert await service.get_total_debt(GUILD_ID, USER_ID) == 500

            await service.repay_loan(GUILD_ID, USER_ID, 500)

            first_loan = await loans.get_loan(first_loan_id)
            second_loan = await loans.get_loan(second_loan_id)

            assert first_loan["status"] == "paid"
            assert second_loan["status"] == "paid"
            assert await service.get_total_debt(GUILD_ID, USER_ID) == 0
            assert await players.get_balance(GUILD_ID, USER_ID) == 1000
        finally:
            await db.close()

    asyncio.run(run_test())


def test_repay_loan_rejects_amount_exceeding_total_debt(tmp_path):
    async def run_test():
        db, service, players, servers, loans, transactions = (
            await create_service(tmp_path)
        )

        try:
            loan_id = await loans.create_loan(
                GUILD_ID, USER_ID, 100, 500
            )
            await db.connection.commit()
            original_balance = await players.get_balance(GUILD_ID, USER_ID)

            with pytest.raises(
                ValueError, match="Repayment amount larger than total debt"
            ):
                await service.repay_loan(GUILD_ID, USER_ID, 101)

            loan = await loans.get_loan(loan_id)
            assert loan["remaining_principal"] == 100
            assert loan["accrued_interest"] == 0
            assert loan["status"] == "active"
            assert await players.get_balance(GUILD_ID, USER_ID) == original_balance
        finally:
            await db.close()

    asyncio.run(run_test())


def test_repay_loan_rejects_amount_exceeding_player_balance(tmp_path):
    async def run_test():
        db, service, players, servers, loans, transactions = (
            await create_service(tmp_path)
        )

        try:
            loan_id = await loans.create_loan(
                GUILD_ID, USER_ID, 100, 500
            )
            await players.update_balance(GUILD_ID, USER_ID, 50)
            await db.connection.commit()

            with pytest.raises(
                ValueError, match="not enough chips for repayment"
            ):
                await service.repay_loan(GUILD_ID, USER_ID, 60)

            loan = await loans.get_loan(loan_id)
            assert loan["remaining_principal"] == 100
            assert await players.get_balance(GUILD_ID, USER_ID) == 50
        finally:
            await db.close()

    asyncio.run(run_test())


def test_repay_loan_rejects_unregistered_player(tmp_path):
    async def run_test():
        db, service, *_ = await create_service(tmp_path)

        try:
            with pytest.raises(ValueError, match="not registered"):
                await service.repay_loan(GUILD_ID, 999, 10)
        finally:
            await db.close()

    asyncio.run(run_test())


@pytest.mark.parametrize("amount", [1.5, "10", None, True, False])
def test_repay_loan_rejects_invalid_amount_type(tmp_path, amount):
    async def run_test():
        db, service, *_ = await create_service(tmp_path)

        try:
            with pytest.raises(TypeError, match="amount must be an integer"):
                await service.repay_loan(GUILD_ID, USER_ID, amount)
        finally:
            await db.close()

    asyncio.run(run_test())


@pytest.mark.parametrize("amount", [0, -1, -100])
def test_repay_loan_rejects_non_positive_amount(tmp_path, amount):
    async def run_test():
        db, service, *_ = await create_service(tmp_path)

        try:
            with pytest.raises(ValueError, match="greater than 0"):
                await service.repay_loan(GUILD_ID, USER_ID, amount)
        finally:
            await db.close()

    asyncio.run(run_test())


def test_repay_loan_rejects_repayment_when_player_has_no_debt(tmp_path):
    async def run_test():
        db, service, players, servers, loans, transactions = (
            await create_service(tmp_path)
        )

        try:
            with pytest.raises(
                ValueError, match="Repayment amount larger than total debt"
            ):
                await service.repay_loan(GUILD_ID, USER_ID, 1)

            assert await players.get_balance(GUILD_ID, USER_ID) == 1000
            assert await service.get_total_debt(GUILD_ID, USER_ID) == 0
        finally:
            await db.close()

    asyncio.run(run_test())


def test_repay_loan_records_transaction(tmp_path):
    async def run_test():
        db, service, players, servers, loans, transactions = (
            await create_service(tmp_path)
        )

        try:
            await service.create_loan(GUILD_ID, USER_ID, 300)
            await service.repay_loan(GUILD_ID, USER_ID, 125)

            records = await transactions.get_player_transactions(
                GUILD_ID, USER_ID
            )
            repayment_records = [
                record for record in records
                if record["transaction_type"] == "loan_repayment"
            ]

            assert len(repayment_records) == 1
            assert repayment_records[0]["amount"] == 125
            assert repayment_records[0]["from_user_id"] == USER_ID
            assert repayment_records[0]["to_user_id"] is None
            assert repayment_records[0]["reason"] == "Loan repayment"
            assert await players.get_balance(GUILD_ID, USER_ID) == 1175
        finally:
            await db.close()

    asyncio.run(run_test())


def test_repay_loan_rolls_back_when_transaction_creation_fails(
    tmp_path, monkeypatch
):
    async def run_test():
        db, service, players, servers, loans, transactions = (
            await create_service(tmp_path)
        )

        try:
            loan_id = await loans.create_loan(
                GUILD_ID, USER_ID, 300, 500
            )
            await db.connection.commit()
            original_balance = await players.get_balance(GUILD_ID, USER_ID)

            async def fail_create_transaction(*args, **kwargs):
                raise RuntimeError("Repayment transaction failed")

            monkeypatch.setattr(
                transactions, "create_transaction", fail_create_transaction
            )

            with pytest.raises(
                RuntimeError, match="Repayment transaction failed"
            ):
                await service.repay_loan(GUILD_ID, USER_ID, 100)

            loan = await loans.get_loan(loan_id)
            assert loan["remaining_principal"] == 300
            assert loan["accrued_interest"] == 0
            assert loan["status"] == "active"
            assert await players.get_balance(GUILD_ID, USER_ID) == original_balance
        finally:
            await db.close()

    asyncio.run(run_test())


def test_repay_loan_rolls_back_when_loan_update_fails(
    tmp_path, monkeypatch
):
    async def run_test():
        db, service, players, servers, loans, transactions = (
            await create_service(tmp_path)
        )

        try:
            loan_id = await loans.create_loan(
                GUILD_ID, USER_ID, 300, 500
            )
            await db.connection.commit()
            original_balance = await players.get_balance(GUILD_ID, USER_ID)

            async def fail_update_loan(*args, **kwargs):
                raise RuntimeError("Loan update failed")

            monkeypatch.setattr(loans, "update_loan", fail_update_loan)

            with pytest.raises(RuntimeError, match="Loan update failed"):
                await service.repay_loan(GUILD_ID, USER_ID, 100)

            loan = await loans.get_loan(loan_id)
            assert loan["remaining_principal"] == 300
            assert loan["accrued_interest"] == 0
            assert loan["status"] == "active"
            assert await players.get_balance(GUILD_ID, USER_ID) == original_balance
        finally:
            await db.close()

    asyncio.run(run_test())
