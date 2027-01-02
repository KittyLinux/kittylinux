// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 KittyLinux contributors
// The site works without this file. It adds the menu on phones, the moving parts and the questionnaire.
"use strict";
const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
const all = (s, root = document) => [...root.querySelectorAll(s)];
const one = (s, root = document) => root.querySelector(s);

// Menu on small screens
const menu = one(".menu");
if (menu) menu.onclick = () => menu.setAttribute("aria-expanded", one(".top nav").classList.toggle("open"));

// Copy buttons on commands
for (const pre of all("main pre:not(.hash):not(.plain)")) {
  if (!navigator.clipboard) break;
  const text = pre.textContent.trim(), b = document.createElement("button");
  b.className = "copy"; b.type = "button"; b.textContent = "Copy";
  b.onclick = async () => { await navigator.clipboard.writeText(text); b.textContent = "Copied"; setTimeout(() => (b.textContent = "Copy"), 1500); };
  pre.append(b);
}

// Slide things in when they come into view
const seen = (els, fn, margin = "0px 0px -12% 0px") => {
  const o = new IntersectionObserver(es => { for (const e of es) if (e.isIntersecting) { o.unobserve(e.target); fn(e.target); } }, { rootMargin: margin });
  els.forEach(e => o.observe(e));
};
if (!still && "IntersectionObserver" in window) {
  const items = all(".in-view").filter(e => e.getBoundingClientRect().top > innerHeight);
  items.forEach(e => e.classList.add("wait"));
  seen(items, e => { const i = [...e.parentNode.children].indexOf(e) % 3; setTimeout(() => e.classList.remove("wait"), i * 90); });
}

// The computer on the home page: real pictures of each desktop
const pc = one(".computer");
if (pc) {
  const tabs = all(".tabs button", pc), pics = all(".screen img, .window img", pc);
  let now = 0, timer;
  const show = i => {
    now = (i + tabs.length) % tabs.length;
    const pic = pics[now]; if (pic.dataset.src) { pic.src = pic.dataset.src; delete pic.dataset.src; }
    tabs.forEach((t, n) => { t.setAttribute("aria-selected", n === now); t.tabIndex = n === now ? 0 : -1; pics[n].classList.toggle("on", n === now); });
  };
  const stop = () => { clearInterval(timer); pc.classList.remove("playing"); };
  const play = () => { stop(); if (still) return; pc.classList.add("playing"); timer = setInterval(() => show(now + 1), 5000); };
  tabs.forEach((t, i) => {
    t.onclick = () => { stop(); show(i); };
    t.onkeydown = e => { const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (d) { stop(); show(now + d); tabs[now].focus(); } };
  });
  pc.addEventListener("mouseenter", stop);
  document.addEventListener("visibilitychange", () => (document.hidden ? stop() : play()));
  play();
}

// kitty-update, typed out
const term = one(".term");
if (term) {
  const out = one("pre", term), lines = [...out.childNodes].map(n => n.cloneNode(true));
  // The first line is the command: typed. The rest is its output: printed.
  const [command, ...rest] = lines[1].textContent.split("\n");
  lines[1] = document.createTextNode("\n" + rest.join("\n"));
  let run = 0;
  const type = async () => {
    const me = ++run, wait = ms => new Promise(r => setTimeout(r, ms));
    out.textContent = ""; out.classList.add("cursor");
    const prompt = document.createElement("span"); prompt.className = "p"; prompt.textContent = "~> "; out.append(prompt);
    for (const c of command) { await wait(75); if (me !== run) return; out.append(c); }
    await wait(450);
    for (const n of lines.slice(1)) { if (me !== run) return; out.append(n.cloneNode(true)); if (n.textContent.includes("\n")) await wait(n.textContent.length > 60 ? 260 : 130); }
    out.classList.remove("cursor");
  };
  const again = one("header button", term);
  if (still) again.remove(); else { again.onclick = type; seen([term], type, "0px 0px -25% 0px"); }
}

