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


TECLADO = "teclado onboard=sim rodando=nao greeter=/usr/share/onboard/layouts/Compact.onboard"
VOZ = "repositorio-voz fonte=sim fixacao=sim"
# What autoteste-traducao.py prints when Tabula's pt_BR corrections reach the session.
TRADUCAO = "traducao menu=link LANGUAGE=- LC_ALL=- LC_MESSAGES=-"
TEXTO_TABULA = "Tabula's pt_BR text in the session"
# What autoteste prints for an Xfce session with no accessibility feature on.
VISUAL_XFCE = 'acessibilidade-visual tema=Tabula gtk-theme=- dpi=96 cursor=0 xfwm4=Tabula fonte="Inter 10"'


def acessibilidade_lines(ativos: str, conta: str, visual: str, leitor: str = "orca=nao") -> list[str]:
    """autoteste's accessibility lines, in its order. With `leitor` "orca=sim" the screen reader and the
    on-screen keyboard are on."""
    ligados = leitor == "orca=sim"
    return [
        f"acessibilidade ativos={ativos} conta={conta} tela-de-entrada=nenhum",
        visual,
        "fala processos=" + ("3" if ligados else "0"),
        f"leitor {leitor} voz=leticia padrao=sim modulos=" + ("dummy,espeak-ng,rhvoice" if ligados else "nenhum"),
        TECLADO.replace("rodando=nao", "rodando=sim") if ligados else TECLADO,
        VOZ,
    ]


