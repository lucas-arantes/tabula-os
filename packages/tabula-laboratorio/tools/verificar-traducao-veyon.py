#!/usr/bin/python3
"""Checks Tabula's pt_BR corrections for Veyon 4.9.5.

usage: verificar-traducao-veyon.py UPSTREAM.ts TABULA.ts [MERGED.ts]

- every message in TABULA.ts exists in UPSTREAM.ts (same context, source and
  comment), so a Veyon update that renames a string shows up here;
- every message is translated (plural forms included) and keeps the source's
  placeholders (%1..%99, %n), HTML tags, <PARAMETER> names and line breaks;
- no em or en dashes (Tabula's writing rule);
- with MERGED.ts (lconvert's output), Tabula's text won the merge.
"""

from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter

MARCAS = re.compile(r"%(?:\d{1,2}|n)|</?[a-zA-Z][^<>]*>|<[A-Z][A-Z0-9_-]*>")


def mensagens(caminho: str) -> dict[tuple, ET.Element]:
    raiz = ET.parse(caminho).getroot()
    resultado = {}
    for contexto in raiz.iter("context"):
        nome = contexto.findtext("name")
        for m in contexto.iter("message"):
            resultado[(nome, m.findtext("source"), m.findtext("comment"))] = m
    return resultado


def textos(m: ET.Element) -> list[str]:
    t = m.find("translation")
    if t is None:
        return []
    formas = t.findall("numerusform")
    return [f.text or "" for f in formas] if formas else [t.text or ""]


def marcas(texto: str) -> Counter:
    # Tags only by name: a translation may reorder attributes but keeps the tag.
    return Counter(
        re.sub(r"\s.*", ">", x) if x.startswith("<") and not x[1:2].isupper() else x for x in MARCAS.findall(texto)
    )


def main(upstream: str, tabula: str, mesclado: str | None = None) -> int:
    base = mensagens(upstream)
    nossas = mensagens(tabula)
    problemas = []
    for chave, m in nossas.items():
        contexto, fonte, _comentario = chave
        rotulo = f"{contexto}: {fonte[:60]!r}"
        if chave not in base:
            problemas.append(f"{rotulo}: not in Veyon's translation file")
            continue
        t = m.find("translation")
        formas = textos(m)
        if (
            t is None
            or t.get("type") in ("unfinished", "obsolete", "vanished")
            or not formas
            or not all(f.strip() for f in formas)
        ):
            problemas.append(f"{rotulo}: not translated")
            continue
        esperado = marcas(fonte)
        for forma in formas:
            # %n may be left out of a singular form.
            achado = marcas(forma)
            if m.get("numerus") == "yes":
                achado["%n"] = esperado["%n"]
            if achado != esperado:
                problemas.append(f"{rotulo}: placeholders {dict(esperado)} became {dict(achado)}")
            if forma.count("\n") != fonte.count("\n"):
                problemas.append(f"{rotulo}: line breaks differ")
            if "—" in forma or "–" in forma:
                problemas.append(f"{rotulo}: em or en dash")
    if mesclado:
        final = mensagens(mesclado)
        for chave, m in nossas.items():
            if chave in final and textos(final[chave]) != textos(m):
                problemas.append(f"{chave[0]}: {chave[1][:60]!r}: Veyon's text won the merge")
    for p in problemas:
        print(p, file=sys.stderr)
    print(f"{len(nossas)} corrections, {len(problemas)} problem(s)")
    return 1 if problemas else 0


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    sys.exit(main(*sys.argv[1:]))
