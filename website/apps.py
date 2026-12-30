# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 KittyLinux contributors
"""The package lists for the app store page (apps.html). website/build.py uses this.

Writes apps/*.json: compact lists of [name, version, description, ...] that the page searches in the
browser. When a list can't be downloaded, the one on the website now is kept.
"""

import gzip
import io
import json
import re
import tarfile
import urllib.request

ARCH = "https://geo.mirror.pkgbuild.com/{repo}/os/x86_64/{repo}.db"
AUR = "https://aur.archlinux.org/packages-meta-v1.json.gz"
RECIPES = "https://codeload.github.com/KittyLinux/kpm-packages/tar.gz/refs/heads/main"
FLATHUB = "https://flathub.org/api/v2/appstream/"
FLATHUB_SEARCH = "https://flathub.org/api/v2/search"

# The front of the store: (category, [(package, Flathub id for the icon or "", name to show, one line)])
FEATURED = [
    ("Games", [
        ("steam", "com.valvesoftware.Steam", "Steam", "Valve's game store, with Windows games through Proton"),
        ("lutris", "net.lutris.Lutris", "Lutris", "Games from every store in one place"),
        ("com.heroicgameslauncher.hgl", "com.heroicgameslauncher.hgl", "Heroic", "Epic, GOG and Amazon games"),
        ("prismlauncher", "org.prismlauncher.PrismLauncher", "Prism Launcher", "Minecraft with mods, one folder per world"),
        ("retroarch", "org.libretro.RetroArch", "RetroArch", "Old consoles on a new screen"),
        ("org.vinegarhq.Sober", "org.vinegarhq.Sober", "Sober", "Play Roblox"),
    ]),
    ("Create", [
        ("krita", "org.kde.krita", "Krita", "Digital painting"),
        ("gimp", "org.gimp.GIMP", "GIMP", "Edit photos"),
        ("inkscape", "org.inkscape.Inkscape", "Inkscape", "Vector drawings and logos"),
        ("blender", "org.blender.Blender", "Blender", "3D models and films"),
        ("kdenlive", "org.kde.kdenlive", "Kdenlive", "Edit videos"),
        ("audacity", "org.audacityteam.Audacity", "Audacity", "Record and edit sound"),
    ]),
    ("Watch, listen, stream", [
        ("vlc", "org.videolan.VLC", "VLC", "Plays almost any file"),
        ("com.spotify.Client", "com.spotify.Client", "Spotify", "Music streaming"),
        ("obs-studio", "com.obsproject.Studio", "OBS Studio", "Record the screen and stream"),
        ("kodi", "tv.kodi.Kodi", "Kodi", "Films and series on the TV"),
    ]),
    ("Talk", [
        ("discord", "com.discordapp.Discord", "Discord", "Voice and text chat"),
        ("telegram-desktop", "org.telegram.desktop", "Telegram", "Messages on every device"),
        ("signal-desktop", "org.signal.Signal", "Signal", "Private messages"),
        ("thunderbird", "org.mozilla.Thunderbird", "Thunderbird", "Email and calendar"),
    ]),
    ("Every day", [
        ("firefox", "org.mozilla.firefox", "Firefox", "Browse the web"),
        ("libreoffice-fresh", "org.libreoffice.LibreOffice", "LibreOffice", "Documents, sheets and slides"),
        ("keepassxc", "org.keepassxc.KeePassXC", "KeePassXC", "Keeps your passwords on your computer"),
        ("qbittorrent", "org.qbittorrent.qBittorrent", "qBittorrent", "Torrents"),
    ]),
]


def get(url, timeout=60, data=None):
    headers = {"User-Agent": "kittylinux-website-build", **({"Content-Type": "application/json"} if data else {})}
    request = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(request, timeout=timeout) as answer:
        return answer.read()


def clean(text):
    return " ".join((text or "").split())[:160]


def arch_list():
    rows = []
    for repo in ("core", "extra", "multilib"):
        with tarfile.open(fileobj=io.BytesIO(get(ARCH.format(repo=repo)))) as tar:
            for member in tar:
                if member.name.endswith("/desc"):
                    text = tar.extractfile(member).read().decode("utf-8", "replace") + "\n"
                    facts = dict(re.findall(r"%(\w+)%\n(.*?)\n\n", text, re.S))
                    rows.append([facts["NAME"], facts["VERSION"], clean(facts.get("DESC")), repo])
    if len(rows) < 10000:
        raise ValueError(f"only {len(rows)} Arch packages: that can't be right")
    return sorted(rows)


