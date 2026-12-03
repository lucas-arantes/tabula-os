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

if ! on_trixie && [ -z "${TABULA_IN_CONTAINER:-}" ]; then
    engine=$(command -v podman || command -v docker || true)
    if [ -z "$engine" ]; then
        echo "error: this needs Debian 13, or podman/docker to run a Debian container" >&2
        exit 1
    fi
    exec "$engine" run --rm --privileged -v "$ROOT:/src:z" -w /src \
        -e TABULA_IN_CONTAINER=1 -e TABULA_ISO_WORK=/src/build/iso \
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

if ! command -v lb >/dev/null 2>&1; then
    export DEBIAN_FRONTEND=noninteractive
    apt-get update -qq
    apt-get install -y -qq --no-install-recommends live-build >/dev/null
fi

# Keep live-build's package cache between builds; replace everything else.
mkdir -p "$WORK"
cd "$WORK"
lb clean --binary >/dev/null 2>&1 || true
lb clean >/dev/null 2>&1 || true
rm -rf auto config
cp -a "$ROOT/iso/auto" "$ROOT/iso/config" .
mkdir -p config/packages.chroot
cp "$OUT"/debs/*.deb config/packages.chroot/

lb config
lb build

iso=
for f in "$WORK"/*.iso; do iso=$f; done
[ -n "$iso" ] || { echo "error: live-build made no ISO; see $WORK/build.log" >&2; exit 1; }
mkdir -p "$OUT"
mv "$iso" "$OUT/"
(cd "$OUT" && sha256sum ./*.iso > SHA256SUMS)
echo "==> $OUT/$(basename "$iso")"
