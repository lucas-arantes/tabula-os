"""Builds the launcher window and checks what a keyboard or screen-reader user meets.

Needs GTK and a display (xvfb-run in CI); skipped without them. Strings are the
English msgids: the translations folder is pointed at an empty one before the
launcher is imported. The screen is taken as 1024x768 (monitor_width and
monitor_height, and screen_width for the accessibility dialog), whatever the
display's real size.
"""

import os
import pwd
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import pytest

gi = pytest.importorskip("gi")
try:
    gi.require_version("Gtk", "3.0")
    gi.require_version("Gdk", "3.0")
    gi.require_version("Atk", "1.0")
except ValueError:
    pytest.skip("GTK 3 is not installed", allow_module_level=True)
from gi.repository import Atk, Gdk, Gio, Gtk  # noqa: E402

if not Gtk.init_check([])[0]:
    pytest.skip("no display", allow_module_level=True)

DATA = Path(__file__).resolve().parent.parent / "data"
os.environ["TABULA_LANCADOR_LOCALEDIR"] = tempfile.mkdtemp(prefix="tabula-lancador-sem-traducao-")
os.environ["TABULA_LANCADOR_DATADIR"] = str(DATA)
os.environ["TABULA_TEMA_CORES"] = "/nonexistent/cores.css"

from tabula_lancador import acessibilidade, dialog, main, shortcuts, window  # noqa: E402
from tabula_lancador.acessibilidade import FEATURES, State  # noqa: E402
from tabula_lancador.apps import App, to_accessible_name  # noqa: E402
from tabula_lancador.dialog import AccessibilityDialog  # noqa: E402

LABELS = ("GCOMPRIS", "TUX PAINT", "PROGRAMAR", "CALCULADORA", "MÚSICA", "LETRAS E NÚMEROS")
HAS_DYSLEXIA_FONT = bool(
    shutil.which("fc-list") and subprocess.run(["fc-list", "OpenDyslexic"], capture_output=True, text=True).stdout
)


def make_apps(count: int) -> list[App]:
    labels = [*LABELS, *(f"JOGO {n}" for n in range(len(LABELS) + 1, count + 1))]
    return [
        App(f"app{i}.desktop", label, None, ["true"], to_accessible_name(label, None, ""), f"Description {i}")
        for i, label in enumerate(labels[:count])
    ]


def settle(seconds: float = 0.0) -> None:
    end = time.monotonic() + seconds
    while True:
        while Gtk.events_pending():
            Gtk.main_iteration_do(False)
        if time.monotonic() >= end:
            return
        time.sleep(0.01)


def walk(widget: Gtk.Widget):
    yield widget
    if isinstance(widget, Gtk.Container):
        for child in widget.get_children():
            yield from walk(child)


def classes(widget: Gtk.Widget) -> list[str]:
    return widget.get_style_context().list_classes()


def color(widget: Gtk.Widget, prop: str) -> str:
    """'#RRGGBB', '#RRGGBB' plus alpha in hundredths when translucent, or 'transparent'."""
    rgba = widget.get_style_context().get_property(prop, widget.get_state_flags())
    if rgba.alpha == 0:
        return "transparent"
    text = "#{:02X}{:02X}{:02X}".format(*(round(c * 255) for c in (rgba.red, rgba.green, rgba.blue)))
    return text if rgba.alpha == 1 else f"{text}/{round(rgba.alpha * 100)}"


def quiet_tile(win) -> Gtk.Button:
    """A tile with neither the focus nor the (Xvfb) pointer on it."""
    busy = Gtk.StateFlags.FOCUSED | Gtk.StateFlags.PRELIGHT
    return next(t for t in reversed(tiles_in_order(win)) if not t.get_state_flags() & busy)


@pytest.fixture(scope="module")
def application() -> Gtk.Application:
    app = Gtk.Application(
        application_id="io.github.lucas_arantes.tabula.LancadorTeste", flags=Gio.ApplicationFlags.NON_UNIQUE
    )
    app.register(None)
    main._load_css()
    return app


@pytest.fixture
def fake_a11y(monkeypatch):
    """tabula-acessibilidade installed, with every feature; nothing runs for real."""
    record = {"spawned": [], "saved": [], "revoked": 0, "save_answer": True, "state": State()}
    monkeypatch.setattr(window, "monitor_width", lambda: 1024)
    monkeypatch.setattr(window, "monitor_height", lambda: 768)
    monkeypatch.setattr(dialog, "screen_width", lambda widget: 1024)
    monkeypatch.setattr(acessibilidade, "available", lambda: True)
    monkeypatch.setattr(acessibilidade, "installed", lambda feature: True)
    monkeypatch.setattr(acessibilidade, "read_state", lambda *a: record["state"])
    monkeypatch.setattr(acessibilidade, "request_access", lambda on_result: on_result(True))
    monkeypatch.setattr(acessibilidade, "_spawn", lambda argv, on_exit=None: record["spawned"].append(argv) or True)

    def save(feature, on, on_result):
        record["saved"].append((feature, on))
        on_result(record["save_answer"])

    def revoke():
        record["revoked"] += 1

    monkeypatch.setattr(acessibilidade, "save", save)
    monkeypatch.setattr(acessibilidade, "revoke", revoke)
    monkeypatch.setattr(window.session, "is_live", lambda: False)
    yield record
    main.apply_variants(State())


@pytest.fixture
def make_window(application, fake_a11y):
    made = []

    def build(count: int = 3) -> window.LauncherWindow:
        win = window.LauncherWindow(application, make_apps(count), windowed=True)
        win.show_all()
        win.focus_first_tile()
        made.append(win)
        settle(0.05)
        return win

    yield build
    for win in made:
        win.exit_allowed = True
        win.destroy()
    for top in Gtk.Window.list_toplevels():
        if isinstance(top, AccessibilityDialog):
            top.destroy()
    settle()


def tiles_in_order(win) -> list[Gtk.Button]:
    return [win._tiles[app.desktop_id] for app in win._apps]


def accessible_children(widget: Gtk.Widget) -> list[Atk.Object]:
    acc = widget.get_accessible()
    return [acc.ref_accessible_child(i) for i in range(acc.get_n_accessible_children())]


def find_dialog() -> AccessibilityDialog:
    dialogs = [t for t in Gtk.Window.list_toplevels() if isinstance(t, AccessibilityDialog) and t.get_visible()]
    assert len(dialogs) == 1
    return dialogs[0]


# T-W1
def test_starts_on_the_first_tile(make_window):
    win = make_window(3)
    assert win.get_focus() is tiles_in_order(win)[0]


# T-W2
def test_every_focusable_widget_has_a_name(make_window):
    win = make_window(5)
    focusable = [w for w in walk(win) if w.get_can_focus() and w.get_mapped()]
    assert len(focusable) == 5 + 2  # tiles, SAIR, ACESSIBILIDADE
    for widget in focusable:
        assert widget.get_accessible().get_name(), widget


