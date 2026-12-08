"""The installer's tabula-contas step (calamares-modules/tabula-contas/main.py)
against a fake libcalamares whose global storage holds what Calamares 3.3.14
puts there: packagechooser with method legacy stores the ids picked on a page
as one comma-joined string under "packagechooser_<instance id>"
(src/modules/packagechooser/Config.cpp, make_gs_key and updateGlobalStorage).
A missing or unknown mode is installed as casa, never escola, and the Resumo
page (calamares/branding/tabula/summaryq.qml, run under Node) says the same.
"""

import importlib.util
import json
import re
import shutil
import subprocess
import sys
import types
from pathlib import Path

import pytest
import yaml

PACOTE = Path(__file__).resolve().parents[1]
MAIN = PACOTE / "calamares-modules/tabula-contas/main.py"
CALAMARES = PACOTE / "calamares"


def carregar(monkeypatch, gs, retorno=0):
    chamadas, avisos = [], []
    utils = types.ModuleType("libcalamares.utils")
    utils.debug = lambda texto: None
    utils.warning = avisos.append

    def target_env_call(comando):
        chamadas.append(comando)
        return retorno

    utils.target_env_call = target_env_call
    lib = types.ModuleType("libcalamares")
    lib.utils = utils
    lib.globalstorage = types.SimpleNamespace(value=lambda chave: gs.get(chave))
    monkeypatch.setitem(sys.modules, "libcalamares", lib)
    monkeypatch.setitem(sys.modules, "libcalamares.utils", utils)
    spec = importlib.util.spec_from_file_location("tabula_contas_main", MAIN)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo, chamadas, avisos


@pytest.mark.parametrize("modo", ["escola", "casa"])
def test_escolha_da_pagina_uso(monkeypatch, modo):
    gs = {"packagechooser_modo": modo, "packagechooser_contas": "infantil,fundamental,medio"}
    modulo, chamadas, avisos = carregar(monkeypatch, gs)
    assert modulo.run() is None
    assert chamadas == [["tabula-configurar", "--modo", modo, "--contas", "infantil,fundamental,medio"]]
    assert avisos == []


@pytest.mark.parametrize("valor", [None, "", "escola,casa", "Em casa", "lixo"])
def test_sem_modo_valido_nunca_vira_escola(monkeypatch, valor):
    gs = {"packagechooser_contas": "infantil"}
    if valor is not None:
        gs["packagechooser_modo"] = valor
    modulo, chamadas, avisos = carregar(monkeypatch, gs)
    assert modulo.run() is None
    assert chamadas == [["tabula-configurar", "--modo", "casa", "--contas", "infantil"]]
    assert len(avisos) == 1 and "packagechooser_modo" in avisos[0]


def test_falha_do_configurar_vira_mensagem(monkeypatch):
    gs = {"packagechooser_modo": "casa", "packagechooser_contas": "medio"}
    modulo, _, _ = carregar(monkeypatch, gs, retorno=1)
    titulo, texto = modulo.run()
    assert "sudo tabula-configurar --modo casa --contas medio" in texto


def _instancias():
    settings = yaml.safe_load((CALAMARES / "settings.conf").read_text(encoding="utf-8"))
    return {
        i["id"]: yaml.safe_load((CALAMARES / "modules" / i["config"]).read_text(encoding="utf-8"))
        for i in settings["instances"]
        if i["module"] == "packagechooser"
    }


def test_chaves_lidas_existem():
    """main.py and the Resumo page read the keys the instances in
    settings.conf write; renaming an instance id must fail here."""
    instancias = _instancias()
    assert set(instancias) == {"modo", "contas"}
    for conf in instancias.values():
        assert conf.get("method", "legacy") == "legacy"
        # 3.3.14 ignores an "id" key in the module config: the key is always
        # packagechooser_<instance id>.
        assert "id" not in conf
    texto = MAIN.read_text(encoding="utf-8")
    resumo = (CALAMARES / "branding/tabula/summaryq.qml").read_text(encoding="utf-8")
    for chave in ("packagechooser_modo", "packagechooser_contas"):
        assert f'"{chave}"' in texto
        assert f'"{chave}"' in resumo
    assert {item["id"] for item in instancias["modo"]["items"]} == {"escola", "casa"}
    assert instancias["modo"]["mode"] == "required"


def _bloco(texto, inicio, abre, fecha):
    """The text from `inicio` to the bracket that closes the first `abre`
    after it (the page's strings hold no brackets)."""
    i = texto.index(inicio)
    j = texto.index(abre, i)
    nivel = 0
    for k in range(j, len(texto)):
        nivel += {abre: 1, fecha: -1}.get(texto[k], 0)
        if nivel == 0:
            return texto[i : k + 1]
    raise AssertionError(f"summaryq.qml: {inicio!r} is not closed")


def _propriedade(texto, nome):
    return re.search(rf"^\s*readonly property \w+ {nome}: (.+)$", texto, re.MULTILINE).group(1)


def resumo(gs):
    """The "Uso" and "Contas" texts of the Resumo page for this global
    storage: summaryq.qml's own functions and properties, run by Node with a
    fake Global."""
    qml = (CALAMARES / "branding/tabula/summaryq.qml").read_text(encoding="utf-8")
    contas = _bloco(qml, "readonly property var contas:", "(", ")").split(":", 1)[1]
    script = "\n".join(
        [
            f"const gs = {json.dumps(gs)};",
            "const Global = { contains: (k) => k in gs, value: (k) => gs[k] };",
            "var geracao = 0;",
            f"var contas = {contas};",
            _bloco(qml, "function valor(", "{", "}"),
            _bloco(qml, "function html(", "{", "}"),
            f"var modo = {_propriedade(qml, 'modo')};",
            f"var gruposEscolhidos = {_propriedade(qml, 'gruposEscolhidos')};",
            _bloco(qml, "function textoUso(", "{", "}"),
            _bloco(qml, "function textoContas(", "{", "}"),
            "console.log(JSON.stringify([textoUso(), textoContas()]));",
        ]
    )
    saida = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True).stdout
    return tuple(json.loads(saida))


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
@pytest.mark.parametrize("valor", [None, "", "escola,casa", "Em casa", "lixo", "casa", "escola"])
def test_resumo_mostra_o_modo_instalado(monkeypatch, valor):
    """Whatever the global storage holds, the Resumo page describes the mode
    tabula-contas will install, with that mode's account names."""
    gs = {"packagechooser_contas": "infantil,fundamental,medio"}
    if valor is not None:
        gs["packagechooser_modo"] = valor
    modulo, chamadas, _ = carregar(monkeypatch, gs)
    modulo.run()
    instalado = chamadas[0][2]
    uso, contas = resumo(gs)
    assert (uso, contas) == resumo({**gs, "packagechooser_modo": instalado})
    if instalado == "casa":
        assert "<strong>em casa</strong>" in uso
        assert "Crianças pequenas" in contas and "Educação Infantil" not in contas
    else:
        assert "<strong>na escola</strong>" in uso
        assert "Educação Infantil" in contas and "Crianças pequenas" not in contas
