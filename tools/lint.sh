#!/bin/bash
# Checks everything that can be checked without building: shell scripts,
# Python, XML and SVG, desktop files, JSON and YAML, the Firefox autoconfig,
# tabula-tempo, accessibility, the version, the package and ISO build scripts, the
# design tokens, the website and the translations. Same checks as CI.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
# Messages with accents must print the same in CI containers.
export LC_ALL=C.UTF-8

failed=0
step() { echo "==> $*"; }
fail() { echo "FAIL: $*"; failed=1; }

step "shell scripts (shellcheck)"
mapfile -t scripts < <(grep -rlE '^#!/bin/(ba)?sh' \
    --exclude-dir=build --exclude-dir=.debhelper --exclude-dir=__pycache__ \
    packages tools iso tests)
mapfile -t sourced < <(find packages -path '*/Xsession.d/*' -type f; echo packages/tabula-instalador/helpers/tabula-common)
if command -v shellcheck >/dev/null; then
    shellcheck -x -e SC1091 "${scripts[@]}" || fail shellcheck
    shellcheck -s sh -e SC1091 "${sourced[@]}" || fail "shellcheck (sourced files)"
else
    for s in "${scripts[@]}" "${sourced[@]}"; do sh -n "$s" || fail "$s"; done
    echo "(shellcheck not installed: syntax check only)"
fi

step "python (ruff, pytest)"
# The apps' entry scripts have no .py extension, so ruff needs their names.
python=(packages tests tools design packages/tabula-central/tabula-central packages/tabula-lancador/tabula-lancador
    packages/tabula-conteudo/files/usr/sbin/tabula-conteudo)
ruff check "${python[@]}" || fail ruff
ruff format --check "${python[@]}" || fail "ruff format"
for app in tabula-lancador tabula-central tabula-tema tabula-vlibras tabula-conteudo tabula-instalador; do
    [ -d "packages/$app/tests" ] || continue
    (cd "packages/$app" && python3 -m pytest -q -p no:cacheprovider tests) || fail "pytest $app"
done
python3 -m pytest -q -p no:cacheprovider tests/vm || fail "pytest tests/vm"
python3 -m pytest -q -p no:cacheprovider tests/acessibilidade || fail "pytest tests/acessibilidade"

step "xml and svg"
while IFS= read -r f; do
    python3 -c 'import sys, xml.dom.minidom as m; m.parse(sys.argv[1])' "$f" || fail "$f"
done < <(find packages design iso site -path '*/build' -prune -o \( -name '*.xml' -o -name '*.policy' \
    -o -name '*.conf' -path '*fontconfig*' -o -name '*.menu' -o -name '*.svg' \) -print)

step "desktop files"
if command -v desktop-file-validate >/dev/null; then
    # Session files use DesktopNames, and Xfce helpers the X-XFCE-Helper type,
    # which the validator does not know.
    find packages -path '*/build' -prune -o -name '*.desktop' -not -path '*/xsessions/*' \
        -not -path '*/xfce4/helpers/*' -print0 |
        xargs -0 desktop-file-validate --no-hints || fail desktop-file-validate
fi

step "json and yaml"
while IFS= read -r f; do python3 -m json.tool "$f" >/dev/null || fail "$f"; done < <(find packages -path '*/build' -prune -o -name '*.json' -print)
python3 - <<'PY' || fail yaml
import glob, yaml
files = glob.glob("packages/tabula-instalador/calamares/**/*.conf", recursive=True)
files += glob.glob("packages/tabula-instalador/calamares/**/*.desc", recursive=True)
files += glob.glob("packages/tabula-instalador/calamares-modules/*/module.desc")
files += glob.glob(".github/workflows/*.yml")
for f in files:
    yaml.safe_load(open(f, encoding="utf-8"))
