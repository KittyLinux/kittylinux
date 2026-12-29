#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 KittyLinux contributors
#
# kitty-repair: brings any older KittyLinux install to the newest version, also when it can't update any
# more (broken or missing signing keys, no KittyLinux repository, wrong clock, no mirrors, or a release
# from before KittyLinux had packages).
#
# Also on the website, for systems that don't have it yet:
#   curl -fLO https://kittylinux.github.io/kittylinux/kitty-repair.sh
#   sudo bash kitty-repair.sh
#
# Everything it replaces is kept in /var/lib/kittylinux/repair-backup-DATE. It doesn't touch your files,
# the partitions or the bootloader.
set -Eeuo pipefail

VERSION="1.0.0"
KEY_FPR=672F51FE57F9F8B97B3B19BA3AEC8F16CA9552C5     # KittyLinux Release Key, see docs/repository.md
KEY_URL=https://raw.githubusercontent.com/KittyLinux/kittylinux/main/packages/kittylinux-keyring/kittylinux.asc
REPO_URL='https://github.com/KittyLinux/kittylinux-repo/releases/download/$repo'
GEO_MIRROR='https://geo.mirror.pkgbuild.com/$repo/os/$arch'
OWN=(kittylinux-keyring kittylinux-mirrorlist kittylinux-branding kittylinux-settings
     kittylinux-ananicy-rules kittylinux-tools khwd)
# Files the 2026.12.15 release put on the disk without a package; the packages own them now
LOOSE=(etc/fastfetch/config.jsonc etc/firefox/policies/policies.json etc/fish/conf.d/kittylinux.fish
       etc/makepkg.conf.d/kittylinux.conf etc/profile.d/kittylinux-welcome.sh etc/sddm.conf.d/kittylinux.conf
       etc/xdg/autostart/kittylinux-welcome.desktop etc/xdg/kitty/kitty.conf etc/xdg/kscreenlockerrc
       usr/share/applications/kittylinux-welcome.desktop usr/share/glib-2.0/schemas/90_kittylinux.gschema.override
       usr/share/kittylinux usr/share/pixmaps/kittylinux.png usr/share/plymouth/themes/kittylinux
       usr/share/plasma/shells/org.kde.plasma.desktop/contents/updates/kittylinux-wallpaper.js
       usr/share/sddm/themes/breeze/theme.conf.user usr/share/wallpapers/KittyLinux
       usr/share/icons/hicolor/{32x32,48x48,64x64,128x128,256x256,512x512}/apps/kittylinux.png)
# Its tools were in /usr/local/bin, where they would hide the new ones in /usr/bin
LOOSE_TOOLS=(kitty-hwd kitty-news kitty-suite kitty-update kitty-welcome kitty-welcome-gui neofetch)

MAGENTA=$'\e[38;2;255;95;175m'; GREEN=$'\e[32m'; RED=$'\e[1;31m'; YELLOW=$'\e[33m'; RESET=$'\e[0m'
[[ -t 1 ]] || { MAGENTA=""; GREEN=""; RED=""; YELLOW=""; RESET=""; }
step() { printf '\n%s==>%s %s\n' "$MAGENTA" "$RESET" "$*"; }
good() { printf '  %sOK%s     %s\n' "$GREEN" "$RESET" "$*"; }
bad()  { printf '  %sFIX%s    %s\n' "$YELLOW" "$RESET" "$*"; PROBLEMS+=("$*"); }
die()  { printf '\n%sStopped:%s %s\n' "$RED" "$RESET" "$*" >&2; exit 1; }
trap 'die "something unexpected went wrong (line $LINENO). Please report it: https://github.com/KittyLinux/kittylinux/issues"' ERR

usage() {
    cat <<EOF
Usage: sudo kitty-repair [--check] [--yes]

Checks which KittyLinux release this is, repairs what stops it from updating
(signing keys, repository, clock, mirrors), and updates it to the newest version.

  --check       Only show what is wrong. Changes nothing.
  -y, --yes     Don't ask questions
  --version     Show the version
EOF
}

