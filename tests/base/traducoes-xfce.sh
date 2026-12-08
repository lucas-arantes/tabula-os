#!/bin/bash
# Tests Tabula's corrections to Xfce's pt_BR text (packages/tabula-base/lang,
# built by tools/correcoes-pt-br.py) as root in a debian:trixie container
# (CI, or tests/base/traducoes-xfce.sh --container):
#
# 1. the negative control: with Debian's catalogues alone, a pt_BR session
#    gets "Criar ligação para _URL..." in the desktop menu;
# 2. tabula-base builds from this checkout, against the catalogues Debian
#    ships now, its .deb has the corrections in
#    usr/share/locale/pt_BR.UTF-8/LC_MESSAGES, and they are installed from it;
# 3. with them, glibc's gettext gives every correction in a pt_BR.UTF-8
#    session, also when one program asks for all of them (as xfdesktop does),
#    takes every other message from Debian's catalogue, and leaves English
#    alone; a corrected label in the desktop settings window has a shortcut
#    letter no other label there uses;
# 3b. the VM probe from the .deb (autoteste-traducao.py) tells a session that
#    gets the corrections from one whose LANGUAGE, LANG or LC_ALL skips them;
# 4. the checker fails a correction that Debian's catalogue no longer has,
#    one whose "# Debian:" text is out of date, and ones that are fuzzy,
#    lost the mnemonic, have a dash or an invisible character, or no
#    "# Debian:" comment.
set -uo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
if [ "${1:-}" = --container ]; then
    engine=$(command -v podman || command -v docker)
    exec "$engine" run --rm -v "$ROOT:/src:z" -w /src docker.io/library/debian:trixie tests/base/traducoes-xfce.sh
fi
[ -f /.dockerenv ] || [ -f /run/.containerenv ] || [ "${TABULA_IN_CONTAINER:-}" = 1 ] ||
    { echo "rode num contêiner: tests/base/traducoes-xfce.sh --container" >&2; exit 1; }
[ "$(id -u)" -eq 0 ] || { echo "precisa de root" >&2; exit 1; }

export LC_ALL=C.UTF-8
falhou=0
step() { echo "==> $*"; }
falha() {
    echo "FALHOU: $*"
    falhou=1
}

BASE=$ROOT/packages/tabula-base
FERRAMENTA=$BASE/tools/correcoes-pt-br.py
DEBIAN=/usr/share/locale/pt_BR/LC_MESSAGES
PASTA=/usr/share/locale/pt_BR.UTF-8/LC_MESSAGES
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

step "setup"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq --no-install-recommends xfdesktop4-data thunar-data libexo-2-0 gettext locales python3 \
    dpkg-dev debhelper >/dev/null || { echo "apt-get falhou" >&2; exit 1; }
localedef -i pt_BR -f UTF-8 pt_BR.UTF-8 || { echo "localedef falhou" >&2; exit 1; }

# texto língua domínio mensagem: what glibc's gettext gives a session in
# that language (LANG only, as LightDM starts the session).
texto() {
    env -u LC_ALL -u LANGUAGE LANG="$1" python3 -I -c 'import locale, sys
locale.setlocale(locale.LC_ALL, "")
print(locale.dgettext(sys.argv[1], sys.argv[2]))' "$2" "$3"
}
confere() { # língua domínio mensagem esperado
    obtido=$(texto "$1" "$2" "$3")
    echo "$1 $2 \"$3\": $obtido"
    [ "$obtido" = "$4" ] || falha "$2 \"$3\" em $1: \"$obtido\", e não \"$4\""
}

step "1. só com os catálogos do Debian"
confere pt_BR.UTF-8 xfdesktop "Create _URL Link..." "Criar ligação para _URL..."
confere pt_BR.UTF-8 exo "Create Link" "Criar ligação"

step "2. construir o tabula-base e instalar as correções do .deb"
# The package as tools/build-packages.sh builds it, from a copy of this
# checkout. Only the corrections go into the system: the rest of tabula-base
# needs a whole desktop.
cp -a "$BASE" "$tmp/tabula-base"
apt-get build-dep -y -qq "$tmp/tabula-base" >/dev/null || { echo "apt-get build-dep falhou" >&2; exit 1; }
mkdir "$tmp/raiz"
if (cd "$tmp/tabula-base" && dpkg-buildpackage -b -us -uc >"$tmp/build.log" 2>&1); then
    deb=$(echo "$tmp"/tabula-base_*.deb)
    dpkg-deb -c "$deb" | awk '{print $6}' >"$tmp/conteudo"
    for dominio in xfdesktop exo thunar; do
        grep -qxF ".$PASTA/$dominio.mo" "$tmp/conteudo" || falha "o .deb não tem $PASTA/$dominio.mo"
    done
    dpkg-deb -x "$deb" "$tmp/raiz"
    mkdir -p "$PASTA"
    cp -a "$tmp/raiz$PASTA"/. "$PASTA"/
