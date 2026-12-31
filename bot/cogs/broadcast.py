"""Developer announcements with administrator-managed per-server opt-outs."""

from __future__ import annotations

import asyncio
import logging
import sqlite3
from contextlib import closing
from pathlib import Path

import discord
from discord.ext import commands

from bot.config.settings import DEFAULT_PREFIXES, SUPER_USERS

log = logging.getLogger(__name__)
DATABASE_PATH = Path("data/announcements.db")
MAX_ANNOUNCEMENT_LENGTH = 3500
SEND_INTERVAL = 1.0
CONFIRM_TIMEOUT = 30.0


def _connect() -> sqlite3.Connection:
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH, timeout=5)
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS announcement_opt_outs (
            guild_id INTEGER PRIMARY KEY
        )
        """
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS announcement_last_active (
            guild_id INTEGER PRIMARY KEY,
            channel_id INTEGER NOT NULL
        )
        """
    )
    connection.commit()
    return connection


def is_opted_out(guild_id: int) -> bool:
    with closing(_connect()) as connection:
        row = connection.execute(
            "SELECT 1 FROM announcement_opt_outs WHERE guild_id = ?", (guild_id,)
        ).fetchone()
    return row is not None


def set_opted_out(guild_id: int, opted_out: bool) -> None:
    with closing(_connect()) as connection:
        if opted_out:
            connection.execute(
                "INSERT OR IGNORE INTO announcement_opt_outs (guild_id) VALUES (?)",
                (guild_id,),
            )
        else:
            connection.execute(
                "DELETE FROM announcement_opt_outs WHERE guild_id = ?", (guild_id,)
            )
        connection.commit()


def get_last_active_channel(guild_id: int) -> int | None:
    with closing(_connect()) as connection:
        row = connection.execute(
            "SELECT channel_id FROM announcement_last_active WHERE guild_id = ?",
            (guild_id,),
        ).fetchone()
    return int(row[0]) if row else None


def set_last_active_channel(guild_id: int, channel_id: int) -> None:
    with closing(_connect()) as connection:
        connection.execute(
            """
            INSERT INTO announcement_last_active (guild_id, channel_id)
            VALUES (?, ?)
            ON CONFLICT(guild_id) DO UPDATE SET channel_id = excluded.channel_id
            """,
            (guild_id, channel_id),
        )
        connection.commit()


def _is_superuser(ctx: commands.Context) -> bool:
    return ctx.author.id in SUPER_USERS


def _can_send_announcement(channel: discord.abc.GuildChannel, guild: discord.Guild) -> bool:
    if not isinstance(channel, (discord.TextChannel, discord.Thread)) or guild.me is None:
        return False
    permissions = channel.permissions_for(guild.me)
    if isinstance(channel, discord.Thread):
        return permissions.send_messages_in_threads
    return permissions.send_messages


def _announcement_channel(guild: discord.Guild, channel_id: int | None):
    channel = None
    if channel_id is not None:
        channel = guild.get_channel(channel_id) or guild.get_thread(channel_id)
    if channel is not None and _can_send_announcement(channel, guild):
        return channel

    candidates = [guild.system_channel, *guild.text_channels]
    for candidate in candidates:
        if candidate is not None and _can_send_announcement(candidate, guild):
            return candidate
    return None


