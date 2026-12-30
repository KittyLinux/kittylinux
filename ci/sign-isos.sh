#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 KittyLinux contributors
#
# Signs every ISO of the current version in out/ with the KittyLinux Release Key, and checks the result.
# Run it yourself, in your own terminal: it asks for the key's passphrase. ISOs already signed are skipped.
set -euo pipefail
cd "$(dirname "$0")/.."
key=672F51FE57F9F8B97B3B19BA3AEC8F16CA9552C5
version=$(./ci/set-version.sh)
GPG_TTY=$(tty) && export GPG_TTY

shopt -s nullglob
isos=(out/kittylinux-"$version"*-x86_64.iso)
(( ${#isos[@]} )) || { echo "No ISOs of $version in out/. Build them first: ./ci/build-iso.sh NAME" >&2; exit 1; }
for iso in "${isos[@]}"; do
    name=${iso##*/}
    (cd out && sha256sum --check --quiet "$name.sha256") || { echo "$name doesn't match its checksum: not signed" >&2; exit 1; }
    if [[ $iso.sig -nt $iso ]] && gpg --verify "$iso.sig" "$iso" 2>/dev/null; then
        echo "$name: already signed"
        continue
    fi
    echo "Signing $name..."
    gpg --pinentry-mode loopback --yes --local-user "$key" --output "$iso.sig" --detach-sign "$iso"
    gpg --status-fd 1 --verify "$iso.sig" "$iso" 2>/dev/null | grep -q "^\[GNUPG:\] VALIDSIG .*$key" || { echo "$name: the signature is wrong" >&2; exit 1; }
    echo "$name: signed, signature good"
done
echo
echo "All ${#isos[@]} ISOs of $version are signed. Next: ./ci/release-info.py"
