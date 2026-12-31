#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 KittyLinux contributors
#
# Builds the KittyLinux website (spec section 13.1) and news feed (13.4) into a folder.
#   python3 website/build.py [--out _site] [--offline]
# Only needs Python 3 and bash. The Download page asks the GitHub API for the newest release;
# with --offline (or without network) it links to the Releases page instead.

import argparse
import html
import json
import os
import re
import shutil
import subprocess
import urllib.request
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path

import apps

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "website"
NEWS = ROOT / "news"
REPO = "KittyLinux/kittylinux"
GITHUB = f"https://github.com/{REPO}"
BASE_URL = "https://kittylinux.github.io/kittylinux"
RELEASES = f"{GITHUB}/releases"

NAV = [("index.html", "Home"), ("choose.html", "Which version?"), ("kittyusb.html", "KittyUSB"),
       ("apps.html", "Apps"), ("docs.html", "Docs"), ("news.html", "News")]

IMAGES = ROOT / "iso/airootfs/usr/share/kittylinux/calamares/images"    # real pictures, also in the installer
# Editions (iso/editions/): id -> (name, who it's for, what the USB stick starts, picture, what it shows)
EDITIONS = {
    "plasma": ("KDE Plasma", "Most computers with 4 GB of memory or more", "KDE Plasma", "desktop-plasma", "The KDE Plasma desktop"),
    "xfce": ("Xfce", "Older computers, or 2 to 4 GB of memory", "Xfce", "desktop-xfce", "The Xfce desktop"),
    "text": ("Text", "People who like a terminal, and very small USB sticks", "None: a root terminal", "desktop-ssh-server", "A terminal on KittyLinux"),
    "nvidia": ("NVIDIA", "GeForce GTX 16, RTX 20 and newer", "KDE Plasma, with NVIDIA's driver", "desktop-plasma", "The KDE Plasma desktop"),
    "amd": ("AMD", "Radeon graphics cards and Ryzen processors with graphics", "KDE Plasma", "desktop-plasma", "The KDE Plasma desktop"),
    "deck": ("Deck", "Steam Deck and other handhelds", "KDE Plasma. Installed: Steam's Gaming Mode", "desktop-plasma", "The KDE Plasma desktop"),
    "cinema": ("Cinema", "A PC under the TV", "KDE Plasma. Installed: Kodi", "session-cinema", "Kodi's main menu"),
    "server": ("Server", "Servers without a screen", "A root terminal. Installed: SSH, no desktop", "desktop-ssh-server", "A terminal on a KittyLinux server"),
}
DESKTOPS = [("plasma", "KDE Plasma"), ("xfce", "Xfce"), ("gnome", "GNOME"), ("hyprland", "Hyprland"), ("sway", "Sway"), ("i3", "i3")]

DOCS_DIR = ROOT / "docs"
# docs/<file>.md -> page on the site, in sidebar order. SPEC.md stays on GitHub (too long for a page).
DOCS = [("README.md", "docs.html", "Overview"),
        ("install.md", "docs-install.html", "Installing"),
        ("editions.md", "docs-editions.html", "Which version"),
        ("testing.md", "docs-testing.html", "Test it on your PC"),
        ("advanced-install.md", "docs-advanced-install.html", "Advanced install"),
        ("after-install.md", "docs-after-install.html", "After installing"),
        ("gaming.md", "docs-gaming.html", "Gaming"),
        ("updating.md", "docs-updating.html", "Updating"),
        ("kpm.md", "docs-kpm.html", "Installing apps (kpm)"),
        ("tools.md", "docs-tools.html", "KittyLinux tools"),
        ("system.md", "docs-system.html", "How it's set up"),
        ("kernel.md", "docs-kernel.html", "The kernel"),
        ("repository.md", "docs-repository.html", "Package repository"),
        ("restore.md", "docs-restore.html", "Undo a bad update"),
        ("troubleshooting.md", "docs-troubleshooting.html", "Troubleshooting"),
        ("faq.md", "docs-faq.html", "FAQ"),
        ("building.md", "docs-building.html", "Building KittyLinux"),
        ("signing.md", "docs-signing.html", "Signing")]


# ---------------------------------------------------------------- small Markdown subset

def inline(text):
    """Escapes text, then applies `code`, **bold**, *italic* and [links](url)."""
    codes = []

    def keep(m):
        codes.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"\x00{len(codes) - 1}\x00"

    s = re.sub(r"`([^`]+)`", keep, text)          # code first, so ** inside it stays literal
    s = html.escape(s, quote=False)
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)",
               lambda m: f'<a href="{html.escape(m.group(2))}">{m.group(1)}</a>', s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![*\w])\*(?=\S)([^*]+?)(?<=\S)\*(?![*\w])", r"<em>\1</em>", s)
    return re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], s)


def slug(text):
    """GitHub-style heading anchor: '4. Connect to the internet' -> '4-connect-to-the-internet'."""
    text = re.sub(r"<[^>]+>", "", text)
    return re.sub(r"[^\w\- ]", "", text.lower()).strip().replace(" ", "-")


def table(rows):
    def cells(line):
        line = line.strip().strip("|")
        return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line)]
    head, body = cells(rows[0]), [cells(r) for r in rows[2:]]
    out = "<thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr></thead><tbody>"
    out += "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in body)
    return f'<div class="table"><table>{out}</tbody></table></div>'


def markdown(text, docs=False):
    """A small Markdown subset: paragraphs, - and 1. lists, ``` code blocks, headings,
    and (for docs) tables and > note boxes. News uses '## ' for its small headings."""
    blocks, lines, i = [], text.strip("\n").split("\n"), 0
    starts = ("- ", "```", "#", "|", ">")
    numbered = re.compile(r"^(\d+)\. ")
    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            code = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                code.append(lines[i])
                i += 1
            blocks.append(f"<pre><code>{html.escape(chr(10).join(code))}</code></pre>")
            i += 1
        elif docs and (m := re.match(r"^(#{1,3}) (.*)", line)):
            level, title = len(m.group(1)), inline(m.group(2))
            if level == 1:
                blocks.append(f"<h1>{title}</h1>")
            else:
                anchor = slug(title)
                blocks.append(f'<h{level} id="{anchor}">{title}<a class="anchor" href="#{anchor}" '
                              f'aria-label="Link to this section">#</a></h{level}>')
            i += 1
        elif line.startswith("## "):
            blocks.append(f"<h3>{inline(line[3:])}</h3>")
            i += 1
        elif docs and line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(lines[i])
                i += 1
            blocks.append(table(rows))
        elif docs and line.startswith(">"):
            quoted = []
            while i < len(lines) and lines[i].startswith(">"):
                quoted.append(re.sub(r"^> ?", "", lines[i]))
                i += 1
            blocks.append(f'<div class="note">{markdown(chr(10).join(quoted), docs)}</div>')
        elif line.startswith("- ") or numbered.match(line):
            ordered = not line.startswith("- ")
            first = int(numbered.match(line).group(1)) if ordered else 1
            items = []
            while i < len(lines) and (lines[i].startswith(("- ", "  ")) or numbered.match(lines[i])):
                m = numbered.match(lines[i])
                if (lines[i].startswith("- ") and not ordered) or (m and ordered):
                    items.append(lines[i][m.end():] if m else lines[i][2:])
                elif lines[i].startswith("  "):
                    items[-1] += " " + lines[i].strip()
                else:
                    break
                i += 1
            lis = "".join(f"<li>{inline(t)}</li>" for t in items)
            if ordered:
                blocks.append(f"<ol{f' start={first}' if first != 1 else ''}>{lis}</ol>")
            else:
                blocks.append(f"<ul>{lis}</ul>")
        elif not line.strip():
            i += 1
        else:
            para = []
            while (i < len(lines) and lines[i].strip() and not lines[i].startswith(starts)
                   and not numbered.match(lines[i])):
                para.append(lines[i].strip())
                i += 1
            blocks.append(f"<p>{inline(' '.join(para))}</p>")
    return "\n".join(blocks)


