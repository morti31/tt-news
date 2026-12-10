// Live text: a running account of a tournament, newest first, on event pages and in the homepage's "On now" panel.
// Built in the browser from the same /api/live answer that draws the live scores, so it adds no requests, keeps nothing
// on the server and uses no Claude or GitHub usage. Lines come from triggers in the match data:
//   a result (with "from 2-0 down" and "in a deciding game"), an upset (by world ranking), a game won in a match on
//   now (only games this page saw finish, kept for the visit), play under way and a session's summary.
(function () {
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const hm = (t) => new Date(t).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });
  const dayName = (t) => new Date(t).toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long" });
  const over = (g) => Math.max(g[0], g[1]) >= 11 && Math.abs(g[0] - g[1]) >= 2;
  const plural = (n) => / \/ /.test(n);
  const SESSION_GAP = 90 * 6e4;   // a gap this long between match starts begins a new session
  const UPSET_TOP = 20, UPSET_GAP = 15;   // a top-20 player losing to someone 15 or more places lower (or outside the top 100)

  // Games seen finishing on this page, per event, kept for the visit so a reload doesn't lose them
  const store = (id) => { try { return JSON.parse(sessionStorage.getItem("eleven-lt-" + id) || "null") || { seen: {}, lines: [] }; } catch (e) { return { seen: {}, lines: [] }; } };
  const keep = (id, s) => { try { sessionStorage.setItem("eleven-lt-" + id, JSON.stringify({ seen: s.seen, lines: s.lines.slice(-80) })); } catch (e) { /* private browsing */ } };

  function gameLines(id, d) {
    const s = store(id), now = new Date().toISOString();
    for (const m of d.live || []) {
      if (m.team || !m.code || !Array.isArray(m.games)) continue;
      const done = m.games.filter(over);
      const was = s.seen[m.code];
      s.seen[m.code] = done.length;
      if (was === undefined) continue;   // games already over when the page opened have no time of their own: the score card shows them
      for (let k = was; k < done.length; k++) {
        const g = done[k], w = g[0] > g[1] ? 0 : 1;
        const sc = [0, 0];
        done.slice(0, k + 1).forEach((x) => sc[x[0] > x[1] ? 0 : 1]++);
        const pl = plural(m.sides[w].name);
        const lead = sc[w] === sc[1 - w] ? `level${pl ? "" : "s"} at ${sc[w]}-${sc[1 - w]}`
          : sc[w] > sc[1 - w] ? `lead${pl ? "" : "s"} ${sc[w]}-${sc[1 - w]}` : `cut${pl ? "" : "s"} it to ${sc[w]}-${sc[1 - w]}`;
        s.lines.push({ t: now, key: `${m.code}|g${k}`, code: m.code, tag: `Game ${k + 1}`, kind: "game",
          text: `${m.sides[w].name} take${pl ? "" : "s"} it ${g[w]}-${g[1 - w]} and ${lead}.`,
          sub: `${m.sides[0].name} v ${m.sides[1].name} · ${m.label || ""}` });
      }
    }
    keep(id, s);
    return s.lines;
  }

  function resultLine(m) {
    const w = m.score[0] > m.score[1] ? 0 : 1, W = m.sides[w] || {}, L = m.sides[1 - w] || {};
    const sc = `${m.score[w]}-${m.score[1 - w]}`;
    const games = (m.games || []).map((g) => `${g[w]}-${g[1 - w]}`).join(", ");
    // from two games down, and whether it went the distance
    let run = [0, 0], deficit = 0;
    for (const g of (m.games || []).filter(over)) { run[g[0] > g[1] ? 0 : 1]++; deficit = Math.max(deficit, run[1 - w] - run[w]); }
    const best = m.best || 2 * Math.max(...m.score) - 1;
    const decider = !m.team && m.score[0] + m.score[1] === best && best > 1;
    const how = [deficit >= 2 ? `from ${deficit}-0 down` : "", decider ? "in a deciding game" : ""].filter(Boolean).join(", ");
    const upset = !m.team && L.rank && L.rank <= UPSET_TOP && (!W.rank || W.rank - L.rank >= UPSET_GAP);
    const verb = m.team || plural(W.name || "") ? "beat" : "beats";
    const text = upset
      ? `${W.name} (${W.rank ? `world no. ${W.rank}` : "outside the top 100"}) ${verb} ${L.name} (no. ${L.rank}) ${sc}${how ? `, ${how}` : ""}.`
      : `${W.name} ${verb} ${L.name} ${sc}${how ? `, ${how}` : ""}.`;
    return { t: m.end || m.start, key: m.code, code: m.code, kind: upset ? "upset" : "result", tag: upset ? "Upset" : "Result", text,
      sub: [m.label, m.team ? "" : games].filter(Boolean).join(" · "), alt: `${m.sides[0].name} v ${m.sides[1].name} has finished.`, upset, decider };
  }

  function sessionLines(d, capped) {
    const all = (d.results || []).concat(d.live || []).filter((m) => m.start).sort((a, b) => a.start.localeCompare(b.start));
    const groups = [];
    for (const m of all) {
      const g = groups[groups.length - 1];
      if (g && Date.parse(m.start) - Date.parse(g[g.length - 1].start) < SESSION_GAP) g.push(m); else groups.push([m]);
    }
    if (capped) groups.shift();   // the oldest session may be cut short by the size of WTT's result list
    const out = [], now = Date.now();
    groups.forEach((g, i) => {
      out.push({ t: g[0].start, key: `s|${g[0].start}`, kind: "session", tag: "Session", text: "Play under way." });
      const ends = g.map((m) => m.end || m.start).sort();
      const last = ends[ends.length - 1];
      const finished = g.every((m) => m.status !== "live") && (i < groups.length - 1 || now - Date.parse(last) > 30 * 6e4);
      if (!finished) return;
      const r = g.map(resultLine), up = r.filter((x) => x.upset).length, dec = r.filter((x) => x.decider).length;
      out.push({ t: last, key: `s|${g[0].start}|end`, kind: "summary", tag: "Session", alt: "Session over.",
        text: `Session over: ${g.length} match${g.length === 1 ? "" : "es"}, ${up ? `${up} upset${up === 1 ? "" : "s"}` : "no upsets"}, ${dec ? dec : "none"} went to a deciding game.` });
    });
    return out;
  }

  // Every line for an event, newest first
  function lines(id, d, opts = {}) {
    const res = (d.results || []).filter((m) => m.sides && m.sides.length === 2 && m.score).map(resultLine);
    const games = gameLines(id, d);
    const live = new Set((d.live || []).map((m) => m.code));
    games.forEach((g) => (g.done = !live.has(g.code)));
    const sess = opts.sessions === false ? [] : sessionLines(d, (d.results || []).length >= (opts.cap || 150));
    const since = Date.now() - 4 * 864e5;
    return res.concat(games, sess).filter((x) => x.t && Date.parse(x.t) > since).sort((a, b) => b.t.localeCompare(a.t) || (a.kind === "summary" ? -1 : 1));
  }

  function item(x, id, mini) {
    const reveal = x.alt ? ` data-match="${x.code ? `${esc(id)}|${esc(x.code)}` : `lt|${esc(x.key)}`}"` : x.code ? ` data-match="${esc(id)}|${esc(x.code)}"` : "";
    const cls = `lt-item lt-${x.kind}${x.alt ? " lt-hide" : ""}${x.kind === "game" && x.done ? " lt-gdone" : ""}`;
    const tag = x.alt && x.kind === "upset" ? `<span class="lt-tag lt-out">${esc(x.tag)}</span><span class="lt-tag lt-alt">Result</span>` : `<span class="lt-tag">${esc(x.tag)}</span>`;
    if (mini) return `<li class="${cls}"${reveal}><time>${hm(x.t)}</time> <span class="lt-out">${esc(x.text)}</span>${x.alt ? `<span class="lt-alt">${esc(x.alt)} Tap to reveal.</span>` : ""}</li>`;
    return `<li class="${cls}"${reveal}${x.code ? ' tabindex="0" role="button"' : ""}><time data-lt="hm" datetime="${esc(x.t)}">${hm(x.t)}</time><div>${tag}`
      + `<p class="lt-x lt-out">${esc(x.text)}</p>${x.alt ? `<p class="lt-x lt-alt">${esc(x.alt)} Tap to reveal.</p>` : ""}`
      + `${x.sub ? `<p class="lt-sub${x.alt ? " lt-out" : ""}">${esc(x.sub)}</p>` : ""}</div></li>`;
  }

  // Event pages: the full feed, by day, the newest 15 lines first with the rest a tap away
  function render(box, id, d) {
    const L = lines(id, d);
    box.hidden = !L.length;
    if (!L.length) return;
    const list = box.querySelector(".lt-list");
    const open = box.dataset.all === "1";
    const show = open ? L : L.slice(0, 15);
    let html = "", lastDay = "";
    for (const x of show) {
      const dn = dayName(x.t);
      if (dn !== lastDay) { html += `<li class="lt-day">${esc(dn)}</li>`; lastDay = dn; }
      html += item(x, id);
    }
    if (list.dataset.h !== html) { list.dataset.h = html; list.innerHTML = html; }
    const more = box.querySelector(".lt-more");
    more.hidden = open || L.length <= 15;
    if (!more.dataset.on) { more.dataset.on = "1"; more.addEventListener("click", () => { box.dataset.all = "1"; render(box, id, d); }); }
  }

  // Homepage: the newest three results, upsets and games, linking to the event page
  function mini(id, d, url) {
    const L = lines(id, d, { sessions: false, cap: 40 }).filter((x) => x.kind !== "session").slice(0, 3);
    if (!L.length) return "";
    return `<div class="lv-grp lt-mini"><span class="lab">Live text</span><ul>${L.map((x) => item(x, id, true)).join("")}</ul>`
      + `<a class="lt-follow" href="${esc(url)}#live-text">Follow live text</a></div>`;
  }

  window.ElevenText = { render, mini, lines };
})();