# T-W3
def test_screen_reader_order_is_the_config_order(make_window):
    win = make_window(5)
    assert win._grid.get_accessible().get_name() == "Apps"
    names = [child.get_name() for child in accessible_children(win._grid)]
    assert names == ["Gcompris", "Tux paint", "Programar", "Calculadora", "Música"]
    descriptions = [child.get_description() for child in accessible_children(win._grid)]
    assert descriptions == [f"Description {i}" for i in range(5)]


def key_press(win: Gtk.Window, keyval: int) -> None:
    keymap = Gdk.Keymap.get_for_display(Gdk.Display.get_default())
    found, keys = keymap.get_entries_for_keyval(keyval)
    assert found
    for kind in (Gdk.EventType.KEY_PRESS, Gdk.EventType.KEY_RELEASE):
        event = Gdk.Event.new(kind)
        event.key.window = win.get_window()
        event.key.keyval = keyval
        event.key.hardware_keycode = keys[0].keycode
        event.key.group = keys[0].group
        event.key.time = Gtk.get_current_event_time()
        event.set_device(Gdk.Display.get_default().get_default_seat().get_keyboard())
        Gtk.main_do_event(event)
        settle(0.05)


# T-W4
def test_tab_order_and_open_tiles(make_window):
    win = make_window(3)
    tiles = tiles_in_order(win)
    order = [win.get_focus()]
    for _ in range(4):
        win.emit("move-focus", Gtk.DirectionType.TAB_FORWARD)
        order.append(win.get_focus())
    assert order == [tiles[0], tiles[1], tiles[2], win.exit_button, win.a11y_button]
    # The accessibility button is the rightmost control.
    assert win.a11y_button.get_allocation().x > win.exit_button.get_allocation().x

    clicked = []
    tiles[1].connect("clicked", lambda b: clicked.append(b))
    win._runner.launch = lambda app: True
    tiles[1].grab_focus()
    key_press(win, Gdk.KEY_Return)
    settle(0.4)
    assert clicked == [tiles[1]]
    assert "aberto" in classes(tiles[1])
    assert tiles[1].indicator.get_visible()
    assert tiles[1].get_accessible().get_description().startswith("Open.")
    assert not tiles[0].indicator.get_visible()

    win._app_exited("app1.desktop")
    assert "aberto" not in classes(tiles[1])
    assert not tiles[1].indicator.get_visible()
    assert tiles[1].get_accessible().get_description() == "Description 1"


# T-W5
VARIANT_STATES = {
    "normal": State(),
    "large": State(large_text=True),
    "dyslexia": State(dyslexia=True),
    "large+dyslexia": State(large_text=True, dyslexia=True),
    "all": State(contrast=True, large_text=True, dyslexia=True),
}


@pytest.mark.parametrize("variant", VARIANT_STATES)
@pytest.mark.parametrize("count", [3, 4, 5])
def test_fits_a_1024_pixel_screen(make_window, variant, count):
    if "dyslexia" in variant or variant == "all":
        if not HAS_DYSLEXIA_FONT:
            pytest.skip("OpenDyslexic is not installed")
    win = make_window(count)
    win.apply_state(VARIANT_STATES[variant])
    settle(0.05)
    minimum = win.get_preferred_width()[0]
    assert minimum <= 1024, f"{count} apps, {variant}: needs {minimum} px"
    # Restyling keeps the tiles, their order and the open marks.
    assert len(tiles_in_order(win)) == count
    # On a 1024x768 screen every tile can be reached: tabbing to the last one
    # scrolls it into view when the tiles are taller than the screen.
    win.resize(1024, 768)
    settle(0.05)
    assert win.get_preferred_height()[0] <= 768
    last = tiles_in_order(win)[-1]
    last.grab_focus()
    settle(0.05)
    top = last.translate_coordinates(win, 0, 0)[1]
    assert 0 <= top and top + last.get_allocated_height() <= win.get_allocated_height(), f"{count} apps, {variant}"


def scrolled_tiles(win) -> float:
    """How many pixels of the tiles are scrolled out of view."""
    adjustment = win._scroller.get_vadjustment()
    return adjustment.get_upper() - adjustment.get_page_size()


def show_on_screen(win, monkeypatch, width: int, height: int, state: State) -> None:
    """The launcher as it would be full screen on a width x height monitor."""
    monkeypatch.setattr(window, "monitor_width", lambda: width)
    monkeypatch.setattr(window, "monitor_height", lambda: height)
    win.apply_state(state)
    win.resize(width, height)
    settle(0.1)
    assert (win.get_allocated_width(), win.get_allocated_height()) == (width, height)


SHRINK_STATES = {
    "large": State(large_text=True),
    "dyslexia": State(dyslexia=True),
    "large+dyslexia": State(large_text=True, dyslexia=True),
    "all": State(contrast=True, large_text=True, dyslexia=True),
}


@pytest.mark.parametrize("variant", SHRINK_STATES)
@pytest.mark.parametrize("count", [5, 6])
@pytest.mark.parametrize("width, height", [(1024, 768), (1280, 800)])
def test_tiles_shrink_to_fit_without_scrolling(make_window, monkeypatch, variant, count, width, height):
    """Five or six apps with larger text and the dyslexia font: every tile on screen, nothing scrolls."""
    if "dyslexia" in variant or variant == "all":
        if not HAS_DYSLEXIA_FONT:
            pytest.skip("OpenDyslexic is not installed")
    win = make_window(count)
    show_on_screen(win, monkeypatch, width, height, SHRINK_STATES[variant])
    case = f"{count} apps, {variant}, {width}x{height}"
    assert scrolled_tiles(win) == 0, case
    assert win.get_preferred_width()[0] <= width, case
    tiles = tiles_in_order(win)
    for tile in tiles:
        x, y = tile.translate_coordinates(win, 0, 0)
        assert 0 <= x and x + tile.get_allocated_width() <= width, case
        assert 0 <= y and y + tile.get_allocated_height() <= height, case
    # Still big enough for small hands and eyes.
    assert win.tile_scale >= window.MIN_TILE_SCALE, case
    for tile in tiles:
        assert min(tile.get_allocated_width(), tile.get_allocated_height()) >= 200, case
        image, label, _dot = tile.get_child().get_children()
        assert image.get_pixel_size() >= window.MIN_ICON, case
        assert label.get_text() and label.get_allocated_height() >= 28, case
    # An open app's dot does not make them scroll either.
    for app in win._apps:
        win._set_open(app.desktop_id, True)
    settle(0.1)
    assert scrolled_tiles(win) == 0, case
    # Same tiles, names and keyboard order as at full size.
    assert [child.get_name() for child in accessible_children(win._grid)] == [app.accessible_name for app in win._apps]
    tiles[0].grab_focus()
    order = [win.get_focus()]
    for _ in range(count - 1):
        win.emit("move-focus", Gtk.DirectionType.TAB_FORWARD)
        order.append(win.get_focus())
    assert order == tiles, case


@pytest.mark.parametrize("width, height", [(1024, 768), (1280, 800)])
def test_four_apps_keep_their_full_size(make_window, monkeypatch, width, height):
    win = make_window(4)
    show_on_screen(win, monkeypatch, width, height, State())
    assert win.tile_scale == 1.0
    assert scrolled_tiles(win) == 0


