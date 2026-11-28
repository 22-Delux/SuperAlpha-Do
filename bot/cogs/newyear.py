"""cogs/newyear.py — New Year celebration helpers."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone

import discord
from discord import app_commands
from discord.ext import commands

IST = timezone(timedelta(hours=5, minutes=30))


def _next_new_year(now: datetime | None = None) -> datetime:
    now = now or datetime.now(IST)
    year = now.year
    target = datetime(year + 1, 1, 1, 0, 0, 0, tzinfo=IST)
    if now >= target:
        target = datetime(year + 2, 1, 1, 0, 0, 0, tzinfo=IST)
    return target


class NewYear(commands.Cog, name="newyear"):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._task: asyncio.Task | None = None
        self._last_channel: dict[int, int] = {}

    async def cog_load(self) -> None:
        self._task = asyncio.create_task(self._midnight_loop())

    async def cog_unload(self) -> None:
        if self._task and not self._task.done():
            self._task.cancel()

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot or not message.guild:
            return
        self._last_channel[message.guild.id] = message.channel.id

    async def _midnight_loop(self) -> None:
        while True:
            now = datetime.now(IST)
            target = _next_new_year(now)
            await asyncio.sleep((target - now).total_seconds())
            await self._announce(target.year)
            # avoid re-firing in the same minute
            await asyncio.sleep(60)

    async def _announce(self, year: int) -> None:
        embed = discord.Embed(
            color=0xFFD700,
            title=f"🎆 Happy New Year {year}! 🎆",
            description="Wishing everyone a fantastic year ahead! 🥂✨",
        )
        for guild in self.bot.guilds:
            channel = None
            for c in guild.text_channels:
                if c.name.lower() == "general":
                    channel = c
                    break
            if channel is None:
                last_id = self._last_channel.get(guild.id)
                if last_id is not None:
                    channel = guild.get_channel(last_id)
            if channel is None and guild.text_channels:
                channel = guild.text_channels[0]
            if channel is not None:
                try:
                    await channel.send(embed=embed)
                except discord.HTTPException:
                    pass

    @commands.command(name="newyear", aliases=["ny", "countdown"])
    async def newyear(self, ctx: commands.Context) -> None:
        """Show the countdown to the next New Year. Usage: alpha newyear"""
        now = datetime.now(IST)
        target = _next_new_year(now)
        remaining = target - now
        days = remaining.days
        hours, rem = divmod(remaining.seconds, 3600)
        mins, secs = divmod(rem, 60)
        embed = discord.Embed(color=0xFFD700, title="🎆 New Year Countdown 🎆")
        embed.description = (
            f"**{days}d {hours}h {mins}m {secs}s** until **{target.year}**! 🎉"
        )
        embed.set_footer(text="Wishing you a Happy New Year in advance! 🥂")
        await ctx.send(embed=embed)

    @commands.command(name="fireworks")
    async def fireworks(self, ctx: commands.Context) -> None:
        """Send a burst of fireworks. Usage: alpha fireworks"""
        await ctx.send("🎆✨🎇✨🎆✨🎇✨🎆✨🎇✨🎆")
        await ctx.send("https://tenor.com/view/firework-car-firework-car-celebration-explosion-gif-11021849298352325525")

    @app_commands.command(name="newyear", description="Show the countdown to the next New Year")
    async def slash_newyear(self, interaction: discord.Interaction) -> None:
        now = datetime.now(IST)
        target = _next_new_year(now)
        remaining = target - now
        days = remaining.days
        hours, rem = divmod(remaining.seconds, 3600)
        mins, secs = divmod(rem, 60)
        embed = discord.Embed(color=0xFFD700, title="🎆 New Year Countdown 🎆")
        embed.description = f"**{days}d {hours}h {mins}m {secs}s** until **{target.year}**! 🎉"
        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(NewYear(bot))
