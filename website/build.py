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

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "website"
NEWS = ROOT / "news"
REPO = "KittyLinux/kittylinux"
GITHUB = f"https://github.com/{REPO}"
BASE_URL = "https://kittylinux.github.io/kittylinux"
RELEASES = f"{GITHUB}/releases"

NAV = [("index.html", "Home"), ("download.html", "Download"), ("docs.html", "Docs"),
       ("news.html", "News"), ("credits.html", "Credits")]

DOCS_DIR = ROOT / "docs"
# docs/<file>.md -> page on the site, in sidebar order. SPEC.md stays on GitHub (too long for a page).
DOCS = [("README.md", "docs.html", "Overview"),
        ("install.md", "docs-install.html", "Installing"),
        ("testing.md", "docs-testing.html", "Test it on your PC"),
        ("advanced-install.md", "docs-advanced-install.html", "Advanced install"),
        ("after-install.md", "docs-after-install.html", "After installing"),
        ("gaming.md", "docs-gaming.html", "Gaming"),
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


def installer_screen():
    """The installer's real waiting screen (one frame), as coloured HTML."""
    script = ROOT / "iso/airootfs/usr/local/bin/startinstallbn"
    src = script.read_text(encoding="utf-8")
    src = re.sub(r'^main "\$@"\s*$', "", src, flags=re.M)        # load functions, don't run
    tip = next((i for i, t in enumerate(re.findall(r'^\s*"(\w+)\|', src.split("TIPS=(", 1)[1].split("\n)", 1)[0], re.M))
                if t == "perf"), 0)
    frame = tip * 40 + 13      # the tip changes every 40 frames; 13 puts the cat mid-run
    shell = src + f'''
STEP_NO=4; STEP_COUNT=7
draw_screen {frame} 46 "Installing packages" "Downloading: 412 of 898 MiB"
'''
    try:
        out = subprocess.run(["bash", "-c", shell], capture_output=True, text=True, timeout=20,
                             env={"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "TERM": "dumb",
                                  "COLUMNS": "74", "LANG": "C.UTF-8"}).stdout
    except Exception as e:
        print("note: no installer screen:", e)
        return ""
    return ansi_to_html(out)


def ansi_to_html(text):
    text = re.sub(r"\x1b\[[0-9;?]*[A-Za-ln-z]", "", text)      # cursor and clear codes; keep colours (m)
    out, open_span = [], False
    for part in re.split(r"(\x1b\[[0-9;]*m)", text):
        m = re.fullmatch(r"\x1b\[([0-9;]*)m", part)
        if not m:
            out.append(html.escape(part))
            continue
        codes = m.group(1).split(";") if m.group(1) else ["0"]
        if open_span:
            out.append("</span>")
            open_span = False
        style = []
        j = 0
        while j < len(codes):
            c = codes[j]
            if c == "1":
                style.append("font-weight:700")
            elif c == "2":
                style.append("opacity:.6")
            elif c == "38" and j + 4 < len(codes) + 1 and codes[j + 1] == "2":
                style.append("color:rgb({},{},{})".format(*codes[j + 2:j + 5]))
                j += 4
            j += 1
        if style:
            out.append(f'<span style="{";".join(style)}">')
            open_span = True
    if open_span:
        out.append("</span>")
    lines = "".join(out).split("\n")
    while lines and not lines[0].strip():
        lines.pop(0)
    return "\n".join(l.rstrip() for l in lines).strip("\n")


# ---------------------------------------------------------------- pages

def page(name, title, body, description="A fast, friendly Linux for gaming, built on Arch."):
    section = "docs.html" if name.startswith("docs") else name
    nav = "".join(
        f'<a href="{href}"{" aria-current=page" if href == section else ""}>{label}</a>' for href, label in NAV)
    full_title = "KittyLinux" if name == "index.html" else f"{title} · KittyLinux"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(full_title)}</title>
<meta name="description" content="{html.escape(description)}">
<meta name="theme-color" content="#1a1a1a">
<meta property="og:title" content="{html.escape(full_title)}">
<meta property="og:description" content="{html.escape(description)}">
<meta property="og:image" content="{BASE_URL}/assets/social-card.png">
<meta property="og:url" content="{BASE_URL}/{'' if name == 'index.html' else name}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/png" href="assets/favicon-32.png">
<link rel="apple-touch-icon" href="assets/apple-touch-icon.png">
<link rel="alternate" type="application/rss+xml" title="KittyLinux news" href="news.xml">
<link rel="stylesheet" href="style.css">
</head>
<body>
<header class="top">
  <a class="brand" href="index.html"><img src="assets/favicon-32.png" alt="" width="28" height="28"><span><span class="kitty">Kitty</span><span class="linux">Linux</span></span></a>
  <nav>{nav}<a href="{GITHUB}">Source</a></nav>
