"""The volume keys in the kid session.

In the adult session the Xfce panel's volume plugin takes the volume keys.
The Infantil session has no panel, so the launcher takes them (shortcuts.py)
and changes the default output with wpctl, WirePlumber's command-line tool
(PipeWire and WirePlumber are Debian 13's sound server; tabula-base depends on
pipewire-audio). The steps are 5 %, as in the panel, on the same scale as the
panel and pavucontrol. The volume never goes above 100 %: above it PipeWire
amplifies, and the sound distorts and gets louder than the computer's own
maximum.
"""

from __future__ import annotations

import logging
import re
import shutil
import subprocess
from dataclasses import dataclass

log = logging.getLogger(__name__)

WPCTL = "wpctl"
SINK = "@DEFAULT_AUDIO_SINK@"
STEP = 5  # percent
LIMIT = "1.0"  # 100 %
TIMEOUT = 2  # seconds for each wpctl call, so a stuck sound server cannot freeze the launcher

ACTIONS = ("up", "down", "mute")

_VOLUME = re.compile(r"^Volume:\s*(\d+(?:\.\d+)?)(\s*\[MUTED\])?\s*$", re.MULTILINE)


@dataclass(frozen=True)
class Level:
    percent: int
    muted: bool


def available() -> bool:
    return shutil.which(WPCTL) is not None


def parse(output: str) -> Level | None:
    """Reads 'Volume: 0.45' or 'Volume: 0.45 [MUTED]' (wpctl get-volume)."""
    match = _VOLUME.search(output)
    if match is None:
        return None
    return Level(round(float(match.group(1)) * 100), bool(match.group(2)))


def commands(action: str) -> list[list[str]]:
    """The wpctl calls for a volume key. Turning the volume up also turns the sound back on."""
    if action == "up":
        return [
            [WPCTL, "set-mute", SINK, "0"],
            [WPCTL, "set-volume", "-l", LIMIT, SINK, f"{STEP}%+"],
        ]
    if action == "down":
        return [[WPCTL, "set-volume", "-l", LIMIT, SINK, f"{STEP}%-"]]
    if action == "mute":
        return [[WPCTL, "set-mute", SINK, "toggle"]]
    raise ValueError(action)


def change(action: str) -> Level | None:
    """Applies a volume key and returns the new level, or None when there is no sound server or output."""
    try:
        for argv in commands(action):
            subprocess.run(argv, check=True, timeout=TIMEOUT, capture_output=True)
        result = subprocess.run(
            [WPCTL, "get-volume", SINK], check=True, timeout=TIMEOUT, capture_output=True, text=True
        )
    except (OSError, subprocess.SubprocessError) as err:
        log.warning("could not change the volume: %s", err)
        return None
    return parse(result.stdout)


def icon_name(level: Level) -> str:
    if level.muted or level.percent == 0:
        return "audio-volume-muted"
    if level.percent < 34:
        return "audio-volume-low"
    if level.percent < 67:
        return "audio-volume-medium"
    return "audio-volume-high"
