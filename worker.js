import { comments, Comments } from "./comments.js";
import { ratings, Ratings } from "./ratings.js";
export { Comments, Ratings };
// Eleven's Worker: serves the static site, plus /api/live, a cached, tidied view of WTT's live
// match data (used with WTT's permission). Everything else is static assets.
//
//   GET /api/live?event=3250   ->  { updated, live: [match], results: [match] }
//   GET /api/match?event=3250&code=<documentCode>  ->  one match with every point (see matchDetail)
//
// A match is { code, label, table, status, game, sides: [{name, nat, rank}], score: [a, b],
//              games: [[a, b], ...], server: 0|1|null, start (UTC ISO) }.
const WTT = "https://wtt-website-api-vm-frontdoor-hhaec5epbhdyfugz.a01.azurefd.net/liveeventsapi/api/cms";
const HEADERS = { Origin: "https://www.worldtabletennis.com", Referer: "https://www.worldtabletennis.com/", Accept: "application/json" };

// Same spellings as the rest of the site (tools/fetch_draw.py)
const FIXES = { "Bo Fang": "Fang Bo", "Jian Zeng": "Zeng Jian", "Felix Lebrun": "Félix Lebrun", "Anton Kallberg": "Anton Källberg", "Joao Geraldo": "João Geraldo",
  "Bernadette Szocs": "Bernadette Szőcs", "Ying Han": "Han Ying", "Peng Yu-Han": "Peng Yu-han" };

const cap = (s) => s.toLowerCase().replace(/(^|[ -])(\p{L})/gu, (m, a, b) => a + b.toUpperCase());

// WTT match cards give "FAMILY Given"; the site writes given name first except for
// Chinese, Korean and similar names, which keep the family name first
const FAMILY_FIRST = new Set(["CHN", "TPE", "KOR", "HKG", "MAC", "PRK"]);
// The same spellings as the rest of the site: data/names-live.json, written by every build from data/names.json and the
// player profiles (tools/names.py). Loaded once per worker; FIXES above is the fallback until it arrives.
let NAMES = null;
async function loadNames(env, origin) {
  if (NAMES) return;
  try {
    const d = await (await env.ASSETS.fetch(new Request(origin + "/data/names-live.json"))).json();
    NAMES = { fixes: d.fixes || {}, family: new Set(d.family_first || []) };
  } catch (e) { NAMES = { fixes: {}, family: FAMILY_FIRST }; }
}
function playerName(raw, org) {
  const words = String(raw || "").trim().split(/\s+/);
  const isFamily = (w) => w === w.toUpperCase() && /\p{L}/u.test(w);
  const family = words.filter(isFamily).map(cap).join(" ");
  const given = words.filter((w) => !isFamily(w)).join(" ");
  const full = (((NAMES && NAMES.family) || FAMILY_FIRST).has(org) ? `${family} ${given}` : `${given} ${family}`).trim();
  return (NAMES && NAMES.fixes[full]) || FIXES[full] || full;
}

function label(desc) {
  // "Women's Singles - Round of 32 - Match 14" -> "Women's singles, last 32" (Guardian style)
  const [ev, round] = String(desc || "").split(" - ");
  const r = round && round.toLowerCase().replace(/^round of (\d+)$/, "last $1").replace(/finals$/, "final");
  return [ev && ev[0] + ev.slice(1).toLowerCase(), r].filter(Boolean).join(", ");
}

const pairs = (s) => String(s || "").split(",").filter(Boolean).map((g) => g.split("-").map(Number));

function utc(s) {
  // "10/27/2026 14:30:00" -> "2026-10-27T14:30:00Z"
  const m = /^(\d+)\/(\d+)\/(\d+) (\d+):(\d+)/.exec(s || "");
  return m ? `${m[3]}-${m[1].padStart(2, "0")}-${m[2].padStart(2, "0")}T${m[4].padStart(2, "0")}:${m[5]}:00Z` : null;
}

// World ranking by ITTF id, from the site's own data/rankings.json (top 100 men and women).
// Players outside the top 100, and doubles pairs, get no rank.

// Static data files (rankings, schedule) are parsed once per minute per isolate, not on every request:
// parsing them on each /api/live call was what pushed the Worker past Cloudflare's CPU limit.
const MEMO = {};
async function assetJson(env, origin, path, ttl = 60000) {
  const m = MEMO[path], now = Date.now();
  if (m && now - m.t < ttl) return m.v;
  const v = await (await env.ASSETS.fetch(new Request(origin + path))).json();
  MEMO[path] = { t: now, v };
  return v;
}

async function rankMap(env, origin, ctx) {
  try {
    const m = MEMO.rankmap;
    if (m && Date.now() - m.t < 300000) return m.v;
    const data = await assetJson(env, origin, "/data/rankings.json", 300000);
    const out = {};
    for (const g of ["men", "women"]) for (const p of data[g] || []) if (p.ittf_id) out[String(p.ittf_id)] = p.rank;
    MEMO.rankmap = { t: Date.now(), v: out };
    return out;
  } catch (e) {
    return {};
  }
}

// Finish time of a played match: WTT gives the start and the length ("00:40:02")
function finish(t) {
  const d = /^(\d+):(\d\d):(\d\d)$/.exec((t && t.duration) || "");
  const st = utc(t && t.startDateUTC);
  if (!d || !st) return {};
  const secs = +d[1] * 3600 + +d[2] * 60 + +d[3];
  return secs > 0 ? { end: new Date(Date.parse(st) + secs * 1000).toISOString() } : {};
}

