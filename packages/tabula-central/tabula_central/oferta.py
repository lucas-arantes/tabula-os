"""The one-time offer of the optional extras, at the adult's first logins.

An autostart entry runs `tabula-central --oferta` in every session except the
shared accounts'. It shows a short window once per account, when the computer
is online, listing the extras not installed yet that this computer's mode
offers, with nothing chosen. Either answer writes a marker in the account's
folder, so it never comes back; the Central's Extras page stays. Nothing is
installed from here.
"""

from __future__ import annotations

import grp
import os
import subprocess
import time
from pathlib import Path

from . import estado

# A USB stick session: nothing would be kept.
SESSAO_AO_VIVO = "run/live/medium"
MARCADOR = ".config/tabula/oferta-extras"
GRUPO_ADMIN = "sudo"


def conectividade() -> str:
    """NetworkManager's view of the internet: full, limited, portal, none or unknown."""
    try:
        r = subprocess.run(
            ["nmcli", "-t", "networking", "connectivity", "check"],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return "unknown"
    return r.stdout.strip() or "unknown"


def esperar_internet(tentativas: int = 6, intervalo: float = 10, medir=conectividade, dormir=time.sleep) -> bool:
    """Waits up to about a minute after login for the internet (Wi-Fi connects after it)."""
    for vez in range(tentativas):
        if medir() == "full":
            return True
        if vez < tentativas - 1:
            dormir(intervalo)
    return False


def a_oferecer(raiz: Path, casa: Path, grupos: set[str]) -> list[estado.Conteudo]:
    """The extras to offer this account now, or [] if the offer does not apply."""
    if (raiz / SESSAO_AO_VIVO).exists() or (casa / MARCADOR).exists() or GRUPO_ADMIN not in grupos:
        return []
    # Only what this mode lists: no teacher's group on a home computer.
    itens = estado.conteudos_oferecidos(raiz)
    return [i for i in itens or [] if not i.instalado]


def marcar(casa: Path) -> None:
    marcador = casa / MARCADOR
    marcador.parent.mkdir(parents=True, exist_ok=True)
    marcador.write_text("A oferta de extras já foi mostrada nesta conta.\n", encoding="utf-8")


def grupos_do_usuario() -> set[str]:
    nomes = set()
    for gid in os.getgroups():
        try:
            nomes.add(grp.getgrgid(gid).gr_name)
        except KeyError:
            pass
    return nomes
