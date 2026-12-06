#!/bin/sh
# Tests the screen reader module (usr/libexec/tabula-acessibilidade/leitor)
# with stub programs on PATH that log their arguments: no session, Orca or
# speech-dispatcher needed. Runs at package build and in lint.
# The stubs' bodies are single-quoted on purpose: they expand when a stub runs.
# shellcheck disable=SC2016
set -u

pacote=$(cd "$(dirname "$0")/.." && pwd)
modulo=$pacote/files/usr/libexec/tabula-acessibilidade/leitor
raiz=$(mktemp -d)
trap 'rm -rf "$raiz"' EXIT
export LC_ALL=C.UTF-8
SH=$(command -v sh)
REGISTRO=$raiz/chamadas
# Orca "runs" while this file exists (the pgrep stub checks it).
ORCA=$raiz/orca-rodando
# The module keeps the last notification's id here, never in the real one.
XDG_RUNTIME_DIR=$raiz/run-user
AVISO=$XDG_RUNTIME_DIR/tabula-acessibilidade/aviso
export REGISTRO ORCA XDG_RUNTIME_DIR

falhou=0
falha() { echo "FALHOU: $*"; falhou=1; }

# Only the stubs, id, rm and mkdir are on PATH, so a real orca, notify-send
# or pkill on this computer is never used.
bin=$raiz/bin
mkdir -p "$bin"
ln -s "$(command -v id)" "$bin/id"
ln -s "$(command -v rm)" "$bin/rm"
ln -s "$(command -v mkdir)" "$bin/mkdir"
stub() { # NAME BODY: a program that logs "NAME ARGS" and then runs BODY
    printf '#!/bin/sh\necho "%s $*" >>"$REGISTRO"\n%s\n' "$1" "$2" >"$bin/$1"
    chmod 755 "$bin/$1"
}
# Orca quits by itself when the setting goes false, unless TEIMOSO is set.
stub gsettings 'if [ "$4" = false ] && [ -z "${TEIMOSO:-}" ]; then rm -f "$ORCA"; fi'
stub pgrep '[ -e "$ORCA" ]'
stub orca 'exit 0'
stub setsid ': >"$ORCA"'
stub pkill 'rm -f "$ORCA"'
# With -p, notify-send prints a new id (71, 72, ...) like libnotify's; MUDO=1: no id.
stub notify-send 'n=70; read -r n <"$REGISTRO.id" 2>/dev/null; n=$((n + 1)); echo "$n" >"$REGISTRO.id"
case " $* " in *" -p "*) [ -n "${MUDO:-}" ] || echo "$n" ;; esac'
stub logger 'exit 0'
stub systemctl 'exit 0'
stub sleep 'exit 0'
stub tabula-acessibilidade 'printf "%s\n" "${ORIGEM:-}"'

saida=$raiz/saida
erro=$raiz/erro
codigo=0
uid=$(id -u)
# rodar ARGS...: runs the module with only the stubs on PATH. AMB holds extra
# environment for this run only, as VAR=VALUE items separated by ";".
AMB=
rodar() {
    codigo=0
    # shellcheck disable=SC2086
    (IFS=';' && set -f && exec env PATH="$bin" $AMB "$SH" "$modulo" "$@") >"$saida" 2>"$erro" || codigo=$?
    AMB=
}
limpar() { rm -rf "$REGISTRO" "$REGISTRO.id" "$ORCA" "$XDG_RUNTIME_DIR"; }
esperar() { [ "$codigo" -eq "$1" ] || falha "$2: código $codigo, esperado $1 ($(cat "$erro"))"; }
chamadas() { cat "$REGISTRO" 2>/dev/null; }
tem() { chamadas | grep -qxF "$1" || falha "$2: faltou '$1' em: $(chamadas | tr '\n' '|')"; }
nao_tem() { ! chamadas | grep -q "$1" || falha "$2: não devia ter '$1': $(chamadas | tr '\n' '|')"; }
vezes() { [ "$(chamadas | grep -c "$1")" -eq "$2" ] || falha "$3: '$1' $(chamadas | grep -c "$1") vezes, esperado $2"; }
LIGADO="gsettings set org.gnome.desktop.a11y.applications screen-reader-enabled true"
DESLIGADO="gsettings set org.gnome.desktop.a11y.applications screen-reader-enabled false"
unset TABULA_ACESSIBILIDADE XDG_CURRENT_DESKTOP

# --- iniciar ---------------------------------------------------------------------
limpar
AMB="TABULA_ACESSIBILIDADE=leitor contraste"
rodar iniciar
esperar 0 "iniciar com leitor"
tem "$LIGADO" "iniciar com leitor"
tem "setsid -f orca --replace" "iniciar com leitor"
vezes "^setsid" 1 "iniciar com leitor"
tem "tabula-acessibilidade origem leitor" "iniciar registra a origem"
chamadas | grep -q "^logger -t tabula-acessibilidade starting Orca for " || falha "iniciar: sem registro no logger"
[ -e "$ORCA" ] || falha "iniciar: o Orca não começou"