def test_too_many_apps_scroll_at_the_smallest_size(make_window, monkeypatch):
    """Below the smallest size the tiles scroll, still fit across, and the last one can be reached."""
    if not HAS_DYSLEXIA_FONT:
        pytest.skip("OpenDyslexic is not installed")
    win = make_window(16)
    show_on_screen(win, monkeypatch, 1024, 768, State(large_text=True, dyslexia=True))
    assert win.tile_scale == window.MIN_TILE_SCALE
    assert scrolled_tiles(win) > 0
    assert win.get_preferred_width()[0] <= 1024
    last = tiles_in_order(win)[-1]
    last.grab_focus()
    settle(0.1)
    top = last.translate_coordinates(win, 0, 0)[1]
    assert 0 <= top and top + last.get_allocated_height() <= win.get_allocated_height()


@pytest.mark.parametrize("variant", VARIANT_STATES)
def test_dialog_fits_a_768_pixel_screen(application, fake_a11y, monkeypatch, variant):
    if "dyslexia" in variant or variant == "all":
        if not HAS_DYSLEXIA_FONT:
            pytest.skip("OpenDyslexic is not installed")
    monkeypatch.setattr(dialog, "screen_height", lambda widget: 768)
    monkeypatch.setattr(dialog, "screen_width", lambda widget: 1024)
    main.apply_variants(VARIANT_STATES[variant])
    parent = Gtk.Window()
    dlg = AccessibilityDialog(parent, VARIANT_STATES[variant], "criancas", live=False, on_style=main.apply_variants)
    dlg.show_all()
    settle(0.1)
    # Room for the window manager's title bar; the rows scroll if they must.
    height = dlg.get_preferred_height()[1]
    assert height <= 768 - 40, f"{variant}: {height} px"
    # Narrower than the screen, with a margin on each side.
    assert dlg.get_allocated_width() <= 1024 - 64, f"{variant}: {dlg.get_allocated_width()} px"
    button = dlg.close_button.translate_coordinates(dlg, 0, 0)[1] + dlg.close_button.get_allocated_height()
    assert button <= dlg.get_allocated_height() <= 768 - 40
    # Larger text turned on in the dialog: it still fits.
    dlg.switches["texto-grande"].set_active(True)
    settle(0.1)
    assert dlg.get_preferred_height()[1] <= 768 - 40
    dlg.destroy()
    parent.destroy()
    settle()


def scrolled_out(dlg) -> float:
    """How many pixels of the rows are scrolled out of view."""
    adjustment = dlg.scroller.get_vadjustment()
    return adjustment.get_upper() - adjustment.get_page_size()


@pytest.mark.parametrize("width, height", [(1024, 768), (1280, 800)])
def test_whole_dialog_fits_above_the_keyboard(application, fake_a11y, monkeypatch, width, height):
    """With Onboard docked (205 px), every row, the note and Close fit above it, nothing scrolls."""
    room = height - 205
    monkeypatch.setattr(dialog, "screen_height", lambda widget: room)
    monkeypatch.setattr(dialog, "screen_width", lambda widget: width)
    parent = Gtk.Window()
    dlg = AccessibilityDialog(
        parent, State(keyboard=True), "Crianças pequenas", live=False, on_style=main.apply_variants
    )
    dlg.show_all()
    settle(0.2)
    assert scrolled_out(dlg) == 0
    assert dlg.get_allocated_height() <= room - dialog.TITLE_BAR, dlg.get_allocated_height()
    assert dlg.get_allocated_width() <= width - 64
    for widget in (dlg.footer, dlg.close_button):
        bottom = widget.translate_coordinates(dlg, 0, 0)[1] + widget.get_allocated_height()
        assert widget.get_mapped() and bottom <= dlg.get_allocated_height()
    dlg.destroy()
    parent.destroy()
    settle()


def test_dialog_fits_above_a_keyboard_turned_on(application, fake_a11y, monkeypatch):
    """Onboard docks a moment after its switch: the dialog shrinks so Close stays above it."""
    room = {"height": 768}
    monkeypatch.setattr(dialog, "screen_height", lambda widget: room["height"])
    monkeypatch.setattr(dialog, "KEYBOARD_CHECK_MS", 50)
    main.apply_variants(State(large_text=True))
    parent = Gtk.Window()
    dlg = AccessibilityDialog(parent, State(large_text=True), "criancas", live=False, on_style=main.apply_variants)
    dlg.show_all()
    settle(0.2)
    before = dlg.get_allocated_height()
    assert before > 563 - 40, "the test needs a dialog taller than the room above the keyboard"
    dlg.switches["teclado"].set_active(True)
    settle(0.1)
    room["height"] = 563  # 768 minus Onboard's 205 px
    settle(0.3)
    assert dlg.get_preferred_height()[1] <= 563 - 40
    assert dlg.get_allocated_height() <= 563 - 40
    # The rows scroll; the note and Close below them stay in view.
    assert scrolled_out(dlg) > 0
    for widget in (dlg.footer, dlg.close_button):
        bottom = widget.translate_coordinates(dlg, 0, 0)[1] + widget.get_allocated_height()
        assert bottom <= dlg.get_allocated_height()
    # And the dialog moved up with them, above the keyboard.
    place = frame(dlg)
    assert place.y >= 0 and place.y + place.height <= 563
    dlg.destroy()
    parent.destroy()
    settle()


def test_restyling_keeps_open_tiles_and_focus(make_window):
    win = make_window(3)
    win._set_open("app2.desktop", True)
    tiles_in_order(win)[1].grab_focus()
    win.apply_state(State(large_text=True))
    tiles = tiles_in_order(win)
    assert "aberto" in classes(tiles[2]) and tiles[2].indicator.get_visible()
    assert win.get_focus() is tiles[1]


# T-W6
def test_high_contrast_and_back(make_window):
    win = make_window(3)
    tile = quiet_tile(win)
    assert color(win, "background-color") == "#F6F4EF"
    assert color(tile, "border-top-color") == "transparent"

    win.apply_state(State(contrast=True))
    # Laid out, the top bar's thicker outlines fit the tiles again (new tiles).
    settle(0.05)
    tile = quiet_tile(win)
    assert color(win, "background-color") == "#FFFFFF"
    assert color(tile, "background-color") == "#FFFFFF"
    assert color(tile, "border-top-color") == "#000000"
    assert tile.get_style_context().get_border(Gtk.StateFlags.NORMAL).top == 3
    assert Gtk.Settings.get_default().props.gtk_theme_name == "HighContrast"
    # The focused tile: a black border inside a thick blue ring.
    focused = tiles_in_order(win)[0]
    focused.grab_focus()
    settle(0.05)
    assert color(focused, "border-top-color") == "#000000"

    win.apply_state(State())
    tile = quiet_tile(win)
    assert color(win, "background-color") == "#F6F4EF"
    assert color(tile, "border-top-color") == "transparent"
    assert Gtk.Settings.get_default().props.gtk_theme_name != "HighContrast"


