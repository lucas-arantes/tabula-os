"""The problem report: a short text file about this computer, for whoever helps.

It holds the Tabula version and settings, the hardware, the last update and
the services that failed. It never reads anyone's files, browsing or
passwords, and the adult sees the whole text before saving it.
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
    perfis = estado.perfis(raiz, usuario_existe or estado.usuario_existe)
    modo = estado.modo(raiz)

    texto = [
        "Relatório do Tabula",
        f"Gerado em: {agora:%d/%m/%Y %H:%M}",
        "",
        "## Sistema",
        f"Versão do Tabula: {estado.versao_tabula(raiz) or 'desconhecida'}",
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
        f"Veyon: {estado.veyon(raiz) or 'desligado'}",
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
        falhas = _comando("systemctl", "--failed", "--plain", "--no-legend")
        texto += ["", "## Serviços com falha"]
        texto += [f"- {falha.split()[0]}" for falha in falhas] or ["nenhum"]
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
    agora = agora or dt.datetime.now()
    destino = pasta / nome_arquivo(agora)
    destino.write_text(texto, encoding="utf-8")
    return destino
