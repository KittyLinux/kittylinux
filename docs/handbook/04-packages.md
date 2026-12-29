# 4. Installing the packages

Now you fill `/mnt` with software. `pacman`, the package manager, downloads packages and installs
them. `pacstrap` runs pacman for a system under another folder: the new system under `/mnt`.

## Mirrors

Arch Linux packages come from **mirrors**: servers around the world with copies of the repository.
The list of mirrors is `/etc/pacman.d/mirrorlist`, and pacman uses them from the top down. `reflector`
writes that file with the fastest mirrors it finds:

```
reflector --latest 20 --protocol https --sort rate --save /etc/pacman.d/mirrorlist
```

This takes a minute. Look at the file afterwards: each `Server =` line is one mirror.

## pacman.conf

`/etc/pacman.conf` says which repositories pacman uses. KittyLinux has its own settings: 10 downloads
at once, colours, the `multilib` repository (32-bit libraries that Steam and Wine need), and
`NoExtract` lines that keep Arch's `os-release` from replacing KittyLinux's. Start from that file:

```
cp /usr/share/kittylinux/installer/pacman.conf /etc/pacman.conf
```

KittyLinux's own packages (`kittylinux-branding`, `khwd` and the others) aren't in the Arch
repositories. The ISO carries them in the folder `/opt/kittylinux/repo`. Open `/etc/pacman.conf` in
your editor and add a repository section for them:

- The section is called `[kittylinux]`, like the repository's database file in that folder.
- It needs a `Server` line. A server can be a folder: `file://` followed by the full path.
- These packages aren't signed in that folder, so it needs `SigLevel = Optional TrustAll`.
- It goes **above** `[core]`. pacman takes a package from the first repository that has it, and
  KittyLinux's packages must win over Arch's packages with the same name.

Save it, then refresh the package lists with `pacman -Sy`. `pacman -Sl kittylinux` must now list
the KittyLinux packages. If it says the database doesn't exist, check the section name and the path.

## Signing keys

pacman checks every package's signature against a keyring. Update Arch's keys on the live system
first, because the ISO's copy may be older than packages signed since:

```
pacman -S archlinux-keyring
```

Some KittyLinux packages (like the kernel `linux-kitty`) are signed with the KittyLinux key. Install
`kittylinux-keyring` on the live system the same way, then add its keys to the keyring with
`pacman-key --populate kittylinux`. Without this, pacman refuses those packages. (On an older ISO
without `kittylinux-keyring`, skip this, leave it out of the list below, and pick another kernel.)

## Choosing the packages

Here you decide what your system is. Read each group and pick:

| What | Packages | Notes |
|---|---|---|
| The base system | `base` | The minimal Linux userland: shell, coreutils, systemd, pacman |
| A kernel | `linux-kitty` + `linux-kitty-headers` | KittyLinux's own kernel (BORE scheduler, tuned for games). It's signed with the KittyLinux key, so it needs the keyring step above. Or `linux-zen`, `linux`, `linux-lts`, each with its `-headers`. Headers let drivers like NVIDIA's be built. |
| Firmware | `linux-firmware`, `linux-firmware-marvell`, `wireless-regdb` | Drivers for Wi-Fi, graphics and more need it. The last one has each country's Wi-Fi rules (5 GHz) |
| CPU microcode | `amd-ucode` or `intel-ucode` | Bug fixes for your CPU, loaded at start-up. `grep -m1 'model name' /proc/cpuinfo` says which you have. |
| File system tools | `btrfs-progs dosfstools` | Checking and repairing Btrfs and FAT |
| Encryption | `cryptsetup` | Only if you encrypted in chapter 2. Without it, the system can't unlock itself. |
| Network | `networkmanager` | Without it the new system has no internet |
| Admin | `sudo` | Running commands as root from your account |
| An editor | `nano`, `vim` or `neovim` | The new system has none otherwise. You'll need one in chapter 6. |
| KittyLinux | `kittylinux-branding kittylinux-settings kittylinux-ananicy-rules kittylinux-tools kittylinux-mirrorlist kittylinux-keyring khwd` | What makes it KittyLinux: name and logo, tuning, `kitty-update`, the online repository and its key, the driver tool |
| Tuning | `zram-generator ananicy-cpp scx-scheds` | Compressed swap in RAM, CPU priorities for games, faster schedulers |
| Snapshots | `snapper` | Chapter 9 |
| Boot splash | `plymouth` | Chapter 7 |
| Firewall | `ufw` | Chapter 9 |
| Bootloader | `limine efibootmgr` | Or just `efibootmgr` for systemd-boot (which comes with `base`). Chapter 10. |
| Shell | `fish` | KittyLinux's default user shell |
| Sound | `pipewire pipewire-pulse pipewire-alsa pipewire-jack wireplumber sof-firmware` | With any desktop. Many newer laptops have no sound without `sof-firmware`. Listing `-pulse` and `-jack` stops pacman from picking `jack2`, which conflicts later. |
| A desktop | see below | Or none, for a text-only system |

Desktops:

| Desktop | Packages | Login screen |
|---|---|---|
| KDE Plasma | `plasma-desktop kitty dolphin sddm xdg-desktop-portal-kde` | `sddm` |
| GNOME | `gnome-shell gnome-control-center nautilus kitty gdm xdg-desktop-portal-gnome` | `gdm` |
| Xfce | `xfce4 xfce4-goodies kitty lightdm lightdm-gtk-greeter xdg-desktop-portal-gtk` | `lightdm` |
| Hyprland | `hyprland kitty waybar wofi dunst xdg-desktop-portal-hyprland polkit-kde-agent` | none |
| Sway | `sway kitty waybar wofi dunst xdg-desktop-portal-wlr polkit-kde-agent` | none |

Add what you like on top: `pacman-contrib` (old-package cleanup, chapter 9), `flatpak` (apps from
Flathub), `firefox`, `git`, `base-devel`, `man-db`, `fastfetch`... You can always
install more later with `pacman`.

Don't add `limine-mkinitcpio-hook` or `limine-snapper-sync`. They write the Limine menu for you, which
is what the guided installer uses. In the advanced install you write the menu yourself (chapter 10).

## Installing

`pacstrap -K /mnt <packages...>` installs the packages into `/mnt`. `-K` gives the new system its own
fresh keyring instead of copying the live system's.

Type your whole list on one line, or split it over several lines with a `\` at the end of each line
except the last. It downloads 1 to 3 GB, depending on your choices.

If pacstrap stops with `target not found: <name>`, that package doesn't exist (check the spelling) or
isn't in the repositories right now. Fix the list and run it again.

## Check

```
kitty-check packages
```