def rect(x: int, y: int, width: int, height: int) -> Gdk.Rectangle:
    r = Gdk.Rectangle()
    r.x, r.y, r.width, r.height = x, y, width, height
    return r


# T-W7
def test_message_is_a_notification(make_window, monkeypatch):
    win = make_window(3)
    monkeypatch.setattr(win, "in_front", lambda: True)
    assert win._message.get_accessible().get_role() == Atk.Role.NOTIFICATION
    win.show_message("Screen reader off.")
    assert win._message.get_accessible().get_name() == "Screen reader off."
    assert win._revealer.get_reveal_child()
    assert win.notice is None


def test_message_over_another_app(make_window, monkeypatch):
    """GCompris in front: the message shows in a window above it, at the top middle of the screen."""
    win = make_window(3)
    monkeypatch.setattr(win, "in_front", lambda: False)
    monitor = window._primary_monitor().get_geometry()
    monkeypatch.setattr(window, "docks", lambda: [rect(0, monitor.height - 205, monitor.width, 205)])
    win.show_message("Screen reader on. Press Super+Alt+S to turn it off.")
    settle(0.1)
    notice = win.notice
    assert not win._revealer.get_reveal_child()
    assert notice.get_visible() and not notice.get_decorated()
    assert notice.get_type_hint() == Gdk.WindowTypeHint.NOTIFICATION
    assert not notice.get_accept_focus() and not notice.get_focus_on_map()
    assert "aviso" in classes(notice.label)
    accessible = notice.label.get_accessible()
    assert accessible.get_role() == Atk.Role.NOTIFICATION
    assert accessible.get_name() == "Screen reader on. Press Super+Alt+S to turn it off."
    x, y = notice.get_position()
    width, height = notice.get_size()
    # As wide as the text, not the whole screen, in the middle of the top edge.
    assert width < monitor.width - 200, width
    assert x == monitor.x + (monitor.width - width) // 2
    assert y == monitor.y and height < 100
    # A second message replaces the first, and both go after MESSAGE_SECONDS.
    win.show_message("Screen reader off.")
    settle(0.05)
    assert notice.label.get_text() == "Screen reader off." and notice.get_visible()
    # A shorter message, a narrower notice, still in the middle.
    shorter = notice.get_size()[0]
    assert shorter < width
    assert notice.get_position()[0] == monitor.x + (monitor.width - shorter) // 2
    assert win._message_timeout
    win._hide_message()
    assert not notice.get_visible()
    win.destroy()
    assert win.notice is None


def banner_top(win) -> int:
    return win._revealer.translate_coordinates(win, 0, 0)[1]


def test_banner_does_not_move_the_tiles(make_window, monkeypatch):
    """The banner goes over the launcher's bottom edge: the tiles stay where they are."""
    win = make_window(3)
    win.resize(1024, 768)
    settle(0.1)
    monkeypatch.setattr(win, "in_front", lambda: True)
    monkeypatch.setattr(window, "docks", lambda: [])
    tile = tiles_in_order(win)[0]
    before = tile.translate_coordinates(win, 0, 0)
    # Hidden, it takes no room over the launcher, where it would take the clicks.
    assert win._revealer.get_allocated_height() <= 1
    win.show_message("Screen reader off.")
    settle(0.5)
    assert win._revealer.get_child_revealed()
    assert tile.translate_coordinates(win, 0, 0) == before
    assert banner_top(win) + win._revealer.get_allocated_height() == win.get_allocated_height()
    assert win.notice is None


def test_message_over_a_docked_keyboard(make_window, monkeypatch):
    """The launcher in front, but Onboard docked over its bottom edge: the banner goes under the top bar."""
    win = make_window(3)
    win.resize(1024, 768)
    settle(0.1)
    monkeypatch.setattr(win, "in_front", lambda: True)
    place = win.get_window().get_frame_extents()
    dock = rect(place.x, place.y + place.height - 205, place.width, 205)
    monkeypatch.setattr(window, "docks", lambda: [dock])
    tile = tiles_in_order(win)[0]
    before = tile.translate_coordinates(win, 0, 0)
    win.show_message("Screen reader off.")
    settle(0.5)
    assert win._revealer.get_child_revealed() and win.notice is None
    assert banner_top(win) == win._top_bar.get_allocated_height()
    assert banner_top(win) + win._revealer.get_allocated_height() <= tile.translate_coordinates(win, 0, 0)[1]
    assert tile.translate_coordinates(win, 0, 0) == before
    # Onboard hidden or closed: the next message along the bottom edge again.
    win._hide_message()
    settle(0.5)
    assert win._revealer.get_allocated_height() <= 1
    monkeypatch.setattr(window, "docks", lambda: [])
    win.show_message("Screen reader on. Press Super+Alt+S to turn it off.")
    settle(0.5)
    assert banner_top(win) + win._revealer.get_allocated_height() == win.get_allocated_height()
    # Another app in front: a notice takes the banner away, and back.
    monkeypatch.setattr(win, "in_front", lambda: False)
    win.show_message("Screen reader off.")
    assert not win._revealer.get_reveal_child()
    assert win.notice.get_visible()
    monkeypatch.setattr(win, "in_front", lambda: True)
    win.show_message("Screen reader on. Press Super+Alt+S to turn it off.")
    assert win._revealer.get_reveal_child()
    assert not win.notice.get_visible()


class FakeSignals:
    """Just enough of GObject's connect, disconnect and emit."""

    last_id = 0

    def __init__(self):
        self.handlers: dict[int, tuple[str, object]] = {}

    def connect(self, signal, handler):
        FakeSignals.last_id += 1
        self.handlers[FakeSignals.last_id] = (signal, handler)
        return FakeSignals.last_id

    def disconnect(self, number):
        del self.handlers[number]

    def emit(self, signal, *args):
        for name, handler in list(self.handlers.values()):
            if name == signal:
                handler(self, *args)


class FakeWnckWindow(FakeSignals):
    def __init__(self, dock: bool):
        super().__init__()
        self.dock = dock


class FakeWnckScreen(FakeSignals):
    def __init__(self, windows):
        super().__init__()
        self.windows = windows

    def get_windows(self):
        return self.windows


def tile_bottoms(win) -> int:
    return max(t.translate_coordinates(win, 0, 0)[1] + t.get_allocated_height() for t in tiles_in_order(win))


