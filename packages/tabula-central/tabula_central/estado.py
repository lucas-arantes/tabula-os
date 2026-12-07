"""Reads how this computer is set up. Nothing here needs root or changes anything.

Every path is taken relative to a root folder, so the tests can build a fake
system in a temporary folder.
"""

from __future__ import annotations

import datetime as dt
import json
import pwd
import re
import shlex
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

RAIZ = Path("/")

PERFIS = "usr/share/tabula/perfis"
MODO = "etc/tabula/modo"
CONTAS = "etc/tabula/contas"
LABORATORIO = "etc/tabula/laboratorio"
FILTRO_DESLIGADO = "etc/tabula/filtro/desligado"
FILTRO_BLOQUEADOS = "etc/tabula/filtro/bloqueados"
FILTRO_LIBERADOS = "etc/tabula/filtro/liberados"
FILTRO_SEM_FILTRO = "etc/tabula/filtro/sem-filtro"
FILTRO_LISTAS = "usr/sbin/tabula-filtro-listas"
TEMPO = "etc/tabula/tempo"
TEMPO_APLICAR = "usr/sbin/tabula-tempo-aplicar"
# Keep equal to MINIMO/MAXIMO in tabula-tempo-aplicar.
TEMPO_MINIMO = 15
TEMPO_MAXIMO = 720
VEYON = "etc/tabula/veyon"
VEYON_FERRAMENTA = "usr/sbin/tabula-veyon"
VEYON_CHAVE_PROFESSOR = "var/lib/tabula/veyon/tabula.pem"
FONTE_TABULA = "etc/apt/sources.list.d/tabula.sources"
LINHA = "usr/share/tabula/linha.conf"
CARIMBO_ATUALIZACAO = "var/lib/apt/periodic/upgrade-stamp"
REINICIO = "run/reboot-required"
DPKG_STATUS = "var/lib/dpkg/status"
CONTATO = "usr/share/tabula/central/contato"
ACESSIBILIDADE = "etc/tabula/acessibilidade"
ACESSIBILIDADE_APLICAR = "usr/sbin/tabula-acessibilidade-aplicar"
TELA_DE_ENTRADA = "run/tabula-acessibilidade/tela-de-entrada"
VLIBRAS = "usr/share/tabula-vlibras/vlibras.xpi"
CONTEUDO_CATALOGO = "usr/share/tabula/conteudo/catalogo.json"
CONTEUDO_ZIM = "var/lib/tabula/conteudo/zim"
# Keep equal to RECURSOS in tabula-acessibilidade-aplicar; also the order the Central shows them.
RECURSOS = ("leitor", "teclado", "contraste", "texto-grande", "dislexia")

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
    tempo: bool = False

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
                tempo=valores.get("TEMPO", "nao") == "sim",
            )
        )

    def ordem(perfil: Perfil) -> tuple[int, str]:
        posicao = ORDEM_PERFIS.index(perfil.id) if perfil.id in ORDEM_PERFIS else len(ORDEM_PERFIS)
        return posicao, perfil.id

    return sorted(encontrados, key=ordem)


def _primeira_linha(caminho: Path) -> str | None:
    """The file's first line exactly as written (no blanks or CR stripped), or None.

    Bytes, split before decoding: the shell tools read the first line with `head -n 1`, so what
    follows it, invalid UTF-8 included, must not change the answer. read_text() would also turn
    "\r\n" into "\n" (universal newlines)."""
    try:
        linha = caminho.read_bytes().split(b"\n", 1)[0]
    except OSError:
        return None
    try:
        return linha.decode("utf-8")
    except UnicodeError:
        return None


def modo(raiz: Path = RAIZ) -> str | None:
    """ "escola" or "casa", or None before tabula-configurar ever ran.

    Only the first line counts, exactly as written: anything but a first line of exactly "casa" is
    not home mode, as in tabula-filtro-aplicar and tabula-tempo-aplicar, so a damaged file never
    turns the home-mode choices on."""
    valor = _primeira_linha(raiz / MODO)
    return valor if valor in ("escola", "casa") else None


