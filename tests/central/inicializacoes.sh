#!/bin/bash
# Tests the boot-endings recorder of the Central's problem report
# (packages/tabula-central/data/registrar-inicializacoes) with the real
# journalctl, as root in a debian:trixie container (CI, or
# tests/central/inicializacoes.sh --container).
#
# systemd-journal-remote writes a journal of six boots from export-format
# entries, and journalctl reads it through a wrapper that adds --directory, so
# this checks the script against what journalctl really prints: the boot list,
# the last entry of a boot, the matches on fields only journald sets (so a
# session cannot fake a shutdown) and the kernel errors as JSON.
# It also checks the systemd unit and the package's purge.
# "A && B || falha" reports when either check fails, which is what is meant.
# shellcheck disable=SC2015
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
if [ "${1:-}" = --container ]; then
    engine=$(command -v podman || command -v docker)
    exec "$engine" run --rm -v "$ROOT:/src:z" -w /src docker.io/library/debian:trixie tests/central/inicializacoes.sh
fi
[ -f /.dockerenv ] || [ -f /run/.containerenv ] || [ "${TABULA_IN_CONTAINER:-}" = 1 ] ||
    { echo "rode num contêiner: tests/central/inicializacoes.sh --container" >&2; exit 1; }
[ "$(id -u)" -eq 0 ] || { echo "precisa de root" >&2; exit 1; }

export LC_ALL=C.UTF-8 DEBIAN_FRONTEND=noninteractive
CENTRAL=$ROOT/packages/tabula-central
apt-get update -qq
apt-get install -y -qq --no-install-recommends systemd systemd-journal-remote >/dev/null

falhas=0
falha() {
    echo "FALHOU: $*"
    falhas=1
}

PARADA=d93fb3c9c24d451a97cea615ce59c00b      # systemd-journald: Journal stopped
DESLIGAMENTO=98268866d1d54a499c4e98921d93bc40 # systemd-logind: System is powering down
OUTRA=39f53479d3a045ac8e11786248231fbf        # systemd: a unit started
SEGREDO="wlp2s0: deauthenticating from aa:bb:cc:dd:ee:ff (Rede-da-Casa)"

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
relogio=1700000000000000

# entrada BOOT MESSAGE_ID [kernel PRIORITY | QUEM]: one export-format entry, one second after the
# last. QUEM sets the fields only journald writes: journald (its own messages), logind, or by
# default a program in someone's session (which can pick any MESSAGE_ID).
entrada() {
    relogio=$((relogio + 1000000))
    printf '__REALTIME_TIMESTAMP=%s\n__MONOTONIC_TIMESTAMP=%s\n_BOOT_ID=%s\n' "$relogio" "$((relogio % 100000000000))" "$1"
    if [ "${3:-}" = kernel ]; then
        # A message of two lines, in the binary form: name, newline, 64-bit length, data.
        local texto="$SEGREDO"$'\n'"  segunda linha"
        printf 'MESSAGE\n'
        printf '%b' "\\0$(printf %03o "${#texto}")\\0\\0\\0\\0\\0\\0\\0"
        printf '%s\n' "$texto"
        printf '_TRANSPORT=kernel\nPRIORITY=%s\n' "$4"
    else
        printf 'MESSAGE=%s\nPRIORITY=6\n' "$SEGREDO"
        case "${3:-}" in
            journald) printf '_TRANSPORT=driver\n_SYSTEMD_UNIT=systemd-journald.service\n' ;;
            logind) printf '_TRANSPORT=journal\n_SYSTEMD_UNIT=systemd-logind.service\n' ;;
            *) printf '_TRANSPORT=journal\n_SYSTEMD_UNIT=user@1001.service\n' ;;
        esac
    fi
    [ -z "$2" ] || printf 'MESSAGE_ID=%s\n' "$2"
    echo
}

