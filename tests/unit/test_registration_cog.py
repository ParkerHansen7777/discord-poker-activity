from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from poker_bot.commands.registration import RegistrationCog


@pytest.fixture
def bot():
    bot = MagicMock()
    bot.services.registration_service.register_player = AsyncMock()
    return bot


@pytest.fixture
def cog(bot):
    return RegistrationCog(bot)


@pytest.fixture
def interaction():
    interaction = MagicMock(spec=discord.Interaction)
    interaction.guild_id = 12345
    interaction.user.id = 67890
    interaction.response.send_message = AsyncMock()
    return interaction


@pytest.mark.asyncio
async def test_register_success(cog, bot, interaction):
    bot.services.registration_service.register_player.return_value = {
        "guild_id": 12345,
        "user_id": 67890,
        "balance": 1000,
    }

    await cog.register.callback(cog, interaction)

    bot.services.registration_service.register_player.assert_awaited_once_with(
        12345, 67890
    )
    interaction.response.send_message.assert_awaited_once_with(
        "You are registered! Your starting balance is 1,000 chips",
        ephemeral=True,
    )


@pytest.mark.asyncio
async def test_register_duplicate_player(cog, bot, interaction):
    bot.services.registration_service.register_player.side_effect = ValueError(
        "Player already registered"
    )

    await cog.register.callback(cog, interaction)

    interaction.response.send_message.assert_awaited_once_with(
        "Player already registered",
        ephemeral=True,
    )


@pytest.mark.asyncio
async def test_register_outside_server(cog, bot, interaction):
    interaction.guild_id = None

    await cog.register.callback(cog, interaction)

    interaction.response.send_message.assert_awaited_once_with(
        "You must run this command inside a server",
        ephemeral=True,
    )

    bot.services.registration_service.register_player.assert_not_awaited()