# Project Specification: KittyLinux (Custom Performance Linux Distribution)

> Spec version 2 (merged). It combines the original spec, the Flatpak/Roblox additions, the fixes,
> and the full rename of the forked packages.

---

## 1. Overview & Philosophy

Build **KittyLinux**, a rolling-release Linux distribution tuned for performance. It is based on the
Arch Linux package base. Its performance stack (kernels, tuning, gaming packages) is forked and
rebuilt under KittyLinux's own names. It also keeps Gentoo-style control from the terminal and is
ready for local compilation.

- **Branding & Legal**
  - Name: **KittyLinux**. `ID=kittylinux`, `ID_LIKE=arch`, `LOGO=kittylinux`.
  - Mascot: a kitty hugging Tux the penguin (see §8).
  - Never use the "Arch" trademark name or the Arch "A" triangle logo in branding.
  - No CachyOS name may appear in any user-facing place (see §5 and the CI sweep in §5.7).
  - License files and copyright notices from upstream projects **are kept** (the GPL requires it).
    Attribution goes in `/usr/share/doc/kittylinux/CREDITS` (see §11).
- **Live ISO boot experience**
  - Boots straight into a root TTY (`multi-user.target`). There is no graphical desktop on the live ISO.
  - `/etc/motd` and `/etc/issue` greet the user and tell them to run `startinstallbn`.
  - The live ISO includes `iwd` + `iwctl` for Wi-Fi and `NetworkManager`/`nmtui` as an alternative.

---

## 2. Core Technical Stack

### 2.1 Kernels (forked, see §5.2)
- Default: `linux-kitty` + `linux-kitty-headers` (BORE/EEVDF scheduler, `sched-ext` support).
- Options: `linux-kitty-lto`, `linux-kitty-rt` (each has its own `-headers`).
- `CONFIG_LOCALVERSION="-kitty"`, so `uname -r` shows e.g. `6.x.y-1-kitty`.

### 2.2 Performance daemons and tuning
- `kittylinux-settings` (sysctl, udev, modprobe and zram tuning, forked)
- `kittylinux-ananicy-rules` (forked) + `ananicy-cpp` (upstream)
- `scx-scheds`, `scx-tools` (upstream sched-ext)
- `khwd` (hardware detection, forked; `khwd -a` installs GPU/Vulkan drivers automatically)
  - NVIDIA handling: picks `nvidia-open` (Turing / GTX 16xx and newer) or the proprietary/legacy
    driver for older cards, adds `nvidia-drm.modeset=1` to the kernel cmdline, adds the NVIDIA
    modules to `mkinitcpio.conf`, and installs `lib32-nvidia-utils` for gaming.
- `zram-generator`, configured by `kittylinux-settings`

### 2.3 Repositories (`/etc/pacman.conf`)
KittyLinux repos come **before** the standard Arch repos. **Only one** optimisation level is enabled,
and the installer chooses it from the CPU (§3.A step 0):

| CPU support                          | Repos enabled (in order)                                                        |
|--------------------------------------|---------------------------------------------------------------------------------|
| AMD Zen 4/5                          | `kittylinux-znver4`, `kittylinux-core-znver4`, `kittylinux-extra-znver4`, `kittylinux` |
| x86-64-v4 (AVX-512)                  | `kittylinux-v4`, `kittylinux-core-v4`, `kittylinux-extra-v4`, `kittylinux`      |
| x86-64-v3                            | `kittylinux-v3`, `kittylinux-core-v3`, `kittylinux-extra-v3`, `kittylinux`      |
| Anything older                       | `kittylinux` only                                                               |

Then: `core`, `extra`, `multilib`. **`[multilib]` is enabled from the start** (it is not uncommented later).

Additional `pacman.conf` settings:
```ini
[options]
ParallelDownloads = 10
Color
ILoveCandy
VerbosePkgLists
NoExtract = etc/os-release etc/lsb-release
```

CPU detection:
```bash
/lib/ld-linux-x86-64.so.2 --help | grep -E 'x86-64-v[34] \(supported'
grep -q 'znver4\|znver5' <(gcc -march=native -Q --help=target 2>/dev/null | grep -- '-march=')
```

### 2.4 Toolchain and AUR (Gentoo-style local builds)
- Pre-installed with `pacman`: `paru` (from `[kittylinux]`), `base-devel`, `git`, `bat`.
- `/etc/makepkg.conf` tuning:
  ```bash
  CFLAGS="-march=native -O3 -pipe -fno-plt -fexceptions \
          -Wp,-D_FORTIFY_SOURCE=3 -Wformat -Werror=format-security \
          -fstack-clash-protection -fcf-protection"
  CXXFLAGS="$CFLAGS -Wp,-D_GLIBCXX_ASSERTIONS"
  RUSTFLAGS="-C opt-level=3 -C target-cpu=native"
  MAKEFLAGS="-j$(nproc)"
  OPTIONS=(strip docs !libtool !staticlibs emptydirs zipman purge !debug lto)
  BUILDENV=(!distcc color ccache check !sign)
  COMPRESSZST=(zstd -c -T0 -)
  ```
  Also install `ccache`.

### 2.5 Flatpak & Flathub (pre-installed on every install)
- `flatpak` is installed in **every** profile, `ssh-server` included.
- Flathub is added system-wide inside the chroot:
  ```bash
  flatpak remote-add --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
  ```
- GUI profiles get the matching portal:
  `xdg-desktop-portal-kde` / `-gnome` / `-gtk` / `-hyprland` / `-wlr`.
- Plasma also gets `discover` + `flatpak-kcm`. GNOME also gets `gnome-software`.

### 2.6 Base system (every install)
`base`, `linux-firmware`, the chosen kernel + headers, microcode (`amd-ucode` **or** `intel-ucode`,
detected from `/proc/cpuinfo`), `btrfs-progs`, `dosfstools`, `networkmanager`, `sudo`, `nano`,
`neovim`, `man-db`, `pacman-contrib`, `reflector`, `ufw`, `fwupd`, `sbctl`, `flatpak`, `zram-generator`,
`plymouth`, `fastfetch`, `bat`, `git`, `base-devel`, `paru`, `ccache`, `kittylinux-settings`,
`kittylinux-ananicy-rules`, `ananicy-cpp`, `scx-scheds`, `scx-tools`, `khwd`,
`kittylinux-keyring`, `kittylinux-mirrorlist` (+ the matching `-v3`/`-v4` mirrorlist),
`kittylinux-branding` (os-release, logos, ASCII art, Plymouth theme, fastfetch config).

