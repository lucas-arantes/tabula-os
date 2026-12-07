#!/usr/bin/env python3
"""Checks the static website in site/ without a network or a browser.

  tools/verificar-site.py          check every page; exit 1 on any problem

For each HTML page:
  - tags are balanced and properly nested; <html> has a lang attribute;
  - one <h1>, and headings never skip a level going down;
  - every <img> has an alt attribute; ids are unique;
  - local links, images and stylesheets point at files that exist, and
    #fragments point at ids that exist in the target page;
  - nothing is loaded from another site (no CDNs, fonts, analytics): only
    <a href> may point outside; scripts are local files (no inline code)
    and there is no inline style;
  - the visible text has no em or en dashes (house style for public text).

For the stylesheet:
  - every token copy (--core-*, --profile-*, --light-*, --dark-*) matches
    design/tokens.yaml;
  - the text and background pairs the site uses reach WCAG AA contrast;
  - url() references exist;
  - the download switch hides exactly one of the two states.

And the teacher pages (primeira-aula.html, plano-*.html) match what
tools/gerar-site-professores.py builds from docs/professores/.
"""

from __future__ import annotations

import importlib.util
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
CSS = SITE / "assets" / "css" / "site.css"

sys.path.insert(0, str(ROOT / "design"))
import gen_tokens  # noqa: E402

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
# Attributes that load something; they must stay on this site.
LOADS = {
    ("link", "href"),
    ("img", "src"),
    ("img", "srcset"),
    ("source", "src"),
    ("source", "srcset"),
    ("script", "src"),
}

# Text/background pairs the stylesheet uses, by token name: (fg, bg, minimum).
# 4.5 is WCAG AA for body text, 3 for large text, focus rings and control borders.
PAIRS = [
    # light theme
    ("core-grafite", "core-papel", 4.5),
    ("core-grafite", "light-titlebar", 4.5),
    ("core-grafite", "light-view", 4.5),
    ("light-text-secondary", "core-papel", 4.5),
    ("light-text-secondary", "light-titlebar", 4.5),
    ("light-text-secondary", "light-view", 4.5),
    ("light-link", "core-papel", 4.5),
    ("light-link", "light-titlebar", 4.5),
    ("light-link", "light-view", 4.5),
    ("light-focus", "core-papel", 3),
    ("light-focus", "light-view", 3),
    ("light-border-control", "core-papel", 3),
    ("core-grafite", "core-giz", 4.5),
    ("core-papel", "core-lousa", 4.5),
    ("dark-text-secondary", "core-lousa", 4.5),
    ("core-papel", "light-panel-hover", 4.5),
    ("core-giz", "core-lousa", 3),
    ("profile-infantil-forte", "profile-infantil-suave", 4.5),
    ("profile-fundamental-forte", "profile-fundamental-suave", 4.5),
    ("profile-medio-forte", "profile-medio-suave", 4.5),
    ("profile-professor-forte", "profile-professor-suave", 4.5),
    ("profile-familia-forte", "profile-familia-suave", 4.5),
    ("profile-infantil-forte", "light-view", 4.5),
    ("profile-fundamental-forte", "light-view", 4.5),
    ("profile-medio-forte", "light-view", 4.5),
    ("profile-professor-forte", "light-view", 4.5),
    ("profile-familia-forte", "light-view", 4.5),
    # dark theme
    ("dark-text", "dark-bg", 4.5),
    ("dark-text", "core-grafite", 4.5),
    ("dark-text", "dark-view", 4.5),
    ("dark-text-secondary", "dark-bg", 4.5),
    ("dark-text-secondary", "core-grafite", 4.5),
    ("dark-text-secondary", "dark-view", 4.5),
    ("dark-link", "dark-bg", 4.5),
    ("dark-link", "core-grafite", 4.5),
    ("dark-link", "dark-view", 4.5),
    ("dark-text", "dark-panel", 4.5),
    ("dark-text-secondary", "dark-panel", 4.5),
    ("dark-text", "dark-panel-hover", 4.5),
    ("core-giz", "dark-bg", 3),
    ("core-giz", "dark-view", 3),
    ("core-giz", "dark-panel", 3),
    ("dark-border-control", "dark-bg", 3),
    ("profile-infantil-escuro", "dark-view", 4.5),
    ("profile-fundamental-escuro", "dark-view", 4.5),
    ("profile-medio-escuro", "dark-view", 4.5),
    ("profile-professor-escuro", "dark-view", 4.5),
    ("profile-familia-escuro", "dark-view", 4.5),
]