boot() { printf '%032x' "$1"; }
{
    # 1: shut down normally, two kernel errors and a kernel warning.
    entrada "$(boot 1)" "" kernel 3
    entrada "$(boot 1)" "" kernel 4
    entrada "$(boot 1)" "$OUTRA"
    entrada "$(boot 1)" "" kernel 2
    entrada "$(boot 1)" "$PARADA" journald
    # 2: froze (or the power button was held).
    entrada "$(boot 2)" "$OUTRA"
    entrada "$(boot 2)" ""
    # 3: journald restarted in the middle (a systemd upgrade), then it froze.
    entrada "$(boot 3)" "$OUTRA"
    entrada "$(boot 3)" "$PARADA" journald
    entrada "$(boot 3)" "" kernel 3
    entrada "$(boot 3)" "$OUTRA"
    # 4: shut down with /var on its own partition: logind's message, no "Journal stopped".
    entrada "$(boot 4)" "$OUTRA"
    entrada "$(boot 4)" "$DESLIGAMENTO" logind
    entrada "$(boot 4)" "$OUTRA"
    # 5: someone's session logged both shutdown MESSAGE_IDs (systemd-cat), then it froze.
    entrada "$(boot 5)" "$OUTRA"
    entrada "$(boot 5)" "$DESLIGAMENTO"
    entrada "$(boot 5)" "$PARADA"
    # 6: this boot.
    entrada "$(boot 6)" "$OUTRA"
} > "$tmp/entradas"
mkdir "$tmp/journal" "$tmp/bin"
/usr/lib/systemd/systemd-journal-remote -o "$tmp/journal/remote.journal" - < "$tmp/entradas" 2>/dev/null
cat > "$tmp/bin/journalctl" <<EOF
#!/bin/sh
exec /usr/bin/journalctl --directory "$tmp/journal" "\$@"
EOF
chmod 755 "$tmp/bin/journalctl"
[ "$(PATH=$tmp/bin:$PATH journalctl --list-boots -q | wc -l)" -eq 6 ] || falha "the test journal does not have six boots"
# This boot, as /proc/sys/kernel/random/boot_id shows it.
boot 6 | sed -E 's/(.{8})(.{4})(.{4})(.{4})/\1-\2-\3-\4-/' > "$tmp/boot_id"
export TABULA_BOOT_ATUAL=$tmp/boot_id

saida=/var/lib/tabula/inicializacoes
PATH=$tmp/bin:$PATH "$CENTRAL/data/registrar-inicializacoes" || falha "the recorder failed"
esperado=$'interrompido 0\nnormal 0\ninterrompido 1\ninterrompido 0\nnormal 2'
[ "$(cat "$saida" 2>/dev/null)" = "$esperado" ] || falha "recorded:"$'\n'"$(cat "$saida" 2>/dev/null)"$'\n'"expected:"$'\n'"$esperado"
[ "$(stat -c %a "$saida" 2>/dev/null)" = 644 ] || falha "the record is not readable by the adult (0644)"
grep -q 'aa:bb\|Rede' "$saida" && falha "journal text reached the record"
[ "$(find /var/lib/tabula -name 'inicializacoes.*' | wc -l)" -eq 0 ] || falha "a temporary file was left"

# Without a journal of earlier boots (journalctl lists only this one), the record is empty.
cat > "$tmp/bin/journalctl" <<'EOF'
#!/bin/sh
case "$*" in *--list-boots*) echo "  0 0123456789abcdef0123456789abcdef Mon 2026-12-08 03:01:12 -03 Mon 2026-12-08 03:16:40 -03" ;; esac
EOF
# Without /proc/sys/kernel/random/boot_id, index 0 of the list is this boot.
TABULA_BOOT_ATUAL=$tmp/nada PATH=$tmp/bin:$PATH "$CENTRAL/data/registrar-inicializacoes" || falha "the recorder failed with one boot"
[ -f "$saida" ] && [ ! -s "$saida" ] || falha "one boot only: the record is not an empty file"

# The unit as the package installs it.
install -D -m 755 "$CENTRAL/data/registrar-inicializacoes" /usr/libexec/tabula-central/registrar-inicializacoes
install -D -m 644 "$CENTRAL/data/tabula-central-inicializacoes.service" \
    /usr/lib/systemd/system/tabula-central-inicializacoes.service
systemd-analyze verify /usr/lib/systemd/system/tabula-central-inicializacoes.service ||
    falha "systemd-analyze verify"
# shellcheck disable=SC2016 # $(PKG) is make's, written as in debian/rules.
grep -qF 'install -D -m 755 data/registrar-inicializacoes $(PKG)/usr/libexec/tabula-central/registrar-inicializacoes' \
    "$CENTRAL/debian/rules" || falha "debian/rules does not install the recorder where the unit runs it"

# Purging the package removes the record and nothing else of /var/lib/tabula.
install -d /var/lib/tabula/conteudo
: > /var/lib/tabula/inicializacoes.AbC123
sh "$CENTRAL/debian/postrm" remove
[ -f "$saida" ] || falha "remove (not purge) deleted the record"
sh "$CENTRAL/debian/postrm" purge
[ ! -e "$saida" ] && [ ! -e /var/lib/tabula/inicializacoes.AbC123 ] || falha "purge left the record"
[ -d /var/lib/tabula/conteudo ] || falha "purge removed another package's folder"

if [ "$falhas" -eq 0 ]; then
    echo "PASS: registrar-inicializacoes"
fi
exit "$falhas"
