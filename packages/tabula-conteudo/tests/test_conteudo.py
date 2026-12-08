"""tabula-conteudo, against a local HTTP server that stands in for Kiwix's."""

from __future__ import annotations

import configparser
import hashlib
import http.server
import importlib.machinery
import importlib.util
import io
import json
import os
import re
import socket
import sys
import threading
from pathlib import Path

import pytest

PACOTE = Path(__file__).resolve().parents[1]
FERRAMENTA = PACOTE / "files/usr/sbin/tabula-conteudo"
CATALOGO = PACOTE / "files/usr/share/tabula/conteudo/catalogo.json"
APLICACOES = PACOTE / "files/usr/share/applications"


def carregar():
    # No __pycache__ next to the tool: it would end up in the package.
    sys.dont_write_bytecode = True
    carregador = importlib.machinery.SourceFileLoader("tabula_conteudo", str(FERRAMENTA))
    spec = importlib.util.spec_from_loader("tabula_conteudo", carregador)
    modulo = importlib.util.module_from_spec(spec)
    carregador.exec_module(modulo)
    return modulo


class Servidor(http.server.SimpleHTTPRequestHandler):
    """Serves a folder, with HEAD, byte ranges and a log of what was asked."""

    pedidos: list[tuple[str, str, str]] = []

    def log_message(self, *args):
        pass

    def do_HEAD(self):
        Servidor.pedidos.append(("HEAD", self.path, ""))
        super().do_HEAD()

    def do_GET(self):
        faixa = self.headers.get("Range", "")
        Servidor.pedidos.append(("GET", self.path, faixa))
        caminho = Path(self.translate_path(self.path))
        m = re.fullmatch(r"bytes=(\d+)-", faixa)
        if m and caminho.is_file():
            dados = caminho.read_bytes()
            inicio = int(m.group(1))
            if inicio >= len(dados):
                self.send_response(416)
                self.end_headers()
                return
            self.send_response(206)
            self.send_header("Content-Length", str(len(dados) - inicio))
            self.send_header("Content-Range", f"bytes {inicio}-{len(dados) - 1}/{len(dados)}")
            self.end_headers()
            self.wfile.write(dados[inicio:])
            return
        super().do_GET()


@pytest.fixture
def kiwix(tmp_path):
    pasta = tmp_path / "kiwix"
    (pasta / "wikipedia").mkdir(parents=True)
    Servidor.pedidos = []

    def handler(*args, **kwargs):
        return Servidor(*args, directory=str(pasta), **kwargs)

    servidor = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    yield pasta, f"http://127.0.0.1:{servidor.server_address[1]}"
    servidor.shutdown()


@pytest.fixture
def tc(tmp_path, kiwix, monkeypatch):
    pasta, url = kiwix
    modulo = carregar()
    monkeypatch.setattr(modulo, "RAIZ", tmp_path / "raiz")
    monkeypatch.setattr(modulo, "KIWIX", url)
    monkeypatch.setattr(modulo, "LOG", tmp_path / "conteudo.log")
    monkeypatch.setattr(modulo, "TRAVA", tmp_path / "trava")
    monkeypatch.setattr(modulo, "TENTATIVAS", 2)
    monkeypatch.setattr(modulo.time, "sleep", lambda _s: None)
    monkeypatch.setattr(modulo, "atualizar_biblioteca", lambda sem=None: None)
    modulo.pasta_kiwix = pasta
    return modulo


def item_zim(conteudo: bytes, arquivo="teste_pt_top_mini_2026-10.zim", **extra):
    return {
        "id": "teste",
        "tipo": "zim",
        "nome": "Teste",
        "familia": "teste_pt_top_mini",
        "pasta": "wikipedia",
        "arquivo": arquivo,
        "sha256": hashlib.sha256(conteudo).hexdigest(),
        "tamanho": len(conteudo),
        **extra,
    }


