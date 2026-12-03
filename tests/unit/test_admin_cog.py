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
    bot.services.transaction_service.get_server_history = AsyncMock()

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

# SERVER HISTORY TESTS

@pytest.mark.asyncio
async def test_server_history_success(setup_cog):
    cog, bot, interaction, recipient = setup_cog

    interaction.guild = MagicMock()
    interaction.guild.name = "Poker Friends"

    history = MagicMock()
    history.page = 1
    history.page_size = 10
    history.transactions = [
        {
            "transaction_id": 1,
            "transaction_type": "player_transfer",
            "amount": 500,
            "from_user_id": 456,
            "to_user_id": 789,
            "actor_user_id": None,
            "reason": "Payment",
            "created_at": "2026-12-03T12:00:00+00:00",
        }
    ]

    bot.services.transaction_service.get_server_history = AsyncMock(
        return_value=history
    )

    await AdminCog.server_history.callback(cog, interaction)

    bot.services.transaction_service.get_server_history.assert_awaited_once_with(
        123,
        page=1,
        page_size=10,
        transaction_type=None,
    )

    interaction.response.send_message.assert_awaited_once()

    kwargs = interaction.response.send_message.await_args.kwargs
    embed = kwargs["embed"]

    assert isinstance(embed, discord.Embed)
    assert embed.title == "Poker Friends Transaction History"
    assert embed.footer.text == "Page 1 | 10 transactions per page"

    field = embed.fields[0]
    assert field.name == "Player Transfer"
    assert "Amount: 500" in field.value
    assert "Sender: <@456>" in field.value
    assert "Recipient: <@789>" in field.value
    assert "Actor: N/A" in field.value
    assert "Reason: Payment" in field.value

    assert kwargs["ephemeral"] is True


@pytest.mark.asyncio
async def test_server_history_empty_page(setup_cog):
    cog, bot, interaction, recipient = setup_cog

    history = MagicMock()
    history.transactions = []

    bot.services.transaction_service.get_server_history = AsyncMock(
        return_value=history
    )

    await AdminCog.server_history.callback(cog, interaction)

    bot.services.transaction_service.get_server_history.assert_awaited_once_with(
        123,
        page=1,
        page_size=10,
        transaction_type=None,
    )

    interaction.response.send_message.assert_awaited_once_with(
        "There are no transactions on page 1",
        ephemeral=True,
    )


@pytest.mark.asyncio
async def test_server_history_outside_server(setup_cog):
    cog, bot, interaction, recipient = setup_cog
    interaction.guild_id = None

    await AdminCog.server_history.callback(cog, interaction)

    interaction.response.send_message.assert_awaited_once_with(
        "You must run this command inside a server",
        ephemeral=True,
    )

    bot.services.transaction_service.get_server_history.assert_not_awaited()


@pytest.mark.asyncio
async def test_server_history_non_admin(setup_cog):
    cog, bot, interaction, recipient = setup_cog
    interaction.permissions.administrator = False

    await AdminCog.server_history.callback(cog, interaction)

    interaction.response.send_message.assert_awaited_once_with(
        "You must be an administrator to run this command",
        ephemeral=True,
    )

    bot.services.transaction_service.get_server_history.assert_not_awaited()


@pytest.mark.asyncio
async def test_server_history_service_error(setup_cog):
    cog, bot, interaction, recipient = setup_cog

    bot.services.transaction_service.get_server_history = AsyncMock(
        side_effect=ValueError("Server is not registered")
    )

    await AdminCog.server_history.callback(cog, interaction)

    interaction.response.send_message.assert_awaited_once_with(
        "Server is not registered",
        ephemeral=True,
    )


@pytest.mark.asyncio
async def test_server_history_later_page(setup_cog):
    cog, bot, interaction, recipient = setup_cog

    interaction.guild = MagicMock()
    interaction.guild.name = "Poker Friends"

    history = MagicMock()
    history.page = 3
    history.page_size = 10
    history.transactions = [
        {
            "transaction_id": 2,
            "transaction_type": "admin_grant",
            "amount": 1000,
            "from_user_id": None,
            "to_user_id": 789,
            "actor_user_id": 456,
            "reason": None,
            "created_at": "2026-12-03T12:00:00+00:00",
        }
    ]

    bot.services.transaction_service.get_server_history = AsyncMock(
        return_value=history
    )

    await AdminCog.server_history.callback(cog, interaction, page=3)

    bot.services.transaction_service.get_server_history.assert_awaited_once_with(
        123,
        page=3,
        page_size=10,
        transaction_type=None,
    )

    kwargs = interaction.response.send_message.await_args.kwargs
    embed = kwargs["embed"]

    assert embed.footer.text == "Page 3 | 10 transactions per page"
    assert "Sender: N/A" in embed.fields[0].value
    assert "Recipient: <@789>" in embed.fields[0].value
    assert "Actor: <@456>" in embed.fields[0].value
    assert "Reason: No reason provided" in embed.fields[0].value
    assert kwargs["ephemeral"] is True
