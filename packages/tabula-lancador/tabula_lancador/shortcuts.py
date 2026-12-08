"""The keys the launcher takes in the kid session: Super+Alt+S turns the
screen reader on and off, and the volume keys change the volume.

The Infantil session has no Xfce shortcuts daemon and no panel, so the
launcher takes the keys itself: for the whole screen with Keybinder (so they
also work over GCompris), or only while the launcher has the focus when
Keybinder is missing. No password is asked and nothing is saved. A banner
says what happened to the screen reader; a bar shows the volume.

The live system's "Modo Infantil" runs the launcher inside Xfce, where the
panel's volume plugin already holds the volume keys. Keybinder then cannot
take them: the launcher binds them to its own window instead, and the panel
keeps handling them as in the adult session.
"""

from __future__ import annotations

import logging
from typing import Any

from gi.repository import Gtk

from . import acessibilidade, volume
from .i18n import _

log = logging.getLogger(__name__)

ACCELERATOR = "<Super><Alt>s"
VOLUME_KEYS = {"XF86AudioRaiseVolume": "up", "XF86AudioLowerVolume": "down", "XF86AudioMute": "mute"}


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


class _VolumeKey:
    """One press, one step; held down, the key repeats."""

    def __init__(self, window: Any, action: str):
        self._window = window
        self._action = action

    def __call__(self, *_args: Any) -> bool:
        level = volume.change(self._action)
        if level is not None:
            self._window.show_volume(level)
        return True


def bind_volume(window: Gtk.Window) -> str:
    """Binds the volume keys. Returns 'global', 'window' (some or all only in
    the launcher), or 'none' (no wpctl)."""
    if not volume.available():
        log.warning("wpctl is not installed; the volume keys do nothing")
        return "none"
    keys = {key: _VolumeKey(window, action) for key, action in VOLUME_KEYS.items()}
    window._volume_keys = keys  # keep them alive
    left = dict(keys)
    keybinder = _keybinder()
    if keybinder is not None:
        keybinder.init()
        left = {key: handler for key, handler in keys.items() if not keybinder.bind(key, handler)}
        if not left:
            return "global"
        log.warning("could not take %s for the whole screen; only in the launcher", ", ".join(left))
    group = Gtk.AccelGroup()
    for key, handler in left.items():
        keyval, modifiers = Gtk.accelerator_parse(key)
        group.connect(keyval, modifiers, Gtk.AccelFlags.VISIBLE, handler)
    window.add_accel_group(group)
    return "window"


def bind_all(window: Gtk.Window) -> dict[str, str]:
    """Binds every key the launcher takes (main.py, once the window is up).
    Returns how each one was bound, as the bind_* functions do."""
    return {"leitor": bind_screen_reader(window), "volume": bind_volume(window)}
