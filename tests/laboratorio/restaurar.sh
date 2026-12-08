#!/bin/bash
# Tests the lab reset, as root in a debian:trixie container (CI, or
# tests/laboratorio/restaurar.sh --container), with stubs for loginctl and
# systemctl:
#
# 1. the first reset leaves the home 0700 (not /etc/skel's 0755) and the
#    template 0700 and root's, in a folder only root opens; another account
#    cannot open the home or "Meus Trabalhos", which is kept; a file outside
#    it is gone; an unmarked account is left alone;
# 2. a home made 0755 by hand goes back to 0700 at the next reset;
# 3. --salvar-modelo, even from a 0755 home, saves a template that is 0700
#    and wholly root's, without setuid bits, that the account cannot change,
#    and the reset after it leaves the home 0700;
# 4. a template from an earlier version (0755, owned by the account) is
#    taken back by root at the next reset, and the home is 0700;
# 5. a link the account puts in place of "Meus Trabalhos" while the reset
#    runs (a program it left running) does not make root hand another folder
#    to the account;
# 6. the package's postinst, on the upgrade from 0.3.0~alpha.1, takes the
#    templates back and closes the shared accounts' homes left at 0755, says
#    so, and does it once; a fresh install, an upgrade from a fixed version,
#    the adult's home and a home with another mode are left alone;
# 7. the account's leftover dconf-service, xfconfd and gvfsd-metadata are
#    gone after the reset, also one that ignores SIGTERM; another account's
#    are not touched;
# 8. with no live session of the account left (logind's State=closing), its
#    user manager is stopped before the copy; a session in use, or no logind,
#    is never touched;
# 9. a setting written at login reaches the restored dconf database even when
#    the earlier session's dconf-service was still running, and that
#    session's settings do not come back;
# 10. Firefox's lock and saved session (in either profile folder) never get
#    into a template, a template saved by an earlier version does not bring
#    them back, and the reset removes the home's own; the rest of the
#    profile, files with the same names elsewhere and "Meus Trabalhos" stay;
# 11. a save during which files vanish (rsync exit 24, a program of the account
#    still running) still leaves a template that is wholly root's; any other
#    rsync error fails the save.
# "A && B || falha" reports when either check fails, which is what is meant.
# shellcheck disable=SC2015
set -uo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
if [ "${1:-}" = --container ]; then
    engine=$(command -v podman || command -v docker)
    exec "$engine" run --rm -v "$ROOT:/src:z" -w /src docker.io/library/debian:trixie tests/laboratorio/restaurar.sh
fi
[ -f /.dockerenv ] || [ -f /run/.containerenv ] || [ "${TABULA_IN_CONTAINER:-}" = 1 ] ||
    { echo "rode num contêiner: tests/laboratorio/restaurar.sh --container" >&2; exit 1; }
[ "$(id -u)" -eq 0 ] || { echo "precisa de root" >&2; exit 1; }

export LC_ALL=C.UTF-8
falhou=0
step() { echo "==> $*"; }
falha() {
    echo "FALHOU: $*"
    falhou=1
}

step "setup"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq --no-install-recommends adduser passwd rsync procps dbus-daemon dconf-service \
    dconf-gsettings-backend libglib2.0-bin gsettings-desktop-schemas >/dev/null ||
    { echo "apt-get falhou" >&2; exit 1; }
install -m 755 "$ROOT/packages/tabula-laboratorio/files/usr/sbin/tabula-laboratorio-restaurar" /usr/sbin/
POSTINST=$ROOT/packages/tabula-laboratorio/debian/postinst
MODELOS=/var/lib/tabula/modelos
TRAB="Meus Trabalhos"
install -d /usr/share/tabula/perfis
for perfil in infantil fundamental medio; do
    cp "$ROOT/packages/tabula-$perfil/files/usr/share/tabula/perfis/$perfil.conf" /usr/share/tabula/perfis/
done

# The shared accounts as tabula-configurar makes them, and an adult.
for conta in criancas alunos-fundamental alunos-medio; do
    adduser --disabled-password --comment "$conta" "$conta" >/dev/null
    runuser -u "$conta" -- mkdir -p "/home/$conta/$TRAB"
done
useradd -m -G sudo professor
install -d /etc/tabula/laboratorio
touch /etc/tabula/laboratorio/criancas /etc/tabula/laboratorio/alunos-fundamental

modo() { stat -c '%a %U:%G' "$1"; }
espera_modo() { # rótulo caminho "modo dono:grupo"
    [ "$(modo "$2")" = "$3" ] || falha "$1: $2 é $(modo "$2"), devia ser $3"
}
resetar() { # conta
    tabula-laboratorio-restaurar "$1" || falha "reset de $1 saiu com $?"
}
# Can account $1 list folder $2?
le() { runuser -u "$1" -- ls -- "$2" >/dev/null 2>&1; }

