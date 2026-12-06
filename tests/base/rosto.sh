#!/bin/sh
# Tests tabula-base's Xsession.d/43tabula-rosto in temporary homes, with a
# fake /etc/skel/.face: Debian's own picture (and its .face.icon link) is
# removed, an older Debian picture is removed by its hash, a picture the
# person chose stays, a .face that is a link stays, an empty home is fine,
# and nothing stops the session (Xsession sources the file with set -e). Needs no root and no desktop-base. Runs in lint.
set -u

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
original=$ROOT/packages/tabula-base/files/etc/X11/Xsession.d/43tabula-rosto
raiz=$(mktemp -d)
trap 'rm -rf "$raiz"' EXIT
export LC_ALL=C.UTF-8

falhou=0
falha() { echo "FALHOU: $*"; falhou=1; }

# The file names /etc/skel/.face; the copy under test names the fake one.
skel=$raiz/skel
mkdir -p "$skel"
printf 'Debian logo\n' >"$skel/.face"
ln -s .face "$skel/.face.icon"
# It also matches older Debian artwork by hash; the copy uses the hash of a
# fake "old artwork" picture instead of trixie's.
antiga=$raiz/antiga.face
printf 'older Debian logo\n' >"$antiga"
hash_real=$(sed -n 's/^tabula_rosto_debian="\([0-9a-f]\{64\}\).*/\1/p' "$original")
[ -n "$hash_real" ] || falha "the file no longer lists Debian's picture hash in tabula_rosto_debian"
hash_antiga=$(sha256sum <"$antiga" | cut -d' ' -f1)
script=$raiz/43tabula-rosto
sed -e "s|/etc/skel/\.face|$skel/.face|g" -e "s|$hash_real|$hash_antiga|" "$original" >"$script"
grep -q "$skel/.face" "$script" || falha "the file no longer names /etc/skel/.face"
grep -q "$hash_antiga" "$script" || falha "the old-artwork hash was not replaced in the copy"

shbin=$(command -v sh)
# novo NOME: a fresh home copied from the fake skel, as useradd -m does.
novo() {
    mkdir -p "$raiz/$1"
    cp -a "$skel/." "$raiz/$1/"
    echo "$raiz/$1"
}
# rodar HOME: sources the file the way Xsession does (sh, set -e).
rodar() {
    HOME=$1 "$shbin" -ec ". '$script'; echo sessao-continua" >"$raiz/saida" 2>&1
    grep -qx sessao-continua "$raiz/saida" || falha "the session stopped with HOME=$1: $(cat "$raiz/saida")"
}

# 1. Debian's picture and its link are removed.
h=$(novo debian)
rodar "$h"
[ ! -e "$h/.face" ] || falha "Debian's ~/.face stayed"
[ ! -L "$h/.face.icon" ] || falha "the .face.icon link stayed"

# 2. A second login with nothing left to do is fine (lab accounts).
rodar "$h"

# 3. A picture the person chose stays, with its link.
h=$(novo propria)
printf 'my picture\n' >"$h/.face"
rodar "$h"
[ -f "$h/.face" ] || falha "the person's own ~/.face was removed"
[ -L "$h/.face.icon" ] || falha "the person's ~/.face.icon was removed"

# 4. A .face that is a link (even to Debian's picture) stays.
h=$raiz/link
mkdir -p "$h"
ln -s "$skel/.face" "$h/.face"
rodar "$h"
[ -L "$h/.face" ] || falha "a ~/.face link was removed"

# 5. Debian's picture with a .face.icon that points elsewhere: only .face goes.
h=$(novo outro-icone)
rm "$h/.face.icon"
printf 'other\n' >"$h/outra.png"
ln -s outra.png "$h/.face.icon"
rodar "$h"
[ ! -e "$h/.face" ] || falha "Debian's ~/.face stayed (case 5)"
[ -L "$h/.face.icon" ] || falha "a ~/.face.icon pointing elsewhere was removed"

# 6. An empty home, and a home that does not exist.
mkdir -p "$raiz/vazia"
rodar "$raiz/vazia"
rodar "$raiz/nao-existe"

# 7. A later desktop-base changed the picture: a home still holding the older
# Debian picture (matched by hash) loses it and its link too.
h=$(novo antiga)
cp "$antiga" "$h/.face"
printf 'new Debian logo\n' >"$raiz/nova.face"
cp "$skel/.face" "$raiz/skel.face"
cp "$raiz/nova.face" "$skel/.face"
rodar "$h"
[ ! -e "$h/.face" ] || falha "the older Debian ~/.face stayed"
[ ! -L "$h/.face.icon" ] || falha "the .face.icon link stayed (older picture)"
cp "$raiz/skel.face" "$skel/.face"

# 8. The variable does not leak into the session.
HOME=$raiz/vazia "$shbin" -ec ". '$script'; [ -z \"\${tabula_rosto_debian+x}\" ]" ||
    falha "tabula_rosto_debian is left set in the session"

# 9. No /etc/skel/.face at all (a later desktop-base without it).
rm -f "$skel/.face" "$skel/.face.icon"
h=$raiz/sem-skel
mkdir -p "$h"
printf 'Debian logo\n' >"$h/.face"
rodar "$h"
[ -f "$h/.face" ] || falha "the .face was removed with no /etc/skel/.face to compare"

[ "$falhou" -eq 0 ] && echo "rosto: ok"
exit "$falhou"
