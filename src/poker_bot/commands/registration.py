import discord
from discord import app_commands
from discord.ext import commands
from poker_bot.bot import PokerBot

class RegistrationCog(commands.Cog):

    def __init__(self, bot: PokerBot):
        self.bot = bot

    @app_commands.command(name="register", description="Register for the poker economy")
    async def register(self, interaction: discord.Interaction):

        if interaction.guild_id is None:
            await interaction.response.send_message(
                "You must run this command inside a server",
                ephemeral=True
            )
            return

        try:
            player = await self.bot.services.registration_service.register_player(interaction.guild_id, interaction.user.id)
            await interaction.response.send_message(
                f"You are registered! Your starting balance is {player['balance']:,} chips",
                ephemeral=True
            )
        except ValueError as error:
            await interaction.response.send_message(str(error), ephemeral=True)
    
async def setup(bot: PokerBot):
    await bot.add_cog(RegistrationCog(bot))