# Changelog

Notable changes to KittyLinux. Newest first.

## Versions

- **ISOs** are named by build date, `YYYY.MM.DD` (for example `2026.12.15`). Each one is a release
  with the git tag `iso-YYYY.MM.DD`, pointing at the exact code it was built from.
- **The installed system** is rolling: `kitty-update` keeps it current, so there's no "upgrade to
  the next version".
- **KittyLinux packages** use [semantic versioning](https://semver.org):
  `MAJOR.MINOR.PATCH`.

## [Unreleased]

## [2026.12.16] - 2026-12-16

Phase 3: the online, signed `[kittylinux]` package repository, live since 2026-12-16. Signing key:
KittyLinux Release Key, `672F 51FE 57F9 F8B9 7B3B  19BA 3AEC 8F16 CA95 52C5`.

### Added (phase 3)

- [KittyLinux/kittylinux-repo](https://github.com/KittyLinux/kittylinux-repo): its workflow builds the
  packages in a fresh Arch container, signs them, and publishes them to the rolling `kittylinux` release.
- `kittylinux-keyring` package, `ci/sign-repo.sh` (refuses a key that isn't the published one, checks
  every signature) and `ci/expected-packages.sh`.
- The installer installs `kittylinux-keyring` and `kittylinux-mirrorlist` and adds `[kittylinux]` to the
  new system's `pacman.conf`, when the ISO carries the keyring.
- Docs: [Using the KittyLinux repository](docs/repository.md) and [Signing](docs/signing.md).

Phase 2: KittyLinux's own packages.

### Added

- Nine packages in `packages/`: `kittylinux-branding`, `kittylinux-settings`, `kittylinux-ananicy-rules`,
  `khwd`, `kittylinux-tools`, `kittylinux-gaming-meta`, `kittylinux-gaming-apps`,
  `kittylinux-mirrorlist`, `kittylinux-firefox-defaults`. Built by `ci/build-packages.sh`.
- The ISO carries them as a local repository, and the installer installs them instead of copying
  files. Desktop installs get `kittylinux-firefox-defaults`.
- New system tuning: disk schedulers per disk type, `ntsync` for Wine and Proton, zswap off when zram is
  on, shorter shutdown timeouts, 200 MB journal limit.
- `ci/sweep-names.sh`: the name sweep from spec 5.7. GitHub builds the packages on every push.
- Documentation in `docs/`, also on the website under **Docs**: installing, an advanced (manual)
  install, after installing, gaming, the KittyLinux tools, how the system is set up,
  troubleshooting, FAQ and building.
- News, website and the old news address (`auser101.github.io/kittylinux/news.xml`) for the
  2026.12.15 ISO.

### Changed

- The tools now live in `/usr/bin` instead of `/usr/local/bin`. `kitty-hwd` is also `khwd`.
- `neofetch` always runs fastfetch.
- `kitty-update` never "updates" a KittyLinux package from an AUR package with the same name.

### Fixed

- The installer no longer writes Btrfs subvolume IDs into `/etc/fstab`. With them, a system rolled
  back to a snapshot would fail to start. `docs/troubleshooting.md` shows how to fix this on systems
  installed from the 2026.12.15 ISO while rolling back.
- `kitty-suite -min` stopped with "pipewire-jack and jack2 are in conflict". The installer now
  installs PipeWire (with its PulseAudio, ALSA and JACK parts) on every desktop, so `jack2` isn't
  picked anymore, and `kitty-suite` replaces an existing `jack2` with `pipewire-jack`.
- The ISO build stopped with "exists in filesystem" (images left in `iso/airootfs`). `build-iso.sh`
  now checks for such clashes first.

## [2026.12.15] - 2026-12-15

The first ISO: a prototype (phase 1) built from plain Arch Linux packages. Tested in VirtualBox.

### Added

- **Installer `startinstallbn`:** erase the disk, install alongside another OS, or partition by
  hand; optional LUKS2 encryption; Btrfs with subvolumes and Snapper; zram or a swapfile for
  hibernation; Limine, systemd-boot or GRUB; `linux-zen`, `linux` or `linux-lts`; KDE Plasma, GNOME,
  Xfce, Hyprland, Sway, i3 or a server. Unattended installs with `--answers FILE`.
- Waiting screen with a running cat, a progress bar and tips with cat art.
- **Welcome app** (GTK 4 + libadwaita) on first login, with app bundles and help links.
- **Tools:** `kitty-suite` (app bundles), `kitty-update` (news, snapshot, update), `kitty-news`,
  `kitty-hwd` (graphics drivers), `neofetch` wrapper for fastfetch.
- Firefox and LibreOffice on desktop installs; fish shell in the kitty terminal; firewall on.
- Virtual machines: guest tools installed and sleep turned off.
- KittyLinux logo, boot splash, boot menus, wallpapers and login screen.

### Known limits

- No KittyLinux package repository or `linux-kitty` kernel yet.
- No GPG signature on the ISO yet, only a SHA-256 checksum.
- Limine has no snapshot boot entries yet.

[Unreleased]: https://github.com/KittyLinux/kittylinux/compare/iso-2026.12.16...HEAD
[2026.12.16]: https://github.com/KittyLinux/kittylinux/releases/tag/iso-2026.12.16
[2026.12.15]: https://github.com/KittyLinux/kittylinux/releases/tag/iso-2026.12.15
