# 2. Partitioning the disk

**This chapter erases the disk you chose.** Everything on it will be gone. Check `$DISK` once more
with `lsblk "$DISK"` before you start.

## What you're making

A disk holds a **partition table**, a short list at its start that says where each partition begins
and ends and what it's for. KittyLinux uses a **GPT** table (GUID Partition Table), which UEFI
computers expect.

You need two partitions:

| # | Size | Type | What it's for |
|---|---|---|---|
| 1 | 1 GiB | EFI System | The **EFI system partition** (ESP). UEFI firmware can only read FAT file systems, so the bootloader, the kernels and the initramfs live here. It's mounted at `/boot`. |
| 2 | The rest | Linux filesystem | KittyLinux itself: the system, your files, the snapshots. |

The partition **type** is a label in the partition table. The firmware looks for the "EFI System"
type to find bootloaders, so it matters. (If your tool offers "Linux root (x86-64)" for partition 2,
that works too.)

Why 1 GiB? Each kernel with its initramfs takes 100 to 200 MiB. 1 GiB leaves room for two or three
kernels and a fallback initramfs for each.

## Doing it with fdisk

`fdisk` is an interactive partition editor. It changes nothing until you write the table, so you can
look around safely and quit with `q`. Start it on your disk:

```
fdisk "$DISK"
```

Inside, every command is one letter, and `m` lists them all. The ones you need:

| Key | What it does |
|---|---|
| `p` | Print the current partition table |
| `g` | Create a new, empty **GPT** table (this drops every partition) |
| `n` | New partition. It asks for the number, the first sector and the last sector. Enter accepts the default. For the last sector you can type a size like `+1G`. |
| `t` | Change a partition's type. `L` lists the types; you can type the number or the name's alias (`uefi`, `linux`). |
| `w` | **Write** the table to the disk and quit. This is the step that erases. |
| `q` | Quit without writing |

Make the GPT table, then partition 1 (1 GiB, type EFI System), then partition 2 (all the remaining
space, type Linux filesystem). If `fdisk` says the partition "contains a signature" and asks whether
to remove it, say yes: that's the old file system's leftovers. Print the table, check it, and write it.

Prefer something with a menu? `cfdisk "$DISK"` does the same with arrow keys. Like `fdisk`, it only
writes when you choose **Write** and type `yes`.

## Names for later

Run `lsblk "$DISK"` and find your two new partitions. Save their names:

```
ESP=...     # partition 1, for example /dev/nvme0n1p1
ROOT=...    # partition 2, for example /dev/nvme0n1p2
```

## Encryption (optional)

Encryption locks the KittyLinux partition with a passphrase. Without it, nobody can read your files,
even if the computer is stolen. You type the passphrase every time the computer starts. **If you
forget it, your files are gone for good.** The EFI system partition stays unencrypted: the firmware
must be able to read the bootloader.

Linux encrypts disks with **LUKS** and the tool `cryptsetup`. Two steps:

1. **Format** the partition as LUKS version 2. This erases it again and asks you to type `YES` (in
   capitals) and the passphrase twice:

   ```
   cryptsetup luksFormat --type luks2 "$ROOT"
   ```

2. **Open** it. That asks for the passphrase and makes the unlocked contents appear as a new device
   under `/dev/mapper/`. Name it `cryptroot`, because the later chapters use that name. Look up
   `open` in `man cryptsetup` for the command.

From now on, everything that would go on `$ROOT` goes on the unlocked device instead. Save its name:

```
DEV=/dev/mapper/cryptroot
```

Without encryption, `DEV` is the partition itself:

```
DEV=$ROOT
```

## Check

On console 2:

```
kitty-check disk
```
