from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from poker_bot.commands.admin import AdminCog


@pytest.fixture
def setup_cog():
    bot = MagicMock()
    bot.services.admin_service.grant_chips = AsyncMock()
    bot.services.admin_service.remove_chips = AsyncMock()
    bot.services.admin_service.get_server_summary = AsyncMock()

    cog = AdminCog(bot)

    interaction = MagicMock()
    interaction.guild_id = 123
    interaction.user.id = 456
    interaction.permissions.administrator = True
    interaction.response.send_message = AsyncMock()

    recipient = MagicMock()
    recipient.id = 789
    recipient.mention = "<@789>"

    return cog, bot, interaction, recipient


# GRANT TESTS

@pytest.mark.asyncio
async def test_grant_success(setup_cog):
    cog, bot, interaction, recipient = setup_cog

    await AdminCog.grant.callback(
        cog, interaction, recipient, 1000, "Compensation"
    )

    bot.services.admin_service.grant_chips.assert_awaited_once_with(
        123, 789, 1000, 456, "Compensation"
    )

    interaction.response.send_message.assert_awaited_once_with(
        "1,000 chips granted to <@789>\nReason: Compensation",
    )


@pytest.mark.asyncio
async def test_grant_outside_server(setup_cog):
    cog, bot, interaction, recipient = setup_cog
    interaction.guild_id = None

    await AdminCog.grant.callback(
        cog, interaction, recipient, 1000, "Compensation"
    )

    interaction.response.send_message.assert_awaited_once_with(
        "You must run this command inside a server",
        ephemeral=True,
    )

    bot.services.admin_service.grant_chips.assert_not_awaited()


@pytest.mark.asyncio
async def test_grant_non_admin(setup_cog):
    cog, bot, interaction, recipient = setup_cog
    interaction.permissions.administrator = False

    await AdminCog.grant.callback(
        cog, interaction, recipient, 1000, "Compensation"
    )

    interaction.response.send_message.assert_awaited_once_with(
        "You must be an administrator to run this command",
        ephemeral=True,
    )

    bot.services.admin_service.grant_chips.assert_not_awaited()


@pytest.mark.asyncio
async def test_grant_service_error(setup_cog):
    cog, bot, interaction, recipient = setup_cog

    bot.services.admin_service.grant_chips.side_effect = ValueError(
        "Player is not registered"
    )

    await AdminCog.grant.callback(
        cog, interaction, recipient, 1000, "Compensation"
    )

    interaction.response.send_message.assert_awaited_once_with(
        "Player is not registered",
        ephemeral=True,
    )


# REMOVE TESTS

@pytest.mark.asyncio
async def test_remove_success(setup_cog):
    cog, bot, interaction, recipient = setup_cog

    await AdminCog.remove.callback(
        cog, interaction, recipient, 500, "Incorrect chip allocation"
    )

    bot.services.admin_service.remove_chips.assert_awaited_once_with(
        123, 789, 500, 456, "Incorrect chip allocation"
    )

    interaction.response.send_message.assert_awaited_once_with(
        "500 chips removed from <@789>\nReason: Incorrect chip allocation",
    )


@pytest.mark.asyncio
async def test_remove_outside_server(setup_cog):
    cog, bot, interaction, recipient = setup_cog
    interaction.guild_id = None

    await AdminCog.remove.callback(
        cog, interaction, recipient, 500, "Incorrect chip allocation"
    )

    interaction.response.send_message.assert_awaited_once_with(
        "You must run this command inside a server",
        ephemeral=True,
    )

    bot.services.admin_service.remove_chips.assert_not_awaited()


@pytest.mark.asyncio
async def test_remove_non_admin(setup_cog):
    cog, bot, interaction, recipient = setup_cog
    interaction.permissions.administrator = False

    await AdminCog.remove.callback(
        cog, interaction, recipient, 500, "Incorrect chip allocation"
    )

    interaction.response.send_message.assert_awaited_once_with(
        "You must be an administrator to run this command",
        ephemeral=True,
    )

    bot.services.admin_service.remove_chips.assert_not_awaited()


@pytest.mark.asyncio
async def test_remove_service_error(setup_cog):
    cog, bot, interaction, recipient = setup_cog

    bot.services.admin_service.remove_chips.side_effect = ValueError(
        "Insufficient balance"
    )

    await AdminCog.remove.callback(
        cog, interaction, recipient, 500, "Incorrect chip allocation"
    )

    interaction.response.send_message.assert_awaited_once_with(
        "Insufficient balance",
        ephemeral=True,
    )

# SERVER SUMMARY TESTS

@pytest.mark.asyncio
async def test_server_summary_success(setup_cog):
    cog, bot, interaction, recipient = setup_cog

    interaction.guild = MagicMock()
    interaction.guild.name = "Poker Friends"

    summary = MagicMock()
    summary.player_count = 24
    summary.total_chips = 24000
    summary.total_debt = 3500
    summary.net_worth = 20500

    bot.services.admin_service.get_server_summary = AsyncMock(
        return_value=summary
    )

    await AdminCog.server_summary.callback(cog, interaction)

    bot.services.admin_service.get_server_summary.assert_awaited_once_with(123)

    interaction.response.send_message.assert_awaited_once()

    kwargs = interaction.response.send_message.await_args.kwargs
    embed = kwargs["embed"]

    assert isinstance(embed, discord.Embed)
    assert embed.title == "Server Summary"
    assert embed.fields[0].name == "Poker Friends Economy"
    assert "24" in embed.fields[0].value
    assert "24,000" in embed.fields[0].value
    assert "3,500" in embed.fields[0].value
    assert "20,500" in embed.fields[0].value
    assert kwargs.get("ephemeral", False) is False


@pytest.mark.asyncio
async def test_server_summary_outside_server(setup_cog):
    cog, bot, interaction, recipient = setup_cog

    interaction.guild_id = None

    await AdminCog.server_summary.callback(cog, interaction)

    interaction.response.send_message.assert_awaited_once_with(
        "You must run this command inside a server",
        ephemeral=True,
    )

    bot.services.admin_service.get_server_summary.assert_not_awaited()


@pytest.mark.asyncio
async def test_server_summary_non_admin(setup_cog):
    cog, bot, interaction, recipient = setup_cog

    interaction.permissions.administrator = False

    await AdminCog.server_summary.callback(cog, interaction)

    interaction.response.send_message.assert_awaited_once_with(
        "You must be an administrator to run this command",
        ephemeral=True,
    )

    bot.services.admin_service.get_server_summary.assert_not_awaited()


@pytest.mark.asyncio
async def test_server_summary_service_error(setup_cog):
    cog, bot, interaction, recipient = setup_cog

    bot.services.admin_service.get_server_summary = AsyncMock(
        side_effect=ValueError("Server is not registered")
    )

    await AdminCog.server_summary.callback(cog, interaction)

    interaction.response.send_message.assert_awaited_once_with(
        "Server is not registered",
        ephemeral=True,
    )
