# KittyLinux 🐱🐧

A rolling-release Linux distribution tuned for performance and gaming, built on the Arch Linux
package base. Our mascot is a kitty hugging Tux.

> **Website: [kittylinux.github.io/kittylinux](https://kittylinux.github.io/kittylinux/)** ·
> **Docs: [install guide](docs/install.md), [advanced (manual) install](docs/advanced-install.md),
> [all docs](docs/README.md)**
>
> **Status: beta.** [Download KittyLinux from our website](https://kittylinux.github.io/kittylinux/download.html).
> It is tested in virtual machines and on a few real computers; back up your files first. The full plan is in
> [docs/SPEC.md](docs/SPEC.md), and progress follows the [roadmap](#roadmap).

## Help test it on a real PC

KittyLinux needs testers with real computers: laptops, desktops, AMD, Intel, NVIDIA, new and old.

- **Easy, about 10 minutes:** start it from a USB stick, look around, and don't install anything.
- **Full test:** install it on a spare computer. Back up your files first.

Then **[send a report](https://github.com/KittyLinux/kittylinux/issues/new?template=install-report.yml)**, even if it failed.
[How to test, and which computers are tested](docs/testing.md).

## What it is

### Works today

- **Fast setup:** KittyLinux's own `linux-kitty` kernel by default, with the BORE scheduler (or
  `linux-zen` / `linux` / `linux-lts`), compressed swap in RAM (zram), `ananicy-cpp` and a tuned
  `makepkg.conf`.
- **Ready for games:** `kitty-suite -gaming` installs Steam, Wine, Heroic, Lutris, Gamescope,
  MangoHud and GameMode. Roblox works through Sober and Vinegar from Flathub.
- **Automatic drivers:** `khwd -a` detects your graphics card and installs AMD, Intel or NVIDIA
  drivers (nouveau for older NVIDIA cards).
- **Snapshots:** Btrfs with Snapper. `kitty-update` takes a snapshot before each update, and you can
  start an older snapshot from the Limine or GRUB boot menu.
- **Secure and private:** firewall on from the first boot, optional full-disk encryption (LUKS2),
  no telemetry.
- **Easy start:** a keyboard-driven installer with a waiting screen, and a graphical Welcome app on
  first login. Firefox, LibreOffice, Flatpak and Flathub come pre-installed.
- **Your desktop:** KDE Plasma (recommended), GNOME, Xfce, Hyprland, Sway, i3, or a server with
  no desktop.

KittyLinux uses **plain Arch Linux packages plus KittyLinux's own packages** ([packages/](packages/README.md)):
the `linux-kitty` kernel, branding, settings, process rules, `khwd` and the `kitty-*` tools. They come
signed from the online [KittyLinux repository](docs/repository.md), and the ISO carries them too.

### Planned

- Proton-Kitty and Wine-Kitty
- Optimised x86-64-v3 / v4 / Zen 4 package repositories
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
| 4 | Heavy forks: `linux-kitty`, `proton-kitty`, `wine-kitty` | In progress: [`linux-kitty`](docs/kernel.md) is the default from 2026.12.17; Proton and Wine next |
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
./ci/build-iso.sh
```

Test the ISO in a VM (UEFI):

```bash
run_archiso -u -i ./out/kittylinux-*.iso
```

The ISO lands in `out/`. Boot it, then run `startinstallbn`. For an unattended test install
in a VM, see [tests/profiles/plasma.conf](tests/profiles/plasma.conf).

`build-iso.sh` first builds KittyLinux's packages (`ci/build-packages.sh`, run as your user) and
puts them on the ISO. You can also build only the packages: see [packages/README.md](packages/README.md).

**Differences from the spec so far:** `khwd` is KittyLinux's own shell script instead of a fork of
`chwd`; Heroic and Vesktop come from Flathub; `paru` is built from the AUR.

Missing an app? [`kpm`](docs/kpm.md), the Kitty Package Manager, searches the repositories, our
[community recipes](https://github.com/KittyLinux/kpm-packages), the AUR and Flathub. Browse them in the
[app store](https://kittylinux.github.io/kittylinux/apps.html), or [publish your own app](https://kittylinux.github.io/kittylinux/publish.html).

## Downloads

Packages and ISOs are signed with the **KittyLinux Release Key**, fingerprint
`672F 51FE 57F9 F8B9 7B3B  19BA 3AEC 8F16 CA95 52C5` (see [Using the KittyLinux repository](docs/repository.md#the-signing-key)).

**Download from [our website](https://kittylinux.github.io/kittylinux/download.html) or our
[Internet Archive](https://archive.org/search?query=kittylinux) pages.** They have every version, whole, with a torrent.
[Which version is for me?](https://kittylinux.github.io/kittylinux/choose.html)

The files under *Releases* here are a backup, and an ISO that is too big for GitHub is split into parts there
(`.iso.001`, `.iso.002`). [KittyUSB](https://kittylinux.github.io/kittylinux/kittyusb.html) puts them together by itself. By hand:

```bash
cat kittylinux-*.iso.0* > kittylinux.iso
```

Each ISO comes with a SHA-256 checksum. To verify a download:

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

## Made with AI

KittyLinux is made with a lot of help from AI: code, docs and website. Releases are tested in virtual machines, and
testing on real computers has started. Found a mistake? Please [report it](https://github.com/KittyLinux/kittylinux/issues).

## License

KittyLinux's own code (scripts, configs, PKGBUILDs, CI) is licensed under
[GPL-3.0-or-later](LICENSE). Artwork is CC BY-SA 4.0. The KittyLinux name and logo are
reserved for the project, so forks must use their own name.

## Thanks

Built on Arch Linux packages, with performance work from CachyOS. KittyLinux also builds on BORE,
sched-ext, Proton, Wine, Limine, Plymouth, paru, ananicy-cpp, fastfetch and VinegarHQ. Every
upstream license is kept.

KittyLinux is not affiliated with or endorsed by Arch Linux, CachyOS, Valve or Roblox.