print(f"{len(files)} files ok")
# The installer must prefer the greeter 60-tabula.conf names. Otherwise Calamares
# writes Debian's lightdm-greeter (lightdm-gtk-greeter) into the installed
# system's lightdm.conf, which overrides 60-tabula.conf.
dm = yaml.safe_load(open("packages/tabula-instalador/calamares/modules/displaymanager.conf", encoding="utf-8"))
conf = open("packages/tabula-base/files/usr/share/lightdm/lightdm.conf.d/60-tabula.conf", encoding="utf-8").read()
greeters = dm.get("lightdm", {}).get("preferred_greeters", [])
assert greeters and greeters[0].endswith(".desktop"), "displaymanager.conf: no preferred greeter"
assert f"greeter-session={greeters[0][:-8]}" in conf.split("\n"), "displaymanager.conf: not the 60-tabula.conf greeter"
# The adult's password must not be empty. Calamares 3.3 ignores "nonempty", and
# with weak passwords allowed every check is only a warning.
users = yaml.safe_load(open("packages/tabula-instalador/calamares/modules/users.conf", encoding="utf-8"))
assert users.get("allowWeakPasswords") is False, "users.conf: weak passwords turn the empty check into a warning"
assert users.get("passwordRequirements", {}).get("minLength", 0) >= 1, "users.conf: empty adult password allowed"
inst_settings = "packages/tabula-instalador/calamares/settings.conf"
# grubcfg appends "splash" itself when plymouth is installed.
grub = yaml.safe_load(open("packages/tabula-instalador/calamares/modules/grubcfg.conf", encoding="utf-8"))
assert "splash" not in grub.get("kernel_params", []), "grubcfg.conf: splash would be on the kernel line twice"
# The install log stays on the installed system (preservefiles), just before umount.
execs = [m for step in yaml.safe_load(open(inst_settings, encoding="utf-8"))["sequence"] for m in step.get("exec", [])]
assert execs[-2:] == ["preservefiles", "umount"], "settings.conf: preservefiles must run right before umount"
# Calamares does not create the destination folder: keep it in /var/log itself.
for f in yaml.safe_load(open("packages/tabula-instalador/calamares/modules/preservefiles.conf", encoding="utf-8"))["files"]:
    assert f["dest"].rsplit("/", 1)[0] == "/var/log", f"preservefiles.conf: {f['dest']} is in a folder that may not exist"
# The Resumo page is Tabula's QML (summaryq): the widget summary says nothing
# about Uso, Contas or Usuários. It repeats the account names of the profiles.
import re
inst = "packages/tabula-instalador/calamares/"
settings = yaml.safe_load(open(inst + "settings.conf", encoding="utf-8"))
shown = [m for step in settings["sequence"] for m in step.get("show", [])]
assert "summaryq" in shown and "summary" not in shown, "settings.conf: the Resumo must be summaryq"
assert yaml.safe_load(open(inst + "modules/summaryq.conf", encoding="utf-8")).get("qmlSearch") == "branding", \
    "summaryq.conf: qmlSearch must be branding"
qml = open(inst + "branding/tabula/summaryq.qml", encoding="utf-8").read()
# Calamares emits Global.changed() with the storage locked: a handler that
# reads Global hangs the installer on the welcome page.
assert not re.search(r"target:\s*Global\b", qml), "summaryq.qml: never connect to Global's changed() signal"
for perfil in ("infantil", "fundamental", "medio"):
    conf = open(f"packages/tabula-{perfil}/files/usr/share/tabula/perfis/{perfil}.conf", encoding="utf-8").read()
    nomes = {k: re.search(rf'^{k}="?([^"\n]*)"?$', conf, re.M).group(1) for k in ("NOME_ESCOLA", "NOME_CASA")}
    linha = re.search(rf'^\s*"{perfil}": \{{ "escola": "([^"]*)", "casa": "([^"]*)"', qml, re.M)
    assert linha and linha.groups() == (nomes["NOME_ESCOLA"], nomes["NOME_CASA"]), \
        f"summaryq.qml: account names for {perfil} differ from {perfil}.conf {nomes}"
PY

step "firefox (autoconfig)"
command -v node >/dev/null || echo "(node not installed: the autoconfig file is checked but not run)"
python3 -m pytest -q -p no:cacheprovider tests/firefox || fail "firefox autoconfig"

step "screen time (tabula-tempo)"
sh packages/tabula-tempo/tests/traducao.sh || fail "tabula-tempo translation"
sh packages/tabula-tempo/tests/aplicar.sh || fail "tabula-tempo-aplicar"
sh packages/tabula-tempo/tests/cliente.sh || fail "tabula-tempo cliente"

