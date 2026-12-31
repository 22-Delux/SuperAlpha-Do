# Emoji setup

Emojis used by the bot are split into two categories under `bot/emojis/`:

| Module | Contents | Requires Setup? |
|--------|----------|-----------------|
| `bot/emojis/universal.py` | Plain Unicode emojis (`:fire:`, `:thumbsup:`, `:ok_hand:`, `:blush:`, etc.) | **No** — works everywhere out of the box |
| `bot/emojis/custom.py` | Custom Discord application emojis (`BOOT`, `GEAR`, `LINK`, `EMOJI_MUSIC_PLAY`, `DANCE`, etc.) | **No** — pre-configured with fallback IDs |

`from bot.emojis import ...` re-exports both modules, so existing imports work seamlessly.

---

## Does it work out of the box?

**Yes!** The bot comes fully pre-configured with built-in custom emoji IDs in `bot/emojis/emoji.py` and `bot/emojis/custom.py`. You do **not** need to manually upload emojis or configure `discord-emoji-store` just to run the bot. Simply fork or clone the repository, set up your `DISCORD_TOKEN`, and start the bot.

---

## Optional: Syncing custom application emojis

If you are setting up your own distinct Discord bot application and want to sync custom application emojis using [djkaif/discord-emoji-store](https://github.com/djkaif/discord-emoji-store):

1. Fork or reference [discord-emoji-store](https://github.com/djkaif/discord-emoji-store). It already contains all the emoji assets used by this bot in its repository.
2. Configure your GitHub repository secret `DISCORD_APPLICATIONS` with your new bot's Application ID and token.
3. Run the **Upload Application Emojis** GitHub Action workflow to upload them to your application.
4. Download the generated `emoji.py` artifact from the workflow and place it at:
   ```
   bot/emojis/emoji.py
   ```
5. Restart your bot. `bot/emojis/custom.py` will automatically load your new application's emoji IDs.
