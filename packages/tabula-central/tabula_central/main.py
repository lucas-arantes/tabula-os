"""Command-line entry point."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from . import APP_ID, __version__, estado, relatorio

DATA_DIRS = (
    Path(os.environ.get("TABULA_CENTRAL_DATADIR", "/usr/share/tabula-central")),
    Path(__file__).resolve().parent.parent / "data",
)
THEME_COLORS = Path(os.environ.get("TABULA_TEMA_CORES", "/usr/share/tabula/tema/cores.css"))
PAGINAS = ("contas", "laboratorio", "filtro", "tempo", "acessibilidade", "atualizacoes", "veyon", "relatorio")


def _carregar_css(Gtk) -> None:  # noqa: N803 (the Gtk module, imported late)
    """Named colors first (from tabula-tema, or the fallback), then the style."""

    def dado(nome: str) -> Path | None:
        return next((pasta / nome for pasta in DATA_DIRS if (pasta / nome).is_file()), None)

    cores = THEME_COLORS if THEME_COLORS.is_file() else dado("cores-padrao.css")
    partes = [caminho.read_text(encoding="utf-8") for caminho in (cores, dado("style.css")) if caminho is not None]
    provedor = Gtk.CssProvider()
    provedor.load_from_data("".join(partes).encode("utf-8"))
    Gtk.StyleContext.add_provider_for_screen(
        Gtk.Window().get_screen(), provedor, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tabula-central", description="Tabula's Central da Escola")
    parser.add_argument("--resumo", action="store_true", help="print a one-line summary of the settings and exit")
    parser.add_argument("--relatorio", action="store_true", help="print the problem report and exit")
    parser.add_argument("--pagina", choices=PAGINAS, help="open on this page")
    parser.add_argument("--raiz", default="/", help=argparse.SUPPRESS)
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)
    raiz = Path(args.raiz)

    if args.resumo:
        print(estado.resumo(raiz))
        return 0
    if args.relatorio:
        sys.stdout.write(relatorio.gerar(raiz))
        return 0

    import gi

    gi.require_version("Gtk", "3.0")
    from gi.repository import Gio, Gtk

    from .window import CentralWindow

    aplicacao = Gtk.Application(application_id=APP_ID, flags=Gio.ApplicationFlags.FLAGS_NONE)
    janelas: list[CentralWindow] = []

    def ativar(app: Gtk.Application) -> None:
        if not janelas:
            _carregar_css(Gtk)
            janelas.append(CentralWindow(app, raiz))
            janelas[0].show_all()
            if args.pagina:
                janelas[0].mostrar_pagina(args.pagina)
        janelas[0].present()

    aplicacao.connect("activate", ativar)
    return aplicacao.run([sys.argv[0]])


if __name__ == "__main__":
    sys.exit(main())
