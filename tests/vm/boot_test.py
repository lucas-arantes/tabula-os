#!/usr/bin/env python3
"""Boots the Tabula ISO in QEMU and checks that it reaches a working desktop.

Two kinds of test:

  iso     Boots the ISO the way a real PC would (BIOS, UEFI or UEFI with
          Secure Boot), waits, and takes a screenshot. Passes when the screen
          shows a graphical desktop (many colors, not a black or text screen).

  kernel  Boots the live kernel directly with a serial console and the
          tabula.autoteste option, so tabula-base prints a health report:
          which session started, memory use, failed services, the language,
          the web filter probe, screen time and accessibility. Passes when
          the session started in pt-BR, enough memory is still available, the
          filter and screen-time services work and the accessibility features
          are on exactly as asked. With --firefox it also checks Firefox's
          settings for each kind of account, VLibras included. With
          --acessibilidade it boots with those features on, the way the boot
          menu's accessibility entry does (and a sound card for the screen
          reader).

Uses only the Python standard library and qemu-system-x86_64. The kernel
test also needs xorriso to copy the kernel out of the ISO.

Examples:
  tests/vm/boot_test.py iso out/tabula-0.1-amd64.hybrid.iso --firmware uefi
  tests/vm/boot_test.py kernel out/tabula-0.1-amd64.hybrid.iso --session infantil
  tests/vm/boot_test.py kernel out/tabula-0.1-amd64.hybrid.iso --firefox --timeout 900
  tests/vm/boot_test.py kernel out/tabula-0.1-amd64.hybrid.iso --session infantil \
      --acessibilidade leitor,teclado,contraste,texto-grande,dislexia
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import zlib
from pathlib import Path

OVMF_CANDIDATES = {
    "code": [
        "/usr/share/OVMF/OVMF_CODE_4M.fd",
        "/usr/share/OVMF/OVMF_CODE.fd",
        "/usr/share/edk2/x64/OVMF_CODE.4m.fd",
        "/usr/share/ovmf/OVMF.fd",
    ],
    "vars": [
        "/usr/share/OVMF/OVMF_VARS_4M.fd",
        "/usr/share/OVMF/OVMF_VARS.fd",
        "/usr/share/edk2/x64/OVMF_VARS.4m.fd",
    ],
    "code-sb": [
        "/usr/share/OVMF/OVMF_CODE_4M.secboot.fd",
        "/usr/share/OVMF/OVMF_CODE.secboot.fd",
        "/usr/share/edk2/x64/OVMF_CODE.secboot.4m.fd",
    ],
    "vars-sb": [
        "/usr/share/OVMF/OVMF_VARS_4M.ms.fd",
        "/usr/share/OVMF/OVMF_VARS.ms.fd",
    ],
}

REPORT = re.compile(r"TABULA-AUTOTESTE (.*)")

# The web filter (tabula-filtro) and screen time (tabula-tempo) services.
FILTRO_TEMPO_UNITS = ("tabula-filtro-dns.service", "tabula-filtro.service", "tabula-tempo.service", "timekpr.service")
# The live system has no mode and no shared accounts, so screen time is off.
LIVE_TEMPO = "tempo modo=nenhum servico=inativo limites=nenhum console=nenhum cliente=nao"

# The language of the system (/etc/locale.conf) and of the session. The live
# system gets it from live-config (boot option locales=pt_BR.UTF-8), an
# installed one from the image and the installer.
LOCALE = "pt_BR.UTF-8"

# Firefox prefs every shared account has locked (tabula.cfg).
SHARED_LOCKS = {
    "general.aboutConfig.enable",
    "devtools.chrome.enabled",
    "devtools.debugger.remote-enabled",
    "browser.newtabpage.activity-stream.feeds.topsites",
    "xpinstall.enabled",
    "services.sync.engine.addons",
    "browser.ipProtection.enabled",
    "network.proxy.type",
    "network.proxy.http",
    "network.proxy.ssl",
    "network.proxy.socks",
    "network.proxy.autoconfig_url",
    "extensions.htmlaboutaddons.recommendations.enabled",
    "extensions.getAddons.showPane",
}
FIREFOX_ADULT = "tabula-autoteste-adulto"
FIREFOX_EXPECTED = {
    "criancas": {"inicio": "padrao", "about-config": "nao"},
    "alunos-fundamental": {"inicio": "file:///usr/share/tabula/inicio/fundamental.html", "about-config": "nao"},
    "alunos-medio": {"inicio": "file:///usr/share/tabula/inicio/medio.html", "about-config": "nao"},
    FIREFOX_ADULT: {"inicio": "padrao", "travadas": "nenhuma", "about-config": "sim"},
}
# Every account: politicas=ativas, privativa=sim. Shared accounts: SHARED_LOCKS within travadas;
# accounts with a start page also have browser.startup.homepage in travadas.

ROOT = Path(__file__).resolve().parents[2]
# The VLibras add-on tabula-vlibras ships: "<gecko id> <version> <url> <sha256>".
VLIBRAS_LOCK = ROOT / "packages/tabula-vlibras/vlibras.lock"

# Accessibility features (tabula-acessibilidade), in their fixed order.
RECURSOS = ("leitor", "teclado", "contraste", "texto-grande", "dislexia")
# The on-screen keyboard layout of the login screen (slick-greeter.conf).
TECLADO_GREETER = "/usr/share/onboard/layouts/Compact.onboard"


def log(message: str) -> None:
    print(f"[boot-test] {message}", flush=True)


def find_file(kind: str) -> str:
    for path in OVMF_CANDIDATES[kind]:
        if os.path.exists(path):
            return path
    raise SystemExit(f"error: no OVMF firmware found ({kind}); install ovmf")


# Self-test checks


def failed_filter_and_time_units(report: list[str]) -> list[str]:
    return [r.split()[1] for r in report if r.startswith("unidade-falhou ") and r.split()[1] in FILTRO_TEMPO_UNITS]


def check_filter_and_time_live(report: list[str]) -> list[str]:
    """Filter and screen-time checks that hold on the live system (no shared accounts, no mode)."""
    erros = []
    if not any(r.startswith("filtro-sonda ") and "root=livre" in r.split() for r in report):
        erros.append("the filter probe did not run or root is redirected (filtro-sonda)")
    if LIVE_TEMPO not in report:
        erros.append(f"expected '{LIVE_TEMPO}'")
    if any(r.startswith("processo ") and r.endswith(("nome=timekprd", "nome=timekprc")) for r in report):
        erros.append("timekpr runs on the live system")
    erros += [f"failed unit {u}" for u in failed_filter_and_time_units(report)]
    return erros


def check_locale(report: list[str]) -> list[str]:
    """The system and the session run in pt-BR, from the 'locale LANG=... sessao=...' line."""
    lines = [r for r in report if r.startswith("locale ")]
    if not lines:
        return ["no language line (locale)"]
    fields = dict(kv.split("=", 1) for kv in lines[-1].split()[1:] if "=" in kv)
    erros = []
    if fields.get("LANG") != LOCALE:
        erros.append(f"system LANG={fields.get('LANG')}, expected {LOCALE}")
    if fields.get("sessao") != LOCALE:
        erros.append(f"session LANG={fields.get('sessao')}, expected {LOCALE}")
    return erros


def check_traducao(report: list[str]) -> list[str]:
    """Tabula's corrections to Xfce's pt_BR text reach the session, from autoteste-traducao.py's line."""
    lines = [r for r in report if r.startswith("traducao ")]
    if not lines:
        return ["no line on Tabula's pt_BR text (traducao)"]
    fields = dict(kv.split("=", 1) for kv in lines[-1].split()[1:] if "=" in kv)
    if fields.get("menu") == "link":
        return []
    variaveis = " ".join(f"{nome}={fields.get(nome)}" for nome in ("LANGUAGE", "LC_ALL", "LC_MESSAGES"))
    return [f'the session gets menu={fields.get("menu")}, not Tabula\'s "Criar link" ({variaveis})']


