# KittyLinux documentation

KittyLinux is a fast, friendly Linux for gaming, built on Arch. These pages explain how to
install it, use it, fix it and build it.

## Start here

- [Installing KittyLinux](install.md): download, make a USB stick, run the installer, dual boot.
- [The versions of KittyLinux](editions.md): live Plasma, live Xfce or text only, and versions for
  NVIDIA, AMD, Steam Deck, cinema and servers.
- [Advanced install (manual)](advanced-install.md): set up KittyLinux by hand, command by
  command, the way the installer does it. For people who want full control.
- [The KittyLinux Handbook](handbook/README.md): the **advanced install**. Every step explained,
  every command and config file left to you, with `kitty-check` to check your work. Its
  [extreme install](handbook/extreme.md) gives you only the goals.
- [Test KittyLinux on your PC](testing.md): an easy test without installing, and the tested computers.
- [After installing](after-install.md): your first steps, apps, drivers and updates.

## Using KittyLinux

- [Gaming](gaming.md): Steam, Proton, Lutris, Heroic, MangoHud, Gamescope and Roblox.
- [Updating](updating.md): the system, kpm, KittyUSB, and what to do when an update fails.
- [Installing apps with kpm](kpm.md): the Kitty Package Manager and its community recipes.
- [KittyLinux tools](tools.md): `kitty-update`, `kitty-news`, `kitty-suite`, `kitty-welcome` and `khwd`.
- [How KittyLinux is set up](system.md): disks, snapshots, swap, tuning and what each KittyLinux
  package changes.
- [Using the KittyLinux repository](repository.md): KittyLinux's own package repository, the signing key,
  and adding the repository to older installs.

## When something goes wrong

- [Undo a bad update](restore.md): go back to a snapshot, from the boot menu or the live USB.
- [Troubleshooting](troubleshooting.md): boot problems, drivers, Wi-Fi, logs.
- [FAQ](faq.md): short answers to common questions.

## For contributors

- [Tools roadmap](ROADMAP.md): which KittyLinux tools come next, in order, with an issue for each.
- [Building KittyLinux](building.md): build the packages and the ISO yourself, and test installs in
  a virtual machine.
- [Packages](../packages/README.md): KittyLinux's own packages.
- [Signing](signing.md): the signing key, publishing packages and signing ISOs.
- [Specification](SPEC.md): the full design of KittyLinux, including parts that aren't built yet.
- [Contributing](../CONTRIBUTING.md) and the [security policy](../SECURITY.md).

## What works today

KittyLinux is in **phase 3** of its [roadmap](../README.md#roadmap). That means:

- The ISO, the installer, the KittyLinux tools and the KittyLinux packages work.
- Packages come from Arch Linux, plus KittyLinux's own packages, which the ISO carries.
- KittyLinux's own packages update online from the signed `[kittylinux]` repository (phase 3). Systems
  installed from the first two ISOs need to [add it once](repository.md#add-it-to-an-older-install).
- KittyLinux's own kernel, [`linux-kitty`](kernel.md), is the default from the 2026.12.17 ISO (phase 4).
  Its Proton and Wine forks come later.

Need help? Ask in [GitHub Discussions](https://github.com/KittyLinux/kittylinux/discussions).
Found a bug? [Open an issue](https://github.com/KittyLinux/kittylinux/issues).
