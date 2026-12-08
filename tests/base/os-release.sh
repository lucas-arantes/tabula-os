#!/bin/bash
# Tests Tabula's name in os-release, with the real dpkg, as root in a
# debian:trixie container (CI, or tests/base/os-release.sh --container). A
# small tabula-base is built from the package's preinst, postinst, postrm,
# triggers and os-release generator:
#
# 1. the upgrade from a tabula-base without the diversion writes Tabula's
#    PRETTY_NAME, VARIANT and VARIANT_ID, and ID, NAME, VERSION_ID and
#    VERSION_CODENAME stay Debian's; /etc/os-release keeps pointing at it and
#    dpkg-divert says nothing about an Essential package;
# 2. with no /etc/tabula/imagem, or one without a build, there is no BUILD_ID;
# 3. installing the package again keeps Debian's text as it was;
# 4. base-files writing Debian's text again fires the trigger, which writes
#    Tabula's file again, now with the image's BUILD_ID;
# 5. dpkg -r and then dpkg -P give base-files its file back byte for byte,
#    with no diversion, no copy left and /etc/os-release never dangling;
# 6. dpkg -P straight from an installed package does the same;
# 7. the ISO's 1180 hook writes Tabula's name into the live session's own
#    /etc/os-release and keeps IMAGE_ID=live, which live-boot's postrm needs
#    to put the link back on an installed system;
# 8. an upgrade from 0.3.0~alpha.1 that fails while unpacking
#    (abort-upgrade) gives base-files its file back;
# 9. so does going back from 0.3.0~alpha.2 to 0.3.0~alpha.1.
set -uo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
if [ "${1:-}" = --container ]; then
    engine=$(command -v podman || command -v docker)
    exec "$engine" run --rm -v "$ROOT:/src:z" -w /src docker.io/library/debian:trixie tests/base/os-release.sh
fi
[ -f /.dockerenv ] || [ -f /run/.containerenv ] || [ "${TABULA_IN_CONTAINER:-}" = 1 ] ||
    { echo "rode num contêiner: tests/base/os-release.sh --container" >&2; exit 1; }
[ "$(id -u)" -eq 0 ] || { echo "precisa de root" >&2; exit 1; }

export LC_ALL=C.UTF-8
falhou=0
step() { echo "==> $*"; }
falha() {
    echo "FALHOU: $*"
    falhou=1
}

DEBIAN_DIR=$ROOT/packages/tabula-base/debian
GERADOR=$ROOT/packages/tabula-base/files/usr/libexec/tabula-base/os-release
HOOK=$ROOT/iso/config/hooks/normal/1180-tabula-os-release.hook.chroot
OSR=/usr/lib/os-release
TMP=$(mktemp -d)