# ---------------------------------------------------------------- data

def read_news():
    """news/YYYY-MM-DD-slug.md with front matter: title, date, tags (comma separated)."""
    items = []
    for path in sorted(NEWS.glob("*.md")):
        if path.name.lower() == "readme.md":
            continue
        text = path.read_text(encoding="utf-8")
        m = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
        if not m:
            raise SystemExit(f"{path}: missing front matter (--- title/date/tags ---)")
        meta = dict(re.findall(r"^(\w+):\s*(.*)$", m.group(1), re.M))
        for key in ("title", "date"):
            if not meta.get(key):
                raise SystemExit(f"{path}: front matter needs '{key}'")
        date = datetime.strptime(meta["date"].strip(), "%Y-%m-%d").replace(hour=12, tzinfo=timezone.utc)
        tags = [t.strip() for t in meta.get("tags", "").strip("[] ").split(",") if t.strip()]
        slug = path.stem
        items.append({
            "title": meta["title"].strip().strip('"'),
            "date": date,
            "tags": tags,
            "manual": "manual-action" in tags,
            "slug": slug,
            "link": f"{BASE_URL}/news.html#{slug}",
            "html": markdown(m.group(2)),
        })
    return sorted(items, key=lambda n: n["date"], reverse=True)


def latest_release(offline):
    """Newest ISO from the GitHub API: tag, date, ISO name, size, SHA-256 and links."""
    if offline:
        return None
    req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/releases/latest",
                                 headers={"Accept": "application/vnd.github+json",
                                          "User-Agent": "kittylinux-website-build"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            rel = json.load(r)
    except Exception as e:  # no network, no release yet, rate limit: fall back to the Releases page
        print("note: no release info:", e)
        return None
    iso = next((a for a in rel.get("assets", []) if a["name"].endswith(".iso")), None)
    if not iso:
        return None
    sums = next((a for a in rel["assets"] if a["name"] == iso["name"] + ".sha256"), None)
    sig = next((a for a in rel["assets"] if a["name"] == iso["name"] + ".sig"), None)
    digest = (iso.get("digest") or "")
    return {
        "name": rel.get("name") or rel["tag_name"],
        "tag": rel["tag_name"],
        "url": rel["html_url"],
        "date": rel["published_at"][:10],
        "iso": iso["name"],
        "iso_url": iso["browser_download_url"],
        "size": iso["size"],
        "sha256": digest.split(":", 1)[1] if digest.startswith("sha256:") else "",
        "sums_url": sums["browser_download_url"] if sums else "",
        "sig_url": sig["browser_download_url"] if sig else "",
    }


def downloads():
    """website/downloads.json: the ISOs on the Internet Archive (ci/release-info.sh writes it). KittyUSB
    reads the same file from the website. No editions in it: nothing of the new kind is released yet."""
    data = json.loads((SITE / "downloads.json").read_text(encoding="utf-8"))
    return data, {e["id"]: e for e in data["editions"]}


def our_packages():
    """Name and version of KittyLinux's own packages, from their PKGBUILDs."""
    rows = []
    for path in sorted((ROOT / "packages").glob("*/PKGBUILD")):
        # PKGBUILDs are shell scripts, and some compute their version
        out = subprocess.run(["bash", "-c", 'source "$1" 2>/dev/null; echo "$pkgver-$pkgrel"', "_", str(path)],
                             capture_output=True, text=True, check=False).stdout.strip()
        rows.append((path.parent.name, out))
    return rows


def description(package):
    text = (ROOT / "packages" / package / "PKGBUILD").read_text(encoding="utf-8")
    return re.search(r"^pkgdesc=[\"'](.*)[\"']$", text, re.M).group(1)


def page(name, title, body, description="A free operating system for games and everyday use, built on Arch Linux.", wide=False, script=""):
    section = "docs.html" if name.startswith("docs") else "apps.html" if name in ("kpm.html", "publish.html", "app.html", "developer.html") else name
    nav = "".join(
        f'<a href="{href}"{" aria-current=page" if href == section else ""}>{label}</a>' for href, label in NAV)
    full_title = "KittyLinux" if name == "index.html" else f"{title} · KittyLinux"
    if not wide:
        body = f'<div class="page">\n{body}\n</div>'
    # The cat and the penguin from the installer's waiting screen run along the footer
    cat = html.escape(" /\\_/\\\n( o.o )___\n > ^ <___)~\n  || ||")
    tux = html.escape("   .--.\n  |o_o |\n  /|:_/|\\\n   ^^ ^^")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(full_title)}</title>
<meta name="description" content="{html.escape(description)}">
<meta name="theme-color" content="#17151c">
<meta property="og:title" content="{html.escape(full_title)}">
<meta property="og:description" content="{html.escape(description)}">
<meta property="og:image" content="{BASE_URL}/assets/social-card.png">
<meta property="og:url" content="{BASE_URL}/{'' if name == 'index.html' else name}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/png" href="assets/favicon-32.png">
<link rel="apple-touch-icon" href="assets/apple-touch-icon.png">
<link rel="alternate" type="application/rss+xml" title="KittyLinux news" href="news.xml">
<link rel="preload" href="assets/cantarell.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="style.css">
<script>document.documentElement.className = "js"</script>
<script src="site.js" defer></script>{f'<script src="{script}" defer></script>' if script else ""}
</head>
<body>
<a class="skip" href="#main">Skip to the page</a>
<header class="top"><div class="wrap">
  <a class="brand" href="index.html"><img src="assets/favicon-32.png" alt="" width="30" height="30"><span><span class="kitty">Kitty</span><span class="linux">Linux</span></span></a>
  <button class="menu" type="button" aria-expanded="false">Menu</button>
  <nav>{nav}<a class="get" href="choose.html"{" aria-current=page" if name == "download.html" else ""}>Download</a></nav>
</div></header>
<main id="main">
{body}
</main>
<div class="run" aria-hidden="true"><pre class="plain">{tux}</pre><pre class="plain">{cat}</pre></div>
<footer class="foot"><div class="wrap"><div>
  <section><h2>Get it</h2><ul><li><a href="choose.html">Which version?</a></li><li><a href="download.html">Download</a></li><li><a href="docs-install.html">Install guide</a></li><li><a href="kittyusb.html">KittyUSB</a></li></ul></section>
  <section><h2>Use it</h2><ul><li><a href="docs-after-install.html">After installing</a></li><li><a href="docs-updating.html">Updating</a></li><li><a href="apps.html">Apps</a></li><li><a href="kpm.html">kpm</a></li><li><a href="docs-gaming.html">Games</a></li><li><a href="docs-tools.html">Tools</a></li><li><a href="docs-faq.html">Questions</a></li></ul></section>
  <section><h2>Fix it</h2><ul><li><a href="docs-troubleshooting.html">Troubleshooting</a></li><li><a href="download.html#repair">Repair script</a></li><li><a href="{GITHUB}/discussions">Ask for help</a></li><li><a href="{GITHUB}/issues">Report a bug</a></li></ul></section>
  <section><h2>Make it</h2><ul><li><a href="{GITHUB}">Source code</a></li><li><a href="publish.html">Publish your app</a></li>{f'<li><a href="{store_api()}">Developer login</a></li>' if store_api() else ""}<li><a href="docs-building.html">Build an ISO</a></li><li><a href="docs-kernel.html">The kernel</a></li><li><a href="docs-repository.html">Packages</a></li><li><a href="credits.html">Credits</a></li><li><a href="news.xml">News feed (RSS)</a></li></ul></section>
  </div>
  <p>KittyLinux is free software (<a href="{GITHUB}/blob/main/LICENSE">GPL-3.0-or-later</a>), artwork CC BY-SA 4.0. It isn't made or endorsed by Arch Linux, CachyOS, Valve, Kodi or Roblox.</p>
