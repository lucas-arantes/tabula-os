#!/bin/bash
# Tests that Veyon stays off in home mode, as root in a debian:trixie
# container (CI, or tests/laboratorio/veyon.sh --container), with stubs for
# veyon-cli, systemctl and systemd-detect-virt:
#
# 1. in school mode, "tabula-veyon aluno" makes a student PC;
# 2. in home mode, "aluno" and "professor" refuse (exit 3, one sentence) and
#    change nothing;
# 3. "desligar" drops the student marker and the teacher's key, stops the
#    service and says so; a second run is silent;
# 4. on the teacher's computer, "desligar" drops the marker but keeps the
#    key pair and tabula.pem;
# 5. inside the installer's chroot, "desligar" removes the files without
#    touching the running service;
# 6. "estado" and the usage text;
# 7. tabula-configurar --modo casa turns a student PC off, even when the run
#    stops partway, and --modo escola does not turn it back on (and says so);
# 8. the package's postinst turns Veyon off on a home computer only;
# 9. tabula-preparar-pendrive: a home-mode stick carries no key and no Veyon
#    instructions, --chave-veyon is refused in home mode, and a home computer
#    cannot be the teacher's. Home sticks name the computers tabula-casa-NN
#    and their LEIA-ME speaks to a family; school sticks keep tabula-lab-NN;
#    --prefixo wins in both.
# "A && B || falha" reports when either check fails, which is what is meant.
# shellcheck disable=SC2015
set -uo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
if [ "${1:-}" = --container ]; then
    engine=$(command -v podman || command -v docker)
    exec "$engine" run --rm -v "$ROOT:/src:z" -w /src docker.io/library/debian:trixie tests/laboratorio/veyon.sh
fi
[ -f /.dockerenv ] || [ -f /run/.containerenv ] || [ "${TABULA_IN_CONTAINER:-}" = 1 ] ||
    { echo "rode num contêiner: tests/laboratorio/veyon.sh --container" >&2; exit 1; }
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
apt-get install -y -qq --no-install-recommends fdisk dosfstools mtools >/dev/null ||
    { echo "apt-get falhou" >&2; exit 1; }

# veyon-cli: logs its arguments and makes the key files Veyon would make
# ("authkeys create" makes the pair: a private and a public key).
cat > /usr/local/bin/veyon-cli <<'STUB'
#!/bin/sh
printf '%s\n' "veyon-cli $*" >> /tmp/chamadas
case "$1 $2" in
    "authkeys create")
        mkdir -p "/etc/veyon/keys/private/$3" "/etc/veyon/keys/public/$3"
        echo privada > "/etc/veyon/keys/private/$3/key"
        echo publica > "/etc/veyon/keys/public/$3/key"
        ;;
    "authkeys export") echo publica > "$4" ;;
    "authkeys import") mkdir -p "/etc/veyon/keys/public/${3%/public}" && cp "$4" "/etc/veyon/keys/public/${3%/public}/key" ;;
esac
exit 0
STUB
printf '#!/bin/sh\nprintf "%%s\\n" "systemctl $*" >> /tmp/chamadas\n' > /usr/local/bin/systemctl
# Not inside a chroot unless /tmp/chroot exists.
printf '#!/bin/sh\n[ -e /tmp/chroot ]\n' > /usr/local/bin/systemd-detect-virt
chmod 755 /usr/local/bin/veyon-cli /usr/local/bin/systemctl /usr/local/bin/systemd-detect-virt
# tabula-veyon only calls systemctl on a running systemd.
mkdir -p /run/systemd/system

install -m 755 "$ROOT/packages/tabula-laboratorio/files/usr/sbin/tabula-veyon" /usr/sbin/tabula-veyon
install -m 755 "$ROOT/packages/tabula-base/files/usr/sbin/tabula-configurar" /usr/sbin/tabula-configurar
echo "-----BEGIN PUBLIC KEY-----" > /tmp/tabula.pem

# Runs a command: stdout in $saida, stderr in $erro, exit code in $codigo.
rodar() {
    : > /tmp/chamadas
    saida=$("$@" 2>/tmp/erro)
    codigo=$?
    erro=$(cat /tmp/erro)
}
veyon() { rodar /usr/sbin/tabula-veyon "$@"; }
modo() { echo "$1" > /etc/tabula/modo; }
chamou() { grep -qxF -- "$1" /tmp/chamadas; }

