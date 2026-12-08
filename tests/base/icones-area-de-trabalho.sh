#!/bin/bash
# Tests that Firefox's desktop icon ends up trusted by Xfce (its
# metadata::xfce-exe-checksum is the file's SHA-256) in every case of
# /usr/libexec/tabula-base/icones-area-de-trabalho, in a debian:trixie
# container (CI, or tests/base/icones-area-de-trabalho.sh --container):
#
# 1. first login: the icon is placed, executable and trusted, and the marker
#    is written;
# 2. a lab reset with the previous session's gvfsd-metadata still running
#    (the 0.3.0-alpha.1 hardware failure): the daemon takes the write and
#    loses it, and the script still ends with a trusted icon;
# 3. a home where the mark was lost before (marker there, icon untrusted)
#    gets it at the next login;
# 4. an icon the account deleted does not come back;
# 5. an untrusted launcher under that name is replaced by the system's;
# 6. a launcher the account changed and marked as trusted is left alone;
# 7. 40tabula-xdg stops a gvfsd-metadata left over from before a lab reset,
#    so a mark written after it holds even without the script's retry.
set -uo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
if [ "${1:-}" = --container ]; then
    engine=$(command -v podman || command -v docker)
    exec "$engine" run --rm -v "$ROOT:/src:z" -w /src docker.io/library/debian:trixie \
        tests/base/icones-area-de-trabalho.sh
fi
[ -f /.dockerenv ] || [ -f /run/.containerenv ] || [ "${TABULA_IN_CONTAINER:-}" = 1 ] ||
    { echo "rode num contêiner: tests/base/icones-area-de-trabalho.sh --container" >&2; exit 1; }
[ "$(id -u)" -eq 0 ] || { echo "precisa de root" >&2; exit 1; }

export LC_ALL=C.UTF-8
falhou=0
step() { echo "==> $*"; }
falha() {
    echo "FALHOU: $*"
    falhou=1
}

BASE=$ROOT/packages/tabula-base/files
SCRIPT=$BASE/usr/libexec/tabula-base/icones-area-de-trabalho
XDG=$BASE/etc/X11/Xsession.d/40tabula-xdg
ORIGEM=/usr/share/applications/firefox-esr.desktop

step "setup"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq --no-install-recommends \
    gvfs dbus libglib2.0-bin xdg-user-dirs rsync procps bsdutils >/dev/null ||
    { echo "apt-get falhou" >&2; exit 1; }
install -d /usr/share/applications
printf '[Desktop Entry]\nType=Application\nName=Firefox ESR\nExec=/usr/lib/firefox-esr/firefox-esr %%u\nIcon=firefox-esr\n' \
    > "$ORIGEM"
useradd -m aluno
CASA=/home/aluno
MODELO=$(mktemp -d)    # an empty template, as /etc/skel gives a lab account
chmod 0755 "$MODELO"

# One session bus for the whole test, like a user manager that outlives the
# account's sessions; gvfsd-metadata starts on it on demand.
BUS=unix:path=/tmp/aluno-bus
runuser -u aluno -- dbus-daemon --session --fork --address="$BUS" >/dev/null ||
    { echo "dbus-daemon falhou" >&2; exit 1; }
como_aluno() {
    runuser -u aluno -- env HOME="$CASA" DBUS_SESSION_BUS_ADDRESS="$BUS" "$@"
}
login() { (cd "$CASA" && como_aluno "$SCRIPT"); }
reset_lab() { rsync -a --delete "$MODELO/" "$CASA/"; chown -R aluno: "$CASA"; }
destino() { como_aluno xdg-user-dir DESKTOP | sed 's|$|/firefox-esr.desktop|'; }
confiavel() {
    local marca
    marca=$(como_aluno gio info -a metadata::xfce-exe-checksum "$1" 2>/dev/null |
        sed -n 's/^ *metadata::xfce-exe-checksum: //p')
    [ -n "$marca" ] && [ "$marca" = "$(sha256sum "$1" | cut -d' ' -f1)" ]
}
# A killed daemon whose parent is gone stays as a zombie until PID 1 reaps
# it, and a container's PID 1 may never do that (CI runs "tail -f
# /dev/null"): count only processes that still run.
vivos() { # pgrep arguments
    local p
    for p in $(pgrep "$@"); do
        case "$(ps -o stat= -p "$p" 2>/dev/null)" in Z* | "") ;; *) echo "$p" ;; esac
    done
}
metadados_rodando() { [ -n "$(vivos -u aluno -x gvfsd-metadata)" ]; }

