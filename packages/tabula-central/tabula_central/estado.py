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
import shutil
import unicodedata
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

RAIZ = Path("/")

PERFIS = "usr/share/tabula/perfis"
MODO = "etc/tabula/modo"
CONTAS = "etc/tabula/contas"
LABORATORIO = "etc/tabula/laboratorio"
FILTRO = "etc/tabula/filtro"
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
CONTEUDO_ESTADO = "var/lib/tabula/conteudo/estado.json"
# Where tabula-conteudo keeps a reading while it downloads (an interrupted download stays there).
CONTEUDO_BAIXANDO = "var/lib/tabula/conteudo/baixando"
MEMINFO = "proc/meminfo"
# The exact build of the image this computer was installed from (tools/build-iso.sh writes it).
IMAGEM = "etc/tabula/imagem"
# How the boots before this one ended (registrar-inicializacoes writes it at every boot).
INICIALIZACOES = "var/lib/tabula/inicializacoes"
CONTAS_DO_SISTEMA = "etc/passwd"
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


def imagem(raiz: Path = RAIZ) -> str | None:
    """The exact build of the image this computer was installed from (e.g. 0.3.0-alpha.2+git.abc1234),
    or None: images before 0.3.0-alpha.2 did not record it."""
    return ler_conf(raiz / IMAGEM).get("VERSAO") or None


@dataclass(frozen=True)
class Inicializacao:
    """How one earlier boot ended: with a normal shutdown or not (a freeze, the power button held,
    a power cut), and how many errors the kernel logged in it."""

    normal: bool
    erros_kernel: int


def inicializacoes(raiz: Path = RAIZ) -> list[Inicializacao] | None:
    """The boots before this one, newest first, or None when they were never recorded.

    Only lines of the expected form count ("normal 0", "interrompido 2"): whatever else the file
    holds never reaches the report."""
    try:
        linhas = (raiz / INICIALIZACOES).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        return None
    encontradas = []
    for linha in linhas:
        partes = linha.split()
        if len(partes) == 2 and partes[0] in ("normal", "interrompido") and re.fullmatch(r"[0-9]{1,9}", partes[1]):
            encontradas.append(Inicializacao(normal=partes[0] == "normal", erros_kernel=int(partes[1])))
    return encontradas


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
    modos: tuple[str, ...] = ()  # the modes it is offered in; every mode when empty
    pesado: bool = False  # pulls in Qt and KDE libraries (programas-criar, programas-ciencias)

    def oferecido(self, modo_atual: str | None) -> bool:
        """Listed in the Central and the first-login offer in this mode.

        Anything but home mode counts as school mode, as in the shell tools. An installed item is
        always listed, so the adult can still remove it after a mode change."""
        return self.instalado or not self.modos or ("casa" if modo_atual == "casa" else "escola") in self.modos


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
        modos = item.get("modos")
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
                modos=tuple(m for m in modos if m in ("escola", "casa")) if isinstance(modos, list) else (),
                pesado=item.get("pesado") is True,
            )
        )
    return resultado


def conteudos_oferecidos(raiz: Path = RAIZ) -> list[Conteudo] | None:
    """The catalog items this computer's mode lists (see Conteudo.oferecido), or None without
    tabula-conteudo. `tabula-conteudo listar` still lists them all."""
    itens = conteudos(raiz)
    if itens is None:
        return None
    modo_atual = modo(raiz)
    return [i for i in itens if i.oferecido(modo_atual)]


# Tabula recommends 4 GB of memory. A 4 GB PC reports some 3.3 to 3.9 GiB as MemTotal (the
# firmware and the integrated graphics keep a share), so the line is drawn at 3 GiB: 2 and 3 GB
# PCs get the warning, 4 GB ones do not. It is only for the heavy groups (pesado): their Qt and
# KDE libraries take memory whenever one of their programs is open, next to Firefox.
MEMORIA_POUCA = 3 * 1024**3
# Room an item should leave on the disk. tabula-conteudo itself refuses below the size plus
# 200 MB; a program group's size counts only its own programs, and on a bare system the heavy
# groups pull in another 400 to 600 MB of libraries; the automatic updates need room to download
# too. Below the size plus 1 GB, the Central warns.
FOLGA_DISCO = 1024**3


