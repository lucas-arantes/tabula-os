#!/bin/bash
# Tests what tools/build-iso.sh puts in the image besides the packages, with a
# stub live-build (no image is built, nothing needs root):
#
# 1. /etc/tabula/imagem holds the exact build, VERSAO=<version with +git>,
#    which the Central's problem report and the os-release generator read;
# 2. it and its folders are readable by everyone, even under umask 077: the
#    Central runs as the adult, and live-build copies the folders' modes onto
#    the chroot's /etc.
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
# A copy of the repository's parts the script uses, so it finds a package in out/debs.
mkdir -p "$tmp/repo/tools" "$tmp/repo/iso" "$tmp/repo/out/debs" "$tmp/bin"
cp "$ROOT/tools/build-iso.sh" "$tmp/repo/tools/"
cp -a "$ROOT/iso/auto" "$ROOT/iso/config" "$tmp/repo/iso/"
: > "$tmp/repo/out/debs/tabula-base_0.3.0~alpha.2_all.deb"

# id says root; lb records what the image would get and leaves an ISO.
printf '#!/bin/sh\necho 0\n' > "$tmp/bin/id"
printf '#!/bin/sh\nexit 0\n' > "$tmp/bin/apt-ftparchive"
cat > "$tmp/bin/lb" <<STUB
#!/bin/sh
[ "\$1" = build ] || exit 0
cp config/includes.chroot/etc/tabula/imagem "$tmp/imagem"
stat -c '%a %n' config/includes.chroot config/includes.chroot/etc config/includes.chroot/etc/tabula \
    config/includes.chroot/etc/tabula/imagem > "$tmp/modos"
: > live-image-amd64.hybrid.iso
STUB
chmod 755 "$tmp/bin/"*

saida=$(umask 077 && env TABULA_IN_CONTAINER=1 TABULA_ISO_WORK="$tmp/work" \
    TABULA_VERSAO=0.3.0-alpha.2+git.abc1234 PATH="$tmp/bin:$PATH" "$tmp/repo/tools/build-iso.sh" 2>&1)
codigo=$?
[ "$codigo" -eq 0 ] || falha "exit $codigo ($saida)"

[ "$(cat "$tmp/imagem" 2>/dev/null)" = "VERSAO=0.3.0-alpha.2+git.abc1234" ] ||
    falha "1: /etc/tabula/imagem is \"$(cat "$tmp/imagem" 2>/dev/null)\""
esperado="755 config/includes.chroot
755 config/includes.chroot/etc
755 config/includes.chroot/etc/tabula
644 config/includes.chroot/etc/tabula/imagem"
[ "$(cat "$tmp/modos" 2>/dev/null)" = "$esperado" ] || falha "2: modes $(cat "$tmp/modos" 2>/dev/null)"
[ -f "$tmp/repo/out/live-image-amd64.hybrid.iso" ] || falha "the ISO did not reach out/"

if [ "$falhou" -eq 0 ]; then
    echo "PASS: build-iso.sh"
fi
exit "$falhou"
