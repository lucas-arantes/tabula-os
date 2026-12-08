import ast
import datetime as dt
import json
import os
import re
from pathlib import Path

import pytest
from tabula_central import estado, main, relatorio

PERFIS = {
    "infantil": 'USUARIO=criancas\nNOME_ESCOLA="Educação Infantil"\nNOME_CASA="Crianças pequenas"\n'
    "SESSAO=tabula-infantil\nLABORATORIO=sim\nFILTRO=sim\nTEMPO=sim\n",
    "medio": 'USUARIO=alunos-medio\nNOME_ESCOLA="Alunos do Médio"\nNOME_CASA="Adolescentes"\n'
    "SESSAO=xfce\nLABORATORIO=sim\nFILTRO=nao\n",
    "fundamental": 'USUARIO=alunos-fundamental\nNOME_ESCOLA="Alunos do Fundamental"\nNOME_CASA="Crianças"\n'
    "SESSAO=tabula-fundamental\nLABORATORIO=sim\nTEMPO=sim\n",
}
PACOTE = Path(__file__).resolve().parent.parent


def escrever(raiz: Path, caminho: str, texto: str = "") -> Path:
    arquivo = raiz / caminho
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    arquivo.write_text(texto, encoding="utf-8")
    return arquivo


@pytest.fixture
def raiz(tmp_path: Path) -> Path:
    for nome, texto in PERFIS.items():
        escrever(tmp_path, f"{estado.PERFIS}/{nome}.conf", texto)
    return tmp_path


def existe(*usuarios: str):
    return lambda nome: nome in usuarios


def test_perfis_in_age_order_with_account_state(raiz: Path) -> None:
    perfis = estado.perfis(raiz, existe("criancas"))
    assert [p.id for p in perfis] == ["infantil", "fundamental", "medio"]
    assert [p.criada for p in perfis] == [True, False, False]
    infantil = perfis[0]
    assert infantil.nome("escola") == "Educação Infantil"
    assert infantil.nome("casa") == "Crianças pequenas"
    assert infantil.nome(None) == "Educação Infantil"


def test_filter_defaults_to_on_unless_profile_says_no(raiz: Path) -> None:
    filtros = {p.id: p.filtro for p in estado.perfis(raiz, existe())}
    assert filtros == {"infantil": True, "fundamental": True, "medio": False}


def test_no_profiles_folder(tmp_path: Path) -> None:
    assert estado.perfis(tmp_path, existe()) == []


def test_mode(raiz: Path) -> None:
    assert estado.modo(raiz) is None
    escrever(raiz, estado.MODO, "casa\n")
    assert estado.modo(raiz) == "casa"
    escrever(raiz, estado.MODO, "outra coisa\n")
    assert estado.modo(raiz) is None


def test_lab_accounts(raiz: Path) -> None:
    assert estado.contas_laboratorio(raiz) == []
    escrever(raiz, f"{estado.LABORATORIO}/criancas")
    escrever(raiz, f"{estado.LABORATORIO}/alunos-medio")
    assert estado.contas_laboratorio(raiz) == ["alunos-medio", "criancas"]


def test_filter_switch(raiz: Path) -> None:
    assert estado.filtro_ligado(raiz)
    escrever(raiz, estado.FILTRO_DESLIGADO, "Desligado.\n")
    assert not estado.filtro_ligado(raiz)


def test_veyon_role(raiz: Path) -> None:
    assert estado.veyon(raiz) is None
    escrever(raiz, f"{estado.VEYON}/aluno")
    assert estado.veyon(raiz) == "aluno"
    escrever(raiz, f"{estado.VEYON}/professor")
    assert estado.veyon(raiz) == "professor"


def test_release_line_without_end_date(raiz: Path) -> None:
    escrever(raiz, estado.FONTE_TABULA, "Types: deb\nURIs: https://example.invalid/\nSuites: 0.3\nComponents: main\n")
    escrever(raiz, estado.LINHA, "# comentário\nFIM=\nPROXIMA=\n")
    linha = estado.linha(raiz)
    assert linha.linha == "0.3"
    assert linha.fim is None and linha.fim_data() is None
    assert linha.proxima is None


def test_release_line_with_end_date(raiz: Path) -> None:
    escrever(raiz, estado.FONTE_TABULA, "Suites: 0.3\n")
    escrever(raiz, estado.LINHA, "FIM=2028-01-31\nPROXIMA=0.4\n")
    linha = estado.linha(raiz)
    assert linha.fim_data() == dt.date(2028, 1, 31)
    assert linha.proxima == "0.4"


def test_bad_end_date_is_ignored(raiz: Path) -> None:
    escrever(raiz, estado.LINHA, "FIM=janeiro\n")
    assert estado.linha(raiz).fim_data() is None


def test_no_tabula_repository(raiz: Path) -> None:
    assert estado.linha(raiz) == estado.Linha(None, None, None)


def test_last_update_and_restart(raiz: Path) -> None:
    assert estado.ultima_atualizacao(raiz) is None
    carimbo = escrever(raiz, estado.CARIMBO_ATUALIZACAO)
    momento = dt.datetime(2026, 12, 4, 6, 30)
    os.utime(carimbo, (momento.timestamp(), momento.timestamp()))
    assert estado.ultima_atualizacao(raiz) == momento
    assert not estado.reinicio_pendente(raiz)
    escrever(raiz, estado.REINICIO, "*** System restart required ***\n")
    assert estado.reinicio_pendente(raiz)


def test_tabula_version_from_dpkg(raiz: Path) -> None:
    escrever(
        raiz,
        estado.DPKG_STATUS,
        "Package: tabula-tema\nStatus: install ok installed\nVersion: 9\n\n"
        "Package: tabula-base\nStatus: install ok installed\nVersion: 0.3.0~alpha.1\n"
        "Description: x\n long text: with colons\n",
    )
    assert estado.versao_tabula(raiz) == "0.3.0~alpha.1"


def test_tabula_version_removed_package(raiz: Path) -> None:
    escrever(raiz, estado.DPKG_STATUS, "Package: tabula-base\nStatus: deinstall ok config-files\nVersion: 1\n")
    assert estado.versao_tabula(raiz) is None


def test_contact_skips_comments(raiz: Path) -> None:
    assert estado.contato(raiz) is None
    escrever(raiz, estado.CONTATO, "# The address.\n# Empty until there is one.\n")
    assert estado.contato(raiz) is None
    escrever(raiz, estado.CONTATO, "# The address.\nsuporte@example.invalid\n")
    assert estado.contato(raiz) == "suporte@example.invalid"