def test_catalogo_valido():
    modulo = carregar()
    modulo.CATALOGO = CATALOGO
    itens = modulo.catalogo()
    ids = [i["id"] for i in itens]
    assert len(ids) == len(set(ids))
    # The readings, in the order the Extras page lists them.
    assert [i["id"] for i in itens if i["tipo"] == "zim"] == [
        "wikipedia",
        "wikipedia-completa",
        "vikidia",
        "wikcionario",
        "wikilivros",
    ]
    for i in itens:
        assert set(i["perfis"]) <= {"infantil", "fundamental", "medio", "adulto"}
        assert "infantil" not in i["perfis"], "nothing here is for the Infantil launcher"
        assert i["tamanho"] > 0 and i["nome"] and i["descricao"]
    por_id = {i["id"]: i for i in itens}
    # The teacher's group is not offered on a home computer; the Qt/KDE groups warn on little memory.
    assert por_id["programas-escola"]["modos"] == ["escola"]
    assert [i["id"] for i in itens if "modos" in i] == ["programas-escola"]
    assert {i["id"] for i in itens if i.get("pesado")} == {"programas-criar", "programas-ciencias"}
    # The two Wikipédias are told apart by name; the Wikilivros is not in the Fundamental menu.
    assert por_id["wikipedia"]["nome"] == "Wikipédia: artigos mais lidos"
    assert por_id["wikipedia-completa"]["nome"] == "Wikipédia: todos os artigos"
    assert por_id["wikilivros"]["perfis"] == ["medio", "adulto"]
    nomes = [i["nome"] for i in itens]
    assert len(nomes) == len(set(nomes))
    for i in itens:
        if i["tipo"] == "zim":
            assert re.fullmatch(re.escape(i["familia"]) + r"_\d{4}-\d{2}\.zim", i["arquivo"]), i["id"]


@pytest.mark.parametrize(
    "extra",
    [
        {"modos": []},
        {"modos": ["sala"]},
        {"modos": "escola"},
        {"modos": None},
        # Not strings: the check must say so, not fail on set() with a TypeError.
        {"modos": [["escola"]]},
        {"modos": [{}]},
        {"modos": ["escola", None]},
        {"modos": [1]},
        {"pesado": "sim"},
        {"pesado": 1},
        {"pesado": None},
        {"pesado": [True]},
        {"pesado": {}},
    ],
)
def test_catalogo_recusa_modos_e_pesado_invalidos(tmp_path, extra):
    modulo = carregar()
    item = {"id": "programas-x", "tipo": "pacote", "pacote": "tabula-extras-x", "tamanho": 1, **extra}
    modulo.CATALOGO = tmp_path / "catalogo.json"
    modulo.CATALOGO.write_text(json.dumps({"itens": [item]}), encoding="utf-8")
    with pytest.raises(ValueError):
        modulo.catalogo()
    item.update(modos=["casa", "escola"], pesado=False)
    modulo.CATALOGO.write_text(json.dumps({"itens": [item]}), encoding="utf-8")
    assert modulo.catalogo() == [item]


def test_cada_zim_tem_entrada_no_menu():
    """Each zim item has a menu entry that shows only once its opener exists, with its own name."""
    modulo = carregar()
    modulo.CATALOGO = CATALOGO
    nomes = {}
    for i in modulo.catalogo():
        if i["tipo"] != "zim":
            continue
        entrada = APLICACOES / f"tabula-conteudo-{i['id']}.desktop"
        c = configparser.RawConfigParser(interpolation=None)
        c.optionxform = str
        c.read(entrada, encoding="utf-8")
        e = c["Desktop Entry"]
        assert e["TryExec"] == e["Exec"] == f"/var/lib/tabula/conteudo/abrir/{i['id']}"
        assert e["Categories"] == "Education;"
        nomes[i["id"]] = e["Name[pt_BR]"]
    assert nomes == {
        "wikipedia": "Wikipédia (mais lidos)",
        "wikipedia-completa": "Wikipédia (todos os artigos)",
        "vikidia": "Vikidia",
        "wikcionario": "Wikcionário",
        "wikilivros": "Wikilivros",
    }
    assert sorted(p.name for p in APLICACOES.glob("*.desktop")) == sorted(f"tabula-conteudo-{i}.desktop" for i in nomes)


