"""Tests for the Firefox autoconfig in tabula-base and the profile packages.

tabula.cfg locks a few settings for the shared accounts. Each profile package
names its account and start page in a pref fragment
(defaults/pref/tabula-conta-<perfil>.js). The cfg is run under Node by
executar-cfg.js, with a fake autoconfig API (the Node cases skip without node).
"""

from __future__ import annotations

import importlib.util
import json
import re
import shlex
import shutil
import socket
import subprocess
import threading
import types
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

import pytest

ROOT = Path(__file__).resolve().parents[2]
PACKAGES = ROOT / "packages"
BASE = PACKAGES / "tabula-base" / "files"
FIREFOX_LIB = "usr/lib/firefox-esr"
CFG = BASE / FIREFOX_LIB / "tabula.cfg"
ENABLER = BASE / FIREFOX_LIB / "defaults/pref/tabula-autoconfig.js"
CSS = BASE / "usr/share/tabula/inicio/inicio.css"
POLICIES = BASE / "etc/firefox-esr/policies/policies.json"
HARNESS = Path(__file__).resolve().parent / "executar-cfg.js"
PROBE = BASE / "usr/libexec/tabula-base/autoteste-firefox.py"

PREF_LINE = re.compile(r'^pref\("([^"\\]+)", ("[^"\\]*"|-?\d+|true|false)\);$')
INICIO_URL = re.compile(r"^file:///usr/share/tabula/inicio/([a-z0-9-]+)\.html$")
SHARED_LOCKS = {
    "general.aboutConfig.enable": False,
    "devtools.chrome.enabled": False,
    "devtools.debugger.remote-enabled": False,
    "browser.newtabpage.activity-stream.feeds.topsites": False,
    # No add-ons (also none from Sync), no Firefox VPN and no proxy of their
    # own: each would get past the site filter. The proxy prefs keep
    # Firefox's Linux defaults (the system's settings).
    "xpinstall.enabled": False,
    "services.sync.engine.addons": False,
    "browser.ipProtection.enabled": False,
    "network.proxy.type": 5,
    "network.proxy.http": "",
    "network.proxy.ssl": "",
    "network.proxy.socks": "",
    "network.proxy.autoconfig_url": "",
    # about:addons offers no add-ons they cannot install: no recommendations
    # under the extension and theme lists, and no Recommendations pane.
    "extensions.htmlaboutaddons.recommendations.enabled": False,
    "extensions.getAddons.showPane": False,
}
HOMEPAGE = "browser.startup.homepage"
# The user style sheet that hides about:addons's links to addons.mozilla.org
# (no pref hides them): the search box, and the message an empty list shows.
# As tabula.cfg registers it.
ADDONS_SHEET = (
    '@-moz-document url-prefix("about:addons") '
    "{ .main-search, #empty-addons-message { visibility: hidden !important; } }"
)
USER_SHEET = 1  # nsIStyleSheetService.USER_SHEET
# Every account, outside the shared-account branch: pages follow GTK's
# HighContrast theme (0), while staying a user choice (a default, not locked).
DEFAULTS = {"browser.display.document_color_use": 0}
NEVER_IN_POLICIES = (
    "Homepage",
    "BlockAboutConfig",
    "DisablePrivateBrowsing",
    "PrivateBrowsingModeAvailability",
    "DisableDeveloperTools",
    "StartDownloadsInTempDirectory",
    # These would block add-ons and the proxy for the adult too.
    "InstallAddonsPermission",
    "Proxy",
)

needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")


def parse_prefs(path: Path) -> dict[str, str | int | bool]:
    """Parses a pref fragment strictly: blank lines, // comments and one-line pref() calls only."""
    prefs: dict[str, str | int | bool] = {}
    for n, line in enumerate(path.read_text(encoding="ascii").split("\n"), 1):
        if not line.strip() or line.startswith("//"):
            continue
        m = PREF_LINE.match(line)
        assert m, f"{path}:{n}: not a plain pref() line: {line!r}"
        name, raw = m.groups()
        assert name not in prefs, f"{path}:{n}: {name} set twice"
        if raw.startswith('"'):
            prefs[name] = raw[1:-1]
        elif raw in ("true", "false"):
            prefs[name] = raw == "true"
        else:
            prefs[name] = int(raw)
    return prefs


