#!/bin/sh
# Tests 42tabula-acessibilidade-visual, the Xsession.d part that puts the
# folders of the visual features in front of XDG_CONFIG_DIRS. It is sourced
# under sh -e, as /etc/X11/Xsession does, with a stub xrdb. Runs at package
# build and in lint.
set -u

pacote=$(cd "$(dirname "$0")/.." && pwd)
script=$pacote/files/etc/X11/Xsession.d/42tabula-acessibilidade-visual
raiz=$(mktemp -d)
trap 'rm -rf "$raiz"' EXIT
export LC_ALL=C.UTF-8

falhou=0
falha() { echo "FALHOU: $*"; falhou=1; }

com_xrdb=$raiz/com-xrdb
sem_xrdb=$raiz/sem-xrdb
mkdir -p "$com_xrdb" "$sem_xrdb"
# Stub xrdb: logs its arguments and its input; exits with $XRDB_SAIDA.
cat >"$com_xrdb/xrdb" <<'EOF'
#!/bin/sh
{ echo "xrdb $*"; cat; } >>"$XRDB_LOG"
exit "${XRDB_SAIDA:-0}"
EOF
chmod 755 "$com_xrdb/xrdb"
XRDB_LOG=$raiz/xrdb.log
saida=$raiz/saida

# rodar CAMINHO [VAR=VALOR...]: sources 42 (twice when DUAS=1 is given) in a
# clean sh -e and prints what a session started from it would see.
rodar() {
    caminho=$1
    shift
    rm -f "$XRDB_LOG"
    codigo=0
    # shellcheck disable=SC2016 # the inner shell expands these
    env -i PATH="$caminho:/usr/bin:/bin" XRDB_LOG="$XRDB_LOG" "$@" sh -e -c '
        . "$0"
        if [ -n "${DUAS:-}" ]; then . "$0"; fi
        echo "PASTAS=${TABULA_ACESSIBILIDADE_PASTAS-<sem>}"
        echo "XDG=${XDG_CONFIG_DIRS-<sem>}"
        echo "CURSOR=${XCURSOR_SIZE-<sem>}"
        sh -c "echo \"exportado PASTAS=\${TABULA_ACESSIBILIDADE_PASTAS-<sem>} XDG=\${XDG_CONFIG_DIRS-<sem>} CURSOR=\${XCURSOR_SIZE-<sem>}\""
        if set | grep -q '^tabula_a11y_'; then echo VAZOU; fi
    ' "$script" >"$saida" 2>&1 || codigo=$?
}
linha() { grep "^$1=" "$saida" | head -n 1 | cut -d= -f2-; }
esperar() { # VAR VALOR CASO
    [ "$(linha "$1")" = "$2" ] || falha "$3: $1='$(linha "$1")', esperado '$2'"
}
geral() { # CASO: exit 0, exported, nothing left behind
    [ "$codigo" -eq 0 ] || falha "$1: código $codigo ($(cat "$saida"))"
    grep -q VAZOU "$saida" && falha "$1: sobrou variável tabula_a11y_"
    [ "$(grep '^exportado' "$saida")" = "exportado PASTAS=$(linha PASTAS) XDG=$(linha XDG) CURSOR=$(linha CURSOR)" ] ||
        falha "$1: não exportado: $(grep '^exportado' "$saida")"
}
sem_xrdb_chamado() { [ ! -e "$XRDB_LOG" ] || falha "$1: chamou xrdb: $(cat "$XRDB_LOG")"; }

T=/etc/xdg/xdg-tabula
C=/etc/xdg/xdg-tabula-contraste
G=/etc/xdg/xdg-tabula-texto-grande
D=/etc/xdg/xdg-tabula-dislexia

# --- 1: nothing on: XDG_CONFIG_DIRS untouched, no xrdb ---------------------------------
rodar "$com_xrdb"
geral "1: variável ausente"
esperar PASTAS "" "1: variável ausente"
esperar XDG "<sem>" "1: variável ausente"
esperar CURSOR "<sem>" "1: variável ausente"
sem_xrdb_chamado "1: variável ausente"
rodar "$com_xrdb" TABULA_ACESSIBILIDADE="leitor teclado" XDG_CONFIG_DIRS="$T:/etc/xdg"
geral "1: só leitor e teclado"
esperar PASTAS "" "1: só leitor e teclado"
esperar XDG "$T:/etc/xdg" "1: só leitor e teclado"
sem_xrdb_chamado "1: só leitor e teclado"

