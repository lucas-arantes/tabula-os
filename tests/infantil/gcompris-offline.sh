#!/bin/sh
# Tests tabula-infantil's gcompris-offline in a temporary home with a fake
# tabula-acessibilidade: GCompris's own on-screen keyboard (virtualKeyboard in
# [%General]) follows TECLADO=sim, is switched back off only when Tabula
# switched it on (the marker file), and no other setting changes. Needs no
# GCompris and no root. Runs in lint.
set -u

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
script=$ROOT/packages/tabula-infantil/files/usr/libexec/tabula-infantil/gcompris-offline
raiz=$(mktemp -d)
trap 'rm -rf "$raiz"' EXIT
export LC_ALL=C.UTF-8
export HOME="$raiz/home"
unset XDG_CONFIG_HOME XDG_STATE_HOME
conf=$HOME/.config/gcompris/gcompris-qt.conf
marca=$HOME/.local/state/tabula-acessibilidade/gcompris-teclado

falhou=0
falha() { echo "FALHOU: $*"; falhou=1; }

# Two PATHs, both with only the tools the script needs: one with a fake
# tabula-acessibilidade whose "estado" prints $ESTADO, one without it.
sem=$raiz/sem
com=$raiz/com
mkdir -p "$sem" "$com"
for programa in awk dirname grep mkdir mv rm; do
    ln -s "$(command -v "$programa")" "$sem/$programa"
    ln -s "$(command -v "$programa")" "$com/$programa"
done
cat >"$com/tabula-acessibilidade" <<'EOF'
#!/bin/sh
[ "$1" = estado ] || exit 2
printf 'LEITOR=nao\n%s\nCONTRASTE=nao\nTEXTO_GRANDE=nao\nDISLEXIA=nao\n' "$ESTADO"
EOF
chmod 755 "$com/tabula-acessibilidade"

shbin=$(command -v sh)
# rodar PATH-DIR TECLADO-LINE: runs the script once.
rodar() {
    ESTADO=$2 PATH=$1 "$shbin" "$script" || falha "saída $? com '$2'"
}
# comecar TEXT: a fresh home whose GCompris settings hold TEXT ("" = no file).
comecar() {
    rm -rf "$HOME"
    mkdir -p "${conf%/*}"
    if [ -n "$1" ]; then printf '%s' "$1" >"$conf"; fi
}
igual() {
    esperado=$(printf '%s' "$1")
    [ "$(cat "$conf")" = "$esperado" ] || falha "$2: obtido
$(cat "$conf")
esperado
$esperado"
}
marcado() { [ -e "$marca" ] || falha "$1: sem a marca"; }
sem_marca() { [ ! -e "$marca" ] || falha "$1: marca sobrou"; }

PADRAO='[%General]
enableAutomaticDownloads=false

[Internal]
exeCount=1
lastGCVersionRan=999999'

FAMILIA='[%General]
fullscreen=true
enableAutomaticDownloads=true
virtualKeyboard=VALOR
locale=pt_BR.UTF-8

[Internal]
exeCount=7
lastGCVersionRan=250012

[Outro]
virtualKeyboard=fica'

# 1. Keyboard on, no settings yet: the key is added inside [%General].
comecar ""
rodar "$com" TECLADO=sim
igual '[%General]
enableAutomaticDownloads=false
virtualKeyboard=true

[Internal]
exeCount=1
lastGCVersionRan=999999' "1: chave nova"
marcado "1"

# 2. Keyboard on, the family had it off: it is replaced; nothing else changes,
#    not even the same key in another group.
comecar "$(echo "$FAMILIA" | sed 's/VALOR/false/')"
rodar "$com" TECLADO=sim
igual "$(echo "$FAMILIA" | sed 's/VALOR/true/')" "2: chave trocada"
marcado "2"
# Running again changes nothing.
rodar "$com" TECLADO=sim
igual "$(echo "$FAMILIA" | sed 's/VALOR/true/')" "2: de novo"

# 3. Keyboard off and Tabula turned it on before (marker): back to false.
rodar "$com" TECLADO=nao
igual "$(echo "$FAMILIA" | sed 's/VALOR/false/')" "3: volta a false"
sem_marca "3"

# 4. Keyboard off and no marker: the family's own choice stays.
comecar "$(echo "$FAMILIA" | sed 's/VALOR/true/')"
rodar "$com" TECLADO=nao
igual "$(echo "$FAMILIA" | sed 's/VALOR/true/')" "4: escolha da família"
sem_marca "4"
comecar ""
rodar "$com" TECLADO=nao
igual "$PADRAO" "4: sem chave"

# 5. Only an exact TECLADO=sim line counts.
for linha in TECLADO=simm 'TECLADO=sim ' xTECLADO=sim TECLADO=; do
    comecar ""
    rodar "$com" "$linha"
    igual "$PADRAO" "5: '$linha'"
    sem_marca "5: '$linha'"
done

# 6. Without tabula-acessibilidade nothing about the keyboard happens, even
#    with a marker left behind.
comecar "$(echo "$FAMILIA" | sed 's/VALOR/true/')"
mkdir -p "${marca%/*}" && : >"$marca"
rodar "$sem" TECLADO=sim
igual "$(echo "$FAMILIA" | sed 's/VALOR/true/')" "6: sem acessibilidade"
marcado "6"

# 7. XDG_STATE_HOME moves the marker.
comecar ""
XDG_STATE_HOME=$raiz/estado
export XDG_STATE_HOME
rodar "$com" TECLADO=sim
[ -e "$raiz/estado/tabula-acessibilidade/gcompris-teclado" ] || falha "7: marca fora de XDG_STATE_HOME"
sem_marca "7"
unset XDG_STATE_HOME

if [ "$falhou" -eq 0 ]; then echo "PASS: gcompris-offline"; fi
exit "$falhou"
