#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 KittyLinux contributors
"""Runs startinstallbn with the answers given in Calamares.

Calamares has made the partitions (its partition step). startinstallbn formats the KittyLinux
partition, installs the packages and sets up the boot menu. Calamares then makes the accounts, so
their passwords never leave it.
"""

import os
import shlex
import subprocess
import tempfile
import time

import libcalamares

INSTALLER = "/usr/local/bin/startinstallbn"
LOG = "/tmp/startinstallbn.log"
PROGRESS = "/tmp/startinstallbn.progress"
MODEL_MAP = "/usr/share/systemd/kbd-model-map"
KEYMAPS = "/usr/share/kbd/keymaps"

status = "Installing KittyLinux"


def pretty_name():
    return "Installing KittyLinux"


def pretty_status_message():
    return status


def console_keymap(layout, variant, path=MODEL_MAP, keymaps=KEYMAPS):
    """The text console's keymap for a desktop keyboard layout, from systemd's own table."""
    # The table also names keymaps that Arch doesn't have, and a missing one breaks the start-up image
    exists = {name.split(".map")[0] for _, _, names in os.walk(keymaps) for name in names if ".map" in name}
    layout = {"at": "de"}.get(layout, layout)   # Austria isn't in the table and uses the German layout
    best = None
    try:
        with open(path, encoding="utf-8") as table:
            for line in table:
                cols = line.split()
                if len(cols) < 5 or line.startswith("#") or cols[0] not in exists:
                    continue
                layouts, variants = cols[1].split(","), cols[3].split(",")
                if layout not in layouts:
                    continue
                score = 0
                if (variants[0] if variants[0] != "-" else "") == (variant or ""):
                    score += 2
                if layouts[0] == layout:
                    score += 1
                if cols[0] == layout:
                    score += 1
                if best is None or score > best[0]:
                    best = (score, cols[0])
    except OSError:
        pass
    return best[1] if best else "us"


def parent_disk(partition):
    out = subprocess.run(["lsblk", "-nslo", "NAME,TYPE", partition], capture_output=True, text=True, check=False).stdout
    return next(("/dev/" + line.split()[0] for line in out.splitlines() if line.split()[1:] == ["disk"]), "")


def edition(key, default, path="/etc/kittylinux/edition"):
    """A setting from the edition file on this ISO (iso/editions/), for questions it leaves out."""
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                if line.startswith(key + "="):
                    return (shlex.split(line.split("=", 1)[1]) or [default])[0]
    except OSError:
        pass
    return default


def answers(gs):
    """The answers file for startinstallbn. Raises ValueError with a message for the user."""
    uefi = os.path.isdir("/sys/firmware/efi/efivars")
    parts = gs.value("partitions") or []
    root = next((p for p in parts if p.get("mountPoint") == "/"), None)
    if not root:
        raise ValueError("No partition was chosen for KittyLinux (mount point /).")
    boot = next((p for p in parts if p.get("mountPoint") == "/boot"), None)
    if uefi and not boot:
        raise ValueError("KittyLinux needs an EFI partition with the mount point /boot (300 MB or more).")
    extra = [p["mountPoint"] for p in parts if (p.get("mountPoint") or "").startswith("/") and p["mountPoint"] not in ("/", "/boot")]
    if extra:
        raise ValueError(f"These separate partitions aren't supported yet: {', '.join(extra)}. "
                         "KittyLinux keeps everything in one Btrfs partition.")
    passphrase = root.get("luksPassphrase") or ""
    if passphrase and not uefi:
        raise ValueError("Encryption in this installer needs UEFI mode. Use the text installer (startinstallbn) instead.")
    mapper = root.get("luksMapperName")
    if mapper and os.path.exists(f"/dev/mapper/{mapper}"):
        subprocess.run(["cryptsetup", "close", mapper], check=False)

    layout, variant = gs.value("keyboardLayout") or "us", gs.value("keyboardVariant") or ""
    locale = (gs.value("localeConf") or {}).get("LANG") or "en_US.UTF-8"
    values = {
        "DISK": parent_disk(root["device"]), "MODE": "manual", "ROOT_PART": root["device"],
        "EFI_PART": boot["device"] if uefi else "", "FORMAT_EFI": "no",
        "ENCRYPT": "yes" if passphrase else "no", "LUKS_PASS": passphrase,
        "SWAP": "swapfile" if (gs.value("partitionChoices") or {}).get("swap") == "file" else "zram",
        "HOSTNAME_": gs.value("hostname") or "kittylinux", "USERNAME": gs.value("username"),
        "TIMEZONE": f"{gs.value('locationRegion')}/{gs.value('locationZone')}",
        "LOCALE": locale.split()[0].replace("utf8", "UTF-8"),
        "KEYMAP": console_keymap(layout, variant), "XKB_LAYOUT": layout, "XKB_VARIANT": variant,
        "KERNEL": gs.value("packagechooser_kernel") or edition("EDITION_KERNEL", "linux-kitty"),
        "BOOTLOADER": (gs.value("packagechooser_bootloader") or "limine") if uefi else "grub",
        "DESKTOP": gs.value("packagechooser_desktop") or edition("EDITION_DESKTOP", "plasma"),
        "CONFIRM_ERASE": "yes", "SKIP_USERS": "yes", "KEEP_MOUNTED": "yes", "REBOOT_AFTER": "no",
    }
    return "".join(f"{key}={shlex.quote(str(value))}\n" for key, value in values.items())


def read_progress():
    """(share done from 0 to 1, text) from the files startinstallbn keeps for its progress screen."""
    try:
        with open(PROGRESS + ".step", encoding="utf-8") as f:
            start, end, title = f.read().rstrip("\n").split("\t")
        with open(PROGRESS, encoding="utf-8") as f:
            inner, detail = f.read().rstrip("\n").split("\t")
        return (int(start) + (int(end) - int(start)) * int(inner) / 100) / 100, detail or title
    except (OSError, ValueError):
        return None


def run():
    global status
    gs = libcalamares.globalstorage
    try:
        text = answers(gs)
    except ValueError as error:
        return "KittyLinux can't be installed like this", str(error)

    for old in (PROGRESS, PROGRESS + ".step"):
        if os.path.exists(old):
            os.remove(old)
    # Only root can read the answers (mkstemp), and they are deleted as soon as the installer ends
    fd, path = tempfile.mkstemp(prefix="kittyinstall-", dir="/run")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        with open("/tmp/kittyinstall.out", "wb") as out:
            process = subprocess.Popen([INSTALLER, "--answers", path], stdin=subprocess.DEVNULL,
                                       stdout=out, stderr=subprocess.STDOUT)
            while process.poll() is None:
                progress = read_progress()
                if progress:
                    status = progress[1]
                    libcalamares.job.setprogress(progress[0])
                time.sleep(0.5)
    finally:
        os.remove(path)
    if process.returncode != 0:
        tail = ""
        if os.path.exists(LOG):
            with open(LOG, encoding="utf-8", errors="replace") as f:
                tail = "".join(f.readlines()[-15:])
        return "The install failed", f"The whole log is in {LOG}. Its last lines:\n\n{tail}"
    gs.insert("rootMountPoint", "/mnt")
    return None
