#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 KittyLinux contributors
"""Unmounts the new system, after Calamares has made the accounts."""

import subprocess


def pretty_name():
    return "Finishing"


def run():
    subprocess.run(["swapoff", "/mnt/swap/swapfile"], check=False)
    subprocess.run(["sync"], check=False)
    subprocess.run(["umount", "-R", "/mnt"], check=False)
    subprocess.run(["cryptsetup", "close", "cryptroot"], check=False)
