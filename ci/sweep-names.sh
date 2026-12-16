#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 KittyLinux contributors
#
# Name sweep (spec section 5.7): no upstream distribution name may show up in what KittyLinux
# ships. Checks every built package (file names, contents, package info) and the ISO's live files.
# Allowed by the licences: LICENSE/COPYING files and /usr/share/doc/kittylinux/CREDITS.
#   ./ci/sweep-names.sh [out/repo]
set -Eeuo pipefail

cd "$(dirname "$0")/.."
REPO=${1:-out/repo}
PATTERN='cachy'
allowed() { [[ $1 =~ (^|/)(LICENSE|COPYING)[^/]*$ || $1 == usr/share/doc/kittylinux/CREDITS ]]; }

hits=0
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

check_tree() {   # $1 = label, $2 = folder
    local f rel
    while IFS= read -r -d '' f; do
        rel=${f#"$2"/}
        allowed "$rel" && continue
        if [[ $rel =~ $PATTERN ]] || grep -qiI "$PATTERN" "$f" 2>/dev/null; then
            echo "  $1: $rel"
            hits=$(( hits + 1 ))
        fi
    done < <(find "$2" \( -type f -o -type l \) -print0)
}
shopt -s nocasematch

for pkg in "$REPO"/*.pkg.tar.zst; do
    [[ -e $pkg ]] || { echo "No packages in $REPO: run ci/build-packages.sh first" >&2; exit 1; }
    name=$(basename "$pkg" .pkg.tar.zst)
    mkdir -p "$tmp/$name"
    bsdtar -xf "$pkg" -C "$tmp/$name"
    check_tree "$name" "$tmp/$name"
done
check_tree "iso" iso/airootfs

if (( hits )); then
    echo "Name sweep failed: $hits file(s) mention '$PATTERN' (see above)." >&2
    exit 1
fi
echo "Name sweep passed: no '$PATTERN' in $(ls "$REPO"/*.pkg.tar.zst | wc -l) packages or the live ISO files."
