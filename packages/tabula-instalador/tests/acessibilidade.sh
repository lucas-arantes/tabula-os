#!/bin/sh
# Tests the installer helper helpers/tabula-acessibilidade against a fake
# live system (TABULA_INSTALADOR_RAIZ), with stubs for mount, chroot, pgrep
# and dconf: no root, no Calamares and no greeter needed. Runs in lint.
#
# 1. tabula.acessibilidade=leitor,teclado,contraste on the kernel command
#    line writes all three slick-greeter keys into the lightdm account's
#    dconf database in the installed system, owned by lightdm;
# 2. one word, unknown words and look-alike parameters;
# 3. Orca running during the install turns the screen reader on;
# 4. nothing asked: nothing written;
# 5. a database already there is never replaced;
# 6. no dconf, or no lightdm account: exit 0, nothing written;
# 7. no system being installed: exit 1 with a message.
set -u

pacote=$(cd "$(dirname "$0")/.." && pwd)
ajudante=$pacote/helpers/tabula-acessibilidade
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export LC_ALL=C.UTF-8

falhou=0
falha() { echo "FALHOU: $*"; falhou=1; }

# The fake live system, and the system being installed inside it (its path
# has "calamares" in it, like Calamares' own mount point).
raiz=$tmp/live
alvo=$tmp/calamares-root
export TABULA_INSTALADOR_RAIZ="$raiz"
mkdir -p "$raiz/proc" "$raiz/usr/share/calamares/helpers" "$alvo/etc" "$alvo/var/lib/lightdm"
cp "$pacote/helpers/tabula-common" "$raiz/usr/share/calamares/helpers/"
banco=$alvo/var/lib/lightdm/.config/dconf/user
chamadas=$tmp/chamadas

# Stubs. PATH holds only these and the tools the helper really needs, so a
# test can take dconf away.
bin=$tmp/bin
mkdir -p "$bin"
for programa in sh tr sed grep mktemp install cut awk rm cat mkdir; do
    ln -s "$(command -v "$programa")" "$bin/$programa"
done
cat >"$bin/mount" <<STUB
#!/bin/sh
cat "$tmp/montagens"
STUB
# chroot ALVO getent passwd NAME reads ALVO/etc/passwd; anything else is logged.
cat >"$bin/chroot" <<STUB
#!/bin/sh
raiz=\$1
shift
if [ "\$1" = getent ]; then
    awk -F: -v u="\$3" '\$1 == u { print; f = 1 } END { exit !f }' "\$raiz/etc/passwd"
else
    printf 'chroot %s %s\n' "\$raiz" "\$*" >>"$chamadas"