def test_instalar_baixa_confere_e_registra(tc, monkeypatch, capsys):
    dados = b"zim de teste " * 1000
    (tc.pasta_kiwix / "wikipedia/teste_pt_top_mini_2026-10.zim").write_bytes(dados)
    monkeypatch.setattr(tc, "item", lambda _id: item_zim(dados))
    tc.instalar("teste", None)
    assert tc.zim("teste").read_bytes() == dados
    abridor = tc.abridor("teste").read_text()
    assert abridor.endswith("xdg-open http://127.0.0.1:8099/content/teste\n")
    assert tc.estado()["teste"]["origem"] == "catálogo do Tabula"
    linhas = [json.loads(linha) for linha in capsys.readouterr().out.splitlines()]
    assert linhas[-1]["etapa"] == "pronto"
    assert any(linha["etapa"] == "baixando" for linha in linhas)


def test_edicao_antiga_sumiu_usa_a_mais_nova_com_a_soma_do_kiwix(tc, monkeypatch):
    """Kiwix keeps only its latest editions: a pin that 404s falls back to the newest one."""
    novo = b"edicao nova" * 500
    pasta = tc.pasta_kiwix / "wikipedia"
    (pasta / "teste_pt_top_mini_2026-11.zim").write_bytes(b"velha")
    (pasta / "teste_pt_top_mini_2027-01.zim").write_bytes(novo)
    (pasta / "teste_pt_top_mini_2027-01.zim.sha256").write_text(
        hashlib.sha256(novo).hexdigest() + "  teste_pt_top_mini_2027-01.zim\n"
    )
    # Another title whose name starts the same must not be taken.
    (pasta / "teste_pt_top_mini_extra_2028-01.zim").write_bytes(b"outro")
    monkeypatch.setattr(tc, "item", lambda _id: item_zim(b"catalogo", arquivo="teste_pt_top_mini_2026-10.zim"))
    tc.instalar("teste", None)
    assert tc.zim("teste").read_bytes() == novo
    assert tc.estado()["teste"] == {**tc.estado()["teste"], "arquivo": "teste_pt_top_mini_2027-01.zim"}
    assert tc.estado()["teste"]["origem"] == "soma publicada pelo Kiwix"


def test_soma_errada_apaga_e_recusa(tc, monkeypatch):
    (tc.pasta_kiwix / "wikipedia/teste_pt_top_mini_2026-10.zim").write_bytes(b"adulterado")
    monkeypatch.setattr(tc, "item", lambda _id: item_zim(b"original"))
    with pytest.raises(tc.Recusado, match="diferente do esperado"):
        tc.instalar("teste", None)
    assert not tc.zim("teste").exists()
    assert not (tc.RAIZ / "baixando/teste.zim").exists()
    assert not tc.abridor("teste").exists()


def test_continua_um_download_interrompido(tc, monkeypatch):
    dados = bytes(range(256)) * 400
    (tc.pasta_kiwix / "wikipedia/teste_pt_top_mini_2026-10.zim").write_bytes(dados)
    parcial = tc.RAIZ / "baixando/teste.zim"
    parcial.parent.mkdir(parents=True)
    parcial.write_bytes(dados[:1000])
    monkeypatch.setattr(tc, "item", lambda _id: item_zim(dados))
    tc.instalar("teste", None)
    assert tc.zim("teste").read_bytes() == dados
    assert ("GET", "/wikipedia/teste_pt_top_mini_2026-10.zim", "bytes=1000-") in Servidor.pedidos


