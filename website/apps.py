# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 KittyLinux contributors
"""The package lists for the app store page (apps.html). website/build.py uses this.

Writes apps/*.json: compact lists of [name, version, description, ...] that the page searches in the
browser. When a list can't be downloaded, the one on the website now is kept.
"""

import gzip
import io
import json
import os
import re
import tarfile
import urllib.error
import urllib.request
from datetime import datetime, timezone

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


def picture(url, path):
    """Saves an app's icon or screenshot on our website, so visitors load nothing from elsewhere.
    The links come from strangers: only https, only real png, jpg and webp files, 2 MB at most."""
    if not re.fullmatch(r"https://[A-Za-z0-9._~:/?&=%+-]+", url):
        return ""
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "kittylinux-website-build"})
        with urllib.request.urlopen(request, timeout=20) as answer:
            data = answer.read(2_000_001) if answer.geturl().startswith("https://") else b""
    except (OSError, ValueError) as error:
        print(f"note: no picture from {url[:80]}: {error}")
        return ""
    kind = ("png" if data.startswith(b"\x89PNG\r\n\x1a\n") else "jpg" if data.startswith(b"\xff\xd8\xff")
            else "webp" if data[:4] == b"RIFF" and data[8:12] == b"WEBP" else "")
    if not kind or len(data) > 2_000_000:
        print(f"note: not a png, jpg or webp under 2 MB: {url[:80]}")
        return ""
    path = path.with_suffix(f".{kind}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return "apps/" + str(path).rsplit("/apps/", 1)[1]


def recipe_list(folder):
    """The community apps. The comments at the top of a PKGBUILD make its store page (kpm: store_facts)."""
    rows, details, people = [], {}, set()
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
            head = re.match(r"(?:#.*\n)*", recipe).group(0)
            page = {key: value.strip() for key, value in re.findall(r"^# (GitHub|App|Category|Icon): (.*)$", head, re.M)}
            base = path.split("/")[1]
            if not re.fullmatch(r"[a-z0-9][a-z0-9._+-]*", base):
                continue
            github = page.get("GitHub", "") if re.fullmatch(r"[A-Za-z0-9-]{1,39}", page.get("GitHub", "")) else ""
            people.add(github)
            icon = picture(page["Icon"], folder / "pictures" / base / "icon.x") if page.get("Icon") else ""
            shots = [picture(link.strip(), folder / "pictures" / base / f"{n}.x")
                     for n, link in enumerate(re.findall(r"^# Screenshot: (.*)$", head, re.M)[:5])]
            for name in re.findall(r"^pkgname = (.*)$", text, re.M):
                rows.append([name, f"{facts['pkgver']}-{facts['pkgrel']}", clean(facts.get("pkgdesc")),
                             clean(maker.group(1)) if maker else "", facts.get("url", ""),
                             clean(page.get("App", ""))[:40] or name, github, clean(page.get("Category", "Other")), icon])
                details[name] = {"license": re.findall(r"^\s*license = (.*)$", text, re.M), "base": base,
                                 "depends": re.findall(r"^\s*depends = (.*)$", text, re.M), "shots": [s for s in shots if s]}
    faces = {name: picture(f"https://github.com/{name}.png?size=160", folder / "people" / f"{name}.x") for name in sorted(people) if name}
    (folder / "details.json").write_text(json.dumps({"apps": details, "people": faces}, ensure_ascii=False), encoding="utf-8")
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


def count_downloads(base_url, today):
    """Downloads of each community app from the kpm source. GitHub counts them for each file, and starts at 0 for a
    new version, so yesterday's numbers from our website are the memory. No visitors are tracked for this."""
    headers = {"User-Agent": "kittylinux-website-build"}
    try:
        old = json.loads(get(f"{base_url}/apps/downloads.json"))
    except urllib.error.HTTPError as error:
        if error.code != 404:
            raise SystemExit(f"can't read yesterday's download counts ({error}): stopping, so they aren't lost") from error
        old = {"apps": {}}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    request = urllib.request.Request("https://api.github.com/repos/KittyLinux/kittylinux-repo/releases/tags/kpm", headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as answer:
            assets = json.load(answer)["assets"]
    except (OSError, ValueError, KeyError) as error:
        print(f"note: no new download counts: {error}")
        return old
    for asset in assets:
        name = re.fullmatch(r"(.+)-[^-]+-[^-]+-(?:any|x86_64)\.pkg\.tar\.zst", asset["name"])
        if not name:
            continue
        app = old["apps"].setdefault(name[1], {"total": 0, "files": {}, "days": {}})
        new = max(0, asset["download_count"] - app["files"].get(asset["name"], 0))
        app["total"] += new
        app["files"] = {asset["name"]: asset["download_count"]}
        app["days"][today] = app["days"].get(today, 0) + new
        app["days"] = dict(sorted(app["days"].items())[-30:])
    return old


def write_lists(out, base_url, ours, offline):
    """Writes every list into out/apps. Returns name -> number of packages."""
    folder = out / "apps"
    folder.mkdir(parents=True, exist_ok=True)
    counts = {}
    jobs = {"ours": lambda: ours}
    if not offline:
        jobs.update(recipes=lambda: recipe_list(folder), arch=arch_list, aur=aur_list, flathub=flathub_list, featured=lambda: featured(folder))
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
    counted = {"apps": {}} if offline else count_downloads(base_url, f"{datetime.now(timezone.utc):%Y-%m-%d}")
    (folder / "downloads.json").write_text(json.dumps(counted, separators=(",", ":")), encoding="utf-8")
    if not (folder / "details.json").exists():
        (folder / "details.json").write_text('{"apps": {}, "people": {}}', encoding="utf-8")
    for name in ("recipes", "arch", "aur", "flathub", "featured"):
        path = folder / f"{name}.json"
        if not path.exists():
            path.write_text("[]", encoding="utf-8")
        counts.setdefault(name, 0)
    return counts
