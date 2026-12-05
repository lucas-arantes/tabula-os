"""Checks the VM tests' report checks against canned self-test reports.

The VM tests only run on main and on PRs labelled "iso"; these canned reports
make sure a check that can never pass (or never fail) is caught on every push.
The lines follow packages/tabula-base/files/usr/libexec/tabula-base/autoteste.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest


def _modules():
    """Imports boot_test and lab_test from tests/vm."""
    here = str(Path(__file__).resolve().parent)
    if here not in sys.path:
        sys.path.insert(0, here)
    import boot_test
    import lab_test

    return boot_test, lab_test


def _linha() -> str:
    return _modules()[1].LINHA


def escola_report() -> list[str]:
    linha = _linha()
    return [
        "inicio sessao=infantil alvo=tabula-lancador",
        "sessao-ok alvo=tabula-lancador segundos=35",
        "ambiente XDG_CONFIG_DIRS=padrao",
        "locale LANG=pt_BR.UTF-8 sessao=pt_BR.UTF-8",
        "memoria total=1967 usada=820 disponivel=1012",
        "swap total=0 usada=0",
        "processo rss-kb=180000 nome=tabula-lancador",
        "bloqueio-tela nenhum",
        "nome tabula-lab-01",
        "modo escola contas infantil,",
        "laboratorio criancas,",
        "filtro Filtro ligado para as contas: criancas. Sites bloqueados: 0. Sites liberados: 0.",
        "filtro-sonda criancas=filtrado root=livre",
        "tempo modo=escola servico=inativo limites=nenhum console=nenhum cliente=nao",
        "veyon Computador de aluno (Veyon ligado).",
        "veyon-servico ativo chave=sim",
        f"central modo=escola contas=infantil laboratorio=criancas filtro=ligado veyon=aluno linha={linha}"
        " semfiltro=nenhuma tempo=nenhum",
        f"repositorio suite={linha} chave=sim origem=sim",
        "unidade-falhou algo-sem-relacao.service",
        "fim",
    ]


def casa_report() -> list[str]:
    linha = _linha()
    return [
        "inicio sessao=infantil alvo=tabula-lancador",
        "sessao-ok alvo=tabula-lancador segundos=35",
        "ambiente XDG_CONFIG_DIRS=padrao",
        "locale LANG=pt_BR.UTF-8 sessao=pt_BR.UTF-8",
        "memoria total=1967 usada=880 disponivel=950",
        "swap total=0 usada=0",
        "processo rss-kb=180000 nome=tabula-lancador",
        "processo rss-kb=40000 nome=timekprc",
        "bloqueio-tela nenhum",
        "nome tabula-lab-01",
        "modo casa contas infantil,",
        "laboratorio nenhum",
        "filtro Filtro ligado para as contas: criancas. Sites bloqueados: 0. Sites liberados: 0.",
        "filtro-sonda criancas=filtrado root=livre",
        "tempo modo=casa servico=ativo limites=criancas:15, console=criancas, cliente=sim",
        "veyon Veyon desligado neste computador.",
        "veyon-servico inativo chave=nao",
        f"central modo=casa contas=infantil laboratorio=nenhum filtro=ligado veyon=desligado linha={linha}"
        " semfiltro=nenhuma tempo=criancas:15",
        f"repositorio suite={linha} chave=sim origem=sim",
        "fim",
    ]


def mutate(report: list[str], old: str | None, new: str | None) -> list[str]:
    """Replaces the line starting with `old` by `new`, removes it (new None) or adds `new` before fim (old None)."""
    if old is None:
        return report[:-1] + [new, report[-1]]
    i = next(i for i, r in enumerate(report) if r.startswith(old))
    return report[:i] + ([new] if new is not None else []) + report[i + 1 :]


# Checks in both modes: (check, line to change, what it becomes).
def central_line(modo: str) -> str:
    """The start of the central line in a good report: Veyon is a student PC in school mode and off at home."""
    central = f"central modo={modo} contas=infantil laboratorio={'criancas' if modo == 'escola' else 'nenhum'} "
    return central + f"filtro=ligado veyon={'aluno' if modo == 'escola' else 'desligado'} linha={_linha()}"


def common_mutations(modo: str) -> list[tuple[str, str | None, str | None]]:
    linha = _linha()
    central = central_line(modo)
    # The Veyon role the other mode expects: a home computer that is still a student PC, or the reverse.
    veyon, outro = ("veyon=aluno", "veyon=desligado") if modo == "escola" else ("veyon=desligado", "veyon=aluno")
    return [
        ("infantil session started", "sessao-ok", None),
        ("infantil session started", "sessao-ok", "sessao-ok alvo=xfce4-panel segundos=35"),
        ("named tabula-lab-01", "nome ", "nome tabula"),
        # What a lab install showed while live-build's own hook reset the image to C.UTF-8.
        ("system and session in pt_BR.UTF-8", "locale ", "locale LANG=C.UTF-8 sessao=C.UTF-8"),
        ("system and session in pt_BR.UTF-8", "locale ", "locale LANG=C.UTF-8 sessao=pt_BR.UTF-8"),
        ("system and session in pt_BR.UTF-8", "locale ", "locale LANG=pt_BR.UTF-8 sessao=nenhum"),
        ("system and session in pt_BR.UTF-8", "locale ", "locale LANG=nenhum sessao=pt_BR.UTF-8"),
        ("system and session in pt_BR.UTF-8", "locale ", None),
        ("only one screen locker", "bloqueio-tela", "bloqueio-tela light-locker,xfce4-screensaver,"),
        ("web filter on", "filtro Filtro", "filtro Filtro desligado (para todas as contas)."),
        ("web filter on", "filtro Filtro", "filtro Filtro ligado para as contas: alunos-medio."),
        ("the filter answers for the kid account", "filtro-sonda", None),
        ("the filter answers for the kid account", "filtro-sonda", "filtro-sonda criancas=livre root=livre"),
        ("the filter answers for the kid account", "filtro-sonda", "filtro-sonda criancas=sem-lista root=livre"),
        ("the filter answers for the kid account", "filtro-sonda", "filtro-sonda criancas=filtrado root=filtrado"),
        (
            f"follows Tabula's repository, suite {linha}",
            "repositorio",
            f"repositorio suite={linha} chave=nao origem=sim",
        ),
        ("no filter or screen-time service failed", None, "unidade-falhou tabula-filtro-dns.service"),
        ("no filter or screen-time service failed", None, "unidade-falhou timekpr.service"),
        ("at least 400 MB available", "memoria", "memoria total=1967 usada=1600 disponivel=399"),
        ("at least 400 MB available", "memoria", None),
        ("School Center reads the settings", "central ", central.replace(veyon, outro)),
        ("School Center reads the settings", "central ", None),
        ("School Center sees home-mode choices", "central ", central),
        ("School Center sees home-mode choices", "central ", central + " semfiltro=criancas tempo=nenhum"),
        ("School Center sees home-mode choices", "central ", central + " semfiltro=nenhuma tempo=criancas:60"),
    ]


ESCOLA_MUTATIONS = [
    ("school mode with Infantil", "modo ", "modo casa contas infantil,"),
    ("lab reset on", "laboratorio", None),
    ("lab reset on", "laboratorio", "laboratorio nenhum"),
    ("lab reset on", "laboratorio", "laboratorio alunos-medio,"),
    ("screen time off", "tempo ", "tempo modo=escola servico=ativo limites=nenhum console=nenhum cliente=nao"),
    ("screen time off", "tempo ", "tempo modo=escola servico=inativo limites=criancas:15, console=nenhum cliente=nao"),
    ("Veyon as student PC", "veyon ", "veyon Veyon desligado neste computador."),
    ("Veyon as student PC", "veyon ", "veyon Computador do professor."),
    ("Veyon as student PC", "veyon-servico", "veyon-servico inativo chave=sim"),
    ("Veyon as student PC", "veyon-servico", "veyon-servico ativo chave=nao"),
    ("Veyon as student PC", "veyon-servico", None),
]
CASA_MUTATIONS = [
    ("home mode with Infantil", "modo ", "modo escola contas infantil,"),
    ("no lab reset at home", "laboratorio", "laboratorio criancas,"),
    ("no lab reset at home", "laboratorio", "laboratorio alunos-medio,criancas,"),
    # What autoteste printed for an empty /etc/tabula/laboratorio before it said "nenhum".
    ("no lab reset at home", "laboratorio", "laboratorio "),
    ("screen time on for the kid", "tempo ", None),
    (
        "screen time on for the kid",
        "tempo ",
        "tempo modo=casa servico=ativo limites=criancas:15, console=criancas, cliente=nao",
    ),
    (
        "screen time on for the kid",
        "tempo ",
        "tempo modo=casa servico=inativo limites=criancas:15, console=criancas, cliente=sim",
    ),
    (
        "screen time on for the kid",
        "tempo ",
        "tempo modo=casa servico=ativo limites=criancas:15, console=nenhum cliente=sim",
    ),
    # What a home install from a 0.2 lab stick showed: a student PC trusting the teacher.
    ("Veyon off at home", "veyon ", "veyon Computador de aluno (Veyon ligado)."),
    ("Veyon off at home", "veyon ", "veyon Computador do professor."),
    ("Veyon off at home", "veyon ", None),
    ("Veyon off at home", "veyon-servico", "veyon-servico ativo chave=nao"),
    ("Veyon off at home", "veyon-servico", "veyon-servico inativo chave=sim"),
    ("Veyon off at home", "veyon-servico", None),
]


@pytest.mark.parametrize("modo", ["escola", "casa"])
def test_lab_report_passes(modo):
    report = escola_report() if modo == "escola" else casa_report()
    result = _modules()[1].checks(report, "infantil", modo)
    assert all(result.values()), [name for name, ok in result.items() if not ok]


@pytest.mark.parametrize("modo", ["escola", "casa"])
def test_lab_every_check_can_fail(modo):
    """Each check has at least one mutation (the kid session has no screen-lock settings to check)."""
    report = escola_report() if modo == "escola" else casa_report()
    names = set(_modules()[1].checks(report, "infantil", modo))
    mutated = {m[0] for m in common_mutations(modo) + (ESCOLA_MUTATIONS if modo == "escola" else CASA_MUTATIONS)}
    assert names - mutated == {"no screen lock for the shared account"}
    assert mutated <= names


@pytest.mark.parametrize(
    ("modo", "check", "old", "new"),
    [("escola", *m) for m in common_mutations("escola") + ESCOLA_MUTATIONS]
    + [("casa", *m) for m in common_mutations("casa") + CASA_MUTATIONS],
)
def test_lab_mutation_fails_its_check(modo, check, old, new):
    report = escola_report() if modo == "escola" else casa_report()
    result = _modules()[1].checks(mutate(report, old, new), "infantil", modo)
    assert result[check] is False


def test_lab_central_line_before_the_new_fields():
    """A central line without the semfiltro= and tempo= fields still reads the settings, but does not show the
    home-mode choices."""
    lab_test = _modules()[1]
    report = escola_report()
    report = [r.removesuffix(" semfiltro=nenhuma tempo=nenhum") if r.startswith("central ") else r for r in report]
    result = lab_test.checks(report, "infantil", "escola")
    assert result["School Center reads the settings"] is True
    assert result["School Center sees home-mode choices"] is False


def test_lab_desktop_session_needs_shared_settings():
    lab_test = _modules()[1]
    report = [
        r.replace("tabula-lancador", "xfce4-panel") if r.startswith(("inicio", "sessao-ok")) else r
        for r in escola_report()
    ]
    report = mutate(report, "ambiente", "ambiente XDG_CONFIG_DIRS=/etc/xdg/xdg-tabula-compartilhada:/etc/xdg")
    result = lab_test.checks(report, "medio", "escola")
    assert all(result.values()), [name for name, ok in result.items() if not ok]
    result = lab_test.checks(mutate(report, "ambiente", "ambiente XDG_CONFIG_DIRS=padrao"), "medio", "escola")
    assert result["no screen lock for the shared account"] is False


AUTOTESTE = Path(__file__).resolve().parents[2] / "packages/tabula-base/files/usr/libexec/tabula-base/autoteste"


def autoteste_laboratorio(pasta: Path) -> list[str]:
    """Runs autoteste's lab-reset lines against `pasta` in place of /etc/tabula/laboratorio."""
    linhas = AUTOTESTE.read_text(encoding="utf-8").splitlines()
    inicio = linhas.index("if [ -d /etc/tabula/laboratorio ]; then")
    bloco = "\n".join(linhas[inicio : linhas.index("fi", inicio) + 1]).replace("/etc/tabula/laboratorio", str(pasta))
    proc = subprocess.run(["sh", "-c", 'say() { echo "$*"; }\n' + bloco], capture_output=True, text=True, check=True)
    return proc.stdout.splitlines()