def test_summary_line(raiz: Path) -> None:
    escrever(raiz, estado.MODO, "escola\n")
    escrever(raiz, f"{estado.LABORATORIO}/criancas")
    escrever(raiz, f"{estado.VEYON}/aluno")
    escrever(raiz, estado.FONTE_TABULA, "Suites: 0.3\n")
    assert (
        estado.resumo(raiz, existe("criancas"))
        == "modo=escola contas=infantil laboratorio=criancas filtro=ligado veyon=aluno linha=0.3 "
        "semfiltro=nenhuma tempo=nenhum acessibilidade=nenhuma"
    )


def test_summary_of_unconfigured_computer(tmp_path: Path) -> None:
    assert (
        estado.resumo(tmp_path, existe())
        == "modo=nenhum contas=nenhuma laboratorio=nenhum filtro=ligado veyon=desligado linha=nenhuma "
        "semfiltro=nenhuma tempo=nenhum acessibilidade=nenhuma"
    )


def test_report_has_settings_and_no_home_paths(raiz: Path) -> None:
    escrever(raiz, estado.MODO, "escola\n")
    escrever(raiz, f"{estado.LABORATORIO}/criancas")
    escrever(raiz, estado.FILTRO_DESLIGADO)
    escrever(raiz, "proc/meminfo", "MemTotal:        2014964 kB\n")
    escrever(raiz, "proc/cpuinfo", "processor\t: 0\nmodel name\t: Intel(R) Celeron(R) CPU G1610\n")
    escrever(raiz, "home/alguem/segredo.txt", "senha 1234\n")
    texto = relatorio.gerar(raiz, dt.datetime(2026, 12, 4, 10, 5), comandos=False, usuario_existe=existe("criancas"))
    assert "Gerado em: 04/12/2026 10:05" in texto
    assert "Modo: escola" in texto
    assert "Contas: criancas" in texto
    assert "Laboratório (volta ao modelo): criancas" in texto
    assert "Filtro de sites: desligado" in texto
    assert "Memória: 1967 MB" in texto
    assert "Processador: Intel(R) Celeron(R) CPU G1610" in texto
    assert "segredo" not in texto and "1234" not in texto


def test_report_file_name_and_save(tmp_path: Path) -> None:
    agora = dt.datetime(2026, 12, 4, 10, 5)
    assert relatorio.nome_arquivo(agora) == "tabula-relatorio-20261204-1005.txt"
    destino = relatorio.salvar("texto\n", tmp_path, agora)
    assert destino == tmp_path / "tabula-relatorio-20261204-1005.txt"
    assert destino.read_text(encoding="utf-8") == "texto\n"
    segundo = relatorio.salvar("outro\n", tmp_path, agora)
    assert segundo == tmp_path / "tabula-relatorio-20261204-1005-2.txt"
    assert destino.read_text(encoding="utf-8") == "texto\n", "the first report must stay"


def test_report_destinations_desktop_last(tmp_path: Path) -> None:
    area = tmp_path / "Área de trabalho"
    area.mkdir()
    assert relatorio.destinos("ninguem-com-este-nome", area) == [area]
    assert relatorio.destinos("ninguem-com-este-nome", tmp_path / "nao-existe") == []


def test_mode_reads_only_an_exact_first_line(raiz: Path) -> None:
    escrever(raiz, estado.MODO, "casa\nescola\n")
    assert estado.modo(raiz) == "casa"
    for lixo in (" casa\n", "casa \n", "casa\r\n", "Casa\n", "", "\n"):
        escrever(raiz, estado.MODO, lixo)
        assert estado.modo(raiz) is None, repr(lixo)
    (raiz / estado.MODO).write_bytes(b"\xff\xfe")
    assert estado.modo(raiz) is None
    # What follows the first line does not count, invalid UTF-8 included (head -n 1 in the shell tools).
    (raiz / estado.MODO).write_bytes(b"casa\n\xff\n")
    assert estado.modo(raiz) == "casa"


# Website lists


def test_sites_missing_files(raiz: Path) -> None:
    assert estado.sites_bloqueados(raiz) == []
    assert estado.sites_liberados(raiz) == []


def test_sites_skip_comments_blanks_and_whitespace(raiz: Path) -> None:
    escrever(
        raiz,
        estado.FILTRO_BLOQUEADOS,
        "# Sites bloqueados neste computador.\n\n   \n  exemplo.com.br  \n\t# comentário\nb.com\n",
    )
    assert estado.sites_bloqueados(raiz) == [
        estado.Site("exemplo.com.br", "exemplo.com.br"),
        estado.Site("b.com", "b.com"),
    ]
    assert estado.sites_liberados(raiz) == []


def test_sites_hand_edited_invalid_line_is_returned_raw(raiz: Path) -> None:
    escrever(raiz, estado.FILTRO_LIBERADOS, "a b=c.com\n-x\\y.com\n")
    assert estado.sites_liberados(raiz) == [
        estado.Site("a b=c.com", "a b=c.com"),
        estado.Site("-x\\y.com", "-x\\y.com"),
    ]


def test_sites_punycode_shown_decoded(raiz: Path) -> None:
    escrever(raiz, estado.FILTRO_BLOQUEADOS, "xn--aa-4iaz.com.br\nxn--zz-!!.com\nxn--.com\n")
    assert estado.sites_bloqueados(raiz) == [
        estado.Site("xn--aa-4iaz.com.br", "açaí.com.br"),
        estado.Site("xn--zz-!!.com", "xn--zz-!!.com"),
        estado.Site("xn--.com", "xn--.com"),
    ]


def test_sites_punycode_follows_idna2008(raiz: Path) -> None:
    # idn2 stores IDNA2008 names; ß and ü must decode, junk must stay raw.
    linhas = ["xn--strae-oqa.de", "xn--mnchen-3ya.de", "xn--abc.com", "xn--abc-.com", "xn--" + "a" * 60 + ".com"]
    escrever(raiz, estado.FILTRO_LIBERADOS, "\n".join(linhas) + "\n")
    assert [s.nome for s in estado.sites_liberados(raiz)] == [
        "straße.de",
        "münchen.de",
        "xn--abc.com",
        "xn--abc-.com",
        "xn--" + "a" * 60 + ".com",
    ]


def test_lists_and_tempo_installed(raiz: Path) -> None:
    assert not estado.filtro_listas_instalado(raiz)
    assert not estado.tempo_instalado(raiz)
    escrever(raiz, estado.FILTRO_LISTAS, "#!/bin/sh\n")
    escrever(raiz, estado.TEMPO_APLICAR, "#!/bin/sh\n")
    assert estado.filtro_listas_instalado(raiz)
    assert estado.tempo_instalado(raiz)


# Per-account filter