</div></footer>
</body>
</html>
"""


def human_size(n):
    return f"{n / 1024**3:.1f} GB" if n >= 1024**3 else f"{n / 1024**2:.0f} MB"


def download_button(rel, new):
    """The main button: the standard ISO from downloads.json, or the newest release on GitHub."""
    data, editions = new
    if editions:
        # First the questions, so people get the ISO that fits their computer
        return (f'<a class="btn primary" href="choose.html">Download {data["version"]}</a><a class="btn" href="download.html">All downloads</a>',
                'For 64-bit PCs. Six short questions find the right version for your computer.')
    if rel:
        return (f'<a class="btn primary" href="{rel["iso_url"]}">Download {html.escape(rel["tag"].removeprefix("iso-"))}</a><a class="btn" href="choose.html">Which version?</a>',
                f'{human_size(rel["size"])}, for 64-bit PCs. <a href="download.html">Check and install it</a>')
    return (f'<a class="btn primary" href="{RELEASES}">Download</a><a class="btn" href="choose.html">Which version?</a>', 'For 64-bit PCs.')


ICONS = {
    "pad": '<path class="d" d="M14 16h20c6 0 9 5 10 12 1 6-1 9-4 9-4 0-6-7-9-7H17c-3 0-5 7-9 7-3 0-5-3-4-9 1-7 4-12 10-12z"/><path d="M16 20v7M12.500 23.500h7M31 21v.1M35 25v.1"/>',
    "undo": '<path class="d" d="M10 24a14 14 0 1 0 5-10.700"/><path d="M16 5l-2 9 9 1M24 16v9l6 4"/>',
    "chip": '<path class="d" d="M13 13h22v22H13z"/><path d="M19 19h10v10H19zM18 13V7M24 13V7M30 13V7M18 41v-6M24 41v-6M30 41v-6M13 18H7M13 24H7M13 30H7M41 18h-6M41 24h-6M41 30h-6"/>',
    "laptop": '<path class="d" d="M11 11h26v19H11z"/><path d="M5 36h38l-3-6H8z"/>',
    "lock": '<path class="d" d="M12 21h24v18H12z"/><path d="M17 21v-6a7 7 0 0 1 14 0v6M24 28v5"/>',
    "box": '<path class="d" d="M24 6l16 8v19l-16 9-16-9V14z"/><path d="M8 14l16 9 16-9M24 23v19"/>',
}


def index_page(rel, news, new):
    data, editions = new
    buttons, hint = download_button(rel, new)
    # The first picture loads at once, the others when they are shown
    pics = "".join(f'<img {"class=on src" if i == 0 else "loading=lazy data-src"}="assets/shots/desktop-{d}.jpg" alt="{n} on KittyLinux" width="1280" height="720">' for i, (d, n) in enumerate(DESKTOPS))
    tabs = "".join(f'<button type="button" role="tab" aria-selected="{"true" if i == 0 else "false"}">{n}</button>' for i, (_, n) in enumerate(DESKTOPS))
    tiles = "".join(f'<a class="tile in-view" href="{url}"><svg viewBox="0 0 48 48" aria-hidden="true">{ICONS[icon]}</svg><h3>{title}</h3><p>{text}</p></a>' for icon, title, text, url in [
        ("pad", "Games", "One button in the Welcome app installs Steam, Heroic, Lutris, Wine and MangoHud. Roblox runs through Sober.", "docs-gaming.html"),
        ("undo", "Updates you can undo", "<code>kitty-update</code> saves a snapshot first. If something breaks, start yesterday's system from the boot menu.", "docs-after-install.html"),
        ("chip", "The right driver", "The installer finds your graphics card and installs its driver: AMD, Intel or NVIDIA.", "docs-tools.html#khwd"),
        ("laptop", "Old computers too", "The Xfce version runs on a 2010 MacBook Air with 2 GB of memory.", "choose.html"),
        ("lock", "Yours alone", "The firewall is on, the disk can be encrypted, and nothing is sent home. There is no account to make.", "docs-system.html"),
        ("box", "Always current", "Built on Arch Linux, so new versions of your programs arrive within days. You install once.", "docs-kernel.html"),
    ])
    rows = "".join(f'<li><time datetime="{n["date"]:%Y-%m-%d}">{n["date"]:%d %b %Y}</time><a href="news.html#{n["slug"]}">{html.escape(n["title"])}</a></li>' for n in news[:5])
    packages = "".join(f'<tr><td><a href="{GITHUB}/tree/main/packages/{n}">{n}</a></td><td class="num">{v}</td></tr>' for n, v in our_packages() if n not in ("kittylinux-keyring", "kittylinux-mirrorlist", "kittylinux-firefox-defaults", "kittylinux-gaming-meta"))
    term = """<span class="p">~&gt; </span>kitty-update
<span class="p">==&gt;</span> Checking the news
No unread news.
<span class="p">==&gt;</span> Taking a snapshot before the update
<span class="p">==&gt;</span> Updating the signing keys
<span class="p">==&gt;</span> Updating packages
:: Starting full system upgrade...
upgrading linux-kitty...
upgrading mesa...
upgrading kittylinux-tools...
<span class="p">==&gt;</span> Updating Flatpaks

<span class="p">==&gt;</span> Done
  Snapshot:   <span class="g">taken</span>
  Flatpaks:   updated
  KittyLinux: <span class="c">a003 -&gt; b001</span>
  <span class="c">Reboot needed:</span> the kernel was updated"""
    body = f"""
<section class="hero"><div class="wrap">
  <div>
    <h1>Your computer, ready to play.</h1>
    <p class="lead">KittyLinux is a free operating system for games and everyday use. It sets up your graphics card,
       saves a snapshot before every update, and runs on a new gaming PC as well as a laptop from 2010.</p>
    <div class="cta">{buttons}</div>
    <p class="hint">{hint}</p>
  </div>
  <div class="computer">
    <img class="peek" src="assets/logo.png" alt="The KittyLinux mascot: a black kitty hugging Tux" width="391" height="440">
    <div class="screen">{pics}</div><div class="stand"></div>
    <div class="tabs" role="tablist" aria-label="Desktops">{tabs}</div>
  </div>
</div><div class="curve"></div></section>

<section style="padding-top:20px"><div class="wrap"><div class="jump">
  <a href="choose.html"><b>Find your version</b><span>Six questions about your computer</span></a>
  <a href="docs-install.html"><b>Install it</b><span>USB stick, disk, first login: 20 to 40 minutes</span></a>
  <a href="docs-updating.html"><b>Update</b><span>One command, and a script that repairs old installs</span></a>
</div></div></section>

<section><div class="wrap"><div class="tiles">{tiles}</div></div></section>

<section class="band"><div class="wrap split">
  <div><h2>One command updates everything</h2>
    <p class="lead">News first, then a snapshot, then your packages and Flatpak apps. It stops when an update needs you to do something.</p>
    <p><a href="docs-tools.html#kitty-update">What each step does</a></p></div>
  <div class="term"><header><span>kitty</span><button type="button">Play again</button></header><pre class="plain">{term}</pre></div>
</div></section>

<section class="band" style="padding-top:0"><div class="wrap split">
  <figure class="boot"><img src="assets/shots/boot-limine.jpg" alt="The Limine boot menu with KittyLinux and a Snapshots entry" width="1280" height="720" loading="lazy"></figure>
  <div><h2>A bad day? Start an earlier one</h2>
    <p class="lead">Open <b>Snapshots</b> in the boot menu and pick a time when all was well. Your own files stay as they are.</p>
    <p><a href="docs-troubleshooting.html#undo-a-bad-update">How to go back</a></p></div>
