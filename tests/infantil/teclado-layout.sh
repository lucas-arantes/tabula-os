#!/bin/sh
# Tests the Onboard layout of the Infantil session: the session script picks
# it, it is Onboard's Compact layout without the keys a child could press by
# mistake (hide, move, the snippets layer), and it draws the keys from
# Onboard's own SVG files. Onboard's system defaults for the session hold the
# same settings the session script writes, and no other onboard-defaults.conf
# can override them. Needs no Onboard. Runs in lint.
set -u

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
files=$ROOT/packages/tabula-infantil/files
caminho=/usr/share/tabula/infantil/onboard/Tabula-Infantil.onboard
layout=$files$caminho
pasta=$(dirname "$layout")

falhou=0
falha() { echo "FALHOU: $*"; falhou=1; }

grep -qx "    gsettings set org.onboard layout $caminho 2>/dev/null || true" \
    "$files/usr/libexec/tabula-infantil/sessao" || falha "a sessão não escolhe o layout $caminho"
[ -f "$layout" ] || { echo "FALHOU: falta $layout"; exit 1; }

# Well-formed, and the keys a child must not find, or must find.
ids=$(python3 - "$layout" <<'EOF'
import sys
import xml.etree.ElementTree as ET

root = ET.parse(sys.argv[1]).getroot()
for key in root.iter("key"):
    print(key.get("id"))
for panel in root.iter("panel"):
    if panel.get("layer"):
        print("layer:" + panel.get("layer"))
EOF
) || falha "o layout não é um XML válido"
for proibida in hide move layer2 quit settings m0 layer:utils; do
    printf '%s\n' "$ids" | grep -qx "$proibida" && falha "o layout tem a tecla $proibida"
done
for precisa in layer0 layer1 layer:alpha layer:numbers SPCE BKSP RTRN AC10 RALT; do
    printf '%s\n' "$ids" | grep -qx "$precisa" || falha "o layout não tem $precisa"
done

# Onboard opens each SVG relative to the layout's folder: every one must be a
# Compact file in /usr/share/onboard/layouts.
svgs=$(grep -o "filename=[\"'][^\"']*" "$layout" | sed "s/^filename=.//" | sort -u)
[ -n "$svgs" ] || falha "o layout não usa nenhum SVG"
printf '%s\n' "$svgs" | while read -r svg; do
    case "$svg" in
        ../../../onboard/layouts/Compact-Alpha.svg | ../../../onboard/layouts/Compact-Numbers.svg) ;;
        *) echo "FALHOU: SVG inesperado: $svg"; exit 1 ;;
    esac
    [ "$(cd "$pasta" && realpath -m "$svg")" = "$files/usr/share/onboard/layouts/${svg##*/}" ] || {
        echo "FALHOU: $svg não chega a /usr/share/onboard/layouts"
        exit 1
    }
done || falhou=1

# Onboard's system defaults for the Infantil session hold the same settings
# the session script writes for the account: the account may have no Onboard
# settings at login (after the lab reset), and then the write may not reach
# dconf, so the defaults file is what docks the keyboard.
padroes=$files/etc/xdg/xdg-tabula-infantil/onboard/onboard-defaults.conf
if [ ! -f "$padroes" ]; then
    falha "falta $padroes"
else
    esperado=$(python3 - "$padroes" <<'EOF'
import configparser
import sys

p = configparser.ConfigParser()
p.optionxform = str
p.read(sys.argv[1], encoding="utf-8")
for section in p.sections():
    schema = "org.onboard" if section == "main" else "org.onboard." + section
    for key, value in p.items(section):
        print(schema, key, {"True": "true", "False": "false"}.get(value, value))
EOF
) || falha "$padroes não é um arquivo INI válido"
    obtido=$(sed -n 's/^ *gsettings set \(org\.onboard[a-z.-]*\) \([a-z-]*\) \([^ ]*\) .*/\1 \2 \3/p' \
        "$files/usr/libexec/tabula-infantil/sessao")
    [ "$(printf '%s\n' "$esperado" | sort)" = "$(printf '%s\n' "$obtido" | sort)" ] ||
        falha "onboard-defaults.conf e o script da sessão divergem:
$esperado
---
$obtido"
    for linha in "org.onboard layout $caminho" "org.onboard.window docking-enabled true" \
        "org.onboard.window docking-edge bottom" "org.onboard.window force-to-top true"; do
        printf '%s\n' "$esperado" | grep -qxF "$linha" || falha "onboard-defaults.conf não tem '$linha'"
    done
fi
# Onboard reads every onboard-defaults.conf it finds and the last one wins:
# one in a later XDG_CONFIG_DIRS folder (such as xdg-tabula), in
# /usr/share/onboard or in /etc/onboard would override the Infantil one.
outros=$(find "$ROOT/packages" "$ROOT/iso/config" \( -path "$ROOT/packages/*/debian/*/*" -o -path "$ROOT/packages/*/build" \) \
    -prune -o -name onboard-defaults.conf ! -path "$padroes" -print 2>/dev/null)
[ -z "$outros" ] || falha "outro onboard-defaults.conf no projeto: $outros"

[ "$falhou" -eq 0 ] && echo "teclado-layout: ok"
exit "$falhou"
