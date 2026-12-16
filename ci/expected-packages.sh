#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 KittyLinux contributors
#
# Prints the file name of every package that ci/build-packages.sh would build right now, like
# khwd-0.2.0-2-any.pkg.tar.zst. The publish workflow compares this with what's published, so it
# only rebuilds and re-signs when a package's version changed. Change a package: raise its pkgrel.
#   ./ci/expected-packages.sh             every package
#   ./ci/expected-packages.sh --separate  only the ones ci/build-separate.sh builds (kernel and other big ones)
#   ./ci/expected-packages.sh --separate-dirs   the same, as "folder file" lines
set -Eeuo pipefail
cd "$(dirname "$0")/.."
only_separate=0 with_dir=0
[[ ${1:-} == --separate || ${1:-} == --separate-dirs ]] && only_separate=1
[[ ${1:-} == --separate-dirs ]] && with_dir=1
for pkgbuild in packages/*/PKGBUILD; do
    dir=$(dirname "$pkgbuild")
    [[ $(basename "$dir") == kittylinux-keyring && ! -s $dir/kittylinux.asc ]] && continue
    if (( only_separate )) && ! grep -q '^# kittylinux-ci: build-separately' "$pkgbuild"; then continue; fi
    # shellcheck disable=SC1090,SC2154
    ( source "$pkgbuild"
      for n in "${pkgname[@]}"; do for a in "${arch[@]}"; do
          (( with_dir )) && printf '%s ' "$(basename "$dir")"
          echo "$n-$pkgver-$pkgrel-$a.pkg.tar.zst"
      done; done )
done | sort