# --- 2: one feature goes in front of the existing folders -------------------------------
rodar "$com_xrdb" TABULA_ACESSIBILIDADE="leitor contraste" XDG_CONFIG_DIRS="$T:/etc/xdg"
geral "2: contraste"
esperar PASTAS "$C" "2: contraste"
esperar XDG "$C:$T:/etc/xdg" "2: contraste"
esperar CURSOR "<sem>" "2: contraste"
sem_xrdb_chamado "2: contraste"
rodar "$com_xrdb" TABULA_ACESSIBILIDADE="dislexia"
geral "2: sem XDG_CONFIG_DIRS"
esperar XDG "$D:/etc/xdg" "2: sem XDG_CONFIG_DIRS"

# --- 3: all three, in feature order whatever the variable's order ------------------------
rodar "$com_xrdb" TABULA_ACESSIBILIDADE="dislexia texto-grande leitor contraste" XDG_CONFIG_DIRS="$T:/etc/xdg"
geral "3: os três"
esperar PASTAS "$C:$G:$D" "3: os três"
esperar XDG "$C:$G:$D:$T:/etc/xdg" "3: os três"
esperar CURSOR 48 "3: os três"
[ "$(cat "$XRDB_LOG" 2>/dev/null)" = "xrdb -nocpp -merge
Xft.dpi: 120
Xcursor.size: 48" ] || falha "3: entrada do xrdb: $(cat "$XRDB_LOG" 2>/dev/null)"

# --- 4: sourced twice: no duplicate folders -------------------------------------------------
rodar "$com_xrdb" DUAS=1 TABULA_ACESSIBILIDADE="contraste texto-grande" XDG_CONFIG_DIRS="$T:/etc/xdg"
geral "4: duas vezes"
esperar XDG "$C:$G:$T:/etc/xdg" "4: duas vezes"

# --- 5: only whole words count ------------------------------------------------------------
rodar "$com_xrdb" TABULA_ACESSIBILIDADE="contrastes texto-grandex xdislexia texto" XDG_CONFIG_DIRS="$T"
geral "5: palavras parecidas"
esperar PASTAS "" "5: palavras parecidas"
esperar XDG "$T" "5: palavras parecidas"
esperar CURSOR "<sem>" "5: palavras parecidas"
sem_xrdb_chamado "5: palavras parecidas"

# --- 6: larger text without xrdb, or with xrdb failing: the login goes on --------------------
rodar "$sem_xrdb" TABULA_ACESSIBILIDADE="texto-grande"
geral "6: sem xrdb"
esperar CURSOR 48 "6: sem xrdb"
esperar XDG "$G:/etc/xdg" "6: sem xrdb"
rodar "$com_xrdb" XRDB_SAIDA=1 TABULA_ACESSIBILIDADE="texto-grande"
geral "6: xrdb falhou"
esperar CURSOR 48 "6: xrdb falhou"

# --- 6b: in Xfce, xfsettingsd sets the pointer and the resources: nothing here ------------------
rodar "$com_xrdb" XDG_CURRENT_DESKTOP=XFCE:X-Tabula-Compartilhada TABULA_ACESSIBILIDADE="texto-grande"
geral "6b: Xfce"
esperar CURSOR "<sem>" "6b: Xfce"
esperar XDG "$G:/etc/xdg" "6b: Xfce"
sem_xrdb_chamado "6b: Xfce"
rodar "$com_xrdb" XDG_CURRENT_DESKTOP=Tabula TABULA_ACESSIBILIDADE="texto-grande"
geral "6b: Infantil"
esperar CURSOR 48 "6b: Infantil"
rodar "$com_xrdb" XDG_CURRENT_DESKTOP=X-XFCE-SEM TABULA_ACESSIBILIDADE="texto-grande"
esperar CURSOR 48 "6b: XFCE só como parte do nome"

# --- 7: an empty variable is the same as none ------------------------------------------------
rodar "$com_xrdb" TABULA_ACESSIBILIDADE= XDG_CONFIG_DIRS="$T:/etc/xdg"
geral "7: variável vazia"
esperar PASTAS "" "7: variável vazia"
esperar XDG "$T:/etc/xdg" "7: variável vazia"

[ "$falhou" -eq 0 ] && echo "42tabula-acessibilidade-visual: ok"
exit "$falhou"
