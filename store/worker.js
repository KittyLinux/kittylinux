// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 KittyLinux contributors
// The app store's server: counts views of app pages, and shows developers their numbers after a GitHub login.
// The apps and their owners aren't in here: they are in github.com/KittyLinux/kpm-packages, and the website has the list.

const SITE = "https://kittylinux.github.io";
const HOME = `${SITE}/kittylinux`;
const APP = /^[a-z0-9@_][a-zA-Z0-9@._+-]{0,99}$/;
const WEEK = 7 * 24 * 3600;

const esc = s => String(s ?? "").replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const hex = bytes => [...new Uint8Array(bytes)].map(b => b.toString(16).padStart(2, "0")).join("");
const base64url = bytes => btoa(String.fromCharCode(...new Uint8Array(bytes))).replaceAll("+", "-").replaceAll("/", "_").replaceAll("=", "");
const random = () => base64url(crypto.getRandomValues(new Uint8Array(32)));
const sha256 = text => crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
const today = (back = 0) => new Date(Date.now() - back * 86400000).toISOString().slice(0, 10);
const now = () => Math.floor(Date.now() / 1000);

const SAFE = {
  "content-security-policy": `default-src 'none'; style-src ${SITE}; font-src ${SITE}; img-src ${SITE}; script-src 'self'; connect-src https://api.github.com; form-action 'self' https://github.com; base-uri 'none'; frame-ancestors 'none'`,
  "x-content-type-options": "nosniff", "referrer-policy": "no-referrer", "strict-transport-security": "max-age=31536000", "cache-control": "no-store",
};
const cookie = (name, value, age) => `__Host-${name}=${value}; Path=/; Secure; HttpOnly; SameSite=Lax; Max-Age=${age}`;
const cookies = req => Object.fromEntries((req.headers.get("cookie") || "").split(/; */).map(c => [c.slice(0, c.indexOf("=")), c.slice(c.indexOf("=") + 1)]));
const answer = (body, status = 200, headers = {}) => new Response(body, { status, headers: { ...SAFE, ...headers } });
const go = (to, ...set) => { const r = answer(null, 302, { location: to }); set.forEach(c => r.headers.append("set-cookie", c)); return r; };

/** A list from the website, kept for 10 minutes. */
async function list(env, name) {
  try {
    const r = await fetch(`${env.LISTS || `${HOME}/apps`}/${name}.json`, { cf: { cacheTtl: 600, cacheEverything: true } });
    return r.ok ? await r.json() : null;
  } catch { return null; }
}

function page(title, body, status = 200) {
  return answer(`<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex">
<title>${esc(title)} · KittyLinux</title><link rel="icon" href="${HOME}/assets/favicon-32.png"><link rel="stylesheet" href="${HOME}/style.css"></head>
<body><header class="top"><div class="wrap"><a class="brand" href="${HOME}/index.html"><img src="${HOME}/assets/favicon-32.png" alt="" width="30" height="30"><span><span class="kitty">Kitty</span><span class="linux">Linux</span></span></a>
<nav><a href="${HOME}/apps.html">Apps</a><a href="/" aria-current="page">Developers</a><a href="${HOME}/docs-kpm.html#publish-your-own-app">Manual</a></nav></div></header>
<main><div class="page">${body}</div></main></body></html>`, status, { "content-type": "text/html; charset=utf-8" });
}

/** 30 days as bars. Drawn with attributes, because the page allows no inline styles. */
function chart(days, label) {
  const values = Array.from({ length: 30 }, (_, i) => Number(days?.[today(29 - i)]) || 0), top = Math.max(1, ...values);
  const bars = values.map((n, i) => { const h = n ? Math.max(3, Math.round((n / top) * 38)) : 1; return `<rect x="${i * 7}" y="${40 - h}" width="5" height="${h}"><title>${today(29 - i)}: ${n}</title></rect>`; }).join("");
  return `<svg class="chart" viewBox="0 0 210 40" width="210" height="40" role="img" aria-label="${esc(label)}: ${values.reduce((a, b) => a + b, 0)} in 30 days">${bars}</svg>`;
}

// ---------------------------------------------------------------- views

async function countView(req, env) {
  const headers = { "access-control-allow-origin": SITE };
  if (req.headers.get("origin") !== SITE) return answer("", 403);
  const app = (await req.text()).slice(0, 101);
  if (!APP.test(app)) return answer("", 400, headers);
  // Only to ignore reloads: the address is a key in memory for a minute, and isn't stored
  const { success } = await env.VIEWS.limit({ key: `${req.headers.get("cf-connecting-ip")} ${app}` });
  if (!success || /bot|crawl|spider|preview/i.test(req.headers.get("user-agent") || "bot")) return answer(null, 204, headers);
  const apps = await list(env, "recipes");
  if (!apps?.some(a => a[0] === app)) return answer("", 404, headers);
  await env.DB.prepare("INSERT INTO views (app, day, n) VALUES (?, ?, 1) ON CONFLICT (app, day) DO UPDATE SET n = n + 1").bind(app, today()).run();
  return answer(null, 204, headers);
}

