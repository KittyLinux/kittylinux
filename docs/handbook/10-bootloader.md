# 10. The bootloader

Still inside the new system.

When a UEFI computer starts, the firmware looks in its **boot entries** (stored in the computer's
NVRAM, not on the disk) for an EFI program to run, on an EFI system partition. That program is the
**bootloader**. It shows a menu, loads the kernel and the initramfs from `/boot` into memory, and
starts the kernel with a **command line**: options that tell it, among other things, where your
system is.

You need three things: the bootloader's EFI program on the ESP, a boot entry pointing at it, and the
bootloader's config file. Pick **one** bootloader: Limine (KittyLinux's default) or systemd-boot.

## The kernel command line

Both bootloaders need it, so work it out first. The options:

| Option | Meaning |
|---|---|
| `root=` | Which file system is `/`. Without encryption: `UUID=` and the Btrfs file system's UUID (the same one as in fstab). With encryption: `/dev/mapper/cryptroot`. |
| `rd.luks.name=` | **Only with encryption.** Tells `sd-encrypt` what to unlock and what to call it: `<UUID of the LUKS partition>=cryptroot`. This is the UUID of `$ROOT` itself (type `crypto_LUKS` in `lsblk -f`), not of the Btrfs inside it. |
| `rootflags=subvol=@` | `/` is the subvolume `@`, not the top of the file system |
| `rw` | Mount `/` writable |
| `quiet splash` | Hide kernel messages and show the Plymouth splash instead. Leave them out to watch the start-up text, which helps if something fails. |

Write your command line down, or into a variable. The `blkid ... >>` trick from chapter 5 works here
too.

## Limine

Limine's EFI program comes with the `limine` package, in `/usr/share/limine/BOOTX64.EFI`.

1. **The EFI program.** Copy it to `/boot/EFI/limine/` (make the folder first). Also copy it to
   `/boot/EFI/BOOT/BOOTX64.EFI`: that's the **fallback path**, which the firmware tries when it has no
   boot entry at all. Some computers forget their entries; this keeps them bootable. Leave the
   fallback out if the ESP is shared with another system that uses it.

2. **The boot entry.** `efibootmgr` writes it into NVRAM. It needs the disk, the ESP's partition
   number, a name, and the path of the EFI program *as UEFI writes it*: from the root of the ESP,
   with backslashes. Set `DISK` again first (you're in a new shell):

   ```
   efibootmgr --create --disk "$DISK" --part 1 --label KittyLinux --loader '\EFI\limine\BOOTX64.EFI' --unicode
   ```

   `efibootmgr` alone lists the entries and the boot order. KittyLinux should be first.

3. **The config file**, `/boot/limine.conf`. Limine reads it from the same partition. It has global
   options at the top, then one entry per menu item:

   - Global options: `timeout: 3` (seconds before it starts the default entry). Optional, for the
     KittyLinux look: `backdrop: 1A1A1A` and `interface_branding: KittyLinux`.
   - An entry starts with a line `/` + its name, for example `/KittyLinux`. Under it, indented:
     - `protocol: linux`
     - `path:` the kernel, as `boot():/vmlinuz-<kernel>`. `boot():` means "the partition this
       config file is on". `ls /boot` shows the exact file names.
     - `module_path:` the initramfs, the same way (`initramfs-<kernel>.img`)
     - `cmdline:` your kernel command line

   Installed more than one kernel? Add an entry for each. Windows on the same ESP? An entry with
   `protocol: efi` and `path: boot():/EFI/Microsoft/Boot/bootmgfw.efi` starts it.

4. **Updates.** pacman updates the `limine` package, but not your copies on the ESP. A **pacman hook**
   fixes that: a file in `/etc/pacman.d/hooks/` (make the folder) ending in `.hook`, for example
   `99-limine.hook`. Read `man alpm-hooks`. Yours needs:

   - a `[Trigger]` section: operations `Install` and `Upgrade`, type `Package`, target `limine`,
   - an `[Action]` section: a `Description`, `When = PostTransaction`, and an `Exec` line that copies
     `/usr/share/limine/BOOTX64.EFI` over both your copies. `Exec` runs one program, not a shell, so
     wrap two commands in `/bin/sh -c '...'` with `&&` between them.

## systemd-boot (instead of Limine)

systemd-boot is part of systemd, so it's already installed.

1. `bootctl install` copies its EFI program to the ESP (and the fallback path) and creates the boot
   entry. No `efibootmgr` needed.
2. `systemctl enable systemd-boot-update.service`: updates the copy on the ESP after systemd updates.
3. `/boot/loader/loader.conf`: global settings, one per line, `key value` with spaces. Set `default`
   to your entry's file name, `timeout 3`, and `editor no` (otherwise anyone at the keyboard can edit
   the command line and get a root shell).
4. One file per entry in `/boot/loader/entries/`, for example `kittylinux.conf`, with `title`, `linux`
   (the kernel, as a path from the root of the ESP: `/vmlinuz-<kernel>`), `initrd` (the initramfs, the
   same way) and `options` (the command line).

`bootctl list` shows the entries systemd-boot sees, and warns about missing files.

## Check

```
kitty-check boot
```

It reads your config, checks that every kernel and initramfs it names exists, and that the command
line points at your disk.
