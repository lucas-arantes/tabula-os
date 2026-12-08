"""Selected items: the text must read on the selection color.

Thunar draws a selected file's name in two steps: GTK's CSS gives the text
color (the .view:selected rule) and, with file highlighting on (Thunar's
default), Thunar paints the background itself with the named color
theme_selected_bg_color. Orchis sets that name to the accent (Lousa) while
Tabula's .view:selected rule has dark text, so the name was dark on dark blue.
The same checks cover the desktop icons' labels and every other rule for a
selected state. Firefox builds its accent color from the same names unless
the theme names an accent, so the theme names it, and today's date in a GTK 4
calendar must not look selected.

The tests on the compiled theme read build/root, so they run in the package
build (dh_auto_test runs after build-tema.sh) and are skipped elsewhere. Set
TABULA_TEMA_BUILD to a built root (build/root or an unpacked package) to run
them by hand.
"""

from __future__ import annotations

import colorsys
import os
import re
import sys
from pathlib import Path

import pytest

PKG = Path(__file__).resolve().parents[1]
# The package build copies design/ into the package; in the repo it is two
# folders up (as in build-tema.sh).
DESIGN = PKG / "design" if (PKG / "design" / "gen_tokens.py").is_file() else PKG.parents[1] / "design"
sys.path.insert(0, str(DESIGN))

import gen_tokens  # noqa: E402

TOKENS = gen_tokens.flatten(gen_tokens.load(DESIGN / "tokens.yaml"))
BUILD = Path(os.environ.get("TABULA_TEMA_BUILD", PKG / "build" / "root"))
THEMES = BUILD / "usr" / "share" / "themes"
# WCAG AA for normal text. The design tokens ask 7:1 of the selection pair.
MINIMUM = 4.5
NAMED_PAIRS = [
    ("theme_selected_fg_color", "theme_selected_bg_color"),
    ("theme_unfocused_selected_fg_color", "theme_unfocused_selected_bg_color"),
]
# Firefox reads these first and falls back to theme_selected_*.
ACCENT_PAIR = ("accent_fg_color", "accent_bg_color")
# Today's date in a GTK 4 calendar, not selected and selected.
TODAY = "calendar > grid > label.today:not(:selected)"
TODAY_SELECTED = "calendar > grid > label.today:selected"
# Thunar paints theme_unfocused_selected_bg_color at half opacity when its
# window is not the active one (ALPHA_BACKDROP in thunar-util.h).
THUNAR_BACKDROP_ALPHA = 0.5
# GTK nodes of a selected file name: the icon view (ExoIconView) and the
# details view (GtkTreeView).
THUNAR_TEXT = [".view:selected", "treeview.view:selected"]
DESKTOP_LABEL = "XfdesktopIconView.view:selected"

RGBA = tuple[float, float, float, float]
NAMES: dict[str, RGBA] = {
    "white": (255, 255, 255, 1),
    "black": (0, 0, 0, 1),
    "transparent": (0, 0, 0, 0),
}


def parse(css: str) -> tuple[dict[str, str], list[tuple[list[str], dict[str, str]]]]:
    """({named color: expression}, [(selectors, declarations)]) in file order.

    A later @define-color replaces an earlier one everywhere: GTK looks the
    names up when it computes a style, not where they are used.
    """
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    named: dict[str, str] = {}
    rules: list[tuple[list[str], dict[str, str]]] = []
    i = 0
    while True:
        i = re.compile(r"\s*").match(css, i).end()
        if i >= len(css):
            break
        if css.startswith("@define-color", i):
            end = css.index(";", i)
            name, value = css[i + len("@define-color") : end].split(None, 1)
            named[name] = value.strip()
            i = end + 1
            continue
        brace = css.index("{", i)
        if css[i] == "@":
            semicolon = css.find(";", i)
            if semicolon != -1 and semicolon < brace:
                i = semicolon + 1
                continue
            depth, j = 0, brace
            while True:
                depth += {"{": 1, "}": -1}.get(css[j], 0)
                if depth == 0:
                    break
                j += 1
            i = j + 1
            continue
        end = css.index("}", brace)
        selectors = [" ".join(s.split()) for s in css[i:brace].split(",")]
        declarations = {}
        for declaration in css[brace + 1 : end].split(";"):
            if ":" in declaration:
                prop, value = declaration.split(":", 1)
                declarations[prop.strip()] = value.strip()
        rules.append((selectors, declarations))
        i = end + 1
    return named, rules


def _arguments(text: str) -> list[str]:
    args, depth, start = [], 0, 0
    for i, c in enumerate(text):
        depth += {"(": 1, ")": -1}.get(c, 0)
        if c == "," and depth == 0:
            args.append(text[start:i])
            start = i + 1
    args.append(text[start:])
    return [a.strip() for a in args]


