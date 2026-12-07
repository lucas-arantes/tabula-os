#!/bin/bash
# Tests tabula-conteudo with Debian's real kiwix-tools and a real (small) ZIM,
# in a debian:trixie container (CI, or tests/conteudo/conteudo.sh --container):
#
# 1. "instalar" downloads the title from a local server standing in for
#    Kiwix's, checks it, builds the kiwix-serve library and writes the menu
#    entry's opener;
# 2. kiwix-serve, started with the service's own command line, serves it on
#    127.0.0.1:8099 under the address the opener uses (the id, not the
#    edition);
# 3. "listar --json" reports it installed;
# 4. "remover" takes the file, the library and the opener away.
#
# The ZIM is Kiwix's Portuguese chemistry selection (about 7 MB), checked
# against the sha256 Kiwix publishes.
set -uo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
if [ "${1:-}" = --container ]; then
    engine=$(command -v podman || command -v docker)
    exec "$engine" run --rm -v "$ROOT:/src:z" -w /src docker.io/library/debian:trixie tests/conteudo/conteudo.sh
fi
[ -f /.dockerenv ] || [ -f /run/.containerenv ] || [ "${TABULA_IN_CONTAINER:-}" = 1 ] ||
    { echo "rode num contêiner: tests/conteudo/conteudo.sh --container" >&2; exit 1; }
[ "$(id -u)" -eq 0 ] || { echo "precisa de root" >&2; exit 1; }

export LC_ALL=C.UTF-8
falhou=0
step() { echo "==> $*"; }
falha() {
    echo "FALHOU: $*"
    falhou=1
}

PKG=$ROOT/packages/tabula-conteudo/files
FAMILIA=wikipedia_pt_chemistry_mini
ARQUIVO=${FAMILIA}_2026-10.zim

step "preparando"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq >/dev/null
apt-get install -y -qq --no-install-recommends kiwix-tools python3 curl ca-certificates >/dev/null ||
    { echo "apt falhou"; exit 1; }
falso=$(mktemp -d)
mkdir -p "$falso/wikipedia"
curl -fsSL -o "$falso/wikipedia/$ARQUIVO" "https://download.kiwix.org/zim/wikipedia/$ARQUIVO" ||
    { echo "download do ZIM de teste falhou"; exit 1; }
soma=$(curl -fsSL "https://download.kiwix.org/zim/wikipedia/$ARQUIVO.sha256" | cut -d' ' -f1)
[ "$(sha256sum "$falso/wikipedia/$ARQUIVO" | cut -d' ' -f1)" = "$soma" ] || { echo "ZIM de teste corrompido"; exit 1; }
tamanho=$(stat -c %s "$falso/wikipedia/$ARQUIVO")
(cd "$falso" && exec python3 -m http.server 8098 --bind 127.0.0.1 >/dev/null 2>&1) &
servidor=$!
cat > /tmp/catalogo.json <<JSON
{"itens": [{"id": "wikipedia", "tipo": "zim", "nome": "Teste", "descricao": "Teste",
  "familia": "$FAMILIA", "pasta": "wikipedia", "arquivo": "$ARQUIVO", "sha256": "$soma",
  "tamanho": $tamanho, "licenca": "CC BY-SA 4.0", "perfis": ["fundamental"]}]}
JSON
export TABULA_CONTEUDO_CATALOGO=/tmp/catalogo.json TABULA_CONTEUDO_KIWIX=http://127.0.0.1:8098
for _ in $(seq 20); do curl -fs -o /dev/null http://127.0.0.1:8098/ && break; sleep 0.5; done

step "1. instalar"
(umask 002 && "$PKG/usr/sbin/tabula-conteudo" instalar wikipedia > /tmp/progresso) || falha "instalar"
tail -n 1 /tmp/progresso | grep -q '"pronto"' || falha "o progresso não termina em pronto"
[ -f /var/lib/tabula/conteudo/zim/wikipedia.zim ] || falha "o arquivo não ficou em zim/"
[ -s /var/lib/tabula/conteudo/biblioteca.xml ] || falha "biblioteca.xml vazia"
# Run with the loose umask pkexec can pass on: nothing may be group-writable.
gravaveis=$(find /var/lib/tabula/conteudo -perm -g+w)
[ -z "$gravaveis" ] || falha "arquivos gravaveis pelo grupo: $gravaveis"
abridor=/var/lib/tabula/conteudo/abrir/wikipedia
[ -x "$abridor" ] || falha "o abridor do menu não foi criado"
grep -q "xdg-open http://127.0.0.1:8099/content/wikipedia\$" "$abridor" || falha "o abridor aponta para outro endereço"
# The menu entry's TryExec is this opener.
grep -qx "TryExec=$abridor" "$PKG/usr/share/applications/tabula-conteudo-wikipedia.desktop" ||
    falha "o TryExec da entrada do menu não é o abridor"

step "2. kiwix-serve com a linha do serviço"
# This test runs kiwix-serve outside systemd's sandbox: the unit must still let
# it list the network addresses it checks --address against.
grep -qx 'RestrictAddressFamilies=.*AF_NETLINK.*' "$PKG/usr/lib/systemd/system/tabula-conteudo.service" ||
    falha "o serviço não permite AF_NETLINK, e o kiwix-serve não começa"
comando=$(sed -n 's/^ExecStart=//p' "$PKG/usr/lib/systemd/system/tabula-conteudo.service")
useradd -r kiwixteste
# shellcheck disable=SC2086 # the service's command line, word by word
runuser -u kiwixteste -- $comando >/tmp/kiwix.log 2>&1 &
kiwix=$!
codigo=000
for _ in $(seq 40); do
    codigo=$(curl -s -o /tmp/pagina -w '%{http_code}' -L "http://127.0.0.1:8099/content/wikipedia")
    [ "$codigo" = 200 ] && break
    sleep 0.5
done
[ "$codigo" = 200 ] || { falha "kiwix-serve respondeu $codigo"; cat /tmp/kiwix.log; }
grep -qi '<html' /tmp/pagina || falha "kiwix-serve não devolveu uma página"
codigo=$(curl -s -o /dev/null -w '%{http_code}' --connect-timeout 2 "http://$(hostname -I 2>/dev/null | cut -d' ' -f1):8099/" || true)
case "$codigo" in 000 | "") ;; *) falha "kiwix-serve responde fora do 127.0.0.1 ($codigo)" ;; esac
kill "$kiwix" 2>/dev/null

step "3. listar"
"$PKG/usr/sbin/tabula-conteudo" listar --json | python3 -c '
import json, sys
itens = {i["id"]: i for i in json.load(sys.stdin)}
sys.exit(0 if itens["wikipedia"]["instalado"] else 1)' || falha "listar não mostra a Wikipédia instalada"

step "4. remover"
"$PKG/usr/sbin/tabula-conteudo" remover wikipedia >/dev/null || falha "remover"
for f in zim/wikipedia.zim biblioteca.xml abrir/wikipedia; do
    [ -e "/var/lib/tabula/conteudo/$f" ] && falha "remover deixou $f"
done

kill "$servidor" 2>/dev/null
[ "$falhou" -eq 0 ] && echo "conteudo: ok"
exit "$falhou"
