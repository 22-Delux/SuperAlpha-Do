"""Custom (uploaded) Discord application emojis — require the emoji IDs to exist.

The preferred source is the generated ``emoji.py`` from the discord-emoji-store
repo. Copy the application's generated module to ``bot/emojis/emoji.py`` and its
constants (e.g. ``LINK``, ``GEAR``, ``STATISTIC_UP_ARROW``) are re-exported from
this module, and matching ``EMOJI_*`` constants are updated to those IDs.

If ``bot/emojis/emoji.py`` is not present, the legacy hardcoded ``EMOJI_*``
fallbacks below are used. If an emoji is not uploaded to the bot's application,
Discord displays the raw ``<a:name:id>`` markup instead of an image — prefer
:mod:`bot.emojis.universal` when no upload is available.
"""

from __future__ import annotations

import re

# ── Fallback: hardcoded emojis (used when no generated emoji.py) ───────────────
MUSIC_PLAY = "<a:music_play:1587155817990324234>"
MUSIC_PAUSE = "<:music_pause:1587155811908722708>"
MUSIC_STOP = "<:music_stop:1587155825992925287>"
MUSIC_SHUFFLE = "<a:music_shuffle:1587155823124156586>"
MUSIC_LOOP = "<a:music_loop:1587155807777202279>"
MUSIC_VOL = "<a:music_vol:1587155829906210886>"
EMOJI_DANCE = "<a:dance:1584892281188524234>"
EMOJI_TUX_PAT = "<a:tuxpat:1584892610437185536>"

# ── Fallback: uploaded application emojis used by cogs ─────────────────────────
BOOT = "<:boot:1586616289713987734>"
GEAR = "<:gear:1586616291320529009>"
LINK = "<:link:1586616287696789576>"
STATISTIC_UP_ARROW = "<:statistic_up_arrow:1586616286102822924>"

_CUSTOM_EMOJI_RE = re.compile(r"<a?:(\w+):\d+>")


def _discord_name(markup: str) -> str | None:
    """Return the lowercase Discord emoji name from ``<a:name:id>`` markup."""
    match = _CUSTOM_EMOJI_RE.fullmatch(markup)
    return match.group(1).lower() if match else None


# Generated emoji.py from discord-emoji-store (optional; copied into bot/emojis/).
try:
    from . import emoji as _generated
except ImportError:
    _generated = None

GENERATED_EMOJIS: dict[str, str] = {}
if _generated is not None:
    for const_name, value in vars(_generated).items():
        if const_name.isupper() and isinstance(value, str) and _discord_name(value):
            GENERATED_EMOJIS[const_name] = value
            globals().setdefault(const_name, value)

# Map Discord emoji names (without colons) to their custom emoji markup,
# e.g. CUSTOM_EMOJIS["music_play"] == "<a:music_play:1587155817990324234>".
CUSTOM_EMOJIS: dict[str, str] = {}
for const_name, value in list(globals().items()):
    if const_name.isupper() and isinstance(value, str):
        emoji_name = _discord_name(value)
        if emoji_name:
            CUSTOM_EMOJIS[emoji_name] = value

# Generated application IDs take precedence over fallback IDs for the same emoji.
for value in GENERATED_EMOJIS.values():
    emoji_name = _discord_name(value)
    if not emoji_name:
        continue
    previous = CUSTOM_EMOJIS.get(emoji_name)
    if previous is not None:
        for const_name, const_value in list(globals().items()):
            if const_name.isupper() and const_value == previous:
                globals()[const_name] = value
    CUSTOM_EMOJIS[emoji_name] = value


# Keep legacy EMOJI_MUSIC_* names pointing at the same uploaded emojis.
for _legacy, _plain in (
    ("EMOJI_MUSIC_PLAY", "MUSIC_PLAY"),
    ("EMOJI_MUSIC_PAUSE", "MUSIC_PAUSE"),
    ("EMOJI_MUSIC_STOP", "MUSIC_STOP"),
    ("EMOJI_MUSIC_SHUFFLE", "MUSIC_SHUFFLE"),
    ("EMOJI_MUSIC_LOOP", "MUSIC_LOOP"),
    ("EMOJI_MUSIC_VOL", "MUSIC_VOL"),
):
    globals()[_legacy] = globals()[_plain]


def custom_emoji(name: str) -> str | None:
    """Resolve ``"musicplay"`` or ``":musicplay:"`` to custom emoji markup, or ``None``."""
    return CUSTOM_EMOJIS.get(name.strip().strip(":").lower())


__all__ = [
    *(name for name, value in list(globals().items())
      if name.isupper() and isinstance(value, str) and _discord_name(value)),
    "GENERATED_EMOJIS",
    "CUSTOM_EMOJIS",
    "custom_emoji",
]