</div></section>

<section><div class="wrap cols">
  <div><h2>News</h2><ul class="rows">{rows}</ul><p><a href="news.html">All news</a></p></div>
  <div><h2>Our packages</h2><table><tbody>{packages}</tbody></table><p><a href="docs-repository.html">How they are built and signed</a></p></div>
</div></section>
"""
    return page("index.html", "Home", body, wide=True)


def edition_rows(new):
    data, editions = new
    rows = []
    for key, (name, who, desktop, _, _) in EDITIONS.items():
        e = editions.get(key)
        if e:
            get = f'<a href="{e["url"]}">Download</a> ({human_size(e["size"])})' + (f'<br><a href="{e["torrent"]}">Torrent</a>' if e.get("torrent") else "") + (f' · <a href="{e["sig"]}">Signature</a>' if e.get("sig") else "")
        else:
            get = f'<span class="state">Coming with {data["next"]}</span>'
        rows.append(f"<tr><td><b>{name}</b></td><td>{who}</td><td>{desktop}</td><td>{get}</td></tr>")
    return ('<div class="scroll"><table><thead><tr><th>Version</th><th>For</th><th>Starts with</th><th>Get it</th></tr></thead><tbody>'
            + "".join(rows) + "</tbody></table></div>")


def choose_page(rel, new):
    data, editions = new
    info = {k: {"name": n, "picture": f"assets/shots/{pic}.jpg", "alt": alt,
                **({"url": editions[k]["url"], "torrent": editions[k].get("torrent", ""), "size": human_size(editions[k]["size"])} if k in editions else {})}
            for k, (n, _, _, pic, alt) in EDITIONS.items()}

    def options(name, items, chosen):
        return '<div class="opts">' + "".join(
            f'<label><input type="radio" name="{name}" value="{v}"{" checked" if v == chosen else ""}><span>{t}</span></label>' for v, t in items) + "</div>"
    fallback = {"url": rel["iso_url"], "size": human_size(rel["size"]), "name": rel["tag"].removeprefix("iso-")} if rel else None
    body = f"""
<h1>Which version is for you?</h1>
<p class="lead">Answer what you know. The recommendation changes as you go, and nothing you enter leaves this page.</p>
<div class="quiz">
<form id="quiz" onsubmit="return false">
  <p><button class="btn" id="detect" type="button" hidden>Fill in what my browser knows</button> <span class="hint" id="found" role="status"></span></p>
  <fieldset><legend>What is it for?</legend>{options("kind", [("pc", "Desktop or laptop"), ("deck", "Steam Deck or handheld"), ("tv", "PC under the TV"), ("server", "Server")], "pc")}</fieldset>
  <fieldset><legend>Which processor?</legend>{options("cpu", [("new", "Intel or AMD, 2013 or newer"), ("old", "Intel or AMD, older"), ("arm", "Apple M1 or newer, or another ARM chip")], "new")}
    <details><summary>Where do I see this?</summary><p>Windows: <b>Settings → System → About</b> shows the processor, its speed in GHz and the memory (RAM). On a Mac: <b>Apple menu → About This Mac</b>. On Linux: run <code>lscpu</code> and <code>free -h</code>.</p></details></fieldset>
  <fieldset data-hide="server deck"><legend>How fast is it?</legend><div class="slide"><input type="range" id="ghz" name="ghz" min="1" max="5" step="0.1" value="2.8" aria-label="Processor speed in GHz"><output for="ghz">2.8 GHz</output></div>
    <div class="slide"><input type="range" id="cores" name="cores" min="1" max="16" step="1" value="4" aria-label="Processor cores"><output for="cores">4 cores</output></div></fieldset>
  <fieldset><legend>How much memory (RAM)?</legend>{options("ram", [("1", "Less than 2 GB"), ("2", "2 GB"), ("3", "3 GB"), ("4", "4 GB"), ("8", "8 GB"), ("16", "16 GB or more")], "8")}</fieldset>
  <fieldset data-hide="server deck"><legend>Which graphics?</legend>{options("gpu", [("intel", "Intel"), ("amd", "AMD Radeon"), ("nvidia", "NVIDIA GTX 16, RTX or newer"), ("nvidia-old", "Older NVIDIA"), ("unknown", "I don't know")], "unknown")}</fieldset>
  <fieldset data-hide="server deck tv"><legend>Will you play games?</legend>{options("games", [("yes", "Yes"), ("no", "Not really")], "yes")}</fieldset>
</form>
<aside class="answer" aria-live="polite" hidden><div class="pic"><img src="assets/shots/desktop-plasma.jpg" alt="" width="1280" height="720"></div>
  <div class="in"><h2></h2><ul></ul><div class="cta"></div><p class="hint"></p></div></aside>
</div>
<p class="notice"><b>Downloaded it?</b> Next: <a href="download.html#check">check the file, make a USB stick and install</a>.</p>
<section><h2>All versions</h2>
<p>They are the same system. What differs is what the USB stick starts and which drivers it brings. <b>Every one of them installs KDE Plasma, GNOME, Xfce, Hyprland, Sway, i3 or a plain SSH server.</b></p>
{edition_rows(new)}
<p><a href="docs-editions.html">What is different in each version</a></p></section>
<script type="application/json" id="editions">{json.dumps({"next": data["next"], "fallback": fallback, "editions": info}).replace("<", chr(92) + "u003c")}</script>
"""
    return page("choose.html", "Which version?", body, "Answer a few questions about your computer and find the KittyLinux version that fits it.")


def download_page(rel, new):
    data, editions = new
    old = ""
    if editions:
        whole = [f'<a href="{e["github"][0]}">{html.escape(e["name"])}</a>' for e in editions.values() if len(e.get("github", [])) == 1]
        split = [e["name"] for e in editions.values() if len(e.get("github", [])) > 1]
        backup = ("If the Internet Archive is down, there are copies on GitHub: " + ", ".join(whole) + "."
                  + (f' {" and ".join(split)} {"is" if len(split) == 1 else "are"} there in parts, which <a href="kittyusb.html">KittyUSB</a> puts together by itself.' if split else "")) if whole else ""
        iso = (editions.get("plasma") or next(iter(editions.values())))["iso"]
        sums = "".join(f'{e["sha256"]}  {e["iso"]}\n' for e in editions.values())
        top = f"""<p class="lead">KittyLinux {data["version"]}, {data["date"]}. For 64-bit Intel and AMD computers. Not sure? <a href="choose.html">Find your version</a>.</p>
{edition_rows(new)}
<p><b>Download from this page or from our <a href="https://archive.org/search?query=kittylinux">Internet Archive</a> pages only.</b> {backup}</p>
<div class="notice"><b>Tip: is the download slow? Use the torrent.</b> Archive.org can be slow at times. The torrent gets faster when more people have the file, because it comes from all of them. Open it with a program like <a href="https://www.qbittorrent.org">qBittorrent</a>, and leave it open afterwards to help others.</div>
<details><summary>SHA-256 checksums</summary><pre class="hash">{sums}</pre></details>"""
    elif rel:
        iso = rel["iso"]
        top = f"""<p class="lead">For 64-bit Intel and AMD computers.</p>
<div class="release">
  <h2>{html.escape(rel["name"])}</h2>
  <p class="meta">{rel["date"]} · {human_size(rel["size"])} · <a href="{rel["url"]}">What's in it</a></p>
  <div class="cta"><a class="btn primary" href="{rel["iso_url"]}">Download the ISO</a></div>
  <ul class="files">
    {f'<li><a href="{rel["sums_url"]}">Checksum</a> (.sha256)</li>' if rel["sums_url"] else ""}
    {f'<li><a href="{rel["sig_url"]}">Signature</a> (.sig)</li>' if rel["sig_url"] else ""}
  </ul>
  {f'<p class="label">SHA-256</p><pre class="hash">{rel["sha256"]}</pre>' if rel["sha256"] else ""}
