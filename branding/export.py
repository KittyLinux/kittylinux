#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 KittyLinux contributors
#
# Builds every KittyLinux image from branding/logo-source.jpg (spec section 8).
# Run from the repo root after changing the logo:   python3 branding/export.py
# Needs: python-pillow, python-numpy, and the DejaVu Sans Bold font (ttf-dejavu).

from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "branding" / "logo-source.jpg"
AIR = ROOT / "packages" / "kittylinux-branding" / "root"   # installed by the kittylinux-branding package
FONT = "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"

BG = (26, 26, 26)            # #1A1A1A brand background
MAGENTA = (255, 95, 175)     # #FF5FAF
CYAN = (62, 198, 224)        # #3EC6E0
SOURCE_BG = np.array([30, 30, 35])   # background colour of the source artwork


def cut_out(img):
    """Removes the flat background around the artwork (flood fill from the edges)."""
    a = np.asarray(img.convert("RGB")).astype(int)
    h, w, _ = a.shape
    dist = np.sqrt(((a - SOURCE_BG) ** 2).sum(axis=2))
    bg = np.zeros((h, w), bool)
    queue = deque()
    for x in range(w):
        queue.extend([(0, x), (h - 1, x)])
    for y in range(h):
        queue.extend([(y, 0), (y, w - 1)])
    while queue:
        y, x = queue.popleft()
        if bg[y, x] or dist[y, x] > 16:
            continue
        bg[y, x] = True
        if y > 0: queue.append((y - 1, x))
        if y < h - 1: queue.append((y + 1, x))
        if x > 0: queue.append((y, x - 1))
        if x < w - 1: queue.append((y, x + 1))
    alpha = Image.fromarray(np.where(bg, 0, 255).astype("uint8"))
    alpha = alpha.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.2))
    out = img.convert("RGB").copy()
    out.putalpha(alpha)
    return out.crop(alpha.getbbox())


def fit(img, size):
    """Scales img (up or down) to fit in a size x size square, keeping its shape."""
    scale = size / max(img.width, img.height)
    return img.resize((max(1, round(img.width * scale)), max(1, round(img.height * scale))), Image.LANCZOS)


def centered(canvas, img, cy=None):
    x = (canvas.width - img.width) // 2
    y = (canvas.height - img.height) // 2 if cy is None else cy - img.height // 2
    canvas.paste(img, (x, y), img)


def glow_background(w, h):
    """Charcoal background with a soft magenta/cyan glow behind the centre."""
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = w / 2, h / 2
    r = np.sqrt(((xx - cx) / (w * 0.42)) ** 2 + ((yy - cy) / (h * 0.55)) ** 2)
    glow = np.clip(1 - r, 0, 1) ** 2
    t = np.clip((xx - cx) / (w * 0.5) * 0.5 + 0.5, 0, 1)   # 0 = left (magenta) .. 1 = right (cyan)
    t = t * t * (3 - 2 * t)                                  # smooth blend, no seam
    base = np.array(BG, float)
    mag = np.array(MAGENTA, float)
    cya = np.array(CYAN, float)
    tint = mag * (1 - t[..., None]) + cya * t[..., None]
    rgb = base + (tint - base) * (glow[..., None] * 0.16)
    return Image.fromarray(rgb.clip(0, 255).astype("uint8"))


def wordmark(draw, cx, y, size):
    font = ImageFont.truetype(FONT, size)
    w1 = draw.textlength("Kitty", font=font)
    w2 = draw.textlength("Linux", font=font)
    x = cx - (w1 + w2) / 2
    draw.text((x, y), "Kitty", font=font, fill=MAGENTA)
    draw.text((x + w1, y), "Linux", font=font, fill=CYAN)


def wallpaper(logo, w, h, text=True):
    img = glow_background(w, h).convert("RGBA")
    art = fit(logo, int(h * 0.52))
    centered(img, art, cy=int(h * (0.44 if text else 0.5)))
    if text:
        wordmark(ImageDraw.Draw(img), w / 2, int(h * 0.73), int(h * 0.06))
    return img.convert("RGB")


def app_icon(logo, size):
    """Rounded dark tile with the artwork, readable on light and dark themes."""
    scale = 4
    big = Image.new("RGBA", (size * scale, size * scale), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    d.rounded_rectangle([0, 0, size * scale - 1, size * scale - 1], radius=int(size * scale * 0.22), fill=BG + (255,))
    art = fit(logo, int(size * scale * 0.86))
    centered(big, art, cy=int(size * scale * 0.53))
    return big.resize((size, size), Image.LANCZOS)


def save(img, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, optimize=True)
    print("wrote", path.relative_to(ROOT), f"{img.width}x{img.height}")


def main():
    logo = cut_out(Image.open(SRC))
    save(logo, ROOT / "branding" / "logo-transparent.png")

    # 8.1 Icons
    save(app_icon(logo, 512), AIR / "usr/share/pixmaps/kittylinux.png")
    for s in (512, 256, 128, 64, 48, 32):
        save(app_icon(logo, s), AIR / f"usr/share/icons/hicolor/{s}x{s}/apps/kittylinux.png")

    # 8.2 Boot: Plymouth logo (transparent, 400 px) and the Limine wallpaper
    plym = Image.new("RGBA", (400, 470), (0, 0, 0, 0))
    centered(plym, fit(logo, 400), cy=200)
    wordmark(ImageDraw.Draw(plym), 200, 408, 46)
    save(plym, AIR / "usr/share/plymouth/themes/kittylinux/logo.png")
    save(wallpaper(logo, 1920, 1080), AIR / "usr/share/kittylinux/boot-wallpaper.png")

    # BIOS boot menu background (syslinux: 640x480; the menu sits in the lower half)
    splash = glow_background(640, 480).convert("RGBA")
    centered(splash, fit(logo, 150), cy=95)
    wordmark(ImageDraw.Draw(splash), 320, 172, 30)
    save(splash.convert("RGB"), ROOT / "iso/syslinux/splash.png")

    # 8.3 Desktop wallpapers, as a Plasma wallpaper package
    wp = AIR / "usr/share/wallpapers/KittyLinux"
    for w, h in ((1920, 1080), (2560, 1440), (3840, 2160)):
        save(wallpaper(logo, w, h), wp / f"contents/images/{w}x{h}.png")
    save(fit(wallpaper(logo, 1920, 1080), 400), wp / "contents/screenshot.png")

    # 13.1 Website: logo, favicons and the preview card shown when the link is shared
    site = ROOT / "website" / "assets"
    save(fit(logo, 440), site / "logo.png")
    save(app_icon(logo, 32), site / "favicon-32.png")
    save(app_icon(logo, 180), site / "apple-touch-icon.png")
    save(wallpaper(logo, 1200, 630), site / "social-card.png")
    save(fit(wallpaper(logo, 1920, 1080), 960), site / "wallpaper.png")


if __name__ == "__main__":
    main()
