#!/bin/bash
# Adds Tabula's .deb packages to the APT repository and signs it.
#
#   tools/publicar-apt.sh REPOSITORIO [PACOTES]
#
# REPOSITORIO is a checkout of lucas-arantes/tabula-apt, the repository
# served at apt.tabula-os.org. PACOTES defaults to out/debs. Each release line
# (major.minor from VERSION, e.g. 0.3) is its own suite, so computers on 0.3
# get 0.3 fixes and move to 0.4 only when someone chooses to.
#
# Signing: TABULA_APT_CHAVE is the fingerprint of the signing (sub)key, which
# must be in the GnuPG home in GNUPGHOME (or ~/.gnupg); TABULA_APT_SENHA is
# its passphrase, if it has one (CI). Needs apt-ftparchive (apt-utils) and gpg.
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/.." && pwd)
repo=${1:?uso: tools/publicar-apt.sh REPOSITORIO [PACOTES]}
debs=${2:-$ROOT/out/debs}
# The script works inside the repository checkout, so a relative PACOTES must
# be resolved first, or it would point inside tabula-apt and find nothing.
[ -d "$debs" ] || { echo "erro: pasta de pacotes não encontrada: $debs" >&2; exit 1; }
debs=$(cd "$debs" && pwd)
chave=${TABULA_APT_CHAVE:?defina TABULA_APT_CHAVE com a impressão digital da chave de assinatura}

linha=$(python3 "$ROOT/tools/versao.py" --linha)
pool="pool/main/$linha"
dist="dists/$linha"

cd "$repo"
mkdir -p "$pool" "$dist/main/binary-amd64"

# A published version never changes: the same file name must have the same
# contents, or computers that already installed it would see a different
# package under the same version.
shopt -s nullglob
novos=0
for deb in "$debs"/*.deb; do
    nome=$(basename "$deb")
    if [ -e "$pool/$nome" ]; then
        if ! cmp -s "$deb" "$pool/$nome"; then
            echo "erro: $nome já foi publicado com outro conteúdo; aumente a versão" >&2
            exit 1
        fi
        continue
    fi
    cp "$deb" "$pool/$nome"
    novos=$((novos + 1))
done
echo "$novos pacote(s) novo(s) em $pool"

apt-ftparchive packages "$pool" > "$dist/main/binary-amd64/Packages"
gzip -9nkf "$dist/main/binary-amd64/Packages"
xz -kf "$dist/main/binary-amd64/Packages"

# The Release file lists the checksums of the indexes; build it outside the
# suite so the old Release files and the one being written are not listed.
rm -f "$dist/Release" "$dist/InRelease" "$dist/Release.gpg"
release=$(mktemp)
trap 'rm -f "$release"' EXIT
apt-ftparchive \
    -o APT::FTPArchive::Release::Origin=Tabula \
    -o APT::FTPArchive::Release::Label=Tabula \
    -o APT::FTPArchive::Release::Suite="$linha" \
    -o APT::FTPArchive::Release::Codename="$linha" \
    -o APT::FTPArchive::Release::Architectures=amd64 \
    -o APT::FTPArchive::Release::Components=main \
    -o APT::FTPArchive::Release::Description="Tabula $linha" \
    release "$dist" > "$release"
cp "$release" "$dist/Release"

assinar() {
    if [ -n "${TABULA_APT_SENHA:-}" ]; then
        gpg --batch --yes --pinentry-mode loopback --passphrase-fd 3 --local-user "$chave!" "$@" \
            3<<<"$TABULA_APT_SENHA"
    else
        gpg --batch --yes --local-user "$chave!" "$@"
    fi
}
assinar --clearsign -o "$dist/InRelease" "$dist/Release"
assinar --armor --detach-sign -o "$dist/Release.gpg" "$dist/Release"

# Pages serves the files as they are; no Jekyll processing.
touch .nojekyll
echo "pronto: $dist assinado com $chave"
