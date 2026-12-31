# Building KittyLinux

You can build KittyLinux's packages and ISO yourself. This is how the official ISO is made.

## What you need

- **Arch Linux** or a close relative (EndeavourOS, CachyOS, Manjaro may work), x86-64.
- About **10 GB** of free disk space and a good internet connection.
- These packages:

```
sudo pacman -S --needed archiso git base-devel
```

## Get the source

```
git clone https://github.com/KittyLinux/kittylinux.git
cd kittylinux
```

| Folder | What's in it |
|---|---|
| `iso/` | The live ISO: package list, boot menus, files in `airootfs/` |
| `iso/airootfs/usr/local/bin/startinstallbn` | The installer |
| `packages/` | KittyLinux's own packages ([details](../packages/README.md)) |
| `ci/` | Build scripts |
| `branding/` | The logo and the script that makes every image from it |
| `website/`, `news/` | The website and its news |
| `tests/` | Answers files for unattended test installs |
| `docs/` | These docs and the [specification](SPEC.md) |

## Build the packages only

```
./ci/build-packages.sh
```

Run it as your normal user, **not** with `sudo`. It builds every package in `packages/` into
`out/repo/`, makes a pacman repository there (`kittylinux.db`), and runs the **name sweep**, which
checks that no package mentions CachyOS outside the credits.

The packages are built from a neutral folder (`/tmp/kittylinux-packages`) with fixed settings
(`ci/makepkg.conf`), so they record nothing about your computer: not your username, your folders or
your installed packages.