fi
STUB
cat >"$bin/pgrep" <<STUB
#!/bin/sh
[ -e "$tmp/orca" ]
STUB
# dconf compile OUT DIR: the "database" is the keyfiles it was given, so the
# test can read what the helper asked for.
cat >"$bin/dconf" <<STUB
#!/bin/sh
printf 'dconf %s\n' "\$*" >>"$chamadas"
[ "\$1" = compile ] && cat "\$3"/* >"\$2"
STUB
chmod 755 "$bin/mount" "$bin/chroot" "$bin/pgrep" "$bin/dconf"

echo "proc on $alvo/proc type proc (rw,relatime)" >"$tmp/montagens"
cat >"$alvo/etc/passwd" <<'EOF'
root:x:0:0:root:/root:/bin/bash
lightdm:x:110:117:Light Display Manager:/var/lib/lightdm:/bin/false
EOF

codigo=0
erro=$tmp/erro
# rodar CMDLINE: runs the helper on a fresh target with that command line.
rodar() {
    rm -rf "$alvo/var/lib/lightdm/.config"
    rm -f "$chamadas"
    printf '%s\n' "$1" >"$raiz/proc/cmdline"
    codigo=0
    PATH=$bin sh "$ajudante" >/dev/null 2>"$erro" || codigo=$?
}
esperar() { [ "$codigo" -eq "$1" ] || falha "$2: código $codigo, esperado $1 ($(cat "$erro"))"; }
# chaves KEY...: the database holds exactly these keys, all true.
chaves() {
    esperado=$(printf '[x/dm/slick-greeter]\n'; for k in "$@"; do printf '%s=true\n' "$k"; done)
    [ "$(cat "$banco" 2>/dev/null)" = "$esperado" ]
}

# --- 1: all three, owned by lightdm -------------------------------------
rodar 'BOOT_IMAGE=/vmlinuz boot=live tabula.acessibilidade=leitor,teclado,contraste quiet'
esperar 0 1
chaves screen-reader onscreen-keyboard high-contrast || falha "1: banco: $(cat "$banco" 2>/dev/null)"
grep -qF "dconf compile $banco " "$chamadas" || falha "1: dconf compile não foi chamado para $banco"
grep -qxF "chroot $alvo chown -R lightdm:lightdm /var/lib/lightdm/.config" "$chamadas" ||
    falha "1: a pasta não ficou com o lightdm"
for pasta in "$alvo/var/lib/lightdm/.config" "$alvo/var/lib/lightdm/.config/dconf"; do
    [ "$(stat -c %a "$pasta")" = 700 ] || falha "1: modo de $pasta"
done

# --- 2: one word, unknown words, look-alikes ----------------------------
rodar 'quiet tabula.acessibilidade=teclado'
esperar 0 "2: teclado"
chaves onscreen-keyboard || falha "2: só teclado: $(cat "$banco" 2>/dev/null)"
rodar 'quiet tabula.acessibilidade=contraste,voz,leitor2'
esperar 0 "2: palavras desconhecidas"
chaves high-contrast || falha "2: palavras desconhecidas: $(cat "$banco" 2>/dev/null)"
rodar 'quiet xtabula.acessibilidade=leitor tabula.acessibilidade.x=teclado'
esperar 0 "2: parecidos"
[ ! -e "$banco" ] || falha "2: parâmetros parecidos ligaram algo"

# --- 3: Orca running while installing -----------------------------------
touch "$tmp/orca"
rodar 'quiet'
esperar 0 3
chaves screen-reader || falha "3: Orca: $(cat "$banco" 2>/dev/null)"
rodar 'quiet tabula.acessibilidade=leitor'
chaves screen-reader || falha "3: Orca e leitor: $(cat "$banco" 2>/dev/null)"
rm "$tmp/orca"

# --- 4: nothing asked ---------------------------------------------------
rodar 'BOOT_IMAGE=/vmlinuz boot=live quiet'
esperar 0 4
[ ! -e "$alvo/var/lib/lightdm/.config" ] || falha "4: escreveu sem pedido"
[ ! -e "$chamadas" ] || falha "4: chamou $(cat "$chamadas")"

# --- 5: an earlier choice stays -----------------------------------------
mkdir -p "$(dirname "$banco")"
echo antigo >"$banco"
rm -f "$chamadas"
printf '%s\n' 'quiet tabula.acessibilidade=contraste' >"$raiz/proc/cmdline"
codigo=0
PATH=$bin sh "$ajudante" >/dev/null 2>"$erro" || codigo=$?
esperar 0 5
[ "$(cat "$banco")" = antigo ] || falha "5: o banco foi trocado"
[ ! -e "$chamadas" ] || falha "5: chamou $(cat "$chamadas")"

# --- 6: no dconf, no lightdm account ------------------------------------
mv "$bin/dconf" "$tmp/dconf"
rodar 'quiet tabula.acessibilidade=leitor'
esperar 0 "6: sem dconf"
[ ! -e "$alvo/var/lib/lightdm/.config" ] || falha "6: escreveu sem dconf"
mv "$tmp/dconf" "$bin/dconf"
cp "$alvo/etc/passwd" "$tmp/passwd"
grep -v '^lightdm:' "$tmp/passwd" >"$alvo/etc/passwd"
rodar 'quiet tabula.acessibilidade=leitor'
esperar 0 "6: sem lightdm"
[ ! -e "$alvo/var/lib/lightdm/.config" ] || falha "6: escreveu sem a conta lightdm"
cp "$tmp/passwd" "$alvo/etc/passwd"

# --- 7: no system being installed ---------------------------------------
echo "proc on /proc type proc (rw)" >"$tmp/montagens"
rodar 'quiet tabula.acessibilidade=leitor'
esperar 1 7
grep -q "could not find the system being installed" "$erro" || falha "7: mensagem: $(cat "$erro")"

[ "$falhou" -eq 0 ] && echo "PASS: tabula-instalador tabula-acessibilidade"
exit "$falhou"
