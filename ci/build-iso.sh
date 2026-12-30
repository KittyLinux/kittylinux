#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 KittyLinux contributors
#
# Builds the KittyLinux live ISO into ./out. Run from the repo root on an Arch-based system:
#   sudo pacman -S --needed archiso
#   ./ci/build-iso.sh            the standard ISO, with every desktop
#   ./ci/build-iso.sh deck       an edition from iso/editions/ (deck, nvidia, amd, cinema, server, ...)
# No root needed (tested with archiso 92). With sudo it works too, and then uses pacman's own package cache.
set -Eeuo pipefail

cd "$(dirname "$0")/.."
EDITION=${1:-}
[[ -z $EDITION || ( $EDITION =~ ^[a-z]+$ && -r iso/editions/$EDITION.conf ) ]] || {
    echo "No edition '$EDITION'. There are: $(cd iso/editions && printf '%s ' ./*.conf | sed 's/\.conf//g; s|\./||g')" >&2; exit 2; }
command -v mkarchiso >/dev/null || { echo "Install archiso first: sudo pacman -S --needed archiso" >&2; exit 1; }

if [[ $EUID -eq 0 ]]; then
    [[ -n ${SUDO_USER:-} && $SUDO_USER != root ]] \
        || { echo "Run it as your normal user (the packages are built as that user)." >&2; exit 1; }
    as_user() { sudo -u "$SUDO_USER" "$@"; }
    remove() { rm -rf -- "$@"; }
else
    grep -q "^$(id -un):" /etc/subuid /etc/subgid 2>/dev/null \
        || { echo "Your user has no entry in /etc/subuid and /etc/subgid. Use: sudo $0" >&2; exit 1; }
    as_user() { "$@"; }
    # The live system's files belong to other user numbers there
    remove() { unshare --map-auto --map-root-user rm -rf -- "$@"; }
fi

# One ISO build at a time: two would share ./work and ./work-profile
# out/ belongs to the user: build-packages.sh and fetch-published.sh run as them and write into it
mkdir -p out
[[ $EUID -ne 0 ]] || chown "$SUDO_USER": out
exec 9>out/.build-iso.lock
flock -n 9 || { echo "Another ISO build is running. Wait for it to finish." >&2; exit 1; }

