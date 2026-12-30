# KittyLinux tools

KittyLinux adds a few small command-line tools. They all come with the `kittylinux-tools` and `khwd`
packages, and they all answer `--help` and `--version`.

| Tool | What it does |
|---|---|
| [`kitty-update`](#kitty-update) | Updates everything safely |
| [`kitty-repair`](#kitty-repair) | Repairs a system that can't update any more |
| [`kitty-news`](#kitty-news) | Shows KittyLinux and Arch news |
| [`kitty-suite`](#kitty-suite) | Installs bundles of apps |
| [`kitty-welcome`](#kitty-welcome) | The Welcome app |
| [`khwd`](#khwd) | Installs graphics drivers |
| `neofetch` | Shows system information (runs `fastfetch`) |

## kitty-update

```
kitty-update [--yes]
```

Brings the whole system to the newest KittyLinux, in a safe order. You never need a new ISO to get a newer
version.

1. **News:** runs `kitty-news --has-manual`. If an unread KittyLinux or Arch news item says an update
   needs manual action, `kitty-update` shows it and stops. Read it, do what it says, then run
   `kitty-news --mark-read` and update again.
2. **Snapshot:** takes a Snapper snapshot named "kitty-update pre", if Snapper is set up.
3. **Signing keys:** the newest Arch and KittyLinux keys, so newer packages can be checked.
4. **Packages:** `paru -Syu` if `paru` is installed (also updates AUR packages), otherwise
   `pacman -Syu`. KittyLinux's own packages are never replaced with AUR packages of the same name.
5. **Additions:** packages that newer KittyLinux installs have for your desktop, such as the sound
   settings. Each one is offered once: if you remove it, it stays removed.
6. **Flatpaks:** `flatpak update`.
7. **Summary:** what was updated, the new KittyLinux versions, and whether you need to restart (after a
   kernel update).

On Xfce, the volume button and battery indicator appear at the next login on accounts that don't have
them. Remove one and it stays removed; `kitty-xfce-buttons --force` brings them back.

Run it as your normal user; it asks for your password when it needs it.

| Option | |
|---|---|
| `-y`, `--yes` | Don't ask questions. Still stops for news that needs manual action. |

## kitty-repair

```
sudo kitty-repair [--check] [--yes]
```

For KittyLinux installs that can't update any more, or that came from an old ISO. It works on every
release since the first one (a001, 2026.12.15). It finds out which release you have, checks the points below,
repairs what is wrong and then updates everything:

- the clock (a wrong clock makes every signature look invalid)
- the lock of an update that was stopped halfway
- the Arch mirrors and repositories in `/etc/pacman.conf`
- the Arch signing keys and the [KittyLinux signing key](repository.md#the-signing-key)
- the KittyLinux repository
- missing KittyLinux packages, and the old tools of the first release

**Don't have it yet?** Older systems get it from the website:

```
curl -fLO https://kittylinux.github.io/kittylinux/kitty-repair.sh
sudo bash kitty-repair.sh
```

It takes a snapshot first and keeps a copy of every setting it changes in
`/var/lib/kittylinux/repair-backup-DATE`. It doesn't touch your own files, the partitions or the
bootloader. The KittyLinux key is only used when its fingerprint is exactly the one in the script.

| Option | |
|---|---|
| `--check` | Only show what is wrong. Changes nothing. |
| `-y`, `--yes` | Don't ask questions |

## kitty-news

```
kitty-news [--unread | --has-manual | --mark-read]
```

Reads the [KittyLinux news feed](https://kittylinux.github.io/kittylinux/news.xml) and
[Arch Linux news](https://archlinux.org/news/), and remembers what you've read.

| Option | |
|---|---|
| (none) | Show the newest 10 items and mark them read |
| `--unread` | Show only items you haven't read |
| `--has-manual` | Exit with 0 if an unread item needs manual action (used by `kitty-update`) |
| `--mark-read` | Mark everything as read |

To read a different feed, for testing: `KITTY_NEWS_FEED=https://example.org/feed.xml kitty-news`.

## kitty-suite

```
sudo kitty-suite [BUNDLE]...
```

Installs bundles of apps. With no option, it shows a menu. You can name several bundles at once,
like `sudo kitty-suite -gaming -office`. It skips what you already have, so it's safe to run again.

| Bundle | Installs |
|---|---|
| `-min` | Command-line tools (btop, eza, fd, ripgrep, fzf, zoxide, 7zip, ...), PipeWire audio, Flatpak with Flathub, `paru` for the AUR, graphics drivers |
| `-gaming` | Steam, Lutris, Gamescope, MangoHud, GOverlay, GameMode, Wine, winetricks, protontricks, umu-launcher, Prism Launcher; from Flathub: Heroic, Bottles, ProtonPlus, Sober, Vinegar. See [Gaming](gaming.md). |
| `-full` | `-min` and `-gaming`, plus OBS, Thunar, Nerd Fonts, Noto fonts (also Chinese, Japanese, Korean and emoji), Btrfs Assistant and Vesktop (Discord) |
| `-dev` | Compilers (GCC, Clang), CMake, Python, Rust (rustup), Node.js, Go, Podman, Distrobox, VS Code (Code - OSS), GitHub CLI; asks whether to add Docker |
| `-creator` | OBS, Kdenlive, GIMP, Krita, Blender, Audacity, Inkscape, HandBrake, FFmpeg, OBS virtual camera |
| `-office` | LibreOffice, Thunderbird, Okular, fonts that match Microsoft Office's |
| `-eac` | Information about Easy Anti-Cheat. The setup tool isn't available yet. |

Run it with `sudo` from your own account: it builds `paru` as you, not as root.

## kitty-welcome

```
kitty-welcome [--first-boot]
```

Opens the Welcome app (see [After installing](after-install.md#first-login)). Without a desktop, it
shows a text menu instead. With `--first-boot` it only opens if it hasn't run before; that's how it
starts at your first login.

It remembers that it ran in `~/.config/kittylinux/welcome-done`. Delete that file to see it at your next
login again, or turn on **Show this window at every login** in the app. It logs to
`~/.cache/kittylinux/welcome.log`.

## khwd

```
khwd --list
sudo khwd -a [--noconfirm]
```

It only works on KittyLinux. On other distros it stops, because it would change their settings.

Finds your graphics cards and installs their drivers. `kitty-hwd` is the same tool under its older name.

| Option | |
|---|---|
| `--list` | Show the graphics cards found and the driver packages for them |
| `-a`, `--auto` | Install those packages (needs root) |
| `--noconfirm` | Don't ask before installing (with `-a`) |

It always installs Mesa and the Vulkan loader (64- and 32-bit), and then per card:

| Card | Packages |
|---|---|
| AMD | `vulkan-radeon lib32-vulkan-radeon` |
| Intel | `vulkan-intel lib32-vulkan-intel intel-media-driver` |
| NVIDIA GTX 16xx / RTX 20xx and newer | `nvidia-open-dkms nvidia-utils lib32-nvidia-utils nvidia-settings` and your kernels' headers |
| Older NVIDIA | `vulkan-nouveau lib32-vulkan-nouveau` |

For NVIDIA it also turns on kernel modesetting (`/etc/modprobe.d/kittylinux-nvidia.conf`), loads the
driver early so the boot splash works (`/etc/mkinitcpio.conf.d/kittylinux-nvidia.conf`), and rebuilds
the initramfs.

## Coming later

KittyUSB is available separately ([kitty-usb](https://github.com/KittyLinux/kitty-usb)). KittyUpdate,
KittyHWD, KittyTune, KittyKernel, KittyGame, KittySnap, KittyRepair and KittyInfo are planned: see the
[tools roadmap](ROADMAP.md) for the order and an issue for each.
