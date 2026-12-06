// Tabula: run /usr/lib/firefox-esr/tabula.cfg at every Firefox start. It locks
// a few settings on the shared accounts (children and students) and sets one
// default for every account (page colours under high contrast).
// An administrator who wants their own autoconfig copies tabula.cfg to
// /etc/firefox/tabula.cfg and extends it: Firefox looks there first.
pref("general.config.filename", "tabula.cfg");
pref("general.config.obscure_value", 0);