# 1. KittyLinux packages (spec 5), as a local repository in out/repo
as_user ./ci/build-packages.sh
# ...plus the kernel, which GitHub builds: downloaded from the signed repository and checked
as_user ./ci/fetch-published.sh
REPO=$PWD/out/repo
# For testing: add your own builds of the big packages (unsigned) with LOCAL_PACKAGES=folder
if [[ -n ${LOCAL_PACKAGES:-} ]]; then
    echo "WARNING: adding unsigned packages from $LOCAL_PACKAGES. Don't publish this ISO." >&2
    as_user cp "$LOCAL_PACKAGES"/*.pkg.tar.zst "$REPO/"
    as_user repo-add --quiet "$REPO/kittylinux.db.tar.zst" "$LOCAL_PACKAGES"/*.pkg.tar.zst
fi
[[ $EDITION == server ]] || compgen -G "$REPO/calamares-[0-9]*.pkg.tar.zst" >/dev/null \
    || { echo "No calamares package in $REPO (is it published yet, and is there internet?)" >&2; exit 1; }

# The live system installs kittylinux-branding, so iso/airootfs must not hold its files too
# (pacman would stop with "exists in filesystem")
clash=$(cd packages/kittylinux-branding/root && find . \( -type f -o -type l \) -printf '%P\n' \
    | while read -r f; do if [[ -e ../../../iso/airootfs/$f || -L ../../../iso/airootfs/$f ]]; then echo "iso/airootfs/$f"; fi; done)
[[ -z $clash ]] || { printf 'These files are in kittylinux-branding, remove them from iso/airootfs:\n%s\n' "$clash" >&2; exit 1; }

# 2. A copy of the ISO profile with the packages added:
#    - the live system installs them from out/repo while it's built
#    - /opt/kittylinux/repo on the ISO lets startinstallbn install them on the new system
#    (Installed systems then update from the signed online repository.)
PROFILE=$PWD/work-profile
rm -rf "$PROFILE"
cp -a iso "$PROFILE"
[[ -z $EDITION ]] || ./ci/apply-edition.sh "$PROFILE" "$EDITION"
rm -rf "$PROFILE/editions"
mkdir -p "$PROFILE/airootfs/opt/kittylinux/repo"
cp -a "$REPO"/. "$PROFILE/airootfs/opt/kittylinux/repo/"
# The KittyLinux Handbook (advanced and extreme installs: kitty-handbook, kitty-check)
mkdir -p "$PROFILE/airootfs/usr/share/doc/kittylinux/handbook"
cp docs/handbook/*.md "$PROFILE/airootfs/usr/share/doc/kittylinux/handbook/"
# The Wi-Fi window, the same one as in the kittylinux-tools package
install -Dm755 packages/kittylinux-tools/root/usr/bin/kitty-wifi "$PROFILE/airootfs/usr/local/bin/kitty-wifi"
# SigLevel Never: fetch-published.sh has just checked the signed packages (linux-kitty, the Limine
# tools) with gpgv against kittylinux.asc, and this computer's pacman keyring may not have that key.
# The packages built above are unsigned. This pacman.conf is only used to build the ISO.
sed -i "0,/^\[core\]/s##[kittylinux]\\nSigLevel = Never\\nServer = file://$REPO\\n\\n[core]#" \
    "$PROFILE/pacman.conf"
# Without root, pacman's own cache can't be written: keep the downloads in out/cache
if [[ $EUID -ne 0 ]]; then
    mkdir -p out/cache
    sed -i "0,/^\[options\]/s##[options]\nCacheDir = $PWD/out/cache/#" "$PROFILE/pacman.conf"
fi
# The live system starts linux-kitty. Without it (fetch-published.sh couldn't download it), fall
# back to Arch's linux kernel, so the ISO still builds.
if ! compgen -G "$REPO/linux-kitty-[0-9]*.pkg.tar.zst" >/dev/null; then
    echo "WARNING: no linux-kitty in $REPO: the live system starts Arch's linux kernel instead" >&2
    sed -i 's/^linux-kitty$/linux/' "$PROFILE/packages.x86_64"
    sed -i 's|vmlinuz-linux-kitty|vmlinuz-linux|; s|initramfs-linux-kitty\.img|initramfs-linux.img|' \
        "$PROFILE"/efiboot/loader/entries/*.conf "$PROFILE"/syslinux/*.cfg
fi

# KittyLinux packages are rebuilt for every ISO, with the same file names but different bytes.
# mkarchiso uses this computer's pacman cache, and an older copy there fails the checksum
# ("is corrupted"): remove cached copies that differ from the ones just built.
cache=$(pacman-conf -c "$PROFILE/pacman.conf" CacheDir | head -n1)
for pkg in "$REPO"/*.pkg.tar.zst; do
    cached="${cache%/}/$(basename "$pkg")"
    if [[ -e $cached ]] && ! cmp -s "$pkg" "$cached"; then
        rm -f "$cached" "$cached.sig"
    fi
done

# Work folder on disk, not /tmp: /tmp is RAM on Arch and the build needs several GB
WORK=${WORK:-$PWD/work}
remove "$WORK"
# The version names the ISO (kittylinux-b001-x86_64.iso). An earlier build of the same version is replaced.
KITTY_VERSION=$(./ci/set-version.sh)
[[ -n $KITTY_VERSION ]] || { echo "No version in kittylinux-branding's os-release" >&2; exit 1; }
KITTY_VERSION+=${EDITION:+-$EDITION}
export KITTY_VERSION
rm -f out/kittylinux-"$KITTY_VERSION"-x86_64.iso*
mkarchiso -v -w "$WORK" -o ./out "$PROFILE"
remove "$WORK" "$PROFILE"

iso=$(ls -t out/kittylinux-*.iso | head -n1)
(cd out && sha256sum "$(basename "$iso")" > "$(basename "$iso").sha256")
[[ $EUID -ne 0 ]] || chown -R "$SUDO_USER": out
echo
echo "Built $iso ($(( $(stat -c %s "$iso") / 1048576 )) MiB)"
if (( $(stat -c %s "$iso") >= 2147483648 )); then
    echo "Too big for GitHub (less than 2048 MiB per file): publish this one on the Internet Archive only."
fi
echo "Test it in a VM:  run_archiso -u -i $iso"
