#!/usr/bin/env python3
"""Installs Tabula from a lab USB stick in a VM, then boots the installed disk.

1. Makes a lab stick image with tabula-preparar-pendrive (school mode, the
   Infantil account, a test admin password and a throwaway Veyon key).
2. Boots it as a USB stick in a UEFI VM with 2 GB of RAM and an empty 32 GB
   disk, choosing the lab install (kernel option tabula.lab). The installer
   runs unattended and powers off.
3. Boots the installed disk alone and reads the boot self-test from the
   serial console: the session must start, and the report must show the
   computer's name, lab mode, the web filter, Veyon as a student PC and
   Tabula's package repository.

Needs qemu-system-x86_64, OVMF, xorriso or bsdtar, sfdisk, mkfs.vfat, mtools
and openssl.

Example: tests/vm/lab_test.py out/tabula-*.iso
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import boot_test  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PREPARAR = ROOT / "packages/tabula-professor/files/usr/sbin/tabula-preparar-pendrive"
TEST_PASSWORD = "tabula-teste"
# The release line (major.minor) is the suite of Tabula's APT repository.
LINHA = ".".join((ROOT / "VERSION").read_text().strip().split(".")[:2])


def log(message: str) -> None:
    print(f"[lab-test] {message}", flush=True)


def make_stick(iso: Path, work: Path, sessao: str = "infantil") -> Path:
    key = work / "veyon"
    subprocess.run(
        ["openssl", "genpkey", "-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:2048", "-out", str(key) + ".key"],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["openssl", "pkey", "-in", str(key) + ".key", "-pubout", "-out", str(key) + ".pem"],
        check=True,
        capture_output=True,
    )
    password_hash = subprocess.run(
        ["openssl", "passwd", "-6", TEST_PASSWORD], check=True, capture_output=True, text=True
    ).stdout.strip()
    image = work / "lab.img"
    subprocess.run(
        [
            str(PREPARAR),
            "--imagem",
            str(image),
            "--modo",
            "escola",
            "--contas",
            "infantil",
            "--admin",
            "professor",
            "--senha-hash",
            password_hash,
            "--contagem",
            "3",
            "--ao-terminar",
            "desligar",
            "--depurar",
            "--chave-veyon",
            str(key) + ".pem",
            "--extra-cmdline",
            f"console=tty0 console=ttyS0,115200 tabula.autoteste tabula.sessao={sessao}",
            str(iso),
        ],
        check=True,
    )
    return image


def copy_stick_logs(stick: Path, logs: Path) -> str:
    """Copies the installer's logs off the stick image's TABULALAB partition."""
    table = subprocess.run(["sfdisk", "-d", str(stick)], check=True, capture_output=True, text=True).stdout
    start = next(int(line.split("start=")[1].split(",")[0]) for line in table.splitlines() if "type=c" in line)
    image = f"{stick}@@{start * 512}"
    target = logs / "registros"
    target.mkdir(parents=True, exist_ok=True)
    listing = subprocess.run(["mdir", "-b", "-i", image, "::/registros"], capture_output=True, text=True).stdout
    text = ""
    for entry in listing.split():
        name = entry.split("/")[-1]
        subprocess.run(["mcopy", "-n", "-i", image, f"::/registros/{name}", str(target / name)], check=False)
        if (target / name).exists():
            text += (target / name).read_text(errors="replace")
    return text


def ovmf(work: Path) -> list[str]:
    code = boot_test.find_file("code")
    vars_file = work / "OVMF_VARS.fd"
    if not vars_file.exists():
        shutil.copyfile(boot_test.find_file("vars"), vars_file)
    return [
        "-drive",
        f"if=pflash,format=raw,unit=0,readonly=on,file={code}",
        "-drive",
        f"if=pflash,format=raw,unit=1,file={vars_file}",
    ]


def base_qemu(memory: int) -> list[str]:
    cmd = [
        "qemu-system-x86_64",
        "-m",
        str(memory),
        "-smp",
        "2",
        "-vga",
        "std",
        "-display",
        "none",
        "-netdev",
        "user,id=net0",
        "-device",
        "e1000,netdev=net0",
    ]
    if boot_test.os.access("/dev/kvm", boot_test.os.R_OK | boot_test.os.W_OK):
        cmd += ["-enable-kvm", "-cpu", "host"]
    else:
        cmd += ["-cpu", "max"]
    return cmd


def run_until_exit(cmd: list[str], serial: Path, timeout: int) -> bool:
    proc = subprocess.Popen(cmd + ["-serial", f"file:{serial}"])
    try:
        proc.wait(timeout=timeout)
        return True
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("iso", type=Path)
    parser.add_argument("--memory", type=int, default=2048)
    parser.add_argument("--install-timeout", type=int, default=2700)
    parser.add_argument("--boot-timeout", type=int, default=600)
    parser.add_argument("--logs", type=Path, default=Path("out/lab-test"))
    parser.add_argument(
        "--session", default="infantil", help="session the installed system logs into (infantil, medio...)"
    )
    args = parser.parse_args()
    args.logs.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="tabula-lab-") as tmp:
        work = Path(tmp)
        stick = make_stick(args.iso, work, args.session)
        disk = work / "disco.qcow2"
        subprocess.run(["qemu-img", "create", "-q", "-f", "qcow2", str(disk), "32G"], check=True)
        kernel, initrd = boot_test.extract_kernel(args.iso, work)

        log("installing from the lab stick")
        append = (
            "boot=live components locales=pt_BR.UTF-8 keyboard-layouts=br keyboard-model=abnt2 "
            "timezone=America/Sao_Paulo username=tabula hostname=tabula console=tty0 "
            "console=ttyS0,115200 tabula.lab"
        )
        install = (
            base_qemu(args.memory)
            + ovmf(work)
            + [
                "-kernel",
                str(kernel),
                "-initrd",
                str(initrd),
                "-append",
                append,
                "-device",
                "qemu-xhci,id=xhci",
                "-drive",
                f"if=none,id=stick,format=raw,file={stick}",
                "-device",
                "usb-storage,bus=xhci.0,drive=stick",
                "-drive",
                f"file={disk},if=virtio,format=qcow2",
            ]
        )
        serial = args.logs / "instalacao-serial.log"
        start = time.monotonic()
        finished = run_until_exit(install, serial, args.install_timeout)
        text = serial.read_text(errors="replace") if serial.exists() else ""
        stick_log = copy_stick_logs(stick, args.logs)
        if not finished or "Pronto: este computador agora" not in stick_log:
            log("FAIL: the lab install did not finish (logs from the stick in registros/)")
            for line in stick_log.splitlines()[-40:]:
                print("   ", line)
            return 1
        log(f"installed in {time.monotonic() - start:.0f} s")

        log("booting the installed disk")
        serial = args.logs / "instalado-serial.log"
        # A log left by an earlier run would be read before QEMU writes to it.
        serial.unlink(missing_ok=True)
        boot = base_qemu(args.memory) + ovmf(work) + ["-drive", f"file={disk},if=virtio,format=qcow2"]
        proc = subprocess.Popen(boot + ["-serial", f"file:{serial}"])
        report: list[str] = []
        deadline = time.monotonic() + args.boot_timeout
        try:
            while time.monotonic() < deadline and proc.poll() is None:
                text = serial.read_text(errors="replace") if serial.exists() else ""
                report = boot_test.REPORT.findall(text)
                if any(line.startswith(("fim", "falha")) for line in report):
                    break
                time.sleep(5)
        finally:
            proc.kill()
            proc.wait()

    for line in report:
        log(f"report: {line}")
    # The kid session runs the launcher; the others run the Xfce panel.
    target = "tabula-lancador" if args.session == "infantil" else "xfce4-panel"
    checks = {
        f"{args.session} session started": any(r.startswith(f"sessao-ok alvo={target}") for r in report),
        "named tabula-lab-01": "nome tabula-lab-01" in report,
        # The kid session runs no screen locker; the desktop sessions of a shared
        # account get the settings that turn the lock off.
        "no screen lock for the shared account": args.session == "infantil"
        or any(r.startswith("ambiente ") and "xdg-tabula-compartilhada" in r for r in report),
        "only one screen locker": not any("light-locker" in r for r in report if r.startswith("bloqueio-tela")),
        "school mode with Infantil": any(r.startswith("modo escola contas infantil") for r in report),
        "lab reset on": any(r.startswith("laboratorio criancas") for r in report),
        "web filter on": any(r.startswith("filtro Filtro ligado") and "criancas" in r for r in report),
        "Veyon as student PC": any(r.startswith("veyon Computador de aluno") for r in report),
        f"follows Tabula's repository, suite {LINHA}": f"repositorio suite={LINHA} chave=sim origem=sim" in report,
        "School Center reads the settings": (
            f"central modo=escola contas=infantil laboratorio=criancas filtro=ligado veyon=aluno linha={LINHA}"
            in report
        ),
    }
    for name, ok in checks.items():
        log(f"{'ok  ' if ok else 'FAIL'} {name}")
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
