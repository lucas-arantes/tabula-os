import os
import subprocess
from pathlib import Path

import pytest
from tabula_lancador import acessibilidade, session
from tabula_lancador.acessibilidade import State

# tabula-acessibilidade's dispatcher, when the whole repository is here (not
# in a package build, which has only this package).
DISPATCHER = Path(__file__).resolve().parents[2] / "tabula-acessibilidade/files/usr/bin/tabula-acessibilidade"


def test_parse_state_reads_exact_lines():
    text = "LEITOR=sim\nTECLADO=nao\nCONTRASTE=sim\nTEXTO_GRANDE=sim\nDISLEXIA=nao\n"
    assert acessibilidade.parse_state(text) == State(reader=True, contrast=True, large_text=True)
    everything = "LEITOR=sim\nTECLADO=sim\nCONTRASTE=sim\nTEXTO_GRANDE=sim\nDISLEXIA=sim\n"
    assert acessibilidade.parse_state(everything) == State(True, True, True, True, True)


@pytest.mark.parametrize(
    "line",
    ["TEXTO=grande", "LEITOR=sim\r", "LEITOR=SIM", " LEITOR=sim", "LEITOR=sim ", "LEITOR=simm", "leitor=sim", "X=sim"],
)
def test_parse_state_ignores_anything_else(line):
    assert acessibilidade.parse_state(line + "\n") == State()


def test_parse_state_of_empty_output():
    assert acessibilidade.parse_state("") == State()


@pytest.mark.skipif(not DISPATCHER.is_file(), reason="tabula-acessibilidade is not in this tree")
def test_parse_state_on_real_dispatcher_output(tmp_path):
    env = {
        **os.environ,
        "TABULA_ACESSIBILIDADE": "leitor texto-grande",
        "TABULA_ACESSIBILIDADE_RAIZ": str(tmp_path / "raiz"),
        "TABULA_ACESSIBILIDADE_MODULOS": str(tmp_path / "modulos"),
        "XDG_RUNTIME_DIR": str(tmp_path / "run"),
    }
    out = subprocess.run(["sh", str(DISPATCHER), "estado"], env=env, capture_output=True, text=True, check=True)
    assert "TEXTO_GRANDE=sim" in out.stdout.splitlines()
    assert acessibilidade.parse_state(out.stdout) == State(reader=True, large_text=True)


def test_read_state_runs_the_dispatcher():
    calls = []

    def run(argv, **kwargs):
        calls.append((argv, kwargs))
        return subprocess.CompletedProcess(argv, 0, stdout="LEITOR=nao\nDISLEXIA=sim\n", stderr="")

    assert acessibilidade.read_state(run) == State(dyslexia=True)
    argv, kwargs = calls[0]
    assert argv == [acessibilidade.TOOL, "estado"]
    assert kwargs["timeout"] == 5


@pytest.mark.parametrize(
    "problem",
    [
        FileNotFoundError("tabula-acessibilidade"),
        PermissionError("denied"),
        subprocess.TimeoutExpired(["tabula-acessibilidade"], 5),
    ],
)
def test_read_state_is_all_off_on_error(problem):
    def run(argv, **kwargs):
        raise problem

    assert acessibilidade.read_state(run) == State()


def test_read_state_is_all_off_on_failure():
    def run(argv, **kwargs):
        return subprocess.CompletedProcess(argv, 2, stdout="LEITOR=sim\n", stderr="usage")

    assert acessibilidade.read_state(run) == State()


@pytest.fixture
def pkexec(monkeypatch):
    """Records pkexec commands instead of running them; answers with record["answer"]."""
    record = {"argv": [], "answer": True, "results": []}

    def fake(argv, on_result):
        record["argv"].append(argv)
        on_result(record["answer"])

    monkeypatch.setattr(session, "_pkexec_async", fake)
    return record


def test_request_access_asks_for_a_password_when_installed(monkeypatch, pkexec):
    monkeypatch.setattr(session, "is_live", lambda: False)
    acessibilidade.request_access(pkexec["results"].append)
    pkexec["answer"] = False
    acessibilidade.request_access(pkexec["results"].append)
    assert pkexec["argv"] == [["pkexec", acessibilidade.HELPER, "verificar"]] * 2
    assert pkexec["results"] == [True, False]


def test_request_access_needs_no_password_when_live(monkeypatch, pkexec):
    monkeypatch.setattr(session, "is_live", lambda: True)
    acessibilidade.request_access(pkexec["results"].append)
    assert pkexec["argv"] == []
    assert pkexec["results"] == [True]