def test_autoteste_lab_line_empty_dir(tmp_path):
    """Home mode leaves /etc/tabula/laboratorio empty: the line says nenhum, and the home-mode check passes."""
    pasta = tmp_path / "laboratorio"
    pasta.mkdir()
    assert autoteste_laboratorio(pasta) == ["laboratorio nenhum"]
    report = [r for r in casa_report() if not r.startswith("laboratorio")]
    report = report[:-1] + autoteste_laboratorio(pasta) + report[-1:]
    result = _modules()[1].checks(report, "infantil", "casa")
    assert result["no lab reset at home"] is True
    assert _modules()[1].checks(report, "infantil", "escola")["lab reset on"] is False


def test_autoteste_lab_line_marked(tmp_path):
    pasta = tmp_path / "laboratorio"
    pasta.mkdir()
    (pasta / "criancas").touch()
    (pasta / "alunos-medio").touch()
    linhas = autoteste_laboratorio(pasta)
    assert len(linhas) == 1
    assert sorted(linhas[0].removeprefix("laboratorio ").split(",")) == ["", "alunos-medio", "criancas"]
    report = [r for r in escola_report() if not r.startswith("laboratorio")]
    report = report[:-1] + linhas + report[-1:]
    assert _modules()[1].checks(report, "infantil", "escola")["lab reset on"] is True
    assert _modules()[1].checks(report, "infantil", "casa")["no lab reset at home"] is False


