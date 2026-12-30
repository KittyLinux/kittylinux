#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 KittyLinux contributors
#
# Puts the store's server on your Cloudflare account. Run it in your own terminal. Safe to run again.
#   sudo pacman -S --needed wrangler
#   bash store/setup.sh           everything, step by step
#   bash store/setup.sh update    only a new version of the server
set -euo pipefail
cd "$(dirname "$0")"
export WRANGLER_SEND_METRICS=false
step() { printf '\n\033[38;2;255;95;175m==>\033[0m %s\n' "$*"; }

command -v wrangler >/dev/null || { echo "Install Cloudflare's tool first: sudo pacman -S --needed wrangler" >&2; exit 1; }
if [[ $(wrangler whoami 2>/dev/null || true) != *"Account ID"* ]]; then
    step "Signing in to Cloudflare. Your browser opens: press Allow there."
    wrangler login
fi

step "Sending the server to Cloudflare"
echo "The first time, it may ask for a workers.dev subdomain. It's part of the public address, so don't use your real name: kittylinux fits."
log=$(mktemp)
trap 'rm -f "$log"' EXIT
script -qec "wrangler deploy" "$log"
url=$(grep -aoE 'https://kittylinux-store\.[a-z0-9-]+\.workers\.dev' "$log" | head -n1 || true)
[[ -n $url ]] || { echo "No address came back. Read the message above, then run this again." >&2; exit 1; }

step "Making the tables in the database"
wrangler d1 execute DB --remote --yes --file schema.sql >/dev/null
echo "Done."
[[ ${1:-} != update ]] || { echo "Updated: $url"; exit 0; }

step "Now GitHub's part"
cat <<END
1. Open https://github.com/organizations/KittyLinux/settings/applications/new
2. Fill in:
     Application name             KittyLinux app store
     Homepage URL                 https://kittylinux.github.io/kittylinux/apps.html
     Authorization callback URL   $url/callback
   Leave "Enable Device Flow" off.
3. Press Register application, then Generate a new client secret. Keep that page open.

Next, this asks for two values from that page. They go straight to Cloudflare and aren't saved on this computer.
END
read -rp "Press Enter when you have them. "
step "Client ID (it starts with Ov or Iv)"
wrangler secret put GITHUB_CLIENT_ID
step "Client secret (nothing shows while you paste, that's normal)"
wrangler secret put GITHUB_CLIENT_SECRET

printf '{ "api": "%s" }\n' "$url" >../website/store.json
step "Ready"
echo "Try the login: $url"
echo "The address is in website/store.json. The website uses it after the next push."