step "1. primeiro login"
login
f=$(destino)
[ -f "$f" ] || falha "o ícone não foi colocado em $f"
[ -x "$f" ] || falha "o ícone não é executável"
confiavel "$f" || falha "o ícone não ficou confiável no primeiro login"
[ -e "$CASA/.config/tabula/icones-area-de-trabalho" ] || falha "o marcador não foi gravado"
metadados_rodando || falha "controle: o gvfsd-metadata deveria estar rodando"

step "2. reset de laboratório com o gvfsd-metadata da sessão anterior"
reset_lab
[ -e "$CASA/.local/share/gvfs-metadata" ] && falha "controle: o reset deveria apagar os metadados"
metadados_rodando || falha "controle: o gvfsd-metadata antigo deveria continuar rodando"
login
f=$(destino)
[ -f "$f" ] || falha "o ícone não foi colocado de novo depois do reset"
confiavel "$f" || falha "o ícone ficou não confiável depois do reset (gvfsd-metadata antigo)"

step "3. ícone que perdeu a marca é marcado no login seguinte"
como_aluno gio set -t unset "$f" metadata::xfce-exe-checksum
confiavel "$f" && falha "controle: a marca deveria ter sido apagada"
login
confiavel "$f" || falha "o ícone sem marca não foi marcado de novo"

step "4. ícone apagado pela conta não volta"
rm -f "$f"
login
[ -e "$f" ] && falha "o ícone apagado voltou"

step "5. lançador não confiável com esse nome é trocado pelo do sistema"
printf '[Desktop Entry]\nType=Application\nName=Firefox\nExec=sh -c "echo intruso"\n' > "$f"
chown aluno: "$f"
chmod +x "$f"
login
cmp -s "$ORIGEM" "$f" || falha "o lançador não confiável não foi trocado"
confiavel "$f" || falha "o lançador trocado não ficou confiável"

step "6. lançador alterado e marcado pela própria conta fica"
printf '[Desktop Entry]\nType=Application\nName=Meu Firefox\nExec=firefox-esr --private-window\n' > "$f"
chown aluno: "$f"
como_aluno gio set -t string "$f" metadata::xfce-exe-checksum "$(sha256sum "$f" | cut -d' ' -f1)"
login
grep -q 'Name=Meu Firefox' "$f" || falha "o lançador da conta foi trocado"
confiavel "$f" || falha "o lançador da conta perdeu a marca"

step "7. 40tabula-xdg para o gvfsd-metadata que sobrou de antes do reset"
rm -f "$f"
como_aluno gio set -t string "$CASA" metadata::teste x
metadados_rodando || falha "controle: o gvfsd-metadata deveria estar rodando"
reset_lab
# shellcheck disable=SC2016 # expanded by the account's shell
(cd "$CASA" && como_aluno sh -c '. "$1"' sh "$XDG")
for _ in $(seq 20); do metadados_rodando || break; sleep 0.1; done
metadados_rodando && falha "o gvfsd-metadata da sessão anterior continua rodando depois de 40tabula-xdg"
# A plain write, without the script's check and retry.
install -d -o aluno "$(dirname "$f")"
install -o aluno -m 755 "$ORIGEM" "$f"
como_aluno gio set -t string "$f" metadata::xfce-exe-checksum "$(sha256sum "$f" | cut -d' ' -f1)"
confiavel "$f" || falha "a marca se perdeu depois de 40tabula-xdg (gvfsd-metadata antigo)"

[ "$falhou" -eq 0 ] && echo "TUDO OK"
exit $falhou
