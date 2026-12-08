#!/bin/bash
# Tests what keeps the shared accounts (children and students, no password)
# from undoing their own limits, as root in a debian:trixie container (CI, or
# tests/base/contas-compartilhadas.sh --container):
#
# 1. the screen lock: in a shared account, with the settings folders
#    40tabula-xdg gives it, xfconf refuses to turn the screensaver's lock or
#    the power manager's lock on wake back on, also over a value the account
#    saved earlier, and xfconfd says the settings are locked (what greys the
#    switches out in the screensaver settings); the adult (sudo group) with
#    the same folders still can, and they are not locked for it; and the
#    negative control: without the lock attributes, the shared account could
#    turn it on;
# 2. lingering: polkit refuses "loginctl enable-linger" to every shared
#    account, for itself or for another account, while the adult keeps
#    logind's usual answers; the rule lists exactly the accounts of the
#    profiles; and the negative control: without the rule, a shared account
#    could turn it on for itself.
set -uo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
if [ "${1:-}" = --container ]; then
    engine=$(command -v podman || command -v docker)
    exec "$engine" run --rm -v "$ROOT:/src:z" -w /src docker.io/library/debian:trixie tests/base/contas-compartilhadas.sh
fi
[ -f /.dockerenv ] || [ -f /run/.containerenv ] || [ "${TABULA_IN_CONTAINER:-}" = 1 ] ||
    { echo "rode num contêiner: tests/base/contas-compartilhadas.sh --container" >&2; exit 1; }
[ "$(id -u)" -eq 0 ] || { echo "precisa de root" >&2; exit 1; }

export LC_ALL=C.UTF-8
falhou=0
step() { echo "==> $*"; }
falha() {
    echo "FALHOU: $*"
    falhou=1
}

BASE=$ROOT/packages/tabula-base/files
REGRA=usr/share/polkit-1/rules.d/40-tabula-contas-compartilhadas.rules
COMPARTILHADA=/etc/xdg/xdg-tabula-compartilhada/xfce4/xfconf/xfce-perchannel-xml

step "setup"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
# systemd ships logind's polkit actions (org.freedesktop.login1.policy);
# libglib2.0-bin has gdbus.
apt-get install -y -qq --no-install-recommends passwd dbus xfconf libxfconf-0-3 polkitd systemd procps \
    libglib2.0-bin >/dev/null ||
    { echo "apt-get falhou" >&2; exit 1; }
