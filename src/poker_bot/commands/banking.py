import discord
from discord import app_commands
from discord.ext import commands
from poker_bot.bot import PokerBot

class BankingCog(commands.Cog):

    def __init__(self, bot: PokerBot):
        self.bot = bot

    @app_commands.command(name="balance", description="Check user balance")
    async def balance(self, interaction: discord.Interaction):
        if interaction.guild_id is None:
            await interaction.response.send_message(
                "You must run this command inside a server",
                ephemeral=True
            )
            return

        try:
            balance = await self.bot.services.banking_service.get_balance(interaction.guild_id, interaction.user.id)
            await interaction.response.send_message(
                f"Your current balance is {balance:,} chips",
                ephemeral=True
            )
        except ValueError as error:
            await interaction.response.send_message(str(error), ephemeral=True)