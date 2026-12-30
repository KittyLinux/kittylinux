# Updating

One command updates everything, and brings you to the newest KittyLinux:

```
kitty-update
```

Run it about once a week, without `sudo`. You never need a new ISO: an old install becomes b002, b003 and so on by
itself.

> **Coming from an older version?** Run `kitty-update` **twice**, then restart. The first run brings the new
> `kitty-update`, and the second one uses it.

## Which command for what

| I want to update | Command |
|---|---|
| Everything | `kitty-update` (or `kpm update`, which does the same) |
| One app, with the rest of the system | `sudo pacman -Syu NAME` |
| kpm on another Arch distro | `sudo pacman -Syu kpm/kpm` |
| KittyUSB | `sudo pacman -Syu kpm/kitty-usb` |
| Only what kpm built from recipes | `kpm update --recipes` |
| Only Flatpak apps | `flatpak update` |
| Only system packages, without the extras | `sudo pacman -Syu` |

Don't use `pacman -Sy NAME` (without the `u`) to install or update one app. It mixes new packages with an old system,
and that can break programs.

## What happens during an update

1. **News.** If an update needs you to do something, it stops and shows you what. Do it, then run
   `kitty-news --mark-read` and update again.
2. **A snapshot**, so you can [go back](restore.md).
3. **The signing keys, then all packages.** Press **Enter** when it asks `Proceed with installation?`
4. **Additions** that newer installs have, and the kpm source for community apps.
5. **What kpm built** from recipes. It shows what changed in an AUR recipe before it builds it.
6. **Flatpak apps.**
7. **A summary.** Restart when it says `Reboot needed`.

With `kitty-update --yes` it asks nothing, except when news needs you.

## Which version do I have?

```
fastfetch
```

The first line says something like `KittyLinux b002`. The letter means `a` alpha, `b` beta, `r` release, and higher numbers
are newer. At the end of an update you see the change: `KittyLinux: b001 -> b002`.

For programs:

```
kpm --version
kittyusb --version
pacman -Q NAME
```

## When an update fails

| You see | Do this |
|---|---|
| `failed retrieving file` or `404` | Wait a minute and run it again. The package list was just being replaced |
| `signature ... is unknown trust` or `invalid or corrupted package` | [Repair it](#repair-an-old-install) |
| `unable to lock database` | Another update is running, maybe Discover. Close it. If nothing is running: restart, then try again |
| `exists in filesystem` | Don't delete anything yet: [ask us](https://github.com/KittyLinux/kittylinux/discussions) and paste the message |
| `not enough free disk space` | `sudo pacman -Sc` clears old downloads. Old snapshots take space too: `sudo snapper list` |
| It stopped halfway | Run `kitty-update` again. Nothing is half-installed |
| The computer starts badly afterwards | Start a [snapshot](restore.md) from the boot menu |

### Repair an old install

This script finds your version, repairs keys, mirrors, clock and repository, and then updates. It keeps your files:

```
curl -fLO https://kittylinux.github.io/kittylinux/kitty-repair.sh
sudo bash kitty-repair.sh
```

Add `--check` to only look. [Every step it does](tools.md#kitty-repair)

## KittyUSB

```
kpm install kitty-usb
```

Open it from the app menu, or type `kittyusb` (`kitty-usb` is the same command). For a text version in the terminal:

```
kittyusb --cli
```

It updates together with your system. On Ubuntu, Debian and Fedora: `pipx upgrade kitty-usb`.
More about it: [KittyUSB](https://kittylinux.github.io/kittylinux/kittyusb.html).
