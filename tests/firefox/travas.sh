#!/bin/bash
# Tests Tabula's Firefox locks with Debian's real Firefox ESR, in a
# debian:trixie container (CI, or tests/firefox/travas.sh --container). With
# tabula.cfg, the account fragments, policies.json and the VLibras add-on laid
# out as the packages install them, it starts a headless Firefox for each
# account and asks it over Marionette:
#
# 1. the shared accounts (criancas, alunos-fundamental, alunos-medio) cannot
#    install add-ons: turning installs, add-ons from Sync and Firefox's VPN
#    on does not hold, and opening a signed .xpi gets Firefox's
#    "installation disabled" answer, without the button that turns installs
#    back on;
# 2. they cannot change the proxy: after setting a manual proxy, Firefox
#    still uses the system's settings;
# 3. the policy still installs VLibras for them, with its toolbar button,
#    also on a second start of the same profile (the policy installs it again
#    from the file at every start, as after an upgrade);
# 4. the adult account (professor) gets none of these locks: the changes
#    hold, the install starts, and VLibras is there too;
# 5. a school proxy set in the Proxy policy, as docs/administrar.md says,
#    still applies to a shared account, which cannot change it;
# 6. about:addons (rendered, read from its page before the test changes any
#    pref) shows the shared accounts no add-ons to install: no search box
#    for addons.mozilla.org, no recommendations under the extension and
#    theme lists, no Recommendations pane, while VLibras is in the list. The
#    adult sees all of them;
# 7. with VLibras blocked in the policy, as docs/acessibilidade.md says to
#    remove it, the empty extension list has no link to addons.mozilla.org
#    for a shared account. The adult still sees it.
#
# The VLibras add-on is the one pinned in tabula-vlibras's vlibras.lock,
# checked against its sha256. Set TABULA_VLIBRAS_CACHE to a folder that holds
# it to run without downloading it (with --container, the folder is mounted).
set -uo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
if [ "${1:-}" = --container ]; then
    engine=$(command -v podman || command -v docker)
    cache=()
    if [ -n "${TABULA_VLIBRAS_CACHE:-}" ]; then
        cache=(-v "$(cd "$TABULA_VLIBRAS_CACHE" && pwd):/vlibras-cache:ro,z" -e TABULA_VLIBRAS_CACHE=/vlibras-cache)
    fi
    exec "$engine" run --rm ${cache[@]+"${cache[@]}"} -v "$ROOT:/src:z" -w /src docker.io/library/debian:trixie \
        tests/firefox/travas.sh
fi
[ -f /.dockerenv ] || [ -f /run/.containerenv ] || [ "${TABULA_IN_CONTAINER:-}" = 1 ] ||
    { echo "rode num contêiner: tests/firefox/travas.sh --container" >&2; exit 1; }
[ "$(id -u)" -eq 0 ] || { echo "precisa de root" >&2; exit 1; }

export LC_ALL=C.UTF-8
step() { echo "==> $*"; }

FF=/usr/lib/firefox-esr
BASE=$ROOT/packages/tabula-base/files

step "preparando"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq >/dev/null
apt-get install -y -qq --no-install-recommends firefox-esr python3 curl ca-certificates >/dev/null ||
    { echo "apt falhou"; exit 1; }

# The VLibras add-on, as obter-vlibras gets it.
read -r _ versao url sha256 < <(grep -v '^#' "$ROOT/packages/tabula-vlibras/vlibras.lock" | grep .)
mkdir -p /usr/share/tabula-vlibras
xpi=/usr/share/tabula-vlibras/vlibras.xpi
if [ -n "${TABULA_VLIBRAS_CACHE:-}" ] && [ -f "$TABULA_VLIBRAS_CACHE/$(basename "$url")" ]; then
    cp "$TABULA_VLIBRAS_CACHE/$(basename "$url")" "$xpi"
else
    curl -fsSL --retry 3 -o "$xpi" "$url" || { echo "download do VLibras falhou"; exit 1; }
fi
echo "$sha256  $xpi" | sha256sum -c --quiet - || { echo "VLibras com sha256 errado"; exit 1; }

