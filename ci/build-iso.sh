#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 KittyLinux contributors
#
# Builds the KittyLinux live ISO into ./out. Run from the repo root on an Arch-based system:
#   sudo pacman -S --needed archiso
#   sudo ./ci/build-iso.sh
set -Eeuo pipefail

cd "$(dirname "$0")/.."
[[ $EUID -eq 0 ]] || { echo "Run as root: sudo $0" >&2; exit 1; }
command -v mkarchiso >/dev/null || { echo "Install archiso first: sudo pacman -S --needed archiso" >&2; exit 1; }

# Work folder on disk, not /tmp: /tmp is RAM on Arch and the build needs several GB
WORK=${WORK:-$PWD/work}
rm -rf "$WORK"
# Replace an ISO built earlier today (same file name)
rm -f out/kittylinux-"$(date +%Y.%m.%d)"-x86_64.iso*
mkarchiso -v -w "$WORK" -o ./out ./iso
rm -rf "$WORK"

iso=$(ls -t out/kittylinux-*.iso | head -n1)
(cd out && sha256sum "$(basename "$iso")" > "$(basename "$iso").sha256")
[[ -n ${SUDO_USER:-} ]] && chown -R "$SUDO_USER": out
echo
echo "Built $iso"
echo "Test it in a VM:  run_archiso -u -i $iso"