</div>"""
    else:
        iso = "kittylinux-b002-plasma-x86_64.iso"
        top = f'<div class="release"><p>Get the newest ISO and its checksum from the <a href="{RELEASES}">Releases page</a>.</p></div>'
    if not editions:
        old = f"""<section><h2>Coming with {data["next"]}: a version for each kind of computer</h2>
<p>The same system, with another live desktop, driver or start screen. Until then, the ISO above does it all: it starts Xfce or Plasma and installs any desktop.</p>
{edition_rows(new)}</section>"""
    body = f"""
<h1>Download KittyLinux</h1>
{top}
<div class="notice"><b>KittyLinux is new.</b> It has been tested in virtual machines and on a few real computers. Back up your files before you install it.</div>

<section id="check"><h2>1. Check the download</h2>
<p>With the ISO and its <code>.sha256</code> file in one folder:</p>
<pre><code>sha256sum -c {html.escape(iso)}.sha256</code></pre>
<p>It must say <code>OK</code>. You can also <a href="docs-repository.html#check-an-isos-signature">check the signature</a>.</p></section>

<section><h2>2. Write it to a USB stick</h2>
<p>This erases the stick. It needs 4 GB or more.</p>
<ul>
  <li><b>Linux:</b> <a href="kittyusb.html">KittyUSB</a>, our own tool. It hides your computer's disks, so you can't erase the wrong one.</li>
  <li><b>Windows and macOS:</b> <a href="https://etcher.balena.io">balenaEtcher</a>, or <a href="https://www.ventoy.net">Ventoy</a> on Windows.</li>
</ul>
<p>Or start the ISO in VirtualBox: type <b>Arch Linux (64-bit)</b>, 4 GB of memory, a 40 GB disk, and <b>Enable EFI</b> turned on.</p></section>

<section><h2>3. Install</h2>
<ol class="steps">
  <li>Start the computer from the stick: often <kbd>F12</kbd>, <kbd>F8</kbd> or <kbd>Esc</kbd> right after you turn it on (<kbd>Option</kbd> on a Mac).</li>
  <li>Try the desktop. When you like it, open <b>Install KittyLinux</b> and answer its questions. Nothing is written until you press <b>Install Now</b>.</li>
  <li>Restart, take out the stick and log in.</li>
</ol>
<p>The <a href="docs-install.html">install guide</a> explains every question. Rather type each command yourself? There is an <a href="docs-advanced-install.html">advanced install</a>.</p></section>
{old}
<section id="repair"><h2>Already have KittyLinux?</h2>
<p>You don't need a new ISO. <code>kitty-update</code> brings you to the newest version.</p>
<p>Does the update fail, or is your install from an old release? This script finds out which release you have, repairs the keys, the repository and the clock, and updates it:</p>
<pre><code>curl -fLO {BASE_URL}/kitty-repair.sh
sudo bash kitty-repair.sh</code></pre>
<p>It takes a snapshot first and keeps your files. Add <code>--check</code> to only look. <a href="docs-tools.html#kitty-repair">What it does, step by step</a>.</p></section>

<section><h2>Build your own ISO</h2>
<p>On Arch Linux or a relative, install <code>archiso</code>, then:</p>
<pre><code>git clone {GITHUB}.git &amp;&amp; cd kittylinux
./ci/build-iso.sh</code></pre>
<p>Add a name for one version, like <code>./ci/build-iso.sh deck</code>. More in <a href="docs-building.html">Building KittyLinux</a>.</p></section>
"""
    return page("download.html", "Download", body, "Download KittyLinux, check the file, and install it.")


def kittyusb_page():
    shots = [("", "Newest KittyLinux", "KittyUSB, ready to write the newest KittyLinux to a USB stick"),
             ("-editions", "Pick a version", "KittyUSB with the list of KittyLinux versions"),
             ("-format", "Format only", "KittyUSB, ready to make an empty USB stick")]
    pics = "".join(f'<img {"class=on" if i == 0 else ""} src="assets/kittyusb{n}.png" alt="{alt}" width="460" height="566">' for i, (n, _, alt) in enumerate(shots))
    tabs = "".join(f'<button type="button" role="tab" aria-selected="{"true" if i == 0 else "false"}">{t}</button>' for i, (_, t, _) in enumerate(shots))
    body = f"""
<section class="hero"><div class="wrap">
  <div>
    <h1>Pick a stick. Press START.</h1>
    <p class="lead">KittyUSB downloads the newest KittyLinux, checks it, writes it to your USB stick and reads it back. It also writes other Linux ISOs, and formats sticks.</p>
    <div class="cta"><a class="btn primary" href="#install">Install KittyUSB</a><a class="btn" href="https://github.com/KittyLinux/kitty-usb">Source code</a></div>
    <p class="hint">For any Linux. On Windows and macOS, use <a href="https://etcher.balena.io">balenaEtcher</a>.</p>
  </div>
  <div class="computer app"><div class="window">{pics}</div><div class="tabs" role="tablist" aria-label="What KittyUSB can do">{tabs}</div></div>
</div><div class="curve"></div></section>

<section><div class="wrap split">
  <div><h2>It can't erase the wrong disk</h2>
  <p class="lead">Writing an ISO wipes a whole drive. So KittyUSB is careful where it counts.</p></div>
  <ul class="ticks">
    <li>Only USB and removable drives are in the list. The disk your computer runs from never is.</li>
    <li>You confirm the drive by its name and size before anything is erased.</li>
    <li>It looks again right before writing, in case you swapped the stick.</li>
    <li>The ISO must match its checksum, and the stick is read back afterwards.</li>
  </ul>
</div></section>

<section class="alt" id="install"><div class="wrap"><h2>Install it</h2>
<div class="cols">
  <div><h3>KittyLinux</h3><pre><code>kpm install kitty-usb</code></pre>
  <h3>Arch Linux</h3><pre><code>git clone https://github.com/KittyLinux/kitty-usb
cd kitty-usb/packaging &amp;&amp; makepkg -si</code></pre></div>
  <div><h3>Ubuntu and Debian</h3><pre><code>sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 udisks2 pipx
pipx install --system-site-packages git+https://github.com/KittyLinux/kitty-usb</code></pre>
  <h3>Fedora</h3><pre><code>sudo dnf install python3-gobject gtk4 libadwaita udisks2 pipx
pipx install --system-site-packages git+https://github.com/KittyLinux/kitty-usb</code></pre></div>
</div>
<p>The window needs Ubuntu 24.04, Debian 13, Fedora 40 or newer. Older systems can use it in a terminal.</p></div></section>

<section><div class="wrap split">
  <div><h2>Or in a terminal</h2><p class="lead">The same checks, without a window. Good for servers and scripts.</p>
  <p><a href="https://github.com/KittyLinux/kitty-usb#the-command-line">All options</a></p></div>
  <pre><code>kitty-usb --list-drives
kitty-usb --download latest --edition xfce
kitty-usb --flash kittylinux.iso --device /dev/sdX
kitty-usb --format --device /dev/sdX --fs exfat</code></pre>
</div></section>
"""
    return page("kittyusb.html", "KittyUSB", body, "KittyUSB makes a KittyLinux USB stick on any Linux: it downloads, checks, writes and verifies. It formats sticks too.", wide=True)


INSTALL_DIALOG = """<dialog id="install"><h2></h2>
  <p>On KittyLinux, or with <a href="kpm.html#get">kpm</a> installed:</p>
  <p><a class="btn primary open" href="kpm.html">Open in kpm</a></p>
  <p>Nothing happens? Run this in a terminal:</p>
  <pre class="plain"><code></code></pre>
  <p class="notice aur">Anyone can publish in the AUR, and nobody checks it. kpm shows you the recipe first: read it.</p>
  <p class="notice ours"><b>⚠ Only works on KittyLinux.</b> It doesn't install on other distros.</p>
  <form method="dialog"><button type="button" class="btn copy-command">Copy</button> <button class="btn">Close</button></form>
