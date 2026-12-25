from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from bot.cogs import broadcast
from bot.cogs.broadcast import Broadcast
from helpers import USER_IDS, make_ctx, make_guild, make_member


@pytest.fixture(autouse=True)
def db_env(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)


def _text_channel(guild_id: int, channel_id: int) -> MagicMock:
    channel = MagicMock(spec=discord.TextChannel)
    channel.id = channel_id
    channel.guild = SimpleNamespace(id=guild_id, name=f"Guild {guild_id}")
    channel.mention = f"<#{channel_id}>"
    channel.permissions_for.return_value = SimpleNamespace(send_messages=True)
    channel.send = AsyncMock()
    return channel


def test_opt_out_can_be_enabled_and_cleared(tmp_path, monkeypatch):
    monkeypatch.setattr(broadcast, "DATABASE_PATH", tmp_path / "announcements.db")

    assert not broadcast.is_opted_out(100)
    broadcast.set_opted_out(100, True)
    assert broadcast.is_opted_out(100)

    broadcast.set_opted_out(100, False)
    assert not broadcast.is_opted_out(100)
    broadcast.set_last_active_channel(100, 200)
    assert broadcast.get_last_active_channel(100) == 200


@pytest.mark.asyncio
async def test_last_active_text_channel_is_recorded(tmp_path, monkeypatch):
    monkeypatch.setattr(broadcast, "DATABASE_PATH", tmp_path / "announcements.db")
    channel = _text_channel(100, 200)
    guild = make_guild(guild_id=100, channels=[channel])
    cog = Broadcast(SimpleNamespace())
    message = SimpleNamespace(
        author=SimpleNamespace(bot=False),
        guild=guild,
        channel=channel,
    )

    await cog.on_message(message)

    assert broadcast.get_last_active_channel(100) == 200


@pytest.mark.asyncio
async def test_broadcast_sends_to_active_channels_except_opted_out(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(broadcast, "DATABASE_PATH", tmp_path / "announcements.db")
    monkeypatch.setattr(broadcast, "SUPER_USERS", {USER_IDS["owner"]})
    monkeypatch.setattr(broadcast.asyncio, "sleep", AsyncMock())

    channel = _text_channel(100, 200)
    opted_out_channel = _text_channel(101, 201)
    default_on = make_guild(guild_id=100, channels=[channel])
    opted_out = make_guild(guild_id=101, channels=[opted_out_channel])
    bot = SimpleNamespace(
        guilds=[default_on, opted_out],
        wait_for=AsyncMock(),
    )
    broadcast.set_last_active_channel(100, 200)
    broadcast.set_last_active_channel(101, 201)
    broadcast.set_opted_out(101, True)

    author = make_member(USER_IDS["owner"])
    ctx = make_ctx(bot, author=author)
    bot.wait_for = AsyncMock(
        return_value=SimpleNamespace(
            author=author, channel=ctx.channel, content="CONFIRM"
        )
    )

    cog = Broadcast(bot)
    assert cog.broadcast.checks[0](ctx)
    outsider_ctx = make_ctx(bot, author=make_member(USER_IDS["member"]))
    assert not cog.broadcast.checks[0](outsider_ctx)
    await cog.broadcast.callback(cog, ctx, message="Hello @everyone")

    channel.send.assert_awaited_once()
    opted_out_channel.send.assert_not_awaited()
    sent = channel.send.await_args.kwargs
    assert sent["embed"].title == "Developer Announcement | 22-Delux"
    assert sent["embed"].description == "Hello @everyone"
    assert sent["embed"].footer.text == (
        "Run alpha announcechannel off to opt out of announcements."
    )
    assert sent["allowed_mentions"].everyone is False
    assert sent["allowed_mentions"].users is False
    assert "1 server(s)" in ctx.send.await_args.args[0]


@pytest.mark.asyncio
async def test_broadcast_falls_back_when_no_active_channel_was_recorded(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(broadcast, "DATABASE_PATH", tmp_path / "announcements.db")
    monkeypatch.setattr(broadcast, "SUPER_USERS", {USER_IDS["owner"]})
    monkeypatch.setattr(broadcast.asyncio, "sleep", AsyncMock())

    channel = _text_channel(100, 200)
    bot = SimpleNamespace(
        guilds=[make_guild(guild_id=100, channels=[channel])],
        wait_for=AsyncMock(),
    )
    author = make_member(USER_IDS["owner"])
    ctx = make_ctx(bot, author=author)
    bot.wait_for.return_value = SimpleNamespace(
        author=author, channel=ctx.channel, content="CONFIRM"
    )

    cog = Broadcast(bot)
    await cog.broadcast.callback(cog, ctx, message="Announcement")

    channel.send.assert_awaited_once()


@pytest.mark.asyncio
async def test_opt_out_requires_confirmation_and_can_be_reversed(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(broadcast, "DATABASE_PATH", tmp_path / "announcements.db")
    guild = make_guild()
    author = make_member(USER_IDS["admin"], guild=guild)
    author.guild_permissions.manage_guild = True
    bot = SimpleNamespace(guilds=[], wait_for=AsyncMock())
    ctx = make_ctx(bot, author=author, guild=guild)
    cog = Broadcast(bot)

    bot.wait_for.return_value = SimpleNamespace(
        author=author, channel=ctx.channel, content="CONFIRM"
    )
    await cog.disable_channel.callback(cog, ctx)
    assert broadcast.is_opted_out(guild.id)
    assert "will miss necessary bot updates" in ctx.send.call_args_list[0].args[0]

    await cog.enable_channel.callback(cog, ctx)
    assert not broadcast.is_opted_out(guild.id)
    assert "enabled" in ctx.send.call_args_list[-1].args[0]


@pytest.mark.asyncio
async def test_opt_out_confirmation_can_be_cancelled(tmp_path, monkeypatch):
    monkeypatch.setattr(broadcast, "DATABASE_PATH", tmp_path / "announcements.db")
    guild = make_guild()
    author = make_member(USER_IDS["admin"], guild=guild)
    ctx = make_ctx(
        SimpleNamespace(guilds=[], wait_for=AsyncMock()),
        author=author,
        guild=guild,
    )
    ctx.bot.wait_for.return_value = SimpleNamespace(
        author=author, channel=ctx.channel, content="no"
    )

    cog = Broadcast(ctx.bot)
    await cog.disable_channel.callback(cog, ctx)
    assert not broadcast.is_opted_out(guild.id)
    assert "cancelled" in ctx.send.await_args.args[0].lower()
