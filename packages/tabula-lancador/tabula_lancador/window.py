"""The full-screen launcher window."""

from __future__ import annotations

import math

from gi.repository import Gdk, GLib, Gtk

from . import session
from .apps import App
from .i18n import _
from .runner import AppRunner, raise_window_of

MESSAGE_SECONDS = 8


class LauncherWindow(Gtk.ApplicationWindow):
    def __init__(self, application: Gtk.Application, apps: list[App], windowed: bool = False):
        super().__init__(application=application, title=_("Tabula Kids"))
        self.get_style_context().add_class("tabula-lancador")
        self._apps = apps
        self._tiles: dict[str, Gtk.Button] = {}
        self._runner = AppRunner(on_exit=self._app_exited)
        self._message_timeout = 0
        self.exit_allowed = False

        if not windowed:
            self.set_decorated(False)
            self.fullscreen()
        else:
            self.set_default_size(1024, 700)
        self.connect("delete-event", self._on_delete)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        root.pack_start(self._build_top_bar(), False, False, 0)
        root.pack_start(self._build_grid(), True, True, 0)
        root.pack_end(self._build_message_area(), False, False, 0)
        self.add(root)

    # Layout

    def _build_top_bar(self) -> Gtk.Widget:
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        bar.get_style_context().add_class("barra")
        exit_button = Gtk.Button()
        exit_button.get_style_context().add_class("sair")
        content = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        content.pack_start(Gtk.Image.new_from_icon_name("system-log-out", Gtk.IconSize.LARGE_TOOLBAR), False, False, 0)
        content.pack_start(Gtk.Label(label=_("EXIT")), False, False, 0)
        exit_button.add(content)
        exit_button.get_accessible().set_name(_("Exit (needs an adult's password)"))
        exit_button.connect("clicked", self._on_exit_clicked)
        bar.pack_end(exit_button, False, False, 0)
        return bar

    def _build_grid(self) -> Gtk.Widget:
        grid = Gtk.Grid(column_homogeneous=True, row_homogeneous=True)
        grid.get_style_context().add_class("grade")
        grid.set_halign(Gtk.Align.CENTER)
        grid.set_valign(Gtk.Align.CENTER)
        count = len(self._apps)
        columns = max(1, count) if count <= 4 else min(5, math.ceil(math.sqrt(count)))
        for index, app in enumerate(self._apps):
            tile = self._build_tile(app)
            grid.attach(tile, index % columns, index // columns, 1, 1)
        if not self._apps:
            empty = Gtk.Label(label=_("No apps yet. Ask an adult to choose them in the school settings."))
            empty.set_line_wrap(True)
            grid.attach(empty, 0, 0, 1, 1)
        return grid

    def _build_tile(self, app: App) -> Gtk.Button:
        button = Gtk.Button()
        button.get_style_context().add_class("bloco")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        image = Gtk.Image()
        if app.icon is not None:
            image.set_from_gicon(app.icon, Gtk.IconSize.DIALOG)
        else:
            image.set_from_icon_name("application-x-executable", Gtk.IconSize.DIALOG)
        image.set_pixel_size(self._icon_size())
        label = Gtk.Label(label=app.label)
        label.get_style_context().add_class("rotulo")
        label.set_justify(Gtk.Justification.CENTER)
        label.set_line_wrap(True)
        box.pack_start(image, True, True, 0)
        box.pack_start(label, False, False, 0)
        button.add(box)
        button.get_accessible().set_name(app.label)
        button.connect("clicked", self._on_tile_clicked, app)
        self._tiles[app.desktop_id] = button
        return button

    def _build_message_area(self) -> Gtk.Widget:
        self._revealer = Gtk.Revealer(transition_type=Gtk.RevealerTransitionType.SLIDE_UP)
        self._message = Gtk.Label()
        self._message.get_style_context().add_class("aviso")
        self._message.set_line_wrap(True)
        self._revealer.add(self._message)
        return self._revealer

    def _icon_size(self) -> int:
        height = 768
        display = Gdk.Display.get_default()
        if display is not None:
            monitor = display.get_primary_monitor() or display.get_monitor(0)
            if monitor is not None:
                height = monitor.get_geometry().height
        # kids-tile-icon: 112 px; a little smaller on 1024x768 and older screens.
        return 112 if height >= 720 else 96

    # Behaviour

    def _on_delete(self, *_args) -> bool:
        # Alt+F4 must not close the launcher; only the exit button does.
        return not self.exit_allowed

    def _on_tile_clicked(self, _button: Gtk.Button, app: App) -> None:
        pid = self._runner.running_pid(app)
        if pid is not None:
            raise_window_of(pid, Gtk.get_current_event_time())
            return
        if self._runner.launch(app):
            self._tiles[app.desktop_id].get_style_context().add_class("aberto")
        else:
            self.show_message(_("Could not open {app}. Ask an adult for help.").format(app=app.label))

    def _app_exited(self, desktop_id: str) -> None:
        tile = self._tiles.get(desktop_id)
        if tile is not None:
            tile.get_style_context().remove_class("aberto")
        self.present()

    def _on_exit_clicked(self, _button: Gtk.Button) -> None:
        session.request_exit(self._exit_answer)

    def _exit_answer(self, allowed: bool) -> None:
        if not allowed:
            self.present()
            return
        self.exit_allowed = True
        self._runner.stop_all()
        self.get_application().quit()

    def show_message(self, text: str) -> None:
        self._message.set_text(text)
        self._revealer.set_reveal_child(True)
        if self._message_timeout:
            GLib.source_remove(self._message_timeout)
        self._message_timeout = GLib.timeout_add_seconds(MESSAGE_SECONDS, self._hide_message)

    def _hide_message(self) -> bool:
        self._revealer.set_reveal_child(False)
        self._message_timeout = 0
        return GLib.SOURCE_REMOVE