</header>
<main>
{body}
</main>
<footer>
  <p>KittyLinux is free software (<a href="{GITHUB}/blob/main/LICENSE">GPL-3.0-or-later</a>). Artwork CC BY-SA 4.0.</p>
  <p>Not affiliated with or endorsed by Arch Linux, CachyOS, Valve or Roblox.
     · <a href="{GITHUB}/discussions">Help</a> · <a href="{GITHUB}/issues">Report a bug</a> · <a href="news.xml">RSS</a></p>
</footer>
</body>
</html>
"""


def human_size(n):
    return f"{n / 1024**3:.1f} GB" if n >= 1024**3 else f"{n / 1024**2:.0f} MB"


def download_button(rel, cls="btn primary"):
    if rel:
        return (f'<a class="{cls}" href="{rel["iso_url"]}">Download {html.escape(rel["name"])}</a>'
                f'<span class="hint">{human_size(rel["size"])} · x86-64 · <a href="download.html">verify &amp; install</a></span>')
    return f'<a class="{cls}" href="{RELEASES}">Download KittyLinux</a><span class="hint">x86-64 · <a href="download.html">verify &amp; install</a></span>'


def index_page(rel, news, screen):
    latest = news[0] if news else None
    news_line = (f'<a class="newsline" href="news.html#{latest["slug"]}"><b>News</b> {html.escape(latest["title"])}'
                 f' <span>{latest["date"]:%d %b %Y}</span></a>') if latest else ""
    features = [
        ("⚡", "Fast out of the box", "KittyLinux's own kernel with the BORE scheduler, compressed swap in RAM, process tuning and the newest graphics drivers. No tweaking needed."),
        ("🎮", "Ready for games", "One click installs Steam, Heroic, Lutris, Wine, Gamescope, MangoHud and GameMode. Roblox works through Sober and Vinegar."),
        ("🔒", "Secure and private", "Firewall on from the first boot, optional full-disk encryption, and no telemetry, accounts or ads."),
        ("📸", "Undo a bad update", "Btrfs with Snapper: <code>kitty-update</code> takes a snapshot before every update."),
        ("🖥️", "Your desktop", "KDE Plasma (recommended), GNOME, Xfce, Hyprland, Sway, i3, or a server with no desktop."),
        ("🐾", "Friendly tools", "A Welcome app, automatic graphics drivers (<code>kitty-hwd</code>), app bundles (<code>kitty-suite</code>) and news before updates (<code>kitty-news</code>)."),
    ]
    cards = "".join(f'<article class="card"><div class="icon" aria-hidden="true">{i}</div><h3>{t}</h3><p>{d}</p></article>'
                    for i, t, d in features)
    term = (f'''<figure class="shot terminal"><div class="bar"><i></i><i></i><i></i><span>startinstallbn</span></div>
<pre>{screen}</pre><figcaption>The installer keeps you company with a running cat, a progress bar and tips.</figcaption></figure>''') if screen else ""
    body = f"""
<section class="hero">
  <img class="logo" src="assets/logo.png" alt="The KittyLinux mascot: a black kitty hugging Tux the penguin" width="391" height="440">
  <div>
    <h1>Linux that's <span class="kitty">fast</span>, <span class="linux">friendly</span> and ready to play.</h1>
    <p class="lead">KittyLinux is a free operating system built on Arch Linux, tuned for performance and gaming,
       with a simple installer and helpful tools. Our mascot is a kitty hugging Tux.</p>
    <div class="cta">{download_button(rel)}</div>
    {news_line}
  </div>
</section>

<section class="notice">
  <strong>Prototype.</strong> KittyLinux is in its first phase: it installs and works, and it's tested in VirtualBox,
  but not on much real hardware yet. Try it in a virtual machine first, and back up before installing it on a computer.
</section>

<section>
  <h2>Why KittyLinux</h2>
  <div class="grid">{cards}</div>
</section>

