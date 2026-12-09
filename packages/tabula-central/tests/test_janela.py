"""Builds the Central window on fake systems and checks what each page offers.

Needs GTK and a display (xvfb-run in CI); skipped without them. Strings are the
English msgids: the translations folder is pointed at an empty one before the
window module is imported.
"""

import os
import tempfile
import time
from pathlib import Path

import pytest

gi = pytest.importorskip("gi")
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gio, GLib, Gtk, Pango  # noqa: E402

if not Gtk.init_check([])[0]:
    pytest.skip("no display", allow_module_level=True)

os.environ["TABULA_CENTRAL_LOCALEDIR"] = tempfile.mkdtemp(prefix="tabula-central-sem-traducao-")

from tabula_central import estado  # noqa: E402
from tabula_central.window import LARGURA_LATERAL, CentralWindow  # noqa: E402

PERFIS = {
    "infantil": 'USUARIO=criancas\nNOME_ESCOLA="Educação Infantil"\nNOME_CASA="Crianças pequenas"\n'
    "SESSAO=tabula-infantil\nLABORATORIO=sim\nFILTRO=sim\nTEMPO=sim\n",
    "fundamental": 'USUARIO=alunos-fundamental\nNOME_ESCOLA="Alunos do Fundamental"\nNOME_CASA="Crianças"\n'
    "SESSAO=tabula-fundamental\nLABORATORIO=sim\nFILTRO=sim\nTEMPO=sim\n",
    "medio": 'USUARIO=alunos-medio\nNOME_ESCOLA="Alunos do Médio"\nNOME_CASA="Adolescentes"\n'
    "SESSAO=xfce\nLABORATORIO=sim\nFILTRO=sim\n",
}
CRIADAS = ("criancas", "alunos-fundamental")


def escrever(raiz: Path, caminho: str, texto: str = "") -> Path:
    arquivo = raiz / caminho
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    arquivo.write_text(texto, encoding="utf-8")
    return arquivo


@pytest.fixture(scope="module")
def app() -> Gtk.Application:
    aplicacao = Gtk.Application(
        application_id="io.github.lucas_arantes.tabula.CentralTeste", flags=Gio.ApplicationFlags.NON_UNIQUE
    )
    aplicacao.register(None)
    return aplicacao


@pytest.fixture
def registro(monkeypatch: pytest.MonkeyPatch) -> dict:
    """Records what the window would run, and answers every confirmation with yes."""
    feito: dict = {"chamadas": [], "confirmacoes": []}

    def executar(self, argumentos, sucesso, depois=None):
        feito["chamadas"].append(list(argumentos))

    def confirmar(self, pergunta, detalhe, botao):
        feito["confirmacoes"].append((pergunta, detalhe, botao))
        return True

    def executar_com_progresso(self, argumentos, sucesso, nomes=None):
        feito["chamadas"].append(list(argumentos))

    monkeypatch.setattr(CentralWindow, "_executar", executar)
    monkeypatch.setattr(CentralWindow, "_executar_com_progresso", executar_com_progresso)
    monkeypatch.setattr(CentralWindow, "_confirmar", confirmar)
    return feito


def montar(raiz: Path, modo: str, *, listas: bool = True, tempo: bool = True) -> Path:
    """Case 2/3: both profiles created, a home-mode opt-out for alunos-fundamental, 60 minutes for criancas."""
    for nome, texto in PERFIS.items():
        escrever(raiz, f"{estado.PERFIS}/{nome}.conf", texto)
    escrever(raiz, estado.MODO, modo + "\n")
    escrever(raiz, estado.CONTAS, "infantil\nfundamental\n")
    if listas:
        escrever(raiz, estado.FILTRO_LISTAS, "#!/bin/sh\n")
    if tempo:
        escrever(raiz, estado.TEMPO_APLICAR, "#!/bin/sh\n")
    escrever(raiz, f"{estado.FILTRO_SEM_FILTRO}/alunos-fundamental")
    escrever(raiz, f"{estado.TEMPO}/criancas", "60\n")
    escrever(raiz, estado.FILTRO_BLOQUEADOS, "# Sites bloqueados.\nxn--aa-4iaz.com.br\nexemplo.com\n")
    return raiz


GB = 1024**3
MB = 1024**2


def janela(
    app: Gtk.Application, raiz: Path, usuarios=CRIADAS, *, memoria: int | None = 8 * GB, livre: int | None = 100 * GB
) -> CentralWindow:
    """The window on a fake system; a roomy computer unless the memory or free disk is given."""
    return CentralWindow(
        app,
        raiz,
        usuario_existe=lambda nome: nome in usuarios,
        memoria=lambda: memoria,
        espaco_livre=lambda: livre,
    )


def widgets(raiz: Gtk.Widget) -> list[Gtk.Widget]:
    """Every widget under this one, depth first, in the order they were packed."""
    encontrados = [raiz]
    filhos = raiz.get_children() if isinstance(raiz, Gtk.Container) else []
    if not filhos and isinstance(raiz, Gtk.Bin) and raiz.get_child() is not None:
        filhos = [raiz.get_child()]
    for filho in filhos:
        encontrados += widgets(filho)
    return encontrados


def nome_acessivel(widget: Gtk.Widget) -> str:
    return widget.get_accessible().get_name() or ""


class Pagina:
    """What a page shows: label texts, buttons, switches and spin buttons."""

    def __init__(self, janela: CentralWindow, nome: str):
        self.todos = widgets(janela._paginas[nome])

    @property
    def textos(self) -> list[str]:
        return [w.get_text() for w in self.todos if type(w) is Gtk.Label]

    def tem_texto(self, trecho: str) -> bool:
        return any(trecho in texto for texto in self.textos)

    def botoes(self, nome: str) -> list[Gtk.Button]:
        return [w for w in self.todos if isinstance(w, Gtk.Button) and nome in (w.get_label(), nome_acessivel(w))]

    def botao(self, nome: str) -> Gtk.Button:
        achados = self.botoes(nome)
        assert len(achados) == 1, (nome, [b.get_label() for b in self.todos if isinstance(b, Gtk.Button)])
        return achados[0]

    def chaves(self) -> dict[str, Gtk.Switch]:
        return {nome_acessivel(w): w for w in self.todos if isinstance(w, Gtk.Switch)}

    def giros(self) -> dict[str, Gtk.SpinButton]:
        return {nome_acessivel(w): w for w in self.todos if isinstance(w, Gtk.SpinButton)}

    def entrada(self, nome: str) -> Gtk.Entry:
        achadas = [w for w in self.todos if type(w) is Gtk.Entry and nome_acessivel(w) == nome]
        assert len(achadas) == 1
        return achadas[0]


def capturar(janela: CentralWindow, pasta: str) -> None:
    """With TABULA_CENTRAL_CAPTURAS set, saves a PNG of every page (for looking, not asserted)."""
    destino = Path(pasta)
    destino.mkdir(parents=True, exist_ok=True)
    janela.show_all()
    janela._pilha.set_transition_type(Gtk.StackTransitionType.NONE)
    for nome in janela.paginas_mostradas():
        janela.mostrar_pagina(nome)
        # A few rounds, so the new page is laid out and drawn before the copy.
        for _rodada in range(5):
            janela.queue_draw()
            while Gtk.events_pending():
                Gtk.main_iteration()
            Gdk.Display.get_default().sync()
            time.sleep(0.02)
        alocacao = janela.get_allocation()
        imagem = Gdk.pixbuf_get_from_window(janela.get_window(), 0, 0, alocacao.width, alocacao.height)
        if imagem is not None:
            imagem.savev(str(destino / f"{nome}.png"), "png", [], [])


@pytest.fixture(autouse=True)
def _limpar_eventos():
    yield
    while Gtk.events_pending():
        Gtk.main_iteration()


def test_unconfigured_computer_builds_every_page(app, registro, tmp_path: Path) -> None:
    j = janela(app, tmp_path, ())
    j.recarregar()
    for nome in ("contas", "laboratorio", "filtro", "tempo", "acessibilidade", "atualizacoes", "veyon", "relatorio"):
        assert nome in j._paginas
        assert Pagina(j, nome).textos
    assert Pagina(j, "tempo").tem_texto("Screen time is not installed on this computer.")
    assert Pagina(j, "acessibilidade").textos[1:] == ["Accessibility settings are not installed on this computer."]
    if os.environ.get("TABULA_CENTRAL_CAPTURAS"):
        capturar(j, os.path.join(os.environ["TABULA_CENTRAL_CAPTURAS"], "vazio"))
    j.destroy()
    assert registro["chamadas"] == []


def test_school_mode_shows_home_choices_read_only(app, registro, tmp_path: Path) -> None:
    j = janela(app, montar(tmp_path, "escola"))
    filtro = Pagina(j, "filtro")
    assert filtro.chaves() == {"Website filter": filtro.chaves()["Website filter"]}, "no per-account switch"
    assert filtro.tem_texto("In school mode every shared account is filtered.")
    assert "Filtered accounts: Educação Infantil, Alunos do Fundamental" in filtro.textos
    assert "Kept for home mode" in filtro.textos
    assert "Crianças (Alunos do Fundamental): no website filter in home mode." in filtro.textos
    assert filtro.tem_texto("Blocked websites")

    tempo = Pagina(j, "tempo")
    assert "Screen time works only in home mode." in tempo.textos
    assert "Kept for home mode" in tempo.textos
    assert "Crianças pequenas (Educação Infantil): 60 minutes a day in home mode." in tempo.textos
    assert tempo.giros() == {}
    for pagina in (filtro, tempo):
        assert pagina.botoes("Remove limit") == []
        assert pagina.botoes("Save limit") == []
        assert not [b for b in pagina.todos if isinstance(b, Gtk.Button) and "Keep the filter" in (b.get_label() or "")]
    if os.environ.get("TABULA_CENTRAL_CAPTURAS"):
        capturar(j, os.path.join(os.environ["TABULA_CENTRAL_CAPTURAS"], "escola"))
    j.destroy()