TOKEN_COPY = re.compile(r"--((?:core|profile|light|dark)-[a-z0-9-]+):\s*(#[0-9A-Fa-f]{6,8})\s*;")
CSS_URL = re.compile(r"url\(\s*[\"']?([^\"')]+)[\"']?\s*\)")
SWITCH = re.compile(r"\.download-(aberto|fechado)\s*\{\s*display:\s*none\s*!important;\s*\}")


class Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.errors: list[str] = []
        self.stack: list[tuple[str, int]] = []
        self.ids: dict[str, int] = {}
        self.refs: list[tuple[str, str, int]] = []  # (tag.attr, url, line)
        self.headings: list[tuple[int, int]] = []
        self.lang: str | None = None
        self.text: list[tuple[str, int]] = []
        self.skip_text = 0
        self.in_script = False

    def error_at(self, message: str) -> None:
        self.errors.append(f"line {self.getpos()[0]}: {message}")

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        line = self.getpos()[0]
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang")
        if tag == "script" and not a.get("src"):
            self.error_at("inline <script>; put the code in a file under assets/js/")
        if "style" in a:
            self.error_at(f"inline style on <{tag}>; use site.css")
        if "id" in a and a["id"]:
            if a["id"] in self.ids:
                self.error_at(f"duplicate id {a['id']!r}")
            self.ids[a["id"]] = line
        if re.fullmatch(r"h[1-6]", tag):
            self.headings.append((int(tag[1]), line))
        if tag == "img" and "alt" not in a:
            self.error_at("<img> without alt")
        for name, value in attrs:
            if value is None:
                continue
            if (tag, name) in LOADS or (tag == "a" and name == "href"):
                urls = [part.split()[0] for part in value.split(",") if part.strip()] if name == "srcset" else [value]
                for url in urls:
                    self.refs.append((f"{tag}.{name}", url, line))
        if tag in ("style", "svg", "script"):
            self.skip_text += 1
        self.in_script = tag == "script"
        if tag not in VOID:
            self.stack.append((tag, line))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        # Self-closing syntax (<path ... />) inside inline SVG.
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag in VOID:
            self.error_at(f"end tag for void element </{tag}>")
            return
        if not self.stack:
            self.error_at(f"</{tag}> with nothing open")
            return
        open_tag, open_line = self.stack.pop()
        if open_tag != tag:
            self.error_at(f"</{tag}> closes <{open_tag}> opened on line {open_line}")
        if tag in ("style", "svg", "script"):
            self.skip_text -= 1
        self.in_script = False

    def handle_data(self, data: str) -> None:
        if self.in_script and data.strip():
            self.error_at("inline code in <script>; put it in a file under assets/js/")
        if not self.skip_text and data.strip():
            self.text.append((data, self.getpos()[0]))


