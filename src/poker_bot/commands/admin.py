import discord
from discord import app_commands
from discord.ext import commands
from poker_bot.bot import PokerBot

class AdminCog(commands.Cog):

    def __init__(self, bot: PokerBot):
        self.bot = bot

    @staticmethod
    async def _validate_permission(interaction: discord.Interaction):
        if interaction.guild_id is None:
            await interaction.response.send_message(
                "You must run this command inside a server",
                ephemeral=True
            )
            return False

        if not interaction.permissions.administrator:
            await interaction.response.send_message(
                "You must be an administrator to run this command",
                ephemeral=True
            )
            return False
        return True
    
    @app_commands.command(name="grant", description="Give chips to registered player")
    @app_commands.describe(recipient="The recipient of chips grant", amount="The amount of chips granted", reason="The reason for chip grant")
    async def grant(self, interaction: discord.Interaction, recipient: discord.Member, amount: app_commands.Range[int, 1], reason: str):
        if not await self._validate_permission(interaction):
            return

        try:
            await self.bot.services.admin_service.grant_chips(
                interaction.guild_id,
                recipient.id,
                amount,
                interaction.user.id,
                reason
                )
            await interaction.response.send_message(
                f"{amount:,} chips granted to {recipient.mention}\nReason: {reason}",
            )

        except ValueError as error:
            await interaction.response.send_message(str(error), ephemeral=True)

    @app_commands.command(name="remove", description="Remove chips from registered player")
    @app_commands.describe(recipient="The recipient of chips removal", amount="The amount of chips removed", reason="The reason for chip removal")
    async def remove(self, interaction: discord.Interaction, recipient: discord.Member, amount: app_commands.Range[int, 1], reason: str):
        if not await self._validate_permission(interaction):
            return

        try:
            await self.bot.services.admin_service.remove_chips(
               interaction.guild_id,
                recipient.id,
                amount,
                interaction.user.id,
                reason 
            )
            await interaction.response.send_message(
                f"{amount:,} chips removed from {recipient.mention}\nReason: {reason}",
            )

        except ValueError as error:
            await interaction.response.send_message(str(error), ephemeral=True)

    @app_commands.command(name="server-summary", description="View server summary")
    async def server_summary(self, interaction: discord.Interaction):
        if not await self._validate_permission(interaction):
            return

        try:
            summary = await self.bot.services.admin_service.get_server_summary(interaction.guild_id)
            message = discord.Embed(title="Server Summary")
            message.add_field(
                name=f"{interaction.guild.name} Economy",
                value=(
                    f"Player count: {summary.player_count:,}\n"
                    f"Total chips: {summary.total_chips:,}\n"
                    f"Total debt: {summary.total_debt:,}\n"
                    f"Net worth: {summary.net_worth:,}"
                ),
                inline=False
            )
            
            await interaction.response.send_message(
                embed=message
            )
        except ValueError as error:
            await interaction.response.send_message(str(error), ephemeral=True)

    @app_commands.command(name="server-history", description="View server transaction history")
    async def server_history(self, interaction: discord.Interaction, page: app_commands.Range[int, 1, 50] = 1):
        if not await self._validate_permission(interaction):
            return

        try:
            history = await self.bot.services.transaction_service.get_server_history(
                interaction.guild_id,
                page=page,
                page_size=10,
                transaction_type=None
            )

            if not history.transactions:
                await interaction.response.send_message(
                    f"There are no transactions on page {page}",
                    ephemeral=True
                )
                return

            transactions = discord.Embed(title=f"{interaction.guild.name} Transaction History")
            transactions.set_footer(text= f"Page {history.page} | {history.page_size} transactions per page")

            for transaction in history.transactions:
                sender_id = transaction["from_user_id"]
                recipient_id = transaction["to_user_id"]
                actor_id = transaction["actor_user_id"]
                
                amount = transaction["amount"]
                sender = f"<@{sender_id}>" if sender_id is not None else "N/A"
                recipient = f"<@{recipient_id}>" if recipient_id is not None else "N/A"
                actor = f"<@{actor_id}>" if actor_id is not None else "N/A"
                reason = transaction["reason"] or "No reason provided"
                date = transaction["created_at"]

                transactions.add_field(
                    name=transaction["transaction_type"].replace("_", " ").title(),
                    value=(
                        f"Amount: {amount:,}\n"
                        f"Sender: {sender}\n"
                        f"Recipient: {recipient}\n"
                        f"Actor: {actor}\n"
                        f"Reason: {reason}\n"
                        f"Date: {date}\n"
                        ),
                    inline=False
                )

            await interaction.response.send_message(
                embed=transactions,
                ephemeral=True
            )

        except ValueError as error:
            await interaction.response.send_message(str(error), ephemeral=True)

async def setup(bot: PokerBot):
        await bot.add_cog(AdminCog(bot))