def test_autoteste_lab_line_no_dir(tmp_path):
    """No directory, no line: home mode still passes."""
    assert autoteste_laboratorio(tmp_path / "laboratorio") == []
    report = [r for r in casa_report() if not r.startswith("laboratorio")]
    assert _modules()[1].checks(report, "infantil", "casa")["no lab reset at home"] is True


def live_report() -> list[str]:
    return [
        "inicio sessao=adulto alvo=xfce4-panel",
        "sessao-ok alvo=xfce4-panel segundos=30",
        "locale LANG=pt_BR.UTF-8 sessao=pt_BR.UTF-8",
        "memoria total=1967 usada=700 disponivel=1100",
        "processo rss-kb=300000 nome=firefox-esr",
        "bloqueio-tela nenhum",
        "nome tabula",
        "filtro Filtro ligado para as contas: nenhuma. Sites bloqueados: 0. Sites liberados: 0.",
        "filtro-sonda root=livre",
        "tempo modo=nenhum servico=inativo limites=nenhum console=nenhum cliente=nao",
        "central modo=nenhum contas=nenhuma laboratorio=nenhum filtro=ligado veyon=desligado linha=nenhuma"
        " semfiltro=nenhuma tempo=nenhum",
        "repositorio nenhum",
        "unidade-falhou algo-sem-relacao.service",
        "fim",
    ]


