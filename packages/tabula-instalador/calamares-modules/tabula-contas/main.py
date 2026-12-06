"""Calamares step: sets up the new system for school or home use and creates
the shared accounts chosen on the "Uso" and "Contas" pages."""

import libcalamares
from libcalamares.utils import target_env_call


def pretty_name():
    return "Criando as contas"


def _choice(key, default):
    value = libcalamares.globalstorage.value(key)
    if value is None:
        return default
    if isinstance(value, (list, tuple)):
        return ",".join(str(v) for v in value)
    return str(value)


def run():
    modo = _choice("packagechooser_modo", "escola") or "escola"
    contas = _choice("packagechooser_contas", "")
    command = ["tabula-configurar", "--modo", modo]
    if contas:
        command += ["--contas", contas]
    else:
        # The "Contas" page is requiredmultiple, so this should not happen.
        # Without --contas, tabula-configurar keeps only the accounts the
        # target already has (none on a fresh install): only the adult can
        # log in.
        libcalamares.utils.warning("tabula-contas: packagechooser_contas is empty; no shared account will be created")
    libcalamares.utils.debug("tabula-contas: " + " ".join(command))
    if target_env_call(command) != 0:
        return (
            "Não foi possível criar as contas",
            "A instalação terminou, mas as contas escolhidas não foram criadas. "
            "Depois de entrar como administrador, rode "
            f'"sudo {" ".join(command)}" para tentar de novo.',
        )
    return None