def escola_report() -> list[str]:
    linha = _linha()
    return [
        "inicio sessao=infantil alvo=tabula-lancador",
        "sessao-ok alvo=tabula-lancador segundos=35",
        "ambiente XDG_CONFIG_DIRS=padrao",
        "locale LANG=pt_BR.UTF-8 sessao=pt_BR.UTF-8",
        TRADUCAO,
        "memoria total=1967 usada=820 disponivel=1012",
        "swap total=0 usada=0",
        "processo rss-kb=180000 nome=tabula-lancador",
        *acessibilidade_lines(
            "contraste",
            "contraste",
            "acessibilidade-visual tema=HighContrast gtk-theme=HighContrast dpi=96 cursor=0"
            ' xfwm4=Tabula-AltoContraste fonte="Inter 10"',
        ),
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
        " semfiltro=nenhuma tempo=nenhum acessibilidade=criancas:contraste",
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
        TRADUCAO,
        "memoria total=1967 usada=880 disponivel=950",
        "swap total=0 usada=0",
        "processo rss-kb=180000 nome=tabula-lancador",
        "processo rss-kb=40000 nome=timekprc",
        *acessibilidade_lines("nenhum", "nenhum", VISUAL_XFCE),
        "bloqueio-tela nenhum",
        "nome tabula-casa-01",
        "modo casa contas infantil,",
        "laboratorio nenhum",
        "filtro Filtro ligado para as contas: criancas. Sites bloqueados: 0. Sites liberados: 0.",
        "filtro-sonda criancas=filtrado root=livre",
        "tempo modo=casa servico=ativo limites=criancas:15, console=criancas, cliente=sim",
        "veyon Veyon desligado neste computador.",
        "veyon-servico inativo chave=nao",
        f"central modo=casa contas=infantil laboratorio=nenhum filtro=ligado veyon=desligado linha={linha}"
        " semfiltro=nenhuma tempo=criancas:15 acessibilidade=nenhuma",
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
    lab_test = _modules()[1]
    nome, outro_nome = lab_test.nome_pc(modo), lab_test.nome_pc("casa" if modo == "escola" else "escola")
    return [
        ("infantil session started", "sessao-ok", None),
        ("infantil session started", "sessao-ok", "sessao-ok alvo=xfce4-panel segundos=35"),
        (f"named {nome}", "nome ", "nome tabula"),
        # The other mode's name: a home stick that still names a lab, or the reverse.
        (f"named {nome}", "nome ", f"nome {outro_nome}"),
        # What a lab install showed while live-build's own hook reset the image to C.UTF-8.
        ("system and session in pt_BR.UTF-8", "locale ", "locale LANG=C.UTF-8 sessao=C.UTF-8"),
        ("system and session in pt_BR.UTF-8", "locale ", "locale LANG=C.UTF-8 sessao=pt_BR.UTF-8"),
        ("system and session in pt_BR.UTF-8", "locale ", "locale LANG=pt_BR.UTF-8 sessao=nenhum"),
        ("system and session in pt_BR.UTF-8", "locale ", "locale LANG=nenhum sessao=pt_BR.UTF-8"),
        ("system and session in pt_BR.UTF-8", "locale ", None),
        # A LANGUAGE (or LANG=pt_BR.utf8) that skips Tabula's corrections.
        (TEXTO_TABULA, "traducao ", "traducao menu=ligacao LANGUAGE=pt_BR:pt LC_ALL=- LC_MESSAGES=-"),
        (TEXTO_TABULA, "traducao ", "traducao menu=ingles LANGUAGE=- LC_ALL=C LC_MESSAGES=-"),
        (TEXTO_TABULA, "traducao ", "traducao menu=sem-locale LANGUAGE=- LC_ALL=- LC_MESSAGES=-"),
        (TEXTO_TABULA, "traducao ", None),
        ("only one screen locker", "bloqueio-tela", "bloqueio-tela light-locker,xfce4-screensaver,"),
        ("web filter on", "filtro Filtro", "filtro Filtro desligado (para todas as contas)."),
        ("web filter on", "filtro Filtro", "filtro Filtro ligado para as contas: alunos-medio."),
        ("the filter answers for the kid account", "filtro-sonda", None),
        ("the filter answers for the kid account", "filtro-sonda", "filtro-sonda criancas=livre root=livre"),
        ("the filter answers for the kid account", "filtro-sonda", "filtro-sonda criancas=sem-lista root=livre"),
        ("the filter answers for the kid account", "filtro-sonda", "filtro-sonda criancas=filtrado root=filtrado"),
        (
            f"follows Tabula's repository, suite {linha}",
            "repositorio ",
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
        # The Central before accessibility: no acessibilidade= field.
        (
            "School Center sees home-mode choices",
            "central ",
            central + " semfiltro=nenhuma tempo=" + ("nenhum" if modo == "escola" else "criancas:15"),
        ),
        ("accessibility as saved", "acessibilidade ", None),
        ("accessibility as saved", "acessibilidade-visual", None),
        ("accessibility as saved", "leitor ", "leitor orca=sim voz=leticia padrao=sim modulos=espeak-ng,rhvoice"),
        ("accessibility as saved", "leitor ", "leitor orca=nao voz=ausente padrao=sim modulos=nenhum"),
        ("accessibility as saved", "leitor ", "leitor orca=nao voz=leticia padrao=nao modulos=nenhum"),
        ("accessibility as saved", "leitor ", None),
        ("accessibility as saved", "fala ", "fala processos=3"),
        ("accessibility as saved", "fala ", None),
        ("accessibility as saved", "teclado ", TECLADO.replace("onboard=sim", "onboard=nao")),
        ("accessibility as saved", "teclado ", TECLADO.replace("rodando=nao", "rodando=sim")),
        ("accessibility as saved", "teclado ", TECLADO.replace("Compact.onboard", "Small.onboard")),
        (
            "accessibility as saved",
            "teclado ",
            TECLADO.replace("greeter=/usr/share/onboard/layouts/Compact.onboard", "greeter=-"),
        ),
        ("accessibility as saved", "repositorio-voz", "repositorio-voz fonte=sim fixacao=nao"),
        ("accessibility as saved", "repositorio-voz", "repositorio-voz fonte=nao fixacao=sim"),
        ("accessibility as saved", "repositorio-voz", None),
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
    (
        "School Center sees home-mode choices",
        "central ",
        central_line("escola") + " semfiltro=nenhuma tempo=nenhum acessibilidade=nenhuma",
    ),
    # High contrast saved for the kid must reach the Infantil session after the lab reset.
    (
        "accessibility as saved",
        "acessibilidade ",
        "acessibilidade ativos=contraste conta=nenhum tela-de-entrada=nenhum",
    ),
    (
        "accessibility as saved",
        "acessibilidade ",
        "acessibilidade ativos=nenhum conta=contraste tela-de-entrada=nenhum",
    ),
    (
        "accessibility as saved",
        "acessibilidade ",
        "acessibilidade ativos=leitor,contraste conta=contraste tela-de-entrada=nenhum",
    ),
    (
        "accessibility as saved",
        "acessibilidade ",
        "acessibilidade ativos=contraste conta=contraste tela-de-entrada=ausente",
    ),
    (
        "accessibility as saved",
        "acessibilidade-visual",
        "acessibilidade-visual tema=HighContrast gtk-theme=- dpi=96 cursor=0 xfwm4=Tabula-AltoContraste"
        ' fonte="Inter 10"',
    ),
    (
        "accessibility as saved",
        "acessibilidade-visual",
        'acessibilidade-visual tema=HighContrast gtk-theme=HighContrast dpi=96 cursor=0 xfwm4=Tabula fonte="Inter 10"',
    ),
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
    (
        "School Center sees home-mode choices",
        "central ",
        central_line("casa") + " semfiltro=nenhuma tempo=criancas:15 acessibilidade=criancas:contraste",
    ),
    (
        "accessibility as saved",
        "acessibilidade ",
        "acessibilidade ativos=contraste conta=contraste tela-de-entrada=nenhum",
    ),
    ("accessibility as saved", "acessibilidade-visual", VISUAL_XFCE.replace("gtk-theme=-", "gtk-theme=HighContrast")),
    (
        "accessibility as saved",
        "acessibilidade-visual",
        VISUAL_XFCE.replace("xfwm4=Tabula", "xfwm4=Tabula-AltoContraste"),
    ),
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
    sufixo = " semfiltro=nenhuma tempo=nenhum acessibilidade=criancas:contraste"
    report = [r.removesuffix(sufixo) if r.startswith("central ") else r for r in report]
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
    # Xfce sessions get high contrast from the settings daemon, not from GTK_THEME.
    visual = next(r for r in report if r.startswith("acessibilidade-visual"))
    assert lab_test.checks(report, "medio", "escola")["accessibility as saved"] is False
    report = mutate(report, "acessibilidade-visual", visual.replace("gtk-theme=HighContrast", "gtk-theme=-"))
    result = lab_test.checks(report, "medio", "escola")
    assert all(result.values()), [name for name, ok in result.items() if not ok]
    result = lab_test.checks(mutate(report, "ambiente", "ambiente XDG_CONFIG_DIRS=padrao"), "medio", "escola")
    assert result["no screen lock for the shared account"] is False


ROOT = Path(__file__).resolve().parents[2]
AUTOTESTE = ROOT / "packages/tabula-base/files/usr/libexec/tabula-base/autoteste"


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
        TRADUCAO,
        "memoria total=1967 usada=700 disponivel=1100",
        "processo rss-kb=300000 nome=firefox-esr",
        *acessibilidade_lines("nenhum", "nenhum", VISUAL_XFCE),
        "bloqueio-tela nenhum",
        "nome tabula",
        "filtro Filtro ligado para as contas: nenhuma. Sites bloqueados: 0. Sites liberados: 0.",
        "filtro-sonda root=livre",
        "tempo modo=nenhum servico=inativo limites=nenhum console=nenhum cliente=nao",
        "central modo=nenhum contas=nenhuma laboratorio=nenhum filtro=ligado veyon=desligado linha=nenhuma"
        " semfiltro=nenhuma tempo=nenhum acessibilidade=nenhuma",
        "repositorio nenhum",
        "unidade-falhou algo-sem-relacao.service",
        "fim",
    ]


def test_live_report_passes():
    assert _modules()[0].check_filter_and_time_live(live_report()) == []


def test_live_report_in_pt_br():
    assert _modules()[0].check_locale(live_report()) == []


def test_live_report_gets_tabula_text():
    assert _modules()[0].check_traducao(live_report()) == []


@pytest.mark.parametrize(
    "new",
    [
        None,
        "traducao menu=ligacao LANGUAGE=pt_BR:pt LC_ALL=- LC_MESSAGES=-",
        "traducao menu=outro LANGUAGE=- LC_ALL=- LC_MESSAGES=-",
        "traducao LANGUAGE=- LC_ALL=- LC_MESSAGES=-",
    ],
)
def test_live_report_traducao_mutation_fails(new):
    erros = _modules()[0].check_traducao(mutate(live_report(), "traducao ", new))
    assert len(erros) == 1
    if new and "pt_BR:pt" in new:
        assert "LANGUAGE=pt_BR:pt" in erros[0]


PROBE_TRADUCAO = ROOT / "packages/tabula-base/files/usr/libexec/tabula-base/autoteste-traducao.py"


def probe_traducao(tmp_path: Path, ambiente: dict[str, str] | None, **env: str) -> str:
    """Runs autoteste-traducao.py on a fake /proc/PID/environ (None: no file), with autoteste's LC_ALL=C."""
    environ = tmp_path / "environ"
    if ambiente is not None:
        environ.write_bytes(b"".join(f"{k}={v}".encode() + b"\0" for k, v in ambiente.items()))
    proc = subprocess.run(
        [sys.executable, "-I", str(PROBE_TRADUCAO), str(environ)],
        capture_output=True,
        text=True,
        check=True,
        env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", **env},
    )
    assert proc.stderr == ""
    return proc.stdout


def test_autoteste_runs_the_translation_probe():
    """autoteste asks with the session's own environment, after the locale line."""
    texto = AUTOTESTE.read_text(encoding="utf-8")
    chamada = 'python3 -I /usr/libexec/tabula-base/autoteste-traducao.py "/proc/$pid/environ"'
    assert chamada in texto
    assert texto.index('say "locale ') < texto.index(chamada)


def test_probe_traducao_reports_the_variables(tmp_path):
    """The line names what the session set besides LANG; autoteste's own LC_ALL=C does not leak in."""
    saida = probe_traducao(
        tmp_path, {"LANG": "pt_BR.UTF-8", "LANGUAGE": "pt_BR:pt", "LC_MESSAGES": "pt_BR.utf8", "HOME": "/x"}
    )
    assert saida.endswith(" LANGUAGE=pt_BR:pt LC_ALL=- LC_MESSAGES=pt_BR.utf8\n"), saida
    assert saida.startswith("traducao menu=")


def test_probe_traducao_english_session(tmp_path):
    """C.UTF-8 exists everywhere: the menu item stays in English."""
    assert probe_traducao(tmp_path, {"LANG": "C.UTF-8"}) == "traducao menu=ingles LANGUAGE=- LC_ALL=- LC_MESSAGES=-\n"


def test_probe_traducao_no_environ(tmp_path):
    """An unreadable environ gives the C locale's answer, and still one line."""
    assert probe_traducao(tmp_path, None) == "traducao menu=ingles LANGUAGE=- LC_ALL=- LC_MESSAGES=-\n"


def test_probe_traducao_locale_not_installed(tmp_path):
    assert probe_traducao(tmp_path, {"LANG": "xx_YY.UTF-8"}).startswith("traducao menu=sem-locale ")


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
    "browser.newtabpage.activity-stream.feeds.topsites,xpinstall.enabled,services.sync.engine.addons,"
    "browser.ipProtection.enabled,network.proxy.type,network.proxy.http,network.proxy.ssl,network.proxy.socks,"
    "network.proxy.autoconfig_url,extensions.htmlaboutaddons.recommendations.enabled,extensions.getAddons.showPane"
)
INICIO = "file:///usr/share/tabula/inicio"
HOMEPAGE = "browser.startup.homepage"


VLIBRAS = " vlibras=7.0.0 vlibras-barra=sim"


def firefox_report() -> list[str]:
    fim = " about-config=nao politicas=ativas privativa=sim" + VLIBRAS
    return [
        f"firefox conta=alunos-fundamental inicio={INICIO}/fundamental.html travadas={TRAVADAS},{HOMEPAGE}{fim}",
        f"firefox conta=alunos-medio inicio={INICIO}/medio.html travadas={TRAVADAS},{HOMEPAGE}{fim}",
        f"firefox conta=criancas inicio=padrao travadas={TRAVADAS}{fim}",
        "firefox conta=tabula-autoteste-adulto inicio=padrao travadas=nenhuma about-config=sim politicas=ativas"
        " privativa=sim" + VLIBRAS,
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
            " politicas=ativas privativa=sim" + VLIBRAS,
        ),
        (None, "firefox falha conta=alunos-medio motivo=TimeoutError"),
        ("firefox conta=alunos-medio", None),
        (
            "firefox conta=alunos-medio",
            f"firefox conta=alunos-medio inicio={INICIO}/medio.html travadas={TRAVADAS}"
            " about-config=nao politicas=ativas privativa=sim" + VLIBRAS,
        ),
        (
            "firefox conta=criancas",
            "firefox conta=criancas inicio=padrao travadas=general.aboutConfig.enable"
            " about-config=nao politicas=ativas privativa=sim" + VLIBRAS,
        ),
        (
            # Add-ons and the proxy left open: the 0.2 locks only.
            "firefox conta=alunos-fundamental",
            f"firefox conta=alunos-fundamental inicio={INICIO}/fundamental.html travadas="
            + TRAVADAS.split(",xpinstall.enabled")[0]
            + f",{HOMEPAGE} about-config=nao politicas=ativas privativa=sim"
            + VLIBRAS,
        ),
        (
            "firefox conta=criancas",
            "firefox conta=criancas inicio=padrao travadas=" + TRAVADAS + " about-config=nao"
            " politicas=status-0 privativa=sim" + VLIBRAS,
        ),
        (
            "firefox conta=tabula-autoteste-adulto",
            "firefox conta=tabula-autoteste-adulto inicio=padrao"
            " travadas=general.aboutConfig.enable about-config=nao politicas=ativas privativa=sim" + VLIBRAS,
        ),
        (
            "firefox conta=tabula-autoteste-adulto",
            "firefox conta=tabula-autoteste-adulto inicio=padrao"
            " travadas=nenhuma about-config=sim politicas=ativas privativa=nao" + VLIBRAS,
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


@pytest.mark.parametrize(
    "vlibras",
    [
        " vlibras=ausente vlibras-barra=nao",
        " vlibras=desligado vlibras-barra=sim",
        " vlibras=erro vlibras-barra=nao",
        " vlibras=7.0.0 vlibras-barra=nao",
        " vlibras=6.9.0 vlibras-barra=sim",
        "",
    ],
)
@pytest.mark.parametrize("conta", ["criancas", "tabula-autoteste-adulto"])
def test_firefox_vlibras_mutation_fails(conta, vlibras):
    report = [r.replace(VLIBRAS, vlibras) if r.startswith(f"firefox conta={conta} ") else r for r in firefox_report()]
    assert _modules()[0].check_firefox(report)


def test_firefox_vlibras_version_is_the_lock():
    """The expected version comes from tabula-vlibras's lock file."""
    lock = Path(__file__).resolve().parents[2] / "packages/tabula-vlibras/vlibras.lock"
    linhas = [linha for linha in lock.read_text(encoding="utf-8").splitlines() if linha and not linha.startswith("#")]
    assert _modules()[0].vlibras_version() == linhas[0].split()[1]
    assert VLIBRAS == f" vlibras={linhas[0].split()[1]} vlibras-barra=sim"


# Accessibility (check_acessibilidade): the live report above has nothing on.
TODOS = ("leitor", "teclado", "contraste", "texto-grande", "dislexia")
VISUAL_TODOS_XFCE = (
    "acessibilidade-visual tema=HighContrast gtk-theme=- dpi=120 cursor=48 xfwm4=Tabula-AltoContraste"
    ' fonte="OpenDyslexic 10"'
)
# Infantil has no settings daemon, but xfconf still shows the overlays' values.
VISUAL_TODOS_INFANTIL = VISUAL_TODOS_XFCE.replace("gtk-theme=-", "gtk-theme=HighContrast")


def acessivel_report(session: str) -> list[str]:
    """A live boot with every feature on (tabula.acessibilidade=leitor,teclado,contraste,texto-grande,dislexia)."""
    visual = VISUAL_TODOS_INFANTIL if session == "infantil" else VISUAL_TODOS_XFCE
    linhas = acessibilidade_lines(",".join(TODOS), "nenhum", visual, leitor="orca=sim")
    report = [r for r in live_report() if not r.startswith(tuple(linha.split()[0] + " " for linha in linhas))]
    i = report.index("bloqueio-tela nenhum")
    return report[:i] + linhas + report[i:]


def test_acessibilidade_live_nothing_on():
    assert _modules()[0].check_acessibilidade(live_report(), "adulto", ()) == []


@pytest.mark.parametrize("session", ["fundamental", "infantil"])
def test_acessibilidade_everything_on(session):
    assert _modules()[0].check_acessibilidade(acessivel_report(session), session, TODOS) == []


def test_acessibilidade_lab_infantil_contrast():
    boot_test = _modules()[0]
    assert boot_test.check_acessibilidade(escola_report(), "infantil", ("contraste",), ("contraste",)) == []
    assert boot_test.check_acessibilidade(escola_report(), "infantil", ("contraste",))
    assert boot_test.check_acessibilidade(escola_report(), "infantil", ())


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("acessibilidade ", None),
        ("acessibilidade ", "acessibilidade ativos=leitor conta=nenhum tela-de-entrada=nenhum"),
        ("acessibilidade ", "acessibilidade ativos=nenhum conta=nenhum tela-de-entrada=leitor"),
        ("acessibilidade ", "acessibilidade ativos=nenhum conta=nenhum tela-de-entrada=ausente"),
        ("acessibilidade-visual", None),
        ("acessibilidade-visual", VISUAL_XFCE.replace("tema=Tabula", "tema=HighContrast")),
        ("acessibilidade-visual", VISUAL_XFCE.replace("dpi=96", "dpi=120")),
        ("acessibilidade-visual", VISUAL_XFCE.replace("dpi=96", "dpi=-")),
        ("acessibilidade-visual", VISUAL_XFCE.replace("cursor=0", "cursor=48")),
        ("acessibilidade-visual", VISUAL_XFCE.replace("xfwm4=Tabula", "xfwm4=Tabula-AltoContraste")),
        ("acessibilidade-visual", VISUAL_XFCE.replace('"Inter 10"', '"OpenDyslexic 10"')),
        ("acessibilidade-visual", VISUAL_XFCE.replace("gtk-theme=-", "gtk-theme=HighContrast")),
        ("leitor ", "leitor orca=sim voz=leticia padrao=sim modulos=espeak-ng,rhvoice"),
        ("leitor ", "leitor orca=nao voz=ausente padrao=sim modulos=nenhum"),
        ("leitor ", "leitor orca=nao voz=leticia padrao=nao modulos=nenhum"),
        ("fala ", "fala processos=3"),
        ("fala ", None),
        ("teclado ", TECLADO.replace("onboard=sim", "onboard=nao")),
        ("teclado ", TECLADO.replace("rodando=nao", "rodando=sim")),
        ("teclado ", TECLADO.replace("Compact.onboard", "Small.onboard")),
        ("repositorio-voz", "repositorio-voz fonte=sim fixacao=nao"),
        ("repositorio-voz", None),
    ],
)
def test_acessibilidade_live_mutation_fails(old, new):
    assert _modules()[0].check_acessibilidade(mutate(live_report(), old, new), "adulto", ())


