// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 KittyLinux contributors
// The app store (apps.html), one app (app.html) and one developer (developer.html). Everything is looked up in
// the browser, in lists from this website. What you type never leaves this page. A community app's page tells the
// store's server its name, to count views; nothing about you, and not when your browser asks not to be tracked.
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
  // KittyLinux's own packages are parts of the system: most are there already, and other distros can't use them
  const PART = /^(kittylinux-(branding|settings|ananicy-rules|tools|keyring|mirrorlist|firefox-defaults)|khwd|limine-.*)$/;
  const install = (name, title, source, ours) => {
    const command = `kpm install ${source && source !== "repo" ? `--from ${source} ` : ""}${name}`;
    dialog.querySelector("h2").textContent = `Install ${title}`;
    dialog.querySelector("code").textContent = command;
    dialog.querySelector(".open").href = `kpm://install/${source ? source + "/" : ""}${encodeURIComponent(name).replaceAll("%2B", "+").replaceAll("%40", "@")}`;
    dialog.querySelector(".aur").hidden = source !== "aur"; dialog.querySelector(".ours").hidden = !ours;
    const copy = dialog.querySelector(".copy-command"); copy.textContent = "Copy";
    copy.onclick = async () => { try { await navigator.clipboard.writeText(command); copy.textContent = "Copied"; } catch { copy.textContent = "Select it and press Ctrl+C"; } };
    dialog.showModal();
  };
  dialog.addEventListener("click", e => { if (e.target === dialog) dialog.close(); });

  const title = (source, r) => (source === "flathub" ? r[3] : source === "recipes" ? r[5] || r[0] : r[0]);
  const link = (source, name) => `app.html?${new URLSearchParams({ from: source, name })}`;
  const face = (icon, name) => (icon ? el("img", { src: icon, alt: "", width: 56, height: 56, loading: "lazy" }) : el("i", { textContent: name[0].toUpperCase() }));
  const card = (href, icon, name, about) => el("a", { className: "app", href }, face(icon, name), el("b", { textContent: name }), el("span", { textContent: about }));
  const cards = (heading, items) => el("section", {}, el("h2", { textContent: heading }), el("div", { className: "apps" }, ...items));
  const args = new URLSearchParams(location.search);
  // One bar for each day
  const chart = days => { const d = Object.entries(days || {}), top = Math.max(1, ...d.map(x => x[1]));
    return el("span", { className: "bars", role: "img", ariaLabel: `${d.reduce((a, x) => a + x[1], 0)} in the last 30 days` }, ...d.map(([day, n]) => { const b = el("i", { title: `${day}: ${n}` }); b.style.height = `${Math.max(6, (n / top) * 100)}%`; return b; })); };

  if (box) {
  // The front of the store
  Promise.all([load("featured"), load("recipes")]).then(([groups, recipes]) => {
    if (recipes.length) front.append(cards("From the community", recipes.slice(0, 8).map(r => card(link("recipes", r[0]), r[8], title("recipes", r), r[2]))));
    for (const [category, apps] of groups) front.append(cards(category, apps.map(([pkg, name, about, icon]) => card(link(pkg.split(".").length > 2 ? "flathub" : "arch", pkg), icon, name, about))));
  });

  const score = (row, words, whole, flat) => {
    const name = (flat ? row[3] : row[0]).toLowerCase(), text = `${row[0]} ${name} ${row[2] || ""} ${row[5] || ""} ${row[6] || ""}`.toLowerCase();
    if (!words.every(w => text.includes(w))) return 0;
    const joined = flat ? whole : whole.replaceAll(" ", "-");
    return name === joined ? 1000 : name.startsWith(joined) ? 500 - name.length : words.every(w => name.includes(w)) ? 200 - name.length : 50;
  };
  const row = (source, r) => {
    const [name, version, about] = r, shown = title(source, r);
    const facts = [source === "ours" ? "⚠ Only works on KittyLinux" : "", version, shown !== name ? name : "", source === "aur" ? `${r[3]} votes` : "", source === "aur" && r[4] ? "out of date" : "", source === "recipes" && r[3] ? `by ${r[3]}` : ""].filter(Boolean).join(" · ");
    const part = source === "ours" && PART.test(name), b = part ? el("span", { className: "hint", textContent: "Part of KittyLinux" }) : el("button", { type: "button", className: "btn", textContent: "Install" });
    if (!part) { b.onclick = () => install(name, shown, from[source], source === "ours"); b.setAttribute("aria-label", `Install ${shown} from ${label[source]}`); }
    return el("li", {}, el("span", { className: `src ${source}`, textContent: label[source] }),
      el("div", {}, el("a", { href: link(source, name), textContent: shown }), el("small", { textContent: facts }), el("p", { textContent: about })), b);
  };

  let turn = 0, shown = 40;
  const search = async () => {
    const me = ++turn, whole = box.value.trim().toLowerCase().replace(/\s+/g, " "), words = whole.split(" ").filter(Boolean);
    const only = document.querySelector("input[name=source]:checked").value;
    history.replaceState(null, "", whole || only !== "all" ? `?${new URLSearchParams({ ...(whole && { q: whole }), ...(only !== "all" && { from: only }) })}` : location.pathname);
    front.hidden = Boolean(whole || only !== "all"); results.hidden = !front.hidden; $("#only").hidden = only !== "ours";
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

  // One app
  const app = $("#app");
  if (app) (async () => {
    const source = Object.hasOwn(label, args.get("from")) ? args.get("from") : "arch", name = args.get("name") || "";
    const [list, details, groups, counts] = await Promise.all([load(source), load("details"), load("featured"), load("downloads")]);
    const r = list.find(x => x[0] === name);
    if (!r) { app.replaceChildren(el("h1", { textContent: "This app isn't in the store" }), el("p", {}, el("a", { href: "apps.html", textContent: "Back to all apps" }))); return; }
    const api = app.dataset.api, quiet = navigator.globalPrivacyControl || navigator.doNotTrack === "1";
    if (api && source === "recipes" && !quiet && !sessionStorage.getItem(`seen ${name}`)) { sessionStorage.setItem(`seen ${name}`, "1"); navigator.sendBeacon(`${api}/view`, name); }
    const mine = source === "recipes", shown = title(source, r), more = (mine && details.apps?.[name]) || {};
    const known = groups.flatMap(g => g[1]).find(x => x[0] === name), who = mine ? r[6] : "";
    document.title = `${known?.[1] || shown} · KittyLinux`;
    const go = el("button", { type: "button", className: "btn primary", textContent: "Install" }); go.onclick = () => install(name, known?.[1] || shown, from[source], source === "ours");
    const part = source === "ours" && PART.test(name);
    const site = mine && /^https:\/\//.test(r[4]) ? el("a", { className: "btn", href: r[4], textContent: "Website", rel: "nofollow ugc" }) : "";
    const facts = el("dl"), fact = (k, v) => { if (v) facts.append(el("dt", { textContent: k }), el("dd", {}, v)); };
    fact("From", { ours: part ? "KittyLinux. It's a part of the system, so you already have it there. It doesn't install on other distros" : "KittyLinux. It only installs on KittyLinux", recipes: "The community. A person read its recipe", arch: `Arch Linux (${r[3]})`, aur: "The AUR. Nobody checked its recipe: read it before you install", flathub: "Flathub, in a sandbox" }[source]);
    if (who) fact("Developer", el("a", { href: `developer.html?name=${encodeURIComponent(who)}`, textContent: r[3] || who }));
    fact("Version", r[1]); fact("Name", name);
    if (mine && counts.apps?.[name]) fact("Downloads", el("span", {}, `${counts.apps[name].total.toLocaleString("en")} with pacman or kpm `, chart(counts.apps[name].days)));
    if (mine) { fact("Category", r[7]); fact("Licence", (more.license || []).join(", ")); fact("Needs", (more.depends || []).join(", ")); }
    if (source === "aur") { fact("Votes", String(r[3])); if (r[4]) fact("Note", "Marked as out of date"); }
    fact(mine || source === "aur" || source === "ours" ? "Recipe" : "More", el("a", { href: page[source](encodeURIComponent(more.base || name), r), textContent: { ours: "On GitHub", recipes: "On GitHub", arch: "On archlinux.org", aur: "On the AUR", flathub: "On Flathub" }[source] }));
    if (mine) fact("Problem?", el("a", { href: `https://github.com/KittyLinux/kpm-packages/issues/new?${new URLSearchParams({ title: `${name}: ` })}`, textContent: "Report this app" }));
    const shots = el("div", { className: "shots" }, ...(more.shots || []).map((src, i) => el("a", { href: src }, el("img", { src, alt: `${shown}, screenshot ${i + 1}`, loading: "lazy" }))));
    app.replaceChildren(el("div", { className: "app-head" }, face(known?.[3] || (mine ? r[8] : ""), known?.[1] || shown),
      el("div", {}, el("h1", { textContent: known?.[1] || shown }), el("p", { className: "lead", textContent: r[2] }), el("div", { className: "cta" }, part ? "" : go, site))), ...(source === "ours" ? [el("p", { className: "notice" }, el("b", { textContent: "⚠ This only works on KittyLinux. " }), "It's made for the KittyLinux system and doesn't install on other distros, like CachyOS or plain Arch.")] : []), ...(more.shots?.length ? [shots] : []), facts);
    const others = who ? list.filter(x => x[6] === who && x[0] !== name) : [];
    if (others.length) app.append(cards(`More from ${r[3] || who}`, others.map(x => card(link("recipes", x[0]), x[8], title("recipes", x), x[2]))));
  })();

  // One developer
  const dev = $("#developer");
  if (dev) (async () => {
    const [list, details, counts] = await Promise.all([load("recipes"), load("details"), load("downloads")]), name = (args.get("name") || "").toLowerCase();
    const apps = list.filter(x => x[6] && x[6].toLowerCase() === name);
    if (!apps.length) { dev.replaceChildren(el("h1", { textContent: "No apps from this developer" }), el("p", {}, el("a", { href: "publish.html", textContent: "Publish your app" }))); return; }
    const who = apps[0][6]; document.title = `${who} · KittyLinux`;
    dev.replaceChildren(el("div", { className: "app-head" }, face(details.people?.[who], who), el("div", {}, el("h1", { textContent: apps[0][3] || who }),
      el("p", {}, el("a", { href: `https://github.com/${who}`, textContent: `github.com/${who}`, rel: "nofollow ugc" }))))), dev.append(cards(apps.length === 1 ? "1 app" : `${apps.length} apps`, apps.map(x => card(link("recipes", x[0]), x[8], title("recipes", x), x[2]))));
    const table = el("tbody", {}, ...apps.map(x => { const c = counts.apps?.[x[0]] || { total: 0, days: {} };
      return el("tr", {}, el("td", {}, el("a", { href: link("recipes", x[0]), textContent: title("recipes", x) })), el("td", { textContent: x[1] }), el("td", { textContent: c.total.toLocaleString("en") }), el("td", {}, chart(c.days))); }));
    dev.append(el("section", {}, el("h2", { textContent: "Downloads" }), el("div", { className: "scroll" }, el("table", {}, el("thead", {}, el("tr", {}, ...["App", "Version", "All", "Last 30 days"].map(t => el("th", { textContent: t })))), table)),
      el("p", { className: "hint", textContent: "Counted once a day from the kpm source. Apps that people build from the recipe aren't counted, and nobody is tracked." })));
  })();
}
