#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 KittyLinux contributors
#
# Installs kpm, the Kitty Package Manager, on Arch Linux and distros based on it (CachyOS, EndeavourOS, Manjaro, ...).
# KittyLinux already has it.
#   curl -fLO https://kittylinux.github.io/kittylinux/install-kpm.sh
#   bash install-kpm.sh
#
# It changes no settings without asking. kpm is built from its recipe in KittyLinux/kpm-packages,
# becomes a normal pacman package, and updates itself with "kpm update". To remove it: sudo pacman -Rs kpm
set -euo pipefail

die() { echo "Stopped: $*" >&2; exit 1; }
command -v pacman >/dev/null || die "this isn't Arch Linux or a distro based on it: there is no pacman."
[[ $EUID -ne 0 ]] || die "run it as your normal user, without sudo. It asks for your password when it needs it."
if pacman -Q kpm &>/dev/null; then echo "kpm is already here: $(pacman -Q kpm). Update it with: kpm update"; exit 0; fi

echo "Getting what kpm needs to build packages (git, python, base-devel)..."
sudo pacman -S --needed git python base-devel

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
curl -fsSL --retry 3 -o "$tmp/kpm" https://raw.githubusercontent.com/KittyLinux/kittylinux/main/packages/kpm/root/usr/bin/kpm ||
    die "couldn't download kpm. Is there internet?"
# kpm installs itself, so it knows its recipe and can update it later
python3 "$tmp/kpm" install --from kpm kpm
echo
# Ready-built community apps, also for plain pacman (pacman -S kpm/NAME)
read -rp "Also turn on the kpm source, so community apps don't need building? It adds our signed repository to /etc/pacman.conf. [Y/n] " answer </dev/tty || answer=n
if [[ -z $answer || $answer == [yY]* ]]; then kpm source add || true; fi
echo
echo "Done. Try: kpm search kitty"