def assert_plain_text(path: Path) -> bytes:
    data = path.read_bytes()
    assert data.isascii(), f"{path} is not ASCII"
    assert b"\r" not in data, f"{path} has CR line ends"
    assert data.endswith(b"\n"), f"{path} has no final newline"
    return data


def perfis() -> dict[str, tuple[Path, str]]:
    """Profile stem -> (package files dir, USUARIO), from every perfis/<stem>.conf."""
    found = {}
    for conf in sorted(PACKAGES.glob("*/files/usr/share/tabula/perfis/*.conf")):
        m = re.search(r"^USUARIO=(\S+)$", conf.read_text(encoding="utf-8"), re.MULTILINE)
        assert m, f"{conf} has no USUARIO="
        found[conf.stem] = (conf.parents[4], m.group(1))
    return found


def fragments() -> dict[str, Path]:
    """Profile stem -> fragment path, from every tabula-conta-<stem>.js."""
    found = {}
    for frag in sorted(PACKAGES.glob(f"*/files/{FIREFOX_LIB}/defaults/pref/tabula-conta-*.js")):
        stem = frag.name.removeprefix("tabula-conta-").removesuffix(".js")
        assert stem not in found, f"two fragments for {stem}"
        found[stem] = frag
    return found


def all_fragment_prefs() -> dict[str, str | int | bool]:
    prefs: dict[str, str | int | bool] = {}
    for frag in fragments().values():
        prefs.update(parse_prefs(frag))
    return prefs


def shared_cases() -> list[tuple[str, str]]:
    """(USUARIO, start page or "") for every fragment."""
    cases = []
    for frag in fragments().values():
        ((name, value),) = parse_prefs(frag).items()
        cases.append((name.removeprefix("tabula.contas.").removesuffix(".inicio"), value))
    return cases


def run_cfg(
    cfg: str, env: dict[str, str], defaults: dict | None = None, privilegiado: str | None = None
) -> subprocess.CompletedProcess:
    entrada = {"cfg": cfg, "env": env, "defaults": all_fragment_prefs() if defaults is None else defaults}
    if privilegiado:
        entrada["privilegiado"] = privilegiado
    return subprocess.run(
        ["node", str(HARNESS)], input=json.dumps(entrada), capture_output=True, text=True, timeout=60, check=False
    )


def run_ok(env: dict[str, str], privilegiado: str | None = None) -> dict:
    proc = run_cfg(CFG.read_text(encoding="ascii"), env, privilegiado=privilegiado)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def cfg_locked_names() -> set[str]:
    return set(re.findall(r'lockPref\("([^"]+)"', CFG.read_text(encoding="ascii")))


def strip_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
    return "\n".join(line.split("//", 1)[0] for line in text.split("\n"))


PRIVILEGED = re.compile(r"\b(Services|Components|ChromeUtils|Cc|Ci|Cu)\b")
SERVICES_GUARD = 'if (typeof Services == "object") {'


def guarded_block(code: str) -> tuple[str, str]:
    """Splits code into (the block under SERVICES_GUARD, everything else), matching braces."""
    start = code.index(SERVICES_GUARD) + len(SERVICES_GUARD)
    depth = 1
    for end in range(start, len(code)):
        depth += {"{": 1, "}": -1}.get(code[end], 0)
        if depth == 0:
            return code[start:end], code[: code.index(SERVICES_GUARD)] + code[end:]
    raise AssertionError("the Services block is not closed")


def test_cfg_format():
    data = assert_plain_text(CFG)
    assert data.startswith(b"// "), "line 1 must be a // comment: Firefox skips it"
    assert len(data) <= 3072, f"tabula.cfg is {len(data)} bytes; keep it under 3 KiB"
    code = strip_comments(data.decode("ascii"))
    # Privileged names only under the one guard: with the autoconfig sandbox
    # they do not exist, and everything else must still run.
    assert code.count(SERVICES_GUARD) == 1
    block, rest = guarded_block(code)
    found = PRIVILEGED.findall(rest)
    assert not found, f"tabula.cfg uses privileged names outside the Services block: {found}"
    assert set(PRIVILEGED.findall(block)) <= {"Services", "Cc", "Ci"}


def test_enabler():
    text = assert_plain_text(ENABLER).decode("ascii")
    assert parse_prefs(ENABLER) == {"general.config.filename": "tabula.cfg", "general.config.obscure_value": 0}
    assert "sandbox_enabled" not in text
    assert "vendor" not in text
    # general.config.filename is relative to the Firefox directory.
    assert (ENABLER.parents[2] / "tabula.cfg") == CFG