@pytest.mark.parametrize(
    ("old", "new"),
    [
        (
            "acessibilidade ",
            "acessibilidade ativos=leitor,teclado,contraste,texto-grande conta=nenhum tela-de-entrada=nenhum",
        ),
        ("acessibilidade-visual", VISUAL_TODOS_XFCE.replace("tema=HighContrast", "tema=Tabula")),
        ("acessibilidade-visual", VISUAL_TODOS_XFCE.replace("dpi=120", "dpi=96")),
        ("acessibilidade-visual", VISUAL_TODOS_XFCE.replace("cursor=48", "cursor=0")),
        ("acessibilidade-visual", VISUAL_TODOS_XFCE.replace('"OpenDyslexic 10"', '"Inter 10"')),
        ("acessibilidade-visual", VISUAL_TODOS_XFCE.replace("xfwm4=Tabula-AltoContraste", "xfwm4=Tabula")),
        ("leitor ", "leitor orca=nao voz=leticia padrao=sim modulos=nenhum"),
        ("leitor ", "leitor orca=sim voz=leticia padrao=sim modulos=dummy,espeak-ng"),
        ("leitor ", "leitor orca=sim voz=leticia padrao=sim modulos=rhvoice"),
        ("teclado ", TECLADO),
    ],
)
def test_acessibilidade_everything_on_mutation_fails(old, new):
    assert _modules()[0].check_acessibilidade(mutate(acessivel_report("fundamental"), old, new), "fundamental", TODOS)