// Team ties (Mixed Team World Cup, World Team Championships): the countries' names, the tie score (games for a
// first-to-eight format, matches otherwise) and every match inside the tie, each with its own code for point by
// point. td is the event's data/teams/<id>.json (tools/teams.py), for names, the format and the kind of each match.
// WTT's GetMatchCardDetails capitalises every key inside a tie's teamParentData ("Value", "Competitiors", "GameScores"),
// its result lists do not. Lower the first letter of every key so both read the same.
function camel(o) {
  if (Array.isArray(o)) return o.map(camel);
  if (o && typeof o === "object") { const r = {}; for (const k of Object.keys(o)) r[k.charAt(0).toLowerCase() + k.slice(1)] = camel(o[k]); return r; }
  return o;
}
const gameOver = (g) => Math.max(g[0], g[1]) >= 11 && Math.abs(g[0] - g[1]) >= 2;
function teamMatch(card, td) {
  const tie = ((card.teamParentData || {}).extended_info || {}).matches;
  if (!Array.isArray(tie) || !tie.length) return null;
  const comps = card.competitiors || [], orgs = comps.map((c) => String(c.competitiorOrg || "").toUpperCase());
  const known = {};
  for (const t of (td && td.ties) || []) for (const r of t.rubbers || []) known[String(r.code).replace(/-+$/, "")] = r.kind;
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
    if (ro[0] === orgs[1] || ro[1] === orgs[0]) { sides = sides.reverse(); gs = gs.map((g) => [g[1], g[0]]); }
    const sc = [gs.filter((g) => gameOver(g) && g[0] > g[1]).length, gs.filter((g) => gameOver(g) && g[1] > g[0]).length];
    const n = ((mr.competitiors[0] || {}).players || []).length;
    rubbers.push({ code: fullCode(mr.documentCode), kind: known[String(mr.documentCode).replace(/-+$/, "")] || (n === 2 ? "Doubles" : "Singles"),
                   sides, games: gs, score: sc, status: liveR ? "live" : "final" });
    tot[0] += sc[0]; tot[1] += sc[1];
    if (!liveR && sc[0] !== sc[1]) won[sc[0] > sc[1] ? 0 : 1]++;
  }
  const teamName = (i) => ((td && td.teams && td.teams[orgs[i]]) || {}).name || String(comps[i].competitiorName || orgs[i]).replace(/\s+\d+$/, "");
  return { sides: orgs.map((o, i) => ({ name: teamName(i), nat: o })), score: byGames ? tot : won, games: [], rubbers, team: true };
}

function match(card, ranks = {}, venue = false, td = null) {
  if (!card || !card.competitiors) return null;
  const comps = card.competitiors;
  const live = card.resultStatus !== "OFFICIAL";
  let games = pairs(live ? card.gameScores : card.resultsGameScores || card.gameScores);
  if (live) games = games.slice(0, Math.max(1, Number(card.currentGameNumber) || 1));
  else games = games.filter(([a, b]) => a || b);
  const server = card.action && card.action.serverNext ? comps.findIndex((c) => c.competitiorId === card.action.serverNext) : -1;
  return {
    code: card.documentCode,
    label: label(card.subEventDescription),
    table: (venue && card.venueName) || card.tableName || null,
    status: live ? "live" : "final",
    game: Number(card.currentGameNumber) || null,
    best: Number((card.matchConfig || {}).bestOfXGames) || null,   // best of 5 or 7, when WTT sends it (for live.js's context line)
    sides: comps.map((c) => {
      const players = c.players || [];
      const rank = players.length <= 1 ? ranks[String((players[0] && players[0].playerId) || c.competitiorId)] : undefined;
      return { name: players.map((p) => playerName(p.playerName, p.playerOrgCode || c.competitiorOrg)).join(" / ") || playerName(c.competitiorName, c.competitiorOrg),
               nat: c.competitiorOrg, ...(rank ? { rank } : {}) };
    }),
    score: pairs((card.overallScores || card.resultOverallScores || "0-0").replace(/,/g, ""))[0] || [0, 0],
    games,
    server: server >= 0 ? server : null,
    start: utc(card.matchDateTime && card.matchDateTime.startDateUTC),
    ...(live ? {} : finish(card.matchDateTime)),
    ...(teamMatch(card, td) || {}),
  };
}

async function teamData(env, origin, eventId) {
  try { return await assetJson(env, origin, `/data/teams/${eventId}.json`, 300000); } catch (e) { return null; }
}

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

// One table in use at the event: its cards name the venue instead of "Table 1"
async function oneTable(eventId, env, origin) {
  try {
    const sched = await assetJson(env, origin, "/data/schedule.json");
    const t = new Set((sched.fixtures || []).filter((f) => f.id.startsWith(`wtt-${eventId}-`) && f.detail).map((f) => f.detail));
    return t.size === 1;
  } catch (e) { return false; }
}

// WTT's order of play shortens match codes to 34 characters ("TTEMSINGLES-----------FNL-000100--"); its match cards
// answer only to the full 42 ("...FNL-000100----------"). Every code sent to WTT goes through here.
const fullCode = (c) => (c ? String(c).toUpperCase().padEnd(42, "-") : c);

// Finished ties from data/teams/<id>.json, in the shape match() gives a tie (kept in memory with the file, 5 minutes)
function teamResults(td) {
  if (td._res) return td._res;
  const nm = (n) => ((td.teams || {})[n] || {}).name || n;
  
  td._res = (td.ties || []).filter((t) => t.winner === 0 || t.winner === 1).map((t) => ({
    code: fullCode(t.code), team: true, status: "final", start: t.when, label: `${/TTEXTEAM/.test(t.code) ? "Mixed teams" : /TTEWTEAM/.test(t.code) ? "Women's teams" : "Men's teams"}, ${String(t.round || "").toLowerCase()}`,
    sides: t.sides.map((n) => ({ name: nm(n), nat: n })), score: t.score, games: [],
    rubbers: (t.rubbers || []).map((r) => ({ code: fullCode(r.code), kind: r.kind, sides: r.sides, games: r.games, score: r.score, status: "final" })),
  })).sort((a, b) => String(b.start || "").localeCompare(String(a.start || "")));
  return td._res;
}