class Broadcast(commands.Cog, name="broadcast"):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._last_active_channels: dict[int, int] = {}

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot or message.guild is None:
            return
        if not isinstance(message.channel, (discord.TextChannel, discord.Thread)):
            return

        guild_id = message.guild.id
        channel_id = message.channel.id
        previous = self._last_active_channels.get(guild_id)
        if previous is None:
            previous = get_last_active_channel(guild_id)
        if previous == channel_id:
            self._last_active_channels[guild_id] = channel_id
            return

        set_last_active_channel(guild_id, channel_id)
        self._last_active_channels[guild_id] = channel_id

    @commands.group(name="announcechannel", invoke_without_command=True)
    @commands.guild_only()
    @commands.has_guild_permissions(manage_guild=True)
    async def announcechannel(self, ctx: commands.Context) -> None:
        """Manage this server's developer-announcement preference."""
        await ctx.send(
            f"Developer announcements are on by default. Use "
            f"`{ctx.prefix}announcechannel off` to opt out or "
            f"`{ctx.prefix}announcechannel on` to opt back in."
        )

    @announcechannel.command(name="off")
    @commands.guild_only()
    @commands.has_guild_permissions(manage_guild=True)
    async def disable_channel(self, ctx: commands.Context) -> None:
        """Opt this server out after confirming the missed-update warning."""
        if is_opted_out(ctx.guild.id):
            await ctx.send("This server has already opted out of developer announcements.")
            return

        await ctx.send(
            "If you opt out, this server will miss necessary bot updates and "
            "announcements from the developers. Reply `CONFIRM` within "
            f"{int(CONFIRM_TIMEOUT)} seconds if you are sure; anything else cancels."
        )

        def confirm_check(response: discord.Message) -> bool:
            return (
                response.author.id == ctx.author.id
                and response.channel.id == ctx.channel.id
            )

        try:
            response = await self.bot.wait_for(
                "message", check=confirm_check, timeout=CONFIRM_TIMEOUT
            )
        except asyncio.TimeoutError:
            await ctx.send("Opt-out cancelled: confirmation timed out.")
            return

        if response.content.strip().casefold() != "confirm":
            await ctx.send("Opt-out cancelled.")
            return

        set_opted_out(ctx.guild.id, True)
        await ctx.send(
            "This server has opted out of developer announcements. "
            f"An administrator can restore them with `{ctx.prefix}announcechannel on`."
        )

    @announcechannel.command(name="on")
    @commands.guild_only()
    @commands.has_guild_permissions(manage_guild=True)
    async def enable_channel(self, ctx: commands.Context) -> None:
        """Opt this server back in to developer announcements."""
        set_opted_out(ctx.guild.id, False)
        await ctx.send("Developer announcements are enabled for this server again.")

    @commands.command(name="broadcast", aliases=["developerannounce"])
    @commands.check(_is_superuser)
    @commands.cooldown(1, 300, commands.BucketType.user)
    async def broadcast(self, ctx: commands.Context, *, message: str) -> None:
        """Preview and send a developer announcement to servers not opted out."""
        message = message.strip()
        if not message or len(message) > MAX_ANNOUNCEMENT_LENGTH:
            await ctx.send(
                f"Announcement text must be between 1 and "
                f"{MAX_ANNOUNCEMENT_LENGTH} characters."
            )
            return

        destinations = []
        skipped = 0
        for guild in self.bot.guilds:
            if is_opted_out(guild.id):
                skipped += 1
                continue
            channel_id = self._last_active_channels.get(guild.id)
            if channel_id is None:
                channel_id = get_last_active_channel(guild.id)
            channel = _announcement_channel(guild, channel_id)
            if channel is None:
                skipped += 1
                continue
            destinations.append(channel)

        if not destinations:
            await ctx.send(
                "I couldn't find a writable recent or fallback text channel in "
                "servers that are still receiving announcements. Have someone "
                "send a message in a server text channel, then retry."
            )
            return

        prefix = DEFAULT_PREFIXES[0]
        embed = discord.Embed(
            title="Developer Announcement | 22-Delux",
            description=message,
            color=discord.Color.blurple(),
        )
        embed.set_footer(
            text=f"Run {prefix}announcechannel off to opt out of announcements."
        )
        await ctx.send(
            f"Preview for {len(destinations)} server(s); {skipped} opted out or "
            "unavailable. Reply `CONFIRM` within "
            f"{int(CONFIRM_TIMEOUT)} seconds to send, or anything else to cancel.",
            embed=embed,
            allowed_mentions=discord.AllowedMentions.none(),
        )

        def confirm_check(response: discord.Message) -> bool:
            return (
                response.author.id == ctx.author.id
                and response.channel.id == ctx.channel.id
            )

        try:
            response = await self.bot.wait_for(
                "message", check=confirm_check, timeout=CONFIRM_TIMEOUT
            )
        except asyncio.TimeoutError:
            await ctx.send("Announcement cancelled: confirmation timed out.")
            return

        if response.content.strip().casefold() != "confirm":
            await ctx.send("Announcement cancelled.")
            return

        sent = 0
        failed = 0
        for channel in destinations:
            try:
                await channel.send(
                    embed=embed,
                    allowed_mentions=discord.AllowedMentions.none(),
                )
                sent += 1
            except discord.HTTPException:
                failed += 1
                log.exception(
                    "Could not deliver developer announcement to guild %s",
                    channel.guild.id,
                )
            await asyncio.sleep(SEND_INTERVAL)

        await ctx.send(
            f"Developer announcement sent to {sent} server(s); "
            f"{failed} delivery failure(s), {skipped} skipped."
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Broadcast(bot))
