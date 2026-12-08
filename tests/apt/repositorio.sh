#!/bin/bash
# Tests Tabula's APT repository tooling with a throwaway key, as root in a
# debian:trixie container (CI, or tests/apt/repositorio.sh --container):
#
# 1. publishes tabula-repositorio with tools/publicar-apt.sh and signs it;
# 2. refuses to publish a different file under a version already published;
# 3. installs tabula-repositorio, and apt accepts the repository's signature;
# 4. publishes a fix, and unattended-upgrades would install it;
# 5. with Tabula's repository gone (404, then no server at all), the daily
#    apt job still installs a Debian security fix.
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
codename=$(. /etc/os-release && echo "$VERSION_CODENAME")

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
# A relative package folder, as the APT workflow passes it (out/debs).
(cd "$work" && TABULA_APT_CHAVE=$subchave "$ROOT/tools/publicar-apt.sh" "$repo" v1)
[ -s "$repo/dists/$linha/InRelease" ] || fail "no InRelease"
grep -q '^Package: tabula-repositorio$' "$repo/dists/$linha/main/binary-amd64/Packages" ||
    fail "the package from a relative folder is not in the index"
gpgv --keyring "$work/tabula-arquivo.asc" "$repo/dists/$linha/InRelease" 2>/dev/null ||
    gpg --verify "$repo/dists/$linha/InRelease" 2>/dev/null || fail "InRelease signature does not verify"

step "a published version cannot change"
sleep 1
fazer_pacote "$versao" "$work/v1-outro"
if TABULA_APT_CHAVE=$subchave "$ROOT/tools/publicar-apt.sh" "$repo" "$work/v1-outro" 2>/dev/null; then
    fail "published a different file under the same version"
fi

step "install from the repository, with apt checking the signature"
servir() { # pasta porta [endereço]
    (cd "$1" && exec python3 -m http.server "$2" --bind "${3:-127.0.0.1}" >/dev/null 2>&1) &
    sleep 1
}
servir "$repo" 8765
servidor=$!
servidor_seguranca=
trap 'kill $servidor $servidor_seguranca 2>/dev/null || true' EXIT
dpkg -i "$work/v1/tabula-repositorio_${versao}_all.deb" >/dev/null
sed -i 's|^URIs: .*|URIs: http://127.0.0.1:8765/|' /etc/apt/sources.list.d/tabula.sources
apt-get update --error-on=any -qq || fail "apt-get update rejected the repository"
apt-cache policy tabula-repositorio | grep "127.0.0.1:8765 $linha/main" >/dev/null ||
    fail "tabula-repositorio is not offered by the repository"

step "publish a fix; unattended-upgrades must pick it"
correcao="${versao}+1"
fazer_pacote "$correcao" "$work/v2"
TABULA_APT_CHAVE=$subchave "$ROOT/tools/publicar-apt.sh" "$repo" "$work/v2"
apt-get update --error-on=any -qq || fail "apt-get update rejected the repository after the fix"
saida=$(unattended-upgrade --dry-run -d 2>&1 || true)
echo "$saida" | grep "origin=Tabula,codename=$linha" >/dev/null || fail "unattended-upgrades does not allow Tabula's origin"
echo "$saida" | grep -E "Packages that will be upgraded:.*tabula-repositorio" >/dev/null ||
    {
        echo "$saida" | tail -20
        fail "unattended-upgrades would not install the fix"
    }

step "while the repository answers, the pre-upgrade check keeps its lists"
/usr/libexec/tabula-repositorio/verificar
apt-cache policy tabula-repositorio | grep "127.0.0.1:8765 $linha/main" >/dev/null ||
    fail "the pre-upgrade check dropped the lists of a repository that answers"

