# 7. The initramfs

When the computer starts, the bootloader loads two files: the **kernel** and the **initramfs**. The
initramfs is a tiny system in RAM. Its job is to find your disk, unlock it if it's encrypted, mount
the Btrfs subvolume `@`, and hand over to the real system. If it can't, you end up in an emergency
shell.

`mkinitcpio` builds it, from **hooks**: each hook adds programs, drivers and start-up steps. Which
hooks, in which order, is set in `/etc/mkinitcpio.conf`. Rather than edit that file (pacman updates
it), KittyLinux puts its own settings in a drop-in file that's read after it:
`/etc/mkinitcpio.conf.d/kittylinux.conf`.

## The hooks

KittyLinux uses the **systemd-based** initramfs. Its hooks, in order:

| Hook | What it adds |
|---|---|
| `base` | The basic tools: a shell, `mount`, ... |
| `systemd` | systemd as the init of the initramfs. Everything after it is systemd-style. |
| `plymouth` | The boot splash, with the KittyLinux logo |
| `autodetect` | Shrinks the image to the drivers this computer actually needs. Hooks before it get everything. |
| `microcode` | The CPU microcode update, loaded first |
| `modconf` | Your settings from `/etc/modprobe.d` |
| `kms` | Graphics drivers early, so the splash and the passphrase prompt can be shown |
| `keyboard` | Keyboard drivers, so you can type the passphrase (USB keyboards included) |
| `sd-vconsole` | Your keyboard layout from `/etc/vconsole.conf`. Without it, the passphrase is typed in US layout. |
| `block` | Disk drivers: NVMe, SATA, USB, virtual disks |
| `sd-encrypt` | **Only with encryption:** unlocks LUKS. Needs the disk drivers and the keyboard, so it goes after both. |
| `filesystems` | File system drivers, Btrfs included. Must come after anything that makes the device it mounts. |
| `fsck` | File system checks. (Btrfs doesn't use it, but the FAT partition does.) |

The order is the point of the table: each hook relies on the ones before it.

## Writing it

Write `/etc/mkinitcpio.conf.d/kittylinux.conf` with one line:

```
HOOKS=(...)
```

with the hooks from the table inside the brackets, in order, separated by spaces. A `#` line on top
saying what the file is helps future you.

## The splash

`plymouth-set-default-theme` picks the splash theme. Set it to `kittylinux` (`-l` lists the ones you
have).

## Building

```
mkinitcpio -P
```

`-P` builds the initramfs for every kernel you installed (one "preset" per kernel). It must end
without `ERROR`. Warnings about missing firmware for hardware you don't have (`qla2xxx`, `aic94xx` and
the like) are normal. Afterwards there's an `initramfs-<kernel>.img` in `/boot` for each kernel.

Change the hooks later? Run `mkinitcpio -P` again: the old image doesn't update itself.

## Check

```
kitty-check initramfs
```