def test_live_report_passes():
    assert _modules()[0].check_filter_and_time_live(live_report()) == []


def test_live_report_in_pt_br():
    assert _modules()[0].check_locale(live_report()) == []


@pytest.mark.parametrize(
    ("new", "errors"),
    [
        (None, 1),
        ("locale LANG=C.UTF-8 sessao=C.UTF-8", 2),
        ("locale LANG=en_US.UTF-8 sessao=pt_BR.UTF-8", 1),
        ("locale LANG=pt_BR.UTF-8 sessao=C.UTF-8", 1),
        ("locale LANG=pt_BR.UTF-8", 1),
    ],
)
def test_live_report_locale_mutation_fails(new, errors):
    assert len(_modules()[0].check_locale(mutate(live_report(), "locale ", new))) == errors


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("filtro-sonda", None),
        ("filtro-sonda", "filtro-sonda root=filtrado"),
        ("tempo ", None),
        ("tempo ", "tempo modo=nenhum servico=ativo limites=nenhum console=nenhum cliente=nao"),
        ("tempo ", "tempo modo=nenhum servico=inativo limites=nenhum console=nenhum cliente=sim"),
        (None, "processo rss-kb=30000 nome=timekprd"),
        (None, "processo rss-kb=30000 nome=timekprc"),
        (None, "unidade-falhou tabula-filtro.service"),
        (None, "unidade-falhou tabula-tempo.service"),
    ],
)
def test_live_report_mutation_fails(old, new):
    assert _modules()[0].check_filter_and_time_live(mutate(live_report(), old, new))


