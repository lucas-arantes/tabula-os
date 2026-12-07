"""Copies the pt-BR descriptions of file types to the name GLib looks up.

shared-mime-info 2.4 (Debian trixie) tags its Brazilian Portuguese file type
descriptions xml:lang="pt-BR". GLib 2.84 compares that tag with the locale
names it builds from LANG ("pt_BR", then "pt"), so "pt-BR" never matches: a
pt_BR desktop shows the English text ("Folder" in Thunar's status bar, "Plain
text document") or the Portugal one ("ficheiro"). This writes a
/usr/share/mime/packages file with the same text tagged "pt_BR", which
update-mime-database adds to each type.

Usage: tipos-pt-br.py /usr/share/mime/packages/freedesktop.org.xml SAIDA
"""

from __future__ import annotations

import sys
import xml.etree.ElementTree as ET

NS = "http://www.freedesktop.org/standards/shared-mime-info"
LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def descricoes(origem: str) -> dict[str, str]:
    """Each type that has a pt-BR description and no pt_BR one, with that text."""
    tipos = {}
    for tipo in ET.parse(origem).getroot().iterfind(f"{{{NS}}}mime-type"):
        textos = {c.get(LANG): c.text for c in tipo.iterfind(f"{{{NS}}}comment")}
        if textos.get("pt-BR") and "pt_BR" not in textos:
            tipos[tipo.get("type")] = textos["pt-BR"]
    return tipos


def escrever(tipos: dict[str, str], saida: str) -> None:
    ET.register_namespace("", NS)
    raiz = ET.Element(f"{{{NS}}}mime-info")
    raiz.append(ET.Comment(" Tabula: shared-mime-info's pt-BR descriptions, tagged pt_BR for GLib "))
    for nome, texto in sorted(tipos.items()):
        tipo = ET.SubElement(raiz, f"{{{NS}}}mime-type", type=nome)
        ET.SubElement(tipo, f"{{{NS}}}comment", {LANG: "pt_BR"}).text = texto
    ET.indent(raiz)
    ET.ElementTree(raiz).write(saida, encoding="UTF-8", xml_declaration=True)


def main() -> int:
    origem, saida = sys.argv[1:]
    tipos = descricoes(origem)
    # Fewer means shared-mime-info changed how it tags pt-BR: check whether
    # GLib still needs this file before changing the numbers.
    if len(tipos) < 500 or tipos.get("inode/directory") != "Pasta":
        print(f"tipos-pt-br: {len(tipos)} descrições pt-BR em {origem}, pasta: {tipos.get('inode/directory')!r}")
        return 1
    escrever(tipos, saida)
    print(f"tipos-pt-br: {len(tipos)} descrições")
    return 0


if __name__ == "__main__":
    sys.exit(main())
