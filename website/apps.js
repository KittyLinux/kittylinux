// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 KittyLinux contributors
// The app store: searches the package lists in the browser. What you type never leaves this page.
"use strict";
{
  const $ = s => document.querySelector(s), box = $("#q"), results = $("#results"), front = $("#front"), status = $("#status");
  const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
  const lists = {}, load = name => (lists[name] ??= fetch(`apps/${name}.json`).then(r => (r.ok ? r.json() : [])).catch(() => []));
  const label = { ours: "KittyLinux", recipes: "Community", arch: "Arch", aur: "AUR", flathub: "Flathub" };
  const from = { ours: "repo", recipes: "kpm", arch: "repo", aur: "aur", flathub: "flathub" };
  const page = { ours: n => `https://github.com/KittyLinux/kittylinux/tree/main/packages/${n}`, recipes: n => `https://github.com/KittyLinux/kpm-packages/tree/main/packages/${n}`,
    arch: (n, r) => `https://archlinux.org/packages/${r[3]}/x86_64/${n}/`, aur: n => `https://aur.archlinux.org/packages/${n}`, flathub: n => `https://flathub.org/apps/${n}` };

  // Install: on KittyLinux (or with kpm installed) the link opens kpm. Everyone can copy the command.
  const dialog = $("#install");
  const install = (name, title, source) => {
    const command = `kpm install ${source && source !== "repo" ? `--from ${source} ` : ""}${name}`;
    dialog.querySelector("h2").textContent = `Install ${title}`;
    dialog.querySelector("code").textContent = command;
    dialog.querySelector(".open").href = `kpm://install/${source ? source + "/" : ""}${encodeURIComponent(name).replaceAll("%2B", "+").replaceAll("%40", "@")}`;
    dialog.querySelector(".aur").hidden = source !== "aur";
    const copy = dialog.querySelector(".copy-command"); copy.textContent = "Copy";
    copy.onclick = async () => { try { await navigator.clipboard.writeText(command); copy.textContent = "Copied"; } catch { copy.textContent = "Select it and press Ctrl+C"; } };
    dialog.showModal();
  };
  dialog.addEventListener("click", e => { if (e.target === dialog) dialog.close(); });

  // The front of the store
  load("featured").then(groups => {
    for (const [category, apps] of groups) {
      const grid = el("div", { className: "apps" });
      for (const [pkg, name, about, icon] of apps) {
        const b = el("button", { type: "button", className: "app" },
          icon ? el("img", { src: icon, alt: "", width: 56, height: 56, loading: "lazy" }) : el("i", { textContent: name[0] }),
          el("b", { textContent: name }), el("span", { textContent: about }));
        b.onclick = () => install(pkg, name, pkg.split(".").length > 2 ? "flathub" : "");
        grid.append(b);
      }
      front.append(el("section", {}, el("h2", { textContent: category }), grid));
    }
  });

  const score = (row, words, whole, flat) => {
    const name = (flat ? row[3] : row[0]).toLowerCase(), text = `${row[0].toLowerCase()} ${name} ${(row[2] || "").toLowerCase()}`;
    if (!words.every(w => text.includes(w))) return 0;
    const joined = flat ? whole : whole.replaceAll(" ", "-");
    return name === joined ? 1000 : name.startsWith(joined) ? 500 - name.length : words.every(w => name.includes(w)) ? 200 - name.length : 50;
  };
  const row = (source, r) => {
    const [name, version, about] = r, title = source === "flathub" ? r[3] : name;
    const facts = [version, source === "flathub" ? name : "", source === "aur" ? `${r[3]} votes` : "", source === "aur" && r[4] ? "out of date" : "", source === "recipes" && r[3] ? `by ${r[3]}` : ""].filter(Boolean).join(" · ");
    const b = el("button", { type: "button", className: "btn", textContent: "Install" });
    b.onclick = () => install(name, title, from[source]);
    b.setAttribute("aria-label", `Install ${title} from ${label[source]}`);
    return el("li", {}, el("span", { className: `src ${source}`, textContent: label[source] }),
      el("div", {}, el("a", { href: page[source](encodeURIComponent(name), r), textContent: title }), el("small", { textContent: facts }), el("p", { textContent: about })), b);
  };

  let turn = 0, shown = 40;
  const search = async () => {
    const me = ++turn, whole = box.value.trim().toLowerCase().replace(/\s+/g, " "), words = whole.split(" ").filter(Boolean);
    const only = document.querySelector("input[name=source]:checked").value;
    history.replaceState(null, "", whole || only !== "all" ? `?${new URLSearchParams({ ...(whole && { q: whole }), ...(only !== "all" && { from: only }) })}` : location.pathname);
    front.hidden = Boolean(whole || only !== "all"); results.hidden = !front.hidden;
    if (!front.hidden) { status.textContent = ""; return; }
    status.textContent = "Searching...";
    const sources = only === "all" ? ["ours", "recipes", "arch", "aur", "flathub"] : [only];
    const rank = { ours: 40, recipes: 30, arch: 20, flathub: 10, aur: 0 };
    // The AUR list is big (2 MB): show the other results first, and add the AUR when it's there
    const steps = only === "all" && !lists.aur ? [sources.filter(s => s !== "aur"), sources] : [sources];
    for (const now of steps) {
    const found = (await Promise.all(now.map(async s => {
      return (await load(s)).map(r => [s, r, words.length ? score(r, words, whole, s === "flathub") : 1]).filter(x => x[2] > 0).map(x => [s, x[1], x[2] + (s === "aur" ? Math.min(x[1][3] / 50, 15) : s === "flathub" ? Math.min(x[1][4] / 5000, 15) : 0)]);
    }))).flat().sort((a, b) => b[2] + rank[b[0]] - a[2] - rank[a[0]]);
    if (me !== turn) return;
    results.replaceChildren(...found.slice(0, shown).map(([s, r]) => row(s, r)));
    if (found.length > shown) { const more = el("button", { type: "button", className: "btn", textContent: "Show more" }); more.onclick = () => { shown += 60; search(); }; results.append(el("li", { className: "more" }, more)); }
    if (now !== steps.at(-1)) { status.textContent = `${found.length.toLocaleString("en")} found, looking in the AUR too...`; continue; }
    status.textContent = found.length ? `${found.length.toLocaleString("en")} found` : "Nothing found. Try a shorter word, or publish it yourself.";
    }
  };
  let timer; box.addEventListener("input", () => { clearTimeout(timer); shown = 40; timer = setTimeout(search, 180); });
  document.querySelectorAll("input[name=source]").forEach(i => i.addEventListener("change", () => { shown = 40; search(); }));
  const start = new URLSearchParams(location.search);
  box.value = start.get("q") || "";
  const chosen = document.querySelector(`input[name=source][value="${CSS.escape(start.get("from") || "all")}"]`); if (chosen) chosen.checked = true;
  $("#store").hidden = false;
  if (location.search) search();
}
