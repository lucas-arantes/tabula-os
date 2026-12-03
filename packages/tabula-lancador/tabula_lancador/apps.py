"""Turns config entries into launchable apps using their .desktop files."""

from __future__ import annotations

import logging
import re
import shlex
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Any

from .config import AppEntry

log = logging.getLogger(__name__)

# Desktop Entry Specification field codes. The launcher never passes files
# or URLs, so all of them expand to nothing; "%%" is a literal percent sign.
_FIELD_CODE = re.compile(r"%(.)")


def _expand(match: re.Match[str]) -> str:
    return "%" if match.group(1) == "%" else ""


def exec_to_argv(commandline: str) -> list[str]:
    """Converts a desktop file Exec= value into an argv list."""
    argv = []
    for arg in shlex.split(commandline):
        expanded = _FIELD_CODE.sub(_expand, arg)
        if expanded or not _FIELD_CODE.fullmatch(arg):
            argv.append(expanded)
    return argv


def to_label(name: str) -> str:
    """Tile labels use capital letters (letra bastão), accents included."""
    return name.upper()


@dataclass
class App:
    desktop_id: str
    label: str
    icon: Any  # Gio.Icon, or None
    argv: list[str]


def _default_lookup(desktop_id: str) -> Any:
    from gi.repository import Gio

    # PyGObject raises instead of returning None when the app is not installed.
    try:
        return Gio.DesktopAppInfo.new(desktop_id)
    except TypeError:
        return None


def resolve(entries: Iterable[AppEntry], lookup: Callable[[str], Any] = _default_lookup) -> list[App]:
    """Returns the apps that are installed, in config order."""
    apps: list[App] = []
    for entry in entries:
        for desktop_id in entry.desktop_ids:
            info = lookup(desktop_id)
            if info is None:
                continue
            argv = exec_to_argv(info.get_commandline() or "")
            if not argv:
                log.warning("%s has no command to run", desktop_id)
                continue
            label = to_label(entry.label or info.get_name() or desktop_id)
            apps.append(App(desktop_id, label, info.get_icon(), argv))
            break
        else:
            log.warning("not installed: %s", " | ".join(entry.desktop_ids))
    return apps
