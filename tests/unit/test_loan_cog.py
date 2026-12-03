from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from poker_bot.commands.loans import LoanCog


@pytest.fixture
def bot():
    bot = MagicMock()
    bot.services.loan_service.create_loan = AsyncMock()
    bot.services.loan_service.repay_loan = AsyncMock()
    bot.services.loan_service.get_total_debt = AsyncMock()
    return bot


@pytest.fixture
def cog(bot):
    return LoanCog(bot)


@pytest.fixture
def interaction():
    interaction = MagicMock(spec=discord.Interaction)
    interaction.guild_id = 12345
    interaction.user.id = 67890
    interaction.response.send_message = AsyncMock()
    return interaction


@pytest.mark.asyncio
async def test_loan_success(cog, bot, interaction):
    await cog.loan.callback(cog, interaction, 1000)

    bot.services.loan_service.create_loan.assert_awaited_once_with(
        12345,
        67890,
        1000,
    )

    interaction.response.send_message.assert_awaited_once_with(
        "Your loan of 1,000 chips has been deposited into your balance",
        ephemeral=True,
    )


@pytest.mark.asyncio
async def test_loan_service_error(cog, bot, interaction):
    bot.services.loan_service.create_loan.side_effect = ValueError(
        "Maximum loan balance exceeded"
    )

    await cog.loan.callback(cog, interaction, 1000)

    interaction.response.send_message.assert_awaited_once_with(
        "Maximum loan balance exceeded",
        ephemeral=True,
    )


@pytest.mark.asyncio
async def test_loan_outside_server(cog, bot, interaction):
    interaction.guild_id = None

    await cog.loan.callback(cog, interaction, 1000)

    interaction.response.send_message.assert_awaited_once_with(
        "You must run this command inside a server",
        ephemeral=True,
    )

    bot.services.loan_service.create_loan.assert_not_awaited()

@pytest.mark.asyncio
async def test_repay_success(cog, bot, interaction):
    await cog.repay.callback(cog, interaction, 500)

    bot.services.loan_service.repay_loan.assert_awaited_once_with(
        12345,
        67890,
        500,
    )

    interaction.response.send_message.assert_awaited_once_with(
        "You have successfully repaid 500 chips towards your outstanding loans",
        ephemeral=True,
    )


@pytest.mark.asyncio
async def test_repay_service_error(cog, bot, interaction):
    bot.services.loan_service.repay_loan.side_effect = ValueError(
        "Insufficient balance"
    )

    await cog.repay.callback(cog, interaction, 500)

    interaction.response.send_message.assert_awaited_once_with(
        "Insufficient balance",
        ephemeral=True,
    )


@pytest.mark.asyncio
async def test_repay_outside_server(cog, bot, interaction):
    interaction.guild_id = None

    await cog.repay.callback(cog, interaction, 500)

    interaction.response.send_message.assert_awaited_once_with(
        "You must run this command inside a server",
        ephemeral=True,
    )

    bot.services.loan_service.repay_loan.assert_not_awaited()

@pytest.mark.asyncio
async def test_debt_success(cog, bot, interaction):
    bot.services.loan_service.get_total_debt.return_value = 2500

    await cog.debt.callback(cog, interaction)

    bot.services.loan_service.get_total_debt.assert_awaited_once_with(
        12345,
        67890,
    )

    interaction.response.send_message.assert_awaited_once_with(
        "Your total outstanding debt is 2,500 chips",
        ephemeral=True,
    )


@pytest.mark.asyncio
async def test_debt_zero_balance(cog, bot, interaction):
    bot.services.loan_service.get_total_debt.return_value = 0

    await cog.debt.callback(cog, interaction)

    interaction.response.send_message.assert_awaited_once_with(
        "You currently have no outstanding loans",
        ephemeral=True,
    )


@pytest.mark.asyncio
async def test_debt_service_error(cog, bot, interaction):
    bot.services.loan_service.get_total_debt.side_effect = ValueError(
        "Player is not registered"
    )

    await cog.debt.callback(cog, interaction)

    interaction.response.send_message.assert_awaited_once_with(
        "Player is not registered",
        ephemeral=True,
    )

@pytest.mark.asyncio
async def test_debt_outside_server(cog, bot, interaction):
    interaction.guild_id = None

    await cog.debt.callback(cog, interaction)

    interaction.response.send_message.assert_awaited_once_with(
        "You must run this command inside a server",
        ephemeral=True,
    )

    bot.services.loan_service.get_total_debt.assert_not_awaited()