def vlibras_version() -> str:
    """The add-on version pinned in tabula-vlibras's vlibras.lock."""
    for line in VLIBRAS_LOCK.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            return line.split()[1]
    raise SystemExit(f"error: no version in {VLIBRAS_LOCK}")


def check_firefox(report: list[str]) -> list[str]:
    """Firefox settings per account, from the lines of autoteste-firefox.py."""
    if "firefox ausente" in report:
        return ["Firefox is not installed (firefox ausente)"]
    # Every account gets VLibras from the policy, with its button in the toolbar.
    vlibras = f" vlibras={vlibras_version()} vlibras-barra=sim"
    erros = [f"the probe failed: {r}" for r in report if r.startswith("firefox falha")]
    if "firefox fim" not in report:
        erros.append("the probe did not finish (no 'firefox fim')")
    contas = {}
    for line in report:
        if line.startswith("firefox conta="):
            fields = dict(kv.split("=", 1) for kv in line.split()[1:] if "=" in kv)
            contas[fields["conta"]] = fields | {"linha": line}
    for conta, expected in FIREFOX_EXPECTED.items():
        fields = contas.get(conta)
        if fields is None:
            erros.append(f"no line for {conta}")
            continue
        for key, value in ({"politicas": "ativas", "privativa": "sim"} | expected).items():
            if fields.get(key) != value:
                erros.append(f"{conta}: {key}={fields.get(key)}, expected {value}")
        if not fields["linha"].endswith(vlibras):
            erros.append(f"{conta}: the line does not end with '{vlibras.strip()}'")
        if conta == FIREFOX_ADULT:
            continue
        needed = set(SHARED_LOCKS)
        if expected["inicio"] != "padrao":
            needed.add("browser.startup.homepage")
        missing = sorted(needed - set(fields.get("travadas", "").split(",")))
        if missing:
            erros.append(f"{conta}: not locked: {', '.join(missing)}")
    return erros


