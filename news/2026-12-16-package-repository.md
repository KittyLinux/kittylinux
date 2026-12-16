---
title: KittyLinux has its own package repository
date: 2026-12-16
tags: manual-action, update
---

KittyLinux's own packages (branding, settings, tools, `khwd`) now update online, like everything else,
from the signed `[kittylinux]` repository.

**If you installed from the 2026.12.15 or 2026.12.16 ISO**, your system doesn't know about it yet. Add it
once, with the four steps in [Using the KittyLinux repository](https://kittylinux.github.io/kittylinux/docs-repository.html#add-it-to-an-older-install).
It takes two minutes. After that, `kitty-update` keeps KittyLinux's packages up to date.

Every package is signed with the **KittyLinux Release Key**. Check that its fingerprint is exactly:

```
672F 51FE 57F9 F8B9 7B3B  19BA 3AEC 8F16 CA95 52C5
```

Installs from newer ISOs are set up automatically.