def memoria_total(raiz: Path = RAIZ) -> int | None:
    """The computer's memory in bytes (MemTotal), or None when it cannot be read."""
    try:
        for linha in (raiz / MEMINFO).read_text(encoding="utf-8", errors="replace").splitlines():
            if linha.startswith("MemTotal:"):
                return int(linha.split()[1]) * 1024
    except (OSError, ValueError, IndexError):
        pass
    return None


def espaco_livre(raiz: Path = RAIZ) -> int | None:
    """Free bytes on the disk that holds the system (and /var/lib/tabula), or None."""
    try:
        return shutil.disk_usage(raiz).free
    except OSError:
        return None


def avisos_conteudo(item: Conteudo, memoria: int | None, livre: int | None) -> tuple[str, ...]:
    """Why an item may not suit this computer: "disco" and/or "memoria".

    A warning only: the item stays listed and can be installed. Nothing for an installed item, nor
    for a reading that could not be taken (None)."""
    if item.instalado:
        return ()
    avisos = []
    if livre is not None and livre < item.tamanho + FOLGA_DISCO:
        avisos.append("disco")
    if item.pesado and memoria is not None and memoria < MEMORIA_POUCA:
        avisos.append("memoria")
    return tuple(avisos)


def conteudos_pendentes(raiz: Path = RAIZ) -> list[Conteudo] | None:
    """What "Download all" installs: the items this mode offers that are not installed yet, the
    readings first and then the programs, as the Extras page's tabs list them. None without
    tabula-conteudo."""
    itens = conteudos_oferecidos(raiz)
    if itens is None:
        return None
    pendentes = [i for i in itens if not i.instalado]
    return [i for i in pendentes if i.tipo == "zim"] + [i for i in pendentes if i.tipo != "zim"]


def falta_baixar(item: Conteudo, raiz: Path = RAIZ) -> int:
    """The bytes an item not installed yet still takes on the disk, as tabula-conteudo counts them:
    for a reading, its size less what an interrupted download left (already off the free space);
    for a program group, the catalog's estimate."""
    if item.tipo != "zim":
        return item.tamanho
    try:
        parcial = (raiz / CONTEUDO_BAIXANDO / f"{item.id}.zim").stat().st_size
    except OSError:
        parcial = 0
    return max(item.tamanho - parcial, 0)


def tamanho_total(itens: Iterable[Conteudo], raiz: Path = RAIZ) -> int:
    """The bytes these items still take (falta_baixar)."""
    return sum(falta_baixar(i, raiz) for i in itens)


def cabe_tudo(itens: Iterable[Conteudo], livre: int | None, raiz: Path = RAIZ) -> bool:
    """All of these fit at once, leaving FOLGA_DISCO free, as avisos_conteudo asks of each one.
    A reading that could not be taken (None) does not hold the adult back: tabula-conteudo checks
    the disk itself before it starts."""
    return livre is None or tamanho_total(itens, raiz) + FOLGA_DISCO <= livre


# What the Central reads that the command-line tools change while it is open: tabula-configurar,
# tabula-filtro-listas, tabula-tempo-aplicar, tabula-acessibilidade-aplicar, tabula-veyon,
# tabula-conteudo, apt and registrar-inicializacoes (run again when tabula-central is upgraded).
# A folder counts for the files directly in it, not its subfolders.
VIGIADOS_ARQUIVOS = (
    MODO,
    CONTAS,
    CONTAS_DO_SISTEMA,
    DPKG_STATUS,
    CONTEUDO_ESTADO,
    FONTE_TABULA,
    CARIMBO_ATUALIZACAO,
    REINICIO,
    IMAGEM,
    INICIALIZACOES,
)
VIGIADAS_PASTAS = (
    LABORATORIO,
    FILTRO,
    FILTRO_SEM_FILTRO,
    TEMPO,
    VEYON,
    ACESSIBILIDADE,
    # tabula-acessibilidade-aplicar --tela-de-entrada desligar rewrites the file in it.
    str(Path(TELA_DE_ENTRADA).parent),
    CONTEUDO_ZIM,
)

