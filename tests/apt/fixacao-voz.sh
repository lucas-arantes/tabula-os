#!/bin/bash
# Tests tabula-repositorio's voice source and pin, as root in a debian:trixie
# container with network access (CI, or tests/apt/fixacao-voz.sh --container):
#
# 1. next to each kind of Debian sources a Tabula PC can have (Debian's own
#    debian.sources with the .pgp key, a Tabula install's with the .gpg key,
#    and the live session's one-line sources.list), apt-get update works, and
#    from Debian's non-free area only the screen reader's Brazilian voice and
#    its engine can be installed: rhvoice-english and unrar cannot, firmware
#    from non-free-firmware still can, and the voice does not pull the English
#    one;
# 2. with the voice installed and Tabula's speech-dispatcher settings,
#    Portuguese (pt, pt-BR and Orca's pt-br) is spoken by RHVoice and English
#    by eSpeak NG.
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)

if [ "${1:-}" = --container ]; then
    engine=$(command -v podman || command -v docker)
    exec "$engine" run --rm -v "$ROOT:/src:z" -w /src docker.io/library/debian:trixie \
        tests/apt/fixacao-voz.sh
fi

step() { echo "==> $*"; }
fail() {
    echo "FAIL: $*" >&2
    exit 1
}

export DEBIAN_FRONTEND=noninteractive
repositorio=$ROOT/packages/tabula-repositorio/files/etc/apt
voz=(rhvoice-brazilian-portuguese speech-dispatcher-rhvoice librhvoice-core10 librhvoice-audio2)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

[ -f /etc/apt/sources.list.d/debian.sources ] || fail "this container has no debian.sources to start from"
cp /etc/apt/sources.list.d/debian.sources "$work/debian.sources"
cp "$repositorio/sources.list.d/tabula-voz.sources" /etc/apt/sources.list.d/
cp "$repositorio/preferences.d/tabula-voz.pref" /etc/apt/preferences.d/

candidato() { apt-cache policy "$1" | awk '$1 == "Candidate:" { print $2 }'; }

# conferir DESCRIPTION: the checks of part 1 with the sources now in place.
conferir() {
    step "$1: apt-get update"
    if ! apt-get update >"$work/update" 2>&1 || grep -q '^E:' "$work/update"; then
        cat "$work/update"
        fail "$1: apt-get update failed"
    fi
    step "$1: only the voice comes from non-free"
    for p in "${voz[@]}"; do
        c=$(candidato "$p")
        if [ -z "$c" ] || [ "$c" = "(none)" ]; then fail "$1: $p has no candidate"; fi
        apt-cache policy "$p" | grep -A1 "^ *[*]* *$c " | grep -q "/non-free " ||
            fail "$1: $p $c does not come from non-free"
    done
    for p in rhvoice-english unrar; do
        # They are in the index (so the pin, not a missing index, stops them).
        [ -n "$(apt-cache madison "$p")" ] || fail "$1: $p is not in the non-free index"
        [ "$(candidato "$p")" = "(none)" ] || fail "$1: $p can be installed: $(candidato "$p")"
    done
    c=$(candidato firmware-misc-nonfree)
    if [ -z "$c" ] || [ "$c" = "(none)" ]; then
        fail "$1: firmware-misc-nonfree (non-free-firmware) has no candidate"
    fi
    [ "$(candidato speech-dispatcher)" != "(none)" ] || fail "$1: the pin touched main"
    apt-get install -s -y speech-dispatcher-rhvoice >"$work/simulado" 2>&1 ||
        { cat "$work/simulado"; fail "$1: speech-dispatcher-rhvoice cannot be installed"; }
    ! grep -q '^Inst rhvoice-english ' "$work/simulado" || fail "$1: speech-dispatcher-rhvoice pulls rhvoice-english"
    grep -q '^Inst rhvoice-brazilian-portuguese ' "$work/simulado" ||
        fail "$1: speech-dispatcher-rhvoice does not bring the Brazilian voice"
}

# Debian's own file, with the components a Tabula PC uses (firmware included).
sed 's/^Components: main$/Components: main contrib non-free-firmware/' "$work/debian.sources" \
    >/etc/apt/sources.list.d/debian.sources
grep -q 'debian-archive-keyring.pgp' /etc/apt/sources.list.d/debian.sources ||
    fail "the stock debian.sources no longer names the .pgp key"
conferir "Debian's debian.sources (.pgp)"

