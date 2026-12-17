# 1. Preparing the live system

The live system is a complete Linux running from the USB stick. Everything in this chapter happens
there, and nothing is written to your disk yet.

## Keyboard

The live system starts with a US keyboard. If yours is different, find its name and load it. The
layouts are files under `/usr/share/kbd/keymaps`, and `localectl list-keymaps` lists their names
(`/` searches, `q` quits). `loadkeys <name>` loads one. Remember the name: you'll need it again in
chapter 6.

## Internet

You need a connection for the whole install: the packages come from the internet.

- **Ethernet** connects by itself.
- **Wi-Fi:** `iwctl` is the Wi-Fi tool. Inside it, `device list` shows your Wi-Fi device (usually
  `wlan0`), `station wlan0 scan` and `station wlan0 get-networks` find networks, and
  `station wlan0 connect "<name>"` connects. `exit` leaves it.

Check that it works by sending three pings to a server you know, for example `archlinux.org`. Use
`ping -c`, which stops after that many pings instead of running forever.

## Clock

Package signatures are only valid within a time range, so a wrong clock makes downloads fail. Turn on
network time with `timedatectl` (look for `set-ntp` in `man timedatectl`), then run `timedatectl`
alone and check that "System clock synchronized" says `yes`. It can take a minute.

## UEFI

The advanced install needs a computer that started the ISO in UEFI mode. The kernel only creates the
folder `/sys/firmware/efi` when it was started by UEFI firmware. Find out whether it exists.

If it doesn't, restart, open your computer's boot menu (often `F12`, `F11`, `F8` or `Esc`) and pick
the entry for the USB stick that starts with **UEFI**. A computer that has no UEFI entry is too old
for the advanced install: use `startinstallbn` instead.

## Find your disk

`lsblk` lists the block devices: whole disks, and the partitions on them. Useful columns are `NAME`,
`SIZE`, `TYPE`, `MODEL` and `MOUNTPOINTS` (see `lsblk --help` for `-o`).

Find the disk you want KittyLinux on, by its size and model. Rule out:

- the USB stick you started from: its partitions are mounted under `/run/archiso`,
- any disk with data you want to keep.

Disk names follow the hardware:

| Disk | Disk name | First partition |
|---|---|---|
| NVMe SSD | `/dev/nvme0n1` | `/dev/nvme0n1p1` |
| SATA SSD or hard disk, USB disk | `/dev/sda` | `/dev/sda1` |
| Virtual disk (QEMU, virt-manager) | `/dev/vda` | `/dev/vda1` |

Save the disk's name in a variable, so you don't mistype it later. For example:

```
DISK=/dev/nvme0n1
```

Variables only live in the console where you set them. If you open another console, or reboot, set
them again.

## Second console

Press `Alt`+`F2`, type `root` and Enter (no password). This is your reading and checking console. Run
`kitty-handbook 2` there for the next chapter, then go back to `Alt`+`F1` to work.
