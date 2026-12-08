#!/bin/bash
# Builds the Tabula ISO with live-build, using the packages in out/debs/
# (run tools/build-packages.sh first). live-build needs root, so this runs
# as root on Debian 13, or in a privileged debian:trixie container started
# with sudo podman or docker.
#
# Usage: sudo tools/build-iso.sh
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/.." && pwd)
OUT="$ROOT/out"
WORK=${TABULA_ISO_WORK:-$ROOT/build/iso}
IMAGE=${TABULA_DEBIAN_IMAGE:-docker.io/library/debian:trixie}

on_trixie() {
    [ -r /etc/os-release ] && . /etc/os-release && [ "${VERSION_CODENAME:-}" = trixie ]
}

# SemVer with build metadata, e.g. 0.2.0-alpha.1+git.abc1234 (see tools/versao.py).
if [ -z "${TABULA_VERSAO:-}" ]; then
    TABULA_VERSAO=$(python3 "$ROOT/tools/versao.py" --build 2>/dev/null || cat "$ROOT/VERSION")
fi
export TABULA_VERSAO

if ! on_trixie && [ -z "${TABULA_IN_CONTAINER:-}" ]; then
    engine=$(command -v podman || command -v docker || true)
    if [ -z "$engine" ]; then
        echo "error: this needs Debian 13, or podman/docker to run a Debian container" >&2
        exit 1
    fi
    # Host networking: rootful container bridges often cannot reach the
    # network through the host firewall, and the build needs only downloads.
    exec "$engine" run --rm --privileged --network host -v "$ROOT:/src:z" -w /src \
        -e TABULA_IN_CONTAINER=1 -e TABULA_ISO_WORK=/src/build/iso -e TABULA_VERSAO \
        "$IMAGE" /src/tools/build-iso.sh "$@"
fi

if [ "$(id -u)" -ne 0 ]; then
    echo "error: live-build needs root; run with sudo" >&2
    exit 1
fi

if ! ls "$OUT"/debs/*.deb >/dev/null 2>&1; then
    echo "error: no packages in out/debs; run tools/build-packages.sh first" >&2
    exit 1
fi

if ! command -v lb >/dev/null 2>&1 || ! command -v apt-ftparchive >/dev/null 2>&1; then
    export DEBIAN_FRONTEND=noninteractive
    apt-get update -qq
    # apt-utils indexes our own .deb files (config/packages.chroot).
    apt-get install -y -qq --no-install-recommends live-build apt-utils >/dev/null
fi

# Keep live-build's package cache between builds; replace everything else.
mkdir -p "$WORK"
cd "$WORK"
lb clean --binary >/dev/null 2>&1 || true
lb clean >/dev/null 2>&1 || true
rm -rf auto config
cp -a "$ROOT/iso/auto" "$ROOT/iso/config" .
# The exact build (e.g. 0.3.0-alpha.2+git.abc1234) goes into the image, and from there into
# installed systems: the installer (unpackfs) and tabula-instalar-lab (rsync) copy the live
# system. The Central's problem report and the os-release generator read this one line.
# Every folder gets its mode explicitly: live-build copies includes.chroot over the
# chroot's /etc with its permissions, whatever umask this runs under.
install -d -m 0755 config/includes.chroot config/includes.chroot/etc config/includes.chroot/etc/tabula
printf 'VERSAO=%s\n' "$TABULA_VERSAO" > config/includes.chroot/etc/tabula/imagem
chmod 0644 config/includes.chroot/etc/tabula/imagem
mkdir -p config/packages.chroot
# live-build installs every package in packages.chroot. The tabula-extras-*
# groups are optional downloads from Tabula's repository (tabula-conteudo),
# not part of the image.
for deb in "$OUT"/debs/*.deb; do
    case "$(basename "$deb")" in tabula-extras-*) continue ;; esac
    cp "$deb" config/packages.chroot/
done

echo "==> Tabula $TABULA_VERSAO"
lb config
if ! lb build; then
    echo "error: live-build failed; see build/iso/build.log" >&2
    exit 1
fi

iso=
for f in "$WORK"/*.iso; do
    [ -e "$f" ] && iso=$f
done
if [ -z "$iso" ]; then
    echo "error: live-build made no ISO; see build/iso/build.log" >&2
    exit 1
fi
mkdir -p "$OUT"
mv "$iso" "$OUT/"
(cd "$OUT" && sha256sum -- "$(basename "$iso")" > SHA256SUMS)
echo "==> $OUT/$(basename "$iso")"
