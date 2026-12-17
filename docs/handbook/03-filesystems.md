# 3. File systems and mounting

A partition is just space. A **file system** organizes that space into files and folders. You'll make
two: FAT32 on the EFI system partition, and Btrfs for KittyLinux. Then you **mount** them: attach them
to folders, so that the new system appears under `/mnt`.

## Making the file systems

| Device | File system | Tool | Label |
|---|---|---|---|
| `$ESP` | FAT32 | `mkfs.fat`, with `-F 32` for FAT32 | `EFI` |
| `$DEV` | Btrfs | `mkfs.btrfs` | `KittyLinux` |

Both tools take the label with `-n` or `-L`: check `man mkfs.fat` and `man mkfs.btrfs` for which is
which. `mkfs.btrfs` refuses a device that already holds a file system; `-f` overrides that.

`lsblk -f "$DISK"` shows the file systems and labels. Check it before you go on.

## Btrfs subvolumes

Btrfs can split one file system into **subvolumes**: separate folder trees that can be mounted on
their own and snapshotted on their own. KittyLinux uses five. A subvolume's name starts with `@` by
convention:

| Subvolume | Mounted at | Holds | Why it's separate |
|---|---|---|---|
| `@` | `/` | The system | Snapper snapshots this one before every update |
| `@home` | `/home` | Your files | Rolling back the system never touches your files |
| `@snapshots` | `/.snapshots` | The snapshots of `@` | Old snapshots survive when you roll back `@` |
| `@var_log` | `/var/log` | Logs | After a rollback you can still read what went wrong |
| `@var_cache_pkg` | `/var/cache/pacman/pkg` | Downloaded packages | Gigabytes you don't want in every snapshot |

Subvolumes are created inside a mounted Btrfs file system. So mount the whole file system somewhere
first, create the five subvolumes, and unmount it again:

```
mount "$DEV" /mnt
btrfs subvolume create /mnt/@
```

Create the other four the same way, check them with `btrfs subvolume list /mnt`, then `umount /mnt`.

## Mount options

Every Btrfs mount gets these options:

| Option | What it does |
|---|---|
| `compress=zstd:3` | Compresses files as they're written. Saves space and often reads faster. |
| `noatime` | Doesn't write to the disk every time a file is merely read. |
| `space_cache=v2` | Keeps track of free space quickly. |
| `subvol=<name>` | Which subvolume to mount. Without it you'd get the top of the file system. |

Options go after `-o`, separated by commas with no spaces. Save the common ones:

```
OPTS=compress=zstd:3,noatime,space_cache=v2
```

## Mounting the new system

The order matters. `/mnt` must be mounted first, because the other mount points are folders *inside*
it, and they don't exist until `@` is mounted and you create them:

1. Mount `@` at `/mnt`:

   ```
   mount -o "$OPTS,subvol=@" "$DEV" /mnt
   ```

2. Create the folders `/mnt/boot`, `/mnt/home`, `/mnt/.snapshots`, `/mnt/var/log` and
   `/mnt/var/cache/pacman/pkg`. One `mkdir -p` can make them all.
3. Mount the other four subvolumes at their folders, like step 1 (see the table above).
4. Mount the EFI system partition at `/mnt/boot`, with the option `umask=0077`. FAT can't store who
   owns a file, so `umask` decides: `0077` means only root can read it. Without it, every user could
   read the boot files, and `bootctl` and Limine warn about that.

Check the result with `findmnt -R /mnt` (or `lsblk "$DISK"`). You should see six mounts.

## Check

```
kitty-check mount
```