async function live(eventId, ctx, env, origin, all = false) {
  const td = await teamData(env, origin, eventId);
  // Team events: WTT's result list carries every match card of every tie (about 100 KB a tie, 8 MB for take=150), and
  // parsing that blew the free plan's CPU limit. Finished ties come from Eleven's own teams file instead (tools/teams.py,
  // refreshed every 30 minutes by the WTT sync); ties finished since then are read from their own light match card below.
  const teamEvent = !!(td && td.format === "games" && (td.ties || []).length);   // a teams-only event (Mixed Team World Cup)
  const [now, done, ranks] = await Promise.all([
    cached(`${WTT}/GetLiveResult?EventId=${eventId}&include_match_card=true`, ctx, 8),
    teamEvent ? Promise.resolve([]) : cached(`${WTT}/GetOfficialResult?EventId=${eventId}&include_match_card=true&take=${all ? 150 : 40}`, ctx, 45),   // all: every result of the event (event pages)
    rankMap(env, origin, ctx),
  ]);
  let dbg = null;
  const one = await oneTable(eventId, env, origin);
  // Eleven's age rule: no under-15, -13 or -11 matches (World Youth Championships and other youth events)
  const young = (m) => /-U1[135]/.test(String(m.code || ""));
  const liveNow = (now || []).map((x) => match(x.match_card, ranks, one, td)).filter((m) => m && !young(m));
  const results = (done || []).map((x) => match(x.match_card, ranks, one, td)).filter((m) => m && !young(m));
  if (teamEvent) results.push(...teamResults(td));
  // WTT's result list can lag behind: matches on the order of play that started a while ago and are in neither
  // list are read from their own match card, so every page shows the same score
  try {
    const seen = new Set(liveNow.concat(results).map((m) => String(m.code).replace(/-/g, "").toLowerCase()));
    const sched = await assetJson(env, origin, "/data/schedule.json");
    const t = Date.now();
    const missing = (sched.fixtures || []).filter((f) => f.id.startsWith(`wtt-${eventId}-`) && f.start && Date.parse(f.start) < t - 12 * 6e4 && Date.parse(f.start) > t - 36 * 36e5
      && !seen.has(f.id.slice(`wtt-${eventId}-`.length))).sort((a, b) => b.start.localeCompare(a.start)).slice(0, 12);
    // Each fixture is read once and the small finished result is kept in memory: a final never changes (10 min), a live
    // or not-yet-listed one is re-read every 20 s, an empty one every 90 s. The card is fetched without the full
    // play-by-play (575 KB against 80 KB, same scores): parsing a dozen of those on every refresh used up the CPU limit.
    const found = await Promise.all(missing.map(async (f) => {
      const k = f.id.slice(`wtt-${eventId}-`.length).toUpperCase();
      const code = fullCode(f.code) || (k.length >= 12 && /^\d{6}$/.test(k.slice(-6)) ? `${k.slice(0, 11).padEnd(22, "-")}${k.slice(11, -6)}-${k.slice(-6)}`.padEnd(42, "-") : null);
      if (!code) return null;
      const memo = MEMO[`fix:${eventId}:${code}`], nowMs = Date.now();
      if (memo && nowMs - memo.t < memo.ttl) return memo.v;
      let v = null, ttl = 90000;
      try {
        const card = await cached(`${WTT}/GetMatchCardDetails/${eventId}/${encodeURIComponent(code)}?no_cache=true`, ctx, 20);
        const m = match(camel(card), ranks, one, td);
        if (m && m.sides.length && !(m.score[0] === 0 && m.score[1] === 0 && !m.games.some(([a, b]) => a || b))) {
          const need = Math.ceil((Number((card.matchConfig || {}).bestOfXGames) || 5) / 2);
          if (m.status === "live" && !m.team && Math.max(...m.score) >= need) { m.status = "final"; m.games = m.games.filter(([a, b]) => a || b); }
          v = m; ttl = m.status === "live" ? 20000 : 600000;
        }
      } catch (e) {}
      MEMO[`fix:${eventId}:${code}`] = { t: nowMs, ttl, v };
      return v;
    }));
    for (const m of found.filter((m) => m && !young(m))) (m.status === "live" ? liveNow : results).push(m);
    results.sort((a, b) => String(b.start || "").localeCompare(String(a.start || "")));
  } catch (e) { dbg = String(e && e.stack || e); }
  return { event: eventId, updated: new Date().toISOString(), live: liveNow, results, ...(dbg ? { dbg } : {}) };
}

// ---- One match, point by point: GET /api/match?event=3250&code=TTEMSINGLES-...
// { ...match, best, points: [game, ...] } where each game is a list of
//   { k: "p", s: server 0|1, w: winner 0|1, h, a, tag?: "GP"|"MP" }   a point, score after it, and whether
//                                                                     the leader then has game or match point
//   { k: "to", by: 0|1, h, a }                                        a time-out
async function matchDetail(eventId, code, ctx, env, origin) {
  code = fullCode(code);
  const td = await teamData(env, origin, eventId);
  // A whole team tie in Eleven's teams file: answer from the live and results lists without WTT's tie card, which with
  // the full play-by-play runs to 575 KB (too much to parse on the free plan's CPU limit)
  const key0 = (c) => String(c || "").replace(/-+$/, "").toUpperCase();
  if (td && (td.ties || []).some((t) => key0(t.code) === key0(code))) {
    try {
      const l = await live(eventId, ctx, env, origin, true);
      const got = l.live.concat(l.results).find((x) => key0(x.code) === key0(code) && x.team);
      if (got) return { ...got, best: 0, points: [] };
    } catch (e) {}
  }
  const url = `${WTT}/GetMatchCardDetails/${eventId}/${encodeURIComponent(code)}?no_cache=true&require_full_msg=true&require_play_by_play_full=true`;
  const [card, ranks] = await Promise.all([cached(url, ctx, 5), rankMap(env, origin, ctx)]);
  let m = match(camel(card), ranks, await oneTable(eventId, env, origin), td);
  if (!m) throw new Error("No such match");
  // A whole team tie: WTT's card for the tie has no scores, no matches inside it and the federations' names, so take the
  // tie from the live and results lists (which carry the matches), else from Eleven's teams file
  const key = (c) => String(c || "").replace(/-+$/, "").toUpperCase();
  const tieRow = td && (td.ties || []).find((t) => key(t.code) === key(code));
  if (tieRow || (m.team && !(m.rubbers || []).length)) {
    let got = null;
    try {
      const l = await live(eventId, ctx, env, origin, true);
      got = l.live.concat(l.results).find((x) => key(x.code) === key(code) && x.team);
    } catch (e) {}
    if (!got && tieRow) {
      const nm = (n) => ((td.teams || {})[n] || {}).name || n;
      got = { ...m, team: true, status: tieRow.winner === null || tieRow.winner === undefined ? m.status : "final",
              sides: tieRow.sides.map((n) => ({ name: nm(n), nat: n })), score: tieRow.score, games: [],
              rubbers: (tieRow.rubbers || []).map((r) => ({ code: fullCode(r.code), kind: r.kind, sides: r.sides, games: r.games, score: r.score, status: "final" })) };
    }
    if (got) return { ...m, ...got, best: 0, points: [] };
  }
  const comps = card.competitiors || [];
  const side = (x) => (x === "H" || x === (comps[0] || {}).competitiorId ? 0 : x === "A" || x === (comps[1] || {}).competitiorId ? 1 : null);
  const best = Number((card.matchConfig || {}).bestOfXGames) || 5, need = Math.ceil(best / 2);
  const all = ((card.full_msg || {}).PlayByPlay || []).map((x) => x.MessagePayLoad || {}).filter((x) => x.Competition);
  const msgs = all.filter((x) => Array.isArray(x.Competition.ActionsProgressionByGame))
    .sort((a, b) => Number(b.SequenceNumber) - Number(a.SequenceNumber));
  let acts = msgs.length ? msgs[0].Competition.ActionsProgressionByGame : [];
  if (!acts.length && m.status === "live") {
    // While a match is on, WTT sends only the last few actions (one per message). Keep every action seen so far
    // in the cache, so the list builds up while the match is open; the full record arrives when it finishes.
    const key = new Request(`https://eleven.internal/pbp/${eventId}/${code}`), cache = caches.default;
    let kept = [];
    try { const hit = await cache.match(key); if (hit) kept = await hit.json(); } catch (e) {}
    const seen = new Map(kept.map((a) => [a._n, a]));
    for (const x of all) if (x.Competition.Actions && x.SequenceNumber !== undefined) seen.set(Number(x.SequenceNumber), { ...x.Competition.Actions, _n: Number(x.SequenceNumber) });
    acts = [...seen.values()].sort((a, b) => a._n - b._n);
    ctx.waitUntil(cache.put(key, new Response(JSON.stringify(acts), { headers: { "Cache-Control": "max-age=7200" } })));
  }
  // Team ties at ITTF events: WTT keeps only the last few actions, so use Eleven's own capture (tools/pbp_capture.py)
  if (!msgs.length || !acts.length || acts.length < 20) {
    const cap = await captured(eventId, code, env, origin, ctx);
    if (cap && Array.isArray(cap.actions) && cap.actions.length > acts.length) acts = cap.actions;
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
      const before = m.games.slice(0, n).filter((gm) => gm[lead === 1 ? 1 : 0] > gm[lead === 1 ? 0 : 1]).length;   // games already won by the leader
      if (!over && lead !== null && top >= 10) p.tag = before === need - 1 ? "MP" : "GP";
      games[n].push(p);
    } else if (a.ActionType === "TO" && a.TimeoutStatus === "START") {
      games[n].push({ k: "to", by: side(a.TimeoutRequestedBy), h, a: aw });
    }
  }
  const firstPt = (games[0] || []).find((p) => p.k === "p");
  const gaps = !firstPt || firstPt.h + firstPt.a !== 1;   // the record doesn't start at the first point
  return { ...m, best, points: m.status === "live" ? games : games.filter((g) => g.length), partial: (m.status === "live" && !msgs.length) || (games.some((g) => g.length) && gaps) };
}

