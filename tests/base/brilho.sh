#!/bin/bash
# Tests that the brightness keys never turn the backlight fully off, as root
# in a debian:trixie container (CI, or tests/base/brilho.sh --container).
# xfce4-power-manager 4.20 lowers the brightness one step per key press down
# to 0; tabula-base diverts its brightness helper to a copy with a floor:
#
# 1. the copy never sets less than a tenth of the maximum (at least 1), and
#    passes every other call, and anything it cannot read, on as it came;
# 2. the udev rule that gives systemd-backlight the same floor at boot passes
#    udevadm verify (and the spelling with a single "%" does not);
# 3. preinst and postrm, run by hand: the diversion comes on install and
#    upgrade, and goes on remove, when an upgrade from a version without it
#    fails (abort-upgrade) and when going back to such a version (upgrade),
#    giving xfce4-power-manager its helper back;
# 4. the same with the real dpkg: an upgrade that fails while unpacking
#    leaves xfce4-power-manager's helper in place, and the next one works;
#    going back to 0.3.0~alpha.1 leaves no diversion and says how to get the
#    helper back, which reinstalling xfce4-power-manager does.
set -uo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
if [ "${1:-}" = --container ]; then
    engine=$(command -v podman || command -v docker)
    exec "$engine" run --rm -v "$ROOT:/src:z" -w /src docker.io/library/debian:trixie tests/base/brilho.sh
fi
[ -f /.dockerenv ] || [ -f /run/.containerenv ] || [ "${TABULA_IN_CONTAINER:-}" = 1 ] ||
    { echo "rode num contêiner: tests/base/brilho.sh --container" >&2; exit 1; }
[ "$(id -u)" -eq 0 ] || { echo "precisa de root" >&2; exit 1; }

export LC_ALL=C.UTF-8
falhou=0
step() { echo "==> $*"; }
falha() {
    echo "FALHOU: $*"
    falhou=1
}
confere() { # descrição obtido esperado
    if [ "$2" = "$3" ]; then echo "ok: $1"; else falha "$1: esperava '$3', veio '$2'"; fi
}

BASE=$ROOT/packages/tabula-base
AJUDANTE=/usr/sbin/xfpm-power-backlight-helper
REGRA=$BASE/files/usr/lib/udev/rules.d/70-tabula-brilho.rules
TMP=$(mktemp -d)

step "preparando"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq --no-install-recommends udev >/dev/null || { echo "apt-get falhou" >&2; exit 1; }

# Stands in for xfce4-power-manager's helper: answers the maximum from
# $MAXIMO (fails with MAXIMO=falha) and prints the arguments of every other call.
cat > "$TMP/falso" <<'EOF'
#!/bin/sh
if [ "$*" = --get-max-brightness ]; then
    [ "$MAXIMO" != falha ] || exit 1
    echo "$MAXIMO"
else
    echo "$*"
fi
EOF
chmod 0755 "$TMP/falso"

step "1. o piso de um décimo do máximo"
[ -x "$BASE/files$AJUDANTE" ] || falha "$AJUDANTE não é executável no pacote"
install -m 0755 "$BASE/files$AJUDANTE" "$AJUDANTE"
install -m 0755 "$TMP/falso" "$AJUDANTE.orig"
piso() { # máximo esperado argumentos...
    local maximo=$1 esperado=$2
    shift 2
    confere "máximo $maximo, $*" "$(MAXIMO=$maximo "$AJUDANTE" "$@")" "$esperado"
}
# Dell Latitude 5590: intel_backlight, maximum 7500, steps of 750.
piso 7500 "--set-brightness 750" --set-brightness 0
piso 7500 "--set-brightness 750" --set-brightness 749
piso 7500 "--set-brightness 750" --set-brightness 750
piso 7500 "--set-brightness 1500" --set-brightness 1500
piso 7500 "--set-brightness 7500" --set-brightness 7500
piso 7500 "--set-brightness 750" --set-brightness=0
piso 7500 "--set-brightness 750" --set-brightness -5
# Few levels (ACPI video): the floor is still at least 1.
piso 7 "--set-brightness 1" --set-brightness 0
piso 15 "--set-brightness 1" --set-brightness 0
# Everything else goes to the real helper as it came.
piso 7500 "--get-brightness" --get-brightness
piso 7500 7500 --get-max-brightness
piso 7500 "--set-brightness-switch 0" --set-brightness-switch 0
piso 7500 "--set-brightness 0 1" --set-brightness 0 1
piso 7500 "--set-brightness 0x10" --set-brightness 0x10
piso 7500 "--set-brightness 1234567890" --set-brightness 1234567890
piso falha "--set-brightness 0" --set-brightness 0
piso abc "--set-brightness 0" --set-brightness 0
rm -f "$AJUDANTE" "$AJUDANTE.orig"

