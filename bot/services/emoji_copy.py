"""Copy external custom emojis into a guild so bot messages render them.

Bots cannot render custom emojis from guilds they don't belong to: when a user
with Nitro puts such an emoji into a reason or message, echoing ``<:name:id>``
back only shows ``:name:`` in Discord. ``EmojiCopier`` downloads those emojis,
uploads a guild-local copy (with a non-conflicting name, caching per guild and
deduplicating concurrent uploads), and returns text referencing the copy.
"""

from __future__ import annotations

import asyncio
import logging
import re

import aiohttp
import discord

logger = logging.getLogger(__name__)

CUSTOM_EMOJI_RE = re.compile(r"<(?P<animated>a)?:(?P<name>\w+):(?P<id>\d+)>")
NAME_MIN = 2
NAME_MAX = 32


def _sanitise_name(raw: str, emoji_id: int) -> str:
    name = re.sub(r"[^\w]", "", raw or "")[:NAME_MAX].strip("_")
    if len(name) >= NAME_MIN:
        return name
    return f"emoji_{emoji_id % 100000}"


def _unique_name(guild: discord.Guild, base: str, reserved: set[str] | None = None) -> str:
    taken = {e.name.lower() for e in guild.emojis if e.name}
    if reserved:
        taken |= reserved
    candidate = base
    i = 1
    while candidate.lower() in taken:
        i += 1
        suffix = f"_{i}"
        candidate = f"{base[: NAME_MAX - len(suffix)]}{suffix}"
    return candidate


class EmojiCopier:
    """Ensure custom emojis inside text can be rendered by the bot in a guild."""

    def __init__(self, bot: discord.Client, *, reason: str = "Copied by bot") -> None:
        self.bot = bot
        self.reason = reason
        self._cache: dict[tuple[int, int], str] = {}
        self._app_emoji_ids: set[int] | None = None
        self._locks: dict[int, asyncio.Lock] = {}
        self._reserved_names: dict[int, set[str]] = {}

    def _lock_for(self, guild_id: int) -> asyncio.Lock:
        return self._locks.setdefault(guild_id, asyncio.Lock())

    async def _application_emoji_ids(self) -> set[int]:
        if self._app_emoji_ids is not None:
            return self._app_emoji_ids
        fetch = getattr(self.bot, "fetch_application_emojis", None)
        if fetch is None:
            self._app_emoji_ids = set()
            return self._app_emoji_ids
        try:
            emojis = await fetch()
            self._app_emoji_ids = {e.id for e in emojis}
        except (discord.HTTPException, discord.Forbidden):
            self._app_emoji_ids = set()
        return self._app_emoji_ids

    def _can_render(
        self,
        guild: discord.Guild,
        channel,
        emoji_id: int,
        app_ids: set[int],
    ) -> bool:
        # Emoji belongs to this server -> always usable here.
        if guild.get_emoji(emoji_id) is not None:
            return True
        # One of the bot's own application emojis -> usable everywhere.
        if emoji_id in app_ids:
            return True
        # Shared-server guild emoji -> usable only with Use External Emojis.
        me = guild.me
        if me is None or channel is None or not hasattr(channel, "permissions_for"):
            return False
        perms = channel.permissions_for(me)
        if not getattr(perms, "external_emojis", False):
            return False
        return any(e.id == emoji_id for e in self.bot.emojis)

    def _cached_markup(self, guild: discord.Guild, key: tuple[int, int]) -> str | None:
        markup = self._cache.get(key)
        if not markup:
            return None
        match = re.search(r":(\d+)>$", markup)
        if match and guild.get_emoji(int(match.group(1))) is not None:
            return markup
        # Emoji was deleted from the guild (e.g. clearcopiedemojis); upload fresh.
        self._cache.pop(key, None)
        return None

    async def _copy_into_guild(
        self,
        guild: discord.Guild,
        emoji_id: int,
        name: str,
        animated: bool,
    ) -> str | None:
        key = (guild.id, emoji_id)
        cached = self._cached_markup(guild, key)
        if cached is not None:
            return cached

        async with self._lock_for(guild.id):
            # Re-check inside the lock so concurrent uploads share one copy.
            cached = self._cached_markup(guild, key)
            if cached is not None:
                return cached

            me = guild.me
            if me is None or not me.guild_permissions.manage_emojis:
                return None

            limit = guild.emoji_limit
            static_count = sum(1 for e in guild.emojis if not e.animated)
            animated_count = sum(1 for e in guild.emojis if e.animated)
            if (animated and animated_count >= limit) or (
                not animated and static_count >= limit
            ):
                return None

            # Do NOT reuse a same-named guild emoji blindly: it may be a different
            # image uploaded by someone else. Always upload with a free name.
            reserved = self._reserved_names.setdefault(guild.id, set())
            emoji_name = _unique_name(guild, _sanitise_name(name, emoji_id), reserved)
            reserved.add(emoji_name.lower())

            url = f"https://cdn.discordapp.com/emojis/{emoji_id}.{'gif' if animated else 'png'}"
            try:
                timeout = aiohttp.ClientTimeout(total=15)
                async with aiohttp.ClientSession(timeout=timeout) as session:
                    async with session.get(url) as resp:
                        if resp.status != 200:
                            logger.warning("emoji_copy: download %s returned %s", url, resp.status)
                            return None
                        raw = await resp.read()
            except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
                logger.warning("emoji_copy: download failed for %s: %s", emoji_id, exc)
                return None

            try:
                created = await guild.create_custom_emoji(
                    name=emoji_name,
                    image=raw,
                    reason=self.reason,
                )
            except (discord.Forbidden, discord.HTTPException) as exc:
                logger.warning("emoji_copy: could not add emoji to guild %s: %s", guild.id, exc)
                return None

            markup = str(created)
            self._cache[key] = markup
            return markup

    async def render_text(self, guild: discord.Guild, channel, text: str) -> str:
        """Return ``text`` with unrenderable custom emojis replaced by guild copies."""
        if guild is None or not text or "<" not in text:
            return text

        matches = list(CUSTOM_EMOJI_RE.finditer(text))
        if not matches:
            return text

        app_ids = await self._application_emoji_ids()
        replacements: dict[str, str] = {}
        for match in matches:
            token = match.group(0)
            if token in replacements:
                continue
            emoji_id = int(match.group("id"))
            animated = bool(match.group("animated"))
            name = match.group("name")
            local = guild.get_emoji(emoji_id)
            if local is not None:
                if str(local) != token:
                    replacements[token] = str(local)
                continue
            if self._can_render(guild, channel, emoji_id, app_ids):
                continue
            copied = await self._copy_into_guild(guild, emoji_id, name, animated)
            if copied:
                replacements[token] = copied

        for old, new in replacements.items():
            text = text.replace(old, new)
        return text