# Already running: the setting is synced, no second Orca.
rm -f "$REGISTRO"
AMB="TABULA_ACESSIBILIDADE=contraste leitor"
rodar iniciar
esperar 0 "iniciar com o Orca rodando"
tem "$LIGADO" "iniciar com o Orca rodando"
nao_tem "^setsid" "iniciar com o Orca rodando"
nao_tem "^logger" "iniciar com o Orca rodando"

for valor in "contraste texto-grande" "" "leitores" "xleitor"; do
    limpar
    AMB="TABULA_ACESSIBILIDADE=$valor"
    rodar iniciar
    esperar 0 "iniciar sem leitor ('$valor')"
    tem "$DESLIGADO" "iniciar sem leitor ('$valor')"
    nao_tem "^setsid" "iniciar sem leitor ('$valor')"
    nao_tem "true$" "iniciar sem leitor ('$valor')"
done
limpar
rodar iniciar
esperar 0 "iniciar sem TABULA_ACESSIBILIDADE"
tem "$DESLIGADO" "iniciar sem TABULA_ACESSIBILIDADE"
nao_tem "^setsid" "iniciar sem TABULA_ACESSIBILIDADE"

# Orca missing: nothing happens and the login goes on.
limpar
mv "$bin/orca" "$raiz/orca"
AMB="TABULA_ACESSIBILIDADE=leitor"
rodar iniciar
esperar 0 "iniciar sem o Orca"
[ -z "$(chamadas)" ] || falha "iniciar sem o Orca chamou: $(chamadas | tr '\n' '|')"

# --- ligar -----------------------------------------------------------------------
limpar
AMB="XDG_CURRENT_DESKTOP=XFCE"
rodar ligar leitor
esperar 4 "ligar sem o Orca"
grep -qx "O leitor de tela não está instalado neste computador." "$erro" || falha "ligar sem o Orca: mensagem '$(cat "$erro")'"
[ -z "$(chamadas)" ] || falha "ligar sem o Orca chamou: $(chamadas | tr '\n' '|')"
mv "$raiz/orca" "$bin/orca"

limpar
AMB="XDG_CURRENT_DESKTOP=XFCE"
rodar ligar leitor
esperar 0 "ligar"
tem "$LIGADO" "ligar"
tem "setsid -f orca --replace" "ligar"
tem "notify-send -p -i preferences-desktop-accessibility Leitor de tela ligado Vale até você sair da conta. Para desligar, aperte Super+Alt+S." "ligar avisa"
[ "$(cat "$AVISO" 2>&1)" = 71 ] || falha "ligar: id guardado '$(cat "$AVISO" 2>&1)'"
[ -s "$saida" ] && falha "ligar escreveu na saída: $(cat "$saida")"

rm -f "$REGISTRO"
AMB="XDG_CURRENT_DESKTOP=XFCE"
rodar ligar leitor
esperar 0 "ligar com o Orca rodando"
nao_tem "^setsid" "ligar com o Orca rodando"

# No notification outside Xfce (the kid session has no notification area).
for desktop in "" "GNOME" "XFCE-Infantil" "xfce"; do
    limpar
    AMB="XDG_CURRENT_DESKTOP=$desktop"
    rodar ligar leitor
    esperar 0 "ligar em '$desktop'"
    nao_tem "^notify-send" "ligar em '$desktop'"
done
limpar
AMB="XDG_CURRENT_DESKTOP=X-Tabula:XFCE"
rodar ligar leitor
tem "notify-send -p -i preferences-desktop-accessibility Leitor de tela ligado Vale até você sair da conta. Para desligar, aperte Super+Alt+S." "ligar em X-Tabula:XFCE"
# No notify-send at all: still fine.
limpar
mv "$bin/notify-send" "$raiz/notify-send"
AMB="XDG_CURRENT_DESKTOP=XFCE"
rodar ligar leitor
esperar 0 "ligar sem notify-send"
mv "$raiz/notify-send" "$bin/notify-send"