def test_do_pendrive_com_a_soma_ao_lado(tc, monkeypatch, tmp_path):
    novo = b"zim no pendrive" * 100
    arquivo = tmp_path / "pendrive/teste_pt_top_mini_2027-03.zim"
    arquivo.parent.mkdir()
    arquivo.write_bytes(novo)
    monkeypatch.setattr(tc, "item", lambda _id: item_zim(b"catalogo"))
    with pytest.raises(tc.Recusado, match="diferente do esperado"):
        tc.instalar("teste", arquivo)
    arquivo.with_name(arquivo.name + ".sha256").write_text(hashlib.sha256(novo).hexdigest() + "  x\n")
    tc.instalar("teste", arquivo)
    assert tc.zim("teste").read_bytes() == novo
    assert not Servidor.pedidos, "a file from a USB stick needs no internet"


def test_sem_espaco_recusa_antes_de_baixar(tc, monkeypatch):
    (tc.pasta_kiwix / "wikipedia/teste_pt_top_mini_2026-10.zim").write_bytes(b"x" * 1000)
    monkeypatch.setattr(tc, "item", lambda _id: item_zim(b"x" * 1000))
    monkeypatch.setattr(tc, "espaco_livre", lambda _p: 1024)
    with pytest.raises(tc.Recusado, match="Falta espaço"):
        tc.instalar("teste", None)
    assert not any(p[0] == "GET" for p in Servidor.pedidos)


def test_remover_apaga_tudo(tc, monkeypatch):
    dados = b"zim" * 100
    (tc.pasta_kiwix / "wikipedia/teste_pt_top_mini_2026-10.zim").write_bytes(dados)
    monkeypatch.setattr(tc, "item", lambda _id: item_zim(dados))
    tc.instalar("teste", None)
    tc.remover("teste")
    assert not tc.zim("teste").exists() and not tc.abridor("teste").exists()
    assert "teste" not in tc.estado()


def test_argumentos(tc, capsys):
    assert tc.main([]) == 1
    assert tc.main(["instalar", "../etc"]) == 1
    assert tc.main(["instalar", "wikipedia", "--de"]) == 1
    assert tc.main(["apagar", "wikipedia"]) == 1
    # Several ids: each one checked; a file is for one item only; remover takes one.
    assert tc.main(["instalar", "wikipedia", "../etc"]) == 1
    assert tc.main(["instalar", "wikipedia", "vikidia", "--de", "/media/x.zim"]) == 1
    assert tc.main(["instalar", "wikipedia", "--de", "/media/x.zim", "vikidia"]) == 1
    assert tc.main(["remover", "wikipedia", "vikidia"]) == 1
    capsys.readouterr()


def test_pacote_ainda_fora_do_repositorio(tc, monkeypatch):
    """A tabula-extras group the repository does not have yet: a plain refusal, nothing installed."""
    chamadas = []

    class Resultado:
        def __init__(self, saida):
            self.stdout, self.returncode = saida, 0

    def rodar(argv, **_kw):
        chamadas.append(argv)
        if argv[:2] == ["apt-cache", "policy"]:
            return Resultado("tabula-extras-criar:\n  Installed: (none)\n  Candidate: (none)\n")
        return Resultado("")

    monkeypatch.setattr(tc.subprocess, "run", rodar)
    monkeypatch.setattr(tc, "apt", lambda argumentos: chamadas.append(["apt-get", *argumentos]))
    item = {"id": "programas-criar", "tipo": "pacote", "pacote": "tabula-extras-criar", "tamanho": 1}
    with pytest.raises(tc.Recusado, match="ainda não está no repositório"):
        tc.instalar_pacote(item)
    assert ["apt-get", "install", "--no-install-recommends", "tabula-extras-criar"] not in chamadas


