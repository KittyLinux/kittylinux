#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 KittyLinux contributors
"""Automated install test (spec section 13.3).

Boots a KittyLinux ISO in QEMU, runs `startinstallbn --answers PROFILE` unattended, then boots the
installed disk and checks it: login prompt, Btrfs root, KittyLinux packages, failed services.

    tests/vm-install.py --iso out/kittylinux-*.iso
    tests/vm-install.py --iso out/kittylinux-*.iso --firmware bios --profile tests/profiles/server.conf

Needs qemu (qemu-system-x86_64), edk2-ovmf for UEFI, bsdtar, and /dev/kvm. No root needed. Everything
goes in a work folder (default: ~/.cache/kitty-vm-install/<time>): the VM disk, the serial console logs
(install.log, boot.log) and the installer's own log (startinstallbn.log).

Exit status: 0 passed, 1 failed, 2 setup problem.
"""

import argparse
import glob
import http.server
import os
import re
import shlex
import shutil
import socket
import struct
import subprocess
import sys
import threading
import time

OVMF_CODE = ["/usr/share/edk2/x64/OVMF_CODE.4m.fd", "/usr/share/OVMF/OVMF_CODE_4M.fd",
             "/usr/share/OVMF/OVMF_CODE.fd", "/usr/share/edk2-ovmf/x64/OVMF_CODE.fd"]
OVMF_VARS = ["/usr/share/edk2/x64/OVMF_VARS.4m.fd", "/usr/share/OVMF/OVMF_VARS_4M.fd",
             "/usr/share/OVMF/OVMF_VARS.fd", "/usr/share/edk2-ovmf/x64/OVMF_VARS.fd"]
KITTY_PACKAGES = ["kittylinux-branding", "kittylinux-settings", "kittylinux-tools", "khwd"]
GRAPHICAL = {"plasma": "sddm", "gnome": "gdm", "xfce": "lightdm", "hyprland": None, "sway": None, "i3": None}
KERNEL_SUFFIX = {"linux": "-arch", "linux-zen": "-zen", "linux-lts": "-lts", "linux-kitty": "-kitty"}
HERE = os.path.dirname(os.path.abspath(__file__))
MIN_FREE_GIB = 12  # a Plasma install takes about 8 GiB of the sparse VM disk
DISK_ERROR = r"I/O error, dev (vda|nvme0n1)"  # the host ran out of space for the VM disk, or the disk broke

