"""Tests for the VLibras part of Tabula's Firefox policy and of the boot self-test probe.

tabula-base's policies.json installs the add-on that tabula-vlibras ships, from
a file. These tests read the files of both packages (nothing is installed) and
check that the policy, the package and the probe in autoteste-firefox.py agree.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import test_autoconfig as autoconfig

ROOT = Path(__file__).resolve().parents[2]
PACKAGES = ROOT / "packages"
POLICIES = PACKAGES / "tabula-base/files/etc/firefox-esr/policies/policies.json"
LINKS = PACKAGES / "tabula-base/debian/links"
VLIBRAS = PACKAGES / "tabula-vlibras"

# The policies before VLibras. Nothing else in the file may change with it.
ANTES = {
    "DisableTelemetry": True,
    "DisableFirefoxStudies": True,
    "DontCheckDefaultBrowser": True,
    "DNSOverHTTPS": {"Enabled": False, "Locked": True},
    "OverrideFirstRunPage": "",
    "OverridePostUpdatePage": "",
    "RequestedLocales": ["pt-BR"],
    "UserMessaging": {
        "ExtensionRecommendations": False,
        "FeatureRecommendations": False,
        "MoreFromMozilla": False,
        "SkipOnboarding": True,
    },
    "FirefoxHome": {
        "SponsoredTopSites": False,
        "SponsoredPocket": False,
        "SponsoredStories": False,
        "Pocket": False,
        "Stories": False,
    },
    "FirefoxSuggest": {"SponsoredSuggestions": False, "ImproveSuggest": False},
}


def politicas() -> dict:
    return json.loads(POLICIES.read_text(encoding="utf-8"))["policies"]


def lock() -> list[str]:
    linhas = VLIBRAS.joinpath("vlibras.lock").read_text(encoding="utf-8").splitlines()
    dados = [linha.split() for linha in linhas if linha.strip() and not linha.startswith("#")]
    assert len(dados) == 1 and len(dados[0]) == 4, dados
    return dados[0]


def caminho_instalado() -> str:
    """Where tabula-vlibras installs the add-on, read from its debian/rules."""
    regras = VLIBRAS.joinpath("debian/rules").read_text(encoding="utf-8")
    achados = re.findall(r"^\tinstall .*\bbuild/vlibras\.xpi debian/tabula-vlibras(/\S+)$", regras, re.M)
    assert len(achados) == 1, achados
    return achados[0]


def test_vlibras_is_the_only_extension_setting():
    extensoes = politicas()["ExtensionSettings"]
    assert "*" not in extensoes, "a default for every add-on would change what people can install"
    assert extensoes == {
        "@vlibras-plugin": {
            "installation_mode": "normal_installed",
            "install_url": "file:///usr/share/tabula-vlibras/vlibras.xpi",
            "updates_disabled": True,
            "default_area": "navbar",
            "private_browsing": True,
        }
    }


def test_policy_names_the_locked_addon():
    assert list(politicas()["ExtensionSettings"]) == [lock()[0]]


def test_policy_installs_the_packaged_file():
    (configuracao,) = politicas()["ExtensionSettings"].values()
    assert configuracao["install_url"] == "file://" + caminho_instalado()


def test_other_policies_unchanged():
    atuais = politicas()
    assert list(atuais)[-1] == "ExtensionSettings"
    assert {chave: valor for chave, valor in atuais.items() if chave != "ExtensionSettings"} == ANTES


def test_policy_reaches_firefox():
    # Firefox ESR reads only /etc/firefox/policies; tabula-base links it to the firefox-esr copy.
    linhas = LINKS.read_text(encoding="utf-8").splitlines()
    assert "etc/firefox-esr/policies/policies.json etc/firefox/policies/policies.json" in linhas


def widget(gecko_id: str) -> str:
    """The toolbar button's id for an add-on: Firefox's makeWidgetId() plus -browser-action."""
    return re.sub(r"[^a-z0-9_-]", "_", gecko_id.lower()) + "-browser-action"


def test_probe_script_asks_for_the_locked_addon():
    script = autoconfig.load_probe().SCRIPT_VLIBRAS
    gecko_id = lock()[0]
    assert f'getAddonByID("{gecko_id}")' in script
    assert f'getPlacementOfWidget("{widget(gecko_id)}")' in script
    assert '"nav-bar"' in script
    # Marionette waits for a promise only when the script returns it.
    assert script.strip().startswith("return (async () => {") and script.strip().endswith("})();")


def test_probe_line_ends_with_vlibras(monkeypatch, capsys):
    resultado = {
        "travadas": ["general.aboutConfig.enable"],
        "inicio": "padrao",
        "aboutConfig": "nao",
        "politicas": "ativas",
        "privativa": "sim",
        # The fake answers both scripts with this dict; the probe reads its own keys from each.
        "vlibras": "7.0.0",
        "barra": "sim",
    }
    sistema = autoconfig.FakeSystem(pid_firefox=4242, resultado=resultado)
    linhas = autoconfig.run_probe(monkeypatch, capsys, sistema, ["criancas"])
    assert linhas == [
        "firefox conta=criancas inicio=padrao travadas=general.aboutConfig.enable about-config=nao "
        "politicas=ativas privativa=sim vlibras=7.0.0 vlibras-barra=sim",
        "firefox fim",
    ]
