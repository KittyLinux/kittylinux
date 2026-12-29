#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 KittyLinux contributors
#
# Sets the KittyLinux version: a001 = Alpha 1, b001 = Beta 1, r001 = Release 1.
#   ./ci/set-version.sh          show the version
#   ./ci/set-version.sh b002     set it (then commit and push: kitty-update brings it to everyone)
# The version lives in the kittylinux-branding package, in os-release. The ISO is named after it.
set -Eeuo pipefail
cd "$(dirname "$0")/.."

dir=packages/kittylinux-branding
files=$dir/root/usr/share/kittylinux
current=$(sed -n 's/^VERSION_ID=//p' "$files/os-release")
[[ $# -gt 0 ]] || { echo "$current"; exit 0; }

new=$1
[[ $new =~ ^[abr][0-9]{3}$ && $new != ?000 ]] ||
    { echo "'$new' isn't a version. Use a, b or r and three digits, like b002." >&2; exit 2; }
# a < b < r, so plain text order is also the order of the versions
[[ $new > $current ]] || { echo "$new isn't newer than $current." >&2; exit 1; }

case $new in a*) stage=Alpha ;; b*) stage=Beta ;; r*) stage=Release ;; esac
name="$stage $((10#${new:1}))"
sed -i -e "s/^PRETTY_NAME=.*/PRETTY_NAME=\"KittyLinux $new\"/" -e "s/^VERSION=.*/VERSION=\"$new ($name)\"/" \
    -e "s/^VERSION_ID=.*/VERSION_ID=$new/" "$files/os-release"
sed -i -e "s/^DISTRIB_RELEASE=.*/DISTRIB_RELEASE=\"$new\"/" \
    -e "s/^DISTRIB_DESCRIPTION=.*/DISTRIB_DESCRIPTION=\"KittyLinux $new\"/" "$files/lsb-release"
# A new package version, so it's built, signed and published
rel=$(sed -n 's/^pkgrel=//p' "$dir/PKGBUILD")
sed -i "s/^pkgrel=.*/pkgrel=$((rel + 1))/" "$dir/PKGBUILD"
echo "KittyLinux $current -> $new ($name), kittylinux-branding pkgrel $((rel + 1))"