</dialog>
"""


def store_api():
    """The address of the store's server (store/README.md), or "" while there is none."""
    url = json.loads((SITE / "store.json").read_text(encoding="utf-8")).get("api", "")
    if url and not re.fullmatch(r"https://[a-z0-9.-]+", url):
        raise SystemExit("website/store.json: api must look like https://name.workers.dev")
    return url


def app_pages():
    """The shells for one app and one developer; apps.js fills them in."""
    wait = '<p class="lead">Loading...</p><noscript><p>This page needs JavaScript. In a terminal: <code>kpm info NAME</code></p></noscript>'
    back = '<p><a href="apps.html">All apps</a></p>'
    return (page("app.html", "App", f'{back}<div id="app" data-api="{store_api()}">{wait}</div>{INSTALL_DIALOG}', "An app for KittyLinux.", script="apps.js"),
            page("developer.html", "Developer", f'{back}<div id="developer">{wait}</div>{INSTALL_DIALOG}', "A developer in the KittyLinux app store.", script="apps.js"))


def apps_page(counts):
    def n(name):
        return f"{counts[name]:,}"
    chips = "".join(f'<label><input type="radio" name="source" value="{v}"{" checked" if v == "all" else ""}><span>{t}</span></label>' for v, t in [
        ("all", "Everywhere"), ("ours", "KittyLinux"), ("recipes", "Community"), ("arch", f"Arch ({n('arch')})"), ("aur", f"AUR ({n('aur')})"), ("flathub", f"Flathub ({n('flathub')})")])
    body = f"""
<section class="band store"><div class="wrap">
  <h1>Apps for KittyLinux</h1>
  <div id="store" hidden>
    <input type="search" id="q" placeholder="Search apps and packages" aria-label="Search apps and packages" autocomplete="off" spellcheck="false">
    <div class="opts" role="group" aria-label="Where to search">{chips}</div>
    <p class="hint" id="status" role="status"></p>
  </div>
  <noscript><p class="lead">The store searches in your browser and needs JavaScript. In a terminal: <code>kpm search NAME</code></p></noscript>
</div></section>
<section><div class="wrap">
  <p class="notice" id="only" hidden><b>⚠ These packages only work on KittyLinux.</b> They are parts of the system and don't install on other distros, like CachyOS or plain Arch. Looking for apps for any Arch distro? Choose <b>Community</b>, <b>Arch</b>, <b>AUR</b> or <b>Flathub</b>.</p>
  <ul id="results" hidden></ul>
  <div id="front"></div>
  <div class="jump two"><a href="publish.html"><b>Publish your app</b><span>Developers: put your own app in the store</span></a><a href="kpm.html"><b>What is kpm?</b><span>The tool behind the Install buttons, for KittyLinux and other Arch distros</span></a></div>
</div></section>
{INSTALL_DIALOG}"""
    return page("apps.html", "Apps", body, "Search every package for KittyLinux: our own, community recipes, Arch Linux, the AUR and Flathub.", wide=True, script="apps.js")


def publish_page():
    login = (f'<section><h2>Your numbers</h2><p>See the views and downloads of your apps, and how your requests are doing.</p>'
             f'<p><a class="btn" href="{store_api()}">Developer login</a></p></section>' if store_api() else "")
    cats = "".join(f"<option{' selected' if c == 'Other' else ''}>{c}" for c in ("Games", "Create", "Media", "Internet", "Office", "Develop", "System", "Other"))
    kinds = [("appimage", "AppImage"), ("archive", "Ready-to-run archive (.tar.gz, .zip)"), ("python", "Python source"), ("make", "Source with a Makefile")]
    opts = "".join(f'<label><input type="radio" name="kind" value="{v}"{" checked" if i == 0 else ""}><span>{t}</span></label>' for i, (v, t) in enumerate(kinds))
    body = f"""
<h1>Publish your app</h1>
<p class="lead">Fill in the form, sign in with GitHub, and send it. A robot builds your app, a person looks at it, and then everyone can run <code>kpm install your-app</code>.</p>
<ol class="flow"><li><b>Your file stays yours.</b> It's on your GitHub Releases or your website. The store only keeps the recipe that says where it is.</li>
<li><b>No new account.</b> You sign in on GitHub, on their website. We never see a password. <a href="https://github.com/signup">Make a GitHub account</a></li>
<li><b>Checked before it's in.</b> Usually a few days. You see every step in your request on GitHub.</li></ol>
<noscript><p class="notice">The form needs JavaScript. You can also <a href="https://github.com/KittyLinux/kpm-packages#share-a-recipe">write the recipe yourself</a>.</p></noscript>
<div class="quiz publish" hidden>
<form id="recipe">
  <fieldset><legend>What kind of file is it?</legend><div class="opts">{opts}</div></fieldset>
  <label>App name in the store <input name="name" required pattern="[a-z0-9][a-z0-9._+-]*" placeholder="my-app" autocomplete="off"><small>Small letters, numbers and -</small></label>
  <label>Version <input name="version" required pattern="[A-Za-z0-9._+]+" placeholder="1.0.0" autocomplete="off"></label>
  <label>What does it do? <input name="about" required maxlength="80" placeholder="One short sentence"></label>
  <label>Website <input name="site" type="url" required pattern="https://.*" placeholder="https://github.com/you/my-app"></label>
  <label>Link to the file <input name="file" type="url" required pattern="https://.*" placeholder="https://github.com/you/my-app/releases/download/v1.0.0/my-app.AppImage"><small>It must stay the same file. For a new version, make a new link.</small></label>
  <label>The same file on your computer <input name="local" type="file"><small>Only to work out its checksum here in your browser. It isn't uploaded.</small></label>
  <label>SHA-256 checksum <input name="sum" required pattern="[0-9a-f]{{64}}" placeholder="Choose the file above, or paste it" autocomplete="off" spellcheck="false"></label>
  <label data-kind="archive">The program inside the archive <input name="program" pattern="[A-Za-z0-9._+/-]+" placeholder="my-app/bin/my-app"></label>
  <label>Licence <input name="license" required list="licenses" placeholder="GPL-3.0-or-later"><datalist id="licenses"><option>GPL-3.0-or-later<option>MIT<option>Apache-2.0<option>BSD-3-Clause<option>MPL-2.0<option>LicenseRef-proprietary</datalist></label>
  <label>Packages it needs <input name="needs" pattern="[a-z0-9@._+ -]*" placeholder="gtk4 python"><small>Arch package names, with spaces. Empty is fine.</small></label>
  <label>Title in the store <input name="title" maxlength="40" placeholder="My App"></label>
  <label>Category <select name="category">{cats}</select></label>
  <label>Link to an icon <input name="icon" type="url" pattern="https://.*" placeholder="https://.../icon.png"><small>png, jpg or webp, up to 2 MB. We keep a copy.</small></label>
  <label>Links to screenshots <input name="shots" placeholder="https://.../one.png https://.../two.png"><small>Up to 5, with spaces between them</small></label>
  <label>Your GitHub name <input name="github" required pattern="[A-Za-z0-9](?:[A-Za-z0-9-]{{0,37}}[A-Za-z0-9])?" placeholder="you" autocomplete="off"><small>This links the app to your account: from then on, only you can change it.</small></label>
  <label>Your name <input name="maker" required maxlength="60" pattern="[^<>]+" placeholder="Shown in the store. It's public."></label>
  <label class="check"><input type="checkbox" required> I made this app, or its licence lets me share it. I'll keep it up to date.</label>
  <div class="cta"><button class="btn primary">Continue on GitHub</button><button class="btn" type="button" id="save">Save the recipe</button></div>
  <p class="hint" id="problem" role="status"></p>
</form>
<aside class="recipe"><h2>Your recipe</h2><pre class="plain"><code id="out"></code></pre>
<p class="hint">On GitHub: press <b>Fork this repository</b> if it asks, then <b>Propose changes</b> and <b>Create pull request</b>.</p></aside>
</div>
<section class="cols"><div><h2>Or from your terminal</h2><p>kpm has tools for developers. They do the same, and test your app on your own computer first. Get <a href="kpm.html#get">kpm</a>, then:</p></div>
<pre><code>kpm dev setup      # once
kpm dev login      # link your GitHub account
kpm dev make       # it asks, and writes the recipe
kpm dev update     # a new version of your app
kpm dev status     # requests and downloads</code></pre></section>
{login}<section><h2>Later</h2><ul>
<li><b>Your requests:</b> <a href="https://github.com/KittyLinux/kpm-packages/pulls/@me">see them on GitHub</a>. Reviewers answer there.</li>
<li><b>A new version:</b> <code>kpm dev update</code> asks for the version, tests it and sends it. Without kpm, <a href="https://github.com/KittyLinux/kpm-packages/tree/main/packages">edit your recipe on GitHub</a>.</li>
<li><b>Take it out:</b> <a href="https://github.com/KittyLinux/kpm-packages/issues/new">ask us</a>, from the account that published it.</li>
<li><b>The rules:</b> legal to share, no malware, no cracks or cheats, https links, real checksums. <a href="https://github.com/KittyLinux/kpm-packages#rules">All of them</a>.</li></ul></section>
"""
    return page("publish.html", "Publish your app", body, "Developers: put your app in the KittyLinux app store. Sign in with GitHub; no other account is needed.", script="publish.js")