# Runs in the live system on tty1 (archiso's script= boot option). Output goes to the serial port.
GUEST_SCRIPT = r"""#!/usr/bin/env bash
exec >/dev/ttyS0 2>&1
url=__URL__
echo "KITTY-TEST: live system up"
systemctl is-system-running --wait >/dev/null 2>&1 || true   # pacman-init and the network
curl -fsS "$url/answers.conf" -o /tmp/answers.conf || { echo "KITTY-TEST: install rc=97"; poweroff; }
installer=startinstallbn
if curl -fsS "$url/startinstallbn" -o /tmp/startinstallbn 2>/dev/null; then
    chmod +x /tmp/startinstallbn; installer=/tmp/startinstallbn
    echo "KITTY-TEST: using the installer from the host"
fi
# KERNEL=default in a profile: the installer's default, linux-kitty on ISOs that carry it, else linux-zen
if grep -q '^KERNEL=default$' /tmp/answers.conf; then
    k=linux-zen
    compgen -G "/opt/kittylinux/repo/linux-kitty-[0-9]*.pkg.tar.zst" >/dev/null && k=linux-kitty
    sed -i "s/^KERNEL=default$/KERNEL=$k/" /tmp/answers.conf
fi
echo "KITTY-TEST: kernel=$(sed -n 's/^KERNEL=//p' /tmp/answers.conf)"
if grep -q limine-snapper-sync "$(command -v "$installer")"; then
    echo "KITTY-TEST: limine-snapshots=yes"
else
    echo "KITTY-TEST: limine-snapshots=no"
fi
# ISOs from phase 1 (2026.12.15) install KittyLinux's files directly, not as packages
if grep -q KITTY_PACKAGES "$(command -v "$installer")"; then
    echo "KITTY-TEST: kitty-packages=yes"
else
    echo "KITTY-TEST: kitty-packages=no"
fi
# Installers before the HTTPS network check (ISOs up to 2026.12.16) only ping, and some networks,
# GitHub's runners included, block ping. Give them a ping that falls back to HTTPS, as newer
# installers do themselves.
if ! grep -q '^online()' "$(command -v "$installer")"; then
    echo "KITTY-TEST: older installer; ping falls back to HTTPS"
    mkdir -p /tmp/kittytest-bin
    cat >/tmp/kittytest-bin/ping <<'EOF'
#!/bin/bash
/usr/bin/ping "$@" && exit 0
host=${!#}
curl -fsS --max-time 10 -o /dev/null "https://$host/"
EOF
    chmod +x /tmp/kittytest-bin/ping
    export PATH=/tmp/kittytest-bin:$PATH
fi
echo "KITTY-TEST: virt=$(systemd-detect-virt)"
# The disks the installer would offer: never the one the live system runs from
awk '/^live_disk\(\)/, /^}/; /^usable_disks\(\)/, /^}/' "$(command -v "$installer")" >/tmp/disks.sh
echo "KITTY-TEST: disks=$(LOG=/dev/null MIN_ROOT_GIB=20; . /tmp/disks.sh; usable_disks | awk '{ print $1 }' | paste -sd,)"
"$installer" --answers /tmp/answers.conf
rc=$?
curl -fsS -T /tmp/startinstallbn.log "$url/startinstallbn.log" || true

# Installers older than EXTRA_CMDLINE (ISOs before 2026.12.17) don't add the serial console that the
# boot check needs: add it to the installed bootloader config here instead.
add_console() (
    set -e
    . /tmp/answers.conf
    local root boot
    root=$(lsblk -pnlo NAME,PARTLABEL "$DISK" | awk '$2 == "KittyLinux" { print $1 }')
    boot=$(lsblk -pnlo NAME,PARTLABEL "$DISK" | awk '$2 == "EFI" || $2 == "BOOT" { print $1 }')
    if [[ $ENCRYPT == yes ]]; then
        printf '%s' "$LUKS_PASS" | cryptsetup open --key-file - "$root" kittytest
        root=/dev/mapper/kittytest
    fi
    mount -o subvol=@ "$root" /mnt
    mount "$boot" /mnt/boot
    case $BOOTLOADER in
        systemd-boot) sed -i "s|^options .*|& $EXTRA_CMDLINE|" /mnt/boot/loader/entries/*.conf ;;
        limine) sed -i "s|^\( *cmdline: .*\)|\1 $EXTRA_CMDLINE|" /mnt/boot/limine.conf ;;
        grub)
            sed -i "s|^GRUB_CMDLINE_LINUX_DEFAULT=\"\(.*\)\"|GRUB_CMDLINE_LINUX_DEFAULT=\"\1 $EXTRA_CMDLINE\"|" \
                /mnt/etc/default/grub
            arch-chroot /mnt grub-mkconfig -o /boot/grub/grub.cfg >/dev/null
            ;;
    esac
    umount -R /mnt
    [[ $ENCRYPT == yes ]] && cryptsetup close kittytest
    true
)
if (( rc == 0 )) && ! grep -q EXTRA_CMDLINE "$(command -v "$installer")"; then
    echo "KITTY-TEST: older installer; adding the serial console for the boot check"
    add_console || { echo "KITTY-TEST: could not add the serial console"; rc=96; }
fi
echo "KITTY-TEST: install rc=$rc"
sync
poweroff
"""


def log(msg):
    print(f"[vm-install {time.strftime('%H:%M:%S')}] {msg}", flush=True)


