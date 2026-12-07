"""The visual accessibility features agree across packages.

High contrast, larger text and the dyslexia font are each an XDG folder of
Xfce settings (/etc/xdg/xdg-tabula-RECURSO, put in front of XDG_CONFIG_DIRS
at login by 42tabula-acessibilidade-visual) and a table in the visual module,
which sets the same settings during a session and puts Tabula's values back.
These tests read the files and check that they agree with each other and
with Tabula's own settings in tabula-base. For the Infantil session they also
run the shell lines that build its XDG_CONFIG_DIRS (nothing else).
"""

from __future__ import annotations

import itertools
import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PACOTES = ROOT / "packages"
ARQUIVOS = PACOTES / "tabula-acessibilidade/files"
VISUAIS = ("contraste", "texto-grande", "dislexia")
MODULO = ARQUIVOS / "usr/libexec/tabula-acessibilidade/visual"
SESSAO_XDG = ARQUIVOS / "etc/X11/Xsession.d/42tabula-acessibilidade-visual"
XFCONF = Path("xfce4/xfconf/xfce-perchannel-xml")
TABULA = PACOTES / "tabula-base/files/etc/xdg/xdg-tabula" / XFCONF
SESSAO_INFANTIL = PACOTES / "tabula-infantil/files/usr/libexec/tabula-infantil/sessao"
# Xfce's own defaults (xfce4-settings' xsettings.xml) for what xdg-tabula
# leaves alone.
PADRAO_XFCE = {("xsettings", "/Xft/DPI"): "96", ("xsettings", "/Gtk/CursorThemeSize"): "0"}
# Other xdg-tabula-* folders, by where they end up in XDG_CONFIG_DIRS. The
# Fundamental session puts its folder in front after the login did, and casa
# and compartilhada are added by 40tabula-xdg; to be safe none of them may set
# a setting these features manage. The Infantil session puts the features'
# folders back in front of its own, except the dyslexia font's, which goes
# behind it so window titles stay in Andika (checked below).
ANTES = ("xdg-tabula-fundamental", "xdg-tabula-casa", "xdg-tabula-compartilhada")
INFANTIL = "xdg-tabula-infantil"


def pasta(recurso: str) -> Path:
    return ARQUIVOS / f"etc/xdg/xdg-tabula-{recurso}"


def configuracoes(caminho: Path) -> dict[tuple[str, str], tuple[str, str]]:
    """{(canal, "/Net/ThemeName"): (tipo, valor)} for every valued property of an xfconf XML file."""
    raiz = ET.parse(caminho).getroot()
    canal = raiz.get("name")
    achados = {}

    def andar(no: ET.Element, prefixo: str) -> None:
        for filho in no.findall("property"):
            nome = f"{prefixo}/{filho.get('name')}"
            if filho.get("type") != "empty":
                achados[(canal, nome)] = (filho.get("type"), filho.get("value"))
            andar(filho, nome)

    andar(raiz, "")
    return achados


def configuracoes_da_pasta(raiz: Path) -> dict[tuple[str, str], tuple[str, str]]:
    achados = {}
    for xml in sorted((raiz / XFCONF).glob("*.xml")):
        achados.update(configuracoes(xml))
    return achados


def tabela() -> list[tuple[str, str, str, str, str, str]]:
    """The module's RECURSO|CANAL|PROPRIEDADE|TIPO|LIGADO|NORMAL lines."""
    texto = MODULO.read_text(encoding="utf-8")
    blocos = re.findall(r"^PROPRIEDADES='([^']*)'$", texto, re.M)
    assert len(blocos) == 1, "expected one PROPRIEDADES='...' block in the visual module"
    linhas = [tuple(linha.split("|")) for linha in blocos[0].splitlines()]
    assert all(len(linha) == 6 for linha in linhas), linhas
    return linhas


def test_pastas_so_tem_xml_do_xfce():
    for recurso in VISUAIS:
        arquivos = sorted(p.relative_to(pasta(recurso)) for p in pasta(recurso).rglob("*") if p.is_file())
        assert arquivos, f"xdg-tabula-{recurso} is empty"
        for arquivo in arquivos:
            assert arquivo.parent == XFCONF and arquivo.suffix == ".xml", f"xdg-tabula-{recurso}: {arquivo}"
        assert not list(pasta(recurso).rglob("gtk-3.0")), f"xdg-tabula-{recurso} holds gtk-3.0"


def test_cada_configuracao_em_uma_pasta_so():
    vistas: dict[tuple[str, str], str] = {}
    for recurso in VISUAIS:
        for chave in configuracoes_da_pasta(pasta(recurso)):
            assert chave not in vistas, f"{chave} is set by xdg-tabula-{vistas[chave]} and xdg-tabula-{recurso}"
            vistas[chave] = recurso


def test_tabela_do_modulo_igual_as_pastas():
    linhas = tabela()
    recursos = [linha[0] for linha in linhas]
    assert recursos == sorted(recursos, key=VISUAIS.index), "the table is in feature order"
    for recurso in VISUAIS:
        esperado = {(c, p): (t, ligado) for r, c, p, t, ligado, _ in linhas if r == recurso}
        assert configuracoes_da_pasta(pasta(recurso)) == esperado, f"xdg-tabula-{recurso} and the module's table"


def test_valores_normais_sao_os_do_tabula():
    tabula = {}
    for nome in ("xsettings.xml", "xfwm4.xml"):
        tabula.update(configuracoes(TABULA / nome))
    for _, canal, prop, tipo, _, normal in tabela():
        chave = (canal, prop)
        if chave in tabula:
            assert tabula[chave] == (tipo, normal), f"{chave}: module {normal!r}, xdg-tabula {tabula[chave][1]!r}"
        else:
            assert chave in PADRAO_XFCE, f"{chave}: not in xdg-tabula and no known Xfce default"
            assert normal == PADRAO_XFCE[chave], f"{chave}: module {normal!r}, Xfce {PADRAO_XFCE[chave]!r}"


