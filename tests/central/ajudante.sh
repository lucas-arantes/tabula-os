#!/bin/bash
# Tests the Central's helper (packages/tabula-central/data/ajudante) as root in
# a debian:trixie container (CI, or tests/central/ajudante.sh --container).
#
# The tools it hands over to are stubs that log how they were called, one
# bracketed field per argument (so an address that got split or globbed shows
# up as extra fields), so this checks only the helper: which actions it accepts, what it refuses before
# anything runs (exit 1 for a malformed call, exit 3 for an address it will not
# pass on), and that a tool's own refusal (exit 3 and its message) reaches the
# Central unchanged.
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
if [ "${1:-}" = --container ]; then
    engine=$(command -v podman || command -v docker)
    exec "$engine" run --rm -v "$ROOT:/src:z" -w /src docker.io/library/debian:trixie tests/central/ajudante.sh
fi
[ -f /.dockerenv ] || [ -f /run/.containerenv ] || [ "${TABULA_IN_CONTAINER:-}" = 1 ] ||
    { echo "rode num contêiner: tests/central/ajudante.sh --container" >&2; exit 1; }
[ "$(id -u)" -eq 0 ] || { echo "precisa de root" >&2; exit 1; }

# Messages with accents must compare the same everywhere.
export LC_ALL=C.UTF-8
AJUDANTE=$ROOT/packages/tabula-central/data/ajudante
cd "$ROOT"
FERRAMENTAS=(tabula-configurar tabula-filtro-aplicar tabula-filtro-listas tabula-tempo-aplicar
    tabula-laboratorio-restaurar tabula-acessibilidade-aplicar tabula-conteudo)

stub() {
    cat >"/usr/sbin/$1" <<'EOF'
#!/bin/sh
{
    printf '%s' "$(basename "$0")"
    for arg in "$@"; do printf ' [%s]' "$arg"; done
    echo
} >> /tmp/chamadas
[ -z "${STUB_MENSAGEM:-}" ] || echo "$STUB_MENSAGEM" >&2
exit "${STUB_SAIDA:-0}"
EOF
    chmod 755 "/usr/sbin/$1"
}

for ferramenta in "${FERRAMENTAS[@]}"; do
    stub "$ferramenta"
done
install -d /usr/share/tabula/perfis /etc/tabula/laboratorio
cp "$ROOT/packages/tabula-infantil/files/usr/share/tabula/perfis/infantil.conf" /usr/share/tabula/perfis/
: >/etc/tabula/laboratorio/criancas

falhas=0
falhou() {
    echo "FALHOU: $*" >&2
    falhas=1
}

# Runs the helper; leaves its exit code, last stderr line and the logged calls.
rodar() {
    : >/tmp/chamadas
    set +e
    sh "$AJUDANTE" "$@" >/dev/null 2>/tmp/erro
    saida=$?
    set -e
    erro=$(tail -n 1 /tmp/erro)
    chamadas=$(cat /tmp/chamadas)
}

# espera CASO SAIDA CHAMADA [ULTIMA_LINHA_DE_ERRO]
espera() {
    local caso=$1 antes=$falhas
    falhas=0
    [ "$saida" = "$2" ] || falhou "$caso: saiu com $saida, esperava $2 (erro: $erro)"
    [ "$chamadas" = "$3" ] || falhou "$caso: chamou '$chamadas', esperava '$3'"
    if [ $# -ge 4 ]; then
        [ "$erro" = "$4" ] || falhou "$caso: erro '$erro', esperava '$4'"
    fi
    [ "$falhas" -ne 0 ] || echo "ok: $caso"
    [ "$antes" -eq 0 ] || falhas=1
}

# espera_erro CASO SAIDA TRECHO: exits with SAIDA, calls nothing, and says TRECHO.
espera_erro() {
    case "$erro" in
        *"$3"*) espera "$1" "$2" "" ;;
        *)
            falhou "$1: erro '$erro' não contém '$3'"
            espera "$1" "$2" ""
            ;;
    esac
}