def test_home_mode_choices_go_to_the_helper(app, registro, tmp_path: Path) -> None:
    j = janela(app, montar(tmp_path, "casa"))
    filtro = Pagina(j, "filtro")
    chaves = filtro.chaves()
    assert chaves["Filter for Crianças pequenas"].get_active()
    assert not chaves["Filter for Crianças"].get_active()
    assert not filtro.tem_texto("In school mode every shared account is filtered.")

    chaves["Filter for Crianças pequenas"].set_active(False)
    assert registro["chamadas"][-1] == ["filtro-conta", "criancas", "desligar"]
    assert registro["confirmacoes"][-1][0] == "Turn the filter off for Crianças pequenas?"
    chaves["Filter for Crianças"].set_active(True)
    assert registro["chamadas"][-1] == ["filtro-conta", "alunos-fundamental", "ligar"]

    filtro = Pagina(j, "filtro")
    filtro.entrada("Blocked websites").set_text(" https://www.exemplo.com.br/x ")
    filtro.botao("Block").clicked()
    assert registro["chamadas"][-1] == ["filtro-site", "bloquear", "https://www.exemplo.com.br/x"]
    filtro.entrada("Allowed websites").set_text("   ")
    filtro.botao("Allow").clicked()
    assert registro["chamadas"][-1][:2] != ["filtro-site", "liberar"], "blank text sends nothing"
    filtro.entrada("Allowed websites").set_text("exemplo.org")
    filtro.entrada("Allowed websites").activate()
    assert registro["chamadas"][-1] == ["filtro-site", "liberar", "exemplo.org"]

    assert "açaí.com.br" in filtro.textos
    assert "xn--aa-4iaz.com.br" not in filtro.textos
    filtro.botao("Remove açaí.com.br").clicked()
    assert registro["chamadas"][-1] == ["filtro-site", "remover", "xn--aa-4iaz.com.br"]
    assert "No websites yet." in filtro.textos  # the allowed list is empty

    tempo = Pagina(j, "tempo")
    giros = tempo.giros()
    assert set(giros) == {"Daily limit for Crianças pequenas", "Daily limit for Crianças"}
    assert giros["Daily limit for Crianças pequenas"].get_value_as_int() == 60
    assert giros["Daily limit for Crianças"].get_value_as_int() == 60
    assert "60 minutes a day" in tempo.textos and "No limit" in tempo.textos
    giros["Daily limit for Crianças pequenas"].set_value(90)
    tempo.botao("Save limit for Crianças pequenas").clicked()
    assert registro["chamadas"][-1] == ["tempo", "definir", "criancas", "90"]
    tempo.botao("Remove limit for Crianças pequenas").clicked()
    assert registro["chamadas"][-1] == ["tempo", "remover", "criancas"]
    assert tempo.botoes("Remove limit for Crianças") == [], "no limit, nothing to remove"
    if os.environ.get("TABULA_CENTRAL_CAPTURAS"):
        capturar(j, os.path.join(os.environ["TABULA_CENTRAL_CAPTURAS"], "casa"))
    j.destroy()


def test_home_mode_without_children_accounts(app, registro, tmp_path: Path) -> None:
    j = janela(app, montar(tmp_path, "casa"), ())
    assert Pagina(j, "tempo").tem_texto("There are no children's accounts on this computer.")
    j.destroy()


def test_older_filter_and_no_screen_time(app, registro, tmp_path: Path) -> None:
    j = janela(app, montar(tmp_path, "casa", listas=False, tempo=False))
    filtro = Pagina(j, "filtro")
    assert not filtro.tem_texto("Blocked websites")
    assert "Filtered accounts: Crianças pequenas, Crianças" in filtro.textos
    assert list(filtro.chaves()) == ["Website filter"]
    assert Pagina(j, "tempo").textos[1:] == ["Screen time is not installed on this computer."]
    j.destroy()


def test_global_switch_off_in_school_mode(app, registro, tmp_path: Path) -> None:
    raiz = montar(tmp_path, "escola")
    escrever(raiz, estado.FILTRO_DESLIGADO, "Desligado.\n")
    j = janela(app, raiz)
    filtro = Pagina(j, "filtro")
    assert not filtro.tem_texto("In school mode every shared account is filtered.")
    assert "The filter is off, so the choices below only count when it is turned on again." in filtro.textos
    assert not filtro.chaves()["Website filter"].get_active()
    j.destroy()


def test_mode_dialog_names_what_comes_back(app, registro, tmp_path: Path) -> None:
    j = janela(app, montar(tmp_path, "escola"))
    casa = [w for w in Pagina(j, "contas").todos if isinstance(w, Gtk.RadioButton) and w.get_label() == "Home"]
    casa[0].set_active(True)
    pergunta, detalhe, _botao = registro["confirmacoes"][-1]
    assert pergunta == "Change this computer to home mode?"
    assert "go back to having no website filter" in detalhe
    assert "as you chose before: Crianças." in detalhe
    assert "Screen-time limits saved before apply again: Crianças pequenas: 60 minutes a day." in detalhe
    assert registro["chamadas"][-1] == ["modo", "casa"]
    j.destroy()


def test_mode_dialog_names_what_is_kept(app, registro, tmp_path: Path) -> None:
    raiz = montar(tmp_path, "casa")
    j = janela(app, raiz)
    escola = [w for w in Pagina(j, "contas").todos if isinstance(w, Gtk.RadioButton) and w.get_label() == "School"]
    escola[0].set_active(True)
    _pergunta, detalhe, _botao = registro["confirmacoes"][-1]
    assert "Every shared account gets the website filter. Choices made in home mode are kept." in detalhe
    assert "Screen time turns off. The saved limits are kept for home mode." in detalhe
    assert registro["chamadas"][-1] == ["modo", "escola"]
    j.destroy()


def test_mode_dialog_with_the_whole_filter_off(app, registro, tmp_path: Path) -> None:
    """Like tabula-configurar: with the filter switched off, no account is said to be filtered."""
    raiz = montar(tmp_path, "casa")
    escrever(raiz, estado.FILTRO_DESLIGADO, "Desligado.\n")
    j = janela(app, raiz)
    escola = [w for w in Pagina(j, "contas").todos if isinstance(w, Gtk.RadioButton) and w.get_label() == "School"]
    escola[0].set_active(True)
    _pergunta, detalhe, _botao = registro["confirmacoes"][-1]
    assert "Every shared account gets the website filter" not in detalhe
    assert (
        "Choices about the website filter made in home mode are kept. The website filter is turned off on this "
        "computer." in detalhe
    )
    j.destroy()


@pytest.mark.parametrize("modo", ["escola", "casa"])
def test_mode_dialog_skips_tools_not_installed(app, registro, tmp_path: Path, modo: str) -> None:
    """Choices left behind by a removed tool are not named, as in tabula-configurar."""
    j = janela(app, montar(tmp_path, modo, listas=False, tempo=False))
    outro = "Home" if modo == "escola" else "School"
    botao = [w for w in Pagina(j, "contas").todos if isinstance(w, Gtk.RadioButton) and w.get_label() == outro]
    botao[0].set_active(True)
    _pergunta, detalhe, _botao = registro["confirmacoes"][-1]
    assert detalhe == "The shared accounts get the names of that mode, and lab resets are turned on or off with it."
    j.destroy()


def test_filter_texts_name_the_safe_search_sites_the_same_way(app, registro, tmp_path: Path) -> None:
    j = janela(app, montar(tmp_path, "casa"))
    filtro = Pagina(j, "filtro")
    introducao = [t for t in filtro.textos if t.startswith("The filter blocks adult websites")]
    liberados = [t for t in filtro.textos if t.startswith("These websites open in the filtered accounts")]
    assert len(introducao) == len(liberados) == 1
    for texto in introducao + liberados:
        assert "earch sites such as Google, Bing and Yandex" in texto
        assert "YouTube and " in texto and "other sites that have" in texto
        assert "DuckDuckGo" not in texto
    j.destroy()


def esperar(janela: CentralWindow) -> None:
    """Runs the main loop until the helper run started by the window is over."""
    limite = time.monotonic() + 10
    while janela._ocupado and time.monotonic() < limite:
        Gtk.main_iteration_do(False)
        time.sleep(0.01)
    while Gtk.events_pending():
        Gtk.main_iteration()
    assert not janela._ocupado


