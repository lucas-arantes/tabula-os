#!/bin/bash
# Tests that each shared account starts its own session whatever was picked on
# the login screen (25tabula-sessao and sessao-da-conta), in a debian:trixie
# container (CI, or tests/base/sessao.sh --container):
#
# 1. the negative control: without 25tabula-sessao, the session picked on
#    the login screen ("Sessão do Xfce" on the Infantil account) is the one
#    that starts;
# 2. with it, the Infantil and Fundamental accounts start their own session,
#    with its name and desktop names, whatever was picked, and skip
#    ~/.xsessionrc, which could set STARTUP again;
# 3. the Médio account starts its own session (Xfce under the name
#    tabula-medio) even if it picked the Infantil session;
# 4. the adult's choice is left alone, and its ~/.xsessionrc is still read;
# 5. a profile whose session file is missing starts nothing;
# 6. tabula-base's preinst diverts Xfce's Wayland session out of the login
#    screen's list (it would not go through /etc/X11/Xsession), and postrm
#    brings it back.
set -uo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
if [ "${1:-}" = --container ]; then
    engine=$(command -v podman || command -v docker)
    exec "$engine" run --rm -v "$ROOT:/src:z" -w /src docker.io/library/debian:trixie tests/base/sessao.sh
fi
[ -f /.dockerenv ] || [ -f /run/.containerenv ] || [ "${TABULA_IN_CONTAINER:-}" = 1 ] ||
    { echo "rode num contêiner: tests/base/sessao.sh --container" >&2; exit 1; }
[ "$(id -u)" -eq 0 ] || { echo "precisa de root" >&2; exit 1; }

export LC_ALL=C.UTF-8
falhou=0
step() { echo "==> $*"; }
falha() {
    echo "FALHOU: $*"
    falhou=1
}

BASE=$ROOT/packages/tabula-base/files
SCRIPT=$BASE/etc/X11/Xsession.d/25tabula-sessao

