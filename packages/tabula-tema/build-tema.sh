#!/bin/bash
# Builds everything tabula-tema installs into build/root/, from the approved
# design (design/ in the repo, or $TABULA_DESIGN) and the pinned Orchis source.
#
#   GTK 3/4 + xfwm4 theme   usr/share/themes/Tabula, Tabula-Dark (+ -hdpi, -xhdpi)
#   high-contrast xfwm4     usr/share/themes/Tabula-AltoContraste (window borders only)
#   icon theme              usr/share/icons/Tabula (Papirus with slate blue folders)
#   named colors            usr/share/tabula/tema/cores.css (GTK @define-color)
#   logo                    usr/share/tabula/logo, icons/hicolor/*/apps/tabula
#   wallpapers              usr/share/backgrounds/tabula/*.jpg (+ xfdesktop default)
#   boot menu               usr/share/grub/themes/tabula, etc/default/grub.d/50-tabula.cfg
#   login screen            etc/lightdm/slick-greeter.conf, usr/share/slick-greeter/badges
#   boot splash             usr/share/plymouth/themes/tabula
#
# Set TABULA_ORCHIS_CACHE to a folder holding the Orchis tarball to build
# without internet.
set -euo pipefail

PKG=$(cd "$(dirname "$0")" && pwd)
# The package build copies design/ into the package; in the repo it is two
# folders up.
if [ -n "${TABULA_DESIGN:-}" ]; then
    DESIGN=$TABULA_DESIGN
elif [ -d "$PKG/design" ]; then
    DESIGN=$PKG/design
else
    DESIGN=$PKG/../../design
fi
BUILD=$PKG/build
WORK=$BUILD/work
ROOT=$BUILD/root

if [ ! -f "$DESIGN/tokens.yaml" ]; then
    echo "error: design files not found in $DESIGN (set TABULA_DESIGN)" >&2
    exit 1
fi

rm -rf "$BUILD"
mkdir -p "$WORK" "$ROOT"

python3 "$DESIGN/gen_tokens.py" --check

# Orchis source, checked against the pinned sha256.
read -r url sha256 < <(grep -v '^#' "$PKG/orchis.lock")
tarball="$WORK/$(basename "$url")"
if [ -n "${TABULA_ORCHIS_CACHE:-}" ] && [ -f "$TABULA_ORCHIS_CACHE/$(basename "$url")" ]; then
    cp "$TABULA_ORCHIS_CACHE/$(basename "$url")" "$tarball"
else
    curl -fsSL --retry 3 -o "$tarball" "$url"
fi
echo "$sha256  $tarball" | sha256sum -c --quiet -
mkdir -p "$WORK/orchis"
tar -xf "$tarball" -C "$WORK/orchis" --strip-components=1

# GTK and xfwm4 theme: Orchis with Tabula's colors and style rules.
sass="$WORK/orchis/src/_sass"
python3 "$DESIGN/gen_tokens.py" --format scss --output "$sass/_tabula-tokens.scss"
cp "$PKG"/sass/_tabula-*.scss "$sass/"
printf "\n@import 'tabula-colors';\n" >> "$sass/_colors.scss"
for entry in "$WORK"/orchis/src/gtk/{3.0,4.0}/gtk-{Light,Dark}.scss; do
    printf "\n@import '../../_sass/tabula-style';\n" >> "$entry"
done

themes="$WORK/themes"
mkdir -p "$themes"
(cd "$WORK/orchis" && HOME="$WORK/home" bash install.sh -d "$themes" -n Tabula \
    -t default -c light -c dark -s standard --round 6px --shell 46 >/dev/null)

mkdir -p "$ROOT/usr/share/themes"
for variant in "" -hdpi -xhdpi; do
    mv "$themes/Tabula-Light$variant" "$ROOT/usr/share/themes/Tabula$variant"
    mv "$themes/Tabula-Dark$variant" "$ROOT/usr/share/themes/Tabula-Dark$variant"