# A tabula-base with only what os-release needs; the version goes into the
# generator as debian/rules puts it.
# With a third argument, the package also ships that file and is saved as
# tabula-base_<versão>-conflito.deb.
pacote() { # versão com-scripts(sim|nao) [arquivo]
    local d=$TMP/tabula-base-$1${3:+-conflito}
    mkdir -p "$d/DEBIAN" "$d/usr/libexec/tabula-base"
    printf 'Package: tabula-base\nVersion: %s\nArchitecture: all\nMaintainer: Teste <teste@example.invalid>\nDescription: teste\n' \
        "$1" > "$d/DEBIAN/control"
    if [ "$2" = sim ]; then
        install -m 0755 "$DEBIAN_DIR/preinst" "$DEBIAN_DIR/postinst" "$DEBIAN_DIR/postrm" "$d/DEBIAN/"
        install -m 0644 "$DEBIAN_DIR/triggers" "$d/DEBIAN/"
        sed "s/@VERSAO@/$(echo "$1" | tr '~' -)/" "$GERADOR" > "$d/usr/libexec/tabula-base/os-release"
        chmod 0755 "$d/usr/libexec/tabula-base/os-release"
    fi
    if [ -n "${3:-}" ]; then
        mkdir -p "$d$(dirname "$3")"
        echo "tabula-base $1" > "$d$3"
    fi
    dpkg-deb -b --root-owner-group "$d" "$TMP/tabula-base_$1${3:+-conflito}.deb" >/dev/null
}
campo() { # nome: its value in /etc/os-release, as a shell reads it
    (. /etc/os-release && eval "printf '%s' \"\${$1:-}\"")
}
confere() { # descrição obtido esperado
    if [ "$2" = "$3" ]; then echo "ok: $1"; else falha "$1: esperava '$3', veio '$2'"; fi
}
debian_de_volta() { # momento
    local antes=$falhou
    falhou=0
    [ "$(readlink /etc/os-release)" = ../usr/lib/os-release ] ||
        falha "$1: /etc/os-release não é mais o link para ../usr/lib/os-release"
    [ -e /etc/os-release ] || falha "$1: /etc/os-release aponta para um arquivo que não existe"
    cmp -s "$TMP/debian" "$OSR" || falha "$1: $OSR não é o arquivo do Debian: $(diff "$TMP/debian" "$OSR")"
    [ -z "$(dpkg-divert --list "$OSR")" ] || falha "$1: o desvio continua: $(dpkg-divert --list "$OSR")"
    [ ! -e "$OSR.debian" ] || falha "$1: $OSR.debian ficou"
    if ls "$OSR".?????? >/dev/null 2>&1; then falha "$1: sobrou arquivo temporário: $(ls "$OSR".??????)"; fi
    [ "$falhou" -eq 1 ] || echo "ok: $1: o arquivo do Debian, igual, sem desvio"
    [ "$antes" -eq 0 ] || falhou=1
}

step "preparando"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
(cd "$TMP" && apt-get download -qq base-files 2>/dev/null) || { echo "apt-get download falhou" >&2; exit 1; }
BASE_FILES=$(ls "$TMP"/base-files_*.deb)
# Debian's text as the base-files in the archive writes it.
dpkg-deb --fsys-tarfile "$BASE_FILES" | tar -xO ./usr/lib/os-release > "$TMP/debian"
dpkg -i "$BASE_FILES" >/dev/null 2>&1 || { echo "dpkg -i base-files falhou" >&2; exit 1; }
cmp -s "$TMP/debian" "$OSR" || { echo "base-files não escreveu $OSR" >&2; exit 1; }
pacote 0.3.0~alpha.1 nao
pacote 0.3.0~alpha.2 sim
rm -rf /etc/tabula

step "1. atualização: o nome do Tabula, a identidade do Debian"
dpkg -i "$TMP/tabula-base_0.3.0~alpha.1.deb" >/dev/null || falha "dpkg -i 0.3.0~alpha.1"
saida=$(dpkg -i "$TMP/tabula-base_0.3.0~alpha.2.deb" 2>&1) || falha "dpkg -i 0.3.0~alpha.2: $saida"
if grep -i 'warning\|aviso' <<<"$saida"; then falha "dpkg avisou algo na instalação"; fi
confere "desvio" "$(dpkg-divert --listpackage "$OSR")" tabula-base
confere "Debian guardado" "$(cmp -s "$TMP/debian" "$OSR.debian" && echo igual)" igual
confere "link" "$(readlink /etc/os-release)" ../usr/lib/os-release
confere PRETTY_NAME "$(campo PRETTY_NAME)" "Tabula 0.3.0-alpha.2 (Debian 13)"
confere VARIANT "$(campo VARIANT)" "Tabula 0.3.0-alpha.2"
confere VARIANT_ID "$(campo VARIANT_ID)" tabula
for f in ID NAME VERSION_ID VERSION VERSION_CODENAME DEBIAN_VERSION_FULL HOME_URL; do
    confere "$f do Debian" "$(campo "$f")" "$(. "$TMP/debian" && eval "printf '%s' \"\${$f:-}\"")"
done
confere "ID" "$(campo ID)" debian
confere "linhas" "$(wc -l < "$OSR")" "$(($(wc -l < "$TMP/debian") + 2))"
confere "permissões" "$(stat -c %a "$OSR")" 644

