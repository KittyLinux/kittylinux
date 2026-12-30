#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 KittyLinux contributors
#
# Uploads the signed ISOs of the current version to the Internet Archive, each on its own page.
# Run it yourself, once "ia configure" has signed you in:
#   sudo pacman -S --needed python-internetarchive
#   ia configure
#   ./ci/upload-archive.sh            or for some of them: ./ci/upload-archive.sh xfce text
#   ./ci/upload-archive.sh --dry-run  only shows what it would upload
# Stopped halfway? Run it again: files that are already there are skipped.
set -euo pipefail
cd "$(dirname "$0")/.."

dry=no
[[ ${1:-} != --dry-run ]] || { dry=yes; shift; }
version=$(./ci/set-version.sh)
all=(xfce text plasma server amd cinema deck nvidia)
(( $# )) || set -- "${all[@]}"

command -v ia >/dev/null || [[ $dry == yes ]] || { echo "Install the upload tool first: sudo pacman -S --needed python-internetarchive" >&2; exit 1; }

[[ $dry == yes ]] || ia configure --check >/dev/null 2>&1 || { echo "Sign in first: ia configure" >&2; exit 1; }

# Everything must be there and signed before the first byte is sent: pages are hard to take back
key=packages/kittylinux-keyring/kittylinux.asc
ring=$(mktemp)
trap 'rm -f "$ring"' EXIT
gpg --dearmor <"$key" >"$ring"
for edition in "$@"; do
    [[ -r iso/editions/$edition.conf ]] || { echo "No edition '$edition'" >&2; exit 2; }
    iso=out/kittylinux-$version-$edition-x86_64.iso
    for file in "$iso" "$iso.sha256" "$iso.sig"; do [[ -s $file ]] || { echo "$file is missing" >&2; exit 1; }; done
    echo "Checking ${iso##*/}..."
    gpgv --quiet --keyring "$ring" "$iso.sig" "$iso" 2>/dev/null || { echo "$iso: the signature is wrong" >&2; exit 1; }
done

n=0
for edition in "$@"; do
    n=$((n + 1))
    page=kittylinux-$version-$edition
    iso=out/$page-x86_64.iso
    # shellcheck disable=SC1090
    name=$(. "iso/editions/$edition.conf" && echo "$EDITION_NAME")
    about="KittyLinux $version, $name ISO, for 64-bit Intel and AMD computers. KittyLinux is a free operating system for games and everyday use, built on Arch Linux. Which version is for you, how to check the file and how to install it: https://kittylinux.github.io/kittylinux/download.html"
    echo
    echo "[$n/$#] $page ($(( $(stat -c %s "$iso") / 1048576 )) MiB)"
    upload=(ia upload "$page" "$iso" "$iso.sha256" "$iso.sig" --checksum --verify --retries 20
        --metadata "mediatype:software" --metadata "collection:open_source_software"
        --metadata "title:KittyLinux $version ($name)" --metadata "creator:KittyLinux"
        --metadata "description:$about"
        --metadata "subject:linux" --metadata "subject:kittylinux" --metadata "subject:arch linux"
        --metadata "subject:iso" --metadata "subject:operating system")
    if [[ $dry == yes ]]; then printf '%q ' "${upload[@]}"; echo; continue; fi
    "${upload[@]}" || { echo "Stopped at $page. Run this again to go on: ./ci/upload-archive.sh" >&2; exit 1; }
done
echo
[[ $dry == yes ]] || echo "All $# uploaded. The Internet Archive needs some minutes to make the torrents."