def die(msg, code=2):
    log(f"ERROR: {msg}")
    sys.exit(code)


def first(paths):
    return next((p for p in paths if os.path.exists(p)), None)


# ---------------------------------------------------------------- ISO and answers

def iso_boot_info(iso, workdir):
    """Extracts the live kernel and initramfs and reads the boot options from the ISO."""
    entry = subprocess.run(["bsdtar", "-xOf", iso, "loader/entries/01-archiso-linux.conf"],
                           check=False, capture_output=True, text=True).stdout
    opts = re.search(r"^options\s+(.*)$", entry, re.MULTILINE)
    kernel = re.search(r"^linux\s+/(\S+)$", entry, re.MULTILINE)
    initrd = re.search(r"^initrd\s+/(\S+)$", entry, re.MULTILINE)
    if not (opts and kernel and initrd):
        die(f"can't read the boot entry from {iso}")
    subprocess.run(["bsdtar", "-xf", iso, "-C", workdir, kernel.group(1), initrd.group(1)], check=True)
    return os.path.join(workdir, kernel.group(1)), os.path.join(workdir, initrd.group(1)), opts.group(1)


def read_answers(path):
    values = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            m = re.match(r"^\s*([A-Z_]+)=(.*)$", line)
            if m:
                values[m.group(1)] = " ".join(shlex.split(m.group(2))) if m.group(2) else ""
    return values


def write_answers(values, path):
    with open(path, "w", encoding="utf-8") as f:
        f.write("# Written by tests/vm-install.py. Test values only.\n")
        f.writelines(f"{key}={shlex.quote(value)}\n" for key, value in values.items())


# ---------------------------------------------------------------- tiny HTTP server for the guest

class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_PUT(self):  # the guest uploads startinstallbn.log
        name = os.path.basename(self.path)
        length = int(self.headers.get("Content-Length", 0))
        with open(os.path.join(self.directory, name), "wb") as f:
            f.write(self.rfile.read(length))
        self.send_response(201)
        self.end_headers()


def serve(folder):
    server = http.server.ThreadingHTTPServer(
        ("127.0.0.1", 0), lambda *a, **k: Handler(*a, directory=folder, **k))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


# ---------------------------------------------------------------- QEMU and its serial console

