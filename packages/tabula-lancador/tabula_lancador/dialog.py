"""The kid launcher's accessibility dialog, opened by an adult (password first).

One switch per feature. A change applies now and is saved for the account
that is logged in, from its next login on (nothing is saved on the USB stick).
Titles and details are the School Center's own texts, so an adult reads the
same words in both places.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable

from gi.repository import Gdk, GLib, Gtk

from . import acessibilidade
from .acessibilidade import FEATURES, State
from .i18n import _
from .window import docks, free_bottom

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
    "dislexia": lambda: _("Menus and windows use the OpenDyslexic font. Web pages and documents keep their own fonts."),
}
# Features the launcher shows by restyling itself; the others are programs.
STYLE_FEATURES = ("contraste", "texto-grande", "dislexia")
# Room left for the window manager's title bar, which grows with Texto maior.
TITLE_BAR = 64
# Text width in characters: one value for the floor and the ceiling, or GTK
# sizes the window's height for the narrower width and leaves a gap.
TEXT_CHARS = 48
# Onboard starts or stops a moment after its switch: how often and how long
# the dialog looks for its dock to come or go.
KEYBOARD_CHECK_MS = 500
KEYBOARD_CHECKS = 12


def screen_height(widget: Gtk.Widget) -> int:
    """Usable height of the monitor showing the widget (768 when unknown).

    It leaves out a docked on-screen keyboard (see free_bottom).
    """
    display = Gdk.Display.get_default()
    if display is None:
        return 768
    gdk_window = widget.get_window()
    monitor = display.get_monitor_at_window(gdk_window) if gdk_window is not None else None
    monitor = monitor or display.get_primary_monitor() or display.get_monitor(0)
    if monitor is None:
        return 768
    area = monitor.get_workarea()
    return free_bottom(area, docks()) - area.y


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
        self.close_button = self.add_button(_("Close"), Gtk.ResponseType.CLOSE)
        self._parent = parent
        self._refit_queued = False
        self._room = 0
        # A new text size changes the room the rows have. GTK restyles a
        # little later and in several steps: fit once, after them.
        self.close_button.connect("style-updated", self._queue_refit)
        self._state = state
        self._on_style = on_style
        self.switches: dict[str, Gtk.Switch] = {}

        rows = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        rows.set_border_width(16)
        for feature in FEATURES:
            rows.pack_start(self._build_row(feature), False, False, 0)
        if live:
            footer_text = _("On the USB stick, these choices last until the computer is turned off.")
        else:
            footer_text = _("These choices are kept for the account {account} on this computer.").format(
                account=account
            )
        self.footer = Gtk.Label(label=footer_text, xalign=0)
        self.footer.set_line_wrap(True)
        self.footer.set_width_chars(TEXT_CHARS)
        self.footer.set_max_width_chars(TEXT_CHARS)
        self.footer.get_style_context().add_class("rodape")
        rows.pack_start(self.footer, False, False, 8)
        # With larger text the rows can be taller than a 768-pixel screen:
        # they scroll, and the Close button stays in view.
        self.scroller = Gtk.ScrolledWindow(propagate_natural_height=True, can_focus=False)
        self.scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.scroller.add(rows)
        self.scroller.get_child().set_shadow_type(Gtk.ShadowType.NONE)
        # Tabbing to a switch below the fold scrolls it into view.
        rows.set_focus_vadjustment(self.scroller.get_vadjustment())
        self.get_content_area().pack_start(self.scroller, True, True, 0)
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
        detail_label.set_width_chars(TEXT_CHARS)
        detail_label.set_max_width_chars(TEXT_CHARS)
        detail_label.get_style_context().add_class("detalhe")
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

    def _fit_screen(self) -> None:
        """Caps the rows' height so the whole dialog, title bar included, fits the screen."""
        self.scroller.set_max_content_height(-1)
        dialog = self.get_preferred_height()[1]
        rows = self.scroller.get_preferred_height()[1]
        self._room = screen_height(self._parent)
        room = self._room - TITLE_BAR - (dialog - rows)
        self.scroller.set_max_content_height(max(room, 120))
        if self.get_realized():
            # A window GTK has shown keeps its size when its rows get less room.
            self.resize(self.get_allocated_width(), self.get_preferred_height()[1])

    def _queue_refit(self, *_args) -> None:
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
