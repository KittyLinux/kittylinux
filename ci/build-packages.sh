#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 KittyLinux contributors
#
# Builds every package in packages/ and puts them in a local pacman repository, out/repo/kittylinux.db
# Run as a normal user (makepkg refuses root):   ./ci/build-packages.sh
# ci/build-iso.sh runs this for you. The packages are unsigned: the publish workflow in
# KittyLinux/kittylinux-repo builds them the same way, then signs them (ci/sign-repo.sh, docs/signing.md).
set -Eeuo pipefail

cd "$(dirname "$0")/.."
[[ $EUID -ne 0 ]] || { echo "Run as a normal user, not root (makepkg refuses root)." >&2; exit 1; }
for cmd in makepkg repo-add; do
    command -v "$cmd" >/dev/null || { echo "Missing $cmd: sudo pacman -S --needed pacman" >&2; exit 1; }
done

# One build at a time: two builds would delete each other's files (in out/repo and the staging folder)
STAGE=/tmp/kittylinux-packages
exec 9>"$STAGE.lock"
flock -n 9 || { echo "Another package build is running (lock $STAGE.lock). Wait for it to finish." >&2; exit 1; }

ROOT=$PWD
OUT=${OUT:-$ROOT/out/repo}
mkdir -p "$OUT"
rm -f "$OUT"/*.pkg.tar.zst "$OUT"/kittylinux.{db,files}*

# Every package records how it was built (.BUILDINFO): the build folder and the packages installed
# on the build machine. Build from a neutral folder, with fixed makepkg settings and an empty
# package list, so nothing about the builder's computer ends up in the packages or the ISO.
# (Phase 3 builds them in a clean Arch container on GitHub instead.)
rm -rf "$STAGE"
mkdir -p "$STAGE/.pacman/local" "$STAGE/.src"
echo 9 > "$STAGE/.pacman/local/ALPM_DB_VERSION"
printf '#!/bin/sh\nexec pacman --dbpath %s "$@"\n' "$STAGE/.pacman" > "$STAGE/.pacman-empty"
chmod +x "$STAGE/.pacman-empty"
cp -a packages/. "$STAGE/"
trap 'rm -rf "$STAGE"' EXIT

export PKGDEST=$OUT SRCDEST=$STAGE/.src BUILDDIR=$STAGE/.build PACMAN=$STAGE/.pacman-empty
export PACKAGER="KittyLinux contributors <https://github.com/KittyLinux>"
export SOURCE_DATE_EPOCH=${SOURCE_DATE_EPOCH:-$(git log -1 --format=%ct 2>/dev/null || date +%s)}

for pkgbuild in "$STAGE"/*/PKGBUILD; do
    dir=$(dirname "$pkgbuild")
    if [[ $(basename "$dir") == kittylinux-keyring && ! -s $dir/kittylinux.asc ]]; then
        echo "==> Skipping kittylinux-keyring: no public key yet (packages/kittylinux-keyring/kittylinux.asc, see docs/signing.md)"
        continue
    fi
    if grep -q '^# kittylinux-ci: build-separately' "$pkgbuild"; then
        echo "==> Skipping $(basename "$dir"): built separately on GitHub (ci/build-separate.sh)"
        continue
    fi
    echo "==> Building $(basename "$dir")"
    # --nodeps: these packages hold files and dependency lists only, nothing to compile
    (cd "$dir" && makepkg --config "$ROOT/ci/makepkg.conf" --force --nodeps --noconfirm --cleanbuild --clean >/dev/null)
done

repo-add --quiet --new --remove "$OUT/kittylinux.db.tar.zst" "$OUT"/*.pkg.tar.zst
echo
echo "Built $(ls "$OUT"/*.pkg.tar.zst | wc -l) packages into $OUT:"
for f in "$OUT"/*.pkg.tar.zst; do basename "$f"; done

echo
./ci/sweep-names.sh "$OUT"