echo "==> filtro-site"
rodar filtro-site bloquear exemplo.com.br
espera "bloquear" 0 "tabula-filtro-listas [bloquear] [exemplo.com.br]"
rodar filtro-site liberar Açaí.com.br
espera "liberar com acento, sem mexer" 0 "tabula-filtro-listas [liberar] [Açaí.com.br]"
rodar filtro-site remover 'a b'
espera "remover com espaço, sem mexer" 0 "tabula-filtro-listas [remover] [a b]"
rodar filtro-site remover ' a.com '
espera "espaços nas pontas, sem mexer" 0 "tabula-filtro-listas [remover] [ a.com ]"
# The working directory is the repository, so an unquoted address would glob.
rodar filtro-site bloquear '*'
espera "asterisco, sem expandir" 0 "tabula-filtro-listas [bloquear] [*]"
rodar filtro-site bloquear -x.com
espera "endereço começando com -" 0 "tabula-filtro-listas [bloquear] [-x.com]"
rodar filtro-site remover 'https://www.exemplo.com.br/x?y=1&z'
espera "endereço colado do navegador" 0 "tabula-filtro-listas [remover] [https://www.exemplo.com.br/x?y=1&z]"
rodar filtro-site bloquear ''
espera_erro "endereço vazio" 1 "falta o endereço"
rodar filtro-site bloquear $'a.com\nserver=/x/'
espera "duas linhas" 3 "" "O endereço tem mais de uma linha."
rodar filtro-site liberar $'a.com\r'
espera "retorno de carro" 3 "" "O endereço tem mais de uma linha."
longo=$(printf 'a%.0s' $(seq 1024))
rodar filtro-site bloquear "$longo"
espera "1024 letras passam" 0 "tabula-filtro-listas [bloquear] [$longo]"
rodar filtro-site bloquear "${longo}a"
espera "1025 letras" 3 "" "O endereço é comprido demais (o máximo são 253 letras)."
rodar filtro-site apagar x
espera_erro "ação de lista desconhecida" 1 "uso: filtro-site"
rodar filtro-site bloquear
espera_erro "sem endereço" 1 "uso: filtro-site"
rodar filtro-site bloquear a.com b.com
espera_erro "dois endereços" 1 "uso: filtro-site"
mensagem="Não dá para liberar youtube.com: buscadores como Google, Bing e Yandex, o YouTube e outros sites que têm busca segura não podem ser liberados, porque isso desligaria a busca segura."
STUB_SAIDA=3 STUB_MENSAGEM=$mensagem rodar filtro-site liberar youtube.com
espera "recusa da ferramenta chega inteira" 3 "tabula-filtro-listas [liberar] [youtube.com]" "$mensagem"
STUB_SAIDA=1 STUB_MENSAGEM="tabula-filtro-listas: a lista foi salva, mas…" rodar filtro-site bloquear a.com
espera "erro da ferramenta" 1 "tabula-filtro-listas [bloquear] [a.com]" "tabula-filtro-listas: a lista foi salva, mas…"

echo "==> filtro-conta"
rodar filtro-conta alunos-medio desligar
espera "desligar por conta" 0 "tabula-filtro-aplicar [--conta] [alunos-medio] [desligar]"
rodar filtro-conta alunos-medio ligar
espera "ligar por conta" 0 "tabula-filtro-aplicar [--conta] [alunos-medio] [ligar]"
for conta in Alunos ../x -x ''; do
    rodar filtro-conta "$conta" ligar
    espera_erro "conta inválida '$conta'" 1 "nome de conta inválido"
done
rodar filtro-conta alunos-medio talvez
espera_erro "escolha desconhecida" 1 "uso: filtro-conta"
rodar filtro-conta alunos-medio
espera_erro "sem escolha" 1 "uso: filtro-conta"
STUB_SAIDA=3 STUB_MENSAGEM="Recusado." rodar filtro-conta professor ligar
espera "recusa por conta" 3 "tabula-filtro-aplicar [--conta] [professor] [ligar]" "Recusado."

echo "==> sem tabula-filtro-listas (tabula-filtro antigo)"
rm /usr/sbin/tabula-filtro-listas
rodar filtro-conta alunos-medio ligar
espera_erro "filtro-conta sem listas" 1 "atualize o computador"
rodar filtro-site bloquear exemplo.com.br
espera_erro "filtro-site sem listas" 1 "atualize o computador"
stub tabula-filtro-listas

echo "==> tempo"
rodar tempo definir criancas 60
espera "definir" 0 "tabula-tempo-aplicar [--definir] [criancas] [60]"
rodar tempo definir criancas 720
espera "definir 720 (a faixa é da ferramenta)" 0 "tabula-tempo-aplicar [--definir] [criancas] [720]"
for minutos in 6a '' -5 1000 ' 60' 6.5; do
    rodar tempo definir criancas "$minutos"
    espera_erro "limite inválido '$minutos'" 1 "limite inválido"
