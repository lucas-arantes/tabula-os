"""The kid launcher's accessibility dialog, opened by an adult (password first).

One switch per feature. A change applies now and is saved for the account
that is logged in, from its next login on (nothing is saved on the USB stick).
Titles and details are the School Center's own texts, so an adult reads the
same words in both places, except the dyslexia font's detail: in this session
only the launcher changes its letters (see the Infantil session script).
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable

import gi

gi.require_version("Pango", "1.0")
from gi.repository import Gdk, GLib, Gtk, Pango  # noqa: E402

from . import acessibilidade, window  # noqa: E402
from .acessibilidade import FEATURES, State  # noqa: E402
from .i18n import _  # noqa: E402

# Keep equal to the School Center's accessibility page (tests/acessibilidade
# checks the titles' translations).
TITLES = {
    "leitor": lambda: _("Screen reader"),
    "teclado": lambda: _("On-screen keyboard"),
    "contraste": lambda: _("High contrast"),
    "texto-grande": lambda: _("Larger text"),
    "dislexia": lambda: _("Dyslexia font"),
}
DETAILS = {
    "leitor": lambda: _(
        "Reads the screen aloud with the Letícia voice. Needs speakers or headphones. "
        "Super+Alt+S turns it on and off at any time."
    ),
    "teclado": lambda: _("A keyboard on the screen, for typing with the mouse or by touch."),
    "contraste": lambda: _("Black text on a white background, with strong outlines."),
    "texto-grande": lambda: _("Larger letters, mouse pointer and window titles."),
    # Only the launcher restyles itself: window titles keep Infantil's Andika,
    # and the games their own fonts.
    "dislexia": lambda: _(
        "App names and the other texts on this screen use the OpenDyslexic font. Window titles and games do not change."
    ),
}
# Features the launcher shows by restyling itself; the others are programs.
STYLE_FEATURES = ("contraste", "texto-grande", "dislexia")
# Room left for the window manager's title bar: 32 pixels in the Tabula theme.
# If it is taller, the margin under Close goes under the dock first.
TITLE_BAR = 40
# Text width in characters, at most: wide lines keep the dialog short enough
# to fit above a docked Onboard on a 1024x768 screen. On a narrow screen, or
# with larger or wider letters, fewer, so the dialog stays narrower than the
# screen. One value for the floor and the ceiling, or GTK sizes the window's
# height for the narrower width and leaves a gap.
TEXT_CHARS = 70
MIN_TEXT_CHARS = 30
# What the dialog adds to a text's width (the switch, spacings, borders and
# window frame), plus a margin on each side of the screen.
AROUND_TEXT = 240
# The note shares its line with Close, which is wider than a switch.
FOOTER_FEWER_CHARS = 8
# Onboard starts or stops a moment after its switch: how often and how long
# the dialog looks for its dock to come or go. The launcher also tells the
# dialog when a dock comes, goes or changes size, if libwnck is installed
# (LauncherWindow._docks_changed).
KEYBOARD_CHECK_MS = 500
KEYBOARD_CHECKS = 12


def _work_area(widget: Gtk.Widget) -> Gdk.Rectangle | None:
    """The work area of the monitor showing the widget, or None when unknown."""
    display = Gdk.Display.get_default()
    if display is None:
        return None
    gdk_window = widget.get_window()
    monitor = display.get_monitor_at_window(gdk_window) if gdk_window is not None else None
    monitor = monitor or display.get_primary_monitor() or display.get_monitor(0)
    return monitor.get_workarea() if monitor is not None else None


def screen_height(widget: Gtk.Widget) -> int:
    """Usable height of the monitor showing the widget (768 when unknown).

    It leaves out a docked on-screen keyboard (see free_bottom).
    """
    area = _work_area(widget)
    return window.free_bottom(area, window.docks()) - area.y if area is not None else 768


def screen_width(widget: Gtk.Widget) -> int:
    """Usable width of the monitor showing the widget (1024 when unknown)."""
    area = _work_area(widget)
    return area.width if area is not None else 1024


def screen_origin(widget: Gtk.Widget) -> tuple[int, int]:
    """Top left corner of the usable part of the monitor showing the widget."""
    area = _work_area(widget)
    return (area.x, area.y) if area is not None else (0, 0)


def centred(
    origin: tuple[int, int], room: tuple[int, int], size: tuple[int, int], title_bar: int = TITLE_BAR
) -> tuple[int, int]:
    """Where a window's frame goes to be in the middle of the room, title bar included.

    origin and room: the room's top left corner and its width and height.
    size: the window's width and height, without its title bar. A window
    bigger than the room starts at its top left corner.
    """
    width, height = size
    x = origin[0] + max(0, (room[0] - width) // 2)
    y = origin[1] + max(0, (room[1] - title_bar - height) // 2)
    return x, y


def char_width(label: Gtk.Label) -> int:
    """The label's letter width in pixels, as GTK measures width-chars."""
    context = label.get_pango_context()
    metrics = context.get_metrics(context.get_font_description(), context.get_language())
    width = max(metrics.get_approximate_char_width(), metrics.get_approximate_digit_width())
    return max(1, width // Pango.SCALE)


def _set_chars(label: Gtk.Label, chars: int) -> None:
    label.set_width_chars(chars)
    label.set_max_width_chars(chars)


class AccessibilityDialog(Gtk.Dialog):
    def __init__(
        self,
        parent: Gtk.Window,
        state: State,
        account: str,
        live: bool,
        on_style: Callable[[State], None],
    ):
        super().__init__(title=_("Accessibility"), transient_for=parent, modal=True)
        self.get_style_context().add_class("tabula-acessibilidade")
        self._parent = parent
        self._refit_queued = False
        self._room = 0
        # Where the dialog was last put, and its size then (_place).
        self._placed: tuple[int, int, int, int] | None = None
        self._state = state
        self._on_style = on_style
        self.switches: dict[str, Gtk.Switch] = {}
        self._details: list[Gtk.Label] = []

        rows = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, margin=16)
        rows.set_margin_bottom(8)
        for feature in FEATURES:
            rows.pack_start(self._build_row(feature), False, False, 0)
        if live:
            footer_text = _("On the USB stick, these choices last until the computer is turned off.")
        else:
            footer_text = _("These choices are kept for the account {account} on this computer.").format(
                account=account
            )
        # With larger text the rows can be taller than the room above a docked
        # Onboard: they scroll, and the note and Close below them stay in view.
        self.scroller = Gtk.ScrolledWindow(propagate_natural_height=True, can_focus=False)
        self.scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.scroller.add(rows)
        self.scroller.get_child().set_shadow_type(Gtk.ShadowType.NONE)
        # Tabbing to a switch below the fold scrolls it into view.
        rows.set_focus_vadjustment(self.scroller.get_vadjustment())
        self.get_content_area().pack_start(self.scroller, True, True, 0)

        # The note and Close share the last line, which takes less height than
        # a note above the button.
        self.footer = Gtk.Label(label=footer_text, xalign=0)
        self.footer.set_line_wrap(True)
        self.footer.get_style_context().add_class("rodape")
        self.close_button = Gtk.Button.new_with_mnemonic(_("Close"))
        self.close_button.set_valign(Gtk.Align.CENTER)
        self.close_button.connect("clicked", lambda _b: self.response(Gtk.ResponseType.CLOSE))
        # A new text size changes the room the rows have. GTK restyles a
        # little later and in several steps: fit once, after them.
        self.close_button.connect("style-updated", self.queue_refit)
        bottom = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        bottom.get_style_context().add_class("fim")
        bottom.pack_start(self.footer, True, True, 0)
        bottom.pack_end(self.close_button, False, False, 0)
        self.get_content_area().pack_end(bottom, False, False, 0)
        self.connect("show", self._focus_first_switch)

    def _build_row(self, feature: str) -> Gtk.Widget:
        title, detail = TITLES[feature](), DETAILS[feature]()
        switch = Gtk.Switch(active=getattr(self._state, acessibilidade.feature_attr(feature)))
        switch.set_valign(Gtk.Align.CENTER)
        if not acessibilidade.installed(feature):
            switch.set_sensitive(False)
            detail = _("Not installed on this computer.")
        switch.get_accessible().set_name(title)
        switch.get_accessible().set_description(detail)
        switch.connect("notify::active", self._on_switched, feature)
        self.switches[feature] = switch

        title_label = Gtk.Label(label=title, xalign=0)
        title_label.get_style_context().add_class("titulo")
        title_label.set_mnemonic_widget(switch)
        detail_label = Gtk.Label(label=detail, xalign=0)
        detail_label.set_line_wrap(True)
        detail_label.get_style_context().add_class("detalhe")
        self._details.append(detail_label)
        texts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        texts.pack_start(title_label, False, False, 0)
        texts.pack_start(detail_label, False, False, 0)

        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        row.get_style_context().add_class("linha")
        row.pack_start(texts, True, True, 0)
        row.pack_end(switch, False, False, 0)
        return row

    def do_show(self) -> None:
        # Before GtkDialog's own show, which sets the window's first size.
        self._fit_screen()
        Gtk.Dialog.do_show(self)

    def _fit_width(self) -> None:
        """Sets the texts' width: TEXT_CHARS, or fewer if the dialog would not fit the screen's width."""
        room = (screen_width(self._parent) - AROUND_TEXT) // char_width(self.footer)
        chars = max(MIN_TEXT_CHARS, min(TEXT_CHARS, room))
        for label in self._details:
            _set_chars(label, chars)
        _set_chars(self.footer, chars - FOOTER_FEWER_CHARS)

    def _fit_screen(self) -> None:
        """Fits the whole dialog, title bar included, to the screen, and puts it in the middle.

        The rows' height is capped, and they scroll if they must. The screen
        here leaves out a docked Onboard: the dialog stays above it.
        """
        self._fit_width()
        self.scroller.set_max_content_height(-1)
        dialog = self.get_preferred_height()[1]
        rows = self.scroller.get_preferred_height()[1]
        self._room = screen_height(self._parent)
        room = self._room - TITLE_BAR - (dialog - rows)
        self.scroller.set_max_content_height(max(room, 120))
        width, height = self.get_preferred_width()[1], self.get_preferred_height()[1]
        if self.get_realized():
            # A window GTK has shown keeps its size when its texts get narrower
            # or its rows get less room.
            self.resize(width, height)
        self._place(width, height)

    def _place(self, width: int, height: int) -> None:
        """Puts a dialog of this size in the middle of the screen, above a docked Onboard.

        Left alone when neither its size nor the room changed, so a dialog an
        adult moved stays where it is.
        """
        room = (screen_width(self._parent), self._room)
        x, y = centred(screen_origin(self._parent), room, (width, height))
        if self._placed != (x, y, width, height):
            self._placed = (x, y, width, height)
            self.move(x, y)

    def queue_refit(self, *_args) -> None:
        """Fits the dialog to the screen again soon, after a restyle or when a dock came, went or changed size.

        Once for several calls in a row.
        """
        if not self._refit_queued:
            self._refit_queued = True
            GLib.idle_add(self._refit)

    def _refit(self) -> bool:
        self._refit_queued = False
        if self.get_visible():
            self._fit_screen()
        return GLib.SOURCE_REMOVE

    def _watch_keyboard(self) -> None:
        """Refits when a docked Onboard comes or goes, so Close stays above it."""
        checks = iter(range(KEYBOARD_CHECKS - 1))

        def check() -> bool:
            if not self.get_visible():
                return GLib.SOURCE_REMOVE
            if screen_height(self._parent) != self._room:
                self._fit_screen()
            return GLib.SOURCE_CONTINUE if next(checks, None) is not None else GLib.SOURCE_REMOVE

        GLib.timeout_add(KEYBOARD_CHECK_MS, check)

    def _focus_first_switch(self, *_args) -> None:
        for feature in FEATURES:
            if self.switches[feature].get_sensitive():
                self.switches[feature].grab_focus()
                return

    def _on_switched(self, switch: Gtk.Switch, _pspec, feature: str) -> None:
        on = switch.get_active()
        # An insensitive widget loses the keyboard focus: give it back after.
        had_focus = switch.has_focus()
        switch.set_sensitive(False)
        self._state = dataclasses.replace(self._state, **{acessibilidade.feature_attr(feature): on})
        acessibilidade.save(feature, on, lambda saved: self._saved(feature, on, had_focus, saved))

    def _saved(self, feature: str, on: bool, had_focus: bool, saved: bool) -> None:
        # Applied whether or not it was saved: it then lasts until logout.
        # Every feature goes through tabula-acessibilidade, so "estado" stays
        # right if the launcher restarts; visual features change nothing
        # outside Xfce, so the launcher restyles itself here.
        acessibilidade.switch_now(feature, on)
        if feature in STYLE_FEATURES:
            self._on_style(self._state)
        if feature == "teclado":
            self._watch_keyboard()
        switch = self.switches[feature]
        switch.set_sensitive(True)
        if had_focus:
            switch.grab_focus()
        if not saved:
            self.footer.set_text(_("Could not save this choice. It applies only until you leave."))
