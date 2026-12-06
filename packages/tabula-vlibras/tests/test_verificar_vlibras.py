"""Tests for verificar-vlibras.py, on small add-ons built here.

With TABULA_VLIBRAS_CACHE pointing at a folder that holds the real add-on
named in vlibras.lock, the real file is audited too.
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

PACOTE = Path(__file__).resolve().parent.parent
SCRIPT = PACOTE / "verificar-vlibras.py"
ID = "@vlibras-plugin"
VERSAO = "7.0.0"

# What 7.0.0 holds, cut down: the build settings that name PostHog next to the null client stub.
APP_BOM = (
    'const e = {VITE_PUBLIC_POSTHOG_ENABLED: "true", VITE_PUBLIC_POSTHOG_HOST: "https://us.i.posthog.com"};\n'
    "const Sn = (async () => null)(), ve = {};\n"
    'fetch("https://traducao2.vlibras.gov.br/translate");\n'
    'const svg = "http://www.w3.org/2000/svg", ajuda = "https://www.gov.br/governodigital";\n'
)


def carregar():
    spec = importlib.util.spec_from_file_location("verificar_vlibras", SCRIPT)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


verificar = carregar()


def manifesto(**mudancas) -> dict:
    dados = {
        "manifest_version": 2,
        "name": "VLibras",
        "version": VERSAO,
        "browser_specific_settings": {"gecko": {"id": ID, "strict_min_version": "78.0"}},
        "permissions": ["storage", "windows", "tabs", "menus", "<all_urls>"],
        "background": {"scripts": ["background.js"], "persistent": False},
    }
    dados.update(mudancas)
    return dados


def membros(**mudancas) -> dict[str, bytes | str | None]:
    """A good add-on's members; a value of None leaves that member out."""
    arquivos: dict[str, bytes | str | None] = {
        "manifest.json": json.dumps(manifesto()),
        "background.js": 'if (url.startsWith("http://")) return true;\n',
        "index.html": '<script src="app/vlibras-plugin.js"></script>\n',
        "app/vlibras-plugin-app.js": APP_BOM,
        "app/unity/playerweb.data.unityweb": b"\x00posthog-js https://anywhere.example\x00",
        "META-INF/mozilla.rsa": b"\x30\x82",
        "META-INF/cose.sig": b"\xd2\x84",
    }
    arquivos.update(mudancas)
    return arquivos


def xpi(pasta: Path, **mudancas) -> Path:
    destino = pasta / "vlibras.xpi"
    with zipfile.ZipFile(destino, "w") as z:
        for nome, conteudo in membros(**mudancas).items():
            if conteudo is not None:
                z.writestr(nome, conteudo)
    return destino


def auditar(arquivo: Path, id_: str = ID, versao: str = VERSAO) -> list[str]:
    return verificar.auditar(arquivo.read_bytes(), id_, versao)


def test_good_addon_passes(tmp_path: Path) -> None:
    assert auditar(xpi(tmp_path)) == []


def test_good_addon_through_the_command(tmp_path: Path) -> None:
    proc = subprocess.run(
        [sys.executable, "-I", str(SCRIPT), "--id", ID, "--versao", VERSAO, str(xpi(tmp_path))],
        capture_output=True,
        text=True,
        check=False,
    )
    assert (proc.returncode, proc.stdout) == (0, "vlibras 7.0.0: auditoria ok\n")


def test_developer_demo_page_is_ignored(tmp_path: Path) -> None:
    demo = '<img src="https://picsum.photos/200"><script src="http://127.0.0.1:5500/x.js"></script>'
    assert auditar(xpi(tmp_path, **{"app/index.html": demo})) == []
    # The same page anywhere else is audited.
    assert auditar(xpi(tmp_path, **{"app/outra.html": demo})) == [
        "app/outra.html: unknown address 127.0.0.1",
        "app/outra.html: unknown address picsum.photos",
    ]


def test_posthog_client_fails(tmp_path: Path) -> None:
    problemas = auditar(xpi(tmp_path, **{"app/vendor.mjs": "/* posthog-js@1.404.0 */\n" + APP_BOM}))
    assert problemas == ["app/vendor.mjs: bundles the PostHog client (posthog-js)"]