def report_fields(report: list[str], prefix: str) -> dict[str, str] | None:
    """key=value fields of the last line that starts with `prefix` and a space; values may be quoted."""
    lines = [r for r in report if r.startswith(prefix + " ")]
    if not lines:
        return None
    try:
        words = shlex.split(lines[-1])[1:]
    except ValueError:
        words = lines[-1].split()[1:]
    return dict(w.split("=", 1) for w in words if "=" in w)


def visual_expected(session: str, on: set[str]) -> dict[str, str]:
    """The acessibilidade-visual fields a session must show with the features `on`."""
    contrast = "contraste" in on
    xfwm4 = "Tabula-AltoContraste" if contrast else "Tabula"
    if session == "infantil":
        # No settings daemon: high contrast reaches GTK through GTK_THEME, set by the session.
        return {"gtk-theme": "HighContrast" if contrast else "-", "xfwm4": xfwm4}
    large = "texto-grande" in on
    return {
        "tema": "HighContrast" if contrast else "Tabula",
        "gtk-theme": "-",
        "dpi": "120" if large else "96",
        "cursor": "48" if large else "0",
        "xfwm4": xfwm4,
        "fonte": "OpenDyslexic 10" if "dislexia" in on else "Inter 10",
    }


def check_acessibilidade(
    report: list[str], session: str, esperado: tuple[str, ...] | list[str], conta: tuple[str, ...] = ()
) -> list[str]:
    """Accessibility (tabula-acessibilidade) from autoteste's lines: exactly the features `esperado` are on in
    the session, `conta` are saved for its account, nothing came from the login screen, and the voice, the
    on-screen keyboard and the voice's APT source and pin are in place."""
    on = set(esperado)
    erros = [f"unknown feature {r}" for r in sorted(on | set(conta)) if r not in RECURSOS]

    def csv(names, none: str) -> str:
        return ",".join(r for r in RECURSOS if r in names) or none

    line = f"acessibilidade ativos={csv(on, 'nenhum')} conta={csv(conta, 'nenhum')} tela-de-entrada=nenhum"
    if line not in report:
        found = [r for r in report if r.startswith("acessibilidade ")]
        erros.append(f"expected '{line}', got {found or 'no acessibilidade line'}")
    visual = report_fields(report, "acessibilidade-visual")
    if visual is None:
        erros.append("no acessibilidade-visual line")
    else:
        for key, value in visual_expected(session, on).items():
            if visual.get(key) != value:
                erros.append(f"visual {key}={visual.get(key)}, expected {value}")
    leitor = report_fields(report, "leitor")
    if leitor is None:
        erros.append("no leitor line")
    else:
        # The voice and the Portuguese default are installed whether or not the reader is on.
        for key, value in {"voz": "leticia", "padrao": "sim", "orca": "sim" if "leitor" in on else "nao"}.items():
            if leitor.get(key) != value:
                erros.append(f"leitor {key}={leitor.get(key)}, expected {value}")
        modulos = leitor.get("modulos", "").split(",")
        if "leitor" in on:
            erros += [f"speech module {m} missing ({modulos})" for m in ("rhvoice", "espeak-ng") if m not in modulos]
    fala = report_fields(report, "fala")
    if fala is None:
        erros.append("no fala line")
    elif "leitor" not in on and fala.get("processos") != "0":
        erros.append(f"speech runs with the screen reader off (fala processos={fala.get('processos')})")
    teclado = report_fields(report, "teclado")
    if teclado is None:
        erros.append("no teclado line")
    else:
        expected = {"onboard": "sim", "rodando": "sim" if "teclado" in on else "nao", "greeter": TECLADO_GREETER}
        for key, value in expected.items():
            if teclado.get(key) != value:
                erros.append(f"teclado {key}={teclado.get(key)}, expected {value}")
    if "repositorio-voz fonte=sim fixacao=sim" not in report:
        erros.append("the voice's APT source or pin is missing (repositorio-voz)")
    return erros