ALUNO=/etc/tabula/veyon/aluno
PROFESSOR=/etc/tabula/veyon/professor
PUBLICA=/etc/veyon/keys/public/tabula
PRIVADA=/etc/veyon/keys/private/tabula/key
PEM=/var/lib/tabula/veyon/tabula.pem
RECUSA="Este computador está no modo casa, em que o Veyon fica desligado; para usá-lo, passe antes para o modo escola com sudo tabula-configurar --modo escola."
AVISO_ALUNO="Veyon desligado. O computador do professor não vê mais esta tela. Para ligar o Veyon de novo no modo escola, importe outra vez a chave do professor: sudo tabula-veyon aluno tabula.pem"
AVISO_PROFESSOR="Veyon desligado neste computador do professor. A chave continua guardada: de volta ao modo escola, rode sudo tabula-veyon professor."
ESTADO_ALUNO="Computador de aluno (Veyon ligado)."
ESTADO_PROFESSOR="Computador do professor."
ESTADO_DESLIGADO="Veyon desligado neste computador."

aluno_escola() { # makes this a student PC in school mode
    mkdir -p /etc/tabula
    modo escola
    veyon aluno /tmp/tabula.pem
}

step "1. school mode: a student PC"
aluno_escola
[ "$codigo" -eq 0 ] || falha "1: saída $codigo ($erro)"
[ -f "$ALUNO" ] && [ -f "$PUBLICA/key" ] || falha "1: sem marca de aluno ou sem chave"
chamou "systemctl restart veyon.service" || falha "1: o serviço não reiniciou: $(cat /tmp/chamadas)"
# A missing or garbage mode file is school mode too.
rm -f /etc/tabula/modo
veyon aluno /tmp/tabula.pem
[ "$codigo" -eq 0 ] || falha "1: sem /etc/tabula/modo, saída $codigo ($erro)"

step "2. home mode: aluno and professor refuse and change nothing"
modo casa
for papel in aluno professor; do
    veyon "$papel" /tmp/tabula.pem
    [ "$codigo" -eq 3 ] || falha "2: $papel saiu com $codigo"
    [ "$erro" = "$RECUSA" ] || falha "2: $papel, mensagem: $erro"
    [ ! -s /tmp/chamadas ] || falha "2: $papel chamou: $(cat /tmp/chamadas)"
done
[ ! -e "$PROFESSOR" ] && [ ! -e "$PRIVADA" ] || falha "2: professor mudou alguma coisa"
[ -f "$ALUNO" ] || falha "2: a recusa apagou a marca de aluno"
# Managing the teacher's list stays allowed.
veyon turma limpar
[ "$codigo" -eq 0 ] || falha "2: turma limpar saiu com $codigo ($erro)"

step "3. desligar on a student PC"
veyon desligar
[ "$codigo" -eq 0 ] || falha "3: saída $codigo ($erro)"
[ "$saida" = "$AVISO_ALUNO" ] || falha "3: aviso: $saida"
[ ! -e "$ALUNO" ] || falha "3: a marca de aluno ficou"
[ ! -e "$PUBLICA" ] || falha "3: a chave do professor ficou"
chamou "systemctl stop veyon.service" || falha "3: o serviço não parou: $(cat /tmp/chamadas)"
veyon desligar
[ "$codigo" -eq 0 ] && [ -z "$saida" ] && [ -z "$erro" ] || falha "3: a segunda vez não ficou quieta: $saida $erro"
# A trusted key left without the marker (a hand edit) is dropped too.
mkdir -p "$PUBLICA"
veyon desligar
[ ! -e "$PUBLICA" ] && [ "$saida" = "$AVISO_ALUNO" ] || falha "3: chave sem marca: $saida"

