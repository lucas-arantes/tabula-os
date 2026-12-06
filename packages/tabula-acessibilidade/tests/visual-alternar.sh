#!/bin/sh
# Tests the visual module (/usr/libexec/tabula-acessibilidade/visual) with a
# stub xfconf-query backed by two files: the account's own values, and the
# system's values (xdg-tabula plus the folders 42 put in front at login).
# notify-send and tabula-acessibilidade (for "origem") are stubs too. Runs at
# package build and in lint.
set -u

pacote=$(cd "$(dirname "$0")/.." && pwd)
visual=$pacote/files/usr/libexec/tabula-acessibilidade/visual
despachante=$pacote/files/usr/bin/tabula-acessibilidade
raiz=$(mktemp -d)
trap 'rm -rf "$raiz"' EXIT
export LC_ALL=C.UTF-8
unset TABULA_ACESSIBILIDADE XDG_CONFIG_DIRS ORIGEM XFCONF_FALHA

falhou=0
falha() { echo "FALHOU: $*"; falhou=1; }

stubs=$raiz/stubs
sem_xfconf=$raiz/sem-xfconf
mkdir -p "$stubs" "$sem_xfconf"
REGISTRO=$raiz/xfconf.log
NOTIFICACOES=$raiz/notificacoes
USUARIO_DB=$raiz/usuario
SISTEMA_DB=$raiz/sistema
export REGISTRO NOTIFICACOES USUARIO_DB SISTEMA_DB

# Stub xfconf-query: "canal|propriedade|valor" lines. A query returns the
# account's value, else the system's (exit 1 when neither has one); -s
# needs -n or an existing value; -r drops the account's value. XFCONF_FALHA=1
# makes -s fail. Every call is logged.
cat >"$stubs/xfconf-query" <<'EOF'
#!/bin/sh
echo "xfconf-query $*" >>"$REGISTRO"
c= p= t= s= tem_s= n= r=
while [ $# -gt 0 ]; do
    case "$1" in
        -c) c=$2; shift 2 ;;
        -p) p=$2; shift 2 ;;
        -t) t=$2; shift 2 ;;
        -s) s=$2; tem_s=1; shift 2 ;;
        -n) n=1; shift ;;
        -r) r=1; shift ;;
        *) echo "xfconf-query: opção $1" >&2; exit 9 ;;
    esac
done
achar() { awk -F'|' -v c="$c" -v p="$p" '$1 == c && $2 == p { v = substr($0, length(c) + length(p) + 3); f = 1 } END { if (f) print v; exit !f }' "$1" 2>/dev/null; }
tirar() { awk -F'|' -v c="$c" -v p="$p" '!($1 == c && $2 == p)' "$USUARIO_DB" >"$USUARIO_DB.novo" 2>/dev/null; mv -f "$USUARIO_DB.novo" "$USUARIO_DB"; }
touch "$USUARIO_DB" "$SISTEMA_DB"
if [ -n "$r" ]; then tirar; exit 0; fi
if [ -n "$tem_s" ]; then
    [ -z "${XFCONF_FALHA:-}" ] || exit 1
    if [ -z "$n" ] && ! achar "$USUARIO_DB" >/dev/null && ! achar "$SISTEMA_DB" >/dev/null; then exit 1; fi
    [ -n "$t" ] || exit 1
    tirar
    printf '%s|%s|%s\n' "$c" "$p" "$s" >>"$USUARIO_DB"
    exit 0
fi
achar "$USUARIO_DB" || achar "$SISTEMA_DB" || { echo "A propriedade \"$p\" não existe no canal \"$c\"." >&2; exit 1; }
EOF
# Stub notify-send: logs "TITULO|CORPO" to NOTIFICACOES and the -r it got
# (0 when none) to NOTIFICACOES.r; with -p it prints a new id (41, 42, ...)
# like libnotify's notify-send. MUDO=1: prints no id.
cat >"$stubs/notify-send" <<'EOF'
#!/bin/sh
r=0 p=
while [ $# -gt 2 ]; do
    case "$1" in
        -p) p=1; shift ;;
        -r) r=$2; shift 2 ;;
        -i) shift 2 ;;
        *) echo "notify-send: opção $1" >&2; exit 9 ;;
    esac
