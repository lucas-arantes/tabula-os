#!/usr/bin/env python3
"""Generates the Tabula icon theme: Papirus with Giz-colored folders.

Papirus picks its default folder color through symlinks: folder-documents.svg
points to folder-blue-documents.svg, and so on. For every such link, this
script takes the yellow variant instead, recolors it to the Tabula palette,
and saves it under the generic name. Everything else is inherited from
Papirus, so the theme stays small.

Usage: gerar-icones.py PAPIRUS_DIR OUTPUT_DIR TOKENS_JSON
"""

from __future__ import annotations

import configparser
import json
import os
import sys
from pathlib import Path


def recolor_map(tokens: dict) -> dict[str, str]:
    giz = tokens["core-giz"]
    return {
        "#f9bd30": giz,  # folder body
        "#e19d00": darker(giz, 0.86),  # folder tab and back
        "#594411": tokens["core-lousa"],  # symbol on the folder
    }


def darker(color: str, factor: float) -> str:
    r, g, b = (int(color[i : i + 2], 16) for i in (1, 3, 5))
    return "#{:02X}{:02X}{:02X}".format(*(round(c * factor) for c in (r, g, b)))


def places_dirs(papirus: Path) -> list[tuple[str, dict[str, str]]]:
    index = configparser.ConfigParser(interpolation=None)
    index.optionxform = str
    index.read(papirus / "index.theme", encoding="utf-8")
    dirs = []
    for section in index.sections():
        if section.endswith("/places") and (papirus / section).is_dir():
            dirs.append((section, dict(index[section])))
    return dirs


def main() -> int:
    if len(sys.argv) != 4:
        print(__doc__, file=sys.stderr)
        return 2
    papirus, output, tokens_path = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    colors = recolor_map(json.loads(tokens_path.read_text(encoding="utf-8")))

    made = 0
    sections = []
    for name, attrs in places_dirs(papirus):
        src_dir = papirus / name
        written = False
        for link in sorted(src_dir.iterdir()):
            if not link.is_symlink() or "blue" not in os.readlink(link):
                continue
            yellow = src_dir / os.readlink(link).replace("blue", "yellow")
            if not yellow.exists():
                continue
            svg = yellow.resolve().read_text(encoding="utf-8")
            for old, new in colors.items():
                svg = svg.replace(old, new).replace(old.upper(), new)
            dest = output / name / link.name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(svg, encoding="utf-8")
            made += 1
            written = True
        if written:
            sections.append((name, attrs))

    lines = [
        "[Icon Theme]",
        "Name=Tabula",
        "Comment=Papirus with folders in Tabula's colors",
        "Inherits=Papirus,breeze,hicolor",
        "Directories=" + ",".join(name for name, _ in sections),
        "",
    ]
    for name, attrs in sections:
        lines.append(f"[{name}]")
        lines.extend(f"{key}={value}" for key, value in attrs.items())
        lines.append("")
    (output / "index.theme").write_text("\n".join(lines), encoding="utf-8")
    print(f"icons: {made} folder icons in {len(sections)} sizes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