done
for dir in "$ROOT"/usr/share/themes/*; do
    # Only GTK and xfwm4 matter on Tabula; drop the GNOME Shell, Cinnamon,
    # Metacity and Plank parts.
    rm -rf "$dir"/{gnome-shell,cinnamon,metacity-1,plank,COPYING}
    if [ -f "$dir/index.theme" ]; then
        name=$(basename "$dir")
        sed -i -e "s/^Name=.*/Name=$name/" -e "s/^GtkTheme=.*/GtkTheme=$name/" \
            -e "s/^MetacityTheme=.*/MetacityTheme=$name/" \
            -e "s/^Comment=.*/Comment=Tabula theme, based on Orchis/" \
            -e "s/^IconTheme=.*/IconTheme=Tabula/" -e "s/^CursorTheme=.*/CursorTheme=Adwaita/" \
            -e "s/^ButtonLayout=.*/ButtonLayout=menu:minimize,maximize,close/" "$dir/index.theme"
    fi
done

python3 "$DESIGN/gen_tokens.py" --format json --output "$WORK/tokens.json"
# Window borders for the high-contrast option (tabula-acessibilidade): Tabula's
# xfwm4 theme with black glyphs, a white title bar and a black outline. GTK apps
# use GTK's built-in HighContrast theme, so only xfwm4 is built here.
python3 "$PKG/contraste-xfwm4.py" "$WORK/tokens.json" \
    "$ROOT/usr/share/themes/Tabula/xfwm4" "$ROOT/usr/share/themes/Tabula-AltoContraste/xfwm4"