def situacoes(raiz: Path, usuarios=("criancas", "alunos-fundamental", "alunos-medio")) -> list[tuple[str, str]]:
    return [(c.perfil.usuario, c.situacao) for c in estado.contas_filtro(raiz, existe(*usuarios))]


def test_filter_accounts_by_mode_and_marker(raiz: Path) -> None:
    escrever(raiz, estado.CONTAS, "infantil\nfundamental\nmedio\n")
    # No marker: every account with FILTRO=sim is filtered, youngest first, medio (FILTRO=nao) left out.
    for modo in ("escola\n", "casa\n", None, "lixo\n"):
        if modo is None:
            (raiz / estado.MODO).unlink(missing_ok=True)
        else:
            escrever(raiz, estado.MODO, modo)
        assert situacoes(raiz) == [("criancas", "filtrada"), ("alunos-fundamental", "filtrada")]

    escrever(raiz, f"{estado.FILTRO_SEM_FILTRO}/alunos-fundamental")
    escrever(raiz, estado.MODO, "casa\n")
    assert situacoes(raiz) == [("criancas", "filtrada"), ("alunos-fundamental", "sem-filtro")]
    for modo in ("escola\n", "lixo\n", " casa\n"):
        escrever(raiz, estado.MODO, modo)
        assert situacoes(raiz) == [("criancas", "filtrada"), ("alunos-fundamental", "filtrada-escola")]
    (raiz / estado.MODO).unlink()
    assert situacoes(raiz) == [("criancas", "filtrada"), ("alunos-fundamental", "filtrada-escola")]


def test_filter_accounts_need_the_profile_listed_and_the_account_created(raiz: Path) -> None:
    escrever(raiz, estado.MODO, "casa\n")
    assert situacoes(raiz) == []
    escrever(raiz, estado.CONTAS, "fundamental\n")
    assert situacoes(raiz) == [("alunos-fundamental", "filtrada")]
    escrever(raiz, estado.CONTAS, "infantil\nfundamental\n")
    assert situacoes(raiz, ("criancas",)) == [("criancas", "filtrada")]


def test_account_list_is_split_like_the_shell_tools(raiz: Path) -> None:
    """tabula-filtro-aplicar and tabula-tempo-aplicar split /etc/tabula/contas on any blank."""
    escrever(raiz, estado.MODO, "casa\n")
    for texto in ("infantil\r\nfundamental\r\n", "infantil fundamental\n", "infantil \n\tfundamental\ninfantil"):
        escrever(raiz, estado.CONTAS, texto)
        assert estado.ids_contas(raiz) == ["infantil", "fundamental"], repr(texto)
        assert situacoes(raiz) == [("criancas", "filtrada"), ("alunos-fundamental", "filtrada")], repr(texto)
    # A byte that is not UTF-8 never raises: that id just matches no profile.
    (raiz / estado.CONTAS).write_bytes(b"infantil\n\xff\n")
    assert situacoes(raiz) == [("criancas", "filtrada")]
    assert estado.resumo(raiz, existe("criancas")).startswith("modo=casa ")


def test_filter_accounts_skip_profiles_without_filter(raiz: Path) -> None:
    escrever(raiz, estado.CONTAS, "medio\n")
    escrever(raiz, f"{estado.FILTRO_SEM_FILTRO}/alunos-medio")
    assert situacoes(raiz) == []


# Screen time

TABELA_MINUTOS = [
    ("60\n", 60),
    ("15", 15),
    ("720", 720),
    ("14", None),
    ("721", None),
    ("0", None),
    ("060", None),
    ("6a", None),
    ("abc", None),
    ("-5", None),
    ("", None),
    ("60 ", None),
    ("60\r\n", None),
    ("90\n30\n", 90),
    (b"60\n\xff\n", 60),
]


@pytest.mark.parametrize(("conteudo", "esperado"), TABELA_MINUTOS)
def test_time_limit_table(raiz: Path, conteudo: str | bytes, esperado: int | None) -> None:
    (raiz / estado.TEMPO).mkdir(parents=True)
    dados = conteudo if isinstance(conteudo, bytes) else conteudo.encode("utf-8")
    (raiz / estado.TEMPO / "criancas").write_bytes(dados)
    assert estado.limite_tempo("criancas", raiz) == esperado


def test_time_limit_missing_file_and_bad_names(raiz: Path) -> None:
    assert estado.limite_tempo("criancas", raiz) is None
    escrever(raiz, f"{estado.TEMPO}/x", "60\n")
    assert estado.limite_tempo("x", raiz) == 60
    assert estado.limite_tempo("../x", raiz) is None
    assert estado.limite_tempo("", raiz) is None
    assert estado.limite_tempo("X", raiz) is None
    (raiz / estado.TEMPO / "binario").write_bytes(b"\xff60\n")
    assert estado.limite_tempo("binario", raiz) is None


def test_profile_tempo_flag_defaults_to_no(raiz: Path) -> None:
    tempos = {p.id: p.tempo for p in estado.perfis(raiz, existe())}
    assert tempos == {"infantil": True, "fundamental": True, "medio": False}
    perfil = estado.Perfil("x", "x", "X", "X", laboratorio=False, filtro=True, criada=True)
    assert perfil.tempo is False


def test_time_limits_in_any_mode_only_eligible_created_accounts(raiz: Path) -> None:
    escrever(raiz, estado.CONTAS, "infantil\nfundamental\nmedio\n")
    escrever(raiz, f"{estado.TEMPO}/criancas", "60\n")
    escrever(raiz, f"{estado.TEMPO}/alunos-fundamental", "90\n")
    escrever(raiz, f"{estado.TEMPO}/alunos-medio", "30\n")
    escrever(raiz, f"{estado.TEMPO}/professor", "30\n")
    todos = existe("criancas", "alunos-fundamental", "alunos-medio", "professor")
    for modo in ("escola\n", "casa\n"):
        escrever(raiz, estado.MODO, modo)
        assert [(p.usuario, m) for p, m in estado.limites_tempo(raiz, todos)] == [
            ("criancas", 60),
            ("alunos-fundamental", 90),
        ]
    assert [(p.usuario, m) for p, m in estado.limites_tempo(raiz, existe("alunos-fundamental"))] == [
        ("alunos-fundamental", 90)
    ]


def test_summary_with_home_mode_choices(raiz: Path) -> None:
    escrever(raiz, estado.MODO, "casa\n")
    escrever(raiz, estado.CONTAS, "infantil\n")
    escrever(raiz, f"{estado.FILTRO_SEM_FILTRO}/criancas")
    escrever(raiz, f"{estado.TEMPO}/criancas", "60\n")
    assert (
        estado.resumo(raiz, existe("criancas"))
        == "modo=casa contas=infantil laboratorio=nenhum filtro=ligado veyon=desligado linha=nenhuma "
        "semfiltro=criancas tempo=criancas:60 acessibilidade=nenhuma"
    )
    # In school mode the choice is kept but not in force; the saved limit is still listed.
    escrever(raiz, estado.MODO, "escola\n")
    assert estado.resumo(raiz, existe("criancas")).endswith(
        " semfiltro=nenhuma tempo=criancas:60 acessibilidade=nenhuma"
    )


