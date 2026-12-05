#!/bin/sh
# Tests the part of files/usr/libexec/tabula-tempo/cliente that sets timekprc's
# own settings (ajustar_cliente) in a temporary HOME. Runs at package build and
# in lint.
set -u

pacote=$(cd "$(dirname "$0")/.." && pwd)
cliente=$pacote/files/usr/libexec/tabula-tempo/cliente
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT

falhou=0
falha() { echo "FALHOU: $*"; falhou=1; }

# Only the setting and the function: the rest of the script needs a session.
sed -n '/^CONFIG_CLIENTE=/,/^}/p' "$cliente" > "$temp/funcoes"
grep -q '^ajustar_cliente()' "$temp/funcoes" || { echo "FALHOU: ajustar_cliente não encontrado"; exit 1; }

# rodar HOME: runs ajustar_cliente with that HOME.
rodar() { HOME=$1 sh -c '. "$1"; ajustar_cliente' sh "$temp/funcoes"; }
conf() { echo "$1/.config/timekpr/timekpr.conf"; }
valor() { sed -n "s/^$2 = //p" "$(conf "$1")"; }
esperados() {
    [ "$(valor "$1" SHOW_ALL_NOTIFICATIONS)" = False ] || falha "$2: SHOW_ALL_NOTIFICATIONS"
    [ "$(valor "$1" NOTIFICATION_LEVELS)" = '86400[3];3600[3];1800[2];600[1];300[1]' ] ||
        falha "$2: NOTIFICATION_LEVELS"
    [ "$(valor "$1" NOTIFICATION_TIMEOUT)" = 10 ] || falha "$2: NOTIFICATION_TIMEOUT"
    for chave in SHOW_ALL_NOTIFICATIONS NOTIFICATION_LEVELS NOTIFICATION_TIMEOUT; do
        n=$(grep -c "^$chave =" "$(conf "$1")")
        [ "$n" -eq 1 ] || falha "$2: $chave aparece $n vezes"
    done
    [ "$(head -n 1 "$(conf "$1")")" = '[CONFIG]' ] || falha "$2: falta [CONFIG] no começo"
    [ -z "$(find "$1/.config/timekpr" -name '.timekpr.conf.*')" ] || falha "$2: sobrou arquivo temporário"
}

# --- 1: no file yet ------------------------------------------------------------
mkdir -p "$temp/novo"
rodar "$temp/novo"
esperados "$temp/novo" 1

# --- 2: a file timekprc wrote: other settings are kept -------------------------
mkdir -p "$temp/antigo/.config/timekpr"
cat > "$(conf "$temp/antigo")" <<'EOF'
[CONFIG]
# client application configuration file
# NOTE: this file is not intended to be edited manually, however, if it is, please restart application

# user logging level (1 - normal, 2 - debug, 3 - extra debug)
LOG_LEVEL = 1
# whether to show limit change notification
SHOW_LIMIT_NOTIFICATION = True
# whether to show all notifications or important ones only
SHOW_ALL_NOTIFICATIONS = True
# whether to show seconds in label (if DE supports it)
SHOW_SECONDS = False
# whether to use speech notifications
USE_SPEECH_NOTIFICATIONS = False
# how long regular notifications should be displayed (in seconds)
NOTIFICATION_TIMEOUT = 3
# how long critical notifications should be displayed (in seconds)
NOTIFICATION_TIMEOUT_CRITICAL = 10
# use notification sounds for notifications
USE_NOTIFICATION_SOUNDS = False
# user configured notification levels in form of level[priority];...
NOTIFICATION_LEVELS = 3600[3];1800[2];600[1];300[0]
# user configured PlayTime notification levels in form of level[priority];...
PLAYTIME_NOTIFICATION_LEVELS = 180[1]

EOF
rodar "$temp/antigo"
esperados "$temp/antigo" 2
for l in "LOG_LEVEL = 1" "SHOW_LIMIT_NOTIFICATION = True" "SHOW_SECONDS = False" \
    "NOTIFICATION_TIMEOUT_CRITICAL = 10" "PLAYTIME_NOTIFICATION_LEVELS = 180[1]"; do
    grep -qxF -e "$l" "$(conf "$temp/antigo")" || falha "2: perdeu a linha: $l"
done

# --- 3: running again changes nothing -----------------------------------------
cp "$(conf "$temp/antigo")" "$temp/antes"
rodar "$temp/antigo"
cmp -s "$temp/antes" "$(conf "$temp/antigo")" || falha "3: o arquivo mudou na segunda vez"

# --- 4: a file timekprc cannot read is replaced -------------------------------
mkdir -p "$temp/estragado/.config/timekpr"
printf 'lixo\nSHOW_ALL_NOTIFICATIONS = True\n' > "$(conf "$temp/estragado")"
rodar "$temp/estragado"
esperados "$temp/estragado" 4
! grep -q lixo "$(conf "$temp/estragado")" || falha "4: manteve o conteúdo estragado"

# --- 5: a HOME it cannot write: no error, still returns 0 ----------------------
if [ "$(id -u)" -ne 0 ]; then
    mkdir -p "$temp/fechado"
    chmod 555 "$temp/fechado"
    rodar "$temp/fechado" 2> "$temp/erro" || falha "5: código diferente de 0"
    [ ! -s "$temp/erro" ] || falha "5: escreveu erro: $(cat "$temp/erro")"
    chmod 755 "$temp/fechado"
fi

[ "$falhou" -eq 0 ] && echo "cliente.sh: tudo certo"
exit "$falhou"
