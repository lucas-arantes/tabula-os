"""What the installers leave of the live system. Calamares' packages.conf and
tabula-instalar-lab remove the same packages, and these cover the image's
live packages and live-boot-initramfs-tools (tabula-instalar-lab runs no
autoremove). tests/instalador/remover-live.sh (repository root) runs both lists in a container. Also the
live session's desktop launchers, which Xfce trusts by their checksum."""

import re
from pathlib import Path

import yaml

PACOTE = Path(__file__).resolve().parents[1]
LISTA_ISO = PACOTE.parents[1] / "iso/config/package-lists/tabula.list.chroot"


def _calamares():
    conf = yaml.safe_load((PACOTE / "calamares/modules/packages.conf").read_text(encoding="utf-8"))
    (operacao,) = conf["operations"]
    return operacao["remove"]


def _lab():
    texto = (PACOTE / "data/tabula-instalar-lab").read_text(encoding="utf-8").replace("\\\n", " ")
    (linha,) = [linha for linha in texto.splitlines() if re.search(r"apt-get .* purge ", linha)]
    return linha.split(" purge ", 1)[1].split(">", 1)[0].split()


def test_os_dois_instaladores_removem_o_mesmo():
    assert sorted(_lab()) == sorted(_calamares())
    assert len(set(_calamares())) == len(_calamares())


def test_nada_do_sistema_live_fica():
    removidos = set(_calamares())
    assert {"live-boot-initramfs-tools", "tabula-instalador", "calamares"} <= removidos
    if LISTA_ISO.exists():
        linhas = [linha.split("#", 1)[0] for linha in LISTA_ISO.read_text(encoding="utf-8").splitlines()]
        live = {p for linha in linhas for p in linha.split() if p.startswith("live-")}
        assert live and live <= removidos


def test_icones_do_live_confiaveis_pelo_checksum():
    """Xfce 4.20 reads only metadata::xfce-exe-checksum; nothing reads
    metadata::trusted."""
    script = (PACOTE / "data/tabula-live-icones").read_text(encoding="utf-8")
    codigo = "\n".join(linha for linha in script.splitlines() if not linha.lstrip().startswith("#"))
    assert "metadata::xfce-exe-checksum" in codigo
    assert "metadata::trusted" not in codigo
