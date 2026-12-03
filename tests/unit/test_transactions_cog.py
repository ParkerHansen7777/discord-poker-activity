
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from poker_bot.commands.transactions import TransactionsCog
from poker_bot.application.services.transaction_service import TransactionHistoryPage


@pytest.fixture
def setup_cog():
    bot = MagicMock()
    bot.services.transaction_service.get_player_history = AsyncMock()

    cog = TransactionsCog(bot)

    interaction = MagicMock()
    interaction.guild_id = 123
    interaction.user.id = 456
    interaction.response.send_message = AsyncMock()

    return cog, bot, interaction


def make_transaction(
    transaction_type="starting_allowance",
    amount=1000,
    from_user_id=None,
    to_user_id=456,
    reason="Test transaction",
    created_at="2026-12-03T12:00:00+00:00",
):
    return {
        "transaction_id": 1,
        "guild_id": 123,
        "from_user_id": from_user_id,
        "to_user_id": to_user_id,
        "actor_user_id": None,
        "transaction_type": transaction_type,
        "amount": amount,
        "reason": reason,
        "created_at": created_at,
        "reference_id": None,
    }


@pytest.mark.asyncio
async def test_history_success(setup_cog):
    cog, bot, interaction = setup_cog

    transactions = [
        make_transaction(),
        make_transaction(
            transaction_type="transfer",
            amount=250,
            from_user_id=789,
            to_user_id=456,
        ),
    ]

    bot.services.transaction_service.get_player_history.return_value = (
        TransactionHistoryPage(
            transactions=transactions,
            page=1,
            page_size=10,
            has_next=False,
        )
    )

    await TransactionsCog.history.callback(cog, interaction, page=1)

    bot.services.transaction_service.get_player_history.assert_awaited_once_with(
        123,
        456,
        page=1,
        page_size=10,
        transaction_type=None,
    )

    interaction.response.send_message.assert_awaited_once()

    kwargs = interaction.response.send_message.await_args.kwargs
    embed = kwargs["embed"]

    assert isinstance(embed, discord.Embed)
    assert embed.title == "Your Transaction History"
    assert "Page 1" in embed.footer.text
    assert len(embed.fields) == 2
    assert kwargs["ephemeral"] is True


@pytest.mark.asyncio
async def test_history_formats_incoming_amount(setup_cog):
    cog, bot, interaction = setup_cog

    transaction = make_transaction(amount=1500, to_user_id=456)

    bot.services.transaction_service.get_player_history.return_value = (
        TransactionHistoryPage(
            transactions=[transaction],
            page=1,
            page_size=10,
            has_next=False,
        )
    )

    await TransactionsCog.history.callback(cog, interaction, page=1)

    embed = interaction.response.send_message.await_args.kwargs["embed"]

    assert "+1,500" in embed.fields[0].value


@pytest.mark.asyncio
async def test_history_formats_outgoing_amount(setup_cog):
    cog, bot, interaction = setup_cog

    transaction = make_transaction(
        transaction_type="transfer",
        amount=250,
        from_user_id=456,
        to_user_id=789,
    )

    bot.services.transaction_service.get_player_history.return_value = (
        TransactionHistoryPage(
            transactions=[transaction],
            page=1,
            page_size=10,
            has_next=False,
        )
    )

    await TransactionsCog.history.callback(cog, interaction, page=1)

    embed = interaction.response.send_message.await_args.kwargs["embed"]

    assert "-250" in embed.fields[0].value


@pytest.mark.asyncio
async def test_history_formats_empty_reason(setup_cog):
    cog, bot, interaction = setup_cog

    transaction = make_transaction(reason="")

    bot.services.transaction_service.get_player_history.return_value = (
        TransactionHistoryPage(
            transactions=[transaction],
            page=1,
            page_size=10,
            has_next=False,
        )
    )

    await TransactionsCog.history.callback(cog, interaction, page=1)

    embed = interaction.response.send_message.await_args.kwargs["embed"]

    assert "No reason provided" in embed.fields[0].value


@pytest.mark.asyncio
async def test_history_empty_results(setup_cog):
    cog, bot, interaction = setup_cog

    bot.services.transaction_service.get_player_history.return_value = (
        TransactionHistoryPage(
            transactions=[],
            page=1,
            page_size=10,
            has_next=False,
        )
    )

    await TransactionsCog.history.callback(cog, interaction, page=1)

    interaction.response.send_message.assert_awaited_once_with(
        "There are no transactions on page 1",
        ephemeral=True,
    )


@pytest.mark.asyncio
async def test_history_outside_server(setup_cog):
    cog, bot, interaction = setup_cog

    interaction.guild_id = None

    await TransactionsCog.history.callback(cog, interaction, page=1)

    interaction.response.send_message.assert_awaited_once_with(
        "You must run this command inside a server",
        ephemeral=True,
    )

    bot.services.transaction_service.get_player_history.assert_not_awaited()


@pytest.mark.asyncio
async def test_history_service_error(setup_cog):
    cog, bot, interaction = setup_cog

    bot.services.transaction_service.get_player_history.side_effect = (
        ValueError("Player is not registered")
    )

    await TransactionsCog.history.callback(cog, interaction, page=1)

    interaction.response.send_message.assert_awaited_once_with(
        "Player is not registered",
        ephemeral=True,
    )


@pytest.mark.asyncio
async def test_history_next_page(setup_cog):
    cog, bot, interaction = setup_cog

    bot.services.transaction_service.get_player_history.return_value = (
        TransactionHistoryPage(
            transactions=[make_transaction()],
            page=2,
            page_size=10,
            has_next=True,
        )
    )

    await TransactionsCog.history.callback(cog, interaction, page=2)

    bot.services.transaction_service.get_player_history.assert_awaited_once_with(
        123,
        456,
        page=2,
        page_size=10,
        transaction_type=None,
    )

    # Even when another page exists, the command sends only one response.
    interaction.response.send_message.assert_awaited_once()

    embed = interaction.response.send_message.await_args.kwargs["embed"]
    assert "Page 2" in embed.footer.text
