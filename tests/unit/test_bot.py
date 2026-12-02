
import asyncio
import discord
import pytest

from poker_bot.bot import PokerBot
from poker_bot.dependencies import ServiceContainer
from poker_bot.application.services.registration_service import RegistrationService
from poker_bot.application.services.banking_service import BankingService
from poker_bot.application.services.loan_service import LoanService
from poker_bot.application.services.transaction_service import TransactionService
from poker_bot.application.services.admin_service import AdminService


def test_setup_hook_initializes_database(tmp_path):
    async def run():
        bot = PokerBot(str(tmp_path / "test.db"))

        try:
            await bot.setup_hook()

            assert bot.database.connection is not None
        finally:
            await bot.close()

    asyncio.run(run())


def test_setup_hook_builds_service_container(tmp_path):
    async def run():
        bot = PokerBot(str(tmp_path / "test.db"))

        try:
            await bot.setup_hook()

            assert isinstance(bot.services, ServiceContainer)

            assert isinstance(
                bot.services.registration_service, RegistrationService
            )
            assert isinstance(
                bot.services.banking_service, BankingService
            )
            assert isinstance(
                bot.services.loan_service, LoanService
            )
            assert isinstance(
                bot.services.transaction_service, TransactionService
            )
            assert isinstance(
                bot.services.admin_service, AdminService
            )
        finally:
            await bot.close()

    asyncio.run(run())


def test_database_remains_open_after_setup(tmp_path):
    async def run():
        bot = PokerBot(str(tmp_path / "test.db"))

        try:
            await bot.setup_hook()

            assert bot.database.connection is not None
            assert bot.services is not None
        finally:
            await bot.close()

    asyncio.run(run())


def test_close_closes_database(tmp_path, monkeypatch):
    async def run():
        bot = PokerBot(str(tmp_path / "test.db"))
        parent_close_called = False

        async def fake_parent_close(self):
            nonlocal parent_close_called
            parent_close_called = True

        monkeypatch.setattr(discord.Client, "close", fake_parent_close)

        await bot.setup_hook()

        assert bot.database.connection is not None

        await bot.close()

        assert parent_close_called
        assert bot.database.connection is None

    asyncio.run(run())


def test_close_closes_database_if_parent_close_fails(tmp_path, monkeypatch):
    async def run():
        bot = PokerBot(str(tmp_path / "test.db"))

        async def failing_parent_close(self):
            raise RuntimeError("Simulated Discord shutdown failure")

        monkeypatch.setattr(
            discord.Client, "close", failing_parent_close
        )

        await bot.setup_hook()

        assert bot.database.connection is not None

        with pytest.raises(
            RuntimeError, match="Simulated Discord shutdown failure"
        ):
            await bot.close()

        assert bot.database.connection is None

    asyncio.run(run())
