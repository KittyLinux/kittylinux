# KittyLinux branding

- `logo-source.jpg`: the original logo (a kitty hugging Tux), 1024×1024.
- `logo-transparent.png`: the logo cut out of its background.
- `export.py`: builds every image in the ISO from `logo-source.jpg`. After changing the logo, run
  `python3 branding/export.py` from the repo root and commit the results.

What it makes (spec section 8):

| File | Used for |
|---|---|
| `usr/share/pixmaps/kittylinux.png`, `usr/share/icons/hicolor/*/apps/kittylinux.png` | App icon (Welcome app, menus) |
| `usr/share/plymouth/themes/kittylinux/logo.png` | Boot splash |
| `usr/share/kittylinux/boot-wallpaper.png` | Limine boot menu background |
| `iso/syslinux/splash.png` | BIOS boot menu of the live ISO |
| `usr/share/wallpapers/KittyLinux/` | Desktop, lock screen and login screen wallpaper (1080p, 1440p, 4K) |

Brand colours: background `#1A1A1A`, Kitty Magenta `#FF5FAF`, Tux Cyan `#3EC6E0`, Beak Yellow `#F5B731`.

The artwork is licensed CC BY-SA 4.0 (spec section 11.1). The KittyLinux name and logo are
reserved as the project's marks: forks must use their own.
