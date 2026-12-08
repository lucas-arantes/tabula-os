"""registrar-inicializacoes (data/), run against a fake journalctl: how each earlier boot ended and
how many kernel errors it had, and nothing else from the journal."""

from __future__ import annotations

import configparser
import os
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "data" / "registrar-inicializacoes"
PARADA = "d93fb3c9c24d451a97cea615ce59c00b"  # systemd-journald: Journal stopped
DESLIGAMENTO = "98268866d1d54a499c4e98921d93bc40"  # systemd-logind: System is powering down
OUTRA = "39f53479d3a045ac8e11786248231fbf"  # systemd: a unit started
SEGREDO = "wlp2s0: deauthenticating from aa:bb:cc:dd:ee:ff (Rede-da-Casa)"

# Entries of a boot: MESSAGE_ID (or "" for none), _TRANSPORT and _SYSTEMD_UNIT. Only journald sets
# the fields that start with "_"; any program can pick a MESSAGE_ID.
NADA = ("", "journal", "user@1001.service")
UNIDADE = (OUTRA, "journal", "init.scope")
PAROU = (PARADA, "driver", "systemd-journald.service")
DESLIGOU = (DESLIGAMENTO, "journal", "systemd-logind.service")
PAROU_FALSO = (PARADA, "journal", "user@1001.service")  # systemd-cat, from someone's session
DESLIGOU_FALSO = (DESLIGAMENTO, "journal", "user@1001.service")

# A fake journalctl that reads the journal from folders: $FALSO/boots is what --list-boots prints,
# $FALSO/<boot>/entradas one line per entry in order ("MESSAGE_ID _TRANSPORT _SYSTEMD_UNIT", "-" for
# no MESSAGE_ID), $FALSO/<boot>/kernel the kernel's error messages. With matches (FIELD=value) it
# prints the last entry that has all of them. A message printed other than as JSON spans two lines,
# as kernel messages often do, so counting lines of text gives the wrong number.
FALSO = r"""#!/bin/sh
boot= kernel= prioridade= formato= id= transporte= unidade=
while [ $# -gt 0 ]; do
    case "$1" in
        --list-boots) cat "$FALSO/boots"; exit 0 ;;
        -b) boot=$2; shift ;;
        -k) kernel=1 ;;
        -p) prioridade=$2; shift ;;
        -o) formato=$2; shift ;;
        -n) [ "$2" = 1 ] || { echo "only -n 1 here" >&2; exit 1; }; shift ;;
        MESSAGE_ID=*) id=${1#*=} ;;
        _TRANSPORT=*) transporte=${1#*=} ;;
        _SYSTEMD_UNIT=*) unidade=${1#*=} ;;
        *=*) echo "unexpected match $1" >&2; exit 1 ;;
    esac
    shift
done
d=$FALSO/$boot
[ -n "$boot" ] && [ -d "$d" ] || { echo "Data from the specified boot ($boot) is not available" >&2; exit 1; }
if [ -n "$kernel" ]; then
    [ "$prioridade" = err ] || { echo "kernel messages need -p err here" >&2; exit 1; }
    while IFS= read -r m; do
        if [ "$formato" = json ]; then printf '{"PRIORITY":"3","MESSAGE":"%s"}\n' "$m"
        else printf '%s\n  %s\n' "$m" "$m"; fi
    done < "$d/kernel"
    exit 0
fi
[ "$formato" = export ] || { echo "entries only as export here" >&2; exit 1; }
awk -v id="$id" -v t="$transporte" -v u="$unidade" '
    (id == "" || $1 == id) && (t == "" || $2 == t) && (u == "" || $3 == u) { n = NR; e = $0 }
    END { if (n) print n, e }' "$d/entradas" | while read -r n m t u; do
    printf '__CURSOR=s=%s;i=%s\nMESSAGE=%s\n_TRANSPORT=%s\n_SYSTEMD_UNIT=%s\n' "$boot" "$n" "$SEGREDO" "$t" "$u"
    [ "$m" = - ] || printf 'MESSAGE_ID=%s\n' "$m"
    echo
done
exit 0
"""


def boot_id(n: int) -> str:
    return f"{n:032x}"


class Journal:
    def __init__(self, tmp_path: Path) -> None:
        self.dir = tmp_path / "journal"
        self.dir.mkdir()
        self.linhas = ["IDX BOOT ID                          FIRST ENTRY                 LAST ENTRY"]
        self.n = 0
        self.atual: str | None = None

    def boot(self, entradas: list[tuple[str, str, str]], kernel: int = 0, atual: bool = False) -> None:
        """A boot, in the order journalctl lists them (by time). This boot is the one marked atual,
        or else the last one added."""
        self.n += 1
        pasta = self.dir / boot_id(self.n)
        pasta.mkdir()
        (pasta / "entradas").write_text("".join(f"{m or '-'} {t} {u}\n" for m, t, u in entradas))
        (pasta / "kernel").write_text("".join(f"{SEGREDO} {k}\n" for k in range(kernel)))
        self.linhas.append(f"{boot_id(self.n)} Mon 2026-12-08 03:01:12 -03 Mon 2026-12-08 03:16:40 -03")
        if atual:
            self.atual = boot_id(self.n)

    def escrever(self) -> None:
        total = len(self.linhas) - 1
        corpo = [f"{i - total:3d} {linha}" for i, linha in enumerate(self.linhas[1:], start=1)]
        (self.dir / "boots").write_text("\n".join([self.linhas[0], *corpo]) + "\n")