def color(expression: str, named: dict[str, str]) -> RGBA:
    """A GTK CSS color: #hex, a name, @name, rgb(a), alpha, mix, shade."""
    e = expression.strip()
    if e.startswith("@"):
        return color(named[e[1:]], named)
    if e in NAMES:
        return NAMES[e]
    if re.fullmatch(r"#[0-9a-fA-F]{3}", e):
        e = "#" + "".join(c * 2 for c in e[1:])
    if re.fullmatch(r"#[0-9a-fA-F]{6}([0-9a-fA-F]{2})?", e):
        alpha = int(e[7:9], 16) / 255 if len(e) == 9 else 1.0
        return (int(e[1:3], 16), int(e[3:5], 16), int(e[5:7], 16), alpha)
    call = re.fullmatch(r"([a-z]+)\((.*)\)", e, re.S)
    if not call:
        raise ValueError(f"not a color: {expression}")
    function, args = call.group(1), _arguments(call.group(2))
    if function in ("rgb", "rgba"):
        r, g, b = (float(a) for a in args[:3])
        return (r, g, b, float(args[3]) if len(args) > 3 else 1.0)
    if function == "alpha":
        r, g, b, a = color(args[0], named)
        return (r, g, b, a * float(args[1]))
    if function == "mix":
        first, second, amount = color(args[0], named), color(args[1], named), float(args[2])
        return tuple(x * (1 - amount) + y * amount for x, y in zip(first, second, strict=True))
    if function in ("shade", "lighter", "darker"):
        factor = {"lighter": 1.3, "darker": 0.7}.get(function) or float(args[1])
        r, g, b, a = color(args[0], named)
        h, lightness, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
        r, g, b = colorsys.hls_to_rgb(h, min(1.0, lightness * factor), min(1.0, s * factor))
        return (r * 255, g * 255, b * 255, a)
    raise ValueError(f"unknown color function: {expression}")


def over(top: RGBA, bottom: RGBA) -> RGBA:
    """top painted over an opaque bottom."""
    a = top[3]
    return (*(t * a + b * (1 - a) for t, b in zip(top[:3], bottom[:3], strict=True)), 1.0)


def hex_color(c: RGBA) -> str:
    return "#" + "".join(f"{round(x):02X}" for x in c[:3])


def ratio(text: RGBA, background: RGBA, base: RGBA) -> float:
    """Contrast of text on a background, both laid on the opaque base."""
    background = over(background, base)
    return gen_tokens.contrast(hex_color(over(text, background)), hex_color(background))


def value(rules, selector: str, prop: str) -> str | None:
    """The last value a rule naming exactly this selector gives the property."""
    found = None
    for selectors, declarations in rules:
        if selector in selectors and prop in declarations:
            found = declarations[prop]
    return found


def css_files(gtk: str = "[34]") -> list[Path]:
    return sorted(THEMES.glob(f"Tabula*/gtk-{gtk}.0/gtk*.css"))


def load(path: Path | None):
    if path is None:
        pytest.skip(f"theme not built ({THEMES})")
    named, rules = parse(path.read_text(encoding="utf-8"))
    base = color(value(rules, ".view", "background-color"), named)
    assert base[3] == 1, "the view background is not opaque"
    return named, rules, base


def variant_of(path: Path) -> str:
    """The light theme's gtk-dark.css is the dark one, for programs that ask for it."""
    dark = path.relative_to(THEMES).parts[0].startswith("Tabula-Dark") or path.name == "gtk-dark.css"
    return "dark" if dark else "light"


def name(path: Path | None) -> str | None:
    return path and str(path.relative_to(THEMES))


@pytest.fixture(scope="module", params=css_files() or [None], ids=name)
def theme(request):
    return load(request.param)


# Thunar and xfdesktop are GTK 3 programs.
@pytest.fixture(scope="module", params=css_files("3") or [None], ids=name)
def gtk3(request):
    return load(request.param)


def test_style_sets_the_named_selection_colors():
    """Checked on the source too, so lint catches it without a theme build."""
    style = (PKG / "sass" / "_tabula-style.scss").read_text(encoding="utf-8")
    defined = dict(re.findall(r"^@define-color\s+(\w+)\s+#\{\$([\w-]+)\};", style, re.M))
    for fg, bg in NAMED_PAIRS:
        assert defined.get(bg) == "selection", f"_tabula-style.scss: {bg} is not $selection"
        assert defined.get(fg) == "on-selection", f"_tabula-style.scss: {fg} is not $on-selection"


def test_style_sets_the_named_accent():
    """Firefox's accent stays Lousa, with the text Orchis gives it."""
    style = (PKG / "sass" / "_tabula-style.scss").read_text(encoding="utf-8")
    defined = dict(re.findall(r"^@define-color\s+(\w+)\s+#\{(.+)\};", style, re.M))
    assert defined.get("accent_bg_color") == "$primary"
    assert defined.get("accent_fg_color") == "on($primary)"


@pytest.mark.parametrize("variant", ["light", "dark"])
def test_selection_tokens(variant):
    fg, bg = TOKENS[f"{variant}-on-selection"], TOKENS[f"{variant}-selection"]
    assert gen_tokens.contrast(fg, bg) >= MINIMUM


