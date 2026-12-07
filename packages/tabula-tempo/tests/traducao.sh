#!/bin/sh
# Fails when a message the children see is not translated, or when its
# translation sends the child to look something up.
set -eu
pasta=$(cd "$(dirname "$0")/.." && pwd)
traduzidas=$(mktemp); exigidas=$(mktemp); janela=$(mktemp); pares=$(mktemp); avisos=$(mktemp); procurar=$(mktemp)
trap 'rm -f "$traduzidas" "$exigidas" "$janela" "$pares" "$avisos" "$procurar"' EXIT

# One line per entry: the msgid in .po-escaped form, continuation lines joined.
juntar() {
    awk '/^msgid "/ { if (id != "") print id; s = $0; sub(/^msgid "/, "", s); sub(/"$/, "", s); id = s; dentro = 1; next }
         /^"/ && dentro { s = $0; sub(/^"/, "", s); sub(/"$/, "", s); id = id s; next }
         { dentro = 0 }
         END { if (id != "") print id }'
}

msgattrib --translated --no-fuzzy --no-obsolete "$pasta/po/pt_BR.po" | juntar > "$traduzidas"
# The client window. msggrep matches the whole reference path, and its "*"
# does not cross a "/", so the path is spelled out.
msggrep -N 'resource/client/forms/client.glade' "$pasta/po/timekpr.pot" | juntar > "$janela"
[ -s "$janela" ] || { echo "nenhuma mensagem da janela do timekpr encontrada no .pot" >&2; exit 1; }
{ grep -v -e '^#' -e '^$' "$pasta/po/obrigatorias" || true; cat "$janela"; } > "$exigidas"
falta=0
while IFS= read -r msgid; do
    grep -qxF -e "$msgid" "$traduzidas" || { echo "falta traduzir: $msgid" >&2; falta=1; }
done < "$exigidas"

# The Infantil session has no clock, tray icon or time window, so a notice must
# not send the child to look up the time or the limit. One line per entry:
# msgid TAB msgstr (the first form of a plural), both .po-escaped with
# continuation lines joined.
awk '/^msgid "/ { campo = "id"; s = $0; sub(/^msgid "/, "", s); sub(/"$/, "", s); id = s; str = ""; next }
     /^msgid_plural / { campo = ""; next }
     /^msgstr(\[0\])? "/ { campo = "str"; s = $0; sub(/^msgstr(\[0\])? "/, "", s); sub(/"$/, "", s); str = s; next }
     /^msgstr\[/ { campo = ""; next }
     /^"/ && campo == "id" { s = $0; sub(/^"/, "", s); sub(/"$/, "", s); id = id s; next }
     /^"/ && campo == "str" { s = $0; sub(/^"/, "", s); sub(/"$/, "", s); str = str s; next }
     { if (id != "") print id "\t" str; id = ""; campo = "" }
     END { if (id != "") print id "\t" str }' "$pasta/po/pt_BR.po" > "$pares"
grep -v -e '^#' -e '^$' "$pasta/po/obrigatorias" > "$avisos"
# The msgids come from a file: awk -v would turn their \" and \n into other characters.
awk -F '\t' 'NR == FNR { aviso[$0] = 1; next }
     ($1 in aviso) && tolower($2) ~ /(^|[^[:alpha:]])(veja|olhe|confira|consulte)([^[:alpha:]]|$)/ { print $1 " -> " $2 }' \
    "$avisos" "$pares" > "$procurar"
if [ -s "$procurar" ]; then
    sed 's/^/manda a criança procurar algo que a sessão Infantil não mostra: /' "$procurar" >&2
    falta=1
fi

# The time-left notice is three messages joined with spaces. xfce4-notifyd
# wraps it at about a thirtieth of the screen width: at 1024x768, 40
# characters of Tabula's font fit on one line ("Tempo restante: 0 horas, 4
# minutos e 59 segundos", 48, left "segundos" alone on a second line). The
# longest notice the warnings show is the one with 0 hours, 59 minutes and 59
# seconds. Each number is followed by a non-breaking space, so a narrower
# screen never splits it from its unit; the final countdown's seconds too.
nb=$(printf '\302\240')
formas() { # msgid: its msgstr[0] and msgstr[1], one per line
    awk -v id="msgid \"$1\"" '$0 == id { achou = 1; next }
         achou && /^msgstr\[[01]\] "/ { s = $0; sub(/^msgstr\[[01]\] "/, "", s); sub(/"$/, "", s); print s; next }
         achou && /^$/ { exit }' "$pasta/po/pt_BR.po"
}
for msgid in 'You have %(n)s hour' '%(n)s minute' '%(n)s second left' '%(n)s second'; do
    [ "$(formas "$msgid" | wc -l)" -eq 2 ] || { echo "aviso de tempo: \"$msgid\" sem as duas formas" >&2; falta=1; }
    formas "$msgid" | grep -v -F "%(n)s$nb" | sed "s/^/aviso de tempo: falta o espaço que não quebra depois do número em: /" >&2
    if formas "$msgid" | grep -q -v -F "%(n)s$nb"; then falta=1; fi
done
aviso=$(printf '%s %s %s' "$(formas 'You have %(n)s hour' | sed -n 2p | sed 's/%(n)s/0/')" \
    "$(formas '%(n)s minute' | sed -n 2p | sed 's/%(n)s/59/')" \
    "$(formas '%(n)s second left' | sed -n 2p | sed 's/%(n)s/59/')")
tamanho=$(printf '%s' "$aviso" | LC_ALL=C.UTF-8 wc -m)
if [ "$tamanho" -gt 40 ]; then
    echo "aviso de tempo com $tamanho caracteres (no máximo 40 cabem numa linha): $aviso" >&2
    falta=1
fi
exit "$falta"