step "accessibility (tabula-acessibilidade, installer, launcher, kid apps)"
for t in packages/tabula-acessibilidade/tests/*.sh packages/tabula-instalador/tests/acessibilidade.sh \
    packages/tabula-lancador/tests/*.sh tests/infantil/*.sh; do
    [ -f "$t" ] || continue
    sh "$t" || fail "$t"
done
# The login screen's on-screen keyboard needs AltGr and the key next to the left Shift.
grep -qx 'onscreen-keyboard-layout=/usr/share/onboard/layouts/Compact.onboard' \
    packages/tabula-tema/greeter/slick-greeter.conf.in || fail "greeter keyboard layout"

step "session and image (tabula-base, ISO)"
sh tests/base/rosto.sh || fail "tests/base/rosto.sh"
# Every profile's session, and the adult's (xfce), has a login screen badge.
for sessao in xfce $(sed -n 's/^SESSAO=//p' packages/*/files/usr/share/tabula/perfis/*.conf); do
    [ -f "packages/tabula-tema/greeter/badges/$sessao.svg" ] || fail "no login screen badge for the $sessao session"
done
# GRUB shows desktop-base's blue picture behind "Loading Linux" unless
# GRUB_BACKGROUND names an image tabula-tema actually builds.
fundo=$(sed -n 's/^GRUB_BACKGROUND=//p' packages/tabula-tema/grub/50-tabula.cfg)
case "$fundo" in
    /usr/share/grub/themes/tabula/*.png)
        grep -qF "\$ROOT$fundo" packages/tabula-tema/build-tema.sh ||
            fail "50-tabula.cfg: build-tema.sh does not build $fundo" ;;
    *) fail "50-tabula.cfg: no Tabula GRUB_BACKGROUND" ;;
esac
# No contrib in the image: there live-build's --firmware-chroot finds only the
# b43 installers, which download Broadcom's firmware during the build (see
# iso/auto/config). The 1150 hook checks the built image too.
# Any contrib outside a comment, so a value moved to its own continuation
# line is caught too.
if grep -nE '^[^#]*\bcontrib\b' iso/auto/config; then
    fail "iso/auto/config: contrib brings the b43 firmware installers back"
fi
if grep -rnwE 'contrib|b43-fwcutter|firmware-b43(legacy)?-installer' iso/config/archives iso/config/package-lists; then
    fail "iso/config: contrib or the b43 firmware installers are back"
fi

step "extras (tabula-conteudo, tabula-extras)"
python3 - <<'PY' || fail "extras catalog"
import json, re
cat = json.load(open("packages/tabula-conteudo/files/usr/share/tabula/conteudo/catalogo.json", encoding="utf-8"))
extras = open("packages/tabula-extras/debian/control", encoding="utf-8").read()
pacotes = set(re.findall(r"^Package: (\S+)$", extras, re.M))
fundamental = open("packages/tabula-fundamental/files/etc/xdg/xdg-tabula-fundamental/menus/xfce-applications.menu",
                   encoding="utf-8").read()
usados = set()
for i in cat["itens"]:
    if i["tipo"] == "pacote":
        assert i["pacote"] in pacotes, f"catalog: {i['pacote']} is not in tabula-extras"
        usados.add(i["pacote"])
    else:
        entrada = f"tabula-conteudo-{i['id']}.desktop"
        open(f"packages/tabula-conteudo/files/usr/share/applications/{entrada}", encoding="utf-8")
        assert ("fundamental" in i["perfis"]) == (f"<Filename>{entrada}</Filename>" in fundamental), \
            f"catalog: {i['id']} and the Fundamental menu disagree"
assert usados == pacotes, f"tabula-extras packages missing from the catalog: {pacotes - usados}"
assert "<MergeDir>/usr/share/tabula/menus/fundamental.d</MergeDir>" in fundamental, "Fundamental menu: no MergeDir"
print(f"{len(cat['itens'])} extras ok")
PY

step "version"
python3 tools/versao.py --check || fail version

step "build tools"
bash tests/tools/build-packages.sh || fail "tests/tools/build-packages.sh"
bash tests/tools/build-iso.sh || fail "tests/tools/build-iso.sh"

step "design tokens"
python3 design/gen_tokens.py --check || fail "design tokens"

step "website"
python3 tools/verificar-site.py || fail website

step "translations"
for po in packages/*/po/*.po; do msgfmt --check -o /dev/null "$po" || fail "$po"; done
sh packages/tabula-instalador/tests/traducao.sh || fail "tabula-instalador translation"
python3 packages/tabula-laboratorio/tools/verificar-traducao-veyon.py packages/tabula-laboratorio/lang/veyon_pt_BR.upstream.ts \
    packages/tabula-laboratorio/lang/veyon_pt_BR.tabula.ts || fail "Veyon pt_BR translation"
# Tabula's corrections to Xfce's pt_BR text. The package build and
# tests/base/traducoes-xfce.sh also check them against Debian's catalogues.
correcoes=$(mktemp -d)
python3 -I packages/tabula-base/tools/correcoes-pt-br.py --saida "$correcoes" packages/tabula-base/lang/*.po ||
    fail "Xfce pt_BR corrections"
rm -rf "$correcoes"

exit $failed
