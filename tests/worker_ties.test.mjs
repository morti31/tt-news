// Run: node tests/worker_ties.test.mjs
// A finished team tie read from GetMatchCardDetails (capitalised keys) must keep its rubbers and score.
import { readFileSync } from "node:fs";
import { register } from "node:module";
// worker.js pulls in "cloudflare:workers", which only exists on Cloudflare: answer it with an empty stand-in
register("data:text/javascript," + encodeURIComponent(`export async function resolve(s, c, n) { return s.startsWith("cloudflare:") ? { url: "data:text/javascript,export class DurableObject{}", shortCircuit: true } : n(s, c); }`));
const { match, camel } = await import("../worker.js");
const card = JSON.parse(readFileSync(new URL("./fixtures/tie-card-pascalcase.json", import.meta.url)));
const m = match(camel(card), {}, true, null);
const fail = (msg) => { console.error("FAIL:", msg); process.exit(1); };
if (!m || !m.team) fail("not read as a team tie");
if (m.rubbers.length !== 3) fail(`expected 3 rubbers, got ${m.rubbers.length}`);
if (m.score[0] !== 8 || m.score[1] !== 1) fail(`expected 8-1 in games, got ${m.score}`);
if (m.sides[0].nat !== "JPN" || m.sides[1].nat !== "AUS") fail("wrong sides");
console.log("ok: Japan 8-1 Australia, 3 rubbers");

// CPU guard: the list refresh must never ask WTT for the full play-by-play (575 KB a card, parsed up to a dozen at a time).
// Only the single-match pop-up (matchDetail) may use it.
const src = readFileSync(new URL("../worker.js", import.meta.url), "utf8");
const live = src.slice(src.indexOf("async function live("), src.indexOf("// ---- One match, point by point"));
if (/require_full_msg|require_play_by_play/.test(live)) fail("live() asks WTT for full play-by-play: this exceeds the free CPU limit");
console.log("ok: live() uses light match cards");

// CPU guard: a teams-only event never asks WTT for its result list (8 MB of match cards for the Mixed Team World Cup)
if (!/teamEvent \? Promise\.resolve\(\[\]\)/.test(live)) fail("live() fetches GetOfficialResult for a teams-only event");
console.log("ok: team events read finished ties from Eleven's teams file");
