#!/bin/bash
# Tests tabula-configurar as root in a debian:trixie container (CI, or
# tests/base/configurar.sh --container), with stubs for the filter and
# screen-time tools:
#
# 1. creates the accounts and writes the mode as one line;
# 2. tells what comes back when the computer goes back to home mode, and what
#    is put aside in school mode, keeping the choices;
# 3. a new account starts with the filter and without a screen-time limit;
# 4. a garbage or missing mode file counts as school mode, is rewritten, and
#    is no mode change;
# 5. a failed screen-time step only warns;
# 6. the school notice does not claim filtering while the whole filter is off;
# 7. the choices of tools that are not installed are not named;
# 8. inside the installer's chroot, screen time is still set up and the
#    filter is left to the new system;
# 9. only the choices the tools act on are named: no invalid minutes, no
#    TEMPO=nao account, no account outside the shared profiles;
# 13. every home-mode run turns Veyon off (tabula-veyon desligar) and passes
#    its notice on, also inside the chroot; school mode never calls it; a
#    failure only warns, and a computer without tabula-veyon is fine;
# 14. back in school mode, a computer with no Veyon role is told that Veyon
#    stays off until the teacher's key is imported again (or, on a teacher's
#    computer that kept its key pair, how to turn it on); a computer that has
#    a role, one without tabula-veyon, or a run without a mode change is not.
# 15. with one or more shared accounts, an autologin-user= in
#    /etc/lightdm/lightdm.conf (the installer's "log in automatically" box)
#    is commented out, other lines stay; an adult-only computer keeps it.
# 16. a link the account put in place of "Meus Trabalhos" does not make root
#    hand the link's folder to the account; the folder is made again, as the
#    account's, once the link is gone;
# 17. an account that cannot reach its home (root's, as a lab reset cut short
#    leaves it) only gets a warning: the mode change still clears the lab
#    marks; a missing home is made again, the account's alone.
set -uo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
if [ "${1:-}" = --container ]; then
    engine=$(command -v podman || command -v docker)
    exec "$engine" run --rm -v "$ROOT:/src:z" -w /src docker.io/library/debian:trixie tests/base/configurar.sh
fi
[ -f /.dockerenv ] || [ -f /run/.containerenv ] || [ "${TABULA_IN_CONTAINER:-}" = 1 ] ||
    { echo "rode num contêiner: tests/base/configurar.sh --container" >&2; exit 1; }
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
apt-get install -y -qq --no-install-recommends adduser passwd >/dev/null || { echo "apt-get falhou" >&2; exit 1; }

# Stubs log their name and arguments. Only the screen-time stub honours
# STUB_SAIDA, so a test can make that step fail.
stub() { # caminho saida
    cat > "$1" <<STUB
#!/bin/sh
printf '%s\n' "\$(basename "\$0") \$*" >> /tmp/chamadas
[ -z "\${STUB_MENSAGEM:-}" ] || echo "\$STUB_MENSAGEM" >&2
exit $2
STUB
    chmod 755 "$1"
}
stub /usr/sbin/tabula-filtro-aplicar 0
# Only its presence counts: it tells that per-account filter choices exist.
stub /usr/sbin/tabula-filtro-listas 0
# shellcheck disable=SC2016 # expanded by the stub, not here
stub /usr/sbin/tabula-tempo-aplicar '"${STUB_SAIDA:-0}"'
# The Veyon stub prints a notice, as tabula-veyon desligar does, and fails
# with STUB_VEYON_SAIDA.
cat > /usr/sbin/tabula-veyon <<'STUB'
#!/bin/sh
printf '%s\n' "$(basename "$0") $*" >> /tmp/chamadas
echo "Veyon desligado (stub)."
exit "${STUB_VEYON_SAIDA:-0}"
STUB
chmod 755 /usr/sbin/tabula-veyon
# Not inside the installer's chroot, so the filter step runs.
printf '#!/bin/sh\nexit 1\n' > /usr/local/bin/systemd-detect-virt
chmod 755 /usr/local/bin/systemd-detect-virt

install -d /usr/share/tabula/perfis
for perfil in infantil fundamental medio; do
    cp "$ROOT/packages/tabula-$perfil/files/usr/share/tabula/perfis/$perfil.conf" /usr/share/tabula/perfis/
