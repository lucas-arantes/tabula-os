#!/bin/sh
# Tests /etc/X11/Xsession.d/41tabula-acessibilidade: Xsession sources it with
# "set -e", so it must never fail, and it exports the login set from the
# dispatcher. The dispatcher's path is swapped for a stub. Runs at package
# build and in lint.
set -u

pacote=$(cd "$(dirname "$0")/.." && pwd)
script=$pacote/files/etc/X11/Xsession.d/41tabula-acessibilidade
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export LC_ALL=C.UTF-8

falhou=0
falha() { echo "FALHOU: $*"; falhou=1; }

grep -q '/usr/bin/tabula-acessibilidade' "$script" || falha "o script não chama /usr/bin/tabula-acessibilidade"

# copia DISPATCHER: the script with the dispatcher's path replaced.
copia() { sed "s|/usr/bin/tabula-acessibilidade|$1|g" "$script" >"$tmp/41"; }

# sessao: sources the copy under sh -e, like Xsession, and prints whether the
# variable is set and exported, and its value.
cat >"$tmp/xsession" <<'EOF'
. "$1"
echo fim
env | grep '^TABULA_ACESSIBILIDADE=' || echo nao-exportada
EOF
sessao() { env -u TABULA_ACESSIBILIDADE sh -e "$tmp/xsession" "$tmp/41" 2>"$tmp/erro"; }

# 1: a dispatcher that answers.
cat >"$tmp/despachante" <<'EOF'
#!/bin/sh
[ "$*" = ao-entrar ] || exit 2
echo "leitor contraste"
EOF
chmod 755 "$tmp/despachante"
copia "$tmp/despachante"
[ "$(sessao)" = "fim
TABULA_ACESSIBILIDADE=leitor contraste" ] || falha "1: $(sessao)"
[ ! -s "$tmp/erro" ] || falha "1: stderr: $(cat "$tmp/erro")"

# 2: nothing on: exported and empty.
printf '#!/bin/sh\necho\n' >"$tmp/despachante"
[ "$(sessao)" = "fim
TABULA_ACESSIBILIDADE=" ] || falha "2: $(sessao)"

# 3: a failing dispatcher: the session still starts, with nothing on.
printf '#!/bin/sh\necho erro >&2\nexit 1\n' >"$tmp/despachante"
[ "$(sessao)" = "fim
TABULA_ACESSIBILIDADE=" ] || falha "3: $(sessao)"
[ ! -s "$tmp/erro" ] || falha "3: stderr: $(cat "$tmp/erro")"

# 4: no dispatcher (package removed, its conffiles kept): not set at all.
copia "$tmp/nao-existe"
[ "$(sessao)" = "fim
nao-exportada" ] || falha "4: $(sessao)"

# 5: the autostart entry starts the login step in Xfce sessions only, and is
# hidden when the dispatcher is gone (TryExec).
entrada=$pacote/files/etc/xdg/autostart/tabula-acessibilidade.desktop
for linha in "TryExec=tabula-acessibilidade" "Exec=tabula-acessibilidade iniciar-sessao" "OnlyShowIn=XFCE;"; do
    grep -qxF "$linha" "$entrada" || falha "5: falta $linha"
done

[ "$falhou" -eq 0 ] && echo "41tabula-acessibilidade: ok"
exit "$falhou"
