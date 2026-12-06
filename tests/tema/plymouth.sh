#!/bin/bash
# Tests that the boot screen is Tabula's, in a debian:trixie container (CI, or
# tests/tema/plymouth.sh --container), against the real plymouth package:
#
# 1. with plymouth's own plymouthd.defaults, plymouth-set-default-theme names
#    Debian's ceratopsian even though default.plymouth points at Tabula's theme
#    (the negative control: this is why installed computers showed Debian's
#    boot screen);
# 2. after tabula-tema's preinst diverts the file and Tabula's copy is in
#    place, it names tabula, and plymouth's initramfs hook would copy that
#    theme;
# 3. a theme set by an administrator in /etc/plymouth/plymouthd.conf still
#    wins;
# 4. postrm (remove) brings Debian's file back.
set -uo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
if [ "${1:-}" = --container ]; then
    engine=$(command -v podman || command -v docker)
    exec "$engine" run --rm -v "$ROOT:/src:z" -w /src docker.io/library/debian:trixie tests/tema/plymouth.sh
fi
[ -f /.dockerenv ] || [ -f /run/.containerenv ] || [ "${TABULA_IN_CONTAINER:-}" = 1 ] ||
    { echo "rode num contêiner: tests/tema/plymouth.sh --container" >&2; exit 1; }
[ "$(id -u)" -eq 0 ] || { echo "precisa de root" >&2; exit 1; }

export LC_ALL=C.UTF-8
falhou=0
step() { echo "==> $*"; }
falha() {
    echo "FALHOU: $*"
    falhou=1
}

TEMA=$ROOT/packages/tabula-tema
DEFAULTS=/usr/share/plymouth/plymouthd.defaults
TEMAS=/usr/share/plymouth/themes

step "instalando o plymouth"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq >/dev/null
# plymouth pulls in initramfs-tools, but with no kernel here its trigger does
# nothing.
apt-get install -y -qq --no-install-recommends plymouth >/dev/null || { echo "apt falhou"; exit 1; }
original=$(sha256sum "$DEFAULTS" | cut -d' ' -f1)

# desktop-base's ceratopsian theme, which plymouthd.defaults names (desktop-base
# itself pulls in too much for this test; plymouth-set-default-theme falls
# back to "text" when the named theme is missing).
install -d "$TEMAS/ceratopsian"
printf '[Plymouth Theme]\nName=ceratopsian\nModuleName=script\n' >"$TEMAS/ceratopsian/ceratopsian.plymouth"
# What tabula-tema installs, without building the package: the theme folder
# and the default.plymouth alternative from postinst.
install -d "$TEMAS/tabula"
cp "$TEMA/plymouth/tabula.plymouth" "$TEMAS/tabula/"
update-alternatives --quiet --install "$TEMAS/default.plymouth" default.plymouth \
    "$TEMAS/tabula/tabula.plymouth" 150

step "1. sem o desvio, o plymouth escolhe o tema do Debian"
tema=$(plymouth-set-default-theme)
[ "$tema" = ceratopsian ] || falha "controle: esperava ceratopsian, veio '$tema'"

step "2. com o desvio, o tema é o do Tabula"
sh "$TEMA/debian/preinst" install || falha "preinst install"
[ -f "$DEFAULTS.debian" ] || falha "o arquivo do Debian não foi guardado em $DEFAULTS.debian"
grep -q tabula-tema <<<"$(dpkg-divert --list "$DEFAULTS")" || falha "desvio não registrado"
install -m 0644 "$TEMA/plymouth/plymouthd.defaults" "$DEFAULTS"
tema=$(plymouth-set-default-theme)
[ "$tema" = tabula ] || falha "esperava tabula, veio '$tema'"
# plymouth's initramfs hook asks plymouth-set-default-theme and copies
# themes/<name>/<name>.plymouth, so the theme file must be at that path.
[ -f "$TEMAS/$tema/$tema.plymouth" ] || falha "o hook do initramfs não acharia $TEMAS/$tema/$tema.plymouth"
# shellcheck disable=SC2016 # a literal line of the hook
grep -qF 'THEME="$(/usr/sbin/plymouth-set-default-theme' /usr/share/initramfs-tools/hooks/plymouth ||
    falha "o hook do initramfs do plymouth não usa mais plymouth-set-default-theme"
grep -qx 'Theme=tabula' "$TEMA/plymouth/plymouthd.defaults" || falha "plymouthd.defaults sem Theme=tabula"
grep -qx script <<<"$(sed -n 's/^ModuleName=//p' "$TEMA/plymouth/tabula.plymouth")" || falha "tabula.plymouth sem ModuleName=script"

step "3. o tema escolhido pelo administrador continua valendo"
cp /etc/plymouth/plymouthd.conf /tmp/plymouthd.conf.orig
printf '[Daemon]\nTheme=details\n' >/etc/plymouth/plymouthd.conf
tema=$(plymouth-set-default-theme)
[ "$tema" = details ] || falha "plymouthd.conf ignorado: veio '$tema'"
cp /tmp/plymouthd.conf.orig /etc/plymouth/plymouthd.conf

step "4. ao remover, o arquivo do Debian volta"
rm -f "$DEFAULTS"
sh "$TEMA/debian/postrm" remove || falha "postrm remove"
if [ ! -f "$DEFAULTS" ] || [ -e "$DEFAULTS.debian" ]; then falha "o arquivo do Debian não voltou"; fi
[ "$(sha256sum "$DEFAULTS" | cut -d' ' -f1)" = "$original" ] || falha "o arquivo que voltou não é o do Debian"
[ -n "$(dpkg-divert --list "$DEFAULTS")" ] && falha "o desvio continua registrado"

[ "$falhou" -eq 0 ] && echo "plymouth: ok"
exit "$falhou"
