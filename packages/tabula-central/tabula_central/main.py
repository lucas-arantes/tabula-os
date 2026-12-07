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
PAGINAS = (
    "contas",
    "laboratorio",
    "filtro",
    "tempo",
    "acessibilidade",
    "conteudos",
    "atualizacoes",
    "veyon",
    "relatorio",
)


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
    parser.add_argument("--oferta", action="store_true", help="offer the optional extras once (autostart)")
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

    if args.oferta:
        return _oferta(raiz)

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


def _oferta(raiz: Path) -> int:
    """At login: offers the extras once, when online. Opens the Central's Extras page on yes."""
    from . import oferta

    casa = Path.home()
    if not oferta.a_oferecer(raiz, casa, oferta.grupos_do_usuario()) or not oferta.esperar_internet():
        return 0
    itens = oferta.a_oferecer(raiz, casa, oferta.grupos_do_usuario())
    if not itens:
        return 0

    import gi

    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk

    from .i18n import _

    _carregar_css(Gtk)
    dialogo = Gtk.MessageDialog(message_type=Gtk.MessageType.QUESTION, buttons=Gtk.ButtonsType.NONE)
    dialogo.set_title(_("Recommended extras"))
    dialogo.set_property("text", _("Recommended extras for this computer"))
    nomes = "\n".join(f"• {i.nome}" for i in itens)
    dialogo.format_secondary_text(
        _(
            "This computer is online and can get optional reading and programs:\n{nomes}\n\nNothing is "
            "installed unless you choose. They are also in the School Center, under Extras."
        ).format(nomes=nomes)
    )
    dialogo.add_buttons(_("Not now"), Gtk.ResponseType.CANCEL, _("See the extras"), Gtk.ResponseType.OK)
    dialogo.set_default_response(Gtk.ResponseType.CANCEL)
    resposta = dialogo.run()
    dialogo.destroy()
    oferta.marcar(casa)
    if resposta == Gtk.ResponseType.OK:
        os.execvp("tabula-central", ["tabula-central", "--pagina", "conteudos"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
