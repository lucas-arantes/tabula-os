"""Checks and builds Tabula's corrections to Xfce's pt_BR translations.

Some Xfce text in Debian trixie is in European Portuguese or has typos, like
"Criar ligação para URL..." in the desktop menu. Each lang/DOMAIN.po holds
Tabula's text for those messages only. Above each message, a "# Debian:"
comment holds the text Debian ships, as a Python string literal (so an
invisible character can be written as \\u202d).

The .mo files go to /usr/share/locale/pt_BR.UTF-8/LC_MESSAGES. With
LANG=pt_BR.UTF-8 (Tabula's) and no LANGUAGE, glibc's gettext looks there
before pt_BR, one message at a time: Debian's catalogue still gives every
other message, and Debian's files stay untouched when Xfce is updated. The
folder must have the exact name of LANG. glibc also looks in pt_BR.utf8 for
a pt_BR.UTF-8 session, but only for the first message a program asks for.

Usage: correcoes-pt-br.py [--debian PASTA] [--saida PASTA] DOMINIO.po...

Each correction must be translated and not fuzzy, keep the English text's
printf placeholders, mnemonic (_) and line breaks, have no em or en dash and
no invisible character, and differ from Debian's text.
--debian PASTA, Debian's /usr/share/locale/pt_BR/LC_MESSAGES: every corrected
  message is still in Debian's DOMINIO.mo, with the text of its "# Debian:"
  comment. An Xfce update that changes either fails the package build.
--saida PASTA: msgfmt builds PASTA/DOMINIO.mo, which must give every
  correction.
"""

from __future__ import annotations

import argparse
import ast
import gettext
import os
import re
import subprocess
import sys
import unicodedata
from dataclasses import dataclass, field

# printf conversions as Xfce writes them (%s, %d, %u, %X, %1$s, %.*s); %% is
# a percent sign, not a placeholder.
FORMATO = re.compile(r"%(?:\d+\$)?[-+ #0']*(?:\*|\d+)?(?:\.(?:\*|\d+))?(?:hh|h|ll|l|z)?[a-zA-Z%]")
# A GTK mnemonic: one underscore ("__" is a literal one).
MNEMONICO = re.compile(r"(?<!_)_(?!_)")
CHAVE = re.compile(r'^(msgctxt|msgid_plural|msgid|msgstr(?:\[\d+\])?) (".*")$')


@dataclass
class Correcao:
    linha: int
    campos: dict[str, str] = field(default_factory=dict)
    debian: str | None = None
    marcas: list[str] = field(default_factory=list)

    @property
    def msgid(self) -> str:
        return self.campos.get("msgid", "")

    @property
    def msgstr(self) -> str:
        return self.campos.get("msgstr", "")


def ler(caminho: str) -> tuple[str, list[Correcao]]:
    """The header and the messages of a .po file in the form lang/ uses."""
    cabecalho = ""
    correcoes = []
    atual: Correcao | None = None
    chave = None
    with open(caminho, encoding="utf-8") as f:
        linhas = f.read().split("\n")
    for n, linha in enumerate(linhas + [""], start=1):
        if not linha.strip():
            if atual is not None and atual.campos:
                if atual.msgid == "":
                    cabecalho = atual.msgstr
                else:
                    correcoes.append(atual)
            atual, chave = None, None
            continue
        if atual is None:
            atual = Correcao(linha=n)
        if linha.startswith("# Debian:"):
            atual.debian = ast.literal_eval(linha[len("# Debian:") :].strip())
        elif linha.startswith("#,"):
            atual.marcas += [m.strip() for m in linha[2:].split(",")]
        elif linha.startswith("#"):
            continue
        elif m := CHAVE.match(linha):
            chave = m.group(1)
            atual.campos[chave] = ast.literal_eval(m.group(2))
        elif linha.startswith('"') and chave:
            atual.campos[chave] += ast.literal_eval(linha)
        else:
            raise ValueError(f"{caminho}:{n}: unexpected line {linha!r}")
    return cabecalho, correcoes


def placeholders(texto: str) -> list[str]:
    return sorted(x for x in FORMATO.findall(texto) if x != "%%")


