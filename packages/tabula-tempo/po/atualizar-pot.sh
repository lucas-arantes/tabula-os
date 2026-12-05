#!/bin/sh
# Copies timekpr.pot from Debian's timekpr-next source package into this folder
# and merges it into pt_BR.po. Run by hand when trixie's timekpr-next changes.
# Needs podman or docker and internet.
set -eu
versao=${1:-0.5.4-3}
pasta=$(cd "$(dirname "$0")" && pwd)
motor=$(command -v podman || command -v docker) || { echo "precisa de podman ou docker" >&2; exit 1; }
"$motor" run --rm -v "$pasta:/saida" debian:trixie sh -ec "
    sed -i 's/^Types: deb\$/Types: deb deb-src/' /etc/apt/sources.list.d/debian.sources
    apt-get update -qq && apt-get install -y -qq dpkg-dev >/dev/null
    cd /tmp && apt-get source -qq timekpr-next=$versao
    cp timekpr-next-*/resource/locale/timekpr.pot /saida/timekpr.pot"
msgmerge --update --no-fuzzy-matching --backup=none "$pasta/pt_BR.po" "$pasta/timekpr.pot"