def test_save_runs_the_helper_when_installed(monkeypatch, pkexec):
    monkeypatch.setattr(session, "is_live", lambda: False)
    acessibilidade.save("texto-grande", True, pkexec["results"].append)
    acessibilidade.save("leitor", False, pkexec["results"].append)
    assert pkexec["argv"] == [
        ["pkexec", acessibilidade.HELPER, "definir", "texto-grande", "ligar"],
        ["pkexec", acessibilidade.HELPER, "definir", "leitor", "desligar"],
    ]
    assert pkexec["results"] == [True, True]


def test_save_saves_nothing_when_live(monkeypatch, pkexec):
    monkeypatch.setattr(session, "is_live", lambda: True)
    acessibilidade.save("contraste", True, pkexec["results"].append)
    assert pkexec["argv"] == []
    assert pkexec["results"] == [True]


@pytest.mark.parametrize("feature", ["", "LEITOR", "texto_grande", "leitor ", "tudo", "--conta"])
def test_save_refuses_unknown_features(monkeypatch, pkexec, feature):
    monkeypatch.setattr(session, "is_live", lambda: True)
    with pytest.raises(ValueError):
        acessibilidade.save(feature, True, pkexec["results"].append)
    with pytest.raises(ValueError):
        acessibilidade.switch_now(feature, True)
    assert pkexec["argv"] == [] and pkexec["results"] == []


def test_switch_now_toggle_and_revoke_commands(monkeypatch):
    spawned = []
    monkeypatch.setattr(acessibilidade, "_spawn", lambda argv, on_exit=None: spawned.append((argv, on_exit)) or True)
    acessibilidade.switch_now("teclado", True)
    acessibilidade.switch_now("dislexia", False)
    acessibilidade.revoke()
    assert [argv for argv, _ in spawned] == [
        [acessibilidade.TOOL, "ligar", "teclado"],
        [acessibilidade.TOOL, "desligar", "dislexia"],
        ["pkcheck", "--revoke-temp"],
    ]
    assert all(on_exit is None for _, on_exit in spawned)


def test_toggle_reader_reports_the_new_state(monkeypatch):
    spawned = []
    results = []
    monkeypatch.setattr(acessibilidade, "_spawn", lambda argv, on_exit=None: spawned.append((argv, on_exit)) or True)
    monkeypatch.setattr(acessibilidade, "read_state", lambda: State(reader=True))
    acessibilidade.toggle_reader(results.append)
    assert spawned[0][0] == [acessibilidade.TOOL, "alternar", "leitor"]
    assert results == []  # only once the dispatcher is done
    spawned[0][1]()
    assert results == [True]


def test_toggle_reader_still_answers_when_it_cannot_run(monkeypatch):
    results = []
    monkeypatch.setattr(acessibilidade, "_spawn", lambda argv, on_exit=None: False)
    monkeypatch.setattr(acessibilidade, "read_state", lambda: State())
    acessibilidade.toggle_reader(results.append)
    assert results == [False]


def test_spawn_runs_and_reports_the_end():
    from gi.repository import GLib

    loop = GLib.MainLoop()
    ended = []
    assert acessibilidade._spawn(["true"], lambda: (ended.append(True), loop.quit()))
    GLib.timeout_add_seconds(5, loop.quit)
    loop.run()
    assert ended == [True]
    assert not acessibilidade._spawn(["/nonexistent/tabula-acessibilidade"])


def test_installed(monkeypatch, tmp_path):
    monkeypatch.setattr(acessibilidade.shutil, "which", lambda name: None)
    monkeypatch.setattr(acessibilidade, "DYSLEXIA_FONTS", tmp_path / "missing")
    assert [acessibilidade.installed(f) for f in acessibilidade.FEATURES] == [False, False, True, True, False]
    monkeypatch.setattr(acessibilidade.shutil, "which", lambda name: f"/usr/bin/{name}")
    monkeypatch.setattr(acessibilidade, "DYSLEXIA_FONTS", tmp_path)
    assert all(acessibilidade.installed(f) for f in acessibilidade.FEATURES)


def test_feature_attr_covers_every_feature():
    assert [acessibilidade.feature_attr(f) for f in acessibilidade.FEATURES] == [
        "reader",
        "keyboard",
        "contrast",
        "large_text",
        "dyslexia",
    ]
