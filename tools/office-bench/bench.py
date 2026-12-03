#!/usr/bin/env python3
"""Compares OnlyOffice and LibreOffice on a Tabula computer.

Run it on an installed Tabula system (ideally a real 4 GB RAM PC with a hard
drive), logged into the desktop, with both suites installed. For each suite
it measures, five times each:

  - cold start: caches dropped, time until the start window is visible
  - warm start: same, right after a previous start
  - opening each sample document: time until its window is visible, and the
    memory (PSS) of the whole suite with that document open
  - a screenshot of each document, to compare by eye with the reference PDFs
    exported from Microsoft Office

A separate run (--network) traces every network connection the suite tries
to make while starting and opening the samples, with no time measurement.

Needs: xdotool, strace (for --network), ImageMagick's "import" or "xwd"
(for screenshots), and sudo for dropping caches. Results go to a CSV file
and a folder of screenshots.

Usage:
  tools/office-bench/bench.py --samples amostras/ --out resultados/
  tools/office-bench/bench.py --samples amostras/ --out resultados/ --network
"""

from __future__ import annotations

import argparse
import csv
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

RUNS = 5
WINDOW_TIMEOUT = 180


@dataclass(frozen=True)
class Suite:
    name: str
    command: list[str]
    window_class: str
    process_pattern: str


SUITES = {
    "libreoffice": Suite("libreoffice", ["libreoffice"], "libreoffice", r"soffice"),
    "onlyoffice": Suite(
        "onlyoffice", ["onlyoffice-desktopeditors"], "DesktopEditors", r"DesktopEditors|editors_helper"
    ),
}

SAMPLE_TYPES = (".docx", ".xlsx", ".pptx", ".odt", ".ods", ".odp")


def log(message: str) -> None:
    print(f"[office-bench] {message}", flush=True)


def require(tool: str) -> None:
    if not shutil.which(tool):
        sys.exit(f"error: {tool} is not installed")


def drop_caches() -> None:
    subprocess.run(["sync"], check=True)
    subprocess.run(["sudo", "sh", "-c", "echo 3 > /proc/sys/vm/drop_caches"], check=True)


def suite_pids(suite: Suite) -> list[int]:
    out = subprocess.run(["pgrep", "-f", suite.process_pattern], capture_output=True, text=True).stdout
    return [int(p) for p in out.split()]


def pss_mb(pids: list[int]) -> float:
    total_kb = 0
    for pid in pids:
        try:
            text = Path(f"/proc/{pid}/smaps_rollup").read_text()
        except OSError:
            continue
        match = re.search(r"^Pss:\s+(\d+) kB", text, re.MULTILINE)
        if match:
            total_kb += int(match.group(1))
    return total_kb / 1024


def wait_window(args: list[str]) -> float:
    """Seconds until xdotool finds a visible window matching args."""
    start = time.monotonic()
    subprocess.run(
        ["timeout", str(WINDOW_TIMEOUT), "xdotool", "search", "--sync", "--onlyvisible", *args],
        check=True,
        stdout=subprocess.DEVNULL,
    )
    return time.monotonic() - start


def quit_suite(suite: Suite) -> None:
    for pid in suite_pids(suite):
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    deadline = time.monotonic() + 20
    while suite_pids(suite) and time.monotonic() < deadline:
        time.sleep(0.5)
    for pid in suite_pids(suite):
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    time.sleep(2)


def screenshot(path: Path) -> None:
    if shutil.which("import"):
        subprocess.run(["import", "-window", "root", str(path)], check=False)
    elif shutil.which("xwd"):
        subprocess.run(["xwd", "-root", "-silent", "-out", str(path.with_suffix(".xwd"))], check=False)


