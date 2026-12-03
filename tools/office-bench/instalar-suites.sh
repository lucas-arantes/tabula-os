#!/bin/bash
# Installs both office suites on a Tabula test computer for the benchmark:
# LibreOffice from Debian, and OnlyOffice Desktop Editors from OnlyOffice's
# official repository. Set ONLYOFFICE_VERSION to pin a version; the
# installed version is printed at the end so it can go into the results.
set -euo pipefail

KEYRING=/usr/share/keyrings/onlyoffice.gpg
LIST=/etc/apt/sources.list.d/onlyoffice.list

sudo apt-get update
sudo apt-get install -y curl gpg xdotool strace imagemagick \
    libreoffice-writer libreoffice-calc libreoffice-impress libreoffice-gtk3 libreoffice-l10n-pt-br

curl -fsSL https://download.onlyoffice.com/GPG-KEY-ONLYOFFICE | gpg --dearmor | sudo tee "$KEYRING" >/dev/null
echo "Check this fingerprint against OnlyOffice's documentation before going on:"
gpg --show-keys --with-fingerprint "$KEYRING"
echo "deb [signed-by=$KEYRING] https://download.onlyoffice.com/repo/debian squeeze main" | sudo tee "$LIST" >/dev/null
sudo apt-get update

if [ -n "${ONLYOFFICE_VERSION:-}" ]; then
    sudo apt-get install -y "onlyoffice-desktopeditors=$ONLYOFFICE_VERSION"
else
    sudo apt-get install -y onlyoffice-desktopeditors
fi

echo
dpkg-query -W -f='${Package} ${Version}\n' onlyoffice-desktopeditors libreoffice-writer
