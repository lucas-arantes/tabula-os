#!/bin/sh
# Tests the on-screen keyboard module (teclado) with stub programs on a PATH
# that holds nothing else, so a real Onboard is never started: no session,
# display or Onboard needed. Runs at package build and in lint.
# The stubs' code is written in single quotes on purpose:
# shellcheck disable=SC2016
set -u

pacote=$(cd "$(dirname "$0")/.." && pwd)
modulo=$pacote/files/usr/libexec/tabula-acessibilidade/teclado
raiz=$(mktemp -d)
trap 'rm -rf "$raiz"' EXIT
export LC_ALL=C.UTF-8
REGISTRO=$raiz/chamadas
RODANDO=$raiz/rodando
export REGISTRO RODANDO
# The module keeps the last notification id under XDG_RUNTIME_DIR: never the real one.
XDG_RUNTIME_DIR=$raiz/run
AVISO=$XDG_RUNTIME_DIR/tabula-acessibilidade/aviso
export XDG_RUNTIME_DIR
uid=$(id -u)

falhou=0
falha() { echo "FALHOU: $*"; falhou=1; }

# Stubs log "name args" and use shell builtins only. pgrep answers from the
# file $RODANDO (sim/nao); setsid starts the stub Onboard by writing sim there,
# pkill writes nao. gdbus says Onboard owns its D-Bus name unless DONO=nao (it
# is still starting). FALHA=<name> makes that stub exit with 1.
com=$raiz/com-onboard
sem=$raiz/sem-onboard
mkdir -p "$com" "$sem"
stub() {
    {
        echo '#!/bin/sh'
        echo 'nome=${0##*/}'
        echo 'echo "$nome $*" >>"$REGISTRO"'
        printf '%s\n' "$2"
        echo 'if [ "${FALHA:-}" = "$nome" ]; then exit 1; fi'
    } >"$com/$1"
    chmod 755 "$com/$1"
    [ "$1" = onboard ] || ln -s "$com/$1" "$sem/$1"
}
stub pgrep 'read -r r <"$RODANDO" 2>/dev/null; [ "${r:-}" = sim ] || exit 1'
stub setsid 'if [ "$*" = "-f onboard" ]; then echo sim >"$RODANDO"; fi'
stub pkill 'echo nao >"$RODANDO"'
stub gdbus 'case "$*" in *NameHasOwner*) if [ "${DONO:-sim}" = sim ]; then echo "(true,)"; else echo "(false,)"; fi ;; esac'
# notify-send prints the id in $ID_AVISO (none when unset), like a server that
# returns no id.
stub notify-send 'if [ -n "${ID_AVISO:-}" ]; then echo "$ID_AVISO"; fi'
stub onboard ':'
for p in "$com" "$sem"; do
    for b in id mkdir; do ln -s "$(command -v "$b")" "$p/$b"; done
done

saida=$raiz/saida
erro=$raiz/erro
codigo=0
envbin=$(command -v env)
shbin=$(command -v sh)
# rodar PATH-DIR ARGS...: runs the module with only that folder on PATH. For
# this run only: XDG_CURRENT_DESKTOP is $desktop (XFCE when empty),
# TABULA_ACESSIBILIDADE is $conj (unset when conj is unset), and FALHA is $quebrado.
desktop=
quebrado=
unset conj
rodar() {
    dir=$1
    shift
    codigo=0
    "$envbin" -u TABULA_ACESSIBILIDADE PATH="$dir" XDG_CURRENT_DESKTOP="${desktop:-XFCE}" FALHA="$quebrado" \
        ${conj+"TABULA_ACESSIBILIDADE=$conj"} "$shbin" "$modulo" "$@" >"$saida" 2>"$erro" || codigo=$?
    desktop=
    quebrado=
    unset conj
}
esperar() { [ "$codigo" -eq "$1" ] || falha "$2: código $codigo, esperado $1 ($(cat "$erro"))"; }
igual() { [ "$(cat "$saida")" = "$1" ] || falha "$2: saída '$(cat "$saida")', esperada '$1'"; }
chamadas() { cat "$REGISTRO" 2>/dev/null; }
chamou() { chamadas | grep -qxF "$1" || falha "$2: não chamou '$1' ($(chamadas | tr '\n' ';'))"; }
nao_chamou() { if chamadas | grep -q "^$1"; then falha "$2: chamou $1 ($(chamadas | tr '\n' ';'))"; fi; }
limpar() { rm -f "$REGISTRO"; echo "$1" >"$RODANDO"; }

# --- estado ------------------------------------------------------------------------
limpar nao
rodar "$com" estado
esperar 0 "estado parado"
igual desligado "estado parado"
chamou "pgrep -u $uid -x onboard" "estado procura só o Onboard desta conta"
limpar sim
rodar "$com" estado
igual ligado "estado rodando"

# --- ligar -------------------------------------------------------------------------
limpar nao
rodar "$sem" ligar
esperar 4 "ligar sem Onboard"
[ "$(cat "$erro")" = "O teclado virtual não está instalado neste computador." ] ||
    falha "ligar sem Onboard: mensagem '$(cat "$erro")'"
nao_chamou setsid "ligar sem Onboard"
nao_chamou notify-send "ligar sem Onboard"

limpar nao
rodar "$com" ligar
esperar 0 "ligar"
chamou "setsid -f onboard" "ligar inicia o Onboard"
nao_chamou gdbus "ligar com o Onboard parado"
chamou "notify-send -p -i onboard Teclado virtual ligado Vale até você sair da conta. Para desligar, aperte Ctrl+Super+O." \
    "ligar avisa"