done
install -m 755 "$ROOT/packages/tabula-base/files/usr/sbin/tabula-configurar" /usr/sbin/tabula-configurar

# Runs tabula-configurar: stdout in $saida, stderr in $erro, exit code in $codigo.
rodar() {
    : > /tmp/chamadas
    saida=$(/usr/sbin/tabula-configurar "$@" 2>/tmp/erro)
    codigo=$?
    erro=$(cat /tmp/erro)
}

# The notices, exactly as tabula-configurar prints them.
casa_filtro() { echo "No modo casa, estas contas voltam a ficar sem filtro de sites, como você escolheu antes: $1. Para mudar, use a Central da Escola."; }
casa_tempo() { echo "No modo casa, voltam a valer os limites de tempo de tela salvos para: $1."; }
ESCOLA_FILTRO="No modo escola, todas as contas compartilhadas têm filtro. As escolhas do modo casa ficam guardadas."
ESCOLA_FILTRO_DESLIGADO="No modo escola, as escolhas do modo casa sobre o filtro ficam guardadas. O filtro de sites está desligado neste computador."
ESCOLA_TEMPO="No modo escola, não há limite de tempo de tela. Os limites salvos ficam guardados para o modo casa."
ESCOLA_VEYON="No modo escola, o Veyon continua desligado até alguém importar de novo a chave do professor: sudo tabula-veyon aluno tabula.pem"
ESCOLA_VEYON_PROFESSOR="No modo escola, o Veyon continua desligado. Este computador ainda guarda a chave do professor: para ligar o Veyon, rode sudo tabula-veyon professor."

tem_linha() { grep -qxF -- "$2" <<<"$1"; }
sem_aviso() { ! grep -q '^No modo' <<<"$1"; }

step "1. school mode, two accounts"
rodar --modo escola --contas infantil,fundamental
[ "$codigo" -eq 0 ] || falha "1: saída $codigo ($erro)"
getent passwd criancas >/dev/null || falha "1: conta criancas"
getent passwd alunos-fundamental >/dev/null || falha "1: conta alunos-fundamental"
[ "$(cat /etc/tabula/modo; echo x)" = "$(printf 'escola\nx')" ] || falha "1: /etc/tabula/modo não é 'escola\\n'"
[ "$(cat /tmp/chamadas)" = "$(printf 'tabula-filtro-aplicar \ntabula-tempo-aplicar ')" ] ||
    falha "1: chamadas: $(cat /tmp/chamadas)"
sem_aviso "$saida" || falha "1: aviso de modo inesperado: $saida"

step "2. back to home mode: the kept choices are named"
install -d /etc/tabula/filtro/sem-filtro /etc/tabula/tempo
: > /etc/tabula/filtro/sem-filtro/alunos-fundamental
echo 60 > /etc/tabula/tempo/criancas
# A choice for an account that does not exist is not named.
: > /etc/tabula/filtro/sem-filtro/fantasma
echo 60 > /etc/tabula/tempo/fantasma
rodar --modo casa
[ "$codigo" -eq 0 ] || falha "2: saída $codigo ($erro)"
tem_linha "$saida" "$(casa_filtro alunos-fundamental)" || falha "2: aviso do filtro: $saida"
tem_linha "$saida" "$(casa_tempo criancas)" || falha "2: aviso do tempo: $saida"
rm -f /etc/tabula/filtro/sem-filtro/fantasma /etc/tabula/tempo/fantasma

step "3. school mode: the choices are put aside, not deleted"
rodar --modo escola
[ "$codigo" -eq 0 ] || falha "3: saída $codigo ($erro)"
tem_linha "$saida" "$ESCOLA_FILTRO" || falha "3: aviso do filtro: $saida"
tem_linha "$saida" "$ESCOLA_TEMPO" || falha "3: aviso do tempo: $saida"
[ -f /etc/tabula/filtro/sem-filtro/alunos-fundamental ] || falha "3: sem-filtro/alunos-fundamental sumiu"
[ -f /etc/tabula/tempo/criancas ] || falha "3: tempo/criancas sumiu"

