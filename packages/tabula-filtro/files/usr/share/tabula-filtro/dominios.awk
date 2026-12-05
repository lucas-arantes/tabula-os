# Checks and normalizes website addresses for the filter lists.
# Usage: awk -v lista=bloqueados|liberados -v psl=PUBLIC_SUFFIX_LIST -f dominios.awk
# Each input line is one candidate host name, already ASCII (tabula-filtro-listas
# drops URL parts and converts accented names with idn2 first). Prints one line
# per candidate: "ok<TAB>address" or "erro<TAB>code<TAB>input line".
BEGIN {
    secao = "icann"
    while ((getline linha < psl) > 0) {
        if (linha ~ /===BEGIN PRIVATE DOMAINS===/) secao = "privado"
        if (linha ~ /^\/\// || linha !~ /[^ \t]/) continue
        sub(/[ \t].*/, "", linha)
        regras[linha] = secao
    }
    close(psl)
    # Names AdGuard DNS Family rewrites to their safe-search versions. Allowing
    # any of them, or a parent of one, sends it to an unfiltered resolver.
    # google.<public suffix> and yandex.<public suffix> are checked by rule in
    # busca_segura().
    PROTEGIDOS = "www.google.com www.google.com.br " \
        "www.youtube.com m.youtube.com youtubei.googleapis.com youtube.googleapis.com " \
        "www.youtube-nocookie.com www.bing.com duckduckgo.com www.duckduckgo.com " \
        "ya.ru www.ecosia.org pixabay.com www.pixabay.com"
}
{
    r = validar($0)
    print (r ~ /^erro/ ? r "\t" $0 : r)
}
function sufixo(d,    i, pai) {
    if (("!" d) in regras) return ""
    if (d in regras) return regras[d]
    i = index(d, ".")
    if (i) { pai = "*." substr(d, i + 1); if (pai in regras) return regras[pai] }
    return ""
}
# True when D is NOME.<public suffix> or a name ending in .NOME.<public suffix>.
function marca(d, nome,    s, i) {
    s = "." d
    while ((i = index(s, "." nome ".")) > 0) {
        s = substr(s, i + length(nome) + 1)
        if (sufixo(substr(s, 2)) != "") return 1
    }
    return 0
}
function busca_segura(d,    i, n, p) {
    if (d ~ /^google\./ && sufixo(substr(d, 8)) != "") return 1
    if (marca(d, "yandex")) return 1
    n = split(PROTEGIDOS, p, " ")
    for (i = 1; i <= n; i++)
        if (p[i] == d || substr(p[i], length(p[i]) - length(d)) == "." d) return 1
    return 0
}
function validar(d,    n, i, rot, p) {
    sub(/^[ \t]+/, "", d); sub(/[ \t]+$/, "", d)
    if (d == "") return "erro\tvazio"
    if (d ~ /[\/:]/) return "erro\turl"
    if (index(d, "*")) return "erro\tcuringa"
    d = tolower(d); sub(/\.$/, "", d)
    if (d !~ /^[a-z0-9.-]+$/) return "erro\tcaractere"
    if (length(d) > 253) return "erro\tcomprido"
    n = split(d, rot, ".")
    for (i = 1; i <= n; i++)
        if (rot[i] == "" || length(rot[i]) > 63 || rot[i] ~ /^-/ || rot[i] ~ /-$/) return "erro\trotulo"
    if (n < 2) return "erro\tsem-final"
    if (rot[n] ~ /^[0-9]+$/) return "erro\tip"
    if (rot[n] ~ /^(test|invalid|localhost|local|example|arpa|onion)$/) return "erro\treservado"
    if (n > 2 && rot[1] == "www" && sufixo(substr(d, 5)) == "") d = substr(d, 5)
    p = sufixo(d)
    if (p == "icann" || (p == "privado" && lista == "liberados")) return "erro\tsufixo"
    if (lista == "liberados" && busca_segura(d)) return "erro\tbusca-segura"
    return "ok\t" d
}
