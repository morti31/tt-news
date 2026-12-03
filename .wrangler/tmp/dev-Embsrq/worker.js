var __defProp = Object.defineProperty;
var __name = (target, value) => __defProp(target, "name", { value, configurable: true });

// comments.js
import { DurableObject } from "cloudflare:workers";
var PAGE = /^\/news\/[a-z0-9-]{1,140}\.html$/;
var clean = /* @__PURE__ */ __name((s, n) => String(s || "").replace(/[\u0000-\u0008\u000B-\u001F\u007F]/g, "").trim().slice(0, n), "clean");
var Comments = class extends DurableObject {
  static {
    __name(this, "Comments");
  }
  constructor(ctx, env) {
    super(ctx, env);
    this.sql = ctx.storage.sql;
    this.sql.exec(`CREATE TABLE IF NOT EXISTS c (id INTEGER PRIMARY KEY AUTOINCREMENT, page TEXT, name TEXT, text TEXT, at TEXT,
      status TEXT DEFAULT 'pending', ip TEXT)`);
    this.sql.exec("CREATE INDEX IF NOT EXISTS c_page ON c(page, status)");
  }
  list(page2) {
    return this.sql.exec("SELECT id, name, text, at FROM c WHERE page = ? AND status = 'approved' ORDER BY id", page2).toArray();
  }
  add(page2, name, text, ip) {
    const since = new Date(Date.now() - 10 * 60 * 1e3).toISOString();
    const recent = this.sql.exec("SELECT COUNT(*) AS n FROM c WHERE ip = ? AND at > ?", ip, since).one().n;
    if (recent >= 3) return { ok: false, error: "Too many comments in a short time. Please try again later." };
    const queued = this.sql.exec("SELECT COUNT(*) AS n FROM c WHERE status = 'pending'").one().n;
    if (queued >= 500) return { ok: false, error: "Comments are paused while we catch up. Please try again later." };
    this.sql.exec("INSERT INTO c (page, name, text, at, ip) VALUES (?, ?, ?, ?, ?)", page2, name, text, (/* @__PURE__ */ new Date()).toISOString(), ip);
    return { ok: true, pending: true };
  }
  pending() {
    return this.sql.exec("SELECT id, page, name, text, at FROM c WHERE status = 'pending' ORDER BY id").toArray();
  }
  approved(n) {
    return this.sql.exec("SELECT id, page, name, text, at FROM c WHERE status = 'approved' ORDER BY id DESC LIMIT ?", n).toArray();
  }
  approve(id) {
    this.sql.exec("UPDATE c SET status = 'approved', ip = NULL WHERE id = ?", id);
    return { ok: true };
  }
  remove(id) {
    this.sql.exec("DELETE FROM c WHERE id = ?", id);
    return { ok: true };
  }
};
var out = /* @__PURE__ */ __name((data, status = 200) => new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" } }), "out");
async function ipHash(req) {
  const ip = req.headers.get("CF-Connecting-IP") || "";
  const d = await crypto.subtle.digest("SHA-256", new TextEncoder().encode("eleven-comments:" + ip));
  return [...new Uint8Array(d)].slice(0, 12).map((b) => b.toString(16).padStart(2, "0")).join("");
}
__name(ipHash, "ipHash");
function same(a, b) {
  if (!a || !b || a.length !== b.length) return false;
  let x = 0;
  for (let i = 0; i < a.length; i++) x |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return x === 0;
}
__name(same, "same");
async function comments(req, env, url) {
  if (!env.COMMENTS) return out({ error: "Comments are not available" }, 503);
  const db = env.COMMENTS.get(env.COMMENTS.idFromName("all"));
  if (url.pathname === "/admin/comments") return new Response(ADMIN, { headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store", "X-Robots-Tag": "noindex" } });
  if (url.pathname === "/api/comments" && req.method === "GET") {
    const page2 = url.searchParams.get("page") || "";
    if (!PAGE.test(page2)) return out({ error: "Unknown page" }, 400);
    return out({ comments: await db.list(page2) });
  }
  if (url.pathname === "/api/comments" && req.method === "POST") {
    let b;
    try {
      b = await req.json();
    } catch {
      return out({ ok: false, error: "Bad request" }, 400);
    }
    if (b.email_confirm) return out({ ok: true, pending: true });
    const page2 = String(b.page || ""), name = clean(b.name, 40), text = clean(b.text, 1500);
    if (!PAGE.test(page2)) return out({ ok: false, error: "Unknown page" }, 400);
    if (name.length < 2 || text.length < 3) return out({ ok: false, error: "Please add your name and a comment." }, 400);
    if ((text.match(/https?:\/\//gi) || []).length > 2) return out({ ok: false, error: "Please include no more than two links." }, 400);
    return out(await db.add(page2, name, text, await ipHash(req)));
  }
  if (url.pathname === "/api/comments/admin" && req.method === "POST") {
    let b;
    try {
      b = await req.json();
    } catch {
      return out({ error: "Bad request" }, 400);
    }
    if (!env.COMMENTS_KEY || !same(String(b.key || ""), env.COMMENTS_KEY)) return out({ error: "Wrong password" }, 403);
    const id = Number(b.id);
    if (b.action === "approve" && id) return out(await db.approve(id));
    if (b.action === "delete" && id) return out(await db.remove(id));
    return out({ pending: await db.pending(), approved: await db.approved(50) });
  }
  return out({ error: "Not found" }, 404);
}
__name(comments, "comments");
var ADMIN = `<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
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
const card=(c,btns)=>'<div class="c"><div class="m">'+esc(c.name)+' \xB7 '+new Date(c.at).toLocaleString("en-GB")+' \xB7 <a href="'+esc(c.page)+'">'+esc(c.page)+'</a></div><p>'+esc(c.text)+'</p>'+btns(c)+'</div>';
async function load(){const d=await call({action:"list"});if(d.error){document.getElementById("q").textContent=d.error;return;}
sessionStorage.setItem("ck",key);document.getElementById("f").hidden=true;
document.getElementById("q").innerHTML=d.pending.length?d.pending.map(c=>card(c,c=>'<button class="ok" data-a="approve" data-id="'+c.id+'">Approve</button><button data-a="delete" data-id="'+c.id+'">Delete</button>')).join(""):"<p>Nothing waiting.</p>";
document.getElementById("a").innerHTML=d.approved.map(c=>card(c,c=>'<button data-a="delete" data-id="'+c.id+'">Delete</button>')).join("")||"<p>None yet.</p>";}
document.getElementById("f").onsubmit=e=>{e.preventDefault();key=document.getElementById("k").value;load();};
document.addEventListener("click",async e=>{const b=e.target.closest("button[data-a]");if(!b)return;if(b.dataset.a==="delete"&&!confirm("Delete this comment for good?"))return;await call({action:b.dataset.a,id:b.dataset.id});load();});
if(key)load();
<\/script></body></html>`;

// worker.js
var WTT = "https://wtt-website-api-vm-frontdoor-hhaec5epbhdyfugz.a01.azurefd.net/liveeventsapi/api/cms";
var HEADERS = { Origin: "https://www.worldtabletennis.com", Referer: "https://www.worldtabletennis.com/", Accept: "application/json" };
var FIXES = {
  "Bo Fang": "Fang Bo",
  "Jian Zeng": "Zeng Jian",
  "Felix Lebrun": "F\xE9lix Lebrun",
  "Anton Kallberg": "Anton K\xE4llberg",
  "Joao Geraldo": "Jo\xE3o Geraldo",
  "Bernadette Szocs": "Bernadette Sz\u0151cs",
  "Ying Han": "Han Ying",
  "Peng Yu-Han": "Peng Yu-han"
};
var cap = /* @__PURE__ */ __name((s) => s.toLowerCase().replace(/(^|[ -])(\p{L})/gu, (m, a, b) => a + b.toUpperCase()), "cap");
var FAMILY_FIRST = /* @__PURE__ */ new Set(["CHN", "TPE", "KOR", "HKG", "MAC", "PRK"]);
var NAMES = null;
async function loadNames(env, origin) {
  if (NAMES) return;
  try {
    const d = await (await env.ASSETS.fetch(new Request(origin + "/data/names-live.json"))).json();
    NAMES = { fixes: d.fixes || {}, family: new Set(d.family_first || []) };
  } catch (e) {
    NAMES = { fixes: {}, family: FAMILY_FIRST };
  }
}
__name(loadNames, "loadNames");
function playerName(raw, org) {
  const words = String(raw || "").trim().split(/\s+/);
  const isFamily = /* @__PURE__ */ __name((w) => w === w.toUpperCase() && /\p{L}/u.test(w), "isFamily");
  const family = words.filter(isFamily).map(cap).join(" ");
  const given = words.filter((w) => !isFamily(w)).join(" ");
  const full = ((NAMES && NAMES.family || FAMILY_FIRST).has(org) ? `${family} ${given}` : `${given} ${family}`).trim();
  return NAMES && NAMES.fixes[full] || FIXES[full] || full;
}
__name(playerName, "playerName");
function label(desc) {
  const [ev, round] = String(desc || "").split(" - ");
  const r = round && round.toLowerCase().replace(/^round of (\d+)$/, "last $1").replace(/finals$/, "final");
  return [ev && ev[0] + ev.slice(1).toLowerCase(), r].filter(Boolean).join(", ");
}
__name(label, "label");
var pairs = /* @__PURE__ */ __name((s) => String(s || "").split(",").filter(Boolean).map((g) => g.split("-").map(Number)), "pairs");
function utc(s) {
  const m = /^(\d+)\/(\d+)\/(\d+) (\d+):(\d+)/.exec(s || "");
  return m ? `${m[3]}-${m[1].padStart(2, "0")}-${m[2].padStart(2, "0")}T${m[4].padStart(2, "0")}:${m[5]}:00Z` : null;
}
__name(utc, "utc");
var MEMO = {};
async function assetJson(env, origin, path, ttl = 6e4) {
  const m = MEMO[path], now = Date.now();
  if (m && now - m.t < ttl) return m.v;
  const v = await (await env.ASSETS.fetch(new Request(origin + path))).json();
  MEMO[path] = { t: now, v };
  return v;
}
__name(assetJson, "assetJson");
async function rankMap(env, origin, ctx) {
  try {
    const m = MEMO.rankmap;
    if (m && Date.now() - m.t < 3e5) return m.v;
    const data = await assetJson(env, origin, "/data/rankings.json", 3e5);
    const out2 = {};
    for (const g of ["men", "women"]) for (const p of data[g] || []) if (p.ittf_id) out2[String(p.ittf_id)] = p.rank;
    MEMO.rankmap = { t: Date.now(), v: out2 };
    return out2;
  } catch (e) {
    return {};
  }
}
__name(rankMap, "rankMap");
function finish(t) {
  const d = /^(\d+):(\d\d):(\d\d)$/.exec(t && t.duration || "");
  const st = utc(t && t.startDateUTC);
  if (!d || !st) return {};
  const secs = +d[1] * 3600 + +d[2] * 60 + +d[3];
  return secs > 0 ? { end: new Date(Date.parse(st) + secs * 1e3).toISOString() } : {};
}
__name(finish, "finish");
var gameOver = /* @__PURE__ */ __name((g) => Math.max(g[0], g[1]) >= 11 && Math.abs(g[0] - g[1]) >= 2, "gameOver");
function teamMatch(card, td) {
  const tie = ((card.teamParentData || {}).extended_info || {}).matches;
  if (!Array.isArray(tie) || !tie.length) return null;
  const comps = card.competitiors || [], orgs = comps.map((c) => String(c.competitiorOrg || "").toUpperCase());
  const known = {};
  for (const t of td && td.ties || []) for (const r of t.rubbers || []) known[String(r.code).replace(/-+$/, "")] = r.kind;
  const byGames = td ? td.format === "games" : /mixed team/i.test(String(card.subEventDescription || ""));
  const rubbers = [], tot = [0, 0], won = [0, 0];
  for (const x of tie) {
    const mr = x.match_result;
    if (!mr || !mr.competitiors || mr.competitiors.length !== 2) continue;
    const ro = mr.competitiors.map((c) => String(c.competitiorOrg || ((c.players || [])[0] || {}).playerOrgCode || "").toUpperCase());
    const liveR = mr.resultStatus !== "OFFICIAL";
    let gs = pairs(liveR ? mr.gameScores : mr.resultsGameScores || mr.gameScores).filter(([a, b]) => a || b);
    if (!gs.length) continue;
    let sides = mr.competitiors.map((c, i) => ({ name: (c.players || []).map((p) => playerName(p.playerName, p.playerOrgCode || ro[i])).join(" / "), nat: ro[i] }));
    if (ro[0] === orgs[1] || ro[1] === orgs[0]) {
      sides = sides.reverse();
      gs = gs.map((g) => [g[1], g[0]]);
    }
    const sc = [gs.filter((g) => gameOver(g) && g[0] > g[1]).length, gs.filter((g) => gameOver(g) && g[1] > g[0]).length];
    const n = ((mr.competitiors[0] || {}).players || []).length;
    rubbers.push({
      code: fullCode(mr.documentCode),
      kind: known[String(mr.documentCode).replace(/-+$/, "")] || (n === 2 ? "Doubles" : "Singles"),
      sides,
      games: gs,
      score: sc,
      status: liveR ? "live" : "final"
    });
    tot[0] += sc[0];
    tot[1] += sc[1];
    if (!liveR && sc[0] !== sc[1]) won[sc[0] > sc[1] ? 0 : 1]++;
  }
  const teamName = /* @__PURE__ */ __name((i) => (td && td.teams && td.teams[orgs[i]] || {}).name || String(comps[i].competitiorName || orgs[i]).replace(/\s+\d+$/, ""), "teamName");
  return { sides: orgs.map((o, i) => ({ name: teamName(i), nat: o })), score: byGames ? tot : won, games: [], rubbers, team: true };
}
__name(teamMatch, "teamMatch");
function match(card, ranks = {}, venue = false, td = null) {
  if (!card || !card.competitiors) return null;
  const comps = card.competitiors;
  const live2 = card.resultStatus !== "OFFICIAL";
  let games = pairs(live2 ? card.gameScores : card.resultsGameScores || card.gameScores);
  if (live2) games = games.slice(0, Math.max(1, Number(card.currentGameNumber) || 1));
  else games = games.filter(([a, b]) => a || b);
  const server = card.action && card.action.serverNext ? comps.findIndex((c) => c.competitiorId === card.action.serverNext) : -1;
  return {
    code: card.documentCode,
    label: label(card.subEventDescription),
    table: venue && card.venueName || card.tableName || null,
    status: live2 ? "live" : "final",
    game: Number(card.currentGameNumber) || null,
    sides: comps.map((c) => {
      const players = c.players || [];
      const rank = players.length <= 1 ? ranks[String(players[0] && players[0].playerId || c.competitiorId)] : void 0;
      return {
        name: players.map((p) => playerName(p.playerName, p.playerOrgCode || c.competitiorOrg)).join(" / ") || playerName(c.competitiorName, c.competitiorOrg),
        nat: c.competitiorOrg,
        ...rank ? { rank } : {}
      };
    }),
    score: pairs((card.overallScores || card.resultOverallScores || "0-0").replace(/,/g, ""))[0] || [0, 0],
    games,
    server: server >= 0 ? server : null,
    start: utc(card.matchDateTime && card.matchDateTime.startDateUTC),
    ...live2 ? {} : finish(card.matchDateTime),
    ...teamMatch(card, td) || {}
  };
}
__name(match, "match");
async function teamData(env, origin, eventId) {
  try {
    return await assetJson(env, origin, `/data/teams/${eventId}.json`, 3e5);
  } catch (e) {
    return null;
  }
}
__name(teamData, "teamData");
async function cached(url, ctx, ttl) {
  const cache = caches.default, key = new Request(url);
  const hit = await cache.match(key);
  if (hit) return hit.json();
  const r = await fetch(url, { headers: HEADERS });
  if (!r.ok) throw new Error(`WTT ${r.status}`);
  const text = await r.text();
  ctx.waitUntil(cache.put(key, new Response(text, { headers: { "Content-Type": "application/json", "Cache-Control": `max-age=${ttl}` } })));
  return JSON.parse(text);
}
__name(cached, "cached");
async function oneTable(eventId, env, origin) {
  try {
    const sched = await assetJson(env, origin, "/data/schedule.json");
    const t = new Set((sched.fixtures || []).filter((f) => f.id.startsWith(`wtt-${eventId}-`) && f.detail).map((f) => f.detail));
    return t.size === 1;
  } catch (e) {
    return false;
  }
}
__name(oneTable, "oneTable");
var fullCode = /* @__PURE__ */ __name((c) => c ? String(c).toUpperCase().padEnd(42, "-") : c, "fullCode");
async function live(eventId, ctx, env, origin, all = false) {
  const [now, done, ranks] = await Promise.all([
    cached(`${WTT}/GetLiveResult?EventId=${eventId}&include_match_card=true`, ctx, 8),
    cached(`${WTT}/GetOfficialResult?EventId=${eventId}&include_match_card=true&take=${all ? 150 : 40}`, ctx, 45),
    // all: every result of the event (event pages)
    rankMap(env, origin, ctx)
  ]);
  let dbg = null;
  const one = await oneTable(eventId, env, origin);
  const td = await teamData(env, origin, eventId);
  const young = /* @__PURE__ */ __name((m) => /-U1[135]/.test(String(m.code || "")), "young");
  const liveNow = (now || []).map((x) => match(x.match_card, ranks, one, td)).filter((m) => m && !young(m));
  const results = (done || []).map((x) => match(x.match_card, ranks, one, td)).filter((m) => m && !young(m));
  try {
    const seen = new Set(liveNow.concat(results).map((m) => String(m.code).replace(/-/g, "").toLowerCase()));
    const sched = await assetJson(env, origin, "/data/schedule.json");
    const t = Date.now();
    const missing = (sched.fixtures || []).filter((f) => f.id.startsWith(`wtt-${eventId}-`) && f.start && Date.parse(f.start) < t - 12 * 6e4 && Date.parse(f.start) > t - 36 * 36e5 && !seen.has(f.id.slice(`wtt-${eventId}-`.length))).sort((a, b) => b.start.localeCompare(a.start)).slice(0, 12);
    const found = await Promise.all(missing.map(async (f) => {
      const k = f.id.slice(`wtt-${eventId}-`.length).toUpperCase();
      const code = fullCode(f.code) || (k.length >= 12 && /^\d{6}$/.test(k.slice(-6)) ? `${k.slice(0, 11).padEnd(22, "-")}${k.slice(11, -6)}-${k.slice(-6)}`.padEnd(42, "-") : null);
      if (!code) return null;
      try {
        const card = await cached(`${WTT}/GetMatchCardDetails/${eventId}/${encodeURIComponent(code)}?no_cache=true&require_full_msg=true&require_play_by_play_full=true`, ctx, 20);
        const m = match(card, ranks, one, td);
        if (!m || !m.sides.length || m.score[0] === 0 && m.score[1] === 0 && !m.games.some(([a, b]) => a || b)) return null;
        const need = Math.ceil((Number((card.matchConfig || {}).bestOfXGames) || 5) / 2);
        if (m.status === "live" && !m.team && Math.max(...m.score) >= need) {
          m.status = "final";
          m.games = m.games.filter(([a, b]) => a || b);
        }
        return m;
      } catch (e) {
        return null;
      }
    }));
    for (const m of found.filter((m2) => m2 && !young(m2))) (m.status === "live" ? liveNow : results).push(m);
    results.sort((a, b) => String(b.start || "").localeCompare(String(a.start || "")));
  } catch (e) {
    dbg = String(e && e.stack || e);
  }
  return { event: eventId, updated: (/* @__PURE__ */ new Date()).toISOString(), live: liveNow, results, ...dbg ? { dbg } : {} };
}
__name(live, "live");
async function matchDetail(eventId, code, ctx, env, origin) {
  code = fullCode(code);
  const url = `${WTT}/GetMatchCardDetails/${eventId}/${encodeURIComponent(code)}?no_cache=true&require_full_msg=true&require_play_by_play_full=true`;
  const [card, ranks] = await Promise.all([cached(url, ctx, 5), rankMap(env, origin, ctx)]);
  const td = await teamData(env, origin, eventId);
  let m = match(card, ranks, await oneTable(eventId, env, origin), td);
  if (!m) throw new Error("No such match");
  const key = /* @__PURE__ */ __name((c) => String(c || "").replace(/-+$/, "").toUpperCase(), "key");
  const tieRow = td && (td.ties || []).find((t) => key(t.code) === key(code));
  if (tieRow || m.team && !(m.rubbers || []).length) {
    let got = null;
    try {
      const l = await live(eventId, ctx, env, origin, true);
      got = l.live.concat(l.results).find((x) => key(x.code) === key(code) && x.team);
    } catch (e) {
    }
    if (!got && tieRow) {
      const nm = /* @__PURE__ */ __name((n) => ((td.teams || {})[n] || {}).name || n, "nm");
      got = {
        ...m,
        team: true,
        status: tieRow.winner === null || tieRow.winner === void 0 ? m.status : "final",
        sides: tieRow.sides.map((n) => ({ name: nm(n), nat: n })),
        score: tieRow.score,
        games: [],
        rubbers: (tieRow.rubbers || []).map((r) => ({ code: fullCode(r.code), kind: r.kind, sides: r.sides, games: r.games, score: r.score, status: "final" }))
      };
    }
    if (got) return { ...m, ...got, best: 0, points: [] };
  }
  const comps = card.competitiors || [];
  const side = /* @__PURE__ */ __name((x) => x === "H" || x === (comps[0] || {}).competitiorId ? 0 : x === "A" || x === (comps[1] || {}).competitiorId ? 1 : null, "side");
  const best = Number((card.matchConfig || {}).bestOfXGames) || 5, need = Math.ceil(best / 2);
  const all = ((card.full_msg || {}).PlayByPlay || []).map((x) => x.MessagePayLoad || {}).filter((x) => x.Competition);
  const msgs = all.filter((x) => Array.isArray(x.Competition.ActionsProgressionByGame)).sort((a, b) => Number(b.SequenceNumber) - Number(a.SequenceNumber));
  let acts = msgs.length ? msgs[0].Competition.ActionsProgressionByGame : [];
  if (!acts.length && m.status === "live") {
    const key2 = new Request(`https://eleven.internal/pbp/${eventId}/${code}`), cache = caches.default;
    let kept = [];
    try {
      const hit = await cache.match(key2);
      if (hit) kept = await hit.json();
    } catch (e) {
    }
    const seen = new Map(kept.map((a) => [a._n, a]));
    for (const x of all) if (x.Competition.Actions && x.SequenceNumber !== void 0) seen.set(Number(x.SequenceNumber), { ...x.Competition.Actions, _n: Number(x.SequenceNumber) });
    acts = [...seen.values()].sort((a, b) => a._n - b._n);
    ctx.waitUntil(cache.put(key2, new Response(JSON.stringify(acts), { headers: { "Cache-Control": "max-age=7200" } })));
  }
  if (!msgs.length || !acts.length || acts.length < 20) {
    const cap2 = await captured(eventId, code, env, origin, ctx);
    if (cap2 && Array.isArray(cap2.actions) && cap2.actions.length > acts.length) acts = cap2.actions;
  }
  const games = [], won = [0, 0];
  for (const a of acts) {
    const g = /^G(\d+)$/.exec(a.Period || "");
    if (!g) continue;
    const n = Number(g[1]) - 1;
    while (games.length <= n) games.push([]);
    const h = Number(a.ScoreH) || 0, aw = Number(a.ScoreA) || 0;
    if (a.ActionType === "PT" && side(a.IsWinner) !== null) {
      const p = { k: "p", s: side(a.ServerCompetitor), w: side(a.IsWinner), h, a: aw };
      const lead = h > aw ? 0 : aw > h ? 1 : null, top = Math.max(h, aw);
      const over = top >= 11 && Math.abs(h - aw) >= 2;
      const before = m.games.slice(0, n).filter((gm) => gm[lead === 1 ? 1 : 0] > gm[lead === 1 ? 0 : 1]).length;
      if (!over && lead !== null && top >= 10) p.tag = before === need - 1 ? "MP" : "GP";
      games[n].push(p);
    } else if (a.ActionType === "TO" && a.TimeoutStatus === "START") {
      games[n].push({ k: "to", by: side(a.TimeoutRequestedBy), h, a: aw });
    }
  }
  const firstPt = (games[0] || []).find((p) => p.k === "p");
  const gaps = !firstPt || firstPt.h + firstPt.a !== 1;
  return { ...m, best, points: m.status === "live" ? games : games.filter((g) => g.length), partial: m.status === "live" && !msgs.length || games.some((g) => g.length) && gaps };
}
__name(matchDetail, "matchDetail");
async function captured(eventId, code, env, origin, ctx) {
  const file = `/data/pbp/${eventId}/${String(code).replace(/-+$/, "")}.json`;
  try {
    const r = await env.ASSETS.fetch(new Request(origin + file));
    if (r.ok) {
      const d = await r.json();
      if (d && d.final) return d;
    }
  } catch (e) {
  }
  try {
    return await cached(`https://raw.githubusercontent.com/morti31/tt-news/main${file}`, ctx, 30);
  } catch (e) {
    return null;
  }
}
__name(captured, "captured");
var CHANNEL = "https://www.youtube.com/@WTTGlobal";
var ITTF_CHANNEL = "https://www.youtube.com/@ITTFWorld";
var YT_HEADERS = { "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36", "Accept-Language": "en-GB,en;q=0.9" };
async function page(url, ctx, ttl) {
  const cache = caches.default, key = new Request(url);
  const hit = await cache.match(key);
  if (hit) return hit.text();
  let text = "";
  for (const u of [url, url + (url.includes("?") ? "&" : "?") + "hl=en&gl=GB"]) {
    const r = await fetch(u, { headers: { ...YT_HEADERS, Cookie: "CONSENT=YES+1; SOCS=CAI" }, redirect: "follow" }).catch(() => null);
    text = r && r.ok ? await r.text() : "";
    if (text.includes('"lockupViewModel":{')) break;
  }
  if (text.includes('"lockupViewModel":{')) ctx.waitUntil(cache.put(key, new Response(text, { headers: { "Cache-Control": `max-age=${ttl}` } })));
  return text;
}
__name(page, "page");
var unescapeJson = /* @__PURE__ */ __name((s) => {
  try {
    return JSON.parse(`"${s}"`);
  } catch (e) {
    return s;
  }
}, "unescapeJson");
function streamList(html) {
  return html.split('"lockupViewModel":{').slice(1).map((chunk) => {
    const id = (/"contentId":"([\w-]{11})"/.exec(chunk) || [])[1];
    const title = (/"lockupMetadataViewModel":\{"title":\{"content":"((?:[^"\\]|\\.)*)"/.exec(chunk) || [])[1] || "";
    const head = chunk.slice(0, 8e3);
    const when = (/"content":"(Scheduled for [^"]*)"/.exec(chunk) || [])[1] || null;
    return { id, title: unescapeJson(title), live: /"text":"LIVE"/.test(head), upcoming: /Scheduled for|"content":"\d[\d,]* waiting"/.test(chunk.slice(0, 2e4)), scheduled: when };
  }).filter((v) => v.id);
}
__name(streamList, "streamList");
async function stream(ctx, q) {
  const lists = await Promise.all([[CHANNEL, "World Table Tennis"], [ITTF_CHANNEL, "ITTF"]].map(async ([c, name]) => {
    try {
      return streamList(await page(`${c}/streams`, ctx, 60)).map((v) => ({ ...v, channel: name }));
    } catch (e) {
      return [];
    }
  }));
  const all = lists.flat();
  const words = String(q || "").toLowerCase().split(/[\s,]+/).filter(Boolean);
  const has = /* @__PURE__ */ __name((ws) => (v) => !ws.length || ws.every((w) => v.title.toLowerCase().includes(w)), "has");
  let list = all.filter(has(words));
  if (!list.length) list = all.filter(has(words.filter((w) => !/^\d{4}$/.test(w))));
  const live2 = list.filter((v) => v.live);
  if (live2.length) return { status: "live", ...live2[0], more: live2.slice(1, 4) };
  const done = list.find((v) => !v.upcoming && !v.live);
  const next = list.find((v) => v.upcoming);
  if (done) return { status: "replay", ...done, next: next || null };
  if (next) return { status: "upcoming", ...next };
  return { status: "none" };
}
__name(stream, "stream");
var EVENTS = { MS: ["M", "men's singles"], WS: ["W", "women's singles"], MD: ["M", "men's doubles"], WD: ["W", "women's doubles"], XD: ["X", "mixed doubles"] };
var ROUNDS = { F: "final", Final: "final", SF: "semi-final", QF: "quarter-final", R16: "last 16", R32: "last 32", R64: "last 64" };
var ittfTeam = /* @__PURE__ */ __name((t) => ({ "Korea Republic": "South Korea", "Chinese Taipei": "Taiwan", "Hong Kong, China": "Hong Kong", "Hong Kong China": "Hong Kong", "USA": "United States" })[t.trim()] || t.trim(), "ittfTeam");
async function highlights(ctx, q) {
  const words = String(q || "").toLowerCase().split(/[\s,]+/).filter(Boolean);
  const out2 = [];
  const lists = await Promise.all([[CHANNEL, "World Table Tennis"], [ITTF_CHANNEL, "ITTF"]].map(async ([c, name]) => {
    try {
      return streamList(await page(`${c}/videos`, ctx, 1800)).map((v) => ({ ...v, channel: name }));
    } catch (e) {
      return [];
    }
  }));
  const list = lists.flat();
  for (const v of list) {
    if (words.length && !words.every((w) => v.title.toLowerCase().includes(w))) continue;
    const parts = v.title.split("|").map((x) => x.trim());
    if (v.channel === "ITTF") {
      const tie = v.title.match(/^(.+?) vs (.+?) at the ITTF (.+?\b20\d\d)\b/i);
      if (tie && !/^LIVE/i.test(v.title)) {
        const event2 = tie[3].replace(/^(.*?(?:Cup|Championships|Finals|Games))(?:\s+[A-Z][\w-]*)*\s+(20\d\d)$/, "$1");
        out2.push({ id: v.id, title: `${ittfTeam(tie[1])} v ${ittfTeam(tie[2])}, ${event2}`, gender: "X", channel: "ITTF" });
        continue;
      }
      if (parts.length < 3 || parts[0].toLowerCase() !== "highlights" || !/\b20\d\d\b/.test(parts[parts.length - 1])) continue;
      const event = parts[parts.length - 1].replace(/^ITTF\s+/, "").replace(/\s*\b20\d\d\b.*$/, "");
      const middle = parts.slice(1, -1).filter(Boolean).map((x) => x.charAt(0).toLowerCase() + x.slice(1)).join(", ");
      out2.push({ id: v.id, title: `${event} ${middle} highlights`, gender: "X", channel: "ITTF" });
      continue;
    }
    if (parts.length < 3 || !/ vs /i.test(parts[0]) || /^(LIVE|FULL MATCH)/i.test(v.title)) continue;
    const [code, ...rest] = parts[1].split(/\s+/);
    const ev = EVENTS[code];
    if (!ev) continue;
    const round = ROUNDS[rest.join(" ")] || rest.join(" ");
    out2.push({ id: v.id, title: `${parts[0].replace(/ vs /i, " v ")}, ${ev[1]} ${round}`.trim(), gender: ev[0], channel: "World Table Tennis" });
  }
  return { videos: out2.slice(0, 16), ...list.length ? {} : { detail: "YouTube listed no videos" } };
}
__name(highlights, "highlights");
var json = /* @__PURE__ */ __name((data, status = 200, maxAge = 8) => new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": `public, max-age=${maxAge}` } }), "json");
var SWITCHES = null;
var SWITCHES_AT = 0;
async function switches(env, origin) {
  if (SWITCHES && Date.now() - SWITCHES_AT < 6e4) return SWITCHES;
  try {
    SWITCHES = await (await env.ASSETS.fetch(new Request(origin + "/data/switches.json"))).json();
  } catch (e) {
    SWITCHES = SWITCHES || {};
  }
  SWITCHES_AT = Date.now();
  return SWITCHES;
}
__name(switches, "switches");
var TTBL = "https://www.ttbl.de";
var UA_CLUB = { "User-Agent": "Mozilla/5.0 (Eleven table tennis news; live club scores)", "Accept-Language": "en-GB,en;q=0.8" };
var nextData = /* @__PURE__ */ __name((page2) => {
  const m = /<script id="__NEXT_DATA__" type="application\/json">([\s\S]*?)<\/script>/.exec(page2 || "");
  return m ? JSON.parse(m[1]).props.pageProps : null;
}, "nextData");
var ttblPerson = /* @__PURE__ */ __name((p) => p ? `${(p.firstName || "").trim()} ${(p.lastName || "").trim()}`.trim() : "", "ttblPerson");
async function clubLive(ctx) {
  const cache = caches.default, key = new Request("https://eleven.internal/club-live/ttbl");
  const hit = await cache.match(key);
  if (hit) return hit.json();
  const pp = nextData(await (await fetch(`${TTBL}/bundesliga/gameschedule/current/current/all`, { headers: UA_CLUB })).text());
  if (!pp) throw new Error("no page data from ttbl.de");
  const names = {};
  [...pp.tableTeams || [], ...pp.teams || []].forEach((t) => {
    if (t.seasonTeam) names[t.id] = t.seasonTeam.name;
  });
  const team = /* @__PURE__ */ __name((m, side) => ((m[side + "Team"] || {}).seasonTeam || {}).name || names[m[side + "TeamId"]] || "", "team");
  const season = pp.selectedSeason ? `${pp.selectedSeason.startYear}-${pp.selectedSeason.endYear}` : "current";
  const gd = (pp.selectedGameday || {}).index || "current";
  const ties = await Promise.all((pp.matches || []).map(async (m) => {
    const st = m.matchState === "Finished" ? "done" : m.matchState === "Inactive" ? "due" : "live";
    const tie = {
      lg: "bundesliga",
      when: m.timeStamp ? new Date(m.timeStamp * 1e3).toISOString().slice(0, 19) + "Z" : null,
      home: team(m, "home"),
      away: team(m, "away"),
      score: [m.homeGames || 0, m.awayGames || 0],
      st,
      rubbers: []
    };
    if (st !== "live") return tie;
    try {
      const sm = (nextData(await (await fetch(`${TTBL}/bundesliga/gameday/${season}/${gd}/${m.id}`, { headers: UA_CLUB })).text()) || {}).selectedMatch || {};
      if (sm.homeGames != null) tie.score = [sm.homeGames || 0, sm.awayGames || 0];
      tie.rubbers = (sm.games || []).filter((g) => g.gameState && g.gameState !== "Inactive").map((g) => {
        const dbl = !g.homePlayer && g.homeDouble;
        const side = /* @__PURE__ */ __name((one, two) => dbl ? [ttblPerson(two && two.leaguePlayerOne), ttblPerson(two && two.leaguePlayerTwo)].filter(Boolean).join(" / ") : ttblPerson(one), "side");
        const games = [];
        for (let n = 1; n <= 5; n++) {
          const a = g[`set${n}HomeScore`], b = g[`set${n}AwayScore`];
          if (a == null || b == null) break;
          games.push(`${a}-${b}`);
        }
        return {
          home: side(g.homePlayer, g.homeDouble),
          away: side(g.awayPlayer, g.awayDouble),
          s: [g.homeSets || 0, g.awaySets || 0],
          g: games.join(","),
          st: g.gameState === "Finished" ? "done" : "live"
        };
      });
    } catch (e) {
    }
    return tie;
  }));
  const out2 = { updated: (/* @__PURE__ */ new Date()).toISOString(), ties };
  ctx.waitUntil(cache.put(key, new Response(JSON.stringify(out2), { headers: { "Content-Type": "application/json", "Cache-Control": "max-age=20" } })));
  return out2;
}
__name(clubLive, "clubLive");
var TAG_MOVES = null;
async function tagMove(env, url) {
  if (!TAG_MOVES) {
    try {
      TAG_MOVES = await (await env.ASSETS.fetch(new Request(url.origin + "/data/tag-redirects.json"))).json();
    } catch (e) {
      return null;
    }
  }
  const slug = url.pathname.slice(5).replace(/\.html$/, "").replace(/\/$/, "");
  return TAG_MOVES[slug] || null;
}
__name(tagMove, "tagMove");
var CHOP = "defensive.eleventabletennis.com";
async function chop(req, env, url) {
  const res = await env.ASSETS.fetch(new Request(url.origin + "/defensive" + url.pathname + url.search, req));
  const loc = res.headers.get("location");
  if (loc && res.status >= 300 && res.status < 400) {
    const to = new URL(loc, url.origin);
    if (to.pathname.startsWith("/defensive")) return Response.redirect(url.origin + (to.pathname.slice(10) || "/") + to.search, res.status);
  }
  if (res.status === 404) {
    const nf = await env.ASSETS.fetch(new Request(url.origin + "/defensive/not-found"));
    if (nf.status === 200) return new Response(nf.body, { status: 404, headers: nf.headers });
  }
  return res;
}
__name(chop, "chop");
function chopMove(url) {
  const p = url.pathname.slice(10) || "/";
  return "https://" + CHOP + p.replace(/^\/rankings(\.html)?$/, "/defenders.html").replace(/^\/players\//, "/defender/") + url.search;
}
__name(chopMove, "chopMove");
var WORKER_PATHS = /^\/(api\/|admin\/comments$|tag\/|defensive(\/|$)|defenders|defender\/|calendar|reading|legends|glossary|videos|chop|search(\.html)?$|$)/;
var worker_default = {
  async fetch(req, env, ctx) {
    const url = new URL(req.url);
    if (!WORKER_PATHS.test(url.pathname)) {
      if (url.hostname === "www.eleventabletennis.com" || url.hostname.endsWith(".workers.dev")) return Response.redirect("https://eleventabletennis.com" + url.pathname + url.search, 301);
      return env.ASSETS.fetch(req);
    }
    if (url.hostname === CHOP) return chop(req, env, url);
    if (url.pathname === "/defensive" || url.pathname.startsWith("/defensive/")) return Response.redirect(chopMove(url), 301);
    if (url.pathname === "/admin/comments" || url.pathname.startsWith("/api/comments")) {
      if (url.hostname === "www.eleventabletennis.com") return Response.redirect("https://eleventabletennis.com" + url.pathname, 301);
      return comments(req, env, url);
    }
    if (url.pathname.startsWith("/api/")) await loadNames(env, url.origin);
    if ((url.pathname === "/api/live" || url.pathname === "/api/match") && (await switches(env, url.origin)).wtt === false) {
      return json({ error: "Live scores are unavailable", disabled: true }, 503, 60);
    }
    if (url.hostname.endsWith(".workers.dev") && !url.pathname.startsWith("/api/") || url.hostname === "www.eleventabletennis.com") {
      return Response.redirect("https://eleventabletennis.com" + url.pathname + url.search, 301);
    }
    if (url.pathname === "/api/live") {
      const id = url.searchParams.get("event") || "";
      if (!/^\d{1,6}$/.test(id)) return json({ error: "event must be a WTT event id" }, 400);
      try {
        const all = url.searchParams.get("all") === "1", key = new Request(`https://eleven.internal/live-out/${id}/${all ? 1 : 0}`), cache = caches.default;
        const hit = await cache.match(key);
        if (hit) return new Response(hit.body, { headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "public, max-age=8" } });
        const out2 = await live(id, ctx, env, url.origin, all);
        ctx.waitUntil(cache.put(key, new Response(JSON.stringify(out2), { headers: { "Content-Type": "application/json", "Cache-Control": "max-age=6" } })));
        return json(out2);
      } catch (err) {
        return json({ error: "Live data is unavailable right now", detail: String(err.message || err) }, 502, 5);
      }
    }
    if (url.pathname === "/api/match") {
      const id = url.searchParams.get("event") || "", code = url.searchParams.get("code") || "";
      if (!/^\d{1,6}$/.test(id) || !/^[A-Z0-9-]{10,60}$/.test(code)) return json({ error: "event and code are required" }, 400);
      try {
        const key = new Request(`https://eleven.internal/match-out/${id}/${code}`), cache = caches.default;
        const hit = await cache.match(key);
        if (hit) return new Response(hit.body, { headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "public, max-age=5" } });
        const d = await matchDetail(id, code, ctx, env, url.origin);
        const ttl = d.status === "live" ? 5 : 300;
        ctx.waitUntil(cache.put(key, new Response(JSON.stringify(d), { headers: { "Content-Type": "application/json", "Cache-Control": `max-age=${ttl}` } })));
        return json(d, 200, ttl);
      } catch (err) {
        return json({ error: "Match data is unavailable right now", detail: String(err.message || err) }, 502, 5);
      }
    }
    if (url.pathname === "/api/stream") {
      try {
        return json(await stream(ctx, url.searchParams.get("q")), 200, 60);
      } catch (err) {
        return json({ status: "none", detail: String(err.message || err) }, 200, 30);
      }
    }
    if (url.pathname === "/api/highlights") {
      try {
        return json(await highlights(ctx, url.searchParams.get("q")), 200, 600);
      } catch (err) {
        return json({ videos: [], detail: String(err.message || err) }, 200, 60);
      }
    }
    if (url.pathname === "/api/club-live") {
      try {
        return json(await clubLive(ctx), 200, 15);
      } catch (err) {
        return json({ ties: [], detail: String(err.message || err) }, 200, 15);
      }
    }
    if (url.pathname.startsWith("/tag/")) {
      const to = await tagMove(env, url);
      if (to) return Response.redirect(url.origin + to, 301);
    }
    return env.ASSETS.fetch(req);
  }
};

// ../.npm/_npx/c943b712072b77c4/node_modules/wrangler/templates/middleware/middleware-ensure-req-body-drained.ts
var drainBody = /* @__PURE__ */ __name(async (request, env, _ctx, middlewareCtx) => {
  try {
    return await middlewareCtx.next(request, env);
  } finally {
    try {
      if (request.body !== null && !request.bodyUsed) {
        const reader = request.body.getReader();
        while (!(await reader.read()).done) {
        }
      }
    } catch (e) {
      console.error("Failed to drain the unused request body.", e);
    }
  }
}, "drainBody");
var middleware_ensure_req_body_drained_default = drainBody;

// ../.npm/_npx/c943b712072b77c4/node_modules/wrangler/templates/middleware/middleware-miniflare3-json-error.ts
function reduceError(e) {
  return {
    name: e?.name,
    message: e?.message ?? String(e),
    stack: e?.stack,
    cause: e?.cause === void 0 ? void 0 : reduceError(e.cause)
  };
}
__name(reduceError, "reduceError");
var jsonError = /* @__PURE__ */ __name(async (request, env, _ctx, middlewareCtx) => {
  try {
    return await middlewareCtx.next(request, env);
  } catch (e) {
    const error = reduceError(e);
    const body = JSON.stringify(error);
    const headers = {
      "Content-Type": "application/json",
      "MF-Experimental-Error-Stack": "true"
    };
    const encoded = encodeURIComponent(body);
    if (encoded.length <= 8192) {
      headers["MF-Experimental-Error-Stack-Payload"] = encoded;
    }
    return new Response(body, { status: 500, headers });
  }
}, "jsonError");
var middleware_miniflare3_json_error_default = jsonError;

// .wrangler/tmp/bundle-IUwqWY/middleware-insertion-facade.js
var __INTERNAL_WRANGLER_MIDDLEWARE__ = [
  middleware_ensure_req_body_drained_default,
  middleware_miniflare3_json_error_default
];
var middleware_insertion_facade_default = worker_default;

// ../.npm/_npx/c943b712072b77c4/node_modules/wrangler/templates/middleware/common.ts
var __facade_middleware__ = [];
function __facade_register__(...args) {
  __facade_middleware__.push(...args.flat());
}
__name(__facade_register__, "__facade_register__");
function __facade_invokeChain__(request, env, ctx, dispatch, middlewareChain) {
  const [head, ...tail] = middlewareChain;
  const middlewareCtx = {
    dispatch,
    next(newRequest, newEnv) {
      return __facade_invokeChain__(newRequest, newEnv, ctx, dispatch, tail);
    }
  };
  return head(request, env, ctx, middlewareCtx);
}
__name(__facade_invokeChain__, "__facade_invokeChain__");
function __facade_invoke__(request, env, ctx, dispatch, finalMiddleware) {
  return __facade_invokeChain__(request, env, ctx, dispatch, [
    ...__facade_middleware__,
    finalMiddleware
  ]);
}
__name(__facade_invoke__, "__facade_invoke__");

// .wrangler/tmp/bundle-IUwqWY/middleware-loader.entry.ts
var __Facade_ScheduledController__ = class ___Facade_ScheduledController__ {
  constructor(scheduledTime, cron, noRetry) {
    this.scheduledTime = scheduledTime;
    this.cron = cron;
    this.#noRetry = noRetry;
  }
  scheduledTime;
  cron;
  static {
    __name(this, "__Facade_ScheduledController__");
  }
  #noRetry;
  noRetry() {
    if (!(this instanceof ___Facade_ScheduledController__)) {
      throw new TypeError("Illegal invocation");
    }
    this.#noRetry();
  }
};
function wrapExportedHandler(worker) {
  if (__INTERNAL_WRANGLER_MIDDLEWARE__ === void 0 || __INTERNAL_WRANGLER_MIDDLEWARE__.length === 0) {
    return worker;
  }
  for (const middleware of __INTERNAL_WRANGLER_MIDDLEWARE__) {
    __facade_register__(middleware);
  }
  const fetchDispatcher = /* @__PURE__ */ __name(function(request, env, ctx) {
    if (worker.fetch === void 0) {
      throw new Error("Handler does not export a fetch() function.");
    }
    return worker.fetch(request, env, ctx);
  }, "fetchDispatcher");
  return {
    ...worker,
    fetch(request, env, ctx) {
      const dispatcher = /* @__PURE__ */ __name(function(type, init) {
        if (type === "scheduled" && worker.scheduled !== void 0) {
          const controller = new __Facade_ScheduledController__(
            Date.now(),
            init.cron ?? "",
            () => {
            }
          );
          return worker.scheduled(controller, env, ctx);
        }
      }, "dispatcher");
      return __facade_invoke__(request, env, ctx, dispatcher, fetchDispatcher);
    }
  };
}
__name(wrapExportedHandler, "wrapExportedHandler");
function wrapWorkerEntrypoint(klass) {
  if (__INTERNAL_WRANGLER_MIDDLEWARE__ === void 0 || __INTERNAL_WRANGLER_MIDDLEWARE__.length === 0) {
    return klass;
  }
  for (const middleware of __INTERNAL_WRANGLER_MIDDLEWARE__) {
    __facade_register__(middleware);
  }
  return class extends klass {
    #fetchDispatcher = /* @__PURE__ */ __name((request, env, ctx) => {
      this.env = env;
      this.ctx = ctx;
      if (super.fetch === void 0) {
        throw new Error("Entrypoint class does not define a fetch() function.");
      }
      return super.fetch(request);
    }, "#fetchDispatcher");
    #dispatcher = /* @__PURE__ */ __name((type, init) => {
      if (type === "scheduled" && super.scheduled !== void 0) {
        const controller = new __Facade_ScheduledController__(
          Date.now(),
          init.cron ?? "",
          () => {
          }
        );
        return super.scheduled(controller);
      }
    }, "#dispatcher");
    fetch(request) {
      return __facade_invoke__(
        request,
        this.env,
        this.ctx,
        this.#dispatcher,
        this.#fetchDispatcher
      );
    }
  };
}
__name(wrapWorkerEntrypoint, "wrapWorkerEntrypoint");
var WRAPPED_ENTRY;
if (typeof middleware_insertion_facade_default === "object") {
  WRAPPED_ENTRY = wrapExportedHandler(middleware_insertion_facade_default);
} else if (typeof middleware_insertion_facade_default === "function") {
  WRAPPED_ENTRY = wrapWorkerEntrypoint(middleware_insertion_facade_default);
}
var middleware_loader_entry_default = WRAPPED_ENTRY;
export {
  Comments,
  __INTERNAL_WRANGLER_MIDDLEWARE__,
  middleware_loader_entry_default as default
};
//# sourceMappingURL=worker.js.map
