# Signing (for maintainers)

KittyLinux signs its packages, its package database and its ISO images with one GPG key, the
**KittyLinux Release Key**. This page explains how that key is made, where it lives and how to replace it.

Users never need this page. They get the public key with `kittylinux-keyring`, see
[Using the KittyLinux repository](repository.md).

## Where the key lives

| Part | Where | Who can see it |
|---|---|---|
| Private key | The maintainer's computer, plus an offline backup (a USB stick in a drawer) | The maintainer |
| Private key, for automatic signing | Secret `KITTY_SIGNING_KEY` in `KittyLinux/kittylinux-repo` | Only the publish workflow |
| Passphrase | Secret `KITTY_SIGNING_PASSPHRASE` in the same repository | Only the publish workflow |
| Public key | `packages/kittylinux-keyring/kittylinux.asc` in the main repository | Everyone |
| Revocation certificate | The maintainer's computer and the offline backup | The maintainer |

GitHub never shows a secret again after it's saved, and doesn't pass secrets to workflows started from
forks. Anyone with admin access to `kittylinux-repo` could change the workflow to misuse the key, so keep
the admin list short and turn on two-factor authentication.

## Make the key

Do this once, on your own computer. **Nobody else should make this key for you**, and the private key must
never be pasted into a chat, an issue or a commit.

1. Make the key. gpg asks for a passphrase: pick a long one and store it in your password manager.

```
gpg --quick-gen-key "KittyLinux Release Key" ed25519 sign 2y
```

2. Find its fingerprint:

```
gpg --list-keys --with-colons "KittyLinux Release Key" | awk -F: '/^fpr/ { print $10; exit }'
```

3. Save the public key into the KittyLinux source (in your clone, `~/kittylinux`):

```
gpg --armor --export "KittyLinux Release Key" > ~/kittylinux/packages/kittylinux-keyring/kittylinux.asc
```

4. Give the private key and the passphrase to the publish workflow. These commands send them straight
   from your computer to GitHub; the second one asks you to type the passphrase:

```
gpg --armor --export-secret-keys "KittyLinux Release Key" | gh secret set KITTY_SIGNING_KEY -R KittyLinux/kittylinux-repo
gh secret set KITTY_SIGNING_PASSPHRASE -R KittyLinux/kittylinux-repo
```

5. Back up the private key and the revocation certificate that gpg made (in
   `~/.gnupg/openpgp-revocs.d/<fingerprint>.rev`) to a USB stick that you keep offline:

```
gpg --armor --export-secret-keys "KittyLinux Release Key" > /run/media/$USER/BACKUP/kittylinux-release-key.asc
cp ~/.gnupg/openpgp-revocs.d/*.rev /run/media/$USER/BACKUP/
```

6. Commit `packages/kittylinux-keyring/kittylinux.asc`, and put the fingerprint in
   [repository.md](repository.md#the-signing-key). Within an hour, the publish workflow builds, signs and
   publishes every package. Start it at once with:

```
gh workflow run publish.yml -R KittyLinux/kittylinux-repo
```

## Publish as soon as a package changes

This is optional. The publish workflow has an hourly schedule, but GitHub skips many of those runs: in
practice it runs every few hours. The **Publish trigger** workflow in this repository starts publishing right after every
push that changes `packages/` or `ci/`. It needs a token that may start workflows in kittylinux-repo, and
nothing else:

1. On GitHub: your picture → **Settings** → **Developer settings** → **Personal access tokens** →
   **Fine-grained tokens** → **Generate new token**.
2. **Resource owner:** KittyLinux. **Repository access:** *Only select repositories* →
   `KittyLinux/kittylinux-repo`. **Permissions** → *Repositories* → **Actions: Read and write**. Leave
   everything else at "No access". Pick an expiry (a year, say) and note it in your calendar.
3. Copy the token, then save it as a secret of this repository. The command asks for it, so it never
   ends up in your shell history:

```
gh secret set PUBLISH_TRIGGER_TOKEN -R KittyLinux/kittylinux
```

Without the secret, the trigger only leaves a note and publishing waits for the schedule.

## Sign an ISO

After `./ci/build-iso.sh`:

```
./ci/sign-isos.sh
```

It checks each ISO of the current version against its checksum, signs it and verifies the signature. By hand, for one ISO:

```
cd out
gpg --local-user "KittyLinux Release Key" --detach-sign kittylinux-b002-plasma-x86_64.iso
gpg --verify kittylinux-b002-plasma-x86_64.iso.sig kittylinux-b002-plasma-x86_64.iso
```

Upload the `.sig` with the ISO and its `.sha256`. The website's Download page links it automatically.

## When the key expires

The key is valid for 2 years, so a stolen key that nobody notices stops working eventually. About a month
before it expires, extend it and publish the new expiry:

```
gpg --quick-set-expire FINGERPRINT 2y
gpg --armor --export "KittyLinux Release Key" > ~/kittylinux/packages/kittylinux-keyring/kittylinux.asc
gpg --armor --export-secret-keys "KittyLinux Release Key" | gh secret set KITTY_SIGNING_KEY -R KittyLinux/kittylinux-repo
```

Then raise `pkgver` of `kittylinux-keyring` to today's date (`YYYYMMDD`) and commit. Installed systems pick
up the new expiry with their next update. If the key expires first, pacman refuses new packages until
users install the updated keyring by hand.

## If the key is stolen or lost

1. Revoke it: `gpg --import /path/to/<fingerprint>.rev`, then export the revoked public key.
2. Make a new key (above), and put **both** keys in `kittylinux.asc`, with the old fingerprint listed in
   `kittylinux-revoked` (change the keyring PKGBUILD so it writes it there).
3. Sign the new keyring package with the new key, publish it, and post a news item with the
   `manual-action` category telling users to check the new fingerprint.
4. Delete and re-set the `KITTY_SIGNING_KEY` secret.

## Test the signing setup

`ci/sign-repo.sh` refuses to sign with a private key that doesn't match `kittylinux.asc`, and it checks
every signature with `gpgv` against the public key alone before anything is uploaded. The publish
workflow runs it on every publish.