step "4. same mode again: no notice"
rodar --modo escola
[ "$codigo" -eq 0 ] || falha "4: saída $codigo ($erro)"
sem_aviso "$saida" || falha "4: aviso de modo inesperado: $saida"

step "5. a new account starts filtered and without a limit"
: > /etc/tabula/filtro/sem-filtro/alunos-medio
echo 90 > /etc/tabula/tempo/alunos-medio
rodar --contas medio
[ "$codigo" -eq 0 ] || falha "5: saída $codigo ($erro)"
getent passwd alunos-medio >/dev/null || falha "5: conta alunos-medio"
[ ! -e /etc/tabula/filtro/sem-filtro/alunos-medio ] || falha "5: sem-filtro/alunos-medio ficou"
[ ! -e /etc/tabula/tempo/alunos-medio ] || falha "5: tempo/alunos-medio ficou"
[ -f /etc/tabula/tempo/criancas ] || falha "5: tempo/criancas de uma conta antiga sumiu"

step "6. a garbage mode file counts as school mode"
echo lixo > /etc/tabula/modo
rodar
[ "$codigo" -eq 0 ] || falha "6: saída $codigo ($erro)"
[ "$(cat /etc/tabula/modo; echo x)" = "$(printf 'escola\nx')" ] || falha "6: /etc/tabula/modo é $(cat /etc/tabula/modo)"
# Garbage was already school mode: nothing comes back or is put aside.
sem_aviso "$saida" || falha "6: aviso de modo inesperado: $saida"
# The same with no mode file at all.
rm -f /etc/tabula/modo
rodar --modo escola
[ "$codigo" -eq 0 ] || falha "6: saída $codigo ($erro)"
sem_aviso "$saida" || falha "6: aviso de modo inesperado sem /etc/tabula/modo: $saida"

step "7. a failed screen-time step only warns"
export STUB_SAIDA=1
rodar --modo escola
unset STUB_SAIDA
[ "$codigo" -eq 0 ] || falha "7: saída $codigo"
tem_linha "$erro" "tabula-configurar: não foi possível ajustar o tempo de tela" || falha "7: sem aviso: $erro"

step "8. --help"
ajuda=$(/usr/sbin/tabula-configurar --help; echo "codigo=$?")
esperado=$(printf '\nUsage:\n  tabula-configurar --modo escola|casa [--contas infantil,fundamental,medio]\n  tabula-configurar --listar\ncodigo=2')
[ "$ajuda" = "$esperado" ] || falha "8: --help: $ajuda"
[ "$(/usr/sbin/tabula-configurar --help | wc -l)" -eq 4 ] || falha "8: --help não tem 4 linhas"

step "9. whole filter off: the school notice does not claim filtering"
install -d /etc/tabula/filtro
: > /etc/tabula/filtro/desligado
rodar --modo casa
tem_linha "$saida" "$(casa_filtro alunos-fundamental)" || falha "9: aviso do filtro no modo casa: $saida"
rodar --modo escola
[ "$codigo" -eq 0 ] || falha "9: saída $codigo ($erro)"
tem_linha "$saida" "$ESCOLA_FILTRO_DESLIGADO" || falha "9: aviso do filtro desligado: $saida"
! tem_linha "$saida" "$ESCOLA_FILTRO" || falha "9: diz que todas as contas têm filtro: $saida"
tem_linha "$saida" "$ESCOLA_TEMPO" || falha "9: aviso do tempo: $saida"
rm -f /etc/tabula/filtro/desligado

step "10. tools not installed: their choices are not named"
mv /usr/sbin/tabula-filtro-listas /usr/sbin/tabula-tempo-aplicar /usr/sbin/tabula-veyon /tmp/
rodar --modo casa
[ "$codigo" -eq 0 ] || falha "10: saída $codigo ($erro)"
sem_aviso "$saida" || falha "10: aviso no modo casa sem as ferramentas: $saida"
rodar --modo escola
sem_aviso "$saida" || falha "10: aviso no modo escola sem as ferramentas: $saida"
mv /tmp/tabula-filtro-listas /tmp/tabula-tempo-aplicar /tmp/tabula-veyon /usr/sbin/