def ids_contas(raiz: Path = RAIZ) -> list[str]:
    """The profile ids in /etc/tabula/contas, as the shell tools split them.

    Any ASCII blank separates ids (a CR from a hand edit included, as `tr -s '[:space:]'` does), and
    a byte that is not UTF-8 never raises: such an id just matches no profile."""
    try:
        dados = (raiz / CONTAS).read_bytes()
    except OSError:
        return []
    return list(dict.fromkeys(parte.decode("utf-8", errors="replace") for parte in dados.split()))


def contas_laboratorio(raiz: Path = RAIZ) -> list[str]:
    """Accounts that go back to their template at every login."""
    pasta = raiz / LABORATORIO
    if not pasta.is_dir():
        return []
    return sorted(p.name for p in pasta.iterdir() if p.is_file())


def filtro_ligado(raiz: Path = RAIZ) -> bool:
    """The web filter is on unless an administrator turned it off."""
    return not (raiz / FILTRO_DESLIGADO).exists()


def filtro_listas_instalado(raiz: Path = RAIZ) -> bool:
    """tabula-filtro (a Recommends) is installed, with lists and the per-account choice."""
    return (raiz / FILTRO_LISTAS).is_file()


def tempo_instalado(raiz: Path = RAIZ) -> bool:
    """tabula-tempo (a Recommends) is installed."""
    return (raiz / TEMPO_APLICAR).is_file()


@dataclass(frozen=True)
class Site:
    """One entry of a website list."""

    linha: str  # the line as stored; this is what "remover" gets
    nome: str  # for display: punycode labels decoded


def _decodificar(rotulo: str) -> str:
    """One xn-- label decoded, or kept raw when it is not a plausible IDN label.

    Plain punycode, not Python's "idna" codec: that one is IDNA2003 and rejects labels that idn2
    (IDNA2008) stores, such as ß. Display only: control or format characters, an empty or ASCII-only
    result and labels longer than DNS allows all keep the raw text."""
    if len(rotulo) > 63:
        return rotulo
    try:
        nome = rotulo[4:].encode("ascii").decode("punycode")
    except UnicodeError:
        return rotulo
    if nome.isascii() or any(unicodedata.category(c).startswith("C") for c in nome):
        return rotulo
    return nome


def _mostrar(linha: str) -> str:
    """The name to show: punycode labels decoded, anything that does not decode kept raw."""
    return ".".join(_decodificar(r) if r.startswith("xn--") else r for r in linha.split("."))


def _sites(caminho: Path) -> list[Site]:
    try:
        texto = caminho.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    linhas = [texto_linha.strip() for texto_linha in texto.splitlines()]
    return [Site(entrada, _mostrar(entrada)) for entrada in linhas if entrada and not entrada.startswith("#")]


def sites_bloqueados(raiz: Path = RAIZ) -> list[Site]:
    """This computer's blocked websites, as tabula-filtro-listas keeps them."""
    return _sites(raiz / FILTRO_BLOQUEADOS)


def sites_liberados(raiz: Path = RAIZ) -> list[Site]:
    """This computer's allowed websites, as tabula-filtro-listas keeps them."""
    return _sites(raiz / FILTRO_LIBERADOS)


@dataclass(frozen=True)
class ContaFiltro:
    perfil: Perfil
    situacao: str  # "filtrada", "sem-filtro" (home mode choice) or "filtrada-escola" (choice kept, ignored)


def contas_filtro(raiz: Path = RAIZ, usuario_existe: Callable[[str], bool] = usuario_existe) -> list[ContaFiltro]:
    """The shared accounts the filter covers, as tabula-filtro-aplicar --contas sees them."""
    ids = ids_contas(raiz)
    casa = modo(raiz) == "casa"
    contas = []
    for perfil in perfis(raiz, usuario_existe):
        if perfil.id not in ids or not perfil.filtro or not perfil.criada:
            continue
        if (raiz / FILTRO_SEM_FILTRO / perfil.usuario).exists():
            situacao = "sem-filtro" if casa else "filtrada-escola"
        else:
            situacao = "filtrada"
        contas.append(ContaFiltro(perfil, situacao))
    return contas


