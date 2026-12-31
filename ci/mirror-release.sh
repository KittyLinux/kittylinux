#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 KittyLinux contributors
#
# Copies one ISO from the Internet Archive to the draft release on GitHub, as a backup. The "Mirror a release"
# workflow runs it on GitHub's computers, so nobody has to upload the ISOs twice.
#   ./ci/mirror-release.sh b002 xfce            DRY=1 shows the upload without doing it
set -euo pipefail
cd "$(dirname "$0")/.."
version=${1:?version, like b002} edition=${2:?edition, like xfce}
[[ $version =~ ^[abr][0-9]{3}$ && $edition =~ ^[a-z]+$ ]] || { echo "Usage: mirror-release.sh b002 xfce" >&2; exit 2; }
page=kittylinux-$version-$edition iso=$page-x86_64.iso
base=${ARCHIVE:-https://archive.org/download}/$page
work=$(mktemp -d "${TMPDIR:-/tmp}/mirror.XXXXXX")
trap 'rm -rf "$work"' EXIT

for file in "$iso.sha256" "$iso.sig" "$iso"; do
    echo "Getting $file"
    curl -fL --silent --show-error --retry 20 --retry-delay 15 --retry-all-errors -C - -o "$work/$file" "$base/$file"
done
# Only what we signed ourselves gets into a release
gpg --dearmor <packages/kittylinux-keyring/kittylinux.asc >"$work/key.gpg"
(cd "$work" && sha256sum --check "$iso.sha256" && gpgv --keyring ./key.gpg "$iso.sig" "$iso")

cd "$work"
files=("$iso.sha256" "$iso.sig")
if (( $(stat -c %s "$iso") < 2147483648 )); then
    files+=("$iso")
else
    # GitHub takes less than 2 GiB per file. The same parts as ci/release-info.py makes
    split --bytes 1900M --numeric-suffixes=1 --suffix-length=3 "$iso" "$iso."
    rm "$iso"
    files+=("$iso".0*)
fi
if [[ -n ${DRY:-} ]]; then printf 'would upload %s\n' "${files[@]}"; exit; fi
gh release upload "iso-$version" -R "${GITHUB_REPOSITORY:-KittyLinux/kittylinux}" --clobber "${files[@]}"
