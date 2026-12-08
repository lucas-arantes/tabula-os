#!/bin/bash
# Tests the on-screen keyboard with a real Onboard under Xvfb and xfwm4, as
# root in a debian:trixie container (CI, or tests/acessibilidade/onboard.sh
# --container), as a plain account with its own session bus:
#
# 1. Infantil session: Onboard opens docked at the bottom at every login, also
#    when the account's dconf database was just removed (the lab reset) while
#    the dconf-service of an earlier session still runs. That service drops
#    the session script's writes, so the dock must come from
#    /etc/xdg/xdg-tabula-infantil/onboard/onboard-defaults.conf.
# 2. teclado-durante: a game started a moment after Onboard (the keyboard was
#    just turned on) runs with the keyboard hidden and a single Onboard, and
#    the keyboard comes back when the game exits. Before Onboard owns its
#    D-Bus name, a call to it makes D-Bus start a second Onboard, which shows
#    the keyboard again over the game.
# 3. The keyboard module: "ligar" twice while Onboard starts leaves a single
#    Onboard, showing.
# The race in 2 depends on timing: some of the delays below fall in the window
# where Onboard runs but has no D-Bus name yet.
set -uo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
if [ "${1:-}" = --container ]; then
    engine=$(command -v podman || command -v docker)
    exec "$engine" run --rm -v "$ROOT:/src:z" -w /src docker.io/library/debian:trixie tests/acessibilidade/onboard.sh
fi
[ -f /.dockerenv ] || [ -f /run/.containerenv ] || [ "${TABULA_IN_CONTAINER:-}" = 1 ] ||
    { echo "rode num contêiner: tests/acessibilidade/onboard.sh --container" >&2; exit 1; }
[ "$(id -u)" -eq 0 ] || { echo "precisa de root" >&2; exit 1; }

export LC_ALL=C.UTF-8
echo "==> setup"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq --no-install-recommends onboard dconf-cli dconf-service dbus-daemon dbus-x11 xvfb \
    xfwm4 wmctrl procps libglib2.0-bin gsettings-desktop-schemas at-spi2-core gir1.2-atspi-2.0 >/dev/null ||
    { echo "apt-get falhou" >&2; exit 1; }

infantil=$ROOT/packages/tabula-infantil/files
cp -a "$infantil/etc/xdg/xdg-tabula-infantil" /etc/xdg/
mkdir -p /usr/share/tabula/infantil /usr/libexec/tabula-infantil /usr/libexec/tabula-acessibilidade
cp -a "$infantil/usr/share/tabula/infantil/onboard" /usr/share/tabula/infantil/
install -m 755 "$infantil/usr/libexec/tabula-infantil/teclado-durante" /usr/libexec/tabula-infantil/
install -m 755 "$ROOT/packages/tabula-acessibilidade/files/usr/libexec/tabula-acessibilidade/teclado" \
    /usr/libexec/tabula-acessibilidade/
# What the Infantil session script writes for Onboard, run as it is there.
sed -n 's/^ *\(gsettings set org\.onboard.*\)$/\1/p' "$infantil/usr/libexec/tabula-infantil/sessao" >/tmp/gravar-onboard
[ "$(wc -l </tmp/gravar-onboard)" -ge 5 ] || { echo "FALHOU: o script da sessão não grava o Onboard" >&2; exit 1; }
# teclado-durante asks tabula-acessibilidade whether the keyboard is on.
cat >/usr/local/bin/tabula-acessibilidade <<'STUB'
#!/bin/sh
[ "$1" = estado ] && echo TECLADO=sim
STUB
chmod 755 /usr/local/bin/tabula-acessibilidade
id -u crianca >/dev/null 2>&1 || useradd -m crianca

Xvfb :9 -screen 0 1280x800x24 >/dev/null 2>&1 &
xvfb=$!
sleep 2

cat >/tmp/usuario.sh <<'USUARIO'
#!/bin/bash
set -u
export HOME=/home/crianca DISPLAY=:9 NO_AT_BRIDGE=1 XDG_RUNTIME_DIR=/tmp/rt-crianca XDG_CURRENT_DESKTOP=Tabula
export XDG_CONFIG_DIRS=/etc/xdg/xdg-tabula-infantil:/etc/xdg/xdg-tabula:/etc/xdg
install -d -m 700 "$XDG_RUNTIME_DIR"
eval "$(dbus-launch --sh-syntax)"
xfwm4 --compositor=off >/dev/null 2>&1 &
sleep 2

