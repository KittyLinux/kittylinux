# KittyLinux news

Each file here is one news item on the website and in `news.xml`, which `kitty-news` and
`kitty-update` read on every KittyLinux system.

Name the file `YYYY-MM-DD-short-name.md` and start it like this:

```markdown
---
title: Short headline
date: 2026-12-15
tags: release
---

The text, in Markdown: paragraphs, `- ` lists, `code`, **bold**, [links](https://example.com).
```

Add the tag `manual-action` (for example `tags: manual-action, update`) when people must do
something by hand before or after updating. `kitty-update` then stops and shows the item first.

Pushing to `main` rebuilds the website automatically. Preview it with
`python3 website/build.py --out /tmp/kittylinux-site` and open `index.html`.
