"""The Central da Escola window: one page per task, in a sidebar."""

from __future__ import annotations

import datetime as dt
import json
import os
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from gi.repository import Gio, GLib, Gtk, Pango

from . import AJUDANTE, estado, relatorio
from .i18n import _

# pkexec's exit codes when nobody typed the password.
PKEXEC_CANCELADO = (126, 127)
# The helper's exit code when it refused what was typed: nothing changed, and its
# last line says why, in words for the adult.
RECUSADO = 3
# The sidebar's width in pixels, wider than its longest title in the theme's heavier weight.
LARGURA_LATERAL = 200
# Pages that exist only in school mode. Veyon stays off on a home computer, so its page and
# sidebar entry go away there.
SO_ESCOLA = ("veyon",)
# How long the watched files must stay quiet before the window follows a change made outside it.
# A command-line tool often writes a few files in a row, and apt rewrites dpkg's status many times.
ESPERA_MUDANCA_MS = 700


def _rotulo(texto: str, classe: str | None = None, markup: bool = False) -> Gtk.Label:
    rotulo = Gtk.Label(xalign=0)
    rotulo.set_line_wrap(True)
    rotulo.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
    rotulo.set_max_width_chars(70)
    if markup:
        rotulo.set_markup(texto)
    else:
        rotulo.set_text(texto)
    if classe:
        rotulo.get_style_context().add_class(classe)
    return rotulo


def _data(valor: dt.date) -> str:
    return valor.strftime("%d/%m/%Y")


def _megas(tamanho: int) -> int:
    """A size in whole MB, at least 1, as the Extras page shows it."""
    return max(1, round(tamanho / (1024 * 1024)))


def _nome_guardado(p: estado.Perfil) -> str:
    """An account's names in both modes, for choices kept for home mode while in school mode."""
    return _("{nome_casa} ({nome_escola})").format(nome_casa=p.nome("casa"), nome_escola=p.nome("escola"))


def _descendentes(widget: Gtk.Widget) -> list[Gtk.Widget]:
    """The widgets under this one, depth first, in the order they were packed."""
    encontrados = []
    for filho in widget.get_children() if isinstance(widget, Gtk.Container) else []:
        encontrados.append(filho)
        encontrados += _descendentes(filho)
    return encontrados


def _primeiro_texto(widget: Gtk.Widget) -> str:
    return next((w.get_text() for w in _descendentes(widget) if type(w) is Gtk.Label), "")


def _identidade(widget: Gtk.Widget) -> tuple[str, str, str]:
    """What tells a control apart after a rebuild: its type, its name for the screen reader (or its
    label), and the first text of its list row. Rows repeat the same button ("Create account")."""
    nome = widget.get_accessible().get_name() or ""
    if not nome and isinstance(widget, Gtk.Button):
        nome = widget.get_label() or ""
    linha = widget if isinstance(widget, Gtk.ListBoxRow) else widget.get_ancestor(Gtk.ListBoxRow)
    return type(widget).__name__, nome, _primeiro_texto(linha) if linha is not None else ""


def _numero_completo(giro: Gtk.SpinButton) -> bool:
    """The spin button's text is a number it takes as it is, not one still being typed (12 on the
    way to 120 is below the least, and taking it in would make it the least)."""
    try:
        numero = float(giro.get_text())
    except ValueError:
        return False
    menor, maior = giro.get_range()
    return menor <= numero <= maior


def _focar(widget: Gtk.Widget) -> None:
    """Gives the focus without selecting a field's whole text, which the next key would replace."""
    if isinstance(widget, Gtk.Entry):
        widget.grab_focus_without_selecting()
    else:
        widget.grab_focus()


@dataclass
class _Lugar:
    """Where the keyboard focus was in a page before a rebuild (Pagina._lugar_do_foco)."""

    controle: Gtk.Widget
    # Its type, name and list row (_identidade); which one of the controls alike; its place among all.
    identidade: tuple[str, str, str]
    qual: int
    posicao: int
    # In a text field: the text, the caret and the selection.
    texto: str | None = None
    cursor: int = 0
    selecao: tuple[int, ...] = ()
    # In a spin button with a number still being typed: the value it holds, not changed by the text.
    valor: float | None = None