Services enabled: `NetworkManager`, `ananicy-cpp`, `fstrim.timer`, `paccache.timer`, `ufw`,
`systemd-timesyncd`.

### 2.7 Packages that are never installed
There are no equivalents of these CachyOS user-facing apps: hello/welcome app, kernel manager GUI,
package installer GUI, fish/zsh branding configs, scx-manager GUI. KittyLinux uses its own
`kitty-welcome`/`kitty-suite` instead.

Remove these helper scripts if they come in with a forked package: `*-bugreport.sh`, `paste-*`.
**Keep** `/usr/bin/eac-setup` and `/usr/bin/eac-status` (needed for Easy Anti-Cheat v2).

---

## 3. Custom Commands & User Journey

### A. `startinstallbn` (TUI installer, keyboard only)
`/usr/local/bin/startinstallbn`, built with `dialog` (Debian `tasksel` style, no mouse needed).
Runs as root with `set -Eeuo pipefail` and a `trap` that unmounts and cleans up on errors.
Logs to `/tmp/startinstallbn.log`.

0. **Checks before install**
   - Must be booted in UEFI mode, or warn and allow only GRUB (BIOS).
   - Internet check (`ping -c1 geo.mirror.pkgbuild.com`). If it fails, offer `nmtui`.
   - Detect the CPU optimisation level (§2.3) and the microcode vendor.
   - `timedatectl set-ntp true`.
   - **Install type** (`--menu`, interactive only; `--answers` always means guided):
     - `guided`: **Guided install (recommended)**, the steps below.
     - `advanced`: closes the installer and runs `kitty-handbook --start` (see §3.A.1).
     - `extreme`: closes the installer and runs `kitty-handbook --extreme` (see §3.A.1).
1. **Disk & partitioning**
   - Pick the target drive from `lsblk -dpno NAME,SIZE,MODEL` (excluding loop/rom devices).
   - Mode (`--radiolist`):
     - `erase`: **Erase whole disk (Recommended)**
     - `alongside`: **Install alongside Windows / another OS.** Shrinks an existing partition
       (NTFS via `ntfsresize`, BTRFS/ext4 via their own tools) after a size prompt, reuses the
       existing EFI partition if it's ≥ 300 MiB (otherwise warns), and turns on `os-prober` for GRUB.
       Before doing anything, it checks that Windows Fast Startup/hibernation and BitLocker are
       off, and warns if they aren't.
     - `manual`: opens `cfdisk`, then asks which partition is EFI and which is root.
   - **Encryption** (`--yesno`, off by default): LUKS2 on the root partition, with a passphrase
     asked twice. Adds the `sd-encrypt` hook and `rd.luks.name=` to the cmdline. Limine,
     systemd-boot and GRUB are all supported (GRUB keeps `/boot` on the unencrypted EFI partition).
   - **Swap** (`--radiolist`): `zram` only (default) / `zram + swapfile` (for hibernation;
     size = RAM, on a `@swap` subvolume with `chattr +C`, and `resume=` + `resume_offset=` added
     to the cmdline).
   - Two-step "THIS WILL ERASE <disk>" confirmation (or "THIS WILL RESIZE <partition>" for `alongside`).
   - GPT layout: EFI `1GiB` FAT32 (1 GiB because of Limine + kernel images + snapshots)
     + BTRFS root (`compress=zstd:3,noatime,space_cache=v2`).
   - Subvolumes: `@`, `@home`, `@snapshots`, `@var_log`, `@var_cache_pkg`.
2. **User & system config**: hostname, username, password (asked twice), root password (asked twice),
   timezone (list from `timedatectl list-timezones`), locale, keymap.
   - The user is added to `wheel`, and `%wheel ALL=(ALL:ALL) ALL` is uncommented via a `visudo -c`-checked drop-in.
3. **Kernel (`--radiolist`)**: `linux-kitty` (Default), `linux-kitty-lto`, `linux-kitty-rt`.
4. **Bootloader (`--radiolist`)**
   - `limine`: **Limine (Recommended)**. Installs `limine`, `limine-mkinitcpio-hook`, `snapper`,
     `limine-snapper-sync`, `btrfs-assistant`. Sets `/boot/wallpaper.png` and boot entries for BTRFS snapshots.
   - `systemd-boot`: native UEFI bootloader.
   - `grub`: BIOS & UEFI, plus `os-prober` and `grub-btrfs` for dual-boot and snapshots.
   - Kernel cmdline always includes `quiet splash`.
5. **Environment (`--radiolist`, tasksel style)**
   | Key         | Label                                  | Packages                                                                                                   | Service |
   |-------------|----------------------------------------|------------------------------------------------------------------------------------------------------------|---------|
   | `plasma`    | **KDE Plasma Desktop (Recommended)**   | `plasma-desktop`, `plasma-nm`, `plasma-pa`, `powerdevil`, `kscreen`, `kitty`, `dolphin`, `sddm`, `zenity`, `xdg-desktop-portal-kde`, `discover`, `flatpak-kcm` | `sddm`  |
   | `gnome`     | GNOME Desktop                          | `gnome-shell`, `gnome-control-center`, `nautilus`, `kitty`, `gdm`, `zenity`, `xdg-desktop-portal-gnome`, `gnome-software` | `gdm` |
   | `xfce`      | Xfce Desktop                           | `xfce4`, `xfce4-goodies`, `pavucontrol`, `network-manager-applet`, `kitty`, `lightdm`, `lightdm-gtk-greeter`, `zenity`, `xdg-desktop-portal-gtk`    | `lightdm` |
   | `hyprland`  | Hyprland Wayland                       | `hyprland`, `kitty`, `waybar`, `wofi`, `dunst`, `xdg-desktop-portal-hyprland`, `polkit-kde-agent`, `zenity` | (none: starts from the TTY) |
   | `sway`      | Sway Wayland                           | `sway`, `kitty`, `waybar`, `wofi`, `dunst`, `xdg-desktop-portal-wlr`, `polkit-kde-agent`, `zenity`         | (none: starts from the TTY) |
   | `i3`        | i3 X11                                 | `xorg-server`, `xorg-xinit`, `i3-wm`, `kitty`, `dmenu`, `dunst`, `zenity`                                   | (none: `startx`) |
   | `ssh-server`| **SSH Server (Terminal Only)**         | `openssh`                                                                                                  | `sshd`, default target `multi-user.target`, `ufw allow ssh` |
   - The SDDM/GDM/LightDM login screen uses the KittyLinux wallpaper (§8.3).
   - Every GUI profile (all except `ssh-server`) also gets `firefox` + `kittylinux-firefox-defaults` (§5.5).