// Eleven's saved point by point for a match inside a team tie: the deployed copy, else the newest on GitHub
async function captured(eventId, code, env, origin, ctx) {
  const file = `/data/pbp/${eventId}/${String(code).replace(/-+$/, "")}.json`;
  try {
    const r = await env.ASSETS.fetch(new Request(origin + file));
    if (r.ok) { const d = await r.json(); if (d && d.final) return d; }
  } catch (e) {}
  try { return await cached(`https://raw.githubusercontent.com/morti31/tt-news/main${file}`, ctx, 30); } catch (e) { return null; }
}

// ---- WTT's YouTube streams: what's live now, or the latest finished stream to watch back
const CHANNEL = "https://www.youtube.com/@WTTGlobal";
const ITTF_CHANNEL = "https://www.youtube.com/@ITTFWorld";  // streams the ITTF-run events (Mixed Team World Cup, World Championships)
// Other channels an event page may use for its stream, by key ("stream_src" on the hub in data/events.json).
// The worker only ever fetches the channels named here.
const EXTRA_CHANNELS = {
  malong: ["https://www.youtube.com/@malongfanmadechannel", "MALONG Fanmade Channel"],
  ettu: ["https://www.youtube.com/@ettutvofficial", "ETTU"],   // ETTU's own channel: every Champions League tie, live
  korea: ["https://www.youtube.com/@KTTATV", "KTTA TV"],   // Korea Table Tennis Association: every table of the Korean National Championships
};
// Club names as words to look for in a stream title: accents and punctuation gone, short and generic words dropped
const NAME_STOP = new Set(["club", "table", "tennis", "sport", "sports", "team", "real", "plus", "metropole", "bordtennis", "tischtennis"]);
const nameWords = (t) => String(t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/ł/g, "l").replace(/ø/g, "o").replace(/ß/g, "ss")
  .split(/[^a-z0-9]+/).filter((w) => w.length >= 4 && !NAME_STOP.has(w) && !/^\d+$/.test(w));
const YT_HEADERS = { "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36", "Accept-Language": "en-GB,en;q=0.9" };

async function page(url, ctx, ttl) {
  // YouTube sometimes answers with a consent or error page that lists no videos. That answer is never cached:
  // caching it is what left the home page with no stream and old highlights for up to half an hour.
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

const unescapeJson = (s) => { try { return JSON.parse(`"${s}"`); } catch (e) { return s; } };

function streamList(html) {
  // Each video on the channel's Live tab: on air now, scheduled, or finished (watch back)
  return html.split('"lockupViewModel":{').slice(1).map((chunk) => {
    const id = (/"contentId":"([\w-]{11})"/.exec(chunk) || [])[1];
    const title = (/"lockupMetadataViewModel":\{"title":\{"content":"((?:[^"\\]|\\.)*)"/.exec(chunk) || [])[1] || "";
    const head = chunk.slice(0, 8000);
    const when = (/"content":"(Scheduled for [^"]*)"/.exec(chunk) || [])[1] || null;
    return { id, title: unescapeJson(title), live: /"text":"LIVE"/.test(head), upcoming: /Scheduled for|"content":"\d[\d,]* waiting"/.test(chunk.slice(0, 20000)), scheduled: when };
  }).filter((v) => v.id);
}

async function embeddable(ctx, id) {
  // YouTube's oEmbed answers 401 or 404 when a video can't be embedded or has gone, so the page shows nothing then
  const key = new Request("https://eleven.internal/embed/" + id), hit = await caches.default.match(key);
  if (hit) return (await hit.text()) === "1";
  const r = await fetch(`https://www.youtube.com/oembed?format=json&url=https://www.youtube.com/watch?v=${id}`, { headers: YT_HEADERS }).catch(() => null);
  const ok = !!(r && r.ok);
  ctx.waitUntil(caches.default.put(key, new Response(ok ? "1" : "0", { headers: { "Cache-Control": `max-age=${ok ? 600 : 120}` } })));
  return ok;
}

