# 11. Finishing and first boot

## The last check

On console 2:

```
kitty-check all
```

Every stage must pass. Warnings (`[WARN]`) are things that work but differ from what KittyLinux usually
does; read them and decide. Failures (`[FAIL]`) will most likely stop the system from starting.

## Leaving

1. Type `exit` to leave the new system.
2. Unmount everything under `/mnt`: `umount` with `-R` (recursive) does all six at once.
3. With encryption: lock the partition again with `cryptsetup close cryptroot`.
4. `reboot`, and take out the USB stick when the screen goes dark.

## The first start

What you should see:

1. The Limine or systemd-boot menu, which starts KittyLinux after 3 seconds.
2. With encryption: the passphrase prompt (in your keyboard layout).
3. The KittyLinux splash.
4. Your login screen, or the text login.

Then log in with your own account and check your work:

| Command | Should show |
|---|---|
| `cat /etc/os-release` | `NAME="KittyLinux"` |
| `findmnt -t btrfs,vfat` | Your six mounts |
| `swapon --show` | `/dev/zram0` |
| `sudo whoami` | `root` |
| `systemctl --failed` | `0 loaded units listed` |
| `ping -c 3 archlinux.org` | Replies |
| `sudo ufw status` | `Status: active` |
| `snapper list` | The config works (snapshots come with the first `kitty-update`) |

## If it doesn't start

Nothing is lost: you can always get back in from the ISO.

1. Start the ISO again.
2. With encryption: `cryptsetup open` the partition as `cryptroot` again.
3. Mount everything as in chapter 3 (no `mkfs` and no `btrfs subvolume create`: those would erase
   your work).
4. Run `kitty-check all`. Then `arch-chroot /mnt` and fix what it reports.

Where it stops tells you where to look:

| Stops at | Look at |
|---|---|
| The firmware, "no bootable device" | Chapter 10: the EFI program, the boot entry, the fallback path |
| The boot menu, with an error about a missing file | Chapter 10: the file names in the config |
| An emergency shell, "can't find root device" or a timeout waiting for a device | Chapter 10's command line (the UUIDs), then chapter 7's hooks |
| An emergency shell after the root is found | Chapter 5: fstab. `journalctl -xb` shows which mount failed. |
| The login screen doesn't come | Chapter 9: the login screen service and the default target |

See also [Troubleshooting](../troubleshooting.md).

## Done

You installed KittyLinux the hard way. Continue with [After installing](../after-install.md).
