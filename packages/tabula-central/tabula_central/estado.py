"""Reads how this computer is set up. Nothing here needs root or changes anything.

Every path is taken relative to a root folder, so the tests can build a fake
system in a temporary folder.
"""

from __future__ import annotations

import datetime as dt
import pwd
import shlex
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

RAIZ = Path("/")

PERFIS = "usr/share/tabula/perfis"
MODO = "etc/tabula/modo"
CONTAS = "etc/tabula/contas"
LABORATORIO = "etc/tabula/laboratorio"
FILTRO_DESLIGADO = "etc/tabula/filtro/desligado"
VEYON = "etc/tabula/veyon"
FONTE_TABULA = "etc/apt/sources.list.d/tabula.sources"
LINHA = "usr/share/tabula/linha.conf"
CARIMBO_ATUALIZACAO = "var/lib/apt/periodic/upgrade-stamp"
REINICIO = "run/reboot-required"
DPKG_STATUS = "var/lib/dpkg/status"
CONTATO = "usr/share/tabula/central/contato"

# The order the profiles appear in, youngest first.
ORDEM_PERFIS = ("infantil", "fundamental", "medio")


def ler_conf(caminho: Path) -> dict[str, str]:
    """Reads a shell-style KEY=value file (the profile and line files)."""
    valores: dict[str, str] = {}
    try:
        texto = caminho.read_text(encoding="utf-8")
    except OSError:
        return valores
    for linha in texto.splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        chave, _, valor = linha.partition("=")
        try:
            partes = shlex.split(valor)
        except ValueError:
            continue
        valores[chave.strip()] = partes[0] if partes else ""
    return valores


def usuario_existe(nome: str) -> bool:
    try:
        pwd.getpwnam(nome)
    except KeyError:
        return False
    return True


@dataclass(frozen=True)
class Perfil:
    id: str
    usuario: str
    nome_escola: str
    nome_casa: str
    laboratorio: bool
    filtro: bool
    criada: bool

    def nome(self, modo: str | None) -> str:
        return self.nome_casa if modo == "casa" else self.nome_escola


def perfis(raiz: Path = RAIZ, usuario_existe: Callable[[str], bool] = usuario_existe) -> list[Perfil]:
    """The installed age profiles, and whether each one's account exists."""
    pasta = raiz / PERFIS
    encontrados = []
    for conf in sorted(pasta.glob("*.conf")) if pasta.is_dir() else []:
        valores = ler_conf(conf)
        usuario = valores.get("USUARIO", "")
        if not usuario:
            continue
        encontrados.append(
            Perfil(
                id=conf.stem,
                usuario=usuario,
                nome_escola=valores.get("NOME_ESCOLA", usuario),
                nome_casa=valores.get("NOME_CASA", usuario),
                laboratorio=valores.get("LABORATORIO", "nao") == "sim",
                filtro=valores.get("FILTRO", "sim") == "sim",
                criada=usuario_existe(usuario),
            )
        )

    def ordem(perfil: Perfil) -> tuple[int, str]:
        posicao = ORDEM_PERFIS.index(perfil.id) if perfil.id in ORDEM_PERFIS else len(ORDEM_PERFIS)
        return posicao, perfil.id

    return sorted(encontrados, key=ordem)


def modo(raiz: Path = RAIZ) -> str | None:
    """ "escola" or "casa", or None before tabula-configurar ever ran."""
    try:
        valor = (raiz / MODO).read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return valor if valor in ("escola", "casa") else None


def contas_laboratorio(raiz: Path = RAIZ) -> list[str]:
    """Accounts that go back to their template at every login."""
    pasta = raiz / LABORATORIO
    if not pasta.is_dir():
        return []
    return sorted(p.name for p in pasta.iterdir() if p.is_file())


def filtro_ligado(raiz: Path = RAIZ) -> bool:
    """The web filter is on unless an administrator turned it off."""
    return not (raiz / FILTRO_DESLIGADO).exists()


def veyon(raiz: Path = RAIZ) -> str | None:
    """ "professor", "aluno", or None when Veyon is not set up."""
    pasta = raiz / VEYON
    if (pasta / "professor").is_file():
        return "professor"
    if (pasta / "aluno").is_file():
        return "aluno"
    return None


@dataclass(frozen=True)
class Linha:
    """The release line this computer follows (its suite in Tabula's repository)."""

    linha: str | None
    fim: str | None  # last day of fixes (YYYY-MM-DD), once the next line is out
    proxima: str | None  # the line to move to, once it is out

    def fim_data(self) -> dt.date | None:
        if not self.fim:
            return None
        try:
            return dt.date.fromisoformat(self.fim)
        except ValueError:
            return None


def linha(raiz: Path = RAIZ) -> Linha:
    suite = None
    try:
        for texto in (raiz / FONTE_TABULA).read_text(encoding="utf-8").splitlines():
            if texto.startswith("Suites:"):
                suites = texto.split(":", 1)[1].split()
                suite = suites[0] if suites else None
                break
    except OSError:
        pass
    valores = ler_conf(raiz / LINHA)
    return Linha(linha=suite, fim=valores.get("FIM") or None, proxima=valores.get("PROXIMA") or None)


def ultima_atualizacao(raiz: Path = RAIZ) -> dt.datetime | None:
    """When the automatic updates last finished without errors."""
    try:
        return dt.datetime.fromtimestamp((raiz / CARIMBO_ATUALIZACAO).stat().st_mtime)
    except OSError:
        return None


def reinicio_pendente(raiz: Path = RAIZ) -> bool:
    return (raiz / REINICIO).exists()


def versao_tabula(raiz: Path = RAIZ) -> str | None:
    """The installed version of tabula-base, from dpkg's database."""
    try:
        texto = (raiz / DPKG_STATUS).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    for bloco in texto.split("\n\n"):
        campos = dict(
            linha.split(": ", 1) for linha in bloco.splitlines() if ": " in linha and not linha.startswith(" ")
        )
        if campos.get("Package") == "tabula-base" and "installed" in campos.get("Status", ""):
            return campos.get("Version")
    return None


def contato(raiz: Path = RAIZ) -> str | None:
    """The project's e-mail address for problem reports, once there is one."""
    try:
        linhas = (raiz / CONTATO).read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    valores = [linha.strip() for linha in linhas if linha.strip() and not linha.lstrip().startswith("#")]
    return valores[0] if valores else None


def resumo(raiz: Path = RAIZ, usuario_existe: Callable[[str], bool] = usuario_existe) -> str:
    """One line for the boot self-test."""
    contas = ",".join(p.id for p in perfis(raiz, usuario_existe) if p.criada) or "nenhuma"
    return " ".join(
        [
            f"modo={modo(raiz) or 'nenhum'}",
            f"contas={contas}",
            f"laboratorio={','.join(contas_laboratorio(raiz)) or 'nenhum'}",
            f"filtro={'ligado' if filtro_ligado(raiz) else 'desligado'}",
            f"veyon={veyon(raiz) or 'desligado'}",
            f"linha={linha(raiz).linha or 'nenhuma'}",
        ]
    )