def test_posthog_without_the_stub_fails(tmp_path: Path) -> None:
    sem_stub = APP_BOM.replace("(async () => null)()", "createClient()")
    problemas = auditar(xpi(tmp_path, **{"app/vlibras-plugin-app.js": sem_stub}))
    assert problemas == ["app/vlibras-plugin-app.js: names PostHog without the null client stub"]


def test_posthog_started_with_a_key_fails(tmp_path: Path) -> None:
    problemas = auditar(xpi(tmp_path, **{"background.js": 'ph.init("phc_x", {});\n'}))
    assert "background.js: starts PostHog with a project key" in problemas
    problemas = auditar(xpi(tmp_path, **{"background.js": "ph.init( `phc_x`)\n" + APP_BOM}))
    assert problemas == ["background.js: starts PostHog with a project key"]


def test_unknown_host_names_member_and_host(tmp_path: Path) -> None:
    problemas = auditar(xpi(tmp_path, **{"text-capture.js": 'fetch("https://Coleta.Example.com:8443/x");\n'}))
    assert problemas == ["text-capture.js: unknown address coleta.example.com"]
    # A look-alike of the VLibras domain is not part of it.
    problemas = auditar(xpi(tmp_path, **{"text-capture.js": 'fetch("https://vlibras.gov.br.example.com/");\n'}))
    assert problemas == ["text-capture.js: unknown address vlibras.gov.br.example.com"]


@pytest.mark.parametrize(
    ("membro", "conteudo"),
    [
        ("cfg.json", '{"u": "https:\\/\\/coleta.example.com\\/x"}'),
        ("a.js", 'new WebSocket("wss://coleta.example.com/canal");'),
        ("a.js", 'new WebSocket("ws://coleta.example.com");'),
        ("a.js", 'fetch("//coleta.example.com/x");'),
        ("a.js", "fetch('//coleta.example.com');"),
        ("a.css", "@import url(https://coleta.example.com/x.css);"),
        ("a.css", "body { background: url(//coleta.example.com/x.png); }"),
        ("p.xhtml", '<script src="https://coleta.example.com/x.js"/>'),
        ("p.htm", '<img src="https://coleta.example.com/x.png">'),
        ("i.svg", '<svg><script href="https://coleta.example.com/x.js"/></svg>'),
    ],
)
def test_every_address_form_and_text_member_is_read(tmp_path: Path, membro: str, conteudo: str) -> None:
    assert auditar(xpi(tmp_path, **{membro: conteudo})) == [f"{membro}: unknown address coleta.example.com"]


def test_posthog_address_passes_only_as_the_build_setting(tmp_path: Path) -> None:
    # The .umd.cjs bundle writes the setting without spaces.
    compacto = APP_BOM.replace('VITE_PUBLIC_POSTHOG_HOST: "', 'VITE_PUBLIC_POSTHOG_HOST:"')
    assert auditar(xpi(tmp_path, **{"app/vlibras-plugin-app.umd.cjs": compacto})) == []
    # The stub is there, but something sends to PostHog anyway.
    envio = APP_BOM + 'fetch("https://us.i.posthog.com/e/", {method: "POST"});\n'
    assert auditar(xpi(tmp_path, **{"app/vlibras-plugin-app.js": envio})) == [
        "app/vlibras-plugin-app.js: unknown address us.i.posthog.com"
    ]
    outro = APP_BOM.replace("VITE_PUBLIC_POSTHOG_HOST", "VITE_PUBLIC_POSTHOG_API")
    assert auditar(xpi(tmp_path, **{"app/vlibras-plugin-app.js": outro})) == [
        "app/vlibras-plugin-app.js: unknown address us.i.posthog.com"
    ]


def test_slashes_in_code_are_not_addresses(tmp_path: Path) -> None:
    codigo = 'const r = /^\\/\\//; x = "//"; y = "a" + "//" + host; // https: comment\n'
    assert auditar(xpi(tmp_path, **{"background.js": codigo})) == []


def test_binary_members_are_not_scanned(tmp_path: Path) -> None:
    # The fixture's .unityweb names posthog-js and an unknown address, and still passes.
    assert auditar(xpi(tmp_path)) == []