def kpm_page():
    term = """<span class="p">~&gt; </span>kpm install kitty-usb

<b>kitty-usb</b> is a community recipe, reviewed on GitHub.
Its recipe is a script that runs on your computer.
Look for downloads from strange places.
Read the recipe now? [Y/n] y
Build and install kitty-usb? [Y/n] y
<span class="p">==&gt;</span> Building kitty-usb 0.1.1-1
<span class="p">==&gt;</span> Installing kitty-usb

<span class="p">~&gt; </span>kpm list
<span class="p">kpm     </span>kitty-usb 0.1.1-1"""
    body = f"""
<section class="band"><div class="wrap split">
  <div><h1>kpm finds it, wherever it is</h1>
  <p class="lead">The Kitty Package Manager searches four places at once: our signed packages, community recipes, the AUR and Flathub. One command, one way to update.</p>
  <pre class="plain"><code>kpm search music player
kpm install NAME
kpm remove NAME
kpm update</code></pre></div>
  <div class="term"><header><span>kitty</span><button type="button">Play again</button></header><pre class="plain">{term}</pre></div>
</div></section>

<section><div class="wrap"><h2>Where packages come from</h2>
<p>kpm takes the first place that has a package, from top to bottom. Choose another one with <code>--from</code>.</p>
<div class="scroll"><table><thead><tr><th>Name</th><th>What it is</th><th>Who checks it</th></tr></thead><tbody>
<tr><td><b>repo</b></td><td>KittyLinux's and Arch Linux's own packages. Ready to run, and signed.</td><td>The Arch and KittyLinux maintainers</td></tr>
<tr><td><b>kpm</b></td><td>Community apps for KittyLinux and other Arch distros. Ready-built with the kpm source, or your computer builds them.</td><td>A robot builds each one, and a person reads it before it's added</td></tr>
<tr><td><b>aur</b></td><td>The Arch User Repository: tens of thousands of recipes. Your computer builds them.</td><td><b>You do.</b> kpm shows you the recipe first, and shows what changed at every update</td></tr>
<tr><td><b>flathub</b></td><td>Apps in a sandbox. Good for closed-source apps.</td><td>Flathub</td></tr>
</tbody></table></div></div></section>

<section class="alt"><div class="wrap split">
  <div><h2>Share a recipe</h2><p class="lead">Is an app missing? Write a recipe for it, and everyone on KittyLinux can install it.</p>
  <div class="cta"><a class="btn primary" href="publish.html">Publish your app</a><a class="btn" href="https://github.com/KittyLinux/kpm-packages">Community recipes</a><a class="btn" href="docs-kpm.html">The kpm manual</a></div></div>
  <ol class="steps">
    <li><code>kpm dev login</code> links your GitHub account, and <code>kpm dev make</code> asks about your app and writes the recipe.</li>
    <li>It builds your app and installs it on your computer, so you can try it.</li>
    <li>You agree to the rules, and it sends your app. GitHub builds it in a clean system, and a maintainer reads it.</li>
    <li>It's in: <code>kpm install my-app</code> works for everyone.</li>
  </ol>
</div></section>

<section id="get"><div class="wrap"><h2>Get kpm</h2><div class="cols">
  <div><h3>KittyLinux</h3><p>You have it from b002. On an older version, it comes with the next update:</p><pre><code>kitty-update</code></pre></div>
  <div><h3>Arch, CachyOS, EndeavourOS, Manjaro and others</h3><p>This builds kpm on your computer, and asks before it changes a setting.</p>
  <pre><code>curl -fLO {BASE_URL}/install-kpm.sh
bash install-kpm.sh</code></pre><p class="hint">Later, <code>kpm update</code> updates kpm too. Remove it with <code>sudo pacman -Rs kpm</code>.</p>
</div>
</div></div></section>

<section class="alt"><div class="wrap split">
  <div><h2>Works with plain pacman too</h2><p class="lead">Turn on the kpm source, and community apps come ready-built and signed. They update with the rest of your system.</p>
  <p><a href="docs-kpm.html#with-pacman">Add it by hand, without kpm</a></p></div>
  <pre><code>kpm source add
sudo pacman -Syu kpm/kitty-usb</code></pre>
</div></section>
"""
    return page("kpm.html", "kpm", body, "kpm, the Kitty Package Manager: search, install and update from the repositories, community recipes, the AUR and Flathub.", wide=True)


def news_page(news):
    if news:
        items = "".join(f"""
<article class="news" id="{n["slug"]}">
  <p class="meta"><time datetime="{n["date"]:%Y-%m-%d}">{n["date"]:%d %B %Y}</time>
    {'<span class="tag manual">Manual action needed</span>' if n["manual"] else ""}</p>
  <h2><a href="#{n["slug"]}">{html.escape(n["title"])}</a></h2>
  {n["html"]}
</article>""" for n in news)
    else:
        items = "<p>No news yet.</p>"
    body = f"""
<h1>News</h1>
<p class="lead">Releases and important changes. On KittyLinux, <code>kitty-news</code> shows these in the terminal, and
<code>kitty-update</code> checks them before updating. Subscribe with <a href="news.xml">RSS</a>.</p>
{items}
"""
    return page("news.html", "News", body, "KittyLinux news and announcements.")