// When a scheduled stream starts, as a UTC ISO time. The video's own page gives it exactly (startTimestamp); failing that,
// the Live tab's "Scheduled for 12/16/26, 5:00 PM" (or "16/12/2026, 17:00"), which YouTube writes in US Pacific time.
function pacificToIso(text) {
  const m = /Scheduled for (\d{1,2})\/(\d{1,2})\/(\d{2,4}),\s*(\d{1,2}):(\d{2})\s*([AP]M)?/i.exec(text || "");
  if (!m) return null;
  let [, a, b, y, h, mi, ap] = m;
  const us = !!ap;                                  // "12/16/26, 5:00 PM" is month first; "16/12/2026, 17:00" day first
  const mo = +(us ? a : b), d = +(us ? b : a);
  y = +y < 100 ? 2000 + +y : +y; h = +h % 12 + (ap && ap.toUpperCase() === "PM" ? 12 : 0);
  if (!ap) h = +m[4];
  const guess = Date.UTC(y, mo - 1, d, h, +mi);
  // Pacific offset on that day (PST or PDT), from the runtime's time zone data
  const parts = new Intl.DateTimeFormat("en-US", { timeZone: "America/Los_Angeles", hour12: false, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit" }).formatToParts(new Date(guess));
  const g = Object.fromEntries(parts.map((x) => [x.type, x.value]));
  const asLa = Date.UTC(+g.year, +g.month - 1, +g.day, +g.hour % 24, +g.minute);
  return new Date(guess + (guess - asLa)).toISOString();
}
async function startTime(ctx, v) {
  const key = new Request("https://eleven.internal/start/" + v.id), hit = await caches.default.match(key);
  if (hit) return (await hit.text()) || pacificToIso(v.scheduled);
  let iso = "";
  try {
    const r = await fetch(`https://www.youtube.com/watch?v=${v.id}&hl=en&gl=GB`, { headers: { ...YT_HEADERS, Cookie: "CONSENT=YES+1; SOCS=CAI" } });
    const m = r.ok ? /"startTimestamp":"([^"]+)"/.exec(await r.text()) : null;
    if (m) iso = new Date(m[1]).toISOString();
  } catch (e) {}
  ctx.waitUntil(caches.default.put(key, new Response(iso, { headers: { "Cache-Control": "max-age=900" } })));
  return iso || pacificToIso(v.scheduled);
}

async function stream(ctx, q, src, teams) {
  // q: words that identify the event in the stream titles, e.g. "Montpellier"; src: a key of EXTRA_CHANNELS;
  // teams: "Home|Away" to find one club tie, matched when each club has a name word in the title
  const chans = src && EXTRA_CHANNELS[src] ? [EXTRA_CHANNELS[src]] : [[CHANNEL, "World Table Tennis"], [ITTF_CHANNEL, "ITTF"]];
  const lists = await Promise.all(chans.map(async ([c, name]) => {
    try { return streamList(await page(`${c}/streams`, ctx, 60)).map((v) => ({ ...v, channel: name, url: c })); } catch (e) { return []; }
  }));
  const all = lists.flat();
  const words = String(q || "").toLowerCase().split(/[\s,]+/).filter(Boolean);
  const has = (ws) => (v) => !ws.length || ws.every((w) => v.title.toLowerCase().includes(w));
  // WTT's stream titles name some events with the year ("Montpellier 2026") and others without ("WTT Star Contender Muscat"),
  // so match with the year first and without it if nothing matches
  let list = all.filter(has(words));
  if (!list.length) list = all.filter(has(words.filter((w) => !/^\d{4}$/.test(w))));
  if (teams) {
    const sides = String(teams).split("|").map(nameWords).filter((w) => w.length);
    list = sides.length === 2 ? list.filter((v) => { const t = nameWords(v.title).join(" "); return sides.every((ws) => ws.some((w) => t.includes(w))); }) : [];
  }
  if (src) {
    // a channel outside WTT and the ITTF: only streams that can be played on Eleven; one per table, tables in order
    const table = (v) => +((/\bLIVE\s*(\d+)\b/i.exec(v.title) || /\s(\d+)T\b/.exec(v.title) || [])[1] || 0);   // "LIVE 3" or KTTA's "5일차 4T"
    // "Etival ASRTT VS Metz TT | ETTU Champions League Women | Round 4": the tie names the stream
    const label = (v) => { const head = v.title.split("|")[0].trim(); return /\bvs?\.?\b/i.test(head) ? head.replace(/\s+vs?\.?\s+/i, " v ").replace(/\s{2,}/g, " ")
      : /champions league|europe cup|national|LIVE/i.test(head) ? null : head.replace(/\s{2,}/g, " v "); };
    const comp = (v) => (v.title.split("|").map((x) => x.trim()).find((x) => /champions league|europe cup|trophy/i.test(x)) || "").replace(/^HYLO\s+/i, "");
    list = list.map((v) => ({ ...v, table: table(v) || null, label: label(v), comp: comp(v) || null, at: v.upcoming ? pacificToIso(v.scheduled) : null }));
    // live first, then the soonest scheduled, before the embed check (the tab lists the latest-scheduled first)
    list = list.filter((v) => v.live || v.upcoming).sort((a, b) => (b.live - a.live) || String(a.at || "9").localeCompare(String(b.at || "9")));
    const ok = await Promise.all(list.slice(0, 12).map((v) => embeddable(ctx, v.id)));
    list = list.slice(0, 12).filter((v, i) => ok[i]);
    const live = list.filter((v) => v.live).sort((a, b) => (a.table || 9) - (b.table || 9));
    if (live.length) return { status: "live", ...live[0], more: live.slice(1, 6) };
    // the Live tab lists the latest-scheduled stream first: start with the soonest
    const next = list.filter((v) => v.upcoming).sort((a, b) => String(a.at || "9").localeCompare(String(b.at || "9")) || (a.table || 9) - (b.table || 9));
    if (next.length) return { status: "upcoming", ...next[0], start: await startTime(ctx, next[0]), more: next.slice(1).filter((v) => v.at === next[0].at).slice(0, 5) };
    return { status: "none" };
  }
  const live = list.filter((v) => v.live);
  if (live.length) return { status: "live", ...live[0], more: live.slice(1, 4) };
  const done = list.find((v) => !v.upcoming && !v.live);  // newest finished stream first, as the tab lists them
  const next = list.find((v) => v.upcoming);
  if (done) return { status: "replay", ...done, next: next || null };
  if (next) return { status: "upcoming", ...next };
  return { status: "none" };
}

