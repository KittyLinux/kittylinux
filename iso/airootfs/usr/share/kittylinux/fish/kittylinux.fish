# SPDX-License-Identifier: GPL-3.0-or-later
# KittyLinux defaults for fish. Installed as /etc/fish/conf.d/kittylinux.fish.
# Your own ~/.config/fish/config.fish runs after this, so you can override anything here.

if status is-interactive
    function fish_greeting
        if not test -e ~/.config/kittylinux/welcome-done
            set_color ff5faf; echo -n "Welcome to KittyLinux! "; set_color normal
            echo -n "Run "; set_color 3ec6e0; echo -n kitty-welcome; set_color normal
            echo " to install apps, drivers and games."
        else
            set_color ff5faf; echo -n "KittyLinux "; set_color normal
            echo -n "· update: "; set_color 3ec6e0; echo -n kitty-update; set_color normal
            echo -n " · news: "; set_color 3ec6e0; echo -n kitty-news; set_color normal
            echo -n " · apps: "; set_color 3ec6e0; echo kitty-suite; set_color normal
        end
    end
end