def credits_page():
    upstream = [
        ("Arch Linux", "https://archlinux.org", "the packages, archiso and pacman that KittyLinux is built on"),
        ("CachyOS", "https://cachyos.org", "performance work and ideas"),
        ("Limine", "https://limine-bootloader.org", "the bootloader"),
        ("Snapper and Btrfs", "https://github.com/openSUSE/snapper", "snapshots"),
        ("Plymouth", "https://gitlab.freedesktop.org/plymouth/plymouth", "the boot splash"),
        ("GNOME, GTK and libadwaita", "https://gnome.org", "the Welcome app's toolkit"),
        ("KDE Plasma", "https://kde.org", "the recommended desktop"),
        ("kitty, fish and fastfetch", "https://sw.kovidgoyal.net/kitty/", "the terminal, shell and system info"),
        ("Valve Proton, Wine, MangoHud, GameMode", "https://github.com/ValveSoftware/Proton", "gaming"),
        ("gamescope", "https://github.com/ValveSoftware/gamescope", "Gaming Mode in the Deck version"),
        ("Kodi", "https://kodi.tv", "Cinema Mode"),
        ("Cantarell", "https://gitlab.gnome.org/GNOME/cantarell-fonts", "this website's font (SIL Open Font License)"),
        ("Sober and VinegarHQ", "https://vinegarhq.org", "Roblox on Linux"),
        ("paru and ananicy-cpp", "https://github.com/Morganamilo/paru", "AUR helper and process tuning"),
    ]
    rows = "".join(f'<li><a href="{u}">{n}</a>: {d}</li>' for n, u, d in upstream)
    body = f"""
<h1>Credits</h1>
<p class="lead">KittyLinux stands on the shoulders of many free software projects. Thank you!</p>
<ul class="credits">{rows}</ul>
<h2>Licences</h2>
<p>KittyLinux's own code is <a href="{GITHUB}/blob/main/LICENSE">GPL-3.0-or-later</a>, and its artwork CC BY-SA 4.0.
Every package keeps its own licence; their source code is at
<a href="https://gitlab.archlinux.org/archlinux/packaging/packages">Arch Linux packaging</a> and
<a href="https://sources.archlinux.org/">sources.archlinux.org</a>.</p>
<p>The KittyLinux name and logo are reserved for the project: forks are welcome under their own name.</p>
<h2>Contribute</h2>
<p>Test it, report bugs, improve the code or the docs: see <a href="{GITHUB}/blob/main/CONTRIBUTING.md">CONTRIBUTING.md</a>.
Security problems: <a href="{GITHUB}/blob/main/SECURITY.md">report them privately</a>.</p>
"""
    return page("credits.html", "Credits", body, "The projects KittyLinux is built on.")


def doc_link(url):
    """Links in docs/*.md point at files in the repo. On the site: other docs become their pages,
    everything else in the repo goes to GitHub."""
    if re.match(r"^[a-z]+:|^#", url):
        return url
    path, _, frag = url.partition("#")
    frag = f"#{frag}" if frag else ""
    for md, html_name, _ in DOCS:
        if path == md:
            return html_name + frag
    target = os.path.normpath(os.path.join("docs", path))
    if target == "README.md" and frag:
        return GITHUB + frag
    kind = "tree" if (ROOT / target).is_dir() else "blob"
    return f"{GITHUB}/{kind}/main/{target}{frag}"


def docs_pages():
    pages = {}
    for md, html_name, label in DOCS:
        text = (DOCS_DIR / md).read_text(encoding="utf-8")
        text = re.sub(r"\]\(([^)\s]+)\)", lambda m: f"]({doc_link(m.group(1))})", text)
        title = re.search(r"^# (.+)$", text, re.M).group(1)
        first_para = next((b for b in text.split("\n\n")[1:] if b and not b.startswith(("#", ">", "|", "-", "`"))), "")
        description = re.sub(r"[`*]|\[([^\]]+)\]\([^)]+\)", lambda m: m.group(1) or "", " ".join(first_para.split()))[:200]
        side = "".join(f'<a href="{h}"{" aria-current=page" if h == html_name else ""}>{html.escape(l)}</a>'
                       for _, h, l in DOCS)
        edit = f"{GITHUB}/edit/main/docs/{md}"
        body = f"""<div class="docs">
<nav class="docs-nav" aria-label="Documentation">{side}<a href="{GITHUB}/blob/main/docs/SPEC.md">Specification ↗</a></nav>
<article class="doc">
{markdown(text, docs=True)}
<p class="edit"><a href="{edit}">Improve this page on GitHub</a></p>
</article>
</div>"""
        pages[html_name] = page(html_name, title if md != "README.md" else "Documentation", body, description)
    return pages


def not_found_page():
    body = """
<section class="lost">
  <img src="assets/logo.png" alt="" width="180" height="203">
  <div><h1>This kitty wandered off</h1>
  <p class="lead">The page isn't here. Try the <a href="index.html">home page</a> or the <a href="download.html">download</a>.</p></div>
</section>"""
    # 404.html is served for any missing path, so its links must be absolute
    return page("404.html", "Not found", body).replace('href="', 'href="/kittylinux/').replace(
        'src="', 'src="/kittylinux/').replace('href="/kittylinux/#main', 'href="#main').replace('href="/kittylinux/http', 'href="http')


def rss(news):
    items = "".join(f"""
    <item>
      <title>{html.escape(n["title"])}</title>
      <link>{n["link"]}</link>
      <guid isPermaLink="true">{n["link"]}</guid>
      <pubDate>{format_datetime(n["date"])}</pubDate>
{"".join(f"      <category>{html.escape(t)}</category>{chr(10)}" for t in n["tags"])}      <description>{html.escape(n["html"])}</description>
    </item>""" for n in news)
    built = format_datetime(news[0]["date"]) if news else format_datetime(datetime.now(timezone.utc))
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>KittyLinux news</title>
    <link>{BASE_URL}/news.html</link>
    <description>Releases and important changes in KittyLinux. Items tagged manual-action need you to do something before or after updating.</description>
    <language>en</language>
    <lastBuildDate>{built}</lastBuildDate>{items}
  </channel>
</rss>
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(ROOT / "_site"))
    ap.add_argument("--offline", action="store_true", help="don't ask GitHub for the newest release")
    args = ap.parse_args()
    out = Path(args.out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    news = read_news()
    rel = latest_release(args.offline)
    new = downloads()
    version = {n: v for n, v in our_packages()}
    ours = [[n, version[n], description(n)] for n in version if n not in ("calamares", "kpm")]
    counts = apps.write_lists(out, BASE_URL, ours, args.offline)
    pages = {
        "index.html": index_page(rel, news, new),
        "choose.html": choose_page(rel, new),
        "download.html": download_page(rel, new),
        "kittyusb.html": kittyusb_page(),
        "kpm.html": kpm_page(),
        "apps.html": apps_page(counts),
        "publish.html": publish_page(),
        "app.html": app_pages()[0],
        "developer.html": app_pages()[1],
        "news.html": news_page(news),
        "credits.html": credits_page(),
        **docs_pages(),
        "404.html": not_found_page(),
        "news.xml": rss(news),
    }
    for name, text in pages.items():
        (out / name).write_text(text, encoding="utf-8")
    shutil.copy(SITE / "style.css", out / "style.css")
    for name in ("site.js", "apps.js", "publish.js", "install-kpm.sh"):
        shutil.copy(SITE / name, out / name)
    shutil.copy(SITE / "downloads.json", out / "downloads.json")
    shutil.copytree(SITE / "assets", out / "assets", dirs_exist_ok=True)
    shutil.copytree(IMAGES, out / "assets/shots", dirs_exist_ok=True)
    shutil.copy(SITE / "assets/session-cinema.jpg", out / "assets/shots/session-cinema.jpg")
    # The repair script for older installs: the same file as in the kittylinux-tools package
    shutil.copy(ROOT / "packages/kittylinux-tools/root/usr/bin/kitty-repair", out / "kitty-repair.sh")
    (out / ".nojekyll").write_text("")          # plain files, no Jekyll processing
    print(f"built {len(pages)} pages, {len(news)} news items, release: {rel['tag'] if rel else 'none'} -> {out}")


if __name__ == "__main__":
    main()
