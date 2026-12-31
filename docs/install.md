# Installing KittyLinux

This guide takes you from download to your first login. It takes about 20 to 40 minutes, most of it
waiting for downloads.

> **KittyLinux is new.** It is tested in virtual machines, but not yet on much real hardware. Try it in
> a virtual machine first, and back up your files before you install it on a real computer.

Prefer to type every command yourself? See the [advanced (manual) install](advanced-install.md).

## What you need

- A 64-bit PC (x86-64). UEFI is best; older BIOS PCs work too, with the GRUB bootloader.
- 4 GB of RAM or more (8 GB or more for gaming).
- 40 GB of free disk space or more. The installer refuses less than 20 GB.
- An internet connection for the whole install. Cable (Ethernet) is easiest; Wi-Fi works too.
- A USB stick of 4 GB or more. **Everything on it will be erased.**

## 1. Download

Get the newest ISO and its `.sha256` file from the
[download page](https://kittylinux.github.io/kittylinux/download.html). The files are on the Internet Archive, with a
torrent for each. Don't download KittyLinux from other websites. The copies on GitHub are a backup, and big ones are
in parts there.

Check that the download isn't damaged. Put both files in the same folder and run:

```
sha256sum -c kittylinux-b002-plasma-x86_64.iso.sha256
```

(Use the name of the ISO you downloaded.) It must print `OK`. If it doesn't, download the ISO again.

On Windows, in PowerShell, run `Get-FileHash kittylinux-b002-plasma-x86_64.iso` and compare the result
with the text in the `.sha256` file.

## 2. Make a USB stick

Pick one:

- **KittyUSB** (Linux): KittyLinux's own USB maker. It downloads and checks the ISO for you, and
  hides your computer's own disks so you can't erase the wrong one. See
  [KittyUSB](https://kittylinux.github.io/kittylinux/kittyusb.html).
- **Ventoy** (Windows and Linux): install Ventoy on the stick once, then copy the ISO file onto it.
- **balenaEtcher** (Windows, macOS, Linux): choose the ISO, choose the stick, flash.
- **dd** (Linux terminal): find the stick with `lsblk`, then run the command below. Replace `sdX` with
  your stick, and be completely sure: `dd` erases whatever disk you name, without asking.

```
sudo dd if=kittylinux-b002-plasma-x86_64.iso of=/dev/sdX bs=4M status=progress oflag=sync
```

## Or: try it in a virtual machine

In VirtualBox:

1. Create a new machine: type **Linux**, version **Arch Linux (64-bit)**, 4 GB of RAM or more,
   2 CPUs or more, and a 40 GB disk.
2. In **Settings → System**, turn on **Enable EFI**.
3. In **Settings → Display**, give it 128 MB of video memory.
4. In **Settings → Storage**, put the KittyLinux ISO in the optical drive, then start the machine.

The installer notices the virtual machine. It adds the guest tools (screen resizing, shared clipboard)
and turns off sleep, because sleeping virtual machines often wake up with a dead keyboard and mouse.

In GNOME Boxes, virt-manager or QEMU, use UEFI firmware and a VirtIO disk (it shows up as `/dev/vda`).

## 3. Start the computer from the USB stick

1. Plug in the stick and turn the computer on.
2. Open the boot menu. The key depends on the maker: often **F12**, **F11**, **F8** or **Esc**.
   On many laptops it's **F12**. Or pick the stick in the UEFI settings (often **F2** or **Del**).
3. Pick the **UEFI** entry for the stick if there are two.
4. In the KittyLinux menu, choose a desktop to try: **Xfce** for older computers, **KDE Plasma** with 4 GB of
   memory or more. Nothing on your computer changes yet. **Text mode** has the text installer.

If the computer refuses to start the stick, turn off **Secure Boot** in the UEFI settings for now.

Blind or low vision? Choose **KittyLinux (with screen reader)**. The live system then reads the screen
aloud, and the installer uses plain lines that screen readers handle well.

## 4. Connect to the internet

Ethernet connects by itself.

**On the live desktop,** a Wi-Fi window opens before the installer when there's no internet. Click your
network, type the password and click **Connect**. You can open it again with **Connect to Wi-Fi** on the
desktop. The installed system remembers the network.

**In text mode,** the installer asks when it can't reach the internet: choose **wifi** and pick your network
from the list.

No Wi-Fi card found? Use an internet cable, or connect your phone with its USB cable and turn on USB
tethering.

## 5. Run the installer

**On the live desktop,** open **Install KittyLinux** and go through its pages:

1. **Welcome, Location, Keyboard:** language, time zone and keyboard.
2. **Desktop, Kernel, Boot menu:** each choice has a picture. The recommended one is already selected.
3. **Partitions:** *Erase disk* uses the whole drive. *Install alongside* keeps your other system. Tick
   **Encrypt system** to lock KittyLinux with a passphrase.
4. **Users:** your name, the computer's name and the passwords.
5. **Summary:** check it, then choose **Install Now**. Nothing is written to the disk before this.

The questions below explain the choices in more detail. When it's done, restart and take out the stick.

**In text mode,** type this and press **Enter**:

```
startinstallbn
```

Use the arrow keys to move, **Space** to select and **Enter** to confirm. **Nothing is written to the
disk until the summary at the end**, so you can quit at any time before that with **Esc**.

First it asks **how** you want to install:

| Choice | What happens |
|---|---|
| **Guided install** (recommended) | The installer asks the questions below and does everything. |
| **Advanced** | The installer closes, and you install by hand with the [KittyLinux Handbook](handbook/README.md), which explains every step. `kitty-check` checks your work. |
| **Extreme** | The same, but with only a [list of goals](handbook/extreme.md): no explanations, and `kitty-check --extreme` only says PASS or FAIL. Good luck. |

The rest of this page is about the guided install. The graphical installer has the same choices:

### Disk

First, which drive to use. The USB stick you started from isn't listed. Then, how to use the drive:

- **Erase whole disk (recommended):** KittyLinux gets the whole drive. Everything on it is deleted.
- **Install alongside Windows / another OS:** the installer shrinks an existing partition (NTFS, ext4
  or Btrfs) to make room, and keeps the other system. See [Dual boot with Windows](#dual-boot-with-windows).
- **Manual partitioning:** you make the partitions yourself in `cfdisk`. You need a root partition of
  20 GB or more, and in UEFI mode an EFI system partition of 300 MB or more (1 GB is best).

### Encryption

Say **Yes** to lock KittyLinux with a passphrase (LUKS2). You'll type it each time the computer starts.
**If you forget the passphrase, your files are gone for good.** Nobody can recover them.

### Swap

- **zram only (recommended):** compressed swap in memory. Fast, and enough for almost everyone.
- **zram + swapfile:** also adds a swap file the size of your RAM. Choose this if you want to
  hibernate.

### Your account and system

- **Computer name**: lowercase letters, numbers and `-`.
- **Username and password**: this account can run administrator commands with `sudo`.
  You can leave the password empty, but then anyone at your computer can log in and change everything.
- **Root password**: the administrator account's own password. It can't be empty.
- If a password is weak (short, only numbers, easy to guess), the installer says so. Choose
  **Continue** to use it anyway, or **Change it**.
- **Time zone**, **language** and **keyboard layout**. In the long lists, type the first letters
  to jump.

### Kernel

- **linux-kitty (default):** KittyLinux's own kernel, with the BORE scheduler for smooth games and
  desktops. See [the KittyLinux kernel](kernel.md).
- **linux-zen:** Arch's kernel tuned for desktop use and gaming.
- **linux:** Arch's standard kernel.
- **linux-lts:** long-term support. Updated less often; a good fallback for problem hardware.

### Bootloader

Only asked in UEFI mode. In BIOS mode, KittyLinux always uses GRUB.

- **Limine (recommended):** fast, with the KittyLinux wallpaper. Its **Snapshots** submenu lets you
  [go back to an older snapshot](restore.md). Adds a Windows entry when it finds Windows on the same EFI partition. With
  *Erase disk*, Limine gets a 4 GiB EFI partition, so there's room for the snapshots' kernels.
- **systemd-boot:** simple and minimal.
- **GRUB:** finds other systems on any disk, and can start older snapshots from its menu.

### Desktop

KDE Plasma (recommended), GNOME, Xfce, Hyprland, Sway, i3, or **SSH Server** (no desktop; for servers
you control from another computer). Every desktop gets Firefox, LibreOffice and the kitty terminal.

### Summary

The installer shows everything you picked. Check it, choose **Install**, then type `YES` in capitals
to confirm. Now it partitions, downloads and installs. A progress screen with a running cat shows how
far it is. Downloading is the longest part.

When it's done, choose **Reboot now** and remove the USB stick when the screen goes dark.

### If the install fails

The installer stops and shows the last lines of its log (`/tmp/startinstallbn.log`). Then it offers to:

- **retry the step** (for example after fixing the internet connection),
- **save the log to a USB stick** (FAT or exFAT), together with your disk and hardware lists, so you
  can attach it to a bug report,
- **open a shell**, to look around yourself (type `exit` to come back),
- **quit**.

Please [report the bug](https://github.com/KittyLinux/kittylinux/issues) with the log. The log never
contains your passwords.

## Dual boot with Windows

KittyLinux can install next to Windows on the same drive. Before you start:

1. **Back up your files.** Shrinking a partition is usually safe, but not always.
2. **Turn off BitLocker** (or "Device encryption") in Windows, and wait until it says it's off.
   The installer refuses BitLocker-encrypted partitions.
3. **Turn off Fast Startup:** Control Panel → Power Options → Choose what the power buttons do →
   untick **Turn on fast startup**. Then **shut down** Windows (don't restart). The installer refuses
   to touch a Windows partition that is hibernated.
4. Optional but safer: shrink the Windows partition yourself in Windows **Disk Management**, and leave
   the space empty. Then use **Manual partitioning** and make a partition in the free space.

Requirements for **Install alongside**: UEFI mode, a GPT disk, and an EFI partition of 300 MB or more.
Windows' own EFI partition is often only 100 MB; then use manual mode to make KittyLinux its own EFI
partition, or install KittyLinux on a second drive.

After installing, pick Windows in the boot menu:

- **Limine** lists Windows when it's on the same EFI partition.
- **GRUB** lists it (it searches all disks).
- **systemd-boot** lists Windows when it's on the same EFI partition. Otherwise use your computer's
  boot menu key.

Windows and Linux disagree about the clock, so Windows may show the wrong time after you've used
KittyLinux. Fix it once in KittyLinux with `sudo timedatectl set-local-rtc 1`, or (better) in Windows
by setting `RealTimeIsUniversal`.

## Unattended install

For testing, the installer can run without questions from an answers file:

```
startinstallbn --answers plasma.conf
```

See [tests/profiles/plasma.conf](../tests/profiles/plasma.conf) for every setting. It must contain
`CONFIRM_ERASE=yes`, and it erases the disk it names without asking. Only use test passwords in it.

## Next

[After installing](after-install.md): your first login, apps, drivers and updates.
