"""The launcher's style files: the accessibility layers and the fallback colors."""

import re
from pathlib import Path

import pytest

PACKAGE = Path(__file__).resolve().parent.parent
DATA = PACKAGE / "data"
VARIANTS = sorted((DATA / "acessibilidade").glob("*.css"))
# design/ is next to the package in a package build, two levels up in the repository.
TOKENS = next(
    (p for p in (PACKAGE / "design/tokens.yaml", PACKAGE.parents[1] / "design/tokens.yaml") if p.is_file()), None
)
DEFINE = re.compile(r"@define-color\s+([a-z0-9_]+)\s+([^;]+);")
USE = re.compile(r"@([a-z][a-z0-9_]*)")


def defined_colors() -> dict[str, str]:
    return dict(DEFINE.findall((DATA / "cores-padrao.css").read_text(encoding="utf-8")))


def used_colors(path: Path) -> set[str]:
    text = re.sub(r"/\*.*?\*/", "", path.read_text(encoding="utf-8"), flags=re.S)
    return set(USE.findall(DEFINE.sub("", text)))


def test_the_three_variants_exist():
    assert [p.name for p in VARIANTS] == ["alto-contraste.css", "dislexia.css", "texto-grande.css"]


@pytest.mark.parametrize("path", [DATA / "style.css", *VARIANTS], ids=lambda p: p.name)
def test_every_color_used_is_defined(path):
    missing = used_colors(path) - set(defined_colors())
    assert not missing, f"{path.name} uses colors that cores-padrao.css does not define: {sorted(missing)}"


def test_high_contrast_uses_only_the_contrast_colors():
    path = DATA / "acessibilidade/alto-contraste.css"
    used = used_colors(path)
    assert used and all(name.startswith("contrast_") for name in used), sorted(used)
    text = re.sub(r"/\*.*?\*/", "", path.read_text(encoding="utf-8"), flags=re.S)
    assert not re.search(r"#[0-9A-Fa-f]{3}|\brgba?\(|\balpha\(|\b(black|white)\b", text), "a literal color"


def test_fallback_defines_the_ten_contrast_colors():
    contrast = {name for name in defined_colors() if name.startswith("contrast_")}
    assert contrast == {
        f"contrast_{key}"
        for key in (
            "bg",
            "surface",
            "text",
            "text_inactive",
            "border",
            "hover",
            "focus",
            "notice",
            "on_notice",
            "titlebar",
        )
    }


def test_fallback_colors_equal_the_design_tokens():
    if TOKENS is None:
        pytest.skip("design/tokens.yaml is not reachable")
    yaml = pytest.importorskip("yaml")
    tokens = yaml.safe_load(TOKENS.read_text(encoding="utf-8"))

    def resolve(value):
        m = re.fullmatch(r"\{([a-z0-9-]+)\.([a-z0-9-]+)\}", str(value))
        return resolve(tokens[m.group(1)][m.group(2)]) if m else str(value)

    wrong = {}
    for name, value in defined_colors().items():
        group, key = name.split("_", 1)
        token = tokens.get(group, {}).get(key.replace("_", "-"))
        if token is None or resolve(token).upper() != value.strip().upper():
            wrong[name] = (value, token and resolve(token))
    assert not wrong, f"cores-padrao.css differs from design/tokens.yaml: {wrong}"


def test_every_layer_loads_with_the_fallback_colors():
    gi = pytest.importorskip("gi")
    try:
        gi.require_version("Gtk", "3.0")
    except ValueError:
        pytest.skip("GTK 3 is not installed")
    from gi.repository import Gtk

    base = (DATA / "cores-padrao.css").read_text(encoding="utf-8") + (DATA / "style.css").read_text(encoding="utf-8")
    for path in [None, *VARIANTS]:
        errors: list[str] = []
        provider = Gtk.CssProvider()
        provider.connect("parsing-error", lambda _p, _s, err, found=errors: found.append(err.message))
        css = base + (path.read_text(encoding="utf-8") if path else "")
        provider.load_from_data(css.encode("utf-8"))
        assert not errors, f"{path.name if path else 'style.css'}: {errors}"


def test_larger_text_sizes_equal_the_design_tokens():
    if TOKENS is None:
        pytest.skip("design/tokens.yaml is not reachable")
    yaml = pytest.importorskip("yaml")
    kinds = yaml.safe_load(TOKENS.read_text(encoding="utf-8"))["type"]
    text = re.sub(r"/\*.*?\*/", "", (DATA / "acessibilidade/texto-grande.css").read_text(encoding="utf-8"), flags=re.S)
    rules = re.findall(r"([^{}]+)\{[^}]*?font-size:\s*(\d+)px", text)
    sizes = {selector.strip(): int(size) for selector, size in rules}
    assert sizes == {
        ".tabula-lancador .rotulo": kinds["kids-label-large-size"],
        ".tabula-lancador .sair, .tabula-lancador .acessibilidade": kinds["kids-button-large-size"],
        ".tabula-lancador .aviso": kinds["kids-notice-large-size"],
        ".tabula-acessibilidade": kinds["kids-notice-large-size"],
    }