TRAVADAS = (
    "general.aboutConfig.enable,devtools.chrome.enabled,devtools.debugger.remote-enabled,"
    "browser.newtabpage.activity-stream.feeds.topsites"
)
INICIO = "file:///usr/share/tabula/inicio"
HOMEPAGE = "browser.startup.homepage"


def firefox_report() -> list[str]:
    fim = " about-config=nao politicas=ativas privativa=sim"
    return [
        f"firefox conta=alunos-fundamental inicio={INICIO}/fundamental.html travadas={TRAVADAS},{HOMEPAGE}{fim}",
        f"firefox conta=alunos-medio inicio={INICIO}/medio.html travadas={TRAVADAS},{HOMEPAGE}{fim}",
        f"firefox conta=criancas inicio=padrao travadas={TRAVADAS}{fim}",
        "firefox conta=tabula-autoteste-adulto inicio=padrao travadas=nenhuma about-config=sim politicas=ativas"
        " privativa=sim",
        "firefox fim",
    ]


def test_firefox_report_passes():
    assert _modules()[0].check_firefox(firefox_report()) == []


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("firefox fim", None),
        (
            "firefox conta=criancas",
            "firefox conta=criancas inicio=padrao travadas=" + TRAVADAS + " about-config=sim"
            " politicas=ativas privativa=sim",
        ),
        (None, "firefox falha conta=alunos-medio motivo=TimeoutError"),
        ("firefox conta=alunos-medio", None),
        (
            "firefox conta=alunos-medio",
            f"firefox conta=alunos-medio inicio={INICIO}/medio.html travadas={TRAVADAS}"
            " about-config=nao politicas=ativas privativa=sim",
        ),
        (
            "firefox conta=criancas",
            "firefox conta=criancas inicio=padrao travadas=general.aboutConfig.enable"
            " about-config=nao politicas=ativas privativa=sim",
        ),
        (
            "firefox conta=criancas",
            "firefox conta=criancas inicio=padrao travadas=" + TRAVADAS + " about-config=nao"
            " politicas=status-0 privativa=sim",
        ),
        (
            "firefox conta=tabula-autoteste-adulto",
            "firefox conta=tabula-autoteste-adulto inicio=padrao"
            " travadas=general.aboutConfig.enable about-config=nao politicas=ativas privativa=sim",
        ),
        (
            "firefox conta=tabula-autoteste-adulto",
            "firefox conta=tabula-autoteste-adulto inicio=padrao"
            " travadas=nenhuma about-config=sim politicas=ativas privativa=nao",
        ),
    ],
)
def test_firefox_mutation_fails(old, new):
    assert _modules()[0].check_firefox(mutate(firefox_report(), old, new))