step "4. desligar on the teacher's computer keeps its key"
modo escola
veyon professor
[ "$codigo" -eq 0 ] && [ -f "$PROFESSOR" ] && [ -f "$PRIVADA" ] && [ -f "$PEM" ] || falha "4: professor ($erro)"
modo casa
veyon desligar
[ "$codigo" -eq 0 ] || falha "4: saída $codigo ($erro)"
[ "$saida" = "$AVISO_PROFESSOR" ] || falha "4: aviso: $saida"
[ ! -e "$PROFESSOR" ] || falha "4: a marca de professor ficou"
[ -f "$PRIVADA" ] && [ -f "$PEM" ] || falha "4: a chave do professor sumiu"
[ -f "$PUBLICA/key" ] || falha "4: a parte pública do par do professor sumiu"
# A second run is silent: the teacher's own public key is no trusted key.
veyon desligar
[ -z "$saida" ] || falha "4: a segunda vez não ficou quieta: $saida"
# Back in school mode, the same key is used again.
modo escola
veyon professor
[ "$codigo" -eq 0 ] || falha "4: professor de novo saiu com $codigo"
! chamou "veyon-cli authkeys create tabula" || falha "4: criou outra chave"

step "5. inside the installer's chroot"
rm -f "$PROFESSOR"
aluno_escola
modo casa
touch /tmp/chroot
veyon desligar
rm -f /tmp/chroot
[ "$codigo" -eq 0 ] && [ ! -e "$ALUNO" ] && [ ! -e "$PUBLICA" ] || falha "5: no chroot, os arquivos ficaram"
! grep -q '^systemctl' /tmp/chamadas || falha "5: chamou systemctl no chroot: $(cat /tmp/chamadas)"

step "6. estado and usage"
veyon estado
[ "$saida" = "$ESTADO_DESLIGADO" ] || falha "6: estado desligado: $saida"
aluno_escola
veyon estado
[ "$saida" = "$ESTADO_ALUNO" ] || falha "6: estado aluno: $saida"
veyon professor
veyon estado
[ "$saida" = "$ESTADO_PROFESSOR" ] || falha "6: estado professor: $saida"
veyon
[ "$codigo" -eq 2 ] || falha "6: sem argumentos saiu com $codigo"
grep -q "tabula-veyon desligar" <<<"$saida" || falha "6: o uso não cita desligar: $saida"
! grep -q "set -eu" <<<"$saida" || falha "6: o uso mostra código: $saida"

step "7. tabula-configurar turns a student PC off, and school mode does not bring it back"
# A student PC: no key pair of its own, left from the teacher steps above.
rm -f "$PROFESSOR"
rm -rf /etc/veyon/keys/private
aluno_escola
rodar /usr/sbin/tabula-configurar --modo casa
[ "$codigo" -eq 0 ] || falha "7: saída $codigo ($erro)"
grep -qxF "$AVISO_ALUNO" <<<"$saida" || falha "7: sem o aviso do Veyon: $saida"
[ ! -e "$ALUNO" ] && [ ! -e "$PUBLICA" ] || falha "7: o Veyon continuou ligado"
rodar /usr/sbin/tabula-configurar --modo escola
[ "$codigo" -eq 0 ] || falha "7: escola, saída $codigo ($erro)"
grep -qxF "No modo escola, o Veyon continua desligado até alguém importar de novo a chave do professor: sudo tabula-veyon aluno tabula.pem" <<<"$saida" ||
    falha "7: o modo escola não avisou que o Veyon continua desligado: $saida"
[ ! -e "$ALUNO" ] && [ ! -e "$PUBLICA" ] || falha "7: o modo escola religou o Veyon"
veyon estado
[ "$saida" = "$ESTADO_DESLIGADO" ] || falha "7: estado depois de voltar ao modo escola: $saida"
# The teacher's computer keeps its key pair: the notice says how to turn Veyon on.
modo escola
veyon professor
rodar /usr/sbin/tabula-configurar --modo casa
rodar /usr/sbin/tabula-configurar --modo escola
grep -qxF "No modo escola, o Veyon continua desligado. Este computador ainda guarda a chave do professor: para ligar o Veyon, rode sudo tabula-veyon professor." <<<"$saida" ||
    falha "7: o modo escola não disse como ligar o Veyon no computador do professor: $saida"