# What tabula-sources-final writes on an installed PC.
cat >/etc/apt/sources.list.d/debian.sources <<'EOF'
Types: deb
URIs: http://deb.debian.org/debian
Suites: trixie trixie-updates
Components: main contrib non-free-firmware
Signed-By: /usr/share/keyrings/debian-archive-keyring.gpg

Types: deb
URIs: http://security.debian.org/debian-security
Suites: trixie-security
Components: main contrib non-free-firmware
Signed-By: /usr/share/keyrings/debian-archive-keyring.gpg
EOF
conferir "a Tabula install's debian.sources (.gpg)"

# The live session: live-build's one-line sources.list (no contrib: see
# iso/auto/config).
rm /etc/apt/sources.list.d/debian.sources
cat >/etc/apt/sources.list <<'EOF'
deb http://deb.debian.org/debian/ trixie main non-free-firmware
deb http://security.debian.org/debian-security/ trixie-security main non-free-firmware
deb http://deb.debian.org/debian/ trixie-updates main non-free-firmware
EOF
conferir "the live session's one-line sources.list"

step "install the voice through the pin, with Tabula's speech-dispatcher settings"
apt-get install -y -qq --no-install-recommends speech-dispatcher speech-dispatcher-espeak-ng \
    rhvoice-brazilian-portuguese speech-dispatcher-rhvoice pulseaudio procps >/dev/null 2>&1 ||
    fail "the voice and speech-dispatcher do not install"
[ "$(dpkg-query -W -f '${Status}' rhvoice-english 2>/dev/null)" != "install ok installed" ] || fail "rhvoice-english was installed"
step "the image's check (hook 1150) accepts exactly these non-free packages"
sh "$ROOT/iso/config/hooks/normal/1150-tabula-nao-livre.hook.chroot" ||
    fail "hook 1150 rejects a system with only the voice from non-free"
grep -qx 'Include "clients/\*.conf"' /etc/speech-dispatcher/speechd.conf ||
    fail "speechd.conf no longer includes clients/*.conf: tabula-voz.conf would be ignored"
grep -qx 'ExecStart=/usr/bin/speech-dispatcher -s -t 0' /usr/lib/systemd/user/speech-dispatcher.service ||
    fail "speech-dispatcher's user unit changed: review tabula-acessibilidade's tabula-voz.conf drop-in"
cp "$ROOT/packages/tabula-acessibilidade/files/etc/speech-dispatcher/clients/tabula-voz.conf" \
    /etc/speech-dispatcher/clients/

step "pt, pt-BR and pt-br speak with RHVoice; en with eSpeak NG"
useradd -m ouvinte
chmod 755 "$work"
cat >"$work/rota.sh" <<'EOF'
#!/bin/sh
# One speech-dispatcher, as Orca uses it: which module each language reaches.
set -u
export XDG_RUNTIME_DIR="/tmp/rt-$(id -u)"
mkdir -p "$XDG_RUNTIME_DIR"
chmod 700 "$XDG_RUNTIME_DIR"
pulseaudio --start --exit-idle-time=-1 >/dev/null 2>&1
sleep 1
log=$(mktemp -d)
speech-dispatcher -d -l 5 -L "$log" -t 0 >/dev/null 2>&1
sleep 2
escolhas() { grep -c 'Desired output module is' "$log/speech-dispatcher.log" 2>/dev/null || true; }
# Each request must reach the daemon and log a new choice; otherwise the line
# says "nenhum" instead of repeating the previous request's module.
for l in pt pt-BR pt-br en; do
    antes=$(escolhas)
    modulo=nenhum
    if timeout 30 spd-say -w -l "$l" "Olá $l" >/dev/null 2>&1 && [ "$(escolhas)" -gt "${antes:-0}" ]; then
        modulo=$(grep -o 'Desired output module is [a-z-]*' "$log/speech-dispatcher.log" | tail -1 | cut -d' ' -f5)
    fi
    echo "$l $modulo"
done
# The process name is cut to 15 characters ("speech-dispatch"), so match the command.
pkill -u "$(id -u)" -f "^speech-dispatcher "
pulseaudio --kill >/dev/null 2>&1
EOF
rotas=$(runuser -u ouvinte -- sh "$work/rota.sh")
echo "$rotas"
esperado=$(printf '%s\n' "pt rhvoice" "pt-BR rhvoice" "pt-br rhvoice" "en espeak-ng")
[ "$rotas" = "$esperado" ] || fail "speech-dispatcher routes the languages wrong"

echo "PASS: only the Brazilian voice comes from non-free, with every kind of sources;"
echo "      Portuguese is spoken by RHVoice and English by eSpeak NG"
