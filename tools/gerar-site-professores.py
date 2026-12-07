#!/usr/bin/env python3
"""Builds the website's teacher pages from the guides in docs/professores/.

  tools/gerar-site-professores.py          write site/primeira-aula.html and the plans
  tools/gerar-site-professores.py --check  exit 1 if a page differs from its guide

The Markdown in docs/professores/ is the only source: edit it there and run
this script. The pages reuse the header and footer of site/documentacao.html,
so a change to the site's menu reaches them on the next run.

Only the Markdown the guides use is supported: # and ## and ### headings,
paragraphs, "- " and "1. " lists, **bold**, *italic*, `code` and [links](...).
Links to the other teacher guides stay on the site; any other relative link
points at the file in the GitHub repository.
"""

from __future__ import annotations

import html
import posixpath
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONTE = ROOT / "docs" / "professores"
SITE = ROOT / "site"
MODELO = SITE / "documentacao.html"
REPO = "https://github.com/lucas-arantes/tabula-os/blob/main/"

# Markdown file -> page in site/, in the order they are listed.
PAGINAS = {
    "primeira-aula.md": "primeira-aula.html",
    "plano-contar.md": "plano-contar.html",
    "plano-desenhar.md": "plano-desenhar.html",
    "plano-programar.md": "plano-programar.html",
}
GUIA = PAGINAS["primeira-aula.md"]


class ErroMarkdown(Exception):
    pass


def link(destino: str) -> str:
    """Maps a link in a guide to where it points from the site."""
    if re.match(r"[a-z]+:", destino) or destino.startswith("#"):
        return destino
    caminho, _, ancora = destino.partition("#")
    if caminho in PAGINAS:
        alvo = PAGINAS[caminho]
    else:
        alvo = REPO + posixpath.normpath(posixpath.join("docs/professores", caminho))
    return alvo + ("#" + ancora if ancora else "")


def em_linha(texto: str) -> str:
    """Inline Markdown to HTML: code, links, bold and italic."""
    partes = re.split(r"(`[^`]+`)", texto)
    saida = []
    for parte in partes:
        if parte.startswith("`") and parte.endswith("`") and len(parte) > 1:
            saida.append("<code>" + html.escape(parte[1:-1], quote=False) + "</code>")
            continue
        parte = html.escape(parte, quote=False)
        parte = re.sub(
            r"\[([^\]]+)\]\(([^)\s]+)\)",
            lambda m: f'<a href="{html.escape(link(html.unescape(m.group(2))))}">{m.group(1)}</a>',
            parte,
        )
        parte = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", parte)
        parte = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", parte)
        saida.append(parte)
    return "".join(saida)


def converter(markdown: str) -> tuple[str, str, str]:
    """Returns (title, first paragraph as plain text, body HTML without the title)."""
    titulo = ""
    primeiro = ""
    corpo: list[str] = []
    paragrafo: list[str] = []
    lista: str | None = None

    def fechar_paragrafo() -> None:
        nonlocal primeiro
        if paragrafo:
            texto = " ".join(paragrafo)
            if not primeiro and not corpo:
                primeiro = texto
            else:
                corpo.append(f"<p>{em_linha(texto)}</p>")
            paragrafo.clear()

    def fechar_lista() -> None:
        nonlocal lista
        if lista:
            corpo.append(f"</{lista}>")
            lista = None

    for numero, linha in enumerate(markdown.splitlines(), 1):
        linha = linha.rstrip()
        if not linha.strip():
            fechar_paragrafo()
            fechar_lista()
            continue
        titulo_md = re.match(r"(#{1,3}) (.+)", linha)
        item = re.match(r"(?:(- )|(\d+)\. )(.+)", linha)
        if titulo_md:
            fechar_paragrafo()
            fechar_lista()
            nivel = len(titulo_md.group(1))
            if nivel == 1:
                if titulo:
                    raise ErroMarkdown(f"linha {numero}: mais de um título #")
                titulo = titulo_md.group(2)
            else:
                corpo.append(f"<h{nivel}>{em_linha(titulo_md.group(2))}</h{nivel}>")
        elif item:
            fechar_paragrafo()
            tipo = "ul" if item.group(1) else "ol"
            if lista != tipo:
                fechar_lista()
                corpo.append(f"<{tipo}>")
                lista = tipo
            corpo.append(f"<li>{em_linha(item.group(3))}</li>")
        elif linha.startswith(("  ", "\t")) and lista:
            # Continuation of the previous list item.
            corpo[-1] = corpo[-1][: -len("</li>")] + " " + em_linha(linha.strip()) + "</li>"
        elif re.match(r"(?:[*+] |>|\||```)", linha.lstrip()):
            raise ErroMarkdown(f"linha {numero}: Markdown que este script não conhece: {linha.strip()[:40]}")
        else:
            fechar_lista()
            paragrafo.append(linha.strip())
    fechar_paragrafo()
    fechar_lista()
    if not titulo:
        raise ErroMarkdown("falta o título #")
    return titulo, primeiro, "\n".join(corpo)