rm -rf /etc/veyon/keys/private /etc/veyon/keys/public/tabula
# A home-mode run that stops partway (a profile that is not installed) has
# already turned Veyon off.
aluno_escola
rodar /usr/sbin/tabula-configurar --modo casa --contas perfil-que-nao-existe
[ "$codigo" -ne 0 ] || falha "7: um perfil que não existe não parou tabula-configurar"
[ "$(head -n 1 /etc/tabula/modo)" = casa ] || falha "7: o modo casa não foi salvo"
[ ! -e "$ALUNO" ] && [ ! -e "$PUBLICA" ] || falha "7: parou no meio e deixou o Veyon ligado"

step "8. postinst"
POSTINST="$ROOT/packages/tabula-laboratorio/debian/postinst"
aluno_escola
rodar sh "$POSTINST" configure
[ "$codigo" -eq 0 ] && [ -f "$ALUNO" ] || falha "8: no modo escola, o postinst mexeu no Veyon"
rm -f /etc/tabula/modo
rodar sh "$POSTINST" configure
[ -f "$ALUNO" ] || falha "8: sem modo (imagem do live), o postinst mexeu no Veyon"
modo casa
rodar sh "$POSTINST" configure
[ "$codigo" -eq 0 ] || falha "8: saída $codigo ($erro)"
[ ! -e "$ALUNO" ] && [ ! -e "$PUBLICA" ] || falha "8: no modo casa, o Veyon continuou ligado"

step "9. tabula-preparar-pendrive"
PREPARAR="$ROOT/packages/tabula-professor/files/usr/sbin/tabula-preparar-pendrive"
# A stand-in for the hybrid ISO: a small disk image with an MBR partition table.
head -c 3000000 /dev/zero > /tmp/tabula.iso
echo 'start=2048, type=83' | sfdisk --quiet /tmp/tabula.iso
pendrive() { # imagem [opções...]
    local imagem=$1
    shift
    rm -f "$imagem"
    rodar "$PREPARAR" --imagem "$imagem" --contas infantil --admin professor --senha-hash 'x' "$@" /tmp/tabula.iso
}
arquivos() { # imagem -> files on its TABULALAB partition
    local inicio
    inicio=$(sfdisk -d "$1" | sed -n 's/.*start= *\([0-9]*\).*type=c.*/\1/p')
    mdir -b -i "$1@@$((inicio * 512))" ::/ | sed 's|.*/||'
}
ler() { # imagem arquivo -> its text on the TABULALAB partition
    local inicio
    inicio=$(sfdisk -d "$1" | sed -n 's/.*start= *\([0-9]*\).*type=c.*/\1/p')
    mtype -i "$1@@$((inicio * 512))" "::/$2"
}
leia_me() { ler "$1" LEIA-ME.txt; }
modo escola
pendrive /tmp/casa.img --modo casa --chave-veyon /tmp/tabula.pem
[ "$codigo" -eq 3 ] || falha "9: --chave-veyon no modo casa saiu com $codigo"
[ "$erro" = "No modo casa o Veyon fica desligado, então o pendrive não leva a chave do professor: tire a opção --chave-veyon." ] ||
    falha "9: mensagem: $erro"
[ ! -e /tmp/casa.img ] || falha "9: a recusa gravou a imagem"
pendrive /tmp/casa.img --modo casa
[ "$codigo" -eq 0 ] || falha "9: modo casa saiu com $codigo ($erro)"
arquivos /tmp/casa.img | grep -qix tabula-veyon.pem && falha "9: o pendrive do modo casa leva a chave"
leia_me /tmp/casa.img | grep -q Veyon && falha "9: o LEIA-ME do modo casa fala do Veyon"
leia_me /tmp/casa.img | grep -qi "professor\|Pendrive de laboratório\|computador do laboratório" &&
    falha "9: o LEIA-ME do modo casa fala de escola"
