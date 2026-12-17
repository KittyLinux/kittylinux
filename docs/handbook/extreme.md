# Extreme install

The extreme install is the [advanced install](README.md) with the handbook taken away. You get
this page: a list of what has to be true when you're done. *How* you get there is up to you.

## The rules

- Don't read the handbook chapters, the [manual install guide](../advanced-install.md) or the
  guided installer's code. `man` pages and the [Arch Wiki](https://wiki.archlinux.org) are allowed.
- No `genfstab`, no `archinstall`, no `startinstallbn`.
- `kitty-check --extreme <stage>` tells you **PASS** or **FAIL** for a stage. It doesn't tell you
  what's wrong.
- UEFI only.

Run `kitty-check --extreme all` before you reboot. Then reboot, and see.

## The goals

**disk**

- The computer started the ISO in UEFI mode.
- One disk has a GPT partition table with two partitions: an *EFI System* partition of at least
  300 MiB (1 GiB is better), and a *Linux filesystem* partition with the rest.
- Optional: the Linux partition is LUKS2-encrypted, and unlocked as `/dev/mapper/cryptroot`.

**mount**

- The Linux partition (or what's inside the LUKS container) is Btrfs, with the subvolumes `@`,
  `@home`, `@snapshots`, `@var_log` and `@var_cache_pkg`.
- They are mounted under `/mnt` at `/`, `/home`, `/.snapshots`, `/var/log` and
  `/var/cache/pacman/pkg`, with zstd compression and `noatime`.
- The EFI System partition is FAT32, mounted at `/mnt/boot`, readable by root only.

**packages**

- `/mnt` has a base system, a kernel with its headers, the CPU microcode, `mkinitcpio`, the Btrfs
  tools, NetworkManager, sudo and a text editor.
- It's KittyLinux: `kittylinux-branding`, `kittylinux-settings` and `kittylinux-tools` are installed.
  They are on the ISO, in a pacman repository at `/opt/kittylinux/repo`.
- With encryption: `cryptsetup`.

**fstab**

- The new system mounts all six file systems by UUID at start-up, Btrfs subvolumes by name (never by
  id).

**system**

- The new system's pacman uses KittyLinux's settings (`/usr/share/kittylinux/installer/pacman.conf`)
  and the online `[kittylinux]` repository, never the ISO's folder.
- It has a time zone, a generated locale in `LANG`, a keyboard layout, a host name, and a hosts file
  that knows `localhost` and the host name.

**initramfs**

- The initramfs is systemd-based, has the boot splash, and can find (and unlock) your root file
  system. It's built for every installed kernel.

**users**

- root has a password. You have an account, with a password, a home folder and the fish shell, and it
  can use `sudo` through the `wheel` group.

**services**

- Snapper keeps snapshots of `/` in the `@snapshots` subvolume, no hourly ones, at most 10.
- Network, time sync, weekly SSD trim and the firewall start at boot, and the firewall is switched on.
- With a desktop: its login screen starts at boot.

**boot**

- A bootloader (Limine or systemd-boot) is on the EFI System partition, with a boot entry in the
  firmware, and a menu entry that starts your kernel with your initramfs on the right root
  subvolume. Limine updates reach the copy on the EFI partition.

## You're done when

The computer starts from the disk, without the USB stick, to a login prompt, and you can log in and
use `sudo`.
