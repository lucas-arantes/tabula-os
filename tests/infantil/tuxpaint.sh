#!/bin/sh
# Tests tabula-infantil's tuxpaint wrapper with fake programs: Tux Paint runs
# full screen at the screen's resolution, saving in "Meus Trabalhos/Desenhos"
# itself (through a "saved" link in its savedir),
# with only options Tux Paint 0.9.34 accepts (a bare --fullscreen made it exit
# at once); with TECLADO=sim it gets its own keyboard and a showing Onboard
# hides while it runs, through teclado-durante, keeping the wrapper's pid, and
# comes back only when the last game that runs with it hidden exits. An Onboard
# that is still starting is hidden once it answers, and is never called before
# it owns its D-Bus name (that call would start a second Onboard).
# Needs no Tux Paint, Onboard or root. Runs in lint.
set -u

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
pasta_original=$ROOT/packages/tabula-infantil/files/usr/libexec/tabula-infantil
raiz=$(mktemp -d)
trap 'rm -rf "$raiz"' EXIT
export LC_ALL=C.UTF-8
registro=$raiz/registro
REGISTRO=$registro
export REGISTRO

falhou=0
falha() { echo "FALHOU: $*"; falhou=1; }

# The wrapper with its absolute paths pointing at a fake Tux Paint and at the
# repository's teclado-durante.
script=$raiz/tuxpaint
sed -e "s|/usr/libexec/tabula-infantil/teclado-durante|$raiz/teclado-durante|" \
    -e "s|/usr/bin/tuxpaint|$raiz/tuxpaint-bin|" "$pasta_original/tuxpaint" >"$script"
grep -q '/usr/' "$script" && falha "o script tem outro caminho absoluto"
cp "$pasta_original/teclado-durante" "$raiz/teclado-durante"

# Every option the wrapper passes must be one Tux Paint 0.9.34 lists in
# "tuxpaint --usage" (--savedir takes its folder as the next argument).
opcoes=$(grep -v '^[[:space:]]*#' "$pasta_original/tuxpaint" | grep -o -- '--[a-z=-]*' | sort -u | tr '\n' ' ')
[ "$opcoes" = "--fullscreen=native --onscreen-keyboard --savedir " ] ||
    falha "opções inesperadas para o Tux Paint: '$opcoes'"

# Two PATHs, both with only the tools the scripts need: one with a fake
# tabula-acessibilidade whose "estado" prints $ESTADO, one without it.
sem=$raiz/sem
com=$raiz/com
mkdir -p "$sem" "$com"
for programa in cat date grep id ln mkdir rm sleep; do
    ln -s "$(command -v "$programa")" "$sem/$programa"
    ln -s "$(command -v "$programa")" "$com/$programa"
done
falso() {
    cat >"$2/$1"
    chmod 755 "$2/$1"
}
# The fake Tux Paint logs its arguments one per line (the save folder has a
# space) and its pid, then runs for $DURAR seconds (default 0). With $PARAR
# set, Onboard stops while it runs (the keyboard turned off during the game).
cat >"$raiz/tuxpaint-bin" <<'EOF'
#!/bin/sh
echo tuxpaint >>"$REGISTRO"
for a; do echo "  $a" >>"$REGISTRO"; done
echo $$ >"$REGISTRO.pid"
[ -z "${PARAR:-}" ] || : >"$PARAR"
sleep "${DURAR:-0}"
EOF
chmod 755 "$raiz/tuxpaint-bin"
for pasta in "$sem" "$com"; do
    # Onboard runs when $ONBOARD is "sim", until Tux Paint stops it ($PARAR).
    falso pgrep "$pasta" <<'EOF'
#!/bin/sh
[ "$ONBOARD" = sim ] && ! [ -e "${PARAR:-/nonexistent}" ]
EOF
    # Onboard's D-Bus service: the Visible property is $VISIVEL. An Onboard
    # that is still starting first has no D-Bus name (for as many NameHasOwner
    # questions as the number in the file $SEM_NOME), then has the name but
    # not its keyboard object (Get fails as many times as the number in the
    # file $INICIANDO). A call to Onboard before it owns its name would make
    # D-Bus start a second Onboard: the call is logged with "antes do nome".
    # A Get that succeeds takes $LENTO seconds (default 0). With $TEMPOS set,
    # each Hide and Show is also logged there with its time in milliseconds.
    falso gdbus "$pasta" <<'EOF'
#!/bin/sh
contar() { # FILE: true while the number in FILE is above 0, and takes 1 from it
    n=$(cat "${1:-/nonexistent}" 2>/dev/null || echo 0)
    [ "$n" -gt 0 ] || return 1
    echo $((n - 1)) >"$1"
}
for metodo; do :; done
case "$*" in
    *NameHasOwner*)
        if contar "${SEM_NOME:-}"; then echo '(false,)'; else echo '(true,)'; fi
        exit 0 ;;
esac
n=$(cat "${SEM_NOME:-/nonexistent}" 2>/dev/null || echo 0)
if [ "$n" -gt 0 ]; then
    echo "gdbus ${metodo##*.} antes do nome" >>"$REGISTRO"
