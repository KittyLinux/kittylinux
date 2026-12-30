# KittyLinux packages

KittyLinux's own Arch packages (spec sections 5 and 12, phase 2). Each folder has a `PKGBUILD`, and
the files the package installs live under `root/`, laid out as they are installed
(`root/usr/bin/kitty-update` becomes `/usr/bin/kitty-update`).

| Package | What it does |
|---|---|
| `kittylinux-branding` | os-release, logo and icons, boot splash, wallpapers (desktop, lock and login screens), fastfetch, kitty terminal colours |
| `kittylinux-settings` | System tuning: zram, kernel settings, disk schedulers, `ntsync` for Wine, shorter shutdown timeouts, makepkg tuning |
| `kittylinux-ananicy-rules` | Process priorities for `ananicy-cpp`. A fork of CachyOS's ananicy-rules (GPL-3.0-or-later) |
| `khwd` | Graphics and Vulkan driver detection: `khwd -a` (also available as `kitty-hwd`) |
| `kittylinux-tools` | `kitty-update`, `kitty-news`, `kitty-suite`, `kitty-welcome` and the Welcome app, `neofetch` (runs fastfetch) |
| `kittylinux-sessions` | Gaming Mode (Steam) and Cinema Mode (Kodi) without a login screen, and `kitty-session` to switch to the desktop and back |
| `kpm` | The Kitty Package Manager: repositories, [community recipes](https://github.com/KittyLinux/kpm-packages), the AUR and Flathub |
| `kittylinux-gaming-meta` | Libraries Windows games need: Wine, Vulkan tools, 32-bit libraries |
| `kittylinux-gaming-apps` | Steam, Lutris, Gamescope, MangoHud, GameMode, GOverlay |
| `kittylinux-mirrorlist` | Where pacman will download KittyLinux packages (used from phase 3) |
| `kittylinux-keyring` | The KittyLinux signing key, so pacman can check KittyLinux packages. Built once `kittylinux.asc` exists ([docs/signing.md](../docs/signing.md)) |
| `kittylinux-firefox-defaults` | Firefox homepage set to the KittyLinux website, sponsored shortcuts off. Firefox itself is unmodified |

## Build

```bash
./ci/build-packages.sh        # as your normal user, not root
```

The packages and a pacman repository (`kittylinux.db`) land in `out/repo/`, and the name sweep
(`ci/sweep-names.sh`, spec 5.7) checks them. `./ci/build-iso.sh` runs this for you and puts the
repository on the ISO, where the installer installs the packages from.

Packages are built from a neutral folder with fixed settings (`ci/makepkg.conf`), so they record
nothing about the computer that built them.

## Change a package

1. Edit its files under `root/`, or its `PKGBUILD`.
2. Raise `pkgrel` (or `pkgver` for a new feature) so installed systems see an update.
3. Run `./ci/build-packages.sh` and test the result: `sudo pacman -U out/repo/<package>.pkg.tar.zst`.

## Still to come

- The signed `[kittylinux]` repository is live on GitHub
  ([kittylinux-repo](https://github.com/KittyLinux/kittylinux-repo)). To publish a change, raise the
  package's `pkgrel` (or `pkgver`): the publish workflow only republishes versions it hasn't published yet.
- `kitty-rate-mirrors`: only useful once there is more than one mirror.
- Forks that need compiling (`linux-kitty`, Proton-Kitty, Wine-Kitty): phase 4.

The settings in `kittylinux-settings` are common, well-tested desktop values, not yet benchmarked
on KittyLinux itself.
