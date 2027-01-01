<img width="1254" height="1254" alt="image" src="https://github.com/user-attachments/assets/366103f6-ef98-41f6-9e9f-b4b985a05b34" />

# SuperAlpha Do

A Linux-flavored, all-in-one Discord bot built on [discord.py](https://github.com/Rapptz/discord.py). It covers moderation, music, XP and levels, games, giveaways, an AI chat assistant and a guided setup wizard, and it answers to both slash commands and a classic `alpha ` prefix.

## Features

| Area | Highlights |
|------|------------|
| **Moderation and admin** | Kick, ban, timeout, warn and purge, auto-moderation, anti-spam, logging channels, audit reports, a central `/config` dashboard |
| **Music** | Lavalink v4 playback through Wavelink with a failover node pool, queue, loop, shuffle, now-playing embeds, favorites, filters, optional Spotify metadata |
| **XP and levels** | Chat and voice XP, leaderboards, level-up announcements in a channel you choose |
| **Community** | Giveaways with rerolls, suggestions, reaction roles, welcome messages, temporary voice channels, AFK status, clans, a shop |
| **Games and fun** | Minigames, trivia, 8ball, music games and a "guess the distro" game with logos |
| **AI** | Chat assistant powered by Groq through the OpenAI-compatible API |
| **Utilities** | Emoji and sticker stealing, info commands, calculator, host health stats, Linux-style command aliases |
| **Onboarding** | `/setup` wizard that configures welcome, mod role, logging and level-up channels |

The full command list is in [docs/COMMAND_REFERENCE.md](docs/COMMAND_REFERENCE.md). In Discord, use `/help` or `alpha man [command]`.

## Requirements

- Python 3.10 or newer
- A PostgreSQL database (the bot connects to it on every startup)
- A [Discord bot token](https://discord.com/developers/applications) with the **Message Content**, **Server Members** and **Presence** privileged intents enabled
- A Groq API key if you want the AI commands
- A Lavalink v4 server if you don't want to rely on the shared public nodes (optional)
- Custom emojis are pre-configured out of the box (Optional: see [Emoji setup](docs/EMOJI_SETUP.md) if syncing custom emojis for a new bot application)

## Quick start

```bash
git clone https://github.com/guptamaan/SuperAlpha-Do.git
cd SuperAlpha-Do
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file in the project root (see [Configuration](#configuration)), then start the bot:

```bash
python main.py
```

On startup the bot loads all cogs and syncs slash commands. Invite it to a server, then run `/setup` or `alpha setup`.

## Configuration

Settings are read from environment variables, and a `.env` file is loaded automatically. `.env` is already in `.gitignore`, so keep your secrets there.

### Required

| Variable | Description |
|----------|-------------|
| `DISCORD_TOKEN` | Your Discord bot token. The bot exits if it is missing. |
| `DB_URL` | PostgreSQL connection URL, for example `postgresql://user:pass@host:5432/dbname`. |

### Recommended

| Variable | Description |
|----------|-------------|
| `GROQ_API_KEY` | Key for the AI commands. Without it they fail with an error message. |
| `SUPER_USERS` | Comma-separated Discord user IDs treated as bot owners (they bypass permission checks). Falls back to a built-in ID, so set this to your own. |
| `BANNED_GUILDS` | Comma-separated guild IDs the bot will refuse to stay in. Falls back to built-in IDs. |

### Optional

| Variable | Description |
|----------|-------------|
| `BANNED_USERS` | Comma-separated user IDs whose messages the bot ignores. |
| `GROQ_MODEL` | Override the default Groq model. |
| `INVITE_URL` | Invite link shown by the bot. |
| `SUPPORT_SERVER` | Support server link shown by the bot. |
| `OWNER_HANDLE` | Owner handle shown in embeds. |
| `GIT_REPO` | `owner/repo` used by the `git` command to show commits, issues and PRs. Defaults to `guptamaan/SuperAlpha-Do`. |
| `GITHUB_TOKEN` | Raises the GitHub API rate limit for the `git` command. |
| `SPOTIPY_CLIENT_ID`, `SPOTIPY_CLIENT_SECRET` | Spotify credentials for richer track metadata. |

PostgreSQL permissions: the schema is still evolving, so granting the bot's database user full rights on its database is the simplest setup for now.

### Music (Lavalink)

Music runs on **Lavalink v4** through *"Wavelink" (https://github.com/PythonistaGuild/Wavelink)*, so no local media tools are needed on the host. By default the bot connects to a pool of shared public nodes and fails over when one goes down. Public nodes can be busy, so for better performance and reliability, you can run your own or use [Peikaw's Lavalink nodes](https://lavalink-info.peikaw.work.gd), which are free to use.

*By default, the bot uses "Peikaw-lavalink2", but "Peikaw-lavalink1" offers better performance and audio quality.*
```env
LAVALINK_NODES=main|https://lavalink.example.com:443|your-password; backup|http://backup.example.com:2333|your-password
```

| Variable | Description |
|----------|-------------|
| `LAVALINK_ENABLED` | Set to `false`, `0`, `no` or `off` to disable Lavalink entirely and keep the log quiet. Enabled by default. |
| `LAVALINK_NODES` | Semicolon-separated list of `identifier\|uri\|password` entries. |
| `LAVALINK_URI`, `LAVALINK_PASSWORD`, `LAVALINK_IDENTIFIER` | Single-node override, used when `LAVALINK_NODES` is unset. |
| `LAVALINK_SECURE` | `true` or `false` for the single-node override. Defaults to `true`. |
| `LAVALINK_NODE_RETRIES` | Reconnect attempts per health check. Defaults to `1`. |

Run `alpha refresh` to reconnect dropped nodes and see pool health.


### Custom emojis

Custom emojis live in `bot/emojis/` and work out of the box with built-in IDs. Simply fork/clone the repo and run the bot. If you are setting up your own Discord bot application and want to sync application emoji IDs using [discord-emoji-store](https://github.com/djkaif/discord-emoji-store), see the [Emoji setup guide](docs/EMOJI_SETUP.md).


## Using the bot

1. Invite the bot with the permissions it needs (Administrator is recommended for full functionality).
2. Run `/setup` or `alpha setup` for the guided wizard.
3. Open `/config` or `alpha config` for the admin dashboard.
4. Run `/help` or `alpha man` to browse every command.

Prefixes are `alpha ` and `Alpha ` (with the trailing space), plus a bot mention. Most commands also exist as slash commands.

More guides:

- [Quick start for admins](docs/QUICK_START_ADMINS.md)
- [Command reference](docs/COMMAND_REFERENCE.md)
- [Tutorials](docs/TUTORIALS.md)
- [FAQ](docs/FAQ.md)

## Project layout

```
main.py            entry point, cog loading, event wiring
bot/core/          bot construction and the PostgreSQL pool
bot/config/        settings, intents, prefixes, constants
bot/cogs/          commands and event handlers, one module per feature
bot/services/      reusable logic (leveling, music, search, health checks)
bot/models/        data access for XP and distro data
distro/            distro logos and game metadata
scripts/           helper scripts (backup.sh)
tests/             pytest suite
docs/              user and admin documentation
```

Keep command handling in `cogs`, reusable logic in `services` and persistence in `models`. See [STRUCTURE.md](STRUCTURE.md) for more.

### Emojis

Emojis live in `bot/emojis/` and are split into two parts:

- `bot/emojis/universal.py` — plain Unicode emojis (`:fire:`, `:thumbsup:`, `:ok_hand:`, `:blush:`, etc.) that need no upload. Use these by default.
- `bot/emojis/custom.py` — custom Discord application emojis (`BOOT`, `GEAR`, `LINK`, `DANCE`, `EMOJI_MUSIC_PLAY`, etc.). Pre-configured with default IDs in `bot/emojis/emoji.py` so the bot works out of the box. Optional custom application sync is supported via [discord-emoji-store](https://github.com/djkaif/discord-emoji-store).

`from bot.emojis import ...` re-exports both parts for backwards compatibility.

## Data and backups

Besides PostgreSQL, some features (AI memory, clans, anti-spam) keep small SQLite files in a local `data/` folder, which is git-ignored. `scripts/backup.sh` copies `data/` and, if `DB_URL` is set, adds a `pg_dump` into a timestamped `backups/` folder.

## Development

```bash
pip install -r requirements.txt pytest pytest-asyncio
pytest
```

`pytest.ini` points at the `tests/` folder and runs async tests automatically.

## Contributing

Pull requests are welcome. Fork the repo, create a branch, keep changes focused, run `pytest`, and open a PR describing what changed and why.

## License

Released under the [Business Source License 1.1](LICENSE). Personal, educational, non-commercial and testing use is allowed. Running it as a paid hosted service, reselling it or deploying it commercially needs written permission from the licensor. On the change date, 2030-01-01, it converts to GPL-3.0-or-later. See also the [Terms](TERMS.md) and [Privacy Policy](PRIVACY.md).