# The versions of KittyLinux

There is one KittyLinux, on several ISOs. The main ones differ only in what the USB stick starts:

| ISO | The USB stick starts | Installer | For |
|---|---|---|---|
| **KDE Plasma** | A live Plasma desktop | Graphical | Most computers with 4 GB of memory or more |
| **Xfce** | A live Xfce desktop | Graphical | Older computers, 2 to 4 GB of memory |
| **Text** | A root terminal | `startinstallbn`, in text | People who like a terminal. The smallest ISO |

**Every ISO installs any desktop:** KDE Plasma, Xfce, GNOME, Hyprland, Sway, i3, or none. So you can start the
Xfce ISO and install Plasma.

For special computers:

| ISO | For | What is different |
|---|---|---|
| **NVIDIA** | GeForce GTX 16, RTX 20 and newer | NVIDIA's driver, also in the live system |
| **AMD** | Radeon cards, Ryzen with graphics | Mesa's Vulkan driver with 32-bit games, and LACT for fans and power |
| **Deck** | Steam Deck and other handhelds | Starts in Gaming Mode when you keep Plasma as the desktop |
| **Cinema** | A PC under the TV | Starts in Kodi when you keep Plasma as the desktop |
| **Server** | Servers | SSH, Podman and the long-term kernel. No desktop unless you pick one |

> **Coming with b002.** Until then, the b001 ISO starts Xfce or Plasma, and installs any desktop. Not sure which one
> you need? [Answer six questions](https://kittylinux.github.io/kittylinux/choose.html).

## Deck

After the install, KittyLinux starts in Steam's **Gaming Mode**, without a login screen. The first start
downloads Steam, so connect to the internet during the install.

- **To the desktop:** Steam menu → Power → Switch to Desktop.
- **Back:** *Return to Gaming or Cinema Mode* in the desktop's menu, or `kitty-session home`. A restart also
  goes back.
- If Gaming Mode can't start three times in a row, the desktop starts instead. The reason is in
  `~/.local/state/kittylinux/gaming-session.log`.

> **Early version.** Gaming Mode hasn't been tested on a real Steam Deck yet. Installing erases SteamOS.
> Make a [SteamOS recovery stick](https://help.steampowered.com/en/faqs/view/1B71-EDF2-EB6D-2BB3) first, so you
> can go back. You need a USB-C hub and a USB keyboard for the install.

## Cinema

KittyLinux starts in **Kodi**. Leaving Kodi opens the Plasma desktop, and *Return to Gaming or Cinema Mode*
in its menu brings Kodi back. Add your films in Kodi under **Movies → Enter files section**.

## Server

The ISO starts in text mode: type `startinstallbn`. The firewall lets only SSH in. Log in from another
computer with `ssh you@the-server`.

## Someone else can use it

Deck and Cinema log in by themselves, so anyone who picks up the device can use it. To get the login screen
back: `sudo /usr/lib/kittylinux/set-session off`.

## Build one yourself

```
./ci/build-iso.sh deck
```

Each edition is a short file in [`iso/editions/`](../iso/editions/README.md).