def test_parse_and_color():
    named, rules = parse(
        "@define-color a #2F3E4E; /* x { } */ @keyframes k { to { color: red; } }\n"
        ".view:selected,\nrow:selected { color: white; background-color: alpha(@a, 0.5); }\n"
        "@define-color a #FFFFFF;"
    )
    assert named == {"a": "#FFFFFF"}
    assert rules == [([".view:selected", "row:selected"], {"color": "white", "background-color": "alpha(@a, 0.5)"})]
    assert color(value(rules, "row:selected", "background-color"), named) == (255, 255, 255, 0.5)
    assert color("rgba(47, 62, 78, 0.2)", named) == (47, 62, 78, 0.2)
    assert hex_color(color("mix(#000000, #FFFFFF, 0.5)", named)) == "#808080"
    assert round(ratio(NAMES["white"], color("#2F3E4E", named), NAMES["white"]), 1) == 10.9


def test_named_selection_pairs(theme):
    named, _, base = theme
    for fg, bg in NAMED_PAIRS:
        contrast = ratio(color(f"@{fg}", named), color(f"@{bg}", named), base)
        assert contrast >= MINIMUM, f"{fg} on {bg}: {contrast:.2f}"


@pytest.mark.parametrize("path", css_files() or [None], ids=name)
def test_named_accent(path):
    named, _, base = load(path)
    missing = [n for n in ACCENT_PAIR if n not in named]
    assert not missing, f"not defined: {missing}"
    fg, bg = (color(f"@{n}", named) for n in ACCENT_PAIR)
    assert hex_color(bg) == TOKENS[f"{variant_of(path)}-accent"].upper()
    assert bg[3] == 1
    contrast = ratio(fg, bg, base)
    assert contrast >= MINIMUM, f"accent: {contrast:.2f}"


@pytest.mark.parametrize("path", css_files("4") or [None], ids=name)
def test_calendar_today_is_not_selected(path):
    """Today's date reads on the calendar and differs from a selected today."""
    named, rules, base = load(path)
    today = {p: color(value(rules, TODAY, p), named) for p in ("color", "background-color")}
    selected = {p: color(value(rules, TODAY_SELECTED, p), named) for p in ("color", "background-color")}
    contrast = ratio(today["color"], today["background-color"], base)
    assert contrast >= MINIMUM, f"{TODAY}: {contrast:.2f}"
    assert hex_color(over(today["background-color"], base)) != hex_color(over(selected["background-color"], base))
    assert value(rules, TODAY, "box-shadow"), f"{TODAY}: no ring"


@pytest.mark.parametrize("selector", THUNAR_TEXT)
def test_thunar_selected_name(gtk3, selector):
    named, rules, base = gtk3
    text = color(value(rules, selector, "color"), named)
    css_background = color(value(rules, selector, "background-color"), named)
    backgrounds = {
        # File highlighting off: GTK's own selected background.
        "CSS": over(css_background, base),
        # File highlighting on, the window active and not active.
        "theme_selected_bg_color": over(color("@theme_selected_bg_color", named), base),
        "theme_unfocused_selected_bg_color": over(
            (*color("@theme_unfocused_selected_bg_color", named)[:3], THUNAR_BACKDROP_ALPHA),
            over(css_background, base),
        ),
    }
    for name, background in backgrounds.items():
        contrast = ratio(text, background, base)
        assert contrast >= MINIMUM, f"{selector} text on {name}: {contrast:.2f}"


def test_desktop_selected_label(gtk3):
    named, rules, base = gtk3
    text = color(value(rules, DESKTOP_LABEL, "color"), named)
    background = color(value(rules, DESKTOP_LABEL, "background-color"), named)
    assert background[3] == 1, "a see-through label background depends on the wallpaper"
    contrast = ratio(text, background, base)
    assert contrast >= MINIMUM, f"{DESKTOP_LABEL}: {contrast:.2f}"
    assert value(rules, DESKTOP_LABEL, "text-shadow") == "none"


def test_every_selected_rule_with_both_colors(theme):
    """Any rule for a selected state that sets text and background together.

    Each selector gets the values of the last rules that name it, as in the
    cascade. Disabled text is left out: WCAG asks no contrast of it.
    """
    named, rules, base = theme
    selected: dict[str, dict[str, str]] = {}
    for selectors, declarations in rules:
        for selector in selectors:
            state = re.sub(r":not\([^)]*\)", "", selector)
            if ":selected" in state and ":disabled" not in state:
                colors = {p: v for p, v in declarations.items() if p in ("color", "background-color")}
                selected.setdefault(selector, {}).update(colors)
    failures = []
    for selector, colors in selected.items():
        if len(colors) < 2:
            continue
        try:
            text, background = color(colors["color"], named), color(colors["background-color"], named)
        except ValueError:
            continue
        contrast = ratio(text, background, base)
        if contrast < MINIMUM:
            failures.append(f"{selector}: {contrast:.2f}")
    assert not failures, failures
