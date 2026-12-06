#!/bin/sh
# Tests tabula-acessibilidade (the dispatcher) and the login step
# 70-acessibilidade against a fake root, a fake runtime folder and stub
# modules: no session, greeter or root needed. Runs at package build and in
# lint.
set -u

pacote=$(cd "$(dirname "$0")/.." && pwd)
despachante=$pacote/files/usr/bin/tabula-acessibilidade
passo=$pacote/files/usr/libexec/tabula-base/preparar-sessao.d/70-acessibilidade
raiz=$(mktemp -d)
trap 'rm -rf "$raiz"' EXIT
export LC_ALL=C.UTF-8
export TABULA_ACESSIBILIDADE_RAIZ="$raiz/raiz"
export TABULA_ACESSIBILIDADE_MODULOS="$raiz/modulos"
export XDG_RUNTIME_DIR="$raiz/run-user"
unset TABULA_ACESSIBILIDADE
REGISTRO=$raiz/chamadas
export REGISTRO

falhou=0
falha() { echo "FALHOU: $*"; falhou=1; }

saida=$raiz/saida
erro=$raiz/erro
codigo=0
eu=$(id -un)
contas=$raiz/raiz/etc/tabula/acessibilidade
entrada=$raiz/raiz/run/tabula-acessibilidade/tela-de-entrada
cmdline=$raiz/raiz/proc/cmdline
sessao=$XDG_RUNTIME_DIR/tabula-acessibilidade/sessao

# rodar ARGS...: runs the dispatcher. AMB holds extra environment for this
# run only, as VAR=VALUE items separated by ";" (AMB="X=a b;Y=" rodar ...).
AMB=
rodar() {
    codigo=0
    # shellcheck disable=SC2086
    (IFS=';' && set -f && exec env $AMB sh "$despachante" "$@") >"$saida" 2>"$erro" || codigo=$?
    AMB=
}
esperar() { [ "$codigo" -eq "$1" ] || falha "$2: código $codigo, esperado $1 ($(cat "$erro"))"; }
igual() { [ "$(cat "$saida")" = "$1" ] || falha "$2: saída '$(cat "$saida")', esperada '$1'"; }
limpar() {
    rm -rf "$contas" "$entrada" "$XDG_RUNTIME_DIR" "$REGISTRO"
    echo 'BOOT_IMAGE=/vmlinuz quiet' >"$cmdline"
    mkdir -p "$contas" "${entrada%/*}" "$XDG_RUNTIME_DIR"
}
chamadas() { cat "$REGISTRO" 2>/dev/null; }

# Stub modules log their name and arguments. "estado" prints $ESTADO_<NAME>;
# ligar/desligar/iniciar exit with $SAIDA_<NAME> (0 when unset).
mkdir -p "$TABULA_ACESSIBILIDADE_MODULOS" "$raiz/raiz/proc"
for m in leitor teclado visual; do
    cat >"$TABULA_ACESSIBILIDADE_MODULOS/$m" <<'EOF'
