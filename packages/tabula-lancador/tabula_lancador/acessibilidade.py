"""Accessibility in the kid session, through tabula-acessibilidade (optional).

What is on comes from ``tabula-acessibilidade estado``. The accessibility
button needs an adult's password: polkit keeps it for a few minutes
(auth_admin_keep) and revoke() forgets it when the dialog closes. A choice
applies now, for this session, and is also saved for the logged-in account
through the helper, which runs tabula-acessibilidade-aplicar. On the USB stick
nothing is saved and no password is asked.
"""

from __future__ import annotations

import logging
import os
import shutil
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from gi.repository import GLib

from . import session

log = logging.getLogger(__name__)

TOOL = "/usr/bin/tabula-acessibilidade"
HELPER = "/usr/libexec/tabula-lancador/acessibilidade"
# Keep equal to tabula-acessibilidade (tests/acessibilidade checks it).
FEATURES = ("leitor", "teclado", "contraste", "texto-grande", "dislexia")
KEYS = {
    "LEITOR": "reader",
    "TECLADO": "keyboard",
    "CONTRASTE": "contrast",
    "TEXTO_GRANDE": "large_text",
    "DISLEXIA": "dyslexia",
}
DYSLEXIA_FONTS = Path("/usr/share/fonts/opentype/opendyslexic")


@dataclass(frozen=True)
class State:
    reader: bool = False
    keyboard: bool = False
    contrast: bool = False
    large_text: bool = False
    dyslexia: bool = False


def feature_attr(feature: str) -> str:
    """The State field of a feature: 'texto-grande' -> 'large_text'."""
    return KEYS[feature.upper().replace("-", "_")]


def parse_state(text: str) -> State:
    """Reads 'KEY=sim' lines; only an exact line turns a feature on."""
    on = {}
    for line in text.split("\n"):
        key, _, value = line.partition("=")
        if key in KEYS and value == "sim":
            on[KEYS[key]] = True
    return State(**on)


def read_state(run: Callable[..., subprocess.CompletedProcess] = subprocess.run) -> State:
    """What is on in this session, or nothing on when that cannot be told."""
    try:
        result = run([TOOL, "estado"], capture_output=True, text=True, timeout=5, check=False)
    except (OSError, subprocess.SubprocessError) as err:
        log.info("accessibility state unknown: %s", err)
        return State()
    if result.returncode != 0:
        return State()
    return parse_state(result.stdout)


def available() -> bool:
    return os.access(TOOL, os.X_OK)


def installed(feature: str) -> bool:
    if feature == "leitor":
        return shutil.which("orca") is not None
    if feature == "teclado":
        return shutil.which("onboard") is not None
    if feature == "dislexia":
        return DYSLEXIA_FONTS.is_dir()
    return True


def request_access(on_result: Callable[[bool], None]) -> None:
    """Asks for an adult's password (none on the USB stick); on_result(allowed)."""
    if session.is_live():
        on_result(True)
        return
    session._pkexec_async(["pkexec", HELPER, "verificar"], on_result)


def save(feature: str, on: bool, on_result: Callable[[bool], None]) -> None:
    """Saves the choice for the logged-in account; on_result(saved). Nothing is saved when live."""
    if feature not in FEATURES:
        raise ValueError(f"unknown accessibility feature: {feature!r}")
    if session.is_live():
        on_result(True)
        return
    session._pkexec_async(["pkexec", HELPER, "definir", feature, "ligar" if on else "desligar"], on_result)


def _spawn(argv: list[str], on_exit: Callable[[], None] | None = None) -> bool:
    """Starts argv without waiting. on_exit, if given, runs when it ends."""
    flags = GLib.SpawnFlags.SEARCH_PATH
    if on_exit is not None:
        flags |= GLib.SpawnFlags.DO_NOT_REAP_CHILD
    try:
        pid, *_ = GLib.spawn_async(argv, flags=flags)
    except GLib.Error as err:
        log.warning("could not run %s: %s", argv[0], err.message)
        return False
    if on_exit is not None:

        def done(child: int, _status: int) -> None:
            GLib.spawn_close_pid(child)
            on_exit()

        GLib.child_watch_add(GLib.PRIORITY_DEFAULT, int(pid), done)
    return True


def switch_now(feature: str, on: bool) -> None:
    """Turns a feature on or off in this session only."""
    if feature not in FEATURES:
        raise ValueError(f"unknown accessibility feature: {feature!r}")
    _spawn([TOOL, "ligar" if on else "desligar", feature])


def toggle_reader(on_done: Callable[[bool], None]) -> None:
    """Turns the screen reader on or off, then calls on_done(reader is on)."""
    if not _spawn([TOOL, "alternar", "leitor"], lambda: on_done(read_state().reader)):
        on_done(read_state().reader)


def revoke() -> None:
    """Forgets the adult's password that polkit kept (auth_admin_keep)."""
    _spawn(["pkcheck", "--revoke-temp"])
