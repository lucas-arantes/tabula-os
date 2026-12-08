"""The full-screen launcher window."""

from __future__ import annotations

import math
import os
import pwd

from gi.repository import Atk, Gdk, GLib, Gtk, Pango

from . import acessibilidade, session, volume
from .apps import App
from .i18n import _
from .runner import AppRunner, raise_window_of

MESSAGE_SECONDS = 8
VOLUME_SECONDS = 2
TILE_SPACING = 48  # the grid's margins, left and right or top and bottom
TILE_MARGIN = 24  # the grid's margin on each side (style.css .grade)
# A tile's size in style.css (.bloco), and the space between its icon and label.
TILE_CSS = {"min-width": 216, "min-height": 216, "padding": 20, "margin": 16, "border-radius": 28}
TILE_BOX_SPACING = 16
# When the tiles do not fit the screen (many apps, larger text, the dyslexia
# font) they shrink, icon and label included, but never below this: labels of
# at least 17 px (21 px with larger text) and icons of at least 64 px. Below
# that they scroll instead.
MIN_TILE_SCALE = 0.7
MIN_ICON = 64  # kids-target-min


def max_columns(count: int) -> int:
    """The most columns for count tiles: one row up to 4, else ceil(sqrt) up to 5."""
    if count <= 4:
        return max(1, count)
    return min(5, math.ceil(math.sqrt(count)))


def tile_layout(
    count: int, tile_width: int, tile_height: int, width: int, height: int, smallest: float = MIN_TILE_SCALE
) -> tuple[int, float]:
    """Columns, and how much to shrink the tiles (1.0: not at all) so that all
    of them fit in width x height.

    The layout that needs the least shrinking wins; on a tie, the one with
    more columns. The tiles never shrink below smallest: then they fit
    across, in as many columns as can, and scroll down.
    """
    if count <= 0:
        return 1, 1.0
    smallest = min(smallest, 1.0)

    def fit(columns: int) -> tuple[float, float]:
        """The scale at which all tiles fit, and the one at which a row fits across."""
        rows = math.ceil(count / columns)
        across = width / (columns * tile_width) if tile_width > 0 else math.inf
        down = height / (rows * tile_height) if tile_height > 0 else math.inf
        return min(1.0, across, down), min(1.0, across)

    best_columns, best = 1, -1.0
    for columns in range(max_columns(count), 0, -1):
        scale = fit(columns)[0]
        if scale > best:
            best_columns, best = columns, scale
    if best >= smallest:
        return best_columns, best
    across = next((c for c in range(max_columns(count), 0, -1) if fit(c)[1] >= smallest), 1)
    return across, smallest


def tile_style(scale: float) -> Gtk.CssProvider:
    """A tile's size (TILE_CSS) times scale, for that tile's own style."""
    rules = " ".join(f"{name}: {round(size * scale)}px;" for name, size in TILE_CSS.items())
    provider = Gtk.CssProvider()
    provider.load_from_data(f".bloco {{ {rules} }}".encode())
    return provider


def _primary_monitor() -> Gdk.Monitor | None:
    display = Gdk.Display.get_default()
    if display is None:
        return None
    return display.get_primary_monitor() or display.get_monitor(0)


def monitor_width() -> int:
    """The primary monitor's width in pixels (1024 when unknown)."""
    monitor = _primary_monitor()
    return monitor.get_geometry().width if monitor is not None else 1024


def monitor_height() -> int:
    """The primary monitor's height in pixels (768 when unknown)."""
    monitor = _primary_monitor()
    return monitor.get_geometry().height if monitor is not None else 768


def monitor_area() -> Gdk.Rectangle:
    """Where the primary monitor is, monitor_width x monitor_height in size."""
    monitor = _primary_monitor()
    area = monitor.get_geometry() if monitor is not None else Gdk.Rectangle()
    area.width, area.height = monitor_width(), monitor_height()
    return area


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


def covered_bottom(area: Gdk.Rectangle, docked: list[Gdk.Rectangle]) -> int:
    """How many pixels of the area's bottom the docks along that edge cover."""
    return area.y + area.height - free_bottom(area, docked)