else
    cat "$tmp/build.log"
    falha "o tabula-base não construiu"
fi

step "3. com as correções do Tabula"
confere pt_BR.UTF-8 xfdesktop "Create _URL Link..." "Criar link para _URL..."
confere pt_BR.UTF-8 xfdesktop "_Link Here" "_Link aqui"
confere pt_BR.UTF-8 exo "Create Link" "Criar link"
# Messages Tabula does not correct still come from Debian's catalogue.
confere pt_BR.UTF-8 xfdesktop "_Copy" "_Copiar"
confere pt_BR.UTF-8 thunar "Ma_ke Link" "_Criar link"
confere C.UTF-8 xfdesktop "Create _URL Link..." "Create _URL Link..."
# Every correction, in every catalogue, asked for by one program, then
# Debian's text for other messages. glibc remembers where it found the first
# message of each catalogue, so a folder it only reaches the first time
# (pt_BR.utf8, for one) fails here.
cat > "$tmp/todas.py" <<'PY'
import importlib.util
import locale
import os
import sys

spec = importlib.util.spec_from_file_location("correcoes", sys.argv[1])
correcoes = importlib.util.module_from_spec(spec)
sys.modules["correcoes"] = correcoes  # dataclasses look the module up
spec.loader.exec_module(correcoes)
locale.setlocale(locale.LC_ALL, "")
erros = 0
total = 0
for po in sys.argv[2:]:
    dominio = os.path.basename(po).removesuffix(".po")
    for c in correcoes.ler(po)[1]:
        total += 1
        obtido = locale.dgettext(dominio, c.msgid)
        if obtido != c.msgstr:
            print(f"{dominio} {c.msgid!r}: {obtido!r}, e não {c.msgstr!r}")
            erros += 1
# After those, a message Tabula does not correct still comes from Debian.
for dominio, msgid, esperado in (
    ("xfdesktop", "_Copy", "_Copiar"),
    ("exo", "Create Launcher", "Criar lançador"),
    ("thunar", "Ma_ke Link", "_Criar link"),
):
    obtido = locale.dgettext(dominio, msgid)
    if obtido != esperado:
        print(f"{dominio} {msgid!r}: {obtido!r}, e não {esperado!r} do Debian")
        erros += 1
