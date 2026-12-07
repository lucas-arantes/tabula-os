#!/bin/bash
# Tests the pt_BR file type descriptions tabula-base adds
# (packages/tabula-base/tools/tipos-pt-br.py) as root in a debian:trixie
# container (CI, or tests/base/tipos-de-arquivo.sh --container):
#
# 1. the negative control: with Debian's files alone, a pt_BR session gets
#    "Folder" for a folder (Thunar's status bar) and the Portugal text for a
#    zip file;
# 2. with the file the package builds, GLib gives the Brazilian text, the
#    English one stays for other languages, and the types keep their file
#    names and parents.
set -uo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
if [ "${1:-}" = --container ]; then
    engine=$(command -v podman || command -v docker)
    exec "$engine" run --rm -v "$ROOT:/src:z" -w /src docker.io/library/debian:trixie tests/base/tipos-de-arquivo.sh
fi
[ -f /.dockerenv ] || [ -f /run/.containerenv ] || [ "${TABULA_IN_CONTAINER:-}" = 1 ] ||
    { echo "rode num contêiner: tests/base/tipos-de-arquivo.sh --container" >&2; exit 1; }
[ "$(id -u)" -eq 0 ] || { echo "precisa de root" >&2; exit 1; }

export LC_ALL=C.UTF-8
falhou=0
step() { echo "==> $*"; }
falha() {
    echo "FALHOU: $*"
    falhou=1
}

step "setup"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq --no-install-recommends shared-mime-info python3 python3-gi gir1.2-glib-2.0 locales >/dev/null ||
    { echo "apt-get falhou" >&2; exit 1; }
localedef -i pt_BR -f UTF-8 pt_BR.UTF-8 || { echo "localedef falhou" >&2; exit 1; }

# descricao língua tipo: the description GLib gives in that language.
descricao() {
    LC_ALL=$1 LANG=$1 python3 -c 'import sys
from gi.repository import Gio
print(Gio.content_type_get_description(sys.argv[1]))' "$2"
}
confere() { # língua tipo esperado
    obtido=$(descricao "$1" "$2")
    echo "$1 $2: $obtido"
    [ "$obtido" = "$3" ] || falha "$2 em $1: \"$obtido\", e não \"$3\""
}

step "1. sem o arquivo do Tabula"
confere pt_BR.UTF-8 inode/directory Folder
confere pt_BR.UTF-8 application/zip "arquivo Zip"

step "2. com o arquivo do Tabula"
python3 -I "$ROOT/packages/tabula-base/tools/tipos-pt-br.py" /usr/share/mime/packages/freedesktop.org.xml \
    /usr/share/mime/packages/tabula-pt-br.xml || falha "tipos-pt-br.py"
update-mime-database /usr/share/mime
confere pt_BR.UTF-8 inode/directory Pasta
confere pt_BR.UTF-8 application/zip "Pacote Zip"
confere pt_BR.UTF-8 text/plain "Documento de texto simples"
confere C.UTF-8 inode/directory Folder
python3 - <<'PY' || falha "tipos mudaram além da descrição"
from gi.repository import Gio

tipo, _ = Gio.content_type_guess("trabalho.odt", None)
assert tipo == "application/vnd.oasis.opendocument.text", tipo
assert Gio.content_type_is_a("text/x-python", "text/plain")
assert Gio.content_type_get_generic_icon_name("inode/directory") == "folder"
PY

[ $falhou = 0 ] && echo "TUDO OK"
exit $falhou
