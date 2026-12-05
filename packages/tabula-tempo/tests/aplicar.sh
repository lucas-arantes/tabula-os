#!/bin/sh
# Tests tabula-tempo-aplicar against a fake root (TABULA_TEMPO_RAIZ): no root,
# systemd, timekpr or real accounts needed. Runs at package build and in lint.
set -u

pacote=$(cd "$(dirname "$0")/.." && pwd)
aplicar=$pacote/files/usr/sbin/tabula-tempo-aplicar
raiz=$(mktemp -d)
trap 'rm -rf "$raiz"' EXIT
export TABULA_TEMPO_RAIZ="$raiz"
# Messages with accents must compare the same everywhere.
export LC_ALL=C.UTF-8

falhou=0
falha() { echo "FALHOU: $*"; falhou=1; }

saida=$raiz/saida
erro=$raiz/erro
codigo=0

# rodar ARGS...: runs the applier, keeping stdout, stderr and the exit code.
# Afterwards etc/group mirrors the gpasswd commands logged so far, as the real
# group would.
rodar() {
    codigo=0
    sh "$aplicar" "$@" > "$saida" 2> "$erro" || codigo=$?
    membros=$(awk '$2 == "-a" { m[$3] = 1 } $2 == "-d" { delete m[$3] }
                   END { for (u in m) print u }' "$raiz/gpasswd.log" 2>/dev/null | sort | paste -sd, -)
    printf 'tabula-tempo:x:999:%s\n' "$membros" > "$raiz/etc/group"
}

limite_de() { cat "$raiz/etc/tabula/tempo/$1" 2>/dev/null; }
kpr() { echo "$raiz/var/lib/timekpr/config/timekpr.$1.conf"; }
segundos() { s=$1; echo "LIMITS_PER_WEEKDAYS = $s;$s;$s;$s;$s;$s;$s"; }
tem_linha() { grep -qxF -e "$2" "$1" 2>/dev/null; }
linhas() { gpasswd=$(wc -l < "$raiz/gpasswd.log" 2>/dev/null || echo 0); echo "$gpasswd"; }
modo() { echo "$1" > "$raiz/etc/tabula/modo"; }
assinatura() { stat -c '%i %Y.%y' "$1" 2>/dev/null; }

# --- fake root ---------------------------------------------------------------
mkdir -p "$raiz/etc/tabula" "$raiz/usr/share/tabula/perfis" "$raiz/usr/share/tabula-tempo" \
    "$raiz/var/lib/timekpr/config" "$raiz/proc"
cat > "$raiz/etc/passwd" <<'EOF'
root:x:0:0:root:/root:/bin/bash
criancas:x:1001:1001::/home/criancas:/bin/bash
alunos-fundamental:x:1002:1002::/home/alunos-fundamental:/bin/bash
alunos-medio:x:1003:1003::/home/alunos-medio:/bin/bash
professor:x:1000:1000::/home/professor:/bin/bash
EOF
echo 'tabula-tempo:x:999:' > "$raiz/etc/group"
printf 'USUARIO=criancas\nNOME_CASA="Crianças pequenas"\nTEMPO=sim\n' > "$raiz/usr/share/tabula/perfis/infantil.conf"
printf 'USUARIO=alunos-fundamental\nNOME_CASA="Crianças"\nTEMPO=sim\n' > "$raiz/usr/share/tabula/perfis/fundamental.conf"
printf 'USUARIO=alunos-medio\nNOME_CASA="Adolescentes"\nTEMPO=nao\n' > "$raiz/usr/share/tabula/perfis/medio.conf"
printf 'infantil\nfundamental\nmedio\n' > "$raiz/etc/tabula/contas"
modo casa
echo 'BOOT_IMAGE=/vmlinuz quiet' > "$raiz/proc/cmdline"
cp "$pacote/files/usr/share/tabula-tempo/timekpr.USUARIO.conf" "$raiz/usr/share/tabula-tempo/"
sed -e 's/@USUARIO@/professor/g' -e 's/@SEGUNDOS@/1800/g' \
    "$pacote/files/usr/share/tabula-tempo/timekpr.USUARIO.conf" > "$(kpr professor)"
cp "$(kpr professor)" "$raiz/professor.original"

# --- 1: casa, --definir criancas 60 -------------------------------------------
rodar --definir criancas 60
[ "$codigo" -eq 0 ] || falha "1: código $codigo ($(cat "$erro"))"
[ "$(limite_de criancas)" = 60 ] || falha "1: etc/tabula/tempo/criancas"
for l in "$(segundos 3600)" "LOCKOUT_TYPE = terminate" "TRACK_INACTIVE = True" "[criancas]" \
    "[criancas.PLAYTIME]" "##PLAYTIME_ACTIVITIES## Do NOT remove or alter this line!"; do
    tem_linha "$(kpr criancas)" "$l" || falha "1: falta no arquivo do timekpr: $l"
done
[ "$(cat "$raiz/var/lib/tabula-tempo/ativo" 2>/dev/null)" = criancas ] || falha "1: ativo"
[ "$(cat "$raiz/var/lib/tabula-tempo/contas" 2>/dev/null)" = "criancas
alunos-fundamental" ] || falha "1: contas"
tem_linha "$raiz/gpasswd.log" "gpasswd -a criancas tabula-tempo" || falha "1: gpasswd -a"
for u in alunos-fundamental alunos-medio; do
    [ ! -e "$(kpr "$u")" ] || falha "1: arquivo do timekpr criado para $u"
done
novos=$(find "$raiz/var/lib/timekpr/config" -type f | wc -l)
[ "$novos" -eq 2 ] || falha "1: $novos arquivos no timekpr (esperados 2)"

# --- 2: no args again: nothing rewritten ---------------------------------------
antes=$(assinatura "$(kpr criancas)")
n=$(linhas)
sleep 1
rodar
[ "$codigo" -eq 0 ] || falha "2: código $codigo"
[ "$(assinatura "$(kpr criancas)")" = "$antes" ] || falha "2: arquivo do timekpr reescrito"
[ "$(linhas)" = "$n" ] || falha "2: novo gpasswd"

# --- 3: escola ----------------------------------------------------------------
modo escola
rodar
[ "$codigo" -eq 0 ] || falha "3: código $codigo"
tem_linha "$(kpr criancas)" "$(segundos 86400)" || falha "3: criancas sem 86400"
[ ! -e "$raiz/var/lib/tabula-tempo/ativo" ] || falha "3: ativo existe"
[ ! -e "$raiz/var/lib/tabula-tempo/contas" ] || falha "3: contas existe"
[ "$(limite_de criancas)" = 60 ] || falha "3: limite salvo perdido"
tem_linha "$raiz/gpasswd.log" "gpasswd -d criancas tabula-tempo" || falha "3: gpasswd -d"

# --- 4: back to casa ------------------------------------------------------------
modo casa
rodar
[ "$codigo" -eq 0 ] || falha "4: código $codigo"
tem_linha "$(kpr criancas)" "$(segundos 3600)" || falha "4: criancas sem 3600"

# --- 5: escola refuses --definir -------------------------------------------------
modo escola
rodar --definir criancas 60
[ "$codigo" -eq 3 ] || falha "5: código $codigo"
[ "$(cat "$erro")" = "O tempo de tela só funciona no modo casa. Passe o computador para o modo casa na Central da Escola." ] ||
    falha "5: mensagem: $(cat "$erro")"
modo casa

# --- 6: accounts that cannot have a limit ----------------------------------------
for u in alunos-medio professor ninguem; do
    rodar --definir "$u" 60
    [ "$codigo" -eq 3 ] || falha "6: $u código $codigo"
    [ "$(cat "$erro")" = "A conta $u não pode ter limite de tempo de tela. Só as contas das crianças (Infantil e Fundamental) podem." ] ||
        falha "6: $u mensagem: $(cat "$erro")"
done

# --- 7: invalid minutes ------------------------------------------------------------
for m in 0 14 721 060 6a "" -5 1000; do
    rodar --definir criancas "$m"
    [ "$codigo" -eq 3 ] || falha "7: '$m' código $codigo"
    [ "$(cat "$erro")" = "O limite precisa ser um número inteiro de minutos, de 15 a 720." ] ||
        falha "7: '$m' mensagem: $(cat "$erro")"
done
[ "$(limite_de criancas)" = 60 ] || falha "7: limite salvo mudou"

# --- 8: invalid names ----------------------------------------------------------------
# 'a\cb': the refusal quotes it whole (printf, not dash's echo, which stops at \c).
for u in ../x Criancas -x "" 'a\cb'; do
    rodar --definir "$u" 60
    [ "$codigo" -eq 3 ] || falha "8: '$u' código $codigo"
    [ "$(cat "$erro")" = "O nome de conta \"$u\" não é válido." ] || falha "8: '$u' mensagem: $(cat "$erro")"
done

# Usage errors.
for args in "--definir criancas" "--remover" "--estado x" "--qualquer"; do
    # shellcheck disable=SC2086 # split on purpose
    rodar $args
    [ "$codigo" -eq 2 ] || falha "uso: '$args' código $codigo"
done

# --- 9: the adult's timekpr file was never touched -------------------------------------
cmp -s "$(kpr professor)" "$raiz/professor.original" || falha "9: timekpr.professor.conf mudou"

# --- 10: invalid saved limit ----------------------------------------------------------
echo abc > "$raiz/etc/tabula/tempo/criancas"
rodar
[ "$codigo" -eq 0 ] || falha "10: código $codigo"
grep -q "ignorando o limite de criancas: " "$erro" || falha "10: sem aviso: $(cat "$erro")"
tem_linha "$(kpr criancas)" "$(segundos 86400)" || falha "10: criancas sem 86400"
! grep -qx criancas "$raiz/var/lib/tabula-tempo/ativo" 2>/dev/null || falha "10: criancas em ativo"
echo 60 > "$raiz/etc/tabula/tempo/criancas"
rodar

# --- 12 (first part): --estado with a limit in force ----------------------------------
rodar --estado
[ "$codigo" -eq 0 ] || falha "12: código $codigo"
esperado="modo=casa servico=desconhecido limites=criancas:60, console=criancas,"
[ "$(cat "$saida")" = "$esperado" ] || falha "12: '$(cat "$saida")' (esperado '$esperado')"
cp "$(kpr criancas)" "$raiz/criancas.bom"
sed -i 's/^LIMITS_PER_WEEKDAYS = .*/LIMITS_PER_WEEKDAYS = 1;1;1;1;1;1;1/' "$(kpr criancas)"
rodar --estado
[ "$(cat "$saida")" = "$esperado divergente=criancas," ] || falha "12: divergente: '$(cat "$saida")'"
cp "$raiz/criancas.bom" "$(kpr criancas)"
# A user in ativo without valid minutes is left out of limites= (frozen format)
# and reported only as divergente.
echo abc > "$raiz/etc/tabula/tempo/criancas"
rodar --estado
[ "$(cat "$saida")" = "modo=casa servico=desconhecido limites=nenhum console=criancas, divergente=criancas," ] ||
    falha "12: limite inválido: '$(cat "$saida")'"
echo 60 > "$raiz/etc/tabula/tempo/criancas"

# --- 11: --remover twice ------------------------------------------------------------------
for vez in 1 2; do
    rodar --remover criancas
    [ "$codigo" -eq 0 ] || falha "11: vez $vez código $codigo"
done
[ ! -e "$raiz/etc/tabula/tempo/criancas" ] || falha "11: arquivo ainda existe"
tem_linha "$(kpr criancas)" "$(segundos 86400)" || falha "11: criancas sem 86400"

# --- 12 (second part): --estado without limits ---------------------------------------------
rodar --estado
[ "$(cat "$saida")" = "modo=casa servico=desconhecido limites=nenhum console=nenhum" ] ||
    falha "12: sem limites: '$(cat "$saida")'"

# --- 13: --desligar --------------------------------------------------------------------------
rodar --definir criancas 30
rodar --definir alunos-fundamental 45
tem_linha "$(kpr alunos-fundamental)" "$(segundos 2700)" || falha "13: alunos-fundamental sem 2700"
rodar --desligar
[ "$codigo" -eq 0 ] || falha "13: código $codigo"
for u in criancas alunos-fundamental; do
    tem_linha "$(kpr "$u")" "$(segundos 86400)" || falha "13: $u sem 86400"
done
[ ! -e "$raiz/var/lib/tabula-tempo/ativo" ] || falha "13: ativo existe"
[ ! -e "$raiz/var/lib/tabula-tempo/contas" ] || falha "13: contas existe"
if [ "$(limite_de criancas)" != 30 ] || [ "$(limite_de alunos-fundamental)" != 45 ]; then
    falha "13: limites salvos perdidos"
fi
[ -z "$(awk -F: '{ print $4 }' "$raiz/etc/group")" ] || falha "13: grupo não esvaziado"

# --- 14: profile removed, saved limit kept ----------------------------------------------------
rodar
tem_linha "$(kpr alunos-fundamental)" "$(segundos 2700)" || falha "14: preparação"
mv "$raiz/usr/share/tabula/perfis/fundamental.conf" "$raiz/fundamental.conf"
rodar
[ "$codigo" -eq 0 ] || falha "14: código $codigo"
tem_linha "$(kpr alunos-fundamental)" "$(segundos 86400)" || falha "14: alunos-fundamental sem 86400"
! grep -qx alunos-fundamental "$raiz/var/lib/tabula-tempo/ativo" 2>/dev/null || falha "14: em ativo"
mv "$raiz/fundamental.conf" "$raiz/usr/share/tabula/perfis/fundamental.conf"

# --- 15: --inicio with the self-test hook --------------------------------------------------------
rm -f "$raiz/etc/tabula/tempo/alunos-fundamental"
echo 60 > "$raiz/etc/tabula/tempo/criancas"
echo 'BOOT_IMAGE=/vmlinuz quiet tabula.autoteste tabula.tempo=15' > "$raiz/proc/cmdline"
rodar --inicio
[ "$codigo" -eq 0 ] || falha "15: código $codigo"
[ "$(limite_de criancas)" = 60 ] || falha "15: criancas mudou para $(limite_de criancas)"
[ "$(limite_de alunos-fundamental)" = 15 ] || falha "15: alunos-fundamental sem 15"
tem_linha "$(kpr alunos-fundamental)" "$(segundos 900)" || falha "15: alunos-fundamental sem 900"

# --- 16: --inicio without tabula.autoteste ---------------------------------------------------------
rm -f "$raiz/etc/tabula/tempo/alunos-fundamental"
echo 'BOOT_IMAGE=/vmlinuz quiet tabula.tempo=15' > "$raiz/proc/cmdline"
rodar --inicio
[ "$codigo" -eq 0 ] || falha "16: código $codigo"
[ ! -e "$raiz/etc/tabula/tempo/alunos-fundamental" ] || falha "16: limite escrito sem tabula.autoteste"

# --- 17: the shared minutes table, the same rows as the Central's test_estado.py ------------------
# The applier's helpers (everything before its first action) plus limite_salvo.
sed -n '/^limite_salvo()/q; p' "$aplicar" > "$raiz/funcoes"
sed -n '/^limite_salvo()/,/^}/p' "$aplicar" >> "$raiz/funcoes"
# Each row: the file content (printf %b escapes), then the minutes or "invalido".
while IFS='|' read -r conteudo resultado; do
    printf '%b' "$conteudo" > "$raiz/etc/tabula/tempo/criancas"
    codigo=0
    obtido=$(sh -c '. "$1"; limite_salvo criancas' sh "$raiz/funcoes" 2> /dev/null) || codigo=$?
    if [ "$resultado" = invalido ]; then
        if [ "$codigo" -eq 0 ] || [ -n "$obtido" ]; then
            falha "17: '$conteudo' deveria ser inválido, deu '$obtido'"
        fi
    else
        if [ "$codigo" -ne 0 ] || [ "$obtido" != "$resultado" ]; then
            falha "17: '$conteudo' deu '$obtido' ($codigo)"
        fi
    fi
done <<'EOF'
60\n|60
15|15
720|720
14|invalido
721|invalido
0|invalido
060|invalido
6a|invalido
abc|invalido
-5|invalido
|invalido
60 |invalido
60\r\n|invalido
90\n30\n|90
60\n\0377\n|60
EOF
rm -f "$raiz/etc/tabula/tempo/criancas"
codigo=0
sh -c '. "$1"; limite_salvo criancas' sh "$raiz/funcoes" > /dev/null 2>&1 || codigo=$?
[ "$codigo" -ne 0 ] || falha "17: arquivo ausente deveria ser inválido"

# --- 18: /etc/tabula/contas split on any blank, as tabula-filtro-aplicar and the Central do -------
echo 60 > "$raiz/etc/tabula/tempo/criancas"
echo 45 > "$raiz/etc/tabula/tempo/alunos-fundamental"
for contas in 'infantil\r\nfundamental\r\n' 'infantil fundamental\n' 'infantil \n\tfundamental\ninfantil'; do
    printf '%b' "$contas" > "$raiz/etc/tabula/contas"
    rodar
    [ "$codigo" -eq 0 ] || falha "18: '$contas' código $codigo"
    [ "$(cat "$raiz/var/lib/tabula-tempo/ativo" 2>/dev/null)" = "criancas
alunos-fundamental" ] || falha "18: '$contas' ativo: $(cat "$raiz/var/lib/tabula-tempo/ativo" 2>/dev/null)"
done
printf 'infantil\nfundamental\nmedio\n' > "$raiz/etc/tabula/contas"

[ "$falhou" -eq 0 ] && echo "aplicar.sh: tudo certo"
exit "$falhou"
