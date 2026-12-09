# Tabula OS

Tabula is a free, open-source operating system for school and home computers in Brazil. It comes in Brazilian Portuguese with educational apps preinstalled, and it runs well on older computers, including those that do not meet the official Windows 11 requirements.

> **Status:** in development. The latest test version is 0.3.0-alpha.2. The installer image is in the [download section of the website](https://tabula-os.org/en.html#status).
> It is intended for testing on computers and labs, not yet for daily school use.

The main documentation is in Portuguese: see [README.md](README.md).

## Overview

Tabula is based on Debian 13 "Trixie" stable and runs Xfce on X11. It supports 64-bit x86 only and needs at least 2 GB of RAM for the early-childhood profile (4 GB recommended) and 32 GB of disk.

It follows the Debian Pure Blend approach used by Debian Edu: every customization is a Debian package (`tabula-base`, `tabula-infantil`, `tabula-professor`, …) served from Tabula's own APT repository.

Wherever possible, the project selects, configures and documents existing software. Original code (Python + GTK and shell) covers the full-screen kid launcher, the admin panel (Central da Escola), lab mode and the lab USB stick, the web filter, screen time and per-account accessibility.

One ISO serves schools and homes: the installer asks where the computer will be used and which age groups use it. Each age group gets a shared account with its own session (Infantil, Fundamental, Médio), next to the adult's account. In school mode, student accounts reset to a clean state at every login (keeping "Meus Trabalhos"), children's and students' accounts go through a DNS filter (AdGuard DNS Family), and teachers can follow the lab with Veyon. A "lab USB stick" installs a whole room without questions. The installer is a hybrid live ISO built with live-build, using Calamares. Versions follow Semantic Versioning 2.0.0.

Tabula works offline and sends no telemetry. Accessibility features (a screen reader with a Brazilian Portuguese voice, an on-screen keyboard, high contrast, larger text and a dyslexia font) can be turned on from the login screen and in every session.

## Contributing

Issues and pull requests in English are welcome. All user-facing text must be in Brazilian Portuguese. See [CONTRIBUTING.md](CONTRIBUTING.md), which is in Portuguese with a short English section at the end.

## License

- Code: [GPL-3.0-or-later](LICENSE).
- Documentation, lesson plans and artwork: [CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt).

Third-party software included in Tabula keeps its own license. Almost all of it is free software. The exceptions are hardware firmware, the Brazilian Portuguese screen reader voice (Letícia, from Debian's non-free section) and the 3D avatar in VLibras. The accessibility guide [lists them and explains why](docs/acessibilidade.md#o-que-no-tabula-não-é-software-livre) (in Portuguese).

Tabula is an independent project, not affiliated with the Debian Project or Microsoft. Debian is a registered trademark of Software in the Public Interest, Inc. Windows is a registered trademark of Microsoft Corporation.
