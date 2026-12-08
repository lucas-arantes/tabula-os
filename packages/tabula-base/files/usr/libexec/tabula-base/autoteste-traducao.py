"""Checks that Tabula's pt_BR text reaches the session (run by autoteste).

tabula-base installs its corrections to Xfce's Brazilian Portuguese text
(lang/*.po) in /usr/share/locale/pt_BR.UTF-8. gettext reaches that folder
only when the session's messages are in exactly pt_BR.UTF-8: LANG=pt_BR.utf8,
or a LANGUAGE like pt_BR:pt, skips it and brings back Debian's text, such as
"Criar ligação para URL..." in the desktop menu.

Takes the session's /proc/PID/environ, asks gettext for that menu item with
the session's language variables (LANG, LANGUAGE and LC_*), and prints one
line:

  traducao menu=<link|ligacao|ingles|outro|sem-locale> LANGUAGE=<v|-> LC_ALL=<v|-> LC_MESSAGES=<v|->

menu is "link" with Tabula's text, "ligacao" with Debian's, "ingles" with no
translation, "outro" for any other text, and "sem-locale" when the session's
locale is not installed. Always exits 0. Run with python3; standard library
only.
"""

from __future__ import annotations

import locale
import os
import sys

DOMINIO = "xfdesktop"
MSGID = "Create _URL Link..."
TEXTOS = {
    "Criar link para _URL...": "link",
    "Criar ligação para _URL...": "ligacao",
    MSGID: "ingles",
}
# Shown in the line: the variables that can take the session away from LANG.
MOSTRAR = ("LANGUAGE", "LC_ALL", "LC_MESSAGES")


def ambiente(caminho: str) -> dict[str, str]:
    """The language variables of a /proc/PID/environ file (none if it cannot be read)."""
    try:
        with open(caminho, "rb") as f:
            dados = f.read()
    except OSError:
        return {}
    variaveis = {}
    for item in dados.split(b"\0"):
        nome, igual, valor = item.partition(b"=")
        nome = nome.decode("ascii", "replace")
        if igual and (nome in ("LANG", "LANGUAGE") or nome.startswith("LC_")):
            variaveis[nome] = valor.decode("utf-8", "replace")
    return variaveis


def menu(variaveis: dict[str, str]) -> str:
    """What gettext gives for the menu item with these variables, as one word."""
    for nome in list(os.environ):
        if nome in ("LANG", "LANGUAGE") or nome.startswith("LC_"):
            del os.environ[nome]
    os.environ.update(variaveis)
    try:
        locale.setlocale(locale.LC_ALL, "")
    except locale.Error:
        return "sem-locale"
    return TEXTOS.get(locale.dgettext(DOMINIO, MSGID), "outro")


def main(argv: list[str]) -> int:
    variaveis = ambiente(argv[1]) if len(argv) > 1 else {}
    campos = [f"menu={menu(variaveis)}"]
    campos += [f"{nome}={''.join(variaveis.get(nome, '-').split()) or '-'}" for nome in MOSTRAR]
    print("traducao " + " ".join(campos), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