step "2. sem registro da imagem, ou sem build, não há BUILD_ID"
confere "sem /etc/tabula/imagem" "$(grep -c '^BUILD_ID=' "$OSR")" 0
mkdir -p /etc/tabula
echo 'VERSAO=0.3.0-alpha.2' > /etc/tabula/imagem
/usr/libexec/tabula-base/os-release || falha "gerador"
confere "imagem sem build" "$(grep -c '^BUILD_ID=' "$OSR")" 0
echo 'VERSAO=0.3.0-alpha.2+git.abc1234; rm -rf /' > /etc/tabula/imagem
/usr/libexec/tabula-base/os-release || falha "gerador"
confere "imagem com texto estranho" "$(grep -c '^BUILD_ID=' "$OSR")" 0

step "3. instalar de novo guarda o texto do Debian"
dpkg -i "$TMP/tabula-base_0.3.0~alpha.2.deb" >/dev/null 2>&1 || falha "dpkg -i de novo"
confere "Debian guardado" "$(cmp -s "$TMP/debian" "$OSR.debian" && echo igual)" igual
confere PRETTY_NAME "$(campo PRETTY_NAME)" "Tabula 0.3.0-alpha.2 (Debian 13)"

step "4. o base-files escreve o texto do Debian: o gatilho escreve o do Tabula"
echo 'VERSAO=0.3.0-alpha.2+git.abc1234' > /etc/tabula/imagem
printf 'PRETTY_NAME="velho"\n' > "$OSR"
dpkg -i "$BASE_FILES" >/dev/null 2>&1 || falha "dpkg -i base-files"
confere "Debian guardado" "$(cmp -s "$TMP/debian" "$OSR.debian" && echo igual)" igual
confere PRETTY_NAME "$(campo PRETTY_NAME)" "Tabula 0.3.0-alpha.2 (Debian 13)"
confere BUILD_ID "$(campo BUILD_ID)" git.abc1234
confere "ID" "$(campo ID)" debian

step "5. remover e depois expurgar devolvem o arquivo do Debian"
dpkg -r tabula-base >/dev/null 2>&1 || falha "dpkg -r"
debian_de_volta "depois de dpkg -r"
dpkg -P tabula-base >/dev/null 2>&1 || falha "dpkg -P"
debian_de_volta "depois de dpkg -P"

step "6. expurgar direto também"
mkdir -p /etc/tabula
echo 'VERSAO=0.3.0-alpha.2+git.abc1234' > /etc/tabula/imagem
dpkg -i "$TMP/tabula-base_0.3.0~alpha.2.deb" >/dev/null 2>&1 || falha "dpkg -i"
confere BUILD_ID "$(campo BUILD_ID)" git.abc1234
dpkg -P tabula-base >/dev/null 2>&1 || falha "dpkg -P"
debian_de_volta "depois de dpkg -P direto"

step "7. o gancho da ISO e a sessão ao vivo"
dpkg -i "$TMP/tabula-base_0.3.0~alpha.2.deb" >/dev/null 2>&1 || falha "dpkg -i"
# What live-build's bootstrap_debootstrap leaves: a copy of Debian's file
# with IMAGE_ID=live and its own BUILD_ID instead of the link.
ao_vivo() {
    rm -f /etc/os-release
    { cat "$OSR.debian"; printf 'IMAGE_ID=live\nBUILD_ID=20261203T224829Z\n'; } > /etc/os-release
}
ao_vivo
mkdir -p /etc/tabula
echo 'VERSAO=0.3.0-alpha.2+git.abc1234' > /etc/tabula/imagem
sh "$HOOK" || falha "gancho"
confere "ao vivo: arquivo comum" "$([ -f /etc/os-release ] && [ ! -L /etc/os-release ] && echo sim)" sim
confere "ao vivo: PRETTY_NAME" "$(campo PRETTY_NAME)" "Tabula 0.3.0-alpha.2 (Debian 13)"
confere "ao vivo: IMAGE_ID" "$(campo IMAGE_ID)" live
confere "ao vivo: BUILD_ID da imagem" "$(campo BUILD_ID)" git.abc1234
confere "ao vivo: um BUILD_ID só" "$(grep -c '^BUILD_ID=' /etc/os-release)" 1
confere "ao vivo: ID" "$(campo ID)" debian
confere "instalado: o arquivo do Tabula" "$(grep -c '^IMAGE_ID=' "$OSR")" 0
ao_vivo
rm -f /etc/tabula/imagem
sh "$HOOK" || falha "gancho sem /etc/tabula/imagem"
confere "ao vivo sem registro: BUILD_ID do live-build" "$(campo BUILD_ID)" 20261203T224829Z
confere "ao vivo sem registro: PRETTY_NAME" "$(campo PRETTY_NAME)" "Tabula 0.3.0-alpha.2 (Debian 13)"
# live-boot's postrm (remove), on the installed system.
if [ -f /etc/os-release ] && [ ! -L /etc/os-release ] && grep -q IMAGE_ID=live /etc/os-release; then
    rm -f /etc/os-release
    ln -s ../usr/lib/os-release /etc/os-release