@pytest.mark.parametrize(
    "new",
    [
        VISUAL_TODOS_INFANTIL.replace("gtk-theme=HighContrast", "gtk-theme=-"),
        VISUAL_TODOS_INFANTIL.replace("xfwm4=Tabula-AltoContraste", "xfwm4=Tabula"),
    ],
)
def test_acessibilidade_infantil_mutation_fails(new):
    report = mutate(acessivel_report("infantil"), "acessibilidade-visual", new)
    assert _modules()[0].check_acessibilidade(report, "infantil", TODOS)


def test_acessibilidade_unknown_feature():
    assert _modules()[0].check_acessibilidade(live_report(), "adulto", ("lupa",))


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("dislexia,leitor", ("leitor", "dislexia")),
        ("leitor,teclado,contraste,texto-grande,dislexia", TODOS),
        ("", ()),
    ],
)
def test_boot_option_acessibilidade(value, expected):
    assert _modules()[0].features(value) == expected


@pytest.mark.parametrize("value", ["lupa", "leitor,leitor", "Leitor", "texto_grande"])
def test_boot_option_acessibilidade_refused(value):
    import argparse

    with pytest.raises(argparse.ArgumentTypeError):
        _modules()[0].features(value)


def autoteste_acessibilidade(tmp_path: Path, **kw) -> list[str]:
    """Runs autoteste's accessibility lines with stub programs, and its files under tmp_path.

    kw: ambiente (the session's environment), conta (the saved file), entrada (the login screen's file, or
    None), xfconf ("canal/propriedade" -> value), processos (lines `pgrep -f` matches), orca, onboard,
    voz (Letícia's folder and module), instalado (onboard installed).
    """
    linhas = AUTOTESTE.read_text(encoding="utf-8").splitlines()
    inicio = next(i for i, linha in enumerate(linhas) if linha.startswith("fala() {"))
    fim = next(i for i, linha in enumerate(linhas) if linha.startswith('say "repositorio-voz'))
    raiz = tmp_path / "raiz"
    trocas = {
        '"/proc/$pid/environ"': str(raiz / "environ"),
        "/etc/tabula/acessibilidade": str(raiz / "contas"),
        "/run/tabula-acessibilidade/tela-de-entrada": str(raiz / "tela-de-entrada"),
        "/usr/share/RHVoice/voices/Leticia-F123": str(raiz / "Leticia-F123"),
        "/usr/lib/speech-dispatcher-modules/sd_rhvoice": str(raiz / "sd_rhvoice"),
        "/etc/speech-dispatcher/clients/tabula-voz.conf": str(
            ROOT / "packages/tabula-acessibilidade/files/etc/speech-dispatcher/clients/tabula-voz.conf"
        ),
        "/etc/lightdm/slick-greeter.conf": str(ROOT / "packages/tabula-tema/greeter/slick-greeter.conf.in"),
        "/etc/apt/sources.list.d/tabula-voz.sources": str(
            ROOT / "packages/tabula-repositorio/files/etc/apt/sources.list.d/tabula-voz.sources"
        ),
        "/etc/apt/preferences.d/tabula-voz.pref": str(
            ROOT / "packages/tabula-repositorio/files/etc/apt/preferences.d/tabula-voz.pref"
        ),
    }
    bloco = "\n".join(linhas[inicio : fim + 1])
    for antes, depois in trocas.items():
        assert antes in bloco, antes
        bloco = bloco.replace(antes, depois)
    (raiz / "contas").mkdir(parents=True)
    ambiente = kw.get("ambiente", {"DISPLAY": ":0", "TABULA_ACESSIBILIDADE": ""})
    (raiz / "environ").write_bytes(b"".join(f"{k}={v}".encode() + b"\0" for k, v in ambiente.items()))
    if kw.get("conta"):
        (raiz / "contas" / "criancas").write_text(kw["conta"], encoding="utf-8")
    if kw.get("entrada") is not None:
        (raiz / "tela-de-entrada").write_text(kw["entrada"], encoding="utf-8")
    if kw.get("voz", True):
        (raiz / "Leticia-F123").mkdir()
        (raiz / "sd_rhvoice").write_text("", encoding="utf-8")
        (raiz / "sd_rhvoice").chmod(0o755)
    xfconf = kw.get("xfconf", {})
    processos = kw.get("processos", [])
    (raiz / "processos").write_text("".join(p + "\n" for p in processos), encoding="utf-8")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    stubs = {
        "tabula-acessibilidade": "exit 0",
        "ps": "echo ' criancas'",
        "id": "echo 1001",
        # runuser -u USER -- CMD...: runs CMD.
        "runuser": 'shift 3; exec "$@"',
        "timeout": 'shift; exec "$@"',
        "xfconf-query": 'case "$2/$4" in\n'
        + "".join(f'    "{k}") echo "{v}" ;;\n' for k, v in xfconf.items())
        + '    *) echo "Property $4 does not exist on channel $2" >&2; exit 1 ;;\nesac',
        # pgrep -c -f RE: counts the fake process lines; pgrep -u U -x NAME / -x NAME: the fake programs.
        "pgrep": f"""case "$1" in
    -c) n=$(grep -cE "$3" {raiz / "processos"}); echo "$n"; [ "$n" -gt 0 ] ;;
    -u) [ "$4" = orca ] && [ {"1" if kw.get("orca") else "0"} = 1 ] ;;
    -x) [ "$2" = onboard ] && [ {"1" if kw.get("onboard") else "0"} = 1 ] ;;
    *) exit 3 ;;
esac""",
        "spd-say": "printf 'OUTPUT MODULES\\nespeak-ng\\nrhvoice\\ndummy\\n'",
    }
    if kw.get("instalado", True):
        stubs["onboard"] = "exit 0"
    for nome, corpo in stubs.items():
        (bin_dir / nome).write_text(f"#!/bin/sh\n{corpo}\n", encoding="utf-8")
        (bin_dir / nome).chmod(0o755)
    proc = subprocess.run(
        ["sh", "-c", 'pid=123\nsay() { echo "$*"; }\n' + bloco],
        capture_output=True,
        text=True,
        check=True,
        env={"PATH": f"{bin_dir}:/usr/bin:/bin", "LC_ALL": "C"},
    )
    return proc.stdout.splitlines()