falhou=0
falha() { echo "FALHOU: $*"; falhou=1; }
# An Onboard stopped here leaves a zombie until PID 1 reaps it, and a
# container's PID 1 may never do that (CI runs "tail -f /dev/null"): count
# only the ones that still run.
vivos() {
    local p
    for p in $(pgrep -x onboard); do
        case "$(ps -o stat= -p "$p" 2>/dev/null)" in Z* | "") ;; *) echo "$p" ;; esac
    done
}
quantos() { vivos | wc -l; }
visivel() {
    gdbus call --session --dest org.onboard.Onboard --object-path /org/onboard/Onboard/Keyboard \
        --method org.freedesktop.DBus.Properties.Get org.onboard.Onboard.Keyboard Visible 2>/dev/null |
        grep -o -e true -e false
}
com_nome() {
    gdbus call --session --dest org.freedesktop.DBus --object-path /org/freedesktop/DBus \
        --method org.freedesktop.DBus.NameHasOwner org.onboard.Onboard 2>/dev/null | grep -q true
}
# Waits until Onboard answers (at most 10 s).
esperar() {
    for _ in $(seq 50); do
        [ -n "$(visivel)" ] && return 0
        sleep 0.2
    done
    return 1
}
# Stops every Onboard and waits until its D-Bus name is free.
parar() {
    pkill -x onboard
    for _ in $(seq 50); do
        [ -z "$(vivos)" ] && ! com_nome && return 0
        sleep 0.2
    done
    pkill -9 -x onboard
    sleep 1
}

echo "==> 1. teclado encaixado embaixo a cada entrada (sessão Infantil)"
for entrada in 1 2 3; do
    # The lab reset removes the dconf database; dconf-service keeps running.
    rm -rf "$HOME/.config/dconf"
    sh /tmp/gravar-onboard
    setsid -f onboard >/dev/null 2>&1 </dev/null
    g=
    for _ in $(seq 20); do
        sleep 0.5
        g=$(wmctrl -lGx 2>/dev/null | awk '$7 == "onboard.Onboard" { print $3, $4, $5, $6 }')
        # shellcheck disable=SC2086
        [ -n "$g" ] && set -- $g && [ "$1" = 0 ] && [ "$3" = 1280 ] && [ $(($2 + $4)) -eq 800 ] && break
    done
    # shellcheck disable=SC2086
    set -- ${g:-x x x x}
    if [ "$1" != 0 ] || [ "$3" != 1280 ] || [ "$(($2 + $4))" != 800 ] 2>/dev/null; then
        falha "entrada $entrada: o teclado não ficou encaixado embaixo (x y largura altura: ${g:-nenhuma janela})"
    fi
    parar
done

echo "==> 2. jogo aberto logo depois de ligar o teclado"
for atraso in 0 0.03 0.05 0.06 0.08 0.15 0.4; do
    rm -rf "$XDG_RUNTIME_DIR/tabula-infantil"
    setsid -f onboard >/dev/null 2>&1 </dev/null
    sleep "$atraso"
    /usr/libexec/tabula-infantil/teclado-durante sleep 8 &
    jogo=$!
    sleep 6
    durante=$(visivel)
    n=$(quantos)
    [ "$durante" = false ] || falha "atraso $atraso: o teclado ficou visível durante o jogo (Visible: ${durante:-sem resposta})"
    [ "$n" = 1 ] || falha "atraso $atraso: $n processos do Onboard durante o jogo"
    wait "$jogo"
    sleep 3
    depois=$(visivel)
    [ "$depois" = true ] || falha "atraso $atraso: o teclado não voltou depois do jogo (Visible: ${depois:-sem resposta})"
    [ -z "$(ls -A "$XDG_RUNTIME_DIR/tabula-infantil/teclado-escondido" 2>/dev/null)" ] ||
        falha "atraso $atraso: ficou um arquivo em teclado-escondido"
    parar
done

echo "==> 3. ligar duas vezes enquanto o Onboard inicia"
for atraso in 0 0.05 0.1; do
    /usr/libexec/tabula-acessibilidade/teclado ligar
    sleep "$atraso"
    /usr/libexec/tabula-acessibilidade/teclado ligar
    esperar || falha "ligar ($atraso): o Onboard não respondeu"
    sleep 2
    n=$(quantos)
    [ "$n" = 1 ] || falha "ligar duas vezes ($atraso): $n processos do Onboard"
    [ "$(visivel)" = true ] || falha "ligar duas vezes ($atraso): o teclado não está visível"
    parar
done

pkill -x xfwm4
pkill -x dconf-service
kill "$DBUS_SESSION_BUS_PID"
exit "$falhou"
USUARIO
chmod 755 /tmp/usuario.sh
runuser -u crianca -- /tmp/usuario.sh
falhou=$?
kill "$xvfb"
if [ "$falhou" -eq 0 ]; then echo "PASS: onboard"; fi
exit "$falhou"