print(f"{locale.setlocale(locale.LC_MESSAGES)}: {total} correções, {erros} erro(s)")
sys.exit(1 if erros else 0)
PY
env -u LC_ALL -u LANGUAGE LANG=pt_BR.UTF-8 python3 -I "$tmp/todas.py" "$FERRAMENTA" "$BASE"/lang/*.po ||
    falha "nem todas as correções valem num mesmo programa"
# The desktop settings window: Alt plus a letter should reach one label. These
# are the labels with a shortcut in xfdesktop 4.20.1's settings window
# (settings/*.glade and xfdesktop-icon-settings.c), as the session shows them.
# Debian's text already repeats some letters; a corrected label must not.
cat > "$tmp/atalhos.py" <<'PY'
import collections
import locale
import sys

ROTULOS = [
    "_Close", "St_yle:", "_Folder:", "C_olor:", "Change the _background ", "_Random Order", "_Help",
    "_Background", "Include applications menu on _desktop right click", "_Button:", "Mo_difier:",
    "Show _application icons in menu", "_Edit desktop menu", "Show _window list menu on desktop middle click",
    "B_utton:", "Modi_fier:", "Sh_ow application icons in menu", "List windows on a_ll workspaces",
    "Show workspace _names in list", "Use _submenus for the windows in each workspace",
    "Show s_ticky windows only in active workspace",
    "Show a section listing all _urgent windows on other workspaces",
    "Show a_dd and remove workspace options in list", "_Menus", "Icon _type:", "Icon _size:", "Fo_nt size:",
    "Show icon toolt_ips. Size:", "Font co_lor:", "Label bac_kground color:", "Placement _direction:",
    "Show icons only on _primary display", "Single click to _activate items", "_Underline text on hover",
    "Show confirmation dialog before arran_ging icons", "Desktop _Icons", "Show t_humbnails",
    "_Arrange folders before files", "_Keyboard Shortcuts",
]
CORRIGIDOS = ["Desktop _Icons"]


def letra(rotulo):
    texto = locale.dgettext("xfdesktop", rotulo)
    return texto, texto[texto.index("_") + 1].lower() if "_" in texto else None


locale.setlocale(locale.LC_ALL, "")
por_letra = collections.defaultdict(list)
for rotulo in ROTULOS:
    por_letra[letra(rotulo)[1]].append(rotulo)
erros = 0
for rotulo in CORRIGIDOS:
    texto, tecla = letra(rotulo)
    outros = [r for r in por_letra[tecla] if r != rotulo]
    print(f"{texto}: Alt+{(tecla or '?').upper()}" + (f", também em {outros}" if outros else ""))
    erros += tecla is None or bool(outros)
sys.exit(1 if erros else 0)
PY
env -u LC_ALL -u LANGUAGE LANG=pt_BR.UTF-8 python3 -I "$tmp/atalhos.py" ||
    falha "uma correção repete o atalho de outro rótulo nas configurações da área de trabalho"

step "3b. a sonda da VM (autoteste-traducao.py)"
SONDA=$tmp/raiz/usr/libexec/tabula-base/autoteste-traducao.py
sonda() { # esperado VAR=valor...: the probe's line for a session with that environment
    esperado=$1
    shift
    printf '%s\0' "$@" >"$tmp/environ"
    obtido=$(LC_ALL=C python3 -I "$SONDA" "$tmp/environ")
    echo "$*: $obtido"
    [ "$obtido" = "traducao $esperado" ] || falha "sonda com $*: \"$obtido\", e não \"traducao $esperado\""
}
if [ -f "$SONDA" ]; then
    sonda "menu=link LANGUAGE=- LC_ALL=- LC_MESSAGES=-" LANG=pt_BR.UTF-8 HOME=/root
    sonda "menu=ligacao LANGUAGE=pt_BR:pt LC_ALL=- LC_MESSAGES=-" LANG=pt_BR.UTF-8 LANGUAGE=pt_BR:pt
    sonda "menu=ligacao LANGUAGE=- LC_ALL=- LC_MESSAGES=-" LANG=pt_BR.utf8
    sonda "menu=link LANGUAGE=- LC_ALL=- LC_MESSAGES=pt_BR.UTF-8" LANG=C.UTF-8 LC_MESSAGES=pt_BR.UTF-8
    sonda "menu=ingles LANGUAGE=- LC_ALL=C.UTF-8 LC_MESSAGES=-" LANG=pt_BR.UTF-8 LC_ALL=C.UTF-8
else
    falha "o .deb não tem /usr/libexec/tabula-base/autoteste-traducao.py"
fi

step "4. o verificador recusa correções erradas"
# po nome entrada: a xfdesktop.po with this one entry, in its own folder.
po() {
    mkdir -p "$tmp/$1"
    {
        printf 'msgid ""\nmsgstr ""\n"Language: pt_BR\\n"\n"Content-Type: text/plain; charset=UTF-8\\n"\n\n'
        printf '%s\n' "$2"
    } > "$tmp/$1/xfdesktop.po"
}
verifica() { python3 -I "$FERRAMENTA" --debian "$DEBIAN" "$tmp/$1/xfdesktop.po" >/dev/null 2>&1; }
recusa() { # nome entrada
    po "$1" "$2"
    if verifica "$1"; then falha "o verificador aceitou: $1"; else echo "recusada: $1"; fi
}
LIGACAO='# Debian: "Criar ligação para _URL..."
msgid "Create _URL Link..."'
# The positive control: the same file with a good entry passes.
po "correta" "$LIGACAO"$'\nmsgstr "Criar link para _URL..."'
verifica correta || falha "o verificador recusou uma correção certa"
recusa "mensagem que o Debian não tem" '# Debian: "Criar ligação para _URL..."
msgid "Create _URL Shortcut..."
msgstr "Criar atalho para _URL..."'
recusa "texto do Debian desatualizado" '# Debian: "Criar ligação para a _URL..."
msgid "Create _URL Link..."
msgstr "Criar link para _URL..."'
recusa "fuzzy" '# Debian: "Criar ligação para _URL..."
#, fuzzy
msgid "Create _URL Link..."
msgstr "Criar link para _URL..."'
recusa "sem mnemônico" "$LIGACAO"$'\nmsgstr "Criar link para URL..."'
# An em dash and U+202D (LEFT-TO-RIGHT OVERRIDE), written as UTF-8 bytes.
recusa "travessão" "$LIGACAO$(printf '\nmsgstr "Criar link \342\200\224 _URL..."')"
recusa "caractere invisível" "$(printf '# Debian: "Ejetando o dis\\u202dpositivo"\nmsgid "Ejecting device"\nmsgstr "Ejetando o dis\342\200\255positivo"')"
recusa "sem o texto do Debian" 'msgid "Create _URL Link..."
msgstr "Criar link para _URL..."'

[ $falhou = 0 ] && echo "TUDO OK"
exit $falhou
