import re
from pathlib import Path

import pytest

gi = pytest.importorskip("gi")
try:
    gi.require_version("Gtk", "3.0")
    gi.require_version("Gdk", "3.0")
    gi.require_version("Atk", "1.0")
except ValueError:
    pytest.skip("GTK 3 is not installed", allow_module_level=True)

from gi.repository import Gdk  # noqa: E402
from tabula_lancador.window import MIN_TILE_SCALE, TILE_CSS, covered_bottom, tile_layout, tile_room  # noqa: E402

STYLE = Path(__file__).resolve().parent.parent / "data/style.css"
TALL = 10_000  # a screen tall enough for any number of rows
BAR = 80  # the top bar's height at 1024x768
ONBOARD = 205  # a docked Onboard's height, with the Infantil layout


def rect(x: int, y: int, width: int, height: int) -> Gdk.Rectangle:
    r = Gdk.Rectangle()
    r.x, r.y, r.width, r.height = x, y, width, height
    return r


SCREEN = rect(0, 0, 1024, 768)
KEYBOARD = rect(0, 768 - ONBOARD, 1024, ONBOARD)


@pytest.mark.parametrize(
    ("count", "tile_width", "available", "columns"),
    [
        (3, 256, 976, 3),
        (4, 256, 976, 3),
        (5, 256, 1318, 3),
        (25, 256, 1872, 5),
        (2, 2000, 976, 1),
        # The old rule where the screen is wide enough.
        (1, 256, 1872, 1),
        (4, 256, 1872, 4),
        (6, 256, 1872, 3),
        (10, 256, 1872, 4),
        (30, 256, 2560, 5),
        # Nothing to show, or nonsense sizes, still give one column.
        (0, 256, 976, 1),
        (3, 0, 976, 3),
        (3, 256, 0, 1),
    ],
)
def test_columns_on_a_tall_screen(count, tile_width, available, columns):
    """With room enough downwards, as many columns as fit across, at most the old rule."""
    assert tile_layout(count, tile_width, 296, available, TALL)[0] == columns


@pytest.mark.parametrize(
    ("count", "tile", "room", "columns", "scale"),
    [
        # Fits as it is: no shrinking (1024x768 and 1280x800, four apps).
        (4, (296, 296), (976, 632), 3, 1.0),
        (4, (296, 296), (1232, 664), 4, 1.0),
        # Larger text with the dyslexia font, 1024x768: two columns would need
        # three rows; three columns need the tiles a little narrower.
        (5, (328, 296), (976, 632), 3, 976 / (3 * 328)),
        (6, (328, 296), (976, 632), 3, 976 / (3 * 328)),
        # Three rows: shrunk to fit downwards.
        (9, (296, 296), (976, 632), 3, 632 / (3 * 296)),
    ],
)
def test_shrinks_to_fit(count, tile, room, columns, scale):
    assert tile_layout(count, *tile, *room) == (columns, pytest.approx(scale))


def test_never_below_the_smallest_size():
    # 25 tiles on 1024x768 would need them a third of their size: they stop
    # at the smallest size, as many columns as fit across, and scroll.
    columns, scale = tile_layout(25, 296, 296, 976, 632)
    assert scale == MIN_TILE_SCALE
    assert columns == 4 and columns * 296 * scale <= 976
    # Already shrunk as far as allowed: as many columns as fit as they are.
    assert tile_layout(25, 208, 208, 976, 632, smallest=1.0) == (4, 1.0)
    assert tile_layout(25, 400, 400, 976, 632, smallest=1.0) == (2, 1.0)


def test_tile_sizes_are_the_style_sheet_ones():
    """TILE_CSS is what style.css gives .bloco, so a shrunk tile is a smaller copy of it."""
    css = STYLE.read_text(encoding="utf-8")
    block = re.search(r"\.tabula-lancador \.bloco \{([^}]*)\}", css).group(1)
    values = dict(re.findall(r"([a-z-]+):\s*(\d+)px;", block))
    assert {name: int(values[name]) for name in TILE_CSS} == TILE_CSS


@pytest.mark.parametrize(
    ("area", "docked", "covered"),
    [
        (SCREEN, [], 0),
        (SCREEN, [KEYBOARD], ONBOARD),
        # A panel at the top, a dock down a side, or Onboard floating: not along the bottom.
        (SCREEN, [rect(0, 0, 1024, 30), rect(0, 0, 60, 768), rect(200, 300, 600, 200)], 0),
        # A second monitor, right of the first: only its own docks count.
        (rect(1024, 0, 1280, 800), [KEYBOARD], 0),
        (rect(1024, 0, 1280, 800), [rect(1024, 595, 1280, 205)], 205),
    ],
)
def test_room_for_the_tiles(area, docked, covered):
    """The screen less the top bar, the grid's margins and the docks along the bottom edge."""
    assert covered_bottom(area, docked) == covered
    assert tile_room(area, docked, BAR) == (area.width - 48, area.height - covered - BAR - 48)


def test_room_without_a_dock():
    assert tile_room(SCREEN, [], BAR) == (976, 640)


def test_room_above_a_docked_keyboard():
    assert tile_room(SCREEN, [KEYBOARD], BAR) == (976, 435)


@pytest.mark.parametrize("count", [3, 4, 5, 6])
def test_every_row_fits_above_a_docked_keyboard(count):
    """With Onboard docked on a 1024x768 screen, the tiles shrink so that the bottom row is above it."""
    width, height = tile_room(SCREEN, [KEYBOARD], BAR)
    columns, scale = tile_layout(count, 296, 296, width, height)
    rows = -(-count // columns)
    assert scale >= MIN_TILE_SCALE
    assert columns * 296 * scale <= width
    assert BAR + 24 + rows * 296 * scale <= KEYBOARD.y
