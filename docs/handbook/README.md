# The KittyLinux Handbook (advanced install)

The advanced install sets up KittyLinux the slow way: **you do every step yourself**. You partition the disk,
make the file systems, mount them, choose the packages, and write every config file in a text editor.
Nothing is done for you, and there are no ready-made blocks to paste.

It's meant to be hard. At the end you'll know what every file in a working Linux system is for,
because you wrote it. `startinstallbn` offers three ways to install:

| Install | What you get | Difficulty |
|---|---|---|
| **Guided** | The installer asks a few questions and does everything. | Easy |
| **Advanced** | This handbook. It explains every step; you do them. | Hard |
| **Extreme** | A [list of goals](extreme.md) and nothing else. `kitty-check` only says PASS or FAIL. | Very hard |

If you just want KittyLinux on your computer, pick **Guided**. If you want to do it by hand but with
every command written out, use the [manual install guide](../advanced-install.md).

> **Some of these steps erase disks.** Back up anything you need first, and read every command before
> you press Enter.

## How the advanced install works

- **The handbook explains, you type.** Each chapter tells you what has to be true at the end, why, and
  which tools do it. Commands are written out only where a mistake would be dangerous or the tool is
  obscure. Config files are described, not printed: you open an editor (`nano` or `vim`) and write
  them.
- **No shortcuts.** Don't use `genfstab`, `sgdisk` one-liners or the guided installer's files. You
  may use the shell any way you like: variables, `blkid`, `>>` to drop a long UUID into a file before
  you edit it.
- **`kitty-check` tells you if you got it right.** After each chapter, run `kitty-check <stage>` on
  the live system. It looks at what you've done, says what's right and what's missing, and points
  to the chapter that explains it. It never changes anything.

## Reading the handbook on the live system

The ISO carries this handbook. Use two consoles:

| Console | Keys | Log in as | Use it for |
|---|---|---|---|
| 1 | `Alt`+`F1` | (logged in already) | Doing the work |
| 2 | `Alt`+`F2` | `root`, no password | Reading the handbook and running `kitty-check` |

```
kitty-handbook          # list the chapters
kitty-handbook 3        # read chapter 3 (q quits, / searches)
kitty-check fstab       # check one stage
kitty-check all         # check everything
```

You can start it from `startinstallbn` (pick **Advanced**), or by running `kitty-handbook --start`.
The extreme install starts with `kitty-handbook --extreme`.

Keep console 2 on the live system even when console 1 is inside the new system (`arch-chroot`,
chapter 6): `kitty-check` only exists on the live system, and it checks the new system under `/mnt`.

## What you'll build

The same system the guided installer makes, minus the shortcuts:

| Part | Advanced install |
|---|---|
| Firmware | UEFI only (BIOS: use the guided installer or the manual guide) |
| Disk | GPT: a 1 GiB EFI system partition + one partition for KittyLinux |
| Encryption | Optional: LUKS2 on the KittyLinux partition |
| File system | Btrfs with five subvolumes, zstd compression |
| Swap | zram (compressed swap in RAM, set up by `kittylinux-settings`) |
| Kernel | `linux-kitty` (KittyLinux's own), or `linux-zen`, `linux`, `linux-lts` |
| Initramfs | mkinitcpio, systemd-based, Plymouth splash |
| Bootloader | Limine (main path) or systemd-boot |
| Desktop | Your choice, or none |

## Chapters

| # | Chapter | Check |
|---|---|---|
| 1 | [Preparing the live system](01-prepare.md) | |
| 2 | [Partitioning the disk](02-disk.md) | `kitty-check disk` |
| 3 | [File systems and mounting](03-filesystems.md) | `kitty-check mount` |
| 4 | [Installing the packages](04-packages.md) | `kitty-check packages` |
| 5 | [Writing fstab](05-fstab.md) | `kitty-check fstab` |
| 6 | [Configuring the system](06-system.md) | `kitty-check system` |
| 7 | [The initramfs](07-initramfs.md) | `kitty-check initramfs` |
| 8 | [Users and sudo](08-users.md) | `kitty-check users` |
| 9 | [Snapshots, drivers and services](09-services.md) | `kitty-check services` |
| 10 | [The bootloader](10-bootloader.md) | `kitty-check boot` |
| 11 | [Finishing and first boot](11-finish.md) | `kitty-check all` |

## If you get stuck

- Read the chapter again, slowly. Then run `kitty-check` for that stage.
- `man <command>` explains every command. The [Arch Wiki](https://wiki.archlinux.org) explains
  everything else (another computer or phone helps here).
- Compare with the [manual install guide](../advanced-install.md), which has every command written
  out. That's allowed: it's your install. It just isn't the advanced install any more.
- Giving up is fine too: reboot the ISO and run `startinstallbn`.