def test_pacote_com_o_sistema_em_portugues(tc, monkeypatch):
    """pkexec passes the adult's LANG on, and apt translates its labels: the group still installs."""
    monkeypatch.setenv("LANG", "pt_BR.UTF-8")
    monkeypatch.setenv("LANGUAGE", "pt_BR:pt")
    monkeypatch.setenv("LC_MESSAGES", "pt_BR.UTF-8")
    chamadas = []

    class Resultado:
        def __init__(self, saida):
            self.stdout, self.returncode = saida, 0

    def rodar(argv, env=None, **_kw):
        ambiente = os.environ if env is None else env
        em_ingles = ambiente.get("LC_ALL") == "C.UTF-8" and "LANGUAGE" not in ambiente
        if argv[:2] == ["apt-cache", "policy"]:
            rotulo = "Candidate" if em_ingles else "Candidato"
            return Resultado(f"tabula-extras-criar:\n  {rotulo}: 1.0\n")
        return Resultado("Inst tabula-extras-criar (1.0 Tabula [all])\n")

    monkeypatch.setattr(tc.subprocess, "run", rodar)
    monkeypatch.setattr(tc, "apt", lambda argumentos: chamadas.append(argumentos))
    monkeypatch.setattr(tc, "espaco_livre", lambda _p: 10**12)
    monkeypatch.setattr(tc, "registrar", lambda _m: None)
    item = {"id": "programas-criar", "tipo": "pacote", "pacote": "tabula-extras-criar", "tamanho": 1}
    tc.instalar_pacote(item)
    assert ["install", "--no-install-recommends", "tabula-extras-criar"] in chamadas
    assert os.environ["LANGUAGE"] == "pt_BR:pt", "the script's own environment is left alone"


def test_cada_arquivo_vai_ao_disco_antes_de_trocar(tc, monkeypatch):
    """A power cut right after installing must not leave an empty or cut file in place."""
    dados = b"zim de teste " * 1000
    (tc.pasta_kiwix / "wikipedia/teste_pt_top_mini_2026-10.zim").write_bytes(dados)
    monkeypatch.setattr(tc, "item", lambda _id: item_zim(dados))
    ordem = []
    real_fsync = tc.os.fsync

    def fsync(fd):
        ordem.append(("fsync", Path(os.readlink(f"/proc/self/fd/{fd}")).name))
        real_fsync(fd)

    real_replace = Path.replace

    def replace(origem, destino):
        ordem.append(("troca", Path(destino).name))
        return real_replace(origem, destino)

    monkeypatch.setattr(tc.os, "fsync", fsync)
    monkeypatch.setattr(Path, "replace", replace)
    tc.instalar("teste", None)
    for destino, temp in (("teste.zim", "teste.zim"), ("estado.json", "estado.json.novo"), ("teste", "teste.novo")):
        troca = ordem.index(("troca", destino))
        assert ("fsync", temp) in ordem[:troca], f"{temp} not written to disk before it replaces {destino}"
        assert ordem[troca + 1][0] == "fsync", f"folder of {destino} not written to disk after the rename"


# Several items at once (the Central's "Baixar todos")


@pytest.fixture
def lote(tc, monkeypatch):
    """Two readings on the fake Kiwix, "teste" and "outro", run through main() as root."""
    monkeypatch.setattr(tc.os, "geteuid", lambda: 0)
    monkeypatch.setattr(tc.os, "umask", lambda _m: 0o022)
    dados = {"teste": b"primeiro zim " * 500, "outro": b"segundo zim " * 700}
    familia = "outro_pt_all_maxi"
    (tc.pasta_kiwix / "wikipedia/teste_pt_top_mini_2026-10.zim").write_bytes(dados["teste"])
    (tc.pasta_kiwix / "wikipedia/outro_pt_all_maxi_2026-09.zim").write_bytes(dados["outro"])
    itens = [
        item_zim(dados["teste"]),
        item_zim(dados["outro"], "outro_pt_all_maxi_2026-09.zim", id="outro", nome="Outro", familia=familia),
    ]
    monkeypatch.setattr(tc, "catalogo", lambda: itens)
    tc.dados_lote = dados
    tc.itens_lote = itens
    return tc


def linhas_json(saida: str) -> list[dict]:
    return [json.loads(linha) for linha in saida.splitlines()]


def baixados() -> list[str]:
    return [p[1] for p in Servidor.pedidos if p[0] == "GET"]