leia_me /tmp/casa.img | grep -q "tabula-casa-01, tabula-casa-02" || falha "9: o LEIA-ME do modo casa não diz os nomes"
ler /tmp/casa.img tabula-lab.conf | grep -qx PREFIXO=tabula-casa || falha "9: o pendrive do modo casa não usa o prefixo tabula-casa"
pendrive /tmp/casa.img --modo casa --prefixo familia
[ "$codigo" -eq 0 ] || falha "9: --prefixo no modo casa saiu com $codigo ($erro)"
ler /tmp/casa.img tabula-lab.conf | grep -qx PREFIXO=familia || falha "9: --prefixo no modo casa não foi usado"
leia_me /tmp/casa.img | grep -q "familia-01, familia-02" || falha "9: o LEIA-ME do modo casa ignora --prefixo"
# --sem-veyon wins over --chave-veyon, as in school mode.
pendrive /tmp/casa.img --modo casa --sem-veyon --chave-veyon /tmp/tabula.pem
[ "$codigo" -eq 0 ] || falha "9: --sem-veyon --chave-veyon no modo casa saiu com $codigo ($erro)"
arquivos /tmp/casa.img | grep -qix tabula-veyon.pem && falha "9: --sem-veyon --chave-veyon no modo casa leva a chave"
pendrive /tmp/escola.img --modo escola --chave-veyon /tmp/tabula.pem
[ "$codigo" -eq 0 ] || falha "9: modo escola saiu com $codigo ($erro)"
arquivos /tmp/escola.img | grep -qix tabula-veyon.pem || falha "9: o pendrive do modo escola não leva a chave"
leia_me /tmp/escola.img | grep -q "sudo tabula-veyon turma adicionar" || falha "9: o LEIA-ME do modo escola não fala do Veyon"
leia_me /tmp/escola.img | grep -q "^Pendrive de laboratório do Tabula" || falha "9: o LEIA-ME do modo escola mudou"
leia_me /tmp/escola.img | grep -q "tabula-lab-01, tabula-lab-02" || falha "9: o LEIA-ME do modo escola não diz os nomes"
ler /tmp/escola.img tabula-lab.conf | grep -qx PREFIXO=tabula-lab || falha "9: o pendrive do modo escola não usa o prefixo tabula-lab"
pendrive /tmp/escola.img --modo escola --sem-veyon --prefixo sala3
[ "$codigo" -eq 0 ] || falha "9: --prefixo no modo escola saiu com $codigo ($erro)"
ler /tmp/escola.img tabula-lab.conf | grep -qx PREFIXO=sala3 || falha "9: --prefixo no modo escola não foi usado"
leia_me /tmp/escola.img | grep -q "sala3-01, sala3-02" || falha "9: o LEIA-ME do modo escola ignora --prefixo"
# A home computer cannot be the teacher's, even with a tabula.pem kept from
# its school-mode days.
modo casa
pendrive /tmp/escola.img --modo escola
[ "$codigo" -eq 3 ] || falha "9: computador no modo casa como professor saiu com $codigo"
[ "$erro" = "Este computador está no modo casa e não pode ser o computador do professor: use --chave-veyon com o arquivo tabula.pem do computador do professor, ou --sem-veyon." ] ||
    falha "9: mensagem: $erro"
pendrive /tmp/escola.img --modo escola --sem-veyon
[ "$codigo" -eq 0 ] || falha "9: --sem-veyon num computador no modo casa saiu com $codigo ($erro)"
arquivos /tmp/escola.img | grep -qix tabula-veyon.pem && falha "9: --sem-veyon e mesmo assim leva a chave"
pendrive /tmp/escola.img --modo escola --chave-veyon /tmp/tabula.pem
[ "$codigo" -eq 0 ] || falha "9: --chave-veyon num computador no modo casa saiu com $codigo ($erro)"

step "10. Tabula's pt_BR translation replaces Veyon's"
traducao=/usr/share/veyon/translations/veyon_pt_BR.qm
mkdir -p "$(dirname "$traducao")"
echo debian > "$traducao"
sh "$ROOT/packages/tabula-laboratorio/debian/preinst" install || falha "10: preinst install"
[ -e "$traducao" ] && falha "10: Debian's translation is still in place"
[ "$(cat "$traducao.debian" 2>/dev/null)" = debian ] || falha "10: Debian's translation was not kept"
grep -q tabula-laboratorio <<<"$(dpkg-divert --list "$traducao")" || falha "10: diversion not registered"
sh "$ROOT/packages/tabula-laboratorio/debian/postrm" remove || falha "10: postrm remove"
[ "$(cat "$traducao" 2>/dev/null)" = debian ] || falha "10: postrm did not bring Debian's translation back"
[ -z "$(dpkg-divert --list "$traducao")" ] || falha "10: diversion still registered"

if [ "$falhou" -eq 0 ]; then
    echo "PASS: Veyon no modo casa"
fi
exit "$falhou"