#!/bin/sh
nome=${0##*/}
echo "$nome $*" >>"$REGISTRO"
if [ "$1" = estado ]; then eval "echo \"\${ESTADO_$nome:-}\""; exit 0; fi
eval "exit \${SAIDA_$nome:-0}"
EOF
    chmod 755 "$TABULA_ACESSIBILIDADE_MODULOS/$m"
done

# --- 1: each source alone ---------------------------------------------------------
limpar
rodar ao-entrar
esperar 0 "1: nada"
igual "" "1: nada"
printf 'CONTRASTE=sim\n' >"$contas/$eu"
rodar ao-entrar; igual "contraste" "1: conta"
rodar origem contraste; igual "conta" "1: origem conta"
rodar origem leitor; igual "" "1: origem vazia"
limpar
printf 'LEITOR=nao\nTECLADO=sim\n' >"$entrada"
rodar ao-entrar; igual "teclado" "1: tela de entrada"
rodar origem teclado; igual "tela-de-entrada" "1: origem tela de entrada"
# The login screen's file carries only the reader and the keyboard.
printf 'CONTRASTE=sim\n' >>"$entrada"
rodar ao-entrar; igual "teclado" "1: contraste vindo da tela de entrada"
limpar
echo 'BOOT_IMAGE=/vmlinuz tabula.acessibilidade=dislexia,voz,leitor quiet' >"$cmdline"
rodar ao-entrar; igual "leitor dislexia" "1: início"
rodar origem dislexia; igual "inicio" "1: origem início"
echo 'quiet tabula.acessibilidade=texto-grande' >"$cmdline"
rodar ao-entrar; igual "texto-grande" "1: início no fim da linha"

# --- 2: look-alike words do not match ---------------------------------------------
echo 'quiet xtabula.acessibilidade=leitor tabula.acessibilidadex=leitor tabula.acessibilidade.x=leitor' >"$cmdline"
rodar ao-entrar; igual "" "2: palavras parecidas"

# --- 3: only an exact KEY=sim line counts -------------------------------------------
limpar
printf 'LEITOR=sim\r\nTECLADO=yes\nCONTRASTE=Sim\n TEXTO_GRANDE=sim\nDISLEXIA=sim \n' >"$contas/$eu"
printf 'LEITOR=sim\r\nTECLADO=yes\n' >"$entrada"
rodar ao-entrar; igual "" "3: CR, yes, Sim e espaços"

# --- 4: every source mixed, in feature order -----------------------------------------
limpar
printf 'DISLEXIA=sim\nLEITOR=sim\n' >"$contas/$eu"
printf 'LEITOR=sim\nTECLADO=sim\n' >"$entrada"
echo 'quiet tabula.acessibilidade=texto-grande,contraste,leitor' >"$cmdline"
rodar ao-entrar; igual "leitor teclado contraste texto-grande dislexia" "4: ordem"
rodar origem leitor; igual "conta tela-de-entrada inicio" "4: três origens"
# Another account's file is not this one's.
limpar
printf 'LEITOR=sim\n' >"$contas/outra-conta"
rodar ao-entrar; igual "" "4: arquivo de outra conta"

# --- 5: estado and TABULA_ACESSIBILIDADE ----------------------------------------------
limpar
printf 'CONTRASTE=sim\n' >"$contas/$eu"
rodar estado
esperar 0 "5: estado"
igual "LEITOR=nao
TECLADO=nao
CONTRASTE=sim
TEXTO_GRANDE=nao
DISLEXIA=nao" "5: estado calculado"
AMB="TABULA_ACESSIBILIDADE=" rodar estado
igual "LEITOR=nao
TECLADO=nao
CONTRASTE=nao
TEXTO_GRANDE=nao
DISLEXIA=nao" "5: variável vazia ganha dos arquivos"
AMB="TABULA_ACESSIBILIDADE=leitor dislexia" rodar estado
igual "LEITOR=sim
TECLADO=nao
CONTRASTE=nao
TEXTO_GRANDE=nao
DISLEXIA=sim" "5: variável"

# --- 6: ligar/desligar record the session change only on exit 0 -------------------------
limpar
rodar ligar contraste
esperar 0 "6: ligar"
[ "$(chamadas)" = "visual ligar contraste" ] || falha "6: chamada: $(chamadas)"
[ "$(cat "$sessao")" = "CONTRASTE=sim" ] || falha "6: sessão: $(cat "$sessao")"
[ "$(stat -c %a "${sessao%/*}")" = 700 ] || falha "6: modo da pasta da sessão"
rodar ligar leitor
rodar desligar contraste
[ "$(cat "$sessao")" = "LEITOR=sim
CONTRASTE=nao" ] || falha "6: a última linha vale: $(cat "$sessao")"
rodar estado
igual "LEITOR=sim
TECLADO=nao
CONTRASTE=nao
TEXTO_GRANDE=nao
DISLEXIA=nao" "6: estado com mudanças da sessão"
AMB="TABULA_ACESSIBILIDADE=contraste texto-grande" rodar estado
igual "LEITOR=sim
TECLADO=nao
CONTRASTE=nao
TEXTO_GRANDE=sim
DISLEXIA=nao" "6: mudanças da sessão por cima da variável"
AMB="SAIDA_teclado=3" rodar ligar teclado
esperar 3 "6: módulo recusou"
grep -q '^TECLADO=' "$sessao" && falha "6: guardou uma mudança recusada"
AMB="SAIDA_visual=7" rodar desligar dislexia
esperar 7 "6: código do módulo"
grep -q '^DISLEXIA=' "$sessao" && falha "6: guardou uma mudança que falhou"
[ ! -e "$sessao.novo" ] || falha "6: sobrou sessao.novo"

# --- 7: a missing module -------------------------------------------------------------------
limpar
mv "$TABULA_ACESSIBILIDADE_MODULOS/teclado" "$raiz/teclado"
rodar ligar teclado
esperar 4 "7: módulo ausente"
[ "$(cat "$erro")" = "Esse recurso não está instalado neste computador." ] || falha "7: mensagem: $(cat "$erro")"
[ ! -e "$sessao" ] || falha "7: guardou sem módulo"
rodar alternar teclado
esperar 4 "7: alternar sem módulo"
mv "$raiz/teclado" "$TABULA_ACESSIBILIDADE_MODULOS/teclado"

# --- 8: alternar ---------------------------------------------------------------------------
limpar
AMB="ESTADO_leitor=ligado" rodar alternar leitor
esperar 0 "8: alternar ligado"
[ "$(chamadas)" = "leitor estado leitor
leitor desligar leitor" ] || falha "8: ligado: $(chamadas)"
limpar
AMB="ESTADO_leitor=desligado;TABULA_ACESSIBILIDADE=leitor" rodar alternar leitor
[ "$(chamadas)" = "leitor estado leitor
leitor ligar leitor" ] || falha "8: desligado (o módulo vale mais que a variável): $(chamadas)"
limpar
AMB="ESTADO_visual=desconhecido;TABULA_ACESSIBILIDADE=contraste" rodar alternar contraste
[ "$(chamadas | tail -n 1)" = "visual desligar contraste" ] || falha "8: desconhecido e ligado: $(chamadas)"
rodar alternar contraste
[ "$(chamadas | tail -n 1)" = "visual ligar contraste" ] || falha "8: desconhecido, depois da sessão: $(chamadas)"
limpar
rodar alternar texto-grande
[ "$(chamadas | tail -n 1)" = "visual ligar texto-grande" ] || falha "8: sem resposta: $(chamadas)"

# --- 9: iniciar-sessao and encerrar-sessao ---------------------------------------------------
limpar
mkdir -p "${sessao%/*}"
printf 'CONTRASTE=nao\n' >"$sessao"
AMB="SAIDA_visual=1" rodar iniciar-sessao
esperar 0 "9: iniciar com módulo falhando"
[ "$(chamadas)" = "visual iniciar
leitor iniciar
teclado iniciar" ] || falha "9: ordem: $(chamadas)"
[ ! -e "$sessao" ] || falha "9: não apagou a sessão"
# The modules see the login set.
cat >"$raiz/visual" <<'EOF'
#!/bin/sh
echo "visual $* [${TABULA_ACESSIBILIDADE-indefinida}]" >>"$REGISTRO"
EOF
chmod 755 "$raiz/visual"
cp "$TABULA_ACESSIBILIDADE_MODULOS/visual" "$raiz/visual.original"
cp "$raiz/visual" "$TABULA_ACESSIBILIDADE_MODULOS/visual"
limpar
printf 'DISLEXIA=sim\n' >"$contas/$eu"
rodar iniciar-sessao
[ "$(chamadas | head -n 1)" = "visual iniciar [dislexia]" ] || falha "9: variável calculada: $(chamadas)"
limpar
AMB="TABULA_ACESSIBILIDADE=leitor" rodar iniciar-sessao
[ "$(chamadas | head -n 1)" = "visual iniciar [leitor]" ] || falha "9: variável dada: $(chamadas)"
cp "$raiz/visual.original" "$TABULA_ACESSIBILIDADE_MODULOS/visual"
limpar
AMB="SAIDA_teclado=1;SAIDA_leitor=1" rodar encerrar-sessao
esperar 0 "9: encerrar"
[ "$(chamadas)" = "teclado encerrar
leitor encerrar" ] || falha "9: encerrar: $(chamadas)"
# With no modules at all, nothing runs and ligar says it is not installed.
limpar
AMB="TABULA_ACESSIBILIDADE_MODULOS=$raiz/nenhum" rodar iniciar-sessao
esperar 0 "9: iniciar sem módulos"
AMB="TABULA_ACESSIBILIDADE_MODULOS=$raiz/nenhum" rodar encerrar-sessao
esperar 0 "9: encerrar sem módulos"
AMB="TABULA_ACESSIBILIDADE_MODULOS=$raiz/nenhum" rodar ligar contraste
esperar 4 "9: ligar sem módulos"
[ -z "$(chamadas)" ] || falha "9: sem módulos chamou algo: $(chamadas)"

# --- 10: usage errors (exit 2) ------------------------------------------------------------------
for args in "" "outra" "estado a" "ao-entrar a" "origem" "origem voz" "ligar" "ligar voz" \
    "desligar leitor a" "alternar" "alternar Leitor" "iniciar-sessao a"; do
    # shellcheck disable=SC2086
    rodar $args
    esperar 2 "10: '$args'"
    grep -q 'Usage\|tabula-acessibilidade estado' "$erro" || falha "10: '$args' sem uso: $(cat "$erro")"
done

# --- 11: the login step 70-acessibilidade -------------------------------------------------------
bin=$raiz/bin
mkdir -p "$bin"
# runuser logs and runs what follows "--"; dconf answers $DCONF_<KEY>, where
# "falha" fails and "nada" prints nothing.
cat >"$bin/runuser" <<'EOF'
#!/bin/sh
echo "runuser $1 $2" >>"$REGISTRO"
while [ $# -gt 0 ] && [ "$1" != -- ]; do shift; done
shift
exec "$@"
EOF
cat >"$bin/dconf" <<'EOF'
#!/bin/sh
echo "dconf $* [$DCONF_PROFILE]" >>"$REGISTRO"
case "$2" in
    */screen-reader) r=${DCONF_LEITOR:-nada} ;;
    */onscreen-keyboard) r=${DCONF_TECLADO:-nada} ;;
    *) r=nada ;;
