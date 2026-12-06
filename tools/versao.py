#!/usr/bin/env python3
"""Tabula's version, following Semantic Versioning 2.0.0.

The version lives in the VERSION file at the top of the repository, for
example 0.2.0-alpha.1. Every Tabula package and the installer share it.

  tools/versao.py               print the version
  tools/versao.py --deb         Debian package version (0.2.0~alpha.1)
  tools/versao.py --linha       release line, the APT suite (0.2)
  tools/versao.py --build       version with build metadata (0.2.0-alpha.1+git.abc1234,
                                plus .dirty when tracked files have uncommitted changes)
  tools/versao.py --aplicar     write the version everywhere it appears
  tools/versao.py --check       fail if any of those places is out of date

Debian versions cannot hold the SemVer pre-release hyphen in a native
package, so it becomes a tilde, which Debian sorts before the final
release just as SemVer sorts pre-releases: 0.2.0~alpha.1 < 0.2.0.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERSION_FILE = ROOT / "VERSION"

# SemVer 2.0.0, from semver.org (without build metadata, which is never stored).
SEMVER = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-((?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*)(?:\.(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*))*))?$"
)


def read_version() -> str:
    version = VERSION_FILE.read_text(encoding="utf-8").strip()
    if not SEMVER.match(version):
        sys.exit(f"error: VERSION is not a SemVer 2.0.0 version: {version!r}")
    return version


def deb_version(version: str) -> str:
    return version.replace("-", "~", 1)


def short_version(version: str) -> str:
    major, minor = SEMVER.match(version).groups()[:2]
    return f"{major}.{minor}"


def pep440(version: str) -> str:
    """For pyproject.toml: 0.2.0-alpha.1 -> 0.2.0a1, 0.2.0-rc.2 -> 0.2.0rc2."""
    core, _, pre = version.partition("-")
    if not pre:
        return core
    kind, _, number = pre.partition(".")
    tag = {"alpha": "a", "beta": "b", "rc": "rc"}.get(kind)
    if tag is None or not number.isdigit():
        return f"{core}.dev0"
    return f"{core}{tag}{number}"


def build_version(version: str) -> str:
    try:
        commit = subprocess.run(
            ["git", "-C", str(ROOT), "rev-parse", "--short=7", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        changed = subprocess.run(
            ["git", "-C", str(ROOT), "status", "--porcelain", "--untracked-files=no"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return version
    # Built from files that differ from the commit: say so in the name.
    return f"{version}+git.{commit}" + (".dirty" if changed else "")


def edits(version: str) -> list[tuple[Path, re.Pattern[str], str]]:
    """(file, pattern, replacement): every place the version is written."""
    deb = deb_version(version)
    short = short_version(version)
    places = [
        (path, re.compile(r"\A(\S+) \([^)]*\)"), rf"\g<1> ({deb})")
        for path in sorted(ROOT.glob("packages/*/debian/changelog"))
    ]
    branding = ROOT / "packages/tabula-instalador/calamares/branding/tabula/branding.desc"
    # The installer shows versionedName on the welcome and finished pages and
    # shortVersionedName on the partition, summary and confirm pages. A
    # pre-release shows its full version on all of them, so nobody wonders
    # whether "Tabula 0.3" and "Tabula 0.3.0-alpha.1" are the same thing.
    short_name = version if "-" in version else short
    places += [
        (branding, re.compile(r"^(  version: ).*$", re.M), rf'\g<1>"{version}"'),
        (branding, re.compile(r"^(  shortVersion: ).*$", re.M), rf'\g<1>"{short}"'),
        (branding, re.compile(r"^(  versionedName: ).*$", re.M), rf"\g<1>Tabula {version}"),
        (branding, re.compile(r"^(  shortVersionedName: ).*$", re.M), rf"\g<1>Tabula {short_name}"),
    ]
    repositorio = ROOT / "packages/tabula-repositorio/files/etc/apt"
    places += [
        (repositorio / "sources.list.d/tabula.sources", re.compile(r"^Suites: .*$", re.M), f"Suites: {short}"),
        (
            repositorio / "apt.conf.d/52tabula-repositorio",
            re.compile(r'"origin=Tabula,codename=[^"]*"'),
            f'"origin=Tabula,codename={short}"',
        ),
    ]
    # The Python apps: module version, pyproject.toml and the translation header.
    for pacote, modulo in (("tabula-lancador", "tabula_lancador"), ("tabula-central", "tabula_central")):
        app = ROOT / "packages" / pacote
        places += [
            (
                app / modulo / "__init__.py",
                re.compile(r'^__version__ = ".*"$', re.M),
                f'__version__ = "{version}"',
            ),
            (app / "pyproject.toml", re.compile(r'^version = ".*"$', re.M), f'version = "{pep440(version)}"'),
            (
                app / "po/pt_BR.po",
                re.compile(rf'^("Project-Id-Version: {pacote} ).*(\\n")$', re.M),
                rf"\g<1>{version}\g<2>",
            ),
        ]
    return places


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--deb", action="store_true")
    group.add_argument("--linha", action="store_true")
    group.add_argument("--build", action="store_true")
    group.add_argument("--aplicar", action="store_true")
    group.add_argument("--check", action="store_true")
    args = parser.parse_args()
    version = read_version()

    if args.deb:
        print(deb_version(version))
        return 0
    if args.linha:
        print(short_version(version))
        return 0
    if args.build:
        print(build_version(version))
        return 0
    if not (args.aplicar or args.check):
        print(version)
        return 0

    stale = []
    for path, pattern, replacement in edits(version):
        text = path.read_text(encoding="utf-8")
        if not pattern.search(text):
            sys.exit(f"error: no version found in {path.relative_to(ROOT)}")
        updated = pattern.sub(replacement, text, count=1)
        if updated != text:
            stale.append(path.relative_to(ROOT))
            if args.aplicar:
                path.write_text(updated, encoding="utf-8")
    if args.check:
        for path in dict.fromkeys(stale):
            print(f"out of date: {path} (run tools/versao.py --aplicar)", file=sys.stderr)
        print(f"version {version}: {'ok' if not stale else f'{len(set(stale))} file(s) out of date'}")
        return 1 if stale else 0
    print(f"version {version} written to {len(set(stale))} file(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
