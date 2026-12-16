#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 KittyLinux contributors
# shellcheck disable=SC2034

iso_name="kittylinux"
iso_label="KITTY_$(date --date="@${SOURCE_DATE_EPOCH:-$(date +%s)}" +%Y%m)"
iso_publisher="KittyLinux <https://github.com/KittyLinux/kittylinux>"
iso_application="KittyLinux Live/Install"
iso_version="$(date --date="@${SOURCE_DATE_EPOCH:-$(date +%s)}" +%Y.%m.%d)"
install_dir="kitty"
buildmodes=('iso')
bootmodes=('bios.syslinux'
           'uefi.systemd-boot')
pacman_conf="pacman.conf"
airootfs_image_type="squashfs"
airootfs_image_tool_options=('-comp' 'zstd' '-Xcompression-level' '19' '-b' '1M')
file_permissions=(
  ["/etc/shadow"]="0:0:400"
  ["/root"]="0:0:750"
  ["/root/.automated_script.sh"]="0:0:755"
  ["/root/.gnupg"]="0:0:700"
  ["/usr/local/bin/choose-mirror"]="0:0:755"
  ["/usr/local/bin/livecd-sound"]="0:0:755"
  ["/usr/local/bin/startinstallbn"]="0:0:755"
  ["/usr/local/bin/kitty-suite"]="0:0:755"
  ["/usr/local/bin/kitty-welcome"]="0:0:755"
  ["/usr/local/bin/kitty-welcome-gui"]="0:0:755"
  ["/usr/local/bin/kitty-update"]="0:0:755"
  ["/usr/local/bin/kitty-news"]="0:0:755"
  ["/usr/local/bin/kitty-hwd"]="0:0:755"
  ["/usr/local/bin/neofetch"]="0:0:755"
)
