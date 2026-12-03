from tabula_lancador import config
from tabula_lancador.config import AppEntry


def test_parse_skips_comments_and_blank_lines():
    text = "# comment\n\n  tuxpaint.desktop  \n"
    assert config.parse(text) == [AppEntry(("tuxpaint.desktop",))]


def test_parse_alternatives_and_label():
    text = "org.kde.gcompris.desktop | gcompris-qt.desktop = JOGOS\n"
    assert config.parse(text) == [AppEntry(("org.kde.gcompris.desktop", "gcompris-qt.desktop"), "JOGOS")]


def test_parse_keeps_order():
    text = "b.desktop\na.desktop\n"
    assert [e.desktop_ids[0] for e in config.parse(text)] == ["b.desktop", "a.desktop"]


def test_parse_rejects_paths_and_non_desktop_ids():
    text = "/usr/share/applications/x.desktop\nfirefox\n.desktop\nok.desktop\n"
    assert config.parse(text) == [AppEntry(("ok.desktop",))]


def test_system_file_wins_over_default(tmp_path, monkeypatch):
    system = tmp_path / "etc.conf"
    default = tmp_path / "usr.conf"
    default.write_text("default.desktop\n")
    monkeypatch.setattr(config, "SYSTEM_CONFIG", system)
    monkeypatch.setattr(config, "DEFAULT_CONFIG", default)
    assert config.load() == [AppEntry(("default.desktop",))]
    system.write_text("admin.desktop\n")
    assert config.load() == [AppEntry(("admin.desktop",))]


def test_missing_config_gives_empty_list(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "SYSTEM_CONFIG", tmp_path / "a")
    monkeypatch.setattr(config, "DEFAULT_CONFIG", tmp_path / "b")
    assert config.load() == []