// Which version is for me?
const quiz = one("#quiz");
if (quiz) {
  const data = JSON.parse(one("#editions").textContent), answer = one(".answer");
  const get = n => new FormData(quiz).get(n);
  // The same rules as the table under the questions
  const decide = () => {
    const kind = get("kind"), cpu = get("cpu"), gpu = get("gpu"), ram = +get("ram"), ghz = +get("ghz"), cores = +get("cores");
    const why = [], tips = [];
    if (cpu === "arm") return { id: null, why: ["KittyLinux needs a 64-bit Intel or AMD processor. Phones, Raspberry Pi and Macs with Apple chips (M1 and newer) can't run it."], tips };
    if (kind === "server") return { id: "server", why: ["No desktop, so all the memory is for your services.", "Long-term kernel, SSH and containers."], tips: ram < 1 ? ["1 GB of memory is the least we suggest."] : tips };
    if (ram < 2) return { id: null, why: ["With less than 2 GB of memory, a web browser alone fills it. A lighter system fits better."], tips };
    if (ram < 4) why.push(`${ram} GB of memory is little: Xfce leaves the most for your programs.`);
    else if (ram === 4 && (cores <= 2 || ghz < 2)) why.push(`4 GB of memory with ${cores <= 2 ? "two cores or fewer" : "a slow processor"}: Xfce stays quick.`);
    else if (cpu === "old" && ram <= 4) why.push("An older processor runs Xfce more smoothly.");
    const weak = why.length > 0;
    if (kind === "deck") return { id: "deck", why: ["Starts in Steam's Gaming Mode, for the controller.", "Switches to a full desktop and back."], tips: ["Early version: Gaming Mode hasn't been tested on a real Steam Deck yet. Keep a SteamOS recovery stick."] };
    if (kind === "tv" && !weak) return { id: "cinema", why: ["Starts in Kodi, for a remote control.", "A full desktop is one step away."], tips };
    if (weak) return { id: "xfce", why, tips: kind === "tv" ? ["For films, install Kodi afterwards: sudo pacman -S kodi"] : gpu === "nvidia" ? ["Your NVIDIA card gets its driver during the install."] : tips };
    if (gpu === "nvidia") return { id: "nvidia", why: ["NVIDIA's driver already runs on the USB stick.", "You can pick any desktop in the installer."], tips };
    if (gpu === "amd") return { id: "amd", why: ["AMD's Vulkan driver for new and older games.", "Comes with LACT, to set fans and power."], tips };
    why.push(`${ram} GB of memory is plenty for KDE Plasma.`, "You can pick another desktop in the installer.");
    if (gpu === "nvidia-old") tips.push("GTX 10 and older use the open driver. Desktop work is fine, but new games run slowly.");
    if (get("games") === "yes") tips.push("For games, press Install next to Gaming in the Welcome app.");
    return { id: "plasma", why, tips };
  };
  let last;
  const update = () => {
    for (const r of all("input[type=range]", quiz)) one(`output[for=${r.id}]`).textContent = r.id === "ghz" ? `${(+r.value).toFixed(1)} GHz` : `${r.value} core${r.value === "1" ? "" : "s"}`;
    const kind = get("kind"); all("[data-hide]", quiz).forEach(f => (f.hidden = f.dataset.hide.split(" ").includes(kind)));
    const a = decide(), e = data.editions[a.id], key = JSON.stringify(a);
    if (key === last) return;
    one(".pic", answer).hidden = !e;
    if (e) { const i = one(".pic img", answer); i.src = e.picture; i.alt = e.alt; }
    one("h2", answer).textContent = e ? `KittyLinux ${e.name}` : "KittyLinux won't suit this computer";
    const list = one("ul", answer); list.textContent = ""; [...a.why, ...a.tips].forEach(t => { const li = document.createElement("li"); li.textContent = t; list.append(li); });
    const go = one(".cta", answer); go.textContent = "";
    const link = (href, text, cls) => { const l = document.createElement("a"); l.href = href; l.textContent = text; l.className = cls; go.append(l); };
    if (e && e.url) { link(e.url, `Download (${e.size})`, "btn primary"); if (e.torrent) link(e.torrent, "Torrent", "btn"); }
    // Not released yet: today's ISO has every desktop, so say which one to pick in it
    const today = e && !e.url && data.fallback, pick = { xfce: "Xfce", server: "No desktop" }[a.id] || "KDE Plasma";
    if (today) link(today.url, `Download ${today.name} (${today.size})`, "btn primary");
    one(".hint", answer).textContent = !e || e.url ? "" : `KittyLinux ${e.name} comes with ${data.next}.` + (today ? ` You can start today with the standard ISO: choose "${pick}" in the installer. kitty-update keeps it current.` : "");
    if (last && !still) { answer.classList.remove("swap"); void answer.offsetWidth; answer.classList.add("swap"); }
    last = key;
  };
  quiz.addEventListener("input", update);
  // Fills in what the browser tells about this computer. Nothing leaves the page.
  one("#detect").onclick = () => {
    const set = (n, v) => { const i = one(`input[name=${n}][value="${v}"]`, quiz); if (i) i.checked = true; }, found = [];
    const cores = navigator.hardwareConcurrency; if (cores) { one("#cores").value = Math.min(cores, 16); found.push(`${cores} processor threads`); }
    const ram = navigator.deviceMemory; if (ram) { set("ram", ram >= 8 ? 8 : ram >= 4 ? 4 : ram >= 2 ? 2 : 1); found.push(ram >= 8 ? "8 GB of memory or more" : `about ${ram} GB of memory`); }
    try {
      const gl = document.createElement("canvas").getContext("webgl"), x = gl.getExtension("WEBGL_debug_renderer_info"), name = gl.getParameter(x ? x.UNMASKED_RENDERER_WEBGL : gl.RENDERER);
      const gpu = /nvidia|geforce/i.test(name) ? (/RTX|GTX 16/i.test(name) ? "nvidia" : "nvidia-old") : /amd|radeon/i.test(name) ? "amd" : /intel/i.test(name) ? "intel" : /apple/i.test(name) ? "apple" : "";
      if (gpu === "apple") found.push("an Apple graphics chip"); else if (gpu) { set("gpu", gpu); found.push({ nvidia: "an NVIDIA card", "nvidia-old": "an NVIDIA card", amd: "AMD graphics", intel: "Intel graphics" }[gpu]); }
    } catch { /* no WebGL */ }
    one("#found").textContent = found.length ? `Found: ${found.join(", ")}. Browsers can't see the speed, so please check the rest.` : "This browser doesn't tell. Please answer by hand.";
    update();
  };
  one("#detect").hidden = false; answer.hidden = false; update();
}