def test_tiles_fit_above_a_docked_keyboard(make_window, monkeypatch):
    """Onboard docks, changes size and goes while the launcher runs: the tiles follow, above it."""
    keyboard, other = FakeWnckWindow(dock=True), FakeWnckWindow(dock=False)
    screen = FakeWnckScreen([other])
    monkeypatch.setattr(window, "_wnck_screen", lambda: screen)
    monkeypatch.setattr(window, "_is_dock", lambda w: w.dock)
    docked: list[Gdk.Rectangle] = []
    monkeypatch.setattr(window, "docks", lambda: list(docked))
    win = make_window(5)
    show_on_screen(win, monkeypatch, 1024, 768, State())
    full = win.tile_scale
    assert full == 1.0 and tile_bottoms(win) <= 768
    area = window.monitor_area()
    rebuilds = []
    rebuild = win.rebuild_grid
    monkeypatch.setattr(win, "rebuild_grid", lambda *a, **k: rebuilds.append(1) or rebuild(*a, **k))

    # Onboard docks along the bottom edge: the bottom row comes up above it.
    docked.append(rect(area.x, area.y + 768 - 205, 1024, 205))
    screen.windows.append(keyboard)
    screen.emit("window-opened", keyboard)
    settle(0.1)
    assert len(rebuilds) == 1
    assert win.tile_scale < full and scrolled_tiles(win) == 0
    assert tile_bottoms(win) <= 768 - 205
    # Nothing changed: nothing is rebuilt, whatever asks.
    keyboard.emit("geometry-changed")
    win.queue_refit()
    win.queue_refit()
    settle(0.1)
    assert len(rebuilds) == 1
    # Windows that are not docks are not watched.
    game = FakeWnckWindow(dock=False)
    screen.emit("window-opened", game)
    assert not other.handlers and not game.handlers
    # Onboard taller still: the tiles stop at their smallest size and scroll
    # in the room above it, where tabbing to the last one brings it into view.
    docked[0] = rect(area.x, area.y + 768 - 230, 1024, 230)
    keyboard.emit("geometry-changed")
    settle(0.1)
    assert len(rebuilds) == 2
    assert win.tile_scale == window.MIN_TILE_SCALE and win._scroller.get_margin_bottom() == 230
    last = tiles_in_order(win)[-1]
    last.grab_focus()
    settle(0.1)
    assert last.translate_coordinates(win, 0, 0)[1] + last.get_allocated_height() <= 768 - 230
    # Onboard hidden: the tiles take the whole screen again.
    docked.clear()
    screen.windows.remove(keyboard)
    screen.emit("window-closed", keyboard)
    settle(0.1)
    assert len(rebuilds) == 3
    assert win.tile_scale == full and win._scroller.get_margin_bottom() == 0
    # Gone with the launcher, its handlers too.
    screen.windows.append(keyboard)
    screen.emit("window-opened", keyboard)
    assert keyboard.handlers
    win.destroy()
    assert not screen.handlers and not keyboard.handlers


def watch_fake_docks(monkeypatch) -> tuple[FakeWnckScreen, FakeWnckWindow, list[Gdk.Rectangle]]:
    """A libwnck screen with Onboard not yet docked, and the docks the launcher sees."""
    keyboard = FakeWnckWindow(dock=True)
    screen = FakeWnckScreen([])
    monkeypatch.setattr(window, "_wnck_screen", lambda: screen)
    monkeypatch.setattr(window, "_is_dock", lambda w: w.dock)
    docked: list[Gdk.Rectangle] = []
    monkeypatch.setattr(window, "docks", lambda: list(docked))
    return screen, keyboard, docked


def count_rebuilds(win, monkeypatch) -> list[int]:
    rebuilds = []
    rebuild = win.rebuild_grid
    monkeypatch.setattr(win, "rebuild_grid", lambda *a, **k: rebuilds.append(1) or rebuild(*a, **k))
    return rebuilds


def test_few_tiles_just_move_above_a_docked_keyboard(make_window, monkeypatch):
    """Three tiles fit above Onboard at full size: they move up and are not built again."""
    screen, keyboard, docked = watch_fake_docks(monkeypatch)
    win = make_window(3)
    show_on_screen(win, monkeypatch, 1024, 768, State())
    tiles = tiles_in_order(win)
    tiles[1].grab_focus()
    rebuilds = count_rebuilds(win, monkeypatch)
    area = window.monitor_area()

    docked.append(rect(area.x, area.y + 768 - 205, 1024, 205))
    screen.windows.append(keyboard)
    screen.emit("window-opened", keyboard)
    settle(0.1)
    assert not rebuilds and tiles_in_order(win) == tiles and win.get_focus() is tiles[1]
    assert win.tile_scale == 1.0 and win._scroller.get_margin_bottom() == 205
    assert tile_bottoms(win) <= 768 - 205 and scrolled_tiles(win) == 0
    # In the middle of the room left above the keyboard.
    top = tiles[0].translate_coordinates(win, 0, 0)[1]
    room_top = win._scroller.translate_coordinates(win, 0, 0)[1]
    assert abs((top - room_top) - (768 - 205 - tile_bottoms(win))) <= 2

    docked.clear()
    screen.windows.remove(keyboard)
    screen.emit("window-closed", keyboard)
    settle(0.1)
    assert not rebuilds and tiles_in_order(win) == tiles
    assert win._scroller.get_margin_bottom() == 0 and tile_bottoms(win) > 768 - 205


def test_refit_in_the_background_keeps_the_focused_tile(make_window, monkeypatch):
    """Onboard goes while a game is in front: back in front, the launcher is on the same tile."""
    screen, keyboard, docked = watch_fake_docks(monkeypatch)
    win = make_window(5)
    show_on_screen(win, monkeypatch, 1024, 768, State())
    area = window.monitor_area()
    docked.append(rect(area.x, area.y + 768 - 205, 1024, 205))
    screen.windows.append(keyboard)
    screen.emit("window-opened", keyboard)
    settle(0.1)
    before = tiles_in_order(win)
    before[1].grab_focus()
    # The game takes the focus.
    event = Gdk.Event.new(Gdk.EventType.FOCUS_CHANGE)
    event.focus_change.window = win.get_window()
    event.focus_change.in_ = 0
    win.send_focus_change(event)
    settle(0.05)
    assert not before[1].has_focus() and win.get_focus() is before[1]

    docked.clear()
    screen.windows.remove(keyboard)
    screen.emit("window-closed", keyboard)
    settle(0.1)
    after = tiles_in_order(win)
    assert after[1] is not before[1]
    assert win.get_focus() is after[1]


def test_tiles_fitted_again_back_in_front(make_window, monkeypatch):
    """Without libwnck the launcher looks for a dock when it comes back to the front."""
    monkeypatch.setattr(window, "_wnck_screen", lambda: None)
    docked: list[Gdk.Rectangle] = []
    monkeypatch.setattr(window, "docks", lambda: list(docked))
    win = make_window(5)
    show_on_screen(win, monkeypatch, 1024, 768, State())
    area = window.monitor_area()
    docked.append(rect(area.x, area.y + 768 - 205, 1024, 205))
    event = Gdk.Event.new(Gdk.EventType.WINDOW_STATE)
    event.window_state.changed_mask = Gdk.WindowState.FOCUSED
    event.window_state.new_window_state = Gdk.WindowState.FOCUSED
    win._on_window_state(win, event.window_state)
    settle(0.1)
    assert tile_bottoms(win) <= 768 - 205 and scrolled_tiles(win) == 0


