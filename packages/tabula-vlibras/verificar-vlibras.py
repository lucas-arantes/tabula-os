#!/usr/bin/env python3
"""Audits the VLibras add-on for Firefox before Tabula packages it.

  python3 -I verificar-vlibras.py --id ID --versao VERSAO ARQUIVO.xpi

Prints "vlibras VERSAO: auditoria ok" and exits 0, or prints one line per
problem ("vlibras: <member>: <reason>") and exits 1. The checks:

1. Mozilla signed it: META-INF/mozilla.rsa and META-INF/cose.sig exist.
2. manifest.json has this gecko id and version, asks for no permission beyond
   PERMISSOES, and declares no required data collection other than "none".
3. Every text member (.js, .cjs, .mjs, .html, .htm, .xhtml, .svg, .css, .json),
   except IGNORADOS:
   a. does not bundle the PostHog client (posthog-js) or start it with a
      project key (.init("phc_...");
   b. if it names PostHog at all, it also holds the null client stub
      ``= (async () => null)()`` that 7.0.0 compiles in its place. The build
      setting VITE_PUBLIC_POSTHOG_ENABLED is "true" in 7.0.0, so only the stub
      shows that nothing is sent;
   c. names no web address outside HOSTS and *.vlibras.gov.br. An address is
      http(s):// or ws(s):// followed by a host, also with JSON's escaped
      slashes (a backslash before each /), or a protocol-relative //host in
      quotes or in a CSS url(). PostHog's address (us.i.posthog.com) passes
      only as the exact build setting
      VITE_PUBLIC_POSTHOG_HOST:"https://us.i.posthog.com" that 7.0.0 holds;
      anywhere else it fails like any other unknown address.

Limits: binary members (the Unity player's .unityweb and .wasm files, fonts,
images) are not scanned, and the audit does not see an address built at run
time from pieces or written with other escapes (unicode escapes, base64).
The pinned checksum in vlibras.lock and a reading by hand of each new version
cover the rest.

Standard library only; the add-on is read in memory and nothing is unpacked.
"""

from __future__ import annotations

import argparse
import io
import json
import re
import sys
import zipfile

ASSINATURA = ("META-INF/mozilla.rsa", "META-INF/cose.sig")
PERMISSOES = frozenset({"storage", "windows", "tabs", "menus", "<all_urls>"})
# .svg, .xhtml and .css can run script or load remote resources in an add-on too.
EXTENSOES_TEXTO = (".js", ".cjs", ".mjs", ".html", ".htm", ".xhtml", ".svg", ".css", ".json")
# A developer demo page left in the bundle (it loads picsum.photos and http://127.0.0.1:5500).
# Nothing opens it: the popup is the index.html at the root.
IGNORADOS = frozenset({"app/index.html"})
HOSTS = frozenset(
    {
        "www.w3.org",
        "tailwindcss.com",
        "v3.tailwindcss.com",
        "github.com",
        "tanstack.com",
        "www.gov.br",
        "x.com",
        "www.youtube.com",
        "www.instagram.com",
        "www.facebook.com",
        "pt.wiktionary.org",
    }
)
DOMINIO_VLIBRAS = ".vlibras.gov.br"

INIT_POSTHOG = re.compile(r"\.init\(\s*[`'\"]phc_")
STUB_NULO = re.compile(r"=\s*\(\s*async\s*\(\s*\)\s*=>\s*null\s*\)\s*\(\s*\)")
ENDERECO = re.compile(r"(?:https?|wss?)://([a-z0-9.-]+)", re.IGNORECASE)
# A protocol-relative address in a string or a CSS url(): "//host.tld/...".
RELATIVO = re.compile(r"""[\"'`(]\s*//([a-z0-9-]+(?:\.[a-z0-9-]+)+)""", re.IGNORECASE)
# PostHog's address is still in 7.0.0's build settings, unused: rule b shows that the client is the
# null stub. Only this exact setting is let through; any other mention of the host is reported.
AJUSTE_POSTHOG = re.compile(r"""VITE_PUBLIC_POSTHOG_HOST\s*:\s*(["'])https://us\.i\.posthog\.com\1""")


