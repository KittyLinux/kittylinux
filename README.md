# KittyLinux 🐱🐧

A rolling-release Linux distribution tuned for performance and gaming, built on the Arch Linux
package base. Our mascot is a kitty hugging Tux.

> **Status: early development.** No ISO download is available yet, but you can build the
> phase 1 prototype yourself (see [Building from source](#building-from-source)). The full plan
> is in [docs/SPEC.md](docs/SPEC.md), and progress follows the [roadmap](#roadmap).

## What it is

- **Fast by default:** its own `linux-kitty` kernel (BORE/EEVDF scheduler, sched-ext support),
  system tuning, `ananicy-cpp` and zram, all set up on install.
- **Ready for games:** Proton-Kitty, Wine, Steam, Heroic, Lutris, Gamescope, MangoHud and GameMode
  are one command away. Roblox works through Sober and Vinegar from Flathub.
- **Automatic drivers:** `khwd -a` detects your GPU and installs the right drivers, including NVIDIA.
- **Optimised packages:** the installer detects your CPU and turns on matching x86-64-v3, v4 or
  Zen 4/5 repositories.
- **Keyboard-driven:** a simple text-mode installer and terminal tools you control fully.
  Flatpak and Flathub come pre-installed.
- **Snapshots:** Btrfs, plus the Limine bootloader with Snapper. `kitty-update` takes a snapshot
  before each update, and you can boot into an older one to roll back.
- **Your desktop:** KDE Plasma (recommended), GNOME, Xfce, Hyprland, Sway, i3, or a server with
  no desktop.

## How it works

1. **Boot the live ISO.** It starts in a terminal and greets you.
2. **Run `startinstallbn`.** A keyboard-only installer walks you through disks, desktop and
   kernel choice.
3. **Pick your setup.** On first boot, `kitty-welcome` asks how much to install, then runs
   `kitty-suite`:

| Command | What it installs |
|---|---|
| `kitty-suite -min` | CLI tools, PipeWire audio, Flatpak, drivers |
| `kitty-suite -gaming` | Steam, Proton-Kitty, Wine, Heroic, Lutris, MangoHud, Roblox (Sober/Vinegar) and more |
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
| 1 | Prototype ISO with the installer and KittyLinux tools, using plain Arch packages | In progress (untested) |
| 2 | Small package forks (settings, branding, hardware detection, gaming meta-packages) | Planned |
| 3 | Hosting on GitHub: package repo and first ISO release | Planned |
| 4 | Heavy forks: `linux-kitty`, `proton-kitty`, `wine-kitty` | Planned |
| 5 | Automated nightly builds and VM install tests | Planned |
| 6 | Optimised v3 / v4 / Zen 4 package repos | Planned |
| 7 | Public release: website, wiki, monthly ISOs | Planned |

## Building from source

On an Arch-based system:

```bash
sudo pacman -S --needed archiso devtools git
```
```bash
git clone https://github.com/auser101/kittylinux && cd kittylinux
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

**Phase 1 differences from the spec:** the prototype uses Arch's `linux-zen`, `linux` and
`linux-lts` kernels in place of `linux-kitty`, `kitty-hwd` in place of `khwd`, Heroic and
Vesktop from Flathub, and builds `paru` from the AUR. Limine has no snapshot boot entries yet
(that needs `limine-snapper-sync`). The logo is a placeholder until the real artwork is done.

## Downloads

When released, ISOs will be on the
[Releases page](https://github.com/auser101/kittylinux/releases/latest), each with a SHA-256
checksum and a GPG signature. To verify a download:

```bash
sha256sum -c kittylinux-*.iso.sha256
```
```bash
gpg --verify kittylinux-*.iso.sig kittylinux-*.iso
```

## Contributing

- **Bugs and hardware problems:** open an [issue](https://github.com/auser101/kittylinux/issues).
- **Questions and ideas:** start a [discussion](https://github.com/auser101/kittylinux/discussions).

## License

KittyLinux's own code (scripts, configs, PKGBUILDs, CI) is licensed under
[GPL-3.0-or-later](LICENSE). Artwork will be CC BY-SA 4.0. The KittyLinux name and logo are
reserved for the project, so forks must use their own name.

## Thanks

Built on Arch Linux packages, with performance work from CachyOS. KittyLinux also builds on BORE,
sched-ext, Proton, Wine, Limine, Plymouth, paru, ananicy-cpp, fastfetch and VinegarHQ. Every
upstream license is kept.

KittyLinux is not affiliated with or endorsed by Arch Linux, CachyOS, Valve or Roblox.
