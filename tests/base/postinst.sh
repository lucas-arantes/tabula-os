#!/bin/bash
# Tests tabula-base's postinst as root in a debian:trixie container (CI, or
# tests/base/postinst.sh --container):
#
# 1. the upgrade from 0.2 takes the administrators (sudo group, UID 1000 or
#    more) out of the "audio" group and says so; other groups (video, sudo)
#    and other accounts (no sudo, system accounts, shared accounts) keep
#    theirs;
# 2. it does so once: running again, a fresh install and an upgrade from
#    0.3.0~alpha.1 or later leave an administrator the adult put back in
#    "audio" alone;
# 3. thunar-data's English "Open Terminal Here" saved in ~/.config/Thunar is
#    removed from every person's home (the adult's too) and from the shared
#    accounts' lab templates; a file with other actions, one reached through
#    a link, and system accounts' homes are left alone.
set -uo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
if [ "${1:-}" = --container ]; then
    engine=$(command -v podman || command -v docker)
    exec "$engine" run --rm -v "$ROOT:/src:z" -w /src docker.io/library/debian:trixie tests/base/postinst.sh
fi
[ -f /.dockerenv ] || [ -f /run/.containerenv ] || [ "${TABULA_IN_CONTAINER:-}" = 1 ] ||
    { echo "rode num contêiner: tests/base/postinst.sh --container" >&2; exit 1; }
[ "$(id -u)" -eq 0 ] || { echo "precisa de root" >&2; exit 1; }

export LC_ALL=C.UTF-8
falhou=0
step() { echo "==> $*"; }
falha() {
    echo "FALHOU: $*"
    falhou=1
}

POSTINST=$ROOT/packages/tabula-base/debian/postinst

step "setup"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq --no-install-recommends passwd >/dev/null || { echo "apt-get falhou" >&2; exit 1; }
install -d /usr/share/tabula/perfis
cp "$ROOT"/packages/*/files/usr/share/tabula/perfis/*.conf /usr/share/tabula/perfis/
# adulto and outro-adulto: administrators, as the 0.2 installers made them.
# professora: an account an adult made later, without sudo. servico: a system
# account. The shared accounts: never in sudo.
useradd -m -G sudo,audio,video,plugdev adulto
useradd -m -G sudo,audio outro-adulto
useradd -m -G audio professora
useradd -r -m -d /home/servico -G sudo,audio servico
for conta in criancas alunos-fundamental alunos-medio; do useradd -m -G audio "$conta"; done

rodar() { # postinst arguments
    saida=$(sh "$POSTINST" "$@" 2>&1)
    codigo=$?
    [ "$codigo" -eq 0 ] || falha "postinst $*: saiu com $codigo: $saida"
}
grupos() { id -nG "$1" | tr ' ' '\n' | sort | tr '\n' ' '; }
no_grupo() { id -nG "$1" | tr ' ' '\n' | grep -qx "$2"; }

step "1. a atualização tira os administradores do grupo audio"
rodar configure 0.2.0~alpha.1
echo "$saida"
for conta in adulto outro-adulto; do
    if no_grupo "$conta" audio; then falha "$conta continua no grupo audio"; fi
    no_grupo "$conta" sudo || falha "$conta saiu do grupo sudo"
    grep -qF "tabula-base: a conta $conta saiu do grupo audio" <<<"$saida" || falha "a saída não fala de $conta"
done
[ "$(grupos adulto)" = "adulto plugdev sudo video " ] || falha "grupos do adulto: $(grupos adulto)"
for conta in professora servico criancas alunos-fundamental alunos-medio; do
    no_grupo "$conta" audio || falha "$conta saiu do grupo audio"
    if grep -qF "conta $conta " <<<"$saida"; then falha "a saída fala de $conta"; fi
done
[ "$(grep -c '^tabula-base: ' <<<"$saida")" -eq 2 ] || falha "a saída tem mais que as duas contas: $saida"

step "2. só uma vez"
# The same upgrade run again (dpkg does after a failed configure) has nobody
# left to take out, and says nothing.
rodar configure 0.2.0~alpha.1
[ -z "$saida" ] || falha "a segunda vez disse algo: $saida"
# An adult who put the account back in the group keeps it.
usermod -aG audio adulto
for versao in "" 0.3.0~alpha.1 0.3.0; do
    if [ -n "$versao" ]; then rodar configure "$versao"; else rodar configure; fi
    no_grupo adulto audio || falha "configure ${versao:-(instalação nova)} tirou o adulto do grupo audio"
    [ -z "$saida" ] || falha "configure ${versao:-(instalação nova)} disse algo: $saida"
done

step "3. a ação do Thunar em inglês sai das pastas pessoais"
STOCK=$(cat <<'XML'
<?xml version="1.0" encoding="UTF-8"?>
<actions>
<action>
	<icon>utilities-terminal</icon>
	<name>Open Terminal Here</name>
	<submenu></submenu>
	<unique-id>1700000000000000-1</unique-id>
	<command>exo-open --working-directory %f --launch TerminalEmulator</command>
	<description>Example for a custom action</description>
	<range></range>
	<patterns>*</patterns>
	<startup-notify/>
	<directories/>
</action>
</actions>
XML
)
salvar() { # pasta dono conteúdo
    install -d -o "$2" "$1/.config" "$1/.config/Thunar"
    printf '%s\n' "$3" > "$1/.config/Thunar/uca.xml"
    chown "$2" "$1/.config/Thunar/uca.xml"
}
for conta in adulto professora criancas alunos-medio servico; do salvar "/home/$conta" "$conta" "$STOCK"; done
# Another action besides the stock one: the adult made it, it stays.
salvar /home/outro-adulto outro-adulto "${STOCK/<\/actions>/<action><name>Minha ação<\/name><command>true<\/command><\/action><\/actions>}"
# A link the account made: never followed.
install -d -o alunos-fundamental /home/alunos-fundamental/outro
salvar /home/alunos-fundamental/outro alunos-fundamental "$STOCK"
ln -s outro/.config /home/alunos-fundamental/.config
install -d /var/lib/tabula/modelos/criancas
salvar /var/lib/tabula/modelos/criancas root "$STOCK"
rodar configure 0.3.0~alpha.1
for pasta in /home/adulto /home/professora /home/criancas /home/alunos-medio /var/lib/tabula/modelos/criancas; do
    [ ! -e "$pasta/.config/Thunar/uca.xml" ] || falha "a ação em inglês ficou em $pasta"
done
for pasta in /home/outro-adulto /home/alunos-fundamental/outro /home/servico; do
    [ -f "$pasta/.config/Thunar/uca.xml" ] || falha "a ação de $pasta foi apagada"
done

[ $falhou = 0 ] && echo "TUDO OK"
exit $falhou