class VM:
    """A QEMU process whose serial console we can read (expect) and type into."""

    def __init__(self, args, workdir, logname, extra):
        self.sock_path = os.path.join(workdir, f"{logname}.sock")
        self.logfile = open(os.path.join(workdir, f"{logname}.log"), "wb")  # noqa: SIM115 - closed in close()
        if args.real_hardware:
            # Looks like a real computer to systemd-detect-virt: no hypervisor flag, other SMBIOS names
            # QEMU's own BIOS entry (type 0) carries a "this is a virtual machine" bit, so write one without it
            bios = os.path.join(workdir, "smbios0.bin")
            with open(bios, "wb") as f:
                f.write(struct.pack("<BBHBBHBBQBBBBBB", 0, 24, 0, 1, 2, 0xE800, 3, 0, 8, 0, 8, 1, 0, 255, 255)
                        + b"Test\x001.0\x0001/01/2026\x00\x00")
            machine = ["-cpu", f"{args.cpu},-hypervisor,kvm=off", "-smbios", f"file={bios}",
                       "-smbios", "type=1,manufacturer=Test,product=Real computer",
                       "-smbios", "type=2,manufacturer=Test", "-smbios", "type=3,manufacturer=Test",
                       "-drive", f"file={args.disk},format=raw,if=none,id=target,cache=unsafe",
                       "-device", "nvme,drive=target,serial=target",
                       "-nic", "user,model=e1000e"]
        else:
            machine = ["-cpu", args.cpu, "-drive", f"file={args.disk},format=raw,if=virtio,cache=unsafe",
                       "-nic", "user,model=virtio-net-pci"]
        cmd = ["qemu-system-x86_64", "-enable-kvm", *machine, "-smp", str(args.cpus),
               "-m", str(args.memory), "-machine", "q35",
               "-chardev", f"socket,id=ser0,path={self.sock_path},server=on,wait=on",
               "-serial", "chardev:ser0", "-no-reboot"]
        if args.firmware == "uefi":
            cmd += ["-drive", f"if=pflash,format=raw,readonly=on,file={args.ovmf_code}",
                    "-drive", f"if=pflash,format=raw,file={args.ovmf_vars}"]
        cmd += ["-display", "gtk" if args.show else "none"] + extra
        self.proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL)
        for _ in range(100):
            if os.path.exists(self.sock_path):
                break
            time.sleep(0.1)
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.connect(self.sock_path)
        self.sock.settimeout(1)
        self.buffer = b""
        self.echo = args.verbose

    def _read(self):
        try:
            data = self.sock.recv(65536)
        except TimeoutError:
            return True
        except OSError:
            return False
        if not data:
            return False
        self.logfile.write(data)
        self.logfile.flush()
        if self.echo:
            sys.stdout.write(data.decode("utf-8", "replace"))
            sys.stdout.flush()
        self.buffer = (self.buffer + data)[-200_000:]
        return True

    def expect(self, patterns, timeout):
        """Waits for one of the regexes; returns (index, match) or (None, None) on timeout or exit."""
        compiled = [re.compile(p.encode()) for p in patterns]
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            for i, rx in enumerate(compiled):
                m = rx.search(self.buffer)
                if m:
                    self.buffer = self.buffer[m.end():]
                    return i, m
            if not self._read() and self.proc.poll() is not None:
                return None, None
        return None, None

    def send(self, line):
        self.sock.sendall(line.encode() + b"\r")

    def run(self, command, timeout=60):
        """Runs a shell command on the logged-in console; returns its output."""
        tag = f"KT{int(time.monotonic() * 1000) % 100000}"
        self.send(f"echo {tag}-START; {command}; echo {tag}-END")
        _, m = self.expect([rf"{tag}-START\r?\n([\s\S]*?){tag}-END"], timeout)
        if not m:
            return None
        return ANSI.sub("", m.group(1).decode("utf-8", "replace")).replace("\r", "").strip()

    def wait_exit(self, timeout):
        deadline = time.monotonic() + timeout
        while self.proc.poll() is None and time.monotonic() < deadline:
            self._read()
        if self.proc.poll() is None:
            self.kill()
            return False
        return True

    def kill(self):
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(10)
            except subprocess.TimeoutExpired:
                self.proc.kill()

    def close(self):
        self.kill()
        self.sock.close()
        self.logfile.close()


# ---------------------------------------------------------------- the two phases