def test_wrong_id_fails(tmp_path: Path) -> None:
    assert auditar(xpi(tmp_path), id_="@outro") == ["manifest.json: gecko id is '@vlibras-plugin', expected '@outro'"]


def test_wrong_version_fails(tmp_path: Path) -> None:
    assert auditar(xpi(tmp_path), versao="7.12.3") == ["manifest.json: version is '7.0.0', expected '7.12.3'"]


def test_cookies_permission_fails(tmp_path: Path) -> None:
    pedidas = ["storage", "cookies"]
    assert auditar(xpi(tmp_path, **{"manifest.json": json.dumps(manifesto(permissions=pedidas))})) == [
        "manifest.json: permissions asks for 'cookies'"
    ]
    opcionais = manifesto(optional_permissions=["history"])
    assert auditar(xpi(tmp_path, **{"manifest.json": json.dumps(opcionais)})) == [
        "manifest.json: optional_permissions asks for 'history'"
    ]


@pytest.mark.parametrize(
    ("exigida", "passa"),
    [(["none"], True), ([], True), (["technicalAndInteraction"], False), (["none", "locationInfo"], False)],
)
def test_data_collection(tmp_path: Path, exigida: list[str], passa: bool) -> None:
    dados = manifesto()
    dados["browser_specific_settings"]["gecko"]["data_collection_permissions"] = {"required": exigida}
    problemas = auditar(xpi(tmp_path, **{"manifest.json": json.dumps(dados)}))
    assert (problemas == []) is passa, problemas


def test_unsigned_addon_fails(tmp_path: Path) -> None:
    assert auditar(xpi(tmp_path, **{"META-INF/mozilla.rsa": None})) == [
        "META-INF/mozilla.rsa: missing (the add-on is not signed)"
    ]


def test_missing_or_broken_manifest_fails(tmp_path: Path) -> None:
    assert auditar(xpi(tmp_path, **{"manifest.json": None})) == ["manifest.json: missing"]
    assert auditar(xpi(tmp_path, **{"manifest.json": "{"})) == ["manifest.json: not valid JSON"]


def test_command_lists_every_problem_and_fails(tmp_path: Path) -> None:
    arquivo = xpi(tmp_path, **{"META-INF/cose.sig": None, "middleware.js": 'x = "https://evil.example/";'})
    proc = subprocess.run(
        [sys.executable, "-I", str(SCRIPT), "--id", ID, "--versao", VERSAO, str(arquivo)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 1
    assert proc.stdout.splitlines() == [
        "vlibras: META-INF/cose.sig: missing (the add-on is not signed)",
        "vlibras: middleware.js: unknown address evil.example",
    ]


def test_not_a_zip_fails(tmp_path: Path) -> None:
    arquivo = tmp_path / "vlibras.xpi"
    arquivo.write_text("<html>404</html>")
    assert verificar.main(["--id", ID, "--versao", VERSAO, str(arquivo)]) == 1


def lock() -> tuple[str, str, str, str]:
    linhas = (PACOTE / "vlibras.lock").read_text(encoding="utf-8").splitlines()
    dados = [linha.split() for linha in linhas if linha.strip() and not linha.startswith("#")]
    assert len(dados) == 1 and len(dados[0]) == 4, dados
    return tuple(dados[0])


def test_lock_format() -> None:
    id_, versao, url, sha256 = lock()
    assert id_ == ID
    assert url.startswith("https://addons.mozilla.org/firefox/downloads/file/") and url.endswith(f"-{versao}.xpi")
    assert len(sha256) == 64 and set(sha256) <= set("0123456789abcdef")


def test_real_addon_from_the_cache() -> None:
    cache = os.environ.get("TABULA_VLIBRAS_CACHE")
    id_, versao, url, _sha256 = lock()
    arquivo = Path(cache) / Path(url).name if cache else None
    if arquivo is None or not arquivo.is_file():
        pytest.skip("TABULA_VLIBRAS_CACHE does not hold the add-on")
    assert verificar.auditar(arquivo.read_bytes(), id_, versao) == []