# Tabula's Firefox files, where tabula-base, the profile packages and
# debian/links put them.
install -D -m 0644 "$BASE$FF/tabula.cfg" "$FF/tabula.cfg"
install -D -m 0644 "$BASE$FF/defaults/pref/tabula-autoconfig.js" "$FF/defaults/pref/tabula-autoconfig.js"
cp "$ROOT"/packages/*/files$FF/defaults/pref/tabula-conta-*.js "$FF/defaults/pref/"
install -D -m 0644 "$BASE/etc/firefox-esr/policies/policies.json" /etc/firefox/policies/policies.json

# The add-on someone tries to install: a signed one, so that Firefox gets as
# far as asking (an unsigned file fails before the "disabled" answer).
install -D -m 0644 "$xpi" /opt/teste/outra.xpi

for conta in criancas alunos-fundamental alunos-medio professor; do useradd -m "$conta"; done

python3 -I - "$BASE/usr/libexec/tabula-base/autoteste-firefox.py" "$versao" <<'PY'
import importlib.util, json, socket, subprocess, sys, time

# The Marionette client and the VLibras script of the VM probe.
spec = importlib.util.spec_from_file_location("autoteste_firefox", sys.argv[1])
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)
VERSAO = sys.argv[2]

COMPARTILHADAS = ["criancas", "alunos-fundamental", "alunos-medio"]
ADULTO = "professor"
# What tabula.cfg locks for the shared accounts against getting past the site
# filter, and what someone sets to try: installs, add-ons from Sync, Firefox's
# VPN, and a manual proxy in place of the system's settings (Firefox's Linux
# default). network.proxy.http_port is set too, as the settings would.
TRAVAS = {
    "xpinstall.enabled": False,
    "services.sync.engine.addons": False,
    "browser.ipProtection.enabled": False,
    "network.proxy.type": 5,
    "network.proxy.http": "",
    "network.proxy.ssl": "",
    "network.proxy.socks": "",
    "network.proxy.autoconfig_url": "",
    # What about:addons offers: add-ons recommended under the lists, and the
    # Recommendations pane.
    "extensions.htmlaboutaddons.recommendations.enabled": False,
    "extensions.getAddons.showPane": False,
}
TENTATIVA = TRAVAS | {
    "xpinstall.enabled": True,
    "services.sync.engine.addons": True,
    "browser.ipProtection.enabled": True,
    "network.proxy.type": 1,
    "network.proxy.http": "10.9.9.9",
    "extensions.htmlaboutaddons.recommendations.enabled": True,
    "extensions.getAddons.showPane": True,
}
ESTADO = """
const { AddonManager } = ChromeUtils.importESModule("resource://gre/modules/AddonManager.sys.mjs");
const tentativa = arguments[0];
const nomes = Object.keys(tentativa);
const travadas = nomes.filter((n) => Services.prefs.prefIsLocked(n));
const p = Services.prefs;
for (const [n, v] of Object.entries(tentativa)) {
  if (typeof v == "boolean") {
    p.setBoolPref(n, v);
  } else if (typeof v == "number") {
    p.setIntPref(n, v);
  } else {
    p.setStringPref(n, v);
  }
}
p.setIntPref("network.proxy.http_port", 3128);
const vale = {};
for (const n of nomes) {
  const t = p.getPrefType(n);
  vale[n] = t == p.PREF_BOOL ? p.getBoolPref(n) : t == p.PREF_INT ? p.getIntPref(n) : p.getStringPref(n);
}
// What Firefox announces for the install, from opening the file as if typed
// in the address bar.
window.tabulaTopicos = [];
for (const t of ["addon-install-disabled", "addon-install-blocked", "addon-install-origin-blocked",
                 "addon-install-policy-blocked", "addon-install-started", "addon-install-failed",
                 "addon-install-confirmation"]) {
  Services.obs.addObserver(() => window.tabulaTopicos.push(t), t);
}
window.openTrustedLinkIn("file:///opt/teste/outra.xpi", "current");
return { travadas, vale, instalar: AddonManager.isInstallEnabled("application/x-xpinstall") };
"""
# The "disabled" notification is shown after its text is translated: wait for it too.
ESPERAR = """
return (async () => {
  let aviso = null;
  for (let i = 0; i < 40; i++) {
    aviso = PopupNotifications.getNotification("xpinstall-disabled", gBrowser.selectedBrowser);
    if (aviso || window.tabulaTopicos.some((t) => t != "addon-install-disabled")) {
      break;
    }
    await new Promise((r) => setTimeout(r, 250));
  }
  return {
    topicos: window.tabulaTopicos,
    aviso: aviso ? (aviso.mainAction ? "com-botao" : "sem-botao") : "nenhum",
  };
})();
"""
# about:addons as someone opens it, before the attempt above changes any pref:
# its search box for addons.mozilla.org, the recommendations under the
# extension and theme lists, the Recommendations pane in the menu, VLibras in
# the list, and the empty list's link to addons.mozilla.org. Then it closes
# the page and leaves a blank tab, where the attempt opens the add-on file.
PAGINA = """
return (async () => {
  const win = await BrowserAddonUI.openAddonsMgr("addons://list/extension");
  const doc = win.document;
  const esperar = async (seletor) => {
    for (let i = 0; i < 80 && !doc.querySelector(seletor); i++) {
      await new Promise((r) => setTimeout(r, 250));
    }
    return doc.querySelector(seletor);
  };
  const ver = (el) => (el ? (el.checkVisibility({ visibilityProperty: true }) ? "visivel" : "oculta") : "ausente");
  const r = {};
  for (const tipo of ["extension", "theme"]) {
    win.loadView("addons://list/" + tipo);
    // The list renders its cards and its empty-list message in one go.
    const vazia = await esperar(`#main addon-list[type="${tipo}"] #empty-addons-message`);
    r["recomendadas-" + tipo] = ver(doc.querySelector(`recommended-${tipo}s-section`));
    if (tipo == "extension") {
      r["vlibras-lista"] = doc.querySelector('addon-card[addon-id="@vlibras-plugin"]') ? "sim" : "nao";
      r.vazia = ver(vazia);
    }
  }
  r.busca = ver(doc.querySelector("search-addons"));
  r.painel = ver(doc.getElementById("category-discover"));
  const aba = gBrowser.getTabForBrowser(win.docShell.chromeEventHandler);
  gBrowser.selectedTab = gBrowser.addTrustedTab("about:blank");
  gBrowser.removeTab(aba);
  return r;
})();
"""


def firefox(conta: str, perfil: str = "perfil", so_pagina: bool = False) -> dict:
    """Starts Firefox as `conta` on the profile `perfil` and reads VLibras, about:addons, its locks, proxy and
    install answer. With so_pagina, only about:addons."""
    perfil = f"/home/{conta}/{perfil}"
    subprocess.run(["runuser", "-u", conta, "--", "mkdir", "-p", perfil], check=True)
    cmd = ["runuser", "-u", conta, "--", "env", "-i", f"USER={conta}", f"LOGNAME={conta}", f"HOME=/home/{conta}",
           "PATH=/usr/bin:/bin", "LANG=C.UTF-8", "MOZ_HEADLESS=1", "/usr/lib/firefox-esr/firefox-esr",
           "--headless", "--marionette", "--remote-allow-system-access", "--no-remote", "--profile", perfil]
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        limite = time.monotonic() + 120
        while True:
            try:
                sock = socket.create_connection(("127.0.0.1", probe.PORTA), timeout=120)
                break
            except OSError:
                if proc.poll() is not None or time.monotonic() > limite:
                    raise
                time.sleep(0.5)
        with sock:
            m = probe.Marionette(sock)
            m.comando("WebDriver:NewSession", {"capabilities": {}})
            m.comando("Marionette:SetContext", {"value": "chrome"})
            scripts = [(PAGINA, [])] if so_pagina else [
                (probe.SCRIPT_VLIBRAS, []), (PAGINA, []), (ESTADO, [TENTATIVA]), (ESPERAR, [])]
            r = {}
            for script, args in scripts:
                r |= m.comando("WebDriver:ExecuteScript", {"script": script, "args": args})["value"]
            try:
                m.comando("Marionette:Quit", {"flags": ["eForceQuit"]})
            except ConnectionError:
                pass
        proc.wait(60)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
    return r


falhas = []


def confere(conta: str, nome: str, obtido, esperado) -> None:
    if obtido != esperado:
        falhas.append(f"{conta}: {nome}={obtido!r}, esperado {esperado!r}")


# alunos-medio twice: the second start reuses the profile that already has VLibras.
for conta in [*COMPARTILHADAS, ADULTO, "alunos-medio"]:
    print(f"==> {conta}", flush=True)
    r = firefox(conta)
    print(f"    {r}", flush=True)
    confere(conta, "vlibras", r["vlibras"], VERSAO)
    confere(conta, "vlibras-barra", r["barra"], "sim")
    confere(conta, "vlibras-lista", r["vlibras-lista"], "sim")
    # about:addons as shipped: nothing to install for the shared accounts,
    # as stock for the adult. VLibras is listed, so no empty-list message.
    pagina = "oculta" if conta in COMPARTILHADAS else "visivel"
    confere(conta, "vazia", r["vazia"], "oculta")
    confere(conta, "busca", r["busca"], pagina)
    confere(conta, "painel", r["painel"], pagina)
    for tipo in ("extension", "theme"):
        confere(conta, f"recomendadas-{tipo}", r[f"recomendadas-{tipo}"], "ausente" if pagina == "oculta" else "visivel")
    if conta in COMPARTILHADAS:
        confere(conta, "travadas", r["travadas"], list(TRAVAS))
        confere(conta, "instalar", r["instalar"], False)
        confere(conta, "valores", r["vale"], TRAVAS)
        confere(conta, "topicos", r["topicos"], ["addon-install-disabled"])
        confere(conta, "aviso", r["aviso"], "sem-botao")
    else:
        confere(conta, "travadas", r["travadas"], [])
        confere(conta, "instalar", r["instalar"], True)
        confere(conta, "valores", r["vale"], TENTATIVA)
        confere(conta, "aviso", r["aviso"], "nenhum")
        if "addon-install-started" not in r["topicos"] or "addon-install-disabled" in r["topicos"]:
            falhas.append(f"{conta}: a instalação não começou: {r['topicos']}")

# A school proxy in the Proxy policy, not locked there: the policy replaces
# tabula.cfg's locked values and keeps them locked, so the proxy applies to
# the shared account and the account still cannot change it.
POLITICAS = "/etc/firefox/policies/policies.json"
with open(POLITICAS, encoding="utf-8") as f:
    politicas = json.load(f)
politicas["policies"]["Proxy"] = {"Mode": "manual", "HTTPProxy": "10.8.8.8:3128", "UseHTTPProxyForAllProtocols": True}
with open(POLITICAS, "w", encoding="utf-8") as f:
    json.dump(politicas, f)
print("==> criancas, com a política Proxy", flush=True)
r = firefox("criancas", "perfil-proxy")
print(f"    {r}", flush=True)
confere("criancas+Proxy", "travadas", r["travadas"], list(TRAVAS))
confere("criancas+Proxy", "valores", r["vale"],
        TRAVAS | {"network.proxy.type": 1, "network.proxy.http": "10.8.8.8", "network.proxy.ssl": "10.8.8.8"})

# VLibras blocked for every account, as docs/acessibilidade.md says to remove
# it: the extension list is empty, and its message links to addons.mozilla.org
# for the adult only.
del politicas["policies"]["Proxy"]
politicas["policies"]["ExtensionSettings"]["@vlibras-plugin"]["installation_mode"] = "blocked"
with open(POLITICAS, "w", encoding="utf-8") as f:
    json.dump(politicas, f)
for conta in ["criancas", ADULTO]:
    print(f"==> {conta}, sem o VLibras", flush=True)
    r = firefox(conta, "perfil-sem-vlibras", so_pagina=True)
    print(f"    {r}", flush=True)
    confere(f"{conta}-VLibras", "vlibras-lista", r["vlibras-lista"], "nao")
    confere(f"{conta}-VLibras", "vazia", r["vazia"], "oculta" if conta in COMPARTILHADAS else "visivel")
    confere(f"{conta}-VLibras", "busca", r["busca"], "oculta" if conta in COMPARTILHADAS else "visivel")

for f in falhas:
    print(f"FALHOU: {f}")
sys.exit(1 if falhas else 0)
PY
status=$?
[ "$status" -eq 0 ] && echo "OK" || echo "FALHOU"
exit "$status"