done
printf '%s|%s\n' "$1" "$2" >>"$NOTIFICACOES"
echo "$r" >>"$NOTIFICACOES.r"
if [ -n "$p" ] && [ -z "${MUDO:-}" ]; then echo $(($(wc -l <"$NOTIFICACOES.r") + 40)); fi
EOF
# The dispatcher's "origem": prints $ORIGEM.
cat >"$stubs/tabula-acessibilidade" <<'EOF'
#!/bin/sh
[ "$1" = origem ] && echo "${ORIGEM:-}"
EOF
chmod 755 "$stubs"/*
for p in notify-send tabula-acessibilidade; do ln -s "$stubs/$p" "$sem_xfconf/$p"; done

export HOME="$raiz/casa"
# The modules keep the last notification's id here, never in the real one.
export XDG_RUNTIME_DIR="$raiz/run-user"
aviso=$XDG_RUNTIME_DIR/tabula-acessibilidade/aviso
export XDG_STATE_HOME="$HOME/.local/state"
memoria=$XDG_STATE_HOME/tabula-acessibilidade/anterior
saida=$raiz/saida
erro=$raiz/erro

# sistema RECURSO...: the system values when the login put these features'
# folders in front (Tabula's values, Xfce's defaults for DPI and cursor).
sistema() {
    {
        printf 'xsettings|/Net/ThemeName|Tabula\nxfwm4|/general/theme|Tabula\n'
        printf 'xsettings|/Xft/DPI|96\nxsettings|/Gtk/CursorThemeSize|0\n'
        printf 'xsettings|/Gtk/FontName|Inter 10\nxfwm4|/general/title_font|Inter Semi-Bold 10\n'
        for r in "$@"; do
            case "$r" in
                contraste) printf 'xsettings|/Net/ThemeName|HighContrast\nxfwm4|/general/theme|Tabula-AltoContraste\n' ;;
                texto-grande) printf 'xsettings|/Xft/DPI|120\nxsettings|/Gtk/CursorThemeSize|48\n' ;;
                dislexia) printf 'xsettings|/Gtk/FontName|OpenDyslexic 10\nxfwm4|/general/title_font|OpenDyslexic Bold 10\n' ;;
            esac
        done
    } | tac | awk -F'|' '!visto[$1 "|" $2]++' >"$SISTEMA_DB"
}
limpar() { rm -rf "$HOME" "$REGISTRO" "$NOTIFICACOES" "$NOTIFICACOES.r" "$USUARIO_DB" "$XDG_RUNTIME_DIR"; mkdir -p "$HOME"; sistema; }
usuario() { printf '%s\n' "$@" >"$USUARIO_DB"; } # "canal|prop|valor"...

# rodar ARGS...: runs the module. AMB holds extra environment for this run,
# as VAR=VALOR items separated by ";". Xfce unless AMB sets XDG_CURRENT_DESKTOP.
AMB=
CAMINHO=$stubs
rodar() {
    codigo=0
    # shellcheck disable=SC2086
    (IFS=';' && set -f && exec env PATH="$CAMINHO:/usr/bin:/bin" XDG_CURRENT_DESKTOP=XFCE $AMB sh "$visual" "$@") \
        >"$saida" 2>"$erro" || codigo=$?
    AMB=
    CAMINHO=$stubs
}
esperar() { [ "$codigo" -eq "$1" ] || falha "$2: código $codigo, esperado $1 ($(cat "$erro"))"; }
igual() { [ "$(cat "$saida")" = "$1" ] || falha "$2: saída '$(cat "$saida")', esperada '$1'"; }
valor() { # CANAL PROP: what Xfce sees now (the stub's query)
    env PATH="$stubs:/usr/bin:/bin" xfconf-query -c "$1" -p "$2" 2>/dev/null || echo "<nenhum>"
    sed -i '$d' "$REGISTRO"
}
proprio() { # CANAL PROP: the account's own value
    awk -F'|' -v c="$1" -v p="$2" '$1 == c && $2 == p { v = substr($0, length(c) + length(p) + 3); f = 1 } END { print (f ? v : "<nenhum>") }' "$USUARIO_DB" 2>/dev/null
}
ve() { [ "$(valor "$1" "$2")" = "$3" ] || falha "$4: $1 $2 = '$(valor "$1" "$2")', esperado '$3'"; }
tem() { [ "$(proprio "$1" "$2")" = "$3" ] || falha "$4: próprio $1 $2 = '$(proprio "$1" "$2")', esperado '$3'"; }
chamou() { grep -qxF "xfconf-query $1" "$REGISTRO" 2>/dev/null || falha "$2: não chamou 'xfconf-query $1'"; }
notificou() { [ "$(tail -n 1 "$NOTIFICACOES" 2>/dev/null)" = "$1" ] || falha "$2: notificação '$(tail -n 1 "$NOTIFICACOES" 2>/dev/null)'"; }

LIGOU="Vale até você sair da conta. Programas que já estavam abertos podem precisar ser abertos de novo."
DE_NOVO="Para ligar de novo, use o mesmo atalho ou o menu."
GUARDADO="Este recurso volta na próxima entrada, porque está guardado para esta conta na Central da Escola."

# --- 1: ligar then desligar, the account had no value of its own: ends with -r ------
limpar
AMB="TABULA_ACESSIBILIDADE=" rodar estado contraste
igual desligado "1: estado antes"
AMB="TABULA_ACESSIBILIDADE=" rodar ligar contraste
esperar 0 "1: ligar"
ve xsettings /Net/ThemeName HighContrast "1: ligar"
ve xfwm4 /general/theme Tabula-AltoContraste "1: ligar"
chamou "-c xsettings -p /Net/ThemeName -n -t string -s HighContrast" "1: ligar"
notificou "Alto contraste ligado|$LIGOU" "1: ligar"
[ "$(cat "$memoria")" = "contraste xsettings /Net/ThemeName -
contraste xfwm4 /general/theme -" ] || falha "1: memória: $(cat "$memoria")"
AMB="TABULA_ACESSIBILIDADE=" rodar estado contraste
igual ligado "1: estado ligado"
AMB="TABULA_ACESSIBILIDADE=" rodar desligar contraste
esperar 0 "1: desligar"
chamou "-c xsettings -p /Net/ThemeName -r" "1: desligar"
chamou "-c xfwm4 -p /general/theme -r" "1: desligar"
tem xsettings /Net/ThemeName "<nenhum>" "1: desligar"
tem xfwm4 /general/theme "<nenhum>" "1: desligar"
ve xsettings /Net/ThemeName Tabula "1: desligar"
notificou "Alto contraste desligado|$DE_NOVO" "1: desligar"
[ ! -e "$memoria" ] || falha "1: memória sobrou: $(cat "$memoria")"
AMB="TABULA_ACESSIBILIDADE=" rodar estado contraste
igual desligado "1: estado depois"
# Nothing kept (the memory file is gone): desligar still removes the values.
usuario "xsettings|/Net/ThemeName|HighContrast" "xfwm4|/general/theme|Tabula-AltoContraste"
AMB="TABULA_ACESSIBILIDADE=" rodar desligar contraste
esperar 0 "1: desligar sem memória"
tem xsettings /Net/ThemeName "<nenhum>" "1: desligar sem memória"
tem xfwm4 /general/theme "<nenhum>" "1: desligar sem memória"

# --- 2: the account's own values (Tabula-Dark, 144 dpi) come back ---------------------
limpar
usuario "xsettings|/Net/ThemeName|Tabula-Dark" "xsettings|/Xft/DPI|144" "xsettings|/Gtk/FontName|Noto Sans 11"
AMB="TABULA_ACESSIBILIDADE=" rodar ligar contraste
AMB="TABULA_ACESSIBILIDADE=" rodar ligar texto-grande
AMB="TABULA_ACESSIBILIDADE=" rodar ligar dislexia
ve xsettings /Net/ThemeName HighContrast "2: ligar"
ve xsettings /Xft/DPI 120 "2: ligar"
ve xsettings /Gtk/CursorThemeSize 48 "2: ligar"
ve xsettings /Gtk/FontName "OpenDyslexic 10" "2: ligar"
ve xfwm4 /general/title_font "OpenDyslexic Bold 10" "2: ligar"
notificou "Letra para dislexia ligada|$LIGOU" "2: dislexia ligada"
# Turning it on again keeps what was kept the first time.
AMB="TABULA_ACESSIBILIDADE=" rodar ligar contraste
AMB="TABULA_ACESSIBILIDADE=" rodar desligar contraste
tem xsettings /Net/ThemeName Tabula-Dark "2: tema de volta"
tem xfwm4 /general/theme "<nenhum>" "2: tema da janela"
AMB="TABULA_ACESSIBILIDADE=" rodar desligar texto-grande
tem xsettings /Xft/DPI 144 "2: dpi de volta"
tem xsettings /Gtk/CursorThemeSize "<nenhum>" "2: cursor"
chamou "-c xsettings -p /Xft/DPI -n -t int -s 144" "2: dpi como int"
notificou "Texto maior desligado|$DE_NOVO" "2: texto maior desligado"
AMB="TABULA_ACESSIBILIDADE=" rodar desligar dislexia
tem xsettings /Gtk/FontName "Noto Sans 11" "2: letra com espaços de volta"
notificou "Letra para dislexia desligada|$DE_NOVO" "2: dislexia desligada"
[ ! -e "$memoria" ] || falha "2: memória sobrou: $(cat "$memoria")"

# --- 3: desligar while the login's folder is in front ------------------------------------
# It sets Tabula's values (a reset would only show the folder again); the next
# login's iniciar removes them, so the feature is back.
limpar
sistema contraste
AMB="TABULA_ACESSIBILIDADE=contraste" rodar iniciar
esperar 0 "3: iniciar"
ve xsettings /Net/ThemeName HighContrast "3: iniciar"
AMB="TABULA_ACESSIBILIDADE=contraste" rodar estado contraste
igual ligado "3: estado"
AMB="TABULA_ACESSIBILIDADE=contraste;ORIGEM=conta" rodar desligar contraste
esperar 0 "3: desligar"
tem xsettings /Net/ThemeName Tabula "3: desligar"
tem xfwm4 /general/theme Tabula "3: desligar"
notificou "Alto contraste desligado|$GUARDADO" "3: desligar guardado"
AMB="TABULA_ACESSIBILIDADE=contraste" rodar estado contraste
igual desligado "3: estado desligado"
AMB="TABULA_ACESSIBILIDADE=contraste" rodar alternar contraste
esperar 2 "3: ação desconhecida"
AMB="TABULA_ACESSIBILIDADE=contraste" rodar ligar contraste
ve xsettings /Net/ThemeName HighContrast "3: ligar de novo"
AMB="TABULA_ACESSIBILIDADE=contraste" rodar desligar contraste
AMB="TABULA_ACESSIBILIDADE=contraste" rodar iniciar
tem xsettings /Net/ThemeName "<nenhum>" "3: próxima entrada"
tem xfwm4 /general/theme "<nenhum>" "3: próxima entrada"
ve xsettings /Net/ThemeName HighContrast "3: próxima entrada"
# With TABULA_ACESSIBILIDADE unset, the folder in XDG_CONFIG_DIRS says so.
AMB="XDG_CONFIG_DIRS=/etc/xdg/xdg-tabula-contraste:/etc/xdg/xdg-tabula:/etc/xdg" rodar desligar contraste
tem xsettings /Net/ThemeName Tabula "3: pela XDG_CONFIG_DIRS"
# The account's own value is what desligar sets, when it had one.
limpar
sistema contraste
usuario "xsettings|/Net/ThemeName|Tabula-Dark"
AMB="TABULA_ACESSIBILIDADE=contraste" rodar iniciar
ve xsettings /Net/ThemeName HighContrast "3: iniciar com valor próprio"
AMB="TABULA_ACESSIBILIDADE=contraste" rodar desligar contraste
tem xsettings /Net/ThemeName Tabula-Dark "3: desligar com valor próprio"
tem xfwm4 /general/theme Tabula "3: desligar com valor próprio"

# --- 4: iniciar with a saved feature, then without it -------------------------------------
limpar
sistema texto-grande
usuario "xsettings|/Xft/DPI|144" "xsettings|/Net/ThemeName|Tabula-Dark"
AMB="TABULA_ACESSIBILIDADE=leitor texto-grande" rodar iniciar
esperar 0 "4: iniciar"
tem xsettings /Xft/DPI "<nenhum>" "4: iniciar tirou o valor próprio"
ve xsettings /Xft/DPI 120 "4: iniciar"
ve xsettings /Gtk/CursorThemeSize 48 "4: iniciar"
tem xsettings /Net/ThemeName Tabula-Dark "4: outro recurso intocado"
[ "$(cat "$memoria")" = "texto-grande xsettings /Xft/DPI 144
texto-grande xsettings /Gtk/CursorThemeSize -" ] || falha "4: memória: $(cat "$memoria")"
[ ! -e "$NOTIFICACOES" ] || falha "4: iniciar notificou"
# A second login with the feature still saved keeps the first memory.
AMB="TABULA_ACESSIBILIDADE=texto-grande" rodar iniciar
grep -qx "texto-grande xsettings /Xft/DPI 144" "$memoria" || falha "4: memória perdida: $(cat "$memoria")"
# The feature is no longer saved: the next login puts 144 back.
sistema
AMB="TABULA_ACESSIBILIDADE=" rodar iniciar
tem xsettings /Xft/DPI 144 "4: valor próprio de volta"
tem xsettings /Gtk/CursorThemeSize "<nenhum>" "4: cursor"
[ ! -e "$memoria" ] || falha "4: memória sobrou: $(cat "$memoria")"
# A change left on at logout is undone at the next login.
limpar
AMB="TABULA_ACESSIBILIDADE=" rodar ligar dislexia
AMB="TABULA_ACESSIBILIDADE=" rodar iniciar
tem xsettings /Gtk/FontName "<nenhum>" "4: mudança da sessão desfeita"
ve xsettings /Gtk/FontName "Inter 10" "4: mudança da sessão desfeita"

# --- 5: outside Xfce: nothing changes ------------------------------------------------------
limpar
for acao in "ligar contraste" "desligar texto-grande" "iniciar" "encerrar"; do
    # shellcheck disable=SC2086
    AMB="XDG_CURRENT_DESKTOP=Tabula;TABULA_ACESSIBILIDADE=contraste" rodar $acao
    esperar 0 "5: $acao"
    igual "" "5: $acao"
done
AMB="XDG_CURRENT_DESKTOP=Tabula" rodar estado dislexia
esperar 0 "5: estado"
igual desconhecido "5: estado"
[ ! -e "$REGISTRO" ] || falha "5: chamou xfconf-query: $(cat "$REGISTRO")"
[ ! -e "$NOTIFICACOES" ] || falha "5: notificou: $(cat "$NOTIFICACOES")"
[ ! -e "$memoria" ] || falha "5: escreveu a memória"
# Xfce is found among several desktop names.
AMB="XDG_CURRENT_DESKTOP=XFCE:X-Tabula-Casa;TABULA_ACESSIBILIDADE=" rodar ligar contraste
ve xsettings /Net/ThemeName HighContrast "5: XFCE:X-Tabula-Casa"

# --- 6: errors -------------------------------------------------------------------------------
limpar
for args in "" "ligar" "ligar leitor" "ligar contraste x" "estado" "iniciar x" "encerrar x" "mudar contraste"; do
    # shellcheck disable=SC2086
    rodar $args
    esperar 2 "6: '$args'"
done
[ ! -e "$REGISTRO" ] || falha "6: chamou xfconf-query"
AMB="XFCONF_FALHA=1;TABULA_ACESSIBILIDADE=" rodar ligar contraste
esperar 3 "6: xfconf falhou"
[ -s "$erro" ] || falha "6: sem mensagem"
grep -q '[–—]' "$erro" && falha "6: travessão na mensagem"
[ ! -e "$NOTIFICACOES" ] || falha "6: notificou a falha"
CAMINHO=$sem_xfconf AMB="TABULA_ACESSIBILIDADE=" rodar ligar contraste
esperar 4 "6: sem xfconf-query"
[ "$(cat "$erro")" = "Esse recurso não está instalado neste computador." ] || falha "6: mensagem: $(cat "$erro")"
CAMINHO=$sem_xfconf rodar iniciar
esperar 0 "6: iniciar sem xfconf-query"
rodar encerrar
esperar 0 "6: encerrar"

# --- 6b: each notification takes the place of the last one -------------------------------
limpar
AMB="TABULA_ACESSIBILIDADE=" rodar ligar contraste
AMB="TABULA_ACESSIBILIDADE=" rodar desligar contraste
AMB="TABULA_ACESSIBILIDADE=" rodar ligar dislexia
usados() { tr '\n' ' ' <"$NOTIFICACOES.r"; }
[ "$(usados)" = "0 41 42 " ] || falha "6b: -r usados: $(usados)"
[ "$(cat "$aviso")" = 43 ] || falha "6b: id guardado: $(cat "$aviso" 2>&1)"
[ "$(stat -c %a "${aviso%/*}")" = 700 ] || falha "6b: pasta do id com modo $(stat -c %a "${aviso%/*}")"
# A broken id file is ignored, then replaced.
printf 'x1\n' >"$aviso"
AMB="TABULA_ACESSIBILIDADE=" rodar desligar dislexia
[ "$(usados)" = "0 41 42 0 " ] || falha "6b: id quebrado: $(usados)"
[ "$(cat "$aviso")" = 44 ] || falha "6b: id depois do quebrado: $(cat "$aviso")"
# A notify-send that prints no id: the old id stays, no error.
AMB="TABULA_ACESSIBILIDADE=;MUDO=1" rodar ligar contraste
esperar 0 "6b: sem id"
[ "$(cat "$aviso")" = 44 ] || falha "6b: id sem resposta: $(cat "$aviso")"

# --- 7: through the dispatcher: alternar asks this module ------------------------------------
limpar
mkdir -p "$raiz/modulos" "$raiz/run-user"
ln -sf "$visual" "$raiz/modulos/visual"
despachar() {
    codigo=0
    env PATH="$stubs:/usr/bin:/bin" XDG_CURRENT_DESKTOP=XFCE TABULA_ACESSIBILIDADE= \
        TABULA_ACESSIBILIDADE_MODULOS="$raiz/modulos" TABULA_ACESSIBILIDADE_RAIZ="$raiz/raiz" \
        XDG_RUNTIME_DIR="$raiz/run-user" sh "$despachante" "$@" >"$saida" 2>"$erro" || codigo=$?
}
despachar alternar contraste
esperar 0 "7: alternar liga"
ve xsettings /Net/ThemeName HighContrast "7: alternar liga"
despachar alternar contraste
esperar 0 "7: alternar desliga"
ve xsettings /Net/ThemeName Tabula "7: alternar desliga"
despachar estado
grep -qx CONTRASTE=nao "$saida" || falha "7: estado do despachante: $(cat "$saida")"

[ "$falhou" -eq 0 ] && echo "visual: ok"
exit "$falhou"
