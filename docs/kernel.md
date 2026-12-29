# The KittyLinux kernel (linux-kitty)

`linux-kitty` is KittyLinux's own kernel. `uname -r` shows it like `7.3.11-1-kitty`.

## What's in it

| Part | From |
|---|---|
| Linux itself | [kernel.org](https://www.kernel.org), checked against the signature of the stable maintainers |
| BORE scheduler | [bore-scheduler](https://github.com/firelzrd/bore-scheduler) by Masahito S, unchanged |
| sched-ext | part of Linux: run the schedulers from `scx-scheds` (for example `scx_lavd`) without rebooting |
| Configuration | Arch Linux's kernel configuration for the same version, plus a few KittyLinux changes |

The changes to Arch's configuration are in the `prepare()` step of
[packages/linux-kitty/PKGBUILD](../packages/linux-kitty/PKGBUILD):

- BORE on (`CONFIG_SCHED_BORE`)
- the default hostname is `kittylinux`
- the crash screen's QR code holds the error itself instead of a link to Arch's crash report site

Arch's configuration already has what a gaming kernel needs: 1000 Hz timer, full preemption,
`ntsync` for Wine and Proton, and BTF type information for sched-ext.

**BORE** (Burst-Oriented Response Enhancer) gives tasks that run in short bursts, like your game,
desktop and music player, a little priority over tasks that run for a long time without a break, like a
compile in the background. You can turn it off while the system runs, to compare:

```
sudo sysctl kernel.sched_bore=0    # off
sudo sysctl kernel.sched_bore=1    # on (default)
```

## Install it

New installs from an ISO that has it get it by default. On an existing install:

```
sudo pacman -S linux-kitty linux-kitty-headers
```

Then add it to your bootloader:

- **Limine, installed from 2026.12.17 or later:** nothing to do. `limine-mkinitcpio-hook` adds every
  installed kernel to the KittyLinux folder of the boot menu by itself. Pick it there when you start
  the computer.
- **Limine, older installs:** open `/boot/limine.conf` (`sudo nano /boot/limine.conf`), copy the whole `/KittyLinux`
  entry, and in the copy change the name and the two file names:

  ```
  /KittyLinux (linux-kitty)
      protocol: linux
      path: boot():/vmlinuz-linux-kitty
      cmdline: (the same as in your first entry)
      module_path: boot():/initramfs-linux-kitty.img
  ```

  Put it first to make it the default.
- **GRUB:** `sudo grub-mkconfig -o /boot/grub/grub.cfg`
- **systemd-boot:** copy your entry in `/boot/loader/entries/` and replace the kernel name in
  the `linux` and `initrd` lines with `linux-kitty`.

Keep your old kernel installed until `linux-kitty` has booted well a few times.

## How it's built

The kernel takes 1 to 2 hours to build, too long for a normal package build:

- `ci/build-packages.sh` skips it (its PKGBUILD has the line `# kittylinux-ci: build-separately`).
- The publish workflow in [kittylinux-repo](https://github.com/KittyLinux/kittylinux-repo) builds it
  with `ci/build-separate.sh` in a fresh Arch Linux container when its version isn't published yet,
  then signs it with the other packages.
- `ci/build-iso.sh` downloads the published kernel with `ci/fetch-published.sh` and checks its signature,
  so you don't have to build it on your computer.

To build it yourself anyway (it needs about 30 GB of disk and a long time):

```
cd packages/linux-kitty
makepkg -s
```

## Update to a new Linux version

The **Kernel check** workflow looks at kernel.org every Wednesday and opens an issue when there's
something to do: a newer release in linux-kitty's series (bug and security fixes: update soon), a new
stable series, or linux-kitty's series reaching its end of life. The issue says whether Arch's
configuration and the BORE patch for that version are out yet. To check right away: **Actions** →
**Kernel check** → **Run workflow**, or `ci/check-kernel.sh` on your computer.

1. Pick the version from [kernel.org](https://www.kernel.org) (the "stable" line).
2. Get Arch's configuration for that version: `config.x86_64` from
   [Arch's linux package](https://gitlab.archlinux.org/archlinux/packaging/packages/linux). Save it as
   `packages/linux-kitty/config`.
3. Check that [bore-scheduler](https://github.com/firelzrd/bore-scheduler/tree/main/patches/stable) has a
   patch for that Linux version. Set `_bore` to its file name and `_bore_commit` to the commit.
4. In the PKGBUILD, set `pkgver` and `pkgrel=1`.
5. Update the checksums: `cd packages/linux-kitty && updpkgsums`. Compare the kernel's checksum with
   `sha256sums.asc` on kernel.org.
6. Commit and push. The publish workflow then builds, signs and publishes it (about 2 hours).

Only change `pkgrel` (not `pkgver`) to rebuild the same Linux version with other settings.