done
rodar tempo definir Criancas 60
espera_erro "conta com maiúscula" 1 "nome de conta inválido"
rodar tempo definir -x 60
espera_erro "conta começando com -" 1 "nome de conta inválido"
rodar tempo definir criancas
espera_erro "sem minutos" 1 "uso: tempo definir"
rodar tempo remover criancas
espera "remover" 0 "tabula-tempo-aplicar [--remover] [criancas]"
rodar tempo remover
espera_erro "remover sem conta" 1 "uso: tempo remover"
rodar tempo remover ../x
espera_erro "remover conta inválida" 1 "nome de conta inválido"
rodar tempo apagar criancas
espera_erro "ação de tempo desconhecida" 1 "uso: tempo"
rodar tempo
espera_erro "tempo sem ação" 1 "uso: tempo"
STUB_SAIDA=3 STUB_MENSAGEM="Recusado." rodar tempo definir criancas 60
espera "recusa do tempo" 3 "tabula-tempo-aplicar [--definir] [criancas] [60]" "Recusado."
rm /usr/sbin/tabula-tempo-aplicar
rodar tempo remover criancas
espera_erro "tempo não instalado" 1 "o tempo de tela não está instalado"
stub tabula-tempo-aplicar

echo "==> acessibilidade"
rodar acessibilidade criancas leitor ligar
espera "ligar o leitor" 0 "tabula-acessibilidade-aplicar [--conta] [criancas] [leitor] [ligar]"
rodar acessibilidade alunos-medio texto-grande desligar
espera "desligar o texto maior" 0 "tabula-acessibilidade-aplicar [--conta] [alunos-medio] [texto-grande] [desligar]"
for recurso in teclado contraste dislexia; do
    rodar acessibilidade criancas "$recurso" ligar
    espera "ligar $recurso" 0 "tabula-acessibilidade-aplicar [--conta] [criancas] [$recurso] [ligar]"
done
rodar acessibilidade criancas leitor
espera_erro "sem escolha" 1 "uso: acessibilidade"
rodar acessibilidade criancas leitor ligar extra
espera_erro "argumento a mais" 1 "uso: acessibilidade"
rodar acessibilidade
espera_erro "sem argumentos" 1 "uso: acessibilidade"
for recurso in lupa Leitor 'leitor teclado' '' texto_grande; do
    rodar acessibilidade criancas "$recurso" ligar
    espera_erro "recurso desconhecido '$recurso'" 1 "recurso desconhecido"
done
rodar acessibilidade criancas leitor ligado
espera_erro "escolha 'ligado'" 1 "uso: acessibilidade"
for conta in Criancas ../x -x '' 'a b'; do
    rodar acessibilidade "$conta" leitor ligar
    espera_erro "conta inválida '$conta'" 1 "nome de conta inválido"
done
STUB_SAIDA=3 STUB_MENSAGEM="A conta root é do sistema, não de uma pessoa." rodar acessibilidade root leitor ligar
espera "recusa do aplicar chega inteira" 3 "tabula-acessibilidade-aplicar [--conta] [root] [leitor] [ligar]" \
    "A conta root é do sistema, não de uma pessoa."
rodar acessibilidade-tela-de-entrada desligar
espera "tela de entrada" 0 "tabula-acessibilidade-aplicar [--tela-de-entrada] [desligar]"
for escolha in ligar Desligar ''; do
    rodar acessibilidade-tela-de-entrada "$escolha"
    espera_erro "tela de entrada '$escolha'" 1 "uso: acessibilidade-tela-de-entrada desligar"
done
rodar acessibilidade-tela-de-entrada
espera_erro "tela de entrada sem escolha" 1 "uso: acessibilidade-tela-de-entrada desligar"
rodar acessibilidade-tela-de-entrada desligar desligar
espera_erro "tela de entrada com argumento a mais" 1 "uso: acessibilidade-tela-de-entrada desligar"
STUB_SAIDA=3 STUB_MENSAGEM="A tela de entrada não está configurada neste computador." \
    rodar acessibilidade-tela-de-entrada desligar
espera "recusa da tela de entrada" 3 "tabula-acessibilidade-aplicar [--tela-de-entrada] [desligar]" \
    "A tela de entrada não está configurada neste computador."
rm /usr/sbin/tabula-acessibilidade-aplicar
rodar acessibilidade criancas leitor ligar
espera_erro "acessibilidade não instalada" 1 "a acessibilidade não está instalada; atualize o computador"
rodar acessibilidade-tela-de-entrada desligar
espera_erro "tela de entrada sem a acessibilidade" 1 "a acessibilidade não está instalada; atualize o computador"
stub tabula-acessibilidade-aplicar

