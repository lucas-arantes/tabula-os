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
exit "$falta"
