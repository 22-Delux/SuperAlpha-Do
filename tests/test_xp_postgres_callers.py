"""Regression tests for callers of the async Postgres ``xp_store`` API.

Unlike the legacy SQLite-era tests, these exercise the real ``xp_store`` coroutines
against an in-memory fake of ``Database`` (``fetchrow`` / ``fetch`` / ``execute``),
so wrong argument counts or missing ``await``s fail immediately.
"""

from __future__ import annotations

import ast
import pathlib
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from helpers import (
    USER_IDS,
    make_channel,
    make_ctx,
    make_guild,
    make_member,
    make_permissions,
)
from bot.models import xp_store


class FakeXpDB:
    """Minimal asyncpg-shaped store for the tables used by ``xp_store``."""

    def __init__(self) -> None:
        self.users: dict[int, dict] = {}
        self.settings: dict[int, dict] = {}

    async def fetchrow(self, query: str, *args):
        if "FROM xp_users" in query:
            row = self.users.get(int(args[0]))
            return dict(row) if row is not None else None
        if "FROM xp_guild_settings" in query:
            row = self.settings.get(int(args[0]))
            return dict(row) if row is not None else None
        return None

    async def fetch(self, query: str, *args):
        rows = sorted(self.users.values(), key=lambda r: (-r["xp"], int(r["user_id"])))
        return [dict(r) for r in rows]

    async def execute(self, query: str, *args):
        if query.lstrip().startswith("CREATE TABLE"):
            return None
        if "INSERT INTO xp_users" in query:
            keys = (
                "user_id", "xp", "level", "sp", "messages", "vc_time",
                "commands_used", "last_message", "vc_start", "daily_claimed", "streak",
            )
            row = dict(zip(keys, args))
            self.users[int(row["user_id"])] = row
            return None
        if "INSERT INTO xp_guild_settings" in query:
            gid = int(args[0])
            existing = self.settings.setdefault(
                gid, {"guild_id": gid, "enabled": True, "level_channel": None}
            )
            if "level_channel" in query:
                existing["level_channel"] = args[1]
            else:
                existing["enabled"] = bool(args[1])
            return None
        return None


@pytest.fixture
def pg_bot(bot):
    bot.db = FakeXpDB()
    return bot


# ── Shop ──────────────────────────────────────────────────────────────────────
async def test_shop_balance_helpers_use_postgres_store(pg_bot):
    from bot.cogs.shop import Shop

    shop = Shop(pg_bot)
    uid = USER_IDS["member"]
    assert await shop._get_balance(uid) == 0

    await shop._add_balance(uid, 250)
    assert await shop._get_balance(uid) == 250

    await shop._add_balance(uid, -100)
    assert await shop._get_balance(uid) == 150


async def test_shop_buy_deducts_sp_and_blocks_double_buy(pg_bot):
    from bot.cogs.shop import Shop

    shop = Shop(pg_bot)
    uid = USER_IDS["member"]
    await shop._add_balance(uid, 500)

    guild = make_guild(permissions_for_me=make_permissions(manage_roles=True))
    member = make_member(uid, guild=guild)
    role = SimpleNamespace(id=98765, mention="<@&98765>")
    guild.create_role = AsyncMock(return_value=role)
    shop._save_items(guild.id, [{"id": 1, "name": "Shiny Role", "price": 200}])

    ctx = make_ctx(pg_bot, author=member, guild=guild)
    await shop._buy(ctx, "1")

    assert await shop._get_balance(uid) == 300
    assert member.add_roles.await_count == 1
    assert guild.create_role.await_count == 1

    # Second purchase is rejected because the user already owns a shop role.
    await shop._buy(ctx, "1")
    assert await shop._get_balance(uid) == 300
    assert guild.create_role.await_count == 1
    last_embed = ctx.send.await_args_list[-1].kwargs["embed"]
    assert last_embed.author.name == "❌ Already Owned"


# ── Distro ────────────────────────────────────────────────────────────────────
async def test_distro_award_win_persists_xp_and_sp(pg_bot):
    from bot.cogs.distro import DEFAULT_TIER, TIER_REWARDS, Distro

    cog = Distro(pg_bot)
    winner = make_member(USER_IDS["member"])
    r = {
        "guild_id": 4242,
        "tier": DEFAULT_TIER,
        "display": "Arch Linux",
        "hints_used": 0,
        "reward": None,
        "message": SimpleNamespace(delete=AsyncMock()),
    }
    message = SimpleNamespace(author=winner, channel=SimpleNamespace(send=AsyncMock()))

    await cog._award_win(message, r)

    data = await xp_store.load_user(pg_bot.db, winner.id)
    reward = TIER_REWARDS[DEFAULT_TIER]
    assert data["xp"] == reward["xp"]
    assert data["sp"] == reward["sp"]
    assert message.channel.send.await_count == 1


