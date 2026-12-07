#!/bin/sh
# Checks the installer's pt_BR translation files: Tabula's corrections still
# match Calamares 3.3.14 and win the merge, the time zone names are well
# formed, and the keyboard name generator reads a gettext catalog right.
# The merge check needs Qt 6's lconvert (qt6-l10n-tools) and is skipped
# without it; debian/rules runs the same merge when the package is built.
set -eu
pasta=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
falha=0

python3 -I "$pasta/tools/verificar-overrides.py" \
    "$pasta/lang/calamares_pt_BR.upstream.ts" "$pasta/lang/calamares_pt_BR.tabula.ts" || falha=1

# The checker itself: a plural correction without %n must fail, and so must a
# merged file where Calamares' text won (as when lconvert's inputs are swapped).
cat > "$tmp/sem-n.ts" <<'TS'
<?xml version="1.0" encoding="utf-8"?>
<TS language="pt_BR" version="2.1">
  <context>
    <name>Calamares::RequirementsChecker</name>
    <message numerus="yes">
      <source>Waiting for %n module(s)…</source>
      <comment>@status</comment>
      <translation><numerusform>Falta uma verificação…</numerusform><numerusform>Faltam verificações…</numerusform></translation>
    </message>
  </context>
</TS>
TS
if python3 -I "$pasta/tools/verificar-overrides.py" "$pasta/lang/calamares_pt_BR.upstream.ts" \
    "$tmp/sem-n.ts" >/dev/null 2>&1; then
    echo "verificar-overrides.py: a plural form without %n passed" >&2
    falha=1
fi
if python3 -I "$pasta/tools/verificar-overrides.py" "$pasta/lang/calamares_pt_BR.upstream.ts" \
    "$pasta/lang/calamares_pt_BR.tabula.ts" "$pasta/lang/calamares_pt_BR.upstream.ts" >/dev/null 2>&1; then
    echo "verificar-overrides.py: a merged file with Calamares' text passed" >&2
    falha=1
fi

# Calamares looks zone names up with "_" turned into a space, in context
# QObject, with the comment tz_regions or tz_names. It sorts zones by the tz
# name, so a zone label must start like it (accents aside) to stay in order.
python3 -I - "$pasta/lang/tz_pt_BR.ts" <<'PY' || falha=1
import sys
import unicodedata
import xml.etree.ElementTree as ET


def plain(text):
    return "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))


problems = []
root = ET.parse(sys.argv[1]).getroot()
contexts = [c.findtext("name") for c in root.iter("context")]
if contexts != ["QObject"]:
    problems.append(f"contexts should be just QObject: {contexts}")
messages = list(root.iter("message"))
for m in messages:
    source, comment, translation = m.findtext("source"), m.findtext("comment"), m.findtext("translation") or ""
    if comment not in ("tz_regions", "tz_names"):
        problems.append(f"{source!r}: comment {comment!r}")
    if "_" in source:
        problems.append(f"{source!r}: Calamares shows '_' as a space")
    if not translation.strip() or translation == source or "—" in translation or "–" in translation:
        problems.append(f"{source!r}: bad translation {translation!r}")
    if comment == "tz_names" and not plain(translation).startswith(source):
        problems.append(f"{source!r}: {translation!r} would be out of alphabetical order")
for p in problems:
    print("tz_pt_BR.ts:", p, file=sys.stderr)
print(f"tz_pt_BR.ts: {len(messages)} names, {len(problems)} problem(s)")
sys.exit(1 if problems else 0)
PY

if command -v msgfmt >/dev/null; then
    cat > "$tmp/kb.po" <<'PO'
msgid ""
msgstr ""
"Content-Type: text/plain; charset=UTF-8\n"
"Plural-Forms: nplurals=2; plural=(n > 1);\n"

msgid "Portuguese (Brazil)"
msgstr "Português (Brasil)"

msgid "Portuguese (Brazil, Dvorak)"
msgstr "Portuguese (Brasil, Dvorak)"

msgid "Untranslated"
msgstr ""

msgid "Same & same"
msgstr "Same & same"

msgid "%d key"
msgid_plural "%d keys"
msgstr[0] "%d tecla"
msgstr[1] "%d teclas"
PO
    msgfmt -o "$tmp/kb.mo" "$tmp/kb.po"
    python3 -I "$pasta/tools/gerar-kb-ts.py" pt_BR "$tmp/kb.mo" "$tmp/kb.ts" >/dev/null
    python3 -I - "$tmp/kb.ts" <<'PY' || falha=1
import sys
import xml.etree.ElementTree as ET

root = ET.parse(sys.argv[1]).getroot()
got = {
    c.findtext("name"): {m.findtext("source"): m.findtext("translation") for m in c.iter("message")}
    for c in root.iter("context")
}
want = {
    "Portuguese (Brazil)": "Português (Brasil)",
    "Portuguese (Brazil, Dvorak)": "Português (Brasil, Dvorak)",
    "Russian (Brazil, phonetic)": "Russo (Brasil, fonético)",
}
ok = sorted(got) == ["kb_groups", "kb_layouts", "kb_models", "kb_variants"] and all(v == want for v in got.values())
if not ok:
    print(f"gerar-kb-ts.py: expected {want} in four contexts, got {got}", file=sys.stderr)
sys.exit(0 if ok else 1)
PY
    # teclados.js for the Resumo page: layout and layout(variant) codes, with
    # the catalog's names and gerar-kb-ts.py's fixes, untranslated names kept.
    cat > "$tmp/regras.xml" <<'XML'
<?xml version="1.0" encoding="UTF-8"?>
<xkbConfigRegistry version="1.1">
  <layoutList>
    <layout>
      <configItem><name>br</name><description>Portuguese (Brazil)</description></configItem>
      <variantList>
        <variant><configItem><name>dvorak</name><description>Portuguese (Brazil, Dvorak)</description></configItem></variant>
      </variantList>
    </layout>
    <layout>
      <configItem><name>xx</name><description>Untranslated</description></configItem>
    </layout>
  </layoutList>
</xkbConfigRegistry>
XML
    python3 -I "$pasta/tools/gerar-teclados-js.py" pt_BR "$tmp/regras.xml" "$tmp/kb.mo" "$tmp/teclados.js"
    python3 -I - "$tmp/teclados.js" <<'PY' || falha=1
import json
import sys

text = open(sys.argv[1], encoding="utf-8").read()
head, _, body = text.partition("var nomes = ")
got = json.loads(body.rstrip().rstrip(";"))
want = {"br": "Português (Brasil)", "br(dvorak)": "Português (Brasil, Dvorak)", "xx": "Untranslated"}
ok = head.startswith(".pragma library\n") and got == want
if not ok:
    print(f"gerar-teclados-js.py: expected {want}, got {got}", file=sys.stderr)
sys.exit(0 if ok else 1)
PY
else
    echo "(msgfmt not installed: keyboard name generators not checked)"
fi

lconvert=/usr/lib/qt6/bin/lconvert
if [ -x "$lconvert" ]; then
    "$lconvert" -i "$pasta/lang/calamares_pt_BR.upstream.ts" -i "$pasta/lang/calamares_pt_BR.tabula.ts" \
        -o "$tmp/merged.ts" 2>"$tmp/lconvert.log" || { cat "$tmp/lconvert.log" >&2; falha=1; }
    python3 -I "$pasta/tools/verificar-overrides.py" "$pasta/lang/calamares_pt_BR.upstream.ts" \
        "$pasta/lang/calamares_pt_BR.tabula.ts" "$tmp/merged.ts" || falha=1
else
    echo "(lconvert not installed: merge not checked)"
fi

exit "$falha"
