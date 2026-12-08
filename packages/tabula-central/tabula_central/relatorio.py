"""The problem report: a short text file about this computer, for whoever helps.

It holds the Tabula version, the image it was installed from and its
settings, the hardware, the last update, the services that failed and, for
each of the last boots, whether it ended with a normal shutdown and how many
errors the kernel logged (a count only, never the messages: they can name
Wi-Fi networks and devices nearby). It never reads anyone's files, browsing
or passwords, lists no website of the filter lists (only how many there
are), records no time spent and names no account that has accessibility
features on (only how many there are), and the adult sees the whole text
before saving it.
"""

from __future__ import annotations

import datetime as dt
import os
import platform
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

from . import estado


def _primeira(caminho: Path, prefixo: str) -> str | None:
    try:
        for linha in caminho.read_text(encoding="utf-8", errors="replace").splitlines():
            if linha.startswith(prefixo):
                return linha.split(":", 1)[1].strip()
    except OSError:
        pass
    return None


def _comando(*argv: str) -> list[str]:
    if shutil.which(argv[0]) is None:
        return []
    try:
        saida = subprocess.run(argv, capture_output=True, text=True, timeout=20, check=False).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    return [linha.strip() for linha in saida.splitlines() if linha.strip()]


def _memoria_mb(raiz: Path) -> str:
    total = _primeira(raiz / "proc/meminfo", "MemTotal")
    if not total:
        return "?"
    return f"{int(total.split()[0]) // 1024} MB"


def _disco(raiz: Path) -> str:
    try:
        uso = shutil.disk_usage(raiz)
    except OSError:
        return "?"
    gb = 1024**3
    return f"{uso.free / gb:.1f} GB livres de {uso.total / gb:.1f} GB"


def _quantos(n: int, singular: str, plural: str) -> str:
    """A count with its words agreeing: 1 site bloqueado, 0 or 2 sites bloqueados."""
    return f"{n} {singular if n == 1 else plural}"


def _acessibilidade(raiz: Path, existe: Callable[[str], bool]) -> list[str]:
    """The accessibility lines: counts and the login screen, never which account has what."""
    if estado.acessibilidade_instalada(raiz):
        quantas = len(estado.contas_acessibilidade(raiz, existe))
        contas = (
            _quantos(quantas, "conta com recursos ligados", "contas com recursos ligados")
            if quantas
            else "nenhuma conta"
        )
    else:
        contas = "não instalada"
    nomes = {"leitor": "leitor de tela", "teclado": "teclado virtual"}
    na_entrada = [nomes[r] for r in estado.tela_de_entrada(raiz)]
    if not na_entrada:
        entrada = "nada ligado"
    else:
        entrada = " e ".join(na_entrada) + (" ligado" if len(na_entrada) == 1 else " ligados")
    return [
        f"Acessibilidade: {contas}",
        f"Tela de entrada: {entrada}",
        f"VLibras no Firefox: {'instalado' if estado.vlibras_instalado(raiz) else 'não instalado'}",
    ]


def _extras(raiz: Path) -> str:
    """Which optional extras (tabula-conteudo) are installed."""
    itens = estado.conteudos(raiz)
    if itens is None:
        return "Extras: não instalados"
    return "Extras instalados: " + (", ".join(i.id for i in itens if i.instalado) or "nenhum")


def _inicializacoes(raiz: Path) -> list[str]:
    """How the boots before this one ended, newest first (registrar-inicializacoes records them as
    root: the adult cannot read the system journal)."""
    inicios = estado.inicializacoes(raiz)
    linhas = ["", "## Inicializações anteriores (a mais recente primeiro)"]
    if inicios is None:
        return [*linhas, "não registradas"]
    if not inicios:
        return [*linhas, "nenhuma no registro"]
    return linhas + [
        f"- {'desligamento normal' if i.normal else 'interrompida sem desligamento normal'}; "
        + _quantos(i.erros_kernel, "erro do kernel", "erros do kernel")
        for i in inicios
    ]


