# 9. Snapshots, drivers and services

Still inside the new system.

## Snapshots

Snapper takes snapshots of `@` (the system), and `kitty-update` makes one before every update. If an
update breaks something, you go back to the snapshot.

`snapper create-config` wants to make its own `.snapshots` subvolume *inside* `@`. KittyLinux keeps
snapshots in `@snapshots` instead, *outside* `@`, so they survive when `@` is rolled back. So: let
snapper make its config, then swap its subvolume for yours. This is fiddly and easy to get wrong, so
here it is in full:

```
umount /.snapshots
rmdir /.snapshots
snapper --no-dbus -c root create-config /
btrfs subvolume delete /.snapshots
mkdir /.snapshots
mount /.snapshots
chmod 750 /.snapshots
```

`mount /.snapshots` with no device works because of your fstab line from chapter 5. If it fails,
that line is wrong.

Then open `/etc/snapper/configs/root` and change two settings:

- `TIMELINE_CREATE` to `"no"`: no hourly snapshots, only the ones before updates.
- `NUMBER_LIMIT` to `"10"`: keep the newest 10.

## Graphics drivers

`khwd` finds your graphics cards and installs their drivers: Mesa and Vulkan for AMD and Intel, the
NVIDIA driver for GTX 16xx / RTX 20xx and newer, nouveau for older NVIDIA cards. `khwd --list` shows
what it found, `khwd -a` installs it. For NVIDIA it also rebuilds the initramfs.

## Services

A **service** is a program systemd starts in the background. `systemctl enable <name>` makes it start
at every boot (it creates a link under `/etc/systemd/system/`; `systemctl is-enabled <name>` checks).

Enable these:

| Service | What it does |
|---|---|
| `NetworkManager` | Internet, Wi-Fi, VPNs. **Without it, no network after the reboot.** |
| `systemd-timesyncd` | Keeps the clock right |
| `fstrim.timer` | Weekly: tells the SSD which space is free, which keeps it fast |
| `ufw` | The firewall |
| `ananicy-cpp` | Gives games and the desktop CPU time first (if you installed it) |
| `paccache.timer` | Deletes old downloaded packages (needs `pacman-contrib`) |

`systemctl enable` takes several names at once.

## Firewall

Enabling the `ufw` service only starts it; ufw itself also has an on switch. Open `/etc/ufw/ufw.conf`
and set `ENABLED` to `yes`. Its default is to block connections from outside and allow everything
going out.

## Desktop

If you installed a desktop with a login screen (chapter 4), enable that login screen's service:
`sddm`, `gdm` or `lightdm`.

systemd starts the system up to a **target**. `graphical.target` includes the login screen,
`multi-user.target` stops at the text login. Set the default with `systemctl set-default`: graphical
with a login screen, multi-user without one (Hyprland and Sway start from the text login: log in,
then type `Hyprland` or `sway`).

## Flathub

Flatpak apps (like Discover and GNOME Software show) come from Flathub. If you installed `flatpak`,
add it:

```
flatpak remote-add --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
```

## Check

```
kitty-check services
```