def test_firefox_absent():
    assert _modules()[0].check_firefox(["firefox ausente"])


def autoteste_veyon(tmp_path: Path, estado: str, ativo: bool, chave: bool, privada: bool = False) -> list[str]:
    """Runs autoteste's Veyon lines with stub tabula-veyon and systemctl, and key folders under tmp_path."""
    linhas = AUTOTESTE.read_text(encoding="utf-8").splitlines()
    inicio = linhas.index("if command -v tabula-veyon >/dev/null; then")
    publica = tmp_path / "publica"
    chave_privada = tmp_path / "privada"
    bloco = (
        "\n".join(linhas[inicio : linhas.index("fi", inicio) + 1])
        .replace("/etc/veyon/keys/public/tabula", str(publica))
        .replace("/etc/veyon/keys/private/tabula", str(chave_privada))
    )
    if chave:
        publica.mkdir()
    if privada:
        chave_privada.mkdir()
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "tabula-veyon").write_text(f"#!/bin/sh\necho '{estado}'\n", encoding="utf-8")
    (bin_dir / "systemctl").write_text(f"#!/bin/sh\nexit {0 if ativo else 3}\n", encoding="utf-8")
    for stub in bin_dir.iterdir():
        stub.chmod(0o755)
    proc = subprocess.run(
        ["sh", "-c", 'say() { echo "$*"; }\n' + bloco],
        capture_output=True,
        text=True,
        check=True,
        env={"PATH": f"{bin_dir}:/usr/bin:/bin"},
    )
    return proc.stdout.splitlines()


def com_veyon(report: list[str], linhas: list[str]) -> list[str]:
    report = [r for r in report if not r.startswith(("veyon ", "veyon-servico"))]
    return report[:-1] + linhas + report[-1:]


def test_autoteste_veyon_lines_at_home(tmp_path):
    linhas = autoteste_veyon(tmp_path, "Veyon desligado neste computador.", ativo=False, chave=False)
    assert linhas == ["veyon Veyon desligado neste computador.", "veyon-servico inativo chave=nao"]
    assert _modules()[1].checks(com_veyon(casa_report(), linhas), "infantil", "casa")["Veyon off at home"] is True


def test_autoteste_veyon_lines_student_pc(tmp_path):
    linhas = autoteste_veyon(tmp_path, "Computador de aluno (Veyon ligado).", ativo=True, chave=True)
    assert linhas == ["veyon Computador de aluno (Veyon ligado).", "veyon-servico ativo chave=sim"]
    lab_test = _modules()[1]
    assert lab_test.checks(com_veyon(escola_report(), linhas), "infantil", "escola")["Veyon as student PC"] is True
    assert lab_test.checks(com_veyon(casa_report(), linhas), "infantil", "casa")["Veyon off at home"] is False


def test_autoteste_veyon_key_left_without_marker(tmp_path):
    """A trusted key left behind fails the home check even with the marker gone and the service stopped."""
    linhas = autoteste_veyon(tmp_path, "Veyon desligado neste computador.", ativo=False, chave=True)
    assert linhas[-1] == "veyon-servico inativo chave=sim"
    assert _modules()[1].checks(com_veyon(casa_report(), linhas), "infantil", "casa")["Veyon off at home"] is False


def test_autoteste_veyon_teachers_own_pair_at_home(tmp_path):
    """A former teacher's computer keeps its own key pair at home: that is no trusted key."""
    linhas = autoteste_veyon(tmp_path, "Veyon desligado neste computador.", ativo=False, chave=True, privada=True)
    assert linhas[-1] == "veyon-servico inativo chave=nao"
    assert _modules()[1].checks(com_veyon(casa_report(), linhas), "infantil", "casa")["Veyon off at home"] is True
