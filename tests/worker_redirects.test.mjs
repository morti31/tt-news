// Run: node tests/worker_redirects.test.mjs
// Cloudflare's asset server answers /x.html and /x/ with 307s; the worker must pass them on as 301s.
import { register } from "node:module";
register("data:text/javascript," + encodeURIComponent(`export async function resolve(s, c, n) { return s.startsWith("cloudflare:") ? { url: "data:text/javascript,export class DurableObject{}", shortCircuit: true } : n(s, c); }`));
const worker = (await import("../worker.js")).default;
const env = { ASSETS: { fetch: async (req) => {
  const u = new URL(req.url);
  if (u.pathname.endsWith(".html") || (u.pathname.length > 1 && u.pathname.endsWith("/"))) return new Response(null, { status: 307, headers: { Location: u.pathname.replace(/\.html$|\/$/, "") } });
  return new Response("ok", { status: 200 });
} } };
const fail = (msg) => { console.error("FAIL:", msg); process.exit(1); };
for (const p of ["/players/wang-chuqin.html", "/news/some-story/"]) {
  const r = await worker.fetch(new Request("https://eleventabletennis.com" + p), env, { waitUntil() {} });
  if (r.status !== 301) fail(`${p}: expected 301, got ${r.status}`);
}
const ok = await worker.fetch(new Request("https://eleventabletennis.com/players/wang-chuqin"), env, { waitUntil() {} });
if (ok.status !== 200) fail("clean address should be served");
console.log("ok: .html and trailing-slash redirects are 301s");