fi
case "$*" in
    *Properties.Get*)
        if contar "${INICIANDO:-}"; then
            echo "Error: GDBus.Error:org.freedesktop.DBus.Error.UnknownMethod: No such interface" >&2
            exit 1
        fi
        sleep "${LENTO:-0}"
        printf '(<%s>,)\n' "$VISIVEL" ;;
    *)
        echo "gdbus ${metodo##*.}" >>"$REGISTRO"
        [ -z "${TEMPOS:-}" ] || echo "${metodo##*.} $(date +%s%3N)" >>"$TEMPOS" ;;
esac
EOF
done
falso tabula-acessibilidade "$com" <<'EOF'
#!/bin/sh
[ "$1" = estado ] || exit 2
printf 'LEITOR=nao\n%s\nCONTRASTE=nao\nTEXTO_GRANDE=nao\nDISLEXIA=nao\n' "$ESTADO"
EOF

HOME=$raiz/casa
XDG_RUNTIME_DIR=$raiz/run
export HOME XDG_RUNTIME_DIR
desenhos="$HOME/Meus Trabalhos/Desenhos"
escondido=$XDG_RUNTIME_DIR/tabula-infantil/teclado-escondido
shbin=$(command -v sh)
# rodar PATH-DIR TECLADO-LINE ONBOARD VISIVEL: runs the wrapper once with the
# argument --startblank, checks that Tux Paint kept the wrapper's pid (the kid
# launcher raises and stops the game by it), then waits for the Onboard
# watcher (it checks every 2 s).
rodar() {
    : >"$registro"
    rm -f "$registro.pid"
    ESTADO=$2 ONBOARD=$3 VISIVEL=$4 PATH=$1 "$shbin" "$script" --startblank &
    pid=$!
    wait "$pid" || falha "saída $? com '$2'"
    [ "$(cat "$registro.pid" 2>/dev/null)" = "$pid" ] || falha "'$2': o Tux Paint não ficou com o pid do script"
    sleep 3
    [ -z "$(ls -A "$escondido" 2>/dev/null)" ] || falha "'$2': ficou um arquivo em teclado-escondido"
}
igual() {
    [ "$(cat "$registro")" = "$1" ] || falha "$2: obtido
$(cat "$registro")
esperado
$1"
}

SEM_TECLADO="tuxpaint
  --fullscreen=native
  --savedir
  $HOME/.tuxpaint
  --startblank"
COM_TECLADO="tuxpaint
  --fullscreen=native
  --savedir
  $HOME/.tuxpaint
  --onscreen-keyboard
  --startblank"

# 1. Keyboard off: full screen, saving in Desenhos, Onboard untouched. Tux
# Paint saves into SAVEDIR/saved, which must lead to Desenhos.
rodar "$com" TECLADO=nao sim true
igual "$SEM_TECLADO" "1: teclado desligado"
[ -d "$desenhos" ] || falha "1: a pasta Desenhos não foi criada"
[ "$(readlink "$HOME/.tuxpaint/saved")" = "$desenhos" ] || falha "1: saved não leva a Desenhos"
# A link to somewhere else (an old home folder) is made again; a real folder
# is kept.
ln -sfn "$raiz/velho" "$HOME/.tuxpaint/saved"
rodar "$com" TECLADO=nao sim true
[ "$(readlink "$HOME/.tuxpaint/saved")" = "$desenhos" ] || falha "1: o link antigo ficou"
rm "$HOME/.tuxpaint/saved"
mkdir "$HOME/.tuxpaint/saved"
: >"$HOME/.tuxpaint/saved/desenho.png"
rodar "$com" TECLADO=nao sim true
if [ -L "$HOME/.tuxpaint/saved" ] || ! [ -e "$HOME/.tuxpaint/saved/desenho.png" ]; then
    falha "1: a pasta saved de verdade foi mexida"
fi
rm -r "$HOME/.tuxpaint/saved"

# 2. Keyboard on and Onboard showing: Tux Paint's own keyboard, Onboard hidden
# before Tux Paint and shown after.
rodar "$com" TECLADO=sim sim true
igual "gdbus Hide
$COM_TECLADO
gdbus Show" "2: teclado ligado"

# 3. Onboard stopped while Tux Paint ran: not shown, nor started by D-Bus.
rm -f "$raiz/parado"
PARAR=$raiz/parado
export PARAR
rodar "$com" TECLADO=sim sim true
igual "gdbus Hide
$COM_TECLADO" "3: Onboard parado durante o jogo"
unset PARAR

# 4. Keyboard on but Onboard hidden or not running: left alone.
rodar "$com" TECLADO=sim sim false
igual "$COM_TECLADO" "4: já escondido"
rodar "$com" TECLADO=sim nao true
igual "$COM_TECLADO" "4: Onboard parado"