def frame(dlg) -> Gdk.Rectangle:
    """Where the dialog would be on the screen with its title bar.

    Xvfb has no window manager: the dialog's top is where the title bar
    would start, and the window manager would put the dialog under it.
    """
    place = dlg.get_window().get_frame_extents()
    place.height += dialog.TITLE_BAR
    return place


def bottom_on_screen(widget: Gtk.Widget) -> int:
    """Where the widget's bottom edge would be on the screen, under a title bar."""
    top = widget.get_window().get_origin()[2] + widget.translate_coordinates(widget.get_toplevel(), 0, 0)[1]
    return top + dialog.TITLE_BAR + widget.get_allocated_height()


def on_a_1280x800_screen(monkeypatch) -> None:
    """The dialog's screen is 1280x800, like the VM's, whatever Xvfb's size."""
    monkeypatch.setattr(dialog, "_work_area", lambda widget: rect(0, 0, 1280, 800))
    monkeypatch.setattr(dialog, "screen_width", lambda widget: 1280)


def assert_centred(dlg, room_height: int) -> None:
    """In the middle of the room, across the screen and down, title bar included, all of it in view."""
    place = frame(dlg)
    assert abs(place.x + place.width / 2 - 1280 / 2) <= 1, (place.x, place.width)
    assert abs(place.y - (room_height - place.y - place.height)) <= 1, (place.y, place.height)
    assert place.x >= 0 and place.x + place.width <= 1280
    assert place.y >= 0 and place.y + place.height <= room_height


@pytest.mark.parametrize("state", [State(), State(large_text=True)], ids=["normal", "large"])
def test_dialog_moves_above_a_keyboard_docked_while_open(make_window, fake_a11y, monkeypatch, state):
    """Onboard docks while the dialog is open: the dialog moves up, and Close is above the keyboard.

    Seen on a 1280x800 VM: the dialog stayed where it was, Close under the
    keyboard. Here Onboard docks without the dialog's switch (its timer does
    not run): the launcher's dock watcher tells the dialog.
    """
    screen, keyboard, docked = watch_fake_docks(monkeypatch)
    on_a_1280x800_screen(monkeypatch)
    main.apply_variants(state)
    fake_a11y["state"] = state
    win = make_window(3)
    win.a11y_button.clicked()
    settle(0.2)
    dlg = find_dialog()
    assert win.a11y_dialog is dlg
    assert_centred(dlg, 800)
    assert frame(dlg).y + frame(dlg).height > 595, "the test needs a dialog that reaches under the keyboard"
    moves = []
    move = dlg.move
    monkeypatch.setattr(dlg, "move", lambda x, y: moves.append((x, y)) or move(x, y))

    docked.append(rect(0, 595, 1280, 205))
    screen.windows.append(keyboard)
    screen.emit("window-opened", keyboard)
    settle(0.2)
    assert_centred(dlg, 595)
    assert dlg.close_button.get_mapped() and bottom_on_screen(dlg.close_button) <= 595
    assert len(moves) == 1
    # Nothing changed: the dialog stays where it is, whatever asks.
    keyboard.emit("geometry-changed")
    dlg.queue_refit()
    settle(0.2)
    assert len(moves) == 1
    # Onboard hidden: back in the middle of the whole screen.
    docked.clear()
    screen.windows.remove(keyboard)
    screen.emit("window-closed", keyboard)
    settle(0.2)
    assert_centred(dlg, 800)
    # Closed: the launcher no longer tells it about docks.
    dlg.close_button.clicked()
    settle(0.05)
    assert win.a11y_dialog is None


@pytest.mark.parametrize("feature", ["dislexia", "texto-grande"])
def test_dialog_stays_centred_when_restyled(make_window, monkeypatch, feature):
    """A new font makes the dialog wider or narrower: it stays in the middle of the screen.

    Seen on a 1280x800 VM: with the dyslexia font the dialog grew to the
    right, over the launcher's accessibility button.
    """
    if feature == "dislexia" and not HAS_DYSLEXIA_FONT:
        pytest.skip("OpenDyslexic is not installed")
    monkeypatch.setattr(window, "docks", lambda: [])
    on_a_1280x800_screen(monkeypatch)
    win = make_window(3)
    win.a11y_button.clicked()
    settle(0.2)
    dlg = find_dialog()
    assert_centred(dlg, 800)
    before = frame(dlg).width

    dlg.switches[feature].set_active(True)
    settle(0.3)
    assert frame(dlg).width != before
    assert_centred(dlg, 800)
    dlg.switches[feature].set_active(False)
    settle(0.3)
    assert frame(dlg).width == before
    assert_centred(dlg, 800)


@pytest.mark.parametrize(
    "origin, room, size, place",
    [
        ((0, 0), (1280, 800), (872, 476), (204, 142)),
        ((0, 0), (1280, 595), (872, 476), (204, 39)),  # above a docked Onboard
        ((100, 30), (1024, 738), (800, 600), (212, 79)),  # a work area that does not start at 0,0
        ((0, 0), (1024, 563), (1100, 600), (0, 0)),  # bigger than the room: from its top left corner
    ],
)
def test_centred(origin, room, size, place):
    assert dialog.centred(origin, room, size, title_bar=40) == place


@pytest.mark.parametrize(
    "docks, bottom",
    [
        ([], 800),
        ([rect(0, 595, 1280, 205)], 595),  # Onboard docked at the bottom
        ([rect(100, 700, 400, 100)], 700),  # a narrower dock still covers part of the bottom
        ([rect(0, 0, 60, 800)], 800),  # a dock down the left side
        ([rect(0, 0, 1280, 30)], 800),  # a panel at the top
        ([rect(1280, 595, 1280, 205)], 800),  # on the next monitor
        ([rect(0, 500, 1280, 100)], 800),  # floating, not along the bottom edge
    ],
)
def test_free_bottom(docks, bottom):
    assert window.free_bottom(rect(0, 0, 1280, 800), docks) == bottom


def test_free_bottom_of_a_work_area_without_the_dock():
    # The work area already leaves the dock out: nothing more is taken.
    assert window.free_bottom(rect(0, 0, 1280, 595), [rect(0, 595, 1280, 205)]) == 595


# T-W8
def test_no_button_without_tabula_acessibilidade(make_window, monkeypatch):
    monkeypatch.setattr(acessibilidade, "available", lambda: False)
    win = make_window(3)
    assert win.a11y_button is None
    assert not [w for w in walk(win) if "acessibilidade" in classes(w)]


