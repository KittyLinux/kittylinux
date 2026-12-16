# Security policy

## Supported versions

KittyLinux is a rolling release. Only the **newest ISO** and an **up-to-date installed system**
get security fixes. Fixes reach installed systems through `kitty-update`; a new ISO is only needed
for new installs.

| Version | Supported |
|---|---|
| Newest ISO on the [Releases page](https://github.com/KittyLinux/kittylinux/releases) | ✅ |
| Older ISOs | ❌ Install, then run `kitty-update` |

KittyLinux is a **prototype** (phase 1): it has not had a security review yet.

## What to report here

Report problems in **KittyLinux's own code and setup**, for example:

- the installer (`startinstallbn`): wrong file permissions, leaked passwords, unsafe disk handling
- the KittyLinux tools (`kitty-update`, `kitty-suite`, `kitty-hwd`, `kitty-news`, `kitty-welcome`)
- default settings that weaken security (firewall, sudo, services)
- the ISO build and release files (checksums, tags)

A bug in an **Arch Linux package** itself (the kernel, Firefox, systemd…) should go to
[Arch Linux security](https://security.archlinux.org/) or that project's own developers. Tell us
too if KittyLinux makes it worse.

## How to report

**Don't open a public issue for a security problem.** Report it privately:

1. Go to the [Security tab](https://github.com/KittyLinux/kittylinux/security) of this repository.
2. Click **Report a vulnerability**.
3. Describe the problem, how to reproduce it, and which ISO date or commit you used.

## What happens next

- We aim to reply within **7 days**. KittyLinux is run by volunteers, so it can take longer.
- We confirm the problem, fix it, and publish the fix (in the repository, and for installed systems
  through `kitty-update`).
- With your permission, we credit you in the security advisory and the [changelog](CHANGELOG.md).
- If we decide it isn't a security problem, we explain why, and you're free to open a normal issue.

Please give us time to release a fix before you share the details publicly.

## Verifying downloads

Every ISO comes with a SHA-256 checksum on the Releases page:

```bash
sha256sum -c kittylinux-*.iso.sha256
```

GPG-signed releases and a published KittyLinux release key are planned (see the [roadmap](README.md#roadmap)).
Until then, only download ISOs from this repository's Releases page.
