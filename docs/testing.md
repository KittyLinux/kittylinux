# Test KittyLinux on your PC

KittyLinux is tested automatically in virtual machines, but real computers are all different. Your
report helps, even if something fails. There are two ways to test.

## Easy test: only start it

This takes about 10 minutes. **Nothing on your computer's disks is changed if you don't start the installer.**

1. Make a USB stick: see [Installing KittyLinux](install.md#2-make-a-usb-stick). Everything on the stick is erased.
2. Start your computer from the stick. If it doesn't start, look for *Secure Boot* in the firmware
   settings (BIOS) and turn it off for the test.
3. Check: does it start? Is the picture right? Do the keyboard and the network (cable or Wi-Fi) work?
4. Turn the computer off, take the stick out, and
   [send a report](https://github.com/KittyLinux/kittylinux/issues/new?template=install-report.yml).
   Choose *I only started the live USB*.

## Full test: install it

Use a spare computer or an empty disk, and **back up your files first**. Follow
[Installing KittyLinux](install.md), then
[send a report](https://github.com/KittyLinux/kittylinux/issues/new?template=install-report.yml).

> **Using the a003 ISO?** Its installer stops with "unexpected error (line 594)" on real computers.
> Run `sed -i 593d /usr/local/bin/startinstallbn` before `startinstallbn`. This is fixed in b001, the
> next ISO.

## Tested computers

Computers from [install reports](https://github.com/KittyLinux/kittylinux/issues?q=label%3A%22install+report%22).
Thank you to everyone who sends one!

No reports yet. Yours can be the first one here.
