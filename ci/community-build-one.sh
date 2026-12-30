#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 KittyLinux contributors
#
# Builds one community recipe inside a throwaway container (ci/community.sh starts it).
#   /recipe   the recipe, read-only        /ready   community packages built before, read-only
# The packages go to stdout as a tar file, everything else to stderr.
set -Eeuo pipefail
exec 3>&1 1>&2

useradd -m builder
echo 'builder ALL=(root) NOPASSWD: /usr/bin/pacman' >/etc/sudoers.d/builder
if compgen -G "/ready/*.pkg.tar.zst" >/dev/null; then
    # Recipes that need other recipes
    mkdir -p /srv/ready && cp /ready/*.pkg.tar.zst /srv/ready/
    repo-add -q /srv/ready/ready.db.tar.zst /srv/ready/*.pkg.tar.zst
    printf '\n[ready]\nSigLevel = Optional TrustAll\nServer = file:///srv/ready\n' >>/etc/pacman.conf
fi
pacman -Syu --noconfirm --needed git
cp -r /recipe /home/builder/recipe
mkdir /home/builder/out
chown -R builder: /home/builder
su builder -c "cd ~/recipe && PKGDEST=~/out PACKAGER='KittyLinux community <https://github.com/KittyLinux/kpm-packages>' \
    PKGEXT=.pkg.tar.zst OPTIONS='strip docs !libtool !staticlibs emptydirs zipman purge !debug lto' makepkg --syncdeps --noconfirm --noprogressbar"
tar -C /home/builder/out -cf - . >&3
