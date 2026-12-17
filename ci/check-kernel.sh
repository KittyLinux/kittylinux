#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Is there a newer Linux than linux-kitty's? Compares packages/linux-kitty/PKGBUILD with kernel.org.
# Prints one JSON object per update to make ({"title": ..., "body": ...}), nothing when up to date.
# The "Kernel check" workflow turns each into an issue. Needs curl and jq.
#
#   ci/check-kernel.sh                         # ask kernel.org
#   RELEASES_JSON=file.json ci/check-kernel.sh # test with a saved releases.json
set -euo pipefail

cd "$(dirname "$0")/.."
PKGBUILD=packages/linux-kitty/PKGBUILD
current=$(sed -n 's/^pkgver=//p' "$PKGBUILD")
series=${current%.*}                       # 7.3.9 -> 7.3
[[ $series == *.* ]] || series=$current    # 7.3 (a .0 release) -> 7.3

if [[ -n ${RELEASES_JSON:-} ]]; then
    releases=$(cat "$RELEASES_JSON")
else
    releases=$(curl -fsSL --retry 3 https://www.kernel.org/releases.json)
fi

newer() { [[ $1 != "$2" && $(printf '%s\n%s\n' "$1" "$2" | sort -V | tail -1) == "$1" ]]; }

# Newest release of linux-kitty's own series, and whether kernel.org still maintains it
same=$(jq -r --arg s "$series" '.releases[] | select(.moniker == "stable" or .moniker == "longterm")
    | select(.version == $s or (.version | startswith($s + "."))) | .version' <<<"$releases" | head -1)
same_eol=$(jq -r --arg v "$same" '.releases[] | select(.version == $v) | .iseol' <<<"$releases" | head -1)
stable=$(jq -r '[.releases[] | select(.moniker == "stable") | .version] | first // empty' <<<"$releases")
[[ -n $stable ]] || { echo "kernel.org lists no stable release" >&2; exit 1; }
stable_series=${stable%.*}
[[ $stable_series == *.* ]] || stable_series=$stable

# Has Arch released its configuration for a version yet? (linux-kitty starts from it)
arch_config() {
    local tags
    tags=$(curl -fsSL --retry 2 "https://gitlab.archlinux.org/api/v4/projects/archlinux%2Fpackaging%2Fpackages%2Flinux/repository/tags?search=^$1.arch" 2>/dev/null || true)
    if jq -e 'length > 0' <<<"${tags:-[]}" >/dev/null 2>&1; then
        echo "yes (tag \`$(jq -r '.[0].name' <<<"$tags")\`)"
    else
        echo "not yet (or Arch's GitLab didn't answer): wait for it, or start from the current \`config\`"
    fi
}

# Does bore-scheduler have a patch for a series yet?
bore_patch() {
    local files
    files=$(curl -fsSL --retry 2 https://api.github.com/repos/firelzrd/bore-scheduler/contents/patches/stable 2>/dev/null || true)
    local found
    found=$(jq -r --arg s "linux$1-" '.[]?.name | select(contains($s))' <<<"${files:-[]}" 2>/dev/null | sort -V | tail -1)
    if [[ -n $found ]]; then echo "yes (\`$found\`)"; else echo "not found yet in patches/stable"; fi
}

steps="Steps: [Update to a new Linux version](https://github.com/KittyLinux/kittylinux/blob/main/docs/kernel.md#update-to-a-new-linux-version). Pushing the new \`pkgver\` builds, signs and publishes it (about 2 hours)."

emit() { jq -cn --arg title "$1" --arg body "$2" '{title: $title, body: $body}'; }

if [[ -n $same ]] && newer "$same" "$current"; then
    emit "linux-kitty: update to Linux $same" "Linux $same is out; \`linux-kitty\` is on $current. Releases in the same series ($series) are mostly bug and security fixes, so update soon.

- Arch's configuration for $same: $(arch_config "$same")
- BORE: the current patch (\`$(sed -n 's/^_bore=//p' "$PKGBUILD")\`) is for $series, so it should still apply.

$steps"
fi

if [[ -z $same || $same_eol == true ]]; then
    emit "linux-kitty: Linux $series is no longer maintained, move to $stable" "kernel.org no longer maintains Linux $series, so \`linux-kitty\` ($current) gets no more security fixes. Move to the current stable series, $stable.

- Arch's configuration for $stable: $(arch_config "$stable")
- BORE patch for $stable_series: $(bore_patch "$stable_series")

$steps"
elif newer "$stable_series" "$series"; then
    emit "linux-kitty: Linux $stable_series is out" "Linux $stable is the new stable series; \`linux-kitty\` is on $current ($series is still maintained, so there's no hurry). Move when Arch and BORE are ready.

- Arch's configuration for $stable: $(arch_config "$stable")
- BORE patch for $stable_series: $(bore_patch "$stable_series")

$steps"
fi