step "2. a regra do udev para o brilho na inicialização"
if udevadm verify --no-style "$BASE"/files/usr/lib/udev/rules.d/*.rules; then
    echo "ok: udevadm verify"
else
    falha "udevadm verify"
fi
grep -qx 'SUBSYSTEM=="backlight", ENV{ID_BACKLIGHT_CLAMP}="10%%"' "$REGRA" || falha "regra: piso diferente de 10%"
# Control: a single "%" is a broken substitution for udev.
sed 's/10%%/10%/' "$REGRA" > "$TMP/70-um-por-cento.rules"
if udevadm verify --no-style "$TMP/70-um-por-cento.rules" >/dev/null 2>&1; then
    falha "controle: udevadm verify aceitou \"10%\""
fi

step "3. preinst e postrm desviam e devolvem o ajudante"
original() { # momento
    confere "$1: o ajudante do xfce4-power-manager" "$(cat "$AJUDANTE" 2>/dev/null)" original
    [ ! -e "$AJUDANTE.orig" ] || falha "$1: $AJUDANTE.orig ficou"
    confere "$1: sem desvio" "$(dpkg-divert --listpackage "$AJUDANTE")" ""
}
desviado() { # momento
    confere "$1: desvio" "$(dpkg-divert --listpackage "$AJUDANTE")" tabula-base
    confere "$1: o ajudante do xfce4-power-manager em .orig" "$(cat "$AJUDANTE.orig" 2>/dev/null)" original
}
echo original > "$AJUDANTE"
original "antes"
sh "$BASE/debian/preinst" upgrade 0.3.0~alpha.1 || falha "preinst upgrade"
desviado "preinst upgrade"
[ ! -e "$AJUDANTE" ] || falha "preinst upgrade: $AJUDANTE continua lá"
sh "$BASE/debian/postrm" abort-upgrade 0.3.0~alpha.1 || falha "postrm abort-upgrade"
original "postrm abort-upgrade de 0.3.0~alpha.1"
sh "$BASE/debian/preinst" install || falha "preinst install"
desviado "preinst install"
# A failed upgrade from a version that already had the diversion keeps it.
sh "$BASE/debian/postrm" abort-upgrade 0.3.0~alpha.2 || falha "postrm abort-upgrade 0.3.0~alpha.2"
desviado "postrm abort-upgrade de 0.3.0~alpha.2"
sh "$BASE/debian/preinst" upgrade 0.3.0~alpha.2 || falha "preinst upgrade de novo"
desviado "preinst upgrade de 0.3.0~alpha.2"
# Upgrading to a later version keeps it; going back to one without it does not.
sh "$BASE/debian/postrm" upgrade 0.3.0~alpha.3 || falha "postrm upgrade 0.3.0~alpha.3"
desviado "postrm upgrade para 0.3.0~alpha.3"
echo copia > "$AJUDANTE"
sh "$BASE/debian/postrm" upgrade 0.3.0~alpha.1 || falha "postrm upgrade 0.3.0~alpha.1"
original "postrm upgrade para 0.3.0~alpha.1"
sh "$BASE/debian/preinst" upgrade 0.3.0~alpha.1 || falha "preinst upgrade de 0.3.0~alpha.1"
desviado "preinst upgrade de 0.3.0~alpha.1, de novo"
sh "$BASE/debian/postrm" remove || falha "postrm remove"
original "postrm remove"
sh "$BASE/debian/postrm" purge || falha "postrm purge"
original "postrm purge"

step "4. com o dpkg: uma atualização que falha não leva o ajudante embora"
pacote() { # nome versão arquivo...
    local d=$TMP/$1-$2 nome=$1 versao=$2
    shift 2
    mkdir -p "$d/DEBIAN"
    printf 'Package: %s\nVersion: %s\nArchitecture: all\nMaintainer: Teste <teste@example.invalid>\nDescription: teste\n' \
        "$nome" "$versao" > "$d/DEBIAN/control"
    for f in "$@"; do
        mkdir -p "$d$(dirname "$f")"
        echo "$nome $versao" > "$d$f"
        chmod 0755 "$d$f"
    done
    if [ "$nome" = tabula-base ] && [ "$versao" != 0.3.0~alpha.1 ]; then
        install -m 0755 "$BASE/debian/preinst" "$BASE/debian/postrm" "$d/DEBIAN/"
        install -D -m 0755 "$BASE/files$AJUDANTE" "$d$AJUDANTE"
    fi
    dpkg-deb -b --root-owner-group "$d" "$TMP/$nome-$versao.deb" >/dev/null
}
pacote xfce4-power-manager 4.20.0-1 "$AJUDANTE"
pacote outro 1 /usr/share/tabula-teste/conflito
pacote tabula-base 0.3.0~alpha.1 /usr/share/tabula-teste/base
# The same file as "outro": dpkg stops while unpacking it.
pacote tabula-base 0.3.0~alpha.2 /usr/share/tabula-teste/base /usr/share/tabula-teste/conflito
for p in xfce4-power-manager-4.20.0-1 outro-1 tabula-base-0.3.0~alpha.1; do
    dpkg -i "$TMP/$p.deb" >/dev/null 2>&1 || falha "dpkg -i $p"
done
if dpkg -i "$TMP/tabula-base-0.3.0~alpha.2.deb" >/dev/null 2>&1; then
    falha "controle: a atualização deveria falhar"
fi
confere "versão que ficou" "$(dpkg-query -W -f '${Version}' tabula-base)" 0.3.0~alpha.1
confere "ajudante do xfce4-power-manager" "$(cat "$AJUDANTE" 2>/dev/null)" "xfce4-power-manager 4.20.0-1"
[ ! -e "$AJUDANTE.orig" ] || falha "ficou $AJUDANTE.orig"
confere "sem desvio" "$(dpkg-divert --listpackage "$AJUDANTE")" ""
dpkg -r outro >/dev/null 2>&1 || falha "dpkg -r outro"
dpkg -i "$TMP/tabula-base-0.3.0~alpha.2.deb" >/dev/null 2>&1 || falha "dpkg -i tabula-base 0.3.0~alpha.2"
confere "desvio" "$(dpkg-divert --listpackage "$AJUDANTE")" tabula-base
confere "cópia do Tabula" "$(head -n 1 "$AJUDANTE")" "#!/bin/sh"
confere "ajudante do xfce4-power-manager em .orig" "$(cat "$AJUDANTE.orig")" "xfce4-power-manager 4.20.0-1"
# An xfce4-power-manager update goes to .orig and leaves Tabula's copy alone.
dpkg -i "$TMP/xfce4-power-manager-4.20.0-1.deb" >/dev/null 2>&1 || falha "dpkg -i xfce4-power-manager de novo"
confere "depois do xfce4-power-manager: cópia do Tabula" "$(head -n 1 "$AJUDANTE")" "#!/bin/sh"
confere "depois do xfce4-power-manager: .orig" "$(cat "$AJUDANTE.orig")" "xfce4-power-manager 4.20.0-1"
dpkg -r tabula-base >/dev/null 2>&1 || falha "dpkg -r tabula-base"
confere "removido: ajudante do xfce4-power-manager" "$(cat "$AJUDANTE" 2>/dev/null)" "xfce4-power-manager 4.20.0-1"
[ ! -e "$AJUDANTE.orig" ] || falha "removido: ficou $AJUDANTE.orig"
confere "removido: sem desvio" "$(dpkg-divert --listpackage "$AJUDANTE")" ""
# Going back: dpkg deletes Tabula's copy as an obsolete file after the old
# postrm, so xfce4-power-manager's helper goes too; with no diversion left,
# reinstalling xfce4-power-manager brings it back.
dpkg -i "$TMP/tabula-base-0.3.0~alpha.2.deb" >/dev/null 2>&1 || falha "dpkg -i tabula-base 0.3.0~alpha.2"
saida=$(dpkg -i "$TMP/tabula-base-0.3.0~alpha.1.deb" 2>&1) || falha "dpkg -i 0.3.0~alpha.1 por cima de 0.3.0~alpha.2: $saida"
confere "voltou: versão" "$(dpkg-query -W -f '${Version}' tabula-base)" 0.3.0~alpha.1
confere "voltou: sem desvio" "$(dpkg-divert --listpackage "$AJUDANTE")" ""
[ ! -e "$AJUDANTE.orig" ] || falha "voltou: ficou $AJUDANTE.orig"
grep -q 'apt install --reinstall xfce4-power-manager' <<<"$saida" ||
    falha "voltou: não disse como recuperar o ajudante: $saida"
dpkg -i "$TMP/xfce4-power-manager-4.20.0-1.deb" >/dev/null 2>&1 || falha "dpkg -i xfce4-power-manager depois de voltar"
confere "voltou e reinstalou: ajudante do xfce4-power-manager" "$(cat "$AJUDANTE" 2>/dev/null)" "xfce4-power-manager 4.20.0-1"
confere "voltou e reinstalou: sem desvio" "$(dpkg-divert --listpackage "$AJUDANTE")" ""

rm -rf "$TMP"
[ "$falhou" -eq 0 ] && echo "brilho: ok"
exit "$falhou"
