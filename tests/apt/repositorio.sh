#!/bin/bash
# Tests Tabula's APT repository tooling with a throwaway key, as root in a
# debian:trixie container (CI, or tests/apt/repositorio.sh --container):
#
# 1. publishes tabula-repositorio with tools/publicar-apt.sh and signs it;
# 2. refuses to publish a different file under a version already published;
# 3. installs tabula-repositorio, and apt accepts the repository's signature;
# 4. publishes a fix, and unattended-upgrades would install it.
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)

if [ "${1:-}" = --container ]; then
    engine=$(command -v podman || command -v docker)
    exec "$engine" run --rm -v "$ROOT:/src:z" -w /src docker.io/library/debian:trixie \
        tests/apt/repositorio.sh
fi

step() { echo "==> $*"; }
fail() {
    echo "FAIL: $*" >&2
    exit 1
}

export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq --no-install-recommends \
    apt-utils gpg gpg-agent python3 unattended-upgrades xz-utils >/dev/null

work=$(mktemp -d)
export GNUPGHOME=$work/gnupg
mkdir -m 700 "$GNUPGHOME"

step "throwaway key like the real one: certify-only primary, signing subkey, passphrase"
senha=teste
opcoes=(--batch --pinentry-mode loopback --passphrase "$senha")
gpg "${opcoes[@]}" --quick-gen-key "Tabula teste <teste@example.invalid>" ed25519 cert never 2>/dev/null
principal=$(gpg --with-colons --list-keys | awk -F: '/^fpr/ { print $10; exit }')
gpg "${opcoes[@]}" --quick-add-key "$principal" ed25519 sign never 2>/dev/null
subchave=$(gpg --with-colons --list-keys "$principal" | awk -F: '/^fpr/ { n++; if (n == 2) { print $10; exit } }')
gpg --armor --export "$principal" > "$work/tabula-arquivo.asc"
gpg "${opcoes[@]}" --armor --export-secret-subkeys "$subchave!" > "$work/subchave-ci.asc"

# CI only has the subkey and its passphrase, in a fresh GnuPG home.
export GNUPGHOME=$work/gnupg-ci
mkdir -m 700 "$GNUPGHOME"
gpg "${opcoes[@]}" --import "$work/subchave-ci.asc" 2>/dev/null
# Field 15 of the "sec" record is "#" when only a stub of the primary key is there.
[ "$(gpg --with-colons --list-secret-keys | awk -F: '$1 == "sec" { print $15; exit }')" = "#" ] ||
    fail "the CI keyring holds the primary secret key"
export TABULA_APT_SENHA=$senha

linha=$(python3 "$ROOT/tools/versao.py" --linha)
versao=$(python3 "$ROOT/tools/versao.py" --deb)

# The package as the build makes it, with the test key in place of the real one.
fazer_pacote() {
    local versao=$1 destino=$2 dir=$work/pacote
    rm -rf "$dir"
    mkdir -p "$dir/DEBIAN" "$destino"
    cp -a "$ROOT/packages/tabula-repositorio/files/." "$dir/"
    mkdir -p "$dir/usr/share/keyrings"
    cp "$work/tabula-arquivo.asc" "$dir/usr/share/keyrings/tabula-arquivo.asc"
    cat > "$dir/DEBIAN/control" <<EOF
Package: tabula-repositorio
Version: $versao
Architecture: all
Maintainer: Projeto Tabula <lucas-arantes@users.noreply.github.com>
Description: Tabula's package repository (test build)
EOF
    dpkg-deb --root-owner-group -b "$dir" "$destino/tabula-repositorio_${versao}_all.deb" >/dev/null
}

repo=$work/repo
mkdir -p "$repo"

step "publish $versao in suite $linha"
fazer_pacote "$versao" "$work/v1"
TABULA_APT_CHAVE=$subchave "$ROOT/tools/publicar-apt.sh" "$repo" "$work/v1"
[ -s "$repo/dists/$linha/InRelease" ] || fail "no InRelease"
gpgv --keyring "$work/tabula-arquivo.asc" "$repo/dists/$linha/InRelease" 2>/dev/null ||
    gpg --verify "$repo/dists/$linha/InRelease" 2>/dev/null || fail "InRelease signature does not verify"

step "a published version cannot change"
sleep 1
fazer_pacote "$versao" "$work/v1-outro"
if TABULA_APT_CHAVE=$subchave "$ROOT/tools/publicar-apt.sh" "$repo" "$work/v1-outro" 2>/dev/null; then
    fail "published a different file under the same version"
fi

step "install from the repository, with apt checking the signature"
(cd "$repo" && exec python3 -m http.server 8765 --bind 127.0.0.1 >/dev/null 2>&1) &
servidor=$!
trap 'kill $servidor 2>/dev/null || true' EXIT
sleep 1
dpkg -i "$work/v1/tabula-repositorio_${versao}_all.deb" >/dev/null
sed -i 's|^URIs: .*|URIs: http://127.0.0.1:8765/|' /etc/apt/sources.list.d/tabula.sources
apt-get update --error-on=any -qq || fail "apt-get update rejected the repository"
apt-cache policy tabula-repositorio | grep -q "127.0.0.1:8765 $linha/main" ||
    fail "tabula-repositorio is not offered by the repository"

step "publish a fix; unattended-upgrades must pick it"
correcao="${versao}+1"
fazer_pacote "$correcao" "$work/v2"
TABULA_APT_CHAVE=$subchave "$ROOT/tools/publicar-apt.sh" "$repo" "$work/v2"
apt-get update --error-on=any -qq || fail "apt-get update rejected the repository after the fix"
saida=$(unattended-upgrade --dry-run -d 2>&1 || true)
echo "$saida" | grep -q "origin=Tabula,codename=$linha" || fail "unattended-upgrades does not allow Tabula's origin"
echo "$saida" | grep -Eq "Packages that will be upgraded:.*tabula-repositorio" ||
    {
        echo "$saida" | tail -20
        fail "unattended-upgrades would not install the fix"
    }

echo "PASS: repository published, signed, verified by apt and updated by unattended-upgrades"
