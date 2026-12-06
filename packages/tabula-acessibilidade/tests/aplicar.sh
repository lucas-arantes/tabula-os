#!/bin/sh
# Tests tabula-acessibilidade-aplicar against a fake root
# (TABULA_ACESSIBILIDADE_RAIZ): no root, no real accounts and no greeter
# needed. Runs at package build and in lint.
set -u

pacote=$(cd "$(dirname "$0")/.." && pwd)
aplicar=$pacote/files/usr/sbin/tabula-acessibilidade-aplicar
raiz=$(mktemp -d)
trap 'rm -rf "$raiz"' EXIT
export TABULA_ACESSIBILIDADE_RAIZ="$raiz"
# Messages with accents must compare the same everywhere.
export LC_ALL=C.UTF-8

falhou=0
falha() { echo "FALHOU: $*"; falhou=1; }

saida=$raiz/saida
erro=$raiz/erro
codigo=0
dir=$raiz/etc/tabula/acessibilidade

rodar() {
    codigo=0
    sh "$aplicar" "$@" >"$saida" 2>"$erro" || codigo=$?
}

# esperar CODIGO DESCRICAO: the last run's exit code.
esperar() { [ "$codigo" -eq "$1" ] || falha "$2: código $codigo, esperado $1 ($(cat "$erro"))"; }

cabecalho='# Acessibilidade desta conta, guardada pela Central da Escola ou pelo botão
# de acessibilidade do modo Infantil. Vale a partir da próxima entrada.
# Não edite à mão: use a Central da Escola ou tabula-acessibilidade-aplicar.'

# conteudo L T C G D: the file the writer must produce.
conteudo() {
    printf '%s\nLEITOR=%s\nTECLADO=%s\nCONTRASTE=%s\nTEXTO_GRANDE=%s\nDISLEXIA=%s\n' \
        "$cabecalho" "$1" "$2" "$3" "$4" "$5"
}

mkdir -p "$raiz/etc" "$raiz/proc" "$raiz/usr/libexec/tabula-base/preparar-sessao.d"
cat >"$raiz/etc/passwd" <<'EOF'
root:x:0:0:root:/root:/bin/bash
lightdm:x:110:117:Light Display Manager:/var/lib/lightdm:/bin/false
sistema:x:999:999::/nonexistent:/usr/sbin/nologin
nobody:x:65534:65534:nobody:/nonexistent:/usr/sbin/nologin
professor:x:1000:1000::/home/professor:/bin/bash
criancas:x:1001:1001::/home/criancas:/bin/bash
alunos-fundamental:x:1002:1002::/home/alunos-fundamental:/bin/bash
EOF
echo 'BOOT_IMAGE=/vmlinuz quiet' >"$raiz/proc/cmdline"

# --- 1: one feature on, then off: the file goes ---------------------------
rodar --conta criancas contraste ligar
esperar 0 "1: ligar"
if [ -s "$saida" ] || [ -s "$erro" ]; then falha "1: ligar escreveu algo"; fi
conteudo nao nao sim nao nao | cmp -s - "$dir/criancas" || falha "1: conteúdo depois de ligar"
[ "$(stat -c %a "$dir/criancas")" = 644 ] || falha "1: modo do arquivo"
[ "$(stat -c %a "$dir")" = 755 ] || falha "1: modo da pasta"
rodar --conta criancas contraste ligar
esperar 0 "1: ligar de novo"
conteudo nao nao sim nao nao | cmp -s - "$dir/criancas" || falha "1: ligar de novo mudou o arquivo"
rodar --conta criancas contraste desligar
esperar 0 "1: desligar"
[ ! -e "$dir/criancas" ] || falha "1: o arquivo ficou com tudo desligado"
rodar --conta criancas leitor desligar
esperar 0 "1: desligar sem arquivo"
[ ! -e "$dir/criancas" ] || falha "1: desligar criou o arquivo"

