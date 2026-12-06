#!/usr/bin/env python3
"""Builds the xfwm4 theme Tabula-AltoContraste from Tabula's xfwm4 theme.

It is the window border of the high-contrast option (tabula-acessibilidade):
black glyphs and title text on a white title bar, with a black outline. GTK
apps use GTK's built-in HighContrast theme, so only xfwm4 is built here.

Tabula's xfwm4 images name their colors with symbols (``s active_color_2``),
which xfwm4 fills from the GTK theme. Under HighContrast those colors would
not be Tabula's, so every color becomes a literal one from the `contrast`
design tokens:

- XPM: edges (left-*, right-*, bottom-*) get contrast-border, everything else
  contrast-titlebar. The title bar pieces (title-*, top-left-*, top-right-*)
  get a border-colored first row, and the corners also get the side edges'
  width in border color, so the outline runs around the whole window.
- SVG (drawn by xfwm4 over the XPM of the same name): black glyphs become
  opaque contrast-text. The round hover and press backgrounds (opacity 0.3 or
  less) stay as they are, so the glyph still shows on them. The white
  highlights along the top edge are hidden, so they do not cover the outline.
- themerc: title text in contrast-text (contrast-text-inactive for inactive
  windows), with no text shadow.

Usage: contraste-xfwm4.py TOKENS_JSON ORIGEM DESTINO
"""

from __future__ import annotations

import itertools
import json
import re
import shutil
import sys
from pathlib import Path

STRING = re.compile(r'^(\s*)"(.*)"(.*)$')
XPM_KEYS = {"c", "m", "g", "g4", "s"}
# Characters for the new border color, in order of preference.
NEW_CHARS = "#+@$%&*=-;:>,<1234567890abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
EDGES = ("left-", "right-", "bottom-")
TITLE_PIECES = ("title-", "top-left-", "top-right-")
# Glyphs drawn more transparent than this are the round hover and press
# backgrounds, not glyphs; they keep their opacity.
GLYPH_MIN_OPACITY = 0.3
STYLE = re.compile(r'style="([^"]*)"')
BLACK = {"#000", "#000000"}


def xpm_color_line(text: str, cpp: int) -> tuple[str, dict[str, str]]:
    """'. c #2C2C2C s active_color_2' -> ('.', {'c': '#2C2C2C', 's': 'active_color_2'})."""
    chars, rest = text[:cpp], text[cpp:]
    values: dict[str, list[str]] = {}
    key = None
    for word in rest.split():
        if word in XPM_KEYS:
            key = word
            values[key] = []
        elif key is not None:
            values[key].append(word)
    return chars, {k: " ".join(v) for k, v in values.items()}


def new_chars(used: set[str], cpp: int) -> str:
    for combo in itertools.product(NEW_CHARS, repeat=cpp):
        candidate = "".join(combo)
        if candidate not in used:
            return candidate
    raise ValueError("no free XPM color characters")


