#!/bin/bash
# Creates the signing key of Tabula's APT repository. Run once, by the
# maintainer, on their own computer:
#
#   tools/criar-chave-apt.sh PASTA
#
# PASTA is a new folder that will hold the key (a GnuPG home). Keep it off the
# internet and back it up: it can make new signing subkeys and revoke them.
#
# The key is an Ed25519 primary key that only certifies (10 years), with an
# Ed25519 signing subkey (3 years). Only the subkey goes to CI. GnuPG asks for
# a passphrase, which protects both.
#
# It writes:
#   packages/tabula-repositorio/files/usr/share/keyrings/tabula-arquivo.asc
#       the public key, shipped to every Tabula computer (commit it);
#   PASTA/subchave-ci.asc
#       the signing subkey only, for the GitHub secret TABULA_APT_SUBCHAVE
#       (the passphrase goes in TABULA_APT_SENHA). Delete it after use.
# and prints the subkey fingerprint for the repository variable TABULA_APT_CHAVE.
# GnuPG also leaves a revocation certificate in PASTA/openpgp-revocs.d.
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/.." && pwd)
pasta=${1:?uso: tools/criar-chave-apt.sh PASTA}
if [ -e "$pasta" ] && [ -n "$(ls -A "$pasta" 2>/dev/null)" ]; then
    # A run cancelled at the passphrase prompt leaves an empty keyring behind;
    # that folder can be used again. One with a secret key is never touched.
    if [ -n "$(gpg --homedir "$pasta" --list-secret-keys --with-colons 2>/dev/null)" ]; then
        echo "erro: $pasta já tem uma chave; escolha outra pasta" >&2
        exit 1
    fi
    gpgconf --homedir "$pasta" --kill gpg-agent 2>/dev/null || true
fi
mkdir -p "$pasta"
chmod 700 "$pasta"
export GNUPGHOME
GNUPGHOME=$(cd "$pasta" && pwd)

uid="Tabula - repositório de pacotes <lucas-arantes@users.noreply.github.com>"
gpg --quick-gen-key "$uid" ed25519 cert 10y
principal=$(gpg --with-colons --list-keys | awk -F: '/^fpr/ { print $10; exit }')
gpg --quick-add-key "$principal" ed25519 sign 3y
subchave=$(gpg --with-colons --list-keys "$principal" | awk -F: '/^fpr/ { n++; if (n == 2) { print $10; exit } }')

publica="$ROOT/packages/tabula-repositorio/files/usr/share/keyrings/tabula-arquivo.asc"
gpg --armor --export "$principal" > "$publica"
gpg --armor --export-secret-subkeys "$subchave!" > "$GNUPGHOME/subchave-ci.asc"

echo
echo "Chave principal: $principal"
echo "Subchave de assinatura (TABULA_APT_CHAVE): $subchave"
echo "Chave pública: $publica"
echo "Subchave para o CI: $GNUPGHOME/subchave-ci.asc"