def test_time_limits_follow_the_account_list(raiz: Path) -> None:
    """Like tabula-tempo-aplicar: only accounts of profiles listed in /etc/tabula/contas get a limit."""
    escrever(raiz, estado.MODO, "casa\n")
    escrever(raiz, f"{estado.TEMPO}/criancas", "60\n")
    escrever(raiz, f"{estado.TEMPO}/alunos-fundamental", "90\n")
    todos = existe("criancas", "alunos-fundamental")
    assert estado.limites_tempo(raiz, todos) == []
    escrever(raiz, estado.CONTAS, "fundamental\n")
    assert [(p.usuario, m) for p, m in estado.limites_tempo(raiz, todos)] == [("alunos-fundamental", 90)]
    assert [p.usuario for p in estado.perfis_tempo(raiz, todos)] == ["alunos-fundamental"]
    for texto in ("infantil\r\nfundamental\r\n", "infantil fundamental\n"):
        escrever(raiz, estado.CONTAS, texto)
        assert [(p.usuario, m) for p, m in estado.limites_tempo(raiz, todos)] == [
            ("criancas", 60),
            ("alunos-fundamental", 90),
        ], repr(texto)
    assert estado.resumo(raiz, todos).endswith(" tempo=criancas:60,alunos-fundamental:90 acessibilidade=nenhuma")


# Problem report


def relatorio_com_listas(raiz: Path, modo: str) -> str:
    escrever(raiz, estado.MODO, modo + "\n")
    escrever(raiz, estado.CONTAS, "infantil\nfundamental\n")
    escrever(raiz, estado.FILTRO_BLOQUEADOS, "# cabeçalho\nsegredo-bloqueado.com.br\noutro-segredo.com\n")
    escrever(raiz, estado.FILTRO_LIBERADOS, "segredo-liberado.org\n")
    escrever(raiz, f"{estado.TEMPO}/criancas", "60\n")
    return relatorio.gerar(raiz, dt.datetime(2026, 12, 4, 10, 5), comandos=False, usuario_existe=existe("criancas"))


def test_report_filter_and_screen_time_in_school_mode(raiz: Path) -> None:
    escrever(raiz, estado.TEMPO_APLICAR, "#!/bin/sh\n")
    texto = relatorio_com_listas(raiz, "escola")
    assert "Contas sem filtro (modo casa): nenhuma" in texto
    assert "Escolhas sem filtro guardadas para o modo casa: nenhuma" in texto
    assert "Listas do filtro: 2 sites bloqueados, 1 liberado" in texto
    assert "Tempo de tela: desligado (modo escola); limites guardados: criancas 60 min/dia" in texto
    assert "segredo" not in texto


def test_report_filter_and_screen_time_in_home_mode(raiz: Path) -> None:
    escrever(raiz, estado.TEMPO_APLICAR, "#!/bin/sh\n")
    escrever(raiz, f"{estado.FILTRO_SEM_FILTRO}/criancas")
    texto = relatorio_com_listas(raiz, "casa")
    assert "Contas sem filtro (modo casa): criancas" in texto
    assert "Tempo de tela: criancas 60 min/dia" in texto
    assert "segredo" not in texto


def test_report_kept_home_choice_and_no_limits(raiz: Path) -> None:
    escrever(raiz, estado.TEMPO_APLICAR, "#!/bin/sh\n")
    escrever(raiz, f"{estado.FILTRO_SEM_FILTRO}/criancas")
    texto = relatorio_com_listas(raiz, "escola")
    assert "Escolhas sem filtro guardadas para o modo casa: criancas" in texto
    (raiz / estado.TEMPO / "criancas").unlink()
    escrever(raiz, estado.MODO, "casa\n")
    texto = relatorio.gerar(raiz, comandos=False, usuario_existe=existe("criancas"))
    assert "Tempo de tela: sem limites" in texto


def test_report_list_counts_agree_in_number(raiz: Path) -> None:
    relatorio_com_listas(raiz, "casa")
    escrever(raiz, estado.FILTRO_BLOQUEADOS, "um.com.br\n")
    texto = relatorio.gerar(raiz, comandos=False, usuario_existe=existe("criancas"))
    assert "Listas do filtro: 1 site bloqueado, 1 liberado\n" in texto
    escrever(raiz, estado.FILTRO_BLOQUEADOS, "# só o cabeçalho\n")
    escrever(raiz, estado.FILTRO_LIBERADOS, "a.org\nb.org\n")
    texto = relatorio.gerar(raiz, comandos=False, usuario_existe=existe("criancas"))
    assert "Listas do filtro: 0 sites bloqueados, 2 liberados\n" in texto


def test_image_build(raiz: Path) -> None:
    assert estado.imagem(raiz) is None
    escrever(raiz, estado.IMAGEM, "VERSAO=0.3.0-alpha.2+git.abc1234\n")
    assert estado.imagem(raiz) == "0.3.0-alpha.2+git.abc1234"
    escrever(raiz, estado.IMAGEM, "VERSAO=\n")
    assert estado.imagem(raiz) is None


def test_boot_endings(raiz: Path) -> None:
    assert estado.inicializacoes(raiz) is None
    escrever(raiz, estado.INICIALIZACOES, "")
    assert estado.inicializacoes(raiz) == []
    escrever(raiz, estado.INICIALIZACOES, "interrompido 0\nnormal 12\nnormal\nnormal -1\nfim 3\nnormal 1 x\n")
    assert estado.inicializacoes(raiz) == [
        estado.Inicializacao(normal=False, erros_kernel=0),
        estado.Inicializacao(normal=True, erros_kernel=12),
    ]
    (raiz / estado.INICIALIZACOES).write_bytes(b"normal \xff\n")
    assert estado.inicializacoes(raiz) is None


def test_report_image_and_boot_endings(raiz: Path) -> None:
    escrever(raiz, estado.IMAGEM, "VERSAO=0.3.0-alpha.2+git.abc1234\n")
    escrever(
        raiz,
        estado.INICIALIZACOES,
        "interrompido 0\nnormal 1\nnormal 2\nwlp2s0: deauthenticating from aa:bb:cc:dd:ee:ff\n",
    )
    texto = relatorio.gerar(raiz, dt.datetime(2026, 12, 4, 10, 5), comandos=False, usuario_existe=existe())
    assert "Versão do Tabula: desconhecida\nImagem de instalação: 0.3.0-alpha.2+git.abc1234\n" in texto
    assert texto.endswith(
        "\n## Inicializações anteriores (a mais recente primeiro)\n"
        "- interrompida sem desligamento normal; 0 erros do kernel\n"
        "- desligamento normal; 1 erro do kernel\n"
        "- desligamento normal; 2 erros do kernel\n"
    ), texto
    assert "aa:bb" not in texto and "wlp2s0" not in texto