def test_fragments_match_perfis():
    known = perfis()
    frags = fragments()
    assert known, "no perfis/*.conf found"
    assert sorted(frags) == sorted(known), "every profile needs exactly one fragment, and every fragment a profile"
    for stem, frag in frags.items():
        files, usuario = known[stem]
        assert frag.is_relative_to(files), f"{frag} is not in the same package as perfis/{stem}.conf"
        assert_plain_text(frag)
        prefs = parse_prefs(frag)
        assert list(prefs) == [f"tabula.contas.{usuario}.inicio"], f"{frag}: expected one pref for {usuario}"
        value = prefs[f"tabula.contas.{usuario}.inicio"]
        assert isinstance(value, str), f"{frag}: the start page must be a string"
        if value:
            m = INICIO_URL.match(value)
            assert m, f"{frag}: bad start page {value!r}"
            page = files / "usr/share/tabula/inicio" / f"{m.group(1)}.html"
            assert page.is_file(), f"{frag}: {page} is not in the same package"


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags: list[tuple[str, dict[str, str | None]]] = []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def handle_startendtag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


def pages() -> list[Path]:
    return sorted(PACKAGES.glob("*/files/usr/share/tabula/inicio/*.html"))


def test_start_pages():
    found = {p.relative_to(PACKAGES).as_posix() for p in pages()}
    # Stable paths: the profile fragments point at them.
    assert "tabula-fundamental/files/usr/share/tabula/inicio/fundamental.html" in found
    assert "tabula-medio/files/usr/share/tabula/inicio/medio.html" in found
    assert not any("infantil" in f for f in found), "there is no start page for Infantil"
    for page in pages():
        text = page.read_text(encoding="utf-8")
        assert text.endswith("\n") and "\r" not in text, page
        parser = PageParser()
        parser.feed(text)
        parser.close()
        tags = parser.tags
        names = [t for t, _ in tags]
        for banned in ("script", "img", "iframe", "object", "form", "embed", "base", "style"):
            assert banned not in names, f"{page}: <{banned}> is not allowed"
        assert [a for t, a in tags if t == "html"] == [{"lang": "pt-BR"}], f"{page}: needs <html lang=pt-BR>"
        metas = [a for t, a in tags if t == "meta"]
        assert {"charset": "utf-8"} in metas, f"{page}: needs <meta charset=utf-8>"
        links = [a for t, a in tags if t == "link"]
        assert links == [{"rel": "stylesheet", "href": "inicio.css"}], f"{page}: the only <link> is inicio.css"
        hrefs = [a.get("href") for t, a in tags if t == "a"]
        assert hrefs, f"{page}: no links"
        for href in hrefs:
            assert href and href.startswith("https://"), f"{page}: link {href!r} is not https://"
        for _, attrs in tags:
            assert "style" not in attrs, f"{page}: inline styles are not allowed"
            assert not any(k.startswith("on") for k in attrs), f"{page}: event handlers are not allowed"


def test_start_page_urls_exist():
    for frag in fragments().values():
        ((_, value),) = parse_prefs(frag).items()
        if value:
            path = frag.parents[5] / str(value).removeprefix("file:///")
            assert path.is_file(), f"{frag}: {value} is not shipped"


def test_stylesheet():
    css = assert_plain_text(CSS).decode("ascii")
    assert "url(" not in css, "inicio.css must not load anything"
    assert "@import" not in css
    assert "@font-face" not in css
    assert '"Inter", system-ui, sans-serif' in css
    assert "prefers-color-scheme: dark" in css
    for colour in ("#f6f4ef", "#2f3e4e", "#1c2530"):
        assert colour in css.lower(), f"inicio.css lacks token colour {colour}"


@needs_node
@pytest.mark.parametrize(("conta", "inicio"), shared_cases())
def test_shared_account(conta, inicio):
    out = run_ok({"USER": conta, "HOME": f"/home/{conta}"})
    assert out["threw"] is None
    assert out["errors"] == []
    expected = dict(SHARED_LOCKS)
    if inicio:
        expected[HOMEPAGE] = inicio
    assert out["locked"] == expected
    assert "browser.startup.page" not in out["locked"]
    assert out["user"] == {}
    assert out["defaults"] == DEFAULTS
    # The autoconfig sandbox has no Services: no style sheet, same locks.
    assert out["sheets"] == []


