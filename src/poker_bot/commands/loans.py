import discord
from discord import app_commands
from discord.ext import commands
from poker_bot.bot import PokerBot

class LoanCog(commands.Cog):

    def __init__(self, bot: PokerBot):
        self.bot = bot

    @app_commands.command(name="loan", description="Request a loan to borrow chips from the bank")
    @app_commands.describe(amount="The number of chips you want to borrow")
    async def loan(self, interaction: discord.Interaction, amount: app_commands.Range[int, 1]):

        if interaction.guild_id is None:
            await interaction.response.send_message(
                "You must run this command inside a server",
                ephemeral=True
            )
            return

        try:
            await self.bot.services.loan_service.create_loan(interaction.guild_id, interaction.user.id, amount)
            await interaction.response.send_message(
                f"Your loan of {amount:,} chips has been deposited into your balance",
                ephemeral=True
            )
        except ValueError as error:
            await interaction.response.send_message(str(error), ephemeral=True)
        