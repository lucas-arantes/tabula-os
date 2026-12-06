"""Leaving the kid session: asks for an adult's password, except when live.

The accessibility button (acessibilidade.py) asks the same way.
"""

from __future__ import annotations

import logging
import os
from collections.abc import Callable
from pathlib import Path

from gi.repository import GLib

log = logging.getLogger(__name__)

AUTHORIZE_HELPER = "/usr/libexec/tabula-lancador/autorizar-saida"


def is_live(cmdline_path: str | Path = "/proc/cmdline") -> bool:
    """True when running from the USB stick (try-before-install session)."""
    try:
        cmdline = Path(cmdline_path).read_text(encoding="utf-8")
    except OSError:
        return False
    return "boot=live" in cmdline.split()


def request_exit(on_result: Callable[[bool], None]) -> None:
    """Calls on_result(True) once leaving is allowed, without blocking the UI."""
    if is_live():
        on_result(True)
        return
    _pkexec_async(["pkexec", AUTHORIZE_HELPER], on_result)


def _pkexec_async(argv: list[str], on_result: Callable[[bool], None]) -> None:
    """Runs argv (a pkexec command) and calls on_result(exit code was 0) when it ends."""
    flags = GLib.SpawnFlags.SEARCH_PATH | GLib.SpawnFlags.DO_NOT_REAP_CHILD
    try:
        pid, *_ = GLib.spawn_async(argv, flags=flags)
    except GLib.Error as err:
        log.error("could not ask for authorization: %s", err.message)
        on_result(False)
        return

    def done(child: int, status: int) -> None:
        GLib.spawn_close_pid(child)
        on_result(os.waitstatus_to_exitcode(status) == 0)

    GLib.child_watch_add(GLib.PRIORITY_DEFAULT, int(pid), done)