@needs_node
@pytest.mark.parametrize(("conta", "inicio"), shared_cases())
def test_shared_account_addons_sheet(conta, inicio):
    out = run_ok({"USER": conta}, privilegiado="sim")
    assert out["threw"] is None
    assert out["errors"] == []
    expected = dict(SHARED_LOCKS)
    if inicio:
        expected[HOMEPAGE] = inicio
    assert out["locked"] == expected
    assert len(out["sheets"]) == 1
    sheet = out["sheets"][0]
    assert sheet["type"] == USER_SHEET
    assert sheet["uri"].startswith("data:text/css,")
    assert unquote(sheet["uri"].removeprefix("data:text/css,")) == ADDONS_SHEET
    assert out["defaults"] == DEFAULTS


@needs_node
def test_addons_sheet_failure_keeps_the_locks():
    # A style sheet service that throws costs only the hidden search box.
    out = run_ok({"USER": "alunos-medio"}, privilegiado="falha")
    assert out["threw"] is None
    assert out["sheets"] == []
    assert set(out["locked"]) == set(SHARED_LOCKS) | {HOMEPAGE}
    assert out["defaults"] == DEFAULTS


@needs_node
@pytest.mark.parametrize("env", [{"USER": "professora"}, {}], ids=["adulto", "sem-USER"])
@pytest.mark.parametrize("privilegiado", [None, "sim"], ids=["sandbox", "esr"])
def test_adult_gets_no_locks(env, privilegiado):
    out = run_ok(env, privilegiado=privilegiado)
    assert out["threw"] is None
    assert out["errors"] == []
    assert out["locked"] == {}
    assert out["user"] == {}
    assert out["sheets"] == []
    assert out["defaults"] == DEFAULTS


@needs_node
@pytest.mark.parametrize("conta", ["a.b", 'x"y', "alunos-medio.inicio", " "])
def test_odd_user_names(conta):
    out = run_ok({"USER": conta})
    assert out["threw"] is None
    assert out["locked"] == {}
    assert out["defaults"] == DEFAULTS


@needs_node
def test_high_contrast_default_survives_a_throw():
    # The default sits outside the try block: a failing lookup for the shared
    # accounts must not take the high-contrast page colours with it.
    cfg = CFG.read_text(encoding="ascii").replace('getenv("USER")', 'getenv("USER").nada.nada', 1)
    assert cfg != CFG.read_text(encoding="ascii")
    proc = run_cfg(cfg, {"USER": "alunos-medio"})
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    assert out["threw"] is None
    assert out["locked"] == {}
    assert out["defaults"] == DEFAULTS


@needs_node
def test_harness_rejects_syntax_error():
    broken = CFG.read_text(encoding="ascii").replace('if (tabulaInicio != "") {', 'if (tabulaInicio != "" {', 1)
    assert broken != CFG.read_text(encoding="ascii")
    proc = run_cfg(broken, {"USER": "alunos-medio"})
    assert proc.returncode != 0
    assert "SyntaxError" in proc.stderr


@needs_node
def test_harness_skips_first_line():
    proc = run_cfg('lockPref("a", true);\nlockPref("b", true);\n', {})
    assert proc.returncode == 0, proc.stderr
    assert json.loads(proc.stdout)["locked"] == {"b": True}


def test_policies_untouched():
    policies = json.loads(POLICIES.read_text(encoding="utf-8"))["policies"]
    for key in NEVER_IN_POLICIES:
        assert key not in policies, f"policies.json must not set {key}: it applies to every account"
    locked = cfg_locked_names()
    assert set(SHARED_LOCKS) | {HOMEPAGE} == locked
    assert not set(DEFAULTS) & locked, "the high-contrast default must stay changeable"
    overlap = set(policies.get("Preferences", {})) & (locked | set(DEFAULTS))
    assert not overlap, "policies.json Preferences overlap tabula.cfg"
    assert policies.get("DNSOverHTTPS", {}).get("Fallback") is not False


