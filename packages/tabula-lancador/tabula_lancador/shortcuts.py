"""Super+Alt+S turns the screen reader on and off in the kid session.

The Infantil session has no Xfce shortcuts daemon, so the launcher takes the
key itself: for the whole screen with Keybinder (so it also works over
GCompris), or only while the launcher has the focus when Keybinder is missing.
No password is asked and nothing is saved. A banner says what happened.
"""

from __future__ import annotations

import logging
from typing import Any

from gi.repository import Gtk

from . import acessibilidade
from .i18n import _

log = logging.getLogger(__name__)

ACCELERATOR = "<Super><Alt>s"


def _keybinder() -> Any:
    """The Keybinder module, or None when gir1.2-keybinder-3.0 is not installed."""
    try:
        import gi

        gi.require_version("Keybinder", "3.0")
        from gi.repository import Keybinder
    except (ImportError, ValueError):
        return None
    return Keybinder


class _Toggle:
    """One press, one toggle: presses while the last one runs are ignored."""

    def __init__(self, window: Any):
        self._window = window
        self._busy = False

    def __call__(self, *_args: Any) -> bool:
        if not self._busy:
            self._busy = True
            acessibilidade.toggle_reader(self._done)
        return True

    def _done(self, reader_on: bool) -> None:
        self._busy = False
        if reader_on:
            self._window.show_message(_("Screen reader on. Press Super+Alt+S to turn it off."))
        else:
            self._window.show_message(_("Screen reader off."))


def bind_screen_reader(window: Gtk.Window) -> str:
    """Binds Super+Alt+S. Returns 'global', 'window', or 'none' (nothing to turn on)."""
    if not acessibilidade.available() or not acessibilidade.installed("leitor"):
        return "none"
    toggle = _Toggle(window)
    keybinder = _keybinder()
    if keybinder is not None:
        keybinder.init()
        if keybinder.bind(ACCELERATOR, toggle):
            window._screen_reader_toggle = toggle  # keep it alive
            return "global"
        log.warning("could not take %s for the whole screen; only in the launcher", ACCELERATOR)
    key, modifiers = Gtk.accelerator_parse(ACCELERATOR)
    group = Gtk.AccelGroup()
    group.connect(key, modifiers, Gtk.AccelFlags.VISIBLE, toggle)
    window.add_accel_group(group)
    window._screen_reader_toggle = toggle
    return "window"