# --- desligar --------------------------------------------------------------------
# One notification body for each reason the reader comes back at the next login.
desligar_com() { # ORIGEM BODY
    limpar
    : >"$ORCA"
    AMB="XDG_CURRENT_DESKTOP=XFCE;ORIGEM=$1"
    rodar desligar leitor
    esperar 0 "desligar ($1)"
    tem "$DESLIGADO" "desligar ($1)"
    tem "systemctl --user --no-block stop speech-dispatcher.service" "desligar ($1) para a fala sem esperar"
    tem "notify-send -p -i preferences-desktop-accessibility Leitor de tela desligado $2" "desligar ($1)"
    [ -e "$ORCA" ] && falha "desligar ($1): o Orca continuou"
}
desligar_com "tela-de-entrada" "Ele liga de novo na próxima entrada, porque está ligado na tela de entrada. Para desligar de vez, aperte Super+Alt+S na tela de entrada."
desligar_com "conta tela-de-entrada inicio" "Ele liga de novo na próxima entrada, porque está ligado na tela de entrada. Para desligar de vez, aperte Super+Alt+S na tela de entrada."
desligar_com "conta" "Ele liga de novo na próxima entrada, porque está guardado para esta conta na Central da Escola."
desligar_com "conta inicio" "Ele liga de novo na próxima entrada, porque está guardado para esta conta na Central da Escola."
desligar_com "inicio" "Ele liga de novo se o computador for ligado pelo mesmo item do menu do pendrive."
desligar_com "" "Para ligar de novo, aperte Super+Alt+S."
# Orca quit by itself when the setting went false: no pkill.
nao_tem "^pkill" "desligar quando o Orca sai sozinho"

# Orca does not quit by itself: after the wait it gets SIGTERM.
limpar
: >"$ORCA"
AMB="XDG_CURRENT_DESKTOP=XFCE;TEIMOSO=1"
rodar desligar leitor
esperar 0 "desligar com o Orca teimoso"
tem "pkill -TERM -u $uid -x orca" "desligar com o Orca teimoso"
vezes "^sleep 0.5" 10 "desligar espera 5 segundos"
tem "systemctl --user --no-block stop speech-dispatcher.service" "desligar com o Orca teimoso"
# Speech stops after Orca is gone, so nothing Orca says last is left playing.
[ "$(chamadas | grep -e '^pgrep' -e '^pkill' -e '^systemctl' | tail -n 1 | cut -d' ' -f1)" = systemctl ] ||
    falha "desligar com o Orca teimoso: a fala parou antes do Orca"
[ -e "$ORCA" ] && falha "desligar com o Orca teimoso: o Orca continuou"

# Each notification takes the place of the last one (also the visual
# module's: they share the id file); a broken id or no id is ignored.
limpar
: >"$ORCA"
AMB="XDG_CURRENT_DESKTOP=XFCE"
rodar desligar leitor
AMB="XDG_CURRENT_DESKTOP=XFCE"
rodar ligar leitor
tem "notify-send -p -i preferences-desktop-accessibility -r 71 Leitor de tela ligado Vale até você sair da conta. Para desligar, aperte Super+Alt+S." "ligar logo depois de desligar substitui o aviso"
[ "$(cat "$AVISO")" = 72 ] || falha "ligar depois de desligar: id guardado '$(cat "$AVISO")'"
printf '12a\n' >"$AVISO"
AMB="XDG_CURRENT_DESKTOP=XFCE"
rodar ligar leitor
tem "notify-send -p -i preferences-desktop-accessibility Leitor de tela ligado Vale até você sair da conta. Para desligar, aperte Super+Alt+S." "id quebrado não vai no -r"
[ "$(cat "$AVISO")" = 73 ] || falha "id quebrado: id guardado '$(cat "$AVISO")'"
AMB="XDG_CURRENT_DESKTOP=XFCE;MUDO=1"
rodar ligar leitor
esperar 0 "ligar sem id do servidor"
[ "$(cat "$AVISO")" = 73 ] || falha "sem id do servidor: id guardado '$(cat "$AVISO")'"
[ "$(stat -c %a "${AVISO%/*}")" = 700 ] || falha "pasta do id com modo $(stat -c %a "${AVISO%/*}")"

# Outside Xfce: no notification, the rest the same.
limpar
: >"$ORCA"
AMB="ORIGEM=conta"
rodar desligar leitor
esperar 0 "desligar fora do Xfce"
tem "$DESLIGADO" "desligar fora do Xfce"
nao_tem "^notify-send" "desligar fora do Xfce"

# --- estado, encerrar, usage --------------------------------------------------------
limpar
rodar estado leitor
esperar 0 "estado desligado"
[ "$(cat "$saida")" = desligado ] || falha "estado: '$(cat "$saida")', esperado desligado"
: >"$ORCA"
rodar estado leitor
[ "$(cat "$saida")" = ligado ] || falha "estado: '$(cat "$saida")', esperado ligado"
tem "pgrep -u $uid -x orca" "estado procura o Orca desta conta"

limpar
: >"$ORCA"
AMB="TEIMOSO=1"
rodar encerrar
esperar 0 "encerrar"
tem "$DESLIGADO" "encerrar"
tem "pkill -u $uid -x orca" "encerrar"
limpar
rodar encerrar
esperar 0 "encerrar sem o Orca"

limpar
rodar
esperar 2 "sem ação"
rodar outra
esperar 2 "ação desconhecida"
[ -z "$(chamadas)" ] || falha "uso errado chamou: $(chamadas | tr '\n' '|')"

if [ "$falhou" -eq 0 ]; then
    echo "PASS: módulo do leitor de tela"
fi
exit "$falhou"