<section class="shots">
  <h2>Take a look</h2>
  <div class="shots-row">
    <figure class="shot"><img src="assets/welcome-app.png" alt="The Welcome app: install app bundles, learn about KittyLinux and get help" width="720" height="820" loading="lazy">
      <figcaption>After your first login, the Welcome app installs games and apps in one click.</figcaption></figure>
    {term}
  </div>
  <figure class="shot wide"><img src="assets/wallpaper.png" alt="The KittyLinux wallpaper: the kitty and Tux on a dark background with a pink and cyan glow" width="960" height="540" loading="lazy">
    <figcaption>The KittyLinux desktop wallpaper, also on the login and lock screens.</figcaption></figure>
</section>

<section>
  <h2>Three steps</h2>
  <ol class="steps">
    <li><b>Download</b> the ISO and write it to a USB stick, or open it in a virtual machine.</li>
    <li><b>Boot it and type <code>startinstallbn</code>.</b> Pick a disk, a desktop and a password.</li>
    <li><b>Log in.</b> The Welcome app sets up games and apps. Keep it fresh with <code>kitty-update</code>.</li>
  </ol>
  <p class="center"><a class="btn" href="download.html">Download and install guide</a></p>
</section>

<section>
  <h2>Coming next</h2>
  <p>KittyLinux's own <code>linux-kitty</code> kernel and Proton-Kitty, package repositories with builds optimised for your CPU,
     booting into older snapshots, signed downloads, and new tools like KittyUSB. Follow along on
     <a href="{GITHUB}">GitHub</a> or in the <a href="news.html">news</a>.</p>
</section>
"""
    return page("index.html", "Home", body)


def download_page(rel):
    if rel:
        sha = (f'<p class="label">SHA-256</p><pre class="hash">{rel["sha256"]}</pre>' if rel["sha256"] else "")
        files = f"""
<div class="release">
  <div>
    <h2>{html.escape(rel["name"])}</h2>
    <p class="meta">Released {rel["date"]} · {human_size(rel["size"])} · x86-64 (64-bit PC) · <a href="{rel["url"]}">release notes</a></p>
  </div>
  <div class="cta">{download_button(rel)}</div>
  <ul class="files">
    <li><a href="{rel["iso_url"]}">{html.escape(rel["iso"])}</a></li>
    {f'<li><a href="{rel["sums_url"]}">{html.escape(rel["iso"])}.sha256</a> (checksum)</li>' if rel["sums_url"] else ""}
    {f'<li><a href="{rel["sig_url"]}">{html.escape(rel["iso"])}.sig</a> (GPG signature)</li>' if rel["sig_url"] else ""}
  </ul>
  {sha}
</div>"""
        iso = rel["iso"]
    else:
        files = f'<div class="release"><p>Get the newest ISO and its checksum from the <a href="{RELEASES}">Releases page</a>.</p></div>'
        iso = "kittylinux-b001-x86_64.iso"
    body = f"""
<h1>Download KittyLinux</h1>
<p class="lead">Free, forever. One ISO for installing on any 64-bit PC, or trying in a virtual machine.</p>
{files}

<section class="notice"><strong>Prototype.</strong> Tested in VirtualBox, not yet on much real hardware.
Try a virtual machine first, and back up your files before installing on a computer, especially with
<em>Install alongside</em>.</section>

<section>
<h2>What you need</h2>
<ul>
  <li>A 64-bit PC (x86-64). UEFI is best; older BIOS PCs work too.</li>
  <li>At least 4 GB of RAM (8 GB or more for gaming) and 40 GB of disk space.</li>
  <li>An internet connection during the install.</li>
  <li>A USB stick of 4 GB or more (its contents will be erased), or a virtual machine.</li>
</ul>
</section>

<section>
<h2>1. Check your download</h2>
<p>Put the ISO and its <code>.sha256</code> file in the same folder, then run:</p>
<pre><code>sha256sum -c {html.escape(iso)}.sha256</code></pre>
<p>It should print <code>{html.escape(iso)}: OK</code>. If it doesn't, download it again.
GPG-signed releases are coming; until then, only download KittyLinux from this site or our
<a href="{RELEASES}">GitHub Releases page</a>.</p>
</section>

<section>
<h2>2. Make a USB stick</h2>
<ul>
  <li><b>Any system:</b> <a href="https://www.ventoy.net">Ventoy</a> (copy the ISO onto the stick) or
      <a href="https://etcher.balena.io">balenaEtcher</a>.</li>
  <li><b>Linux, in a terminal:</b> find your stick with <code>lsblk</code>, then (replace <code>sdX</code>,
      and be sure: this erases that disk)
<pre><code>sudo dd if={html.escape(iso)} of=/dev/sdX bs=4M status=progress oflag=sync</code></pre></li>
  <li><b>Coming soon:</b> KittyUSB, our own USB maker for any Linux.</li>