6. **Summary screen**: shows every choice and asks for final confirmation before anything is written.
7. **Install**
   - Rank mirrors first: `kitty-rate-mirrors` for the KittyLinux mirrors, and
     `reflector --latest 20 --protocol https --sort rate` for the Arch mirrors.
   - Write the CPU-matched `pacman.conf` (§2.3) to both the live system and the target.
   - `pacstrap -K /mnt <base §2.6> <kernel> <bootloader pkgs> <env pkgs>`.
   - `genfstab -U /mnt >> /mnt/etc/fstab`.
8. **Post-pacstrap (inside the chroot)**
   - Locale, timezone, hostname, hosts, users, passwords, sudoers.
   - Add the `plymouth` hook to `mkinitcpio.conf`, `plymouth-set-default-theme kittylinux`, `mkinitcpio -P`.
   - Install and configure the chosen bootloader.
   - `khwd -a`: installs GPU/Vulkan drivers automatically.
   - Add Flathub (§2.5).
   - Enable the services from §2.6 plus the environment's service.
   - Remove the leftover helper scripts from §2.7.
   - If a GUI was chosen, deploy `/etc/xdg/autostart/kittylinux-welcome.desktop`
     (`Exec=kitty-welcome --first-boot`).
9. **Finish**: unmount, then offer *Reboot* / *Drop to shell*.
10. **If something fails**: the `trap` shows a `dialog` box with the failed step and the last
    40 lines of `/tmp/startinstallbn.log`, then offers:
    - *Retry this step*
    - *Save log to USB* (lists removable FAT/exFAT drives, copies the log + `lsblk`/`lspci` output)
    - *Drop to shell*
    - *Quit*

### A.1 Advanced and extreme installs (by hand, on the live ISO)
Installing by hand, deliberately hard, in the spirit of Gentoo's handbook. The guided installer stays
the default and is unchanged by them. Both build the same system as the guided install's main path
(UEFI, GPT, 1 GiB ESP at `/boot`, Btrfs subvolumes, optional LUKS2, Limine or systemd-boot).
- **The KittyLinux Handbook**: `docs/handbook/*.md`, copied by `ci/build-iso.sh` to
  `/usr/share/doc/kittylinux/handbook/` on the ISO. Chapters explain what and why; commands are given
  only where a mistake is dangerous or the tool is obscure; every config file (fstab without
  `genfstab`, locale, hosts, mkinitcpio hooks, sudoers, bootloader entries, pacman hook) is described,
  not printed.
- `kitty-handbook` (`/usr/local/bin`, ISO only): lists and pages the chapters (`bat`, or `less`).
  `--start` prints the advanced intro. `--extreme` plays an ASCII animation of the KittyLinux cat
  with "command prompt" typed text (difficulty, rules, "good luck"); any key skips it, and it's
  static without a terminal. `kitty-handbook extreme` shows `extreme.md`, the goals only.
- `kitty-check [--extreme] <stage>|all` (`/usr/local/bin`, ISO only): read-only checks of the new
  system under `/mnt`, run from the live system: `disk mount packages fstab system initramfs users
  services boot`. Prints `[ OK ]`, `[WARN]`, `[FAIL]` (ASCII: the console font has no symbols) with
  the handbook chapter to read; `--extreme` prints only PASS or FAIL per stage. Exit 1 on any FAIL.

### B. `kitty-welcome` (first-boot popup, with a CLI fallback)
`/usr/local/bin/kitty-welcome`
- With `$DISPLAY` or `$WAYLAND_DISPLAY` set: opens a `zenity --list --radiolist` window titled
  **"Welcome to KittyLinux!"** (showing the logo) with these options:
  `-min`, `-gaming`, `-full`, `skip`.
  Runs `kitty -e sudo kitty-suite <flag>`.
- With `--first-boot`: deletes `/etc/xdg/autostart/kittylinux-welcome.desktop` (via `pkexec`/`sudo`)
  when it finishes, **or** marks it done in `~/.config/kittylinux/welcome-done`, so it never runs twice
  even if the deletion fails.
- Without a display (TTY): falls back to the interactive `sudo kitty-suite` (a `dialog` menu).

### C. `kitty-suite` (post-install suite manager)
`/usr/local/bin/kitty-suite`. Must run as root. Idempotent (`pacman -S --needed`, `flatpak install --or-update`).
With no flag it shows a `dialog` menu.

- **`-min`**
  - CLI tools: `paru`, `base-devel`, `btop`, `fastfetch`, `neovim`, `tmux`, `bat`, `eza`, `fd`, `ripgrep`, `fzf`, `zoxide`, `unzip`, `p7zip`.
  - Audio: `pipewire`, `pipewire-pulse`, `pipewire-alsa`, `pipewire-jack`, `wireplumber`.
  - Makes sure `flatpak` is installed and Flathub is added.
  - Enables `ananicy-cpp`. Runs `khwd -a`.
- **`-gaming`**
  - Runs `khwd -a` (`[multilib]` is already on).
  - `kittylinux-gaming-meta` (includes `proton-kitty-slr`, `wine-kitty`, `umu-launcher`, the lib32 runtime libraries).
  - `proton-kitty-native`.
  - `kittylinux-gaming-apps`: Steam, Heroic, Lutris, Gamescope, MangoHud (+lib32), Goverlay.
  - `gamemode`, `lib32-gamemode`, `game-devices-udev`, `protontricks`, `winetricks`, `prismlauncher`.
  - **Flathub**:
    - `org.vinegarhq.Sober`: Roblox player
    - `org.vinegarhq.Vinegar`: Roblox Studio
    - `com.vysp3r.ProtonPlus`: Proton/Wine version manager
    - `com.usebottles.bottles`: Bottles
  - Adds the user to the `gamemode` group.