limpar sim
rodar "$com" ligar
esperar 0 "ligar com o Onboard rodando"
nao_chamou setsid "ligar com o Onboard rodando"
chamou "gdbus call --session --dest org.onboard.Onboard --object-path /org/onboard/Onboard/Keyboard --method org.onboard.Onboard.Keyboard.Show" \
    "ligar mostra o Onboard escondido"
quebrado=gdbus
rodar "$com" ligar
esperar 0 "ligar quando o Onboard não responde"
# Onboard still starting (running, no D-Bus name yet): it shows itself, and a
# call to its name would make D-Bus start a second Onboard. Only the bus is asked.
limpar sim
export DONO=nao
rodar "$com" ligar
unset DONO
esperar 0 "ligar com o Onboard iniciando"
nao_chamou setsid "ligar com o Onboard iniciando"
chamou "gdbus call --session --dest org.freedesktop.DBus --object-path /org/freedesktop/DBus --method org.freedesktop.DBus.NameHasOwner org.onboard.Onboard" \
    "ligar pergunta ao barramento se o Onboard já tem o nome"
if chamadas | grep -q "org\.onboard\.Onboard --object-path"; then
    falha "ligar com o Onboard iniciando chamou o Onboard ($(chamadas | tr '\n' ';'))"
fi

# Notifications only in Xfce sessions (Infantil has no notification area).
limpar nao
desktop=Tabula
rodar "$com" ligar
esperar 0 "ligar fora do Xfce"
chamou "setsid -f onboard" "ligar fora do Xfce inicia"
nao_chamou notify-send "ligar fora do Xfce"
limpar nao
desktop=X-XFCE-SEM
rodar "$com" ligar
nao_chamou notify-send "XDG_CURRENT_DESKTOP só parecido com XFCE"
limpar nao
desktop=ubuntu:XFCE
rodar "$com" ligar
chamou "notify-send -p -i onboard Teclado virtual ligado Vale até você sair da conta. Para desligar, aperte Ctrl+Super+O." \
    "XFCE numa lista de ambientes"

# The notice replaces the last accessibility notice (shared id file).
limpar nao
rm -rf "$XDG_RUNTIME_DIR"
export ID_AVISO=41
rodar "$com" ligar
[ "$(cat "$AVISO" 2>/dev/null)" = 41 ] || falha "ligar guarda o id do aviso"
[ "$(stat -c %a "${AVISO%/*}")" = 700 ] || falha "pasta do id do aviso não é 700"
limpar sim
ID_AVISO=42
rodar "$com" desligar
unset ID_AVISO
chamou "notify-send -p -i onboard -r 41 Teclado virtual desligado" "desligar substitui o aviso anterior"
[ "$(cat "$AVISO")" = 42 ] || falha "desligar guarda o id novo"
limpar nao
echo 'x7' >"$AVISO"
rodar "$com" ligar
chamou "notify-send -p -i onboard Teclado virtual ligado Vale até você sair da conta. Para desligar, aperte Ctrl+Super+O." \
    "id estragado é ignorado"
[ "$(cat "$AVISO")" = x7 ] || falha "servidor sem id: o arquivo não muda"
rm -rf "$XDG_RUNTIME_DIR"

# --- desligar ----------------------------------------------------------------------
limpar sim
rodar "$com" desligar
esperar 0 "desligar"
chamou "pkill -u $uid -x onboard" "desligar para o Onboard desta conta"
chamou "notify-send -p -i onboard Teclado virtual desligado" "desligar avisa"
[ "$(cat "$RODANDO")" = nao ] || falha "desligar: o Onboard continua rodando"
limpar nao
quebrado=pkill
rodar "$com" desligar
esperar 0 "desligar sem Onboard rodando"
limpar sim
desktop=Tabula
rodar "$com" desligar
nao_chamou notify-send "desligar fora do Xfce"

# --- iniciar -----------------------------------------------------------------------
limpar nao
conj="leitor teclado contraste"
rodar "$com" iniciar
esperar 0 "iniciar com teclado"
[ "$(chamadas | grep -c '^setsid -f onboard$')" -eq 1 ] || falha "iniciar: Onboard iniciado $(chamadas | grep -c '^setsid') vezes"
nao_chamou notify-send "iniciar não avisa"
limpar sim
conj=teclado
rodar "$com" iniciar
esperar 0 "iniciar com o Onboard já rodando"
nao_chamou setsid "iniciar com o Onboard já rodando"
for conjunto in "" "leitor contraste" "teclados" "x-teclado"; do
    limpar nao
    conj=$conjunto
    rodar "$com" iniciar
    esperar 0 "iniciar com '$conjunto'"
    nao_chamou setsid "iniciar com '$conjunto'"
done
limpar nao
rodar "$com" iniciar
nao_chamou setsid "iniciar sem TABULA_ACESSIBILIDADE"
limpar nao
conj=teclado
rodar "$sem" iniciar
esperar 0 "iniciar sem Onboard"
[ -z "$(chamadas)" ] || falha "iniciar sem Onboard chamou $(chamadas | tr '\n' ';')"
limpar nao
quebrado=setsid
conj=teclado
rodar "$com" iniciar
esperar 0 "iniciar nunca falha a entrada"

# --- encerrar and usage --------------------------------------------------------------
limpar sim
rodar "$com" encerrar
esperar 0 "encerrar"
chamou "pkill -u $uid -x onboard" "encerrar"
nao_chamou notify-send "encerrar não avisa"
limpar nao
quebrado=pkill
rodar "$com" encerrar
esperar 0 "encerrar sem Onboard rodando"
rodar "$com"
esperar 2 "sem ação"
for acao in alternar ligarr; do
    rodar "$com" "$acao"
    esperar 2 "ação '$acao'"
done

if [ "$falhou" -eq 0 ]; then echo "PASS: módulo teclado"; fi
exit "$falhou"