def test_policies_no_sponsored_new_tab():
    # No stories or sponsored content on the new tab for anyone. Shortcut
    # tiles stay for the adult: tabula.cfg turns them off for the shared
    # accounts only. Not locked. Pocket/SponsoredPocket are the older names
    # of Stories/SponsoredStories; Firefox ignores keys it does not know.
    home = json.loads(POLICIES.read_text(encoding="utf-8"))["policies"]["FirefoxHome"]
    assert "TopSites" not in home, "shortcut tiles are turned off per account in tabula.cfg"
    for key in ("SponsoredTopSites", "SponsoredPocket", "SponsoredStories", "Pocket", "Stories"):
        assert home.get(key) is False, f"FirefoxHome.{key} must be false"
    assert "Locked" not in home


def test_policies_no_dead_keys():
    # ESR 153 still accepts DisablePocket in its schema but does nothing with
    # it (Policies.sys.mjs has no handler), and about:policies hides it as
    # deprecated. FirefoxHome Pocket/Stories above already turn the stories off.
    policies = json.loads(POLICIES.read_text(encoding="utf-8"))["policies"]
    assert "DisablePocket" not in policies


def test_inicio_cards_balanced():
    # A min-height on the cards left an empty band under one line of text.
    css = CSS.read_text(encoding="ascii")
    m = re.search(r"^ul\.sites li \{(.*?)\}", css, re.M | re.S)
    assert m, "inicio.css lacks the ul.sites li rule"
    assert "min-height" not in m.group(1)
    assert "padding: 1rem 1.25rem;" in m.group(1)


# VM probe (autoteste-firefox.py), against a fake systemd and a fake Marionette.
SYSTEM_ACCESS = "--remote-allow-system-access"


def load_probe() -> types.ModuleType:
    spec = importlib.util.spec_from_file_location("autoteste_firefox", PROBE)
    probe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(probe)
    return probe


class FakeTime:
    """A clock that sleep() moves forward, so the probe's waits take no time."""

    def __init__(self):
        self.agora = 0.0

    def monotonic(self) -> float:
        return self.agora

    def sleep(self, segundos: float) -> None:
        self.agora += segundos


class FakeSystem:
    """systemd-run and systemctl for one unit at a time, plus a Marionette peer on a socket pair."""

    def __init__(
        self,
        pid_firefox: int,
        pid_unidade: int = 4242,
        para: bool = True,
        resultado: dict | None = None,
        erro_vlibras: bool = False,
    ):
        self.pid_firefox = pid_firefox
        # Answers the VLibras script with a JavaScript error (a moved Firefox module, for one).
        self.script_com_erro = load_probe().SCRIPT_VLIBRAS if erro_vlibras else None
        self.pid_unidade = pid_unidade
        self.para = para
        self.resultado = resultado or {
            "travadas": ["general.aboutConfig.enable", "browser.startup.homepage"],
            "inicio": "file:///usr/share/tabula/inicio/medio.html",
            "aboutConfig": "nao",
            "politicas": "ativas",
            "privativa": "sim",
            # The answer to the second script (VLibras); each script reads only its own keys.
            "vlibras": "7.0.0",
            "barra": "sim",
        }
        self.comando_sh = ""
        self.ativa = False
        self.threads: list[threading.Thread] = []

    def run(self, args, **_kwargs):
        rc, saida = 0, ""
        if args[0] == "systemd-run":
            self.comando_sh = args[args.index("-c") + 1]
            self.ativa = True
        elif args[:2] == ["systemctl", "is-active"]:
            rc = 0 if self.ativa else 3
        elif args[:2] == ["systemctl", "show"]:
            saida = f"{self.pid_unidade if self.ativa else 0}\n"
        elif args[:2] == ["systemctl", "stop"]:
            self.ativa = not self.para
        return subprocess.CompletedProcess(args, rc, saida, "")

    def create_connection(self, _endereco, timeout=None):
        cliente, servidor = socket.socketpair()
        t = threading.Thread(target=self.servir, args=(servidor,), daemon=True)
        t.start()
        self.threads.append(t)
        return cliente

    def servir(self, sock: socket.socket) -> None:
        with sock, sock.makefile("rb") as f:

            def enviar(obj) -> None:
                corpo = json.dumps(obj).encode()
                sock.sendall(str(len(corpo)).encode() + b":" + corpo)

            enviar({"applicationType": "gecko", "marionetteProtocol": 3})
            while True:
                tamanho = b""
                while (c := f.read(1)) not in (b":", b""):
                    tamanho += c
                if not c:
                    return
                _, mid, nome, params = json.loads(f.read(int(tamanho)))
                erro, resultado = None, {}
                if nome == "WebDriver:NewSession":
                    resultado = {"sessionId": "s", "capabilities": {"moz:processID": self.pid_firefox}}
                elif nome == "Marionette:SetContext":
                    # Firefox 153 refuses the chrome context without this flag.
                    if params["value"] == "chrome" and SYSTEM_ACCESS not in shlex.split(self.comando_sh):
                        erro = {"error": "unsupported operation", "message": "System access is required."}
                elif nome == "WebDriver:ExecuteScript" and params["script"] == self.script_com_erro:
                    erro = {"error": "javascript error", "message": "Failed to load CustomizableUI.sys.mjs"}
                elif nome == "WebDriver:ExecuteScript":
                    resultado = {"value": self.resultado}
                enviar([1, mid, erro, resultado])
                if nome == "Marionette:Quit":
                    return


