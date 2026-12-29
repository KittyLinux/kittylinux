# After installing

You've rebooted into KittyLinux. Here's what to do next.

## First login

Log in with the username and password you chose. On Plasma, GNOME and Xfce, the **Welcome app** opens
by itself. It offers:

- **Install apps:** one-click bundles for gaming, everyday use, developing, creating and office work
  (the same bundles as [`kitty-suite`](tools.md#kitty-suite)).
- **Keep it fresh:** update everything, or check your graphics drivers.
- **Help and community:** these docs, the forum and the source code.
- A switch to show it at every login.

You can open it again any time from the app menu (**Welcome to KittyLinux**) or by running `kitty-welcome`.
On Hyprland, Sway and i3, and over SSH, the terminal greets you with a hint to run `kitty-welcome`
instead.

## Update the system

Updates come often on KittyLinux, because Arch is a rolling release: there are no big version upgrades,
just small updates all the time. Update about once a week:

```
kitty-update
```

It does this, in order:

1. **Checks the news** from KittyLinux and Arch. If an update needs you to do something by hand, it
   stops and tells you, instead of breaking your system.
2. **Takes a snapshot** of the system, so you can go back if something goes wrong
   (see [Troubleshooting](troubleshooting.md#undo-a-bad-update)).
3. **Updates the packages**, with `paru` (also AUR packages) if you have it, otherwise with `pacman`,
   and adds what newer KittyLinux installs come with.
4. **Updates Flatpak apps.**
5. **Tells you whether to restart**, for example after a kernel update.

Plasma's **Discover** and GNOME's **Software** can update Flatpak apps too. For system packages,
`kitty-update` is safer, because it checks the news and takes a snapshot first.

Does the update fail, or is your install from an old ISO? Use [`kitty-repair`](tools.md#kitty-repair).

## Install apps

There are three places apps come from:

| Source | How | Good for |
|---|---|---|
| **Arch repositories** | `sudo pacman -S name`, or `kitty-suite` | Most apps, drivers and tools. Fast updates. |
| **Flathub** (Flatpak) | Discover, GNOME Software, or `flatpak install flathub name` | Desktop apps that update on their own schedule: Discord, Spotify, Heroic, Bottles. |
| **AUR** | `paru -S name` (install paru with `sudo kitty-suite -min`) | Everything else. Built by volunteers, so read what you install. |

Search them:

```
pacman -Ss firefox
flatpak search spotify
paru -Ss heroic
```

### App bundles

`kitty-suite` installs whole sets of apps at once, and it's safe to run again:

```
sudo kitty-suite            # a menu
sudo kitty-suite -gaming    # Steam, Lutris, Heroic, Wine, Gamescope, MangoHud, ...
sudo kitty-suite -office -creator
```

See [KittyLinux tools](tools.md#kitty-suite) for what each bundle contains.

## Graphics drivers

The installer already ran `khwd`, so your drivers should be in place. If you add or change a graphics
card later:

```
khwd --list
sudo khwd -a
```

Then restart. See [Gaming](gaming.md#graphics-drivers) for NVIDIA details.

## Firmware updates

Many laptops and some parts (SSDs, docks, webcams) get firmware updates through `fwupd`:

```
fwupdmgr refresh
fwupdmgr get-updates
fwupdmgr update
```

## Firewall

The firewall (`ufw`) is on. It blocks connections from other computers and allows everything you start
yourself. If you run a server, open its port:

```
sudo ufw allow 25565/tcp     # example: a Minecraft server
sudo ufw status
```

## Your shell

Your terminal uses **fish**, which suggests commands as you type (press **→** to accept). Your own
settings go in `~/.config/fish/config.fish`. To use bash instead:

```
chsh -s /bin/bash
```

## Secure Boot

KittyLinux starts with Secure Boot turned off. If you need it (some anti-cheat games ask for it),
`sbctl` is installed: see the [Arch wiki on Secure Boot](https://wiki.archlinux.org/title/Unified_Extensible_Firmware_Interface/Secure_Boot#Assisted_process_with_sbctl).
Do this only if you're comfortable in the UEFI settings: a mistake there can stop the computer from
starting until you turn Secure Boot off again.

## Learn more

- [Gaming](gaming.md)
- [KittyLinux tools](tools.md)
- [How KittyLinux is set up](system.md)
- [Troubleshooting](troubleshooting.md)