installed() { pacman -Qq "$1" &>/dev/null; }
conf_section() { awk -v s="[$1]" '$0 == s { on = 1; next } /^\[/ { on = 0 } on' /etc/pacman.conf; }

# The version (b001) from os-release, or worked out from what is installed on releases without one
release_name() {
    local v
    v=$(. /etc/os-release 2>/dev/null; echo "${VERSION_ID:-}")
    if [[ $v =~ ^[abr][0-9]{3}$ ]]; then
        echo "$v"
    elif ! installed kittylinux-branding; then
        echo "a001 (2026.12.15, the first release, without packages)"
    elif ! installed kittylinux-keyring; then
        echo "a002 (2026.12.16, before the signed repository)"
    else
        echo "a002 or a003 (2026.12.16 or 2026.12.17)"
    fi
}
# Which ISO it was installed from: written by the installer since b001
installed_from() {
    sed -n '1s/^\[\([0-9-]*\).*/\1/p' /var/log/pacman.log 2>/dev/null | tr -d '\n' || true
    if [[ -s /etc/kittylinux/release ]]; then printf ', from the %s ISO' "$(head -n1 /etc/kittylinux/release)"; fi
}

# --- Checks: each returns 0 when fine -----------------------------------------------------------

web_time() {    # plain http on purpose: with a wrong clock, https doesn't work
    local url d
    for url in http://geo.mirror.pkgbuild.com http://archlinux.org http://github.com; do
        d=$(curl -sI --max-time 10 "$url" | tr -d '\r' | sed -n 's/^[Dd]ate: //p' | head -n1) || continue
        [[ -n $d ]] && date -d "$d" +%s && return 0
    done
    return 1
}
clock_ok() {
    local diff=$(( WEB_TIME - $(date +%s) ))
    (( ${diff#-} < 300 ))
}
mirrors_ok() { grep -qE '^[[:space:]]*Server[[:space:]]*=' /etc/pacman.d/mirrorlist 2>/dev/null; }
arch_keys_ok() {
    # A secret key to sign with, and at least one of Arch's own keys trusted
    [[ -s /etc/pacman.d/gnupg/pubring.gpg || -s /etc/pacman.d/gnupg/pubring.kbx ]] || return 1
    gpg --homedir /etc/pacman.d/gnupg --batch --list-secret-keys --with-colons 2>/dev/null | grep -q '^sec' || return 1
    gpg --homedir /etc/pacman.d/gnupg --batch --list-keys --with-colons 2>/dev/null |
        awk -F: '$1 == "pub" && $2 ~ /[fu]/ { n++ } END { exit n < 3 }'
}
kitty_key_ok() {
    gpg --homedir /etc/pacman.d/gnupg --batch --list-keys --with-colons "$KEY_FPR" 2>/dev/null |
        grep -qE '^pub:[fu]:'
}
repo_ok() {
    local s
    s=$(conf_section kittylinux)
    # No signature checks, or packages from a folder of the ISO: not the online repository
    ! grep -qE '^[[:space:]]*SigLevel.*(TrustAll|Never)|file://' <<<"$s" || return 1
    if grep -q '^Include *= */etc/pacman.d/kittylinux-mirrorlist' <<<"$s"; then
        grep -q '^Server' /etc/pacman.d/kittylinux-mirrorlist 2>/dev/null
    else
        grep -q '^Server *= *https://' <<<"$s"
    fi
}
arch_repos_ok() { [[ -n $(conf_section core) && -n $(conf_section extra) ]]; }
loose_tools() {
    local t
    for t in "${LOOSE_TOOLS[@]}"; do
        [[ -e /usr/local/bin/$t ]] && ! pacman -Qqo "/usr/local/bin/$t" &>/dev/null && echo "$t"
    done
    return 0
}

# --- Repairs ------------------------------------------------------------------------------------

keep() {        # keep a copy of a file or folder before it's changed
    [[ -e $1 ]] || return 0
    mkdir -p "$BACKUP${1%/*}"
    cp -a "$1" "$BACKUP$1"
}

fix_clock() {
    date -s "@$WEB_TIME" >/dev/null
    timedatectl set-ntp true 2>/dev/null || true
    hwclock --systohc 2>/dev/null || true
}

fix_arch_keys() {
    gpgconf --homedir /etc/pacman.d/gnupg --kill all 2>/dev/null || true
    if [[ -d /etc/pacman.d/gnupg ]]; then
        mkdir -p "$BACKUP/etc/pacman.d"
        mv /etc/pacman.d/gnupg "$BACKUP/etc/pacman.d/gnupg"
    fi
    pacman-key --init
    pacman-key --populate archlinux
}

fix_kitty_key() {
    local tmp found
    tmp=$(mktemp -d)
    curl -fsSL --retry 3 --max-time 60 -o "$tmp/kittylinux.asc" "$KEY_URL" ||
        die "couldn't download the KittyLinux key. Check the internet connection and run this again."
    # The file must hold exactly our key, nothing else
    found=$(gpg --homedir "$tmp" --batch --with-colons --show-keys "$tmp/kittylinux.asc" 2>/dev/null |
        awk -F: '$1 == "fpr" && prev == "pub" { print $10 } { prev = $1 }')
    [[ $found == "$KEY_FPR" ]] ||
        die "the downloaded KittyLinux key has the wrong fingerprint, so it isn't used. Please report this: https://github.com/KittyLinux/kittylinux/security/advisories/new"
    pacman-key --add "$tmp/kittylinux.asc"
    pacman-key --lsign-key "$KEY_FPR"
    rm -r "$tmp"
}

# Puts [kittylinux] above [core]; an old [kittylinux] part is replaced
write_repo() {
    local line=$1 new
    new=$(mktemp)
    awk -v line="$line" '
        /^\[/ { skip = ($0 == "[kittylinux]") }
        skip { next }
        $0 == "[core]" && !done { print "[kittylinux]"; print line; print ""; done = 1 }
        { print }' /etc/pacman.conf >"$new"
    grep -qx '\[kittylinux\]' "$new" || die "couldn't add the KittyLinux repository to /etc/pacman.conf"
    cat "$new" >/etc/pacman.conf
    rm "$new"
}

fix_arch_repos() {
    local r
    for r in core extra; do
        [[ -n $(conf_section "$r") ]] || printf '\n[%s]\nInclude = /etc/pacman.d/mirrorlist\n' "$r" >>/etc/pacman.conf
    done
}

fix_mirrors() { printf '# Written by kitty-repair\nServer = %s\n' "$GEO_MIRROR" >/etc/pacman.d/mirrorlist; }

# pacman with three tries: downloads that finished are kept
pacman_try() {
    local n
    for n in 1 2 3; do
        pacman "$@" && return 0
        (( n < 3 )) && { echo "Trying again..."; sleep 3; }
    done
    return 1
}

main() {
    local check=0 yes=0
    while (( $# )); do
        case $1 in
            --check) check=1 ;;
            -y|--yes) yes=1 ;;
            --version) echo "kitty-repair $VERSION"; exit 0 ;;
            -h|--help) usage; exit 0 ;;
            *) usage >&2; exit 2 ;;
        esac
        shift
    done
    [[ $EUID -eq 0 ]] || die "run it with sudo: sudo bash $0"
    grep -qs '^ID=kittylinux' /etc/os-release || [[ -d /usr/share/kittylinux || -d /etc/kittylinux ]] ||
        die "this isn't KittyLinux. The script is only for KittyLinux installs."
    [[ ! -d /run/archiso ]] || die "this is the live USB. Run it on the installed system."

    PROBLEMS=()
    BACKUP=/var/lib/kittylinux/repair-backup-$(date +%Y%m%d-%H%M%S)
    local fix_clock=0 fix_mirrors=0 fix_archkeys=0 fix_kkey=0 fix_repo=0 fix_repos=0 lock=0
    local p free missing=() tools=()

    step "Checking this computer"
    echo "  Release:   KittyLinux $(release_name)"
    echo "  Installed: $(installed_from)"
    echo "  Kernel:    $(uname -r)"
    echo

    WEB_TIME=$(web_time) || die "no internet connection. Connect first, then run this again."
    good "internet connection"
    if clock_ok; then good "clock"; else bad "the clock is wrong ($(date '+%Y-%m-%d %H:%M'))"; fix_clock=1; fi
    if [[ -e /var/lib/pacman/db.lck ]]; then
        # The lock is only stale when no program has it open
        if pgrep -x 'pacman|paru|packagekitd|pamac-daemon' >/dev/null; then
            die "another program is installing packages. Wait until it's done, then run this again."
        fi
        bad "a stopped update left its lock behind"; lock=1
    fi
    free=$(df --output=avail -BM / | tail -n1 | tr -dc 0-9)
    (( free > 3000 )) || die "only $free MB free on the disk. Free up at least 3 GB, for example with: sudo pacman -Scc"
    good "disk space"
    if mirrors_ok; then good "Arch mirrors"; else bad "no Arch mirrors are set"; fix_mirrors=1; fi
    if arch_repos_ok; then good "Arch repositories"; else bad "/etc/pacman.conf has no [core] or [extra]"; fix_repos=1; fi
    if arch_keys_ok; then good "Arch signing keys"; else bad "the Arch signing keys are missing or broken"; fix_archkeys=1; fi
    if (( ! fix_archkeys )) && kitty_key_ok; then good "KittyLinux signing key"; else bad "the KittyLinux signing key is missing"; fix_kkey=1; fi
    if repo_ok; then good "KittyLinux repository"; else bad "the KittyLinux repository isn't set up"; fix_repo=1; fi
    for p in "${OWN[@]}"; do installed "$p" || missing+=("$p"); done
    if installed firefox && ! installed kittylinux-firefox-defaults; then missing+=(kittylinux-firefox-defaults); fi
    if (( ${#missing[@]} )); then bad "KittyLinux packages are missing: ${missing[*]}"; else good "KittyLinux packages"; fi
    mapfile -t tools < <(loose_tools)
    if (( ${#tools[@]} )); then bad "old tools hide the new ones: ${tools[*]}"; fi

    if (( check )); then
        step "Result"
        if (( ${#PROBLEMS[@]} )); then
            echo "  ${#PROBLEMS[@]} thing(s) to repair. Nothing was changed. To repair: sudo kitty-repair"
            exit 1
        fi
        echo "  Nothing to repair."
        exit 0
    fi

    step "What happens now"
    if (( ${#PROBLEMS[@]} )); then echo "  ${#PROBLEMS[@]} repair(s), then a full update."; else echo "  Nothing to repair. A full update."; fi
    echo "  Changed settings are kept in $BACKUP"
    if (( ! yes )); then
        local answer=""
        read -rp "Continue? [Y/n] " answer </dev/tty || true
        [[ -z $answer || $answer =~ ^[Yy]$ ]] || { echo "Nothing was changed."; exit 1; }
    fi

    if command -v snapper >/dev/null && snapper list-configs 2>/dev/null | grep -q '^root'; then
        step "Taking a snapshot, so you can go back"
        snapper -c root create -d "kitty-repair pre" --cleanup-algorithm number || echo "  No snapshot (continuing)."
    fi
    mkdir -p "$BACKUP"
    keep /etc/pacman.conf

    if (( fix_clock ));    then step "Setting the clock"; fix_clock; fi
    if (( lock ));         then rm -f /var/lib/pacman/db.lck; fi
    if (( fix_mirrors ));  then step "Setting an Arch mirror"; keep /etc/pacman.d/mirrorlist; fix_mirrors; fi
    if (( fix_repos ));    then step "Adding the Arch repositories"; fix_arch_repos; fi
    if (( fix_archkeys )); then step "Making new signing keys (this can take a few minutes)"; fix_arch_keys; fi
    if (( fix_kkey ));     then step "Adding the KittyLinux key"; fix_kitty_key; fi
    if (( fix_repo )); then
        step "Adding the KittyLinux repository"
        # A package list saved from another server would fail the signature check
        rm -f /var/lib/pacman/sync/kittylinux.db /var/lib/pacman/sync/kittylinux.db.sig
        write_repo "Server = $REPO_URL"
    fi

    # KittyLinux packages kept from the ISO aren't signed: with the same name as an online package they
    # fail the signature check. pacman downloads them again when it needs them.
    rm -f /var/cache/pacman/pkg/{kittylinux-,khwd-}*.pkg.tar.zst{,.sig}

    step "Updating the signing keys"
    if ! pacman_try -Sy --needed --noconfirm --disable-download-timeout archlinux-keyring kittylinux-keyring; then
        (( fix_archkeys )) && die "couldn't install the newest keys. Check the internet connection and run this again."
        echo "The keys on this computer are too old or damaged: making new ones."
        fix_arch_keys
        fix_kitty_key
        pacman_try -Sy --needed --noconfirm --disable-download-timeout archlinux-keyring kittylinux-keyring ||
            die "couldn't install the newest keys. Check the internet connection and run this again."
    fi
    pacman-key --populate archlinux kittylinux >/dev/null

    if (( ${#tools[@]} )); then
        step "Moving the old tools away"
        mkdir -p "$BACKUP/usr/local/bin"
        for p in "${tools[@]}"; do mv "/usr/local/bin/$p" "$BACKUP/usr/local/bin/"; done
    fi

    step "Updating everything (this can take a while)"
    local args=(-Su --needed --disable-download-timeout) f
    (( yes )) && args+=(--noconfirm)
    if (( ${#missing[@]} )); then
        # Only files that no package owns may be replaced, and a copy is kept
        for f in "${LOOSE[@]}"; do
            [[ -e /$f ]] && ! pacman -Qqo "/$f" &>/dev/null || continue
            keep "/$f"
            args+=(--overwrite "$f" --overwrite "$f/*")
        done
    fi
    pacman_try "${args[@]}" "${missing[@]}" ||
        die "the update did not finish. The repairs are done: run this again, or send us the messages above."

    if [[ -f /etc/pacman.d/kittylinux-mirrorlist ]] && ! conf_section kittylinux | grep -q kittylinux-mirrorlist; then
        write_repo "Include = /etc/pacman.d/kittylinux-mirrorlist"
    fi

    step "Checking the result"
    local left=0
    arch_keys_ok && kitty_key_ok && good "signing keys" || { bad "signing keys"; left=1; }
    repo_ok && good "KittyLinux repository" || { bad "KittyLinux repository"; left=1; }
    pacman -Dk >/dev/null && good "installed packages" || { bad "some packages miss something they need (pacman -Dk)"; left=1; }
    for p in "${OWN[@]}"; do installed "$p" || { bad "$p isn't installed"; left=1; }; done
    (( left )) && die "not everything could be repaired. Please report it with the text above: https://github.com/KittyLinux/kittylinux/issues"
    echo
    pacman -Q "${OWN[@]}" | sed 's/^/  /'
    printf '\n%sKittyLinux is now %s, repaired and up to date.%s Restart the computer now.\n' "$GREEN" "$(release_name)" "$RESET"
    echo "From now on, update with: kitty-update"
}

main "$@"
