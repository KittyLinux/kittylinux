#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 KittyLinux contributors
#
# Prints the file name of every package that ci/build-packages.sh would build right now, like
# khwd-0.2.0-2-any.pkg.tar.zst. The publish workflow compares this with what's published, so it
# only rebuilds and re-signs when a package's version changed. Change a package: raise its pkgrel.
set -Eeuo pipefail
cd "$(dirname "$0")/.."
for pkgbuild in packages/*/PKGBUILD; do
    dir=$(dirname "$pkgbuild")
    [[ $(basename "$dir") == kittylinux-keyring && ! -s $dir/kittylinux.asc ]] && continue
    # shellcheck disable=SC1090,SC2154
    ( source "$pkgbuild"; for a in "${arch[@]}"; do echo "$pkgname-$pkgver-$pkgrel-$a.pkg.tar.zst"; done )
done | sort