step "11. inside the installer's chroot: screen time only"
printf '#!/bin/sh\nexit 0\n' > /usr/local/bin/systemd-detect-virt
rodar --modo escola
[ "$codigo" -eq 0 ] || falha "11: saída $codigo ($erro)"
[ "$(cat /tmp/chamadas)" = "tabula-tempo-aplicar " ] || falha "11: chamadas: $(cat /tmp/chamadas)"
printf '#!/bin/sh\nexit 1\n' > /usr/local/bin/systemd-detect-virt

step "12. only the choices the tools act on are named"
echo 60 > /etc/tabula/tempo/alunos-medio            # Médio: TEMPO=nao
echo abc > /etc/tabula/tempo/alunos-fundamental     # not a number of minutes
echo 60 > /etc/tabula/tempo/root                    # not a shared account
: > /etc/tabula/filtro/sem-filtro/root
rodar --modo casa
[ "$codigo" -eq 0 ] || falha "12: saída $codigo ($erro)"
tem_linha "$saida" "$(casa_filtro alunos-fundamental)" || falha "12: aviso do filtro: $saida"
tem_linha "$saida" "$(casa_tempo criancas)" || falha "12: aviso do tempo: $saida"
# Only invalid limits left (a CR, as from a hand edit): no screen-time notice at all.
printf '60\r\n' > /etc/tabula/tempo/criancas
rodar --modo escola
[ "$codigo" -eq 0 ] || falha "12: saída $codigo ($erro)"
! grep -q 'tempo de tela' <<<"$saida" || falha "12: aviso do tempo com limites inválidos: $saida"
tem_linha "$saida" "$ESCOLA_FILTRO" || falha "12: aviso do filtro no modo escola: $saida"
rm -f /etc/tabula/tempo/alunos-medio /etc/tabula/tempo/alunos-fundamental /etc/tabula/tempo/root \
    /etc/tabula/filtro/sem-filtro/root
echo 60 > /etc/tabula/tempo/criancas

step "13. home mode turns Veyon off on every run; school mode leaves it alone"
VEYON_AVISO="Veyon desligado (stub)."
chamou_veyon() { grep -qxF "tabula-veyon desligar" /tmp/chamadas; }
rodar --modo escola
chamou_veyon && falha "13: o modo escola chamou tabula-veyon: $(cat /tmp/chamadas)"
! tem_linha "$saida" "$VEYON_AVISO" || falha "13: aviso do Veyon no modo escola: $saida"
rodar --modo casa
[ "$codigo" -eq 0 ] || falha "13: saída $codigo ($erro)"
chamou_veyon || falha "13: o modo casa não chamou tabula-veyon desligar: $(cat /tmp/chamadas)"
tem_linha "$saida" "$VEYON_AVISO" || falha "13: o aviso do Veyon não chegou: $saida"
# Already home mode: no mode change, and Veyon is turned off all the same.
rodar --modo casa
chamou_veyon || falha "13: a segunda vez no modo casa não chamou tabula-veyon"
rodar
chamou_veyon || falha "13: sem --modo, no modo casa salvo, não chamou tabula-veyon"
# Inside the installer's chroot too (tabula-veyon itself skips systemctl).
printf '#!/bin/sh\nexit 0\n' > /usr/local/bin/systemd-detect-virt
rodar --modo casa
chamou_veyon || falha "13: no chroot, o modo casa não chamou tabula-veyon"
printf '#!/bin/sh\nexit 1\n' > /usr/local/bin/systemd-detect-virt
export STUB_VEYON_SAIDA=1
rodar --modo casa
unset STUB_VEYON_SAIDA
[ "$codigo" -eq 0 ] || falha "13: uma falha do Veyon mudou a saída para $codigo"
tem_linha "$erro" "tabula-configurar: não foi possível desligar o Veyon" || falha "13: sem aviso da falha: $erro"
mv /usr/sbin/tabula-veyon /tmp/
rodar --modo casa
[ "$codigo" -eq 0 ] || falha "13: sem tabula-veyon, saída $codigo ($erro)"
[ -z "$erro" ] || falha "13: sem tabula-veyon, erro: $erro"
mv /tmp/tabula-veyon /usr/sbin/
rodar --modo escola