def measure_start(suite: Suite, cold: bool) -> tuple[float, float]:
    if cold:
        drop_caches()
    proc = subprocess.Popen(suite.command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    seconds = wait_window(["--class", suite.window_class])
    time.sleep(5)
    memory = pss_mb(suite_pids(suite))
    quit_suite(suite)
    proc.wait(timeout=30)
    return seconds, memory


def measure_open(suite: Suite, sample: Path, shots: Path, run: int) -> tuple[float, float]:
    drop_caches()
    proc = subprocess.Popen([*suite.command, str(sample)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    seconds = wait_window(["--name", re.escape(sample.stem)])
    time.sleep(8)
    memory = pss_mb(suite_pids(suite))
    if run == 1:
        screenshot(shots / f"{suite.name}-{sample.name}.png")
    quit_suite(suite)
    proc.wait(timeout=30)
    return seconds, memory


def benchmark(suite: Suite, samples: list[Path], out: Path) -> None:
    shots = out / "capturas"
    shots.mkdir(parents=True, exist_ok=True)
    csv_path = out / f"{suite.name}.csv"
    with csv_path.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["suite", "teste", "arquivo", "rodada", "segundos", "pss_mb"])
        for run in range(1, RUNS + 1):
            for cold in (True, False):
                test = "inicio-frio" if cold else "inicio-quente"
                seconds, memory = measure_start(suite, cold)
                writer.writerow([suite.name, test, "", run, f"{seconds:.2f}", f"{memory:.0f}"])
                log(f"{suite.name} {test} #{run}: {seconds:.1f} s, {memory:.0f} MB")
            for sample in samples:
                seconds, memory = measure_open(suite, sample, shots, run)
                writer.writerow([suite.name, "abrir", sample.name, run, f"{seconds:.2f}", f"{memory:.0f}"])
                log(f"{suite.name} abrir {sample.name} #{run}: {seconds:.1f} s, {memory:.0f} MB")
            handle.flush()
    log(f"results in {csv_path}")


def network_audit(suite: Suite, samples: list[Path], out: Path) -> None:
    require("strace")
    trace = out / f"{suite.name}-rede.strace"
    cmd = ["strace", "-f", "-qq", "-e", "trace=connect", "-o", str(trace), *suite.command, *map(str, samples)]
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    log(f"tracing {suite.name} for 120 s: use the suite normally (open menus, dismiss prompts)")
    time.sleep(120)
    quit_suite(suite)
    proc.terminate()
    proc.wait(timeout=30)

    endpoints = set()
    for line in trace.read_text(errors="replace").splitlines():
        if "AF_INET" not in line:
            continue
        addr = re.search(r'inet_(?:addr|pton)\((?:AF_INET6, )?"([^"]+)"', line)
        port = re.search(r"sin6?_port=htons\((\d+)\)", line)
        if addr and port and addr.group(1) not in ("127.0.0.1", "::1", "127.0.0.53"):
            endpoints.add(f"{addr.group(1)}:{port.group(1)}")
    report = out / f"{suite.name}-rede.txt"
    report.write_text("\n".join(sorted(endpoints)) + ("\n" if endpoints else ""))
    if endpoints:
        log(f"{suite.name} tried to connect to {len(endpoints)} address(es); see {report}")
        log("look the addresses up (e.g. with 'host') and check whether each can be turned off")
    else:
        log(f"{suite.name} made no network connections")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--samples", type=Path, required=True, help="folder with sample documents")
    parser.add_argument("--out", type=Path, required=True, help="folder for results")
    parser.add_argument("--suite", choices=sorted(SUITES), action="append", help="default: both")
    parser.add_argument("--network", action="store_true", help="trace network connections instead of timing")
    args = parser.parse_args()

    require("xdotool")
    samples = sorted(p for p in args.samples.iterdir() if p.suffix.lower() in SAMPLE_TYPES)
    if not samples:
        sys.exit(f"error: no documents in {args.samples}")
    args.out.mkdir(parents=True, exist_ok=True)

    for name in args.suite or sorted(SUITES):
        suite = SUITES[name]
        require(suite.command[0])
        quit_suite(suite)
        if args.network:
            network_audit(suite, samples, args.out)
        else:
            benchmark(suite, samples, args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
