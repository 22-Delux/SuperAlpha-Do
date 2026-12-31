"""Universal (Unicode) emojis — work everywhere, no emoji upload required.

Use these by default. They are plain Unicode characters, so they render on any
Discord client without needing custom server/application emojis, Nitro, or
Managing Expressions permissions.

Shortcodes such as ``:fire:``, ``:thumbsup:``, ``:ok_hand:`` and ``:blush:`` can
also be resolved with :func:`universal_emoji` or looked up in
:data:`UNIVERSAL_EMOJIS`.
"""

from __future__ import annotations

# ── Status / UI ────────────────────────────────────────────────────────────────
EMOJI_SUCCESS = "✅"
EMOJI_ERROR = "❌"
EMOJI_WARNING = "⚠️"
EMOJI_INFO = "ℹ️"
EMOJI_LOADING = "🔍"
EMOJI_MUSIC_STOP = "⏹️"
EMOJI_QUEUE = "🎶"
EMOJI_MUSIC = "🎵"
EMOJI_VOLUME = "🔊"
EMOJI_VOLUME_MUTE = "🔇"
EMOJI_FAVORITE = "⭐"
EMOJI_HISTORY = "📜"
EMOJI_RADIO = "📻"
EMOJI_PLAYLIST = "🎶"

# ── Reactions / faces (Discord shortcode names) ────────────────────────────────
EMOJI_FIRE = "🔥"
EMOJI_THUMBSUP = "👍"
EMOJI_THUMBSDOWN = "👎"
EMOJI_OK_HAND = "👌"
EMOJI_BLUSH = "😊"
EMOJI_SMILE = "😄"
EMOJI_GRIN = "😁"
EMOJI_JOY = "😂"
EMOJI_ROFL = "🤣"
EMOJI_WINK = "😉"
EMOJI_HEART_EYES = "😍"
EMOJI_COOL = "😎"
EMOJI_PARTY = "🥳"
EMOJI_THINKING = "🤔"
EMOJI_SHRUG = "🤷"
EMOJI_CRY = "😢"
EMOJI_SCREAM = "😱"
EMOJI_SLEEP = "😴"
EMOJI_EYES = "👀"
EMOJI_CLAP = "👏"
EMOJI_WAVE = "👋"
EMOJI_PRAY = "🙏"
EMOJI_MUSCLE = "💪"
EMOJI_HUG = "🤗"
EMOJI_CLOWN = "🤡"
EMOJI_SKULL = "💀"
EMOJI_GHOST = "👻"
EMOJI_ROBOT = "🤖"
EMOJI_TUX = "🐧"

# ── Symbols / objects ──────────────────────────────────────────────────────────
EMOJI_HEART = "❤️"
EMOJI_BROKEN_HEART = "💔"
EMOJI_SPARKLES = "✨"
EMOJI_100 = "💯"
EMOJI_CLOCK = "🕒"
EMOJI_HOURGLASS = "⏳"
EMOJI_LOCK = "🔒"
EMOJI_UNLOCK = "🔓"
EMOJI_KEY = "🔑"
EMOJI_BELL = "🔔"
EMOJI_BULB = "💡"
EMOJI_MAGIC = "🪄"
EMOJI_ROCKET = "🚀"
EMOJI_TROPHY = "🏆"
EMOJI_MEDAL = "🏅"
EMOJI_CROWN = "👑"
EMOJI_GIFT = "🎁"
EMOJI_CAKE = "🎂"
EMOJI_PIZZA = "🍕"
EMOJI_COFFEE = "☕"
EMOJI_SUN = "☀️"
EMOJI_MOON = "🌙"
EMOJI_CLOUD = "☁️"
EMOJI_SPEECH = "💬"
EMOJI_ENVELOPE = "✉️"
EMOJI_BOOK = "📖"
EMOJI_GEAR = "⚙️"
EMOJI_SHIELD = "🛡️"
EMOJI_SWORD = "⚔️"
EMOJI_CAT = "🐱"
EMOJI_DOG = "🐶"

# Map Discord-style shortcodes (without colons) to their Unicode character,
# e.g. UNIVERSAL_EMOJIS["fire"] == "🔥".
UNIVERSAL_EMOJIS: dict[str, str] = {
    name.removeprefix("EMOJI_").lower(): value
    for name, value in list(globals().items())
    if name.startswith("EMOJI_")
}

# Extra Discord shortcode aliases that don't match a constant name.
_EMOJI_ALIASES: dict[str, str] = {
    "+1": "thumbsup",
    "thumbs_up": "thumbsup",
    "-1": "thumbsdown",
    "thumbs_down": "thumbsdown",
    "ok": "ok_hand",
    "smiley": "smile",
    "laughing": "joy",
    "sunglasses": "cool",
    "tada": "party",
    "thinking_face": "thinking",
    "crying_face": "cry",
    "star": "favorite",
    "musical_note": "music",
    "notes": "music",
    "mag": "magic",
    "penguin": "tux",
}


def universal_emoji(shortcode: str) -> str | None:
    """Resolve ``"fire"`` or ``":fire:"`` to its Unicode emoji, or ``None``."""
    key = shortcode.strip().strip(":").lower()
    key = _EMOJI_ALIASES.get(key, key)
    return UNIVERSAL_EMOJIS.get(key)


__all__ = [
    *(name for name in list(globals()) if name.startswith("EMOJI_")),
    "UNIVERSAL_EMOJIS",
    "universal_emoji",
]
