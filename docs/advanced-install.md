# Advanced install (manual)

This guide installs KittyLinux by hand, one command at a time. You end up with the same system the
installer (`startinstallbn`) makes, because these are the steps it runs. Follow it when you want to
understand every step, change something the installer doesn't offer, or build an unusual setup.

If you just want KittyLinux on your computer, use the normal [installer](install.md) instead. It
checks your answers, and you can't mistype a disk name. Want it harder? The
[KittyLinux Handbook](handbook/README.md) (the installer's **Advanced** choice) explains each step
but leaves the commands and config files to you, and the [extreme install](handbook/extreme.md)
gives you only the goals.

> **Read every command before you run it.** Some of them erase disks. Back up anything you need first.

## Before you start

You need:

- The **KittyLinux ISO**, started from a USB stick or in a virtual machine. See
  [Installing KittyLinux](install.md), steps 1 to 4. A plain Arch Linux ISO isn't enough: it doesn't
  carry KittyLinux's own packages, and there's no online KittyLinux package repository yet (that comes
  in phase 3).
- An internet connection.
- Some experience with a Linux terminal. If you get stuck, the
  [Arch Linux installation guide](https://wiki.archlinux.org/title/Installation_guide) explains the
  general steps in more depth.

The main path below makes this setup, which is the installer's default:

| Choice | Main path | Other options in this guide |
|---|---|---|
| Firmware | UEFI | BIOS (legacy) |
| Disk | Whole disk erased: 4 GiB EFI partition + the rest for KittyLinux | 1 GiB EFI partition without Limine |
| Encryption | None | LUKS2 |
| File system | Btrfs with subvolumes, zstd compression | |
| Swap | zram | zram + swap file (for hibernation) |
| Kernel | `linux-kitty` | `linux-zen`, `linux`, `linux-lts` |
| Bootloader | Limine | systemd-boot, GRUB |
| Desktop | KDE Plasma | GNOME, Xfce, Hyprland, Sway, i3, SSH server |

Where an option changes a step, the step says so in a box like this:

> **Option:** what to do differently.

## 1. Keyboard, internet and clock

The live system logs you in as `root`. If your keyboard isn't a US layout, load yours first
(`localectl list-keymaps` lists them):

```
loadkeys de
```

Ethernet connects by itself. For Wi-Fi, use `iwctl` (see [Installing KittyLinux](install.md#4-connect-to-the-internet)).
Then check the connection and turn on network time:

```
ping -c 3 archlinux.org
timedatectl set-ntp true
```

Check that the computer started in UEFI mode. This command must list files:

```
ls /sys/firmware/efi/efivars
```

> **Option, BIOS:** if it says "No such file or directory", the computer started in BIOS mode. Either
> restart and pick the UEFI entry of the USB stick, or follow the BIOS boxes below (BIOS can only use
> GRUB).

## 2. Choose the disk

List the disks:

```
lsblk -d -o NAME,SIZE,MODEL,TYPE
```

Find the one for KittyLinux by its size and model. **Don't pick the USB stick you started from.**
Then set some names you'll use in the next steps. For an NVMe drive the partitions are called
`nvme0n1p1`, `nvme0n1p2`; for a SATA drive or a virtual disk they are `sda1`, `sda2` or `vda1`, `vda2`.

```
export DISK=/dev/nvme0n1
export EFI=/dev/nvme0n1p1
export ROOT=/dev/nvme0n1p2
```

`export` keeps these names inside the new system later (step 9), so you don't have to type them again.

## 3. Partition

**This erases the whole disk.**

```
wipefs -af $DISK
sgdisk --zap-all $DISK
sgdisk -n1:0:+4G -t1:ef00 -c1:EFI -n2:0:0 -t2:8300 -c2:KittyLinux $DISK
partprobe $DISK
lsblk $DISK
```

You now have a 4 GiB EFI system partition (the bootloader and kernels go there) and a partition for
KittyLinux that fills the rest. Limine needs the room: its boot menu keeps a copy of the kernel for
each snapshot. With systemd-boot or GRUB, `+1G` is enough.

> **Option, BIOS:** make a 1 MiB "BIOS boot" partition for GRUB, a 1 GiB `/boot` partition and the
> root partition, then use partition 2 as `/boot` and 3 as root:
>
> ```
> sgdisk -n1:0:+1M -t1:ef02 -c1:BIOSBOOT -n2:0:+1G -t2:8300 -c2:BOOT -n3:0:0 -t3:8300 -c3:KittyLinux $DISK
> ```
>
> Then `export EFI=/dev/sda2` (here it's the `/boot` partition) and `export ROOT=/dev/sda3`.

> **Option, keep another system:** don't erase. Make room in the other system first (for Windows: in
> Disk Management), then create one partition in the free space with `cfdisk $DISK`. Reuse the
> existing EFI partition if it's 300 MiB or more, and **don't format it** in step 5.

## 4. Encryption (optional)

Skip this step if you don't want encryption, and use:

```
export DEV=$ROOT
```

> **Option, encryption:** lock the KittyLinux partition with a passphrase. You'll type it at every
> start. **If you forget it, your files are lost for good.**
>
> ```
> cryptsetup luksFormat --type luks2 $ROOT
> cryptsetup open $ROOT cryptroot
> export DEV=/dev/mapper/cryptroot
> export LUKS_UUID=$(blkid -s UUID -o value $ROOT)
> ```
>
> `luksFormat` asks you to type `YES` and the passphrase twice. In BIOS mode, `/boot` stays
> unencrypted on its own partition, which is fine.

## 5. Format

```
mkfs.fat -F32 -n EFI $EFI
mkfs.btrfs -f -L KittyLinux $DEV
```

> **Option, BIOS:** the `/boot` partition is ext4 instead: `mkfs.ext4 -F -L BOOT $EFI`

## 6. Btrfs subvolumes and mounting

KittyLinux keeps different kinds of data in separate Btrfs subvolumes. Then a snapshot of the system
(`@`) doesn't include your home folder, logs or downloaded packages, and rolling back the system
never touches your files.

| Subvolume | Mounted at | Holds |
|---|---|---|
| `@` | `/` | The system |
| `@home` | `/home` | Your files |
| `@snapshots` | `/.snapshots` | Snapper snapshots of `/` |
| `@var_log` | `/var/log` | Logs (kept when you roll back, so you can see what went wrong) |
| `@var_cache_pkg` | `/var/cache/pacman/pkg` | Downloaded packages |

```
mount $DEV /mnt
for sv in @ @home @snapshots @var_log @var_cache_pkg; do btrfs subvolume create /mnt/$sv; done
umount /mnt

export OPTS=compress=zstd:3,noatime,space_cache=v2
mount -o $OPTS,subvol=@ $DEV /mnt
mkdir -p /mnt/{boot,home,.snapshots,var/log,var/cache/pacman/pkg}
mount -o $OPTS,subvol=@home $DEV /mnt/home
mount -o $OPTS,subvol=@snapshots $DEV /mnt/.snapshots
mount -o $OPTS,subvol=@var_log $DEV /mnt/var/log
mount -o $OPTS,subvol=@var_cache_pkg $DEV /mnt/var/cache/pacman/pkg
mount -o umask=0077 $EFI /mnt/boot
```

`compress=zstd:3` compresses files as they're written, which saves space and often makes reading
faster. `noatime` stops Linux from writing to the disk every time a file is merely read.

> **Option, BIOS:** mount `/boot` without the umask: `mount $EFI /mnt/boot`

> **Option, swap file (for hibernation):** make a swap file as big as your RAM, in its own subvolume
> (Btrfs snapshots can't contain swap files). In the first block above, add `@swap` to the list of
> subvolumes (`for sv in @ @home @snapshots @var_log @var_cache_pkg @swap`). Then:
>
> ```
> mkdir -p /mnt/swap
> mount -o subvol=@swap,noatime $DEV /mnt/swap
> btrfs filesystem mkswapfile --size $(free -m | awk '/^Mem:/ {print $2}')m --uuid clear /mnt/swap/swapfile
> export RESUME_OFFSET=$(btrfs inspect-internal map-swapfile -r /mnt/swap/swapfile)
> ```

## 7. Package sources

Rank the fastest Arch mirrors near you, then use KittyLinux's pacman settings and add the KittyLinux
packages that the ISO carries in `/opt/kittylinux/repo`:

```
reflector --latest 20 --protocol https --sort rate --save /etc/pacman.d/mirrorlist
cp /usr/share/kittylinux/installer/pacman.conf /etc/pacman.conf
sed -i '/^\[core\]/i [kittylinux]\nSigLevel = Optional TrustAll\nServer = file:///opt/kittylinux/repo\n' /etc/pacman.conf
pacman -Sy archlinux-keyring
pacman -S kittylinux-keyring
pacman-key --populate kittylinux
```

The last two lines add the KittyLinux signing key to the live system: the kernel and the Limine tools
on the ISO are signed with it, and pacman refuses them without it.

The `sed` line adds this section above `[core]`:

```
[kittylinux]
SigLevel = Optional TrustAll
Server = file:///opt/kittylinux/repo
```

Check that the KittyLinux packages are found:

```
pacman -Sl kittylinux
```

KittyLinux's settings in `pacman.conf`: 10 downloads at once, colours, the Pac-Man progress bar, the
`multilib` repository (32-bit libraries that Steam and Wine need), and `NoExtract` lines so Arch's
`os-release` never replaces KittyLinux's.

The `[kittylinux]` section above is only for installing from the ISO, because the ISO's folder doesn't
exist in the new system. In step 8, the new system gets the online KittyLinux repository instead.

### Boot settings

Work out the kernel command line now, which tells the kernel where KittyLinux is. The bootloader
needs it in step 16, and Limine already in step 8:

```
export CMDLINE="root=UUID=$(blkid -s UUID -o value $DEV) rootflags=subvol=@ rw quiet splash"
echo $CMDLINE
```

> **Option, encryption:** use this instead:
>
> ```
> export CMDLINE="rd.luks.name=$LUKS_UUID=cryptroot root=/dev/mapper/cryptroot rootflags=subvol=@ rw quiet splash"
> ```

> **Option, swap file:** add where the swap file is, for hibernation:
>
> ```
> export CMDLINE="$CMDLINE resume=UUID=$(blkid -s UUID -o value $DEV) resume_offset=$RESUME_OFFSET"
> ```
>
> With encryption, use `resume=/dev/mapper/cryptroot` instead of `resume=UUID=...`.

**Limine (main path):** `limine-mkinitcpio-hook` writes the boot menu entries as soon as pacstrap
installs the kernel, so give it its settings first:

```
mkdir -p /mnt/etc/default
systemd-machine-id-setup --root=/mnt
cat > /mnt/etc/default/limine <<EOF
TARGET_OS_NAME="KittyLinux"
ESP_PATH="/boot"
KERNEL_CMDLINE[default]=$CMDLINE
EOF
cp /usr/share/kittylinux/boot-wallpaper.png /mnt/boot/wallpaper.png
cat > /mnt/boot/limine.conf <<'EOF'
timeout: 3
default_entry: 2
wallpaper: boot():/wallpaper.png
wallpaper_style: centered
backdrop: 1A1A1A
interface_branding: KittyLinux
EOF
```

The tool keeps this header and adds its entries below it, inside a `/KittyLinux` folder. The folder
is entry 1 and can't be started, so `default_entry: 2` (the kernel) is needed, or Limine waits at the
menu on every start.

## 8. Install the packages

This is the installer's package list for the main path. It downloads about 2 to 3 GB.

```
pacstrap -K /mnt \
  base linux-firmware linux-firmware-marvell wireless-regdb linux-kitty linux-kitty-headers amd-ucode \
  btrfs-progs dosfstools ntfs-3g networkmanager sudo nano neovim man-db \
  pacman-contrib reflector ufw fwupd sbctl flatpak zram-generator plymouth \
  fastfetch bat git base-devel ccache ananicy-cpp scx-scheds scx-tools pciutils \
  dialog curl snapper lsb-release fish \
  kittylinux-branding kittylinux-settings kittylinux-ananicy-rules khwd kittylinux-tools \
  kittylinux-mirrorlist kittylinux-keyring \
  limine efibootmgr btrfs-assistant limine-mkinitcpio-hook limine-snapper-sync \
  plasma-desktop plasma-nm kwallet-pam kitty dolphin sddm zenity xdg-desktop-portal-kde discover flatpak-kcm \
  pipewire pipewire-pulse pipewire-alsa pipewire-jack wireplumber sof-firmware \
  firefox kittylinux-firefox-defaults libreoffice-fresh hunspell-en_us \
  python-gobject gtk4 libadwaita
```

Change it to fit your computer:

- **CPU microcode:** `amd-ucode` for AMD, `intel-ucode` for Intel.
- **Kernel:** replace both `linux-kitty` and `linux-kitty-headers`, for example with `linux-zen` and
  `linux-zen-headers`. You can install more than one kernel.
- **Encryption:** add `cryptsetup`.
- **Bootloader:** for systemd-boot, replace the `limine ... limine-snapper-sync` line with `efibootmgr`. For
  GRUB, use `grub os-prober grub-btrfs inotify-tools efibootmgr` (leave out `efibootmgr` in BIOS mode).
- **Desktop:** replace the `plasma-desktop ... flatpak-kcm` line:

| Desktop | Packages |
|---|---|
| GNOME | `gnome-shell gnome-control-center nautilus kitty gdm zenity xdg-desktop-portal-gnome gnome-software` |
| Xfce | `xfce4 xfce4-goodies pavucontrol network-manager-applet kitty lightdm lightdm-gtk-greeter zenity xdg-desktop-portal-gtk` |
| Hyprland | `hyprland kitty waybar wofi dunst dolphin xdg-desktop-portal-hyprland polkit-kde-agent zenity noto-fonts otf-font-awesome libpulse pavucontrol brightnessctl playerctl network-manager-applet` |
| Sway | `sway swaybg kitty waybar wofi dunst grim xdg-desktop-portal-wlr polkit-kde-agent zenity noto-fonts otf-font-awesome libpulse pavucontrol brightnessctl playerctl network-manager-applet` |
| i3 | `xorg-server xorg-xinit i3-wm i3status i3lock xss-lock dex kitty dmenu dunst zenity noto-fonts libpulse pavucontrol brightnessctl playerctl network-manager-applet` |
| SSH server | `openssh`, and leave out the PipeWire, Firefox, LibreOffice and `python-gobject gtk4 libadwaita` lines |

- **Sound:** keep the `pipewire ...` line with every desktop. Listing `pipewire-jack` and
  `pipewire-pulse` makes pacman use PipeWire when a package needs "a JACK or PulseAudio library";
  otherwise it picks `jack2`, which later conflicts with PipeWire.
- **Virtual machine:** add `virtualbox-guest-utils` (VirtualBox), `qemu-guest-agent spice-vdagent`
  (QEMU, GNOME Boxes, virt-manager) or `open-vm-tools` (VMware).

If pacstrap stops with `target not found`, that package isn't in the repositories right now. Remove it
from the list and run the command again. The installer does the same thing automatically.

Then write the list of file systems to mount at start-up, and give the new system the pacman settings
with the online KittyLinux repository, so `kitty-update` keeps KittyLinux's own packages up to date:

```
genfstab -U /mnt >> /mnt/etc/fstab
sed -i 's/subvolid=[0-9]*,//; s/,subvolid=[0-9]*//' /mnt/etc/fstab
cp /usr/share/kittylinux/installer/pacman.conf /mnt/etc/pacman.conf
sed -i '0,/^\[core\]/s##[kittylinux]\nInclude = /etc/pacman.d/kittylinux-mirrorlist\n\n[core]#' /mnt/etc/pacman.conf
arch-chroot /mnt pacman-key --populate kittylinux
```

The first `sed` line removes the subvolume ID numbers that `genfstab` writes, so subvolumes are mounted by
name only. Otherwise, after rolling back to a snapshot (which gets a new ID), the system wouldn't start.

> **Option, swap file:** `echo "/swap/swapfile none swap defaults 0 0" >> /mnt/etc/fstab`

## 9. Enter the new system

```
arch-chroot /mnt
```

From now on, commands run inside the new system. Check that your names came along:
`echo $DISK $EFI $ROOT $DEV` must print them. If it doesn't, set them again with `export` as in
step 2.

## 10. Time, language and names

Replace `Europe/Berlin`, `de_DE.UTF-8`, `de` and `kittypc` with your own. `ls /usr/share/zoneinfo`
lists the time zones and `/usr/share/i18n/SUPPORTED` the languages.

```
ln -sf /usr/share/zoneinfo/Europe/Berlin /etc/localtime
hwclock --systohc

sed -i 's/^#\(en_US.UTF-8 UTF-8\)/\1/' /etc/locale.gen
sed -i 's/^#\(de_DE.UTF-8 UTF-8\)/\1/' /etc/locale.gen
locale-gen
echo "LANG=de_DE.UTF-8" > /etc/locale.conf
echo "KEYMAP=de" > /etc/vconsole.conf

echo kittypc > /etc/hostname
cat > /etc/hosts <<'EOF'
127.0.0.1   localhost
::1         localhost
127.0.1.1   kittypc.localdomain kittypc
EOF
```

English (`en_US.UTF-8`) is always generated as well, because some programs expect it.

## 11. Users

Make your account (replace `alex`), with fish as its shell, and allow the `wheel` group to use `sudo`:

```
useradd -m -G wheel -s /usr/bin/fish alex
passwd alex
passwd
echo '%wheel ALL=(ALL:ALL) ALL' > /etc/sudoers.d/10-kittylinux-wheel
chmod 440 /etc/sudoers.d/10-kittylinux-wheel
visudo -cf /etc/sudoers.d/10-kittylinux-wheel
```

The second `passwd` sets the root password. `visudo -c` must say `parsed OK`: a broken sudoers
file can lock you out of `sudo`.

## 12. Snapshots

Snapper takes snapshots of `/` before updates, so you can go back if an update breaks something.
`snapper create-config` wants to make its own `.snapshots` subvolume, but KittyLinux uses `@snapshots`
(outside `@`, so old snapshots survive a rollback). So let it make its own, then swap ours back in:

```
umount /.snapshots
rmdir /.snapshots
snapper --no-dbus -c root create-config /
btrfs subvolume delete /.snapshots
mkdir /.snapshots
mount /.snapshots
chmod 750 /.snapshots
sed -i 's/^TIMELINE_CREATE=.*/TIMELINE_CREATE="no"/; s/^NUMBER_LIMIT=.*/NUMBER_LIMIT="10"/' /etc/snapper/configs/root
```

This keeps the newest 10 snapshots and doesn't take hourly ones. `kitty-update` takes one before
each update.

## 13. Start-up (initramfs) and boot splash

The initramfs is the small system that starts first and finds your disk. KittyLinux uses the
systemd-based one, with the Plymouth boot splash:

```
cat > /etc/mkinitcpio.conf.d/kittylinux.conf <<'EOF'
HOOKS=(base systemd plymouth autodetect microcode modconf kms keyboard sd-vconsole block filesystems sd-btrfs-overlayfs fsck)
EOF
plymouth-set-default-theme kittylinux
/usr/bin/mkinitcpio -P
```

`sd-btrfs-overlayfs` lets you start a snapshot from the Limine menu (it keeps changes in memory). Leave
it out with systemd-boot or GRUB. `/usr/bin/` runs mkinitcpio itself: Limine's tools put a
`mkinitcpio` in front of it that also asks to update the boot menu, which step 16 does.

> **Option, encryption:** add `sd-encrypt` between `block` and `filesystems`, so the start-up asks for
> your passphrase.

## 14. Graphics drivers

`khwd` finds your graphics cards and installs the right drivers: Mesa and Vulkan for AMD and Intel,
the NVIDIA driver for GeForce GTX 16xx / RTX 20xx and newer, and the open nouveau driver for older
NVIDIA cards.

```
khwd --list
khwd -a --noconfirm
```

For NVIDIA it also sets up early loading and rebuilds the initramfs itself.

## 15. Services and firewall

```
flatpak remote-add --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo

systemctl enable NetworkManager fstrim.timer paccache.timer ufw systemd-timesyncd ananicy-cpp
sed -i 's/^ENABLED=.*/ENABLED=yes/' /etc/ufw/ufw.conf

systemctl enable sddm
systemctl set-default graphical.target
```

What these do:

- **NetworkManager:** internet, Wi-Fi and VPNs.
- **fstrim.timer:** tells SSDs weekly which space is free, which keeps them fast.
- **paccache.timer:** deletes old downloaded packages, keeping the newest 3 of each.
- **ufw:** the firewall. It blocks connections from outside and allows everything going out.
- **systemd-timesyncd:** keeps the clock right.
- **ananicy-cpp:** gives games and the desktop CPU time first, using `kittylinux-ananicy-rules`.

Use your desktop's login screen:

| Desktop | Login service | Default target |
|---|---|---|
| Plasma | `sddm` | `graphical.target` |
| GNOME | `gdm` | `graphical.target` |
| Xfce | `lightdm` | `graphical.target` |
| Hyprland, Sway, i3 | none (log in on the text screen, then start it) | `multi-user.target` |
| SSH server | `sshd`, and run `ufw allow ssh` | `multi-user.target` |

> **Option, Xfce:** also install the KittyLinux login screen settings. Run this outside the chroot (or
> before step 9), because the file is on the live USB:
>
> ```
> install -Dm644 /usr/share/kittylinux/installer/lightdm-gtk-greeter.conf /mnt/etc/lightdm/lightdm-gtk-greeter.conf
> ```

> **Option, virtual machine:** enable the guest tools (`vboxservice`, `qemu-guest-agent` or
> `vmtoolsd`) and turn off sleep, which often leaves virtual machines with a dead keyboard:
>
> ```
> systemctl enable vboxservice
> mkdir -p /etc/systemd/sleep.conf.d
> printf '[Sleep]\nAllowSuspend=no\nAllowHibernation=no\nAllowSuspendThenHibernate=no\nAllowHybridSleep=no\n' > /etc/systemd/sleep.conf.d/kittylinux-vm.conf
> ```

## 16. Bootloader

Check that the kernel command line from step 7 is still set (`echo $CMDLINE`). Then set up **one**
bootloader. Replace `linux-kitty` in the file names if you chose another kernel.

### Limine (main path)

```
mkdir -p /boot/EFI/limine /boot/EFI/BOOT
cp /usr/share/limine/BOOTX64.EFI /boot/EFI/limine/
cp /usr/share/limine/BOOTX64.EFI /boot/EFI/BOOT/
efibootmgr --create --disk $DISK --part 1 --label KittyLinux --loader '\EFI\limine\BOOTX64.EFI' --unicode
sed -i 's|^#\?ROOT_SNAPSHOTS_PATH=.*|ROOT_SNAPSHOTS_PATH="/@snapshots"|' /etc/limine-snapper-sync.conf
limine-update
systemctl enable limine-snapper-sync.service
```

`limine-update` writes the boot entries into `/boot/limine.conf`, below the header from step 7, using
the settings in `/etc/default/limine`. It does that again on every kernel update. The `sed` line tells
`limine-snapper-sync` where KittyLinux keeps its snapshots (`@snapshots`); the service then adds a
**Snapshots** submenu and keeps it current. After changing `/etc/default/limine`, run
`sudo limine-update`.

The copy in `EFI/BOOT` is a fallback for computers that forget their boot entries. Leave it out
when you share the EFI partition with Windows. `--part 1` is the number of the EFI partition.

Windows on the same EFI partition? Add it to the menu:

```
cat >> /boot/limine.conf <<'EOF'

/Windows
    protocol: efi
    path: boot():/EFI/Microsoft/Boot/bootmgfw.efi
EOF
```

Limine doesn't update its own EFI file. This pacman hook copies it whenever the `limine` package
updates (leave out the second `cp` if you left out the fallback copy):

```
mkdir -p /etc/pacman.d/hooks
cat > /etc/pacman.d/hooks/99-kittylinux-limine.hook <<'EOF'
[Trigger]
Operation = Install
Operation = Upgrade
Type = Package
Target = limine

[Action]
Description = Deploying Limine after upgrade...
When = PostTransaction
Exec = /bin/sh -c 'cp /usr/share/limine/BOOTX64.EFI /boot/EFI/limine/BOOTX64.EFI && cp /usr/share/limine/BOOTX64.EFI /boot/EFI/BOOT/BOOTX64.EFI'
EOF
```

### systemd-boot

```
bootctl install
systemctl enable systemd-boot-update.service

cat > /boot/loader/loader.conf <<'EOF'
default kittylinux.conf
timeout 3
console-mode max
editor no
EOF

cat > /boot/loader/entries/kittylinux.conf <<EOF
title   KittyLinux
linux   /vmlinuz-linux-kitty
initrd  /initramfs-linux-kitty.img
options $CMDLINE
EOF
```

The CPU microcode is loaded by the initramfs (the `microcode` hook in step 13), so no extra
`initrd` line is needed.

### GRUB (UEFI or BIOS)

GRUB adds `root=` itself, so it only gets the rest of the command line:

```
sed -i \
  -e 's|^GRUB_DISTRIBUTOR=.*|GRUB_DISTRIBUTOR="KittyLinux"|' \
  -e 's|^GRUB_CMDLINE_LINUX_DEFAULT=.*|GRUB_CMDLINE_LINUX_DEFAULT="quiet splash"|' \
  -e 's|^#\?GRUB_DISABLE_OS_PROBER=.*|GRUB_DISABLE_OS_PROBER=false|' \
  /etc/default/grub
```

With encryption, also set `GRUB_CMDLINE_LINUX="rd.luks.name=<LUKS_UUID>=cryptroot"` (with the value of
`echo $LUKS_UUID`). With a swap file, add the `resume=` and `resume_offset=` parts to
`GRUB_CMDLINE_LINUX_DEFAULT`.

Then, in **UEFI** mode:

```
grub-install --target=x86_64-efi --efi-directory=/boot --bootloader-id=KittyLinux
```

or in **BIOS** mode (the whole disk, not a partition):

```
grub-install --target=i386-pc $DISK
```

and finally:

```
grub-mkconfig -o /boot/grub/grub.cfg
systemctl enable grub-btrfsd.service
```

`grub-btrfsd` adds your snapshots to the GRUB menu, so you can start an older one if an update
breaks the system.

## 17. Finish

Leave the new system, unmount everything and restart:

```
exit
umount -R /mnt
reboot
```

With encryption, also run `cryptsetup close cryptroot` before `reboot`. Remove the USB stick when the
screen goes dark.

## 18. Check that it worked

After you log in, open a terminal. It should greet you with a KittyLinux hint. Then check:

```
cat /etc/os-release
pacman -Q | grep -E '^(kittylinux|khwd)'
swapon --show
snapper list
sudo ufw status
```

You should see `NAME="KittyLinux"`, five KittyLinux packages (six with `kittylinux-firefox-defaults`), a `zram0`
swap device, one or more snapshots (only after the first `kitty-update`) and `Status: active`.

Continue with [After installing](after-install.md).

## What's different from the installer

Nothing, if you followed the main path: the installer runs these same steps. It also:

- checks every name and size you type, and refuses to shrink BitLocker-encrypted or hibernated
  Windows partitions,
- writes the CPU's feature level (for example `x86-64-v3`) to `/etc/kittylinux/cpu-level`. Nothing
  uses it yet; it's for faster, CPU-specific packages later,
- deletes leftover `*-bugreport.sh` and `paste-*` helper scripts that some packages ship,
- copies its log to `/var/log/startinstallbn.log`.

You can read the installer itself: it's one file,
[startinstallbn](../iso/airootfs/usr/local/bin/startinstallbn).
