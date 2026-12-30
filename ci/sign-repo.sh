#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 KittyLinux contributors
#
# Signs the packages that ci/build-packages.sh built, rebuilds the repository database with their
# signatures, signs the database, checks every signature, and puts the files to upload in out/publish/.
# Used by the publish workflow in KittyLinux/kittylinux-repo (docs/signing.md).
#
#   KITTY_SIGNING_KEY=<armored private key> [KITTY_SIGNING_PASSPHRASE=...] ./ci/sign-repo.sh
#
# It refuses to sign unless the private key matches packages/kittylinux-keyring/kittylinux.asc, the
# public key that installed systems trust.
set -Eeuo pipefail

cd "$(dirname "$0")/.."
REPO=${REPO:-$PWD/out/repo}
PUBLISH=${PUBLISH:-$PWD/out/publish}
PUBKEY=packages/kittylinux-keyring/kittylinux.asc
NAME=${NAME:-kittylinux}     # or kpm: the community packages (ci/community.sh)

die() { echo "sign-repo: $*" >&2; exit 1; }
[[ -n ${KITTY_SIGNING_KEY:-} ]] || die "KITTY_SIGNING_KEY is empty (the armored private signing key)"
[[ -s $PUBKEY ]] || die "$PUBKEY is missing: add the public key first (docs/signing.md)"
compgen -G "$REPO/*.pkg.tar.zst" >/dev/null || die "no packages in $REPO: run ci/build-packages.sh first"

GNUPGHOME=$(mktemp -d)
export GNUPGHOME
trap 'gpgconf --kill gpg-agent 2>/dev/null || true; rm -rf "$GNUPGHOME"' EXIT
chmod 700 "$GNUPGHOME"
gpg --batch --quiet --import <<<"$KITTY_SIGNING_KEY" 2>/dev/null || die "could not import KITTY_SIGNING_KEY"

primary_fprs() { gpg --batch --with-colons "$@" | awk -F: '$1 == "fpr" && (prev == "pub" || prev == "sec") { print $10 } { prev = $1 }'; }
SIGNER=$(primary_fprs --list-secret-keys | head -n1)
[[ -n $SIGNER ]] || die "KITTY_SIGNING_KEY holds no private key"
primary_fprs --show-keys "$PUBKEY" | grep -qx "$SIGNER" \
    || die "the private key ($SIGNER) is not the key in $PUBKEY: refusing to sign"
echo "Signing with $SIGNER"

sign() {
    local args=(--batch --yes --no-armor --detach-sign --local-user "$SIGNER" --output "$1.sig")
    if [[ -n ${KITTY_SIGNING_PASSPHRASE:-} ]]; then
        gpg "${args[@]}" --pinentry-mode loopback --passphrase-fd 3 "$1" 3<<<"$KITTY_SIGNING_PASSPHRASE"
    else
        gpg "${args[@]}" "$1"
    fi
}

# 1. Packages. repo-add then puts each signature into the database, which pacman checks.
for pkg in "$REPO"/*.pkg.tar.zst; do sign "$pkg"; done
rm -f "$REPO/$NAME".{db,files}*
repo-add --quiet --include-sigs "$REPO/$NAME.db.tar.zst" "$REPO"/*.pkg.tar.zst

# 2. The database and file list. GitHub Releases can't hold symlinks, so they're uploaded as real files
#    named like the symlinks (kittylinux.db, kittylinux.files).
rm -rf "$PUBLISH"
mkdir -p "$PUBLISH"
cp "$REPO"/*.pkg.tar.zst "$REPO"/*.pkg.tar.zst.sig "$PUBLISH/"
cp "$REPO/$NAME.db.tar.zst" "$PUBLISH/$NAME.db"
cp "$REPO/$NAME.files.tar.zst" "$PUBLISH/$NAME.files"
sign "$PUBLISH/$NAME.db"
sign "$PUBLISH/$NAME.files"

# 3. Check every signature against the public key only, the way pacman will
KEYRING=$GNUPGHOME/public.gpg
gpg --batch --quiet --dearmor --output "$KEYRING" "$PUBKEY"
n=0
for sig in "$PUBLISH"/*.sig; do
    gpgv --quiet --keyring "$KEYRING" "$sig" "${sig%.sig}" 2>/dev/null || die "bad signature: $(basename "$sig")"
    n=$((n + 1))
done
grep -q "%PGPSIG%" <(tar -xOf "$PUBLISH/$NAME.db" --wildcards '*/desc') || die "the database has no package signatures"
echo "Signed and checked $n files in $PUBLISH"
