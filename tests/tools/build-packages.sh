#!/bin/bash
# Tests how tools/build-packages.sh starts its container, with a podman stub
# that records its arguments (no container is started):
#
# 1. without TABULA_VLIBRAS_CACHE, nothing about the cache is passed;
# 2. with a cache folder (even a relative path), it is mounted read-only at
#    /cache/vlibras, before the image name, and the variable points there;
# 3. a cache path that is not a folder gives a warning and no mount.
# "A && B || falha" reports when either check fails, which is what is meant.
# shellcheck disable=SC2015
set -uo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
falhou=0
falha() {
    echo "FALHOU: $*"
    falhou=1
}

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
# PATH holds only the stub and dirname, so the script never finds
# dpkg-buildpackage and always takes the container branch.
mkdir -p "$tmp/bin" "$tmp/cache"
ln -s "$(command -v dirname)" "$tmp/bin/dirname"
cat > "$tmp/bin/podman" <<STUB
#!/bin/bash
printf '%s\n' "\$@" > "$tmp/args"
STUB
chmod 755 "$tmp/bin/podman"

construir() { # [TABULA_VLIBRAS_CACHE value]: args in $tmp/args, stderr in $erro
    rm -f "$tmp/args"
    if [ $# -gt 0 ]; then
        erro=$(cd "$tmp" && env -u TABULA_IN_CONTAINER PATH="$tmp/bin" TABULA_VLIBRAS_CACHE="$1" \
            "$ROOT/tools/build-packages.sh" tabula-vlibras 2>&1 >/dev/null)
    else
        erro=$(cd "$tmp" && env -u TABULA_IN_CONTAINER -u TABULA_VLIBRAS_CACHE PATH="$tmp/bin" \
            "$ROOT/tools/build-packages.sh" tabula-vlibras 2>&1 >/dev/null)
    fi
    codigo=$?
}
tem() { grep -qxF -- "$1" "$tmp/args"; }
# Any argument about the cache (the package name also says vlibras).
fala_do_cache() { grep -v '^tabula-vlibras$' "$tmp/args" | grep -qi vlibras; }

construir
[ "$codigo" -eq 0 ] || falha "1: exit $codigo ($erro)"
tem tabula-vlibras || falha "1: the package name did not reach the container"
fala_do_cache && falha "1: cache passed without TABULA_VLIBRAS_CACHE"

construir cache
[ "$codigo" -eq 0 ] || falha "2: exit $codigo ($erro)"
tem "$tmp/cache:/cache/vlibras:ro,z" || falha "2: the cache folder is not mounted read-only"
tem TABULA_VLIBRAS_CACHE=/cache/vlibras || falha "2: TABULA_VLIBRAS_CACHE does not point at the mount"
imagem=$(grep -n '/debian:trixie$' "$tmp/args" | cut -d: -f1)
montagem=$(grep -n ':/cache/vlibras:ro,z$' "$tmp/args" | cut -d: -f1)
[ -n "$imagem" ] && [ -n "$montagem" ] && [ "$montagem" -lt "$imagem" ] || falha "2: the mount comes after the image"

construir "$tmp/nao-existe"
[ "$codigo" -eq 0 ] || falha "3: exit $codigo ($erro)"
fala_do_cache && falha "3: a missing cache was mounted"
[[ "$erro" == *"TABULA_VLIBRAS_CACHE is not a folder"* ]] || falha "3: no warning ($erro)"

if [ "$falhou" -eq 0 ]; then
    echo "PASS: build-packages.sh"
fi
exit "$falhou"