// ---- Match highlights from WTT's and the ITTF's Videos tabs, e.g. "Chen Yi vs Peng Yu-Han | WS R32 | #WTTMontpellier 2026"
const EVENTS = { MS: ["M", "men's singles"], WS: ["W", "women's singles"], MD: ["M", "men's doubles"], WD: ["W", "women's doubles"], XD: ["X", "mixed doubles"] };
const ROUNDS = { F: "final", Final: "final", SF: "semi-final", QF: "quarter-final", R16: "last 16", R32: "last 32", R64: "last 64" };

// Countries as Eleven names them, from the ITTF's federation names in its video titles
const ittfTeam = (t) => ({ "Korea Republic": "South Korea", "Chinese Taipei": "Taiwan", "Hong Kong, China": "Hong Kong", "Hong Kong China": "Hong Kong", "USA": "United States" })[t.trim()] || t.trim();

async function highlights(ctx, q, src) {
  const words = String(q || "").toLowerCase().split(/[\s,]+/).filter(Boolean);
  // An event whose stream comes from another channel ("stream_src", e.g. the Chinese and Korean National Championships):
  // that channel's uploads (not its live streams), matched on the event's words when they appear in the titles
  if (src && EXTRA_CHANNELS[src]) {
    const [c, name] = EXTRA_CHANNELS[src];
    let list = [];
    try { list = streamList(await page(`${c}/videos`, ctx, 1800)); } catch (e) {}
    const clips = list.filter((v) => !v.live && !v.upcoming && !/^\s*LIVE\b/i.test(v.title));
    // q may hold alternatives split by "|" (KTTA's titles come in Korean or, translated by YouTube, in English)
    const alts = String(q || "").toLowerCase().split("|").map((a) => a.split(/[\s,]+/).filter(Boolean)).filter((a) => a.length);
    const hit = clips.filter((v) => alts.some((a) => a.every((w) => v.title.toLowerCase().includes(w))));
    return { videos: (hit.length ? hit : words.length ? [] : clips).slice(0, 24).map((v) => ({ id: v.id, title: v.title, gender: "X", channel: name })),
             all: clips.slice(0, 30).map((v) => v.title), ...(list.length ? {} : { detail: "YouTube listed no videos" }) };
  }
  const out = [];
  const lists = await Promise.all([[CHANNEL, "World Table Tennis"], [ITTF_CHANNEL, "ITTF"]].map(async ([c, name]) => {
    try { return streamList(await page(`${c}/videos`, ctx, 1800)).map((v) => ({ ...v, channel: name })); } catch (e) { return []; }
  }));
  const list = lists.flat();
  for (const v of list) {
    if (words.length && !words.every((w) => v.title.toLowerCase().includes(w))) continue;
    const parts = v.title.split("|").map((x) => x.trim());
    if (v.channel === "ITTF") {
      // the ITTF's tie highlights: "Korea Republic vs Great Britain at the ITTF Mixed Team World Cup Chengdu 2026 Presented by China Telecom"
      const tie = v.title.match(/^(.+?) vs (.+?) at the ITTF (.+?\b20\d\d)\b/i);
      if (tie && !/^LIVE/i.test(v.title)) {
        const event = tie[3].replace(/^(.*?(?:Cup|Championships|Finals|Games))(?:\s+[A-Z][\w-]*)*\s+(20\d\d)$/, "$1");
        out.push({ id: v.id, title: `${ittfTeam(tie[1])} v ${ittfTeam(tie[2])}, ${event}`, gender: "X", channel: "ITTF" });
        continue;
      }
      // the ITTF's daily round-up: "Top Points Day 4 - ITTF Mixed Team World Cup Chengdu 2026 Presented by China Telecom"
      const top = v.title.match(/^Top Points Day (\d+)\s*[-:]\s*ITTF (.+?\b20\d\d)\b/i);
      if (top) {
        const event = top[2].replace(/^(.*?(?:Cup|Championships|Finals|Games))(?:\s+[A-Z][\w-]*)*\s+20\d\d$/, "$1");
        out.push({ id: v.id, title: `${event} top points, day ${top[1]}`, gender: "X", channel: "ITTF" });
        continue;
      }
      // the ITTF's session round-ups: "Highlights | Day 1 | Session 2 | ITTF Mixed Team World Cup 2026"
      if (parts.length < 3 || parts[0].toLowerCase() !== "highlights" || !/\b20\d\d\b/.test(parts[parts.length - 1])) continue;
      const event = parts[parts.length - 1].replace(/^ITTF\s+/, "").replace(/\s*\b20\d\d\b.*$/, "");
      const middle = parts.slice(1, -1).filter(Boolean).map((x) => x.charAt(0).toLowerCase() + x.slice(1)).join(", ");
      out.push({ id: v.id, title: `${event} ${middle} highlights`, gender: "X", channel: "ITTF" });
      continue;
    }
    if (parts.length < 3 || !/ vs /i.test(parts[0]) || /^(LIVE|FULL MATCH)/i.test(v.title)) continue;
    const [code, ...rest] = parts[1].split(/\s+/);
    const ev = EVENTS[code];
    if (!ev) continue;
    const round = ROUNDS[rest.join(" ")] || rest.join(" ");
    out.push({ id: v.id, title: `${parts[0].replace(/ vs /i, " v ")}, ${ev[1]} ${round}`.trim(), gender: ev[0], channel: "World Table Tennis" });
  }
  // detail says when YouTube listed nothing at all (a consent or error page), so an empty answer can be told from "no match";
  // the home page then uses data/wtt-highlights.json, which GitHub saves every 30 minutes (tools/highlights_sync.py)
  return { videos: out.slice(0, 16), ...(list.length ? {} : { detail: "YouTube listed no videos" }) };
}

const json = (data, status = 200, maxAge = 8) =>
  new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": `public, max-age=${maxAge}` } });

// data/switches.json: "wtt": false turns off live scores and point by point from World Table Tennis at once
let SWITCHES = null, SWITCHES_AT = 0;
async function switches(env, origin) {
  if (SWITCHES && Date.now() - SWITCHES_AT < 60000) return SWITCHES;
  try { SWITCHES = await (await env.ASSETS.fetch(new Request(origin + "/data/switches.json"))).json(); } catch (e) { SWITCHES = SWITCHES || {}; }
  SWITCHES_AT = Date.now();
  return SWITCHES;
}