def tile_room(area: Gdk.Rectangle, docked: list[Gdk.Rectangle], bar_height: int) -> tuple[int, int]:
    """The room for the tiles of a launcher full screen on the area.

    That is the area less the top bar, the grid's margins and the docks
    along its bottom edge, such as a docked Onboard: xfwm4 leaves a
    full-screen window under the dock, so tiles fitted to the whole screen
    would have their bottom row under the keyboard.
    """
    height = area.height - covered_bottom(area, docked) - bar_height - TILE_SPACING
    return area.width - TILE_SPACING, height


def _wnck_screen():
    """libwnck's screen, to hear when windows come, go or change size; None without libwnck (optional)."""
    try:
        import gi

        gi.require_version("Wnck", "3.0")
        from gi.repository import Wnck
    except (ImportError, ValueError):
        return None
    return Wnck.Screen.get_default()


def _is_dock(wnck_window) -> bool:
    from gi.repository import Wnck

    return wnck_window.get_window_type() == Wnck.WindowType.DOCK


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


class VolumeIndicator(Gtk.Window):
    """The volume after a volume key: a speaker, a bar and the percentage.

    A small window of its own at the top middle of the screen, like the
    Notice, so it shows over GCompris and Tux Paint as well as over the
    launcher, without moving the launcher's banner. Children who cannot read
    yet see the bar grow and shrink, and the crossed-out speaker when the
    sound is off. A held key repeats: the window changes in place.

    Not a desktop notification: xfce4-notifyd can draw a level bar too, but
    it would be one more daemon in a session built to have none, and it would
    also show other programs' notifications to the children.
    """

    BAR_WIDTH = 240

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
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        box.get_style_context().add_class("aviso")
        box.get_style_context().add_class("volume")
        self.icon = Gtk.Image()
        self.icon.set_pixel_size(48)
        self.bar = Gtk.LevelBar(min_value=0, max_value=100)
        for name in (Gtk.LEVEL_BAR_OFFSET_LOW, Gtk.LEVEL_BAR_OFFSET_HIGH, Gtk.LEVEL_BAR_OFFSET_FULL):
            self.bar.remove_offset_value(name)
        self.bar.set_size_request(self.BAR_WIDTH, -1)
        self.bar.set_valign(Gtk.Align.CENTER)
        self.label = Gtk.Label(xalign=0)
        # The same role as the banner, so screen readers announce it the same way.
        self.label.get_accessible().set_role(Atk.Role.NOTIFICATION)
        box.pack_start(self.icon, False, False, 0)
        box.pack_start(self.bar, False, False, 0)
        box.pack_start(self.label, False, False, 0)
        box.show_all()
        self.add(box)
        self._timeout = 0
        self.connect("destroy", self._on_destroy)

    def show_level(self, level: volume.Level) -> None:
        if level.muted:
            text = _("Sound off.")
            self.label.set_text(_("SOUND OFF"))
        else:
            text = _("Volume: {percent}%").format(percent=level.percent)
            self.label.set_text(f"{level.percent}%")
        self.label.get_accessible().set_name(text)
        # As wide for "5%" as for "100%" or the sound-off label, in the
        # current font (larger text can change it): the window does not jump
        # while a key is held.
        widest = max(self.label.create_pango_layout(t).get_pixel_size()[0] for t in ("100%", _("SOUND OFF")))
        self.label.set_size_request(widest, -1)
        self.icon.set_from_icon_name(volume.icon_name(level), Gtk.IconSize.DIALOG)
        self.bar.set_value(0 if level.muted else min(level.percent, 100))
        monitor = _primary_monitor()
        area = monitor.get_geometry() if monitor is not None else Gdk.Rectangle()
        if monitor is None:
            area.width, area.height = 1024, 768
        width = self.get_preferred_width()[1]
        # A window keeps its size unless told otherwise: resized, it also
        # shrinks back after larger text is turned off, and stays centred.
        self.resize(width, self.get_preferred_height_for_width(width)[1])
        self.move(area.x + (area.width - width) // 2, area.y)
        self.show()
        if self._timeout:
            GLib.source_remove(self._timeout)
        self._timeout = GLib.timeout_add_seconds(VOLUME_SECONDS, self._hide)

    def _hide(self) -> bool:
        self.hide()
        self._timeout = 0
        return GLib.SOURCE_REMOVE

    def _on_destroy(self, *_args) -> None:
        if self._timeout:
            GLib.source_remove(self._timeout)
            self._timeout = 0


class LauncherWindow(Gtk.ApplicationWindow):
    def __init__(self, application: Gtk.Application, apps: list[App], windowed: bool = False):
        super().__init__(application=application, title=_("Tabula Kids"))
        self.get_style_context().add_class("tabula-lancador")
        self._apps = apps
        self._tiles: dict[str, Gtk.Button] = {}
        self._open: set[str] = set()
        self._grid: Gtk.Grid | None = None
        # How much the tiles shrank to fit the screen, the top bar's height
        # they were fitted under, the room they were fitted in, and the
        # tiles' size and columns there (rebuild_grid).
        self.tile_scale = 1.0
        self._fit_bar_height = 0
        self._fit_room = (0, 0)
        self._fit_tile_size: tuple[int, int] | None = None
        self._fit_columns = 1
        self._refit = 0
        # The libwnck signals the launcher listens to for docks (_watch_docks).
        self._wnck_handlers: list[tuple[object, int]] = []
        # The accessibility dialog while it is open: it too moves above a dock.
        self.a11y_dialog = None
        self._runner = AppRunner(on_exit=self._app_exited)
        self._message_timeout = 0
        self.notice: Notice | None = None
        self.volume_indicator: VolumeIndicator | None = None
        self.exit_allowed = False

        if not windowed:
            self.set_decorated(False)
            self.fullscreen()
        else:
            self.set_default_size(1024, 700)
        self.connect("delete-event", self._on_delete)
        self.connect("destroy", self._on_destroy)
        # Back in front (a game closed, the accessibility dialog closed):
        # Onboard may have docked or gone meanwhile.
        self.connect("window-state-event", self._on_window_state)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self._top_bar = self._build_top_bar()
        self._top_bar.connect("size-allocate", self._top_bar_allocated)
        root.pack_start(self._top_bar, False, False, 0)
        self._holder = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        # The tiles shrink to fit the screen (rebuild_grid). Only when they
        # would have to shrink below MIN_TILE_SCALE (many apps) do they
        # scroll, and tabbing to a tile below the fold brings it into view
        # (_show_focused_tile).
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
        # Shown now, so rebuild_grid can measure its height.
        self._top_bar.show_all()
        self.rebuild_grid()
        self._watch_docks()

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

    def rebuild_grid(self, bar_height: int | None = None) -> None:
        """(Re)builds the tiles, for example after the text size changed.

        bar_height: the top bar's height, when known better than by asking it.
        """
        if bar_height is None:
            bar_height = self._top_bar.get_preferred_height()[1]
        # The room for the tiles: the screen less the top bar, the grid's
        # margins and a docked Onboard. The tiles stay above the dock, where
        # a child can reach them, and are centered in the room left there.
        area, docked = monitor_area(), docks()
        self._scroller.set_margin_bottom(covered_bottom(area, docked))
        room_width, room_height = tile_room(area, docked, bar_height)
        self._fit_bar_height = bar_height
        self._fit_room = (room_width, room_height)
        self._fit_tile_size = None
        # The window's focus widget, not has_focus(): a refit can come while
        # another window is in front (a game, the accessibility dialog), and
        # the launcher must come back to the tile it was on.
        focus = self.get_focus()
        focused = next((i for i, tile in self._tiles.items() if tile is focus), None)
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
        # Tiles a little too big are built again smaller (the size of their
        # text depends on the fonts, so they are measured each time); the
        # last try shrinks no more.
        scale = 1.0
        for tries_left in reversed(range(4)):
            tiles = self._fill_grid(scale)
            width, height = self._tile_size(tiles)
            smallest = MIN_TILE_SCALE / scale if tries_left else 1.0
            columns, factor = tile_layout(len(tiles), width, height, room_width, room_height, smallest)
            if factor >= 1:
                break
            scale = max(MIN_TILE_SCALE, math.floor(scale * factor * 100) / 100)
        self.tile_scale = scale
        self._fit_tile_size = (width, height)
        self._fit_columns = columns
        for index, tile in enumerate(tiles):
            grid.child_set_property(tile, "left-attach", index % columns)
            grid.child_set_property(tile, "top-attach", index // columns)
        for app in self._apps:
            self._set_open(app.desktop_id, app.desktop_id in self._open)
        if focused in self._tiles:
            self._tiles[focused].grab_focus()

    def _top_bar_allocated(self, bar: Gtk.Widget, _allocation: Gdk.Rectangle) -> None:
        # Right after a restyle (apply_state) GTK still gives the top bar its
        # old height: its new one is known once it is laid out. If the tiles
        # were fitted under another height, they are fitted again.
        if bar.get_allocated_height() != self._fit_bar_height:
            self.queue_refit()

    def queue_refit(self, *_args) -> None:
        """Fits the tiles again soon, if the top bar or the room around a dock changed.

        Once for several calls in a row, and nothing is rebuilt when nothing
        changed, so a rebuild never sets off another.
        """
        if not self._refit:
            self._refit = GLib.idle_add(self._refit_tiles)

    def _refit_tiles(self) -> bool:
        self._refit = 0
        # The top bar's height as laid out, once it is; before that, the one
        # the tiles were fitted under.
        laid_out = self._top_bar.get_allocated_height()
        height = laid_out if self._top_bar.get_mapped() else self._fit_bar_height
        area, docked = monitor_area(), docks()
        room = tile_room(area, docked, height)
        if height != self._fit_bar_height:
            self.rebuild_grid(bar_height=height)
        elif room != self._fit_room:
            if self._same_layout(room):
                # Only the dock changed, and the tiles keep their size and
                # columns: they move to the middle of the new room, and the
                # tile with the focus stays the same widget.
                self._scroller.set_margin_bottom(covered_bottom(area, docked))
                self._fit_room = room
            else:
                self.rebuild_grid(bar_height=height)
        return GLib.SOURCE_REMOVE

    def _same_layout(self, room: tuple[int, int]) -> bool:
        """Whether full-size tiles would keep their columns, unshrunk, in this room.

        Shrunk tiles are always built again: they may grow or have to shrink more.
        """
        if self._fit_tile_size is None or self.tile_scale < 1:
            return False
        width, height = self._fit_tile_size
        return tile_layout(len(self._apps), width, height, *room) == (self._fit_columns, 1.0)

    def _watch_docks(self) -> None:
        """Fits the tiles, and the accessibility dialog if open, again when a
        dock (a docked Onboard) comes, goes or changes size.

        libwnck tells when windows come and go. Without it (it is optional)
        the tiles are fitted again only when the launcher comes back to the
        front (_on_window_state), and the dialog only for a while after its
        keyboard switch (AccessibilityDialog._watch_keyboard).
        """
        screen = _wnck_screen()
        if screen is None:
            return
        for signal, handler in (("window-opened", self._wnck_opened), ("window-closed", self._wnck_closed)):
            self._wnck_handlers.append((screen, screen.connect(signal, handler)))
        for wnck_window in screen.get_windows() or []:
            self._wnck_opened(screen, wnck_window)

    def _wnck_opened(self, _screen, wnck_window) -> None:
        if not _is_dock(wnck_window) or any(o is wnck_window for o, _h in self._wnck_handlers):
            return
        handler = wnck_window.connect("geometry-changed", self._docks_changed)
        self._wnck_handlers.append((wnck_window, handler))
        self._docks_changed()

    def _wnck_closed(self, _screen, wnck_window) -> None:
        if not _is_dock(wnck_window):
            return
        for source, handler in self._wnck_handlers:
            if source is wnck_window:
                source.disconnect(handler)
        self._wnck_handlers = [(o, h) for o, h in self._wnck_handlers if o is not wnck_window]
        self._docks_changed()

    def _docks_changed(self, *_args) -> None:
        self.queue_refit()
        if self.a11y_dialog is not None:
            self.a11y_dialog.queue_refit()

    def _on_window_state(self, _window, event: Gdk.EventWindowState) -> bool:
        focused = Gdk.WindowState.FOCUSED
        if event.changed_mask & focused and event.new_window_state & focused:
            self.queue_refit()
        return False

    def _fill_grid(self, scale: float) -> list[Gtk.Button]:
        """Puts a tile for each app in the grid, in one row, at this scale."""
        for child in self._grid.get_children():
            child.destroy()
        self._tiles = {}
        style = tile_style(scale) if scale < 1 else None
        tiles = [self._build_tile(app, scale, style) for app in self._apps]
        # GtkGrid lists its children newest first, and the screen reader reads
        # them in that order; attaching the last tile first keeps it the same
        # as the screen.
        for index in reversed(range(len(tiles))):
            self._grid.attach(tiles[index], index, 0, 1, 1)
        self._grid.show_all()
        return tiles

    def _tile_size(self, tiles: list[Gtk.Button]) -> tuple[int, int]:
        """The size every tile takes in the grid, margins included.

        Measured inside the window, so the launcher's CSS applies, and shown,
        since hidden children have no size. The dot of an open app is
        counted, so opening one never makes the tiles scroll.
        """
        for tile in tiles:
            tile.indicator.show()
        width = max(tile.get_preferred_width()[1] for tile in tiles)
        height = max(tile.get_preferred_height_for_width(width)[1] for tile in tiles)
        for tile in tiles:
            tile.indicator.hide()
        return width, height

    def _build_tile(self, app: App, scale: float = 1.0, style: Gtk.CssProvider | None = None) -> Gtk.Button:
        button = Gtk.Button()
        button.get_style_context().add_class("bloco")
        if style is not None:
            # Above the accessibility layers (main.apply_variants).
            button.get_style_context().add_provider(style, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 2)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=round(TILE_BOX_SPACING * scale))
        image = Gtk.Image()
        if app.icon is not None:
            image.set_from_gicon(app.icon, Gtk.IconSize.DIALOG)
        else:
            image.set_from_icon_name("application-x-executable", Gtk.IconSize.DIALOG)
        image.set_pixel_size(max(MIN_ICON, round(self._icon_size() * scale)))
        label = Gtk.Label(label=app.label)
        label.get_style_context().add_class("rotulo")
        label.set_justify(Gtk.Justification.CENTER)
        label.set_line_wrap(True)
        if scale < 1:
            # The label's size comes from the CSS (larger with larger text):
            # scaled from that, whichever it is.
            attributes = Pango.AttrList()
            attributes.insert(Pango.attr_scale_new(scale))
            label.set_attributes(attributes)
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
        # kids-tile-icon: 112 px; a little smaller on screens under 720 px tall.
        return 112 if monitor_height() >= 720 else 96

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
        self.a11y_dialog = dialog
        dialog.show_all()

    def _a11y_closed(self, dialog: Gtk.Dialog, _response: int) -> None:
        self.a11y_dialog = None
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

    def show_volume(self, level: volume.Level) -> None:
        if self.volume_indicator is None:
            self.volume_indicator = VolumeIndicator()
        self.volume_indicator.show_level(level)

    def _hide_message(self) -> bool:
        self._revealer.set_reveal_child(False)
        if self.notice is not None:
            self.notice.hide()
        self._message_timeout = 0
        return GLib.SOURCE_REMOVE

    def _on_destroy(self, *_args) -> None:
        for source, handler in self._wnck_handlers:
            source.disconnect(handler)
        self._wnck_handlers = []
        if self._refit:
            GLib.source_remove(self._refit)
            self._refit = 0
        if self.notice is not None:
            self.notice.destroy()
            self.notice = None
        if self.volume_indicator is not None:
            self.volume_indicator.destroy()
            self.volume_indicator = None