def limite_tempo(usuario: str, raiz: Path = RAIZ) -> int | None:
    """The saved daily limit of this account in minutes, or None when it has none (or it is invalid)."""
    if not re.fullmatch(r"[a-z0-9-]+", usuario):
        return None
    valor = _primeira_linha(raiz / TEMPO / usuario)
    if valor is None or not re.fullmatch(r"[1-9][0-9]{0,2}", valor):
        return None
    minutos = int(valor)
    return minutos if TEMPO_MINIMO <= minutos <= TEMPO_MAXIMO else None


def perfis_tempo(raiz: Path = RAIZ, usuario_existe: Callable[[str], bool] = usuario_existe) -> list[Perfil]:
    """The shared accounts that can have a screen-time limit, as tabula-tempo-aplicar sees them:
    listed in /etc/tabula/contas, created, and of a profile with TEMPO=sim. Youngest first."""
    ids = ids_contas(raiz)
    return [p for p in perfis(raiz, usuario_existe) if p.id in ids and p.criada and p.tempo]


def limites_tempo(
    raiz: Path = RAIZ, usuario_existe: Callable[[str], bool] = usuario_existe
) -> list[tuple[Perfil, int]]:
    """Saved daily limits of the accounts that can have one (perfis_tempo), youngest first.
    Saved limits are listed in any mode; they only apply in home mode."""
    return [(p, m) for p in perfis_tempo(raiz, usuario_existe) if (m := limite_tempo(p.usuario, raiz)) is not None]


def veyon_instalado(raiz: Path = RAIZ) -> bool:
    """tabula-laboratorio (a Recommends), which sets up Veyon, is installed."""
    return (raiz / VEYON_FERRAMENTA).is_file()


def veyon_chave_professor(raiz: Path = RAIZ) -> bool:
    """This is a teacher's computer that keeps its key pair (tabula-veyon desligar keeps it).

    Only "tabula-veyon professor" writes this public key, readable by every account."""
    return (raiz / VEYON_CHAVE_PROFESSOR).is_file()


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


def pacotes_instalados(raiz: Path = RAIZ) -> dict[str, str]:
    """Installed packages and their versions, from dpkg's database."""
    try:
        texto = (raiz / DPKG_STATUS).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return {}
    instalados = {}
    for bloco in texto.split("\n\n"):
        campos = dict(
            linha.split(": ", 1) for linha in bloco.splitlines() if ": " in linha and not linha.startswith(" ")
        )
        if campos.get("Status", "").endswith(" installed") and "Package" in campos:
            instalados[campos["Package"]] = campos.get("Version", "")
    return instalados


def versao_tabula(raiz: Path = RAIZ) -> str | None:
    """The installed version of tabula-base, from dpkg's database."""
    return pacotes_instalados(raiz).get("tabula-base")


@dataclass
class Conteudo:
    """An optional title or group of programs from tabula-conteudo's catalog."""

    id: str
    tipo: str  # "zim" (offline reading) or "pacote" (a tabula-extras-* metapackage)
    nome: str
    descricao: str
    tamanho: int
    licenca: str
    perfis: tuple[str, ...]
    instalado: bool


def conteudos(raiz: Path = RAIZ) -> list[Conteudo] | None:
    """tabula-conteudo's catalog with what is installed, or None without tabula-conteudo."""
    try:
        itens = json.loads((raiz / CONTEUDO_CATALOGO).read_text(encoding="utf-8"))["itens"]
    except (OSError, ValueError, KeyError):
        return None
    pacotes = pacotes_instalados(raiz)
    resultado = []
    for item in itens:
        if item.get("tipo") == "zim":
            instalado = (raiz / CONTEUDO_ZIM / f"{item['id']}.zim").is_file()
        else:
            instalado = item.get("pacote", "") in pacotes
        resultado.append(
            Conteudo(
                id=item["id"],
                tipo=item.get("tipo", ""),
                nome=item.get("nome", item["id"]),
                descricao=item.get("descricao", ""),
                tamanho=int(item.get("tamanho", 0)),
                licenca=item.get("licenca", ""),
                perfis=tuple(item.get("perfis", ())),
                instalado=instalado,
            )
        )
    return resultado


