#!/usr/bin/python3
"""Checks Tabula's corrections to the Calamares pt_BR translation.

usage: verificar-overrides.py UPSTREAM.ts OVERRIDES.ts [MERGED.ts]

Fails when a correction no longer matches a Calamares message (same context,
source and comment, which is what Qt looks up), when its %1..%9, %L1 or %n
placeholders differ from the source, when a plural message lost its plural
forms, when a translation is empty or unfinished, or when it has an em or en
dash.

With MERGED.ts (the lconvert output that becomes the .qm), it also fails when
any correction is not the text that ended up in the merged file, for example
because the lconvert inputs were given in the wrong order.
"""

import re
import sys
import xml.etree.ElementTree as ET

PLACEHOLDER = re.compile(r"%(?:L?\d|n)")
DASHES = ("—", "–")


def messages(path):
    found = {}
    for context in ET.parse(path).getroot().iter("context"):
        name = context.findtext("name")
        for message in context.iter("message"):
            key = (name, message.findtext("source"), message.findtext("comment") or "")
            found[key] = message
    return found


def forms(message):
    translation = message.find("translation")
    if translation is None:
        return []
    if message.get("numerus") == "yes":
        return [form.text or "" for form in translation.iter("numerusform")]
    return [translation.text or ""]


def where(key):
    context, source, comment = key
    return f"{context} | {source!r}" + (f" | {comment!r}" if comment else "")


def check_overrides(upstream, overrides):
    problems = []
    for key, message in overrides.items():
        source = key[1]
        if key not in upstream:
            problems.append(f"no Calamares message: {where(key)}")
            continue
        if (upstream[key].get("numerus") == "yes") != (message.get("numerus") == "yes"):
            problems.append(f"plural forms differ from Calamares: {where(key)}")
        translation = message.find("translation")
        if translation is not None and translation.get("type"):
            problems.append(f"translation marked {translation.get('type')}: {where(key)}")
        texts = forms(message)
        if not texts or not all(text.strip() for text in texts):
            problems.append(f"empty translation: {where(key)}")
        wanted = sorted(set(PLACEHOLDER.findall(source)))
        for text in texts:
            if sorted(set(PLACEHOLDER.findall(text))) != wanted:
                problems.append(f"placeholders differ: {where(key)} -> {text!r}")
            if any(dash in text for dash in DASHES):
                problems.append(f"em or en dash: {where(key)} -> {text!r}")
        if texts == forms(upstream[key]):
            problems.append(f"same as Calamares, drop it: {where(key)}")
    return problems


def check_merged(overrides, merged):
    problems = []
    for key, message in overrides.items():
        got = merged.get(key)
        if got is None:
            problems.append(f"missing from the merged file: {where(key)}")
            continue
        translation = got.find("translation")
        if forms(got) != forms(message) or (translation is not None and translation.get("type")):
            problems.append(f"merged translation is not Tabula's: {where(key)} -> {forms(got)!r}")
    return problems


def main(upstream_path, overrides_path, merged_path=None):
    overrides = messages(overrides_path)
    problems = check_overrides(messages(upstream_path), overrides)
    if merged_path:
        problems += check_merged(overrides, messages(merged_path))
    for problem in problems:
        print(problem, file=sys.stderr)
    merged = f", checked in {merged_path}" if merged_path else ""
    print(f"{len(overrides)} corrections{merged}, {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    sys.exit(main(*sys.argv[1:]))
