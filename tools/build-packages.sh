#!/bin/bash
# Builds the Debian packages under packages/ and puts the .deb files in
# out/debs/. Runs directly on Debian 13, or inside a debian:trixie container
# (podman or docker) on any other host.
#
# Usage: tools/build-packages.sh [package-dir-name ...]
# TABULA_VLIBRAS_CACHE: a folder that holds the VLibras add-on, so the
# tabula-vlibras build copies it instead of downloading it (also in a container).
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/.." && pwd)
OUT="$ROOT/out/debs"
IMAGE=${TABULA_DEBIAN_IMAGE:-docker.io/library/debian:trixie}

if ! command -v dpkg-buildpackage >/dev/null 2>&1 && [ -z "${TABULA_IN_CONTAINER:-}" ]; then
    engine=$(command -v podman || command -v docker || true)
    if [ -z "$engine" ]; then
        echo "error: this needs Debian 13, or podman/docker to run a Debian container" >&2
        exit 1
    fi
    # A VLibras cache folder (see packages/tabula-vlibras/obter-vlibras) goes
    # in read-only, so the container does not download the add-on again.
    cache=()
    if [ -n "${TABULA_VLIBRAS_CACHE:-}" ]; then
        if [ -d "$TABULA_VLIBRAS_CACHE" ]; then
            cache=(-v "$(cd "$TABULA_VLIBRAS_CACHE" && pwd):/cache/vlibras:ro,z"
                -e TABULA_VLIBRAS_CACHE=/cache/vlibras)
        else
            echo "warning: TABULA_VLIBRAS_CACHE is not a folder ($TABULA_VLIBRAS_CACHE); VLibras will be downloaded" >&2
        fi
    fi
    exec "$engine" run --rm -v "$ROOT:/src:z" -w /src -e TABULA_IN_CONTAINER=1 ${cache[@]+"${cache[@]}"} \
        "$IMAGE" /src/tools/build-packages.sh "$@"
fi

if [ -n "${TABULA_IN_CONTAINER:-}" ]; then
    export DEBIAN_FRONTEND=noninteractive
    apt-get update -qq
    apt-get install -y -qq --no-install-recommends \
        build-essential debhelper devscripts equivs lintian >/dev/null
fi

pkgs=("$@")
if [ ${#pkgs[@]} -eq 0 ]; then
    for d in "$ROOT"/packages/*/; do
        [ -f "$d/debian/control" ] || continue
        pkgs+=("$(basename "$d")")
    done
fi

mkdir -p "$OUT"
for p in "${pkgs[@]}"; do
    rm -f "$OUT/${p}"_*.deb
done

for p in "${pkgs[@]}"; do
    echo "==> $p"
    work=$(mktemp -d)
    cp -a "$ROOT/packages/$p" "$work/$p"
    # Packages built from the design files (tabula-tema) find them here.
    cp -a "$ROOT/design" "$work/$p/design"
    if [ -n "${TABULA_IN_CONTAINER:-}" ]; then
        (cd "$work/$p" && mk-build-deps --install --remove \
            --tool 'apt-get -y -qq --no-install-recommends' debian/control >/dev/null)
    fi
    if ! (cd "$work/$p" && dpkg-buildpackage -b -us -uc >"$work/build.log" 2>&1); then
        cat "$work/build.log"
        exit 1
    fi
    mv "$work"/*.deb "$OUT"/
    rm -rf "$work"
done

if command -v lintian >/dev/null 2>&1; then
    echo "==> lintian"
    lintian --fail-on error --suppress-tags-from-file "$ROOT/tools/lintian-suppress" "$OUT"/*.deb
fi

ls -1 "$OUT"
