"""Tests for copying external custom emojis so bot messages can render them."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

from bot.cogs.afk import AFK
from bot.services.emoji_copy import EmojiCopier


class FakeEmoji:
    def __init__(self, emoji_id: int, name: str, animated: bool = False) -> None:
        self.id = emoji_id
        self.name = name
        self.animated = animated

    def __str__(self) -> str:
        prefix = "a:" if self.animated else ":"
        return f"<{prefix}{self.name}:{self.id}>"


class FakeResponse:
    status = 200

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def read(self) -> bytes:
        return b"fake-image-bytes"


class FakeSession:
    def __init__(self, *args, **kwargs) -> None:
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    def get(self, url: str) -> FakeResponse:
        return FakeResponse()


def make_env(monkeypatch, *, manage_emojis: bool = True, app_emojis=(), shared_emojis=(), emoji_limit: int = 50):
    monkeypatch.setattr("bot.services.emoji_copy.aiohttp.ClientSession", FakeSession)
    bot = SimpleNamespace(
        emojis=list(shared_emojis),
        fetch_application_emojis=AsyncMock(return_value=list(app_emojis)),
    )
    guild = SimpleNamespace(
        id=1001,
        emojis=[],
        emoji_limit=emoji_limit,
        me=SimpleNamespace(guild_permissions=SimpleNamespace(manage_emojis=manage_emojis)),
    )

    async def create_custom_emoji(*, name, image, reason):
        assert image == b"fake-image-bytes"
        e = FakeEmoji(9000 + len(guild.emojis), name, animated=False)
        guild.emojis.append(e)
        return e

    guild.get_emoji = lambda eid: next((e for e in guild.emojis if e.id == eid), None)
    guild.create_custom_emoji = AsyncMock(side_effect=create_custom_emoji)
    channel = SimpleNamespace(
        permissions_for=lambda member: SimpleNamespace(external_emojis=False)
    )
    return bot, guild, channel


async def test_guild_and_application_emojis_are_left_alone(monkeypatch):
    bot, guild, channel = make_env(monkeypatch, app_emojis=[FakeEmoji(5, "boot")])
    local = FakeEmoji(10, "link")
    guild.emojis.append(local)
    copier = EmojiCopier(bot)

    text = f"{local} {FakeEmoji(5, 'boot')} plain"
    assert await copier.render_text(guild, channel, text) == text
    guild.create_custom_emoji.assert_not_called()


async def test_external_emoji_is_copied_once_and_replaces_everywhere(monkeypatch):
    bot, guild, channel = make_env(monkeypatch)
    copier = EmojiCopier(bot)

    token = "<a:animeface:555555>"
    result = await copier.render_text(guild, channel, f"playing {token} {token}")

    guild.create_custom_emoji.assert_called_once()
    assert result.count("<:animeface:9000>") == 2
    assert token not in result


async def test_does_not_reuse_same_named_different_emoji(monkeypatch):
    bot, guild, channel = make_env(monkeypatch)
    existing = FakeEmoji(42, "animeface")
    guild.emojis.append(existing)
    copier = EmojiCopier(bot)

    result = await copier.render_text(guild, channel, "<:animeface:555555>")

    # A same-named guild emoji may be a completely different image; upload a fresh copy.
    guild.create_custom_emoji.assert_called_once()
    assert result == "<:animeface_2:9001>"
    assert str(existing) not in result


async def test_concurrent_copies_share_one_upload(monkeypatch):
    import asyncio

    bot, guild, channel = make_env(monkeypatch)
    copier = EmojiCopier(bot)

    results = await asyncio.gather(*(
        copier.render_text(guild, channel, "<:animeface:555555>") for _ in range(5)
    ))

    assert len(set(results)) == 1
    assert results[0] == "<:animeface:9000>"
    guild.create_custom_emoji.assert_called_once()


async def test_reuploads_when_cached_emoji_was_deleted(monkeypatch):
    bot, guild, channel = make_env(monkeypatch)
    copier = EmojiCopier(bot)

    first = await copier.render_text(guild, channel, "<:animeface:555555>")
    assert first == "<:animeface:9000>"
    guild.emojis.clear()  # e.g. removed by clearcopiedemojis

    second = await copier.render_text(guild, channel, "<:animeface:555555>")
    assert second == "<:animeface_2:9000>"
    assert guild.create_custom_emoji.await_count == 2


async def test_missing_manage_emojis_permission_leaves_original(monkeypatch):
    bot, guild, channel = make_env(monkeypatch, manage_emojis=False)
    copier = EmojiCopier(bot)

    token = "<:animeface:555555>"
    assert await copier.render_text(guild, channel, token) == token
    guild.create_custom_emoji.assert_not_called()


async def test_full_emoji_slots_leave_original(monkeypatch):
    bot, guild, channel = make_env(monkeypatch, emoji_limit=1)
    guild.emojis.append(FakeEmoji(1, "existing"))
    copier = EmojiCopier(bot)

    token = "<:animeface:555555>"
    assert await copier.render_text(guild, channel, token) == token
    guild.create_custom_emoji.assert_not_called()


async def test_afk_notice_uses_copied_emoji_and_persists_it(monkeypatch):
    bot, guild, channel = make_env(monkeypatch)
    sent = []
    channel.send = AsyncMock(side_effect=lambda **kwargs: sent.append(kwargs))

    async def execute(query, *args):
        return None

    bot.db = SimpleNamespace(execute=AsyncMock(side_effect=execute))

    cog = AFK(bot)
    cog.afk_cache["77"] = {
        "name": "Bob",
        "reason": "brb <:animeface:555555>",
        "timestamp": 0.0,
    }

    mention = SimpleNamespace(id=77, display_name="Bob")
    msg = SimpleNamespace(
        id=1,
        guild=guild,
        channel=channel,
        author=SimpleNamespace(bot=False, id=88, display_name="Alice"),
        mentions=[mention],
    )

    # Import time constant patch so duration math is stable.
    import time as real_time
    monkeypatch.setattr("bot.cogs.afk.time.time", lambda: 1000.0)

    await cog.on_message(msg)

    assert channel.send.called
    content = sent[0]["content"]
    assert "<:animeface:9000>" in content
    assert cog.afk_cache["77"]["reason"] == "brb <:animeface:9000>"