class Pagina(Gtk.ScrolledWindow):
    """A scrollable page whose content is rebuilt whenever the state changes."""

    def __init__(self, titulo: str, construir: Callable[[Gtk.Box], None]):
        super().__init__(hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.titulo = titulo
        self._construir = construir
        self._caixa = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self._caixa.get_style_context().add_class("pagina")
        self.add(self._caixa)

    def recarregar(self) -> None:
        """Builds the page again, keeping the user's place.

        A number typed in a spin button is taken in first, so the page keeps it as a change not yet
        saved (see _pagina_tempo); not one the user is still typing, which stays as typed. The
        keyboard focus goes back to the same control when it is still there, with the caret and the
        selection of a text field, or else to the one in its place: a screen reader user does not
        lose the way, and the next key goes on from where it was."""
        lugar = self._lugar_do_foco()
        foco = lugar.controle if lugar is not None else None
        for giro in _descendentes(self._caixa):
            if isinstance(giro, Gtk.SpinButton) and (giro is not foco or _numero_completo(giro)):
                giro.update()
        if lugar is not None and isinstance(lugar.controle, Gtk.Entry):
            campo = lugar.controle
            lugar.texto = campo.get_text()
            lugar.cursor = campo.get_position()
            lugar.selecao = campo.get_selection_bounds()
            if isinstance(campo, Gtk.SpinButton) and not _numero_completo(campo):
                lugar.valor = campo.get_value()
                # Taken out of the page with the focus, it would take the text in: setting the value
                # it holds puts that value's text back, so nothing changes.
                campo.set_value(lugar.valor)
        rolagem = self.get_vadjustment().get_value()
        for filho in self._caixa.get_children():
            self._caixa.remove(filho)
        self._caixa.pack_start(_rotulo(self.titulo, "titulo"), False, False, 0)
        self._construir(self._caixa)
        self._caixa.show_all()
        if lugar is not None:
            self._devolver_foco(lugar)
        self.get_vadjustment().set_value(rolagem)

    def _ao_alcance(self, widget: Gtk.Widget) -> bool:
        """Shown and usable: not on a hidden tab (a stack's other pages), nor greyed out."""
        if not widget.is_sensitive():
            return False
        while widget is not None and widget is not self._caixa:
            if not (widget.get_visible() and widget.get_child_visible()):
                return False
            widget = widget.get_parent()
        return True

    def _controles(self) -> list[Gtk.Widget]:
        """The page's controls within reach, in order: the ones that take the focus, and combo
        boxes, whose focus goes to a button of their own."""
        return [
            w
            for w in _descendentes(self._caixa)
            if (w.get_can_focus() or isinstance(w, Gtk.ComboBox)) and self._ao_alcance(w)
        ]

    def _lugar_do_foco(self) -> _Lugar | None:
        """The control with the keyboard focus in this page, or None when the focus is elsewhere."""
        janela = self.get_toplevel()
        foco = janela.get_focus() if isinstance(janela, Gtk.Window) else None
        if foco is None or not foco.is_ancestor(self._caixa):
            return None
        controles = self._controles()
        while foco is not None and foco not in controles:
            foco = foco.get_parent()
        if foco is None:
            return None
        identidade = _identidade(foco)
        iguais = [w for w in controles if _identidade(w) == identidade]
        return _Lugar(foco, identidade, iguais.index(foco), controles.index(foco))

    def _devolver_foco(self, lugar: _Lugar) -> None:
        controles = self._controles()
        iguais = [w for w in controles if _identidade(w) == lugar.identidade]
        if not iguais:
            # Gone (an Install button that became Remove): the control now in its place.
            if controles:
                _focar(controles[min(lugar.posicao, len(controles) - 1)])
            return
        alvo = iguais[min(lugar.qual, len(iguais) - 1)]
        _focar(alvo)
        if lugar.texto is None or not isinstance(alvo, Gtk.Entry):
            return
        # A number still being typed comes back as typed, unless the value under it changed meanwhile
        # (the limit saved outside the window): then the new value shows.
        if lugar.valor is not None and isinstance(alvo, Gtk.SpinButton) and alvo.get_value() == lugar.valor:
            alvo.set_text(lugar.texto)
        if alvo.get_text() != lugar.texto:
            # Some other text now: the caret at its end, so the next key adds to it.
            alvo.set_position(-1)
        elif lugar.selecao:
            inicio, fim = lugar.selecao
            # select_region leaves the caret at its second end: where it was.
            if lugar.cursor == inicio:
                alvo.select_region(fim, inicio)
            else:
                alvo.select_region(inicio, fim)
        else:
            alvo.set_position(lugar.cursor)


class CentralWindow(Gtk.ApplicationWindow):
    def __init__(
        self,
        application: Gtk.Application,
        raiz: Path = estado.RAIZ,
        *,
        usuario_existe: Callable[[str], bool] = estado.usuario_existe,
        memoria: Callable[[], int | None] | None = None,
        espaco_livre: Callable[[], int | None] | None = None,
    ):
        super().__init__(application=application, title=_("School Center"))
        self.get_style_context().add_class("tabula-central")
        self.set_default_size(900, 620)
        self.set_icon_name("preferences-system")
        self._raiz = raiz
        self._usuario_existe = usuario_existe
        # The Extras page's "Download all" button, insensitive while an action runs (_ocupado).
        self._botao_baixar_todos: Gtk.Button | None = None
        self._ocupado = False
        self._relatorio_texto = ""
        # What is typed in each website list's field, by list, so a page rebuild keeps it.
        self._rascunhos: dict[str, str] = {}
        # Daily limits changed on the Screen time page and not saved yet, by account: the saved
        # limit the change started from, and the minutes chosen (see _pagina_tempo).
        self._rascunhos_tempo: dict[str, tuple[int | None, int]] = {}
        # The folder chosen to save the problem report in, kept across rebuilds.
        self._destino_relatorio: str | None = None
        # The Extras page's tab, kept across rebuilds.
        self._aba_extras = "conteudos"
        # The Extras page's progress bar while something installs, and the names of the items a
        # "Download all" run installs, by id, for its text.
        self._progresso: Gtk.ProgressBar | None = None
        self._nomes_lote: dict[str, str] = {}
        # The memory and free disk readings for the Extras page's warnings (tests pass their own).
        self._memoria = memoria or (lambda: estado.memoria_total(raiz))
        self._espaco_livre = espaco_livre or (lambda: estado.espaco_livre(raiz))
        # Following changes made outside the window (see _vigiar).
        self._dialogos = 0
        self._espera: int | None = None
        self._desatualizadas: set[str] = set()
        # What each page was last built from (estado.marcas_paginas).
        self._marcas: dict[str, tuple] = {}
        self._monitores: list[Gio.FileMonitor] = []

        cabecalho = Gtk.HeaderBar(title=_("School Center"), show_close_button=True)
        cabecalho.set_subtitle(_("Settings for the adult who looks after this computer"))
        self.set_titlebar(cabecalho)

        self._aviso = Gtk.InfoBar(show_close_button=True)
        self._aviso_texto = _rotulo("")
        self._aviso.get_content_area().add(self._aviso_texto)
        self._aviso.connect("response", lambda barra, _resposta: barra.set_revealed(False))
        self._aviso.set_revealed(False)

        self._pilha = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE)
        self._paginas: dict[str, Pagina] = {}
        for nome, titulo, construir in (
            ("contas", _("Accounts and mode"), self._pagina_contas),
            ("laboratorio", _("Lab"), self._pagina_laboratorio),
            ("filtro", _("Website filter"), self._pagina_filtro),
            ("tempo", _("Screen time"), self._pagina_tempo),
            ("acessibilidade", _("Accessibility"), self._pagina_acessibilidade),
            ("conteudos", _("Extras"), self._pagina_conteudos),
            ("atualizacoes", _("Updates"), self._pagina_atualizacoes),
            ("veyon", _("Classroom (Veyon)"), self._pagina_veyon),
            ("relatorio", _("Report a problem"), self._pagina_relatorio),
        ):
            # recarregar() puts each page in the stack, or not, for this computer's mode.
            self._paginas[nome] = Pagina(titulo, construir)

        self._pilha.connect("notify::visible-child-name", lambda _pilha, _p: self._atualizar_visivel())
        lateral = Gtk.StackSidebar(stack=self._pilha)
        lateral.get_style_context().add_class("lateral")
        # A fixed width: the theme sets the selected row in a heavier weight, so the longest
        # titles grew the sidebar by a few pixels when chosen and the page moved with it.
        lateral.set_size_request(LARGURA_LATERAL, -1)
        corpo = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        corpo.pack_start(lateral, False, False, 0)
        corpo.pack_start(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL), False, False, 0)
        corpo.pack_start(self._pilha, True, True, 0)

        raiz_caixa = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        raiz_caixa.pack_start(self._aviso, False, False, 0)
        raiz_caixa.pack_start(corpo, True, True, 0)
        self.add(raiz_caixa)
        self.recarregar()
        self._vigiar()
        self.connect("destroy", lambda _janela: self._parar_de_vigiar())

    # State and actions

    @property
    def _ocupado(self) -> bool:
        """An action of the window is running (one at a time)."""
        return self._ocupado_agora

    @_ocupado.setter
    def _ocupado(self, valor: bool) -> None:
        self._ocupado_agora = valor
        if self._botao_baixar_todos is not None:
            self._botao_baixar_todos.set_sensitive(not valor)

    def mostrar_pagina(self, nome: str) -> None:
        """Shows a page, if this computer's mode has it (no Veyon page in home mode)."""
        if self._pilha.get_child_by_name(nome) is not None:
            self._pilha.set_visible_child_name(nome)

    def paginas_mostradas(self) -> list[str]:
        """The pages in the stack and its sidebar, in order."""
        return [self._pilha.child_get_property(p, "name") for p in self._pilha.get_children()]

    def _ajustar_paginas(self) -> None:
        """Adds or removes the school-only pages for the current mode, keeping the order.

        The mode can change while the window is open (the mode switch on the first page)."""
        casa = estado.modo(self._raiz) == "casa"
        for posicao, (nome, pagina) in enumerate(self._paginas.items()):
            mostrar = not (casa and nome in SO_ESCOLA)
            if mostrar and pagina.get_parent() is None:
                self._pilha.add_titled(pagina, nome, pagina.titulo)
                self._pilha.child_set_property(pagina, "position", posicao)
                pagina.show_all()
            elif not mostrar and pagina.get_parent() is not None:
                # The stack then shows another page; the window keeps this one for later.
                self._pilha.remove(pagina)

    def recarregar(self) -> None:
        """Rebuilds every page, after the window's own actions (and when it opens)."""
        # This covers any change the file monitors are still waiting to show.
        self._cancelar_espera()
        self._desatualizadas.clear()
        self._ajustar_paginas()
        # The pages this mode leaves out too, so each page has been built from what it reads.
        marcas = estado.marcas_paginas(self._raiz, self._paginas)
        for nome in self._paginas:
            self._reconstruir(nome, marcas[nome])

    def _reconstruir(self, nome: str, marca: tuple | None = None) -> None:
        """Builds a page from the files as they are now, and notes what it was built from."""
        self._marcas[nome] = marca if marca is not None else estado.marcas_paginas(self._raiz, [nome])[nome]
        self._paginas[nome].recarregar()

    # Changes made outside the window

    def _vigiar(self) -> None:
        """Follows the files the pages read, so a change made with a command-line tool
        (tabula-configurar, tabula-filtro-listas, tabula-tempo-aplicar, tabula-conteudo...) shows
        while the window is open. A missing file or folder is watched until it appears."""
        vigiados = [(c, False) for c in estado.VIGIADOS_ARQUIVOS] + [(c, True) for c in estado.VIGIADAS_PASTAS]
        for relativo, pasta in vigiados:
            arquivo = Gio.File.new_for_path(str(self._raiz / relativo))
            try:
                if pasta:
                    monitor = arquivo.monitor_directory(Gio.FileMonitorFlags.NONE, None)
                else:
                    monitor = arquivo.monitor_file(Gio.FileMonitorFlags.NONE, None)
            except GLib.Error:
                continue
            monitor.connect("changed", self._mudou_por_fora)
            self._monitores.append(monitor)

    def _parar_de_vigiar(self) -> None:
        self._cancelar_espera()
        for monitor in self._monitores:
            monitor.cancel()
        self._monitores.clear()

    def _cancelar_espera(self) -> None:
        if self._espera is not None:
            GLib.source_remove(self._espera)
            self._espera = None

    def _mudou_por_fora(self, *_args: object) -> None:
        """A watched file changed: waits until they stay quiet for a moment."""
        self._cancelar_espera()
        self._espera = GLib.timeout_add(ESPERA_MUDANCA_MS, self._fim_da_espera)

    def _fim_da_espera(self) -> bool:
        # While the window's own action runs, its end rebuilds everything (and cancels this).
        # While a question is open, its answer acts on the page as it was asked: wait for it.
        if self._ocupado or self._dialogos:
            return GLib.SOURCE_CONTINUE
        self._espera = None
        self.recarregar_por_fora()
        return GLib.SOURCE_REMOVE

    def recarregar_por_fora(self) -> None:
        """Follows a change made outside the window: the page in view now, the others when shown.

        Only a page whose own files changed is rebuilt (estado.LEITURAS), and for dpkg's database
        only what the page shows from it counts: the automatic updates rewrite it many times, and
        each rebuild would take the keyboard focus away. The page in view and the Extras tab stay
        as they are, and so does a limit typed and not saved yet; a page the new mode no longer has
        goes away, as after the mode switch."""
        self._ajustar_paginas()
        visivel = self._pilha.get_visible_child_name()
        marcas = estado.marcas_paginas(self._raiz, self._paginas)
        for nome, pagina in self._paginas.items():
            if marcas[nome] == self._marcas.get(nome):
                self._desatualizadas.discard(nome)
            elif nome == visivel and pagina.get_parent() is not None:
                self._desatualizadas.discard(nome)
                self._reconstruir(nome, marcas[nome])
            else:
                self._desatualizadas.add(nome)

    def _atualizar_visivel(self) -> None:
        """A page shown again after a change made outside the window is rebuilt first."""
        nome = self._pilha.get_visible_child_name()
        if nome in self._desatualizadas:
            self._desatualizadas.discard(nome)
            self._reconstruir(nome)

    @contextmanager
    def _dialogo_aberto(self) -> Iterator[None]:
        self._dialogos += 1
        try:
            yield
        finally:
            self._dialogos -= 1

    def _avisar(self, texto: str, tipo: Gtk.MessageType) -> None:
        self._aviso_texto.set_text(texto)
        self._aviso.set_message_type(tipo)
        self._aviso.set_revealed(True)

    def _confirmar(self, pergunta: str, detalhe: str, botao: str) -> bool:
        dialogo = Gtk.MessageDialog(
            transient_for=self,
            modal=True,
            message_type=Gtk.MessageType.QUESTION,
            buttons=Gtk.ButtonsType.NONE,
            text=pergunta,
        )
        dialogo.format_secondary_text(detalhe)
        dialogo.add_buttons(_("Cancel"), Gtk.ResponseType.CANCEL, botao, Gtk.ResponseType.OK)
        dialogo.set_default_response(Gtk.ResponseType.OK)
        with self._dialogo_aberto():
            resposta = dialogo.run()
        dialogo.destroy()
        return resposta == Gtk.ResponseType.OK

    def _executar(self, argumentos: list[str], sucesso: str, depois: Callable[[int], None] | None = None) -> None:
        """Runs the helper through pkexec, then shows the result and reloads.

        `depois`, when given, gets the exit code just before the pages are rebuilt.
        """
        if self._ocupado:
            return
        self._ocupado = True
        try:
            processo = Gio.Subprocess.new(
                ["pkexec", AJUDANTE, *argumentos],
                Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_MERGE,
            )
        except GLib.Error as erro:
            self._ocupado = False
            self._avisar(_("Could not ask for the password: {erro}").format(erro=erro.message), Gtk.MessageType.ERROR)
            return

        def terminou(proc: Gio.Subprocess, resultado: Gio.AsyncResult) -> None:
            self._ocupado = False
            try:
                _ok, saida, _erro = proc.communicate_utf8_finish(resultado)
            except GLib.Error as erro:
                saida = erro.message
            codigo = proc.get_exit_status() if proc.get_if_exited() else -1
            self._relatar(codigo, saida or "", sucesso)
            if depois is not None:
                depois(codigo)
            self.recarregar()

        processo.communicate_utf8_async(None, None, terminou)

    def _relatar(self, codigo: int, saida: str, sucesso: str) -> None:
        """Shows the helper's result: its last line says why when nothing changed."""
        ultima = saida.strip().splitlines()[-1:] or [""]
        if codigo == 0:
            self._avisar(sucesso, Gtk.MessageType.INFO)
        elif codigo in PKEXEC_CANCELADO:
            self._avisar(_("Nothing changed: the administrator password was not typed."), Gtk.MessageType.WARNING)
        elif codigo == RECUSADO:
            self._avisar(_("Nothing changed: {detalhe}").format(detalhe=ultima[0]), Gtk.MessageType.WARNING)
        else:
            self._avisar(
                _("Something went wrong and nothing may have changed. {detalhe}").format(detalhe=ultima[0]),
                Gtk.MessageType.ERROR,
            )

    def _executar_com_progresso(self, argumentos: list[str], sucesso: str, nomes: dict[str, str] | None = None) -> None:
        """Like _executar, for tabula-conteudo: its JSON lines on stdout move the progress bar.

        nomes: for several items at once ("Download all"), their names by id. The progress then
        names the item in hand, and the end reports each item from tabula-conteudo's summary."""
        if self._ocupado:
            return
        self._ocupado = True
        try:
            processo = Gio.Subprocess.new(
                ["pkexec", AJUDANTE, *argumentos],
                Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_PIPE,
            )
        except GLib.Error as erro:
            self._ocupado = False
            self._avisar(_("Could not ask for the password: {erro}").format(erro=erro.message), Gtk.MessageType.ERROR)
            return
        self._nomes_lote = dict(nomes or {})
        self._mostrar_progresso({"etapa": "esperando"})
        linhas = Gio.DataInputStream.new(processo.get_stdout_pipe())
        erros = Gio.DataInputStream.new(processo.get_stderr_pipe())
        texto_erro: list[str] = []
        resumo: list[dict] = []

        def ler_erro(fluxo: Gio.DataInputStream, resultado: Gio.AsyncResult) -> None:
            try:
                linha, _tamanho = fluxo.read_line_finish_utf8(resultado)
            except GLib.Error:
                linha = None
            if linha is not None:
                texto_erro.append(linha)
                fluxo.read_line_async(GLib.PRIORITY_DEFAULT, None, ler_erro)

        def ler(fluxo: Gio.DataInputStream, resultado: Gio.AsyncResult) -> None:
            try:
                linha, _tamanho = fluxo.read_line_finish_utf8(resultado)
            except GLib.Error:
                linha = None
            if linha is None:
                processo.wait_async(None, terminou)
                return
            try:
                passo = json.loads(linha)
                if passo.get("etapa") == "resumo":
                    resumo.append(passo)
                else:
                    self._mostrar_progresso(passo)
            except (ValueError, TypeError, AttributeError):
                pass
            fluxo.read_line_async(GLib.PRIORITY_DEFAULT, None, ler)

        def terminou(proc: Gio.Subprocess, resultado: Gio.AsyncResult) -> None:
            try:
                proc.wait_finish(resultado)
            except GLib.Error:
                pass
            self._ocupado = False
            self._progresso = None
            codigo = proc.get_exit_status() if proc.get_if_exited() else -1
            if resumo and nomes:
                self._relatar_lote(resumo[-1], sucesso)
            else:
                self._relatar(codigo, "\n".join(texto_erro), sucesso)
            self._nomes_lote = {}
            self.recarregar()

        erros.read_line_async(GLib.PRIORITY_DEFAULT, None, ler_erro)
        linhas.read_line_async(GLib.PRIORITY_DEFAULT, None, ler)

    def _relatar_lote(self, resumo: dict, sucesso: str) -> None:
        """Shows the end of a "Download all" run from tabula-conteudo's summary line: what was
        installed, and each item that was not, with tabula-conteudo's reason (for the adult)."""
        falharam = [f for f in resumo.get("falharam", []) if isinstance(f, dict)]
        if not falharam:
            self._avisar(sucesso, Gtk.MessageType.INFO)
            return
        instalados = [self._nomes_lote.get(i, str(i)) for i in resumo.get("instalados", [])]
        # "; " between names: some have a colon of their own ("Wikipédia: todos os artigos").
        partes = [_("Installed: {nomes}.").format(nomes="; ".join(instalados))] if instalados else []
        for falha in falharam:
            nome = self._nomes_lote.get(falha.get("id"), str(falha.get("id")))
            partes.append(_("Not installed: {nome}. {motivo}").format(nome=nome, motivo=falha.get("motivo", "")))
        self._avisar("\n".join(partes), Gtk.MessageType.WARNING)

    def _mostrar_progresso(self, passo: dict) -> None:
        barra = self._progresso
        if barra is None:
            return
        etapa = passo.get("etapa", "")
        feito, total = passo.get("feito", 0), passo.get("total", 0)
        textos = {
            "esperando": _("Waiting for the administrator password…"),
            "preparando": _("Getting ready…"),
            "baixando": _("Downloading…"),
            "copiando": _("Copying…"),
            "conferindo": _("Checking the download…"),
            "instalando": _("Installing…"),
            "pronto": _("Done."),
            "falhou": _("Not installed."),
        }
        texto = textos.get(etapa, etapa)
        barra.set_show_text(True)
        if total:
            barra.set_fraction(min(1.0, feito / total))
            texto = f"{texto} {feito * 100 // total}%"
        else:
            barra.pulse()
        if "item" in passo:
            # One of several items ("Download all"): which one, and its place.
            nome = self._nomes_lote.get(passo["item"], str(passo["item"]))
            texto = _("{nome} ({n} of {de}): {etapa}").format(
                nome=nome, n=passo.get("n", "?"), de=passo.get("de", "?"), etapa=texto
            )
        barra.set_text(texto)

    # Pages

    def _pagina_contas(self, caixa: Gtk.Box) -> None:
        modo_atual = estado.modo(self._raiz)
        caixa.pack_start(
            _rotulo(
                _(
                    "School mode is for computers that many students share: student accounts go back to "
                    "how they were at every login. Home mode is for a family computer."
                )
            ),
            False,
            False,
            0,
        )
        escola = Gtk.RadioButton.new_with_label(None, _("School"))
        casa = Gtk.RadioButton.new_with_label_from_widget(escola, _("Home"))
        (casa if modo_atual == "casa" else escola).set_active(True)
        modos = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=18)
        modos.pack_start(escola, False, False, 0)
        modos.pack_start(casa, False, False, 0)
        caixa.pack_start(modos, False, False, 0)

        def mudou(botao: Gtk.RadioButton, novo: str) -> None:
            if not botao.get_active() or novo == (modo_atual or "escola"):
                return
            # What else changes with the mode: the home-mode choices kept or brought back.
            # Only the choices of tools that are installed count, as in tabula-configurar.
            extras = []
            contas = (
                estado.contas_filtro(self._raiz, self._usuario_existe)
                if estado.filtro_listas_instalado(self._raiz)
                else []
            )
            limites = (
                estado.limites_tempo(self._raiz, self._usuario_existe) if estado.tempo_instalado(self._raiz) else []
            )
            lista_limites = "; ".join(
                _("{conta}: {minutos} minutes a day").format(conta=p.nome("casa"), minutos=m) for p, m in limites
            )
            if novo == "casa":
                voltam = [c.perfil.nome("casa") for c in contas if c.situacao == "filtrada-escola"]
                if voltam:
                    extras.append(
                        _("These accounts go back to having no website filter, as you chose before: {contas}.").format(
                            contas=", ".join(voltam)
                        )
                    )
                if limites:
                    extras.append(
                        _("Screen-time limits saved before apply again: {limites}.").format(limites=lista_limites)
                    )
                # Veyon stays off at home (tabula-configurar runs tabula-veyon desligar).
                papel = estado.veyon(self._raiz)
                if papel == "aluno":
                    extras.append(
                        _(
                            "Veyon turns off, and the teacher's computer can no longer see this screen. To turn it "
                            "back on in school mode, you have to import the teacher's key again."
                        )
                    )
                elif papel == "professor":
                    extras.append(_("Veyon turns off on this computer. The teacher's key is kept for school mode."))
            else:
                if any(c.situacao == "sem-filtro" for c in contas):
                    if estado.filtro_ligado(self._raiz):
                        extras.append(
                            _("Every shared account gets the website filter. Choices made in home mode are kept.")
                        )
                    else:
                        # With the whole filter switched off, no account is filtered.
                        extras.append(
                            _(
                                "Choices about the website filter made in home mode are kept. The website filter "
                                "is turned off on this computer."
                            )
                        )
                if limites:
                    extras.append(_("Screen time turns off. The saved limits are kept for home mode."))
                # Home mode turned Veyon off (tabula-veyon desligar), and school mode does not
                # turn it back on: said only when this computer has no Veyon role at all. A
                # teacher's computer kept its key pair, so it gets the same advice as in
                # tabula-configurar.
                if estado.veyon_instalado(self._raiz) and estado.veyon(self._raiz) is None:
                    if estado.veyon_chave_professor(self._raiz):
                        extras.append(
                            _(
                                "Veyon stays off. This computer still has the teacher's key: to turn Veyon on, "
                                "run sudo tabula-veyon professor."
                            )
                        )
                    else:
                        extras.append(_("Veyon stays off until someone imports the teacher's key again."))
            if self._confirmar(
                _("Change this computer to {modo} mode?").format(modo=_("school") if novo == "escola" else _("home")),
                " ".join(
                    [
                        _(
                            "The shared accounts get the names of that mode, and lab resets are turned on or off "
                            "with it."
                        ),
                        *extras,
                    ]
                ),
                _("Change mode"),
            ):
                self._executar(["modo", novo], _("The mode was changed."))
            else:
                self.recarregar()

        escola.connect("toggled", mudou, "escola")
        casa.connect("toggled", mudou, "casa")

        caixa.pack_start(_rotulo(_("Shared accounts"), "subtitulo"), False, False, 6)
        caixa.pack_start(
            _rotulo(_("Each age group has its own account without a password. Accounts can be added, not removed.")),
            False,
            False,
            0,
        )
        lista = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        lista.get_style_context().add_class("lista")
        perfis = estado.perfis(self._raiz, self._usuario_existe)
        for perfil in perfis:
            linha = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            textos = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            textos.pack_start(_rotulo(perfil.nome(modo_atual)), False, False, 0)
            textos.pack_start(_rotulo(perfil.usuario, "detalhe"), False, False, 0)
            linha.pack_start(textos, True, True, 0)
            if perfil.criada:
                linha.pack_end(_rotulo(_("Created"), "detalhe"), False, False, 0)
            else:
                botao = Gtk.Button(label=_("Create account"))
                botao.connect(
                    "clicked",
                    lambda _b, p=perfil: self._executar(
                        ["contas", p.id], _("The account {nome} was created.").format(nome=p.nome(modo_atual))
                    ),
                )
                linha.pack_end(botao, False, False, 0)
            lista.add(linha)
        if not perfis:
            caixa.pack_start(_rotulo(_("No age profiles are installed.")), False, False, 0)
        else:
            caixa.pack_start(lista, False, False, 0)

    def _pagina_laboratorio(self, caixa: Gtk.Box) -> None:
        if estado.modo(self._raiz) == "casa":
            caixa.pack_start(_rotulo(_("Lab resets only work in school mode.")), False, False, 0)
            return
        caixa.pack_start(
            _rotulo(
                _(
                    "These accounts go back to their template at every login, so each class finds the computer "
                    'the same way. Files in "Meus Trabalhos" are always kept.'
                )
            ),
            False,
            False,
            0,
        )
        contas = estado.contas_laboratorio(self._raiz)
        if not contas:
            caixa.pack_start(_rotulo(_("No account resets at login.")), False, False, 0)
            return
        caixa.pack_start(
            _rotulo(
                _(
                    "To change a template: log in to that account, arrange it (for example, shortcuts on the "
                    "desktop), log out, come back to this account and save it here."
                )
            ),
            False,
            False,
            0,
        )
        perfis = estado.perfis(self._raiz, self._usuario_existe)
        nomes = {p.usuario: p.nome(estado.modo(self._raiz)) for p in perfis}
        # Youngest first, like the accounts page; accounts without a profile last.
        ordem = [p.usuario for p in perfis]
        contas.sort(key=lambda usuario: (ordem.index(usuario) if usuario in ordem else len(ordem), usuario))
        lista = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        lista.get_style_context().add_class("lista")
        for usuario in contas:
            linha = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            linha.pack_start(_rotulo(nomes.get(usuario, usuario)), True, True, 0)
            botao = Gtk.Button(label=_("Save current arrangement as template"))

            def salvar(_b: Gtk.Button, usuario: str = usuario) -> None:
                nome = nomes.get(usuario, usuario)
                if self._confirmar(
                    _("Save how {nome} looks now as its template?").format(nome=nome),
                    _("From the next login on, the account starts like this. Make sure nobody is using it now."),
                    _("Save template"),
                ):
                    self._executar(
                        ["laboratorio-modelo", usuario], _("The template of {nome} was saved.").format(nome=nome)
                    )

            botao.connect("clicked", salvar)
            linha.pack_end(botao, False, False, 0)
            lista.add(linha)
        caixa.pack_start(lista, False, False, 0)

    def _pagina_filtro(self, caixa: Gtk.Box) -> None:
        caixa.pack_start(
            _rotulo(
                _(
                    "The filter blocks adult websites in the children's and students' accounts, and keeps safe "
                    "search on in search sites such as Google, Bing and Yandex, in YouTube and in other sites that "
                    "have it. The adult account is never filtered."
                )
            ),
            False,
            False,
            0,
        )
        ligado = estado.filtro_ligado(self._raiz)
        linha = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        linha.pack_start(_rotulo(_("Website filter")), True, True, 0)
        chave = Gtk.Switch(active=ligado, valign=Gtk.Align.CENTER)
        chave.get_accessible().set_name(_("Website filter"))

        def mudou(interruptor: Gtk.Switch, _param: object) -> None:
            novo = interruptor.get_active()
            if novo == ligado:
                return
            if novo or self._confirmar(
                _("Turn the website filter off?"),
                _("Children and students will be able to open any website until it is turned on again."),
                _("Turn off"),
            ):
                self._executar(
                    ["filtro", "ligar" if novo else "desligar"],
                    _("The website filter is on.") if novo else _("The website filter is off."),
                )
            else:
                self.recarregar()

        chave.connect("notify::active", mudou)
        linha.pack_end(chave, False, False, 0)
        caixa.pack_start(linha, False, False, 0)
        if not ligado:
            caixa.pack_start(
                _rotulo(_("The filter is off, so the choices below only count when it is turned on again."), "detalhe"),
                False,
                False,
                0,
            )

        modo_atual = estado.modo(self._raiz)
        if not estado.filtro_listas_instalado(self._raiz):
            # An older tabula-filtro, without lists or per-account choices.
            filtradas = [
                p.nome(modo_atual) for p in estado.perfis(self._raiz, self._usuario_existe) if p.criada and p.filtro
            ]
            if filtradas:
                caixa.pack_start(
                    _rotulo(_("Filtered accounts: {contas}").format(contas=", ".join(filtradas)), "detalhe"),
                    False,
                    False,
                    0,
                )
            return

        casa = modo_atual == "casa"
        contas = estado.contas_filtro(self._raiz, self._usuario_existe)
        caixa.pack_start(_rotulo(_("Accounts"), "subtitulo"), False, False, 6)
        if casa:
            self._contas_filtro_casa(caixa, contas)
        else:
            self._contas_filtro_escola(caixa, contas, ligado)

        self._secao_sites(
            caixa,
            _("Blocked websites"),
            _(
                "These websites do not open in the filtered accounts. Blocking a website also blocks the addresses "
                "that end in it: blocking exemplo.com.br also blocks www.exemplo.com.br. You can paste the address "
                "straight from the browser."
            ),
            estado.sites_bloqueados(self._raiz),
            "bloquear",
            _("Block"),
            _("The list of blocked websites was updated."),
        )
        self._secao_sites(
            caixa,
            _("Allowed websites"),
            _(
                "These websites open in the filtered accounts even when AdGuard blocks them. Search sites such as "
                "Google, Bing and Yandex, YouTube and other sites that have safe search cannot be allowed, because "
                "that would turn safe search off. Parts of a website that come from other addresses may still be "
                "blocked."
            ),
            estado.sites_liberados(self._raiz),
            "liberar",
            _("Allow"),
            _("The list of allowed websites was updated."),
        )
        caixa.pack_start(
            _rotulo(
                _(
                    "A website blocked by these lists shows a “Server not found” page. A website blocked by AdGuard "
                    "shows AdGuard's warning page or a security warning. A browser that is already open can take "
                    "about a minute to notice a change."
                ),
                "detalhe",
            ),
            False,
            False,
            6,
        )

    def _contas_filtro_casa(self, caixa: Gtk.Box, contas: list[estado.ContaFiltro]) -> None:
        """Home mode: one switch per shared account."""
        caixa.pack_start(
            _rotulo(
                _(
                    "Choose which accounts have the filter. The adult account never has it. These accounts have no "
                    "password, so whoever opens one of them gets its choice."
                )
            ),
            False,
            False,
            0,
        )
        if not contas:
            return
        lista = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        lista.get_style_context().add_class("lista")
        for conta in contas:
            nome = conta.perfil.nome("casa")
            filtrada = conta.situacao == "filtrada"
            linha = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            linha.pack_start(_rotulo(nome), True, True, 0)
            chave = Gtk.Switch(active=filtrada, valign=Gtk.Align.CENTER)
            chave.get_accessible().set_name(_("Filter for {nome}").format(nome=nome))

            def mudou(
                interruptor: Gtk.Switch,
                _param: object,
                usuario: str = conta.perfil.usuario,
                nome: str = nome,
                antes: bool = filtrada,
            ) -> None:
                novo = interruptor.get_active()
                if novo == antes:
                    return
                if novo:
                    self._executar(
                        ["filtro-conta", usuario, "ligar"], _("The filter is on for {nome}.").format(nome=nome)
                    )
                elif self._confirmar(
                    _("Turn the filter off for {nome}?").format(nome=nome),
                    _(
                        "Anyone who opens the {nome} account, children included, will be able to open any website, "
                        "and the lists of blocked and allowed websites will not apply there."
                    ).format(nome=nome),
                    _("Turn off"),
                ):
                    self._executar(
                        ["filtro-conta", usuario, "desligar"], _("The filter is off for {nome}.").format(nome=nome)
                    )
                else:
                    self.recarregar()

            chave.connect("notify::active", mudou)
            linha.pack_end(chave, False, False, 0)
            lista.add(linha)
        caixa.pack_start(lista, False, False, 0)

    def _contas_filtro_escola(self, caixa: Gtk.Box, contas: list[estado.ContaFiltro], ligado: bool) -> None:
        """School mode (or not set up yet): every shared account is filtered; home-mode choices read-only."""
        if ligado:
            caixa.pack_start(_rotulo(_("In school mode every shared account is filtered.")), False, False, 0)
        if contas:
            caixa.pack_start(
                _rotulo(
                    _("Filtered accounts: {contas}").format(contas=", ".join(c.perfil.nome("escola") for c in contas)),
                    "detalhe",
                ),
                False,
                False,
                0,
            )
        guardadas = [c.perfil for c in contas if c.situacao == "filtrada-escola"]
        if not guardadas:
            return
        self._guardado_para_casa(caixa)
        for perfil in guardadas:
            caixa.pack_start(
                _rotulo(_("{conta}: no website filter in home mode.").format(conta=_nome_guardado(perfil)), "detalhe"),
                False,
                False,
                0,
            )

    def _guardado_para_casa(self, caixa: Gtk.Box) -> None:
        """The heading for home-mode choices shown, read-only, in school mode."""
        caixa.pack_start(_rotulo(_("Kept for home mode"), "subtitulo"), False, False, 6)
        caixa.pack_start(
            _rotulo(
                _(
                    "These are home-mode choices. They do not apply in school mode and apply again when the computer "
                    "goes back to home mode. To change them, switch to home mode."
                )
            ),
            False,
            False,
            0,
        )

    def _secao_sites(
        self,
        caixa: Gtk.Box,
        titulo: str,
        explicacao: str,
        sites: list[estado.Site],
        acao: str,
        rotulo_botao: str,
        sucesso: str,
    ) -> None:
        """One of the website lists: its entries, each removable, and a field to add one."""
        caixa.pack_start(_rotulo(titulo, "subtitulo"), False, False, 6)
        caixa.pack_start(_rotulo(explicacao), False, False, 0)
        if sites:
            lista = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
            lista.get_style_context().add_class("lista")
            for site in sites:
                linha = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
                linha.pack_start(_rotulo(site.nome), True, True, 0)
                remover = Gtk.Button(label=_("Remove"))
                remover.get_accessible().set_name(_("Remove {site}").format(site=site.nome))
                remover.connect(
                    "clicked",
                    lambda _b, s=site: self._executar(
                        ["filtro-site", "remover", s.linha], _("The website was taken off the list.")
                    ),
                )
                linha.pack_end(remover, False, False, 0)
                lista.add(linha)
            caixa.pack_start(lista, False, False, 0)
        else:
            caixa.pack_start(_rotulo(_("No websites yet."), "detalhe"), False, False, 0)

        entrada = Gtk.Entry(placeholder_text=_("Website address, for example exemplo.com.br"))
        entrada.get_accessible().set_name(titulo)
        # A refused address stays in the field to be fixed; an added one is cleared.
        entrada.set_text(self._rascunhos.get(acao, ""))
        botao = Gtk.Button(label=rotulo_botao)

        def digitado(campo: Gtk.Entry) -> None:
            self._rascunhos[acao] = campo.get_text()

        def acrescentado(codigo: int) -> None:
            if codigo == 0:
                self._rascunhos.pop(acao, None)

        def acrescentar(_widget: Gtk.Widget) -> None:
            endereco = entrada.get_text().strip()
            if endereco:
                self._executar(["filtro-site", acao, endereco], sucesso, acrescentado)

        entrada.connect("changed", digitado)
        entrada.connect("activate", acrescentar)
        botao.connect("clicked", acrescentar)
        linha = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        linha.pack_start(entrada, True, True, 0)
        linha.pack_start(botao, False, False, 0)
        caixa.pack_start(linha, False, False, 0)

    def _pagina_tempo(self, caixa: Gtk.Box) -> None:
        # Limits changed and not saved yet stay for the accounts still listed, unless the saved
        # limit changed meanwhile (outside the window, or saved here): then the saved one shows.
        rascunhos, self._rascunhos_tempo = self._rascunhos_tempo, {}
        if not estado.tempo_instalado(self._raiz):
            caixa.pack_start(_rotulo(_("Screen time is not installed on this computer.")), False, False, 0)
            return
        limites = estado.limites_tempo(self._raiz, self._usuario_existe)
        if estado.modo(self._raiz) != "casa":
            caixa.pack_start(_rotulo(_("Screen time works only in home mode.")), False, False, 0)
            if limites:
                self._guardado_para_casa(caixa)
                for perfil, minutos in limites:
                    caixa.pack_start(
                        _rotulo(
                            _("{conta}: {minutos} minutes a day in home mode.").format(
                                conta=_nome_guardado(perfil), minutos=minutos
                            ),
                            "detalhe",
                        ),
                        False,
                        False,
                        0,
                    )
            return

        for texto in (
            _(
                "Choose how long each child's account can be used each day. The limit is the same every day and "
                "starts again at midnight. When the time is up, the session closes and anything not saved is lost."
            ),
            _(
                "Warnings appear on the screen before that. Children who cannot read yet do not understand them: "
                "agree on the time with them, or stay close when it is running out."
            ),
            _(
                "The limit applies to the account, whichever child opens it. In an account without a limit, any "
                "child can use the computer with no limit."
            ),
        ):
            caixa.pack_start(_rotulo(texto), False, False, 0)

        elegiveis = estado.perfis_tempo(self._raiz, self._usuario_existe)
        if not elegiveis:
            caixa.pack_start(
                _rotulo(_("There are no children's accounts on this computer. Create one in Accounts and mode.")),
                False,
                False,
                0,
            )
            return
        guardados = {p.usuario: m for p, m in limites}
        lista = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        lista.get_style_context().add_class("lista")
        # One size group per column, so the controls line up from row to row like a grid,
        # whether or not a row has a limit to remove.
        colunas = [Gtk.SizeGroup(mode=Gtk.SizeGroupMode.HORIZONTAL) for _coluna in range(3)]
        for perfil in elegiveis:
            conta = perfil.nome("casa")
            limite = guardados.get(perfil.usuario)
            linha = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            textos = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            textos.pack_start(_rotulo(conta), False, False, 0)
            situacao = _("{minutos} minutes a day").format(minutos=limite) if limite else _("No limit")
            textos.pack_start(_rotulo(situacao, "detalhe"), False, False, 0)
            linha.pack_start(textos, True, True, 0)

            mostrado = limite or 60
            rascunho = rascunhos.get(perfil.usuario)
            if rascunho is not None and rascunho[0] == limite:
                mostrado = rascunho[1]
                self._rascunhos_tempo[perfil.usuario] = rascunho
            ajuste = Gtk.Adjustment(
                value=mostrado,
                lower=estado.TEMPO_MINIMO,
                upper=estado.TEMPO_MAXIMO,
                step_increment=15,
                page_increment=60,
            )
            minutos = Gtk.SpinButton(adjustment=ajuste, digits=0, numeric=True, valign=Gtk.Align.CENTER)
            minutos.get_accessible().set_name(_("Daily limit for {conta}").format(conta=conta))

            def mudou_minutos(giro: Gtk.SpinButton, usuario: str = perfil.usuario, limite: int | None = limite) -> None:
                escolhido = giro.get_value_as_int()
                if escolhido == (limite or 60):
                    self._rascunhos_tempo.pop(usuario, None)
                else:
                    self._rascunhos_tempo[usuario] = (limite, escolhido)

            minutos.connect("value-changed", mudou_minutos)
            unidade = _rotulo(_("minutes"))
            unidade.set_valign(Gtk.Align.CENTER)
            valor = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            valor.pack_start(minutos, False, False, 0)
            valor.pack_start(unidade, False, False, 0)
            salvar = Gtk.Button(label=_("Save limit"), valign=Gtk.Align.CENTER)
            salvar.get_accessible().set_name(_("Save limit for {conta}").format(conta=conta))
            salvar.connect(
                "clicked",
                lambda _b, usuario=perfil.usuario, spin=minutos: self._executar(
                    ["tempo", "definir", usuario, str(spin.get_value_as_int())], _("Screen time limit saved.")
                ),
            )
            if limite:
                tirar: Gtk.Widget = Gtk.Button(label=_("Remove limit"), valign=Gtk.Align.CENTER)
                tirar.get_accessible().set_name(_("Remove limit for {conta}").format(conta=conta))
                tirar.connect(
                    "clicked",
                    lambda _b, usuario=perfil.usuario: self._executar(
                        ["tempo", "remover", usuario], _("Screen time limit removed.")
                    ),
                )
            else:
                # An empty cell as wide as the button, even when no row has a limit: the controls
                # never move, so a second click after removing a limit cannot land on Save.
                # A stack is as wide as its widest page, shown or not; the button page stays hidden.
                tirar = Gtk.Stack()
                tirar.add_named(Gtk.Button(label=_("Remove limit"), sensitive=False), "medida")
                tirar.add_named(Gtk.Box(), "vazio")
                tirar.show_all()
                tirar.set_visible_child_name("vazio")
            for coluna, controle in zip(colunas, (valor, salvar, tirar), strict=True):
                coluna.add_widget(controle)
                linha.pack_start(controle, False, False, 0)
            lista.add(linha)
        caixa.pack_start(lista, False, False, 0)
        for texto in (
            _(
                "Time already used today may count. If the child already used more than the new limit today, the "
                "session closes in about a minute."
            ),
            _("To give more time just for today, raise the limit and lower it again tomorrow."),
        ):
            caixa.pack_start(_rotulo(texto, "detalhe"), False, False, 0)

    def _recursos(self) -> dict[str, tuple[str, str]]:
        """Each accessibility feature's title and detail, in estado.RECURSOS order."""
        textos = {
            "leitor": (
                _("Screen reader"),
                _(
                    "Reads the screen aloud with the Letícia voice. Needs speakers or headphones. Super+Alt+S turns "
                    "it on and off at any time."
                ),
            ),
            "teclado": (_("On-screen keyboard"), _("A keyboard on the screen, for typing with the mouse or by touch.")),
            "contraste": (_("High contrast"), _("Black text on a white background, with strong outlines.")),
            "texto-grande": (_("Larger text"), _("Larger letters, mouse pointer and window titles.")),
            "dislexia": (
                _("Dyslexia font"),
                _("Menus and windows use the OpenDyslexic font. Web pages and documents keep their own fonts."),
            ),
        }
        return {recurso: textos[recurso] for recurso in estado.RECURSOS}

    def _nota_vlibras(self, caixa: Gtk.Box) -> None:
        caixa.pack_start(
            _rotulo(
                _(
                    "Libras: Firefox has the VLibras button in every account. It translates the text you choose into "
                    "Libras with a 3D avatar. It needs the internet, and the chosen text goes to the federal "
                    "government's VLibras service."
                )
            ),
            False,
            False,
            6,
        )

    def _pagina_acessibilidade(self, caixa: Gtk.Box) -> None:
        if not estado.acessibilidade_instalada(self._raiz):
            caixa.pack_start(_rotulo(_("Accessibility settings are not installed on this computer.")), False, False, 0)
            if estado.vlibras_instalado(self._raiz):
                self._nota_vlibras(caixa)
            return
        modo_atual = estado.modo(self._raiz)
        textos = [
            _(
                "Choose what each account turns on by itself at login. The choice is kept on this computer and "
                "works from the next login."
            ),
            _(
                "Shared accounts have no password, so the choice applies to whoever opens the account on this "
                "computer. In a school lab, turn it on in the computer where the student sits."
            ),
        ]
        if modo_atual != "casa":
            textos.append(_("In school mode, students' own changes disappear at every login. These choices do not."))
        for texto in textos:
            caixa.pack_start(_rotulo(texto), False, False, 0)

        # The login screen keeps the screen reader and the on-screen keyboard on for every account.
        na_entrada = estado.tela_de_entrada(self._raiz)
        if na_entrada:
            nomes = {"leitor": _("the screen reader"), "teclado": _("the on-screen keyboard")}
            lista = f" {_('and')} ".join(nomes[r] for r in na_entrada)
            if len(na_entrada) == 1:
                aviso = _("At the login screen, {lista} stays on for every account on this computer.")
            else:
                aviso = _("At the login screen, {lista} stay on for every account on this computer.")
            linha = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            linha.pack_start(_rotulo(aviso.format(lista=lista)), True, True, 0)
            desligar = Gtk.Button(label=_("Turn off at the login screen"), valign=Gtk.Align.CENTER)
            desligar.get_accessible().set_name(_("Turn off at the login screen"))
            desligar.connect(
                "clicked",
                lambda _b: self._executar(
                    ["acessibilidade-tela-de-entrada", "desligar"],
                    _("Done. The login screen no longer turns them on, from the next login."),
                ),
            )
            linha.pack_end(desligar, False, False, 0)
            caixa.pack_start(linha, False, False, 6)

        proprio = GLib.get_user_name()
        caixa.pack_start(_rotulo(_("This account ({conta})").format(conta=proprio), "subtitulo"), False, False, 6)
        self._lista_acessibilidade(caixa, proprio, proprio)
        perfis = [p for p in estado.perfis_acessibilidade(self._raiz, self._usuario_existe) if p.usuario != proprio]
        for perfil in perfis:
            nome = perfil.nome(modo_atual)
            caixa.pack_start(_rotulo(nome, "subtitulo"), False, False, 6)
            self._lista_acessibilidade(caixa, perfil.usuario, nome)
        if not perfis:
            caixa.pack_start(
                _rotulo(_("There are no shared accounts on this computer. Create one in Accounts and mode.")),
                False,
                False,
                6,
            )
        if estado.vlibras_instalado(self._raiz):
            self._nota_vlibras(caixa)

    def _lista_acessibilidade(self, caixa: Gtk.Box, usuario: str, conta: str) -> None:
        """One account's five switches. A change is saved at once, for the account's next login."""
        ligados = estado.recursos_acessibilidade(usuario, self._raiz)
        lista = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        lista.get_style_context().add_class("lista")
        for recurso, (titulo, detalhe) in self._recursos().items():
            ligado = recurso in ligados
            linha = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            textos = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            textos.pack_start(_rotulo(titulo), False, False, 0)
            textos.pack_start(_rotulo(detalhe, "detalhe"), False, False, 0)
            linha.pack_start(textos, True, True, 0)
            chave = Gtk.Switch(active=ligado, valign=Gtk.Align.CENTER)
            chave.get_accessible().set_name(_("{recurso} for {conta}").format(recurso=titulo, conta=conta))

            def mudou(interruptor: Gtk.Switch, _param: object, recurso: str = recurso, antes: bool = ligado) -> None:
                novo = interruptor.get_active()
                if novo == antes:
                    return
                self._executar(
                    ["acessibilidade", usuario, recurso, "ligar" if novo else "desligar"],
                    _("Saved. It takes effect the next time someone opens {conta}.").format(conta=conta),
                )

            chave.connect("notify::active", mudou)
            linha.pack_end(chave, False, False, 0)
            lista.add(linha)
        caixa.pack_start(lista, False, False, 0)

    def _pagina_conteudos(self, caixa: Gtk.Box) -> None:
        self._botao_baixar_todos = None
        itens = estado.conteudos_oferecidos(self._raiz)
        if itens is None:
            caixa.pack_start(_rotulo(_("Extras are not installed on this computer.")), False, False, 0)
            return
        caixa.pack_start(
            _rotulo(
                _(
                    "Optional reading and programs that do not come with Tabula. Nothing is installed until you "
                    "choose, and each one needs internet to download."
                )
            ),
            False,
            False,
            0,
        )
        # A rebuild while something installs (another page's action, say) keeps the progress
        # showing: the next lines move the new bar.
        anterior = self._progresso if self._ocupado else None
        self._progresso = None
        # Focusable, so the keyboard can rest on it while "Download all" runs (its button is then
        # insensitive) and a screen reader reads where the run is.
        progresso = Gtk.ProgressBar(no_show_all=True, can_focus=True)
        progresso.get_accessible().set_name(_("Progress"))
        if anterior is not None:
            self._iniciar_progresso(progresso)
            progresso.set_fraction(anterior.get_fraction())
            progresso.set_show_text(True)
            progresso.set_text(anterior.get_text() or "")
        if any(not i.instalado for i in itens):
            linha = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            baixar = Gtk.Button(label=_("Download all"), valign=Gtk.Align.CENTER)
            baixar.get_accessible().set_name(_("Download all extras not installed yet"))
            baixar.set_sensitive(not self._ocupado)
            baixar.connect("clicked", lambda _b: self._baixar_todos(progresso))
            linha.pack_start(baixar, False, False, 0)
            linha.pack_start(
                _rotulo(
                    _("Installs every item below that is not installed yet, one after another, with one password."),
                    "detalhe",
                ),
                False,
                False,
                0,
            )
            caixa.pack_start(linha, False, False, 0)
            self._botao_baixar_todos = baixar
        caixa.pack_start(progresso, False, False, 0)

        abas = Gtk.Stack(transition_type=Gtk.StackTransitionType.NONE, homogeneous=False)
        seletor = Gtk.StackSwitcher(stack=abas, halign=Gtk.Align.START)
        caixa.pack_start(seletor, False, False, 0)
        caixa.pack_start(abas, False, False, 0)
        nomes = self._nomes_perfis()
        memoria, livre = self._memoria(), self._espaco_livre()
        for aba, titulo, tipo in (
            ("conteudos", _("Reading"), "zim"),
            ("programas", _("Programs"), "pacote"),
        ):
            lista = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
            for item in (i for i in itens if i.tipo == tipo):
                avisos = self._avisos_conteudo(item, memoria, livre)
                lista.pack_start(self._linha_conteudo(item, nomes, progresso, avisos), False, False, 0)
            abas.add_titled(lista, aba, titulo)
        abas.show_all()
        abas.set_visible_child_name(self._aba_extras)
        abas.connect(
            "notify::visible-child-name", lambda pilha, _p: setattr(self, "_aba_extras", pilha.get_visible_child_name())
        )

    def _nomes_perfis(self) -> dict[str, str]:
        """Who sees an extra in the menu, by catalog profile id, in this computer's mode."""
        modo_atual = estado.modo(self._raiz)
        nomes = {p.id: p.nome(modo_atual) for p in estado.perfis(self._raiz, self._usuario_existe)}
        nomes["adulto"] = _("the adult")
        return nomes

    def _avisos_conteudo(self, item: estado.Conteudo, memoria: int | None, livre: int | None) -> list[str]:
        """Why an item may not suit this computer, in words. A warning never hides nor blocks it."""
        textos = []
        for motivo in estado.avisos_conteudo(item, memoria, livre):
            if motivo == "disco":
                textos.append(
                    _(
                        "Little free space on the disk ({megas} MB): it may not fit, or leave no room for "
                        "updates. If you can, free some space before installing."
                    ).format(megas=(livre or 0) // (1024 * 1024))
                )
            else:
                textos.append(
                    _(
                        "This computer has little memory ({gigas} GB), and these programs may make it slow. "
                        "You can install them anyway."
                    ).format(gigas=max(1, round((memoria or 0) / 1024**3)))
                )
        return textos

    def _linha_conteudo(
        self, item: estado.Conteudo, nomes: dict[str, str], progresso: Gtk.ProgressBar, avisos: list[str]
    ) -> Gtk.Widget:
        linha = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        linha.pack_start(_rotulo(f"<b>{GLib.markup_escape_text(item.nome)}</b>", markup=True), False, False, 0)
        linha.pack_start(_rotulo(item.descricao), False, False, 0)
        detalhes = [_("About {megas} MB").format(megas=_megas(item.tamanho))]
        quem = [nomes[p] for p in item.perfis if p in nomes]
        if quem:
            detalhes.append(_("In the menu of: {quem}").format(quem=", ".join(quem)))
        if item.licenca:
            detalhes.append(_("Licence: {licenca}").format(licenca=item.licenca))
        linha.pack_start(_rotulo(" · ".join(detalhes), "detalhe"), False, False, 0)
        for aviso in avisos:
            linha.pack_start(_rotulo(aviso, "alerta"), False, False, 0)

        botoes = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        if item.instalado:
            botoes.pack_start(_rotulo(_("Installed."), "detalhe"), False, False, 0)
            remover = Gtk.Button(label=_("Remove"))
            remover.get_accessible().set_name(_("Remove {nome}").format(nome=item.nome))
            remover.connect("clicked", lambda _b: self._remover_conteudo(item, progresso))
            botoes.pack_start(remover, False, False, 0)
        else:
            instalar = Gtk.Button(label=_("Install"))
            instalar.get_accessible().set_name(_("Install {nome}").format(nome=item.nome))
            instalar.connect("clicked", lambda _b: self._instalar_conteudo(item, progresso))
            botoes.pack_start(instalar, False, False, 0)
            if item.tipo == "zim":
                arquivo = Gtk.Button(label=_("Install from a file…"))
                arquivo.get_accessible().set_name(_("Install {nome} from a file").format(nome=item.nome))
                arquivo.connect("clicked", lambda _b: self._instalar_de_arquivo(item, progresso))
                botoes.pack_start(arquivo, False, False, 0)
        linha.pack_start(botoes, False, False, 0)
        return linha

    def _iniciar_progresso(self, progresso: Gtk.ProgressBar) -> None:
        self._progresso = progresso
        progresso.set_fraction(0)
        progresso.show()

    def _instalar_conteudo(self, item: estado.Conteudo, progresso: Gtk.ProgressBar) -> None:
        if self._ocupado:
            return
        self._iniciar_progresso(progresso)
        self._executar_com_progresso(
            ["conteudo", "instalar", item.id], _("{nome} is installed.").format(nome=item.nome)
        )

    def _instalar_de_arquivo(self, item: estado.Conteudo, progresso: Gtk.ProgressBar) -> None:
        if self._ocupado:
            return
        escolha = Gtk.FileChooserNative.new(
            _("Choose the file for {nome}").format(nome=item.nome), self, Gtk.FileChooserAction.OPEN, None, None
        )
        filtro = Gtk.FileFilter()
        filtro.set_name(_("Kiwix files (.zim)"))
        filtro.add_pattern("*.zim")
        escolha.add_filter(filtro)
        with self._dialogo_aberto():
            resposta = escolha.run()
        caminho = escolha.get_filename()
        escolha.destroy()
        if resposta != Gtk.ResponseType.ACCEPT or not caminho:
            return
        self._iniciar_progresso(progresso)
        self._executar_com_progresso(
            ["conteudo", "instalar", item.id, "--de", caminho], _("{nome} is installed.").format(nome=item.nome)
        )

    def _baixar_todos(self, progresso: Gtk.ProgressBar) -> None:
        """Installs every item the page offers that is not installed, in one helper run (one
        password). Nothing starts when all of them do not fit on the disk."""
        if self._ocupado:
            return
        pendentes = estado.conteudos_pendentes(self._raiz) or []
        if not pendentes:
            return
        livre = self._espaco_livre()
        total = estado.tamanho_total(pendentes, self._raiz)
        if not estado.cabe_tudo(pendentes, livre, self._raiz):
            self._avisar(
                _(
                    "There is not enough free space on the disk to download everything at once. The extras "
                    "take about {total} MB, {folga} MB must stay free for updates, and the disk has {livre} MB "
                    "free. Free some space on the disk, or install the items one at a time."
                ).format(
                    total=_megas(total),
                    folga=estado.FOLGA_DISCO // (1024 * 1024),
                    livre=(livre or 0) // (1024 * 1024),
                ),
                Gtk.MessageType.WARNING,
            )
            return
        memoria = self._memoria()
        linhas = []
        for item in pendentes:
            # What is left of an interrupted download only, as in the total.
            megas = _megas(estado.falta_baixar(item, self._raiz))
            linhas.append(_("{nome} (about {megas} MB)").format(nome=item.nome, megas=megas))
            linhas += [f"    {aviso}" for aviso in self._avisos_conteudo(item, memoria, livre)]
        detalhe = (
            "\n".join(linhas)
            + "\n\n"
            + _(
                "Total: about {megas} MB. They are installed one after another, and the administrator password is "
                "asked once. If one of them cannot be installed, the others go on."
            ).format(megas=_megas(total))
        )
        if not self._confirmar(_("Download every extra not installed yet?"), detalhe, _("Download all")):
            return
        nomes = {i.id: i.nome for i in pendentes}
        self._iniciar_progresso(progresso)
        # The button goes insensitive while the run lasts: the focus moves to the progress first,
        # or it would be lost.
        progresso.grab_focus()
        self._executar_com_progresso(
            ["conteudo", "instalar", *nomes],
            _("Everything was installed: {nomes}.").format(nomes="; ".join(nomes.values())),
            nomes,
        )

    def _remover_conteudo(self, item: estado.Conteudo, progresso: Gtk.ProgressBar) -> None:
        if self._ocupado:
            return
        if not self._confirmar(
            _("Remove {nome}?").format(nome=item.nome),
            _("It leaves this computer for every account. You can install it again later."),
            _("Remove"),
        ):
            return
        self._iniciar_progresso(progresso)
        self._executar_com_progresso(["conteudo", "remover", item.id], _("{nome} was removed.").format(nome=item.nome))

    def _pagina_atualizacoes(self, caixa: Gtk.Box) -> None:
        linha = estado.linha(self._raiz)
        versao = estado.versao_tabula(self._raiz)
        ultima = estado.ultima_atualizacao(self._raiz)
        caixa.pack_start(
            _rotulo(
                _(
                    "This computer installs security updates and Tabula fixes by itself every day. New Tabula "
                    "versions only come when an adult chooses, during the January break."
                )
            ),
            False,
            False,
            0,
        )
        grade = Gtk.Grid(column_spacing=18, row_spacing=8)
        itens = [
            (_("Tabula version"), versao or _("unknown")),
            (_("Fixes for version"), linha.linha or _("none")),
        ]
        fim = linha.fim_data()
        if fim is not None:
            itens.append((_("Fixes until"), _data(fim)))
        elif linha.linha:
            itens.append((_("Fixes until"), _("no end date yet: the next version is not out")))
        itens.append(
            (_("Last automatic update"), ultima.strftime("%d/%m/%Y %H:%M") if ultima else _("none recorded yet"))
        )
        for posicao, (nome, valor) in enumerate(itens):
            grade.attach(_rotulo(nome, "detalhe"), 0, posicao, 1, 1)
            grade.attach(_rotulo(valor), 1, posicao, 1, 1)
        caixa.pack_start(grade, False, False, 0)

        if fim is not None and fim < dt.date.today():
            caixa.pack_start(
                _rotulo(_("This version no longer gets Tabula fixes. Move to the next version."), "alerta"),
                False,
                False,
                0,
            )
        if linha.proxima:
            caixa.pack_start(
                _rotulo(
                    _("Tabula {versao} is out. Moving to it will be possible from this page.").format(
                        versao=linha.proxima
                    )
                ),
                False,
                False,
                0,
            )
        if estado.reinicio_pendente(self._raiz):
            caixa.pack_start(
                _rotulo(_("An update needs a restart to finish. Restart when nobody is using the computer."), "alerta"),
                False,
                False,
                0,
            )
        botao = Gtk.Button(label=_("Look for updates now"), halign=Gtk.Align.START)
        botao.connect(
            "clicked",
            lambda _b: self._executar(
                ["atualizar"], _("Looking for updates. They install in the background; you can keep working.")
            ),
        )
        caixa.pack_start(botao, False, False, 6)

    def _pagina_veyon(self, caixa: Gtk.Box) -> None:
        # School mode only (SO_ESCOLA): a home computer has no Veyon page.
        papel = estado.veyon(self._raiz)
        texto = {
            "professor": _("This is the teacher's computer. Open Veyon Master to see the students' screens."),
            "aluno": _("This is a student computer: the teacher's computer can see and help it."),
            None: _("Veyon is off on this computer."),
        }[papel]
        caixa.pack_start(_rotulo(texto), False, False, 0)
        caixa.pack_start(
            _rotulo(
                _(
                    "The lab USB stick sets this up when it installs Tabula. To change it by hand, see the "
                    '"Veyon" guide in Tabula\'s documentation.'
                ),
                "detalhe",
            ),
            False,
            False,
            0,
        )

    def _pagina_relatorio(self, caixa: Gtk.Box) -> None:
        caixa.pack_start(
            _rotulo(
                _(
                    "This saves a short text file about this computer for whoever helps you: Tabula's version "
                    "and settings, the hardware, the services that failed and, for the last few times it was "
                    "used, whether it was shut down normally and how many kernel errors were logged. It does not "
                    "include anyone's files, websites or passwords. Read it below before saving."
                )
            ),
            False,
            False,
            0,
        )
        self._relatorio_texto = relatorio.gerar(self._raiz, usuario_existe=self._usuario_existe)
        visor = Gtk.TextView(editable=False, monospace=True, wrap_mode=Gtk.WrapMode.WORD_CHAR)
        visor.get_buffer().set_text(self._relatorio_texto)
        rolagem = Gtk.ScrolledWindow(min_content_height=220)
        rolagem.add(visor)
        caixa.pack_start(rolagem, True, True, 0)

        area = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DESKTOP)
        destinos = relatorio.destinos(area_de_trabalho=Path(area) if area else Path.home())
        escolha = Gtk.ComboBoxText()
        for destino in destinos:
            rotulo = _("Desktop") if area and destino == Path(area) else destino.name
            escolha.append(str(destino), rotulo)
        # The folder chosen before a rebuild, while it is still there (a USB stick can go).
        if destinos and not (self._destino_relatorio and escolha.set_active_id(self._destino_relatorio)):
            escolha.set_active(0)
        escolha.connect("changed", lambda combo: setattr(self, "_destino_relatorio", combo.get_active_id()))
        linha = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        linha.pack_start(_rotulo(_("Save to:")), False, False, 0)
        linha.pack_start(escolha, False, False, 0)
        botao = Gtk.Button(label=_("Save report"))
        linha.pack_start(botao, False, False, 0)
        caixa.pack_start(linha, False, False, 0)

        if estado.modo(self._raiz) == "casa":
            depois = _("Then give the file to whoever helps you with this computer, saying what happened.")
        else:
            depois = _("Then give the file to whoever looks after the school's computers.")
        caixa.pack_start(_rotulo(depois, "detalhe"), False, False, 0)
        contato = estado.contato(self._raiz)
        if contato:
            # Whoever looks after the computer comes first; the project is for problems in Tabula itself.
            projeto = _("To tell the Tabula project about a problem, send the file to {email}.")
            caixa.pack_start(_rotulo(projeto.format(email=contato), "detalhe"), False, False, 0)

        def salvar(_b: Gtk.Button) -> None:
            pasta = escolha.get_active_id()
            if not pasta:
                self._avisar(_("Plug in a USB stick or choose the Desktop."), Gtk.MessageType.WARNING)
                return
            try:
                arquivo = relatorio.salvar(self._relatorio_texto, Path(pasta))
            except OSError as erro:
                self._avisar(
                    _("Could not save the report: {erro}").format(erro=os.strerror(erro.errno or 0)),
                    Gtk.MessageType.ERROR,
                )
                return
            self._avisar(_("Report saved as {arquivo}.").format(arquivo=arquivo), Gtk.MessageType.INFO)

        botao.connect("clicked", salvar)