step "Tabula's repository disappears; Debian security fixes still install"
# A stand-in for Debian's security archive: same Origin, Label and Codename
# as the real one, so Debian's default unattended-upgrades origins match it.
seguranca=$work/seguranca
dist_seguranca=$seguranca/dists/$codename-security
mkdir -p "$seguranca/pool" "$dist_seguranca/main/binary-amd64"
pacote_simples() { # versao
    local dir=$work/simples
    rm -rf "$dir"
    mkdir -p "$dir/DEBIAN"
    printf '%s\n' "Package: correcao-de-seguranca" "Version: $1" "Architecture: all" \
        "Maintainer: Teste <teste@example.invalid>" "Description: stand-in for a Debian security fix" \
        > "$dir/DEBIAN/control"
    dpkg-deb --root-owner-group -b "$dir" "$seguranca/pool/correcao-de-seguranca_$1_all.deb" >/dev/null
}
publicar_seguranca() {
    (
        cd "$seguranca"
        apt-ftparchive packages pool > "$dist_seguranca/main/binary-amd64/Packages"
        rm -f "$dist_seguranca/Release" "$dist_seguranca/InRelease"
        apt-ftparchive -o APT::FTPArchive::Release::Origin=Debian \
            -o APT::FTPArchive::Release::Label=Debian-Security \
            -o APT::FTPArchive::Release::Suite=stable-security \
            -o APT::FTPArchive::Release::Codename="$codename-security" \
            -o APT::FTPArchive::Release::Architectures=amd64 \
            -o APT::FTPArchive::Release::Components=main \
            release "$dist_seguranca" > "$work/Release-seguranca"
        cp "$work/Release-seguranca" "$dist_seguranca/Release"
        gpg --batch --yes --pinentry-mode loopback --passphrase-fd 3 --local-user "$subchave!" \
            --clearsign -o "$dist_seguranca/InRelease" "$dist_seguranca/Release" 3<<<"$senha"
    )
}
pacote_simples 1
publicar_seguranca
# Its own address: apt gives up on a whole host when a connection to it is
# refused, and Debian and Tabula are never the same host.
servir "$seguranca" 8766 127.0.0.2
servidor_seguranca=$!
# apt checks signatures as the _apt user, who cannot read $work.
cp "$work/tabula-arquivo.asc" /usr/share/keyrings/seguranca-teste.asc
printf '%s\n' "Types: deb" "URIs: http://127.0.0.2:8766/" "Suites: $codename-security" \
    "Components: main" "Signed-By: /usr/share/keyrings/seguranca-teste.asc" \
    > /etc/apt/sources.list.d/seguranca-teste.sources
apt-get update --error-on=any -qq || fail "apt-get update rejected the stand-in security archive"
apt-get install -y -qq correcao-de-seguranca >/dev/null
# Tabula's daily update settings, as installed PCs have them.
cp "$ROOT/packages/tabula-base/files/etc/apt/apt.conf.d/21tabula-atualizacoes" /etc/apt/apt.conf.d/

# The daily apt job, as apt-daily.service and apt-daily-upgrade.service run it.
rodada_diaria() { # versao-esperada descricao
    rm -f /var/lib/apt/periodic/*-stamp
    if apt-get update -qq --error-on=any >/dev/null 2>&1; then
        fail "apt-get update did not notice that Tabula's repository is gone ($2)"
    fi
    /usr/lib/apt/apt.systemd.daily update || true
    # apt-daily-upgrade.service: tabula-repositorio's ExecStartPre, then the upgrade.
    pre=$(sed -n 's/^ExecStartPre=-//p' /usr/lib/systemd/system/apt-daily-upgrade.service.d/tabula-repositorio.conf)
    [ -x "$pre" ] || fail "tabula-repositorio does not hook apt-daily-upgrade.service"
    "$pre"
    /usr/lib/apt/apt.systemd.daily install || true
    instalada=$(dpkg-query -W -f '${Version}' correcao-de-seguranca)
    if [ "$instalada" != "$1" ]; then
        tail -25 /var/log/unattended-upgrades/unattended-upgrades.log 2>/dev/null || true
        fail "security fix $1 not installed with Tabula's repository $2 (installed: $instalada)"
    fi
}

# The site is deleted: the address answers 404.
kill "$servidor"
mkdir -p "$work/vazio"
servir "$work/vazio" 8765
servidor=$!
pacote_simples 2
publicar_seguranca
rodada_diaria 2 "answering 404"

# The repository comes back: its lists return, with the pending Tabula fix.
kill "$servidor"
servir "$repo" 8765
servidor=$!
apt-get update --error-on=any -qq || fail "apt-get update failed after the repository came back"
apt-cache policy tabula-repositorio | grep "127.0.0.1:8765 $linha/main" >/dev/null ||
    fail "Tabula's lists did not come back with the repository"

# The domain lapses: nothing answers at all.
kill "$servidor"
pacote_simples 3
publicar_seguranca
rodada_diaria 3 "not answering"

echo "PASS: repository published, signed, verified by apt and updated by unattended-upgrades;"
echo "      Debian security fixes still install when Tabula's repository is gone"