# The files and folders each page of the Central reads, so that a change rebuilds only the pages
# that show it. Files that come with packages count too (the profiles, the tools a page looks for,
# the catalog): nothing watches them, but apt writes dpkg's database when it changes them, and the
# window then compares every page again. dpkg's database itself is in PACOTES_PAGINAS. Keep this
# in step with the page builders in window.py and with relatorio.gerar: a path left out leaves a
# page out of date.
_CONTAS_LIDAS = (MODO, CONTAS, PERFIS, CONTAS_DO_SISTEMA)
LEITURAS: dict[str, tuple[str, ...]] = {
    "contas": (MODO, PERFIS, CONTAS_DO_SISTEMA),
    "laboratorio": (MODO, PERFIS, CONTAS_DO_SISTEMA, LABORATORIO),
    "filtro": (*_CONTAS_LIDAS, FILTRO, FILTRO_SEM_FILTRO, FILTRO_LISTAS),
    "tempo": (*_CONTAS_LIDAS, TEMPO, TEMPO_APLICAR),
    "acessibilidade": (*_CONTAS_LIDAS, ACESSIBILIDADE, ACESSIBILIDADE_APLICAR, TELA_DE_ENTRADA, VLIBRAS),
    "conteudos": (MODO, PERFIS, CONTAS_DO_SISTEMA, CONTEUDO_CATALOGO, CONTEUDO_ZIM, CONTEUDO_ESTADO),
    "atualizacoes": (FONTE_TABULA, LINHA, CARIMBO_ATUALIZACAO, REINICIO),
    "veyon": (VEYON,),
    "relatorio": (
        *_CONTAS_LIDAS,
        LABORATORIO,
        FILTRO,
        FILTRO_SEM_FILTRO,
        TEMPO,
        TEMPO_APLICAR,
        VEYON,
        ACESSIBILIDADE,
        ACESSIBILIDADE_APLICAR,
        TELA_DE_ENTRADA,
        VLIBRAS,
        CONTEUDO_CATALOGO,
        CONTEUDO_ZIM,
        CONTEUDO_ESTADO,
        FONTE_TABULA,
        LINHA,
        CARIMBO_ATUALIZACAO,
        REINICIO,
        CONTATO,
        IMAGEM,
        INICIALIZACOES,
    ),
}
# What a page shows from dpkg's database: "versao" is the version of tabula-base, "extras" whether
# each program group of the catalog is installed. Only that counts, not the file: apt and the
# automatic updates rewrite it many times in a run, mostly for packages no page shows.
PACOTES_PAGINAS: dict[str, tuple[str, ...]] = {
    "conteudos": ("extras",),
    "atualizacoes": ("versao",),
    "relatorio": ("versao", "extras"),
}


def _marca(caminho: Path) -> tuple[int, int, int] | None:
    try:
        info = caminho.stat()
    except OSError:
        return None
    return info.st_mtime_ns, info.st_size, info.st_ino


def _marca_caminho(caminho: Path) -> object:
    """A file's stat, or a folder's file names with theirs: it changes when one is written, made or removed."""
    try:
        nomes = sorted(p.name for p in caminho.iterdir())
    except NotADirectoryError:
        return _marca(caminho)
    except OSError:
        return None
    return tuple((nome, _marca(caminho / nome)) for nome in nomes)


def _pacotes_do_catalogo(raiz: Path) -> list[str]:
    """The packages of the catalog's program groups, which the Extras page looks up in dpkg."""
    try:
        itens = json.loads((raiz / CONTEUDO_CATALOGO).read_text(encoding="utf-8"))["itens"]
        return sorted({i["pacote"] for i in itens if isinstance(i.get("pacote"), str)})
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return []


def marcas_paginas(raiz: Path = RAIZ, nomes: Iterable[str] = LEITURAS) -> dict[str, tuple]:
    """A fingerprint of what each page reads (LEITURAS and PACOTES_PAGINAS), by page name.

    The window keeps the one each page was built from, and after a change made outside it rebuilds
    only the pages whose fingerprint changed. dpkg's database is read once, and only when a page
    asked for shows something from it."""
    pacotes: dict[str, str] | None = None
    marcas = {}
    for nome in nomes:
        partes: list[tuple] = [(c, _marca_caminho(raiz / c)) for c in LEITURAS[nome]]
        o_que = PACOTES_PAGINAS.get(nome, ())
        if o_que and pacotes is None:
            pacotes = pacotes_instalados(raiz)
        if "versao" in o_que:
            partes.append(("versao", (pacotes or {}).get("tabula-base")))
        if "extras" in o_que:
            partes.append(("extras", tuple((p, p in (pacotes or {})) for p in _pacotes_do_catalogo(raiz))))
        marcas[nome] = tuple(partes)
    return marcas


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