step "14. back in school mode, Veyon stays off until the teacher's key comes back"
# The stub leaves the markers alone, so each case sets up its own.
veyon_escola() { # casa -> escola, with the Veyon state as set up now
    rodar --modo casa
    rodar --modo escola
    [ "$codigo" -eq 0 ] || falha "14: saída $codigo ($erro)"
}
rm -rf /etc/tabula/veyon /etc/veyon
veyon_escola
tem_linha "$saida" "$ESCOLA_VEYON" || falha "14: sem o aviso do Veyon: $saida"
! tem_linha "$saida" "$ESCOLA_VEYON_PROFESSOR" || falha "14: aviso do professor sem a chave dele: $saida"
# Same mode again: no notice.
rodar --modo escola
! grep -q Veyon <<<"$saida" || falha "14: aviso do Veyon sem mudar o modo: $saida"
# A teacher's computer that kept its key pair.
mkdir -p /etc/veyon/keys/private/tabula
veyon_escola
tem_linha "$saida" "$ESCOLA_VEYON_PROFESSOR" || falha "14: sem o aviso do computador do professor: $saida"
! tem_linha "$saida" "$ESCOLA_VEYON" || falha "14: pediu a chave do professor no computador dele: $saida"
rm -rf /etc/veyon
# A computer that has a Veyon role is not told Veyon is off.
for papel in aluno professor; do
    mkdir -p /etc/tabula/veyon
    : > /etc/tabula/veyon/$papel
    veyon_escola
    ! grep -q Veyon <<<"$saida" || falha "14: aviso do Veyon num computador de $papel: $saida"
    rm -rf /etc/tabula/veyon
done
# Without tabula-veyon (no tabula-laboratorio), nothing about Veyon.
mv /usr/sbin/tabula-veyon /tmp/
veyon_escola
! grep -q Veyon <<<"$saida" || falha "14: aviso do Veyon sem tabula-veyon: $saida"
mv /tmp/tabula-veyon /usr/sbin/
# Going to home mode never shows the school notice.
rodar --modo casa
! tem_linha "$saida" "$ESCOLA_VEYON" || falha "14: aviso do modo escola ao ir para o modo casa: $saida"
rodar --modo escola

step "15. shared accounts decide automatic login"
LIGHTDM=/etc/lightdm/lightdm.conf
CONTAS_70=/etc/lightdm/lightdm.conf.d/70-tabula-contas.conf
COMENTADA="#autologin-user= (tabula-configurar: as contas compartilhadas decidem o login automático) professor"
install -d /etc/lightdm
lightdm_com_adulto() {
    printf '[Seat:*]\nautologin-user=professor\nautologin-user-timeout=0\ngreeter-session=slick-greeter\n' > "$LIGHTDM"
}
autologin_comentado() { # caso
    ! grep -q '^autologin-user=' "$LIGHTDM" || falha "$1: autologin-user= ainda ativo: $(cat "$LIGHTDM")"
    grep -qxF "$COMENTADA" "$LIGHTDM" || falha "$1: linha comentada ausente: $(cat "$LIGHTDM")"
    grep -qx 'autologin-user-timeout=0' "$LIGHTDM" || falha "$1: autologin-user-timeout= mudou"
    grep -qx 'greeter-session=slick-greeter' "$LIGHTDM" || falha "$1: greeter-session= mudou"
}
cp /etc/tabula/contas /tmp/contas-salvas
# Several accounts (all three by now): the login screen shows, nobody logs in
# by themselves.
lightdm_com_adulto
rodar --modo escola
[ "$codigo" -eq 0 ] || falha "15: saída $codigo ($erro)"
autologin_comentado "15 (três contas)"
[ ! -e "$CONTAS_70" ] || falha "15: $CONTAS_70 com três contas"
# One account: it logs in by itself, and the adult's line does not override it.
echo fundamental > /etc/tabula/contas
lightdm_com_adulto
rodar --modo escola
[ "$codigo" -eq 0 ] || falha "15: saída $codigo ($erro)"
autologin_comentado "15 (uma conta)"
grep -qx 'autologin-user=alunos-fundamental' "$CONTAS_70" 2>/dev/null || falha "15: $CONTAS_70 sem alunos-fundamental"
# A second run leaves the commented line alone.
rodar --modo escola
autologin_comentado "15 (de novo)"
[ "$(grep -c 'autologin-user=' "$LIGHTDM")" -eq 1 ] || falha "15: linha duplicada: $(cat "$LIGHTDM")"
# Only the adult: the installer's choice stays.
: > /etc/tabula/contas
lightdm_com_adulto
rodar --modo escola
[ "$codigo" -eq 0 ] || falha "15: saída $codigo ($erro)"
grep -qx 'autologin-user=professor' "$LIGHTDM" || falha "15: sem contas, autologin-user= do adulto sumiu"
[ ! -e "$CONTAS_70" ] || falha "15: $CONTAS_70 sem contas"
# Without lightdm.conf nothing breaks.
rm -f "$LIGHTDM"
cp /tmp/contas-salvas /etc/tabula/contas
rodar --modo escola
[ "$codigo" -eq 0 ] || falha "15: sem lightdm.conf, saída $codigo ($erro)"
[ ! -e "$LIGHTDM" ] || falha "15: lightdm.conf criado"

