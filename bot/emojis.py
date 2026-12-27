"""Central registry of emoji used across the alpha bot.

Import from here instead of hard-coding emoji literals in cogs:

    from bot.emojis import EMOJI_MUSIC_PLAY, EMOJI_DANCE, EMOJI_TUX_PAT

Custom (server/application) emojis are defined once so their IDs stay in sync.
"""

from __future__ import annotations



# ── universale emojis ─────────────────────────────────────────────────
EMOJI_SUCCESS = "✅"
EMOJI_ERROR = "❌"
EMOJI_WARNING = "⚠️"
EMOJI_INFO = "ℹ️"
EMOJI_LOADING = "🔍"
EMOJI_QUEUE = "🎶"
EMOJI_MUSIC = "🎵"
EMOJI_VOLUME = "🔊"
EMOJI_FAVORITE = "⭐"
EMOJI_HISTORY = "📜"
EMOJI_RADIO = "📻"
EMOJI_PLAYLIST = "🎶"


# ── Custom emojis ────────────────────────────────────────────────────
# you must change this before running your bot for first time 
# check EMOJI_SETUP.md for more information

EMOJI_MUSIC_PLAY = "<a:musicplay:1485243787084042270>"
EMOJI_MUSIC_PAUSE = "<a:musicpause:1485244346386350111>"
EMOJI_MUSIC_STOP = "⏹️"
EMOJI_MUSIC_SHUFFLE = "<a:musicshuffle:1485245854548885626>"
EMOJI_MUSIC_LOOP = "<a:musicloop:1485246094505017515>"
EMOJI_MUSIC_VOL = "<a:musicvol:1485246400940867695>"
EMOJI_DANCE = "<a:dance:1584892281188524234>"
EMOJI_TUX_PAT = "<a:tuxpat:1584892610437185536>"


BOOT = "<:boot:1586616289713987734>"
GEAR = "<:gear:1586616291320529009>"
LINK = "<:link:1586616287696789576>"
STATISTIC_UP_ARROW = "<:statistic_up_arrow:1586616286102822924>"

__all__ = [
    "EMOJI_MUSIC_PLAY",
    "EMOJI_MUSIC_PAUSE",
    "EMOJI_MUSIC_STOP",
    "EMOJI_MUSIC_SHUFFLE",
    "EMOJI_MUSIC_LOOP",
    "EMOJI_MUSIC_VOL",
    "EMOJI_DANCE",
    "EMOJI_TUX_PAT",
    "EMOJI_SUCCESS",
    "EMOJI_ERROR",
    "EMOJI_WARNING",
    "EMOJI_INFO",
    "EMOJI_LOADING",
    "EMOJI_QUEUE",
    "EMOJI_MUSIC",
    "EMOJI_VOLUME",
    "EMOJI_FAVORITE",
    "EMOJI_HISTORY",
    "EMOJI_RADIO",
    "EMOJI_PLAYLIST",
    "LINK",
    "BOOT",
    "GEAR",
    "STATISTIC_UP_ARROW"
    
]