echo "==> ações de antes"
rodar modo casa
espera "modo" 0 "tabula-configurar [--modo] [casa]"
rodar modo quarto
espera_erro "modo desconhecido" 1 "modo desconhecido"
rodar contas infantil
espera "contas" 0 "tabula-configurar [--contas] [infantil]"
rodar contas infantil,medio
espera_erro "perfil não instalado" 1 "o perfil medio não está instalado"
install -d /etc/tabula/filtro
: >/etc/tabula/filtro/desligado
rodar filtro ligar
espera "filtro ligar" 0 "tabula-filtro-aplicar"
[ ! -e /etc/tabula/filtro/desligado ] || falhou "filtro ligar: a marca de desligado ficou"
rodar filtro desligar
espera "filtro desligar" 0 "tabula-filtro-aplicar [--desligar]"
[ -s /etc/tabula/filtro/desligado ] || falhou "filtro desligar: sem a marca de desligado"
rodar laboratorio-modelo criancas
espera "laboratorio-modelo" 0 "tabula-laboratorio-restaurar [--salvar-modelo] [criancas]"
rodar laboratorio-modelo -x
espera_erro "laboratorio-modelo com -" 1 "nome de conta inválido"
rodar ação-qualquer
espera_erro "ação desconhecida" 1 "ação desconhecida"
rodar
espera_erro "sem ação" 1 "falta a ação"

echo "==> só como administrador"
: >/tmp/chamadas
chmod 666 /tmp/chamadas
set +e
erro=$(runuser -u nobody -- sh "$AJUDANTE" filtro ligar 2>&1 >/dev/null)
saida=$?
set -e
chamadas=$(cat /tmp/chamadas)
espera_erro "sem root" 1 "precisa rodar como administrador"

# Optional content and programs (tabula-conteudo): ids only, several only for
# "instalar", and a file only with one id and a full path.
rodar conteudo instalar wikipedia
espera "conteudo instalar" 0 "tabula-conteudo [instalar] [wikipedia]"
rodar conteudo instalar wikipedia wikcionario programas-criar
espera "conteudo instalar vários" 0 "tabula-conteudo [instalar] [wikipedia] [wikcionario] [programas-criar]"
rodar conteudo instalar wikipedia "../etc"
espera_erro "conteudo vários, um com barra" 1 "nome de conteúdo inválido: ../etc"
rodar conteudo instalar wikipedia ""
espera_erro "conteudo vários, um vazio" 1 "nome de conteúdo inválido"
rodar conteudo instalar wikipedia -x
espera_erro "conteudo vários, um com hífen na frente" 1 "nome de conteúdo inválido: -x"
rodar conteudo instalar wikipedia 'wiki*'
espera_erro "conteudo vários, um com asterisco" 1 "nome de conteúdo inválido: wiki*"
rodar conteudo instalar wikipedia wikcionario --de /media/pendrive/x.zim
espera_erro "conteudo --de com vários" 1 "vale para um conteúdo só"
rodar conteudo instalar wikipedia --de /media/pendrive/x.zim wikcionario
espera_erro "conteudo --de no meio" 1 "vale para um conteúdo só"
rodar conteudo remover wikipedia wikcionario
espera_erro "conteudo remover vários" 1 "uso: conteudo"
rodar conteudo remover programas-criar
espera "conteudo remover" 0 "tabula-conteudo [remover] [programas-criar]"
rodar conteudo instalar wikipedia --de "/media/pendrive/wikipedia pt.zim"
espera "conteudo instalar --de" 0 "tabula-conteudo [instalar] [wikipedia] [--de] [/media/pendrive/wikipedia pt.zim]"
rodar conteudo instalar "../wikipedia"
espera_erro "conteudo id com barra" 1 "nome de conteúdo inválido"
rodar conteudo instalar --de
espera_erro "conteudo opção no lugar do id" 1 "nome de conteúdo inválido"
rodar conteudo remover wikipedia --de /tmp/x.zim
espera_erro "conteudo remover com arquivo" 1 "uso: conteudo"
rodar conteudo instalar wikipedia --de x.zim
espera_erro "conteudo arquivo sem caminho completo" 1 "caminho completo"
rodar conteudo instalar wikipedia --de "$(printf '/tmp/a\nb.zim')"
espera "conteudo arquivo com duas linhas" 3 "" "O nome do arquivo tem mais de uma linha."
rodar conteudo apagar wikipedia
espera_erro "conteudo ação desconhecida" 1 "uso: conteudo"

if [ "$falhas" -ne 0 ]; then
    echo "ajudante.sh: houve falhas" >&2
    exit 1
fi
echo "ajudante.sh: tudo certo"