step "1. o primeiro reset deixa a pasta só da conta"
# shellcheck disable=SC2016 # expanded by the account's shell
runuser -u criancas -- sh -c 'mkdir -p "$HOME/Meus Trabalhos/Desenhos" &&
    echo desenho > "$HOME/Meus Trabalhos/Desenhos/d.png" && echo x > "$HOME/fora.txt"'
resetar criancas
espera_modo 1 /home/criancas "700 criancas:criancas"
espera_modo 1 $MODELOS "700 root:root"
espera_modo 1 $MODELOS/criancas "700 root:root"
le criancas "/home/criancas/$TRAB/Desenhos" || falha "1: a própria conta não abre Meus Trabalhos"
! le alunos-fundamental /home/criancas || falha "1: alunos-fundamental abre /home/criancas"
! le alunos-fundamental "/home/criancas/$TRAB/Desenhos" || falha "1: alunos-fundamental abre os desenhos"
! le alunos-fundamental $MODELOS || falha "1: alunos-fundamental abre $MODELOS"
[ -f "/home/criancas/$TRAB/Desenhos/d.png" ] || falha "1: o desenho em Meus Trabalhos sumiu"
[ ! -e /home/criancas/fora.txt ] || falha "1: fora.txt continua"
[ "$(stat -c %U "/home/criancas/$TRAB")" = criancas ] || falha "1: Meus Trabalhos não é da conta"
chmod 0755 /home/alunos-medio
resetar alunos-medio
espera_modo "1 (sem marca)" /home/alunos-medio "755 alunos-medio:alunos-medio"
[ ! -e $MODELOS/alunos-medio ] || falha "1: modelo criado para conta sem marca"
chmod 0700 /home/alunos-medio

step "2. uma pasta aberta volta a 0700 no reset seguinte"
chmod 0755 /home/criancas
resetar criancas
espera_modo 2 /home/criancas "700 criancas:criancas"

step "3. --salvar-modelo guarda um modelo só do root"
chmod 0755 /home/criancas
# shellcheck disable=SC2016 # expanded by the account's shell
runuser -u criancas -- sh -c 'cp /bin/true "$HOME/s" && chmod 4755 "$HOME/s" && echo arrumado > "$HOME/.arrumacao"'
tabula-laboratorio-restaurar --salvar-modelo criancas >/dev/null || falha "3: --salvar-modelo saiu com $?"
espera_modo 3 $MODELOS/criancas "700 root:root"
outros=$(find $MODELOS/criancas \( ! -user root -o ! -group root \) -printf '%p\n' | head -3)
[ -z "$outros" ] || falha "3: no modelo há arquivos que não são do root: $outros"
[ -z "$(find $MODELOS/criancas -perm /6000 -type f)" ] || falha "3: arquivo setuid no modelo"
[ ! -e "$MODELOS/criancas/$TRAB" ] || falha "3: Meus Trabalhos entrou no modelo"
! runuser -u criancas -- touch $MODELOS/criancas/plantado 2>/dev/null || falha "3: a conta escreve no próprio modelo"
resetar criancas
espera_modo 3 /home/criancas "700 criancas:criancas"
[ -f /home/criancas/.arrumacao ] || falha "3: o reset não trouxe o modelo salvo"
! le alunos-fundamental /home/criancas || falha "3: alunos-fundamental abre /home/criancas"

step "4. um modelo de versão anterior (0755, da conta) volta ao root"
resetar alunos-fundamental
chmod 0755 $MODELOS $MODELOS/alunos-fundamental
chown -R alunos-fundamental:alunos-fundamental $MODELOS/alunos-fundamental
resetar alunos-fundamental
espera_modo 4 /home/alunos-fundamental "700 alunos-fundamental:alunos-fundamental"
espera_modo 4 $MODELOS "700 root:root"
espera_modo 4 $MODELOS/alunos-fundamental "700 root:root"

step "5. um link no lugar de Meus Trabalhos não faz o root mexer em outra pasta"
install -d -m 0755 /alvo
# chown that, once the home is the account's again, puts a link where
# "Meus Trabalhos" was, as a program the account left running could.
cat > /usr/local/bin/chown <<'STUB'
#!/bin/sh
/usr/bin/chown "$@" || exit
for alvo; do :; done
conta=$(basename "$alvo")
[ "$1" = -R ] && [ -f "/etc/tabula/laboratorio/$conta" ] &&
    runuser -u "$conta" -- sh -c 'rm -rf "$HOME/Meus Trabalhos" && ln -s /alvo "$HOME/Meus Trabalhos"'
