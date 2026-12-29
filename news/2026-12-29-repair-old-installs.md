---
title: Update any older KittyLinux to the newest version
date: 2026-12-29
tags: update
---

`kitty-update` now brings an installed KittyLinux fully up to date: newer signing keys first, then every
package, then what newer installs come with. Xfce gets its volume button and battery indicator at the
next login, and the volume keys work.

**Does your update fail, or is your install from an old ISO?** The new repair script checks which release
you have, repairs the signing keys, the repository, the clock and the mirrors, and then updates everything:

```
curl -fLO https://kittylinux.github.io/kittylinux/kitty-repair.sh
sudo bash kitty-repair.sh
```

It works on every release since the first one, 2026.12.15. It takes a snapshot first, and doesn't touch your
own files. [What it does](https://kittylinux.github.io/kittylinux/docs-tools.html#kitty-repair).
