"""xfwm4 starts without GTK's accessibility bridge in every Tabula session.

With the bridge, xfwm4 exports an invisible window that always says it is
active, and Orca starts on it ("janela.") instead of the focused window. The
Xfce sessions start xfwm4 through tabula-base's wrapper (named in xdg-tabula's
xfce4-session.xml), and the Infantil session starts it itself. xfwm4's
"not responding" dialog inherits xfwm4's environment, so tabula-base diverts
it to a copy that brings the bridge back. Also checks that speech-dispatcher
keeps no log in /run/user.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACOTES = ROOT / "packages"
INVOLUCRO = "/usr/libexec/tabula-base/xfwm4"
ARQUIVO_INVOLUCRO = PACOTES / "tabula-base/files" / INVOLUCRO.lstrip("/")
SESSAO_XFCE = PACOTES / "tabula-base/files/etc/xdg/xdg-tabula/xfce4/xfconf/xfce-perchannel-xml/xfce4-session.xml"
SESSAO_INFANTIL = PACOTES / "tabula-infantil/files/usr/libexec/tabula-infantil/sessao"
DIALOGO = "/usr/lib/x86_64-linux-gnu/xfce4/xfwm4/helper-dialog"
ARQUIVO_DIALOGO = PACOTES / "tabula-base/files" / DIALOGO.lstrip("/")
DEBIAN_BASE = PACOTES / "tabula-base/debian"
FALA = PACOTES / "tabula-acessibilidade/files/usr/lib/systemd/user/speech-dispatcher.service.d/tabula-voz.conf"


def propriedade(raiz: ET.Element, caminho: str) -> ET.Element | None:
    no = raiz
    for nome in caminho.strip("/").split("/"):
        filhos = [p for p in no.findall("property") if p.get("name") == nome]
        if not filhos:
            return None
        no = filhos[0]
    return no


def test_sessao_xfce_usa_o_involucro() -> None:
    raiz = ET.parse(SESSAO_XFCE).getroot()
    comando = propriedade(raiz, "/sessions/Failsafe/Client0_Command")
    assert comando is not None, "xfce4-session.xml: no /sessions/Failsafe/Client0_Command"
    assert comando.get("type") == "array"
    assert [v.get("value") for v in comando.findall("value")] == [INVOLUCRO]
    # Only the command changes: Count, priorities and the other clients come
    # from Xfce's own file, which xfconf merges with this one.
    failsafe = propriedade(raiz, "/sessions/Failsafe")
    assert failsafe is not None
    assert [p.get("name") for p in failsafe.findall("property")] == ["Client0_Command"]


def test_involucro_executavel() -> None:
    assert ARQUIVO_INVOLUCRO.is_file()
    assert os.access(ARQUIVO_INVOLUCRO, os.X_OK)
    assert ARQUIVO_INVOLUCRO.read_text(encoding="utf-8").startswith("#!/bin/bash\n")


def test_involucro_sem_ponte_e_com_seu_nome(tmp_path: Path) -> None:
    """The wrapper runs xfwm4 with NO_AT_BRIDGE=1 and its own path as argv[0],
    so the restart command xfwm4 gives the session manager comes back to it."""
    # A Python stand-in for xfwm4: a script would see its own path as $0, but
    # sys.orig_argv[0] is the argv[0] that exec -a set.
    falso = tmp_path / "xfwm4.py"
    falso.write_text(
        "import os, sys\n"
        "print(sys.orig_argv[0], os.environ.get('NO_AT_BRIDGE', ''), ' '.join(sys.argv[1:]), sep='|')\n",
        encoding="utf-8",
    )
    copia = tmp_path / "involucro"
    texto = ARQUIVO_INVOLUCRO.read_text(encoding="utf-8")
    assert texto.count("/usr/bin/xfwm4") == 1
    copia.write_text(texto.replace("/usr/bin/xfwm4", f"{sys.executable} {falso}"), encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if k != "NO_AT_BRIDGE"}
    saida = subprocess.run(
        ["bash", str(copia), "--display", ":0.0", "--sm-client-id", "x y"],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert saida == f"{INVOLUCRO}|1|--display :0.0 --sm-client-id x y\n"


def test_dialogo_com_ponte(tmp_path: Path) -> None:
    """The dialog xfwm4 runs for a program that stopped responding gets the
    bridge back (it inherits NO_AT_BRIDGE=1 from xfwm4) and runs xfwm4's own
    copy, which preinst diverted to helper-dialog.orig."""
    assert os.access(ARQUIVO_DIALOGO, os.X_OK)
    falso = tmp_path / "dialogo.py"
    falso.write_text(
        "import os, sys\nprint(os.environ.get('NO_AT_BRIDGE', '-'), ' '.join(sys.argv[1:]), sep='|')\n",
        encoding="utf-8",
    )
    texto = ARQUIVO_DIALOGO.read_text(encoding="utf-8")
    assert texto.startswith("#!/bin/sh\n")
    assert texto.count(f"{DIALOGO}.orig") == 1
    copia = tmp_path / "helper-dialog"
    copia.write_text(texto.replace(f"{DIALOGO}.orig", f"{sys.executable} {falso}"), encoding="utf-8")
    saida = subprocess.run(
        ["sh", str(copia), "0x3000003", "Programa travado"],
        env={**os.environ, "NO_AT_BRIDGE": "1"},
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert saida == "-|0x3000003 Programa travado\n"


def test_dialogo_desviado() -> None:
    """preinst diverts xfwm4's dialog to the name the wrapper runs, and postrm
    takes the diversion away again when tabula-base goes."""
    preinst = (DEBIAN_BASE / "preinst").read_text(encoding="utf-8")
    assert re.search(
        rf"dpkg-divert --quiet --package tabula-base\s*\\\s*--divert {re.escape(DIALOGO)}\.orig\s*\\"
        rf"\s*--rename {re.escape(DIALOGO)}\n",
        preinst,
    ), preinst
    postrm = (DEBIAN_BASE / "postrm").read_text(encoding="utf-8")
    assert re.search(
        rf"dpkg-divert --quiet --package tabula-base --rename\s*\\\s*--remove {re.escape(DIALOGO)}\n", postrm
    ), postrm


def test_sessao_infantil_sem_ponte() -> None:
    linhas = [
        linha.strip()
        for linha in SESSAO_INFANTIL.read_text(encoding="utf-8").splitlines()
        if re.search(r"(^|\s)xfwm4(\s|$)", linha) and not linha.lstrip().startswith("#")
    ]
    assert linhas, "the Infantil session no longer starts xfwm4"
    for linha in linhas:
        assert linha.startswith("NO_AT_BRIDGE=1 xfwm4 "), linha


def test_fala_sem_registro() -> None:
    execs = re.findall(r"^ExecStart=(.*)$", FALA.read_text(encoding="utf-8"), re.M)
    assert execs[0] == "", "the drop-in must clear Debian's ExecStart first"
    assert execs[-1].split()[0] == "/usr/bin/speech-dispatcher"
    assert re.search(r"\s-l 0(\s|$)", execs[-1]), execs[-1]


def test_fala_para_depressa() -> None:
    # speech-dispatcher can hang on SIGTERM; systemd's default 90 s before
    # SIGKILL leaves a reader turned off and on again silent all that time.
    valores = re.findall(r"^TimeoutStopSec=(\d+)s?$", FALA.read_text(encoding="utf-8"), re.M)
    assert valores, "the drop-in must set TimeoutStopSec"
    assert 1 <= int(valores[-1]) <= 5, valores[-1]
