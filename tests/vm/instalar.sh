#!/bin/bash
# Tests the Tabula installer by hand in a VM with 2 GB of RAM and an empty
# 32 GB disk, then boots the installed system.
#
#   tests/vm/instalar.sh [--bios] [ISO]   boot the ISO; use "Instalar o Tabula"
#   tests/vm/instalar.sh --disco [--bios] boot the installed disk
#   tests/vm/instalar.sh --limpar         delete the VM disk and start over
#
# Without a desktop session (no DISPLAY or WAYLAND_DISPLAY), the screen goes
# to a VNC server instead: connect with "gvncviewer localhost:0".
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
DIR="$ROOT/out/vm-instalacao"
DISK="$DIR/disco.qcow2"
VARS="$DIR/OVMF_VARS.fd"

firmware=uefi
mode=iso
iso=
for arg in "$@"; do
    case "$arg" in
        --bios) firmware=bios ;;
        --disco) mode=disco ;;
        --limpar)
            rm -rf "$DIR"
            echo "VM disk deleted."
            exit 0
            ;;
        -h | --help)
            sed -n '2,12p' "$0"
            exit 0
            ;;
        *) iso=$arg ;;
    esac
done

# Without a path, use the most recently built ISO.
if [ -z "$iso" ]; then
    for f in "$ROOT"/out/tabula-*.iso; do
        [ -e "$f" ] || continue
        if [ -z "$iso" ] || [ "$f" -nt "$iso" ]; then iso=$f; fi
    done
fi

find_first() {
    for f in "$@"; do
        if [ -e "$f" ]; then
            echo "$f"
            return 0
        fi
    done
    return 1
}

mkdir -p "$DIR"
if [ ! -f "$DISK" ]; then
    qemu-img create -q -f qcow2 "$DISK" 32G
fi

# QEMU options use commas inside a single argument.
# shellcheck disable=SC2054
args=(-m 2048 -smp 2 -vga std -drive "file=$DISK,if=virtio,format=qcow2"
    -netdev user,id=net0 -device e1000,netdev=net0 -device intel-hda -device hda-duplex)
if [ -w /dev/kvm ]; then
    args+=(-enable-kvm -cpu host)
fi

if [ "$firmware" = uefi ]; then
    code=$(find_first /usr/share/edk2/x64/OVMF_CODE.4m.fd /usr/share/OVMF/OVMF_CODE_4M.fd /usr/share/OVMF/OVMF_CODE.fd) || {
        echo "error: OVMF (UEFI firmware) not found; install edk2-ovmf or ovmf, or use --bios" >&2
        exit 1
    }
    if [ ! -f "$VARS" ]; then
        cp "$(find_first /usr/share/edk2/x64/OVMF_VARS.4m.fd /usr/share/OVMF/OVMF_VARS_4M.fd /usr/share/OVMF/OVMF_VARS.fd)" "$VARS"
    fi
    args+=(-drive "if=pflash,format=raw,unit=0,readonly=on,file=$code" -drive "if=pflash,format=raw,unit=1,file=$VARS")
fi

if [ "$mode" = iso ]; then
    if [ -z "$iso" ] || [ ! -f "$iso" ]; then
        echo "error: no ISO found in out/; build one with tools/build-iso.sh or pass its path" >&2
        exit 1
    fi
    args+=(-cdrom "$iso" -boot once=d)
    echo "Booting $(basename "$iso") ($firmware). Install with \"Instalar o Tabula\" on the desktop,"
    echo "then run: tests/vm/instalar.sh --disco$([ "$firmware" = bios ] && echo " --bios")"
fi

if [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then
    args+=(-display gtk)
else
    args+=(-display none -vnc localhost:0)
    echo "No desktop session here: open the screen with \"gvncviewer localhost:0\"."
fi

exec qemu-system-x86_64 "${args[@]}"