step "preparando"
install -d /usr/libexec/tabula-base /usr/share/tabula/perfis /usr/share/xsessions
install -m 0755 "$BASE/usr/libexec/tabula-base/sessao-da-conta" /usr/libexec/tabula-base/
cp "$ROOT"/packages/*/files/usr/share/tabula/perfis/*.conf /usr/share/tabula/perfis/
cp "$ROOT"/packages/*/files/usr/share/xsessions/*.desktop /usr/share/xsessions/
# xfce4-session's own entry, as Debian ships it.
printf '[Desktop Entry]\nName=Xfce Session\nExec=startxfce4\nTryExec=startxfce4\nType=Application\nDesktopNames=XFCE\n' \
    > /usr/share/xsessions/xfce.desktop
for conta in criancas alunos-fundamental alunos-medio professor; do
    useradd -m "$conta"
    echo 'STARTUP=startxfce4; RC_LIDO=1' > "/home/$conta/.xsessionrc"
    chown "$conta:" "/home/$conta/.xsessionrc"
done
# logger needs no syslog here.
command -v logger >/dev/null || { printf '#!/bin/sh\nexit 0\n' > /usr/local/bin/logger; chmod +x /usr/local/bin/logger; }

# What /etc/X11/Xsession does around this script: 20x11-common_process-args
# sets STARTUP to the picked session's command, LightDM set DESKTOP_SESSION
# and XDG_CURRENT_DESKTOP, and 40x11-common_xsessionrc sources
# USERXSESSIONRC later in the same shell.
sessao() { # conta sessão-escolhida comando-escolhido com-script(sim|nao)
    local nomes
    nomes=$(sed -n 's/^DesktopNames=//p' "/usr/share/xsessions/$2.desktop" | sed 's/;*$//; s/;/:/g')
    # shellcheck disable=SC2016 # expanded by the session shell, not here
    runuser -u "$1" -- env -i HOME="/home/$1" PATH=/usr/local/bin:/usr/bin:/bin \
        DESKTOP_SESSION="$2" XDG_CURRENT_DESKTOP="$nomes" STARTUP_ESCOLHIDO="$3" COM_SCRIPT="$4" SCRIPT="$SCRIPT" \
        sh -c 'USERXSESSIONRC=$HOME/.xsessionrc
            STARTUP=$STARTUP_ESCOLHIDO
            [ "$COM_SCRIPT" = sim ] && . "$SCRIPT"
            RC_LIDO=0
            if [ -r "$USERXSESSIONRC" ]; then . "$USERXSESSIONRC"; fi
            echo "$STARTUP|${DESKTOP_SESSION:-}|${XDG_CURRENT_DESKTOP:-}|$RC_LIDO"'
}
confere() { # descrição obtido esperado
    if [ "$2" = "$3" ]; then echo "ok: $1"; else falha "$1: esperava '$3', veio '$2'"; fi
}

step "1. controle: sem o script, vale a sessão escolhida"
confere "Infantil com Xfce, sem o script" "$(sessao criancas xfce startxfce4 nao)" "startxfce4|xfce|XFCE|1"

step "2. Infantil e Fundamental ficam na sua sessão"
confere "Infantil com Xfce" "$(sessao criancas xfce startxfce4 sim)" \
    "/usr/libexec/tabula-infantil/sessao|tabula-infantil|Tabula|0"
confere "Infantil com a sessão Fundamental" \
    "$(sessao criancas tabula-fundamental /usr/libexec/tabula-fundamental/sessao sim)" \
    "/usr/libexec/tabula-infantil/sessao|tabula-infantil|Tabula|0"
confere "Infantil com a própria sessão" \
    "$(sessao criancas tabula-infantil /usr/libexec/tabula-infantil/sessao sim)" \
    "/usr/libexec/tabula-infantil/sessao|tabula-infantil|Tabula|0"
confere "Fundamental com Xfce" "$(sessao alunos-fundamental xfce startxfce4 sim)" \
    "/usr/libexec/tabula-fundamental/sessao|tabula-fundamental|XFCE|0"

step "3. o Médio fica na sua sessão"
confere "Médio com a sessão Infantil" \
    "$(sessao alunos-medio tabula-infantil /usr/libexec/tabula-infantil/sessao sim)" "startxfce4|tabula-medio|XFCE|0"
confere "Médio com a sessão Xfce" "$(sessao alunos-medio xfce startxfce4 sim)" "startxfce4|tabula-medio|XFCE|0"

step "4. o adulto escolhe o que quiser"
confere "adulto com a sessão Infantil" \
    "$(sessao professor tabula-infantil /usr/libexec/tabula-infantil/sessao sim)" \
    "startxfce4|tabula-infantil|Tabula|1"

step "5. perfil sem o arquivo da sessão: nada começa"
mv /usr/share/xsessions/tabula-infantil.desktop /tmp/
confere "Infantil sem tabula-infantil.desktop" "$(sessao criancas xfce startxfce4 sim)" "false|xfce|XFCE|0"
mv /tmp/tabula-infantil.desktop /usr/share/xsessions/

step "6. a sessão Wayland do Xfce sai da lista"
wayland=/usr/share/wayland-sessions/xfce-wayland.desktop
install -d /usr/share/wayland-sessions
printf '[Desktop Entry]\nName=Xfce Session (Wayland)\nExec=startxfce4 --wayland\n' > "$wayland"
sh "$ROOT/packages/tabula-base/debian/preinst" install || falha "preinst install"
if ls /usr/share/wayland-sessions/*.desktop >/dev/null 2>&1; then falha "ainda há sessões Wayland: $(ls /usr/share/wayland-sessions)"; fi
grep -q tabula-base <<<"$(dpkg-divert --list "$wayland")" || falha "desvio da sessão Wayland não registrado"
sh "$ROOT/packages/tabula-base/debian/postrm" remove || falha "postrm remove"
[ -f "$wayland" ] || falha "postrm não devolveu a sessão Wayland"
[ -z "$(dpkg-divert --list "$wayland")" ] || falha "o desvio da sessão Wayland continua registrado"

[ "$falhou" -eq 0 ] && echo "sessao: ok"
exit "$falhou"
