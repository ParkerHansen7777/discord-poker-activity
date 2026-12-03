
from unittest.mock import AsyncMock, MagicMock, call

import pytest
from discord.ext import commands

from poker_bot.bot import PokerBot


@pytest.fixture
def bot():
    instance = PokerBot(database=":memory:")

    # Replace the database with a mock so tests don't need a real connection.
    instance.database = MagicMock()
    instance.database.initialize = AsyncMock()
    instance.database.close = AsyncMock()

    return instance


@pytest.mark.asyncio
async def test_setup_hook_initializes_database(bot, monkeypatch):
    services = MagicMock()
    build_services = MagicMock(return_value=services)

    monkeypatch.setattr("poker_bot.bot.build_services", build_services)

    bot.load_extension = AsyncMock()
    bot.tree.sync = AsyncMock()

    await bot.setup_hook()

    bot.database.initialize.assert_awaited_once()
    build_services.assert_called_once_with(bot.database)
    assert bot.services is services


@pytest.mark.asyncio
async def test_setup_hook_loads_all_extensions(bot, monkeypatch):
    monkeypatch.setattr(
        "poker_bot.bot.build_services",
        MagicMock(return_value=MagicMock())
    )

    bot.load_extension = AsyncMock()
    bot.tree.sync = AsyncMock()

    await bot.setup_hook()

    bot.load_extension.assert_has_awaits([
        call("poker_bot.commands.registration"),
        call("poker_bot.commands.banking"),
        call("poker_bot.commands.loans"),
        call("poker_bot.commands.transactions"),
        call("poker_bot.commands.admin"),
    ])

    assert bot.load_extension.await_count == 5


@pytest.mark.asyncio
async def test_setup_hook_syncs_commands(bot, monkeypatch):
    monkeypatch.setattr(
        "poker_bot.bot.build_services",
        MagicMock(return_value=MagicMock())
    )

    bot.load_extension = AsyncMock()
    bot.tree.sync = AsyncMock()

    await bot.setup_hook()

    bot.tree.sync.assert_awaited_once()


@pytest.mark.asyncio
async def test_close_closes_database(bot):
    await bot.close()

    bot.database.close.assert_awaited_once()


@pytest.mark.asyncio
async def test_close_closes_database_if_discord_shutdown_fails(
    bot,
    monkeypatch
):
    async def failing_close(self):
        raise RuntimeError("Discord shutdown failed")

    monkeypatch.setattr(commands.Bot, "close", failing_close)

    with pytest.raises(RuntimeError, match="Discord shutdown failed"):
        await bot.close()

    bot.database.close.assert_awaited_once()


@pytest.mark.asyncio
async def test_setup_hook_loads_real_cogs_and_registers_commands():
    bot = PokerBot(database=":memory:")
    bot.tree.sync = AsyncMock()

    expected_cogs = {
        "RegistrationCog",
        "BankingCog",
        "LoanCog",
        "TransactionsCog",
        "AdminCog",
    }

    expected_commands = {
        "register",
        "balance",
        "transfer",
        "loan",
        "repay",
        "debt",
        "history",
        "grant",
        "remove",
        "server-summary",
        "server-history",
    }

    try:
        await bot.setup_hook()

        # Verify all five Cogs were actually loaded.
        loaded_cogs = {
            cog.qualified_name for cog in bot.cogs.values()
        }
        assert loaded_cogs == expected_cogs

        # Verify all eleven slash commands were registered.
        registered_commands = {
            command.name for command in bot.tree.get_commands()
        }

        assert len(registered_commands) == 11
        assert registered_commands == expected_commands

        # Verify synchronization was requested.
        bot.tree.sync.assert_awaited_once()

    finally:
        await bot.close()
