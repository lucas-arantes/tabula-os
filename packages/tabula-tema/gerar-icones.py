#!/usr/bin/env python3
"""Generates the Tabula icon theme: Papirus with slate blue folders.

Papirus picks its default folder color through symlinks: folder-documents.svg
points to folder-blue-documents.svg, and so on, sometimes through another link
(folder-videos.svg -> folder-video.svg -> folder-blue-video.svg). For every
such link, this script takes the yellow variant instead, recolors it to the
Tabula palette, and saves it under the generic name.

A few icons outside the folders are also drawn in Papirus's blue; they get the
folder color too (see OTHER_ICONS). Everything else is inherited from Papirus,
so the theme stays small.

Usage: gerar-icones.py PAPIRUS_DIR OUTPUT_DIR TOKENS_JSON
"""

from __future__ import annotations

import configparser
import json
import os
import sys
from pathlib import Path


def recolor_map(tokens: dict) -> dict[str, str]:
    pasta = tokens["icon-folder"]
    return {
        "#f9bd30": pasta,  # folder body
        "#e19d00": darker(pasta, 0.86),  # folder tab and back
        "#594411": tokens["core-lousa"],  # symbol on the folder
    }


# Non-folder icons drawn in Papirus's blue that Tabula shows by default.
OTHER_ICONS = {
    "apps": ["org.xfce.panel.showdesktop"],  # the panel's "show desktop" button
}
PAPIRUS_BLUE = "#1e88e5"


def darker(color: str, factor: float) -> str:
    r, g, b = (int(color[i : i + 2], 16) for i in (1, 3, 5))
    return "#{:02X}{:02X}{:02X}".format(*(round(c * factor) for c in (r, g, b)))


def theme_dirs(papirus: Path, context: str) -> list[tuple[str, dict[str, str]]]:
    index = configparser.ConfigParser(interpolation=None)
    index.optionxform = str
    index.read(papirus / "index.theme", encoding="utf-8")
    dirs = []
    for section in index.sections():
        if section.endswith(f"/{context}") and (papirus / section).is_dir():
            dirs.append((section, dict(index[section])))
    return dirs


def blue_target(link: Path) -> Path | None:
    """The blue folder a chain of links ends at, or None."""
    for _ in range(8):
        if not link.is_symlink():
            return None
        target = os.readlink(link)
        if "blue" in target:
            return link.parent / target
        link = link.parent / target
    return None


def main() -> int:
    if len(sys.argv) != 4:
        print(__doc__, file=sys.stderr)
        return 2
    papirus, output, tokens_path = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    colors = recolor_map(json.loads(tokens_path.read_text(encoding="utf-8")))

    made = 0
    sections = []
    for name, attrs in theme_dirs(papirus, "places"):
        src_dir = papirus / name
        written = False
        for link in sorted(src_dir.iterdir()):
            blue = blue_target(link)
            if blue is None:
                continue
            yellow = blue.with_name(blue.name.replace("blue", "yellow"))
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

    for context, icons in OTHER_ICONS.items():
        for name, attrs in theme_dirs(papirus, context):
            written = False
            for icon in icons:
                src = papirus / name / f"{icon}.svg"
                if not src.exists():
                    continue
                svg = src.resolve().read_text(encoding="utf-8")
                svg = svg.replace(PAPIRUS_BLUE, colors["#f9bd30"]).replace(PAPIRUS_BLUE.upper(), colors["#f9bd30"])
                dest = output / name / src.name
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
    print(f"icons: {made} icons in {len(sections)} folders")
    return 0


if __name__ == "__main__":
    sys.exit(main())
