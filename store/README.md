# The app store's server

A small [Cloudflare Worker](https://developers.cloudflare.com/workers/) with a D1 database. It does two things that a plain
website can't: it counts views of app pages, and it lets developers log in with GitHub to see them. Without it, the store
works as before, only without views and login.

| File | |
|---|---|
| `worker.js` | The server |
| `schema.sql` | The database: views for each app and day, and logged-in developers |
| `wrangler.jsonc` | Settings for Cloudflare |
| `setup.sh` | Puts it online, step by step |

Apps and their owners are **not** in this database. They are in
[kpm-packages](https://github.com/KittyLinux/kpm-packages), where everyone can see every change.

## What it stores

- **Views:** one number for each app and day. Nothing about who looked. Browsers that ask not to be tracked aren't counted.
- **Logins:** the developer's public GitHub name and number, for 7 days, and a fingerprint of the login cookie. The GitHub
  token is cancelled right after the login. *Log out everywhere and delete my name* removes it at once.

There are no passwords, email addresses, visitor addresses or request logs.

## Put it online

You need a free Cloudflare account and an owner of the KittyLinux organization on GitHub.

```
sudo pacman -S --needed wrangler
bash store/setup.sh
```

Then push `website/store.json`. After a change in `worker.js`: `bash store/setup.sh update`.

The free plan allows 100,000 requests a day. Above that, views aren't counted until the next day; the store itself keeps
working.

## Turn it off

Remove the `api` line from `website/store.json` and push, then `wrangler delete` in this folder.
