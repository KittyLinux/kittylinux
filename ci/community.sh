#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 KittyLinux contributors
#
# The kpm source: community recipes (KittyLinux/kpm-packages) as ready-built packages for pacman.
# Used by the "Community packages" workflow in KittyLinux/kittylinux-repo. Recipes are code by
# strangers, so building never happens where the signing key is.
#
#   community.sh expected RECIPES              the package files that the recipes make
#   community.sh build RECIPES HAVE OUT        builds what isn't in the list HAVE, one fresh container each (needs docker)
#   community.sh check RECIPES FOLDER          refuses packages that aren't exactly what their recipe says (no docker, no key)
set -Eeuo pipefail

ci=$(cd "$(dirname "$0")" && pwd)
die() { echo "community: $*" >&2; exit 1; }

# "recipe file" lines, from the .SRCINFO files: nothing is run to find this out
expected() {
    local dir
    for dir in "$1"/packages/*/; do
        dir=${dir%/}
        [[ -f $dir/.SRCINFO && ! -L $dir && ! -L $dir/.SRCINFO ]] || continue
        awk -v dir="${dir##*/}" -F ' = ' '
            { gsub(/^[ \t]+/, "", $1) }
            $1 == "pkgver" { ver = $2 } $1 == "pkgrel" { rel = $2 } $1 == "epoch" { epoch = $2 ":" }
            $1 == "arch" && !named { arch = arch == "" || $2 == "x86_64" ? $2 : arch }
            $1 == "pkgname" { named = 1; names[++n] = $2 }
            END { for (i = 1; i <= n; i++) print dir, names[i] "-" epoch ver "-" rel "-" (arch == "any" ? "any" : "x86_64") ".pkg.tar.zst" }' "$dir/.SRCINFO"
    done | grep -E '^[a-z0-9][a-z0-9._+-]* [a-z0-9@_][a-zA-Z0-9@._+-]*-([0-9]+:)?[A-Za-z0-9._+~]+-[0-9.]+-(any|x86_64)\.pkg\.tar\.zst$' || true
}

build() {
    local recipes have out dir todo pass before
    recipes=$(realpath "$1") have=$(realpath "$2") out=$3
    mkdir -p "$out" && out=$(realpath "$out")
    # GitHub Releases change ":" in file names to ".", so compare them like that
    mapfile -t todo < <(expected "$recipes" | while read -r dir file; do grep -qxF "${file//:/.}" "$have" || echo "$dir"; done | sort -u)
    # Recipes can need each other: try again as long as a round built something new
    for pass in 1 2 3 4; do
        before=${#todo[@]}
        local left=()
        for dir in "${todo[@]}"; do
            echo "::group::$dir (round $pass)"
            if docker run --rm --memory 6g --pids-limit 4096 -v "$recipes/packages/$dir:/recipe:ro" -v "$ci:/ci:ro" -v "$out:/ready:ro" \
                archlinux:base-devel bash /ci/community-build-one.sh >"/tmp/community-$dir.tar" 2>"/tmp/community-$dir.log"; then
                tar -xf "/tmp/community-$dir.tar" -C "$out" --no-same-owner --no-same-permissions --wildcards --no-anchored '*.pkg.tar.zst'
                echo "built"
            else
                tail -n 25 "/tmp/community-$dir.log"
                left+=("$dir")
            fi
            rm -f "/tmp/community-$dir.tar"
            echo "::endgroup::"
        done
        todo=("${left[@]}")
        (( ${#todo[@]} && ${#todo[@]} < before )) || break
    done
    (( ${#todo[@]} == 0 )) || echo "::warning::not built: ${todo[*]}"
}

check() {
    local recipes=$1 folder=$2 file name facts bad=0 list
    list=$(expected "$recipes" | cut -d' ' -f2-)
    for file in "$folder"/*.pkg.tar.zst; do
        [[ -e $file ]] || break
        name=$(basename "$file")
        [[ ! -L $file ]] || { echo "$name is a link"; bad=1; continue; }
        grep -qxF "$name" <<<"$list" || { echo "$name: no recipe makes this"; bad=1; continue; }
        facts=$(bsdtar -xOqf "$file" .PKGINFO) || { echo "$name: can't be read"; bad=1; continue; }
        # The name inside must be the name outside, and it must not push out other packages
        [[ $name == "$(sed -n 's/^pkgname = //p' <<<"$facts")-$(sed -n 's/^pkgver = //p' <<<"$facts")-"* ]] || { echo "$name: has another name inside"; bad=1; }
        ! grep -qE '^(replaces|group) = ' <<<"$facts" || { echo "$name: replaces and groups aren't allowed"; bad=1; }
        ! grep -qE '^pkgname = (kittylinux|linux-kitty|khwd)' <<<"$facts" || { echo "$name: this name is KittyLinux's own"; bad=1; }
    done
    (( bad == 0 )) || die "these packages are not signed"
    echo "Checked $(find "$folder" -name '*.pkg.tar.zst' | wc -l) packages"
}

case ${1:-} in
    expected) expected "${2:?folder with the recipes}" ;;
    build) build "${2:?}" "${3:?}" "${4:?}" ;;
    check) check "${2:?}" "${3:?}" ;;
    *) sed -n '9,12p' "$0" | sed 's/^# \?//' >&2; exit 2 ;;
esac