def test_lote_instala_um_depois_do_outro(lote, capsys):
    assert lote.main(["instalar", "teste", "outro"]) == 0
    assert lote.zim("teste").read_bytes() == lote.dados_lote["teste"]
    assert lote.zim("outro").read_bytes() == lote.dados_lote["outro"]
    assert lote.abridor("outro").is_file()
    linhas = linhas_json(capsys.readouterr().out)
    assert linhas[-1] == {"etapa": "resumo", "instalados": ["teste", "outro"], "falharam": []}
    # Each progress line names its item and place.
    assert all({"item", "n", "de"} <= set(linha) for linha in linhas[:-1])
    prontos = [(linha["item"], linha["n"], linha["de"]) for linha in linhas if linha["etapa"] == "pronto"]
    assert prontos == [("teste", 1, 2), ("outro", 2, 2)]
    assert [linha["item"] for linha in linhas[:-1]] == sorted(
        (linha["item"] for linha in linhas[:-1]), key=["teste", "outro"].index
    ), "one item after the other"


def test_lote_pula_o_que_ja_esta_instalado(lote, capsys):
    lote.zim("teste").parent.mkdir(parents=True)
    lote.zim("teste").write_bytes(b"ja estava")
    assert lote.main(["instalar", "teste", "outro"]) == 0
    assert baixados() == ["/wikipedia/outro_pt_all_maxi_2026-09.zim"]
    assert lote.zim("teste").read_bytes() == b"ja estava"
    linhas = linhas_json(capsys.readouterr().out)
    assert linhas[-1] == {"etapa": "resumo", "instalados": ["teste", "outro"], "falharam": []}
    assert {(linha["item"], linha["n"], linha["de"]) for linha in linhas[:-1]} == {("outro", 1, 1)}
    # Everything installed already: nothing to do, still a summary.
    assert lote.main(["instalar", "outro", "teste"]) == 0
    assert linhas_json(capsys.readouterr().out) == [
        {"etapa": "resumo", "instalados": ["outro", "teste"], "falharam": []}
    ]


def test_lote_sem_espaco_para_tudo_recusa_antes_de_comecar(lote, monkeypatch, capsys):
    """Each one fits alone, not both: refused up front, with the room needed, nothing downloaded."""
    tamanhos = sum(len(d) for d in lote.dados_lote.values())
    monkeypatch.setattr(lote, "espaco_livre", lambda _p: tamanhos + lote.MARGEM - 1)
    assert lote.main(["instalar", "teste", "outro"]) == 3
    saida = capsys.readouterr()
    assert saida.out == ""
    ultima = saida.err.strip().splitlines()[-1]
    assert ultima.startswith("Falta espaço no disco para instalar tudo de uma vez: são precisos 201 MB livres")
    assert ultima.endswith("Libere espaço no disco ou instale um item de cada vez.")
    assert baixados() == []
    assert not lote.zim("teste").exists() and not lote.zim("outro").exists()


def test_lote_conta_o_que_ja_foi_baixado(lote, monkeypatch, capsys):
    """An interrupted download needs only the rest: the batch fits then."""
    parcial = lote.RAIZ / "baixando/outro.zim"
    parcial.parent.mkdir(parents=True)
    parcial.write_bytes(lote.dados_lote["outro"][:5000])
    tamanhos = sum(len(d) for d in lote.dados_lote.values())
    monkeypatch.setattr(lote, "espaco_livre", lambda _p: tamanhos + lote.MARGEM - 4000)
    assert lote.main(["instalar", "teste", "outro"]) == 0
    assert lote.zim("outro").read_bytes() == lote.dados_lote["outro"]
    capsys.readouterr()