def test_outras_pastas_nao_mexem_no_mesmo():
    gerenciadas = {(c, p) for _, c, p, *_ in tabela()}
    conhecidas = {"xdg-tabula", INFANTIL, *ANTES, *(f"xdg-tabula-{r}" for r in VISUAIS)}
    for raiz in sorted(PACOTES.glob("*/files/etc/xdg/xdg-tabula-*")):
        assert raiz.name in conhecidas, f"{raiz.relative_to(ROOT)}: new folder, say where it goes in this test"
        if raiz.name in ANTES:
            comuns = gerenciadas & set(configuracoes_da_pasta(raiz))
            assert not comuns, f"{raiz.relative_to(ROOT)} sets {sorted(comuns)}, which would hide the features"


def pastas_do_login(recursos: tuple[str, ...]) -> str:
    """TABULA_ACESSIBILIDADE_PASTAS as 42tabula-acessibilidade-visual sets it.

    Sourced as Xfce and with no programs in PATH, so it never runs xrdb.
    """
    script = f'. "{SESSAO_XDG}"; printf "%s" "$TABULA_ACESSIBILIDADE_PASTAS"'
    ambiente = {"PATH": "/nonexistent", "XDG_CURRENT_DESKTOP": "XFCE", "TABULA_ACESSIBILIDADE": " ".join(recursos)}
    return subprocess.run(
        ["/bin/sh", "-e", "-c", script], env=ambiente, capture_output=True, text=True, check=True
    ).stdout


def pastas_do_infantil(pastas: str) -> list[str]:
    """XDG_CONFIG_DIRS in the Infantil session: its script runs up to there, nothing after."""
    texto = SESSAO_INFANTIL.read_text(encoding="utf-8")
    marca = "\nexport XDG_CURRENT_DESKTOP="
    assert marca in texto, "the Infantil session no longer sets XDG_CURRENT_DESKTOP after XDG_CONFIG_DIRS"
    script = texto[: texto.index(marca)] + '\nprintf "%s" "$XDG_CONFIG_DIRS"\n'
    ambiente = {"PATH": "/usr/bin:/bin", "TABULA_ACESSIBILIDADE_PASTAS": pastas}
    saida = subprocess.run(["/bin/sh", "-c", script], env=ambiente, capture_output=True, text=True, check=True)
    return saida.stdout.split(":")


def xfconf_efetivo(pastas: list[str]) -> dict[tuple[str, str], tuple[str, str]]:
    """What xfconf reads from these XDG folders: for each setting, the first folder that has it."""
    efetivo = {}
    for xdg in reversed(pastas):
        if xdg == "/etc/xdg":
            continue  # Xfce's own defaults: not in this repository
        # Several packages may put files in one folder (tabula-base, tabula-tempo).
        achadas = sorted(PACOTES.glob(f"*/files{xdg}"))
        assert achadas, f"{xdg}: in no package"
        for achada in achadas:
            efetivo.update(configuracoes_da_pasta(achada))
    return efetivo


@pytest.mark.parametrize(
    "recursos", [c for n in range(len(VISUAIS) + 1) for c in itertools.combinations(VISUAIS, n)], ids=" ".join
)
def test_infantil_aplica_os_recursos_mas_os_titulos_ficam_em_andika(recursos):
    pastas = pastas_do_infantil(pastas_do_login(recursos))
    # Every feature folder once, the Infantil one, then Tabula's and the system's.
    esperadas = {f"/etc/xdg/xdg-tabula-{r}" for r in recursos} | {f"/etc/xdg/{INFANTIL}"}
    assert sorted(pastas[:-2]) == sorted(esperadas), pastas
    assert pastas[-2:] == ["/etc/xdg/xdg-tabula", "/etc/xdg"], pastas
    efetivo = xfconf_efetivo(pastas)
    infantil = configuracoes_da_pasta(PACOTES / "tabula-infantil/files/etc/xdg" / INFANTIL)
    # Infantil's own window settings always hold, the title font included
    # (Andika, its letra bastão), with or without the dyslexia font.
    for chave, valor in infantil.items():
        assert efetivo[chave] == valor, f"{recursos}: {chave} is {efetivo[chave]}, Infantil sets {valor}"
    assert efetivo[("xfwm4", "/general/title_font")] == ("string", "Andika Bold 12")
    # Every other setting of a feature that is on comes from that feature.
    for recurso in recursos:
        for chave, valor in configuracoes_da_pasta(pasta(recurso)).items():
            if chave in infantil:
                assert (recurso, chave) == ("dislexia", ("xfwm4", "/general/title_font")), (
                    f"Infantil hides {chave} of {recurso}"
                )
            else:
                assert efetivo[chave] == valor, f"{recursos}: {chave} is {efetivo[chave]}, {recurso} sets {valor}"


def test_42_e_modulo_conhecem_os_mesmos_recursos():
    texto = SESSAO_XDG.read_text(encoding="utf-8")
    assert "for tabula_a11y_r in contraste texto-grande dislexia; do" in texto
    assert "/etc/xdg/xdg-tabula-$tabula_a11y_r" in texto
    assert "for recurso in contraste texto-grande dislexia; do" in MODULO.read_text(encoding="utf-8")
    assert tuple(dict.fromkeys(linha[0] for linha in tabela())) == VISUAIS