To publish a package, raise its `pkgrel` and push: the workflow in
[kittylinux-repo](https://github.com/KittyLinux/kittylinux-repo) builds, signs and publishes new versions
within an hour (see [Signing](signing.md)).

To try a package on your own system:

```
sudo pacman -U out/repo/kittylinux-tools-*.pkg.tar.zst
```

## Build the ISO

```
./ci/build-iso.sh
```

This:

1. builds the packages as your user (step above),
2. copies the ISO profile and adds the packages as a local repository, so the live system gets
   `kittylinux-branding` and the installer can install the rest from `/opt/kittylinux/repo`,
3. runs `mkarchiso`, which downloads the live system's packages and builds the image.

It takes 10 to 30 minutes. The ISO lands in `out/`, named after the version, like
`out/kittylinux-b001-x86_64.iso`. Building the same version again replaces it.

To build one [edition](editions.md), add its name:

```
./ci/build-iso.sh deck
```

To raise the version before a new release (`a` is alpha, `b` beta, `r` release):

```
./ci/set-version.sh b002
```

The build uses `work/` and `work-profile/` in the source folder (not `/tmp`, which is in memory on Arch)
and deletes them when it's done.

### Common build errors

| Error | Fix |
|---|---|
| `Run it as your normal user` | Run `./ci/build-iso.sh` from your own account, not from a root shell |
| `no entry in /etc/subuid` | Use `sudo ./ci/build-iso.sh`, or add your user: `sudo usermod --add-subuids 100000-165535 --add-subgids 100000-165535 $USER` |
| `exists in filesystem` | A file is both in `iso/airootfs` and in `kittylinux-branding`. The build now checks this first and names the files: delete them from `iso/airootfs` |
| `target not found: ...` | A package in `iso/packages.x86_64` was renamed or removed in Arch. Remove or rename it |
| `Name sweep failed` | A package mentions a name it shouldn't. The message names the file |
| Warnings about missing database files, `libfakeroot internal error` | Harmless |

## Release

The whole ISOs go to the [Internet Archive](https://archive.org), which also makes a torrent for each one. GitHub gets a
copy as a backup, in parts when an ISO is 2 GiB or more.

1. Build the ISOs, test them, and [sign them](signing.md#sign-an-iso).
2. Run `./ci/release-info.py`. It writes `website/downloads.json`, splits big ISOs into
   `out/github/`, and prints which files go where.
3. Upload the ISOs with `./ci/upload-archive.sh` (sign in once with `ia configure`), then run the
   *Mirror a release* workflow on GitHub: it copies them into a draft release, with the text in `.github/release-notes/`.
4. When every link works, commit and push `website/downloads.json`. The website and KittyUSB then offer them.

## Test in a virtual machine

Testing in a virtual machine is the safest way to try a change. Two ways:

**By hand:** boot the ISO in VirtualBox, GNOME Boxes or virt-manager (with UEFI), and run
`startinstallbn`.

**Unattended:** the installer can run with no questions from an answers file, which makes repeated
tests quick:

```
startinstallbn --answers /path/to/plasma.conf
```

[tests/profiles/plasma.conf](../tests/profiles/plasma.conf) installs Plasma with Limine onto
`/dev/vda`. Copy it to a USB stick or a shared folder, or type it in the live system with `nano`.
Change `DISK`, `DESKTOP`, `BOOTLOADER` and the rest to test other choices. It must contain
`CONFIRM_ERASE=yes` and erases `DISK` without asking, so only use it in virtual machines.

After the install, check the list in [Advanced install, step 18](advanced-install.md#18-check-that-it-worked).

**Fully automatic:** [tests/vm-install.py](../tests/vm-install.py) does all of it in QEMU. It boots
the ISO, installs from a profile, boots the installed disk and checks that it works: a login
prompt, Btrfs root, KittyLinux's packages and no failed services. No root needed, but it needs
`qemu-system-x86_64`, `edk2-ovmf`, `bsdtar` and `/dev/kvm`, and about 3 GB of free RAM.

```
tests/vm-install.py --iso out/kittylinux-*.iso                                   # Plasma, UEFI, Limine
tests/vm-install.py --iso out/kittylinux-*.iso --profile tests/profiles/server.conf             # quickest
tests/vm-install.py --iso out/kittylinux-*.iso --profile tests/profiles/encrypted.conf --firmware bios
```

| Profile | Tests |
|---|---|
| `plasma.conf` | KDE Plasma, Limine with snapshot entries, the default kernel (`linux-kitty`), zram |
| `server.conf` | No desktop, systemd-boot, `linux` (the quickest: least to download) |
| `encrypted.conf` | LUKS2 encryption, a swapfile, GRUB, `linux-lts`, no desktop |

`--firmware bios` tests legacy BIOS (always with GRUB). `--installer iso/airootfs/usr/local/bin/startinstallbn`
tests your changed installer without rebuilding the ISO, as long as the ISO carries the packages it
expects. `-v` prints the VM's console, `--show` opens its screen. The logs (`install.log`,
`boot.log` and `startinstallbn.log`) stay in the work folder it prints.

On GitHub, the [VM install test](https://github.com/KittyLinux/kittylinux/actions/workflows/vm-install.yml)
workflow runs the `server` (UEFI), `encrypted` (BIOS) and `plasma` (UEFI) tests on the newest ISO
release: when an ISO is released, every Monday, and when you start it by hand under **Actions**. The
logs are kept as artifacts of the run.

## Test on a real computer

Virtual machines don't catch everything: firmware, graphics cards, Wi-Fi and disks differ. After
installing on a real computer, please
[send an install report](https://github.com/KittyLinux/kittylinux/issues/new?template=install-report.yml),
whether it worked or not. It's how [installer reliability](https://github.com/KittyLinux/kittylinux/issues/2)
gets tested.

## Change something

| You want to change | Edit | Then |
|---|---|---|
| What KittyLinux installs on new systems | `base_packages` and `desktop_packages` in the installer | Build the ISO |
| A setting or file on installed systems | The package in `packages/` (raise its `pkgrel`) | `./ci/build-packages.sh` |
| The logo or wallpapers | `branding/logo-source.jpg`, then run `python3 branding/export.py` | Build the packages |
| The live system | `iso/packages.x86_64`, `iso/airootfs/` | Build the ISO |
| The website | `website/build.py`, `news/`, `docs/` | `python3 website/build.py --out _site` |

Before you send a change, read [CONTRIBUTING.md](../CONTRIBUTING.md). GitHub checks every change with
ShellCheck, builds every package in a clean Arch container, and runs the name sweep.
