from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from poker_bot.commands.loans import LoanCog


@pytest.fixture
def bot():
    bot = MagicMock()
    bot.services.loan_service.create_loan = AsyncMock()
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