def install(args, workdir, answers, url):
    kernel, initrd, opts = iso_boot_info(args.iso, workdir)
    cmdline = f"{opts} script={url}/run.sh console=tty0 console=ttyS0,115200"
    log(f"Installing: {args.firmware.upper()}, {answers['DESKTOP']}, {answers['BOOTLOADER']}, "
        f"{answers['KERNEL']}, encryption {answers['ENCRYPT']}, swap {answers['SWAP']}")
    media = ["-cdrom", args.iso]
    if args.real_hardware:
        # The ISO on a 64 GB USB drive: big enough that the installer could offer it as a target
        usb = os.path.join(workdir, "usb.raw")
        subprocess.run(["cp", "--reflink=auto", args.iso, usb], check=True)
        os.truncate(usb, 64 * 1024 ** 3)  # sparse
        media = ["-device", "qemu-xhci", "-drive", f"file={usb},format=raw,if=none,id=usb",
                 "-device", "usb-storage,drive=usb,removable=on"]
    vm = VM(args, workdir, "install", [*media, "-kernel", kernel, "-initrd", initrd,
                                        "-append", cmdline])
    try:
        i, _ = vm.expect(["KITTY-TEST: live system up"], 300)
        if i is None:
            log("The live system didn't start the test script (see install.log).")
            return False
        log("Live system up; installing (this takes a while: it downloads all packages)")
        i, m = vm.expect([r"KITTY-TEST: kernel=(\S+)\r?\n"], 120)
        if m:
            answers["KERNEL"] = m.group(1).decode()
            log(f"Kernel: {answers['KERNEL']}")
        i, m = vm.expect([r"KITTY-TEST: limine-snapshots=(yes|no)"], 30)
        args.limine_snapshots = bool(m) and m.group(1) == b"yes"
        i, m = vm.expect([r"KITTY-TEST: kitty-packages=(yes|no)"], 120)
        args.kitty_packages = bool(m) and m.group(1) == b"yes"
        if not args.kitty_packages:
            log("This ISO is from before the KittyLinux packages (phase 1): skipping the package check")
        i, m = vm.expect([r"KITTY-TEST: virt=([\w-]+)\r?\n"], 120)
        if args.real_hardware and not (m and m.group(1) == b"none"):
            log("The VM should look like a real computer, but systemd-detect-virt says "
                f"{m.group(1).decode() if m else '?'}")
            return False
        i, m = vm.expect([r"KITTY-TEST: disks=(\S*)\r?\n"], 60)
        disks = m.group(1).decode() if m else "?"
        log(f"Disks the installer offers: {disks}")
        if disks != answers["DISK"]:
            log(f"It should offer only {answers['DISK']}, never the drive it runs from")
            return False
        i, m = vm.expect([r"KITTY-TEST: install rc=(\d+)", DISK_ERROR], args.install_timeout)
        if i is None:
            log(f"The install didn't finish within {args.install_timeout} s.")
            return False
        if i == 1:
            log("The VM's disk gave write errors: is the host disk full? (see install.log)")
            return False
        rc = int(m.group(1))
        vm.wait_exit(120)
        log(f"Installer exit code {rc}")
        return rc == 0
    finally:
        vm.close()


ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|\x1b\][^\x07\x1b]*(\x07|\x1b\\)")


def login(vm, args, answers):
    """Waits for the login prompt (unlocking LUKS on the way) and logs in as root. False on timeout."""
    deadline = time.monotonic() + args.boot_timeout
    while True:
        left = deadline - time.monotonic()
        i, _ = vm.expect([r"[Pp]assphrase", r"login: ?$|login: "], max(left, 1))
        if i == 0 and answers.get("LUKS_PASS"):
            log("Unlocking the encrypted disk")
            time.sleep(1)
            vm.send(answers["LUKS_PASS"])
            continue
        break
    if i != 1:
        return False
    vm.send("root")
    vm.expect([r"[Pp]assword:"], 30)
    vm.send(answers["ROOT_PASS"])
    vm.expect([r"[#$] ?$|[#$] "], 60)
    vm.run("export TERM=dumb PAGER=cat SYSTEMD_PAGER=")
    return True


