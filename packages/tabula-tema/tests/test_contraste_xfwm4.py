"""contraste-xfwm4.py: the high-contrast xfwm4 theme (Tabula-AltoContraste).

The fixtures are copies of files from Tabula's built xfwm4 theme (Orchis with
Tabula's colors): a button glyph in three states, side and bottom edges, title pieces,
both top corners and themerc.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

PKG = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "xfwm4"
SCRIPT = PKG / "contraste-xfwm4.py"
# The package build copies design/ into the package; in the repo it is two
# folders up (as in build-tema.sh).
DESIGN = PKG / "design" if (PKG / "design" / "gen_tokens.py").is_file() else PKG.parents[1] / "design"
sys.path.insert(0, str(DESIGN))

import gen_tokens  # noqa: E402

TOKENS = gen_tokens.flatten(gen_tokens.load(DESIGN / "tokens.yaml"))
EDGE = re.compile(r"^(left|right|bottom)-")
TITLE_PIECE = re.compile(r"^(title|top-left|top-right)-")


@pytest.fixture(scope="module")
def tema(tmp_path_factory) -> Path:
    base = tmp_path_factory.mktemp("tema")
    tokens = base / "tokens.json"
    tokens.write_text(json.dumps(TOKENS), encoding="utf-8")
    destino = base / "Tabula-AltoContraste" / "xfwm4"
    subprocess.run([sys.executable, str(SCRIPT), str(tokens), str(FIXTURES), str(destino)], check=True)
    return destino


def xpm(path: Path) -> tuple[list[str], dict[str, str], list[str]]:
    """(header words, {chars: color}, pixel rows) of a one-char-per-pixel XPM."""
    strings = re.findall(r'^\s*"(.*)"', path.read_text(encoding="utf-8"), re.M)
    header = strings[0].split()
    ncolors = int(header[2])
    colors = {}
    for line in strings[1 : 1 + ncolors]:
        words = line[1:].split()
        colors[line[0]] = words[words.index("c") + 1]
    return header, colors, strings[1 + ncolors :]


def styles(path: Path) -> list[dict[str, str]]:
    found = []
    for style in re.findall(r'style="([^"]*)"', path.read_text(encoding="utf-8")):
        found.append(dict(d.split(":", 1) for d in style.split(";") if ":" in d))
    return found


def blend(fg: str, bg: str, alpha: float) -> str:
    parts = [round(int(fg[i : i + 2], 16) * alpha + int(bg[i : i + 2], 16) * (1 - alpha)) for i in (1, 3, 5)]
    return "#" + "".join(f"{p:02X}" for p in parts)


def test_every_fixture_is_built(tema):
    assert sorted(p.name for p in tema.iterdir()) == sorted(p.name for p in FIXTURES.iterdir())


def test_no_color_symbols_remain(tema):
    for path in tema.glob("*.xpm"):
        text = path.read_text(encoding="utf-8")
        assert " s active_" not in text and " s inactive_" not in text, path.name
        assert re.search(r'"[^"]* c [^"]* s ', text) is None, path.name


def test_edges_are_black(tema):
    for path in tema.glob("*.xpm"):
        if not EDGE.match(path.name):
            continue
        _, colors, _ = xpm(path)
        opaque = {c for c in colors.values() if c.lower() != "none"}
        assert opaque == {"#000000"} == {TOKENS["contrast-border"]}, path.name


def test_title_pieces_are_white_with_a_black_first_row(tema):
    for path in tema.glob("*.xpm"):
        if not TITLE_PIECE.match(path.name):
            continue
        header, colors, rows = xpm(path)
        assert int(header[2]) == len(colors), f"{path.name}: color count"
        assert len(rows) == int(header[1]), f"{path.name}: row count"
        assert all(len(row) == int(header[0]) for row in rows), path.name
        _, original, _ = xpm(FIXTURES / path.name)
        assert len(colors) == len(original) + 1, f"{path.name}: one new color"
        transparent = {k for k, c in colors.items() if c.lower() == "none"}
        assert {c for k, c in colors.items() if k not in transparent} == {
            TOKENS["contrast-titlebar"],
            TOKENS["contrast-border"],
        }
        first = [colors[p] for p in rows[0] if p not in transparent]
        assert first and set(first) == {TOKENS["contrast-border"]}, f"{path.name}: first row"
        assert TOKENS["contrast-titlebar"] in {colors[p] for row in rows[1:] for p in row}, path.name


def test_corners_continue_the_side_edges(tema):
    _, colors, rows = xpm(tema / "top-left-active.xpm")
    border = {k for k, c in colors.items() if c == TOKENS["contrast-border"]}
    assert rows[1] == "   ##...".replace("#", next(iter(border)))
    assert all(row[:2] in {b * 2 for b in border} for row in rows[5:])
    _, colors, rows = xpm(tema / "top-right-inactive.xpm")
    border = {k for k, c in colors.items() if c == TOKENS["contrast-border"]}
    assert all(row[-2:] in {b * 2 for b in border} for row in rows[5:])
    assert all(c == TOKENS["contrast-titlebar"] for row in rows[5:] for c in (colors[p] for p in row[:-2]))


def test_svg_glyphs_are_opaque_and_highlights_hidden(tema):
    for path in tema.glob("*.svg"):
        for style in styles(path):
            if "opacity" not in style:
                continue
            opacity = float(style["opacity"])
            if style.get("fill", "").lower() in ("#000", "#000000"):
                assert style["fill"] == TOKENS["contrast-text"], path.name
                # Glyphs are opaque; the round hover/press backgrounds (0.3 or
                # less) keep their opacity so the glyph shows on them.
                assert not 0.3 < opacity < 1, f"{path.name}: opacity {opacity}"
            else:
                assert opacity == 0, f"{path.name}: highlight over the outline"
    pressed = [float(s["opacity"]) for s in styles(tema / "close-pressed.svg") if "opacity" in s]
    assert sorted(pressed) == [0.3, 1.0]


def test_glyph_and_title_text_contrast(tema):
    titlebar = TOKENS["contrast-titlebar"]
    for path in tema.glob("*.svg"):
        for style in styles(path):
            if style.get("fill", "").lower() not in ("#000", "#000000"):
                continue
            opacity = float(style.get("opacity", 1))
            if opacity <= 0.3:
                continue
            color = blend(style["fill"], titlebar, opacity)
            assert gen_tokens.contrast(color, titlebar) >= 7, path.name
    themerc = dict(
        line.split("=", 1) for line in (tema / "themerc").read_text(encoding="utf-8").splitlines() if "=" in line
    )
    assert themerc["active_text_color"] == TOKENS["contrast-text"]
    assert themerc["inactive_text_color"] == TOKENS["contrast-text-inactive"]
    for key in ("active_text_color", "inactive_text_color"):
        assert gen_tokens.contrast(themerc[key], titlebar) >= 7
    assert not any(key.endswith("_text_shadow_color") for key in themerc)
    # Every other line stays as it was.
    original = (FIXTURES / "themerc").read_text(encoding="utf-8").splitlines()
    built = (tema / "themerc").read_text(encoding="utf-8").splitlines()
    assert [line for line in built if "_text_" not in line] == [line for line in original if "_text_" not in line]


def test_usage_error(tmp_path):
    result = subprocess.run([sys.executable, str(SCRIPT), "x"], capture_output=True, text=True)
    assert result.returncode == 2
    assert "Usage" in result.stderr