def problemas_da_correcao(c: Correcao) -> list[str]:
    p = []
    if set(c.campos) != {"msgid", "msgstr"}:
        p.append("only msgid and msgstr (no context, no plural)")
    if "fuzzy" in c.marcas:
        p.append("marked fuzzy (msgfmt would leave it out)")
    if not c.msgstr.strip():
        p.append("not translated")
        return p
    if c.debian is None:
        p.append('no "# Debian:" comment with the text Debian ships')
    elif c.debian == c.msgstr:
        p.append("same text as Debian's")
    if placeholders(c.msgstr) != placeholders(c.msgid):
        p.append(f"placeholders {placeholders(c.msgid)} became {placeholders(c.msgstr)}")
    if min(len(MNEMONICO.findall(c.msgid)), 1) != len(MNEMONICO.findall(c.msgstr)):
        p.append("the English text and the correction differ in mnemonics (_)")
    if c.msgstr.count("\n") != c.msgid.count("\n"):
        p.append("line breaks differ")
    if c.msgid == c.msgid.strip() and c.msgstr != c.msgstr.strip():
        p.append("spaces at the start or end")
    if "—" in c.msgstr or "–" in c.msgstr:
        p.append("em or en dash")
    if any(unicodedata.category(ch) == "Cf" for ch in c.msgstr):
        p.append("invisible character")
    return p


def catalogo(caminho: str) -> gettext.GNUTranslations:
    with open(caminho, "rb") as f:
        return gettext.GNUTranslations(f)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="Checks and builds Tabula's corrections to Xfce's pt_BR text.")
    ap.add_argument("--debian", metavar="PASTA", help="Debian's pt_BR LC_MESSAGES folder")
    ap.add_argument("--saida", metavar="PASTA", help="where msgfmt writes DOMINIO.mo")
    ap.add_argument("arquivos", nargs="+", metavar="DOMINIO.po")
    args = ap.parse_args(argv)

    problemas = []
    total = 0
    for po in args.arquivos:
        dominio = os.path.basename(po).removesuffix(".po")
        try:
            cabecalho, correcoes = ler(po)
        except (OSError, ValueError, SyntaxError) as e:
            problemas.append(f"{po}: {e}")
            continue
        total += len(correcoes)
        if "Language: pt_BR\n" not in cabecalho or "charset=UTF-8" not in cabecalho:
            problemas.append(f"{po}: the header needs Language: pt_BR and charset=UTF-8")
        if not correcoes:
            problemas.append(f"{po}: no corrections")
        vistos = set()
        for c in correcoes:
            rotulo = f"{po}:{c.linha}: {c.msgid[:60]!r}"
            if c.msgid in vistos:
                problemas.append(f"{rotulo}: corrected twice")
            vistos.add(c.msgid)
            problemas += [f"{rotulo}: {x}" for x in problemas_da_correcao(c)]

        if args.debian:
            original = os.path.join(args.debian, f"{dominio}.mo")
            try:
                deb = catalogo(original)
            except OSError as e:
                problemas.append(f"{po}: Debian's catalogue: {e}")
            else:
                for c in correcoes:
                    rotulo = f"{po}:{c.linha}: {c.msgid[:60]!r}"
                    texto = deb.gettext(c.msgid)
                    if texto == c.msgid:
                        problemas.append(f"{rotulo}: not in {original} (did Xfce change the English text?)")
                    elif c.debian is not None and texto != c.debian:
                        problemas.append(
                            f"{rotulo}: Debian's text is now {texto!r}: check the correction, then update its comment"
                        )

        if args.saida:
            os.makedirs(args.saida, exist_ok=True)
            mo = os.path.join(args.saida, f"{dominio}.mo")
            r = subprocess.run(["msgfmt", "--check", "-o", mo, po], capture_output=True, text=True)
            if r.returncode != 0:
                problemas.append(f"{po}: msgfmt failed: {r.stderr.strip()}")
                continue
            feito = catalogo(mo)
            for c in correcoes:
                if feito.gettext(c.msgid) != c.msgstr:
                    problemas.append(f"{mo}: {c.msgid[:60]!r} is not Tabula's text")

    for p in problemas:
        print(p, file=sys.stderr)
    print(f"correcoes-pt-br: {total} corrections in {len(args.arquivos)} catalogues, {len(problemas)} problem(s)")
    return 1 if problemas else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
