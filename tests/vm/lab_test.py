#!/usr/bin/env python3
"""Installs Tabula from a lab USB stick in a VM, then boots the installed disk.

1. Makes a lab stick image with tabula-preparar-pendrive (school mode, or
   home mode with --modo casa; the Infantil account and a test admin
   password). In school mode the stick carries a throwaway Veyon key. In home
   mode tabula-preparar-pendrive leaves the key out, so the test then copies
   one onto the stick, as a 0.2 stick had it, and the install must ignore it;
   the self-test option tabula.tempo=15 gives the kid account a 15-minute
   daily limit at first boot. In school mode the self-test option
   tabula.autoteste.acessibilidade=contraste saves high contrast for the kid
   account before its first session, after the lab reset, the way the School
   Center would.
2. Boots it as a USB stick in a UEFI VM with 2 GB of RAM and an empty 32 GB
   disk, choosing the lab install (kernel option tabula.lab). The installer
   runs unattended and powers off.
3. Boots the installed disk alone and reads the boot self-test from the
   serial console: the session must start, and the report must show the
   computer's name, the language (pt-BR), the mode (lab reset in school mode only), the web filter
   and its probe, screen time (off in school mode; on for the kid at home,
   with the warnings client running), Veyon (a student PC with its service
   running in school mode; off, with no teacher's key, at home), Tabula's
   package repository and accessibility (high contrast on for the kid in
   school mode, nothing on at home; the voice and the on-screen keyboard
   installed either way).

Needs qemu-system-x86_64, OVMF, xorriso or bsdtar, sfdisk, mkfs.vfat, mtools
and openssl.

Examples:
  tests/vm/lab_test.py out/tabula-*.iso
  tests/vm/lab_test.py out/tabula-*.iso --modo casa
"""

from __future__ import annotations

import argparse
import re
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
# Accessibility saved for the kid account in school mode (the self-test hook); nothing at home.
ACESSIBILIDADE_ESCOLA = ("contraste",)


def log(message: str) -> None:
    print(f"[lab-test] {message}", flush=True)


def make_stick(iso: Path, work: Path, sessao: str = "infantil", modo: str = "escola") -> Path:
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
            modo,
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
            # Home mode refuses a Veyon key.
            *(["--chave-veyon", str(key) + ".pem"] if modo == "escola" else ["--sem-veyon"]),
            "--extra-cmdline",
            # One account means autologin, so the self-test runs in the kid's
            # session; at home it does so with the limit (and the text console
            # block) in force.
            f"console=tty0 console=ttyS0,115200 tabula.autoteste tabula.sessao={sessao}"
            + (" tabula.tempo=15" if modo == "casa" else "")
            # Saves high contrast for the kid account (tabula-acessibilidade-aplicar --autoteste).
            + (f" tabula.autoteste.acessibilidade={','.join(ACESSIBILIDADE_ESCOLA)}" if modo == "escola" else ""),
            str(iso),
        ],
        check=True,
    )
    if modo == "casa":
        # A 0.2 home-mode stick still carried the teacher's key: the installer
        # must leave it unused.
        subprocess.run(
            ["mcopy", "-i", f"{image}@@{lab_partition_offset(image)}", str(key) + ".pem", "::/tabula-veyon.pem"],
            check=True,
        )
    return image


def lab_partition_offset(stick: Path) -> int:
    """Byte offset of the stick image's TABULALAB partition (the FAT one)."""
    table = subprocess.run(["sfdisk", "-d", str(stick)], check=True, capture_output=True, text=True).stdout
    start = next(int(line.split("start=")[1].split(",")[0]) for line in table.splitlines() if "type=c" in line)
    return start * 512


def copy_stick_logs(stick: Path, logs: Path) -> str:
    """Copies the installer's logs off the stick image's TABULALAB partition."""
    image = f"{stick}@@{lab_partition_offset(stick)}"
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


def nome_pc(modo: str) -> str:
    """The first computer's name from a stick made without --prefixo."""
    return "tabula-lab-01" if modo == "escola" else "tabula-casa-01"


