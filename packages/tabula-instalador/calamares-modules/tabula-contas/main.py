"""Calamares step: sets up the new system for school or home use and creates
the shared accounts chosen on the "Uso" and "Contas" pages."""

import libcalamares
from libcalamares.utils import target_env_call

# Calamares 3.3.14's packagechooser (method: legacy) stores the ids picked on
# a page as one comma-joined string under "packagechooser_<instance id>"
# (Config.cpp, make_gs_key and updateGlobalStorage): "casa",
# "infantil,fundamental,medio". The instance ids are in settings.conf.
MODOS = ("escola", "casa")


def pretty_name():
    return "Criando as contas"


def _choice(key, default):
    value = libcalamares.globalstorage.value(key)
    if value is None:
        return default
    if isinstance(value, (list, tuple)):
        return ",".join(str(v) for v in value)
    return str(value)


def _modo():
    modo = _choice("packagechooser_modo", "")
    if modo in MODOS:
        return modo
    # "Uso" is required, so this should not happen. Home mode deletes
    # nothing, so it is the safe guess: school mode would reset the shared
    # accounts at every login. An administrator can switch in the Central.
    # The "Resumo" page (branding/tabula/summaryq.qml) shows the same: any
    # value but escola is described as home use.
    libcalamares.utils.warning(f"tabula-contas: packagechooser_modo is {modo!r}, not escola or casa; using casa")
    return "casa"


def run():
    modo = _modo()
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
