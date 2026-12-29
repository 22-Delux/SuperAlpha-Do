"""
cogs/emojis.py — View and manage bot-copied custom emojis in your server.

Commands: copiedemojis, clearcopiedemojis
"""

from __future__ import annotations

import asyncio
import discord
from discord.ext import commands

from bot.cogs.checks import perms_or_developer


class Emojis(commands.Cog, name="emojis"):
    """View and manage bot-copied custom emojis in your server."""

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    def _make_embed(self, title: str, color: int, description: str = "") -> discord.Embed:
        embed = discord.Embed(color=color)
        embed.set_author(name=title, icon_url=None)
        if description:
            embed.description = description
        return embed

    @commands.command(name="copiedemojis", aliases=["listcopiedemojis", "copiemojis"])
    @perms_or_developer(manage_expressions=True)
    async def copiedemojis(self, ctx: commands.Context) -> None:
        """View emojis in this server copied/added by the bot. Usage: alpha copiedemojis"""
        guild = ctx.guild
        try:
            bot_emojis = []
            async for entry in guild.audit_logs(limit=50, action=discord.AuditLogAction.emoji_create):
                if entry.user and entry.user.id == self.bot.user.id and entry.target:
                    if entry.target in guild.emojis:
                        bot_emojis.append(entry.target)
        except (discord.Forbidden, discord.HTTPException):
            bot_emojis = []

        if not bot_emojis:
            bot_emojis = [e for e in guild.emojis if e.name.startswith("emoji_") or "bot" in (e.name or "").lower()]

        if not bot_emojis:
            embed = self._make_embed(
                "📋 Copied Emojis", 0x3498DB,
                "No custom emojis have been automatically copied into this server by the bot yet.",
            )
            await ctx.send(embed=embed)
            return

        desc = "\n".join(f"{e} `{e.name}` (ID: `{e.id}`)" for e in bot_emojis[:25])
        embed = self._make_embed(
            "📋 Bot Copied Emojis", 0x3498DB,
            f"Here are custom emojis added/copied by the bot in this server:\n\n{desc}",
        )
        await ctx.send(embed=embed)

    @commands.command(name="clearcopiedemojis", aliases=["removecopiedemojis", "clearcopiemojis"])
    @perms_or_developer(manage_expressions=True)
    async def clearcopiedemojis(self, ctx: commands.Context) -> None:
        """Clear/remove custom emojis added by the bot in this server. Usage: alpha clearcopiedemojis"""
        guild = ctx.guild
        try:
            bot_emojis = []
            async for entry in guild.audit_logs(limit=100, action=discord.AuditLogAction.emoji_create):
                if entry.user and entry.user.id == self.bot.user.id and entry.target:
                    if entry.target in guild.emojis:
                        bot_emojis.append(entry.target)
        except (discord.Forbidden, discord.HTTPException):
            bot_emojis = []

        for e in guild.emojis:
            if (e.name.startswith("emoji_") or "bot" in e.name.lower()) and e not in bot_emojis:
                bot_emojis.append(e)

        if not bot_emojis:
            embed = self._make_embed(
                "🧹 Clear Copied Emojis", 0xE74C3C,
                "No bot-copied custom emojis were found to remove.",
            )
            await ctx.send(embed=embed)
            return

        removed_count = 0
        failed_count = 0
        for e in bot_emojis:
            try:
                await e.delete(reason=f"Cleared by {ctx.author}")
                removed_count += 1
                await asyncio.sleep(0.5)
            except (discord.Forbidden, discord.HTTPException):
                failed_count += 1

        embed = self._make_embed(
            "🧹 Copied Emojis Cleared", 0x2ECC71,
            f"Successfully removed **{removed_count}** bot-copied emoji(s)." +
            (f" (Failed to remove {failed_count})" if failed_count else ""),
        )
        await ctx.send(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Emojis(bot))
