# Editions

One ISO builder, several ISOs. Each `NAME.conf` here is one edition; `ci/build-iso.sh NAME` builds
`kittylinux-VERSION-NAME-x86_64.iso`. Without a name you get
one ISO with both live desktops, like b001.

An edition changes only what its file says: which live desktop starts, which desktop is chosen in the
installer, and the packages it adds. Everything else, including the installer, is the same, so a fix
reaches every edition.

| Setting | Meaning |
|---|---|
| `EDITION_NAME` | Name in the boot menu and the installer |
| `EDITION_LIVE` | Live desktops on the ISO: `xfce`, `plasma`, both, or empty for text mode |
| `EDITION_LIVE_PACKAGES` | Extra packages in the live system |
| `EDITION_DESKTOP` | The desktop preselected in the installer |
| `EDITION_ASK_DESKTOP` | `yes` lets people pick another desktop, `no` leaves the question out |
| `EDITION_KERNEL` | The kernel chosen in the installer (default `linux-kitty`) |
| `EDITION_PACKAGES` | Extra packages in the installed system |
| `EDITION_SESSION` | Start this session without a login screen (needs `kittylinux-sessions`, only with Plasma) |

`ci/apply-edition.sh` puts an edition into a copy of the ISO profile. After an install, the file is in
`/etc/kittylinux/edition`.