install -d /usr/share/tabula/perfis /etc/X11/Xsession.d
cp "$ROOT"/packages/*/files/usr/share/tabula/perfis/*.conf /usr/share/tabula/perfis/
cp "$BASE/etc/X11/Xsession.d/40tabula-xdg" /etc/X11/Xsession.d/
cp -a "$BASE/etc/xdg/." /etc/xdg/
mapfile -t CONTAS < <(sed -n 's/^USUARIO=//p' /usr/share/tabula/perfis/*.conf | sort -u)
[ "${#CONTAS[@]}" -ge 3 ] || { echo "contas dos perfis: ${CONTAS[*]}" >&2; exit 1; }
for conta in "${CONTAS[@]}" professor; do useradd -m "$conta"; done
usermod -aG sudo professor

step "1. a tela das contas compartilhadas não volta a bloquear"
# PROPRIEDADES: channel and property, each one locked in the shared folder.
PROPRIEDADES="xfce4-screensaver /lock/enabled
xfce4-screensaver /lock/saver-activation/enabled
xfce4-screensaver /lock/sleep-activation
xfce4-power-manager /xfce4-power-manager/lock-screen-suspend-hibernate"
# tentar conta [pastas]: in a fresh session bus with the account's settings
# folders (those 40tabula-xdg sets, or the given XDG_CONFIG_DIRS), asks
# xfconfd whether each lock is locked, tries to turn it on and prints "canal
# propriedade (travada,) valor-lido". xfconf-query's exit status says nothing:
# it exits 0 even when xfconfd refuses, hence the value read back by a new
# process. Like Debian's Xsession, it passes the folders on to the services
# the bus starts (xfconfd).
tentar() {
    # shellcheck disable=SC2016 # expanded by the account's shell
    runuser -u "$1" -- env -i HOME="/home/$1" PATH=/usr/bin:/bin LANG=C.UTF-8 PROPRIEDADES="$PROPRIEDADES" \
        PASTAS="${2:-}" dbus-run-session -- sh -c '
            if [ -n "$PASTAS" ]; then export XDG_CONFIG_DIRS="$PASTAS"; else . /etc/X11/Xsession.d/40tabula-xdg; fi
            dbus-update-activation-environment XDG_CONFIG_DIRS
            echo "$PROPRIEDADES" | while read -r canal prop; do
                travada=$(gdbus call --session -d org.xfce.Xfconf -o /org/xfce/Xfconf \
                    -m org.xfce.Xfconf.IsPropertyLocked "$canal" "$prop" 2>&1)
                xfconf-query -c "$canal" -p "$prop" -s true 2>/dev/null
                echo "$canal $prop $travada $(xfconf-query -c "$canal" -p "$prop" 2>&1)"
            done' 2>/dev/null
}
desbloqueadas() { grep -c ' true$' <<<"$1"; }
travadas() { grep -c ' (true,) ' <<<"$1"; }
livres() { grep -c ' (false,) ' <<<"$1"; }
# A value the account saved before the lock: xfconf must ignore it.
for conta in "${CONTAS[@]}"; do
    pasta=/home/$conta/.config/xfce4/xfconf/xfce-perchannel-xml
    install -d -o "$conta" "$pasta"
    cat > "$pasta/xfce4-screensaver.xml" <<'XML'
<?xml version="1.0" encoding="UTF-8"?>
<channel name="xfce4-screensaver" version="1.0">
  <property name="lock" type="empty">
    <property name="enabled" type="bool" value="true"/>
  </property>
</channel>
XML
    chown "$conta" "$pasta/xfce4-screensaver.xml"
done
for conta in "${CONTAS[@]}"; do
    saida=$(tentar "$conta")
    echo "--- $conta"
    echo "$saida"
    [ "$(wc -l <<<"$saida")" -eq 4 ] || falha "$conta: xfconf não respondeu para todas as propriedades"
    [ "$(grep -c ' false$' <<<"$saida")" -eq 4 ] || falha "$conta conseguiu ligar o bloqueio da tela"
    [ "$(travadas "$saida")" -eq 4 ] || falha "$conta: o xfconfd não diz que o bloqueio está travado"
done
# The adult never reads the shared folder, but even with it the settings
# stay open to the sudo group.
saida=$(tentar professor /etc/xdg/xdg-tabula-compartilhada:/etc/xdg)
[ "$(desbloqueadas "$saida")" -eq 4 ] || falha "o adulto (grupo sudo) não conseguiu mudar o bloqueio: $saida"
[ "$(livres "$saida")" -eq 4 ] || falha "o bloqueio está travado para o adulto (grupo sudo): $saida"
# Negative control: the same files without the lock attributes.
mkdir /tmp/originais
cp "$COMPARTILHADA"/*.xml /tmp/originais/
sed -i 's/ unlocked="@sudo"//' "$COMPARTILHADA"/*.xml
saida=$(tentar alunos-medio)
[ "$(desbloqueadas "$saida")" -eq 4 ] ||
    falha "controle: sem os atributos de trava, alunos-medio ainda não ligou o bloqueio: $saida"
[ "$(livres "$saida")" -eq 4 ] ||
    falha "controle: sem os atributos de trava, o xfconfd ainda diz que o bloqueio está travado: $saida"
cp /tmp/originais/*.xml "$COMPARTILHADA"/

step "2. as contas compartilhadas não deixam programas rodando depois de sair"
cp "$BASE/$REGRA" "/$REGRA"
lista=$(sed -n 's/^ *var contas = \[\(.*\)\];$/\1/p' "/$REGRA" | tr -d '" ' | tr ',' '\n' | sort)
[ "$lista" = "$(printf '%s\n' "${CONTAS[@]}" | sort)" ] ||
    falha "a regra do polkit lista $(tr '\n' ' ' <<<"$lista"), e os perfis têm ${CONTAS[*]}"
mkdir -p /run/dbus
dbus-daemon --system --fork || { echo "dbus-daemon falhou" >&2; exit 1; }
iniciar_polkit() {
    /usr/lib/polkit-1/polkitd --no-debug >/tmp/polkitd.log 2>&1 &
    polkitd=$!
    for _ in $(seq 50); do
        busctl --system status org.freedesktop.PolicyKit1 >/dev/null 2>&1 && return 0
        sleep 0.2
    done
    echo "polkitd não iniciou:" >&2
    cat /tmp/polkitd.log >&2
    exit 1
}
parar_polkit() { kill "$polkitd"; wait "$polkitd" 2>/dev/null; }
# verificar conta ação: pkcheck's exit status for a process of that account
# (0 allowed, 1 refused, 2 needs a password).
verificar() {
    runuser -u "$1" -- sleep 60 &
    local processo=$!
    sleep 0.3
    pkcheck --action-id "$2" --process "$(pgrep -u "$1" -n -x sleep)" >/dev/null 2>&1
    local codigo=$?
    pkill -u "$1" -x sleep 2>/dev/null
    wait "$processo" 2>/dev/null
    return $codigo
}
ACOES="org.freedesktop.login1.set-self-linger org.freedesktop.login1.set-user-linger"
iniciar_polkit
for acao in $ACOES; do
    for conta in "${CONTAS[@]}"; do
        verificar "$conta" "$acao"
        codigo=$?
        echo "$conta $acao: $codigo"
        [ "$codigo" -eq 1 ] || falha "$conta não foi recusada em $acao (pkcheck saiu com $codigo)"
    done
    verificar professor "$acao"
    codigo=$?
    echo "professor $acao: $codigo"
    [ "$codigo" -ne 1 ] || falha "o adulto foi recusado em $acao"
done
parar_polkit
# Negative control: without the rule, logind's own policy lets an account
# turn lingering on for itself.
rm "/$REGRA"
iniciar_polkit
verificar alunos-medio org.freedesktop.login1.set-self-linger
codigo=$?
[ "$codigo" -eq 0 ] || falha "controle: sem a regra, alunos-medio não pôde ligar (pkcheck saiu com $codigo)"
parar_polkit

[ $falhou = 0 ] && echo "TUDO OK"
exit $falhou