def test_report_without_image_or_boot_records(raiz: Path) -> None:
    texto = relatorio.gerar(raiz, comandos=False, usuario_existe=existe())
    assert "Imagem de instalação: não registrada\n" in texto
    assert texto.endswith("## Inicializações anteriores (a mais recente primeiro)\nnão registradas\n")
    escrever(raiz, estado.INICIALIZACOES, "")
    texto = relatorio.gerar(raiz, comandos=False, usuario_existe=existe())
    assert texto.endswith("## Inicializações anteriores (a mais recente primeiro)\nnenhuma no registro\n")


def test_report_page_follows_the_image_and_boot_records(raiz: Path) -> None:
    antes = estado.marcas_paginas(raiz)
    escrever(raiz, estado.INICIALIZACOES, "normal 0\n")
    depois = estado.marcas_paginas(raiz)
    assert {n for n in antes if antes[n] != depois[n]} == {"relatorio"}
    escrever(raiz, estado.IMAGEM, "VERSAO=0.3.0-alpha.2+git.abc1234\n")
    assert {n for n, m in estado.marcas_paginas(raiz).items() if m != depois[n]} == {"relatorio"}
    assert {estado.IMAGEM, estado.INICIALIZACOES} <= set(estado.VIGIADOS_ARQUIVOS)


def test_report_screen_time_not_installed(raiz: Path) -> None:
    texto = relatorio_com_listas(raiz, "casa")
    assert "Tempo de tela: não instalado" in texto
    assert "segredo" not in texto


# Accessibility

TODOS_DESLIGADOS = "LEITOR=nao\nTECLADO=nao\nCONTRASTE=nao\nTEXTO_GRANDE=nao\nDISLEXIA=nao\n"
CABECALHO = "# Acessibilidade desta conta.\n"


def test_accessibility_without_a_file(raiz: Path) -> None:
    assert estado.recursos_acessibilidade("criancas", raiz) == ()
    assert estado.tela_de_entrada(raiz) == ()
    assert estado.contas_acessibilidade(raiz, existe("criancas")) == []


def test_accessibility_in_canonical_order(raiz: Path) -> None:
    escrever(
        raiz,
        f"{estado.ACESSIBILIDADE}/criancas",
        CABECALHO + "DISLEXIA=sim\nTEXTO_GRANDE=sim\nCONTRASTE=nao\nTECLADO=sim\nLEITOR=sim\n",
    )
    assert estado.recursos_acessibilidade("criancas", raiz) == ("leitor", "teclado", "texto-grande", "dislexia")
    assert estado.RECURSOS == ("leitor", "teclado", "contraste", "texto-grande", "dislexia")


@pytest.mark.parametrize(
    "conteudo",
    [
        b"LEITOR=sim\r\nCONTRASTE=sim\r\n",
        b"LEITOR=yes\nCONTRASTE=Sim\n",
        b" LEITOR=sim\nCONTRASTE=sim \n",
        b"leitor=sim\nLEITOR = sim\nLEITOR=sim # ligado\n",
        b"TEXTO-GRANDE=sim\nLUPA=sim\nRECURSO=leitor\n",
        b"",
        b"\xff\xfe\x00",
    ],
)
def test_accessibility_only_exact_lines_count(raiz: Path, conteudo: bytes) -> None:
    escrever(raiz, f"{estado.ACESSIBILIDADE}/criancas").write_bytes(conteudo)
    assert estado.recursos_acessibilidade("criancas", raiz) == ()


def test_accessibility_unknown_lines_and_bad_bytes_are_ignored(raiz: Path) -> None:
    escrever(raiz, f"{estado.ACESSIBILIDADE}/criancas").write_bytes(
        b"# cabe\xe7alho\nLUPA=sim\nCONTRASTE=sim\n\xff\nTEXTO_GRANDE=sim\n"
    )
    assert estado.recursos_acessibilidade("criancas", raiz) == ("contraste", "texto-grande")


@pytest.mark.parametrize("nome", ["", "../criancas", "-x", "Criancas", "criancas/", ".criancas", "a b", "crianças"])
def test_accessibility_bad_names_read_nothing(raiz: Path, nome: str) -> None:
    escrever(raiz, f"{estado.ACESSIBILIDADE}/criancas", "LEITOR=sim\n")
    escrever(raiz, "etc/tabula/criancas", "LEITOR=sim\n")
    assert estado.recursos_acessibilidade(nome, raiz) == ()


def test_accessibility_folder_instead_of_a_file(raiz: Path) -> None:
    (raiz / estado.ACESSIBILIDADE / "criancas").mkdir(parents=True)
    assert estado.recursos_acessibilidade("criancas", raiz) == ()
    assert estado.contas_acessibilidade(raiz, existe("criancas")) == []


def test_login_screen_carry_over(raiz: Path) -> None:
    escrever(raiz, estado.TELA_DE_ENTRADA, "LEITOR=nao\nTECLADO=nao\n")
    assert estado.tela_de_entrada(raiz) == ()
    escrever(raiz, estado.TELA_DE_ENTRADA, "TECLADO=sim\nLEITOR=sim\n")
    assert estado.tela_de_entrada(raiz) == ("leitor", "teclado")
    # Only the reader and the keyboard come from the login screen.
    escrever(raiz, estado.TELA_DE_ENTRADA, "LEITOR=nao\nTECLADO=sim\nCONTRASTE=sim\n")
    assert estado.tela_de_entrada(raiz) == ("teclado",)


def test_accessibility_profiles_follow_the_account_list(raiz: Path) -> None:
    todos = existe("criancas", "alunos-fundamental", "alunos-medio")
    assert estado.perfis_acessibilidade(raiz, todos) == []
    escrever(raiz, estado.CONTAS, "medio\ninfantil\n")
    assert [p.usuario for p in estado.perfis_acessibilidade(raiz, todos)] == ["criancas", "alunos-medio"]
    # Listed but not created: no switches for it.
    assert [p.usuario for p in estado.perfis_acessibilidade(raiz, existe("alunos-medio"))] == ["alunos-medio"]


