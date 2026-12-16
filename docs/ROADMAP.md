# KittyLinux tools roadmap

This is the order in which the KittyLinux tools and the work around them get built. Each item has a
GitHub issue with a checklist; each stage has a
[milestone](https://github.com/KittyLinux/kittylinux/milestones), so you can see how far along it is.

The stages here order the **tools**. They are separate from the **build phases** in the
[README](../README.md#roadmap) (prototype ISO, package forks, hosting, kernels, automation, optimised
repos, public release), which describe how the distribution itself gets made.

| Stage | Item | Priority | Status |
|---|---|---|---|
| 1 | [KittyUSB](https://github.com/KittyLinux/kittylinux/issues/1): bootable USB writer for any Linux | Very high | [v0.1.0 released](https://github.com/KittyLinux/kitty-usb/releases/tag/v0.1.0); needs testing on a real USB stick |
| 1 | [Main installer reliability](https://github.com/KittyLinux/kittylinux/issues/2): `startinstallbn` on real hardware | **Critical** | Works in VirtualBox; real hardware next |
| 2 | [KittyUpdate](https://github.com/KittyLinux/kittylinux/issues/3): safe graphical updater | Very high | `kitty-update` (CLI) exists |
| 2 | [Package repositories](https://github.com/KittyLinux/kittylinux/issues/4): reliable, signed, automated | **Critical** | Signed [kittylinux-repo](https://github.com/KittyLinux/kittylinux-repo) is live |
| 3 | [KittyHWD](https://github.com/KittyLinux/kittylinux/issues/5): drivers for all hardware, with a window | Very high | `khwd` (graphics, CLI) exists |
| 3 | [KittyTune](https://github.com/KittyLinux/kittylinux/issues/6): performance profiles | Very high | Planned |
| 4 | [KittyKernel](https://github.com/KittyLinux/kittylinux/issues/7): install and switch kernels | High | Planned; goes with `linux-kitty` |
| 4 | [KittyGame](https://github.com/KittyLinux/kittylinux/issues/8): gaming setup and per-game fixes | High | `kitty-suite -gaming` exists |
| 5 | [KittySnap](https://github.com/KittyLinux/kittylinux/issues/9): snapshot browser and rollback | High | Planned; Snapper is set up today |
| 6 | [KittyRepair](https://github.com/KittyLinux/kittylinux/issues/10): rescue a system that won't boot | Medium | Planned |
| 6 | [KittyInfo](https://github.com/KittyLinux/kittylinux/issues/11): system information and bug reports | Medium | Planned |

**Critical** items come first within their stage: a tool is only as good as the installer and the
repositories under it.

## The stages

1. **[KittyUSB + installer](https://github.com/KittyLinux/kittylinux/milestone/1).** Anyone can make an
   install USB, and the installer works on real computers.
2. **[Updates + repositories](https://github.com/KittyLinux/kittylinux/milestone/2).** Updates are
   safe and the package repositories are always there, signed and current.
3. **[Hardware + tuning](https://github.com/KittyLinux/kittylinux/milestone/3).** Drivers and
   performance settings without the terminal.
4. **[Kernels + gaming](https://github.com/KittyLinux/kittylinux/milestone/4).** Choose a kernel
   easily, and get games running well.
5. **[Snapshots](https://github.com/KittyLinux/kittylinux/milestone/5).** Browse snapshots and roll
   back in a few clicks.
6. **[Repair + info](https://github.com/KittyLinux/kittylinux/milestone/6).** Fix a system that won't
   boot, and report problems with the right details.

## How the tools are built

- Graphical tools use GTK 4 + libadwaita and the KittyLinux colours, like the Welcome app and KittyUSB,
  and every tool also has a command line.
- A tool can live in this repository or in its own repository in the
  [KittyLinux organization](https://github.com/KittyLinux), like
  [kitty-usb](https://github.com/KittyLinux/kitty-usb).
- Each tool ships as a package in the KittyLinux repository.

Want to help? Pick an issue, say you're working on it, and see [CONTRIBUTING.md](../CONTRIBUTING.md).