def run_probe(monkeypatch, capsys, sistema: FakeSystem, contas: list[str]) -> list[str]:
    probe = load_probe()
    monkeypatch.setattr(probe, "FIREFOX", str(PROBE))
    monkeypatch.setattr(probe, "contas", lambda: contas)
    monkeypatch.setattr(probe, "time", FakeTime())
    monkeypatch.setattr(probe.subprocess, "run", sistema.run)
    monkeypatch.setattr(probe.socket, "create_connection", sistema.create_connection)
    monkeypatch.setattr(probe.shutil, "rmtree", lambda *_a, **_k: None)
    assert probe.main() == 0
    for t in sistema.threads:
        t.join(5)
    return capsys.readouterr().out.splitlines()


def test_probe_allows_system_access():
    args = shlex.split(load_probe().COMANDO)
    assert SYSTEM_ACCESS in args and "--marionette" in args


def test_probe_line(monkeypatch, capsys):
    linhas = run_probe(monkeypatch, capsys, FakeSystem(pid_firefox=4242), ["alunos-medio"])
    assert linhas == [
        "firefox conta=alunos-medio inicio=file:///usr/share/tabula/inicio/medio.html "
        "travadas=general.aboutConfig.enable,browser.startup.homepage about-config=nao politicas=ativas privativa=sim "
        "vlibras=7.0.0 vlibras-barra=sim",
        "firefox fim",
    ]


def test_probe_vlibras_error_keeps_the_line(monkeypatch, capsys):
    """An error in the VLibras script only marks VLibras: the lock fields still print."""
    linhas = run_probe(monkeypatch, capsys, FakeSystem(pid_firefox=4242, erro_vlibras=True), ["alunos-medio"])
    assert linhas == [
        "firefox conta=alunos-medio inicio=file:///usr/share/tabula/inicio/medio.html "
        "travadas=general.aboutConfig.enable,browser.startup.homepage about-config=nao politicas=ativas privativa=sim "
        "vlibras=erro vlibras-barra=nao",
        "firefox fim",
    ]


def test_probe_without_system_access_fails(monkeypatch, capsys):
    probe_comando = load_probe().COMANDO.replace(f" {SYSTEM_ACCESS}", "")
    sistema = FakeSystem(pid_firefox=4242)
    real_run = sistema.run

    def run_sem_flag(args, **kwargs):
        if args[0] == "systemd-run":
            args = [probe_comando if a.startswith("mkdir") else a for a in args]
        return real_run(args, **kwargs)

    sistema.run = run_sem_flag
    linhas = run_probe(monkeypatch, capsys, sistema, ["criancas"])
    assert linhas == ["firefox falha conta=criancas motivo=MarionetteErro", "firefox fim"]


def test_probe_rejects_other_firefox(monkeypatch, capsys):
    # The port answers, but from a Firefox the unit did not start (a stale one).
    linhas = run_probe(monkeypatch, capsys, FakeSystem(pid_firefox=1111), ["alunos-medio", "criancas"])
    assert linhas == [
        "firefox falha conta=alunos-medio motivo=OutroFirefox",
        "firefox falha conta=criancas motivo=OutroFirefox",
        "firefox fim",
    ]


def test_probe_unit_that_does_not_stop(monkeypatch, capsys):
    linhas = run_probe(monkeypatch, capsys, FakeSystem(pid_firefox=4242, para=False), ["alunos-medio"])
    assert linhas == ["firefox falha conta=alunos-medio motivo=UnidadePresa", "firefox fim"]