else
    falha "o live-boot não poria o link de volta"
fi
confere "instalado: PRETTY_NAME" "$(campo PRETTY_NAME)" "Tabula 0.3.0-alpha.2 (Debian 13)"
confere "instalado: sem IMAGE_ID" "$(campo IMAGE_ID)" ""
dpkg -P tabula-base >/dev/null 2>&1 || falha "dpkg -P"
debian_de_volta "depois do gancho"

step "8. uma atualização que falha devolve o arquivo do Debian"
CONFLITO=/usr/share/tabula-teste/conflito
d=$TMP/outro
mkdir -p "$d/DEBIAN" "$d$(dirname "$CONFLITO")"
printf 'Package: outro\nVersion: 1\nArchitecture: all\nMaintainer: Teste <teste@example.invalid>\nDescription: teste\n' \
    > "$d/DEBIAN/control"
echo outro > "$d$CONFLITO"
dpkg-deb -b --root-owner-group "$d" "$TMP/outro.deb" >/dev/null
# The same file as "outro": dpkg stops while unpacking it.
pacote 0.3.0~alpha.2 sim "$CONFLITO"
dpkg -i "$TMP/outro.deb" "$TMP/tabula-base_0.3.0~alpha.1.deb" >/dev/null 2>&1 || falha "dpkg -i outro 0.3.0~alpha.1"
if dpkg -i "$TMP/tabula-base_0.3.0~alpha.2-conflito.deb" >/dev/null 2>&1; then
    falha "controle: a atualização deveria falhar"
fi
confere "versão que ficou" "$(dpkg-query -W -f '${Version}' tabula-base)" 0.3.0~alpha.1
debian_de_volta "depois da atualização que falhou"
dpkg -r outro >/dev/null 2>&1 || falha "dpkg -r outro"

step "9. voltar para 0.3.0~alpha.1 devolve o arquivo do Debian"
dpkg -i "$TMP/tabula-base_0.3.0~alpha.2.deb" >/dev/null 2>&1 || falha "dpkg -i 0.3.0~alpha.2"
confere "antes de voltar: PRETTY_NAME" "$(campo PRETTY_NAME)" "Tabula 0.3.0-alpha.2 (Debian 13)"
dpkg -i "$TMP/tabula-base_0.3.0~alpha.1.deb" >/dev/null 2>&1 || falha "dpkg -i 0.3.0~alpha.1 por cima de 0.3.0~alpha.2"
confere "versão que ficou" "$(dpkg-query -W -f '${Version}' tabula-base)" 0.3.0~alpha.1
debian_de_volta "depois de voltar para 0.3.0~alpha.1"
# base-files updates reach /usr/lib/os-release again.
printf 'PRETTY_NAME="velho"\n' > "$OSR"
dpkg -i "$BASE_FILES" >/dev/null 2>&1 || falha "dpkg -i base-files"
debian_de_volta "base-files depois de voltar"
dpkg -P tabula-base >/dev/null 2>&1 || falha "dpkg -P"
debian_de_volta "depois de expurgar 0.3.0~alpha.1"

rm -rf "$TMP"
[ "$falhou" -eq 0 ] && echo "os-release: ok"
exit "$falhou"