// ---------------------------------------------------------------- login with GitHub

async function login(req, env) {
  const { success } = await env.LOGINS.limit({ key: `${req.headers.get("cf-connecting-ip")}` });
  if (!success) return page("Wait a moment", "<h1>Too many tries</h1><p>Wait a minute, then try again.</p>", 429);
  if (!env.GITHUB_CLIENT_ID || !env.GITHUB_CLIENT_SECRET) return page("Not ready", "<h1>The login isn't set up yet</h1>", 503);
  const state = random(), verifier = random();
  const to = new URL(`${env.GITHUB_WEB || "https://github.com"}/login/oauth/authorize`);
  // No scope: GitHub then only tells us what is public anyway
  to.search = new URLSearchParams({ client_id: env.GITHUB_CLIENT_ID, redirect_uri: `${new URL(req.url).origin}/callback`, state, code_challenge: base64url(await sha256(verifier)), code_challenge_method: "S256" });
  return go(to.href, cookie("login", `${state}.${verifier}`, 600));
}

async function callback(req, env, ctx) {
  const q = new URL(req.url).searchParams, [state, verifier] = (cookies(req)["__Host-login"] || "").split(".");
  const failed = text => { const r = page("Login failed", `<h1>The login didn't work</h1><p>${text}</p><p><a class="btn primary" href="/login">Try again</a></p>`, 400); r.headers.append("set-cookie", cookie("login", "", 0)); return r; };
  if (q.get("error")) return failed("You didn't allow it on GitHub. That's fine: nothing was saved.");
  if (!state || !verifier || q.get("state") !== state || !q.get("code")) return failed("The link is too old, or it didn't start here.");
  const web = env.GITHUB_WEB || "https://github.com", api = env.GITHUB_API || "https://api.github.com";
  let user, token;
  try {
    const r = await fetch(`${web}/login/oauth/access_token`, { method: "POST", headers: { accept: "application/json", "content-type": "application/json" },
      body: JSON.stringify({ client_id: env.GITHUB_CLIENT_ID, client_secret: env.GITHUB_CLIENT_SECRET, code: q.get("code"), redirect_uri: `${new URL(req.url).origin}/callback`, code_verifier: verifier }) });
    token = (await r.json()).access_token;
    if (!token) return failed("GitHub didn't accept it.");
    const u = await fetch(`${api}/user`, { headers: { authorization: `Bearer ${token}`, accept: "application/vnd.github+json", "user-agent": "kittylinux-store" } });
    user = await u.json();
    if (!u.ok || !/^[A-Za-z0-9-]{1,39}$/.test(user.login || "") || !Number.isInteger(user.id)) return failed("GitHub didn't say who you are.");
  } catch { return failed("GitHub can't be reached right now."); }
  // The GitHub token has done its job: it isn't stored, and is cancelled at once
  ctx.waitUntil(fetch(`${api}/applications/${env.GITHUB_CLIENT_ID}/token`, { method: "DELETE", body: JSON.stringify({ access_token: token }),
    headers: { authorization: `Basic ${btoa(`${env.GITHUB_CLIENT_ID}:${env.GITHUB_CLIENT_SECRET}`)}`, accept: "application/vnd.github+json", "content-type": "application/json", "user-agent": "kittylinux-store" } }).catch(() => {}));
  const session = random();
  await env.DB.prepare("INSERT INTO sessions (token, github_id, login, expires) VALUES (?, ?, ?, ?)").bind(hex(await sha256(session)), user.id, user.login, now() + WEEK).run();
  return go("/", cookie("session", session, WEEK), cookie("login", "", 0));
}

async function who(req, env) {
  const session = cookies(req)["__Host-session"];
  if (!session || session.length > 60) return null;
  return env.DB.prepare("SELECT token, github_id, login FROM sessions WHERE token = ? AND expires > ?").bind(hex(await sha256(session)), now()).first();
}

async function logout(req, env, everywhere) {
  if (req.headers.get("origin") !== new URL(req.url).origin) return answer("", 403);
  const me = await who(req, env);
  if (me) await (everywhere ? env.DB.prepare("DELETE FROM sessions WHERE github_id = ?").bind(me.github_id) : env.DB.prepare("DELETE FROM sessions WHERE token = ?").bind(me.token)).run();
  return go("/", cookie("session", "", 0));
}

// ---------------------------------------------------------------- the dashboard

