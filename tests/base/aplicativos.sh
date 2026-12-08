#!/bin/bash
# Tests Tabula's copies of menu entries (/usr/share/tabula/aplicativos) and
# Thunar's custom actions against the Debian packages they come from, in a
# debian:trixie container (CI, or tests/base/aplicativos.sh --container):
#
# 1. each copy keeps every line of the Debian entry and only adds or changes
#    pt-BR text, adds X-Tabula-Compartilhada to NotShowIn (in place of any
#    OnlyShowIn; the Veyon entries add X-Tabula-Casa after it), a TryExec
#    named in Exec, or NoDisplay=true in the entries listed as duplicates,
#    and passes desktop-file-validate;
# 2. with the variables 40tabula-xdg (and the Fundamental session) set, the
#    Whisker menu's two menus, loaded with garcon as Whisker does, hide the
#    remote-control and admin tools from the shared accounts (Fundamental and
#    Médio) and still list them for the adult; so does the settings manager
#    (Configurações), which ignores XDG_CURRENT_DESKTOP and relies on the
#    shared accounts' own copy of its menu;
# 2b. in home mode, both menus also hide Veyon from the adult (the settings
#    manager through the home-mode copy of its menu, without which Veyon
#    shows: the negative control), and the shared accounts' menus do not
#    change;
# 3. the copied entries show their pt-BR text;
# 4. Thunar's action keeps thunar-data's command, in pt-BR, with a fixed
#    unique-id, and the Fundamental session has no action.
set -uo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
if [ "${1:-}" = --container ]; then
    engine=$(command -v podman || command -v docker)
    exec "$engine" run --rm -v "$ROOT:/src:z" -w /src docker.io/library/debian:trixie tests/base/aplicativos.sh
fi
[ -f /.dockerenv ] || [ -f /run/.containerenv ] || [ "${TABULA_IN_CONTAINER:-}" = 1 ] ||
    { echo "rode num contêiner: tests/base/aplicativos.sh --container" >&2; exit 1; }
[ "$(id -u)" -eq 0 ] || { echo "precisa de root" >&2; exit 1; }

export LC_ALL=C.UTF-8
falhou=0
step() { echo "==> $*"; }
falha() {
    echo "FALHOU: $*"
    falhou=1
}

BASE=$ROOT/packages/tabula-base/files
COPIAS=$BASE/usr/share/tabula/aplicativos/applications
# The packages whose entries Tabula copies, and the ones that ship the
# settings menu and Thunar's actions.
PACOTES="tuxtype thonny veyon-master veyon-configurator x11vnc xfce4-terminal lightdm-settings
nm-connection-editor systemsettings system-config-printer blueman tuxpaint-config
xfce4-session xfce4-settings thunar-data"

step "setup"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq --no-install-recommends passwd locales desktop-file-utils \
    python3 python3-gi gir1.2-garcon-1.0 >/dev/null || { echo "apt-get falhou" >&2; exit 1; }
localedef -i pt_BR -f UTF-8 pt_BR.UTF-8 || { echo "localedef falhou" >&2; exit 1; }

