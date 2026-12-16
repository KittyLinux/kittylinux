# KittyLinux 🐱🐧

A rolling-release Linux distribution tuned for performance and gaming, built on the Arch Linux
package base. Our mascot is a kitty hugging Tux.

> **Website: [kittylinux.github.io/kittylinux](https://kittylinux.github.io/kittylinux/)** ·
> **Docs: [install guide](docs/install.md), [advanced (manual) install](docs/advanced-install.md),
> [all docs](docs/README.md)**
>
> **Status: prototype.** The first ISO is out:
> [download KittyLinux](https://github.com/KittyLinux/kittylinux/releases). It is tested in
> VirtualBox; try it in a virtual machine before a real computer. The full plan is in
> [docs/SPEC.md](docs/SPEC.md), and progress follows the [roadmap](#roadmap).

## What it is

### Works today (phase 1)

- **Fast setup:** the `linux-zen` kernel by default (or `linux` / `linux-lts`), compressed swap in
  RAM (zram), `ananicy-cpp` and a tuned `makepkg.conf`.
- **Ready for games:** `kitty-suite -gaming` installs Steam, Wine, Heroic, Lutris, Gamescope,
  MangoHud and GameMode. Roblox works through Sober and Vinegar from Flathub.
- **Automatic drivers:** `khwd -a` detects your graphics card and installs AMD, Intel or NVIDIA
  drivers (nouveau for older NVIDIA cards).
- **Snapshots:** Btrfs with Snapper. `kitty-update` takes a snapshot before each update.
- **Secure and private:** firewall on from the first boot, optional full-disk encryption (LUKS2),
  no telemetry.
- **Easy start:** a keyboard-driven installer with a waiting screen, and a graphical Welcome app on
  first login. Firefox, LibreOffice, Flatpak and Flathub come pre-installed.
- **Your desktop:** KDE Plasma (recommended), GNOME, Xfce, Hyprland, Sway, i3, or a server with
  no desktop.

Phase 2 uses **plain Arch Linux packages plus KittyLinux's own packages** ([packages/](packages/README.md)):
branding, settings, process rules, `khwd` and the `kitty-*` tools. The ISO carries them; an online
KittyLinux repository for updates comes in phase 3.

### Planned

- KittyLinux's own `linux-kitty` kernel (BORE scheduler, sched-ext) and Proton-Kitty
- KittyLinux package repositories, including x86-64-v3 / v4 / Zen 4 optimised builds
- Booting into an older snapshot from the Limine menu, to roll back
- GPG-signed ISOs and packages
- More tools: KittyTune, KittyGame, KittySnap and more (see the [tools roadmap](docs/ROADMAP.md));
  [KittyUSB](https://github.com/KittyLinux/kitty-usb), the USB writer for any Linux, is out

See the [roadmap](#roadmap) and [docs/SPEC.md](docs/SPEC.md) for details.

## How it works

1. **Boot the live ISO.** It starts in a terminal and greets you.
2. **Run `startinstallbn`.** A keyboard-only installer walks you through disks, desktop and
   kernel choice.
3. **Pick your setup.** On first boot, `kitty-welcome` asks how much to install, then runs
   `kitty-suite`:

| Command | What it installs |
|---|---|
| `kitty-suite -min` | CLI tools, PipeWire audio, Flatpak, drivers |
| `kitty-suite -gaming` | Steam, Wine, Heroic, Lutris, Gamescope, MangoHud, Roblox (Sober/Vinegar) and more |
| `kitty-suite -full` | `-min` + `-gaming` + apps, fonts and Btrfs tools |
| `kitty-suite -dev` | Compilers, Python, Rust, Node, Go, Podman/Docker, VS Code |
| `kitty-suite -creator` | OBS, Kdenlive, GIMP, Krita, Blender, Audacity |
| `kitty-suite -office` | LibreOffice, Thunderbird, Office-compatible fonts |

Other built-in commands:
- `kitty-update`: checks the news, takes a snapshot, then updates packages and Flatpaks.
- `kitty-news`: shows KittyLinux and Arch news, including updates that need manual steps.

## Roadmap

| Phase | Goal | Status |
|---|---|---|
| 1 | Prototype ISO with the installer and KittyLinux tools, using plain Arch packages | Done (first ISO released) |
| 2 | Small package forks (settings, branding, hardware detection, gaming meta-packages) | Done: 10 packages, installed from the ISO |
| 3 | Hosting on GitHub: signed package repo and ISO releases | Done: signed [package repo](https://github.com/KittyLinux/kittylinux-repo) and signed ISOs (from 2026.12.16) |
| 4 | Heavy forks: `linux-kitty`, `proton-kitty`, `wine-kitty` | In progress: `linux-kitty` building |
| 5 | Automated nightly builds and VM install tests | Planned |
| 6 | Optimised v3 / v4 / Zen 4 package repos | Planned |
| 7 | Public release: website, wiki, monthly ISOs | Planned |

The order of the KittyLinux tools (KittyUSB, KittyUpdate, KittyHWD, KittyTune and the rest) is in the
[tools roadmap](docs/ROADMAP.md), with an issue for each tool.

## Building from source

On an Arch-based system:

```bash
sudo pacman -S --needed archiso devtools git
```
```bash
git clone https://github.com/KittyLinux/kittylinux && cd kittylinux
```
```bash
sudo ./ci/build-iso.sh
```

Test the ISO in a VM (UEFI):

```bash
run_archiso -u -i ./out/kittylinux-*.iso
```

The ISO lands in `out/`. Boot it, then run `startinstallbn`. For an unattended test install
in a VM, see [tests/profiles/plasma.conf](tests/profiles/plasma.conf).

`build-iso.sh` first builds KittyLinux's packages (`ci/build-packages.sh`, run as your user) and
puts them on the ISO. You can also build only the packages: see [packages/README.md](packages/README.md).

**Differences from the spec so far:** Arch's `linux-zen`, `linux` and `linux-lts` kernels stand in for
`linux-kitty`; `khwd` is KittyLinux's own shell script instead of a fork of `chwd`; Heroic and
Vesktop come from Flathub; `paru` is built from the AUR. Limine has no snapshot boot entries yet
(that needs `limine-snapper-sync`).

## Downloads

Packages and ISOs are signed with the **KittyLinux Release Key**, fingerprint
`672F 51FE 57F9 F8B9 7B3B  19BA 3AEC 8F16 CA95 52C5` (see [Using the KittyLinux repository](docs/repository.md#the-signing-key)).

Get the newest ISO from the
[Releases page](https://github.com/KittyLinux/kittylinux/releases). Each ISO comes with a
SHA-256 checksum. To verify a download:

```bash
sha256sum -c kittylinux-*.iso.sha256
```

ISOs from 2026.12.16 on also come with a signature (`.iso.sig`). Import the key once, then check it:

```bash
curl -LO https://raw.githubusercontent.com/KittyLinux/kittylinux/main/packages/kittylinux-keyring/kittylinux.asc
gpg --import kittylinux.asc
gpg --verify kittylinux-*.iso.sig kittylinux-*.iso
```

## Contributing

- **Bugs and hardware problems:** open an [issue](https://github.com/KittyLinux/kittylinux/issues).
- **Questions and ideas:** start a [discussion](https://github.com/KittyLinux/kittylinux/discussions).
- **Security problems:** report them privately, see [SECURITY.md](SECURITY.md).
- **Code, testing and docs:** see [CONTRIBUTING.md](CONTRIBUTING.md) and the
  [code of conduct](CODE_OF_CONDUCT.md). Changes are listed in the [changelog](CHANGELOG.md).

## License

KittyLinux's own code (scripts, configs, PKGBUILDs, CI) is licensed under
[GPL-3.0-or-later](LICENSE). Artwork is CC BY-SA 4.0. The KittyLinux name and logo are
reserved for the project, so forks must use their own name.

## Thanks

Built on Arch Linux packages, with performance work from CachyOS. KittyLinux also builds on BORE,
sched-ext, Proton, Wine, Limine, Plymouth, paru, ananicy-cpp, fastfetch and VinegarHQ. Every
upstream license is kept.

KittyLinux is not affiliated with or endorsed by Arch Linux, CachyOS, Valve or Roblox.
