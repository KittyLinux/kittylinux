// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 KittyLinux contributors
// Turns the form into a recipe (PKGBUILD) and opens it on GitHub. Nothing is sent before that.
"use strict";
{
  const form = document.querySelector("#recipe"), out = document.querySelector("#out"), problem = document.querySelector("#problem"), box = document.querySelector(".publish");
  const quote = s => `'${s.replaceAll("'", "'\\''")}'`;          // one safe word for the shell
  const steps = {
    appimage: v => ({ arch: "x86_64", extra: `options=('!strip')\n`, needs: ["fuse2"], file: "$pkgname-$pkgver.AppImage", body: `package() {
    install -Dm755 "$pkgname-$pkgver.AppImage" "$pkgdir/opt/$pkgname/$pkgname.AppImage"
    install -d "$pkgdir/usr/bin"
    ln -s "/opt/$pkgname/$pkgname.AppImage" "$pkgdir/usr/bin/$pkgname"
    printf '%s\\n' '[Desktop Entry]' 'Type=Application' "Name=$pkgname" "Comment=$pkgdesc" \\
        "Exec=$pkgname" 'Categories=Utility;' |
        install -Dm644 /dev/stdin "$pkgdir/usr/share/applications/$pkgname.desktop"
}` }),
    archive: v => ({ arch: "x86_64", extra: `options=('!strip')\n`, needs: [], file: "", body: `package() {
    install -d "$pkgdir/opt/$pkgname" "$pkgdir/usr/bin"
    bsdtar -xf "\${source[0]%%::*}" -C "$pkgdir/opt/$pkgname"
    chmod -R go=rX,u+w "$pkgdir/opt/$pkgname"
    chmod 755 "$pkgdir/opt/$pkgname/${v.program || "PROGRAM"}"
    ln -s "/opt/$pkgname/${v.program || "PROGRAM"}" "$pkgdir/usr/bin/$pkgname"
}` }),
    python: () => ({ arch: "any", extra: `makedepends=('python-build' 'python-installer' 'python-setuptools' 'python-wheel')\n`, needs: ["python"], file: "", body: `build() {
    cd "$srcdir"/*/
    python -m build --wheel --no-isolation
}

package() {
    cd "$srcdir"/*/
    python -m installer --destdir="$pkgdir" dist/*.whl
}` }),
    make: () => ({ arch: "x86_64", extra: "", needs: [], file: "", body: `build() {
    cd "$srcdir"/*/
    make PREFIX=/usr
}

package() {
    cd "$srcdir"/*/
    make PREFIX=/usr DESTDIR="$pkgdir" install
}` }),
  };
  const values = () => Object.fromEntries([...new FormData(form)].map(([k, x]) => [k, typeof x === "string" ? x.trim() : x]));
  const write = () => {
    const v = values(), kind = steps[v.kind](v);
    form.querySelectorAll("[data-kind]").forEach(l => { l.hidden = l.dataset.kind !== v.kind; l.querySelector("input").required = !l.hidden; });
    // The link goes between double quotes: only letters that mean nothing there
    const link = /^https:\/\/[A-Za-z0-9._~:/?#@!&*+,;=%-]+$/.test(v.file) ? v.file : "";
    const end = (link.split(/[?#]/)[0].match(/\.(tar\.[a-z0-9]+|[A-Za-z0-9]+)$/) || [".file"])[0];
    const file = kind.file || `$pkgname-$pkgver${end}`;
    const needs = [...new Set([...kind.needs, ...(v.needs || "").split(/\s+/).filter(Boolean)])];
    const version = v.version || "1.0.0";
    const line = (key, text) => (text ? `# ${key}: ${text.replace(/[<>\n\r]/g, "")}\n` : "");
    const shots = (v.shots || "").split(/\s+/).filter(Boolean).slice(0, 5);
    out.textContent = `${line("Maintainer", v.maker || "your name")}${line("GitHub", v.github || "your-github-name")}${line("App", v.title || v.name || "my-app")}${line("Category", v.category)}${line("Icon", v.icon)}${shots.map(x => line("Screenshot", x)).join("")}pkgname=${v.name || "my-app"}
pkgver=${version}
pkgrel=1
pkgdesc=${quote(v.about || "")}
arch=('${kind.arch}')
url=${quote(v.site || "")}
license=(${quote(v.license || "")})
depends=(${needs.map(quote).join(" ")})
${kind.extra}source=("${file}::${link.replaceAll(version, "$pkgver")}")
${v.kind === "appimage" || v.kind === "archive" ? 'noextract=("${source[0]%%::*}")\n' : ""}sha256sums=(${quote(v.sum || "")})

${kind.body}
`;
    if ([v.icon, ...shots].filter(Boolean).some(x => !/^https:\/\/[A-Za-z0-9._~:/?&=%+-]+$/.test(x))) return "Picture links must start with https:// and have no special letters.";
    if (v.file && !link) return "The link has letters that a recipe can't use. Try a simpler one.";
    return "";
  };
  form.addEventListener("input", () => { problem.textContent = write(); });
  form.local.addEventListener("change", async () => {
    const file = form.local.files[0];
    if (!file) return;
    if (file.size > 1.5e9) { problem.textContent = "This file is too big for the browser. Run: sha256sum FILE"; return; }
    problem.textContent = "Working out the checksum...";
    const hash = await crypto.subtle.digest("SHA-256", await file.arrayBuffer());
    form.sum.value = [...new Uint8Array(hash)].map(b => b.toString(16).padStart(2, "0")).join("");
    problem.textContent = write() || "Checksum filled in.";
  });
  const ready = () => {
    box.classList.add("tried");
    problem.textContent = write();
    return form.reportValidity() && !problem.textContent;
  };
  form.addEventListener("submit", e => {
    e.preventDefault();
    if (!ready()) return;
    const url = "https://github.com/KittyLinux/kpm-packages/new/main?" + new URLSearchParams({ filename: `packages/${form.elements.name.value.trim()}/PKGBUILD`, value: out.textContent });
    if (url.length > 8000) { problem.textContent = "The recipe is too long for a link. Save it, and add it on GitHub by hand."; return; }
    open(url, "_blank", "noopener");
  });
  document.querySelector("#save").onclick = () => {
    if (!ready()) return;
    const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(new Blob([out.textContent])), download: "PKGBUILD" });
    a.click(); URL.revokeObjectURL(a.href);
  };
  box.hidden = false; write();
}