</ul>
</section>

<section>
<h2>Or try it in VirtualBox</h2>
<ol>
  <li>Create a new VM: type Linux, Arch Linux (64-bit), 4 GB of RAM or more, a 40 GB disk.</li>
  <li>In <b>Settings → System</b>, turn on <b>Enable EFI</b>.</li>
  <li>In <b>Settings → Storage</b>, put the KittyLinux ISO in the optical drive, then start the VM.</li>
</ol>
</section>

<section>
<h2>3. Install</h2>
<ol>
  <li>Boot from the USB stick (often <kbd>F12</kbd>, <kbd>F8</kbd> or <kbd>Esc</kbd> at power-on) and choose
      <b>KittyLinux live/install</b>.</li>
  <li>Type <code>startinstallbn</code> and press <kbd>Enter</kbd>.</li>
  <li>Choose: erase the disk, install alongside Windows or another system, or partition by hand. Then
      encryption, your user, the kernel, the bootloader and the desktop.</li>
  <li>Check the summary, type <code>YES</code>, and wait for the cat to finish running.</li>
  <li>Reboot, remove the USB stick, and log in. The Welcome app takes it from there.</li>
</ol>
<p>Every question the installer asks is explained in the <a href="docs-install.html">install guide</a>.
Want to type each command yourself? Follow the <a href="docs-advanced-install.html">advanced (manual) install</a>.</p>
<p>Stuck? See <a href="docs-troubleshooting.html">Troubleshooting</a>, ask in <a href="{GITHUB}/discussions">Discussions</a> or <a href="{GITHUB}/issues">report a bug</a>
(the installer can save its log to a USB stick).</p>
</section>

<section id="repair">
<h2>Already have KittyLinux?</h2>
<p>You don't need a new ISO. Run <code>kitty-update</code> to get the newest version of everything.</p>
<p>Is your install from an old release, or does the update fail with errors about keys or signatures? The repair script
checks which release you have, repairs what is wrong, and updates it:</p>
<pre><code>curl -fLO {BASE_URL}/kitty-repair.sh
sudo bash kitty-repair.sh</code></pre>
<p class="center"><a class="btn" href="kitty-repair.sh" download>Download kitty-repair.sh</a></p>
<p>It takes a snapshot first and keeps your files and settings. Add <code>--check</code> to only look.
<a href="docs-tools.html#kitty-repair">What it does, step by step</a>.</p>
</section>

<section>
<h2>Build it yourself</h2>
<p>On Arch Linux or a relative: install <code>archiso</code>, then</p>
<pre><code>git clone {GITHUB}.git &amp;&amp; cd kittylinux
./ci/build-iso.sh</code></pre>
<p>The ISO lands in <code>out/</code>. See <a href="docs-building.html">Building KittyLinux</a>.</p>
</section>
"""
    return page("download.html", "Download", body, "Download KittyLinux, check the file, and install it.")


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
<section class="hero small">
  <img class="logo" src="assets/logo.png" alt="" width="196" height="220">
  <div><h1>404: this kitty wandered off</h1>
  <p class="lead">The page isn't here. Try the <a href="index.html">home page</a> or the <a href="download.html">download</a>.</p></div>
</section>"""
    # 404.html is served for any missing path, so its links must be absolute
    return page("404.html", "Not found", body).replace('href="', 'href="/kittylinux/').replace(
        'src="assets/', 'src="/kittylinux/assets/').replace('href="/kittylinux/http', 'href="http')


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
    pages = {
        "index.html": index_page(rel, news, installer_screen()),
        "download.html": download_page(rel),
        "news.html": news_page(news),
        "credits.html": credits_page(),
        **docs_pages(),
        "404.html": not_found_page(),
        "news.xml": rss(news),
    }
    for name, text in pages.items():
        (out / name).write_text(text, encoding="utf-8")
    shutil.copy(SITE / "style.css", out / "style.css")
    shutil.copytree(SITE / "assets", out / "assets")
    # The repair script for older installs: the same file as in the kittylinux-tools package
    shutil.copy(ROOT / "packages/kittylinux-tools/root/usr/bin/kitty-repair", out / "kitty-repair.sh")
    (out / ".nojekyll").write_text("")          # plain files, no Jekyll processing
    print(f"built {len(pages)} pages, {len(news)} news items, release: {rel['tag'] if rel else 'none'} -> {out}")


if __name__ == "__main__":
    main()
