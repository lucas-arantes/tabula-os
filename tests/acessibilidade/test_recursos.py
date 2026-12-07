"""The accessibility features have the same names and order everywhere.

The five features (leitor, teclado, contraste, texto-grande, dislexia) are
spelled out in shell scripts, Python modules, menu entries, keyboard shortcuts,
boot entries and translations of several packages. These tests read the files
(nothing is imported or run) and check that every copy agrees.
"""

from __future__ import annotations

import ast
import json
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PACOTES = ROOT / "packages"
ACESSIBILIDADE = PACOTES / "tabula-acessibilidade"
ARQUIVOS = ACESSIBILIDADE / "files"
RECURSOS = ("leitor", "teclado", "contraste", "texto-grande", "dislexia")

DESPACHANTE = ARQUIVOS / "usr/bin/tabula-acessibilidade"
APLICAR = ARQUIVOS / "usr/sbin/tabula-acessibilidade-aplicar"
ATALHOS = PACOTES / "tabula-base/files/etc/xdg/xdg-tabula/xfce4/xfconf/xfce-perchannel-xml/xfce4-keyboard-shortcuts.xml"
AUTOSTART = ARQUIVOS / "etc/xdg/autostart/tabula-acessibilidade.desktop"
MENU_FUNDAMENTAL = PACOTES / "tabula-fundamental/files/etc/xdg/xdg-tabula-fundamental/menus/xfce-applications.menu"
AJUDANTE_CENTRAL = PACOTES / "tabula-central/data/ajudante"
AJUDANTE_LANCADOR = PACOTES / "tabula-lancador/data/acessibilidade-ajudante"
ESTADO_CENTRAL = PACOTES / "tabula-central/tabula_central/estado.py"
ACESSIBILIDADE_LANCADOR = PACOTES / "tabula-lancador/tabula_lancador/acessibilidade.py"
BOOT_TEST = ROOT / "tests/vm/boot_test.py"
GRUB = ROOT / "iso/config/bootloaders/grub-pc/grub.cfg"
SYSLINUX = ROOT / "iso/config/bootloaders/syslinux_common/live.cfg.in"
POLITICAS = PACOTES / "tabula-base/files/etc/firefox-esr/policies/policies.json"
REGRAS_VLIBRAS = PACOTES / "tabula-vlibras/debian/rules"
PO_CENTRAL = PACOTES / "tabula-central/po/pt_BR.po"
PO_LANCADOR = PACOTES / "tabula-lancador/po/pt_BR.po"
TITULOS = ("Screen reader", "On-screen keyboard", "High contrast", "Larger text", "Dyslexia font")
COMANDO = re.compile(r"\btabula-acessibilidade\s+(?:alternar|ligar|desligar)\s+([^\s;\"']+)")


def lista_shell(caminho: Path) -> tuple[str, ...]:
    """The words of the RECURSOS="..." line of a shell script."""
    linhas = re.findall(r'^RECURSOS="([^"]*)"$', caminho.read_text(encoding="utf-8"), re.M)
    assert len(linhas) == 1, f'{caminho.relative_to(ROOT)}: expected one RECURSOS="..." line'
    return tuple(linhas[0].split())


def lista_case(caminho: Path) -> tuple[str, ...] | None:
    """The patterns of the shell case line that checks a feature name, if any."""
    if not caminho.is_file():
        return None
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        m = re.match(r'\s*case "\$\d" in ([a-z| -]+)\) ;;', linha)
        if m and "leitor" in m.group(1):
            return tuple(p.strip() for p in m.group(1).split("|"))
    return None


def constante(caminho: Path, nome: str):
    """The literal value of a module-level NAME = ... in a Python file, if any."""
    if not caminho.is_file():
        return None
    for no in ast.parse(caminho.read_text(encoding="utf-8")).body:
        alvos = no.targets if isinstance(no, ast.Assign) else [no.target] if isinstance(no, ast.AnnAssign) else []
        if any(isinstance(a, ast.Name) and a.id == nome for a in alvos) and no.value is not None:
            return ast.literal_eval(no.value)
    return None


def entradas_acessibilidade() -> list[Path]:
    return sorted((ARQUIVOS / "usr/share/applications").glob("*.desktop"))


def chave_desktop(caminho: Path, chave: str) -> str | None:
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        if linha.startswith(f"{chave}="):
            return linha.split("=", 1)[1]
    return None


def test_despachante_e_aplicar():
    assert lista_shell(DESPACHANTE) == RECURSOS
    assert lista_shell(APLICAR) == RECURSOS


@pytest.mark.parametrize("caminho", [AJUDANTE_CENTRAL, AJUDANTE_LANCADOR], ids=["central", "lancador"])
def test_ajudantes(caminho):
    assert lista_case(caminho) == RECURSOS


@pytest.mark.parametrize(
    ("caminho", "nome"),
    [(ESTADO_CENTRAL, "RECURSOS"), (ACESSIBILIDADE_LANCADOR, "FEATURES"), (BOOT_TEST, "RECURSOS")],
    ids=["central", "lancador", "boot_test"],
)
def test_listas_python(caminho, nome):
    valor = constante(caminho, nome)
    assert valor is not None, f"no {nome} in {caminho.relative_to(ROOT)}"
    assert tuple(valor) == RECURSOS


