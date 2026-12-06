from tabula_lancador import apps
from tabula_lancador.config import AppEntry


class FakeInfo:
    def __init__(self, name, commandline, icon="icon", description=None):
        self._name, self._commandline, self._icon = name, commandline, icon
        self._description = description

    def get_name(self):
        return self._name

    def get_description(self):
        return self._description

    def get_commandline(self):
        return self._commandline

    def get_icon(self):
        return self._icon


def test_exec_to_argv_drops_field_codes():
    assert apps.exec_to_argv("gcompris-qt %U") == ["gcompris-qt"]
    assert apps.exec_to_argv("app --file=%f --x") == ["app", "--file=", "--x"]
    assert apps.exec_to_argv('app "two words" 100%%') == ["app", "two words", "100%"]


def test_to_label_handles_accents():
    assert apps.to_label("Ação e Música") == "AÇÃO E MÚSICA"


def test_resolve_picks_first_installed_alternative_and_keeps_order():
    installed = {
        "b.desktop": FakeInfo("Bee", "bee"),
        "c.desktop": FakeInfo("Cee", "cee %F"),
    }
    entries = [AppEntry(("missing.desktop", "c.desktop")), AppEntry(("b.desktop",), "ABELHA")]
    result = apps.resolve(entries, lookup=installed.get)
    assert [(a.desktop_id, a.label, a.argv) for a in result] == [
        ("c.desktop", "CEE", ["cee"]),
        ("b.desktop", "ABELHA", ["bee"]),
    ]


def test_resolve_skips_apps_that_are_not_installed_or_have_no_command():
    installed = {"empty.desktop": FakeInfo("Empty", "")}
    entries = [AppEntry(("gone.desktop",)), AppEntry(("empty.desktop",))]
    assert apps.resolve(entries, lookup=installed.get) == []


def test_to_accessible_name():
    assert apps.to_accessible_name("PROGRAMAR", "Scratch", "x.desktop") == "Programar"
    assert apps.to_accessible_name("DESENHAR E PINTAR", None, "x.desktop") == "Desenhar e pintar"
    assert apps.to_accessible_name(None, "Tux Paint", "tuxpaint.desktop") == "Tux Paint"
    assert apps.to_accessible_name(None, "GCOMPRIS", "g.desktop") == "Gcompris"
    assert apps.to_accessible_name(None, None, "tuxpaint.desktop") == "tuxpaint.desktop"
    assert apps.to_accessible_name("", "", "x.desktop") == "x.desktop"
    assert apps.to_accessible_name("AÇÃO", None, "x.desktop") == "Ação"


def test_resolve_fills_accessible_name_and_description():
    installed = {
        "tuxpaint.desktop": FakeInfo("Tux Paint", "tuxpaint", description="Drawing program"),
        "scratch.desktop": FakeInfo("Scratch", "scratch"),
    }
    entries = [AppEntry(("tuxpaint.desktop",)), AppEntry(("scratch.desktop",), "PROGRAMAR")]
    result = apps.resolve(entries, lookup=installed.get)
    assert [(a.label, a.accessible_name, a.description) for a in result] == [
        ("TUX PAINT", "Tux Paint", "Drawing program"),
        ("PROGRAMAR", "Programar", ""),
    ]