def test_lote_segue_depois_de_um_item_que_falha(lote, capsys):
    (lote.pasta_kiwix / "wikipedia/teste_pt_top_mini_2026-10.zim").write_bytes(b"adulterado")
    assert lote.main(["instalar", "teste", "outro"]) == 3
    saida = capsys.readouterr()
    assert not lote.zim("teste").exists()
    assert lote.zim("outro").read_bytes() == lote.dados_lote["outro"]
    linhas = linhas_json(saida.out)
    motivo = "O arquivo baixado veio diferente do esperado e foi apagado. Tente de novo."
    assert linhas[-1] == {"etapa": "resumo", "instalados": ["outro"], "falharam": [{"id": "teste", "motivo": motivo}]}
    assert {"etapa": "falhou", "feito": 0, "total": 0, "item": "teste", "n": 1, "de": 2} in linhas
    assert saida.err.strip().splitlines()[-1] == f"1 de 2 itens não foi instalado. Teste: {motivo}"


def test_lote_sem_kiwix_segue_para_o_proximo_item(lote, monkeypatch, capsys):
    """No internet or Kiwix down: each reading fails with a reason, and the programs after it still go on."""
    with socket.socket() as fechado:
        fechado.bind(("127.0.0.1", 0))
        porta = fechado.getsockname()[1]
    monkeypatch.setattr(lote, "KIWIX", f"http://127.0.0.1:{porta}")
    programas = {"id": "programas-a", "tipo": "pacote", "pacote": "tabula-extras-a", "nome": "A", "tamanho": 1}
    itens = [*lote.itens_lote, programas]
    monkeypatch.setattr(lote, "catalogo", lambda: itens)
    monkeypatch.setattr(lote, "pacote_instalado", lambda _p: False)
    tentados = []
    monkeypatch.setattr(lote, "atualizar_lista", lambda: None)
    monkeypatch.setattr(lote, "instalar_pacote", lambda i, atualizar=True: tentados.append(i["id"]))
    assert lote.main(["instalar", "teste", "outro", "programas-a"]) == 3
    saida = capsys.readouterr()
    motivo = "Não foi possível falar com o servidor do Kiwix. Confira a internet e tente de novo."
    assert linhas_json(saida.out)[-1] == {
        "etapa": "resumo",
        "instalados": ["programas-a"],
        "falharam": [{"id": "teste", "motivo": motivo}, {"id": "outro", "motivo": motivo}],
    }
    assert tentados == ["programas-a"]
    assert saida.err.strip().splitlines()[-1] == f"2 de 3 itens não foram instalados. Teste: {motivo} Outro: {motivo}"


def test_um_so_item_sem_kiwix_recusa_com_o_motivo(tc, monkeypatch, capsys):
    monkeypatch.setattr(tc.os, "geteuid", lambda: 0)
    monkeypatch.setattr(tc.os, "umask", lambda _m: 0o022)
    monkeypatch.setattr(tc, "catalogo", lambda: [item_zim(b"zim")])

    def falha(*_a, **_kw):
        raise tc.urllib.error.HTTPError("http://kiwix", 503, "Service Unavailable", {}, None)

    monkeypatch.setattr(tc, "abrir_url", falha)
    assert tc.main(["instalar", "teste"]) == 3
    assert capsys.readouterr().err.strip().splitlines()[-1] == (
        "Não foi possível falar com o servidor do Kiwix. Confira a internet e tente de novo."
    )


def test_lote_erro_inesperado_num_item_nao_perde_os_outros(lote, monkeypatch, capsys):
    """kiwix-manage failing on the first reading: noted with where to look, the second one still installs."""
    chamadas = []

    def biblioteca(sem=None):
        chamadas.append(sem)
        if len(chamadas) == 1:
            raise lote.subprocess.CalledProcessError(1, ["kiwix-manage"])

    monkeypatch.setattr(lote, "atualizar_biblioteca", biblioteca)
    assert lote.main(["instalar", "teste", "outro"]) == 3
    resumo = linhas_json(capsys.readouterr().out)[-1]
    assert resumo["instalados"] == ["outro"]
    assert [f["id"] for f in resumo["falharam"]] == ["teste"]
    assert "/var/log/tabula/conteudo.log" in resumo["falharam"][0]["motivo"]


