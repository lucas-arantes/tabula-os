#!/bin/sh
# Tests tabula-infantil's gcompris wrapper, and the teclado-durante helper it
# runs GCompris through, with fake programs: GCompris always runs full screen
# with the caller's arguments; with TECLADO=sim a showing Onboard is hidden
# while GCompris runs and shown again when it closes, and a hidden or stopped
# Onboard is left alone. Needs no GCompris, Onboard or root.
# Runs in lint.
set -u

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
original=$ROOT/packages/tabula-infantil/files/usr/libexec/tabula-infantil/gcompris
raiz=$(mktemp -d)
trap 'rm -rf "$raiz"' EXIT
export LC_ALL=C.UTF-8
registro=$raiz/registro
REGISTRO=$registro
export REGISTRO

falhou=0
falha() { echo "FALHOU: $*"; falhou=1; }

# The wrapper with its absolute paths pointing at fakes and at the repository's
# teclado-durante, which hides and shows Onboard for it.
script=$raiz/gcompris
sed -e "s|/usr/libexec/tabula-infantil/gcompris-offline|$raiz/gcompris-offline|" \
    -e "s|/usr/libexec/tabula-infantil/teclado-durante|$raiz/teclado-durante|" \
    -e "s|/usr/games/gcompris-qt|$raiz/gcompris-qt|" "$original" >"$script"
grep -q '/usr/' "$script" && falha "o script tem outro caminho absoluto"
cp "$(dirname "$original")/teclado-durante" "$raiz/teclado-durante"
grep -q '/usr/' "$raiz/teclado-durante" && falha "teclado-durante tem um caminho absoluto"

# Two PATHs, both with only the tools the script needs: one with a fake
# tabula-acessibilidade whose "estado" prints $ESTADO, one without it.
sem=$raiz/sem
com=$raiz/com
mkdir -p "$sem" "$com"
for programa in grep id mkdir rm sleep; do
    ln -s "$(command -v "$programa")" "$sem/$programa"
    ln -s "$(command -v "$programa")" "$com/$programa"
done
falso() {
    cat >"$2/$1"
    chmod 755 "$2/$1"
}
cat >"$raiz/gcompris-offline" <<'EOF'
#!/bin/sh
echo gcompris-offline >>"$REGISTRO"
EOF
# With $PARAR set, Onboard stops while GCompris runs (the keyboard turned off).
cat >"$raiz/gcompris-qt" <<'EOF'
#!/bin/sh
echo "gcompris-qt $*" >>"$REGISTRO"
[ -z "${PARAR:-}" ] || : >"$PARAR"
EOF
chmod 755 "$raiz/gcompris-offline" "$raiz/gcompris-qt"
for pasta in "$sem" "$com"; do
    # Onboard runs when $ONBOARD is "sim", until GCompris stops it ($PARAR).
    falso pgrep "$pasta" <<'EOF'
#!/bin/sh
[ "$ONBOARD" = sim ] && ! [ -e "${PARAR:-/nonexistent}" ]
EOF
    # Onboard's D-Bus service, which owns its name: the Visible property is
    # $VISIVEL. (An Onboard still starting is tested in tuxpaint.sh.)
    falso gdbus "$pasta" <<'EOF'
#!/bin/sh
case "$*" in
    *NameHasOwner*) echo '(true,)' ;;
    *Properties.Get*) printf '(<%s>,)\n' "$VISIVEL" ;;
    *) for metodo; do :; done; echo "gdbus ${metodo##*.}" >>"$REGISTRO" ;;
esac
EOF
done
falso tabula-acessibilidade "$com" <<'EOF'
#!/bin/sh
[ "$1" = estado ] || exit 2
printf 'LEITOR=nao\n%s\nCONTRASTE=nao\nTEXTO_GRANDE=nao\nDISLEXIA=nao\n' "$ESTADO"
EOF

shbin=$(command -v sh)
# teclado-durante notes in the runtime folder which games run with Onboard
# hidden: a scratch one, and it must be empty after each run.
XDG_RUNTIME_DIR=$raiz/run
export XDG_RUNTIME_DIR
# rodar PATH-DIR TECLADO-LINE ONBOARD VISIVEL: runs the wrapper once with the
# arguments --launch x, then waits for the Onboard watcher (it checks every 2 s).
rodar() {
    : >"$registro"
    ESTADO=$2 ONBOARD=$3 VISIVEL=$4 PATH=$1 "$shbin" "$script" --launch x || falha "saída $? com '$2'"
    sleep 3
    [ -z "$(ls -A "$XDG_RUNTIME_DIR/tabula-infantil/teclado-escondido" 2>/dev/null)" ] ||
        falha "'$2': ficou um arquivo em teclado-escondido"
}
igual() {
    [ "$(cat "$registro")" = "$1" ] || falha "$2: obtido
$(cat "$registro")
esperado
$1"
}

SEMPRE='gcompris-offline
gcompris-qt --fullscreen --launch x'

# 1. Keyboard off: full screen, Onboard untouched.
rodar "$com" TECLADO=nao sim true
igual "$SEMPRE" "1: teclado desligado"

# 2. Keyboard on and Onboard showing: hidden before GCompris, shown after.
rodar "$com" TECLADO=sim sim true
igual 'gcompris-offline
gdbus Hide
gcompris-qt --fullscreen --launch x
gdbus Show' "2: teclado ligado"

# 2b. Onboard stopped while GCompris ran: not shown, nor started by D-Bus.
rm -f "$raiz/parado"
PARAR=$raiz/parado
export PARAR
rodar "$com" TECLADO=sim sim true
igual 'gcompris-offline
gdbus Hide
gcompris-qt --fullscreen --launch x' "2b: Onboard parado durante o jogo"
unset PARAR

# 3. Keyboard on but Onboard already hidden by the child: left hidden.
rodar "$com" TECLADO=sim sim false
igual "$SEMPRE" "3: já escondido"

# 4. Keyboard on but Onboard not running: D-Bus would start it, so no call.
rodar "$com" TECLADO=sim nao true
igual "$SEMPRE" "4: Onboard parado"

# 5. Only an exact TECLADO=sim line counts; no tabula-acessibilidade, nothing.
rodar "$com" 'TECLADO=sim ' sim true
igual "$SEMPRE" "5: linha errada"
rodar "$sem" TECLADO=sim sim true
igual "$SEMPRE" "5: sem acessibilidade"

if [ "$falhou" -eq 0 ]; then echo "PASS: gcompris"; fi
exit "$falhou"
