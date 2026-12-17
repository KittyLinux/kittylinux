# How KittyLinux is set up

This page explains what KittyLinux changes compared to a plain Arch Linux install, and why. Everything
here is in a package you can read, or written by the installer.

## Base

KittyLinux **is** Arch Linux underneath: the same packages, the same `pacman`, the same
[Arch wiki](https://wiki.archlinux.org) for almost every question. KittyLinux adds:

- its own packages (branding, settings, tools, driver detection),
- an installer that makes good choices for you,
- settings tuned for desktops and games.

## Disk layout

The installer formats KittyLinux's partition as **Btrfs**, with zstd compression (`compress=zstd:3`) and
`noatime`, split into subvolumes:

| Subvolume | Mounted at | Why it's separate |
|---|---|---|
| `@` | `/` | The system. This is what snapshots save and restore. |
| `@home` | `/home` | Your files. Rolling back the system never touches them. |
| `@snapshots` | `/.snapshots` | Snapshots of `/`. Outside `@`, so they survive a rollback. |
| `@var_log` | `/var/log` | Logs are kept after a rollback, so you can see what went wrong. |
| `@var_cache_pkg` | `/var/cache/pacman/pkg` | Downloaded packages don't bloat snapshots. |
| `@swap` | `/swap` | Only with a swap file. Snapshots can't contain swap files. |

On UEFI computers, the EFI partition is mounted at `/boot` and holds the bootloader **and** the
kernels. That's why it's 1 GiB (4 GiB with Limine, which also keeps the kernels of the snapshots in its
boot menu), and why "Install alongside" needs at least 300 MiB there.

## Snapshots

**Snapper** keeps snapshots of `/`: the newest 10, with no hourly snapshots. `kitty-update` takes one
before every update. See them with:

```
sudo snapper list
```

With Limine and GRUB, the boot menu has a **Snapshots** submenu that updates by itself
(`limine-snapper-sync` or `grub-btrfs`). [Troubleshooting](troubleshooting.md#undo-a-bad-update)
explains how to go back to one.

## Memory and swap

- **zram:** compressed swap in memory, half your RAM up to 8 GiB, with zstd. Memory pages that
  haven't been used for a while are compressed instead of written to disk, which is much faster.
  (`/usr/lib/systemd/zram-generator.conf`)
- Because zram is fast, Linux is told to use it readily (`vm.swappiness = 150` once zram is on,
  `vm.page-cluster = 0`), and zswap is turned off so the two don't compress the same memory twice.
- **Transparent huge pages** are set to `defer+madvise`: programs that ask for them get them, without
  the stutters that `always` can cause.

## Kernel settings

From `kittylinux-settings` (`/usr/lib/sysctl.d/70-kittylinux-settings.conf`):

| Setting | Value | Why |
|---|---|---|
| `vm.swappiness` | 100 (150 with zram) | Prefer compressing idle memory to dropping file caches |
| `vm.page-cluster` | 0 | Read one swapped page at a time; right for zram |
| `vm.vfs_cache_pressure` | 50 | Keep file and folder information cached longer |
| `vm.dirty_background_ratio` / `vm.dirty_ratio` | 5 / 10 | Write changed data to disk sooner, in smaller pieces, to avoid long freezes during big copies |
| `kernel.nmi_watchdog` | 0 | Saves a little power and CPU time |
| `kernel.split_lock_mitigate` | 0 | Some games run much slower with split-lock mitigation |
| `kernel.printk` | 3 3 3 3 | Fewer kernel messages over the boot splash |

## Sound

All sound goes through **PipeWire** with WirePlumber: normal apps, PulseAudio apps (`pipewire-pulse`),
ALSA apps and JACK apps for music production (`pipewire-jack`). The installer installs all of them,
so pacman never picks the older `jack2` or `pulseaudio`, which would conflict.

## Disks

Each disk type gets the best I/O scheduler (`/usr/lib/udev/rules.d/60-kittylinux-ioschedulers.rules`):

| Disk | Scheduler |
|---|---|
| NVMe SSD | `none` (the drive sorts requests itself) |
| SATA SSD, SD card | `mq-deadline` |
| Hard disk | `bfq` (keeps the desktop responsive while the disk is busy) |

`fstrim.timer` trims SSDs weekly.

## Games and responsiveness

- **ananicy-cpp** with **kittylinux-ananicy-rules**: gives games, the desktop and audio more CPU time
  and lower latency, and background jobs (compilers, indexers, updaters) less. The rules are a fork of
  CachyOS's ananicy-rules.
- **ntsync** is loaded at start-up. Wine and Proton use it to run Windows games' threads faster.
- The [`linux-kitty`](kernel.md) kernel (the default) has the BORE scheduler, which keeps games and the
  desktop responsive while something heavy runs in the background.
- `scx-scheds` is installed, so you can try the sched-ext CPU schedulers. They're off by default.

## System behaviour

- **Shutdown:** programs get 15 seconds to stop, instead of 90, so shutdown never hangs for minutes.
- **Logs:** the system journal is limited to 200 MB.
- **Firewall:** `ufw` is on, blocking incoming connections.
- **Package cache:** `paccache.timer` keeps the newest 3 versions of each downloaded package.
- **Building packages:** `/etc/makepkg.conf.d/kittylinux.conf` builds AUR packages for your exact CPU
  (`-march=native -O3`), with all CPU cores, `ccache` and fast zstd compression.

## Look

From `kittylinux-branding`:

- `os-release` and `lsb-release` say KittyLinux. Arch updates can't overwrite them: pacman skips
  those files (`NoExtract`), and a pacman hook puts KittyLinux's back whenever the packages that own them update.
- The KittyLinux logo and icons, the **Plymouth** boot splash, and the wallpaper on the desktop, lock
  screen and login screen (Plasma, GNOME, Xfce).
- Colours for the **kitty** terminal, and the **fastfetch** layout with the KittyLinux cat.

## KittyLinux packages

| Package | Installed by default |
|---|---|
| `kittylinux-branding` | Yes |
| `kittylinux-settings` | Yes |
| `kittylinux-ananicy-rules` | Yes |
| `khwd` | Yes |
| `kittylinux-tools` | Yes |
| `kittylinux-firefox-defaults` | With a desktop |
| `kittylinux-mirrorlist`, `kittylinux-keyring` | Yes, with an ISO that carries the signing key |
| `kittylinux-gaming-meta`, `kittylinux-gaming-apps` | No: `sudo pacman -S` them from the [repository](repository.md) |

See [packages/README.md](../packages/README.md) for details.

## Undo a KittyLinux setting

KittyLinux puts its settings in `/usr/lib`, so you can override any of them in `/etc` without editing
KittyLinux's files. For example, to use a smaller zram device:

```
sudo mkdir -p /etc/systemd
printf '[zram0]\nzram-size = ram / 4\ncompression-algorithm = zstd\n' | sudo tee /etc/systemd/zram-generator.conf
```

A file in `/etc/sysctl.d/` with a name that sorts after `70-` overrides the kernel settings, for example
`/etc/sysctl.d/99-mine.conf` with `vm.vfs_cache_pressure = 100`. Restart afterwards.

`vm.swappiness` is the exception: when zram starts, a udev rule sets it to 150. To change it, copy
`/usr/lib/udev/rules.d/30-kittylinux-zram.rules` to `/etc/udev/rules.d/` (same name) and edit the copy.
