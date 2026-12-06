#!/bin/sh
# Tests the launcher's accessibility helper (data/acessibilidade-ajudante,
# installed as /usr/libexec/tabula-lancador/acessibilidade) without root or
# pkexec: stub id and getent, and a stub writer that logs its arguments.
# Runs at package build and in lint.
set -u

pacote=$(cd "$(dirname "$0")/.." && pwd)
ajudante=$pacote/data/acessibilidade-ajudante
raiz=$(mktemp -d)
trap 'rm -rf "$raiz"' EXIT
export LC_ALL=C.UTF-8
REGISTRO=$raiz/chamadas
export REGISTRO

falhou=0
falha() { echo "FALHOU: $*"; falhou=1; }

# id prints $ID_U for -u (0 by default). getent knows the account criancas
# (uid 1001) by number and, like the real one, by name.
mkdir -p "$raiz/bin"
cat >"$raiz/bin/id" <<'FIM'
#!/bin/sh
[ "$1" = -u ] && echo "${ID_U:-0}"
FIM
cat >"$raiz/bin/getent" <<'FIM'
#!/bin/sh
[ "$1" = passwd ] || exit 2
case "$2" in 1001 | criancas) ;; *) exit 2 ;; esac
echo 'criancas:x:1001:1001:Crianças pequenas:/home/criancas:/bin/bash'
FIM
cat >"$raiz/aplicar" <<'FIM'
#!/bin/sh
echo "$*" >>"$REGISTRO"
exit "${SAIDA_APLICAR:-0}"
FIM
chmod 755 "$raiz/bin/id" "$raiz/bin/getent" "$raiz/aplicar"
PATH="$raiz/bin:$PATH"
export TABULA_ACESSIBILIDADE_APLICAR="$raiz/aplicar"

codigo=0
erro=$raiz/erro
# rodar UID ARGS...: runs the helper with PKEXEC_UID=UID ("-" leaves it unset).
rodar() {
    u=$1
    shift
    rm -f "$REGISTRO"
    codigo=0
    if [ "$u" = - ]; then
        (unset PKEXEC_UID && sh "$ajudante" "$@") 2>"$erro" || codigo=$?
    else
        PKEXEC_UID=$u sh "$ajudante" "$@" 2>"$erro" || codigo=$?
    fi
}
esperar() { [ "$codigo" -eq "$1" ] || falha "$2: código $codigo, esperado $1 ($(cat "$erro"))"; }
nada() { [ ! -e "$REGISTRO" ] || falha "$1: chamou o gravador ($(cat "$REGISTRO"))"; }

# Who asked: PKEXEC_UID must be a known number.
for u in - "" criancas abc 10a -1 "1001 " 9999; do
    rodar "$u" definir teclado ligar
    esperar 1 "PKEXEC_UID '$u'"
    nada "PKEXEC_UID '$u'"
done

# Only root (through pkexec).
export ID_U=1001
rodar 1001 verificar
esperar 1 "sem root"
unset ID_U

rodar 1001 verificar
esperar 0 "verificar"
nada "verificar"

rodar 1001 definir teclado ligar
esperar 0 "definir teclado ligar"
[ "$(cat "$REGISTRO" 2>/dev/null)" = "--conta criancas teclado ligar" ] ||
    falha "definir teclado ligar: gravador chamado com '$(cat "$REGISTRO" 2>/dev/null)'"
for r in leitor teclado contraste texto-grande dislexia; do
    rodar 1001 definir "$r" desligar
    esperar 0 "definir $r desligar"
    [ "$(cat "$REGISTRO" 2>/dev/null)" = "--conta criancas $r desligar" ] || falha "definir $r desligar"
done

# The writer's refusal comes back as it is.
export SAIDA_APLICAR=3
rodar 1001 definir leitor ligar
esperar 3 "recusa do gravador"
unset SAIDA_APLICAR

# Bad feature, value or argument count.
for args in "definir" "definir teclado" "definir teclado ligar sim" "definir TECLADO ligar" \
    "definir texto_grande ligar" "definir tudo ligar" "definir --conta ligar" "definir teclado on" \
    "definir teclado alternar" "verificar extra" "ligar teclado" ""; do
    # shellcheck disable=SC2086 # the words are the arguments
    rodar 1001 $args
    esperar 1 "argumentos '$args'"
    nada "argumentos '$args'"
done

# Without tabula-acessibilidade the helper says so.
TABULA_ACESSIBILIDADE_APLICAR=$raiz/nao-existe
rodar 1001 definir leitor ligar
esperar 1 "sem tabula-acessibilidade"
grep -q "a acessibilidade não está instalada" "$erro" || falha "sem tabula-acessibilidade: mensagem '$(cat "$erro")'"

if [ "$falhou" -eq 0 ]; then echo "PASS: ajudante de acessibilidade do lançador"; fi
exit "$falhou"