async function dashboard(req, env) {
  const me = await who(req, env);
  if (!me) return page("Developers", `<h1>For developers</h1><p class="lead">See how many people look at your apps and download them, and how your requests are doing.</p>
<div class="cta"><a class="btn primary" href="/login">Log in with GitHub</a><a class="btn" href="${HOME}/publish.html">Publish your app</a></div>
<p class="hint">GitHub only tells us your public name. We store that name for 7 days, so you stay logged in: no password, no email address, no tracking.</p>`);
  const [recipes, downloads] = await Promise.all([list(env, "recipes"), list(env, "downloads")]);
  const mine = (recipes || []).filter(a => typeof a[6] === "string" && a[6].toLowerCase() === me.login.toLowerCase()).slice(0, 80);
  const views = {};
  if (mine.length) {
    const { results } = await env.DB.prepare(`SELECT app, day, n FROM views WHERE app IN (${mine.map(() => "?").join(",")})`).bind(...mine.map(a => a[0])).all();
    for (const r of results) { const v = (views[r.app] ??= { total: 0, days: {} }); v.total += r.n; v.days[r.day] = r.n; }
  }
  const rows = mine.map(a => { const v = views[a[0]] || { total: 0, days: {} }, d = downloads?.apps?.[a[0]] || { total: 0, days: {} };
    return `<section class="stat"><h2><a href="${HOME}/app.html?from=recipes&amp;name=${encodeURIComponent(a[0])}">${esc(a[5] || a[0])}</a> <small>${esc(a[1])}</small></h2>
<div class="cols"><div><p class="big">${v.total.toLocaleString("en")}</p><p class="hint">views, ${(v.days[today()] || 0).toLocaleString("en")} today</p>${chart(v.days, "Views")}</div>
<div><p class="big">${Number(d.total || 0).toLocaleString("en")}</p><p class="hint">downloads, counted once a day</p>${chart(d.days, "Downloads")}</div></div></section>`; }).join("");
  return page("Your apps", `<h1>Hello, ${esc(me.login)}</h1>
${recipes ? rows || `<p class="lead">You have no apps in the store yet.</p>` : `<p class="notice">The list of apps can't be loaded right now. Try again in a minute.</p>`}
<section><h2>Your requests</h2><ul id="requests" class="rows" data-login="${esc(me.login)}"><li><span>Loading...</span></li></ul></section>
<section><h2>Next</h2><p>Bring a new version with <code>kpm dev update</code>, or a new app with <code>kpm dev make</code>. <a href="${HOME}/docs-kpm.html#publish-your-own-app">How it works</a></p>
<div class="cta"><form method="post" action="/logout"><button class="btn">Log out</button></form><form method="post" action="/forget"><button class="btn">Log out everywhere and delete my name</button></form></div></section>
<script src="/dashboard.js" defer></script>`);
}

// Runs in the developer's browser: their requests are public on GitHub
const SCRIPT = `"use strict";
(async () => {
  const box = document.querySelector("#requests"), say = t => { const li = document.createElement("li"), s = document.createElement("span"); s.textContent = t; li.append(s); box.replaceChildren(li); };
  try {
    const q = "repo:KittyLinux/kpm-packages type:pr author:" + box.dataset.login;
    const r = await fetch("https://api.github.com/search/issues?per_page=20&sort=created&q=" + encodeURIComponent(q), { headers: { accept: "application/vnd.github+json" } });
    if (!r.ok) throw 0;
    const { items } = await r.json();
    if (!items.length) return say("None yet.");
    box.replaceChildren(...items.map(i => {
      const li = document.createElement("li"), s = document.createElement("small"), a = document.createElement("a");
      s.textContent = i.pull_request.merged_at ? "In the store" : i.state === "open" ? "Waiting" : "Closed";
      a.textContent = i.title; a.href = "https://github.com/KittyLinux/kpm-packages/pull/" + Number(i.number); li.append(s, a); return li;
    }));
  } catch { say("GitHub can't be reached right now."); }
})();
`;

export default {
  async fetch(req, env, ctx) {
    const { pathname } = new URL(req.url), route = `${req.method} ${pathname}`;
    try {
      switch (route) {
        case "GET /": return await dashboard(req, env);
        case "GET /login": return await login(req, env);
        case "GET /callback": return await callback(req, env, ctx);
        case "POST /logout": return await logout(req, env, false);
        case "POST /forget": return await logout(req, env, true);
        case "POST /view": return await countView(req, env);
        case "GET /dashboard.js": return answer(SCRIPT, 200, { "content-type": "text/javascript; charset=utf-8" });
      }
      return page("Not found", "<h1>Nothing here</h1><p><a href=\"/\">Back</a></p>", 404);
    } catch {
      return page("Error", "<h1>Something went wrong</h1><p>Try again in a minute.</p>", 500);
    }
  },
  async scheduled(event, env) {
    await env.DB.batch([env.DB.prepare("DELETE FROM sessions WHERE expires <= ?").bind(now()), env.DB.prepare("DELETE FROM views WHERE day < ?").bind(today(400))]);
  },
};