esac
case "$r" in falha) exit 1 ;; nada) exit 0 ;; esac
echo "$r"
EOF
cat >"$bin/aplicar" <<'EOF'
#!/bin/sh
echo "aplicar $*" >>"$REGISTRO"
exit 1
EOF
chmod 755 "$bin"/*

# rodar_passo [VAR=VALUE...]: runs the step with the stubs.
rodar_passo() {
    codigo=0
    env -u USER PATH="$bin:$PATH" TABULA_ACESSIBILIDADE_APLICAR="$bin/aplicar" "$@" sh "$passo" \
        >"$saida" 2>"$erro" || codigo=$?
}
limpar
rm -rf "${entrada%/*}"
rodar_passo USER=criancas DCONF_LEITOR=true DCONF_TECLADO=false
esperar 0 "11: true/false"
[ "$(cat "$entrada")" = "LEITOR=sim
TECLADO=nao" ] || falha "11: conteúdo: $(cat "$entrada")"
[ "$(stat -c %a "$entrada")" = 644 ] || falha "11: modo do arquivo"
[ "$(stat -c %a "${entrada%/*}")" = 755 ] || falha "11: modo da pasta"
grep -qx 'runuser -u lightdm' "$REGISTRO" || falha "11: não leu como lightdm: $(chamadas)"
grep -qx 'dconf read /x/dm/slick-greeter/screen-reader \[/usr/share/tabula-acessibilidade/dconf-tela-de-entrada\]' \
    "$REGISTRO" || falha "11: perfil do dconf: $(chamadas)"
[ "$(chamadas | tail -n 1)" = "aplicar --autoteste criancas" ] || falha "11: gancho do autoteste: $(chamadas)"
if [ -s "$saida" ] || [ -s "$erro" ]; then falha "11: escreveu algo"; fi
for caso in "falha true" "nada falha" "true true"; do
    # shellcheck disable=SC2086
    set -- $caso
    rm -f "$REGISTRO"
    rodar_passo DCONF_LEITOR="$1" DCONF_TECLADO="$2"
    esperar 0 "11: $caso"
    l=nao; [ "$1" = true ] && l=sim
    t=nao; [ "$2" = true ] && t=sim
    [ "$(cat "$entrada")" = "LEITOR=$l
TECLADO=$t" ] || falha "11: $caso: $(cat "$entrada")"
    chamadas | grep -q '^aplicar' && falha "11: sem USER chamou o gancho"
done
[ -z "$(find "${entrada%/*}" -name '.*' -type f)" ] || falha "11: sobrou arquivo temporário"
# A folder that cannot be made: still exit 0, and the hook still runs.
limpar
rm -rf "$raiz/raiz/run"
: >"$raiz/raiz/run"
rodar_passo USER=criancas DCONF_LEITOR=true
esperar 0 "11: sem pasta"
[ "$(chamadas | tail -n 1)" = "aplicar --autoteste criancas" ] || falha "11: gancho sem pasta: $(chamadas)"
rm -f "$raiz/raiz/run"

[ "$falhou" -eq 0 ] && echo "tabula-acessibilidade: ok"
exit "$falhou"
