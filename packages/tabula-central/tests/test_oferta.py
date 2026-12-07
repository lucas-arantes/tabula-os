"""The one-time offer of the extras at the adult's first logins (tabula-central --oferta)."""

import json
from pathlib import Path

from tabula_central import estado, oferta

CATALOGO = {
    "itens": [
        {"id": "wikipedia", "tipo": "zim", "nome": "Wikipédia (sem internet)", "tamanho": 1, "perfis": ["adulto"]},
        {"id": "programas-criar", "tipo": "pacote", "pacote": "tabula-extras-criar", "nome": "Criar", "tamanho": 1},
    ]
}


def sistema(raiz: Path, *, wikipedia=False, criar=False) -> Path:
    catalogo = raiz / estado.CONTEUDO_CATALOGO
    catalogo.parent.mkdir(parents=True)
    catalogo.write_text(json.dumps(CATALOGO), encoding="utf-8")
    if wikipedia:
        zim = raiz / estado.CONTEUDO_ZIM / "wikipedia.zim"
        zim.parent.mkdir(parents=True)
        zim.write_text("zim")
    if criar:
        status = raiz / estado.DPKG_STATUS
        status.parent.mkdir(parents=True)
        status.write_text("Package: tabula-extras-criar\nStatus: install ok installed\nVersion: 1\n")
    return raiz


def test_offers_what_is_missing_to_an_administrator(tmp_path):
    raiz = sistema(tmp_path / "raiz", wikipedia=True)
    itens = oferta.a_oferecer(raiz, tmp_path / "casa", {"professor", "sudo"})
    assert [i.id for i in itens] == ["programas-criar"]


def test_not_for_an_account_without_sudo(tmp_path):
    raiz = sistema(tmp_path / "raiz")
    assert oferta.a_oferecer(raiz, tmp_path / "casa", {"alunos-medio", "audio"}) == []


def test_once_per_account(tmp_path):
    raiz = sistema(tmp_path / "raiz")
    casa = tmp_path / "casa"
    assert oferta.a_oferecer(raiz, casa, {"sudo"})
    oferta.marcar(casa)
    assert oferta.a_oferecer(raiz, casa, {"sudo"}) == []


def test_not_in_the_usb_session_nor_when_everything_is_there(tmp_path):
    raiz = sistema(tmp_path / "raiz", wikipedia=True, criar=True)
    assert oferta.a_oferecer(raiz, tmp_path / "casa", {"sudo"}) == []
    raiz2 = sistema(tmp_path / "raiz2")
    (raiz2 / oferta.SESSAO_AO_VIVO).mkdir(parents=True)
    assert oferta.a_oferecer(raiz2, tmp_path / "casa", {"sudo"}) == []


def test_not_without_the_extras_package(tmp_path):
    assert oferta.a_oferecer(tmp_path, tmp_path / "casa", {"sudo"}) == []


def test_no_teacher_group_on_a_home_computer(tmp_path):
    """The teacher's group (modos: escola) is offered in school mode only."""
    professor = {
        "id": "programas-escola",
        "tipo": "pacote",
        "pacote": "tabula-extras-escola",
        "nome": "Para o professor",
        "tamanho": 1,
        "modos": ["escola"],
    }
    raiz = sistema(tmp_path / "raiz", wikipedia=True)
    catalogo = {"itens": [*CATALOGO["itens"], professor]}
    (raiz / estado.CONTEUDO_CATALOGO).write_text(json.dumps(catalogo), encoding="utf-8")
    modo = raiz / estado.MODO
    modo.parent.mkdir(parents=True)
    for valor, esperado in (
        ("escola\n", ["programas-criar", "programas-escola"]),
        ("casa\n", ["programas-criar"]),
    ):
        modo.write_text(valor, encoding="utf-8")
        assert [i.id for i in oferta.a_oferecer(raiz, tmp_path / "casa", {"sudo"})] == esperado


def test_waits_for_the_internet_then_gives_up():
    medidas = iter(["none", "limited", "full"])
    esperas = []
    assert oferta.esperar_internet(medir=lambda: next(medidas), dormir=esperas.append)
    assert esperas == [10, 10]
    esperas.clear()
    assert not oferta.esperar_internet(tentativas=3, medir=lambda: "portal", dormir=esperas.append)
    assert esperas == [10, 10], "no wait after the last try"
