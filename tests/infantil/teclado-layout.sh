#!/bin/sh
# Tests the Onboard layout of the Infantil session: the session script picks
# it, it is Onboard's Compact layout without the keys a child could press by
# mistake (hide, move, the snippets layer), and it draws the keys from
# Onboard's own SVG files. Needs no Onboard. Runs in lint.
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

[ "$falhou" -eq 0 ] && echo "teclado-layout: ok"
exit "$falhou"
