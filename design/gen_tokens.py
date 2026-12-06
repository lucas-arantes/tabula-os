#!/usr/bin/env python3
"""Turns design/tokens.yaml into the formats the Tabula theme needs.

  gen_tokens.py --check            validate the file and run its contrast checks
  gen_tokens.py --format scss      SCSS variables:   $light-bg: #F6F4EF;
  gen_tokens.py --format gtk       GTK CSS colors:   @define-color light_bg #F6F4EF;
  gen_tokens.py --format json      every token, references resolved
  gen_tokens.py --format shell     KEY=value lines for shell scripts (Plymouth, boot menu)

Output goes to stdout, or to --output FILE. See the schema notes at the top of
tokens.yaml. Colors with alpha (#RRGGBBAA) become rgba() in SCSS and GTK CSS.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import yaml

TOKENS = Path(__file__).resolve().parent / "tokens.yaml"
REF = re.compile(r"^\{([a-z0-9-]+)\.([a-z0-9-]+)\}$")
HEX = re.compile(r"^#[0-9A-Fa-f]{6}([0-9A-Fa-f]{2})?$")
KEY = re.compile(r"^[a-z0-9-]+$")


# The high-contrast set (kid launcher, xfwm4 Tabula-AltoContraste). Programs
# read these names from cores.css (@contrast_bg ...), so the set is fixed.
CONTRAST_KEYS = frozenset(
    {"bg", "surface", "text", "text-inactive", "border", "hover", "focus", "notice", "on-notice", "titlebar"}
)


class TokenError(Exception):
    pass


def load(path: Path = TOKENS) -> dict:
    with path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def resolve(tokens: dict, value, allow_chain: bool = False):
    """Resolves "{group.key}". Only `checks` may point at a reference."""
    match = REF.match(str(value))
    if not match:
        return value
    group, key = match.groups()
    try:
        target = tokens[group][key]
    except KeyError as err:
        raise TokenError(f"unknown token {value}") from err
    if REF.match(str(target)):
        if not allow_chain:
            raise TokenError(f"{value} points at another reference ({target})")
        return resolve(tokens, target)
    return target


def flatten(tokens: dict) -> dict[str, object]:
    """{"light-bg": "#F6F4EF", ...} with every reference resolved."""
    flat = {}
    for group, values in tokens.items():
        if group == "checks":
            continue
        for key, value in values.items():
            flat[f"{group}-{key}"] = resolve(tokens, value)
    return flat


def _luminance(color: str) -> float:
    def channel(c: int) -> float:
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (int(color[i : i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast(fg: str, bg: str) -> float:
    high, low = sorted((_luminance(fg[:7]), _luminance(bg[:7])), reverse=True)
    return (high + 0.05) / (low + 0.05)


def check(tokens: dict) -> list[str]:
    errors = []
    if set(tokens.get("light", {})) != set(tokens.get("dark", {})):
        diff = set(tokens.get("light", {})) ^ set(tokens.get("dark", {}))
        errors.append(f"light and dark define different keys: {sorted(diff)}")
    if "contrast" in tokens and isinstance(tokens["contrast"], dict) and set(tokens["contrast"]) != CONTRAST_KEYS:
        missing = sorted(CONTRAST_KEYS - set(tokens["contrast"]))
        extra = sorted(set(tokens["contrast"]) - CONTRAST_KEYS)
        errors.append(f"contrast must define exactly {sorted(CONTRAST_KEYS)}: missing {missing}, extra {extra}")
    for group, values in tokens.items():
        if group == "checks":
            continue
        if not isinstance(values, dict):
            errors.append(f"group {group} must be a mapping")
            continue
        for key, value in values.items():
            if not KEY.match(key):
                errors.append(f"bad key name {group}.{key}")
            if isinstance(value, (dict, list)):
                errors.append(f"{group}.{key} is nested; tokens are flat")
                continue
            try:
                resolved = resolve(tokens, value)
            except TokenError as err:
                errors.append(f"{group}.{key}: {err}")
                continue
            if isinstance(resolved, str) and resolved.startswith("#") and not HEX.match(resolved):
                errors.append(f"{group}.{key}: bad color {resolved}")
    for fg, bg, minimum in tokens.get("checks", []):
        try:
            ratio = contrast(resolve(tokens, fg, True), resolve(tokens, bg, True))
        except TokenError as err:
            errors.append(f"check {fg} on {bg}: {err}")
            continue
        if ratio < minimum:
            errors.append(f"{fg} on {bg}: contrast {ratio:.2f}, needs {minimum}")
    return errors


HEX_ALPHA = re.compile(r"#([0-9A-Fa-f]{2})([0-9A-Fa-f]{2})([0-9A-Fa-f]{2})([0-9A-Fa-f]{2})\b")


def _rgba(match: re.Match[str]) -> str:
    r, g, b, a = (int(part, 16) for part in match.groups())
    return f"rgba({r}, {g}, {b}, {a / 255:.3f})"


def css_value(value: object) -> str:
    """#RRGGBBAA anywhere in the value (also inside shadows) becomes rgba()."""
    return HEX_ALPHA.sub(_rgba, str(value))


def css_number(name: str, value: float) -> str:
    """Adds units: px for sizes, ms for motion; weights and tracking stay bare."""
    if name.startswith("type-"):
        return f"{value}px" if name.endswith(("-size", "-line")) else str(value)
    if name.startswith("motion-"):
        return f"{value}ms"
    return f"{value}px"


def render(flat: dict[str, object], fmt: str) -> str:
    if fmt == "json":
        return json.dumps(flat, indent=2, ensure_ascii=False) + "\n"
    lines = ["/* Generated from design/tokens.yaml by design/gen_tokens.py. Do not edit. */"]
    if fmt == "scss":
        for name, value in flat.items():
            if name.startswith("meta-"):
                continue
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                lines.append(f"${name}: {css_number(name, value)};")
            else:
                lines.append(f"${name}: {css_value(value)};")
    elif fmt == "gtk":
        for name, value in flat.items():
            if HEX.match(str(value)):
                lines.append(f"@define-color {name.replace('-', '_')} {css_value(value)};")
    elif fmt == "shell":
        lines = ["# Generated from design/tokens.yaml by design/gen_tokens.py. Do not edit."]
        for name, value in flat.items():
            var = "TABULA_" + name.upper().replace("-", "_")
            lines.append(f"{var}='{value}'")
    else:
        raise TokenError(f"unknown format {fmt}")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tokens", type=Path, default=TOKENS)
    parser.add_argument("--check", action="store_true", help="validate tokens and contrast")
    parser.add_argument("--format", choices=["scss", "gtk", "json", "shell"])
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    tokens = load(args.tokens)
    errors = check(tokens)
    if args.check:
        for error in errors:
            print(f"error: {error}", file=sys.stderr)
        count = len(tokens.get("checks", []))
        print(f"{args.tokens.name}: {count} contrast checks, {len(errors)} problem(s)")
        return 1 if errors else 0
    if errors:
        print(f"error: {errors[0]} (run --check for the full list)", file=sys.stderr)
        return 1
    if not args.format:
        parser.error("give --check or --format")
    text = render(flatten(tokens), args.format)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