# QEMU control


class Qmp:
    def __init__(self, path: Path, timeout: float = 30):
        deadline = time.monotonic() + timeout
        while True:
            try:
                self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                self.sock.connect(str(path))
                break
            except OSError:
                if time.monotonic() > deadline:
                    raise
                time.sleep(0.5)
        self.file = self.sock.makefile("rw")
        self._read()  # greeting
        self.command("qmp_capabilities")

    def _read(self) -> dict:
        while True:
            message = json.loads(self.file.readline())
            if "event" not in message:
                return message

    def command(self, name: str, **arguments) -> dict:
        self.file.write(json.dumps({"execute": name, "arguments": arguments}) + "\n")
        self.file.flush()
        reply = self._read()
        if "error" in reply:
            raise RuntimeError(f"QMP {name}: {reply['error']}")
        return reply

    def close(self) -> None:
        self.sock.close()


def qemu_command(args: argparse.Namespace, workdir: Path, extra: list[str]) -> list[str]:
    cmd = ["qemu-system-x86_64", "-m", str(args.memory), "-smp", "2", "-vga", "std", "-display", "none"]
    if os.access("/dev/kvm", os.R_OK | os.W_OK):
        cmd += ["-enable-kvm", "-cpu", "host"]
    else:
        log("warning: /dev/kvm not available, this will be slow")
        cmd += ["-cpu", "max"]
    cmd += ["-qmp", f"unix:{workdir / 'qmp.sock'},server=on,wait=off"]
    cmd += ["-serial", f"file:{workdir / 'serial.log'}"]
    cmd += ["-netdev", "user,id=net0", "-device", "e1000,netdev=net0"]

    firmware = getattr(args, "firmware", "bios")
    if firmware in ("uefi", "uefi-sb"):
        sb = firmware == "uefi-sb"
        code = find_file("code-sb" if sb else "code")
        vars_copy = workdir / "OVMF_VARS.fd"
        shutil.copyfile(find_file("vars-sb" if sb else "vars"), vars_copy)
        if sb:
            cmd += ["-machine", "q35,smm=on", "-global", "driver=cfi.pflash01,property=secure,value=on"]
        cmd += [
            "-drive",
            f"if=pflash,format=raw,unit=0,readonly=on,file={code}",
            "-drive",
            f"if=pflash,format=raw,unit=1,file={vars_copy}",
        ]
    return cmd + extra


# Screenshots


def ppm_to_png(ppm: bytes) -> tuple[bytes, int, int, bytes]:
    """Returns (png, width, height, raw RGB pixels) from a binary PPM (P6)."""
    parts = []
    pos = 0
    while len(parts) < 4:
        while ppm[pos : pos + 1].isspace():
            pos += 1
        if ppm[pos : pos + 1] == b"#":
            pos = ppm.index(b"\n", pos) + 1
            continue
        end = pos
        while not ppm[end : end + 1].isspace():
            end += 1
        parts.append(ppm[pos:end])
        pos = end
    if parts[0] != b"P6":
        raise ValueError("not a binary PPM")
    width, height = int(parts[1]), int(parts[2])
    pixels = ppm[pos + 1 : pos + 1 + width * height * 3]

    stride = width * 3
    raw = b"".join(b"\x00" + pixels[y * stride : (y + 1) * stride] for y in range(height))

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw, 6))
        + chunk(b"IEND", b"")
    )
    return png, width, height, pixels


