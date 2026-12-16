#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 KittyLinux contributors
#
# Puts the packages that ci/build-packages.sh doesn't build (the kernel and other big ones, see ci/build-separate.sh)
# into out/repo, downloaded from the signed KittyLinux repository. Each one must carry a good
# signature from the key in packages/kittylinux-keyring/kittylinux.asc, or it's left out.
# ci/build-iso.sh runs this after build-packages.sh. Without internet the ISO is built without them
# (the installer then offers Arch's kernels only).
set -Eeuo pipefail

cd "$(dirname "$0")/.."
OUT=${OUT:-$PWD/out/repo}
URL=${KITTY_REPO_URL:-https://github.com/KittyLinux/kittylinux-repo/releases/download/kittylinux}
KEY=packages/kittylinux-keyring/kittylinux.asc
[[ -s $KEY ]] || { echo "fetch-published: no $KEY, skipping" >&2; exit 0; }

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -m700 "$tmp/gnupg"
gpg --homedir "$tmp/gnupg" --batch --quiet --dearmor -o "$tmp/key.gpg" < "$KEY"

added=()
while read -r f; do
    [[ -n $f ]] || continue
    if [[ -s $OUT/$f && -s $OUT/$f.sig ]] && gpgv --keyring "$tmp/key.gpg" "$OUT/$f.sig" "$OUT/$f" 2>/dev/null; then
        echo "==> $f: already here, signature good"; added+=("$OUT/$f"); continue
    fi
    echo "==> Downloading $f"
    if curl -fsSL --retry 3 -o "$tmp/$f" "$URL/$f" && curl -fsL --retry 3 -o "$tmp/$f.sig" "$URL/$f.sig"; then
        if gpgv --keyring "$tmp/key.gpg" "$tmp/$f.sig" "$tmp/$f" 2>/dev/null; then
            mv "$tmp/$f" "$tmp/$f.sig" "$OUT/"
            added+=("$OUT/$f")
            echo "    signature good"
        else
            echo "WARNING: $f has no good signature from the KittyLinux key: left out" >&2
        fi
    else
        echo "WARNING: couldn't download $f (not published yet, or no internet): left out" >&2
    fi
done < <(./ci/expected-packages.sh --separate)

if (( ${#added[@]} )); then
    repo-add --quiet "$OUT/kittylinux.db.tar.zst" "${added[@]}"
    echo "Added ${#added[@]} published package(s) to $OUT"
fi
