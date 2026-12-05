#!/bin/bash
# Checks everything that can be checked without building: shell scripts,
# Python, XML, desktop files, JSON and YAML. Same checks as CI.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
# Messages with accents must print the same in CI containers.
export LC_ALL=C.UTF-8

failed=0
step() { echo "==> $*"; }
fail() { echo "FAIL: $*"; failed=1; }

step "shell scripts (shellcheck)"
mapfile -t scripts < <(grep -rlE '^#!/bin/(ba)?sh' --exclude-dir=.git --exclude-dir=.planning \
    --exclude-dir=out --exclude-dir=build --exclude-dir=design --exclude-dir=.debhelper \
    --exclude-dir=__pycache__ \
    packages tools iso tests)
mapfile -t sourced < <(find packages -path '*/Xsession.d/*' -type f; echo packages/tabula-instalador/helpers/tabula-common)
if command -v shellcheck >/dev/null; then
    shellcheck -x -e SC1091 "${scripts[@]}" || fail shellcheck
    shellcheck -s sh -e SC1091 "${sourced[@]}" || fail "shellcheck (sourced files)"
else
    for s in "${scripts[@]}" "${sourced[@]}"; do sh -n "$s" || fail "$s"; done
    echo "(shellcheck not installed: syntax check only)"
fi

step "python (ruff, pytest)"
ruff check packages tests tools || fail ruff
ruff format --check packages tests tools || fail "ruff format"
for app in tabula-lancador tabula-central; do
    (cd "packages/$app" && python3 -m pytest -q -p no:cacheprovider tests) || fail "pytest $app"
done
python3 -m pytest -q -p no:cacheprovider tests/vm || fail "pytest tests/vm"

step "xml"
while IFS= read -r f; do
    python3 -c 'import sys, xml.dom.minidom as m; m.parse(sys.argv[1])' "$f" || fail "$f"
done < <(find packages -path '*/build' -prune -o \( -name '*.xml' -o -name '*.policy' -o -name '*.conf' -path '*fontconfig*' \) -print)

step "desktop files"
if command -v desktop-file-validate >/dev/null; then
    # Session files use DesktopNames, which the validator does not know.
    find packages -path '*/build' -prune -o -name '*.desktop' -not -path '*/xsessions/*' -print0 |
        xargs -0 desktop-file-validate --no-hints || fail desktop-file-validate
fi

step "json and yaml"
while IFS= read -r f; do python3 -m json.tool "$f" >/dev/null || fail "$f"; done < <(find packages -path '*/build' -prune -o -name '*.json' -print)
python3 - <<'PY' || fail yaml
import glob, yaml
files = glob.glob("packages/tabula-instalador/calamares/**/*.conf", recursive=True)
files += glob.glob("packages/tabula-instalador/calamares/**/*.desc", recursive=True)
files += glob.glob("packages/tabula-instalador/calamares-modules/*/module.desc")
for f in files:
    yaml.safe_load(open(f, encoding="utf-8"))
print(f"{len(files)} files ok")
PY

step "firefox (autoconfig)"
command -v node >/dev/null || echo "(node not installed: the autoconfig file is checked but not run)"
python3 -m pytest -q -p no:cacheprovider tests/firefox || fail "firefox autoconfig"

step "screen time (tabula-tempo)"
sh packages/tabula-tempo/tests/traducao.sh || fail "tabula-tempo translation"
sh packages/tabula-tempo/tests/aplicar.sh || fail "tabula-tempo-aplicar"
sh packages/tabula-tempo/tests/cliente.sh || fail "tabula-tempo cliente"

step "version"
python3 tools/versao.py --check || fail version

step "design tokens"
python3 design/gen_tokens.py --check || fail "design tokens"

step "website"
python3 tools/verificar-site.py || fail website

step "translations"
for po in packages/*/po/*.po; do msgfmt --check -o /dev/null "$po" || fail "$po"; done

exit $failed
