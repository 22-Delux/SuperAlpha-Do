"""Central registry of emoji used across the alpha bot.

Split into two parts so cogs can choose whether they need an upload:

- :mod:`bot.emojis.universal` — plain Unicode emojis (no upload required).
  Use these by default; e.g. ``from bot.emojis.universal import EMOJI_FIRE``.
- :mod:`bot.emojis.custom` — uploaded application emoji IDs, loaded from the
  generated ``bot/emojis/emoji.py`` (produced by discord-emoji-store) when
  present, with legacy hardcoded IDs as fallback.
  e.g. ``from bot.emojis.custom import EMOJI_MUSIC_PLAY``.

Both parts are re-exported here, so existing imports keep working:

    from bot.emojis import EMOJI_MUSIC_PLAY, EMOJI_DANCE, EMOJI_TUX_PAT
"""

from __future__ import annotations

from . import custom, universal
from .custom import *  # noqa: F401,F403
from .custom import __all__ as _custom_all
from .universal import *  # noqa: F401,F403
from .universal import __all__ as _universal_all

__all__ = [*_universal_all, *_custom_all]
