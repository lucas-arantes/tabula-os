"""The Central da Escola window: one page per task, in a sidebar."""

from __future__ import annotations

import datetime as dt
import os
from collections.abc import Callable
from pathlib import Path

from gi.repository import Gio, GLib, Gtk, Pango

from . import AJUDANTE, estado, relatorio
from .i18n import _

# pkexec's exit codes when nobody typed the password.
PKEXEC_CANCELADO = (126, 127)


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


class Pagina(Gtk.ScrolledWindow):
    """A scrollable page whose content is rebuilt whenever the state changes."""

    def __init__(self, titulo: str, construir: Callable[[Gtk.Box], None]):
        super().__init__(hscrollbar_policy=Gtk.PolicyType.NEVER)
        self._titulo = titulo
        self._construir = construir
        self._caixa = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self._caixa.get_style_context().add_class("pagina")
        self.add(self._caixa)

    def recarregar(self) -> None:
        for filho in self._caixa.get_children():
            self._caixa.remove(filho)
        self._caixa.pack_start(_rotulo(self._titulo, "titulo"), False, False, 0)
        self._construir(self._caixa)
        self._caixa.show_all()


class CentralWindow(Gtk.ApplicationWindow):
    def __init__(self, application: Gtk.Application, raiz: Path = estado.RAIZ):
        super().__init__(application=application, title=_("School Center"))
        self.get_style_context().add_class("tabula-central")
        self.set_default_size(900, 620)
        self.set_icon_name("preferences-system")
        self._raiz = raiz
        self._ocupado = False
        self._relatorio_texto = ""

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
            ("atualizacoes", _("Updates"), self._pagina_atualizacoes),
            ("veyon", _("Classroom (Veyon)"), self._pagina_veyon),
            ("relatorio", _("Report a problem"), self._pagina_relatorio),
        ):
            pagina = Pagina(titulo, construir)
            self._paginas[nome] = pagina
            self._pilha.add_titled(pagina, nome, titulo)

        lateral = Gtk.StackSidebar(stack=self._pilha)
        lateral.get_style_context().add_class("lateral")
        corpo = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        corpo.pack_start(lateral, False, False, 0)
        corpo.pack_start(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL), False, False, 0)
        corpo.pack_start(self._pilha, True, True, 0)

        raiz_caixa = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        raiz_caixa.pack_start(self._aviso, False, False, 0)
        raiz_caixa.pack_start(corpo, True, True, 0)
        self.add(raiz_caixa)
        self.recarregar()

    # State and actions

    def mostrar_pagina(self, nome: str) -> None:
        if nome in self._paginas:
            self._pilha.set_visible_child_name(nome)

    def recarregar(self) -> None:
        for pagina in self._paginas.values():
            pagina.recarregar()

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
        resposta = dialogo.run()
        dialogo.destroy()
        return resposta == Gtk.ResponseType.OK

    def _executar(self, argumentos: list[str], sucesso: str) -> None:
        """Runs the helper through pkexec, then shows the result and reloads."""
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
            if codigo == 0:
                self._avisar(sucesso, Gtk.MessageType.INFO)
            elif codigo in PKEXEC_CANCELADO:
                self._avisar(_("Nothing changed: the administrator password was not typed."), Gtk.MessageType.WARNING)
            else:
                ultima = (saida or "").strip().splitlines()[-1:] or [""]
                self._avisar(
                    _("Something went wrong and nothing may have changed. {detalhe}").format(detalhe=ultima[0]),
                    Gtk.MessageType.ERROR,
                )
            self.recarregar()

        processo.communicate_utf8_async(None, None, terminou)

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
            if self._confirmar(
                _("Change this computer to {modo} mode?").format(modo=_("school") if novo == "escola" else _("home")),
                _("The shared accounts get the names of that mode, and lab resets are turned on or off with it."),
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
        perfis = estado.perfis(self._raiz)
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
        perfis = estado.perfis(self._raiz)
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
                    "The filter blocks adult websites and turns on safe search in Google, Bing and YouTube for the "
                    "children's and students' accounts. The adult account is never filtered."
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
        filtradas = [p.nome(estado.modo(self._raiz)) for p in estado.perfis(self._raiz) if p.criada and p.filtro]
        if filtradas:
            caixa.pack_start(
                _rotulo(_("Filtered accounts: {contas}").format(contas=", ".join(filtradas)), "detalhe"),
                False,
                False,
                0,
            )
        caixa.pack_start(
            _rotulo(
                _(
                    "A blocked website shows a connection error, not a warning page: that is how the filter "
                    "works. Choosing websites to allow or block comes in a later version."
                ),
                "detalhe",
            ),
            False,
            False,
            0,
        )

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
                    "and settings, the hardware and recent errors. It does not include anyone's files, "
                    "websites or passwords. Read it below before saving."
                )
            ),
            False,
            False,
            0,
        )
        self._relatorio_texto = relatorio.gerar(self._raiz)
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
        if destinos:
            escolha.set_active(0)
        linha = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        linha.pack_start(_rotulo(_("Save to:")), False, False, 0)
        linha.pack_start(escolha, False, False, 0)
        botao = Gtk.Button(label=_("Save report"))
        linha.pack_start(botao, False, False, 0)
        caixa.pack_start(linha, False, False, 0)

        contato = estado.contato(self._raiz)
        if contato:
            depois = _("Then send the file to {email}, saying what happened.").format(email=contato)
        else:
            depois = _("Then give the file to whoever looks after the school's computers.")
        caixa.pack_start(_rotulo(depois, "detalhe"), False, False, 0)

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
