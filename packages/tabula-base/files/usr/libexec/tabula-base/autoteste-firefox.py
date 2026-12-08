"""Checks the Firefox locks of every kind of account (run by autoteste).

Runs only when the kernel command line has tabula.autoteste.firefox. For each
shared account, and for a made-up adult, starts a headless Firefox as a
throwaway systemd DynamicUser with that account's USER, asks it over
Marionette which prefs are locked and how the VLibras add-on (tabula-vlibras,
installed by the Firefox policy) came out, and prints one line:

  firefox conta=<c> inicio=<url|padrao> travadas=<list|nenhuma> about-config=<sim|nao>
          politicas=<ativas|status-N> privativa=<sim|nao>
          vlibras=<version|desligado|ausente|erro> vlibras-barra=<sim|nao>

vlibras is the add-on's version when it is installed and on, "desligado" when
it is installed but off, "ausente" when it is not there 20 s after Firefox
started, and "erro" when Marionette reported an error for its script.
vlibras-barra says whether its button is in the toolbar.

On an error: "firefox falha conta=<c> motivo=<ExceptionClass>". Then
"firefox fim". Without Firefox: "firefox ausente". Always exits 0.
Run with python3; standard library only.
"""

from __future__ import annotations

import glob
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time

FIREFOX = "/usr/lib/firefox-esr/firefox-esr"
PERFIS = "/usr/share/tabula/perfis/*.conf"
ADULTO = "tabula-autoteste-adulto"
ESTADO = "tabula-autoteste-firefox"
PORTA = 2828
TRAVAVEIS = [
    "general.aboutConfig.enable",
    "devtools.chrome.enabled",
    "devtools.debugger.remote-enabled",
    "browser.newtabpage.activity-stream.feeds.topsites",
    "xpinstall.enabled",
    "services.sync.engine.addons",
    "browser.ipProtection.enabled",
    "network.proxy.type",
    "network.proxy.http",
    "network.proxy.ssl",
    "network.proxy.socks",
    "network.proxy.autoconfig_url",
    "extensions.htmlaboutaddons.recommendations.enabled",
    "extensions.getAddons.showPane",
    "browser.startup.homepage",
]
SCRIPT = """
const names = arguments[0];
const travadas = names.filter((n) => Services.prefs.prefIsLocked(n));
let aboutConfig = "sim";
try {
  const { NetUtil } = ChromeUtils.importESModule("resource://gre/modules/NetUtil.sys.mjs");
  NetUtil.newChannel({ uri: "about:config", loadUsingSystemPrincipal: true });
} catch (e) {
  aboutConfig = "nao";
}
const st = Services.policies.status;
return {
  travadas,
  inicio: Services.prefs.prefIsLocked("browser.startup.homepage")
    ? Services.prefs.getStringPref("browser.startup.homepage", "") : "padrao",
  aboutConfig,
  politicas: st == Ci.nsIEnterprisePolicies.ACTIVE ? "ativas" : "status-" + st,
  privativa: Services.policies.isAllowed("privatebrowsing") ? "sim" : "nao",
};
"""
# The policy installs the add-on after startup, in the background, so this waits for it.
SCRIPT_VLIBRAS = """
return (async () => {
  const { AddonManager } = ChromeUtils.importESModule("resource://gre/modules/AddonManager.sys.mjs");
  const { CustomizableUI } = ChromeUtils.importESModule(
    "moz-src:///browser/components/customizableui/CustomizableUI.sys.mjs"
  );
  for (let i = 0; i < 40; i++) {
    const a = await AddonManager.getAddonByID("@vlibras-plugin");
    if (a) {
      const p = CustomizableUI.getPlacementOfWidget("_vlibras-plugin-browser-action");
      return { vlibras: a.isActive ? a.version : "desligado", barra: p && p.area == "nav-bar" ? "sim" : "nao" };
    }
    await new Promise((r) => setTimeout(r, 500));
  }
  return { vlibras: "ausente", barra: "nao" };
})();
"""
# Runs as the throwaway user: a fresh profile in the state directory, and an
# environment with nothing but the account name. Firefox refuses Marionette's
# chrome context (and scripts in it) without --remote-allow-system-access; the
# throwaway user owns nothing, so that access gains nothing outside the probe.
# The shell execs env, which execs Firefox: the unit's MainPID is Firefox.
COMANDO = (
    'mkdir -p "$STATE_DIRECTORY/perfil" && exec env -i USER="$1" LOGNAME="$1" HOME="$STATE_DIRECTORY" '
    "PATH=/usr/bin:/bin LANG=pt_BR.UTF-8 MOZ_HEADLESS=1 /usr/lib/firefox-esr/firefox-esr --headless "
    '--marionette --remote-allow-system-access --no-remote --profile "$STATE_DIRECTORY/perfil"'
)


class MarionetteErro(Exception):
    """Marionette answered a command with an error."""


class FirefoxSaiu(Exception):
    """Firefox stopped before Marionette answered."""


class OutroFirefox(Exception):
    """The Firefox on the Marionette port is not the one this unit started."""


class UnidadePresa(Exception):
    """The throwaway unit was still running 30 s after systemctl stop."""


def contas() -> list[str]:
    nomes = set()
    for conf in glob.glob(PERFIS):
        with open(conf, encoding="utf-8") as f:
            m = re.search(r"^USUARIO=(\S+)$", f.read(), re.MULTILINE)
        if m:
            nomes.add(m.group(1))
    return sorted(nomes) + [ADULTO]


