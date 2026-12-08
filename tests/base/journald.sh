#!/bin/bash
# Tests tabula-base's journald drop-in in a debian:trixie container (CI, or
# tests/base/journald.sh --container):
#
# 1. installed in /usr/lib/systemd/journald.conf.d, it sets the effective
#    SyncIntervalSec to 15s;
# 2. journald reads it without a warning about it (an unknown key or a bad
#    value would be ignored with only a warning);
# 3. the negative control: the same file with the key misspelled leaves the
#    default in effect, and journald warns about it.
set -uo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
if [ "${1:-}" = --container ]; then
    engine=$(command -v podman || command -v docker)
    exec "$engine" run --rm -v "$ROOT:/src:z" -w /src docker.io/library/debian:trixie tests/base/journald.sh
fi
[ -f /.dockerenv ] || [ -f /run/.containerenv ] || [ "${TABULA_IN_CONTAINER:-}" = 1 ] ||
    { echo "rode num contêiner: tests/base/journald.sh --container" >&2; exit 1; }
[ "$(id -u)" -eq 0 ] || { echo "precisa de root" >&2; exit 1; }

export LC_ALL=C.UTF-8
falhou=0
step() { echo "==> $*"; }
falha() {
    echo "FALHOU: $*"
    falhou=1
}

ARQUIVO=usr/lib/systemd/journald.conf.d/60-tabula.conf
CONF=$ROOT/packages/tabula-base/files/$ARQUIVO

step "setup"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq --no-install-recommends systemd >/dev/null || { echo "apt-get falhou" >&2; exit 1; }
[ -f "$CONF" ] || { echo "FALHOU: $CONF não existe"; exit 1; }
install -D -m 644 "$CONF" "/$ARQUIVO"

# efetivo: the last SyncIntervalSec= journald would read, or nothing.
efetivo() {
    systemd-analyze cat-config systemd/journald.conf | sed -n 's/^SyncIntervalSec=//p' | tail -n 1
}
# avisos: what journald, started on its own for 2 s, says about the drop-in.
avisos() {
    mkdir -p /run/systemd/journal
    SYSTEMD_LOG_LEVEL=debug SYSTEMD_LOG_TARGET=console timeout 2 /usr/lib/systemd/systemd-journald 2>&1 |
        grep -F 60-tabula.conf
}

step "1. o SyncIntervalSec efetivo é o da Tabula"
valor=$(efetivo)
[ "$valor" = 15s ] || falha "SyncIntervalSec efetivo é '${valor:-5m (padrão)}', esperado 15s"

step "2. o journald lê o arquivo sem avisos"
saida=$(avisos)
[ -z "$saida" ] || falha "o journald reclamou do arquivo da Tabula: $saida"

step "3. controle: com a chave escrita errado, o journald avisa"
sed 's/^SyncIntervalSec=/SyncIntervalSecs=/' "$CONF" > "/$ARQUIVO"
valor=$(efetivo)
[ -z "$valor" ] || falha "controle: com a chave errada, SyncIntervalSec ainda é '$valor'"
saida=$(avisos)
grep -q "Unknown key" <<<"$saida" ||
    falha "controle: o journald não avisou da chave errada (saída: ${saida:-nada})"
install -m 644 "$CONF" "/$ARQUIVO"

[ "$falhou" -eq 0 ] && echo "TUDO OK"
exit $falhou
