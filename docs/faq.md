# FAQ

## Is KittyLinux ready for my main computer?

Not yet, unless you're comfortable fixing things. KittyLinux is new and mostly tested in virtual
machines. Try it in a virtual machine or on a spare computer or disk first, and keep backups.

## How is KittyLinux different from Arch Linux?

It's Arch Linux with a friendly installer, settings tuned for desktops and gaming, a boot splash and
theme, and tools for updates, news, apps and drivers. Arch's packages, `pacman`, the AUR and the
[Arch wiki](https://wiki.archlinux.org) all work as usual. See [How KittyLinux is set up](system.md).

## How is it different from CachyOS?

KittyLinux borrows good ideas from CachyOS (and credits them, like its process rules), but it's a
separate project: its own installer, tools, branding and packages, and plain Arch packages instead of
CachyOS's rebuilt ones. KittyLinux isn't affiliated with CachyOS.

## Do I have to use the terminal?

For installing, yes: the installer runs in a text screen, but you only pick from menus. After that,
the Welcome app, Discover (Plasma) or GNOME Software, and the system settings cover most things. Some
fixes are still easiest in a terminal, and the docs show the commands.

## How do I update?

Run `kitty-update` about once a week. It also shows your KittyLinux version: `a001` is an alpha, `b001` a
beta and `r001` a release. See [After installing](after-install.md#update-the-system).

## Why don't KittyLinux's own packages update?

They update through the online `[kittylinux]` repository. Systems installed from the 2026.12.15 or
2026.12.16 ISO don't have it configured yet: [Using the KittyLinux repository](repository.md#add-it-to-an-older-install)
shows how to add it. Arch's packages (everything else) always update normally.

## Can I install KittyLinux next to Windows?

Yes. See [Dual boot with Windows](install.md#dual-boot-with-windows).

## Can I use it without a desktop, as a server?

Yes. Pick **SSH Server** as the desktop. You get a text-only system with SSH turned on and allowed
through the firewall.

## Which desktop should I pick?

**KDE Plasma** if you're not sure: it's the most tested on KittyLinux, and the most familiar if you're
coming from Windows. **GNOME** is simpler and works more like a phone or a Mac. Hyprland, Sway and i3
are for people who want to set everything up themselves.

## Does my game work?

Look it up on [ProtonDB](https://www.protondb.com). Games with anti-cheat only work if their makers
allow Linux: see [Are We Anti-Cheat Yet?](https://areweanticheatyet.com) and [Gaming](gaming.md).

## Does it work with NVIDIA?

Yes. `khwd` installs NVIDIA's driver for GTX 16xx, RTX 20xx and newer, and the open nouveau driver for
older cards.

## Can I install another kernel?

Yes, for example `sudo pacman -S linux-lts linux-lts-headers`. Then add it to your boot menu:

- **GRUB:** `sudo grub-mkconfig -o /boot/grub/grub.cfg`
- **systemd-boot:** copy `/boot/loader/entries/kittylinux.conf`, and change the `vmlinuz-` and
  `initramfs-` names in the copy.
- **Limine:** installs since 2026.12.17 add it by themselves. Older ones: copy the `/KittyLinux`
  block in `/boot/limine.conf` with a new name, and change the file names.

## Where does the name come from?

The logo: a kitten hugging Tux, the Linux penguin.

## Is it free?

Yes. KittyLinux is free software under the
[GPL-3.0-or-later](https://github.com/KittyLinux/kittylinux/blob/main/LICENSE), and its artwork is CC BY-SA 4.0.

## How can I help?

Test it and report bugs, improve these docs, or send code. See
[CONTRIBUTING.md](../CONTRIBUTING.md).

## Does the website or the app store track me?

No. Searches in the store happen in your browser. The page of a community app adds 1 to a daily counter, without storing
anything about you, and not at all when your browser asks not to be tracked. Developers who log in are remembered by their
public GitHub name for 7 days. [What exactly is stored](https://github.com/KittyLinux/kittylinux/blob/main/store/README.md)