def check_limine(vm):
    """Limine with limine-mkinitcpio-hook and limine-snapper-sync (ISOs from 2026.12.17)."""
    failures = []
    log("Checking Limine: entries, EFI size, initramfs hook, snapshot entries")
    if vm.run("grep -c '^KERNEL_CMDLINE\\[default\\]=' /etc/default/limine 2>&1") != "1":
        failures.append("/etc/default/limine has no KERNEL_CMDLINE[default]")
    if not (vm.run("grep -ci kittylinux /boot/limine.conf 2>/dev/null") or "0").strip("0"):
        failures.append("/boot/limine.conf has no KittyLinux entry")
    size = vm.run("lsblk -bno SIZE /dev/disk/by-partlabel/EFI") or ""
    gib = int(size) / 1024 ** 3 if size.isdigit() else 0
    if not 3.9 <= gib <= 4.1:
        failures.append(f"the EFI partition is {gib:.1f} GiB, expected 4")
    if vm.run("grep -c '^HOOKS=.*sd-btrfs-overlayfs' /etc/mkinitcpio.conf.d/kittylinux.conf 2>&1") != "1":
        failures.append("HOOKS in /etc/mkinitcpio.conf.d/kittylinux.conf lack sd-btrfs-overlayfs")
    enabled = vm.run("systemctl is-enabled limine-snapper-sync.service 2>&1") or ""
    if enabled != "enabled":
        failures.append(f"limine-snapper-sync.service is {enabled or '?'}, not enabled")
    vm.run("cp /boot/limine.conf /tmp/limine.conf.before")
    num = vm.run("snapper -c root create -d vm-install-test -p 2>&1", 120) or ""
    if not num.isdigit():
        failures.append(f"snapper couldn't create a snapshot: {num[:200]}")
    else:
        # The snapper path unit starts limine-snapper-sync by itself; run it too, in case it hasn't yet
        out = vm.run("limine-snapper-sync 2>&1 | tail -n 2", 300) or ""
        added = vm.run("diff /tmp/limine.conf.before /boot/limine.conf | grep '^>' | head -n 12") or ""
        log(f"Snapshot {num}: limine.conf gained {len(added.splitlines())} lines" + (f": {added!r}" if added else ""))
        vm.snapshot_entry = any(line.lstrip("> ").startswith("/") for line in added.splitlines())
        if not vm.snapshot_entry:
            failures.append(f"no boot entry for snapshot {num} in /boot/limine.conf after limine-snapper-sync"
                            + (f" ({out[:200]})" if out else ""))
    return failures


def boot_again(args, workdir, answers, kernel):
    """With a snapshot entry in the Limine menu, the default entry must still be the installed system."""
    log("Booting again with the snapshot entry in the menu")
    vm = VM(args, workdir, "boot2", [])
    try:
        if not login(vm, args, answers):
            return ["no login prompt on the second boot, with the snapshot entry in the menu (see boot2.log)"]
        running = vm.run("uname -r") or ""
        subvol = vm.run("findmnt -no OPTIONS / | tr , '\\n' | sed -n 's/^subvol=//p'") or ""
        log(f"Second boot: kernel {running or '?'}, root subvolume {subvol or '?'}")
        failures = []
        if running != kernel:
            failures.append(f"the second boot ran kernel {running or '?'}, not {kernel}")
        if subvol not in ("/@", "@"):
            failures.append(f"the second boot mounted {subvol or '?'} as root, not @ (a snapshot was the default?)")
        vm.send("poweroff")
        vm.wait_exit(120)
        return failures
    finally:
        vm.close()


