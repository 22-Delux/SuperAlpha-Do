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

    async def _bot_created_emojis(self, guild: discord.Guild, *, limit: int = 100) -> list | None:
        """Return live guild emojis created by this bot, or None if audit logs are unreadable."""
        found: list = []
        seen_ids: set[int] = set()
        try:
            async for entry in guild.audit_logs(limit=limit, action=discord.AuditLogAction.emoji_create):
                if not entry.user or not self.bot.user or entry.user.id != self.bot.user.id:
                    continue
                target_id = getattr(entry.target, "id", None)
                if target_id is None or target_id in seen_ids:
                    continue
                emoji = guild.get_emoji(target_id)
                if emoji is not None:
                    seen_ids.add(emoji.id)
                    found.append(emoji)
        except (discord.Forbidden, discord.HTTPException):
            return None
        return found

    @commands.command(name="copiedemojis", aliases=["listcopiedemojis", "copiemojis"])
    @perms_or_developer(manage_expressions=True)
    async def copiedemojis(self, ctx: commands.Context) -> None:
        """View emojis in this server copied/added by the bot. Usage: alpha copiedemojis"""
        guild = ctx.guild
        bot_emojis = await self._bot_created_emojis(guild)

        if bot_emojis is None:
            embed = self._make_embed(
                "⚠️ Cannot Read Audit Log", 0xE74C3C,
                "I need the **View Audit Log** permission to reliably identify which emojis I added, "
                "so I don't mistake members' emojis for copied ones.",
            )
            await ctx.send(embed=embed)
            return

        if not bot_emojis:
            embed = self._make_embed(
                "📋 Copied Emojis", 0x3498DB,
                "No custom emojis added by me were found in the recent audit log entries.",
            )
            await ctx.send(embed=embed)
            return

        desc = "\n".join(f"{e} `{e.name}` (ID: `{e.id}`)" for e in bot_emojis[:25])
        embed = self._make_embed(
            "📋 Bot Copied Emojis", 0x3498DB,
            f"Custom emojis added by me (from recent audit log entries):\n\n{desc}",
        )
        if len(bot_emojis) > 25:
            embed.set_footer(text=f"Showing 25 of {len(bot_emojis)} found emojis")
        await ctx.send(embed=embed)

    @commands.command(name="clearcopiedemojis", aliases=["removecopiedemojis", "clearcopiemojis"])
    @perms_or_developer(manage_expressions=True)
    async def clearcopiedemojis(self, ctx: commands.Context) -> None:
        """Clear/remove custom emojis added by the bot in this server. Usage: alpha clearcopiedemojis"""
        guild = ctx.guild

        me = guild.me
        if me is not None and not me.guild_permissions.manage_emojis:
            embed = self._make_embed(
                "❌ Missing Permission", 0xE74C3C,
                "I need the **Manage Emojis and Stickers** permission to remove emojis.",
            )
            await ctx.send(embed=embed)
            return

        bot_emojis = await self._bot_created_emojis(guild)

        if bot_emojis is None:
            embed = self._make_embed(
                "⚠️ Cannot Clear Safely Without Audit Log", 0xE74C3C,
                "I couldn't read the **audit log**, so I can't tell my copied emojis apart from emojis "
                "uploaded by members. Nothing was deleted — please grant me **View Audit Log** and try again.",
            )
            await ctx.send(embed=embed)
            return

        if not bot_emojis:
            embed = self._make_embed(
                "🧹 Clear Copied Emojis", 0xE74C3C,
                "No emojis created by me were found in the recent audit log entries.",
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
