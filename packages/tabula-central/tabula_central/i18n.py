"""Translations. Source strings are English; Tabula ships pt_BR."""

import gettext
import os

DOMAIN = "tabula-central"
LOCALEDIR = os.environ.get("TABULA_CENTRAL_LOCALEDIR", "/usr/share/locale")

_translation = gettext.translation(DOMAIN, LOCALEDIR, fallback=True)
_ = _translation.gettext