def aur_list():
    data = json.loads(gzip.decompress(get(AUR, 120)))
    rows = [[p["Name"], p["Version"], clean(p["Description"]), p["NumVotes"], 1 if p["OutOfDate"] else 0]
            for p in data if p["NumVotes"] >= 1]
    if len(rows) < 20000:
        raise ValueError(f"only {len(rows)} AUR packages: that can't be right")
    return sorted(rows, key=lambda r: -r[3])


def flathub_list():
    rows, page, pages = {}, 1, 1
    while page <= min(pages, 20):
        data = json.loads(get(FLATHUB_SEARCH, data=json.dumps({"query": "", "hits_per_page": 1000, "page": page}).encode()))
        pages = data["totalPages"]
        for app in data["hits"]:
            if re.fullmatch(r"[A-Za-z0-9._-]+", app["app_id"]):
                rows[app["app_id"]] = [app["app_id"], "", clean(app.get("summary")), clean(app["name"]), app.get("installs_last_month") or 0]
        page += 1
    if len(rows) < 1000:
        raise ValueError(f"only {len(rows)} Flathub apps: that can't be right")
    return sorted(rows.values(), key=lambda r: -r[4])


def recipe_list():
    rows = []
    with tarfile.open(fileobj=io.BytesIO(get(RECIPES)), mode="r:gz") as tar:
        members = {m.name.split("/", 1)[1]: m for m in tar if m.isfile() and "/" in m.name}
        for path, member in members.items():
            if not re.fullmatch(r"packages/[^/]+/\.SRCINFO", path):
                continue
            text = tar.extractfile(member).read().decode("utf-8", "replace")
            facts = dict(reversed(re.findall(r"^\s*(\w+) = (.*)$", text, re.M)))
            pkgbuild = members.get(path.replace(".SRCINFO", "PKGBUILD"))
            recipe = tar.extractfile(pkgbuild).read().decode("utf-8", "replace") if pkgbuild else ""
            maker = re.search(r"^# Maintainer: ([^<\n]+)", recipe, re.M)
            for name in re.findall(r"^pkgname = (.*)$", text, re.M):
                rows.append([name, f"{facts['pkgver']}-{facts['pkgrel']}", clean(facts.get("pkgdesc")),
                             clean(maker.group(1)) if maker else "", facts.get("url", "")])
    return sorted(rows)


def featured(out):
    """The front page, with each app's icon saved on our website, so visitors load nothing from elsewhere."""
    (out / "icons").mkdir(parents=True, exist_ok=True)
    groups = []
    for category, apps in FEATURED:
        rows = []
        for package, flathub, name, about in apps:
            icon = ""
            try:
                url = json.loads(get(FLATHUB + flathub, 20)).get("icon") or ""
                if re.match(r"https://dl\.flathub\.org/.*\.png$", url):
                    (out / "icons" / f"{flathub}.png").write_bytes(get(url, 20))
                    icon = f"apps/icons/{flathub}.png"
            except (OSError, ValueError) as error:
                print(f"note: no icon for {name}: {error}")
            rows.append([package, name, about, icon])
        groups.append([category, rows])
    return groups


def write_lists(out, base_url, ours, offline):
    """Writes every list into out/apps. Returns name -> number of packages."""
    folder = out / "apps"
    folder.mkdir(parents=True, exist_ok=True)
    counts = {}
    jobs = {"ours": lambda: ours}
    if not offline:
        jobs.update(recipes=recipe_list, arch=arch_list, aur=aur_list, flathub=flathub_list, featured=lambda: featured(folder))
    for name, make in jobs.items():
        try:
            rows = make()
        except Exception as error:  # a mirror is down: keep yesterday's list
            print(f"note: {name} list: {error}; keeping the one on the website")
            try:
                rows = json.loads(get(f"{base_url}/apps/{name}.json"))
            except Exception:
                rows = []
        (folder / f"{name}.json").write_text(json.dumps(rows, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
        counts[name] = len(rows)
    for name in ("recipes", "arch", "aur", "flathub", "featured"):
        path = folder / f"{name}.json"
        if not path.exists():
            path.write_text("[]", encoding="utf-8")
        counts.setdefault(name, 0)
    return counts
