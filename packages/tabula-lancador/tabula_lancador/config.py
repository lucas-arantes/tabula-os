"""Reads the list of apps shown in the kid launcher.

File format, one app per line, in display order:

    app.desktop                      # show this app
    app.desktop | other.desktop      # first one that is installed wins
    app.desktop = DESENHAR           # custom tile label

Lines starting with "#" and blank lines are ignored. The administrator's
file in /etc wins over the default in /usr/share.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

log = logging.getLogger(__name__)

SYSTEM_CONFIG = Path("/etc/tabula/infantil/aplicativos.conf")
DEFAULT_CONFIG = Path("/usr/share/tabula/infantil/aplicativos.conf")


@dataclass(frozen=True)
class AppEntry:
    desktop_ids: tuple[str, ...]
    label: str | None = None


def _valid_desktop_id(value: str) -> bool:
    return value.endswith(".desktop") and "/" not in value and len(value) > len(".desktop")


def parse(text: str) -> list[AppEntry]:
    entries: list[AppEntry] = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        ids_part, _, label = line.partition("=")
        ids = tuple(part.strip() for part in ids_part.split("|") if part.strip())
        bad = [i for i in ids if not _valid_desktop_id(i)]
        if not ids or bad:
            log.warning("line %d ignored: expected app.desktop entries, got %r", lineno, raw)
            continue
        entries.append(AppEntry(ids, label.strip() or None))
    return entries


def find_config(override: str | Path | None = None) -> Path | None:
    candidates = [Path(override)] if override else [SYSTEM_CONFIG, DEFAULT_CONFIG]
    for path in candidates:
        if path.is_file():
            return path
    return None


def load(override: str | Path | None = None) -> list[AppEntry]:
    path = find_config(override)
    if path is None:
        log.warning("no app list found")
        return []
    return parse(path.read_text(encoding="utf-8"))