def boot_and_check(args, workdir, answers):
    log("Booting the installed system")
    vm = VM(args, workdir, "boot", [])
    failures, warnings = [], []
    try:
        if not login(vm, args, answers):
            failures.append("no login prompt on the serial console (see boot.log)")
            return failures, warnings
        log("Login prompt reached; checking the system")

        state = vm.run("systemctl is-system-running --wait", 300) or ""
        failed = vm.run("systemctl --failed --no-legend --plain | awk '{print $1}'") or ""
        fstype = vm.run("findmnt -no FSTYPE /") or ""
        osid = vm.run(". /etc/os-release; echo $ID") or ""
        packages = vm.run(f"pacman -Q {' '.join(KITTY_PACKAGES)} 2>&1") or ""
        kernel = vm.run("uname -r") or ""
        args.first_kernel = kernel
        target = vm.run("systemctl get-default") or ""
        remotes = vm.run("flatpak remotes --columns=name 2>&1") or ""
        log(f"State: {state or '?'}; root: {fstype or '?'}; os: {osid or '?'}; kernel: {kernel or '?'}; "
            f"target: {target or '?'}")

        desktop = answers.get("DESKTOP", "")
        want_target = "graphical.target" if desktop in ("plasma", "gnome", "xfce") else "multi-user.target"
        if target != want_target:
            failures.append(f"default target is {target or '?'}, expected {want_target}")
        dm = GRAPHICAL.get(desktop)
        if dm and (vm.run(f"systemctl is-active {dm}") or "") != "active":
            failures.append(f"the display manager {dm} isn't running")
        suffix = KERNEL_SUFFIX.get(answers.get("KERNEL", ""))
        if suffix and suffix not in kernel:
            failures.append(f"running kernel {kernel or '?'} isn't {answers['KERNEL']}")
        if "flathub" not in remotes.split():
            failures.append("Flathub isn't set up (flatpak remotes)")

        if fstype != "btrfs":
            failures.append(f"root filesystem is {fstype or 'unknown'}, not btrfs")
        if osid != "kittylinux":
            failures.append(f"/etc/os-release says ID={osid or '?'}, not kittylinux")
        missing = [line for line in packages.splitlines() if "was not found" in line]
        if args.kitty_packages and (missing or not packages):
            failures.append("missing KittyLinux packages: " + "; ".join(missing or ["pacman -Q gave no output"]))
        if answers.get("BOOTLOADER") == "limine" and getattr(args, "limine_snapshots", False):
            failures += check_limine(vm)
            args.second_boot = getattr(vm, "snapshot_entry", False)
        if answers.get("EMPTY_USER_PASS") == "yes":
            status = vm.run(f"passwd -S {answers['USERNAME']} | cut -d' ' -f2") or "?"
            if status != "NP":
                failures.append(f"the user should have no password, but passwd -S says {status}")
        if state not in ("running", "degraded"):
            failures.append(f"system state is '{state}'")
        if failed:
            warnings.append("failed services: " + ", ".join(failed.split()))
        vm.send("poweroff")
        vm.wait_exit(120)
    finally:
        vm.close()
    return failures, warnings


# ---------------------------------------------------------------- main