# --- 2: canonical order whatever order they were set in --------------------
rodar --conta professor dislexia ligar
rodar --conta professor leitor ligar
rodar --conta professor texto-grande ligar
esperar 0 "2: ligar"
conteudo sim nao nao sim sim | cmp -s - "$dir/professor" || falha "2: ordem"
rodar --conta professor texto-grande desligar
conteudo sim nao nao nao sim | cmp -s - "$dir/professor" || falha "2: desligar um"

# --- 3: unknown and CRLF lines are dropped on write and never read as on -----
printf 'LEITOR=sim\r\nTECLADO=yes\nCONTRASTE=sim\nVOZ=sim\nlixo\n' >"$dir/alunos-fundamental"
rodar --estado
grep -qx 'alunos-fundamental: contraste' "$saida" || falha "3: --estado leu CR ou yes como ligado: $(cat "$saida")"
rodar --conta alunos-fundamental dislexia ligar
conteudo nao nao sim nao sim | cmp -s - "$dir/alunos-fundamental" || falha "3: linhas estranhas ficaram"

# --- 4: usage errors (exit 2) -----------------------------------------------
for args in "--conta criancas voz ligar" "--conta criancas leitor ligado" "--conta criancas leitor" \
    "--conta criancas leitor ligar a" "--conta" "--estado a" "--tela-de-entrada" \
    "--tela-de-entrada ligar" "--autoteste" "--outra" ""; do
    # shellcheck disable=SC2086
    rodar $args
    esperar 2 "4: '$args'"
done
[ ! -e "$dir/criancas" ] || falha "4: um erro de uso escreveu"

# --- 5: refused accounts (exit 3, one exact sentence) -------------------------
rodar --conta ninguem leitor ligar
esperar 3 "5: conta que não existe"
[ "$(cat "$erro")" = "A conta ninguem não existe neste computador." ] || falha "5: mensagem: $(cat "$erro")"
for u in root sistema nobody; do
    rodar --conta "$u" leitor ligar
    esperar 3 "5: $u"
    [ "$(cat "$erro")" = "A conta $u é do sistema, não de uma pessoa." ] || falha "5: mensagem de $u: $(cat "$erro")"
    [ ! -e "$dir/$u" ] || falha "5: escreveu para $u"
done

# --- 6: bad names (exit 1) ----------------------------------------------------
for u in -x a/b A ""; do
    rodar --conta "$u" leitor ligar
    esperar 1 "6: nome '$u'"
done
[ -z "$(find "$raiz" -name '.*' -path '*acessibilidade*')" ] || falha "6: sobrou arquivo temporário"
[ ! -e "$raiz/etc/tabula/b" ] || falha "6: a/b escreveu fora da pasta"