exit 0
STUB
chmod 755 /usr/local/bin/chown
tabula-laboratorio-restaurar criancas >/dev/null 2>&1
[ -L "/home/criancas/$TRAB" ] || falha "5: o teste não pôs o link"
espera_modo 5 /alvo "755 root:root"
rm -f /usr/local/bin/chown
rm -f "/home/criancas/$TRAB"
resetar criancas
[ -d "/home/criancas/$TRAB" ] && [ ! -L "/home/criancas/$TRAB" ] || falha "5: Meus Trabalhos não voltou a ser uma pasta"

step "6. o postinst conserta, uma vez, o que o 0.3.0~alpha.1 deixou"
# The state 0.3.0~alpha.1 left: templates and homes 0755, a template saved
# from the Central owned by the account. alunos-medio has no template (it was
# never reset here, or its template is gone): a shared account all the same.
velho() {
    chmod 0755 $MODELOS $MODELOS/* /home/criancas /home/alunos-fundamental /home/alunos-medio
    chown -R criancas:criancas $MODELOS/criancas
}
rodar() { # postinst arguments
    saida=$(sh "$POSTINST" "$@" 2>&1)
    codigo=$?
    [ "$codigo" -eq 0 ] || falha "postinst $*: saiu com $codigo: $saida"
}
aviso() { echo "tabula-laboratorio: as outras contas podiam abrir a pasta pessoal da conta $1. Agora só essa conta tem acesso a ela."; }
velho
[ ! -e $MODELOS/alunos-medio ] || falha "6: alunos-medio tem modelo"
chmod 0755 /home/professor   # not a shared account
rodar configure 0.3.0~alpha.1
espera_modo 6 /home/criancas "700 criancas:criancas"
espera_modo 6 /home/alunos-fundamental "700 alunos-fundamental:alunos-fundamental"
espera_modo "6 (sem modelo)" /home/alunos-medio "700 alunos-medio:alunos-medio"
espera_modo 6 $MODELOS "700 root:root"
espera_modo 6 $MODELOS/criancas "700 root:root"
[ -z "$(find $MODELOS ! -user root)" ] || falha "6: arquivos do modelo continuam da conta"
espera_modo "6 (adulto)" /home/professor "755 professor:professor"
for conta in criancas alunos-fundamental alunos-medio; do
    grep -qxF "$(aviso "$conta")" <<<"$saida" || falha "6: sem aviso para $conta: $saida"
done
[ "$(wc -l <<<"$saida")" -eq 3 ] || falha "6: saída inesperada: $saida"
rodar configure 0.3.0~alpha.1
[ -z "$saida" ] || falha "6: a segunda vez avisou de novo: $saida"
# A home the adult set to another mode stays as it is.
velho
chmod 0750 /home/alunos-fundamental
rodar configure 0.2.0~alpha.1
espera_modo "6 (0750)" /home/alunos-fundamental "750 alunos-fundamental:alunos-fundamental"
espera_modo "6 (0.2)" /home/criancas "700 criancas:criancas"
# Fresh install and upgrade from a fixed version: nothing to do.
velho
rodar configure
espera_modo "6 (instalação)" /home/criancas "755 criancas:criancas"
rodar configure 0.3.0~alpha.2
espera_modo "6 (versão corrigida)" /home/criancas "755 criancas:criancas"
[ "$(modo $MODELOS/criancas)" = "755 criancas:criancas" ] || falha "6: a versão corrigida mexeu nos modelos"
# A failure never stops the upgrade: chown fails here, chmod still runs.
printf '#!/bin/sh\nexit 1\n' > /usr/local/bin/chown
chmod 755 /usr/local/bin/chown
rodar configure 0.3.0~alpha.1
grep -qF "tabula-laboratorio: não foi possível deixar os modelos" <<<"$saida" || falha "6: sem aviso da falha: $saida"
espera_modo "6 (falha)" /home/criancas "700 criancas:criancas"
rm -f /usr/local/bin/chown
rodar configure 0.3.0~alpha.1
espera_modo "6 (depois da falha)" $MODELOS/criancas "700 root:root"
chmod 0700 /home/alunos-fundamental /home/alunos-medio /home/professor

# Starts program $2 as account $1 under the name $3, in the background.
iniciar_como() { # conta programa nome argumentos...
    install -d -m 755 "/tmp/bin-$1"
    cp "$2" "/tmp/bin-$1/$3"
    runuser -u "$1" -- "/tmp/bin-$1/$3" "${@:4}" </dev/null >/dev/null 2>&1 &
}
vivo() { pgrep -u "$1" -x "$2" >/dev/null; }

step "7. os serviços que sobraram da sessão anterior não passam do reset"
iniciar_como criancas /bin/sleep dconf-service 600
iniciar_como criancas /bin/sleep gvfsd-metadata 600
# An xfconfd that ignores SIGTERM.
iniciar_como criancas /bin/sh xfconfd -c 'trap "" TERM; while :; do sleep 1; done'
iniciar_como alunos-fundamental /bin/sleep dconf-service 600
sleep 0.5
for d in dconf-service gvfsd-metadata xfconfd; do vivo criancas "$d" || falha "7: o teste não iniciou $d"; done
resetar criancas
for d in dconf-service gvfsd-metadata xfconfd; do
    ! vivo criancas "$d" || falha "7: $d da conta continua rodando depois do reset"
done
vivo alunos-fundamental dconf-service || falha "7: o reset de criancas parou o dconf-service de outra conta"
pkill -u alunos-fundamental -x dconf-service

step "8. sem sessão viva da conta, o gerenciador de serviços dela para"
cat > /usr/local/bin/loginctl <<'STUB'
#!/bin/sh
printf '%s\n' "loginctl $*" >> /tmp/chamadas
case "$1" in
    show-user) [ -n "${ESTADO:-}" ] || exit 1; echo "$ESTADO" ;;
esac
exit 0
STUB
printf '#!/bin/sh\nprintf "%%s\\n" "systemctl $*" >> /tmp/chamadas\n' > /usr/local/bin/systemctl
chmod 755 /usr/local/bin/loginctl /usr/local/bin/systemctl
uid=$(id -u criancas)
paradas="loginctl terminate-user criancas
systemctl stop user@$uid.service"
for estado in closing active online lingering ""; do
    : > /tmp/chamadas
    ESTADO=$estado resetar criancas
    grep -qxF "loginctl show-user criancas -p State --value" /tmp/chamadas ||
        falha "8 ($estado): não perguntou ao logind: $(cat /tmp/chamadas)"
    if [ "$estado" = closing ]; then
        [ "$(grep -v show-user /tmp/chamadas)" = "$paradas" ] || falha "8 (closing): chamadas: $(cat /tmp/chamadas)"
    else
        ! grep -qv show-user /tmp/chamadas || falha "8 (${estado:-sem logind}): parou serviços: $(cat /tmp/chamadas)"
    fi
done
espera_modo 8 /home/criancas "700 criancas:criancas"
rm -f /usr/local/bin/loginctl /usr/local/bin/systemctl

step "9. o dconf da sessão anterior não engole as configurações do login"
# One session bus kept across resets, as a user manager that outlives a
# session keeps it.
rt=/tmp/rt-criancas
install -d -o criancas -m 700 "$rt"
bus=$(runuser -u criancas -- env XDG_RUNTIME_DIR="$rt" dbus-daemon --session --fork --print-address)
como() { runuser -u criancas -- env HOME=/home/criancas XDG_RUNTIME_DIR="$rt" DBUS_SESSION_BUS_ADDRESS="$bus" "$@"; }
A11Y=org.gnome.desktop.a11y.applications
resetar criancas
como gsettings set $A11Y screen-reader-enabled true
resetar criancas
como gsettings set $A11Y screen-reader-enabled true
[ -f /home/criancas/.config/dconf/user ] || falha "9: a configuração do login não chegou ao banco do dconf"
[ "$(como gsettings get $A11Y screen-reader-enabled)" = true ] || falha "9: screen-reader-enabled não ficou true"
como gsettings set org.gnome.desktop.interface gtk-theme Antigo
resetar criancas
como gsettings set $A11Y screen-keyboard-enabled true
[ "$(como gsettings get org.gnome.desktop.interface gtk-theme)" != "'Antigo'" ] ||
    falha "9: uma configuração da sessão anterior voltou depois do reset"
pkill -u criancas || true

step "10. a sessão do Firefox não entra no modelo nem passa do reset"
H=/home/alunos-fundamental
M=$MODELOS/alunos-fundamental
# A Firefox that was killed: its lock (a dangling link, as Firefox makes it),
# the session it was saving, and the rest of the profile. Profile names and
# both profile folders (XDG and the older ~/.mozilla).
SESSAO="lock .parentlock sessionstore.jsonlz4 sessionstore-backups/recovery.jsonlz4 sessionstore-backups/recovery.baklz4"
firefox_morto() { # pasta de perfis
    # shellcheck disable=SC2016 # expanded by the account's shell
    runuser -u alunos-fundamental -- sh -c 'p="$1/abc123.default-esr"; mkdir -p "$p/sessionstore-backups" &&
        ln -sfn 127.0.0.1:+4242 "$p/lock" && : > "$p/.parentlock" && echo s > "$p/sessionstore.jsonlz4" &&
        echo r > "$p/sessionstore-backups/recovery.jsonlz4" && echo b > "$p/sessionstore-backups/recovery.baklz4" &&
        echo prefs > "$p/prefs.js" && echo marcadores > "$p/places.sqlite"' sh "$1"
}
sem_sessao() { # rótulo raiz
    for pasta in "$2/.config/mozilla/firefox" "$2/.mozilla/firefox"; do
        for item in $SESSAO; do
            [ ! -e "$pasta/abc123.default-esr/$item" ] && [ ! -L "$pasta/abc123.default-esr/$item" ] ||
                falha "$1: $pasta/abc123.default-esr/$item continua"
        done
        [ -f "$pasta/abc123.default-esr/prefs.js" ] && [ -f "$pasta/abc123.default-esr/places.sqlite" ] ||
            falha "$1: o resto do perfil em $pasta sumiu"
    done
}
resetar alunos-fundamental
firefox_morto "$H/.config/mozilla/firefox"
firefox_morto "$H/.mozilla/firefox"
# Same names outside a Firefox profile are the account's own files.
# shellcheck disable=SC2016 # expanded by the account's shell
runuser -u alunos-fundamental -- sh -c 'mkdir -p "$HOME/Documentos/sessionstore-backups" &&
    echo meu > "$HOME/Documentos/lock" && echo meu > "$HOME/Documentos/sessionstore-backups/x" &&
    echo meu > "$HOME/Meus Trabalhos/lock"'
tabula-laboratorio-restaurar --salvar-modelo alunos-fundamental >/dev/null || falha "10: --salvar-modelo saiu com $?"
sem_sessao "10 (modelo)" "$M"
[ -f "$M/Documentos/lock" ] && [ -f "$M/Documentos/sessionstore-backups/x" ] ||
    falha "10: arquivos da conta com os mesmos nomes ficaram fora do modelo"
# A template saved by an earlier version holds a killed Firefox's session,
# and so does the home after the last session.
for pasta in "$M/.config/mozilla/firefox" "$M/.mozilla/firefox"; do
    install -d "$pasta/abc123.default-esr/sessionstore-backups"
    ln -sfn 127.0.0.1:+1 "$pasta/abc123.default-esr/lock"
    echo velho > "$pasta/abc123.default-esr/sessionstore-backups/recovery.jsonlz4"
done
firefox_morto "$H/.config/mozilla/firefox"
firefox_morto "$H/.mozilla/firefox"
resetar alunos-fundamental
sem_sessao "10 (pasta depois do reset)" "$H"
[ -f "$H/Documentos/lock" ] && [ -f "$H/Documentos/sessionstore-backups/x" ] ||
    falha "10: o reset não trouxe os arquivos do modelo com os mesmos nomes"
[ "$(cat "$H/$TRAB/lock" 2>/dev/null)" = meu ] || falha "10: Meus Trabalhos/lock sumiu"
espera_modo 10 "$H" "700 alunos-fundamental:alunos-fundamental"

step "11. arquivos que somem durante o salvamento não deixam o modelo com a conta"
# rsync that copies, then reports what rsync says when files vanish meanwhile.
falso_rsync() { # código
    printf '#!/bin/sh\n/usr/bin/rsync "$@" || exit\nexit %s\n' "$1" > /usr/local/bin/rsync
    chmod 755 /usr/local/bin/rsync
}
falso_rsync 24
saida=$(tabula-laboratorio-restaurar --salvar-modelo alunos-fundamental 2>&1) ||
    falha "11: --salvar-modelo saiu com $? quando arquivos sumiram: $saida"
[ "$saida" = "Modelo de alunos-fundamental salvo." ] || falha "11: saída inesperada: $saida"
espera_modo 11 "$M" "700 root:root"
[ -z "$(find "$M" ! -user root | head -3)" ] || falha "11: no modelo há arquivos da conta"
falso_rsync 23
! tabula-laboratorio-restaurar --salvar-modelo alunos-fundamental >/dev/null 2>&1 ||
    falha "11: um erro do rsync (23) não fez o salvamento falhar"
rm -f /usr/local/bin/rsync

if [ "$falhou" -eq 0 ]; then
    echo "PASS: tabula-laboratorio-restaurar"
fi
exit "$falhou"
