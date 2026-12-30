#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 KittyLinux contributors
#
# Turns a copy of the ISO profile into one edition (iso/editions/README.md):
#   ./ci/apply-edition.sh PROFILE NAME      ci/build-iso.sh runs this
set -Eeuo pipefail

root=$(cd "$(dirname "$0")/.." && pwd)
profile=${1:?profile folder} name=${2:?edition name}
file=$root/iso/editions/$name.conf
[[ $name =~ ^[a-z]+$ && -r $file ]] || {
    echo "No edition '$name'. There are: $(cd "$root/iso/editions" && printf '%s ' *.conf | sed 's/\.conf//g')" >&2; exit 2; }

EDITION_LIVE="xfce plasma" EDITION_LIVE_PACKAGES=() EDITION_ASK_DESKTOP=yes EDITION_KERNEL=linux-kitty
# shellcheck disable=SC1090
source "$file"
rm -rf "$profile/editions"
install -Dm644 "$file" "$profile/airootfs/etc/kittylinux/edition"
list=$profile/packages.x86_64
entries=$profile/efiboot/loader

drop() { local p; for p in "$@"; do sed -i "/^$p\$/d" "$list"; done; }
drop_desktop() { # NAME LABEL: takes a live desktop out of both boot menus
    rm -f "$entries"/entries/00-[0-9]-live-"$1".conf
    # one LABEL block in the BIOS menu: from its LABEL line to the next one
    sed -i "/^LABEL $2\$/,/^LABEL /{/^LABEL $2\$/d;/^LABEL /!d}" "$profile/syslinux/archiso_sys-linux.cfg"
}

if [[ " $EDITION_LIVE " != *" plasma "* ]]; then
    drop_desktop plasma kittyplasma
    drop plasma-desktop plasma-nm plasma-pa plasma-workspace konsole kscreen dolphin
fi
if [[ " $EDITION_LIVE " != *" xfce "* ]]; then
    drop_desktop xfce kittyxfce
    drop xfce4 xfce4-power-manager xfce4-pulseaudio-plugin xfce4-terminal network-manager-applet
fi
if [[ -z $EDITION_LIVE ]]; then
    drop calamares kitty mesa pavucontrol pipewire pipewire-jack pipewire-pulse qt6-multimedia-ffmpeg \
        ttf-dejavu python-gobject wireplumber xf86-input-libinput xorg-server xorg-setxkbmap xorg-xhost xorg-xinit
    rm -rf "$profile/airootfs/etc/calamares" "$profile/airootfs/usr/share/kittylinux/calamares" \
        "$profile"/airootfs/usr/share/applications/kitty-{installer,wifi}.desktop
    default=01-archiso-linux.conf label=kitty
else
    first=${EDITION_LIVE%% *}
    default=$(cd "$entries/entries" && ls 00-?-live-"$first".conf) label=kitty$first
    modules=$profile/airootfs/etc/calamares/modules
    sed -i "s/^default: .*/default: $EDITION_DESKTOP/" "$modules/desktop.conf"
    sed -i "s/^default: .*/default: $EDITION_KERNEL/" "$modules/kernel.conf"
    if [[ $EDITION_ASK_DESKTOP == no ]]; then
        # kittyinstall then takes the desktop from the edition file
        sed -i '/^  - packagechooser@desktop$/d; /^- { id: desktop,/d' "$profile/airootfs/etc/calamares/settings.conf"
    fi
fi
sed -i "s/^default .*/default $default/" "$entries/loader.conf"
sed -i "s/^DEFAULT .*/DEFAULT $label/" "$profile/syslinux/archiso_sys.cfg"
# Names in the boot menus. With one live desktop its name says nothing new, so that part goes.
if [[ -n $EDITION_LIVE && $EDITION_LIVE != *" "* ]]; then
    sed -i "s/^\(title  *KittyLinux\) with .*/\1 $EDITION_NAME: try it and install/" "$entries"/entries/00-*.conf
    sed -i "s/^\(MENU LABEL KittyLinux\) with .*/\1 $EDITION_NAME: ^try it and install/" "$profile/syslinux/archiso_sys-linux.cfg"
fi
if [[ -z $EDITION_LIVE ]]; then   # only text mode: no need to say what it isn't
    sed -i "s/^\(title  *KittyLinux\) text mode .*/\1 $EDITION_NAME: terminal and text installer/" "$entries"/entries/01-archiso-linux.conf
    sed -i "s/^\(MENU LABEL KittyLinux\) \^text mode .*/\1 $EDITION_NAME: ^terminal and text installer/" "$profile/syslinux/archiso_sys-linux.cfg"
fi
sed -i "s/^\(title  *KittyLinux\) \(text\|(with\)/\1 $EDITION_NAME, \2/; s/, (with screen reader, UEFI)/ (with screen reader, UEFI)/" "$entries"/entries/0[12]*.conf
sed -i "s/^\(MENU LABEL KittyLinux\) \^text/\1 $EDITION_NAME, te^xt/; s/^\(MENU LABEL KittyLinux\) (with/\1 $EDITION_NAME (with/" "$profile/syslinux/archiso_sys-linux.cfg"
(( ${#EDITION_LIVE_PACKAGES[@]} )) && printf '%s\n' "# Edition: $name" "${EDITION_LIVE_PACKAGES[@]}" >>"$list"
echo "Edition: KittyLinux $EDITION_NAME"
