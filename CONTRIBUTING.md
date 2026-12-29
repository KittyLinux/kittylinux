# Contributing to KittyLinux

Thanks for helping! 🐱🐧 Testing, bug reports, ideas, docs and code are all useful.
Please follow the [code of conduct](CODE_OF_CONDUCT.md).

## Report a bug

Open an [issue](https://github.com/KittyLinux/kittylinux/issues) with:

- the KittyLinux version (for example `b001`; `kitty-update` shows it), and whether it's a real computer or a VM (which one)
- what you did, what you expected, and what happened instead
- for installer problems: the log at `/tmp/startinstallbn.log` (the failure screen can save it to a USB stick)
- for hardware problems: the output of `kitty-hwd --list` and `fastfetch`

Security problems go through the private process in [SECURITY.md](SECURITY.md), not an issue.

## Ask or suggest

Questions and ideas go to [Discussions](https://github.com/KittyLinux/kittylinux/discussions).
For a big change, start a discussion before writing code, so we can agree on the plan.

## Test KittyLinux

The most helpful thing right now: install the newest ISO on different hardware and VMs, and report
what works and what doesn't. Try different disk modes (erase, alongside, manual), encryption,
bootloaders, desktops and graphics cards. Little time? Only start it from a USB stick:
[Test KittyLinux on your PC](docs/testing.md).

## Change the code

What's where:

| Path | What it is |
|---|---|
| `iso/` | The archiso profile: packages, boot menus, live system files |
| `iso/airootfs/usr/local/bin/startinstallbn` | The installer |
| `iso/airootfs/usr/share/kittylinux/installer/` | Config files the installer writes to the new system |
| `packages/` | KittyLinux's packages (see `packages/README.md`): branding, settings, `kitty-*` tools, `khwd` |
| `ci/build-packages.sh` | Builds the packages into a local repository (`out/repo`) |
| `branding/` | Logo source and `export.py`, which makes every image |
| `ci/build-iso.sh` | Builds the ISO |
| `tests/profiles/` | Answer files for unattended test installs |
| `website/`, `news/` | The website and news feed (see `news/README.md`); published automatically |
| `docs/SPEC.md` | The full design |

1. Fork the repository and make a branch.
2. Make your change. Keep it small and about one thing.
3. Check shell scripts: `bash -n script` and `shellcheck script` (GitHub runs ShellCheck on every
   pull request too).
4. If you changed a package: run `./ci/build-packages.sh` (it also runs the name sweep). If you changed the ISO, installer or packages: build the ISO (`sudo ./ci/build-iso.sh`, see the README) and
   test an install in a VM. Say in the pull request what you tested.
5. Open a pull request that explains what it changes and why.

### Style

- Bash for the installer and tools, `set -Eeuo pipefail` at the top. Python (GTK 4 + libadwaita) for
  graphical apps.
- Every new script starts with a `SPDX-License-Identifier: GPL-3.0-or-later` line.
- Messages people see should be short, plain and friendly.
- Never put real passwords, keys or personal data in the repository. Test answer files use
  throw-away passwords.

## License

By contributing, you agree that your code is released under [GPL-3.0-or-later](LICENSE), and your
artwork under CC BY-SA 4.0, like the rest of KittyLinux.