def test_the_accessibility_dialog(make_window, fake_a11y, monkeypatch):
    monkeypatch.setattr(acessibilidade, "installed", lambda feature: feature != "leitor")
    fake_a11y["state"] = State(keyboard=True)
    win = make_window(3)
    win.a11y_button.clicked()
    settle(0.05)
    dialog = find_dialog()
    assert dialog.get_title() == "Accessibility"
    assert dialog.get_transient_for() is win and dialog.get_modal()
    switches = [dialog.switches[f] for f in FEATURES]
    assert [s.get_accessible().get_name() for s in switches] == [
        "Screen reader",
        "On-screen keyboard",
        "High contrast",
        "Larger text",
        "Dyslexia font",
    ]
    # Not installed: insensitive, and said so.
    assert not switches[0].get_sensitive()
    assert switches[0].get_accessible().get_description() == "Not installed on this computer."
    assert all(s.get_sensitive() for s in switches[1:])
    assert switches[2].get_accessible().get_description() == "Black text on a white background, with strong outlines."
    # The current state, and the first switch that can change has the focus.
    assert [s.get_active() for s in switches] == [False, True, False, False, False]
    assert dialog.get_focus() is switches[1]
    account = window.account_name()
    assert dialog.footer.get_text() == f"These choices are kept for the account {account} on this computer."

    # A change is saved, then applied: programs through the dispatcher, styles at once.
    switches[2].set_active(True)
    settle(0.05)
    assert fake_a11y["saved"] == [("contraste", True)]
    assert [acessibilidade.TOOL, "ligar", "contraste"] in fake_a11y["spawned"]
    assert color(win, "background-color") == "#FFFFFF"
    assert switches[2].get_sensitive()
    switches[1].set_active(False)
    settle(0.05)
    assert fake_a11y["saved"][-1] == ("teclado", False)
    assert fake_a11y["spawned"][-1] == [acessibilidade.TOOL, "desligar", "teclado"]
    assert dialog.footer.get_text() == f"These choices are kept for the account {account} on this computer."

    # A failed save still applies, and says so.
    fake_a11y["save_answer"] = False
    switches[3].set_active(True)
    settle(0.05)
    assert fake_a11y["spawned"][-1] == [acessibilidade.TOOL, "ligar", "texto-grande"]
    assert dialog.footer.get_text() == "Could not save this choice. It applies only until you leave."

    # Closing forgets the password and goes back to the launcher. Close is a
    # plain button next to the note, not one of the dialog's own buttons.
    dialog.close_button.clicked()
    settle(0.05)
    assert fake_a11y["revoked"] == 1
    assert not [t for t in Gtk.Window.list_toplevels() if isinstance(t, AccessibilityDialog) and t.get_visible()]


@pytest.mark.parametrize(
    "gecos, name",
    [
        ("Crianças pequenas", "Crianças pequenas"),
        ("Crianças pequenas,,,", "Crianças pequenas"),
        ("", "criancas"),
        (",,,", "criancas"),
    ],
)
def test_account_name(monkeypatch, gecos, name):
    entry = pwd.struct_passwd(("criancas", "x", 1001, 1001, gecos, "/home/criancas", "/bin/bash"))
    monkeypatch.setattr(window.pwd, "getpwuid", lambda uid: entry)
    assert window.account_name() == name


def test_dialog_footer_when_live(application, fake_a11y):
    parent = Gtk.Window()
    dialog = AccessibilityDialog(parent, State(), "criancas", live=True, on_style=lambda s: None)
    assert dialog.footer.get_text() == "On the USB stick, these choices last until the computer is turned off."
    dialog.destroy()
    dialog = AccessibilityDialog(parent, State(), "criancas", live=False, on_style=lambda s: None)
    assert dialog.footer.get_text() == "These choices are kept for the account criancas on this computer."
    dialog.destroy()
    parent.destroy()


def test_escape_closes_the_dialog(make_window, fake_a11y):
    win = make_window(3)
    win.a11y_button.clicked()
    settle(0.1)
    dialog = find_dialog()
    dialog.present()
    settle(0.1)
    key_press(dialog, Gdk.KEY_Escape)
    settle(0.1)
    assert fake_a11y["revoked"] == 1


def test_refused_password_opens_nothing(make_window, fake_a11y, monkeypatch):
    monkeypatch.setattr(acessibilidade, "request_access", lambda on_result: on_result(False))
    win = make_window(3)
    win.a11y_button.clicked()
    settle(0.05)
    assert not [t for t in Gtk.Window.list_toplevels() if isinstance(t, AccessibilityDialog)]
    assert fake_a11y["revoked"] == 0


# T-W9
class FakeKeybinder:
    def __init__(self, works: bool):
        self.works = works
        self.bound = []

    def init(self):
        pass

    def bind(self, accelerator, handler):
        self.bound.append(accelerator)
        return self.works


def test_screen_reader_key(make_window, fake_a11y, monkeypatch):
    win = make_window(3)
    monkeypatch.setattr(shortcuts, "_keybinder", lambda: None)
    assert shortcuts.bind_screen_reader(win) == "window"

    keybinder = FakeKeybinder(works=True)
    monkeypatch.setattr(shortcuts, "_keybinder", lambda: keybinder)
    assert shortcuts.bind_screen_reader(win) == "global"
    assert keybinder.bound == ["<Super><Alt>s"]
    monkeypatch.setattr(shortcuts, "_keybinder", lambda: FakeKeybinder(works=False))
    assert shortcuts.bind_screen_reader(win) == "window"

    monkeypatch.setattr(acessibilidade, "installed", lambda feature: feature != "leitor")
    assert shortcuts.bind_screen_reader(win) == "none"
    monkeypatch.setattr(acessibilidade, "installed", lambda feature: True)
    monkeypatch.setattr(acessibilidade, "available", lambda: False)
    assert shortcuts.bind_screen_reader(win) == "none"


def test_screen_reader_key_shows_a_banner(make_window, fake_a11y, monkeypatch):
    win = make_window(3)
    monkeypatch.setattr(win, "in_front", lambda: True)
    answers = iter([True, False])
    toggles = []

    def toggle(on_done):
        toggles.append(on_done)

    monkeypatch.setattr(acessibilidade, "toggle_reader", toggle)
    press = shortcuts._Toggle(win)
    press()
    press()  # ignored: the first one is still running
    assert len(toggles) == 1
    toggles[0](next(answers))
    assert win._message.get_text() == "Screen reader on. Press Super+Alt+S to turn it off."
    press()
    toggles[1](next(answers))
    assert win._message.get_text() == "Screen reader off."
    # Nothing is saved and no password is asked.
    assert fake_a11y["saved"] == [] and fake_a11y["revoked"] == 0


# D7: the volume keys in the kid session.
class FakeVolumeKeybinder(FakeKeybinder):
    def __init__(self, refuse=()):
        super().__init__(works=True)
        self.refuse = set(refuse)
        self.handlers = {}

    def bind(self, accelerator, handler):
        self.bound.append(accelerator)
        self.handlers[accelerator] = handler
        return accelerator not in self.refuse