def gerar(
    raiz: Path = estado.RAIZ,
    agora: dt.datetime | None = None,
    comandos: bool = True,
    usuario_existe: Callable[[str], bool] | None = None,
) -> str:
    """The report text, in Portuguese for whoever helps. `comandos=False` skips
    lspci and systemctl (tests)."""
    agora = agora or dt.datetime.now()
    linha = estado.linha(raiz)
    ultima = estado.ultima_atualizacao(raiz)
    existe = usuario_existe or estado.usuario_existe
    perfis = estado.perfis(raiz, existe)
    modo = estado.modo(raiz)
    contas_filtro = estado.contas_filtro(raiz, existe)
    limites = ", ".join(f"{p.usuario} {m} min/dia" for p, m in estado.limites_tempo(raiz, existe))
    if not estado.tempo_instalado(raiz):
        tempo = "não instalado"
    elif modo == "casa":
        tempo = limites or "sem limites"
    else:
        tempo = f"desligado (modo {modo or 'não configurado'})" + (f"; limites guardados: {limites}" if limites else "")

    texto = [
        "Relatório do Tabula",
        f"Gerado em: {agora:%d/%m/%Y %H:%M}",
        "",
        "## Sistema",
        f"Versão do Tabula: {estado.versao_tabula(raiz) or 'desconhecida'}",
        f"Imagem de instalação: {estado.imagem(raiz) or 'não registrada'}",
        f"Linha de correções: {linha.linha or 'nenhuma'}",
        f"Última atualização automática: {f'{ultima:%d/%m/%Y %H:%M}' if ultima else 'nenhuma registrada'}",
        f"Precisa reiniciar: {'sim' if estado.reinicio_pendente(raiz) else 'não'}",
        f"Kernel: {platform.release()}",
        f"Inicialização: {'UEFI' if (raiz / 'sys/firmware/efi').exists() else 'BIOS'}",
        "",
        "## Configuração",
        f"Modo: {modo or 'não configurado'}",
        "Contas: " + (", ".join(p.usuario for p in perfis if p.criada) or "nenhuma"),
        "Laboratório (volta ao modelo): " + (", ".join(estado.contas_laboratorio(raiz)) or "nenhuma"),
        f"Filtro de sites: {'ligado' if estado.filtro_ligado(raiz) else 'desligado'}",
        "Contas sem filtro (modo casa): "
        + (", ".join(c.perfil.usuario for c in contas_filtro if c.situacao == "sem-filtro") or "nenhuma"),
        "Escolhas sem filtro guardadas para o modo casa: "
        + (", ".join(c.perfil.usuario for c in contas_filtro if c.situacao == "filtrada-escola") or "nenhuma"),
        "Listas do filtro: "
        + _quantos(len(estado.sites_bloqueados(raiz)), "site bloqueado", "sites bloqueados")
        + ", "
        + _quantos(len(estado.sites_liberados(raiz)), "liberado", "liberados"),
        f"Tempo de tela: {tempo}",
        f"Veyon: {estado.veyon(raiz) or 'desligado'}",
        *_acessibilidade(raiz, existe),
        _extras(raiz),
        "",
        "## Computador",
        f"Processador: {_primeira(raiz / 'proc/cpuinfo', 'model name') or platform.machine()}",
        f"Memória: {_memoria_mb(raiz)}",
        f"Disco: {_disco(raiz)}",
    ]
    if comandos:
        placas = [
            linha
            for linha in _comando("lspci", "-nn")
            if any(tipo in linha for tipo in ("VGA", "3D controller", "Network", "Ethernet", "Audio"))
        ]
        texto += [f"Placa: {placa}" for placa in placas]
        texto += ["", "## Tempo de tela (timekpr)"]
        # By full path: /usr/sbin is not in every user's PATH.
        texto += _comando("/usr/sbin/tabula-tempo-aplicar", "--estado") or ["não instalado"]
        falhas = _comando("systemctl", "--failed", "--plain", "--no-legend")
        texto += ["", "## Serviços com falha"]
        texto += [f"- {falha.split()[0]}" for falha in falhas] or ["nenhum"]
    texto += _inicializacoes(raiz)
    return "\n".join(texto) + "\n"


def nome_arquivo(agora: dt.datetime) -> str:
    return f"tabula-relatorio-{agora:%Y%m%d-%H%M}.txt"


def destinos(usuario: str | None = None, area_de_trabalho: Path | None = None) -> list[Path]:
    """Where the report can go: USB sticks first, then the Desktop."""
    usuario = usuario or os.environ.get("USER", "")
    encontrados: list[Path] = []
    for base in (Path("/media") / usuario, Path("/run/media") / usuario):
        if base.is_dir():
            encontrados += sorted(p for p in base.iterdir() if p.is_dir() and os.access(p, os.W_OK))
    if area_de_trabalho is not None and area_de_trabalho.is_dir():
        encontrados.append(area_de_trabalho)
    return encontrados


def salvar(texto: str, pasta: Path, agora: dt.datetime | None = None) -> Path:
    """Saves without replacing an earlier report, and flushes it: people pull the USB stick right away."""
    agora = agora or dt.datetime.now()
    base = pasta / nome_arquivo(agora)
    for n in range(1, 100):
        destino = base if n == 1 else base.with_name(f"{base.stem}-{n}{base.suffix}")
        try:
            with destino.open("x", encoding="utf-8") as f:
                f.write(texto)
                f.flush()
                os.fsync(f.fileno())
            return destino
        except FileExistsError:
            continue
    raise FileExistsError(base)