def checks(report: list[str], session: str, modo: str) -> dict[str, bool]:
    """What the installed system's self-test must show, by check name."""
    # The kid session runs the launcher; the others run the Xfce panel.
    target = "tabula-lancador" if session == "infantil" else "xfce4-panel"
    disponivel = [int(m.group(1)) for r in report if (m := re.search(r"^memoria .*disponivel=(\d+)", r))]
    central = f"central modo={modo} contas=infantil laboratorio={'criancas' if modo == 'escola' else 'nenhum'} "
    central += f"filtro=ligado veyon={'aluno' if modo == 'escola' else 'desligado'} linha={LINHA}"
    acessibilidade = ACESSIBILIDADE_ESCOLA if modo == "escola" else ()
    salvo = f"criancas:{'+'.join(acessibilidade)}" if acessibilidade else "nenhuma"
    result = {
        f"{session} session started": any(r.startswith(f"sessao-ok alvo={target}") for r in report),
        # Home sticks name the computers tabula-casa-NN, school sticks tabula-lab-NN.
        f"named {nome_pc(modo)}": f"nome {nome_pc(modo)}" in report,
        # The installer copies the image as it is, so this catches a build
        # that leaves the system in C.UTF-8 (English everywhere).
        f"system and session in {boot_test.LOCALE}": not boot_test.check_locale(report),
        # Tabula's corrections to Xfce's pt_BR text need the session's
        # messages in exactly pt_BR.UTF-8 (no LANGUAGE that skips them).
        "Tabula's pt_BR text in the session": not boot_test.check_traducao(report),
        # The kid session runs no screen locker; the desktop sessions of a shared
        # account get the settings that turn the lock off.
        "no screen lock for the shared account": session == "infantil"
        or any(r.startswith("ambiente ") and "xdg-tabula-compartilhada" in r for r in report),
        "only one screen locker": not any("light-locker" in r for r in report if r.startswith("bloqueio-tela")),
        "web filter on": any(r.startswith("filtro Filtro ligado") and "criancas" in r for r in report),
        "the filter answers for the kid account": any(
            r.startswith("filtro-sonda ") and "criancas=filtrado" in r.split() and "root=livre" in r.split()
            for r in report
        ),
        f"follows Tabula's repository, suite {LINHA}": f"repositorio suite={LINHA} chave=sim origem=sim" in report,
        "no filter or screen-time service failed": not boot_test.failed_filter_and_time_units(report),
        "at least 400 MB available": bool(disponivel) and disponivel[-1] >= 400,
        "School Center reads the settings": any(r == central or r.startswith(central + " ") for r in report),
        # The Central reads the home-mode choices from the same files as the
        # filter and screen-time tools.
        "School Center sees home-mode choices": any(
            r.startswith(central + " ")
            and r.endswith(
                " semfiltro=nenhuma tempo="
                + ("nenhum" if modo == "escola" else "criancas:15")
                + f" acessibilidade={salvo}"
            )
            for r in report
        ),
        # What is saved for the account is on at login, after the lab reset; the voice and the
        # on-screen keyboard are installed.
        "accessibility as saved": not boot_test.check_acessibilidade(report, session, acessibilidade, acessibilidade),
    }
    if modo == "escola":
        result |= {
            "school mode with Infantil": any(r.startswith("modo escola contas infantil") for r in report),
            # find lists the marked accounts in no set order, each followed by ",".
            "lab reset on": any(
                r.startswith("laboratorio ") and "criancas" in r.removeprefix("laboratorio ").split(",") for r in report
            ),
            "screen time off": "tempo modo=escola servico=inativo limites=nenhum console=nenhum cliente=nao" in report,
            "Veyon as student PC": any(r.startswith("veyon Computador de aluno") for r in report)
            and "veyon-servico ativo chave=sim" in report,
        }
    else:
        result |= {
            "home mode with Infantil": any(r.startswith("modo casa contas infantil") for r in report),
            # "laboratorio nenhum", or no line when the directory is missing.
            "no lab reset at home": all(r == "laboratorio nenhum" for r in report if r.startswith("laboratorio")),
            "screen time on for the kid": (
                "tempo modo=casa servico=ativo limites=criancas:15, console=criancas, cliente=sim" in report
            ),
            # No role, no running service and no teacher's key, even though the
            # stick carried one.
            "Veyon off at home": "veyon Veyon desligado neste computador." in report
            and "veyon-servico inativo chave=nao" in report,
        }
    return result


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
    parser.add_argument("--modo", choices=["escola", "casa"], default="escola", help="school or home mode")
    args = parser.parse_args()
    args.logs.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="tabula-lab-") as tmp:
        work = Path(tmp)
        stick = make_stick(args.iso, work, args.session, args.modo)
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
    results = checks(report, args.session, args.modo)
    for name, ok in results.items():
        log(f"{'ok  ' if ok else 'FAIL'} {name}")
    return 0 if all(results.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
