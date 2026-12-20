"""
special cog made for peikaw
"""

import discord
from discord.ext import commands


PEIKAW_ID = 1491656315423035472

FAHNITPA_ID = 1273920706584776764
YOR_FORGER_ID = 1397939035934031972


class Peikaw(commands.Cog, name="peikaw"):
    """Exclusive fun commands for Peikaw."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def cog_check(self, ctx: commands.Context) -> bool:
        """Only allow Peikaw to use commands in this cog."""
        return ctx.author.id == PEIKAW_ID

    @commands.command(name="fahnitpa")
    async def fahnitpa(self, ctx: commands.Context):
        """Send a special message to Fahnitpa."""
        await ctx.send(
            f"Hello <@{FAHNITPA_ID}> sir, "
            "people have wished you to fuck yourself."
        )

    @commands.command(name="spawn")
    async def spawn(self, ctx: commands.Context, *, character: str):
        """Spawn a character. Usage: !spawn Yor Forger"""

        if character.lower() == "yor forger":
            await ctx.send(
                f"**Yor Forger has spawned!**\n"
                f"Welcome to the battlefield, <@{YOR_FORGER_ID}>!"
            )
        else:
            await ctx.send(
                f"**{character}** is not available to spawn."
            )


async def setup(bot: commands.Bot):
    await bot.add_cog(Peikaw(bot))
