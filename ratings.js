// Players' score for the equipment hub (phase 2, Tom, 24 December 2026): readers who have played with a blade or rubber
// say whether they'd recommend it and, if they like, rate its speed, spin and control from 1 to 5. Numbers only, no text,
// so nothing needs moderating. One rating per product per reader (a hashed IP, kept only to stop repeat votes), and at
// most 30 ratings a day from one address. Stored in one Durable Object with SQLite storage, like the comments.
//
//   GET  /api/ratings?p=<product slug>  -> { n, rec, speed: { n, avg }, spin, control, levels: { beginner, club, advanced }, mine }
//   GET  /api/ratings/all               -> { "<slug>": { n, rec } }   (every product with a rating)
//   POST /api/ratings { p, rec: 1 | 0, speed?, spin?, control?, level?, played: true, website (honeypot, must be empty) }
import { DurableObject } from "cloudflare:workers";

const SLUG = /^[a-z0-9-]{3,80}$/;
const ATTRS = ["speed", "spin", "control"];
const LEVELS = ["beginner", "club", "advanced"];

export class Ratings extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    this.sql = ctx.storage.sql;
    this.sql.exec(`CREATE TABLE IF NOT EXISTS r (slug TEXT, ip TEXT, rec INTEGER, speed INTEGER, spin INTEGER, control INTEGER,
      level TEXT, at TEXT, PRIMARY KEY (slug, ip))`);
    this.sql.exec("CREATE INDEX IF NOT EXISTS r_ip ON r(ip, at)");
  }
  summary(slug, ip) {
    const row = this.sql.exec(`SELECT COUNT(*) AS n, SUM(rec) AS rec,
      COUNT(speed) AS sn, AVG(speed) AS sa, COUNT(spin) AS pn, AVG(spin) AS pa, COUNT(control) AS cn, AVG(control) AS ca,
      SUM(level = 'beginner') AS lb, SUM(level = 'club') AS lc, SUM(level = 'advanced') AS la FROM r WHERE slug = ?`, slug).one();
    const mine = ip ? this.sql.exec("SELECT rec, speed, spin, control, level FROM r WHERE slug = ? AND ip = ?", slug, ip).toArray()[0] || null : null;
    const r1 = (x) => (x == null ? null : Math.round(x * 10) / 10);
    return { n: row.n, rec: row.rec || 0, speed: { n: row.sn, avg: r1(row.sa) }, spin: { n: row.pn, avg: r1(row.pa) },
             control: { n: row.cn, avg: r1(row.ca) }, levels: { beginner: row.lb || 0, club: row.lc || 0, advanced: row.la || 0 }, mine };
  }
  all() {
    const out = {};
    for (const x of this.sql.exec("SELECT slug, COUNT(*) AS n, SUM(rec) AS rec FROM r GROUP BY slug").toArray()) out[x.slug] = { n: x.n, rec: x.rec || 0 };
    return out;
  }
  add(slug, ip, v) {
    const since = new Date(Date.now() - 24 * 3600 * 1000).toISOString();
    if (this.sql.exec("SELECT COUNT(*) AS n FROM r WHERE ip = ? AND at > ?", ip, since).one().n >= 30)
      return { ok: false, error: "That's a lot of ratings in one day. Please try again tomorrow." };
    this.sql.exec(`INSERT INTO r (slug, ip, rec, speed, spin, control, level, at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
      ON CONFLICT (slug, ip) DO UPDATE SET rec = excluded.rec, speed = excluded.speed, spin = excluded.spin,
      control = excluded.control, level = excluded.level, at = excluded.at`,
      slug, ip, v.rec, v.speed, v.spin, v.control, v.level, new Date().toISOString());
    return { ok: true, ...this.summary(slug, ip) };
  }
}

const out = (data, status = 200, cache = "no-store") =>
  new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": cache } });

async function ipHash(req) {
  const ip = req.headers.get("CF-Connecting-IP") || "";
  const d = await crypto.subtle.digest("SHA-256", new TextEncoder().encode("eleven-ratings:" + ip));
  return [...new Uint8Array(d)].slice(0, 12).map((b) => b.toString(16).padStart(2, "0")).join("");
}

// Only products the site has a page for can be rated (the list comes from the built /equipment/data.json)
let known = null, knownAt = 0;
async function products(env, url) {
  if (known && Date.now() - knownAt < 10 * 60 * 1000) return known;
  try {
    const d = await env.ASSETS.fetch(new Request(new URL("/equipment/data.json", url))).then((r) => r.json());
    known = new Set((d.products || []).map((p) => p.slug)); knownAt = Date.now();
  } catch (e) { known = known || new Set(); }
  return known;
}

export async function ratings(req, env, url) {
  if (!env.RATINGS) return out({ error: "Ratings are not available" }, 503);
  const db = env.RATINGS.get(env.RATINGS.idFromName("all"));
  if (url.pathname === "/api/ratings/all" && req.method === "GET") return out(await db.all(), 200, "public, max-age=300");
  if (url.pathname === "/api/ratings" && req.method === "GET") {
    const slug = url.searchParams.get("p") || "";
    if (!SLUG.test(slug)) return out({ error: "Unknown product" }, 400);
    return out(await db.summary(slug, await ipHash(req)));
  }
  if (url.pathname === "/api/ratings" && req.method === "POST") {
    let b;
    try { b = await req.json(); } catch { return out({ ok: false, error: "Bad request" }, 400); }
    if (b.website) return out({ ok: true });   // honeypot
    const slug = String(b.p || "");
    if (!SLUG.test(slug) || !(await products(env, url)).has(slug)) return out({ ok: false, error: "Unknown product" }, 400);
    if (b.played !== true) return out({ ok: false, error: "Please confirm you've played with it." }, 400);
    if (b.rec !== 1 && b.rec !== 0) return out({ ok: false, error: "Please say whether you'd recommend it." }, 400);
    const v = { rec: b.rec, level: LEVELS.includes(b.level) ? b.level : null };
    for (const a of ATTRS) { const x = Number(b[a]); v[a] = Number.isInteger(x) && x >= 1 && x <= 5 ? x : null; }
    return out(await db.add(slug, await ipHash(req), v));
  }
  return out({ error: "Not found" }, 404);
}
