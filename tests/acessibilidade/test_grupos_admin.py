"""Neither installer puts the adult's account in the "audio" group.

logind gives whoever is at the screen access to the sound card. With the
group, the adult's PipeWire can keep the card from a session left open
elsewhere (ssh, a text console), and the login screen's reader (Orca) and the
children's sessions only get a dummy output: a blind user hears nothing.
Both installers must also give the adult the same groups.
"""

from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
INSTALADOR = ROOT / "packages/tabula-instalador"
USERS_CONF = INSTALADOR / "calamares/modules/users.conf"
LAB = INSTALADOR / "data/tabula-instalar-lab"


def grupos_calamares() -> set[str]:
    conf = yaml.safe_load(USERS_CONF.read_text(encoding="utf-8"))
    return set(conf["defaultGroups"])


def grupos_lab() -> set[str]:
    linhas = re.findall(r"^\s*for grupo in ([^;]+); do$", LAB.read_text(encoding="utf-8"), re.M)
    assert len(linhas) == 1, "tabula-instalar-lab: expected one 'for grupo in ...; do' loop"
    return set(linhas[0].split())


def test_calamares_sem_audio():
    assert "audio" not in grupos_calamares()


def test_lab_sem_audio():
    assert "audio" not in grupos_lab()


def test_mesmos_grupos():
    # Calamares also adds cdrom, floppy and dip, which do not matter on these
    # computers; every group the lab installer gives must come from Calamares too.
    assert grupos_lab() <= grupos_calamares()
    assert "sudo" in grupos_lab()