debian=$(mktemp -d)
# shellcheck disable=SC2086 # one word per package
(cd "$debian" && apt-get download -qq $PACOTES) || { echo "apt-get download falhou" >&2; exit 1; }
mkdir "$debian/raiz"
for deb in "$debian"/*.deb; do dpkg-deb -x "$deb" "$debian/raiz"; done

# The system as the ISO lays it out: Debian's entries and menus, then
# Tabula's files from this checkout.
cp -a "$debian/raiz/usr/share/applications/." /usr/share/applications/
cp -a "$debian/raiz/etc/xdg/menus/." /etc/xdg/menus/
cp -a "$debian/raiz/usr/share/desktop-directories/." /usr/share/desktop-directories/ 2>/dev/null || true
mkdir -p /etc/X11/Xsession.d /usr/share/tabula/perfis /usr/libexec/tabula-fundamental
cp "$BASE/etc/X11/Xsession.d/40tabula-xdg" /etc/X11/Xsession.d/
cp -a "$BASE/etc/xdg/." /etc/xdg/
cp -a "$BASE/usr/share/tabula/aplicativos" /usr/share/tabula/
cp "$ROOT/packages/tabula-central/data/tabula-central.desktop" /usr/share/applications/
cp -a "$ROOT/packages/tabula-fundamental/files/etc/xdg/." /etc/xdg/
cp "$ROOT/packages/tabula-fundamental/files/usr/libexec/tabula-fundamental/sessao" /usr/libexec/tabula-fundamental/
cp "$ROOT"/packages/*/files/usr/share/tabula/perfis/*.conf /usr/share/tabula/perfis/
for conta in alunos-fundamental alunos-medio professor; do useradd -m "$conta"; done

# garcon hides an entry whose program is missing, so every program named in
# an entry gets a stub.
python3 - <<'PY'
import configparser, glob, os, shlex, stat
for arquivo in glob.glob("/usr/share/applications/*.desktop") + glob.glob(
    "/usr/share/tabula/aplicativos/applications/*.desktop"
):
    c = configparser.RawConfigParser(interpolation=None, strict=False)
    c.optionxform = str
    c.read(arquivo, encoding="utf-8")
    entrada = c["Desktop Entry"] if c.has_section("Desktop Entry") else {}
    for chave in ("Exec", "TryExec"):
        valor = entrada.get(chave, "")
        if not valor:
            continue
        programa = shlex.split(valor)[0]
        caminho = programa if programa.startswith("/") else "/usr/local/bin/" + programa
        if not os.path.exists(caminho) and not any(
            os.path.exists(os.path.join(d, programa)) for d in os.environ["PATH"].split(":")
        ):
            os.makedirs(os.path.dirname(caminho), exist_ok=True)
            with open(caminho, "w") as f:
                f.write("#!/bin/sh\nexit 0\n")
            os.chmod(caminho, os.stat(caminho).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
PY

step "1. as cópias seguem as entradas do Debian"
desktop-file-validate --no-hints "$COPIAS"/*.desktop || falha "desktop-file-validate"
python3 - "$COPIAS" "$debian/raiz/usr/share/applications" <<'PY' || falha "cópias diferentes do Debian"
import os, re, sys

copias, debian = sys.argv[1:]
TRADUCAO = re.compile(r"^(Name|GenericName|Comment|Keywords)\[pt_BR\]=")
OCULTA = "X-Tabula-Compartilhada;"
# Veyon stays off in home mode: only its entries are hidden there too.
CASA = "X-Tabula-Casa;"
SO_ESCOLA = {"veyon-master.desktop", "veyon-configurator.desktop"}
# Entries hidden from everyone because another entry opens the same program.
DUPLICADAS = {"xfce4-terminal-emulator.desktop"}
erro = False
for nome in sorted(os.listdir(copias)):
    original = os.path.join(debian, nome)
    if not os.path.exists(original):
        print(f"{nome}: nenhum pacote baixado tem esta entrada")
        erro = True
        continue
    deb = open(original, encoding="utf-8").read().splitlines()
    nossa = open(os.path.join(copias, nome), encoding="utf-8").read().splitlines()
    # Tabula's header comment, before the first group.
    while nossa and nossa[0].startswith("#"):
        nossa.pop(0)
    execs = [w for l in nossa if l.startswith("Exec=") for w in l[5:].split()]
    restante = []
    oculta = False
    casa = [l for l in nossa if l.startswith("NotShowIn=")]
    if (nome in SO_ESCOLA) != any(l.endswith(OCULTA + CASA) for l in casa):
        print(f"{nome}: X-Tabula-Casa só nas entradas do Veyon, depois de X-Tabula-Compartilhada")
        erro = True
    nossa = [l[: -len(CASA)] if l.startswith("NotShowIn=") and l.endswith(OCULTA + CASA) else l for l in nossa]
    for linha in nossa:
        if linha in deb:
            restante.append(linha)
        elif TRADUCAO.match(linha):
            continue
        elif linha.startswith("NotShowIn=") and linha.endswith(OCULTA):
            # Debian's own NotShowIn values, if any, stay in front.
            oculta = True
            if linha != "NotShowIn=" + OCULTA:
                restante.append(linha[: -len(OCULTA)])
        elif linha.startswith("TryExec=") and linha[8:] in execs:
            continue
        elif linha == "NoDisplay=true" and nome in DUPLICADAS:
            continue
        else:
            restante.append(linha)
    if oculta:
        deb = [l for l in deb if not l.startswith("OnlyShowIn=")]
    # pt-BR text may be replaced, not only added.
    deb = [l for l in deb if not TRADUCAO.match(l)]
    restante = [l for l in restante if not TRADUCAO.match(l)]
    if nome in DUPLICADAS and "NoDisplay=true" not in nossa:
        print(f"{nome}: entrada duplicada sem NoDisplay=true")
        erro = True
    if restante != deb:
        print(f"{nome}: difere do Debian além das linhas do Tabula:")
        for l in sorted(set(restante) ^ set(deb)):
            print("   ", ("+ " if l in restante else "- ") + l)
        erro = True
    else:
        print(f"{nome}: ok")
sys.exit(1 if erro else 0)
PY

step "2 e 3. menus de cada conta"
cat > /tmp/menu.py <<'PY'
# Prints the entries a menu would list, loaded with garcon. "whisker": the
# Whisker menu's applications menu and settings menu, with the environment
# Whisker sets (from XDG_CURRENT_DESKTOP). "ajustes": the settings manager
# (Configurações), which sets the environment to plain "XFCE" and reads the
# first menus/xfce-settings-manager.menu in the user's config folders.
import locale, os, sys
import gi

gi.require_version("Garcon", "1.0")
from gi.repository import Garcon

locale.setlocale(locale.LC_ALL, "")
modo = sys.argv[1]
if modo == "whisker":
    Garcon.set_environment_xdg(Garcon.ENVIRONMENT_XFCE)
else:
    Garcon.set_environment("XFCE")
dirs = [os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")]
dirs += os.environ["XDG_CONFIG_DIRS"].split(":")
ajustes = next(p for d in dirs if os.path.exists(p := os.path.join(d, "menus/xfce-settings-manager.menu")))
print(f"# {modo}: {ajustes}")


def percorrer(menu):
    for e in menu.get_elements():
        if isinstance(e, Garcon.Menu):
            yield from percorrer(e)
        elif isinstance(e, Garcon.MenuItem) and e.get_visible():
            yield e


menus = [Garcon.Menu.new_for_path(ajustes)]
if modo == "whisker":
    menus.insert(0, Garcon.Menu.new_applications())
for menu in menus:
    menu.load(None)
    for item in percorrer(menu):
        print(f"{item.get_desktop_id()}\t{item.get_name()}\t{item.get_comment() or ''}\t{item.get_file().get_path()}")
PY
menu() { # conta extra modo
    # shellcheck disable=SC2016 # expanded by the session shell, not here
    runuser -u "$1" -- env -i HOME="/home/$1" PATH=/usr/local/bin:/usr/bin:/bin LANG=pt_BR.UTF-8 \
        XDG_MENU_PREFIX=xfce- sh -c '. /etc/X11/Xsession.d/40tabula-xdg; '"$2"'
            echo "# XDG_CURRENT_DESKTOP=${XDG_CURRENT_DESKTOP:-} XDG_DATA_DIRS=$XDG_DATA_DIRS XDG_CONFIG_DIRS=$XDG_CONFIG_DIRS"
            exec python3 /tmp/menu.py "$0"' "$3"
}
# The Fundamental session puts its folder first, with the line from its script.
fundamental=$(grep -E '^(XDG_CONFIG_DIRS=|export XDG_CONFIG_DIRS)' /usr/libexec/tabula-fundamental/sessao)
gerar() { # pasta: every account's menus, with /etc/tabula/modo as it is now
    mkdir -p "$1"
    for modo in whisker ajustes; do
        menu alunos-fundamental "$fundamental" $modo > "$1/$modo-fundamental"
        menu alunos-medio : $modo > "$1/$modo-medio"
        menu professor : $modo > "$1/$modo-professor"
    done
}
# School mode first.
mkdir -p /etc/tabula
echo escola > /etc/tabula/modo
gerar /tmp
for modo in whisker ajustes; do
    for conta in fundamental medio professor; do
        echo "--- $modo $conta"
        sort -u /tmp/$modo-$conta | cut -f1-3
    done
done

# Remote control, and settings that change the computer for everyone (or the
# account's session and Tux Paint's options) rather than the student's own
# desktop. Color profiles count: colord applies them to the whole computer.
OCULTAS="veyon-master.desktop veyon-configurator.desktop x11vnc.desktop lightdm-settings.desktop
xfce4-settings-editor.desktop nm-connection-editor.desktop kdesystemsettings.desktop
system-config-printer.desktop blueman-adapters.desktop tuxpaint-config.desktop
xfce-session-settings.desktop xfce4-color-settings.desktop"
for conta in fundamental medio; do
    for id in $OCULTAS tabula-central.desktop; do
        if cut -f1 /tmp/whisker-$conta | grep -qx "$id"; then falha "$id aparece no menu de alunos-$conta"; fi
    done
done
for id in $OCULTAS tabula-central.desktop; do
    cut -f1 /tmp/whisker-professor | grep -qx "$id" || falha "$id não aparece no menu do professor"
done
grep -q 'XDG_CURRENT_DESKTOP=XFCE:X-Tabula-Compartilhada ' /tmp/whisker-medio || falha "XDG_CURRENT_DESKTOP de alunos-medio"
# One terminal in the menu: Xfce's, as "Terminal". The Fundamental menu lists
# only its own apps, so it has none.
for conta in medio professor; do
    grep -qP '^xfce4-terminal\.desktop\tTerminal\t' /tmp/whisker-$conta || falha "o menu de $conta não tem o Terminal"
    for id in xfce4-terminal-emulator.desktop zutty.desktop; do
        if cut -f1 /tmp/whisker-$conta | grep -qx "$id"; then falha "$id aparece no menu de $conta"; fi
    done
done
for id in xfce4-terminal.desktop xfce4-terminal-emulator.desktop zutty.desktop; do
    if cut -f1 /tmp/whisker-fundamental | grep -qx "$id"; then falha "$id aparece no menu de alunos-fundamental"; fi
done

# Optional content and programs (tabula-conteudo, tabula-extras-*): each
# offline reading shows only once installed (its TryExec is the opener
# tabula-conteudo writes), the Fundamental menu, which lists only what it
# names, has the readings whose perfis include fundamental (not Wikilivros),
# and takes the science apps from the folder tabula-extras-ciencias fills.
LEITURAS="wikipedia wikipedia-completa vikidia wikcionario wikilivros"
LEITURAS_FUNDAMENTAL="wikipedia wikipedia-completa vikidia wikcionario"
for id in $LEITURAS; do
    cp "$ROOT/packages/tabula-conteudo/files/usr/share/applications/tabula-conteudo-$id.desktop" /usr/share/applications/
done
for conta in alunos-fundamental alunos-medio professor; do
    extra=:
    [ "$conta" = alunos-fundamental ] && extra=$fundamental
    antes=$(menu "$conta" "$extra" whisker 2>/dev/null | cut -f1)
    for id in $LEITURAS; do
        if grep -qx "tabula-conteudo-$id.desktop" <<<"$antes"; then
            falha "tabula-conteudo-$id.desktop aparece no menu de $conta antes de ser instalado"
        fi
    done
done
install -d /var/lib/tabula/conteudo/abrir
for id in $LEITURAS; do
    printf '#!/bin/sh\nexit 0\n' > "/var/lib/tabula/conteudo/abrir/$id"
    chmod 755 "/var/lib/tabula/conteudo/abrir/$id"
done
install -d /usr/share/tabula/menus/fundamental.d
cp "$ROOT/packages/tabula-extras/files/usr/share/tabula/menus/fundamental.d/ciencias.menu" /usr/share/tabula/menus/fundamental.d/
for app in org.kde.kbruch org.kde.kalzium org.kde.step; do
    printf '[Desktop Entry]\nType=Application\nName=%s\nExec=/bin/true\nCategories=Education;Science;\n' "$app" \
        > "/usr/share/applications/$app.desktop"
done
menu alunos-fundamental "$fundamental" whisker > /tmp/whisker-fundamental-extras
for id in org.kde.kbruch.desktop org.kde.kalzium.desktop org.kde.step.desktop; do
    cut -f1 /tmp/whisker-fundamental-extras | grep -qx "$id" || falha "$id não aparece no menu de alunos-fundamental"
done
for id in $LEITURAS_FUNDAMENTAL; do
    cut -f1 /tmp/whisker-fundamental-extras | grep -qx "tabula-conteudo-$id.desktop" ||
        falha "tabula-conteudo-$id.desktop não aparece no menu de alunos-fundamental"
done
if cut -f1 /tmp/whisker-fundamental-extras | grep -qx tabula-conteudo-wikilivros.desktop; then
    falha "o Wikilivros aparece no menu de alunos-fundamental"
fi
for conta in alunos-medio professor; do
    depois=$(menu "$conta" : whisker 2>/dev/null | cut -f1)
    for id in $LEITURAS; do
        grep -qx "tabula-conteudo-$id.desktop" <<<"$depois" ||
            falha "tabula-conteudo-$id.desktop instalado não aparece no menu de $conta"
    done
done
rm -rf /var/lib/tabula/conteudo /usr/share/tabula/menus \
    /usr/share/applications/org.kde.kbruch.desktop /usr/share/applications/org.kde.kalzium.desktop \
    /usr/share/applications/org.kde.step.desktop
for id in $LEITURAS; do
    rm -f "/usr/share/applications/tabula-conteudo-$id.desktop"
done

# The settings manager: the shared accounts' copy of its menu leaves out the
# same tools and the Central, and keeps the student's own desktop settings.
# The adult still sees everything in Debian's menu.
AJUSTES_OCULTOS="$OCULTAS tabula-central.desktop"
AJUSTES_VISIVEIS="xfce-ui-settings.desktop xfce-mouse-settings.desktop xfce-keyboard-settings.desktop
xfce-display-settings.desktop xfce4-accessibility-settings.desktop xfce4-mime-settings.desktop"
for conta in fundamental medio; do
    grep -qx '# ajustes: /etc/xdg/xdg-tabula-compartilhada/menus/xfce-settings-manager.menu' /tmp/ajustes-$conta ||
        falha "as Configurações de alunos-$conta não usam o menu das contas compartilhadas"
    for id in $AJUSTES_OCULTOS; do
        if cut -f1 /tmp/ajustes-$conta | grep -qx "$id"; then falha "$id aparece nas Configurações de alunos-$conta"; fi
    done
    for id in $AJUSTES_VISIVEIS; do
        cut -f1 /tmp/ajustes-$conta | grep -qx "$id" || falha "$id não aparece nas Configurações de alunos-$conta"
    done
done
grep -qx '# ajustes: /etc/xdg/menus/xfce-settings-manager.menu' /tmp/ajustes-professor ||
    falha "as Configurações do professor não usam o menu do Debian"
AJUSTES_ADULTO="$AJUSTES_VISIVEIS tabula-central.desktop xfce4-color-settings.desktop lightdm-settings.desktop
xfce-session-settings.desktop xfce4-settings-editor.desktop blueman-adapters.desktop"
for id in $AJUSTES_ADULTO veyon-configurator.desktop; do
    cut -f1 /tmp/ajustes-professor | grep -qx "$id" || falha "$id não aparece nas Configurações do professor"
done

step "2b. modo casa: o Veyon some dos menus de todas as contas"
# Veyon stays off in home mode, so the adult no longer sees its entries, in
# the Whisker menu or the settings manager. Everything else is as in school
# mode, and the shared accounts' menus do not change at all.
VEYON="veyon-master.desktop veyon-configurator.desktop"
echo casa > /etc/tabula/modo
gerar /tmp/casa
for modo in whisker ajustes; do
    echo "--- $modo professor (modo casa)"
    sort -u /tmp/casa/$modo-professor | cut -f1-3
    for conta in fundamental medio; do
        diff <(grep -v '^#' /tmp/$modo-$conta | sort) <(grep -v '^#' /tmp/casa/$modo-$conta | sort) ||
            falha "o modo casa mudou o menu $modo de alunos-$conta"
    done
done
for conta in fundamental medio; do
    grep -qx '# ajustes: /etc/xdg/xdg-tabula-compartilhada/menus/xfce-settings-manager.menu' /tmp/casa/ajustes-$conta ||
        falha "no modo casa, as Configurações de alunos-$conta não usam o menu das contas compartilhadas"
done
grep -q 'XDG_CURRENT_DESKTOP=XFCE:X-Tabula-Casa:X-Tabula-Compartilhada ' /tmp/casa/whisker-medio ||
    falha "XDG_CURRENT_DESKTOP de alunos-medio no modo casa"
grep -q 'XDG_CURRENT_DESKTOP=XFCE:X-Tabula-Casa ' /tmp/casa/whisker-professor ||
    falha "XDG_CURRENT_DESKTOP do professor no modo casa"
grep -qx '# ajustes: /etc/xdg/xdg-tabula-casa/menus/xfce-settings-manager.menu' /tmp/casa/ajustes-professor ||
    falha "no modo casa, as Configurações do professor não usam o menu do modo casa"
for id in $VEYON; do
    for modo in whisker ajustes; do
        if cut -f1 /tmp/casa/$modo-professor | grep -qx "$id"; then falha "$id aparece no menu $modo do professor no modo casa"; fi
    done
done
for id in $OCULTAS tabula-central.desktop; do
    case " $VEYON " in *" $id "*) continue ;; esac
    cut -f1 /tmp/casa/whisker-professor | grep -qx "$id" || falha "$id não aparece no menu do professor no modo casa"
done
for id in $AJUSTES_ADULTO; do
    cut -f1 /tmp/casa/ajustes-professor | grep -qx "$id" || falha "$id não aparece nas Configurações do professor no modo casa"
done
# Negative control: the settings manager ignores NotShowIn, so without the
# home-mode copy of its menu the Veyon Configurator would still be there.
mv /etc/xdg/xdg-tabula-casa/menus/xfce-settings-manager.menu /tmp/menu-casa
menu professor : ajustes > /tmp/casa/ajustes-professor-sem-copia
cut -f1 /tmp/casa/ajustes-professor-sem-copia | grep -qx veyon-configurator.desktop ||
    falha "controle: sem a cópia do menu do modo casa, o Veyon sumiu das Configurações mesmo assim"
mv /tmp/menu-casa /etc/xdg/xdg-tabula-casa/menus/xfce-settings-manager.menu
# Only a first line of exactly "casa" is home mode, as for tabula-configurar.
printf 'escola\ncasa\n' > /etc/tabula/modo
for modo in whisker ajustes; do
    menu professor : $modo > /tmp/casa/$modo-professor-segunda-linha
    cut -f1 /tmp/casa/$modo-professor-segunda-linha | grep -qx veyon-configurator.desktop ||
        falha "um \"casa\" na segunda linha de /etc/tabula/modo escondeu o Veyon ($modo)"
done
rm -f /etc/tabula/modo

# Every copy listed in a menu comes from Tabula's folder, with its pt-BR text.
python3 - "$COPIAS" /tmp/whisker-fundamental /tmp/whisker-medio /tmp/whisker-professor <<'PY' || falha "textos em pt-BR"
import configparser, os, sys

copias, *menus = sys.argv[1:]
erro = False
vistos = set()
for arquivo in menus:
    for linha in open(arquivo, encoding="utf-8"):
        if linha.startswith("#"):
            continue
        id_, nome, comentario, caminho = linha.rstrip("\n").split("\t")
        if not os.path.exists(os.path.join(copias, id_)):
            continue
        vistos.add(id_)
        c = configparser.RawConfigParser(interpolation=None, strict=False)
        c.optionxform = str
        c.read(os.path.join(copias, id_), encoding="utf-8")
        e = c["Desktop Entry"]
        esperado = (e.get("Name[pt_BR]", e["Name"]), e.get("Comment[pt_BR]", e.get("Comment", "")))
        if not caminho.startswith("/usr/share/tabula/aplicativos/") or (nome, comentario) != esperado:
            print(f"{os.path.basename(arquivo)}: {id_} mostra {nome!r} {comentario!r} de {caminho}")
            erro = True
# A duplicate entry is hidden everywhere (NoDisplay=true).
faltam = set(os.listdir(copias)) - vistos - {"xfce4-terminal-emulator.desktop"}
if faltam:
    print("cópias em nenhum menu:", " ".join(sorted(faltam)))
    erro = True
sys.exit(1 if erro else 0)
PY
cut -f1-3 /tmp/whisker-fundamental | grep -qx $'tuxtype.desktop\tTux Typing\tAprenda a digitar brincando com o Tux' ||
    falha "Tux Typing no menu de alunos-fundamental"

step "4. ações do Thunar"
python3 - "$BASE/etc/xdg/xdg-tabula/Thunar/uca.xml" "$debian/raiz/etc/xdg/Thunar/uca.xml" \
    "$ROOT/packages/tabula-fundamental/files/etc/xdg/xdg-tabula-fundamental/Thunar/uca.xml" <<'PY' || falha "uca.xml"
import sys
import xml.etree.ElementTree as ET

nosso, debian, fundamental = (ET.parse(p).getroot() for p in sys.argv[1:])
TEXTO = {"name", "description", "unique-id"}


def resto(acao):
    return [(e.tag, (e.text or "").strip()) for e in acao if e.tag not in TEXTO]


erro = False
(acao,) = nosso.findall("action")
(acao_debian,) = debian.findall("action")
if resto(acao) != resto(acao_debian):
    print("a ação difere da do thunar-data:", resto(acao), resto(acao_debian))
    erro = True
if [e.text for e in acao.findall("name")] != ["Abrir terminal aqui"] or not acao.findtext("unique-id"):
    print("nome ou unique-id da ação")
    erro = True
if len(fundamental):
    print("o Fundamental tem ações")
    erro = True
sys.exit(1 if erro else 0)
PY

rm -rf "$debian"
[ $falhou = 0 ] && echo "TUDO OK"
exit $falhou