step "16. a link in place of Meus Trabalhos does not hand another folder to the account"
install -d -m 0755 /alvo
# shellcheck disable=SC2016 # expanded by the account's shell
runuser -u criancas -- sh -c 'rm -rf "$HOME/Meus Trabalhos" && ln -s /alvo "$HOME/Meus Trabalhos"'
rodar --modo casa
[ "$codigo" -eq 0 ] || falha "16: saída $codigo ($erro)"
[ "$(stat -c '%U:%G %a' /alvo)" = "root:root 755" ] || falha "16: /alvo ficou $(stat -c '%U:%G %a' /alvo)"
runuser -u criancas -- rm "/home/criancas/Meus Trabalhos"
rodar --modo casa
if [ ! -d "/home/criancas/Meus Trabalhos" ] || [ -L "/home/criancas/Meus Trabalhos" ] ||
    [ "$(stat -c %U "/home/criancas/Meus Trabalhos")" != criancas ]; then
    falha "16: Meus Trabalhos não foi recriada pela conta"
fi

step "17. an unreachable or missing home does not stop the mode change"
AVISO_TRABALHOS="tabula-configurar: não foi possível criar a pasta Meus Trabalhos da conta criancas."
rodar --modo escola
if [ ! -e /etc/tabula/laboratorio/criancas ] || [ ! -e /etc/tabula/laboratorio/alunos-fundamental ]; then
    falha "17: o modo escola não marcou as contas: $(ls /etc/tabula/laboratorio)"
fi
chown root:root /home/criancas
chmod 0700 /home/criancas
rodar --modo casa
[ "$codigo" -eq 0 ] || falha "17: saída $codigo ($erro)"
[ "$erro" = "$AVISO_TRABALHOS" ] || falha "17: aviso: $erro"
[ -z "$(ls /etc/tabula/laboratorio)" ] || falha "17: marcas do laboratório ficaram: $(ls /etc/tabula/laboratorio)"
[ "$(head -n 1 /etc/tabula/modo)" = casa ] || falha "17: modo $(cat /etc/tabula/modo)"
grep -q '^autologin-user=' "$CONTAS_70" 2>/dev/null && falha "17: login automático com três contas"
rm -rf /home/criancas
rodar --modo escola
[ "$codigo" -eq 0 ] || falha "17: sem a pasta, saída $codigo ($erro)"
[ -z "$erro" ] || falha "17: sem a pasta, erro: $erro"
[ "$(stat -c '%a %U:%G' /home/criancas)" = "700 criancas:criancas" ] ||
    falha "17: a pasta recriada é $(stat -c '%a %U:%G' /home/criancas)"
[ -d "/home/criancas/Meus Trabalhos" ] || falha "17: sem Meus Trabalhos na pasta recriada"
[ -e /etc/tabula/laboratorio/criancas ] || falha "17: sem a marca do laboratório de criancas"

if [ "$falhou" -eq 0 ]; then
    echo "PASS: tabula-configurar"
fi
exit "$falhou"