// ---- Club leagues, live. GET /api/club-live -> { updated, ties: [tie] } for the Bundesliga's current matchday, from the
// league's own site (ttbl.de page data), cached for 20 seconds. A tie is { lg, when (UTC ISO), home, away, score: [a, b],
// st: "due" | "live" | "done", rubbers: [{ home, away, s: [games], g: "11-7,5-3", st }] }; rubbers only while live.
const TTBL = "https://www.ttbl.de";
const UA_CLUB = { "User-Agent": "Mozilla/5.0 (Eleven table tennis news; live club scores)", "Accept-Language": "en-GB,en;q=0.8" };
const nextData = (page) => {
  const m = /<script id="__NEXT_DATA__" type="application\/json">([\s\S]*?)<\/script>/.exec(page || "");
  return m ? JSON.parse(m[1]).props.pageProps : null;
};
const ttblPerson = (p) => (p ? `${(p.firstName || "").trim()} ${(p.lastName || "").trim()}`.trim() : "");
async function clubLive(ctx) {
  const cache = caches.default, key = new Request("https://eleven.internal/club-live/ttbl");
  const hit = await cache.match(key);
  if (hit) return hit.json();
  const pp = nextData(await (await fetch(`${TTBL}/bundesliga/gameschedule/current/current/all`, { headers: UA_CLUB })).text());
  if (!pp) throw new Error("no page data from ttbl.de");
  const names = {};
  [...(pp.tableTeams || []), ...(pp.teams || [])].forEach((t) => { if (t.seasonTeam) names[t.id] = t.seasonTeam.name; });
  const team = (m, side) => ((m[side + "Team"] || {}).seasonTeam || {}).name || names[m[side + "TeamId"]] || "";
  const season = pp.selectedSeason ? `${pp.selectedSeason.startYear}-${pp.selectedSeason.endYear}` : "current";
  const gd = (pp.selectedGameday || {}).index || "current";
  const ties = await Promise.all((pp.matches || []).map(async (m) => {
    const st = m.matchState === "Finished" ? "done" : m.matchState === "Inactive" ? "due" : "live";
    const tie = { lg: "bundesliga", when: m.timeStamp ? new Date(m.timeStamp * 1000).toISOString().slice(0, 19) + "Z" : null,
      home: team(m, "home"), away: team(m, "away"), score: [m.homeGames || 0, m.awayGames || 0], st, rubbers: [] };
    if (st !== "live") return tie;
    try {
      const sm = (nextData(await (await fetch(`${TTBL}/bundesliga/gameday/${season}/${gd}/${m.id}`, { headers: UA_CLUB })).text()) || {}).selectedMatch || {};
      if (sm.homeGames != null) tie.score = [sm.homeGames || 0, sm.awayGames || 0];
      tie.rubbers = (sm.games || []).filter((g) => g.gameState && g.gameState !== "Inactive").map((g) => {
        const dbl = !g.homePlayer && g.homeDouble;
        const side = (one, two) => (dbl ? [ttblPerson(two && two.leaguePlayerOne), ttblPerson(two && two.leaguePlayerTwo)].filter(Boolean).join(" / ") : ttblPerson(one));
        const games = [];
        for (let n = 1; n <= 5; n++) {
          const a = g[`set${n}HomeScore`], b = g[`set${n}AwayScore`];
          if (a == null || b == null) break;
          games.push(`${a}-${b}`);
        }
        return { home: side(g.homePlayer, g.homeDouble), away: side(g.awayPlayer, g.awayDouble), s: [g.homeSets || 0, g.awaySets || 0],
          g: games.join(","), st: g.gameState === "Finished" ? "done" : "live" };
      });
    } catch (e) {}
    return tie;
  }));
  const out = { updated: new Date().toISOString(), ties };
  ctx.waitUntil(cache.put(key, new Response(JSON.stringify(out), { headers: { "Content-Type": "application/json", "Cache-Control": "max-age=20" } })));
  return out;
}

// Old /tag/<slug> links for players and events that now have their own page. Cloudflare allows only 2,000 rules in
// _redirects, so build_site.py writes these to data/tag-redirects.json and the worker answers them.
let TAG_MOVES = null;
async function tagMove(env, url) {
  if (!TAG_MOVES) {
    try { TAG_MOVES = await (await env.ASSETS.fetch(new Request(url.origin + "/data/tag-redirects.json"))).json(); } catch (e) { return null; }
  }
  const slug = url.pathname.slice(5).replace(/\.html$/, "").replace(/\/$/, "");
  return TAG_MOVES[slug] || null;
}

// Cloudflare's asset server answers /x.html and /x/ with a 307 (temporary) redirect to /x. Google keeps the old
// address while a redirect is temporary, so the worker turns those into 301s.
async function assets(env, req) {
  const res = await env.ASSETS.fetch(req);
  if (res.status === 307 || res.status === 308) {
    const loc = res.headers.get("location");
    if (loc) return new Response(null, { status: 301, headers: { Location: loc, "Cache-Control": "public, max-age=86400" } });
  }
  return res;
}

