# Troubleshooting

Something's wrong? Find your problem below. If it isn't here, ask in
[Discussions](https://github.com/KittyLinux/kittylinux/discussions) or
[report a bug](https://github.com/KittyLinux/kittylinux/issues). Include what you did, what happened,
and the output of the commands in [Collecting information](#collecting-information).

## The installer

### "No internet"

- **Ethernet:** check the cable. The live system connects by itself.
- **Wi-Fi, live desktop:** open **Connect to Wi-Fi** on the desktop. It says so when the password is wrong,
  Wi-Fi is switched off, or the card has no driver.
- **Wi-Fi, text mode:** pick **wifi** in the installer's menu, then your network.
- **Wi-Fi card not listed at all:** some cards need firmware or drivers the live system doesn't have.
  Use a cable or a USB Wi-Fi adapter or phone tethering for the install.

### "This ISO is missing the KittyLinux package ..."

The ISO was built without KittyLinux's packages, for example with `mkarchiso` directly. Build it with
`./ci/build-iso.sh` (see [Building KittyLinux](building.md)), or download an official ISO.

### "Install alongside" isn't offered or refuses

The installer explains why. The usual reasons:

| Message | Fix |
|---|---|
| Needs UEFI mode | Restart and choose the **UEFI** entry of the USB stick |
| Needs a GPT disk | The disk uses MBR. Use manual partitioning, or another disk |
| No EFI partition / too small | Use manual partitioning to make a new EFI partition of 1 GiB, or install on another disk |
| BitLocker is on | Turn BitLocker off in Windows and wait until it's done |
| Windows is hibernated | Turn off Fast Startup in Windows, then **shut down** (not restart) |
| Not enough space | Free up space in the other system, or make the partition smaller in Windows Disk Management first |

### An install step failed

Choose **Save log to USB** and attach the log to a bug report. Common causes:

- **Installing packages** failed: usually a slow or broken mirror. Choose **Retry**. If it keeps
  failing, open the shell, run `reflector --latest 20 --protocol https --sort rate --save /etc/pacman.d/mirrorlist`,
  `exit`, and retry.
- **Signature errors** ("invalid or corrupted package", "unknown trust"): the live system's clock or keys
  are out of date. In the shell, run `timedatectl set-ntp true` and `pacman -Sy archlinux-keyring`,
  then retry. An ISO that's several months old can also cause this: download a newer one.

## Starting up

### The computer starts Windows (or nothing) instead of KittyLinux

Open the UEFI settings (often **F2** or **Del** at power-on) and move **KittyLinux** to the top of the
boot order. Some computers only accept boot entries named "Windows Boot Manager"; for those, the
installer also put Limine at the standard fallback path when you erased the disk.

### "Secure Boot violation"

Turn off **Secure Boot** in the UEFI settings. You can set up Secure Boot for KittyLinux later with
`sbctl` (see [After installing](after-install.md#secure-boot)).

### It stops at a black screen or a blinking cursor

1. Wait a minute: the first start can be slow.
2. Press **Ctrl+Alt+F2**. If a text login appears, log in, and the problem is the graphical login.
   Run `journalctl -b -p err` to see errors, and check the drivers with `khwd --list`.
3. Restart. In the boot menu, press **E** (systemd-boot, GRUB) or select the entry and press **E**
   (Limine), remove `quiet splash` from the kernel line, and start. You'll see where it stops.

### Black screen after an NVIDIA update

The NVIDIA driver is rebuilt for each kernel. If that failed, the desktop can't start. Press
**Ctrl+Alt+F2**, log in, and run:

```
sudo pacman -S --needed nvidia-open-dkms $(pacman -Qq | grep -E '^linux(-kitty|-zen|-lts)?-headers$')
sudo dkms autoinstall
sudo mkinitcpio -P
sudo reboot
```

If it still fails, [undo the update](#undo-a-bad-update).

### "Waiting for root device" or "emergency mode"

The kernel can't find KittyLinux's partition. This happens if the partition was changed or the boot
entry has the wrong UUID. Start the live USB and compare `blkid` with the `root=` (or
`rd.luks.name=`) value in `/boot/limine.conf`, `/boot/loader/entries/kittylinux.conf` or
`/etc/default/grub`, using [the repair shell](#repair-from-the-live-usb).

## Updates don't work

Errors about keys, signatures, "invalid or corrupted package", "unable to lock database" or a missing
repository, or an install from an old ISO: run the repair script. It checks which release you have,
repairs what is wrong and updates everything.

```
curl -fLO https://kittylinux.github.io/kittylinux/kitty-repair.sh
sudo bash kitty-repair.sh
```

To only look, without changing anything, add `--check`. See [`kitty-repair`](tools.md#kitty-repair).

## Undo a bad update

`kitty-update` takes a snapshot before every update. You have three ways back.

### Undo one package

The old versions of your packages are still in the package cache. Install the older one again:

```
ls /var/cache/pacman/pkg/ | grep mesa
sudo pacman -U /var/cache/pacman/pkg/mesa-1:25.3.1-1-x86_64.pkg.tar.zst
```

### From the boot menu (Limine or GRUB)

With Limine or GRUB, the boot menu has a **Snapshots** submenu. Pick the snapshot from before the
update. With GRUB it starts read-only; with Limine, changes are kept in memory and gone after a
restart. Either way: check that everything works, then make it permanent with the steps below.

### Roll the whole system back

This puts the system (`/`) back as it was in a snapshot. Your home folder, logs and the package cache
aren't changed.

1. Find the snapshot number. In the running system: `sudo snapper list`. From the live USB, after the
   mount step below: `ls /mnt/top/@snapshots/` and `cat /mnt/top/@snapshots/<N>/info.xml`.
2. Start the **live USB**.
3. Mount the whole Btrfs partition. Replace the partition name. With encryption, first run
   `cryptsetup open /dev/nvme0n1p2 cryptroot` and use `/dev/mapper/cryptroot`.

```
mkdir -p /mnt/top
mount -o subvolid=5 /dev/nvme0n1p2 /mnt/top
```

4. Keep the broken system aside and make a new `@` from the snapshot (replace `12` with your number):

```
mv /mnt/top/@ /mnt/top/@broken
btrfs subvolume snapshot /mnt/top/@snapshots/12/snapshot /mnt/top/@
sed -i 's/subvolid=[0-9]*,//; s/,subvolid=[0-9]*//' /mnt/top/@/etc/fstab
umount /mnt/top
reboot
```

The `sed` line makes sure `/etc/fstab` mounts subvolumes by name. The new `@` has a new ID number,
and systems installed from the first ISO (2026.12.15) still have the old number in `/etc/fstab`.

When everything works again, delete the old system to free the space:

```
sudo mount -o subvolid=5 /dev/nvme0n1p2 /mnt
sudo btrfs subvolume delete /mnt/@broken
sudo umount /mnt
```

The kernel files live on the EFI partition, not in the snapshot. If the update changed the kernel,
run `sudo pacman -S linux-kitty` (your kernel) after rolling back, so the kernel matches its modules.

## Repair from the live USB

When KittyLinux doesn't start at all, start the live USB and enter your installed system. Replace the
partition names with yours (`lsblk -f` shows them):

```
cryptsetup open /dev/nvme0n1p2 cryptroot        # only with encryption
export DEV=/dev/nvme0n1p2                       # or /dev/mapper/cryptroot
mount -o subvol=@ $DEV /mnt
mount -o subvol=@home $DEV /mnt/home
mount -o subvol=@var_log $DEV /mnt/var/log
mount -o subvol=@var_cache_pkg $DEV /mnt/var/cache/pacman/pkg
mount /dev/nvme0n1p1 /mnt/boot
arch-chroot /mnt
```

Now you're inside KittyLinux and can fix it. Common repairs:

```
pacman -Syu                     # finish an interrupted update
pacman -S linux-kitty           # reinstall the kernel (and rebuild the initramfs)
mkinitcpio -P                   # rebuild the initramfs
passwd alex                     # reset a forgotten password
```

Then `exit`, `umount -R /mnt` and `reboot`.

If an update was interrupted (power cut, crash), pacman may refuse to run because of a lock file:
`rm /var/lib/pacman/db.lck`, then `pacman -Syu` again.

## Everyday problems

### No sound, or "pipewire-jack and jack2 are in conflict"

KittyLinux uses PipeWire for all sound. Systems installed from the first ISOs (2026.12.15 and
2026.12.16) can have `jack2` instead of PipeWire's JACK part, which makes `kitty-suite -min` stop with
this conflict. Newer `kitty-suite` versions swap it for you. To do it by hand, answer **y** when pacman
asks to remove `jack2`:

```
sudo pacman -S pipewire-jack pipewire-pulse pipewire-alsa wireplumber
```

Then log out and back in. Programs that used `jack2` keep working: `pipewire-jack` provides the same
JACK library. To check the sound system:

```
systemctl --user status pipewire wireplumber
pactl info
```

If PipeWire isn't installed, `sudo kitty-suite -min` installs it. In Plasma, check the output
device in the volume menu: HDMI or the wrong headphone jack is often picked.

### Wi-Fi drops or is slow

Use NetworkManager (the network icon, or `nmtui`). For Intel Wi-Fi, try turning off power saving:

```
printf '[connection]\nwifi.powersave = 2\n' | sudo tee /etc/NetworkManager/conf.d/wifi-powersave.conf
sudo systemctl restart NetworkManager
```

### `pacman` says "conflicting files" or "exists in filesystem"

A file belongs to two packages, or was put there by hand. Read which file and which package. If you
put the file there yourself, move it away and update again. Don't use `--overwrite` unless the Arch or
KittyLinux news tells you to.

### `pacman` says "signature is unknown trust" or "invalid or corrupted"

```
sudo pacman -Sy archlinux-keyring
sudo pacman -Su
```

### The disk is full

Btrfs snapshots keep old files. Check the space, then remove old snapshots and old packages:

```
sudo btrfs filesystem usage /
sudo snapper list
sudo snapper delete 3-8
sudo paccache -rk1
flatpak uninstall --unused
```

## Collecting information

For a bug report, the output of these helps:

```
cat /etc/os-release
uname -r
pacman -Q | grep -E '^(kittylinux|khwd)'
khwd --list
lsblk -f
journalctl -b -p err --no-pager | tail -50
```

The install log is in `/var/log/startinstallbn.log` (readable with `sudo`). **Before you post logs,
check them for things you'd rather keep private,** such as your computer's name or network names.