def texto_puro(trecho_html: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", trecho_html))


def pagina(fonte: str, modelo: str) -> str:
    titulo, primeiro, corpo = converter((FONTE / fonte).read_text(encoding="utf-8"))
    inicio, _, resto = modelo.partition('<main id="conteudo">')
    _, _, fim = resto.partition("</main>")
    if not fim:
        raise ErroMarkdown(f'{MODELO.name}: não achei <main id="conteudo"> e </main>')
    descricao = texto_puro(em_linha(primeiro)) if primeiro else f"{titulo}. Material do Tabula para o professor."
    inicio = re.sub(r"<title>[^<]*</title>", f"<title>{html.escape(titulo)} | Tabula</title>", inicio, count=1)
    inicio = re.sub(
        r'<meta name="description" content="[^"]*">',
        f'<meta name="description" content="{html.escape(descricao)}">',
        inicio,
        count=1,
    )
    inicio = inicio.replace(' aria-current="page"', "")
    abertura = f"    <p>{em_linha(primeiro)}</p>\n" if primeiro else ""
    voltar = ['<li><a href="index.html#professores">Material para o professor</a></li>']
    if fonte != "primeira-aula.md":
        voltar.insert(0, f'<li><a href="{GUIA}">Guia Primeira aula com o Tabula</a></li>')
    return (
        f"{inicio}"
        f"<!-- Gerado por tools/gerar-site-professores.py a partir de docs/professores/{fonte}.\n"
        "     Edite o guia, não esta página. -->\n"
        '<main id="conteudo">\n\n'
        '<div class="escuro cabeca-pagina">\n  <div class="limite">\n'
        f"    <h1>{em_linha(titulo)}</h1>\n"
        f"{abertura}"
        "  </div>\n</div>\n\n"
        '<div class="limite guia">\n  <article class="doc-conteudo">\n'
        f"{corpo}\n"
        '<nav class="guia-rodape" aria-label="Mais material">\n<ul>\n' + "\n".join(voltar) + "\n</ul>\n</nav>\n"
        "  </article>\n</div>\n\n"
        f"</main>{fim}"
    )


def main() -> int:
    verificar = "--check" in sys.argv[1:]
    modelo = MODELO.read_text(encoding="utf-8")
    diferentes = []
    for fonte, destino in PAGINAS.items():
        try:
            novo = pagina(fonte, modelo)
        except ErroMarkdown as erro:
            print(f"docs/professores/{fonte}: {erro}", file=sys.stderr)
            return 1
        alvo = SITE / destino
        atual = alvo.read_text(encoding="utf-8") if alvo.exists() else None
        if atual == novo:
            continue
        if verificar:
            diferentes.append(destino)
        else:
            alvo.write_text(novo, encoding="utf-8")
            print(f"site/{destino}")
    if diferentes:
        print(
            "desatualizadas em relação a docs/professores: "
            + ", ".join(f"site/{d}" for d in diferentes)
            + "; rode tools/gerar-site-professores.py",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