XFCONF_NORMAL = {
    "xsettings//Net/ThemeName": "Tabula",
    "xsettings//Xft/DPI": "96",
    "xsettings//Gtk/CursorThemeSize": "0",
    "xfwm4//general/theme": "Tabula",
    "xsettings//Gtk/FontName": "Inter 10",
}


def test_autoteste_acessibilidade_nothing_on(tmp_path):
    linhas = autoteste_acessibilidade(tmp_path, xfconf=XFCONF_NORMAL, entrada="LEITOR=nao\nTECLADO=nao\n")
    assert linhas == acessibilidade_lines("nenhum", "nenhum", VISUAL_XFCE)
    report = [r for r in live_report() if r not in linhas]
    report = report[:-1] + linhas + report[-1:]
    assert _modules()[0].check_acessibilidade(report, "adulto", ()) == []


def test_autoteste_acessibilidade_everything_on(tmp_path):
    linhas = autoteste_acessibilidade(
        tmp_path,
        ambiente={"DISPLAY": ":0", "TABULA_ACESSIBILIDADE": " ".join(TODOS), "GTK_THEME": "HighContrast"},
        conta="# comentário\nLEITOR=sim\nTECLADO=nao\nCONTRASTE=sim\nTEXTO_GRANDE=sim\nDISLEXIA=sim\n",
        entrada="LEITOR=sim\nTECLADO=sim\n",
        xfconf={
            "xsettings//Net/ThemeName": "HighContrast",
            "xsettings//Xft/DPI": "120",
            "xsettings//Gtk/CursorThemeSize": "48",
            "xfwm4//general/theme": "Tabula-AltoContraste",
            "xsettings//Gtk/FontName": "OpenDyslexic 10",
        },
        processos=[
            "/usr/bin/speech-dispatcher -s -t 120",
            "/usr/lib/speech-dispatcher-modules/sd_rhvoice /etc/speech-dispatcher/modules/rhvoice.conf",
            "/usr/lib/speech-dispatcher-modules/sd_espeak-ng /etc/speech-dispatcher/modules/espeak-ng.conf",
            "/usr/bin/python3 /usr/bin/orca --replace",
            "spd-say -O",
        ],
        orca=True,
        onboard=True,
    )
    assert linhas == [
        f"acessibilidade ativos={','.join(TODOS)} conta=leitor,contraste,texto-grande,dislexia"
        " tela-de-entrada=leitor,teclado",
        VISUAL_TODOS_INFANTIL,
        "fala processos=3",
        "leitor orca=sim voz=leticia padrao=sim modulos=espeak-ng,rhvoice,dummy",
        TECLADO.replace("rodando=nao", "rodando=sim"),
        VOZ,
    ]


def test_autoteste_acessibilidade_missing_pieces(tmp_path):
    """No login-screen file, no voice, no Onboard, xfconf unreachable: the lines say so and the checks fail."""
    linhas = autoteste_acessibilidade(tmp_path, voz=False, instalado=False)
    assert linhas == [
        "acessibilidade ativos=nenhum conta=nenhum tela-de-entrada=ausente",
        'acessibilidade-visual tema=- gtk-theme=- dpi=- cursor=- xfwm4=- fonte="-"',
        "fala processos=0",
        "leitor orca=nao voz=ausente padrao=sim modulos=nenhum",
        "teclado onboard=nao rodando=nao greeter=/usr/share/onboard/layouts/Compact.onboard",
        VOZ,
    ]
    report = [r for r in live_report() if not r.startswith(("acessibilidade", "fala ", "leitor ", "teclado "))]
    report = report[:-1] + linhas[:-1] + report[-1:]
    erros = _modules()[0].check_acessibilidade(report, "adulto", ())
    assert len(erros) == 8, erros