// The Chop (tools/build_chop.py) is built into /defensive/ and served at the root of its own subdomain.
// Every path on that host maps to /defensive/<path>; the old eleventabletennis.com/defensive/ addresses redirect there.
// wrangler.jsonc sends these paths to the worker first ("/", "/defenders*", "/defender/*", "/calendar*", ...).
const CHOP = "defensive.eleventabletennis.com";
async function chop(req, env, url) {
  const res = await env.ASSETS.fetch(new Request(url.origin + "/defensive" + url.pathname + url.search, req));
  const loc = res.headers.get("location");
  if (loc && res.status >= 300 && res.status < 400) {   // the asset server's own redirects (e.g. /x.html to /x) stay on the subdomain
    const to = new URL(loc, url.origin);
    if (to.pathname.startsWith("/defensive")) return Response.redirect(url.origin + (to.pathname.slice(10) || "/") + to.search, res.status === 307 || res.status === 308 ? 301 : res.status);
  }
  if (res.status === 404) {   // the asset server's not-found page is Eleven's: show The Chop's own
    const nf = await env.ASSETS.fetch(new Request(url.origin + "/defensive/not-found"));
    if (nf.status === 200) return new Response(nf.body, { status: 404, headers: nf.headers });
  }
  return res;
}
function chopMove(url) {
  const p = url.pathname.slice(10) || "/";   // after "/defensive"
  return "https://" + CHOP + p.replace(/^\/rankings(\.html)?$/, "/defenders.html").replace(/^\/players\//, "/defender/") + url.search;
}

// The paths the worker handled before it ran for every request (the old run_worker_first list in wrangler.jsonc)
const WORKER_PATHS = /^\/(api\/|admin\/comments$|tag\/|defensive(\/|$)|defenders|defender\/|calendar|reading|legends|glossary|videos|chop|search(\.html)?$|$)/;

// Crawlers that send Eleven nothing back (no search traffic, no referrals) but cost a worker run per request.
// Googlebot, Bingbot and the social link-preview bots are not listed. robots.txt asks the same of them.
const BLOCKED_BOTS = /Keenable|LinkupBot|Baiduspider|meta-webindexer/i;

export default {
  async fetch(req, env, ctx) {
    if (BLOCKED_BOTS.test(req.headers.get("User-Agent") || "")) return new Response("Blocked", { status: 403, headers: { "Cache-Control": "no-store" } });
    const url = new URL(req.url);
    // The worker only runs for the paths in wrangler.jsonc's run_worker_first (every other file is served without it, so
    // costs no Workers request). www and workers.dev addresses of those paths redirect here; the rest of www is
    // redirected by a Cloudflare redirect rule.
    if (!WORKER_PATHS.test(url.pathname)) {
      if (url.hostname === "www.eleventabletennis.com" || url.hostname.endsWith(".workers.dev")) return Response.redirect("https://eleventabletennis.com" + url.pathname + url.search, 301);
      return assets(env, req);
    }
    if (url.hostname === CHOP) return chop(req, env, url);
    if (url.pathname === "/defensive" || url.pathname.startsWith("/defensive/")) return Response.redirect(chopMove(url), 301);
    if (url.pathname === "/api/ratings" || url.pathname === "/api/ratings/all") return ratings(req, env, url);
    if (url.pathname === "/admin/comments" || url.pathname.startsWith("/api/comments")) {
      if (url.hostname === "www.eleventabletennis.com") return Response.redirect("https://eleventabletennis.com" + url.pathname, 301);
      return comments(req, env, url);
    }
    if (url.pathname.startsWith("/api/")) await loadNames(env, url.origin);
    if ((url.pathname === "/api/live" || url.pathname === "/api/match") && (await switches(env, url.origin)).wtt === false) {
      return json({ error: "Live scores are unavailable", disabled: true }, 503, 60);
    }
    // The old workers.dev address and www both go to the main domain (the API stays reachable for tooling)
    if ((url.hostname.endsWith(".workers.dev") && !url.pathname.startsWith("/api/")) || url.hostname === "www.eleventabletennis.com") {
      return Response.redirect("https://eleventabletennis.com" + url.pathname + url.search, 301);
    }
    if (url.pathname === "/api/live") {
      const id = url.searchParams.get("event") || "";
      if (!/^\d{1,6}$/.test(id)) return json({ error: "event must be a WTT event id" }, 400);
      try {
        // The finished reply is cached at the edge for 6 seconds, so a crowd of readers costs one computation, not one each
        const all = url.searchParams.get("all") === "1", key = new Request(`https://eleven.internal/live-out/${id}/${all ? 1 : 0}`), cache = caches.default;
        const hit = await cache.match(key);
        if (hit) return new Response(hit.body, { headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "public, max-age=8" } });
        const out = await live(id, ctx, env, url.origin, all);
        // WTT sends only the last few points of a live match, so Eleven keeps them as they arrive. Start that record as
        // soon as a match shows live (not when someone first opens it), at most every 12 s a match: one WTT read each
        const tNow = Date.now();
        for (const m of out.live.filter((x) => !x.team && x.code).slice(0, 8)) {
          const k = `cap:${id}:${m.code}`;
          if (MEMO[k] && tNow - MEMO[k].t < 12000) continue;
          MEMO[k] = { t: tNow };
          ctx.waitUntil(matchDetail(id, m.code, ctx, env, url.origin).catch(() => {}));
        }
        // Nothing in play (finished events, gaps between sessions, crawlers on old event pages): keep the reply for 2 minutes
        const ttl = out.live.length ? 6 : 120;
        ctx.waitUntil(cache.put(key, new Response(JSON.stringify(out), { headers: { "Content-Type": "application/json", "Cache-Control": `max-age=${ttl}` } })));
        return json(out);
      } catch (err) {
        return json({ error: "Live data is unavailable right now", detail: String(err.message || err) }, 502, 5);
      }
    }
    if (url.pathname === "/api/match") {
      const id = url.searchParams.get("event") || "", code = url.searchParams.get("code") || "";
      if (!/^\d{1,6}$/.test(id) || !/^[A-Z0-9-]{10,60}$/.test(code)) return json({ error: "event and code are required" }, 400);
      try {
        // The finished reply is cached at the edge (5 s while live, 6 hours once final): many readers of one match cost one computation
        const key = new Request(`https://eleven.internal/match-out/${id}/${code}`), cache = caches.default;
        const hit = await cache.match(key);
        if (hit) return new Response(hit.body, { headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "public, max-age=5" } });
        const d = await matchDetail(id, code, ctx, env, url.origin);
        const ttl = d.status === "live" ? 5 : 21600;   // a finished match never changes: six hours, so live text's match stats cost one computation
        ctx.waitUntil(cache.put(key, new Response(JSON.stringify(d), { headers: { "Content-Type": "application/json", "Cache-Control": `max-age=${ttl}` } })));
        return json(d, 200, ttl);
      } catch (err) {
        return json({ error: "Match data is unavailable right now", detail: String(err.message || err) }, 502, 5);
      }
    }
    if (url.pathname === "/api/stream") {
      try {
        return json(await stream(ctx, url.searchParams.get("q"), url.searchParams.get("src"), url.searchParams.get("teams")), 200, 60);
      } catch (err) {
        return json({ status: "none", detail: String(err.message || err) }, 200, 30);
      }
    }
    if (url.pathname === "/api/highlights") {
      try {
        return json(await highlights(ctx, url.searchParams.get("q"), url.searchParams.get("src")), 200, 600);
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
    return assets(env, req);
  },
};
export { match, camel };