def test_atalhos():
    canal = ET.parse(ATALHOS).getroot()
    assert canal.get("name") == "xfce4-keyboard-shortcuts"
    padrao = canal.find("property[@name='commands']/property[@name='default']")
    assert padrao is not None
    atalhos = {p.get("name"): p.get("value") for p in padrao}
    # The login screen's key, so a blind user learns one key for both places.
    assert atalhos["<Alt><Super>s"] == "tabula-acessibilidade alternar leitor"
    # The Windows key alone opens the Iniciar menu (tabula-base).
    assert atalhos.pop("Super_L") == "xfce4-popup-whiskermenu"
    for tecla, comando in atalhos.items():
        m = COMANDO.fullmatch(comando)
        assert m and m.group(1) in RECURSOS, f"{tecla}: {comando}"


def test_comandos_nos_menus():
    for entrada in sorted(PACOTES.glob("*/files/usr/share/applications/*.desktop")):
        for recurso in COMANDO.findall(entrada.read_text(encoding="utf-8")):
            assert recurso in RECURSOS, f"{entrada.relative_to(ROOT)}: {recurso}"


def test_entradas_tem_tryexec():
    # The package's /etc files are conffiles and stay after "apt remove":
    # TryExec hides them once the program is gone.
    for entrada in [AUTOSTART, *entradas_acessibilidade()]:
        assert chave_desktop(entrada, "TryExec"), f"{entrada.relative_to(ROOT)} has no TryExec"


def test_menu_fundamental():
    entradas = [e.name for e in entradas_acessibilidade()]
    assert entradas
    incluidos = [f.text for f in ET.parse(MENU_FUNDAMENTAL).getroot().findall("Include/Filename")]
    faltam = [nome for nome in entradas if nome not in incluidos]
    assert not faltam, f"not in the Fundamental menu's <Include>: {faltam}"


def test_entradas_de_boot():
    listas = {}
    for caminho in (GRUB, SYSLINUX):
        achados = re.findall(r"\btabula\.acessibilidade=(\S+)", caminho.read_text(encoding="utf-8"))
        listas[caminho.name] = achados
    assert listas[GRUB.name], "no accessibility boot entry"
    assert listas[GRUB.name] == listas[SYSLINUX.name], listas
    for achado in listas[GRUB.name]:
        for recurso in achado.split(","):
            assert recurso in RECURSOS, achado


def test_vlibras():
    politicas = json.loads(POLITICAS.read_text(encoding="utf-8"))
    extensao = politicas.get("policies", politicas).get("ExtensionSettings", {}).get("@vlibras-plugin")
    assert extensao is not None, "no @vlibras-plugin in the Firefox policies"
    m = re.search(r"debian/tabula-vlibras(/\S+\.xpi)\b", REGRAS_VLIBRAS.read_text(encoding="utf-8"))
    assert m, "no install line in tabula-vlibras/debian/rules"
    assert extensao["install_url"] == f"file://{m.group(1)}"
    vlibras = constante(ESTADO_CENTRAL, "VLIBRAS")
    assert vlibras is not None, "no VLIBRAS in the Central's estado.py"
    assert m.group(1) == f"/{vlibras}"


def traducoes(caminho: Path) -> dict[str, str]:
    """msgid -> msgstr of a .po file, continuation strings joined."""
    resultado: dict[str, str] = {}
    atual: dict[str, list[str]] = {}
    campo = None

    def fechar():
        if "msgid" in atual and "msgstr" in atual:
            resultado["".join(atual["msgid"])] = "".join(atual["msgstr"])

    for linha in caminho.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        m = re.match(r'(msgctxt|msgid|msgid_plural|msgstr(?:\[\d+\])?) "(.*)"$', linha)
        if m:
            campo = m.group(1)
            if campo == "msgctxt" or (campo == "msgid" and "msgid" in atual):
                fechar()
                atual = {}
            atual.setdefault(campo, []).append(m.group(2))
        elif linha.startswith('"') and campo:
            atual[campo].append(linha[1:-1])
        elif not linha.startswith("#"):
            fechar()
            atual, campo = {}, None
    fechar()
    return resultado


def test_titulos_traduzidos():
    central, lancador = traducoes(PO_CENTRAL), traducoes(PO_LANCADOR)
    for titulo in TITULOS:
        assert central[titulo], titulo
        assert central[titulo] == lancador[titulo], titulo


def modos_no_git() -> dict[str, str]:
    """git's file mode of every tracked file under the package's files/usr."""
    git = shutil.which("git")
    if not git:
        return {}
    try:
        saida = subprocess.run(
            [git, "-C", str(ROOT), "ls-files", "-s", "--", "packages/tabula-acessibilidade/files/usr"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        return {}
    modos = {}
    for linha in saida.splitlines():
        info, caminho = linha.split("\t", 1)
        modos[caminho] = info.split()[0]
    return modos


def test_programas_executaveis():
    modos = modos_no_git()
    programas = [
        p for pasta in ("bin", "sbin", "libexec") for p in sorted((ARQUIVOS / "usr" / pasta).rglob("*")) if p.is_file()
    ]
    assert programas
    for programa in programas:
        relativo = programa.relative_to(ROOT).as_posix()
        assert programa.stat().st_mode & 0o777 == 0o755, f"{relativo} is not mode 755"
        if relativo in modos:
            assert modos[relativo] == "100755", f"{relativo} is not mode 755 in git"
