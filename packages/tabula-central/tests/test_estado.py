import datetime as dt
import os
from pathlib import Path

import pytest
from tabula_central import estado, relatorio

PERFIS = {
    "infantil": 'USUARIO=criancas\nNOME_ESCOLA="Educação Infantil"\nNOME_CASA="Crianças pequenas"\n'
    "SESSAO=tabula-infantil\nLABORATORIO=sim\nFILTRO=sim\n",
    "medio": 'USUARIO=alunos-medio\nNOME_ESCOLA="Alunos do Médio"\nNOME_CASA="Adolescentes"\n'
    "SESSAO=xfce\nLABORATORIO=sim\nFILTRO=nao\n",
    "fundamental": 'USUARIO=alunos-fundamental\nNOME_ESCOLA="Alunos do Fundamental"\nNOME_CASA="Crianças"\n'
    "SESSAO=tabula-fundamental\nLABORATORIO=sim\n",
}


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
        == "modo=escola contas=infantil laboratorio=criancas filtro=ligado veyon=aluno linha=0.3"
    )


def test_summary_of_unconfigured_computer(tmp_path: Path) -> None:
    assert (
        estado.resumo(tmp_path, existe())
        == "modo=nenhum contas=nenhuma laboratorio=nenhum filtro=ligado veyon=desligado linha=nenhuma"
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


def test_report_destinations_desktop_last(tmp_path: Path) -> None:
    area = tmp_path / "Área de trabalho"
    area.mkdir()
    assert relatorio.destinos("ninguem-com-este-nome", area) == [area]
    assert relatorio.destinos("ninguem-com-este-nome", tmp_path / "nao-existe") == []