def _gecko(manifesto: dict) -> dict:
    for chave in ("browser_specific_settings", "applications"):
        valor = manifesto.get(chave)
        if isinstance(valor, dict) and isinstance(valor.get("gecko"), dict):
            return valor["gecko"]
    return {}


def _manifesto(dados: bytes, id_esperado: str, versao: str) -> list[str]:
    try:
        manifesto = json.loads(dados)
    except ValueError:
        return ["manifest.json: not valid JSON"]
    if not isinstance(manifesto, dict):
        return ["manifest.json: not a JSON object"]
    problemas = []
    gecko = _gecko(manifesto)
    if gecko.get("id") != id_esperado:
        problemas.append(f"manifest.json: gecko id is {gecko.get('id')!r}, expected {id_esperado!r}")
    if manifesto.get("version") != versao:
        problemas.append(f"manifest.json: version is {manifesto.get('version')!r}, expected {versao!r}")
    for chave in ("permissions", "optional_permissions", "host_permissions"):
        pedidas = manifesto.get(chave, [])
        if not isinstance(pedidas, list):
            problemas.append(f"manifest.json: {chave} is not a list")
            continue
        for permissao in pedidas:
            if permissao not in PERMISSOES:
                problemas.append(f"manifest.json: {chave} asks for {permissao!r}")
    coleta = gecko.get("data_collection_permissions", manifesto.get("data_collection_permissions"))
    if coleta is not None:
        exigida = coleta.get("required", []) if isinstance(coleta, dict) else coleta
        if not isinstance(exigida, list) or any(item != "none" for item in exigida):
            problemas.append(f"manifest.json: data_collection_permissions requires {exigida!r}")
    return problemas


def _texto(nome: str, texto: str) -> list[str]:
    problemas = []
    if "posthog-js" in texto:
        problemas.append(f"{nome}: bundles the PostHog client (posthog-js)")
    if INIT_POSTHOG.search(texto):
        problemas.append(f"{nome}: starts PostHog with a project key")
    if "posthog" in texto.lower() and not STUB_NULO.search(texto):
        problemas.append(f"{nome}: names PostHog without the null client stub")
    # JSON writes "/" as "\/"; read the addresses with the slashes put back.
    enderecos = AJUSTE_POSTHOG.sub("", texto.replace("\\/", "/"))
    achados = [*ENDERECO.finditer(enderecos), *RELATIVO.finditer(enderecos)]
    hosts = {m.group(1).lower().rstrip(".") for m in achados}
    for host in sorted(hosts):
        if host not in HOSTS and not host.endswith(DOMINIO_VLIBRAS):
            problemas.append(f"{nome}: unknown address {host}")
    return problemas


def auditar(dados: bytes, id_esperado: str, versao: str) -> list[str]:
    """The problems found in the add-on, as "<member>: <reason>"; empty when it passes.

    Raises zipfile.BadZipFile when the data is not a zip file."""
    with zipfile.ZipFile(io.BytesIO(dados)) as xpi:
        nomes = [info.filename for info in xpi.infolist() if not info.is_dir()]
        problemas = [f"{membro}: missing (the add-on is not signed)" for membro in ASSINATURA if membro not in nomes]
        if "manifest.json" in nomes:
            problemas += _manifesto(xpi.read("manifest.json"), id_esperado, versao)
        else:
            problemas.append("manifest.json: missing")
        for nome in sorted(nomes):
            if nome in IGNORADOS or not nome.lower().endswith(EXTENSOES_TEXTO):
                continue
            problemas += _texto(nome, xpi.read(nome).decode("utf-8", errors="replace"))
    return problemas


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audits the VLibras add-on before it is packaged.")
    parser.add_argument("--id", required=True, help="expected gecko id")
    parser.add_argument("--versao", required=True, help="expected version")
    parser.add_argument("arquivo", help="the .xpi file")
    args = parser.parse_args(argv)
    try:
        with open(args.arquivo, "rb") as f:
            dados = f.read()
    except OSError as erro:
        print(f"vlibras: {args.arquivo}: {erro.strerror}")
        return 1
    try:
        problemas = auditar(dados, args.id, args.versao)
    except zipfile.BadZipFile:
        problemas = [f"{args.arquivo}: not a zip file"]
    if problemas:
        for problema in problemas:
            print(f"vlibras: {problema}")
        return 1
    print(f"vlibras {args.versao}: auditoria ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
