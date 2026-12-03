from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from poker_bot.commands.banking import BankingCog


@pytest.fixture
def bot():
    bot = MagicMock()
    bot.services.banking_service.get_balance = AsyncMock()
    bot.services.banking_service.transfer = AsyncMock()
    return bot


@pytest.fixture
def cog(bot):
    return BankingCog(bot)


@pytest.fixture
def interaction():
    interaction = MagicMock(spec=discord.Interaction)
    interaction.guild_id = 12345
    interaction.user.id = 67890
    interaction.response.send_message = AsyncMock()
    return interaction


@pytest.mark.asyncio
async def test_balance_success(cog, bot, interaction):
    bot.services.banking_service.get_balance.return_value = 1000

    await cog.balance.callback(cog, interaction)

    bot.services.banking_service.get_balance.assert_awaited_once_with(
        12345, 67890
    )
    interaction.response.send_message.assert_awaited_once_with(
        "Your current balance is 1,000 chips",
        ephemeral=True,
    )


@pytest.mark.asyncio
async def test_balance_player_not_registered(cog, bot, interaction):
    bot.services.banking_service.get_balance.side_effect = ValueError(
        "Player is not registered"
    )

    await cog.balance.callback(cog, interaction)

    interaction.response.send_message.assert_awaited_once_with(
        "Player is not registered",
        ephemeral=True,
    )


@pytest.mark.asyncio
async def test_balance_outside_server(cog, bot, interaction):
    interaction.guild_id = None

    await cog.balance.callback(cog, interaction)

    interaction.response.send_message.assert_awaited_once_with(
        "You must run this command inside a server",
        ephemeral=True,
    )

    bot.services.banking_service.get_balance.assert_not_awaited()

@pytest.fixture
def recipient():
    member = MagicMock(spec=discord.Member)
    member.id = 22222
    return member


@pytest.mark.asyncio
async def test_transfer_success(cog, bot, interaction, recipient):
    await cog.transfer.callback(cog, interaction, recipient, 250)

    bot.services.banking_service.transfer.assert_awaited_once_with(
        12345,
        67890,
        22222,
        250,
    )

    interaction.response.send_message.assert_awaited_once_with(
        f"Your transfer of 250 chips to {recipient} was successful",
        ephemeral=True,
    )


@pytest.mark.asyncio
async def test_transfer_service_error(cog, bot, interaction, recipient):
    bot.services.banking_service.transfer.side_effect = ValueError(
        "Insufficient balance"
    )

    await cog.transfer.callback(cog, interaction, recipient, 250)

    interaction.response.send_message.assert_awaited_once_with(
        "Insufficient balance",
        ephemeral=True,
    )


@pytest.mark.asyncio
async def test_transfer_outside_server(cog, bot, interaction, recipient):
    interaction.guild_id = None

    await cog.transfer.callback(cog, interaction, recipient, 250)

    interaction.response.send_message.assert_awaited_once_with(
        "You must run this command inside a server",
        ephemeral=True,
    )

    bot.services.banking_service.transfer.assert_not_awaited()