def test_accessibility_accounts_like_the_writer(raiz: Path) -> None:
    pasta = estado.ACESSIBILIDADE
    escrever(raiz, f"{pasta}/criancas", CABECALHO + "LEITOR=sim\nTECLADO=sim\n")
    escrever(raiz, f"{pasta}/ana", "CONTRASTE=sim\n")
    escrever(raiz, f"{pasta}/apagada", "LEITOR=sim\n")  # the account was deleted
    escrever(raiz, f"{pasta}/alunos-medio", TODOS_DESLIGADOS)
    escrever(raiz, f"{pasta}/.criancas.Ab12Cd", "DISLEXIA=sim\n")  # the writer's temporary file
    escrever(raiz, f"{pasta}/Maiuscula", "LEITOR=sim\n")
    existentes = existe("criancas", "ana", "alunos-medio", "Maiuscula", ".criancas.Ab12Cd")
    assert estado.contas_acessibilidade(raiz, existentes) == [
        ("ana", ("contraste",)),
        ("criancas", ("leitor", "teclado")),
    ]


def test_summary_with_accessibility(raiz: Path) -> None:
    assert estado.resumo(raiz, existe("criancas")).endswith(" acessibilidade=nenhuma")
    escrever(raiz, f"{estado.ACESSIBILIDADE}/criancas", CABECALHO + "TECLADO=sim\nLEITOR=sim\n")
    assert estado.resumo(raiz, existe("criancas")).endswith(" tempo=nenhum acessibilidade=criancas:leitor+teclado")
    escrever(raiz, f"{estado.ACESSIBILIDADE}/alunos-medio", "CONTRASTE=sim\n")
    assert estado.resumo(raiz, existe("criancas", "alunos-medio")).endswith(
        " acessibilidade=alunos-medio:contraste,criancas:leitor+teclado"
    )


def test_accessibility_and_vlibras_installed(raiz: Path) -> None:
    assert not estado.acessibilidade_instalada(raiz)
    assert not estado.vlibras_instalado(raiz)
    escrever(raiz, estado.ACESSIBILIDADE_APLICAR, "#!/bin/sh\n")
    escrever(raiz, estado.VLIBRAS, "PK")
    assert estado.acessibilidade_instalada(raiz)
    assert estado.vlibras_instalado(raiz)
    assert estado.VLIBRAS == "usr/share/tabula-vlibras/vlibras.xpi"


def relatorio_acessibilidade(raiz: Path, *usuarios: str) -> list[str]:
    texto = relatorio.gerar(raiz, dt.datetime(2026, 12, 4, 10, 5), comandos=False, usuario_existe=existe(*usuarios))
    return [
        linha for linha in texto.splitlines() if linha.startswith(("Acessibilidade:", "Tela de entrada:", "VLibras"))
    ]


def test_report_accessibility_not_installed(raiz: Path) -> None:
    assert relatorio_acessibilidade(raiz) == [
        "Acessibilidade: não instalada",
        "Tela de entrada: nada ligado",
        "VLibras no Firefox: não instalado",
    ]


def test_report_accessibility_counts_without_names(raiz: Path) -> None:
    escrever(raiz, estado.ACESSIBILIDADE_APLICAR, "#!/bin/sh\n")
    escrever(raiz, estado.VLIBRAS, "PK")
    assert relatorio_acessibilidade(raiz, "criancas")[0] == "Acessibilidade: nenhuma conta"
    escrever(raiz, f"{estado.ACESSIBILIDADE}/criancas", "LEITOR=sim\n")
    escrever(raiz, estado.TELA_DE_ENTRADA, "LEITOR=sim\nTECLADO=nao\n")
    assert relatorio_acessibilidade(raiz, "criancas") == [
        "Acessibilidade: 1 conta com recursos ligados",
        "Tela de entrada: leitor de tela ligado",
        "VLibras no Firefox: instalado",
    ]
    escrever(raiz, f"{estado.ACESSIBILIDADE}/ana-paula", "DISLEXIA=sim\n")
    escrever(raiz, estado.TELA_DE_ENTRADA, "LEITOR=sim\nTECLADO=sim\n")
    linhas = relatorio_acessibilidade(raiz, "criancas", "ana-paula")
    assert linhas[:2] == [
        "Acessibilidade: 2 contas com recursos ligados",
        "Tela de entrada: leitor de tela e teclado virtual ligados",
    ]
    texto = relatorio.gerar(raiz, comandos=False, usuario_existe=existe("criancas", "ana-paula"))
    assert "ana-paula" not in texto and "dislexia" not in texto.lower()


# Extras: modes, heavy groups, small computers

# The fields of tabula-conteudo's catalog that matter here (its own tests check the real one;
# the package builds on its own, without it).
CATALOGO = {
    "itens": [
        {"id": "wikipedia", "tipo": "zim", "nome": "Wikipédia (sem internet)", "tamanho": 152962448},
        {
            "id": "programas-escola",
            "tipo": "pacote",
            "pacote": "tabula-extras-escola",
            "tamanho": 47185920,
            "modos": ["escola"],
        },
        {"id": "programas-criar", "tipo": "pacote", "pacote": "tabula-extras-criar", "tamanho": 1, "pesado": True},
        {"id": "programas-programar", "tipo": "pacote", "pacote": "tabula-extras-programar", "tamanho": 1},
        {
            "id": "programas-ciencias",
            "tipo": "pacote",
            "pacote": "tabula-extras-ciencias",
            "tamanho": 1,
            "pesado": True,
        },
    ]
}


def catalogo(raiz: Path, instalados: str = "") -> Path:
    """The catalog, with these tabula-extras packages installed."""
    escrever(raiz, estado.CONTEUDO_CATALOGO, json.dumps(CATALOGO))
    escrever(
        raiz,
        estado.DPKG_STATUS,
        "".join(f"Package: {p}\nStatus: install ok installed\nVersion: 1\n\n" for p in instalados.split()),
    )
    return raiz


@pytest.mark.parametrize(("modo", "tem_professor"), [("escola\n", True), ("casa\n", False), (None, True)])
def test_teacher_group_only_offered_in_school_mode(raiz: Path, modo: str | None, tem_professor: bool) -> None:
    catalogo(raiz)
    if modo:
        escrever(raiz, estado.MODO, modo)
    ids = [i.id for i in estado.conteudos_oferecidos(raiz)]
    assert ("programas-escola" in ids) == tem_professor
    assert {"wikipedia", "programas-criar", "programas-programar", "programas-ciencias"} <= set(ids)
    # tabula-conteudo listar and the report still see the whole catalog.
    assert "programas-escola" in [i.id for i in estado.conteudos(raiz)]


def test_teacher_group_installed_stays_listed_at_home(raiz: Path) -> None:
    catalogo(raiz, "tabula-extras-escola")
    escrever(raiz, estado.MODO, "casa\n")
    (professor,) = [i for i in estado.conteudos_oferecidos(raiz) if i.id == "programas-escola"]
    assert professor.instalado, "so the adult can remove it"