def test_refused_address_stays_in_the_field(app, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Exit 3 ("Nada mudou") keeps what was typed so it can be fixed; success clears it."""
    pasta = tmp_path / "bin"
    pasta.mkdir()
    codigo = tmp_path / "codigo"
    pkexec = pasta / "pkexec"
    pkexec.write_text(f'#!/bin/sh\necho "the reason"\nexit "$(cat {codigo})"\n', encoding="utf-8")
    pkexec.chmod(0o755)
    monkeypatch.setenv("PATH", f"{pasta}:{os.environ.get('PATH', '/usr/bin:/bin')}")
    j = janela(app, montar(tmp_path / "raiz", "casa"))

    codigo.write_text("3\n")
    Pagina(j, "filtro").entrada("Blocked websites").set_text("rascunho do bloqueio")
    filtro = Pagina(j, "filtro")
    filtro.entrada("Allowed websites").set_text("https://www.youtube.com/watch?v=x")
    filtro.botao("Allow").clicked()
    esperar(j)
    assert j._aviso_texto.get_text() == "Nothing changed: the reason"
    filtro = Pagina(j, "filtro")
    assert filtro.entrada("Allowed websites").get_text() == "https://www.youtube.com/watch?v=x"
    assert filtro.entrada("Blocked websites").get_text() == "rascunho do bloqueio", "other lists keep theirs too"

    codigo.write_text("0\n")
    filtro.entrada("Allowed websites").set_text("exemplo.org")
    filtro.entrada("Allowed websites").activate()
    esperar(j)
    assert j._aviso_texto.get_text() == "The list of allowed websites was updated."
    filtro = Pagina(j, "filtro")
    assert filtro.entrada("Allowed websites").get_text() == ""
    assert filtro.entrada("Blocked websites").get_text() == "rascunho do bloqueio"
    j.destroy()


def test_screen_time_controls_line_up(app, registro, tmp_path: Path) -> None:
    """Each spin button has its unit, and the controls stay in line whether or not a row has a limit."""
    j = janela(app, montar(tmp_path, "casa"))
    j._pilha.set_transition_type(Gtk.StackTransitionType.NONE)
    j.show_all()
    j.mostrar_pagina("tempo")
    for _rodada in range(5):
        while Gtk.events_pending():
            Gtk.main_iteration()
        time.sleep(0.02)
    tempo = Pagina(j, "tempo")
    assert tempo.textos.count("minutes") == 2
    giros = tempo.giros()
    salvar = [tempo.botao(f"Save limit for {conta}") for conta in ("Crianças pequenas", "Crianças")]
    lista = giros["Daily limit for Crianças"].get_ancestor(Gtk.ListBox)

    def x(widget: Gtk.Widget) -> int:
        return widget.translate_coordinates(lista, 0, 0)[0]

    assert x(giros["Daily limit for Crianças pequenas"]) == x(giros["Daily limit for Crianças"])
    assert x(salvar[0]) == x(salvar[1])
    j.destroy()


def desenhar(j: CentralWindow) -> None:
    for _rodada in range(5):
        while Gtk.events_pending():
            Gtk.main_iteration()
        time.sleep(0.02)


def test_screen_time_controls_stay_put_when_the_last_limit_goes(app, registro, tmp_path: Path) -> None:
    """The remove column keeps its width with no limit at all, so Save never slides under the pointer."""
    raiz = montar(tmp_path, "casa")
    j = janela(app, raiz)
    j._pilha.set_transition_type(Gtk.StackTransitionType.NONE)
    j.show_all()
    j.mostrar_pagina("tempo")
    desenhar(j)

    def posicoes() -> list[int]:
        tempo = Pagina(j, "tempo")
        salvar = [tempo.botao(f"Save limit for {conta}") for conta in ("Crianças pequenas", "Crianças")]
        lista = salvar[0].get_ancestor(Gtk.ListBox)
        return [b.translate_coordinates(lista, 0, 0)[0] for b in salvar]

    com_limite = posicoes()
    (raiz / estado.TEMPO / "criancas").unlink()
    j.recarregar()
    desenhar(j)
    tempo = Pagina(j, "tempo")
    assert tempo.botoes("Remove limit for Crianças pequenas") == []
    assert not any(b.get_mapped() for b in tempo.botoes("Remove limit")), "the placeholder is never shown"
    assert posicoes() == com_limite
    j.destroy()


def test_sidebar_keeps_its_width_on_every_page(app, registro, tmp_path: Path) -> None:
    j = janela(app, montar(tmp_path, "casa"))
    j._pilha.set_transition_type(Gtk.StackTransitionType.NONE)
    j.show_all()
    larguras = set()
    for nome in j.paginas_mostradas():
        j.mostrar_pagina(nome)
        desenhar(j)
        larguras.add(j._pilha.translate_coordinates(j, 0, 0)[0])
    assert len(larguras) == 1
    assert larguras.pop() >= LARGURA_LATERAL
    j.destroy()


def test_report_page_names_who_helps_in_each_mode(app, registro, tmp_path: Path) -> None:
    j = janela(app, montar(tmp_path, "casa"))
    relatorio = Pagina(j, "relatorio")
    assert "Then give the file to whoever helps you with this computer, saying what happened." in relatorio.textos
    assert relatorio.tem_texto("whether it was shut down normally and how many kernel errors were logged")
    assert not relatorio.tem_texto("recent errors")
    assert not relatorio.tem_texto("school")
    j.destroy()
    j = janela(app, montar(tmp_path, "escola"))
    assert "Then give the file to whoever looks after the school's computers." in Pagina(j, "relatorio").textos
    j.destroy()
    escrever(tmp_path, estado.CONTATO, "# endereço\najuda@exemplo.org\n")
    j = janela(app, tmp_path)
    textos = Pagina(j, "relatorio").textos
    assert "Then give the file to whoever looks after the school's computers." in textos, "local help comes first"
    assert "To tell the Tabula project about a problem, send the file to ajuda@exemplo.org." in textos
    j.destroy()


def test_screen_time_page_follows_the_account_list(app, registro, tmp_path: Path) -> None:
    """An account missing from /etc/tabula/contas cannot get a limit (tabula-tempo-aplicar refuses it)."""
    raiz = montar(tmp_path, "casa")
    escrever(raiz, estado.CONTAS, "infantil\r\n")
    j = janela(app, raiz)
    tempo = Pagina(j, "tempo")
    assert set(tempo.giros()) == {"Daily limit for Crianças pequenas"}
    j.destroy()


TODAS = [
    "contas",
    "laboratorio",
    "filtro",
    "tempo",
    "acessibilidade",
    "conteudos",
    "atualizacoes",
    "veyon",
    "relatorio",
]
SEM_VEYON = [nome for nome in TODAS if nome != "veyon"]


def linhas_laterais(j: CentralWindow) -> list[str]:
    """The titles the sidebar shows, in order."""
    return [
        w.get_text()
        for w in widgets(j)
        if type(w) is Gtk.Label and isinstance(w.get_parent(), Gtk.ListBoxRow) and w.get_mapped()
    ]


TITULOS = {
    "contas": "Accounts and mode",
    "laboratorio": "Lab",
    "filtro": "Website filter",
    "tempo": "Screen time",
    "acessibilidade": "Accessibility",
    "conteudos": "Extras",
    "atualizacoes": "Updates",
    "veyon": "Classroom (Veyon)",
    "relatorio": "Report a problem",
}


@pytest.mark.parametrize(
    ("modo", "esperadas"), [("escola", TODAS), ("casa", SEM_VEYON), ("lixo", TODAS), (None, TODAS)]
)
def test_veyon_page_only_in_school_mode(app, registro, tmp_path: Path, modo, esperadas) -> None:
    """Veyon stays off on a home computer: no Classroom page or sidebar entry there, whatever a
    marker left behind says. A damaged or missing mode file is not home mode."""
    raiz = montar(tmp_path, "escola")
    escrever(raiz, f"{estado.VEYON}/aluno")
    if modo is None:
        (raiz / estado.MODO).unlink()
    else:
        escrever(raiz, estado.MODO, modo + "\n")
    j = janela(app, raiz)
    j.show_all()
    desenhar(j)
    assert j.paginas_mostradas() == esperadas
    assert linhas_laterais(j) == [TITULOS[nome] for nome in esperadas]
    j.destroy()


def test_veyon_page_follows_a_mode_change(app, registro, tmp_path: Path) -> None:
    """The mode can change with the window open: the page goes and comes back in its place."""
    raiz = montar(tmp_path, "escola")
    j = janela(app, raiz)
    j._pilha.set_transition_type(Gtk.StackTransitionType.NONE)
    j.show_all()
    j.mostrar_pagina("veyon")
    desenhar(j)
    assert j._pilha.get_visible_child_name() == "veyon"

    escrever(raiz, estado.MODO, "casa\n")
    j.recarregar()
    desenhar(j)
    assert j.paginas_mostradas() == SEM_VEYON
    assert linhas_laterais(j) == [TITULOS[nome] for nome in SEM_VEYON]
    assert j._pilha.get_visible_child_name() in SEM_VEYON
    # Asking for the page (tabula-central --pagina veyon) does nothing at home.
    j.mostrar_pagina("veyon")
    assert j._pilha.get_visible_child_name() != "veyon"

    escrever(raiz, estado.MODO, "escola\n")
    j.recarregar()
    desenhar(j)
    assert j.paginas_mostradas() == TODAS
    assert linhas_laterais(j) == [TITULOS[nome] for nome in TODAS]
    j.mostrar_pagina("veyon")
    desenhar(j)
    assert j._pilha.get_visible_child_name() == "veyon"
    veyon = Pagina(j, "veyon")
    assert veyon.tem_texto("Veyon is off on this computer.")
    assert j._paginas["veyon"].get_mapped()
    j.destroy()


def test_veyon_page_after_switching_through_the_dialog(app, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The mode switch on the first page: the helper changes the mode, then the window rebuilds."""
    raiz = montar(tmp_path, "escola", listas=False, tempo=False)

    def executar(self, argumentos, sucesso, depois=None):
        escrever(raiz, estado.MODO, argumentos[1] + "\n")
        self.recarregar()

    monkeypatch.setattr(CentralWindow, "_executar", executar)
    monkeypatch.setattr(CentralWindow, "_confirmar", lambda *_a: True)
    j = janela(app, raiz)
    j.show_all()

    def escolher(rotulo: str) -> None:
        (botao,) = [w for w in Pagina(j, "contas").todos if isinstance(w, Gtk.RadioButton) and w.get_label() == rotulo]
        botao.set_active(True)
        desenhar(j)

    escolher("Home")
    assert j.paginas_mostradas() == SEM_VEYON
    escolher("School")
    assert j.paginas_mostradas() == TODAS
    assert linhas_laterais(j) == [TITULOS[nome] for nome in TODAS]
    j.destroy()


@pytest.mark.parametrize(
    ("papel", "texto"),
    [
        ("aluno", "This is a student computer: the teacher's computer can see and help it."),
        ("professor", "This is the teacher's computer. Open Veyon Master to see the students' screens."),
        (None, "Veyon is off on this computer."),
    ],
)
def test_veyon_page_in_school_mode(app, registro, tmp_path: Path, papel, texto) -> None:
    raiz = montar(tmp_path, "escola")
    if papel:
        escrever(raiz, f"{estado.VEYON}/{papel}")
    j = janela(app, raiz)
    veyon = Pagina(j, "veyon")
    assert texto in veyon.textos
    j.destroy()


VEYON_ALUNO_CASA = (
    "Veyon turns off, and the teacher's computer can no longer see this screen. To turn it back on in school "
    "mode, you have to import the teacher's key again."
)
VEYON_PROFESSOR_CASA = "Veyon turns off on this computer. The teacher's key is kept for school mode."


@pytest.mark.parametrize(
    ("papel", "esperado"), [("aluno", VEYON_ALUNO_CASA), ("professor", VEYON_PROFESSOR_CASA), (None, None)]
)
def test_mode_dialog_to_home_names_veyon(app, registro, tmp_path: Path, papel, esperado) -> None:
    raiz = montar(tmp_path, "escola", listas=False, tempo=False)
    if papel:
        escrever(raiz, f"{estado.VEYON}/{papel}")
    j = janela(app, raiz)
    casa = [w for w in Pagina(j, "contas").todos if isinstance(w, Gtk.RadioButton) and w.get_label() == "Home"]
    casa[0].set_active(True)
    _pergunta, detalhe, _botao = registro["confirmacoes"][-1]
    base = "The shared accounts get the names of that mode, and lab resets are turned on or off with it."
    assert detalhe == (f"{base} {esperado}" if esperado else base)
    assert registro["chamadas"][-1] == ["modo", "casa"]
    j.destroy()


VEYON_ESCOLA = "Veyon stays off until someone imports the teacher's key again."
VEYON_ESCOLA_PROFESSOR = (
    "Veyon stays off. This computer still has the teacher's key: to turn Veyon on, run sudo tabula-veyon professor."
)


@pytest.mark.parametrize(
    ("papel", "instalado", "chave", "esperado"),
    [
        (None, True, False, VEYON_ESCOLA),
        (None, True, True, VEYON_ESCOLA_PROFESSOR),
        ("aluno", True, False, None),
        ("professor", True, True, None),
        (None, False, False, None),
        (None, False, True, None),
    ],
)
def test_mode_dialog_to_school_names_veyon_off(
    app, registro, tmp_path: Path, papel, instalado, chave, esperado
) -> None:
    """Back to school mode, Veyon stays off until someone imports the teacher's key again: said
    only when Veyon is installed and this computer has no Veyon role. A teacher's computer that
    kept its key pair is told to run tabula-veyon professor instead."""
    raiz = montar(tmp_path, "casa", listas=False, tempo=False)
    if papel:
        escrever(raiz, f"{estado.VEYON}/{papel}")
    if instalado:
        escrever(raiz, estado.VEYON_FERRAMENTA, "#!/bin/sh\n")
    if chave:
        escrever(raiz, estado.VEYON_CHAVE_PROFESSOR, "-----BEGIN PUBLIC KEY-----\n")
    j = janela(app, raiz)
    escola = [w for w in Pagina(j, "contas").todos if isinstance(w, Gtk.RadioButton) and w.get_label() == "School"]
    escola[0].set_active(True)
    _pergunta, detalhe, _botao = registro["confirmacoes"][-1]
    base = "The shared accounts get the names of that mode, and lab resets are turned on or off with it."
    assert detalhe == (f"{base} {esperado}" if esperado else base)
    assert registro["chamadas"][-1] == ["modo", "escola"]
    j.destroy()


def test_mode_dialog_to_home_does_not_name_veyon_off_again(app, registro, tmp_path: Path) -> None:
    """The school-mode notice is not shown when going to home mode."""
    raiz = montar(tmp_path, "escola", listas=False, tempo=False)
    escrever(raiz, estado.VEYON_FERRAMENTA, "#!/bin/sh\n")
    j = janela(app, raiz)
    casa = [w for w in Pagina(j, "contas").todos if isinstance(w, Gtk.RadioButton) and w.get_label() == "Home"]
    casa[0].set_active(True)
    _pergunta, detalhe, _botao = registro["confirmacoes"][-1]
    assert VEYON_ESCOLA not in detalhe
    j.destroy()


# Accessibility page

TITULOS_RECURSOS = ("Screen reader", "On-screen keyboard", "High contrast", "Larger text", "Dyslexia font")
PROPRIA = GLib.get_user_name()


def montar_acessibilidade(raiz: Path, modo: str = "escola", *, instalada: bool = True) -> Path:
    montar(raiz, modo)
    if instalada:
        escrever(raiz, estado.ACESSIBILIDADE_APLICAR, "#!/bin/sh\n")
    return raiz


def chaves_acessibilidade(j: CentralWindow) -> dict[str, Gtk.Switch]:
    return Pagina(j, "acessibilidade").chaves()


def test_accessibility_page_without_the_package(app, registro, tmp_path: Path) -> None:
    j = janela(app, montar_acessibilidade(tmp_path, instalada=False))
    pagina = Pagina(j, "acessibilidade")
    assert pagina.textos == ["Accessibility", "Accessibility settings are not installed on this computer."]
    assert pagina.chaves() == {}
    j.destroy()
    escrever(tmp_path, estado.VLIBRAS, "PK")
    j = janela(app, tmp_path)
    pagina = Pagina(j, "acessibilidade")
    assert pagina.textos[1] == "Accessibility settings are not installed on this computer."
    assert pagina.textos[2].startswith("Libras: Firefox has the VLibras button in every account.")
    assert len(pagina.textos) == 3
    j.destroy()


def test_accessibility_switches_go_to_the_helper(app, registro, tmp_path: Path) -> None:
    raiz = montar_acessibilidade(tmp_path)
    escrever(raiz, f"{estado.ACESSIBILIDADE}/criancas", "LEITOR=sim\nDISLEXIA=sim\n")
    j = janela(app, raiz)
    pagina = Pagina(j, "acessibilidade")
    secoes = [f"This account ({PROPRIA})", "Educação Infantil", "Alunos do Fundamental"]
    assert [t for t in pagina.textos if t in secoes] == secoes
    chaves = pagina.chaves()
    contas = (PROPRIA, "Educação Infantil", "Alunos do Fundamental")
    assert list(chaves) == [f"{titulo} for {conta}" for conta in contas for titulo in TITULOS_RECURSOS]
    assert [nome for nome, chave in chaves.items() if chave.get_active()] == [
        "Screen reader for Educação Infantil",
        "Dyslexia font for Educação Infantil",
    ]

    chaves["Larger text for Alunos do Fundamental"].set_active(True)
    assert registro["chamadas"][-1] == ["acessibilidade", "alunos-fundamental", "texto-grande", "ligar"]
    chaves["Screen reader for Educação Infantil"].set_active(False)
    assert registro["chamadas"][-1] == ["acessibilidade", "criancas", "leitor", "desligar"]
    chaves[f"On-screen keyboard for {PROPRIA}"].set_active(True)
    assert registro["chamadas"][-1] == ["acessibilidade", PROPRIA, "teclado", "ligar"]
    assert registro["confirmacoes"] == [], "no confirmation: the change only counts from the next login"
    assert len(registro["chamadas"]) == 3
    j.destroy()


def test_accessibility_switch_saves_with_the_account_name(app, tmp_path: Path, monkeypatch) -> None:
    feito = []
    monkeypatch.setattr(CentralWindow, "_executar", lambda self, args, sucesso, depois=None: feito.append(sucesso))
    j = janela(app, montar_acessibilidade(tmp_path, "casa"))
    chaves_acessibilidade(j)["High contrast for Crianças pequenas"].set_active(True)
    assert feito == ["Saved. It takes effect the next time someone opens Crianças pequenas."]
    j.destroy()


def test_accessibility_cancelled_password_puts_the_switch_back(app, tmp_path: Path, monkeypatch) -> None:
    pasta = tmp_path / "bin"
    pasta.mkdir()
    pkexec = pasta / "pkexec"
    pkexec.write_text("#!/bin/sh\nexit 126\n", encoding="utf-8")
    pkexec.chmod(0o755)
    monkeypatch.setenv("PATH", f"{pasta}:{os.environ.get('PATH', '/usr/bin:/bin')}")
    j = janela(app, montar_acessibilidade(tmp_path / "raiz"))
    chaves_acessibilidade(j)["Screen reader for Educação Infantil"].set_active(True)
    esperar(j)
    assert j._aviso_texto.get_text() == "Nothing changed: the administrator password was not typed."
    assert not chaves_acessibilidade(j)["Screen reader for Educação Infantil"].get_active()
    j.destroy()


@pytest.mark.parametrize("modo", ["escola", "casa", None])
def test_accessibility_school_text_only_in_school_mode(app, registro, tmp_path: Path, modo) -> None:
    raiz = montar_acessibilidade(tmp_path, "escola")
    if modo is None:
        (raiz / estado.MODO).unlink()
    else:
        escrever(raiz, estado.MODO, modo + "\n")
    j = janela(app, raiz)
    pagina = Pagina(j, "acessibilidade")
    escola = "In school mode, students' own changes disappear at every login. These choices do not."
    assert (escola in pagina.textos) is (modo != "casa")
    assert pagina.textos[1].startswith("Choose what each account turns on by itself at login.")
    nomes = ("Crianças pequenas", "Crianças") if modo == "casa" else ("Educação Infantil", "Alunos do Fundamental")
    assert all(nome in pagina.textos for nome in nomes)
    j.destroy()


def test_accessibility_without_shared_accounts(app, registro, tmp_path: Path) -> None:
    raiz = montar_acessibilidade(tmp_path)
    j = janela(app, raiz, ())
    pagina = Pagina(j, "acessibilidade")
    assert "There are no shared accounts on this computer. Create one in Accounts and mode." in pagina.textos
    assert len(pagina.chaves()) == 5, "this account still has its switches"
    j.destroy()
    # alunos-medio is created but its profile is not listed; criancas is listed but not created.
    escrever(raiz, estado.CONTAS, "infantil\n")
    j = janela(app, raiz, ("alunos-medio",))
    pagina = Pagina(j, "acessibilidade")
    assert list(pagina.chaves()) == [f"{titulo} for {PROPRIA}" for titulo in TITULOS_RECURSOS]
    assert not pagina.tem_texto("Educação Infantil")
    j.destroy()


@pytest.mark.parametrize(
    ("conteudo", "aviso"),
    [
        ("LEITOR=nao\nTECLADO=nao\n", None),
        ("LEITOR=sim\r\nTECLADO=nao\n", None),
        (
            "LEITOR=sim\nTECLADO=nao\n",
            "At the login screen, the screen reader stays on for every account on this computer.",
        ),
        (
            "LEITOR=nao\nTECLADO=sim\n",
            "At the login screen, the on-screen keyboard stays on for every account on this computer.",
        ),
        (
            "LEITOR=sim\nTECLADO=sim\n",
            "At the login screen, the screen reader and the on-screen keyboard stay on for every account on this "
            "computer.",
        ),
    ],
)
def test_accessibility_login_screen_row(app, registro, tmp_path: Path, conteudo: str, aviso: str | None) -> None:
    raiz = montar_acessibilidade(tmp_path)
    escrever(raiz, estado.TELA_DE_ENTRADA, conteudo)
    j = janela(app, raiz)
    pagina = Pagina(j, "acessibilidade")
    botoes = pagina.botoes("Turn off at the login screen")
    if aviso is None:
        assert botoes == []
        assert not pagina.tem_texto("At the login screen")
    else:
        assert aviso in pagina.textos
        assert len(botoes) == 1
        botoes[0].clicked()
        assert registro["chamadas"] == [["acessibilidade-tela-de-entrada", "desligar"]]
    j.destroy()


def test_accessibility_vlibras_note_only_with_the_addon(app, registro, tmp_path: Path) -> None:
    raiz = montar_acessibilidade(tmp_path)
    j = janela(app, raiz)
    assert not Pagina(j, "acessibilidade").tem_texto("VLibras")
    j.destroy()
    escrever(raiz, estado.VLIBRAS, "PK")
    j = janela(app, raiz)
    textos = Pagina(j, "acessibilidade").textos
    assert textos[-1].startswith("Libras: Firefox has the VLibras button in every account.")
    j.destroy()


def test_accessibility_controls_have_names(app, registro, tmp_path: Path) -> None:
    raiz = montar_acessibilidade(tmp_path)
    escrever(raiz, estado.TELA_DE_ENTRADA, "LEITOR=sim\nTECLADO=sim\n")
    escrever(raiz, estado.VLIBRAS, "PK")
    j = janela(app, raiz)
    controles = [w for w in Pagina(j, "acessibilidade").todos if isinstance(w, (Gtk.Button, Gtk.Switch))]
    assert len(controles) == 16
    assert all(nome_acessivel(w).strip() for w in controles)
    if os.environ.get("TABULA_CENTRAL_CAPTURAS"):
        capturar(j, os.path.join(os.environ["TABULA_CENTRAL_CAPTURAS"], "acessibilidade"))
    j.destroy()


def test_accessibility_title_fits_the_sidebar(app, registro, tmp_path: Path) -> None:
    """The pt_BR title, in the heavier weight of the selected row, fits LARGURA_LATERAL."""
    j = janela(app, montar_acessibilidade(tmp_path))
    j._pilha.set_transition_type(Gtk.StackTransitionType.NONE)
    j.show_all()
    j.mostrar_pagina("acessibilidade")
    desenhar(j)
    (rotulo,) = [
        w
        for w in widgets(j)
        if type(w) is Gtk.Label and isinstance(w.get_parent(), Gtk.ListBoxRow) and w.get_text() == "Accessibility"
    ]
    linha = rotulo.get_parent()
    margem = rotulo.translate_coordinates(linha, 0, 0)[0]
    disponivel = linha.get_allocated_width() - 2 * margem
    assert linha.get_allocated_width() <= LARGURA_LATERAL + 1
    layout = rotulo.create_pango_layout("Acessibilidade")
    atributos = Pango.AttrList()
    atributos.insert(Pango.attr_weight_new(Pango.Weight.BOLD))
    layout.set_attributes(atributos)
    largura = layout.get_pixel_size()[0]
    assert largura <= disponivel, (largura, disponivel)
    j.destroy()


CATALOGO = {
    "itens": [
        {
            "id": "wikipedia",
            "tipo": "zim",
            "nome": "Wikipédia (sem internet)",
            "descricao": "Os artigos mais lidos.",
            "familia": "wikipedia_pt_top_mini",
            "pasta": "wikipedia",
            "arquivo": "wikipedia_pt_top_mini_2026-10.zim",
            "sha256": "0" * 64,
            "tamanho": 152962448,
            "licenca": "CC BY-SA 4.0",
            "perfis": ["fundamental", "medio", "adulto"],
        },
        {
            "id": "programas-criar",
            "tipo": "pacote",
            "pacote": "tabula-extras-criar",
            "nome": "Criar",
            "descricao": "Audacity, Drawing e MuseScore.",
            "tamanho": 62914560,
            "perfis": ["medio", "adulto"],
            "pesado": True,
        },
        {
            "id": "programas-escola",
            "tipo": "pacote",
            "pacote": "tabula-extras-escola",
            "nome": "Para o professor",
            "descricao": "Ajuda do LibreOffice e Xournal++.",
            "tamanho": 47185920,
            "perfis": ["adulto"],
            "modos": ["escola"],
        },
    ]
}


def montar_extras(
    raiz: Path, *, wikipedia: bool = False, criar: bool = False, professor: bool = False, modo: str = "escola"
) -> Path:
    montar(raiz, modo)
    import json

    escrever(raiz, estado.CONTEUDO_CATALOGO, json.dumps(CATALOGO))
    if wikipedia:
        escrever(raiz, f"{estado.CONTEUDO_ZIM}/wikipedia.zim", "zim")
    pacotes = [p for p, sim in (("tabula-extras-criar", criar), ("tabula-extras-escola", professor)) if sim]
    if pacotes:
        escrever(
            raiz,
            estado.DPKG_STATUS,
            "".join(f"Package: {p}\nStatus: install ok installed\nVersion: 1\n\n" for p in pacotes),
        )
    return raiz


def test_extras_page_without_the_package(app, registro, tmp_path: Path) -> None:
    j = janela(app, montar(tmp_path, "escola"))
    assert "conteudos" in j.paginas_mostradas()
    assert Pagina(j, "conteudos").tem_texto("Extras are not installed on this computer.")


def test_extras_page_lists_reading_and_programs(app, registro, tmp_path: Path) -> None:
    j = janela(app, montar_extras(tmp_path))
    pagina = Pagina(j, "conteudos")
    assert pagina.tem_texto("Wikipédia (sem internet)") and pagina.tem_texto("Criar")
    # Who sees each one, by the account names of this mode; the size in MB.
    assert pagina.tem_texto("In the menu of: Alunos do Fundamental, Alunos do Médio, the adult")
    assert pagina.tem_texto("About 146 MB")
    abas = [w for w in pagina.todos if isinstance(w, Gtk.Stack) and w.get_child_by_name("programas")]
    assert len(abas) == 1 and abas[0].get_visible_child_name() == "conteudos"
    pagina.botao("Install Wikipédia (sem internet)").clicked()
    pagina.botao("Install Criar").clicked()
    assert registro["chamadas"] == [["conteudo", "instalar", "wikipedia"], ["conteudo", "instalar", "programas-criar"]]
    assert pagina.botoes("Install Wikipédia (sem internet) from a file")
    assert not pagina.botoes("Install Criar from a file"), "programs only come from the internet"


def test_extras_installed_can_be_removed(app, registro, tmp_path: Path) -> None:
    j = janela(app, montar_extras(tmp_path, wikipedia=True, criar=True))
    pagina = Pagina(j, "conteudos")
    assert not pagina.botoes("Install Wikipédia (sem internet)")
    pagina.botao("Remove Wikipédia (sem internet)").clicked()
    pagina.botao("Remove Criar").clicked()
    assert registro["chamadas"] == [["conteudo", "remover", "wikipedia"], ["conteudo", "remover", "programas-criar"]]
    assert [c[0] for c in registro["confirmacoes"]] == ["Remove Wikipédia (sem internet)?", "Remove Criar?"]


def test_extras_tab_survives_a_rebuild(app, registro, tmp_path: Path) -> None:
    j = janela(app, montar_extras(tmp_path))
    abas = [w for w in Pagina(j, "conteudos").todos if isinstance(w, Gtk.Stack) and w.get_child_by_name("programas")]
    abas[0].set_visible_child_name("programas")
    j.recarregar()
    abas = [w for w in Pagina(j, "conteudos").todos if isinstance(w, Gtk.Stack) and w.get_child_by_name("programas")]
    assert abas[0].get_visible_child_name() == "programas"


def aba_extras(j: CentralWindow) -> Gtk.Stack:
    (abas,) = [w for w in Pagina(j, "conteudos").todos if isinstance(w, Gtk.Stack) and w.get_child_by_name("programas")]
    return abas


def alertas(j: CentralWindow) -> list[str]:
    return [
        w.get_text()
        for w in Pagina(j, "conteudos").todos
        if type(w) is Gtk.Label and w.get_style_context().has_class("alerta")
    ]


@pytest.mark.parametrize(("modo", "mostra"), [("escola", True), ("casa", False)])
def test_teacher_group_only_in_school_mode(app, registro, tmp_path: Path, modo: str, mostra: bool) -> None:
    j = janela(app, montar_extras(tmp_path, modo=modo))
    pagina = Pagina(j, "conteudos")
    assert pagina.tem_texto("Para o professor") == mostra
    assert pagina.tem_texto("Criar") and pagina.tem_texto("Wikipédia (sem internet)")
    j.destroy()


def test_teacher_group_installed_at_home_can_be_removed(app, registro, tmp_path: Path) -> None:
    j = janela(app, montar_extras(tmp_path, modo="casa", professor=True))
    Pagina(j, "conteudos").botao("Remove Para o professor").clicked()
    assert registro["chamadas"] == [["conteudo", "remover", "programas-escola"]]
    j.destroy()


def test_extras_warn_on_a_small_computer_but_still_install(app, registro, tmp_path: Path) -> None:
    j = janela(app, montar_extras(tmp_path), memoria=2 * GB, livre=1050 * MB)
    disco = (
        "Little free space on the disk (1050 MB): it may not fit, or leave no room for updates. "
        "If you can, free some space before installing."
    )
    memoria = (
        "This computer has little memory (2 GB), and these programs may make it slow. You can install them anyway."
    )
    # Criar (60 MB, heavy) gets both; the Wikipédia (146 MB) and the teacher's group (45 MB) the disk one.
    assert alertas(j) == [disco, disco, memoria, disco]
    pagina = Pagina(j, "conteudos")
    pagina.botao("Install Criar").clicked()
    pagina.botao("Install Wikipédia (sem internet)").clicked()
    assert registro["chamadas"] == [["conteudo", "instalar", "programas-criar"], ["conteudo", "instalar", "wikipedia"]]
    j.destroy()


def test_extras_no_warning_on_a_roomy_computer_or_once_installed(app, registro, tmp_path: Path) -> None:
    j = janela(app, montar_extras(tmp_path))
    assert alertas(j) == []
    j.destroy()
    j = janela(app, montar_extras(tmp_path / "pequeno", wikipedia=True, criar=True), memoria=2 * GB, livre=10 * MB)
    # Only the teacher's group, not installed, is left to warn about.
    assert len(alertas(j)) == 1 and alertas(j)[0].startswith("Little free space on the disk (10 MB)")
    j.destroy()


def test_download_all_shown_only_with_something_to_install(app, registro, tmp_path: Path) -> None:
    j = janela(app, montar_extras(tmp_path))
    baixar = Pagina(j, "conteudos").botao("Download all")
    assert nome_acessivel(baixar) == "Download all extras not installed yet"
    assert baixar.get_can_focus() and baixar.get_sensitive()
    # Above the tabs.
    todos = Pagina(j, "conteudos").todos
    assert todos.index(baixar) < todos.index(aba_extras(j))
    j.destroy()
    # Everything installed: nothing to download.
    j = janela(app, montar_extras(tmp_path / "tudo", wikipedia=True, criar=True, professor=True))
    assert not Pagina(j, "conteudos").botoes("Download all")
    j.destroy()
    # At home the teacher's group is not offered: the rest installed is everything.
    j = janela(app, montar_extras(tmp_path / "casa", wikipedia=True, criar=True, modo="casa"))
    assert not Pagina(j, "conteudos").botoes("Download all")
    j.destroy()


def test_download_all_insensitive_while_busy(app, registro, tmp_path: Path) -> None:
    j = janela(app, montar_extras(tmp_path))
    j._ocupado = True
    assert not Pagina(j, "conteudos").botao("Download all").get_sensitive()
    # A rebuild during the action keeps it so.
    j.recarregar()
    baixar = Pagina(j, "conteudos").botao("Download all")
    assert not baixar.get_sensitive()
    baixar.clicked()
    assert registro["chamadas"] == [] and registro["confirmacoes"] == []
    j._ocupado = False
    assert Pagina(j, "conteudos").botao("Download all").get_sensitive()
    j.destroy()


def test_download_all_without_room_for_everything_starts_nothing(app, registro, tmp_path: Path) -> None:
    """Each item fits alone (no warning on it), not all of them: a message, and no password asked."""
    j = janela(app, montar_extras(tmp_path), livre=1200 * MB)
    assert alertas(j) == []
    Pagina(j, "conteudos").botao("Download all").clicked()
    assert registro["chamadas"] == [] and registro["confirmacoes"] == []
    assert j._aviso_texto.get_text() == (
        "There is not enough free space on the disk to download everything at once. The extras take about 251 MB, "
        "1024 MB must stay free for updates, and the disk has 1200 MB free. Free some space on the disk, or install "
        "the items one at a time."
    )
    assert j._aviso.get_message_type() == Gtk.MessageType.WARNING
    j.destroy()


@pytest.mark.parametrize(
    ("modo", "instalados", "ids"),
    [
        ("escola", {}, ["wikipedia", "programas-criar", "programas-escola"]),
        ("casa", {}, ["wikipedia", "programas-criar"]),
        ("escola", {"wikipedia": True}, ["programas-criar", "programas-escola"]),
    ],
)
def test_download_all_asks_then_runs_once_with_every_pending_item(
    app, registro, tmp_path: Path, modo: str, instalados: dict, ids: list[str]
) -> None:
    j = janela(app, montar_extras(tmp_path, modo=modo, **instalados))
    Pagina(j, "conteudos").botao("Download all").clicked()
    assert registro["chamadas"] == [["conteudo", "instalar", *ids]]
    ((pergunta, detalhe, botao),) = registro["confirmacoes"]
    assert (pergunta, botao) == ("Download every extra not installed yet?", "Download all")
    assert ("Wikipédia (sem internet) (about 146 MB)" in detalhe) == ("wikipedia" in ids)
    assert "Criar (about 60 MB)" in detalhe
    assert ("Para o professor (about 45 MB)" in detalhe) == ("programas-escola" in ids)
    assert "\n\nTotal: about " in detalhe and "the administrator password is asked once" in detalhe
    j.destroy()


def test_download_all_lists_the_memory_warning_and_can_be_cancelled(
    app, registro, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    j = janela(app, montar_extras(tmp_path), memoria=2 * GB)
    Pagina(j, "conteudos").botao("Download all").clicked()
    ((_pergunta, detalhe, _botao),) = registro["confirmacoes"]
    linhas = detalhe.splitlines()
    criar = linhas.index("Criar (about 60 MB)")
    assert linhas[criar + 1] == (
        "    This computer has little memory (2 GB), and these programs may make it slow. You can install them anyway."
    )
    assert linhas[criar + 2] == "Para o professor (about 45 MB)", "only the heavy group warns"
    assert linhas[-1] == (
        "Total: about 251 MB. They are installed one after another, and the administrator password is asked once. "
        "If one of them cannot be installed, the others go on."
    )
    registro["chamadas"].clear()
    monkeypatch.setattr(CentralWindow, "_confirmar", lambda *_a: False)
    Pagina(j, "conteudos").botao("Download all").clicked()
    assert registro["chamadas"] == []
    j.destroy()


def test_download_all_progress_names_the_item_and_its_place(app, registro, tmp_path: Path) -> None:
    j = janela(app, montar_extras(tmp_path))
    barra = Gtk.ProgressBar()
    j._progresso = barra
    j._nomes_lote = {"wikipedia": "Wikipédia: artigos mais lidos", "wikcionario": "Wikcionário"}
    j._mostrar_progresso({"etapa": "baixando", "feito": 40, "total": 100, "item": "wikcionario", "n": 2, "de": 5})
    assert barra.get_text() == "Wikcionário (2 of 5): Downloading… 40%"
    assert barra.get_fraction() == pytest.approx(0.4)
    j._mostrar_progresso({"etapa": "falhou", "feito": 0, "total": 0, "item": "wikipedia", "n": 1, "de": 5})
    assert barra.get_text() == "Wikipédia: artigos mais lidos (1 of 5): Not installed."
    # One item alone: as before.
    j._mostrar_progresso({"etapa": "baixando", "feito": 1, "total": 4})
    assert barra.get_text() == "Downloading… 25%"
    j.destroy()


@pytest.mark.parametrize(
    ("codigo", "saida", "erro", "aviso", "tipo"),
    [
        (
            0,
            '{"etapa": "pronto", "feito": 0, "total": 0, "item": "programas-escola", "n": 3, "de": 3}\n'
            '{"etapa": "resumo", "instalados": ["wikipedia", "programas-criar", "programas-escola"], "falharam": []}\n',
            "",
            "Everything was installed: Wikipédia (sem internet); Criar; Para o professor.",
            Gtk.MessageType.INFO,
        ),
        (
            3,
            '{"etapa": "resumo", "instalados": ["wikipedia"], "falharam": ['
            '{"id": "programas-criar", "motivo": "Ainda n\\u00e3o est\\u00e1 no reposit\\u00f3rio."},'
            ' {"id": "programas-escola", "motivo": "Tente de novo."}]}\n',
            "2 de 3 itens não foram instalados.",
            "Installed: Wikipédia (sem internet).\n"
            "Not installed: Criar. Ainda não está no repositório.\n"
            "Not installed: Para o professor. Tente de novo.",
            Gtk.MessageType.WARNING,
        ),
        # Refused before anything started: no summary, the reason from stderr.
        (
            3,
            "",
            "Falta espaço no disco para instalar tudo de uma vez.",
            "Nothing changed: Falta espaço no disco para instalar tudo de uma vez.",
            Gtk.MessageType.WARNING,
        ),
        (126, "", "", "Nothing changed: the administrator password was not typed.", Gtk.MessageType.WARNING),
    ],
)
def test_download_all_reports_each_item(
    app, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, codigo: int, saida: str, erro: str, aviso: str, tipo
) -> None:
    pasta = tmp_path / "bin"
    pasta.mkdir()
    (tmp_path / "saida").write_text(saida, encoding="utf-8")
    (tmp_path / "erro").write_text(erro, encoding="utf-8")
    pkexec = pasta / "pkexec"
    pkexec.write_text(
        f'#!/bin/sh\necho "$@" >> {tmp_path}/chamadas\ncat {tmp_path}/saida\ncat {tmp_path}/erro >&2\nexit {codigo}\n',
        encoding="utf-8",
    )
    pkexec.chmod(0o755)
    monkeypatch.setenv("PATH", f"{pasta}:{os.environ.get('PATH', '/usr/bin:/bin')}")
    monkeypatch.setattr(CentralWindow, "_confirmar", lambda *_a: True)
    j = janela(app, montar_extras(tmp_path / "raiz"))
    Pagina(j, "conteudos").botao("Download all").clicked()
    assert not Pagina(j, "conteudos").botao("Download all").get_sensitive()
    esperar(j)
    assert (tmp_path / "chamadas").read_text().splitlines() == [
        "/usr/libexec/tabula-central/ajudante conteudo instalar wikipedia programas-criar programas-escola"
    ]
    assert j._aviso_texto.get_text() == aviso
    assert j._aviso.get_message_type() == tipo
    assert j._nomes_lote == {}
    j.destroy()


def test_download_all_keeps_the_focus_and_the_progress_through_a_rebuild(
    app, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The focused button goes insensitive: the focus moves to the progress, not nowhere. A rebuild
    during the long run (another page's action) keeps the progress showing and moving."""
    pasta = tmp_path / "bin"
    pasta.mkdir()
    passo = '{"etapa": "baixando", "feito": %d, "total": 4, "item": "wikipedia", "n": 1, "de": 3}'
    esperar_arquivo = "n=0; while [ ! -e {arquivo} ] && [ $n -lt 400 ]; do sleep 0.05; n=$((n+1)); done\n"
    pkexec = pasta / "pkexec"
    pkexec.write_text(
        "#!/bin/sh\n"
        f"echo '{passo % 1}'\n"
        + esperar_arquivo.format(arquivo=tmp_path / "seguir")
        + f"echo '{passo % 3}'\n"
        + esperar_arquivo.format(arquivo=tmp_path / "fim"),
        encoding="utf-8",
    )
    pkexec.chmod(0o755)
    monkeypatch.setenv("PATH", f"{pasta}:{os.environ.get('PATH', '/usr/bin:/bin')}")
    monkeypatch.setattr(CentralWindow, "_confirmar", lambda *_a: True)
    j = janela(app, montar_extras(tmp_path / "raiz"))
    j._pilha.set_transition_type(Gtk.StackTransitionType.NONE)
    j.show_all()
    j.mostrar_pagina("conteudos")
    desenhar(j)
    baixar = Pagina(j, "conteudos").botao("Download all")
    baixar.grab_focus()
    assert j.get_focus() == baixar
    baixar.clicked()
    assert j._ocupado and not baixar.get_sensitive()
    barra = j._progresso
    assert barra is not None and j.get_focus() == barra
    assert esperar_que(lambda: barra.get_text() == "Wikipédia (sem internet) (1 of 3): Downloading… 25%")
    j.recarregar()
    nova = j._progresso
    assert nova is not None and nova is not barra
    assert nova.get_visible() and nova.get_text() == "Wikipédia (sem internet) (1 of 3): Downloading… 25%"
    assert nova.get_fraction() == pytest.approx(0.25)
    (tmp_path / "seguir").touch()
    assert esperar_que(lambda: nova.get_text() == "Wikipédia (sem internet) (1 of 3): Downloading… 75%")
    (tmp_path / "fim").touch()
    esperar(j)
    assert j._progresso is None
    j.destroy()


def esperar_que(condicao, segundos: float = 10) -> bool:
    """Runs the main loop until the condition holds (file monitors and timers), or gives up."""
    contexto = GLib.MainContext.default()
    fim = time.monotonic() + segundos
    while time.monotonic() < fim:
        while contexto.pending():
            contexto.iteration(False)
        if condicao():
            return True
        time.sleep(0.02)
    return condicao()


@pytest.fixture
def espera_curta(monkeypatch: pytest.MonkeyPatch) -> None:
    from tabula_central import window

    monkeypatch.setattr(window, "ESPERA_MUDANCA_MS", 50)


def test_follows_changes_made_outside_the_window(app, registro, espera_curta, tmp_path: Path) -> None:
    """tabula-filtro-listas and tabula-configurar change files while the window is open."""
    raiz = montar(tmp_path, "escola")
    j = janela(app, raiz)
    j._pilha.set_transition_type(Gtk.StackTransitionType.NONE)
    j.show_all()
    j.mostrar_pagina("filtro")
    desenhar(j)

    escrever(raiz, estado.FILTRO_BLOQUEADOS, "exemplo.com\nnovo.com.br\n")
    assert esperar_que(lambda: Pagina(j, "filtro").tem_texto("novo.com.br"))
    assert j._pilha.get_visible_child_name() == "filtro"

    # The mode: the Veyon page goes, the page in view stays, the others follow when shown.
    escrever(raiz, estado.MODO, "casa\n")
    assert esperar_que(lambda: "veyon" not in j.paginas_mostradas())
    assert j._pilha.get_visible_child_name() == "filtro"
    assert "contas" in j._desatualizadas
    j.mostrar_pagina("contas")
    (casa,) = [w for w in Pagina(j, "contas").todos if isinstance(w, Gtk.RadioButton) and w.get_label() == "Home"]
    assert casa.get_active()
    assert "contas" not in j._desatualizadas
    assert registro["chamadas"] == []
    j.destroy()


def test_follows_an_extra_installed_outside_keeping_the_tab(app, registro, espera_curta, tmp_path: Path) -> None:
    """tabula-conteudo instalar, run in a terminal, then the mode set to home with tabula-configurar."""
    raiz = montar_extras(tmp_path)
    j = janela(app, raiz)
    j._pilha.set_transition_type(Gtk.StackTransitionType.NONE)
    j.show_all()
    j.mostrar_pagina("conteudos")
    aba_extras(j).set_visible_child_name("programas")
    desenhar(j)

    escrever(raiz, estado.DPKG_STATUS, "Package: tabula-extras-criar\nStatus: install ok installed\nVersion: 1\n")
    assert esperar_que(lambda: Pagina(j, "conteudos").botoes("Remove Criar"))
    assert aba_extras(j).get_visible_child_name() == "programas"

    escrever(raiz, estado.MODO, "casa\n")
    assert esperar_que(lambda: not Pagina(j, "conteudos").tem_texto("Para o professor"))
    assert j._pilha.get_visible_child_name() == "conteudos"
    assert aba_extras(j).get_visible_child_name() == "programas"
    j.destroy()


@pytest.mark.parametrize("motivo", ["acao", "pergunta"])
def test_change_outside_waits_for_the_window_s_own_action(
    app, registro, espera_curta, tmp_path: Path, motivo: str
) -> None:
    """An action running or a question open: the page is not rebuilt under it."""
    raiz = montar(tmp_path, "escola")
    j = janela(app, raiz)
    j.show_all()
    j.mostrar_pagina("filtro")
    if motivo == "acao":
        j._ocupado = True
    else:
        j._dialogos = 1
    escrever(raiz, estado.FILTRO_BLOQUEADOS, "novo.com.br\n")
    j._mudou_por_fora()
    assert not esperar_que(lambda: Pagina(j, "filtro").tem_texto("novo.com.br"), 0.5)
    assert j._espera is not None, "still waiting"
    if motivo == "acao":
        # The action's end rebuilds every page, which covers the change.
        j._ocupado = False
        j.recarregar()
        assert j._espera is None
    else:
        j._dialogos = 0
    assert esperar_que(lambda: Pagina(j, "filtro").tem_texto("novo.com.br"))
    j.destroy()


def test_nothing_rebuilt_when_the_files_are_as_shown(app, registro, tmp_path: Path) -> None:
    """The window's own change, seen late by the monitors, does not rebuild the page again."""
    raiz = montar(tmp_path, "escola")
    j = janela(app, raiz)
    j.mostrar_pagina("filtro")
    antes = Pagina(j, "filtro").todos
    j.recarregar_por_fora()
    assert Pagina(j, "filtro").todos == antes
    escrever(raiz, estado.FILTRO_BLOQUEADOS, "novo.com.br\n")
    j.recarregar_por_fora()
    assert Pagina(j, "filtro").todos != antes
    j.destroy()


def test_monitors_stop_with_the_window(app, registro, tmp_path: Path) -> None:
    j = janela(app, montar(tmp_path, "escola"))
    monitores = list(j._monitores)
    assert len(monitores) == len(estado.VIGIADOS_ARQUIVOS) + len(estado.VIGIADAS_PASTAS)
    j._mudou_por_fora()
    j.destroy()
    assert all(m.is_cancelled() for m in monitores)
    assert j._espera is None


# Rebuilding only what changed, and keeping the user's place


def rastrear_leituras(monkeypatch: pytest.MonkeyPatch, raiz: Path) -> set[str]:
    """Records the paths under raiz that the code looks at, relative to it."""
    lidos: set[str] = set()

    def embrulhar(original):
        def embrulho(self, *args, **kwargs):
            try:
                lidos.add(str(Path(os.path.abspath(self)).relative_to(raiz)))
            except ValueError:
                pass
            return original(self, *args, **kwargs)

        return embrulho

    for nome in ("stat", "lstat", "exists", "is_file", "is_dir", "iterdir", "open", "read_text", "read_bytes"):
        monkeypatch.setattr(Path, nome, embrulhar(getattr(Path, nome)))
    return lidos


# What the report reads about the hardware, which does not change while the window is open.
HARDWARE = {"proc/cpuinfo", "proc/meminfo", "sys/firmware/efi"}


def montar_tudo(raiz: Path, modo: str) -> Path:
    """Every page with something to show: extras, accessibility, lab, Veyon, a release line, a contact."""
    montar_extras(raiz, criar=True, wikipedia=True, modo=modo)
    escrever(raiz, estado.ACESSIBILIDADE_APLICAR, "#!/bin/sh\n")
    escrever(raiz, estado.VLIBRAS, "PK")
    escrever(raiz, f"{estado.ACESSIBILIDADE}/criancas", "LEITOR=sim\n")
    escrever(raiz, estado.TELA_DE_ENTRADA, "LEITOR=sim\nTECLADO=nao\n")
    escrever(raiz, f"{estado.LABORATORIO}/criancas")
    escrever(raiz, f"{estado.VEYON}/aluno")
    escrever(raiz, estado.FILTRO_LIBERADOS, "escola.gov.br\n")
    escrever(raiz, estado.FONTE_TABULA, "Types: deb\nSuites: tabula-0.3\n")
    escrever(raiz, estado.LINHA, "FIM=2027-03-31\nPROXIMA=0.4\n")
    escrever(raiz, estado.CARIMBO_ATUALIZACAO)
    escrever(raiz, estado.REINICIO)
    escrever(raiz, estado.CONTATO, "contato@example.org\n")
    return raiz


@pytest.mark.parametrize("caso", ["escola", "casa", "vazio"])
def test_each_page_reads_only_what_its_fingerprint_covers(
    app, registro, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caso: str
) -> None:
    """estado.LEITURAS is right: a page that read a file left out of it would go out of date."""
    raiz = tmp_path / "raiz"
    raiz.mkdir()
    if caso != "vazio":
        montar_tudo(raiz, caso)
    j = janela(app, raiz)
    lidos = rastrear_leituras(monkeypatch, raiz)
    for nome in j.paginas_mostradas():
        lidos.clear()
        j._paginas[nome].recarregar()
        assert lidos, nome
        cobertos = set(estado.LEITURAS[nome])
        for caminho in lidos - HARDWARE:
            if caminho == estado.DPKG_STATUS:
                assert nome in estado.PACOTES_PAGINAS, nome
            else:
                assert caminho in cobertos or str(Path(caminho).parent) in cobertos, (nome, caminho)
    monkeypatch.undo()
    j.destroy()


def instantaneo(j: CentralWindow) -> dict[str, list[Gtk.Widget]]:
    """Each page's widgets: a rebuild replaces them all."""
    return {nome: Pagina(j, nome).todos for nome in j._paginas}


def reconstruidas(antes: dict[str, list[Gtk.Widget]], j: CentralWindow) -> set[str]:
    depois = instantaneo(j)
    return {nome for nome in antes if antes[nome] != depois[nome]}


def status_dpkg(raiz: Path, *pacotes: tuple[str, str]) -> None:
    escrever(
        raiz,
        estado.DPKG_STATUS,
        "".join(f"Package: {p}\nStatus: install ok installed\nVersion: {v}\n\n" for p, v in pacotes),
    )


def test_dpkg_writes_that_change_nothing_shown_rebuild_no_page(app, registro, espera_curta, tmp_path: Path) -> None:
    """unattended-upgrades at work: dpkg's database is rewritten many times, slower than the wait."""
    raiz = montar_tudo(tmp_path, "casa")
    status_dpkg(raiz, ("tabula-base", "0.3.0"), ("tabula-extras-criar", "1"))
    j = janela(app, raiz)
    j._pilha.set_transition_type(Gtk.StackTransitionType.NONE)
    j.show_all()
    j.mostrar_pagina("tempo")
    desenhar(j)
    antes = instantaneo(j)
    for rodada in range(3):
        status_dpkg(raiz, ("tabula-base", "0.3.0"), ("tabula-extras-criar", "1"), ("libc6", f"2.41-{rodada}"))
        assert esperar_que(lambda: j._espera is not None, 3), "the monitor saw the write"
        assert esperar_que(lambda: j._espera is None, 3)
    assert reconstruidas(antes, j) == set()
    assert j._desatualizadas == set()
    # The same with the Extras and Updates pages in view.
    for pagina in ("conteudos", "atualizacoes"):
        j.mostrar_pagina(pagina)
        status_dpkg(raiz, ("tabula-base", "0.3.0"), ("tabula-extras-criar", "1"), ("libc6", f"2.42-{pagina}"))
        j.recarregar_por_fora()
        assert reconstruidas(antes, j) == set()
    j.destroy()


def test_change_to_a_file_a_page_does_not_read_leaves_it_alone(app, registro, tmp_path: Path) -> None:
    raiz = montar_tudo(tmp_path, "casa")
    j = janela(app, raiz)
    j.mostrar_pagina("tempo")
    antes = instantaneo(j)
    escrever(raiz, estado.FILTRO_BLOQUEADOS, "novo.com.br\n")
    j.recarregar_por_fora()
    # Neither the page in view nor any other was rebuilt; the two that show the lists will be.
    assert reconstruidas(antes, j) == set()
    assert j._desatualizadas == {"filtro", "relatorio"}
    j.mostrar_pagina("filtro")
    assert reconstruidas(antes, j) == {"filtro"}
    assert Pagina(j, "filtro").tem_texto("novo.com.br")
    assert j._desatualizadas == {"relatorio"}
    j.destroy()


def test_change_a_page_reads_rebuilds_it(app, registro, tmp_path: Path) -> None:
    raiz = montar_tudo(tmp_path, "casa")
    status_dpkg(raiz, ("tabula-base", "0.3.0"), ("tabula-extras-criar", "1"))
    j = janela(app, raiz)
    j.mostrar_pagina("tempo")
    antes = instantaneo(j)
    escrever(raiz, f"{estado.TEMPO}/alunos-fundamental", "90\n")
    j.recarregar_por_fora()
    assert reconstruidas(antes, j) == {"tempo"}
    assert Pagina(j, "tempo").tem_texto("90 minutes a day")
    assert j._desatualizadas == {"relatorio"}

    # A new tabula-base: the Updates page in view; the Extras page does not show it.
    j.mostrar_pagina("atualizacoes")
    antes = instantaneo(j)
    status_dpkg(raiz, ("tabula-base", "0.3.1"), ("tabula-extras-criar", "1"))
    j.recarregar_por_fora()
    assert reconstruidas(antes, j) == {"atualizacoes"}
    assert Pagina(j, "atualizacoes").tem_texto("0.3.1")
    assert j._desatualizadas == {"relatorio"}
    j.destroy()


def test_unsaved_limits_and_focus_survive_a_rebuild(app, registro, tmp_path: Path) -> None:
    """The adult changes two limits without saving; tabula-tempo-aplicar sets one of them meanwhile."""
    raiz = montar(tmp_path, "casa")
    j = janela(app, raiz)
    j._pilha.set_transition_type(Gtk.StackTransitionType.NONE)
    j.show_all()
    j.mostrar_pagina("tempo")
    desenhar(j)
    giros = Pagina(j, "tempo").giros()
    giros["Daily limit for Crianças"].set_value(30)
    pequenas = giros["Daily limit for Crianças pequenas"]
    pequenas.grab_focus()
    # Typed, not taken in yet (that happens on Enter or when the focus leaves).
    pequenas.set_text("135")
    assert j.get_focus() == pequenas

    escrever(raiz, f"{estado.TEMPO}/alunos-fundamental", "45\n")
    j.recarregar_por_fora()
    novos = Pagina(j, "tempo").giros()
    assert novos["Daily limit for Crianças pequenas"] != pequenas, "rebuilt"
    # The change made outside wins for its account only.
    assert novos["Daily limit for Crianças pequenas"].get_value_as_int() == 135
    assert novos["Daily limit for Crianças"].get_value_as_int() == 45
    assert j.get_focus() == novos["Daily limit for Crianças pequenas"]

    # The window's own action keeps it too, and Save sends what is shown.
    j.recarregar()
    tempo = Pagina(j, "tempo")
    assert tempo.giros()["Daily limit for Crianças pequenas"].get_value_as_int() == 135
    assert j.get_focus() == tempo.giros()["Daily limit for Crianças pequenas"]
    tempo.botao("Save limit for Crianças pequenas").clicked()
    assert registro["chamadas"] == [["tempo", "definir", "criancas", "135"]]
    # Saved (the helper wrote it): the page shows the saved limit, nothing is left unsaved.
    escrever(raiz, f"{estado.TEMPO}/criancas", "135\n")
    j.recarregar()
    assert Pagina(j, "tempo").giros()["Daily limit for Crianças pequenas"].get_value_as_int() == 135
    assert j._rascunhos_tempo == {}
    j.destroy()


def test_focus_goes_back_to_the_same_row(app, registro, tmp_path: Path) -> None:
    """Rows repeat the same button: the focus stays on the account's own, though a row came before it."""
    raiz = montar(tmp_path, "escola")
    for usuario in ("alunos-fundamental", "alunos-medio"):
        escrever(raiz, f"{estado.LABORATORIO}/{usuario}")
    j = janela(app, raiz)
    j._pilha.set_transition_type(Gtk.StackTransitionType.NONE)
    j.show_all()
    j.mostrar_pagina("laboratorio")
    desenhar(j)

    def botao_de(conta: str) -> Gtk.Button:
        (botao,) = [
            b
            for b in Pagina(j, "laboratorio").botoes("Save current arrangement as template")
            if conta in [w.get_text() for w in widgets(b.get_ancestor(Gtk.ListBoxRow)) if type(w) is Gtk.Label]
        ]
        return botao

    botao_de("Alunos do Fundamental").grab_focus()
    escrever(raiz, f"{estado.LABORATORIO}/criancas")
    j.recarregar_por_fora()
    assert len(Pagina(j, "laboratorio").botoes("Save current arrangement as template")) == 3
    assert j.get_focus() == botao_de("Alunos do Fundamental")
    j.destroy()


def test_focus_stays_in_place_when_its_control_goes(app, registro, tmp_path: Path) -> None:
    """tabula-conteudo installs Criar while the focus is on its Install button: Remove takes its place."""
    raiz = montar_extras(tmp_path)
    j = janela(app, raiz)
    j._pilha.set_transition_type(Gtk.StackTransitionType.NONE)
    j.show_all()
    j.mostrar_pagina("conteudos")
    aba_extras(j).set_visible_child_name("programas")
    desenhar(j)
    Pagina(j, "conteudos").botao("Install Criar").grab_focus()
    status_dpkg(raiz, ("tabula-extras-criar", "1"))
    j.recarregar_por_fora()
    assert j.get_focus() == Pagina(j, "conteudos").botao("Remove Criar")
    j.destroy()


def test_focus_elsewhere_is_left_alone(app, registro, tmp_path: Path) -> None:
    raiz = montar(tmp_path, "casa")
    j = janela(app, raiz)
    j.show_all()
    j.mostrar_pagina("tempo")
    desenhar(j)
    linha = next(w for w in widgets(j) if isinstance(w, Gtk.ListBoxRow) and w.get_ancestor(Gtk.StackSidebar))
    linha.grab_focus()
    escrever(raiz, f"{estado.TEMPO}/alunos-fundamental", "45\n")
    j.recarregar_por_fora()
    assert Pagina(j, "tempo").tem_texto("45 minutes a day")
    assert j.get_focus() == linha
    j.destroy()


def test_rebuild_keeps_the_scroll_position(app, registro, tmp_path: Path) -> None:
    raiz = montar(tmp_path, "escola")
    escrever(raiz, estado.FILTRO_BLOQUEADOS, "".join(f"site{n}.com.br\n" for n in range(60)))
    j = janela(app, raiz)
    j._pilha.set_transition_type(Gtk.StackTransitionType.NONE)
    j.show_all()
    j.mostrar_pagina("filtro")
    desenhar(j)
    rolagem = j._paginas["filtro"].get_vadjustment()
    rolagem.set_value(400)
    desenhar(j)
    escrever(raiz, estado.FILTRO_BLOQUEADOS, "".join(f"site{n}.com.br\n" for n in range(61)))
    j.recarregar_por_fora()
    desenhar(j)
    assert Pagina(j, "filtro").tem_texto("site60.com.br")
    assert rolagem.get_value() == 400
    j.destroy()


def test_report_folder_survives_a_rebuild(app, registro, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from tabula_central import relatorio

    um, outro, area = tmp_path / "PENDRIVE", tmp_path / "OUTRO", tmp_path / "Desktop"
    monkeypatch.setattr(relatorio, "destinos", lambda **_kw: [um, outro, area])
    j = janela(app, montar(tmp_path / "raiz", "escola"))

    def escolha() -> Gtk.ComboBoxText:
        (combo,) = [w for w in Pagina(j, "relatorio").todos if isinstance(w, Gtk.ComboBoxText)]
        return combo

    assert escolha().get_active_id() == str(um)
    escolha().set_active_id(str(outro))
    j.recarregar()
    assert escolha().get_active_id() == str(outro)
    # That USB stick pulled out: the first one offered.
    monkeypatch.setattr(relatorio, "destinos", lambda **_kw: [um, area])
    j.recarregar()
    assert escolha().get_active_id() == str(um)
    j.destroy()


def teclar(j: CentralWindow, teclas: str) -> None:
    """Types on the keyboard into the control with the focus, one key at a time."""
    teclado = j.get_display().get_default_seat().get_keyboard()
    for tecla in teclas:
        evento = Gdk.Event.new(Gdk.EventType.KEY_PRESS)
        evento.window = j.get_window()
        evento.keyval = Gdk.unicode_to_keyval(ord(tecla))
        evento.string = tecla
        evento.length = 1
        evento.set_device(teclado)
        j.event(evento)


def test_typing_goes_on_where_it_was_after_a_rebuild(app, registro, tmp_path: Path) -> None:
    """The adult is typing a website when the list changes outside: the next key adds to the address."""
    raiz = montar(tmp_path, "escola")
    j = janela(app, raiz)
    j._pilha.set_transition_type(Gtk.StackTransitionType.NONE)
    j.show_all()
    j.mostrar_pagina("filtro")
    desenhar(j)
    campo = Pagina(j, "filtro").entrada("Blocked websites")
    campo.grab_focus_without_selecting()
    teclar(j, "exemplo.co")
    assert campo.get_text() == "exemplo.co"

    escrever(raiz, estado.FILTRO_BLOQUEADOS, "novo.com.br\n")
    j.recarregar_por_fora()
    campo = Pagina(j, "filtro").entrada("Blocked websites")
    assert j.get_focus() == campo
    assert campo.get_selection_bounds() == ()
    teclar(j, "m")
    assert campo.get_text() == "exemplo.com"
    assert j._rascunhos == {"bloquear": "exemplo.com"}

    # The caret in the middle, and a selection made from right to left, stay as they were.
    campo.set_position(3)
    escrever(raiz, estado.FILTRO_BLOQUEADOS, "outro.com.br\n")
    j.recarregar_por_fora()
    campo = Pagina(j, "filtro").entrada("Blocked websites")
    assert j.get_focus() == campo
    teclar(j, "X")
    assert campo.get_text() == "exeXmplo.com"
    campo.select_region(11, 3)
    escrever(raiz, estado.FILTRO_BLOQUEADOS, "mais.com.br\n")
    j.recarregar_por_fora()
    campo = Pagina(j, "filtro").entrada("Blocked websites")
    assert campo.get_selection_bounds() == (3, 11)
    assert campo.get_position() == 3
    teclar(j, "a")
    assert campo.get_text() == "exeam"
    j.destroy()


def test_a_limit_half_typed_is_not_taken_in_by_a_rebuild(app, registro, tmp_path: Path) -> None:
    """Typing 120 with a rebuild after 12: not 15 (the least), and nothing unsaved before it is done."""
    raiz = montar(tmp_path, "casa")
    j = janela(app, raiz)
    j._pilha.set_transition_type(Gtk.StackTransitionType.NONE)
    j.show_all()
    j.mostrar_pagina("tempo")
    desenhar(j)
    giro = Pagina(j, "tempo").giros()["Daily limit for Crianças pequenas"]
    giro.grab_focus_without_selecting()
    giro.set_text("")
    teclar(j, "12")
    assert giro.get_text() == "12"

    escrever(raiz, f"{estado.TEMPO}/alunos-fundamental", "45\n")
    j.recarregar_por_fora()
    giro = Pagina(j, "tempo").giros()["Daily limit for Crianças pequenas"]
    assert j.get_focus() == giro
    assert giro.get_text() == "12"
    assert giro.get_selection_bounds() == ()
    assert j._rascunhos_tempo == {}
    teclar(j, "0")
    giro.update()
    assert giro.get_value_as_int() == 120
    assert j._rascunhos_tempo == {"criancas": (60, 120)}

    # A whole number is taken in, so it stays as a change not saved, and typing goes on after it.
    giro.set_text("")
    teclar(j, "45")
    escrever(raiz, f"{estado.TEMPO}/alunos-fundamental", "50\n")
    j.recarregar_por_fora()
    giro = Pagina(j, "tempo").giros()["Daily limit for Crianças pequenas"]
    assert j._rascunhos_tempo == {"criancas": (60, 45)}
    assert (giro.get_text(), giro.get_position(), giro.get_selection_bounds()) == ("45", 2, ())
    teclar(j, "0")
    giro.update()
    assert giro.get_value_as_int() == 450

    # Half typed, but its own saved limit changed meanwhile: the saved one shows.
    giro.set_text("")
    teclar(j, "1")
    escrever(raiz, f"{estado.TEMPO}/criancas", "90\n")
    j.recarregar_por_fora()
    giro = Pagina(j, "tempo").giros()["Daily limit for Crianças pequenas"]
    assert giro.get_text() == "90"
    assert j._rascunhos_tempo == {}
    j.destroy()