def xpm(text: str, name: str, tokens: dict[str, str], border_width: int) -> str:
    """The XPM with literal contrast colors (see the module docstring)."""
    lines = text.splitlines()
    strings = [i for i, line in enumerate(lines) if STRING.match(line)]
    if not strings:
        raise ValueError(f"{name}: no XPM data")

    def value(i: int) -> str:
        return STRING.match(lines[i]).group(2)

    def put(i: int, new: str) -> None:
        indent, _, tail = STRING.match(lines[i]).groups()
        lines[i] = f'{indent}"{new}"{tail}'

    header = value(strings[0]).split()
    width, height, ncolors, cpp = (int(v) for v in header[:4])
    color_rows = strings[1 : 1 + ncolors]
    pixel_rows = strings[1 + ncolors : 1 + ncolors + height]
    edge = name.startswith(EDGES)
    fill = tokens["contrast-border"] if edge else tokens["contrast-titlebar"]

    transparent: set[str] = set()
    used: set[str] = set()
    for i in color_rows:
        chars, values = xpm_color_line(value(i), cpp)
        used.add(chars)
        if values.get("c", "").lower() == "none":
            transparent.add(chars)
            continue
        put(i, f"{chars} c {fill}")

    if name.startswith(TITLE_PIECES) and not edge:
        border = new_chars(used, cpp)
        changed = False
        # Columns of the outline: the first row, plus the side edge's width
        # on the outer side of each corner row.
        for row, i in enumerate(pixel_rows):
            pixels = [value(i)[k : k + cpp] for k in range(0, width * cpp, cpp)]
            opaque = [k for k, p in enumerate(pixels) if p not in transparent]
            if row == 0:
                outline = opaque
            elif name.startswith("top-left-"):
                outline = opaque[:border_width]
            elif name.startswith("top-right-"):
                outline = opaque[-border_width:] if border_width else []
            else:
                outline = []
            for k in outline:
                pixels[k] = border
                changed = True
            put(i, "".join(pixels))
        if changed:
            header[2] = str(ncolors + 1)
            head = " ".join(header) + (" " if value(strings[0]).endswith(" ") else "")
            put(strings[0], head)
            indent, _, _ = STRING.match(lines[color_rows[-1]]).groups()
            lines.insert(color_rows[-1] + 1, f'{indent}"{border} c {tokens["contrast-border"]}",')
    return "\n".join(lines) + ("\n" if text.endswith("\n") else "")


def svg_style(style: str, tokens: dict[str, str]) -> str:
    """One style attribute: black glyphs opaque in contrast-text, highlights hidden."""
    declarations = [d for d in style.split(";") if d.strip()]
    props = {d.split(":", 1)[0].strip(): d.split(":", 1)[1].strip() for d in declarations if ":" in d}
    black = props.get("fill", "").lower() in BLACK
    out = []
    for d in declarations:
        key, _, val = d.partition(":")
        key = key.strip()
        if key == "fill" and black:
            d = f"fill:{tokens['contrast-text']}"
        elif key == "opacity":
            if black and float(val) > GLYPH_MIN_OPACITY:
                d = "opacity:1"
            elif not black:
                d = "opacity:0"
        out.append(d)
    return ";".join(out)


def svg(text: str, tokens: dict[str, str]) -> str:
    return STYLE.sub(lambda m: f'style="{svg_style(m.group(1), tokens)}"', text)


def themerc(text: str, tokens: dict[str, str]) -> str:
    out = []
    for line in text.splitlines():
        key = line.split("=", 1)[0].strip()
        if key in ("active_text_shadow_color", "inactive_text_shadow_color"):
            continue
        if key == "active_text_color":
            line = f"active_text_color={tokens['contrast-text']}"
        elif key == "inactive_text_color":
            line = f"inactive_text_color={tokens['contrast-text-inactive']}"
        out.append(line)
    return "\n".join(out) + "\n"


def edge_width(folder: Path) -> int:
    """Width of the side edges (left-active.xpm), which the corners continue."""
    left = folder / "left-active.xpm"
    if not left.is_file():
        return 0
    for line in left.read_text(encoding="utf-8").splitlines():
        m = STRING.match(line)
        if m:
            return int(m.group(2).split()[0])
    return 0


def build(tokens: dict[str, str], origem: Path, destino: Path) -> None:
    if destino.exists():
        shutil.rmtree(destino)
    shutil.copytree(origem, destino)
    width = edge_width(origem)
    for path in sorted(destino.iterdir()):
        if path.suffix == ".xpm":
            path.write_text(xpm(path.read_text(encoding="utf-8"), path.name, tokens, width), encoding="utf-8")
        elif path.suffix == ".svg":
            path.write_text(svg(path.read_text(encoding="utf-8"), tokens), encoding="utf-8")
        elif path.name == "themerc":
            path.write_text(themerc(path.read_text(encoding="utf-8"), tokens), encoding="utf-8")


def main() -> int:
    if len(sys.argv) != 4:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2
    tokens = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    build(tokens, Path(sys.argv[2]), Path(sys.argv[3]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
