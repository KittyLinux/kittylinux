# Changelog

Notable changes to KittyLinux. Newest first.

## Versions

- **KittyLinux** has a letter and three digits:

  | Version | Meaning |
  |---|---|
  | `a001`, `a002`, ... | **Alpha**: early test versions |
  | `b001`, `b002`, ... | **Beta**: works, still being tested |
  | `r001`, `r002`, ... | **Release**: ready for everyone |

  See yours with `kitty-update`, `fastfetch` or `cat /etc/os-release`. Set it with `ci/set-version.sh`.
- **ISOs** are named after the version (`kittylinux-b001-x86_64.iso`), with the git tag `iso-b001` pointing
  at the exact code it was built from. The first three were first named by date: 2026.12.15 is `a001`,
  2026.12.16 is `a002` and 2026.12.17 is `a003`.
- **The installed system** is rolling: `kitty-update` brings it to the newest version, without a new ISO.
- **KittyLinux packages** use [semantic versioning](https://semver.org):
  `MAJOR.MINOR.PATCH`.

## [Unreleased]

### Added

- **`kpm dev`**, tools for developers: `make` asks about an app and writes its recipe, `update` brings a new version,
  `status` shows requests and downloads. Apps are linked to a GitHub account, and only that account can change them.
- **A page for every app and developer** in the store, with icon, screenshots and downloads.
- kpm understands names like `kittyusb` for `kitty-usb`.
- `ci/upload-archive.sh` uploads a release to the Internet Archive.
- [Updating](docs/updating.md): a guide for the system, kpm and KittyUSB, and more in the kpm manual.
- A server for the store (`store/`): views of app pages, and a developer login with GitHub. Not online yet.

### Changed

- KittyLinux's system packages only work on KittyLinux: with kpm installed, pacman refuses them elsewhere, and so
  do `khwd` and the setup of Gaming and Cinema Mode.

### Fixed

- `kpm install --from kpm` could install an older version, from an old saved copy of the recipes. It now takes the
  ready-built package from the kpm source, refreshes its recipes, and never replaces a newer version with an older one.

## [b002] - 2026-12-31

The second beta: an ISO for every kind of computer, and the Kitty Package Manager.

### Added

- **Several ISOs from one builder:** a live Plasma ISO, a live Xfce ISO, a text-only ISO, and special ones:
  `nvidia`, `amd`, `deck`, `cinema` and `server`. Every one installs any desktop, or a plain SSH server. Build one with `./ci/build-iso.sh xfce`. See [The versions of KittyLinux](docs/editions.md).
- **kpm, the Kitty Package Manager:** `kpm search` and `kpm install` look in the repositories, our new
  [community recipes](https://github.com/KittyLinux/kpm-packages), the AUR and Flathub. See [the manual](docs/kpm.md).
  `kitty-update` updates what kpm built.
- **App store** on the website: every package from KittyLinux, the community, Arch, the AUR and Flathub, with an
  Install button that opens kpm. Developers [publish their own apps](https://kittylinux.github.io/kittylinux/publish.html) with a form and their GitHub account.
- **The kpm source:** community apps ready-built and signed, for plain pacman too: `pacman -S kpm/NAME`.
- kpm also installs on other Arch distros, with `install-kpm.sh` or from our repository.
- Website pages for [KittyUSB](https://kittylinux.github.io/kittylinux/kittyusb.html) and kpm.
- **Gaming Mode and Cinema Mode** (`kittylinux-sessions`): the Deck edition starts in Steam, the Cinema edition
  in Kodi, both without a login screen. `kitty-session` switches to the desktop and back. Gaming Mode hasn't
  been tested on a real Steam Deck yet.
- The graphical installer shows a real picture of every desktop and boot menu.
- New website, with a questionnaire that finds the right version for a computer.
- **Downloads are on the Internet Archive**, whole and with torrents. GitHub has copies, in parts when they are too big.
- `ci/release-info.py` prepares a release and writes `downloads.json`, which the website
  and KittyUSB read.

### Changed

- GNOME's login screen shows the KittyLinux logo.
- Xfce, Hyprland, Sway and i3 have the KittyLinux wallpaper. On Xfce, a wallpaper you chose yourself stays.

## [b001] - 2026-12-29

The first beta: a graphical installer, Wi-Fi without a terminal, and fixes for real computers.

### Added

- Version names: `a001` (alpha), `b001` (beta), `r001` (release). `kitty-update`, `kitty-repair`,
  `fastfetch` and the Welcome app show yours.
- **Wi-Fi without a terminal:** the live desktop opens a Wi-Fi window (`kitty-wifi`) before the installer when
  there's no internet. Hyprland and Sway open it from the bar. The new system remembers the network, also
  when its Wi-Fi card gets another name there.
- **Graphical installer** (Calamares). The ISO's boot menu starts a live Xfce or Plasma desktop with
  *Install KittyLinux* on it. The text installer, `startinstallbn`, is still there.
- Every desktop has buttons for volume, brightness (laptops), battery and network, and working volume,
  mute, brightness and playback keys. Xfce had no volume button, and its volume keys did nothing without
  it. Hyprland and Sway get a KittyLinux bar with a power menu; i3 shows the volume.
- `kitty-update` brings older installs up to date with new ones: it adds the desktop packages newer
  installs have and lists the new KittyLinux versions. Existing Xfce accounts get the
  volume button and battery indicator at the next login (`kitty-xfce-buttons`).
- `kitty-repair`, also on the website as `kitty-repair.sh`: brings any older release to the newest version
  when it can't update any more (missing or broken keys, no KittyLinux repository, wrong clock, no
  mirrors, or the first release without packages).
- The installer measures the internet speed and picks how many files to download at once.
- `tests/vm-install.py --real-hardware`: a VM that looks like a real computer (no virtual machine
  detected, NVMe disk, the ISO on a big USB drive). `--cpu` picks an older processor.
- [The KittyLinux kernel](docs/kernel.md) page on the website.
- [Undo a bad update](docs/restore.md): how to go back to a snapshot from the boot menu or the live USB.
- A weekly **Kernel check** (`ci/check-kernel.sh`) that opens an issue when kernel.org has a newer
  Linux for `linux-kitty`.

### Changed

- `ci/build-iso.sh` works without root.
- `kitty-update` updates the signing keys first, waits for slow downloads instead of giving up, and says
  so when the update didn't finish.
- Weak passwords give a warning you can continue past. The user's password can be empty (with a
  warning); the root password and the encryption passphrase can't.
- Boot options for difficult hardware typed at the ISO's boot menu, such as `nomodeset`, are kept in
  the installed system.
- The docs, the website, the installer's tips and the Welcome app (kittylinux-tools 0.2.0-4)
  describe `linux-kitty` as the default kernel, and Limine's Snapshots submenu.
- The [advanced install](docs/advanced-install.md) follows the installer again: `linux-kitty`, the
  KittyLinux signing key, the online `[kittylinux]` repository, a 4 GiB EFI partition and Limine
  with snapshot entries.
- The live ISO starts `linux-kitty` too, instead of Arch's `linux`.
- `linux-kitty` 7.3.11, with BORE 7.0.6 (was 7.3.9 with BORE 7.0.2).

### Fixed

- Installed systems had no Wi-Fi rules per country (`wireless-regdb`), which can hide 5 GHz networks, and no
  firmware for Marvell Wi-Fi cards. `kitty-update` adds both to older installs.
- Many newer laptops had no sound after installing: `sof-firmware` was missing. `kitty-update` adds it to
  older installs.
- The command in the docs for deleting the old system after going back to a snapshot didn't work.
- Wi-Fi passwords typed in the live Plasma desktop could be missing in the new system.
- The first update could fail with `signature from "KittyLinux Release Key" is invalid` when the ISO was newer
  than the online repository. On older installs, running the update again helps.
- Wi-Fi was missing in the live desktop, and the text installer's list of networks could be empty: `iwd`
  removed the Wi-Fi device when it stopped.
- "Public keyring not found" while installing, when the internet connection came late.
- The first `kitty-update` on a new install skipped KittyLinux's own packages, and asked about news from
  before the install.
- Slow or broken downloads stopped the install. It now tries again, with fewer files at once.
- Older Broadcom Wi-Fi (MacBooks) uses the driver that has its firmware (`kittylinux-settings`).
- Encrypted systems didn't show the passphrase question on the KittyLinux start screen.
- Xfce, Plasma and i3 had no network icon.
- The guided install stopped with "unexpected error (line 594)" before the summary on every real
  computer (virtual machines weren't affected). The 2026.12.17 ISO has this bug: run
  `sed -i 593d /usr/local/bin/startinstallbn` before `startinstallbn`.
- The installer could offer the USB drive it was running from as a disk to erase, when that drive was
  25 GB or bigger. It now always leaves it out.
- A failed install step closed the installer. It now shows the Retry / Save log / Shell menu.
- Installs no longer fail when the firmware refuses a new boot entry (with *Erase disk*), or when the
  graphics drivers or Flathub can't be set up. The last screen says what to run later.
- Wrong clocks (empty clock battery): the installer waits for internet time before downloading.
- `kitty-suite -creator` recognises `linux-kitty-headers` when it checks for kernel headers.

## [a003] - 2026-12-17

Phase 4 starts: KittyLinux's own kernel, snapshot boot entries for Limine, and the advanced and
extreme installs by hand.

### Added

- Two ways to install by hand, chosen on `startinstallbn`'s first screen (the guided install stays
  the default, and `--answers` installs are unchanged):
  - **Advanced**: the [KittyLinux Handbook](docs/handbook/README.md), eleven chapters in the spirit of
    Gentoo's handbook. They explain every step; you partition, format, mount, install and write
    every config file yourself (fstab without `genfstab`, locale, mkinitcpio hooks, sudoers, Limine
    or systemd-boot). `kitty-handbook` reads it on the ISO.
  - **Extreme**: only a [list of goals](docs/handbook/extreme.md). It starts with an animation of
    the KittyLinux cat and a command-prompt style "good luck".
- `kitty-check <stage>` on the ISO checks a hand-made install (disk, mounts, packages, fstab,
  system, initramfs, users, services, boot) without changing anything, and says which chapter to
  read. `--extreme` only says PASS or FAIL.
- `linux-kitty` 7.3.9 (BORE scheduler), the default kernel when the ISO carries it. Built and signed
  on GitHub (`ci/build-separate.sh`). `linux-zen`, `linux` and `linux-lts` are still offered.
- `limine-mkinitcpio-hook` and `limine-snapper-sync` packages. Limine installs get boot entries written
  by `limine-entry-tool` (kept current on kernel updates) and a **Snapshots** submenu, plus the
  `sd-btrfs-overlayfs` hook so a read-only snapshot boots with changes kept in RAM. The Limine EFI
  partition is 4 GiB.
- `tests/vm-install.py`: unattended install in QEMU, then a boot check, for UEFI and BIOS. Profiles
  `server`, `encrypted` and `plasma`. GitHub runs them on every ISO release and every Monday.
- An [install report](https://github.com/KittyLinux/kittylinux/issues/new?template=install-report.yml)
  form for installs on real computers.

### Fixed

- Installer: the network check also tries HTTPS, for networks that block ping.
- Installer: the disk list leaves out disks that are too small, read-only, or the live USB, with
  sizes in GiB, and frees a disk that's still in use (swap, mounts, an open LUKS volume) before
  partitioning.
- Installer: signed packages on the ISO install (the live system now has the KittyLinux key), the
  install no longer waits at a `[Y/n]` question from `limine-mkinitcpio-hook`, and Limine boots the
  installed system on its own instead of stopping at its menu.
- `ci/build-iso.sh` works in a fresh clone.
- `khwd` 0.2.0-3 keeps the NVIDIA kernel headers and prints its notes once.

## [a002] - 2026-12-16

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

## [a001] - 2026-12-15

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

[Unreleased]: https://github.com/KittyLinux/kittylinux/compare/iso-b001...HEAD
[b001]: https://github.com/KittyLinux/kittylinux/compare/iso-a003...iso-b001
[a003]: https://github.com/KittyLinux/kittylinux/compare/iso-a002...iso-a003
[a002]: https://github.com/KittyLinux/kittylinux/releases/tag/iso-a002
[a001]: https://github.com/KittyLinux/kittylinux/releases/tag/iso-a001
