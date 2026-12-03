import discord
from discord import app_commands
from discord.ext import commands
from poker_bot.bot import PokerBot

class TransactionsCog(commands.Cog):

    def __init__(self, bot: PokerBot):
        self.bot = bot

    @app_commands.command(name="history", description="View your transaction history")
    async def history(self, interaction: discord.Interaction, page: app_commands.Range[int, 1, 50] = 1):
        if interaction.guild_id is None:
            await interaction.response.send_message(
                "You must run this command inside a server",
                ephemeral=True
            )
            return

        try:
            history = await self.bot.services.transaction_service.get_player_history(
                interaction.guild_id,
                interaction.user.id,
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

            transactions = discord.Embed(title="Your Transaction History")
            transactions.set_footer(text= f"Page {history.page} | {history.page_size} transactions per page")

            for transaction in history.transactions:
                amount = transaction["amount"]
                date = transaction["created_at"]
                reason = transaction["reason"] or "No reason provided"

                if transaction["to_user_id"] == interaction.user.id:
                    sign = '+'
                elif transaction["from_user_id"] == interaction.user.id:
                    sign = '-'
                else:
                    sign = ""
                
                transactions.add_field(
                    name=transaction["transaction_type"].replace("_", " ").title(),
                    value=f"Amount: {sign}{amount:,}\nDate: {date}\nReason: {reason}",
                    inline=False
                )

            
            await interaction.response.send_message(
                embed=transactions,
                ephemeral=True
            )

        except ValueError as error:
            await interaction.response.send_message(str(error), ephemeral=True)

async def setup(bot: PokerBot):
    await bot.add_cog(TransactionsCog(bot))