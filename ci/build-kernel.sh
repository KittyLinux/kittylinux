#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 KittyLinux contributors
#
# Builds a package that's too big for ci/build-packages.sh (the kernel, packages/linux-kitty) in a
# fresh Arch Linux container. Takes 1 to 2 hours and about 30 GB of disk. The publish workflow in
# KittyLinux/kittylinux-repo runs it like this:
#
#   docker run --rm -v "$PWD:/src" -v /mnt/kbuild:/build archlinux:base-devel /src/ci/build-kernel.sh linux-kitty
#
# The packages end up in /build/out (unsigned: ci/sign-repo.sh signs them with the rest).
set -Eeuo pipefail

PKG=${1:-linux-kitty}
SRC=$(cd "$(dirname "$0")/.." && pwd)
BUILD=${BUILD:-/build}
die() { echo "build-kernel: $*" >&2; exit 1; }

[[ $EUID -eq 0 ]] || die "run as root inside a throwaway Arch container (see the top of this file)"
[[ -f $SRC/packages/$PKG/PKGBUILD ]] || die "no packages/$PKG/PKGBUILD"

pacman -Syu --noconfirm --needed base-devel
# shellcheck disable=SC1090,SC2154
mapfile -t deps < <(source "$SRC/packages/$PKG/PKGBUILD" && printf '%s\n' "${makedepends[@]}")
pacman -S --noconfirm --needed "${deps[@]}"

id builder >/dev/null 2>&1 || useradd -m builder
mkdir -p "$BUILD"/{work,out,srcdest}
rm -rf "$BUILD/pkg"
cp -a "$SRC/packages/$PKG" "$BUILD/pkg"
chown -R builder: "$BUILD"

# The kernel maintainers' signing keys (the PKGBUILD's validpgpkeys), from kernel.org's key directory
su builder -c "gpg --batch --quiet --auto-key-locate clear,wkd --locate-keys torvalds@kernel.org gregkh@kernel.org"

su builder -c "cd '$BUILD/pkg' && \
    PKGDEST='$BUILD/out' SRCDEST='$BUILD/srcdest' BUILDDIR='$BUILD/work' \
    PACKAGER='KittyLinux contributors <https://github.com/KittyLinux>' \
    SOURCE_DATE_EPOCH='${SOURCE_DATE_EPOCH:-$(date +%s)}' \
    makepkg --config '$SRC/ci/makepkg.conf' --noconfirm --cleanbuild"

echo
echo "Built:"
ls -la "$BUILD/out"
"$SRC/ci/sweep-names.sh" "$BUILD/out"
