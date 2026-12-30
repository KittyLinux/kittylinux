#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 KittyLinux contributors
"""Prepares a release on the Internet Archive.

    ./ci/release-info.py            uses the version from ci/set-version.sh and the ISOs in out/

Writes website/downloads.json (the website's Download page and KittyUSB read it) and prints what to
upload where. Each ISO gets its own page on archive.org, so its torrent holds only that ISO.
"""

import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORDER = ["plasma", "xfce", "text", "standard", "nvidia", "amd", "deck", "cinema", "server"]


def edition_name(edition):
    if edition == "standard":
        return "Standard"
    text = (ROOT / "iso/editions" / f"{edition}.conf").read_text(encoding="utf-8")
    return re.search(r'^EDITION_NAME="(.*)"$', text, re.M).group(1)


def main():
    version = subprocess.run([ROOT / "ci/set-version.sh"], capture_output=True, text=True, check=True).stdout.strip()
    editions, problems = [], []
    for edition in ORDER:
        page = f"kittylinux-{version}" + ("" if edition == "standard" else f"-{edition}")
        iso = ROOT / "out" / f"{page}-x86_64.iso"
        if not iso.exists():
            continue
        sums = Path(f"{iso}.sha256")
        if not sums.exists():
            problems.append(f"{sums.name} is missing: build the ISO again")
            continue
        if sums.stat().st_mtime < iso.stat().st_mtime:
            problems.append(f"{sums.name} is older than the ISO")
        if not Path(f"{iso}.sig").exists():
            problems.append(f"{iso.name}.sig is missing: sign the ISO (docs/signing.md)")
        base = f"https://archive.org/download/{page}"
        editions.append({
            "id": edition, "name": edition_name(edition), "iso": iso.name, "size": iso.stat().st_size,
            "sha256": sums.read_text(encoding="utf-8").split()[0], "url": f"{base}/{iso.name}",
            "torrent": f"{base}/{page}_archive.torrent", "sig": f"{base}/{iso.name}.sig",
        })
    if not editions:
        sys.exit(f"No out/kittylinux-{version}*.iso. Build them first: ./ci/build-iso.sh [EDITION]")
    if problems:
        sys.exit("Not ready:\n  " + "\n  ".join(problems))

    path = ROOT / "website/downloads.json"
    data = {"version": version, "date": datetime.date.today().isoformat(),
            "next": json.loads(path.read_text(encoding="utf-8")).get("next", version), "editions": editions}
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print("Upload each of these at https://archive.org/upload, with exactly this page address (identifier):\n")
    for e in editions:
        print(f"  {e['url'].split('/')[4]}\n    out/{e['iso']}, .iso.sha256 and .iso.sig")
    print("\nThen check every link in website/downloads.json, and commit and push it. The website shows them at once.")


if __name__ == "__main__":
    main()
