#!/usr/bin/python3
"""Writes kb_<lang>.ts for Calamares from xkeyboard-config's gettext catalog.

usage: gerar-kb-ts.py LANG MO_FILE OUT.ts

Calamares 3.3.14 translates keyboard names with its own kb_<lang>.qm
(src/modules/keyboard/KeyboardLayoutModel.cpp). It looks them up in the
contexts kb_models, kb_layouts, kb_variants and kb_groups, with the English
description from /usr/share/X11/xkb/rules/base.lst as the source text. The
xkeyboard-config catalog uses the same descriptions as its msgids, so every
translated entry goes into each of the four contexts.
"""

import gettext
import sys
from xml.sax.saxutils import escape

CONTEXTS = ("kb_models", "kb_layouts", "kb_variants", "kb_groups")

# Names xkeyboard-config leaves untranslated or half translated in pt_BR,
# shown next to the Brazilian layout on the keyboard page.
FIXES = {
    "pt_BR": {
        "Portuguese (Brazil, Dvorak)": "Português (Brasil, Dvorak)",
        "Russian (Brazil, phonetic)": "Russo (Brasil, fonético)",
    },
}


def main(lang, mo_path, out_path):
    with open(mo_path, "rb") as mo:
        catalog = gettext.GNUTranslations(mo)._catalog
    # Plural entries have tuple keys and the header has an empty msgid: skip both.
    names = {key: value for key, value in catalog.items() if isinstance(key, str) and key and value and key != value}
    names.update(FIXES.get(lang, {}))
    pairs = sorted(names.items())
    with open(out_path, "w", encoding="utf-8") as out:
        out.write('<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE TS>\n')
        out.write(f'<TS language="{escape(lang)}" version="2.1">\n')
        for context in CONTEXTS:
            out.write(f"  <context>\n    <name>{context}</name>\n")
            for source, translation in pairs:
                out.write(
                    f"    <message>\n      <source>{escape(source)}</source>\n"
                    f"      <translation>{escape(translation)}</translation>\n    </message>\n"
                )
            out.write("  </context>\n")
        out.write("</TS>\n")
    print(f"{len(pairs)} keyboard names written to {out_path}")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:4])
