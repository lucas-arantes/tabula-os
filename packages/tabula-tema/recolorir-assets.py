#!/usr/bin/env python3
"""Recolors Orchis's prerendered GTK images (slider knobs, selection-mode
checkboxes) from Orchis's blue to Tabula's accent.

Orchis draws these from PNG files in its default blue, so the SCSS colors do
not reach them. They are palette PNGs: only the palette entries change, and
transparency (the tRNS chunk) stays as it is. Blue entries become the accent
(the dark accent in "-dark" files); white, grey and black entries are kept.

Usage: recolorir-assets.py TOKENS_JSON THEME_DIR...
"""

from __future__ import annotations

import json
import struct
import sys
import zlib
from pathlib import Path

PNG = b"\x89PNG\r\n\x1a\n"


def rgb(cor: str) -> tuple[int, int, int]:
    return tuple(int(cor[i : i + 2], 16) for i in (1, 3, 5))  # type: ignore[return-value]


def azul(r: int, g: int, b: int) -> bool:
    """Orchis's blue and its anti-aliased shades, not greys or white."""
    return b - r > 60 and b > g


def recolorir(dados: bytes, acento: tuple[int, int, int]) -> bytes | None:
    """The PNG with blue palette entries replaced, or None if nothing changed."""
    if not dados.startswith(PNG):
        return None
    saida = bytearray(PNG)
    pos = len(PNG)
    mudou = False
    while pos < len(dados):
        (tamanho,) = struct.unpack(">I", dados[pos : pos + 4])
        tipo = dados[pos + 4 : pos + 8]
        conteudo = dados[pos + 8 : pos + 8 + tamanho]
        pos += 12 + tamanho
        if tipo == b"PLTE":
            paleta = bytearray(conteudo)
            for i in range(0, len(paleta), 3):
                if azul(*paleta[i : i + 3]):
                    paleta[i : i + 3] = bytes(acento)
                    mudou = True
            conteudo = bytes(paleta)
        saida += struct.pack(">I", len(conteudo)) + tipo + conteudo
        saida += struct.pack(">I", zlib.crc32(tipo + conteudo) & 0xFFFFFFFF)
    return bytes(saida) if mudou else None


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__, file=sys.stderr)
        return 2
    tokens = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    claro, escuro = rgb(tokens["light-accent"]), rgb(tokens["dark-accent"])
    total = 0
    for tema in map(Path, sys.argv[2:]):
        for png in sorted(tema.glob("gtk-*/assets/*.png")):
            novo = recolorir(png.read_bytes(), escuro if "-dark" in png.name else claro)
            if novo is not None:
                png.write_bytes(novo)
                total += 1
    print(f"recolorir-assets: {total} images in the accent color")
    return 0


if __name__ == "__main__":
    sys.exit(main())