@pytest.fixture
def journal(tmp_path: Path) -> Journal:
    return Journal(tmp_path)


def registrar(tmp_path: Path, journal: Journal, boot_atual: bool = True) -> Path:
    """Runs the recorder; /proc/sys/kernel/random/boot_id gives this boot unless boot_atual is False."""
    journal.escrever()
    bin_ = tmp_path / "bin"
    bin_.mkdir(exist_ok=True)
    (bin_ / "journalctl").write_text(FALSO)
    (bin_ / "journalctl").chmod(0o755)
    saida = tmp_path / "var/lib/tabula/inicializacoes"
    atual = tmp_path / "boot_id"
    atual.unlink(missing_ok=True)
    if boot_atual:
        i = journal.atual or boot_id(journal.n)
        atual.write_text(f"{i[:8]}-{i[8:12]}-{i[12:16]}-{i[16:20]}-{i[20:]}\n")
    env = {
        **os.environ,
        "PATH": f"{bin_}:{os.environ['PATH']}",
        "TABULA_INICIALIZACOES": str(saida),
        "TABULA_BOOT_ATUAL": str(atual),
        "FALSO": str(journal.dir),
        "SEGREDO": SEGREDO,
    }
    subprocess.run([str(SCRIPT)], env=env, check=True)
    return saida


def test_records_how_each_boot_ended_newest_first(tmp_path: Path, journal: Journal) -> None:
    journal.boot([UNIDADE, NADA, PAROU], kernel=2)  # shut down normally
    journal.boot([UNIDADE, NADA])  # froze, or the power button was held
    journal.boot([UNIDADE, PAROU, UNIDADE], kernel=1)  # journald restarted (systemd upgrade), then froze
    journal.boot([UNIDADE, DESLIGOU, UNIDADE])  # shut down with /var on its own partition
    journal.boot([UNIDADE])  # this boot: never listed
    saida = registrar(tmp_path, journal)
    assert saida.read_text() == "normal 0\ninterrompido 1\ninterrompido 0\nnormal 2\n"
    assert saida.stat().st_mode & 0o777 == 0o644
    assert sorted(p.name for p in saida.parent.iterdir()) == ["inicializacoes"], "no temporary file left"


def test_a_session_cannot_fake_a_normal_shutdown(tmp_path: Path, journal: Journal) -> None:
    """Anyone can log the shutdown messages' MESSAGE_IDs (systemd-cat, sd_journal_send); only the ones
    journald and logind write count."""
    journal.boot([UNIDADE, DESLIGOU_FALSO, NADA])  # then froze
    journal.boot([UNIDADE, PAROU_FALSO])  # froze right after
    journal.boot([UNIDADE, DESLIGOU_FALSO, DESLIGOU, PAROU])  # a real shutdown still counts
    journal.boot([UNIDADE])
    assert registrar(tmp_path, journal).read_text() == "normal 0\ninterrompido 0\ninterrompido 0\n"


def test_keeps_no_journal_text(tmp_path: Path, journal: Journal) -> None:
    journal.boot([PAROU], kernel=3)
    journal.boot([UNIDADE])
    texto = registrar(tmp_path, journal).read_text()
    assert texto == "normal 3\n"
    assert "aa:bb" not in texto and "Rede" not in texto


def test_only_the_last_ten_boots(tmp_path: Path, journal: Journal) -> None:
    for _ in range(11):
        journal.boot([PAROU])
    journal.boot([UNIDADE])  # the newest earlier boot froze
    journal.boot([UNIDADE])  # this boot
    assert registrar(tmp_path, journal).read_text() == "interrompido 0\n" + "normal 0\n" * 9


def test_this_boot_by_its_id(tmp_path: Path, journal: Journal) -> None:
    """With the clock set back, journalctl can list this boot before an earlier one: this boot is
    found by its id, not by its place in the list."""
    journal.boot([PAROU], kernel=1)
    journal.boot([UNIDADE], atual=True)  # this boot
    journal.boot([UNIDADE, NADA], kernel=2)  # an earlier boot, listed last (index 0); it froze
    assert registrar(tmp_path, journal).read_text() == "interrompido 2\nnormal 1\n"


def test_this_boot_by_its_place_without_its_id(tmp_path: Path, journal: Journal) -> None:
    journal.boot([PAROU], kernel=1)
    journal.boot([UNIDADE])
    assert registrar(tmp_path, journal, boot_atual=False).read_text() == "normal 1\n"


def test_only_this_boot_in_the_journal(tmp_path: Path, journal: Journal) -> None:
    journal.boot([UNIDADE])
    saida = registrar(tmp_path, journal)
    assert saida.read_text() == ""
    # And a second run replaces the record.
    assert registrar(tmp_path, journal).read_text() == ""


def test_the_boot_does_not_wait_for_the_recorder() -> None:
    """multi-user.target waits for every oneshot unit it wants, and timekpr starts after it: reading
    ten boots of journal must not delay the screen time limits. A journalctl stuck on a damaged
    journal file is stopped."""
    unidade = configparser.ConfigParser(strict=False)
    unidade.read(SCRIPT.parent / "tabula-central-inicializacoes.service")
    servico = unidade["Service"]
    assert servico.get("Type") in ("exec", "simple")
    assert servico.get("RuntimeMaxSec")
    assert servico.get("IOSchedulingClass") != "idle", "idle I/O can wait for as long as the disk is busy"
    assert servico["ExecStart"] == "/usr/libexec/tabula-central/registrar-inicializacoes"
    assert unidade["Install"]["WantedBy"] == "multi-user.target"
