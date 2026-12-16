# SPDX-License-Identifier: GPL-3.0-or-later
# Shown on login (bash/sh) until kitty-welcome has run once. fish users get the same hint from
# /etc/fish/conf.d/kittylinux.fish.
if [ -t 1 ] && [ ! -e "$HOME/.config/kittylinux/welcome-done" ] && [ "$(id -u)" -ne 0 ]; then
    printf '\nWelcome to KittyLinux! Run \033[38;2;62;198;224mkitty-welcome\033[0m to install apps, drivers and games.\n\n'
fi