# --- 7: --estado ------------------------------------------------------------------
rm -rf "$dir"
rodar --estado
esperar 0 "7: --estado sem pasta"
[ "$(cat "$saida")" = "Nenhuma conta com acessibilidade ligada." ] || falha "7: sem pasta: $(cat "$saida")"
rodar --conta professor leitor ligar
rodar --conta professor contraste ligar
rodar --conta criancas teclado ligar
rodar --conta alunos-fundamental dislexia ligar
# A stale file of a deleted account, and one with everything off.
printf 'LEITOR=sim\n' >"$dir/apagada"
printf 'LEITOR=nao\n' >"$dir/sistema"
rodar --estado
esperar 0 "7: --estado"
[ "$(cat "$saida")" = "alunos-fundamental: dislexia
criancas: teclado
professor: leitor contraste" ] || falha "7: --estado: $(cat "$saida")"

# --- 8: --autoteste ---------------------------------------------------------------
rm -rf "$dir"
rodar --autoteste criancas
esperar 0 "8: sem palavras"
[ ! -e "$dir/criancas" ] || falha "8: escreveu sem tabula.autoteste"
echo 'quiet tabula.autoteste.acessibilidade=contraste' >"$raiz/proc/cmdline"
rodar --autoteste criancas
[ ! -e "$dir/criancas" ] || falha "8: escreveu sem a palavra tabula.autoteste"
echo 'quiet tabula.autoteste' >"$raiz/proc/cmdline"
rodar --autoteste criancas
[ ! -e "$dir/criancas" ] || falha "8: escreveu sem lista"
echo 'quiet xtabula.autoteste tabula.autoteste.acessibilidade=contraste' >"$raiz/proc/cmdline"
rodar --autoteste criancas
[ ! -e "$dir/criancas" ] || falha "8: aceitou xtabula.autoteste"
echo 'quiet tabula.autoteste tabula.autoteste.acessibilidade=voz,texto-grande,contraste' >"$raiz/proc/cmdline"
rodar --autoteste criancas
esperar 0 "8: com as palavras"
conteudo nao nao sim sim nao | cmp -s - "$dir/criancas" || falha "8: conteúdo"
rodar --conta criancas texto-grande desligar
rodar --autoteste criancas
conteudo nao nao sim nao nao | cmp -s - "$dir/criancas" || falha "8: sobrescreveu um arquivo salvo"
for u in root ninguem -x; do
    rodar --autoteste "$u"
    esperar 0 "8: conta $u"
    [ ! -e "$dir/$u" ] || falha "8: escreveu para $u"
done
echo 'BOOT_IMAGE=/vmlinuz quiet' >"$raiz/proc/cmdline"

# --- 9: --tela-de-entrada desligar --------------------------------------------------
bin=$raiz/bin
mkdir -p "$bin"
REGISTRO=$raiz/chamadas
export REGISTRO
# runuser and dbus-run-session log their arguments and run what follows "--".
for p in runuser dbus-run-session; do
    cat >"$bin/$p" <<'EOF'
#!/bin/sh
echo "${0##*/} $*" >>"$REGISTRO"
while [ $# -gt 0 ] && [ "$1" != -- ]; do shift; done
shift
exec "$@"
EOF
done
cat >"$bin/dconf" <<'EOF'
#!/bin/sh
echo "dconf $*" >>"$REGISTRO"
EOF
cat >"$raiz/usr/libexec/tabula-base/preparar-sessao.d/70-acessibilidade" <<'EOF'
#!/bin/sh
echo "passo USER=${USER:-}" >>"$REGISTRO"
EOF
chmod 755 "$bin"/* "$raiz/usr/libexec/tabula-base/preparar-sessao.d/70-acessibilidade"
PATH=$bin:$PATH
USER=professor
export PATH USER
rodar --tela-de-entrada desligar
esperar 0 "9: desligar"
[ "$(cat "$REGISTRO")" = "runuser -u lightdm -- dbus-run-session -- dconf reset /x/dm/slick-greeter/screen-reader
dbus-run-session -- dconf reset /x/dm/slick-greeter/screen-reader
dconf reset /x/dm/slick-greeter/screen-reader
runuser -u lightdm -- dbus-run-session -- dconf reset /x/dm/slick-greeter/onscreen-keyboard
dbus-run-session -- dconf reset /x/dm/slick-greeter/onscreen-keyboard
dconf reset /x/dm/slick-greeter/onscreen-keyboard
runuser -u lightdm -- dbus-run-session -- dconf reset /x/dm/slick-greeter/high-contrast
dbus-run-session -- dconf reset /x/dm/slick-greeter/high-contrast
dconf reset /x/dm/slick-greeter/high-contrast
passo USER=" ] || falha "9: chamadas: $(cat "$REGISTRO")"
grep -v '^lightdm:' "$raiz/etc/passwd" >"$raiz/passwd" && mv "$raiz/passwd" "$raiz/etc/passwd"
rm -f "$REGISTRO"
rodar --tela-de-entrada desligar
esperar 3 "9: sem lightdm"
[ "$(cat "$erro")" = "A tela de entrada não está configurada neste computador." ] || falha "9: mensagem: $(cat "$erro")"
[ ! -e "$REGISTRO" ] || falha "9: sem lightdm chamou algo"

[ "$falhou" -eq 0 ] && echo "tabula-acessibilidade-aplicar: ok"
exit "$falhou"