def test_catalog_modes_and_heavy_groups(raiz: Path) -> None:
    itens = {i.id: i for i in estado.conteudos(catalogo(raiz))}
    assert itens["programas-escola"].modos == ("escola",)
    assert itens["wikipedia"].modos == ()
    assert {i for i, item in itens.items() if item.pesado} == {"programas-criar", "programas-ciencias"}
    assert estado.conteudos_oferecidos(raiz / "sem-tabula-conteudo") is None


def test_odd_catalog_fields_offer_everywhere(raiz: Path) -> None:
    escrever(
        raiz,
        estado.CONTEUDO_CATALOGO,
        '{"itens": [{"id": "a", "tipo": "pacote", "modos": "escola", "pesado": "sim"},'
        ' {"id": "b", "tipo": "pacote", "modos": ["sala"]}]}',
    )
    escrever(raiz, estado.MODO, "casa\n")
    itens = estado.conteudos_oferecidos(raiz)
    assert [(i.id, i.modos, i.pesado) for i in itens] == [("a", (), False), ("b", (), False)]


def test_memory_reading(tmp_path: Path) -> None:
    assert estado.memoria_total(tmp_path) is None
    escrever(tmp_path, estado.MEMINFO, "MemTotal:        3895400 kB\nMemFree:  1000 kB\n")
    assert estado.memoria_total(tmp_path) == 3895400 * 1024
    escrever(tmp_path, estado.MEMINFO, "MemTotal: lots\n")
    assert estado.memoria_total(tmp_path) is None


def test_free_space_reading(tmp_path: Path) -> None:
    assert isinstance(estado.espaco_livre(tmp_path), int)
    assert estado.espaco_livre(tmp_path / "nao-existe") is None


GB = 1024**3


def conteudo(**campos) -> estado.Conteudo:
    base = dict(
        id="programas-criar",
        tipo="pacote",
        nome="Criar",
        descricao="",
        tamanho=60 * 1024**2,
        licenca="",
        perfis=(),
        instalado=False,
        pesado=True,
    )
    return estado.Conteudo(**{**base, **campos})


@pytest.mark.parametrize(
    ("campos", "memoria", "livre", "esperado"),
    [
        ({}, 4 * GB, 20 * GB, ()),
        # A 4 GB PC with integrated graphics reports less than 4 GiB: no warning.
        ({}, int(3.3 * GB), 20 * GB, ()),
        ({}, int(2.9 * GB), 20 * GB, ("memoria",)),
        ({"pesado": False}, 2 * GB, 20 * GB, ()),
        # The size plus 1 GB must fit.
        ({}, 8 * GB, GB + 60 * 1024**2, ()),
        ({}, 8 * GB, GB + 59 * 1024**2, ("disco",)),
        ({}, 2 * GB, GB, ("disco", "memoria")),
        # Installed: nothing to warn about; a reading that failed: no warning on it.
        ({"instalado": True}, 2 * GB, 0, ()),
        ({}, None, None, ()),
    ],
)
def test_extras_warnings(campos: dict, memoria: int | None, livre: int | None, esperado: tuple) -> None:
    assert estado.avisos_conteudo(conteudo(**campos), memoria, livre) == esperado


@pytest.mark.parametrize(
    ("modo", "instalados", "esperado"),
    [
        # School mode: everything not installed, the readings first, as the page's tabs list them.
        (
            "escola\n",
            "",
            ["wikipedia", "programas-escola", "programas-criar", "programas-programar", "programas-ciencias"],
        ),
        # Home mode: no teacher's group, installed or not.
        ("casa\n", "", ["wikipedia", "programas-criar", "programas-programar", "programas-ciencias"]),
        (
            "casa\n",
            "tabula-extras-escola tabula-extras-criar",
            ["wikipedia", "programas-programar", "programas-ciencias"],
        ),
        (
            "escola\n",
            "tabula-extras-escola tabula-extras-criar tabula-extras-programar tabula-extras-ciencias",
            ["wikipedia"],
        ),
    ],
)
def test_download_all_takes_what_the_mode_offers_not_installed(
    raiz: Path, modo: str, instalados: str, esperado: list[str]
) -> None:
    catalogo(raiz, instalados)
    escrever(raiz, estado.MODO, modo)
    assert [i.id for i in estado.conteudos_pendentes(raiz)] == esperado


def test_download_all_readings_first_and_nothing_left(raiz: Path) -> None:
    dados = {
        "itens": [
            {"id": "programas-criar", "tipo": "pacote", "pacote": "tabula-extras-criar", "tamanho": 1},
            {"id": "wikipedia", "tipo": "zim", "tamanho": 2},
            {"id": "vikidia", "tipo": "zim", "tamanho": 3},
        ]
    }
    escrever(raiz, estado.CONTEUDO_CATALOGO, json.dumps(dados))
    assert [i.id for i in estado.conteudos_pendentes(raiz)] == ["wikipedia", "vikidia", "programas-criar"]
    escrever(raiz, f"{estado.CONTEUDO_ZIM}/wikipedia.zim", "zim")
    escrever(raiz, f"{estado.CONTEUDO_ZIM}/vikidia.zim", "zim")
    escrever(raiz, estado.DPKG_STATUS, "Package: tabula-extras-criar\nStatus: install ok installed\nVersion: 1\n")
    assert estado.conteudos_pendentes(raiz) == []
    assert estado.conteudos_pendentes(raiz / "sem-tabula-conteudo") is None


def test_download_all_total_size_and_room(raiz: Path) -> None:
    itens = [conteudo(tamanho=600 * 1024**2), conteudo(id="wikipedia", tipo="zim", tamanho=400 * 1024**2)]
    assert estado.tamanho_total(itens, raiz) == 1000 * 1024**2
    assert estado.tamanho_total([], raiz) == 0
    # The total plus 1 GB must fit, as for each item alone.
    assert estado.cabe_tudo(itens, 1000 * 1024**2 + GB, raiz)
    assert not estado.cabe_tudo(itens, 1000 * 1024**2 + GB - 1, raiz)
    assert estado.cabe_tudo(itens, None, raiz), "a free space that could not be read does not block"