def test_volume_keys_are_taken_for_the_whole_screen(make_window, monkeypatch):
    win = make_window(3)
    monkeypatch.setattr(window.volume, "available", lambda: True)
    keybinder = FakeVolumeKeybinder()
    monkeypatch.setattr(shortcuts, "_keybinder", lambda: keybinder)
    assert shortcuts.bind_volume(win) == "global"
    assert sorted(keybinder.bound) == ["XF86AudioLowerVolume", "XF86AudioMute", "XF86AudioRaiseVolume"]
    # Without Keybinder, or with a key another program took: only in the launcher.
    monkeypatch.setattr(shortcuts, "_keybinder", lambda: None)
    assert shortcuts.bind_volume(win) == "window"
    monkeypatch.setattr(shortcuts, "_keybinder", lambda: FakeVolumeKeybinder(refuse={"XF86AudioMute"}))
    assert shortcuts.bind_volume(win) == "window"
    # Without wpctl nothing is bound.
    monkeypatch.setattr(window.volume, "available", lambda: False)
    keybinder = FakeVolumeKeybinder()
    monkeypatch.setattr(shortcuts, "_keybinder", lambda: keybinder)
    assert shortcuts.bind_volume(win) == "none" and keybinder.bound == []


def test_volume_key_shows_the_level_over_another_app(make_window, monkeypatch):
    """GCompris in front: the volume shows above it, at the top middle of the screen, and goes away."""
    win = make_window(3)
    monkeypatch.setattr(win, "in_front", lambda: False)
    monkeypatch.setattr(window.volume, "available", lambda: True)
    levels = iter([window.volume.Level(40, False), window.volume.Level(40, True), None])
    actions = []

    def change(action):
        actions.append(action)
        return next(levels)

    monkeypatch.setattr(window.volume, "change", change)
    keybinder = FakeVolumeKeybinder()
    monkeypatch.setattr(shortcuts, "_keybinder", lambda: keybinder)
    shortcuts.bind_volume(win)

    keybinder.handlers["XF86AudioLowerVolume"]("XF86AudioLowerVolume")
    settle(0.1)
    indicator = win.volume_indicator
    assert actions == ["down"]
    assert indicator.get_visible() and not indicator.get_decorated()
    assert indicator.get_type_hint() == Gdk.WindowTypeHint.NOTIFICATION
    assert not indicator.get_accept_focus() and not indicator.get_focus_on_map()
    assert indicator.bar.get_value() == 40 and indicator.label.get_text() == "40%"
    accessible = indicator.label.get_accessible()
    assert accessible.get_role() == Atk.Role.NOTIFICATION
    assert accessible.get_name() == "Volume: 40%"
    assert indicator.icon.get_icon_name()[0] == "audio-volume-medium"
    monitor = window._primary_monitor().get_geometry()
    x, y = indicator.get_position()
    width = indicator.get_size()[0]
    assert x == monitor.x + (monitor.width - width) // 2 and y == monitor.y
    # The banner is left alone.
    assert not win._revealer.get_reveal_child() and win.notice is None

    keybinder.handlers["XF86AudioMute"]("XF86AudioMute")
    assert actions == ["down", "mute"]
    assert indicator.bar.get_value() == 0 and indicator.label.get_text() == "SOUND OFF"
    # Same width and place, so the indicator does not jump.
    settle(0.1)
    assert indicator.get_size()[0] == width and indicator.get_position() == (x, y)
    assert accessible.get_name() == "Sound off."
    assert indicator.icon.get_icon_name()[0] == "audio-volume-muted"

    # No sound server: nothing to show, and nothing breaks.
    keybinder.handlers["XF86AudioRaiseVolume"]("XF86AudioRaiseVolume")
    assert actions == ["down", "mute", "up"]
    assert indicator._timeout
    indicator._hide()
    assert not indicator.get_visible()
    win.destroy()
    assert win.volume_indicator is None


def test_volume_indicator_shrinks_back_after_larger_text(make_window, monkeypatch):
    """Larger text turned off: the indicator is as narrow as before, still in the middle."""
    win = make_window(3)
    level = window.volume.Level(40, False)
    main.apply_variants(State(large_text=True))
    win.show_volume(level)
    settle(0.1)
    indicator = win.volume_indicator
    win.show_volume(level)
    settle(0.1)
    large = indicator.get_size()[0]
    main.apply_variants(State())
    # GTK restyles lazily: the first press after the change may still measure the old font.
    for _ in range(2):
        win.show_volume(level)
        settle(0.1)
    width = indicator.get_size()[0]
    assert width < large
    assert width == indicator.get_preferred_width()[1]
    monitor = window._primary_monitor().get_geometry()
    assert indicator.get_position() == (monitor.x + (monitor.width - width) // 2, monitor.y)


def test_volume_keys_in_the_launcher_when_the_panel_has_them(make_window, monkeypatch):
    """The live system's Modo Infantil: inside Xfce the panel already holds the volume
    keys, so Keybinder cannot take them. They work in the launcher's own window."""
    win = make_window(3)
    monkeypatch.setattr(window.volume, "available", lambda: True)
    actions = []
    monkeypatch.setattr(window.volume, "change", lambda action: actions.append(action))
    keybinder = FakeVolumeKeybinder(refuse=shortcuts.VOLUME_KEYS)
    monkeypatch.setattr(shortcuts, "_keybinder", lambda: keybinder)
    assert shortcuts.bind_volume(win) == "window"
    for key in ("XF86AudioLowerVolume", "XF86AudioMute", "XF86AudioRaiseVolume"):
        keyval, modifiers = Gtk.accelerator_parse(key)
        assert keyval and Gtk.accel_groups_activate(win, keyval, modifiers)
    assert actions == ["down", "mute", "up"]


def test_bind_all_takes_every_key(make_window, fake_a11y, monkeypatch):
    win = make_window(3)
    monkeypatch.setattr(window.volume, "available", lambda: True)
    keybinder = FakeVolumeKeybinder()
    monkeypatch.setattr(shortcuts, "_keybinder", lambda: keybinder)
    assert shortcuts.bind_all(win) == {"leitor": "global", "volume": "global"}
    assert sorted(keybinder.bound) == ["<Super><Alt>s", *sorted(shortcuts.VOLUME_KEYS)]


class OneShotApplication:
    """Stands in for main.py's Gtk.Application: run() activates it once and
    returns. The window gets the tests' registered application (a process
    can register only one)."""

    def __init__(self, application):
        self._application = application
        self._on_activate = None

    def connect(self, signal, handler):
        assert signal == "activate"
        self._on_activate = handler

    def run(self, argv):
        self._on_activate(self._application)
        return 0


def test_starting_the_launcher_takes_the_keys(application, fake_a11y, monkeypatch):
    """D7: main.py takes Super+Alt+S and the volume keys once the window is up."""
    monkeypatch.setattr(Gtk, "Application", lambda **_kwargs: OneShotApplication(application))
    monkeypatch.setattr(main.config, "load", lambda override=None: [])
    monkeypatch.setattr(main.apps, "resolve", lambda entries: make_apps(3))
    monkeypatch.setattr(window.volume, "available", lambda: True)
    keybinder = FakeVolumeKeybinder()
    monkeypatch.setattr(shortcuts, "_keybinder", lambda: keybinder)
    try:
        assert main.main(["--windowed"]) == 1
        assert sorted(keybinder.bound) == ["<Super><Alt>s", *sorted(shortcuts.VOLUME_KEYS)]
    finally:
        for top in Gtk.Window.list_toplevels():
            if isinstance(top, window.LauncherWindow):
                top.exit_allowed = True
                top.destroy()
        settle()
