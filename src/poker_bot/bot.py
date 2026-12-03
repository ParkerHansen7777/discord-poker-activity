import discord
from discord.ext import commands
from poker_bot.persistence.database import Database
from poker_bot.dependencies import ServiceContainer, build_services

class PokerBot(commands.Bot):

    def __init__(self, database: str = "data/poker.db"):

        intents = discord.Intents.default()
        intents.members = True
        super().__init__(command_prefix="$", intents=intents)

        self.database = Database(database)
        self.services: ServiceContainer | None = None

    async def setup_hook(self):
        await super().setup_hook()
        
        await self.database.initialize()
        self.services = build_services(self.database)
        
        await self.load_extension("poker_bot.commands.registration")
        await self.load_extension("poker_bot.commands.banking")
        await self.load_extension("poker_bot.commands.loans")
        await self.load_extension("poker_bot.commands.transactions")
        await self.load_extension("poker_bot.commands.admin")

        await self.tree.sync()

    async def close(self):
        try:
            await super().close()

        finally:
            await self.database.close()