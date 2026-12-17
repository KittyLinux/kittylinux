# 8. Users and sudo

Still inside the new system (`arch-chroot`).

## root

`root` is the administrator account. Give it a password with `passwd`. You'll need it to repair the
system if your own account ever stops working.

## Your account

You don't use `root` day to day. Make your own account with `useradd`. Read `man useradd` and find
the options for:

- making a home folder (`/home/<name>`),
- adding the account to the group `wheel`: the group that will be allowed to use `sudo`,
- setting its login shell to `/usr/bin/fish`, KittyLinux's default shell. (`/bin/bash` also works.)

Names are lowercase: letters, digits, `-` and `_`. Then set its password: `passwd <name>`.

`id <name>` shows the account and its groups. Check that `wheel` is there.

## sudo

`sudo` runs one command as root, after asking for *your* password. Who may use it is set in
`/etc/sudoers` and the files in `/etc/sudoers.d/`.

A broken sudoers file can lock everyone out of `sudo`, so never edit these files with a plain editor.
Use `visudo`, which checks the file before saving it. `-f` picks the file, and the `EDITOR` variable
picks the editor:

```
EDITOR=nano visudo -f /etc/sudoers.d/10-kittylinux-wheel
```

Write one rule: members of the group `wheel` may run any command, as any user and group, on any
host. In sudoers, a group's name starts with `%`; the rule format is `who host=(user:group) commands`,
and `ALL` means any. `man sudoers` has examples (search for `wheel`).

When you save, `visudo` checks the syntax and offers to fix mistakes. Afterwards, `visudo -c` must say
`parsed OK` for every file.

## Check

```
kitty-check users
```
