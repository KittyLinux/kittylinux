#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 KittyLinux contributors
# shellcheck disable=SC2034

iso_name="kittylinux"
iso_label="KITTY_$(date --date="@${SOURCE_DATE_EPOCH:-$(date +%s)}" +%Y%m)"
iso_publisher="KittyLinux <https://github.com/KittyLinux/kittylinux>"
iso_application="KittyLinux Live/Install"
# The KittyLinux version (b001), given by ci/build-iso.sh; the date when mkarchiso is run by hand
iso_version="${KITTY_VERSION:-$(date --date="@${SOURCE_DATE_EPOCH:-$(date +%s)}" +%Y.%m.%d)}"
install_dir="kitty"
buildmodes=('iso')
bootmodes=('bios.syslinux'
           'uefi.systemd-boot')
pacman_conf="pacman.conf"
airootfs_image_type="squashfs"
airootfs_image_tool_options=('-comp' 'zstd' '-Xcompression-level' '22' '-b' '1M')
file_permissions=(
  ["/etc/shadow"]="0:0:400"
  ["/root"]="0:0:750"
  ["/root/.automated_script.sh"]="0:0:755"
  ["/root/.gnupg"]="0:0:700"
  ["/usr/local/bin/choose-mirror"]="0:0:755"
  ["/usr/local/bin/kitty-check"]="0:0:755"
  ["/usr/local/bin/kitty-handbook"]="0:0:755"
  ["/usr/local/bin/livecd-sound"]="0:0:755"
  ["/etc/gshadow"]="0:0:400"
  ["/etc/polkit-1/rules.d"]="0:102:750"
  ["/etc/sudoers.d"]="0:0:750"
  ["/usr/local/bin/kitty-installer"]="0:0:755"
  ["/usr/local/bin/kitty-live-session"]="0:0:755"
  ["/usr/local/bin/kitty-wifi"]="0:0:755"
  ["/usr/local/bin/startinstallbn"]="0:0:755"
)
