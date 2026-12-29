# Using the KittyLinux repository

KittyLinux has its own package repository, `[kittylinux]`, next to Arch's `[core]`, `[extra]` and
`[multilib]`. It holds KittyLinux's own packages: branding, settings, tools, `khwd`, the keyring and
the gaming bundles. With it, `kitty-update` (or `sudo pacman -Syu`) keeps them up to date, like every
other package.

## Is it set up on my system?

```
grep -A1 '^\[kittylinux\]' /etc/pacman.conf
```

If this prints `Include = /etc/pacman.d/kittylinux-mirrorlist`, you're set: nothing to do.
New installs from an ISO with the KittyLinux signing key set it up for you.

If it prints nothing, your system was installed from an earlier ISO. Add the repository with the steps
below.

## Add it to an older install

The easy way is [`kitty-repair`](tools.md#kitty-repair), which does all of this for you:

```
curl -fLO https://kittylinux.github.io/kittylinux/kitty-repair.sh
sudo bash kitty-repair.sh
```

Or by hand:

**1. Get the KittyLinux public key and check it.**

```
curl -LO https://raw.githubusercontent.com/KittyLinux/kittylinux/main/packages/kittylinux-keyring/kittylinux.asc
gpg --show-keys kittylinux.asc
```

The long number (the fingerprint) must be exactly the one in
[The signing key](#the-signing-key) below. If it isn't, stop and
[report it](https://github.com/KittyLinux/kittylinux/security/advisories/new).

**2. Trust the key in pacman:**

```
sudo pacman-key --add kittylinux.asc
sudo pacman-key --lsign-key 672F51FE57F9F8B97B3B19BA3AEC8F16CA9552C5
```

**3. Add the repository.** This puts it above `[core]` in `/etc/pacman.conf`:

```
sudo sed -i '0,/^\[core\]/s##[kittylinux]\nServer = https://github.com/KittyLinux/kittylinux-repo/releases/download/$repo\n\n[core]#' /etc/pacman.conf
```

**4. Install the keyring and mirror list, then update.**

```
sudo pacman -Sy kittylinux-keyring kittylinux-mirrorlist
sudo sed -i 's#^Server = https://github.com/KittyLinux/kittylinux-repo/releases/download/\$repo$#Include = /etc/pacman.d/kittylinux-mirrorlist#' /etc/pacman.conf
kitty-update
```

The second line switches `pacman.conf` to the mirror list, so future mirrors are picked up
automatically. Check the result with `grep -A1 '^\[kittylinux\]' /etc/pacman.conf`.

## The signing key

Every KittyLinux package and the repository's database are signed. pacman checks every signature
against the KittyLinux key and refuses anything that doesn't match, so nobody can slip a changed
package to you, even if they got access to the download server.

| | |
|---|---|
| Name | KittyLinux Release Key |
| Fingerprint | `672F 51FE 57F9 F8B9 7B3B  19BA 3AEC 8F16 CA95 52C5` |
| Type | ed25519, valid until 2028-12-15 (extended before then) |
| Comes with | the `kittylinux-keyring` package |

The same key signs the ISO images (the `.sig` file next to each ISO).

## Check an ISO's signature

Download the ISO and its `.sig` file, then:

```
gpg --import kittylinux.asc
gpg --verify kittylinux-2026.12.20-x86_64.iso.sig kittylinux-2026.12.20-x86_64.iso
```

It must say `Good signature from "KittyLinux Release Key"` with the fingerprint above. A warning that the
key "is not certified with a trusted signature" is normal: it means you haven't signed the key yourself.

## Questions

**Where are the packages stored?** In the `kittylinux` release of
[KittyLinux/kittylinux-repo](https://github.com/KittyLinux/kittylinux-repo) on GitHub. You never need to
download them by hand.

**Can I see how they're built?** Yes. They're built from
[`packages/`](https://github.com/KittyLinux/kittylinux/tree/main/packages) in a fresh Arch Linux container
on GitHub, by the workflow in `kittylinux-repo`.

**What if GitHub is down?** Updates of KittyLinux's own packages wait; Arch's packages still update from
Arch's mirrors.
