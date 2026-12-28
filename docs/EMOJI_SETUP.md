# Emoji setup

Emojis used by the bot are split into two parts under `bot/emojis/`:

| Module | Contents | Needs upload? |
|--------|----------|---------------|
| `bot/emojis/universal.py` | Plain Unicode emojis (`:fire:`, `:thumbsup:`, `:ok_hand:`, `:blush:`, ...) | No — works everywhere |
| `bot/emojis/custom.py` | Custom Discord application emojis (`BOOT`, `GEAR`, `LINK`, `STATISTIC_UP_ARROW`, `EMOJI_MUSIC_PLAY`, ...) | Yes |

`from bot.emojis import ...` re-exports both parts, so existing imports like
`from bot.emojis import EMOJI_MUSIC_PLAY` or `from bot import emojis as EMOJI`
keep working.

The bot ships with fallback IDs for its custom emojis, so it runs without any
setup. To upload and sync your own application emojis using
[discord-emoji-store](https://github.com/djkaif/discord-emoji-store/blob/main/README.md):

## 1. Add emoji images

Place PNG/JPEG/GIF/WebP/AVIF images (≤256 KiB) in `emojis/<folder>/` of your
`discord-emoji-store` fork. The filename becomes the Discord emoji name:

| Image | Discord emoji | Generated constant |
|-------|---------------|--------------------|
| `emojis/system/boot.png` | `boot` | `BOOT` |
| `emojis/general/link.png` | `link` | `LINK` |

Names must be 2–32 characters of letters, numbers and underscores, and unique
across all folders. See the store's README for full rules.

## 2. Configure the Discord application secret

In `discord-emoji-store`, create a GitHub Actions secret `DISCORD_APPLICATIONS`:

```json
{
  "superalpha": {
    "application_id": "1545113823848038470",
    "token": "<bot token of the SuperAlpha-Do application>"
  }
}
```

Use the Application ID and bot token of the **same Discord application** as this
bot's `DISCORD_TOKEN`. Make sure the key (`superalpha`) is listed under `options:`
in `.github/workflows/upload.yml`.

## 3. Run the upload workflow

**Actions → Upload Application Emojis → Run workflow**:

- `target`: `superalpha` (or `all`)
- `replacement`: `true` to re-upload emojis whose names already exist
- `delete_all`: leave `false` — deleting all emojis changes their IDs and breaks
  existing hardcoded references

## 4. Install the generated module

Download the `emoji-store-output` artifact, extract `dist/superalpha/emoji.py`
(or root `emoji.py` when uploading to a single target), and copy it to:

```
bot/emojis/emoji.py
```

`bot/emojis/custom.py` loads that file automatically when present: its constants
(`BOOT`, `LINK`, ...) are re-exported and any matching `EMOJI_*` constants are
updated to the new IDs. Without it, the built-in fallback IDs are used.

Restart the bot after copying the file.
