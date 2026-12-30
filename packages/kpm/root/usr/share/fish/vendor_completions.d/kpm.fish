# SPDX-License-Identifier: GPL-3.0-or-later
complete -c kpm -f
complete -c kpm -n __fish_use_subcommand -a search -d "Find packages everywhere"
complete -c kpm -n __fish_use_subcommand -a install -d "Install packages"
complete -c kpm -n __fish_use_subcommand -a remove -d "Remove packages"
complete -c kpm -n __fish_use_subcommand -a update -d "Update everything"
complete -c kpm -n __fish_use_subcommand -a info -d "Show details"
complete -c kpm -n __fish_use_subcommand -a list -d "Show what kpm built"
complete -c kpm -n __fish_use_subcommand -a new -d "Start a recipe"
complete -c kpm -n __fish_use_subcommand -a check -d "Check a recipe"
complete -c kpm -n "__fish_seen_subcommand_from search install info" -l from -xa "repo kpm aur flathub" -d "Only this source"
complete -c kpm -n "__fish_seen_subcommand_from install info" -a "(pacman -Slq 2>/dev/null)"
complete -c kpm -n "__fish_seen_subcommand_from remove" -a "(pacman -Qqe 2>/dev/null)"
complete -c kpm -n "__fish_seen_subcommand_from new check" -F
complete -c kpm -n __fish_use_subcommand -a source -d "Ready-built packages for pacman"
complete -c kpm -n "__fish_seen_subcommand_from source" -a "add remove status"
complete -c kpm -n __fish_use_subcommand -a dev -d "Tools for developers"
complete -c kpm -n "__fish_seen_subcommand_from dev" -a "setup login make new link test publish status update"
