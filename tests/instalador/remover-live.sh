#!/bin/bash
# Tests that both installers take the live system's packages out of the
# installed system, as root in a debian:trixie container (CI, or
# tests/instalador/remover-live.sh --container). The live
# packages come from Debian with their Recommends, as in the image, and a
# stub stands in for tabula-instalador.
#
# 1. tabula-instalar-lab: its purge list (read from the script; it runs no
#    autoremove) leaves no live-* package, and no live or kms hook for the
#    initramfs. initramfs-tools stays.
# 2. Calamares: the remove list in calamares/modules/packages.conf, run the
#    way Calamares' apt backend runs it (remove, then autoremove, both must
#    succeed), does the same, also when live-boot-initramfs-tools is marked
#    as installed by hand.
set -uo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
TESTE=tests/instalador/remover-live.sh
if [ "${1:-}" = --container ]; then
    engine=$(command -v podman || command -v docker)
    exec "$engine" run --rm -v "$ROOT:/src:z" -w /src docker.io/library/debian:trixie "$TESTE"
fi
[ -f /.dockerenv ] || [ -f /run/.containerenv ] || [ "${TABULA_IN_CONTAINER:-}" = 1 ] ||
    { echo "rode num contêiner: $TESTE --container" >&2; exit 1; }
[ "$(id -u)" -eq 0 ] || { echo "precisa de root" >&2; exit 1; }

PACOTE=$ROOT/packages/tabula-instalador
export LC_ALL=C.UTF-8
export DEBIAN_FRONTEND=noninteractive
falhou=0
step() { echo "==> $*"; }
falha() {
    echo "FALHOU: $*"
    falhou=1
}

# The live packages of iso/config/package-lists, with their Recommends. In
# the image the rest of the system is needed by something (the kernel needs
# initramfs-tools, and so on): here everything they pulled in but the live
# packages is marked as installed by hand, so autoremove only weighs those.
instalar_live() {
    apt-get install -y -qq live-boot live-config live-config-systemd "$tmp/tabula-instalador.deb" \
        >/dev/null 2>&1 || { echo "apt-get install falhou" >&2; exit 1; }
    apt-mark showauto | grep -v '^live-' | xargs -r apt-mark -qq manual >/dev/null
}

instalado() {
    [ "$(dpkg-query -W -f '${db:Status-Abbrev}' "$1" 2>/dev/null)" = "ii " ]
}

sem_live() {
    local restantes
    restantes=$(dpkg-query -W -f '${db:Status-Abbrev} ${Package}\n' 'live-*' 2>/dev/null |
        awk '$1 == "ii" { print $2 }' | tr '\n' ' ')
    [ -z "$restantes" ] || falha "$1: live packages left: $restantes"
    for f in hooks/live hooks/kms scripts/live; do
        [ ! -e "/usr/share/initramfs-tools/$f" ] || falha "$1: /usr/share/initramfs-tools/$f left"
    done
    instalado tabula-instalador && falha "$1: tabula-instalador left"
    instalado initramfs-tools || falha "$1: initramfs-tools removed"
}

step "setup"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
apt-get update -qq
mkdir -p "$tmp/stub/DEBIAN"
printf '%s\n' "Package: tabula-instalador" "Version: 0" "Architecture: all" \
    "Maintainer: Tabula <teste@example.invalid>" "Description: stub" > "$tmp/stub/DEBIAN/control"
dpkg-deb -b "$tmp/stub" "$tmp/tabula-instalador.deb" >/dev/null
instalar_live
for p in live-boot-initramfs-tools live-boot-doc live-config-doc live-tools; do
    instalado "$p" || { echo "setup: $p was not installed with live-boot and live-config" >&2; exit 1; }
done

step "1. tabula-instalar-lab"
# The package names after "purge", up to the redirection, over the
# continued lines.
lab=$(awk '/apt-get .* purge live-boot/ { ativo = 1 }
    ativo { linha = linha " " $0 } ativo && !/\\$/ { exit }
    END { print linha }' "$PACOTE/data/tabula-instalar-lab" |
    sed -e 's/.* purge //' -e 's/>.*//' -e 's/\\//g')
echo "lista: $lab"
# shellcheck disable=SC2086 # one word per package
apt-get -y -qq purge $lab >/dev/null 2>&1 || falha "lab: apt-get purge failed"
sem_live lab

step "2. Calamares (packages.conf)"
calamares=$(sed -n '/^ *- remove:/,$ s/^ *- \([a-z0-9.+-]*\)$/\1/p' "$PACOTE/calamares/modules/packages.conf" | tr '\n' ' ')
echo "lista: $calamares"
for marca in auto manual; do
    instalar_live
    apt-mark -qq "$marca" live-boot-initramfs-tools >/dev/null
    # shellcheck disable=SC2086 # one word per package
    apt-get --purge -q -y remove $calamares >/dev/null 2>&1 || falha "calamares ($marca): apt-get remove failed"
    apt-get --purge -q -y autoremove >/dev/null 2>&1 || falha "calamares ($marca): apt-get autoremove failed"
    sem_live "calamares ($marca)"
done

[ "$falhou" -eq 0 ] && echo OK
exit "$falhou"
