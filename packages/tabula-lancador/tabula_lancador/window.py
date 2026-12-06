"""The full-screen launcher window."""

from __future__ import annotations

import math
import os
import pwd

from gi.repository import Atk, Gdk, GLib, Gtk

from . import acessibilidade, session
from .apps import App
from .i18n import _
from .runner import AppRunner, raise_window_of

MESSAGE_SECONDS = 8
TILE_SPACING = 48  # grid margin, left and right
TILE_MARGIN = 24  # the grid's margin on each side (style.css .grade)


def columns_for(count: int, tile_width: int, available: int) -> int:
    """At most the old rule (one row up to 4, else ceil(sqrt) up to 5), and never wider than the screen."""
    if count <= 0:
        return 1
    cap = count if count <= 4 else min(5, math.ceil(math.sqrt(count)))
    return min(cap, max(1, available // max(1, tile_width)))


def _primary_monitor() -> Gdk.Monitor | None:
    display = Gdk.Display.get_default()
    if display is None:
        return None
    return display.get_primary_monitor() or display.get_monitor(0)


def monitor_width() -> int:
    """The primary monitor's width in pixels (1024 when unknown)."""
    monitor = _primary_monitor()
    return monitor.get_geometry().width if monitor is not None else 1024


def docks() -> list[Gdk.Rectangle]:
    """Where the window manager's dock windows are, such as a docked Onboard.

    A hidden Onboard is not in the window manager's list, so it is not here.
    """
    screen = Gdk.Screen.get_default()
    stack = screen.get_window_stack() if screen is not None else None
    return [w.get_frame_extents() for w in stack or [] if w.get_type_hint() == Gdk.WindowTypeHint.DOCK]


def account_name() -> str:
    """This account's full name, as the login screen shows it, or its login name."""
    entry = pwd.getpwuid(os.getuid())
    return entry.pw_gecos.split(",")[0].strip() or entry.pw_name


def free_bottom(area: Gdk.Rectangle, docked: list[Gdk.Rectangle]) -> int:
    """The bottom of the area, raised above the docks along its bottom edge.

    Under xfwm4 the work area leaves out a docked Onboard only while no
    full-screen window (such as the launcher) is active, so the docks are
    looked at here too.
    """
    bottom = area.y + area.height
    for dock in docked:
        across = dock.x < area.x + area.width and dock.x + dock.width > area.x
        if across and area.y < dock.y < bottom <= dock.y + dock.height:
            bottom = dock.y
    return bottom


class Notice(Gtk.Window):
    """The launcher's message in a small window of its own, above other apps.

    While GCompris or Tux Paint is in front (both full screen), the launcher
    and its banner are behind it, but Super+Alt+S still works. The notice
    goes at the top middle of the screen: GCompris has its controls along
    the bottom, and Tux Paint its tools on the sides and its colors along the
    bottom, while the top middle is the activity or the drawing.
    """

    def __init__(self):
        super().__init__()
        self.get_style_context().add_class("tabula-lancador")
        self.set_decorated(False)
        # xfwm4 keeps notification windows above full-screen ones.
        self.set_type_hint(Gdk.WindowTypeHint.NOTIFICATION)
        self.set_keep_above(True)
        self.set_accept_focus(False)
        self.set_focus_on_map(False)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.label = Gtk.Label()
        self.label.get_style_context().add_class("aviso")
        self.label.set_line_wrap(True)
        # The same role as the banner, so screen readers announce it the same way.
        self.label.get_accessible().set_role(Atk.Role.NOTIFICATION)
        self.add(self.label)

    def show_text(self, text: str) -> None:
        """Shows the text at the top middle of the screen, as wide as it needs."""
        # Hidden first, so a second message is announced too.
        self.hide()
        self.label.set_text(text)
        self.label.get_accessible().set_name(text)
        self.label.show()
        monitor = _primary_monitor()
        area = monitor.get_geometry() if monitor is not None else Gdk.Rectangle()
        if monitor is None:
            area.width, area.height = 1024, 768
        # Measured without the size of an earlier, longer message.
        self.set_size_request(-1, -1)
        width = min(self.get_preferred_width()[1], area.width)
        height = self.get_preferred_height_for_width(width)[1]
        self.set_size_request(width, height)
        self.resize(width, height)
        self.move(area.x + (area.width - width) // 2, area.y)
        self.show()


class LauncherWindow(Gtk.ApplicationWindow):
    def __init__(self, application: Gtk.Application, apps: list[App], windowed: bool = False):
        super().__init__(application=application, title=_("Tabula Kids"))
        self.get_style_context().add_class("tabula-lancador")
        self._apps = apps
        self._tiles: dict[str, Gtk.Button] = {}
        self._open: set[str] = set()
        self._grid: Gtk.Grid | None = None
        self._runner = AppRunner(on_exit=self._app_exited)
        self._message_timeout = 0
        self.notice: Notice | None = None
        self.exit_allowed = False

        if not windowed:
            self.set_decorated(False)
            self.fullscreen()
        else:
            self.set_default_size(1024, 700)
        self.connect("delete-event", self._on_delete)
        self.connect("destroy", self._destroy_notice)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self._top_bar = self._build_top_bar()
        root.pack_start(self._top_bar, False, False, 0)
        self._holder = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        # Many apps, or large text with the dyslexia font, can make the tiles
        # taller than a 768-pixel screen: then they scroll, and tabbing to a
        # tile below the fold brings it into view (_show_focused_tile).
        self._scroller = Gtk.ScrolledWindow(can_focus=False)
        self._scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self._scroller.add(self._holder)
        self._scroller.get_child().set_shadow_type(Gtk.ShadowType.NONE)
        root.pack_start(self._scroller, True, True, 0)
        # The banner goes over the launcher, so the tiles do not move when it
        # comes and goes.
        overlay = Gtk.Overlay()
        overlay.add(root)
        overlay.add_overlay(self._build_message_area())
        self.add(overlay)
        self.rebuild_grid()

    # Layout

    def _small_button(self, icon_name: str, text: str, accessible_name: str) -> Gtk.Button:
        """A small top-bar button: an icon and a capital-letter label."""
        button = Gtk.Button()
        content = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        content.pack_start(Gtk.Image.new_from_icon_name(icon_name, Gtk.IconSize.LARGE_TOOLBAR), False, False, 0)
        content.pack_start(Gtk.Label(label=text), False, False, 0)
        button.add(content)
        button.get_accessible().set_name(accessible_name)
        return button

    def _build_top_bar(self) -> Gtk.Widget:
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        bar.get_style_context().add_class("barra")
        # The accessibility button is the rightmost control, so a child who
        # tabs past the tiles reaches SAIR first, as before it existed.
        self.a11y_button = None
        if acessibilidade.available():
            self.a11y_button = self._small_button(
                "preferences-desktop-accessibility", _("ACCESSIBILITY"), _("Accessibility (needs an adult's password)")
            )
            self.a11y_button.get_style_context().add_class("acessibilidade")
            self.a11y_button.connect("clicked", self._on_a11y_clicked)
            bar.pack_end(self.a11y_button, False, False, 0)
        self.exit_button = self._small_button("system-log-out", _("EXIT"), _("Exit (needs an adult's password)"))
        self.exit_button.get_style_context().add_class("sair")
        self.exit_button.connect("clicked", self._on_exit_clicked)
        bar.pack_end(self.exit_button, False, False, 0)
        return bar

    def rebuild_grid(self) -> None:
        """(Re)builds the tiles, for example after the text size changed."""
        focused = next((i for i, tile in self._tiles.items() if tile.has_focus()), None)
        if self._grid is not None:
            self._grid.destroy()
        self._tiles = {}
        grid = Gtk.Grid(column_homogeneous=True, row_homogeneous=True)
        grid.get_style_context().add_class("grade")
        grid.set_halign(Gtk.Align.CENTER)
        grid.set_valign(Gtk.Align.CENTER)
        grid.get_accessible().set_name(_("Apps"))
        grid.connect("set-focus-child", self._show_focused_tile)
        self._holder.pack_start(grid, True, True, 0)
        self._grid = grid
        if not self._apps:
            empty = Gtk.Label(label=_("No apps yet. Ask an adult to choose them in the school settings."))
            empty.set_line_wrap(True)
            grid.attach(empty, 0, 0, 1, 1)
            grid.show_all()
            return
        tiles = [self._build_tile(app) for app in self._apps]
        # GtkGrid lists its children newest first, and the screen reader reads
        # them in that order; attaching the last tile first keeps it the same
        # as the screen.
        for index in reversed(range(len(tiles))):
            grid.attach(tiles[index], index, 0, 1, 1)
        # Measured inside the window, so the launcher's CSS (margins included)
        # applies, and shown, since hidden children have no size; then placed
        # in rows.
        grid.show_all()
        width = max(tile.get_preferred_width()[1] for tile in tiles)
        columns = columns_for(len(tiles), width, monitor_width() - TILE_SPACING)
        for index, tile in enumerate(tiles):
            grid.child_set_property(tile, "left-attach", index % columns)
            grid.child_set_property(tile, "top-attach", index // columns)
        for app in self._apps:
            self._set_open(app.desktop_id, app.desktop_id in self._open)
        if focused in self._tiles:
            self._tiles[focused].grab_focus()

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
        # A dot under the label while the app is open (not color alone).
        indicator = Gtk.Label(label="●")
        indicator.get_style_context().add_class("indicador")
        indicator.set_no_show_all(True)
        box.pack_start(image, True, True, 0)
        box.pack_start(label, False, False, 0)
        box.pack_start(indicator, False, False, 0)
        button.add(box)
        accessible = button.get_accessible()
        accessible.set_name(app.accessible_name or app.label)
        accessible.set_description(app.description)
        button.indicator = indicator
        button.connect("clicked", self._on_tile_clicked, app)
        self._tiles[app.desktop_id] = button
        return button

    def _build_message_area(self) -> Gtk.Widget:
        # Never FILL: the overlay's window for it would take the clicks meant
        # for the tiles and buttons under it, pass-through or not.
        self._revealer = Gtk.Revealer(valign=Gtk.Align.END, transition_type=Gtk.RevealerTransitionType.SLIDE_UP)
        self._message = Gtk.Label()
        self._message.get_style_context().add_class("aviso")
        self._message.set_line_wrap(True)
        # Screen readers announce a notification when it appears.
        self._message.get_accessible().set_role(Atk.Role.NOTIFICATION)
        self._revealer.add(self._message)
        return self._revealer

    def _icon_size(self) -> int:
        monitor = _primary_monitor()
        height = monitor.get_geometry().height if monitor is not None else 768
        # kids-tile-icon: 112 px; a little smaller on 1024x768 and older screens.
        return 112 if height >= 720 else 96

    def _show_focused_tile(self, _grid: Gtk.Grid, tile: Gtk.Widget | None) -> None:
        if tile is None:
            return
        # The grid has no window of its own: the tile's place is already in
        # the scrolled area's coordinates. The margin keeps the focus ring in view.
        place = tile.get_allocation()
        self._scroller.get_vadjustment().clamp_page(place.y - TILE_MARGIN, place.y + place.height + TILE_MARGIN)

    def focus_first_tile(self) -> None:
        """Starts on the first tile, so a screen reader reads it first."""
        if self._apps and self._apps[0].desktop_id in self._tiles:
            self._tiles[self._apps[0].desktop_id].grab_focus()

    # Behaviour

    def _on_delete(self, *_args) -> bool:
        # Alt+F4 must not close the launcher; only the exit button does.
        return not self.exit_allowed

    def _set_open(self, desktop_id: str, is_open: bool) -> None:
        """Marks a tile as open (border, dot and "Open." for screen readers) or not."""
        if is_open:
            self._open.add(desktop_id)
        else:
            self._open.discard(desktop_id)
        tile = self._tiles.get(desktop_id)
        if tile is None:
            return
        app = next(a for a in self._apps if a.desktop_id == desktop_id)
        style = tile.get_style_context()
        if is_open:
            style.add_class("aberto")
            tile.indicator.show()
            description = f"{_('Open.')} {app.description}".strip()
        else:
            style.remove_class("aberto")
            tile.indicator.hide()
            description = app.description
        tile.get_accessible().set_description(description)

    def _on_tile_clicked(self, _button: Gtk.Button, app: App) -> None:
        pid = self._runner.running_pid(app)
        if pid is not None:
            raise_window_of(pid, Gtk.get_current_event_time())
            return
        if self._runner.launch(app):
            self._set_open(app.desktop_id, True)
        else:
            self.show_message(_("Could not open {app}. Ask an adult for help.").format(app=app.label))

    def _app_exited(self, desktop_id: str) -> None:
        self._set_open(desktop_id, False)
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

    def _on_a11y_clicked(self, _button: Gtk.Button) -> None:
        acessibilidade.request_access(self._a11y_answer)

    def _a11y_answer(self, allowed: bool) -> None:
        if not allowed:
            self.present()
            return
        from .dialog import AccessibilityDialog

        dialog = AccessibilityDialog(
            self,
            acessibilidade.read_state(),
            account=account_name(),
            live=session.is_live(),
            on_style=self.apply_state,
        )
        dialog.connect("response", self._a11y_closed)
        dialog.show_all()

    def _a11y_closed(self, dialog: Gtk.Dialog, _response: int) -> None:
        dialog.destroy()
        acessibilidade.revoke()
        self.present()

    def apply_state(self, state: acessibilidade.State) -> None:
        """Restyles the launcher for the accessibility state (contrast, text size, font)."""
        from . import main

        main.apply_variants(state)
        self.rebuild_grid()

    def in_front(self) -> bool:
        """Whether the window manager has the launcher in front, with the focus.

        Not is_active(): GTK reports the launcher inactive while Keybinder's
        key grab lasts, which is when Super+Alt+S is pressed.
        """
        gdk_window = self.get_window()
        return gdk_window is not None and bool(gdk_window.get_state() & Gdk.WindowState.FOCUSED)

    def docked_keyboard(self) -> bool:
        """Whether a docked Onboard covers the launcher's bottom edge (the launcher is full screen)."""
        place = self.get_window().get_frame_extents()
        return free_bottom(place, docks()) < place.y + place.height

    def _place_banner(self) -> None:
        """Along the bottom edge, or under the top bar when a docked Onboard covers that edge.

        Right above the dock the banner would cover the tiles' labels.
        """
        if self.docked_keyboard():
            self._revealer.set_valign(Gtk.Align.START)
            self._revealer.set_margin_top(self._top_bar.get_allocated_height())
            self._revealer.set_transition_type(Gtk.RevealerTransitionType.SLIDE_DOWN)
        else:
            self._revealer.set_valign(Gtk.Align.END)
            self._revealer.set_margin_top(0)
            self._revealer.set_transition_type(Gtk.RevealerTransitionType.SLIDE_UP)

    def show_message(self, text: str) -> None:
        # The banner while the launcher is in front, the notice over another
        # app. Only one of them at a time, so an older message does not stay
        # in view next to a newer one.
        if self.in_front():
            if self.notice is not None:
                self.notice.hide()
            self._message.set_text(text)
            self._message.get_accessible().set_name(text)
            if not self._revealer.get_reveal_child():
                self._place_banner()
            self._revealer.set_reveal_child(True)
        else:
            self._revealer.set_reveal_child(False)
            if self.notice is None:
                self.notice = Notice()
            self.notice.show_text(text)
        if self._message_timeout:
            GLib.source_remove(self._message_timeout)
        self._message_timeout = GLib.timeout_add_seconds(MESSAGE_SECONDS, self._hide_message)

    def _hide_message(self) -> bool:
        self._revealer.set_reveal_child(False)
        if self.notice is not None:
            self.notice.hide()
        self._message_timeout = 0
        return GLib.SOURCE_REMOVE

    def _destroy_notice(self, *_args) -> None:
        if self.notice is not None:
            self.notice.destroy()
            self.notice = None
