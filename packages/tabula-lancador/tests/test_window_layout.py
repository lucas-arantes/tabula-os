import pytest

gi = pytest.importorskip("gi")
try:
    gi.require_version("Gtk", "3.0")
    gi.require_version("Gdk", "3.0")
    gi.require_version("Atk", "1.0")
except ValueError:
    pytest.skip("GTK 3 is not installed", allow_module_level=True)

from tabula_lancador.window import columns_for  # noqa: E402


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
def test_columns_for(count, tile_width, available, columns):
    assert columns_for(count, tile_width, available) == columns