- **`-full`**: runs `-min` + `-gaming`, then:
  - `thunar`, `vesktop`, `obs-studio`,
    `ttf-jetbrains-mono-nerd`, `ttf-firacode-nerd`, `noto-fonts`, `noto-fonts-emoji`, `noto-fonts-cjk`,
    `xdg-desktop-portal`, `xdg-desktop-portal-gtk`, `btrfs-assistant`.
- **`-dev`** (developer tools)
  - `podman`, `podman-compose`, `docker`, `docker-compose` (Docker is enabled only if picked in a
    sub-menu; the user is added to the `docker` group only then)
  - `code` (VS Code OSS), `python`, `python-pip`, `python-pipx`, `rustup`, `nodejs`, `npm`, `go`,
    `gcc`, `clang`, `cmake`, `ninja`, `gdb`, `github-cli`, `distrobox`
  - Runs `rustup default stable` as the invoking user.
- **`-creator`** (content creation)
  - `obs-studio`, `kdenlive`, `gimp`, `krita`, `blender`, `audacity`, `inkscape`, `handbrake`,
    `ffmpeg`, `v4l2loopback-dkms` (virtual camera for OBS)
- **`-office`**
  - `libreoffice-fresh`, `thunderbird`, `okular`, `hunspell-en_us`, `ttf-liberation`,
    `ttf-carlito`, `ttf-caladea` (fonts that match Microsoft Office's)
- **`-eac`**
  - Runs `/usr/bin/eac-setup`.
  - First shows a warning: some anti-cheat titles can require TPM 2.0, IOMMU and Secure Boot
    (`sbctl` is pre-installed). With Limine, Secure Boot needs signed images/chainloading. Some games
    block Linux entirely, whatever the setup.
- **`--help`**, **`--version`**.

### D. `kitty-update` (new)
`/usr/local/bin/kitty-update`
0. Runs `kitty-news --unread`. If there's an unread item marked **manual action required**, shows
   it and asks "Continue with the update? [y/N]".
1. Takes a pre-update snapshot (`snapper create -d "kitty-update pre"`) if snapper is present.
2. Updates `archlinux-keyring` and `kittylinux-keyring`, then `paru -Syu` (run as the invoking user, not root).
3. Adds, once, the desktop packages newer installs have (`/var/lib/kittylinux/extras` remembers them).
4. `flatpak update -y`.
5. `limine-snapper-sync` if Limine is in use.
6. Prints a summary and says whether a reboot is needed (the kernel changed).

`kitty-repair` (also `kitty-repair.sh` on the website) repairs older releases that can't update: clock, pacman
lock, mirrors, signing keys, the `[kittylinux]` repository and missing KittyLinux packages. New installs have
their release in `/etc/kittylinux/release`.

### E. `kitty-news` (new)
`/usr/local/bin/kitty-news`
- Fetches the KittyLinux news feed (`https://kittylinux.github.io/kittylinux/news.xml`, RSS) and the Arch news feed.
- `kitty-news`: shows the last 10 items. `kitty-news --unread`: only items newer than
  `~/.cache/kittylinux/news-last-read`.
- Items tagged `manual-action` are highlighted in red.
- Works offline (prints "news unavailable" and exits 0, so `kitty-update` isn't blocked).

### F. `neofetch` wrapper
`/usr/local/bin/neofetch`:
```bash
#!/usr/bin/env bash
exec /usr/bin/neofetch --ascii /usr/share/kittylinux/ascii-neofetch.txt --ascii_colors 5 6 "$@"
```

---

## 4. Live ISO (archiso profile)

### 4.1 Live packages (`packages.x86_64`)
Base archiso set + `linux-kitty`, `linux-kitty-headers`, `linux-firmware`, `amd-ucode`, `intel-ucode`,
`dialog`, `iwd`, `networkmanager`, `btrfs-progs`, `dosfstools`, `gptfdisk`, `parted`, `arch-install-scripts`,
`reflector`, `fastfetch`, `neovim`, `nano`, `git`, `bat`, `kittylinux-keyring`, `kittylinux-mirrorlist*`,
`kittylinux-branding`, `khwd`, `zram-generator`, `openssh`, `ntfs-3g`, `cryptsetup`,
`espeakup`, `alsa-utils`, `brltty`.

**Accessibility**: the boot menu has a second entry, **"KittyLinux (with screen reader)"**, which adds
`accessibility=on` to the cmdline. That starts `espeakup.service` so every TTY line is read aloud,
and `startinstallbn` runs with `dialog --no-shadow` and plain ASCII lines so the screen reader can
follow it. A beep plays at the boot menu to let blind users know it's ready.

### 4.2 Live system behaviour
- `systemctl set-default multi-user.target`. Root logs in on tty1 automatically.
- `/etc/motd`: the ASCII art + "Welcome to KittyLinux. Run `startinstallbn` to install."
- `/etc/issue`: the KittyLinux banner + `\r` (kernel) + `\l` (tty).
- The ISO's pacman.conf uses only the generic `[kittylinux]` repo, so it boots on any x86-64 CPU.

### 4.3 profiledef.sh
- `iso_name="kittylinux"`, `iso_label="KITTY_$(date +%Y%m)"`, `iso_publisher="KittyLinux"`,
  `iso_application="KittyLinux Live/Install"`.
- `bootmodes=('bios.syslinux' 'uefi.systemd-boot')`.
- `airootfs_image_tool_options=('-comp' 'zstd' '-Xcompression-level' '19' '-b' '1M')`.
- `file_permissions` sets `0:0:755` for `startinstallbn`, `kitty-handbook`, `kitty-check`, `kitty-suite`, `kitty-welcome`,
  `kitty-update`, `neofetch`.

---

## 5. Full Package Fork (no CachyOS names anywhere the user can see)

All the CachyOS packages listed below are forked from their PKGBUILD sources, renamed, rebuilt,
signed with the KittyLinux key and served from KittyLinux's own repos. No cachyos repo, keyring
or mirrorlist stays on the system.

### 5.1 Repositories & infrastructure
| Old                                          | New                                                        |
|----------------------------------------------|------------------------------------------------------------|
| `[cachyos]`                                  | `[kittylinux]`                                             |
| `[cachyos-v3]` / `core-v3` / `extra-v3`      | `[kittylinux-v3]` / `[kittylinux-core-v3]` / `[kittylinux-extra-v3]` |
| `[cachyos-v4]` / `core-v4` / `extra-v4`      | `[kittylinux-v4]` / `[kittylinux-core-v4]` / `[kittylinux-extra-v4]` |
| `[cachyos-znver4]` / `core-znver4` / `extra-znver4` | `[kittylinux-znver4]` / `[kittylinux-core-znver4]` / `[kittylinux-extra-znver4]` |
| `cachyos-keyring`                            | `kittylinux-keyring`                                       |
| `cachyos-mirrorlist` (+ v3/v4 variants)      | `kittylinux-mirrorlist` (+ `-v3`/`-v4` variants)           |
| `cachyos-rate-mirrors`                       | `kitty-rate-mirrors`                                       |

### 5.2 Kernels
| Old                          | New                        |
|------------------------------|----------------------------|
| `linux-cachyos` (+headers)   | `linux-kitty` (+headers)   |
| `linux-cachyos-lto`          | `linux-kitty-lto`          |
| `linux-cachyos-rt`           | `linux-kitty-rt`           |
- `CONFIG_LOCALVERSION="-kitty"`.
- All BORE / EEVDF / sched-ext patches stay unchanged, including their author headers.

### 5.3 System / performance
| Old                                     | New                                 |
|-----------------------------------------|-------------------------------------|
| `cachyos-settings`                      | `kittylinux-settings`               |
| `cachyos-ananicy-rules`                 | `kittylinux-ananicy-rules`          |
| `chwd`                                  | `khwd` (`khwd -a`)                  |
| chwd profile/db paths                   | `/etc/khwd`, `/var/lib/khwd`        |
| `*-cachyos-settings.conf` (sysctl, udev, modprobe, zram, systemd drop-ins) | `*-kittylinux-settings.conf` |
| `eac-setup` / `eac-status`              | kept as-is (no CachyOS name)        |

Upstream packages with no CachyOS name **stay as they are**: `ananicy-cpp`, `scx-scheds`,
`scx-tools`, `paru`, `bat`, `umu-launcher`.

### 5.4 Gaming
| Old                              | New                             |
|----------------------------------|---------------------------------|
| `proton-cachyos`                 | `proton-kitty`                  |
| `proton-cachyos-slr`             | `proton-kitty-slr`              |
| `proton-cachyos-native`          | `proton-kitty-native`           |
| `wine-cachyos` (+ `-opt`)        | `wine-kitty` (+ `-opt`)         |
| `cachyos-gaming-meta`            | `kittylinux-gaming-meta`        |
| `cachyos-gaming-applications`    | `kittylinux-gaming-apps`        |
- Proton's display name in Steam's compatibility menu: **"Proton-Kitty"**.
- `kittylinux-gaming-meta`: copy the `depends=()` list from `cachyos-gaming-meta` 1:1 at the time
  of the fork, swapping in only the renamed packages.
- `kittylinux-gaming-apps`: copy `cachyos-gaming-applications` the same way
  (expected: steam, lutris, heroic-games-launcher, gamescope, mangohud, lib32-mangohud, goverlay;
  re-check against upstream at fork time).

### 5.5 Browser: **Firefox from upstream (not forked)**
- KittyLinux ships the regular `firefox` package from Arch's `[extra]` repo, with no fork and
  no rebuild. Arch updates it within about a day of each Mozilla release, so it's always current at
  zero build cost to KittyLinux.
- It's installed by **every GUI profile** (§3.A step 5), not only `-full`. `ssh-server` doesn't get it.
- The Firefox binary and its branding are never modified (Mozilla's trademark policy allows
  redistributing the unmodified build).
- **Optional** `kittylinux-firefox-defaults` package (in `[kittylinux]`): only drops
  `/usr/lib/firefox/distribution/policies.json` to set the homepage to the KittyLinux website and
  turn off sponsored shortcuts on the new-tab page. It changes no Firefox files.
- `cachy-browser` has no KittyLinux equivalent and is never installed.

### 5.6 Rebuild strategy
- **Rebuild and rename** (user-visible): kernels, settings, ananicy rules, khwd, gaming metas,
  Proton, Wine, keyring, mirrorlists. (Firefox is not rebuilt, see §5.5.)
- **Optimised rebuilds** (v3/v4/znver4 of the regular Arch packages): optional. Start with the
  generic `[kittylinux]` repo + Arch repos and add the optimisation levels when there's build capacity.
- Build infrastructure: a clean-chroot builder (`makechrootpkg`/`devtools`) in CI, packages signed
  with the KittyLinux GPG key, `repo-add --sign`, published to GitHub Releases (§13.0).
- Track upstream: a nightly job diffs the forked PKGBUILDs against upstream and opens a merge request
  that applies the rename `sed` rules automatically.

### 5.7 Name sweep (enforced in CI, blocks a release)
- `grep -rIi 'cachy'` on: every built package's file list, `.desktop` files, `/etc`, `/usr/share`,
  `pacman -Qi` descriptions/URLs, `uname -r`, the Steam compatibility tool names, the ISO's airootfs
  → **must return 0 hits**.
- **Allowed exceptions** (required by the licenses): `LICENSE`/`COPYING` files, copyright headers in
  source files, `/usr/share/doc/kittylinux/CREDITS`.

---

## 6. System-Wide Branding

### 6.1 OS identity
`/etc/os-release`:
```ini
NAME="KittyLinux"
PRETTY_NAME="KittyLinux"
ID=kittylinux
ID_LIKE=arch
BUILD_ID=rolling
ANSI_COLOR="38;2;255;95;175"
HOME_URL="https://kittylinux.github.io/kittylinux"
DOCUMENTATION_URL="https://kittylinux.github.io/kittylinux/wiki"
SUPPORT_URL="https://github.com/KittyLinux/kittylinux/discussions"
BUG_REPORT_URL="https://github.com/KittyLinux/kittylinux/issues"
LOGO=kittylinux
```
`/etc/lsb-release`:
```ini
DISTRIB_ID="KittyLinux"
DISTRIB_RELEASE="rolling"
DISTRIB_DESCRIPTION="KittyLinux"
```
(No domain needed. These are free GitHub addresses, see §13.0. If a domain is bought later, only these URLs change.)
Protected by `NoExtract = etc/os-release etc/lsb-release` in `pacman.conf`.

### 6.2 Boot splash
- **Limine**: `/boot/wallpaper.png`, set in `/etc/default/limine`
  (`wallpaper: boot():/wallpaper.png`, `wallpaper_style: centered`, `backdrop: 1A1A1A`).
- **Plymouth**: theme in `/usr/share/plymouth/themes/kittylinux/`
  (`kittylinux.plymouth`, `kittylinux.script`, `logo.png`). Logo centred on `#1A1A1A` with a slow
  fade-in and a spinner underneath. Kernel cmdline: `quiet splash`.

### 6.3 fastfetch & neofetch
- `/etc/fastfetch/config.jsonc` (global):
  ```jsonc
  {
    "logo": {
      "type": "file",
      "source": "/usr/share/kittylinux/ascii.txt",
      "color": { "1": "magenta", "2": "cyan" }
    },
    "display": { "color": { "keys": "magenta", "title": "cyan" } },
    "modules": ["title","separator","os","kernel","uptime","packages","shell","de","wm",
                "terminal","cpu","gpu","memory","disk","break","colors"]
  }
  ```
- `/usr/local/bin/neofetch` wrapper (§3.F).

---

## 7. ASCII Art

The first line's indentation is fixed. The cat is colour 1 (magenta), Tux is colour 2 (cyan).

`/usr/share/kittylinux/ascii.txt` (fastfetch, `$1`/`$2` colour markers):
```
$1     /\_/\      $2.--.
$1    ( ^.^ )    $2|o_o |
$1     > ^ <  $2.--|:_/ |
$1    /  |  \$2/  //   \ \
$1   (___|___) $2(|     | )
$2             /'\_   _/`\
$2             \___)=(___/
```

`/usr/share/kittylinux/ascii-neofetch.txt` (neofetch, `${c1}`/`${c2}` markers):
```
${c1}     /\_/\      ${c2}.--.
${c1}    ( ^.^ )    ${c2}|o_o |
${c1}     > ^ <  ${c2}.--|:_/ |
${c1}    /  |  \${c2}/  //   \ \
${c1}   (___|___) ${c2}(|     | )
${c2}             /'\_   _/`\
${c2}             \___)=(___/
```

Plain version (for `/etc/motd` and `/etc/issue`, no colour markers):
```
     /\_/\      .--.
    ( ^.^ )    |o_o |
     > ^ <  .--|:_/ |
    /  |  \/  //   \ \
   (___|___) (|     | )
             /'\_   _/`\
             \___)=(___/
```

---

## 8. Logo Assets

Source: the kitty-hugging-Tux illustration (dark tabby with neon magenta/cyan highlights and a
penguin, on a dark charcoal `#1A1A1A` background).

### 8.1 Icons (transparent background)
- `/usr/share/pixmaps/kittylinux.png` (512 px)
- `/usr/share/icons/hicolor/{512x512,256x256,128x128,64x64,48x48,32x32}/apps/kittylinux.png`
- Optional `kittylinux.svg` (vector trace) in `/usr/share/icons/hicolor/scalable/apps/`

### 8.2 Boot
- `/usr/share/plymouth/themes/kittylinux/logo.png`: 400 px, transparent background
- `/boot/wallpaper.png`: 1920×1080, logo centred on `#1A1A1A`

### 8.3 Desktop
- `/usr/share/wallpapers/kittylinux/` 1920×1080, 2560×1440 and 3840×2160 versions
- Used by the SDDM, GDM and LightDM login screens and set as the default wallpaper for every DE

### 8.4 Brand colours
| Name           | Hex       |
|----------------|-----------|
| Background     | `#1A1A1A` |
| Kitty Magenta  | `#FF5FAF` |
| Tux Cyan       | `#3EC6E0` |
| Beak Yellow    | `#F5B731` |

---

## 9. Repository Layout (deliverable)

```
kittylinux/
├── iso/                              # archiso profile
│   ├── profiledef.sh
│   ├── packages.x86_64
│   ├── pacman.conf
│   ├── bootstrap_packages.x86_64
│   ├── efiboot/ grub/ syslinux/      # boot menus rebranded to "KittyLinux"
│   └── airootfs/
│       ├── etc/{os-release,lsb-release,issue,motd,makepkg.conf,hostname}
│       ├── etc/fastfetch/config.jsonc
│       ├── etc/systemd/system/getty@tty1.service.d/autologin.conf
│       ├── usr/local/bin/{startinstallbn,kitty-suite,kitty-welcome,kitty-update,neofetch}
│       ├── usr/share/kittylinux/{ascii.txt,ascii-neofetch.txt,pacman.conf.d/}
│       ├── usr/share/kittylinux/installer/{kittylinux-welcome.desktop,limine.default,...}
│       ├── usr/share/pixmaps/kittylinux.png
│       └── usr/share/plymouth/themes/kittylinux/
├── packages/                         # forked + renamed PKGBUILDs (§5)
│   ├── linux-kitty/ linux-kitty-lto/ linux-kitty-rt/
│   ├── kittylinux-settings/ kittylinux-ananicy-rules/ khwd/
│   ├── proton-kitty/ wine-kitty/
│   ├── kittylinux-gaming-meta/ kittylinux-gaming-apps/
│   ├── kittylinux-keyring/ kittylinux-mirrorlist/ kitty-rate-mirrors/
│   ├── kittylinux-branding/          # os-release, logos, ascii, plymouth, fastfetch config
│   └── kittylinux-firefox-defaults/  # policies.json only
├── branding/                         # source artwork + export script
├── ci/
│   ├── build-packages.sh
│   ├── sweep-names.sh                # §5.7
│   └── build-iso.sh
├── tests/
│   ├── vm-install.py                 # §13.3 automated install test
│   └── profiles/                     # answer files for each desktop profile
├── news/                             # news items (Markdown → news.xml)
├── website/                          # static site + wiki source
├── CREDITS
├── LICENSE                           # GPL-3.0-or-later (KittyLinux's own code)
└── README.md
```

---

## 10. Build Instructions

On an Arch-based build host:

```bash
sudo pacman -S --needed archiso devtools git
```
```bash
git clone <kittylinux repo> && cd kittylinux
```
1. **Build and sign the packages** (first build, or whenever a fork changes):
   ```bash
   ./ci/build-packages.sh
   ```
   ```bash
   ./ci/sweep-names.sh
   ```
2. **Build the ISO**:
   ```bash
   sudo mkarchiso -v -w /tmp/archiso-tmp -o ./out ./iso
   ```
3. **Test in a VM** (UEFI):
   ```bash
   run_archiso -u -i ./out/kittylinux-*.iso
   ```
4. **Write to USB**:
   ```bash
   sudo dd if=./out/kittylinux-YYYY.MM.DD-x86_64.iso of=/dev/sdX bs=4M status=progress oflag=sync
   ```
5. Clean up between builds: `sudo rm -rf /tmp/archiso-tmp`.

---

## 11. Source, Credits & Legal

### 11.1 Publishing the source
- **Public git repo** on GitHub or Codeberg with the whole tree from §9 (`iso/`, `packages/`,
  `branding/`, `ci/`, `tests/`, `news/`, `website/`).
- **License for KittyLinux's own code** (scripts, configs, PKGBUILDs, CI): **GPL-3.0-or-later**,
  in the root `LICENSE` file. Every script starts with an SPDX header:
  ```bash
  # SPDX-License-Identifier: GPL-3.0-or-later
  # Copyright (C) 2026 KittyLinux contributors
  ```
- **Artwork** (logo, wallpapers, Plymouth theme): **CC BY-SA 4.0**, in `branding/LICENSE`.
  The KittyLinux name and logo are reserved as the project's marks; forks must rename.
- **GPL compliance for rebuilt packages**: the `packages/` tree has the full PKGBUILDs + every patch,
  and each repo snapshot keeps the `*.src.tar.gz` source packages for at least 3 years
  (as monthly `sources-YYYY.MM` releases on GitHub, see §13.0).

### 11.2 Giving credit
- `CREDITS` (in the repo root, also installed as `/usr/share/doc/kittylinux/CREDITS`) lists every
  upstream project, its license and a link:
  Arch Linux (packages, archiso, pacman), CachyOS (kernel patches, settings, hardware detection,
  gaming packages), BORE scheduler, sched-ext / scx, Proton (Valve) / Wine, Limine, Plymouth,
  paru, ananicy-cpp, VinegarHQ (Sober/Vinegar, via Flathub), fastfetch.
- README "Thanks" line, e.g.: *"Built on Arch Linux packages, with performance work from CachyOS."*
  This is credit in the docs, not branding in the OS, so it's allowed by §5.7.
- Every upstream `LICENSE`/`COPYING` file and copyright header stays unchanged.

### 11.3 Releases
- Every ISO ships with:
  - `kittylinux-YYYY.MM.DD-x86_64.iso.sha256`
  - `kittylinux-YYYY.MM.DD-x86_64.iso.sig` (GPG signature with the release key)
  - A git tag `iso-YYYY.MM.DD` pointing at the exact source it was built from
- The release key's fingerprint is published on the website, in the README and in `kittylinux-keyring`.
- How to verify (in the README and on the download page):
  ```bash
  sha256sum -c kittylinux-*.iso.sha256
  ```
  ```bash
  gpg --verify kittylinux-*.iso.sig kittylinux-*.iso
  ```

### 11.4 Trademarks & third-party apps
- Never use Arch's name or triangle logo or CachyOS's name or logo in branding.
- Firefox is shipped unmodified, under its own name and logo, which Mozilla allows.
- Roblox (Sober/Vinegar) is installed from Flathub as third-party apps. It is not redistributed in
  KittyLinux repos.

---

## 12. Roadmap: How KittyLinux Gets Made

Each phase produces something usable. Phase 1 alone gives a working, bootable KittyLinux.

| Phase | What gets done | What it needs |
|---|---|---|
| **1. Prototype ISO** | archiso profile + `startinstallbn`, `kitty-suite`, `kitty-welcome`, `kitty-update`, `kitty-news`, branding. Uses the plain Arch repos (no forks yet). Installs and boots in a VM. | An Arch-based PC, QEMU/virt-manager |
| **2. Small forks** | `kittylinux-branding`, `kittylinux-settings`, `kittylinux-ananicy-rules`, `khwd`, `kittylinux-gaming-meta`, `kittylinux-gaming-apps`, `kittylinux-keyring`, `kittylinux-mirrorlist`, `kitty-rate-mirrors`. These build in minutes. | Release + package GPG keys, a local repo folder |
| **3. Hosting** | Create the free accounts from §13.0 (GitHub org, Pages repo, `repo` repo) and upload the first repo + ISO. No domain needed. | $0 |
| **4. Heavy forks** | `linux-kitty` (+lto, +rt), `proton-kitty`, `wine-kitty`. A kernel takes ~30–60 min to build, Proton takes hours. | A strong build machine (8+ cores, 32 GB RAM, 200 GB SSD) or a self-hosted CI runner |
| **5. Automation** | A nightly CI job: pull upstream → apply rename rules → build in a clean chroot → name sweep (§5.7) → VM install test (§13.3) → sign → publish. | GitHub Actions/Forgejo Actions + the build machine as a runner |
| **6. Optimised repos** | v3 / v4 / znver4 rebuilds (§5.6). | Same machine, ~3× the build time |
| **7. Public release** | Website, wiki, forum/Discord, first monthly ISO, news feed live. | Time, a few testers |

The KittyLinux **tools** (KittyUSB, KittyUpdate, KittyHWD, KittyTune, KittyKernel, KittyGame,
KittySnap, KittyRepair, KittyInfo) follow their own order in six stages: see [ROADMAP.md](ROADMAP.md).

### 12.1 Release cycle
- **Packages**: rolling, published as soon as CI passes.
- **ISO**: monthly (first week of the month), so new installs don't need a huge first update.
- **Kernels**: follow upstream stable within ~3 days. The LTO and RT variants may lag a little.

---

## 13. Project Infrastructure

### 13.0 Hosting: GitHub only (free, no domain, no full name needed)

Everything is hosted on GitHub. No other hosting service is used.

The project lives under the GitHub organization `KittyLinux` (moved from the personal account
`auser101` on 2026-12-16; old links redirect).

| What | Where on GitHub | Address |
|---|---|---|
| Source code | Organization `KittyLinux`, repo `kittylinux` | `https://github.com/KittyLinux/kittylinux` |
| Website, wiki, news feed | GitHub Pages (from the main repo) | `https://kittylinux.github.io/kittylinux` |
| **ISOs (main download)** | Releases, one release per ISO, tag `iso-YYYY.MM.DD` | `https://github.com/KittyLinux/kittylinux/releases/latest` |
| **Package repo** | Separate repo `KittyLinux/kittylinux-repo`, one rolling release per pacman repo (tags `kittylinux`, `kittylinux-v3`, `kittylinux-core-v3`, …) | `https://github.com/KittyLinux/kittylinux-repo/releases/download/$repo` |
| Source tarballs (GPL) | Repo `KittyLinux/kittylinux-repo`, one release per month, tag `sources-YYYY.MM` | `https://github.com/KittyLinux/kittylinux-repo/releases` |
| Bug tracker, forum | Issues + Discussions | in the main repo |
| Build CI | GitHub Actions (light jobs) + your own PC as a self-hosted runner (kernels, Proton, Wine) | — |

Packages live in a **separate** repo (`KittyLinux/kittylinux-repo`) so the hundreds of package releases don't
bury the ISO releases on the main repo's Releases page.

**The ISO download link** used everywhere (website, README, wiki) is
`https://github.com/KittyLinux/kittylinux/releases/latest`. It always points to the newest ISO.

**GitHub limits to respect**
- **Max 2 GiB per file.** The TTY-only live ISO should be ~1.2–1.6 GB, which fits.
  CI fails the release if the ISO grows past 1.9 GiB.
- **Max 1000 files per release.** CI deletes superseded package files from each rolling repo
  release and keeps only the current version + 1 previous (for rollback), so a release stays
  far below the limit.
- **GitHub Pages: max 1 GB for the whole site**, so ISOs and packages never go there; only the
  website, wiki and `news.xml`.
- **`:` in file names gets renamed** by GitHub Releases, which breaks package files with an epoch
  (e.g. `wine-1:10.0-1`). Forked KittyLinux packages therefore **never use an epoch**.
- **No mirror network.** GitHub serves downloads from its own CDN, which is fast worldwide. A second
  mirror can be added to the mirrorlist later without changing anything else.

**`kittylinux-mirrorlist`** (`/etc/pacman.d/kittylinux-mirrorlist`):
```ini
## GitHub Releases
Server = https://github.com/KittyLinux/kittylinux-repo/releases/download/$repo
```
(GitHub release asset URLs are flat, which is why there is no `/$arch` folder. KittyLinux is
x86_64-only.)

**Uploading (in CI)**
- `gh release upload <tag> <files> --clobber`, authenticated with the built-in `GITHUB_TOKEN`
  (no personal token needed).
- Order: packages first, then the `.db`/`.files` databases + their `.sig` signatures **last**, so users
  never see a database that points to files not uploaded yet.
- Note: `repo-add` creates `kittylinux.db` as a symlink to `kittylinux.db.tar.zst`. Upload the
  **real file under the name `<repo>.db`** (and `<repo>.files`), since Releases can't store symlinks.

**Privacy (no full name needed)**
- GitHub only needs a username + email. Leave the profile "Name" field empty or use a nickname.
- Settings → Emails → turn on **"Keep my email addresses private"** and **"Block command line pushes
  that expose my email"**. Commit with the `…@users.noreply.github.com` address.
- Copyright lines say `KittyLinux contributors` (§11.1). The GPG key is named `KittyLinux Release Key`.

**Adding a domain later:** buy one (~€10/year) and point it at GitHub Pages. Then release new
`kittylinux-branding` (os-release URLs) and `kittylinux-firefox-defaults` (homepage). Downloads and
packages can stay on GitHub Releases.

### 13.1 Website (`website/`, static site)
- Pages: Home (logo, a short pitch, screenshots), Download (ISO + checksum + signature + verify
  instructions), News, Wiki, Source (repo link), Credits.
- Hosted free on GitHub Pages at `https://kittylinux.github.io/kittylinux` (§13.0). The Download button links to `https://github.com/KittyLinux/kittylinux/releases/latest`.

### 13.2 Wiki
Minimum pages for launch:
- Installation guide (with screenshots of every `startinstallbn` screen)
- Dual-boot with Windows
- `kitty-suite` profiles explained
- Gaming guide (Steam/Proton-Kitty, Heroic, Lutris, MangoHud, gamemode)
- Roblox on KittyLinux (Sober + Vinegar)
- Anti-cheat / EAC notes
- NVIDIA guide
- Snapshots & rolling back (Limine + Snapper)
- Updating safely (`kitty-update`, `kitty-news`)
- Building from source (§10)

### 13.3 Automated testing (`tests/`)
- `tests/vm-install.py` boots the new ISO in QEMU (UEFI via OVMF, and BIOS), runs `startinstallbn`
  in an unattended mode (`startinstallbn --answers tests/profiles/<profile>.conf`), reboots, and checks:
  - the system boots to the expected target (graphical or `multi-user`)
  - the display manager service is running (GUI profiles)
  - `uname -r` ends in `-kitty`
  - `flatpak remotes` lists `flathub`
  - the name sweep finds 0 hits on the installed system
- Runs once per profile: `plasma`, `gnome`, `xfce`, `hyprland`, `sway`, `i3`, `ssh-server`, plus
  `plasma + LUKS` and `plasma + alongside` (with a dummy NTFS partition).
- A release is blocked if any profile fails.

### 13.4 News feed (`news/`)
- One Markdown file per item, with front matter `title`, `date`, `tags` (`manual-action` if the user
  has to do something).
- CI turns them into `https://kittylinux.github.io/kittylinux/news.xml`, which `kitty-news` (§3.E) reads.
- `news.xml` is published to GitHub Pages together with the website.

### 13.5 Bug tracker & community
- Issues on the git host, with templates: *Bug*, *Hardware not working*, *Package request*.
  The templates ask for `fastfetch` output, `khwd --list`, and the installer log if relevant.
- Forum or Discord with channels: support, gaming, showcase, development.

---

## 14. Open Decisions
1. ~~Browser~~ **Decided:** upstream `firefox` from Arch `[extra]`, not forked (§5.5).
2. **Optimised repos at launch**: ship v3/v4/znver4 from day one, or add them in phase 6 (§12)?
3. ~~Domain~~ **Decided:** no domain for now. Everything is hosted free on GitHub only (§13.0). A domain (~€10/year) can be added later.
4. **Secure Boot**: ship a signed shim/Limine setup by default, or leave it to `sbctl` + `-eac`?
5. ~~Git host~~ **Decided:** GitHub (needed for the free Pages site, Releases and CI in §13.0).
6. **Community**: forum, Discord, Matrix, or a combination?
