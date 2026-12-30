# Installing apps with kpm

**kpm**, the Kitty Package Manager, finds and installs software from every place KittyLinux can use. It comes with
KittyLinux from b002; on b001, `kitty-update` brings it.

```
kpm search video editor
kpm install kdenlive
```

| Command | What it does |
|---|---|
| `kpm search WORDS` | Searches everywhere |
| `kpm install NAME` | Installs a package |
| `kpm remove NAME` | Removes it, and what only it needed |
| `kpm update` | Updates everything. The same as `kitty-update`, with a snapshot first |
| `kpm info NAME` | Shows where it comes from and what it needs |
| `kpm list` | Shows what kpm built on this computer |
| `kpm dev ...` | [Tools for developers](#publish-your-own-app) |

Run kpm without `sudo`. It asks for your password when it needs it.

## Everyday use

**Find an app.** The words can be in any order. On the left you see where it comes from:

```
kpm search photo editor
kpm search --from flathub spotify
```

**Look at it first:**

```
kpm info kitty-usb
```

**Install it.** Several at once is fine. Small differences in the name are too: `kittyusb` finds `kitty-usb`.

```
kpm install vlc gimp kittyusb
```

pacman asks `Proceed with installation? [Y/n]`: press **Enter**.

**Update:**

```
kpm update
```

On KittyLinux this runs `kitty-update`, with news and a snapshot first. On other Arch distros it updates all packages with
pacman, and then what kpm built. More: [Updating](updating.md).

**Take it off again**, with everything that only it needed:

```
kpm remove vlc
```

## When something goes wrong

| You see | Do this |
|---|---|
| `invalid choice: 'dev'` | Your kpm is older than 0.2.0: `sudo pacman -Syu kpm/kpm` |
| `this is a part of the KittyLinux system` | Packages like `khwd` and `kittylinux-settings` come with KittyLinux. On another distro they would change your system, so they don't install there |
| `target not found: kpm/...` | Turn on the kpm source: `kpm source add` |
| `can't reach the community recipes` | Check the internet, then try again |
| `not found: NAME` | Search for a part of the name: `kpm search NAME` |
| `a recipe is new or changed ... run kpm without --yes` | Run it without `--yes`, and read the recipe |
| `Missing dependencies` or `makepkg` errors | `sudo pacman -S --needed base-devel`, then try again. Still broken? Tell the app's developer |
| `run kpm without sudo` | Leave out `sudo` |
| pacman shows an error about `kpm.db` | `kpm source remove`, then `kpm source add` |

## Get kpm on another Arch distro

It works on Arch Linux, CachyOS, EndeavourOS, Manjaro and other distros with pacman.

### With the script

```
curl -fLO https://kittylinux.github.io/kittylinux/install-kpm.sh
bash install-kpm.sh
```

It builds kpm on your computer, and asks before it adds the kpm source. `kpm update` updates kpm too.

### With pacman

The **kpm source** is a signed repository with kpm and all community apps, ready-built. Add it once. First our key; the
fingerprint must be exactly the one in the third command:

```
curl -fLO https://raw.githubusercontent.com/KittyLinux/kittylinux/main/packages/kittylinux-keyring/kittylinux.asc
sudo pacman-key --add kittylinux.asc
sudo pacman-key --lsign-key 672F51FE57F9F8B97B3B19BA3AEC8F16CA9552C5
```

Then the source, at the **end** of `/etc/pacman.conf`, so your distro's own packages always come first:

```
printf '\n[kpm]\nServer = https://github.com/KittyLinux/kittylinux-repo/releases/download/$repo\n' | sudo tee -a /etc/pacman.conf
sudo pacman -Syu kpm/kpm
```

## Community apps with plain pacman

With the kpm source on, community apps install like any other package, without building:

```
sudo pacman -Syu kpm/kitty-usb
```

`kpm/` in front means "from the kpm source". Normal updates keep them current.

| Command | |
|---|---|
| `kpm source add` | Turns the source on. KittyLinux does this by itself with `kitty-update` |
| `kpm source remove` | Turns it off. It stays off, and what you installed stays |
| `kpm source status` | Shows whether it's on |

GitHub builds each app in a clean container that has no access to our signing key. Packages are checked against their
recipe before they are signed, and they can't replace packages of your system.

## The four sources

kpm takes the first one that has the package. Choose one yourself with `--from`, like
`kpm install --from flathub org.videolan.VLC`.

1. **repo:** the signed KittyLinux and Arch repositories. The best choice when a package is there.
2. **kpm:** [community recipes](https://github.com/KittyLinux/kpm-packages). A person reads each one before it's added. With the
   kpm source on you get them ready-built; otherwise your computer builds them.
3. **aur:** the [Arch User Repository](https://aur.archlinux.org). Anyone can publish there without a check.
4. **flathub:** apps in a sandbox, separate from your system.

## Recipes are programs

A recipe (`PKGBUILD`) from *kpm* or the *AUR* is a script. It runs as you while it builds, and the package can run
commands as the administrator when it's installed. A bad one can harm your computer, so kpm shows you each recipe the
first time, and what changed when it's updated. Look for:

- downloads that don't come from the app's own website or repository
- commands you don't expect, such as `curl ... | sh`, or anything that touches your home folder
- in the AUR: few votes, or a maintainer who changed recently

Not sure? Take the package from *repo* or *flathub*, or [ask us](https://github.com/KittyLinux/kittylinux/discussions).

With `--yes`, kpm asks nothing for *repo*, *kpm* and *flathub*. A new or changed AUR recipe always needs your eyes.

## Publish your own app

```
kpm dev setup      # once: installs the tools
kpm dev login      # links your GitHub account, in your browser
kpm dev make       # asks about your app, writes the recipe, tests it and sends it
```

| Command | What it does |
|---|---|
| `kpm dev make` | Asks questions and writes a finished recipe. Then it builds your app here, so you can try it, and sends it when you agree to the rules |
| `kpm dev update` | Asks which app and which version, gets the new checksum, tests it and sends it |
| `kpm dev status` | Your apps, their downloads, and how your requests are doing |
| `kpm dev new NAME` | An empty recipe, to write yourself |
| `kpm dev test FOLDER` | Builds a recipe and installs it here |
| `kpm dev publish FOLDER` | Checks a recipe and sends it to the store |

**Your account** is your GitHub account. kpm and the store never see your password. Each recipe names its owner in a line at
the top (`# GitHub: name`), and only that account can change the app later. Your email address isn't published.

**Which account am I?** `kpm dev status` shows it. Change it with `gh auth logout`, then `kpm dev login`.

**The store page** comes from the lines at the top of the recipe: `# App:` (title), `# Category:`, `# Icon:` and up to five
`# Screenshot:` links. Everything that `kpm dev publish` sends is public.

You can also use the [form on the website](https://kittylinux.github.io/kittylinux/publish.html). The rules are in
[kpm-packages](https://github.com/KittyLinux/kpm-packages#rules).
