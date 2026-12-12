// One request per page for live data: the scores strip, the homepage panel, the event page and the match pop-up all ask
// /api/live (and /api/stream) on their own timers. Answers are shared for a few seconds (the stream's for five minutes),
// and an event's full answer (&all=1) also serves a plain request. Every /api call is a Cloudflare Workers request.
(function () {
  const real = window.fetch && window.fetch.bind(window);
  if (!real) return;
  const C = new Map();
  const ttl = (u) => (u.startsWith("/api/stream") ? 3e5 : u.startsWith("/api/highlights") ? 3e5 : 10e3);
  window.fetch = function (input, init) {
    const u = typeof input === "string" ? input : "";
    if (!/^\/api\/(live|stream|club-live|highlights)\b/.test(u) || (init && init.method && init.method !== "GET")) return real(input, init);
    const now = Date.now();
    const full = u.startsWith("/api/live?") && !/[?&]all=1/.test(u) ? u + "&all=1" : null;
    let hit = C.get(u);
    if ((!hit || now - hit.t > ttl(u)) && full && C.get(full) && now - C.get(full).t <= ttl(u)) hit = C.get(full);
    if (!hit || now - hit.t > ttl(u)) {
      hit = { t: now, p: real(u, init).then(async (r) => ({ ok: r.ok, status: r.status, body: await r.text() })) };
      hit.p.then((x) => { if (!x.ok) C.delete(u); }, () => C.delete(u));
      C.set(u, hit);
    }
    return hit.p.then((x) => new Response(x.body, { status: x.status, headers: { "Content-Type": "application/json" } }));
  };
})();
// Reader display settings, kept in this browser only: hide results (spoiler-free), UK or local time, 12- or 24-hour clock.
// Loaded in <head> before anything draws, so hidden scores never flash up.
(function () {
  const KEY = "eleven-prefs";
  let P = {};
  try { P = JSON.parse(localStorage.getItem(KEY) || "{}") || {}; } catch (e) { P = {}; }
  const root = document.documentElement;
  if (P.spoil) root.classList.add("spoil");
  window.ElevenPrefs = P;

  // Times: every "en-GB" date and time on the site goes through these, so one patch covers them all.
  // A call that names its own time zone (UK time tooltips, UTC dates) keeps it.
  if (P.tz === "uk" || P.h12) {
    ["toLocaleString", "toLocaleTimeString", "toLocaleDateString"].forEach((k) => {
      const f = Date.prototype[k];
      Date.prototype[k] = function (loc, o) {
        if (loc === "en-GB") {
          o = Object.assign({}, o);
          if (P.tz === "uk" && !("timeZone" in o)) o.timeZone = "Europe/London";
          if (P.h12 && k !== "toLocaleDateString" && (o.hour || k === "toLocaleTimeString") && !("hour12" in o)) {
            o.hour12 = true;
            if (o.hour === "2-digit") o.hour = "numeric";
          }
        }
        return f.call(this, loc, o);
      };
    });
  }

  function save() {
    try { localStorage.setItem(KEY, JSON.stringify(P)); } catch (e) { /* private browsing: settings last for this page only */ }
  }

  // Spoiler-free: a match's score stays hidden until the reader taps it. Revealed matches are remembered for this visit,
  // so a live refresh that redraws a card doesn't hide it again.
  const BOX = ".mc-row, .mc-rub, .lv-card, .br-match, .score-card, .champ, .cl-comp, .cl-m, .lt-hide, .lt-next";
  let seen = new Set();
  try { seen = new Set(JSON.parse(sessionStorage.getItem("eleven-rv") || "[]")); } catch (e) { /* none */ }
  const key = (el) => el.dataset.match || el.dataset.key ||
    [...el.querySelectorAll(".nm, .lv-name, .champ-ev, caption, .row > span:first-child, .cl-t")].map((x) => x.textContent.trim()).join("|");
  const hidden = (el) => root.classList.contains("spoil") && !el.classList.contains("rv") && !el.classList.contains("live-card") && !el.classList.contains("fx-card") && !(el.dataset.preview && !el.classList.contains("done") && !el.classList.contains("is-live"));
  function apply() {
    if (!root.classList.contains("spoil") || !seen.size) return;
    document.querySelectorAll(BOX).forEach((el) => { if (!el.classList.contains("rv") && seen.has(key(el))) el.classList.add("rv"); });
  }
  function reveal(e) {
    if (e.target.closest && e.target.closest(".rp-watch")) return;   // watching a replay never needs the score
    const el = e.target.closest && e.target.closest(BOX);
    if (!el || !hidden(el)) return;
    if (e.type === "keydown" && e.key !== "Enter" && e.key !== " ") return;
    e.preventDefault();
    e.stopPropagation();   // the first tap reveals; the next one opens the match as usual
    el.classList.add("rv");
    seen.add(key(el));
    try { sessionStorage.setItem("eleven-rv", JSON.stringify([...seen].slice(-300))); } catch (err) { /* none */ }
  }
  window.addEventListener("click", reveal, true);
  window.addEventListener("keydown", reveal, true);

  // The Display button in the header and its panel
  function panel() {
    const mast = document.querySelector(".masthead-inner");
    if (!mast || mast.querySelector(".dp-btn")) return;
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "dp-btn";
    btn.setAttribute("aria-expanded", "false");
    btn.setAttribute("aria-controls", "dp-panel");
    btn.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="17" r="2"/></svg><span>Display</span>';
    const pop = document.createElement("div");
    pop.className = "dp-pop";
    pop.id = "dp-panel";
    pop.hidden = true;
    const zone = (() => { try { return (Intl.DateTimeFormat().resolvedOptions().timeZone || "").split("/").pop().replace(/_/g, " "); } catch (e) { return ""; } })();
    pop.innerHTML = `<div class="wrap dp-inner">
      <label class="dp-row"><input type="checkbox" data-p="spoil"${P.spoil ? " checked" : ""}><span><b>Hide results</b><small>Scores, winners and later draw rounds stay hidden until you tap a match. Headlines and reports still name winners.</small></span></label>
      <fieldset class="dp-row"><legend>Times</legend>
        <label><input type="radio" name="dp-tz" value="local"${P.tz !== "uk" ? " checked" : ""}> My time${zone ? ` (${zone})` : ""}</label>
        <label><input type="radio" name="dp-tz" value="uk"${P.tz === "uk" ? " checked" : ""}> UK time</label></fieldset>
      <fieldset class="dp-row"><legend>Clock</legend>
        <label><input type="radio" name="dp-h" value="24"${!P.h12 ? " checked" : ""}> 24-hour</label>
        <label><input type="radio" name="dp-h" value="12"${P.h12 ? " checked" : ""}> 12-hour</label></fieldset>
    </div>`;
    const search = mast.querySelector(".sx-btn");
    mast.insertBefore(btn, search || null);
    mast.parentNode.insertAdjacentElement("afterend", pop);
    btn.addEventListener("click", () => {
      pop.hidden = !pop.hidden;
      btn.setAttribute("aria-expanded", String(!pop.hidden));
    });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !pop.hidden) { pop.hidden = true; btn.setAttribute("aria-expanded", "false"); btn.focus(); } });
    pop.addEventListener("change", (e) => {
      const t = e.target;
      if (t.dataset.p === "spoil") {
        P.spoil = t.checked;
        root.classList.toggle("spoil", P.spoil);
        if (P.spoil) { seen.clear(); document.querySelectorAll(".rv").forEach((x) => x.classList.remove("rv")); try { sessionStorage.removeItem("eleven-rv"); } catch (err) { /* none */ } }
        save();
        return;
      }
      if (t.name === "dp-tz") P.tz = t.value === "uk" ? "uk" : undefined;
      if (t.name === "dp-h") P.h12 = t.value === "12" || undefined;
      save();
      location.reload();   // times are drawn once, so redraw the page in the new format
    });
  }

  function start() {
    panel();
    apply();
    let q = 0;
    new MutationObserver(() => { clearTimeout(q); q = setTimeout(apply, 60); }).observe(document.body, { childList: true, subtree: true });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();