def screen_stats(pixels: bytes) -> tuple[int, float]:
    """Distinct colors (sampled) and mean brightness (0-255)."""
    colors = set()
    total = 0
    count = 0
    for i in range(0, len(pixels) - 2, 3 * 97):
        r, g, b = pixels[i], pixels[i + 1], pixels[i + 2]
        colors.add((r >> 3, g >> 3, b >> 3))
        total += (r + g + b) / 3
        count += 1
    return len(colors), total / max(count, 1)


def screenshot(qmp: Qmp, workdir: Path, out: Path) -> tuple[int, float]:
    ppm_path = workdir / "screen.ppm"
    qmp.command("screendump", filename=str(ppm_path))
    for _ in range(20):
        if ppm_path.exists() and ppm_path.stat().st_size > 0:
            break
        time.sleep(0.25)
    png, width, height, pixels = ppm_to_png(ppm_path.read_bytes())
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(png)
    colors, brightness = screen_stats(pixels)
    log(f"screenshot {out} ({width}x{height}, {colors} colors, brightness {brightness:.0f})")
    return colors, brightness


# Tests


def run_iso(args: argparse.Namespace, workdir: Path) -> bool:
    cmd = qemu_command(args, workdir, ["-cdrom", str(args.iso), "-boot", "d"])
    log(" ".join(cmd))
    proc = subprocess.Popen(cmd)
    try:
        qmp = Qmp(workdir / "qmp.sock")
        shots = Path(args.screenshots)
        name = f"iso-{args.firmware}"
        deadline = time.monotonic() + args.timeout
        ok = False
        n = 0
        # Take a screenshot every 30 s; pass at the first one that looks like
        # a desktop, after a minimum wait so the boot menu does not count.
        time.sleep(args.min_wait)
        while time.monotonic() < deadline and proc.poll() is None:
            n += 1
            colors, brightness = screenshot(qmp, workdir, shots / f"{name}-{n:02d}.png")
            if colors >= args.min_colors and brightness > 25:
                ok = True
                break
            time.sleep(30)
        qmp.close()
        if not ok:
            log("FAIL: no graphical desktop on screen")
        return ok
    finally:
        proc.kill()
        proc.wait()


def extract_kernel(iso: Path, workdir: Path) -> tuple[Path, Path]:
    """Copies the live kernel and initrd out of the ISO (xorriso or bsdtar)."""
    kernel, initrd = workdir / "vmlinuz", workdir / "initrd.img"
    if shutil.which("xorriso"):
        cmd = ["xorriso", "-osirrox", "on", "-indev", str(iso)]
        cmd += ["-extract", "/live/vmlinuz", str(kernel), "-extract", "/live/initrd.img", str(initrd)]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif shutil.which("bsdtar"):
        subprocess.run(["bsdtar", "-xf", str(iso), "-C", str(workdir), "live/vmlinuz", "live/initrd.img"], check=True)
        (workdir / "live" / "vmlinuz").rename(kernel)
        (workdir / "live" / "initrd.img").rename(initrd)
    else:
        raise SystemExit("error: the kernel test needs xorriso or bsdtar")
    return kernel, initrd


