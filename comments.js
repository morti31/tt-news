// Reader comments for news and analysis pages. Anyone can post (name and comment, no account); every comment waits in a
// queue until Tom approves it at /admin/comments, which asks for the COMMENTS_KEY secret. Stored in one Durable Object
// with SQLite storage, so nothing else needs setting up in Cloudflare.
//
//   GET  /api/comments?page=/news/<slug>        -> { comments: [{ id, name, text, at }] }   (approved only)
//   POST /api/comments  { page, name, text, email_confirm (honeypot, must be empty) } -> { ok, pending: true }
//   GET  /admin/comments                          -> the moderation page (password form)
//   POST /api/comments/admin { key, action: list | approve | delete, id }
import { DurableObject } from "cloudflare:workers";

// Pages are served at /news/<slug>; the old /news/<slug>.html form is accepted and stored under the clean address
const PAGE = /^\/news\/[a-z0-9-]{1,140}(\.html)?\/?$/;
const key = (p) => p.replace(/\.html$|\/$/, "");
const clean = (s, n) => String(s || "").replace(/[\u0000-\u0008\u000B-\u001F\u007F]/g, "").trim().slice(0, n);

export class Comments extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    this.sql = ctx.storage.sql;
    this.sql.exec(`CREATE TABLE IF NOT EXISTS c (id INTEGER PRIMARY KEY AUTOINCREMENT, page TEXT, name TEXT, text TEXT, at TEXT,
      status TEXT DEFAULT 'pending', ip TEXT)`);
    this.sql.exec("CREATE INDEX IF NOT EXISTS c_page ON c(page, status)");
  }
  list(page) {
    return this.sql.exec("SELECT id, name, text, at FROM c WHERE page IN (?, ?) AND status = 'approved' ORDER BY id", page, page + ".html").toArray();
  }
  add(page, name, text, ip) {
    const since = new Date(Date.now() - 10 * 60 * 1000).toISOString();
    const recent = this.sql.exec("SELECT COUNT(*) AS n FROM c WHERE ip = ? AND at > ?", ip, since).one().n;
    if (recent >= 3) return { ok: false, error: "Too many comments in a short time. Please try again later." };
    const queued = this.sql.exec("SELECT COUNT(*) AS n FROM c WHERE status = 'pending'").one().n;
    if (queued >= 500) return { ok: false, error: "Comments are paused while we catch up. Please try again later." };
    this.sql.exec("INSERT INTO c (page, name, text, at, ip) VALUES (?, ?, ?, ?, ?)", page, name, text, new Date().toISOString(), ip);
    return { ok: true, pending: true };
  }
  pending() {
    return this.sql.exec("SELECT id, page, name, text, at FROM c WHERE status = 'pending' ORDER BY id").toArray();
  }
  approved(n) {
    return this.sql.exec("SELECT id, page, name, text, at FROM c WHERE status = 'approved' ORDER BY id DESC LIMIT ?", n).toArray();
  }
  approve(id) { this.sql.exec("UPDATE c SET status = 'approved', ip = NULL WHERE id = ?", id); return { ok: true }; }
  remove(id) { this.sql.exec("DELETE FROM c WHERE id = ?", id); return { ok: true }; }
}

const out = (data, status = 200) => new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" } });

async function ipHash(req) {
  const ip = req.headers.get("CF-Connecting-IP") || "";
  const d = await crypto.subtle.digest("SHA-256", new TextEncoder().encode("eleven-comments:" + ip));
  return [...new Uint8Array(d)].slice(0, 12).map((b) => b.toString(16).padStart(2, "0")).join("");
}

function same(a, b) {
  if (!a || !b || a.length !== b.length) return false;
  let x = 0;
  for (let i = 0; i < a.length; i++) x |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return x === 0;
}

