"""Command-line entry point."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")

from gi.repository import Gio, Gtk  # noqa: E402

from . import APP_ID, __version__, apps, config  # noqa: E402

STYLE_PATHS = (
    Path(os.environ.get("TABULA_LANCADOR_DATADIR", "/usr/share/tabula-lancador")) / "style.css",
    Path(__file__).resolve().parent.parent / "data" / "style.css",
)


def _load_css() -> None:
    for path in STYLE_PATHS:
        if path.is_file():
            provider = Gtk.CssProvider()
            provider.load_from_path(str(path))
            Gtk.StyleContext.add_provider_for_screen(
                Gtk.Window().get_screen(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )
            return


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tabula-lancador", description="Tabula kid launcher")
    parser.add_argument("--windowed", action="store_true", help="run in a normal window (for testing)")
    parser.add_argument("--config", help="read the app list from this file")
    parser.add_argument("--list", action="store_true", help="print the apps that would be shown and exit")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="tabula-lancador: %(levelname)s: %(message)s")
    resolved = apps.resolve(config.load(args.config))

    if args.list:
        for app in resolved:
            print(f"{app.label}\t{app.desktop_id}\t{' '.join(app.argv)}")
        return 0

    from .window import LauncherWindow

    application = Gtk.Application(application_id=APP_ID, flags=Gio.ApplicationFlags.FLAGS_NONE)
    state = {"window": None}

    def on_activate(app: Gtk.Application) -> None:
        if state["window"] is None:
            _load_css()
            state["window"] = LauncherWindow(app, resolved, windowed=args.windowed)
            state["window"].show_all()
        state["window"].present()

    application.connect("activate", on_activate)
    application.run([sys.argv[0]])
    window = state["window"]
    # Exit code 0 only when an adult chose to leave; anything else makes the
    # session script start the launcher again.
    return 0 if window is not None and window.exit_allowed else 1


if __name__ == "__main__":
    sys.exit(main())