# 4b. Two games at once (the child went back to the launcher with Alt+Tab):
# the first hides Onboard, the second finds it hidden by a game that still
# runs. Onboard comes back once, when the last of them exits, whichever it is.
# jogo NAME VISIVEL DURAR: starts the wrapper in the background.
jogo() {
    ESTADO=TECLADO=sim ONBOARD=sim VISIVEL=$2 DURAR=$3 PATH=$com "$shbin" "$script" "--$1" &
}
dois() { # FIRST-DURAR SECOND-DURAR LABEL
    : >"$registro"
    jogo primeiro true "$1"
    sleep 1
    jogo segundo false "$2"
    # Show must not come while either game runs: at 5 s the one that exits
    # first is gone (its watcher checks every second), the other still runs.
    sleep 4
    grep -q 'gdbus Show' "$registro" && falha "$3: o Onboard voltou com um jogo aberto"
    wait
    sleep 2
    if [ "$(grep -c -e Hide -e Show "$registro")" != 2 ] || [ "$(sed -n 1p "$registro")" != "gdbus Hide" ] ||
        [ "$(tail -n 1 "$registro")" != "gdbus Show" ]; then
        falha "$3: obtido
$(cat "$registro")"
    fi
    [ -z "$(ls -A "$escondido" 2>/dev/null)" ] || falha "$3: ficou um arquivo em teclado-escondido"
}
dois 9 1 "4b: o segundo sai primeiro"
dois 3 9 "4b: o primeiro sai primeiro"
# A file left by a game that is gone does not keep Onboard hidden.
mkdir -p "$escondido"
sleep 0 &
morto=$!
wait "$morto"
: >"$escondido/$morto"
: >"$registro"
ESTADO=TECLADO=sim ONBOARD=sim VISIVEL=false PATH=$com "$shbin" "$script" --startblank
sleep 2
igual "$COM_TECLADO" "4c: arquivo de um jogo que já saiu"
rm -f "$escondido/$morto"

# 4d. The keyboard was turned on a moment before the game: Onboard runs and
# shows itself, but has no D-Bus name for 3 questions, then has the name but
# no keyboard object for 2 more. Nothing is sent to Onboard before it owns its
# name; it is hidden once it answers, while the game runs, and shown again
# when the game exits.
SEM_NOME=$raiz/sem-nome
INICIANDO=$raiz/iniciando
export SEM_NOME INICIANDO
echo 3 >"$SEM_NOME"
echo 2 >"$INICIANDO"
: >"$registro"
ESTADO=TECLADO=sim ONBOARD=sim VISIVEL=true DURAR=3 PATH=$com "$shbin" "$script" --startblank &
wait $!
sleep 2
igual "$COM_TECLADO
gdbus Hide
gdbus Show" "4d: Onboard ainda iniciando"
if [ "$(cat "$SEM_NOME")" != 0 ] || [ "$(cat "$INICIANDO")" != 0 ]; then
    falha "4d: o Onboard não foi esperado até responder"
fi
# An Onboard that never takes its name, or never answers, is left alone and
# the game still starts.
echo 1000 >"$SEM_NOME"
rodar "$com" TECLADO=sim sim true
igual "$COM_TECLADO" "4d: Onboard sem o nome no D-Bus"
echo 0 >"$SEM_NOME"
echo 1000 >"$INICIANDO"
rodar "$com" TECLADO=sim sim true
igual "$COM_TECLADO" "4d: Onboard que não responde"

# 4e. The game exits while Onboard, still starting, answers: the game lasts
# 0.5 s and Onboard's answer comes at about 0.8 s. A Show less than a second
# after Hide would leave Onboard 1.4.1's docked keyboard below the screen, so
# if the keyboard is hidden at all, it comes back no sooner than that.
TEMPOS=$raiz/tempos
export TEMPOS
: >"$TEMPOS"
echo 0 >"$SEM_NOME"
echo 1 >"$INICIANDO"
: >"$registro"
ESTADO=TECLADO=sim ONBOARD=sim VISIVEL=true DURAR=0.5 LENTO=0.6 PATH=$com "$shbin" "$script" --startblank &
wait $!
sleep 3
esconder=$(grep '^Hide ' "$TEMPOS" | cut -d' ' -f2)
mostrar=$(grep '^Show ' "$TEMPOS" | cut -d' ' -f2)
if [ -n "$esconder" ]; then
    if [ -z "$mostrar" ]; then
        falha "4e: o teclado escondido não voltou"
    elif [ $((mostrar - esconder)) -lt 900 ]; then
        falha "4e: Show $((mostrar - esconder)) ms depois de Hide"
    fi
fi
[ -z "$(ls -A "$escondido" 2>/dev/null)" ] || falha "4e: ficou um arquivo em teclado-escondido"
rm -f "$SEM_NOME" "$INICIANDO" "$TEMPOS"
unset SEM_NOME INICIANDO TEMPOS

# 5. No tabula-acessibilidade: no keyboard, nothing else.
rodar "$sem" TECLADO=sim sim true
igual "$SEM_TECLADO" "5: sem acessibilidade"

# teclado-durante with no program is a usage error.
PATH=$com "$shbin" "$raiz/teclado-durante"
[ $? -eq 2 ] || falha "teclado-durante sem programa devia sair com 2"

if [ "$falhou" -eq 0 ]; then echo "PASS: tuxpaint"; fi
exit "$falhou"