def check_page(path: Path, pages: dict[Path, Page]) -> list[str]:
    page = pages[path]
    errors = list(page.errors)
    for tag, line in page.stack:
        errors.append(f"line {line}: <{tag}> is never closed")
    if not page.lang:
        errors.append("<html> has no lang attribute")
    levels = [level for level, _ in page.headings]
    if levels.count(1) != 1:
        errors.append(f"expected exactly one <h1>, found {levels.count(1)}")
    previous = 0
    for level, line in page.headings:
        if level > previous + 1:
            errors.append(f"line {line}: <h{level}> after <h{previous}> skips a level")
        previous = level
    for text, line in page.text:
        if "—" in text or "–" in text:
            errors.append(f"line {line}: em or en dash in the text")
    for kind, url, line in page.refs:
        parts = urlsplit(url)
        if parts.scheme in ("http", "https", "mailto") or url.startswith("//"):
            if kind != "a.href":
                errors.append(f"line {line}: {kind} loads {url} from another site")
            continue
        if parts.scheme:
            errors.append(f"line {line}: unexpected link {url}")
            continue
        if url.startswith("/"):
            errors.append(f"line {line}: {url} is absolute; use a relative link so the site works under any path")
            continue
        target = (path.parent / unquote(parts.path)).resolve() if parts.path else path
        if not target.is_file():
            errors.append(f"line {line}: {url} points at a missing file")
            continue
        if parts.fragment and target.suffix == ".html":
            if parts.fragment not in pages[target].ids:
                errors.append(f"line {line}: #{parts.fragment} does not exist in {target.name}")
    return errors


def check_css() -> list[str]:
    errors = []
    css = CSS.read_text(encoding="utf-8")
    flat = gen_tokens.flatten(gen_tokens.load())
    copies = TOKEN_COPY.findall(css)
    if not copies:
        errors.append("no token copies found")
    for name, value in copies:
        if name not in flat:
            errors.append(f"--{name} is not a token in design/tokens.yaml")
        elif str(flat[name]).upper() != value.upper():
            errors.append(f"--{name} is {value}, but tokens.yaml says {flat[name]}")
    for fg, bg, minimum in PAIRS:
        ratio = gen_tokens.contrast(str(flat[fg]), str(flat[bg]))
        if ratio < minimum:
            errors.append(f"{fg} on {bg}: contrast {ratio:.2f}, needs {minimum}")
    for url in CSS_URL.findall(css):
        if urlsplit(url).scheme or url.startswith("/"):
            errors.append(f"url({url}) must be a relative path to a file in site/")
        elif not (CSS.parent / url).resolve().is_file():
            errors.append(f"url({url}) points at a missing file")
    switch = SWITCH.findall(css)
    if len(switch) != 1:
        errors.append("the download switch must hide exactly one of .download-aberto and .download-fechado")
    return errors


def check_teacher_pages() -> list[str]:
    script = ROOT / "tools" / "gerar-site-professores.py"
    spec = importlib.util.spec_from_file_location("gerar_site_professores", script)
    assert spec and spec.loader
    gerador = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gerador)
    modelo = gerador.MODELO.read_text(encoding="utf-8")
    errors = []
    for fonte, destino in gerador.PAGINAS.items():
        try:
            novo = gerador.pagina(fonte, modelo)
        except gerador.ErroMarkdown as erro:
            errors.append(f"docs/professores/{fonte}: {erro}")
            continue
        alvo = SITE / destino
        if not alvo.is_file() or alvo.read_text(encoding="utf-8") != novo:
            errors.append(f"site/{destino} differs from docs/professores/{fonte}; run tools/gerar-site-professores.py")
    return errors


def main() -> int:
    paths = sorted(p.resolve() for p in SITE.rglob("*.html"))
    pages: dict[Path, Page] = {}
    for path in paths:
        page = Page()
        page.feed(path.read_text(encoding="utf-8"))
        page.close()
        pages[path] = page
    failed = False
    for path in paths:
        for error in check_page(path, pages):
            print(f"{path.relative_to(ROOT)}: {error}")
            failed = True
    for error in check_css():
        print(f"{CSS.relative_to(ROOT)}: {error}")
        failed = True
    for error in check_teacher_pages():
        print(error)
        failed = True
    if not failed:
        print(f"{len(paths)} pages and the stylesheet ok")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
