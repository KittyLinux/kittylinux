# 5. Writing fstab

Right now the new system's file systems are mounted because *you* mounted them. When KittyLinux starts
on its own, it reads `/etc/fstab` (the **f**ile **s**ystem **tab**le) to know what to mount where. A
missing or wrong line there means a system that doesn't start, or starts without your files.

Other guides run `genfstab` here. You write it yourself, in `/mnt/etc/fstab`.

## The format

One line per mount, six fields separated by spaces or tabs. Lines starting with `#` are comments.

```
<what>          <where>   <type>  <options>                     <dump>  <pass>
UUID=1234-ABCD  /boot     vfat    umask=0077                    0       2
```

| Field | Meaning |
|---|---|
| what | The file system, best given as `UUID=<uuid>`. Device names like `/dev/sda2` can change when you add a disk; UUIDs don't. |
| where | The mount point in the new system: `/`, `/home`, ... (not `/mnt/...`: the new system doesn't know about `/mnt`) |
| type | `btrfs` or `vfat` |
| options | The same options you used with `mount -o`, comma-separated |
| dump | Always `0` (an old backup tool) |
| pass | When to check the file system at start-up: `1` for `/`, `2` for others, `0` for never. Btrfs is never checked this way, so it gets `0`. FAT gets `2`. |

## The UUIDs

`blkid` or `lsblk -f` show every file system's UUID. There are two you need:

- the UUID of the **Btrfs file system**: the one on `$DEV`. With encryption, that's the UUID of
  `/dev/mapper/cryptroot`, not of the LUKS partition: fstab mounts what's inside, after unlocking.
- the UUID of the **EFI system partition** (`$ESP`): short, like `1234-ABCD`.

UUIDs are long and easy to mistype. Let the shell write them for you, then edit the file around them:

```
blkid -s UUID -o value "$DEV" >> /mnt/etc/fstab
```

`>>` adds to the end of the file. (A single `>` would replace the whole file.)

## What to write

Six lines:

- one for each of the five Btrfs subvolumes, all with the same UUID, each with its own mount point
  and its own `subvol=` option, plus the options from chapter 3,
- one for the EFI system partition at `/boot`.

For the subvolumes, use `subvol=/@` style names and **not** `subvolid=`. A snapshot rollback replaces
`@` with a copy that has a new ID, and a line with the old ID would no longer find it.

When you're done, check the syntax with `findmnt --verify --tab-file /mnt/etc/fstab`. It may warn
that the targets don't exist (it checks against the live system, not `/mnt`), but it must not report
parse errors or unknown sources.

## Check

```
kitty-check fstab
```

It compares your file with what's mounted under `/mnt`, line by line.