# ── Admin config / modsettings / toggle ──────────────────────────────────────
async def test_admin_embeds_and_toggle_reflect_postgres_xp_settings(pg_bot):
    from bot.cogs.admin import (
        Admin,
        ModSettingsView,
        build_config_embed,
        build_modsettings_embed,
    )

    ch = make_channel(555001, name="level-ups")
    ch.mention = "<#555001>"
    guild = make_guild(channels=[ch])

    embed = await build_config_embed(pg_bot, guild)
    xp_field = next(f for f in embed.fields if f.name == "XP")
    assert "✅ On" in xp_field.value and "`Chat`" in xp_field.value

    await xp_store.set_xp_enabled(pg_bot.db, guild.id, False)
    await xp_store.set_level_channel(pg_bot.db, guild.id, ch.id)

    embed = await build_config_embed(pg_bot, guild)
    xp_field = next(f for f in embed.fields if f.name == "XP")
    assert "❌ Off" in xp_field.value and "<#555001>" in xp_field.value

    mod_embed = await build_modsettings_embed(pg_bot, guild)
    mod_xp = next(f for f in mod_embed.fields if f.name == "XP System")
    assert mod_xp.value == "❌ Disabled"

    # Toggle button flips XP back on in Postgres without leaving coroutine text behind.
    cog = Admin(pg_bot)
    view = ModSettingsView(cog.bot, guild)
    interaction = MagicMock()
    interaction.user.guild_permissions = make_permissions(manage_guild=True)
    interaction.response.edit_message = AsyncMock()

    await ModSettingsView.toggle_xp(view, interaction, None)

    assert await xp_store.is_xp_enabled(pg_bot.db, guild.id) is True
    edited_embed = interaction.response.edit_message.await_args.kwargs["embed"]
    edited_xp = next(f for f in edited_embed.fields if f.name == "XP System")
    assert edited_xp.value == "✅ Enabled"


# ── XP command XP awards: guilds only, app commands only, rate-limited ────────
async def test_command_xp_ignores_buttons_and_dms_and_rate_limits(pg_bot):
    from bot.cogs.xp import XP

    cog = XP(pg_bot)
    uid = USER_IDS["member"]

    def interaction(itype, guild_id=777):
        return SimpleNamespace(
            type=itype,
            user=SimpleNamespace(id=uid, bot=False),
            guild=SimpleNamespace(id=guild_id) if guild_id is not None else None,
        )

    # Button click -> no XP
    await cog.on_interaction(interaction(discord.InteractionType.component))
    assert (await xp_store.load_user(pg_bot.db, uid))["xp"] == 0

    # DM slash command -> no XP
    await cog.on_interaction(interaction(discord.InteractionType.application_command, None))
    assert (await xp_store.load_user(pg_bot.db, uid))["xp"] == 0

    # Guild slash command -> XP awarded once; immediate repeat is rate-limited
    await cog.on_interaction(interaction(discord.InteractionType.application_command))
    first = await xp_store.load_user(pg_bot.db, uid)
    assert first["xp"] > 0 and first["commands_used"] == 1

    await cog.on_interaction(interaction(discord.InteractionType.application_command))
    second = await xp_store.load_user(pg_bot.db, uid)
    assert second["xp"] == first["xp"] and second["commands_used"] == 1

    # Disabling XP for the guild stops command XP
    await xp_store.set_xp_enabled(pg_bot.db, 888, False)
    cog._last_command_xp.clear()
    await cog.on_interaction(interaction(discord.InteractionType.application_command, 888))
    assert (await xp_store.load_user(pg_bot.db, uid))["commands_used"] == 1


# ── Static guard: never regress to un-awaited / missing-db xp_store calls ─────
ASYNC_XP_FUNCS = {
    "load_user",
    "save_user",
    "is_xp_enabled",
    "set_xp_enabled",
    "get_level_channel",
    "set_level_channel",
    "award_game_xp",
    "top_users",
    "init_db",
    "migrate_legacy_data_to_postgres",
}


def test_all_xp_store_calls_awaited_and_receive_db():
    bot_dir = pathlib.Path(__file__).resolve().parent.parent / "bot"
    problems: list[str] = []

    for py_file in bot_dir.rglob("*.py"):
        source = py_file.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(py_file))
        awaited_ids = {
            id(node.value) for node in ast.walk(tree) if isinstance(node, ast.Await)
        }

        direct: dict[str, str] = {}
        modules: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                if node.module.endswith("xp_store") or node.module.endswith("leveling"):
                    for alias in node.names:
                        if alias.name in ASYNC_XP_FUNCS:
                            direct[alias.asname or alias.name] = alias.name
                if node.module == "bot.models":
                    for alias in node.names:
                        if alias.name == "xp_store":
                            modules.add(alias.asname or alias.name)
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name in ("bot.models.xp_store", "bot.services.leveling"):
                        modules.add(alias.asname or alias.name.split(".")[0])

        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            fname = None
            if isinstance(node.func, ast.Name) and node.func.id in direct:
                fname = direct[node.func.id]
            elif (
                isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id in modules
                and node.func.attr in ASYNC_XP_FUNCS
            ):
                fname = node.func.attr

            if fname is None:
                continue
            where = f"{py_file.relative_to(bot_dir.parent)}:{node.lineno}"
            if id(node) not in awaited_ids:
                problems.append(f"{where}: {fname}(...) is not awaited")
            min_args = 1 if fname in ("init_db", "migrate_legacy_data_to_postgres") else 2
            if len(node.args) < min_args:
                problems.append(f"{where}: {fname}(...) is missing its db argument")

    assert not problems, "\n".join(problems)