def test_download_all_counts_only_what_an_interrupted_download_left(raiz: Path) -> None:
    """The part already downloaded is off the free space already: only the rest is counted, as
    tabula-conteudo does, so clicking "Download all" again after the internet dropped still fits."""
    leitura = conteudo(id="wikipedia", tipo="zim", tamanho=400 * 1024**2)
    programas = conteudo(id="programas-criar", tamanho=600 * 1024**2)
    escrever(raiz, f"{estado.CONTEUDO_BAIXANDO}/wikipedia.zim", "")
    os.truncate(raiz / estado.CONTEUDO_BAIXANDO / "wikipedia.zim", 300 * 1024**2)
    assert estado.falta_baixar(leitura, raiz) == 100 * 1024**2
    assert estado.falta_baixar(programas, raiz) == 600 * 1024**2
    assert estado.tamanho_total([leitura, programas], raiz) == 700 * 1024**2
    assert estado.cabe_tudo([leitura, programas], 700 * 1024**2 + GB, raiz)
    # A partial file larger than the catalog says (a newer edition) leaves nothing to count.
    os.truncate(raiz / estado.CONTEUDO_BAIXANDO / "wikipedia.zim", 500 * 1024**2)
    assert estado.falta_baixar(leitura, raiz) == 0


def mudaram(antes: dict, depois: dict) -> set[str]:
    return {nome for nome in antes if antes[nome] != depois[nome]}


def test_page_fingerprints_follow_only_their_files(raiz: Path) -> None:
    antes = estado.marcas_paginas(raiz)
    assert set(antes) == set(main.PAGINAS)
    assert estado.marcas_paginas(raiz) == antes
    # A limit, then its removal: the Screen time page and the report read it.
    arquivo = escrever(raiz, f"{estado.TEMPO}/criancas", "60\n")
    com_limite = estado.marcas_paginas(raiz)
    assert mudaram(antes, com_limite) == {"tempo", "relatorio"}
    arquivo.unlink()
    assert mudaram(com_limite, estado.marcas_paginas(raiz)) == {"tempo", "relatorio"}
    antes = estado.marcas_paginas(raiz)
    escrever(raiz, estado.FILTRO_BLOQUEADOS, "exemplo.com\n")
    assert mudaram(antes, depois := estado.marcas_paginas(raiz)) == {"filtro", "relatorio"}
    escrever(raiz, estado.MODO, "casa\n")
    assert mudaram(depois, estado.marcas_paginas(raiz)) == set(main.PAGINAS) - {"atualizacoes", "veyon"}
    # Files no page reads do not count.
    antes = estado.marcas_paginas(raiz)
    escrever(raiz, "etc/tabula/outra-coisa", "x")
    escrever(raiz, "var/lib/dpkg/status-old", "x")
    escrever(raiz, "var/lib/tabula/conteudo/baixando/wikipedia.zim", "x")
    assert estado.marcas_paginas(raiz) == antes
    assert estado.marcas_paginas(raiz, ["tempo"]) == {"tempo": antes["tempo"]}


def status_dpkg(raiz: Path, *pacotes: tuple[str, str]) -> None:
    escrever(
        raiz,
        estado.DPKG_STATUS,
        "".join(f"Package: {p}\nStatus: install ok installed\nVersion: {v}\n\n" for p, v in pacotes),
    )


def test_page_fingerprints_take_only_what_they_show_from_dpkg(raiz: Path) -> None:
    catalogo(raiz)
    status_dpkg(raiz, ("tabula-base", "0.3.0"), ("tabula-extras-criar", "1"))
    antes = estado.marcas_paginas(raiz)
    # The automatic updates at work: other packages come, go and change version, many times.
    for rodada in range(3):
        status_dpkg(
            raiz,
            ("tabula-base", "0.3.0"),
            ("tabula-extras-criar", "1"),
            ("libc6", f"2.41-{rodada}"),
            *[(f"lib{n}", "1") for n in range(rodada)],
        )
        assert estado.marcas_paginas(raiz) == antes
    # A program group installed: the Extras page and the report.
    status_dpkg(raiz, ("tabula-base", "0.3.0"), ("tabula-extras-criar", "1"), ("tabula-extras-programar", "1"))
    assert mudaram(antes, depois := estado.marcas_paginas(raiz)) == {"conteudos", "relatorio"}
    # A new version of a group already installed shows nowhere; a new tabula-base on Updates and the report.
    status_dpkg(raiz, ("tabula-base", "0.3.1"), ("tabula-extras-criar", "2"), ("tabula-extras-programar", "1"))
    assert mudaram(depois, estado.marcas_paginas(raiz)) == {"atualizacoes", "relatorio"}


def test_page_fingerprints_without_dpkg_or_catalog(tmp_path: Path) -> None:
    marcas = estado.marcas_paginas(tmp_path)
    assert dict(marcas["conteudos"])["extras"] == ()
    assert dict(marcas["atualizacoes"])["versao"] is None
    escrever(tmp_path, estado.CONTEUDO_CATALOGO, '{"itens": [1, "x"]}')
    assert dict(estado.marcas_paginas(tmp_path)["conteudos"])["extras"] == ()


def test_watched_paths_are_what_the_pages_read() -> None:
    """Every file a page reads that the tools or apt change is watched, in a watched folder or
    covered by dpkg's database (package files, under usr/); every watched path is read by a page."""
    lidos = {c for caminhos in estado.LEITURAS.values() for c in caminhos}
    vigiados = set(estado.VIGIADOS_ARQUIVOS) | set(estado.VIGIADAS_PASTAS)
    for caminho in lidos:
        if caminho.startswith("usr/"):
            continue
        assert caminho in vigiados or str(Path(caminho).parent) in estado.VIGIADAS_PASTAS, caminho
    for caminho in vigiados - {estado.DPKG_STATUS}:
        assert caminho in lidos or any(str(Path(c).parent) == caminho for c in lidos), caminho
    assert set(estado.PACOTES_PAGINAS) <= set(estado.LEITURAS)
    # The filter's files are in its folder; the home-mode opt-outs in their own.
    for arquivo in (estado.FILTRO_DESLIGADO, estado.FILTRO_BLOQUEADOS, estado.FILTRO_LIBERADOS):
        assert str(Path(arquivo).parent) in vigiados


# Translations


def test_every_window_string_is_translated() -> None:
    """T-po: each _() string in window.py is a msgid in po/pt_BR.po."""
    arvore = ast.parse((PACOTE / "tabula_central/window.py").read_text(encoding="utf-8"))
    textos = {
        no.args[0].value
        for no in ast.walk(arvore)
        if isinstance(no, ast.Call)
        and isinstance(no.func, ast.Name)
        and no.func.id == "_"
        and no.args
        and isinstance(no.args[0], ast.Constant)
    }
    po = (PACOTE / "po/pt_BR.po").read_text(encoding="utf-8")
    msgids = {
        bruto.replace('\\"', '"').replace("\\\\", "\\") for bruto in re.findall(r'^msgid "(.*)"$', po, re.MULTILINE)
    }
    assert textos, "no _() strings found"
    assert sorted(textos - msgids) == []