def test_lote_ja_instalado_com_o_disco_cheio(lote, monkeypatch, capsys):
    """Nothing left to install: no room is needed, even on a full disk."""
    for id_, dados in lote.dados_lote.items():
        lote.zim(id_).parent.mkdir(parents=True, exist_ok=True)
        lote.zim(id_).write_bytes(dados)
    monkeypatch.setattr(lote, "espaco_livre", lambda _p: 10 * 1024 * 1024)
    assert lote.main(["instalar", "teste", "outro"]) == 0
    assert linhas_json(capsys.readouterr().out) == [
        {"etapa": "resumo", "instalados": ["teste", "outro"], "falharam": []}
    ]


def test_lote_nome_desconhecido_recusa_tudo(lote, capsys):
    assert lote.main(["instalar", "outro", "nao-existe"]) == 3
    assert baixados() == []
    assert "nao-existe" in capsys.readouterr().err


def test_um_so_item_mantem_a_saida_de_antes(lote, capsys):
    assert lote.main(["instalar", "teste"]) == 0
    linhas = linhas_json(capsys.readouterr().out)
    assert all(set(linha) == {"etapa", "feito", "total"} for linha in linhas)
    assert linhas[-1] == {"etapa": "pronto", "feito": 0, "total": 0}


@pytest.mark.parametrize("lista_ok", [True, False])
def test_lote_de_programas_consulta_a_lista_uma_vez(tc, monkeypatch, capsys, lista_ok):
    monkeypatch.setattr(tc.os, "geteuid", lambda: 0)
    monkeypatch.setattr(tc.os, "umask", lambda _m: 0o022)
    itens = [
        {"id": f"programas-{n}", "tipo": "pacote", "pacote": f"tabula-extras-{n}", "nome": n, "tamanho": 1}
        for n in ("a", "b")
    ]
    monkeypatch.setattr(tc, "catalogo", lambda: itens)
    monkeypatch.setattr(tc, "pacote_instalado", lambda _p: False)
    chamadas = []

    def apt(argumentos):
        chamadas.append(argumentos)
        if argumentos == ["update"] and not lista_ok:
            raise tc.Recusado("A instalação não terminou.")

    class Resultado:
        returncode = 0
        stdout = "tabula-extras-a:\n  Candidate: 1.0\n"

    monkeypatch.setattr(tc, "apt", apt)
    monkeypatch.setattr(tc.subprocess, "run", lambda *_a, **_kw: Resultado())
    codigo = tc.main(["instalar", "programas-a", "programas-b"])
    resumo = linhas_json(capsys.readouterr().out)[-1]
    if lista_ok:
        assert codigo == 0
        assert chamadas == [
            ["update"],
            ["install", "--no-install-recommends", "tabula-extras-a"],
            ["install", "--no-install-recommends", "tabula-extras-b"],
        ]
        assert resumo["instalados"] == ["programas-a", "programas-b"]
    else:
        assert codigo == 3
        assert chamadas == [["update"]], "not tried again for the second group"
        assert [f["id"] for f in resumo["falharam"]] == ["programas-a", "programas-b"]
        motivos = {f["motivo"] for f in resumo["falharam"]}
        assert motivos == {"Não foi possível consultar a lista de programas. Confira a internet e tente de novo."}


def test_lote_com_a_central_fechada_nao_comeca_outro_item(lote, monkeypatch, capsys):
    """stdout breaks (the Central was closed): the item in hand ends, the next one never starts."""

    class Fechado(io.StringIO):
        def write(self, _texto):
            raise BrokenPipeError

    monkeypatch.setattr(sys, "stdout", Fechado())
    assert lote.main(["instalar", "teste", "outro"]) == 3
    assert lote.zim("teste").read_bytes() == lote.dados_lote["teste"]
    assert not lote.zim("outro").exists()
    assert baixados() == ["/wikipedia/teste_pt_top_mini_2026-10.zim"]
    assert "Outro: A instalação parou antes deste item" in capsys.readouterr().err