def ativa(unidade: str) -> bool:
    return subprocess.run(["systemctl", "is-active", "--quiet", unidade], check=False).returncode == 0


def pid_principal(unidade: str) -> int:
    """The unit's MainPID, or 0 when it has none."""
    r = subprocess.run(
        ["systemctl", "show", "-p", "MainPID", "--value", unidade], capture_output=True, text=True, check=False
    )
    try:
        return int(r.stdout.strip())
    except ValueError:
        return 0


class Marionette:
    """A minimal Marionette client: "<len>:<json>" frames over TCP."""

    def __init__(self, sock: socket.socket):
        self.sock = sock
        self.proximo = 0
        self.ler()  # handshake

    def ler(self):
        tamanho = b""
        while True:
            c = self.sock.recv(1)
            if not c:
                raise ConnectionError("Marionette closed the connection")
            if c == b":":
                break
            tamanho += c
        n = int(tamanho)
        dados = b""
        while len(dados) < n:
            parte = self.sock.recv(n - len(dados))
            if not parte:
                raise ConnectionError("Marionette closed the connection")
            dados += parte
        return json.loads(dados)

    def comando(self, nome: str, params: dict):
        self.proximo += 1
        corpo = json.dumps([0, self.proximo, nome, params]).encode()
        self.sock.sendall(str(len(corpo)).encode() + b":" + corpo)
        while True:
            resposta = self.ler()
            if isinstance(resposta, list) and len(resposta) == 4 and resposta[:2] == [1, self.proximo]:
                break
        _, _, erro, resultado = resposta
        if erro is not None:
            raise MarionetteErro(erro.get("error") if isinstance(erro, dict) else erro)
        return resultado


def conectar(unidade: str) -> socket.socket:
    limite = time.monotonic() + 120
    while True:
        try:
            return socket.create_connection(("127.0.0.1", PORTA), timeout=120)
        except OSError:
            if time.monotonic() >= limite:
                raise TimeoutError("Marionette did not answer") from None
            if not ativa(unidade):
                raise FirefoxSaiu(unidade) from None
            time.sleep(1)


def limpar(unidade: str) -> bool:
    """Stops the unit and removes its state. Returns False if the unit is still active."""
    subprocess.run(["systemctl", "stop", unidade], capture_output=True, check=False)
    limite = time.monotonic() + 30
    while ativa(unidade) and time.monotonic() < limite:
        time.sleep(1)
    parada = not ativa(unidade)
    shutil.rmtree(f"/var/lib/private/{ESTADO}", ignore_errors=True)
    if os.path.islink(f"/var/lib/{ESTADO}"):
        os.unlink(f"/var/lib/{ESTADO}")
    return parada


def verificar(i: int, conta: str) -> str:
    unidade = f"tabula-autoteste-firefox-{i}"
    cmd = [
        "systemd-run",
        "--quiet",
        "--collect",
        f"--unit={unidade}",
        "-p",
        "DynamicUser=yes",
        "-p",
        f"StateDirectory={ESTADO}",
        "-p",
        "StandardOutput=null",
        "-p",
        "StandardError=null",
        "/bin/sh",
        "-c",
        COMANDO,
        "sh",
        conta,
    ]
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        with conectar(unidade) as sock:
            m = Marionette(sock)
            sessao = m.comando("WebDriver:NewSession", {"capabilities": {}})
            # A Firefox left over from the previous account may still hold the
            # port: only trust the Firefox this unit started.
            capacidades = sessao.get("capabilities") if isinstance(sessao, dict) else None
            pid = capacidades.get("moz:processID") if isinstance(capacidades, dict) else None
            if pid is None or pid != pid_principal(unidade):
                raise OutroFirefox(unidade)
            m.comando("Marionette:SetContext", {"value": "chrome"})
            r = m.comando("WebDriver:ExecuteScript", {"script": SCRIPT, "args": [TRAVAVEIS]})["value"]
            try:
                v = m.comando("WebDriver:ExecuteScript", {"script": SCRIPT_VLIBRAS, "args": []})["value"]
            except MarionetteErro:
                # A failing VLibras script (a module path moved in a later ESR, say)
                # costs only its own two fields, not the lock checks above.
                v = {"vlibras": "erro", "barra": "nao"}
            try:
                m.comando("Marionette:Quit", {"flags": ["eForceQuit"]})
            except ConnectionError:
                pass
    finally:
        parada = limpar(unidade)
    # Reached only when the checks above succeeded: a unit that did not stop
    # fails this account, so the next one is not read from a stale Firefox.
    if not parada:
        raise UnidadePresa(unidade)
    travadas = ",".join(r["travadas"]) or "nenhuma"
    return (
        f"firefox conta={conta} inicio={r['inicio']} travadas={travadas} about-config={r['aboutConfig']} "
        f"politicas={r['politicas']} privativa={r['privativa']} vlibras={v['vlibras']} vlibras-barra={v['barra']}"
    )


def main() -> int:
    if not os.path.exists(FIREFOX):
        print("firefox ausente", flush=True)
        return 0
    for i, conta in enumerate(contas()):
        try:
            linha = verificar(i, conta)
        except Exception as e:
            # Report every failure by its class and go on with the next account.
            linha = f"firefox falha conta={conta} motivo={type(e).__name__}"
        print(linha, flush=True)
    print("firefox fim", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