def run_kernel(args: argparse.Namespace, workdir: Path) -> bool:
    kernel, initrd = extract_kernel(Path(args.iso), workdir)
    append = (
        "boot=live components locales=pt_BR.UTF-8 keyboard-layouts=br keyboard-model=abnt2 "
        "timezone=America/Sao_Paulo username=tabula hostname=tabula "
        f"console=tty0 console=ttyS0,115200 tabula.autoteste tabula.sessao={args.session}"
    )
    if args.firefox:
        append += " tabula.autoteste.firefox"
    name = f"kernel-{args.session}"
    sound = []
    if args.acessibilidade:
        # What the boot menu's accessibility entry does, with the features asked for.
        append += f" tabula.acessibilidade={','.join(args.acessibilidade)}"
        name += "-acessibilidade"
        if "leitor" in args.acessibilidade:
            # A sound card with no host output, so the screen reader has somewhere to speak.
            sound = ["-audiodev", "none,id=snd0", "-device", "ich9-intel-hda", "-device", "hda-output,audiodev=snd0"]
    extra = sound + ["-kernel", str(kernel), "-initrd", str(initrd), "-append", append, "-cdrom", str(args.iso)]
    cmd = qemu_command(args, workdir, extra)
    log(" ".join(cmd[:-6]) + " ...")
    proc = subprocess.Popen(cmd)
    serial = workdir / "serial.log"
    report: list[str] = []
    try:
        qmp = Qmp(workdir / "qmp.sock")
        deadline = time.monotonic() + args.timeout
        while time.monotonic() < deadline and proc.poll() is None:
            text = serial.read_text(errors="replace") if serial.exists() else ""
            report = REPORT.findall(text)
            if any(line.startswith(("fim", "falha")) for line in report):
                break
            time.sleep(5)
        screenshot(qmp, workdir, Path(args.screenshots) / f"{name}.png")
        qmp.close()
    finally:
        proc.kill()
        proc.wait()
        if serial.exists():
            shutil.copyfile(serial, Path(args.screenshots) / f"{name}-serial.log")

    for line in report:
        log(f"report: {line}")
    if not any(line.startswith("sessao-ok") for line in report):
        log("FAIL: the session did not start (see the serial log)")
        return False
    available = None
    for line in report:
        match = re.search(r"memoria .*disponivel=(\d+)", line)
        if match:
            available = int(match.group(1))
    if available is None or available < args.min_available:
        log(f"FAIL: available memory {available} MB, expected at least {args.min_available} MB")
        return False
    # The test boots the live system, whose account has no known password.
    if "bloqueio-tela nenhum" not in report:
        log("FAIL: a screen locker runs in the live session")
        return False
    if not any(line.startswith("central modo=") for line in report):
        log("FAIL: the School Center did not report the settings (tabula-central --resumo)")
        return False
    erros = check_locale(report) + check_traducao(report) + check_filter_and_time_live(report)
    erros += check_acessibilidade(report, args.session, args.acessibilidade)
    for message in erros:
        log(f"FAIL: {message}")
    if erros:
        return False
    if args.firefox:
        erros = check_firefox(report)
        for message in erros:
            log(f"FAIL: firefox {message}")
        if erros:
            return False
    failed = [line for line in report if line.startswith("unidade-falhou")]
    if failed:
        log(f"warning: {len(failed)} failed service(s)")
    log(f"PASS: session {args.session} started, {available} MB available")
    return True


def features(value: str) -> tuple[str, ...]:
    """--acessibilidade: known feature names, comma-separated, no repeats; kept in RECURSOS order."""
    names = [n for n in value.split(",") if n]
    unknown = [n for n in names if n not in RECURSOS]
    if unknown or len(set(names)) != len(names):
        raise argparse.ArgumentTypeError(f"expected names from {','.join(RECURSOS)}, without repeats: {value}")
    return tuple(r for r in RECURSOS if r in names)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="test", required=True)
    for name in ("iso", "kernel"):
        p = sub.add_parser(name)
        p.add_argument("iso", type=Path)
        p.add_argument("--memory", type=int, default=2048, help="MB of RAM (default: 2048, the minimum)")
        p.add_argument("--timeout", type=int, default=600, help="seconds before giving up")
        p.add_argument("--screenshots", default="out/vm-test", help="where to save screenshots and logs")
    sub.choices["iso"].add_argument("--firmware", choices=["bios", "uefi", "uefi-sb"], default="bios")
    sub.choices["iso"].add_argument("--min-wait", type=int, default=90, help="seconds before the first screenshot")
    sub.choices["iso"].add_argument("--min-colors", type=int, default=48)
    sub.choices["kernel"].add_argument(
        "--session", choices=["adulto", "infantil", "fundamental", "medio"], default="adulto"
    )
    sub.choices["kernel"].add_argument("--min-available", type=int, default=400, help="MB that must stay free")
    sub.choices["kernel"].add_argument(
        "--firefox", action="store_true", help="also check Firefox settings per account (slower)"
    )
    sub.choices["kernel"].add_argument(
        "--acessibilidade",
        type=features,
        default=(),
        metavar="LISTA",
        help=f"boot with these accessibility features on, comma-separated ({','.join(RECURSOS)})",
    )
    args = parser.parse_args()

    if not args.iso.is_file():
        raise SystemExit(f"error: {args.iso} not found")
    Path(args.screenshots).mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="tabula-vm-") as tmp:
        ok = run_iso(args, Path(tmp)) if args.test == "iso" else run_kernel(args, Path(tmp))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
