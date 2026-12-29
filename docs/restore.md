# Undo a bad update

An update broke something? Go back to how your system was before it. `kitty-update` takes a **snapshot**
before every update, and the newest 10 are kept.

Going back changes the system, not your own files:

| Goes back | Stays as it is |
|---|---|
| Programs, drivers and their versions | Everything in your home folder: documents, games, app settings |
| System settings (`/etc`) | Logs and downloaded packages |

A snapshot isn't a backup. It's on the same disk, so keep copies of important files somewhere else.

Which way is right for you?

| Your computer | Use |
|---|---|
| Has the **Limine** boot menu (recommended in the installer) | [From the boot menu](#from-the-boot-menu) |
| Has GRUB or systemd-boot, or doesn't show a boot menu | [From the live USB](#from-the-live-usb) |
| Works, but one program is broken | [Undo one package](#undo-one-package) |

## From the boot menu

This is the easy way, for Limine. It takes about two minutes.

1. Restart the computer. When the KittyLinux boot menu shows, press the **down arrow** right away: the menu
   only waits a few seconds.
2. Choose **Snapshots** and press **Enter**. Choose the snapshot from before the update (look at the date;
   it's called `kitty-update pre`), press **Enter**, then choose the kernel below it and press **Enter**.
3. Log in. You're now trying out the snapshot: check that the problem is gone. Changes to the system are
   forgotten when you restart, so nothing can go wrong here.
4. A message says **Restore this snapshot now!** Click **Restore now** and type your password. No message?
   Open a terminal and run `limine-snapper-restore`.
5. Type `r` and press **Enter** to restore. It asks for a description: just press **Enter**.
6. When it says **Restore complete**, press **Enter** to restart.

Done! The kernel goes back too.

The broken system is kept as a snapshot called `backup before restore`, so you can even undo the undo. It
stays until you delete it. When everything works, find its number and delete it to free the space:

```
sudo snapper list
sudo snapper delete 12
```

If the snapshot has the same problem, restart without restoring and try an older one.

## From the live USB

For GRUB and systemd-boot, or when the boot menu doesn't work. You need a USB stick with the
[KittyLinux ISO](install.md).

1. Start the live USB and open a terminal. Find your KittyLinux partition: it has the type `btrfs`.

```
lsblk -f
```

2. Open the whole partition. Replace `/dev/nvme0n1p2` with yours. If your disk is encrypted, first run
   `sudo cryptsetup open /dev/nvme0n1p2 cryptroot`, and use `/dev/mapper/cryptroot` from here on.

```
sudo mkdir -p /mnt/top
sudo mount -o subvolid=5 /dev/nvme0n1p2 /mnt/top
```

3. List the snapshots with their number, date and description. Remember the number of the one you want.

```
sudo sh -c 'grep -hE "<(num|date|description)>" /mnt/top/@snapshots/*/info.xml'
```

4. Put the broken system aside and make a new one from the snapshot. Replace `12` with your number:

```
sudo mv /mnt/top/@ /mnt/top/@broken
sudo btrfs subvolume snapshot /mnt/top/@snapshots/12/snapshot /mnt/top/@
sudo sed -i 's/subvolid=[0-9]*,//; s/,subvolid=[0-9]*//' /mnt/top/@/etc/fstab
sudo umount /mnt/top
```

5. Restart and take out the USB stick.

The `sed` line is for systems installed from the first ISO (`a001`): it makes them find the new system. On
newer ones it changes nothing.

The kernel files are on the boot partition, not in the snapshot. If the update changed the kernel, install
yours again so it matches: `sudo pacman -S linux-kitty`. If the system doesn't start because of that, do it
[from the live USB](troubleshooting.md#repair-from-the-live-usb).

When everything works again, delete the broken system to free the space:

```
sudo mount -o subvolid=5 /dev/nvme0n1p2 /mnt
sudo btrfs subvolume delete --recursive /mnt/@broken
sudo umount /mnt
```

## Undo one package

The old versions of your packages are still on your computer. Find the older one and install it again, for
example for `mesa`:

```
ls /var/cache/pacman/pkg/ | grep mesa
sudo pacman -U /var/cache/pacman/pkg/mesa-1:25.3.1-1-x86_64.pkg.tar.zst
```

The next update installs the new version again. Report the problem before that, so it can be fixed.

## Take a snapshot yourself

Before you change something important in the system:

```
sudo snapper create -d "before my change" --cleanup-algorithm number
```

It shows up in the Limine boot menu by itself.

## It still doesn't work

Ask in [Discussions](https://github.com/KittyLinux/kittylinux/discussions). Say which step went wrong, and
add a photo of the screen.
