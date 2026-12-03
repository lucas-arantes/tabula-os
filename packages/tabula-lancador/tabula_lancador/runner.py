"""Starts apps, remembers which ones are running and stops them on exit."""

from __future__ import annotations

import logging
import os
import signal
from collections.abc import Callable

from gi.repository import GLib

from .apps import App

log = logging.getLogger(__name__)


class AppRunner:
    def __init__(self, on_exit: Callable[[str], None]):
        self._on_exit = on_exit
        self._running: dict[str, int] = {}

    def pid(self, desktop_id: str) -> int | None:
        return self._running.get(desktop_id)

    def launch(self, app: App) -> bool:
        if app.desktop_id in self._running:
            return True
        flags = GLib.SpawnFlags.SEARCH_PATH | GLib.SpawnFlags.DO_NOT_REAP_CHILD
        try:
            pid, *_ = GLib.spawn_async(app.argv, flags=flags)
        except GLib.Error as err:
            log.error("could not start %s: %s", app.desktop_id, err.message)
            return False
        pid = int(pid)
        self._running[app.desktop_id] = pid
        GLib.child_watch_add(GLib.PRIORITY_DEFAULT, pid, self._exited, app.desktop_id)
        return True

    def _exited(self, pid: int, _status: int, desktop_id: str) -> None:
        GLib.spawn_close_pid(pid)
        self._running.pop(desktop_id, None)
        self._on_exit(desktop_id)

    def stop_all(self) -> None:
        for pid in self._running.values():
            try:
                os.kill(pid, signal.SIGTERM)
            except ProcessLookupError:
                pass


def raise_window_of(pid: int, timestamp: int) -> bool:
    """Brings an app's window to the front. Needs libwnck (optional)."""
    try:
        import gi

        gi.require_version("Wnck", "3.0")
        from gi.repository import Wnck
    except (ImportError, ValueError):
        return False
    screen = Wnck.Screen.get_default()
    if screen is None:
        return False
    screen.force_update()
    for window in screen.get_windows():
        if window.get_pid() == pid:
            window.activate(timestamp)
            return True
    return False