def contato(raiz: Path = RAIZ) -> str | None:
    """The project's e-mail address for problem reports, once there is one."""
    try:
        linhas = (raiz / CONTATO).read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    valores = [linha.strip() for linha in linhas if linha.strip() and not linha.lstrip().startswith("#")]
    return valores[0] if valores else None


def _chave(recurso: str) -> str:
    """The state file's key for a feature: texto-grande -> TEXTO_GRANDE."""
    return recurso.upper().replace("-", "_")


def _ligados(caminho: Path, recursos: tuple[str, ...]) -> tuple[str, ...]:
    """Features with an exact KEY=sim line (as the shell readers' grep -qx), in the order given.

    Bytes split on "\n" only, so "LEITOR=sim\r" from a hand edit counts as off, as in the shell."""
    try:
        dados = caminho.read_bytes()[:4096]
    except OSError:
        return ()
    linhas = {linha.decode("utf-8", errors="replace") for linha in dados.split(b"\n")}
    return tuple(r for r in recursos if f"{_chave(r)}=sim" in linhas)


def acessibilidade_instalada(raiz: Path = RAIZ) -> bool:
    """tabula-acessibilidade (a Recommends) is installed."""
    return (raiz / ACESSIBILIDADE_APLICAR).is_file()


def vlibras_instalado(raiz: Path = RAIZ) -> bool:
    """tabula-vlibras, the VLibras add-on that Firefox installs in every account, is installed."""
    return (raiz / VLIBRAS).is_file()


def _nome_de_conta(usuario: str) -> bool:
    return re.fullmatch(r"[a-z0-9][a-z0-9-]*", usuario) is not None


def recursos_acessibilidade(usuario: str, raiz: Path = RAIZ) -> tuple[str, ...]:
    """What this account turns on at login, as saved by tabula-acessibilidade-aplicar."""
    if not _nome_de_conta(usuario):
        return ()
    return _ligados(raiz / ACESSIBILIDADE / usuario, RECURSOS)


def tela_de_entrada(raiz: Path = RAIZ) -> tuple[str, ...]:
    """leitor and/or teclado, when they were on at the login screen before this session.

    The login screen keeps them for every account (tabula-acessibilidade carries them in)."""
    return _ligados(raiz / TELA_DE_ENTRADA, ("leitor", "teclado"))


def perfis_acessibilidade(raiz: Path = RAIZ, usuario_existe: Callable[[str], bool] = usuario_existe) -> list[Perfil]:
    """The shared accounts the accessibility page lists: listed in /etc/tabula/contas and created."""
    ids = ids_contas(raiz)
    return [p for p in perfis(raiz, usuario_existe) if p.id in ids and p.criada]


def contas_acessibilidade(
    raiz: Path = RAIZ, usuario_existe: Callable[[str], bool] = usuario_existe
) -> list[tuple[str, tuple[str, ...]]]:
    """Every account file with something on whose account exists, sorted by name.

    The same accounts as tabula-acessibilidade-aplicar --estado: files of deleted accounts and
    the writer's temporary files (their names start with a dot) are left out."""
    pasta = raiz / ACESSIBILIDADE
    if not pasta.is_dir():
        return []
    contas = []
    for arquivo in sorted(pasta.iterdir()):
        usuario = arquivo.name
        if not _nome_de_conta(usuario) or not arquivo.is_file() or not usuario_existe(usuario):
            continue
        recursos = recursos_acessibilidade(usuario, raiz)
        if recursos:
            contas.append((usuario, recursos))
    return contas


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
            "semfiltro="
            + (
                ",".join(c.perfil.usuario for c in contas_filtro(raiz, usuario_existe) if c.situacao == "sem-filtro")
                or "nenhuma"
            ),
            "tempo=" + (",".join(f"{p.usuario}:{m}" for p, m in limites_tempo(raiz, usuario_existe)) or "nenhum"),
            "acessibilidade="
            + (",".join(f"{u}:{'+'.join(r)}" for u, r in contas_acessibilidade(raiz, usuario_existe)) or "nenhuma"),
        ]
    )
