# 6. Configuring the system

## The new system's pacman.conf

Do this one from the live system, before you go into the new one: the KittyLinux settings file only
exists on the ISO.

```
cp /usr/share/kittylinux/installer/pacman.conf /mnt/etc/pacman.conf
```

Don't copy the live system's `/etc/pacman.conf` instead: its `[kittylinux]` section points at
`/opt/kittylinux/repo`, a folder on the USB stick. The new system would fail every update looking for
it.

The installed system gets KittyLinux's packages from the online repository instead. Open
`/mnt/etc/pacman.conf` and add a `[kittylinux]` section above `[core]` again, but this time with one
line in it: an `Include` of the file `/etc/pacman.d/kittylinux-mirrorlist`, which the
`kittylinux-mirrorlist` package installed. Look at that file to see what it holds. No `SigLevel`
line this time: the online packages are signed, and the default is to check signatures.

## Into the new system

`arch-chroot` makes a folder the root of a shell: inside it, `/` is the new system, and commands run
from the new system's own programs.

```
arch-chroot /mnt
```

Your prompt changes. Your variables (`$DISK`, `$DEV`...) stay behind in the live shell; set again any
you need. `exit` takes you back out. `kitty-check` stays on console 2, on the live system.

First, let the new system trust the KittyLinux signing key (skip this if you left out
`kittylinux-keyring` in chapter 4):

```
pacman-key --populate kittylinux
```

## Time zone

`/etc/localtime` says which time zone the system is in. It's a symbolic link to a file under
`/usr/share/zoneinfo/`, for example `/usr/share/zoneinfo/Europe/Berlin`. Find yours and make the link
with `ln -s` (`-f` replaces an existing one).

Then `hwclock --systohc` writes the current time to the computer's hardware clock, and creates
`/etc/adjtime`.

## Language (locale)

A **locale** sets the language of messages, and how dates, numbers and money look. Locales must be
**generated** before they can be used:

1. Open `/etc/locale.gen`. Every locale is listed, commented out with `#`. Remove the `#` from
   `en_US.UTF-8 UTF-8` (some programs expect it to exist) and from your own, if it's different.
2. Run `locale-gen`. It lists the locales it generated.
3. Write `/etc/locale.conf` with one line, `LANG=` followed by your locale's name (the first word of
   the line you uncommented, like `de_DE.UTF-8`).

## Keyboard

Write `/etc/vconsole.conf` with one line: `KEYMAP=` followed by the layout name you found in chapter
1 (`us` if you didn't change it). The text consoles, and the passphrase prompt at start-up, use it.

## Names

- `/etc/hostname` holds one word: the computer's name on the network. Lowercase letters, digits and
  `-`, for example `kittypc`.
- `/etc/hosts` maps names to addresses before any DNS server is asked. Write three lines: `127.0.0.1`
  and `::1` (IPv4 and IPv6 "this computer") both for `localhost`, and `127.0.1.1` for
  `<hostname>.localdomain` and `<hostname>`. See `man hosts` for the format.

## Check

On console 2:

```
kitty-check system
```
