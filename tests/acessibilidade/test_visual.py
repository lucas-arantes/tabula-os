"""The visual accessibility features agree across packages.

High contrast, larger text and the dyslexia font are each an XDG folder of
Xfce settings (/etc/xdg/xdg-tabula-RECURSO, put in front of XDG_CONFIG_DIRS
at login by 42tabula-acessibilidade-visual) and a table in the visual module,
which sets the same settings during a session and puts Tabula's values back.
These tests read the files (nothing is run) and check that they agree with
each other and with Tabula's own settings in tabula-base.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path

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
# folders back in front of its own (checked below).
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


def test_infantil_poe_as_pastas_na_frente():
    texto = SESSAO_INFANTIL.read_text(encoding="utf-8")
    linha = next((li for li in texto.splitlines() if "XDG_CONFIG_DIRS=" in li and INFANTIL in li), "")
    assert "TABULA_ACESSIBILIDADE_PASTAS" in linha, "the Infantil session's XDG_CONFIG_DIRS lacks the feature folders"
    assert linha.index("TABULA_ACESSIBILIDADE_PASTAS") < linha.index(INFANTIL)


def test_42_e_modulo_conhecem_os_mesmos_recursos():
    texto = SESSAO_XDG.read_text(encoding="utf-8")
    assert "for tabula_a11y_r in contraste texto-grande dislexia; do" in texto
    assert "/etc/xdg/xdg-tabula-$tabula_a11y_r" in texto
    assert "for recurso in contraste texto-grande dislexia; do" in MODULO.read_text(encoding="utf-8")
    assert tuple(dict.fromkeys(linha[0] for linha in tabela())) == VISUAIS