def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    p.add_argument("--iso", required=True, help="the KittyLinux ISO to test")
    p.add_argument("--profile", default=os.path.join(HERE, "profiles", "plasma.conf"), help="answers file")
    p.add_argument("--firmware", choices=["uefi", "bios"], default="uefi")
    p.add_argument("--installer", help="run this startinstallbn instead of the ISO's own (the ISO must "
                                       "carry the packages it expects)")
    p.add_argument("--real-hardware", action="store_true",
                   help="look like a real computer, not a VM: NVMe disk, and the ISO on a big USB drive")
    p.add_argument("--cpu", default="host", help="QEMU CPU model, such as Penryn for an old Core 2 Duo (default host)")
    p.add_argument("--memory", type=int, default=3072, help="MiB of RAM for the VM (default 3072)")
    p.add_argument("--cpus", type=int, default=max(2, min(4, (os.cpu_count() or 2) // 2)))
    p.add_argument("--disk-size", type=int, default=40, help="GiB (default 40)")
    p.add_argument("--workdir", help="where to keep the disk and logs (default: ~/.cache/kitty-vm-install/<time>). "
                                     "Not /tmp: it is often in RAM and too small for the VM disk")
    p.add_argument("--install-timeout", type=int, default=5400, help="seconds (default 5400)")
    p.add_argument("--boot-timeout", type=int, default=600, help="seconds (default 600)")
    p.add_argument("--keep-disk", action="store_true", help="keep the VM disk afterwards")
    p.add_argument("--show", action="store_true", help="show the VM's screen in a window")
    p.add_argument("-v", "--verbose", action="store_true", help="print the serial console")
    args = p.parse_args()

    for tool in ("qemu-system-x86_64", "bsdtar"):
        if not shutil.which(tool):
            die(f"{tool} is missing")
    if not os.access("/dev/kvm", os.R_OK | os.W_OK):
        die("/dev/kvm isn't usable: enable virtualisation in the firmware, or add yourself to the kvm group")
    if not os.path.isfile(args.iso):
        die(f"{args.iso} is not a file")
    args.iso = os.path.abspath(args.iso)

    cache = os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache")
    workdir = args.workdir or os.path.join(cache, "kitty-vm-install", time.strftime("%Y%m%d-%H%M%S"))
    os.makedirs(workdir, exist_ok=True)
    workdir = os.path.abspath(workdir)
    free_gib = shutil.disk_usage(workdir).free / 1024 ** 3
    if free_gib < MIN_FREE_GIB:
        die(f"only {free_gib:.1f} GiB free in {workdir}; the VM disk needs about {MIN_FREE_GIB} GiB. "
            "Use --workdir on a bigger disk")
    serve_dir = os.path.join(workdir, "serve")
    os.makedirs(serve_dir, exist_ok=True)
    log(f"Work folder: {workdir}")

    answers = read_answers(args.profile)
    answers["DISK"] = "/dev/nvme0n1" if args.real_hardware else "/dev/vda"
    answers["CONFIRM_ERASE"] = "yes"
    answers["REBOOT_AFTER"] = "no"
    extra = answers.get("EXTRA_CMDLINE", "") + " console=tty0 console=ttyS0,115200"
    if answers.get("ENCRYPT") == "yes":
        extra += " plymouth.enable=0"  # so the passphrase prompt comes to the serial console, not the splash
    answers["EXTRA_CMDLINE"] = extra.strip()
    if args.firmware == "bios":
        answers["BOOTLOADER"] = "grub"
    for key in ("ENCRYPT", "SWAP", "DESKTOP", "BOOTLOADER", "KERNEL", "ROOT_PASS"):
        answers.setdefault(key, "")
    write_answers(answers, os.path.join(serve_dir, "answers.conf"))
    if args.installer:
        shutil.copy(args.installer, os.path.join(serve_dir, "startinstallbn"))

    server = serve(serve_dir)
    url = f"http://10.0.2.2:{server.server_address[1]}"  # QEMU's user network reaches the host here
    with open(os.path.join(serve_dir, "run.sh"), "w", encoding="utf-8") as f:
        f.write(GUEST_SCRIPT.replace("__URL__", url))

    args.disk = os.path.join(workdir, "disk.raw")
    with open(args.disk, "wb") as f:
        f.truncate(args.disk_size * 1024 ** 3)
    if args.firmware == "uefi":
        args.ovmf_code, vars_template = first(OVMF_CODE), first(OVMF_VARS)
        if not (args.ovmf_code and vars_template):
            die("UEFI firmware (OVMF) not found: install edk2-ovmf (Arch) or ovmf (Debian, Ubuntu)")
        args.ovmf_vars = os.path.join(workdir, "OVMF_VARS.fd")
        shutil.copy(vars_template, args.ovmf_vars)

    started = time.monotonic()
    failures, warnings = [], []
    try:
        if not install(args, workdir, answers, url):
            failures.append("the install failed")
        else:
            failures, warnings = boot_and_check(args, workdir, answers)
            if not failures and getattr(args, "second_boot", False):
                failures = boot_again(args, workdir, answers, args.first_kernel)
    except KeyboardInterrupt:
        failures.append("interrupted")
    finally:
        server.shutdown()
        if not args.keep_disk and os.path.exists(args.disk):
            os.remove(args.disk)
        if os.path.exists(os.path.join(serve_dir, "startinstallbn.log")):
            shutil.move(os.path.join(serve_dir, "startinstallbn.log"), os.path.join(workdir, "startinstallbn.log"))
        for leftover in glob.glob(os.path.join(workdir, "*.sock")) + glob.glob(os.path.join(workdir, "usb.raw")):
            os.remove(leftover)

    minutes = (time.monotonic() - started) / 60
    for w in warnings:
        log(f"WARNING: {w}")
    if failures:
        for f_ in failures:
            log(f"FAILED: {f_}")
        log(f"Logs: {workdir} ({minutes:.0f} min)")
        return 1
    log(f"PASSED in {minutes:.0f} min. Logs: {workdir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