# Orchis draws slider knobs and a few other controls from blue PNG files;
# give them the accent color too.
python3 "$PKG/recolorir-assets.py" "$WORK/tokens.json" "$ROOT"/usr/share/themes/*

# Icon theme: Papirus, with the folders in Tabula's colors.
python3 "$PKG/gerar-icones.py" /usr/share/icons/Papirus "$ROOT/usr/share/icons/Tabula" "$WORK/tokens.json"

shell_tokens="$WORK/tokens.sh"
python3 "$DESIGN/gen_tokens.py" --format shell --output "$shell_tokens"
# shellcheck disable=SC1090
. "$shell_tokens"
rgb() { # "#RRGGBB" -> "0.184, 0.243, 0.306", the color format Plymouth scripts use
    python3 -c 'import sys; h = sys.argv[1].lstrip("#"); print(", ".join(f"{int(h[i:i + 2], 16) / 255:.3f}" for i in (0, 2, 4)))' "$1"
}

# Named colors for the kid launcher and other Tabula programs.
python3 "$DESIGN/gen_tokens.py" --format gtk --output "$ROOT/usr/share/tabula/tema/cores.css"

# Logo: the SVG and PNG files, and an app icon named "tabula".
mkdir -p "$ROOT/usr/share/tabula/logo"
cp "$DESIGN"/logo/*.svg "$DESIGN"/logo/png/*.png "$ROOT/usr/share/tabula/logo/"
for size in 16 24; do
    install -D -m 644 "$DESIGN/logo/tabula-mark-small.svg" "$ROOT/usr/share/icons/hicolor/${size}x${size}/apps/tabula.svg"
done
install -D -m 644 "$DESIGN/logo/tabula-mark.svg" "$ROOT/usr/share/icons/hicolor/scalable/apps/tabula.svg"
# Tabula's own app icons (for example the kid launcher's PROGRAMAR tile).
for icone in "$DESIGN"/icones/*.svg; do
    install -D -m 644 "$icone" "$ROOT/usr/share/icons/hicolor/scalable/apps/$(basename "$icone")"
done

# Wallpapers, rendered once here: drawing the chalk texture at every login
# takes seconds on old computers.
mkdir -p "$ROOT/usr/share/backgrounds/tabula" "$ROOT/usr/share/backgrounds/xfce"
for svg in "$DESIGN"/wallpapers/*.svg; do
    name=$(basename "$svg" .svg)
    rsvg-convert -w 1920 -h 1080 "$svg" -o "$WORK/$name.png"
    python3 -c 'import sys; from PIL import Image; Image.open(sys.argv[1]).convert("RGB").save(sys.argv[2], quality=90, optimize=True)' \
        "$WORK/$name.png" "$ROOT/usr/share/backgrounds/tabula/$name.jpg"
done
python3 - "$PKG/greeter/xfce-x.svg" "$ROOT/usr/share/backgrounds/tabula/tabula.jpg" \
    "$ROOT/usr/share/backgrounds/xfce/xfce-x.svg" <<'PY'
import base64, sys
template, image, output = sys.argv[1:]
data = base64.b64encode(open(image, "rb").read()).decode("ascii")
open(output, "w", encoding="utf-8").write(open(template, encoding="utf-8").read().replace("@IMAGEM@", data))
PY

# Boot menu (GRUB) of installed systems.
install -D -m 644 "$PKG/grub/theme.txt" "$ROOT/usr/share/grub/themes/tabula/theme.txt"
install -m 644 "$DESIGN/logo/png/tabula-lockup-on-dark-96.png" "$ROOT/usr/share/grub/themes/tabula/logo.png"
install -m 644 "$PKG/grub/select_c.png" "$ROOT/usr/share/grub/themes/tabula/select_c.png"
# GRUB_BACKGROUND in 50-tabula.cfg: plain Lousa (GRUB stretches it).
python3 -c 'import sys; from PIL import Image; Image.new("RGB", (64, 48), sys.argv[1]).save(sys.argv[2], optimize=True)' \
    "$TABULA_CORE_LOUSA" "$ROOT/usr/share/grub/themes/tabula/fundo.png"
install -D -m 644 "$PKG/grub/50-tabula.cfg" "$ROOT/etc/default/grub.d/50-tabula.cfg"

# Login screen.
install -d "$ROOT/etc/lightdm"
sed "s/@LOUSA@/$TABULA_CORE_LOUSA/" "$PKG/greeter/slick-greeter.conf.in" > "$ROOT/etc/lightdm/slick-greeter.conf"
# Its logo. slick-greeter puts the image's top left corner 80 px (two of its
# 40 px grid cells) above the bottom edge, so a taller image is cut off. This
# one is 80 px tall: the lockup 48 px tall, 20 px above the edge, lined up
# with the left side of the login box.
rsvg-convert -h 48 "$DESIGN/logo/tabula-lockup-on-dark.svg" -o "$WORK/lockup-greeter.png"
python3 - "$WORK/lockup-greeter.png" "$ROOT/usr/share/tabula/logo/tabula-lockup-greeter.png" <<'PY'
import sys
from PIL import Image
lockup = Image.open(sys.argv[1]).convert("RGBA")
image = Image.new("RGBA", (82 + lockup.width, 80), (0, 0, 0, 0))
image.paste(lockup, (82, 12))
image.save(sys.argv[2], optimize=True)
PY
# Each account's session badge, in the profile's color: Infantil,
# Fundamental, Médio and the adult's desktop (the Xfce session, whose badge
# replaces slick-greeter's own: preinst diverts it).
for badge in "$PKG"/greeter/badges/*.svg; do
    install -D -m 644 "$badge" "$ROOT/usr/share/slick-greeter/badges/$(basename "$badge")"
done

# Boot splash: the logo on Lousa and a growing Giz stroke.
ply="$ROOT/usr/share/plymouth/themes/tabula"
install -d "$ply"
cp "$PKG/plymouth/tabula.plymouth" "$ply/"
# plymouth picks the theme named here (see debian/preinst).
install -m 0644 "$PKG/plymouth/plymouthd.defaults" "$ROOT/usr/share/plymouth/plymouthd.defaults"
rsvg-convert -w 160 -h 160 "$DESIGN/logo/tabula-mark-on-dark.svg" -o "$ply/logo.png"
printf '<svg xmlns="http://www.w3.org/2000/svg" width="240" height="6"><rect width="240" height="6" rx="3" fill="%s"/></svg>' \
    "$TABULA_CORE_GIZ" > "$WORK/stroke.svg"
rsvg-convert "$WORK/stroke.svg" -o "$ply/stroke.png"
lousa=$(rgb "$TABULA_CORE_LOUSA")
papel=$(rgb "$TABULA_CORE_PAPEL")
sed -e "s/@LOUSA_R@, @LOUSA_G@, @LOUSA_B@/$lousa/g" -e "s/@PAPEL_R@, @PAPEL_G@, @PAPEL_B@/$papel/g" \
    "$PKG/plymouth/tabula.script.in" > "$ply/tabula.script"

echo "tabula-tema: built into $ROOT"