export async function comments(req, env, url) {
  if (!env.COMMENTS) return out({ error: "Comments are not available" }, 503);
  const db = env.COMMENTS.get(env.COMMENTS.idFromName("all"));
  if (url.pathname === "/admin/comments") return new Response(ADMIN, { headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store", "X-Robots-Tag": "noindex" } });
  if (url.pathname === "/api/comments" && req.method === "GET") {
    const page = url.searchParams.get("page") || "";
    if (!PAGE.test(page)) return out({ error: "Unknown page" }, 400);
    return out({ comments: await db.list(key(page)) });
  }
  if (url.pathname === "/api/comments" && req.method === "POST") {
    let b;
    try { b = await req.json(); } catch { return out({ ok: false, error: "Bad request" }, 400); }
    if (b.email_confirm) return out({ ok: true, pending: true });   // honeypot: bots fill every field
    const page = String(b.page || ""), name = clean(b.name, 40), text = clean(b.text, 1500);
    if (!PAGE.test(page)) return out({ ok: false, error: "Unknown page" }, 400);
    if (name.length < 2 || text.length < 3) return out({ ok: false, error: "Please add your name and a comment." }, 400);
    if ((text.match(/https?:\/\//gi) || []).length > 2) return out({ ok: false, error: "Please include no more than two links." }, 400);
    return out(await db.add(key(page), name, text, await ipHash(req)));
  }
  if (url.pathname === "/api/comments/admin" && req.method === "POST") {
    let b;
    try { b = await req.json(); } catch { return out({ error: "Bad request" }, 400); }
    if (!env.COMMENTS_KEY || !same(String(b.key || ""), env.COMMENTS_KEY)) return out({ error: "Wrong password" }, 403);
    const id = Number(b.id);
    if (b.action === "approve" && id) return out(await db.approve(id));
    if (b.action === "delete" && id) return out(await db.remove(id));
    return out({ pending: await db.pending(), approved: await db.approved(50) });
  }
  return out({ error: "Not found" }, 404);
}

const ADMIN = `<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex"><title>Comments | Eleven</title>
<style>body{font:16px/1.5 system-ui,sans-serif;max-width:760px;margin:24px auto;padding:0 16px;color:#17202b}h1{font-size:24px}
.c{border:1px solid #ddd;border-radius:10px;padding:12px 14px;margin:10px 0}.c p{margin:6px 0;white-space:pre-wrap}.m{font-size:13px;color:#667}
button{font:inherit;padding:6px 12px;border-radius:8px;border:1px solid #888;background:#fff;cursor:pointer;margin-right:6px}.ok{background:#3f9a4b;color:#fff;border-color:#3f9a4b}
input{font:inherit;padding:8px;border:1px solid #888;border-radius:8px}</style></head><body>
<h1>Comments waiting</h1><form id="f"><input id="k" type="password" placeholder="Password" autocomplete="current-password"> <button>Open</button></form>
<div id="q"></div><h2>Recently approved</h2><div id="a"></div>
<script>
const esc=s=>String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
let key=sessionStorage.getItem("ck")||"";
async function call(b){const r=await fetch("/api/comments/admin",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({key,...b})});return r.json();}
const card=(c,btns)=>'<div class="c"><div class="m">'+esc(c.name)+' · '+new Date(c.at).toLocaleString("en-GB")+' · <a href="'+esc(c.page)+'">'+esc(c.page)+'</a></div><p>'+esc(c.text)+'</p>'+btns(c)+'</div>';
async function load(){const d=await call({action:"list"});if(d.error){document.getElementById("q").textContent=d.error;return;}
sessionStorage.setItem("ck",key);document.getElementById("f").hidden=true;
document.getElementById("q").innerHTML=d.pending.length?d.pending.map(c=>card(c,c=>'<button class="ok" data-a="approve" data-id="'+c.id+'">Approve</button><button data-a="delete" data-id="'+c.id+'">Delete</button>')).join(""):"<p>Nothing waiting.</p>";
document.getElementById("a").innerHTML=d.approved.map(c=>card(c,c=>'<button data-a="delete" data-id="'+c.id+'">Delete</button>')).join("")||"<p>None yet.</p>";}
document.getElementById("f").onsubmit=e=>{e.preventDefault();key=document.getElementById("k").value;load();};
document.addEventListener("click",async e=>{const b=e.target.closest("button[data-a]");if(!b)return;if(b.dataset.a==="delete"&&!confirm("Delete this comment for good?"))return;await call({action:b.dataset.a,id:b.dataset.id});load();});
if(key)load();
</script></body></html>`;
