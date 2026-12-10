// Live text: a running account of a tournament, newest first, on event pages and (three headlines) in the homepage's
// "On now" panel. Written in the browser from data the site already has:
//   /api/live                    scores, results and world rankings (the same answer that draws the live scores)
//   /data/livetext/<id>.json     head-to-heads, season records, titles, form and ages (tools/livetext_facts.py, at deploy)
//   /data/draws/<id>.json        the draw, for who each winner plays next and when
//   /api/match                   point by point, for match stats and the moments of a match in play (finished matches
//                                are cached at the edge for six hours, so a crowd of readers costs one computation)
// No Claude or GitHub usage while it runs. Entries: match starting (preview), moments in play (runs of points, game and
// match points saved, time-outs, games won), results (with stats, the head-to-head and the next match), upsets,
// titles, session summaries and what's coming up. Once a day's play is over the day folds into "As it happened".
(function () {
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const hm = (t) => new Date(t).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });
  const dayName = (t) => new Date(t).toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long" });
  const dayKey = (t) => new Date(t).toLocaleDateString("en-CA");
  const whenTxt = (t) => new Date(t).toLocaleString("en-GB", { weekday: "long", hour: "2-digit", minute: "2-digit" }).replace(/^(\w+) /, "$1 at ").replace(",", "");
  const monthYr = (d) => new Date(d + "T12:00:00Z").toLocaleDateString("en-GB", { month: "long", year: "numeric" });
  const over = (g) => Math.max(g[0], g[1]) >= 11 && Math.abs(g[0] - g[1]) >= 2;
  const norm = (s) => String(s || "").normalize("NFKD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/[^a-z]+/g, " ").trim();
  const plural = (n) => / \/ /.test(n || "");
  const NUM = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"];
  const num = (n) => NUM[n] || String(n);
  const ORD = ["", "first", "second", "third", "fourth", "fifth", "sixth", "seventh"];
  const FAMILY_FIRST = new Set(["CHN", "HKG", "KOR", "MAC", "PRK", "TPE"]);
  const SESSION_GAP = 90 * 6e4;
  const UPSET_TOP = 20, UPSET_GAP = 15;   // a top-20 player losing to someone 15 or more places lower (or outside the top 100)
  const SHOW = 6;                          // entries shown before "Show all"

  // ---- Names: "Moregardh", "Wang", "Lebrun" (full names when both players share a surname, or for pairs and teams)
  function short(side, other) {
    const n = String(side.name || "");
    const s = (x, nat) => { const p = String(x).trim().split(" "); return FAMILY_FIRST.has(nat) ? p[0] : p[p.length - 1]; };
    if (side.team || !/ /.test(n)) return n;
    if (plural(n)) return n.split(" / ").map((x) => s(x, side.nat)).join(" / ");
    if (other && !plural(other.name) && s(n, side.nat) === s(other.name, other.nat)) return n;
    return s(n, side.nat);
  }
  const verbS = (name, v) => (plural(name) ? v : v + "s");
  const pick = (key, list) => { let h = 0; for (const c of String(key)) h = (h * 31 + c.charCodeAt(0)) >>> 0; return list[h % list.length]; };
  const ORDW = ["", "first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth", "eleventh", "twelfth"];
  const ordN = (n) => ORDW[n] || n + (n % 100 >= 11 && n % 100 <= 13 ? "th" : ["th", "st", "nd", "rd"][n % 10] || "th");
  function pf(f, name) { const id = pidOf(f, name); return id && f.players ? f.players[id] : null; }
  const he = (p, name) => (plural(name) ? "they" : p && p.g === "W" ? "she" : p && p.g === "M" ? "he" : "they");
  const his = (p, name) => (plural(name) ? "their" : p && p.g === "W" ? "her" : p && p.g === "M" ? "his" : "their");
  const cap = (x) => x.charAt(0).toUpperCase() + x.slice(1);
  // This event's finished matches for a player, oldest first (before a given time)
  function path(d, name, before) {
    return (d.results || []).filter((m) => !m.team && m.end && (!before || m.end < before) && m.sides.some((x) => norm(x.name) === norm(name)))
      .sort((a, b) => a.end.localeCompare(b.end)).map((m) => { const i = m.sides.findIndex((x) => norm(x.name) === norm(name)); return { won: m.score[i] > m.score[1 - i], lost: m.score[1 - i], m }; });
  }
  // A player's current run, from the facts file (other events) plus this event's results
  function streak(f, d, name, before) {
    const p = pf(f, name);
    let [t, n] = (p && p.streak) || [null, 0];
    for (const r of path(d, name, before)) { const x = r.won ? "W" : "L"; if (x === t) n++; else { t = x; n = 1; } }
    return t ? { t, n } : null;
  }
  function seedOf(dr, name) {
    for (const ev of Object.values((dr && dr.events) || {})) for (const m of ((ev.rounds || [])[0] || {}).matches || []) for (const p of m.players || []) if (p && norm(p.name) === norm(name) && p.seed) return p.seed;
    return null;
  }

  // ---- Shared data, loaded once a page
  const S = { facts: {}, draw: {}, det: {}, pending: {}, livePbp: {}, rerender: null };
  try { Object.assign(S.det, JSON.parse(sessionStorage.getItem("eleven-lt-det2") || "{}")); } catch (e) { /* none */ }
  const saveDet = () => { try { const keep = {}; Object.entries(S.det).slice(-60).forEach(([k, v]) => (keep[k] = v)); sessionStorage.setItem("eleven-lt-det2", JSON.stringify(keep)); } catch (e) { /* none */ } };
  function loadOnce(kind, id, url) {
    if (S[kind][id] !== undefined) return;
    S[kind][id] = null;
    fetch(url, { cache: "no-cache" }).then((r) => (r.ok ? r.json() : null)).then((x) => { S[kind][id] = x || false; S.rerender && S.rerender(); }).catch(() => (S[kind][id] = false));
  }

  // Point by point for one match: finished matches once (kept for the visit), matches in play every 30 seconds
  function detail(id, code, live) {
    const k = `${id}|${code}`, now = Date.now();
    if (!live && S.det[k]) return S.det[k];
    const p = S.pending[k];
    if (p && now - p < (live ? 30000 : 600000)) return live ? S.livePbp[k] : S.det[k];
    S.pending[k] = now;
    fetch(`/api/match?event=${encodeURIComponent(id)}&code=${encodeURIComponent(code)}`).then((r) => (r.ok ? r.json() : null)).then((m) => {
      if (!m || !Array.isArray(m.points)) return;
      if (m.status === "live") { S.livePbp[k] = { ...pbpStats(m), raw: m.points, at: Date.now() }; }
      else { S.det[k] = { ...pbpStats(m), raw: m.points }; saveDet(); }
      S.rerender && S.rerender();
    }).catch(() => {});
    return live ? S.livePbp[k] : S.det[k];
  }

  // Match stats from the point by point: points won, the longest run, game and match points saved, time-outs, the
  // biggest deficit turned round inside a game
  function pbpStats(m) {
    const pts = [0, 0], saved = { gp: [0, 0], mp: [0, 0] }, tos = [], mpAt = [], fight = [], runs = [];
    const srv = [[0, 0], [0, 0]], chances = [0, 0], gamesWon = [0, 0], deuce = [0, 0];
    let best = { side: -1, n: 0 }, prevWinner = -1;
    (m.points || []).forEach((g, gi) => {
      const list = g.filter((p) => p.k === "p");
      let low = [0, 0], run = null;
      const endRun = (i) => {
        if (!run || run.n < 4) return;
        const p = list[i], me = (x) => (run.side === 0 ? x : [x[1], x[0]]);
        const from = me(run.from), to = me([p.h, p.a]);
        runs.push({ side: run.side, n: run.n, game: gi + 1, from, to, endsGame: over([p.h, p.a]),
          gpSaved: from[1] >= 10 && from[1] > from[0] ? Math.min(run.n, from[1] - from[0]) : 0, afterLosing: prevWinner === 1 - run.side });
        if (run.n > best.n) best = { side: run.side, n: run.n, game: gi + 1, from, to };
      };
      // WTT's server field usually names the server of the next point (a game's first serve pair shows as
      // 0, 1, 1, 0, 0...); when it does, a point's server is the previous point's field
      const shifted = list.length > 2 && list[0].s !== list[1].s && list[1].s === list[2].s;
      list.forEach((p, i) => {
        pts[p.w]++;
        const sv = shifted && i ? list[i - 1].s : p.s;
        if (sv === 0 || sv === 1) { srv[sv][1]++; if (p.w === sv) srv[sv][0]++; }
        if (run && run.side === p.w) run.n++;
        else { endRun(i - 1); run = { side: p.w, n: 1, from: i ? [list[i - 1].h, list[i - 1].a] : [0, 0] }; }
        low = [Math.min(low[0], p.h - p.a), Math.min(low[1], p.a - p.h)];
        if (p.tag && i + 1 < list.length) {
          const lead = p.h > p.a ? 0 : 1;
          chances[lead]++;
          if (list[i + 1].w !== lead) { saved[p.tag === "MP" ? "mp" : "gp"][1 - lead]++; if (p.tag === "MP") mpAt.push({ by: 1 - lead, game: gi + 1, sc: lead === 1 ? [p.h, p.a] : [p.a, p.h] }); }
        }
      });
      endRun(list.length - 1);
      const last = list[list.length - 1];
      if (last && over([last.h, last.a])) {
        const w = last.h > last.a ? 0 : 1;
        gamesWon[w]++;
        if (Math.min(last.h, last.a) >= 10) deuce[w]++;
        if (-low[w] >= 3) {
          // the score at the winner's lowest point in the game
          let worst = null;
          list.forEach((p) => { const d0 = w === 0 ? p.h - p.a : p.a - p.h; if (d0 === low[w] && !worst) worst = w === 0 ? [p.h, p.a] : [p.a, p.h]; });
          fight.push({ side: w, game: gi + 1, down: -low[w], at: worst });
        }
        prevWinner = w;
      }
      g.filter((p) => p.k === "to" && (p.by === 0 || p.by === 1)).forEach((t) => tos.push({ by: t.by, game: gi + 1, sc: t.by === 0 ? [t.h, t.a] : [t.a, t.h] }));
    });
    return { pts, best, saved, mpAt, tos, fight, runs, srv, chances, gamesWon, deuce, games: (m.points || []).length, partial: !!m.partial, n: pts[0] + pts[1] };
  }

  // ---- Head-to-head before a given time: the facts file (other events) plus this event's earlier results
  function pidOf(f, name) { return f && f.ids ? f.ids[norm(name)] : null; }
  function h2h(f, d, a, b, before) {
    const pa = pidOf(f, a), pb = pidOf(f, b);
    if (!pa || !pb) return null;
    const rec = (f.h2h || {})[[pa, pb].sort().join("|")] || { w: {}, last: null, first: null };
    let first = rec.first || null;
    const w = [rec.w[pa] || 0, rec.w[pb] || 0];
    let last = rec.last ? { ...rec.last, win: rec.last.win === pa ? 0 : 1 } : null;
    for (const m of (d.results || []).slice().reverse()) {
      if (!m.sides || m.team || !m.end || (before && m.end >= before)) continue;
      const n = m.sides.map((x) => norm(x.name));
      const i = n.indexOf(norm(a)), j = n.indexOf(norm(b));
      if (i < 0 || j < 0) continue;
      const won = m.score[i] > m.score[j] ? 0 : 1;
      w[won]++;
      if (!first) first = m.end.slice(0, 10);
      last = { e: "this event", d: m.end.slice(0, 10), r: (m.label || "").split(", ")[1] || "", win: won, s: [Math.max(...m.score), Math.min(...m.score)] };
    }
    return { w, last, n: w[0] + w[1], span: span(first) };
  }
  // How far back the head-to-head goes: Eleven's records start in 2021, so the span says which years it covers
  function span(first) {
    if (!first) return "in international events since 2021";
    const yrs = (Date.now() - Date.parse(first + "T12:00:00Z")) / (365.25 * 864e5);
    if (yrs <= 1) return "in international events over the last year";
    if (first.slice(0, 4) <= "2021") return "in international events since 2021";
    return `in international events over the last ${num(Math.ceil(yrs))} years`;
  }
  const meetings = (n) => (n === 1 ? "meeting" : "meetings");
  const wonOf = (k, n) => (k === n ? (n === 2 ? "both" : `all ${num(n)}`) + " of their meetings" : `${num(k)} of their ${num(n)} meetings`);

  // ---- Who the winner plays next, from the draw (filled in from today's results where the draw file lags)
  function nextUp(dr, d, m, wName) {
    if (!dr || !dr.events) return null;
    const key = /^women/i.test(m.label) ? "women" : /^men/i.test(m.label) ? "men" : /^mixed/i.test(m.label) ? "mixed" : null;
    const ev = key && dr.events[key];
    if (!ev) return null;
    const names = m.sides.map((x) => norm(x.name));
    const nm = (p) => (p && p.name ? norm(p.name) : "");
    for (let r = 0; r < ev.rounds.length; r++) {
      const ms = ev.rounds[r].matches || [];
      const i = ms.findIndex((x) => (x.players || []).filter(Boolean).length === 2 && x.players.every((p) => names.includes(nm(p))));
      if (i < 0) continue;
      if (r === ev.rounds.length - 1) return { title: true, event: ev.name };
      const nr = ev.rounds[r + 1], nx = (nr.matches || [])[Math.floor(i / 2)] || {};
      const sib = ms[i ^ 1] || {};
      let opp = (nx.players || [])[(i % 2) ^ 1];
      if (!opp || !opp.name) {
        const sp = (sib.players || []).filter(Boolean);
        if (sib.winner === 0 || sib.winner === 1) opp = sib.players[sib.winner];
        else if (sp.length === 2) {
          const done = (d.results || []).find((x) => x.sides && x.sides.every((s) => sp.some((p) => nm(p) === norm(s.name))));
          opp = done ? done.sides[done.score[0] > done.score[1] ? 0 : 1] : null;
          if (!opp) return { round: nr.round, pair: sp.map((p) => p.name), when: nx.when };
        }
      }
      return { round: nr.round, opp: opp && opp.name, when: nx.when };
    }
    return null;
  }

  // ---- Lines
  function preview(m, f, d) {
    const [A, B] = m.sides;
    const rk = (s, first) => (s.rank ? (first ? ` (world no. ${s.rank})` : ` (no. ${s.rank})`) : "");
    const bits = [];
    const h = !m.team && h2h(f, d, A.name, B.name, m.start);
    if (h) {
      if (!h.n) bits.push("They have not met in international events since at least 2021.");
      else {
        const top = h.w[0] > h.w[1] ? A : B;
        const lead = h.w[0] === h.w[1] ? `They have won ${num(h.w[0])} each from ${num(h.n)} ${meetings(h.n)} ${h.span}`
          : (h.n === 1 ? `${short(top, top === A ? B : A)} won their only meeting ${h.span}` : `${short(top, top === A ? B : A)} ${plural(top.name) ? "have" : "has"} won ${wonOf(Math.max(...h.w), h.n)} ${h.span}`);
        const L = h.last, lw = L && (L.win === 0 ? A : B), ll = L && (L.win === 0 ? B : A);
        const where = L ? (L.e === "this event" ? "earlier at this event" : `${L.r ? `in the ${L.r} of ` : "at "}${L.e}${L.d ? ` in ${monthYr(L.d)}` : ""}`) : "";
        const leader = h.w[0] === h.w[1] ? null : h.w[0] > h.w[1] ? A : B;
        const at = where.replace(/^in the /, "the ").replace(/^at /, "");
        bits.push(!L ? `${lead}.` : h.n === 1 ? `${lead}: ${at}, ${L.s.join("-")}.` : leader === lw ? `${lead}, including the most recent, ${at}, ${L.s.join("-")}.` : `${lead}, but ${short(lw, ll)} won the most recent, ${at}, ${L.s.join("-")}.`);
      }
    }
    const pa = f && f.players ? f.players[pidOf(f, A.name)] : null, pb = f && f.players ? f.players[pidOf(f, B.name)] : null;
    if (h && h.last && /^(final|semi-final)$/.test(h.last.r || "") && h.last.e !== "this event") bits.unshift(`A rematch of the ${h.last.r} at ${h.last.e}.`);
    const dr = S.draw[d.event] || null;
    [[A, B, pa], [B, A, pb]].forEach(([X, Y, p]) => {
      if (!p || m.team) return;
      const sd = seedOf(dr, X.name), sk = streak(f, d, X.name, m.start);
      const who = [p.defending ? "the defending champion" : "", sd === 1 ? "the top seed" : ""].filter(Boolean).join(" and ");
      if (who) bits.push(`${short(X, Y)} is ${who}.`);
      if (sk && sk.t === "W" && sk.n >= 6) bits.push(`${short(X, Y)} has won ${his(p, X.name)} last ${sk.n} matches; the last defeat was to ${p.lastLoss ? `${p.lastLoss.opp} at ${p.lastLoss.e}` : "someone else"}.`);
      if (p.age && p.age <= 20) bits.push(`${short(X, Y)} is ${p.age}.`);
    });
    const lefty = [[A, pa], [B, pb]].filter(([, p]) => p && p.hand === "left").map(([X]) => short(X, X === A ? B : A));
    if (lefty.length === 1) bits.push(`${lefty[0]} is the left-hander.`);
    const pen = [[A, pa], [B, pb]].filter(([, p]) => p && p.grip === "penhold").map(([X]) => short(X, X === A ? B : A));
    if (pen.length === 1) bits.push(`${pen[0]} plays with the penhold grip.`);
    const form = (p, s, o) => p && p.season && p.season[0] + p.season[1] >= 5 ? `${short(s, o)} ${p.season[0]}-${p.season[1]}${p.titles ? ` (${p.titles} title${p.titles === 1 ? "" : "s"})` : ""}` : "";
    const sub = [form(pa, A, B), form(pb, B, A)].filter(Boolean);
    return { t: m.start, key: `${m.code}|start`, code: m.code, kind: "start", tag: m.status === "live" ? "Under way" : "Started",
      head: `${A.name}${rk(A, true)} v ${B.name}${rk(B)}`, body: [`${m.label ? m.label[0].toUpperCase() + m.label.slice(1) : ""}${m.table ? `, ${m.table}` : ""}.`, ...bits].join(" "),
      sub: sub.length ? `This season: ${sub.join(" · ")}` : "" };
  }

  function resultLine(m, f, d, dr, id, wantDet) {
    const w = m.score[0] > m.score[1] ? 0 : 1, W = m.sides[w] || {}, L = m.sides[1 - w] || {};
    const sw = short(W, L), sl = short(L, W);
    const sc = `${m.score[w]}-${m.score[1 - w]}`;
    let run = [0, 0], deficit = 0, at = null;
    for (const g of (m.games || []).filter(over)) { run[g[0] > g[1] ? 0 : 1]++; if (run[1 - w] - run[w] > deficit) { deficit = run[1 - w] - run[w]; at = [run[w], run[1 - w]]; } }
    const best = m.best || 2 * Math.max(...m.score) - 1;
    const decider = !m.team && m.score[0] + m.score[1] === best && best > 1;
    const upset = !m.team && L.rank && L.rank <= UPSET_TOP && (!W.rank || W.rank - L.rank >= UPSET_GAP);
    const nx = nextUp(dr, d, m, W.name);
    const title = nx && nx.title;
    const how = [deficit >= 2 ? `from ${at[1]}-${at[0]} down` : "", decider ? "in a deciding game" : ""].filter(Boolean).join(", ");
    const rk = (s) => (s.rank ? ` (${s.rank})` : "");
    const st = wantDet && !m.team && m.code ? detail(id, m.code, false) : S.det[`${id}|${m.code}`];
    const pl = m.team || plural(W.name), v = (x) => (pl ? x : x.replace(/^(\w+)/, (w) => (/(s|sh|ch|x)$/.test(w) ? w + "es" : w + "s")));
    const gs = (m.games || []).filter(over), lastG = gs[gs.length - 1] || [0, 0];
    const easy = gs.length && gs.every((g) => Math.abs(g[0] - g[1]) >= 5);
    const mpSaved = st && !st.partial ? st.saved.mp[w] : 0;
    let verb;
    if (upset) verb = pick(m.code, ["stun", "knock out", "upset"]);
    else if (mpSaved) verb = `survive ${mpSaved === 1 ? "a match point" : `${num(mpSaved)} match points`} to beat`;
    else if (deficit >= 2) verb = `fight back from ${at[1]}-${at[0]} down to beat`;
    else if (decider && Math.abs(lastG[0] - lastG[1]) === 2) verb = pick(m.code, ["edge", "edge past", "squeeze past"]);
    else if (m.score[1 - w] === 0 && easy) verb = pick(m.code, ["cruise past", "brush aside", "sweep aside"]);
    else if (m.score[1 - w] === 0) verb = pick(m.code, ["sweep past", "beat"]);
    else verb = pick(m.code, ["beat", "see off", "get past", "beat"]);
    const tail = deficit >= 2 || mpSaved ? (decider ? " in a deciding game" : "") : decider && !/edge|squeeze/.test(verb) ? " in a deciding game" : "";
    const head = title
      ? `${W.name} ${pl ? "win" : "wins"} the ${nx.event.toLowerCase()} title, beating ${L.name} ${sc}${tail}`
      : upset
      ? `${W.name} (${W.rank ? `world no. ${W.rank}` : "outside the top 100"}) ${v(verb)} ${L.name} (no. ${L.rank}) ${sc}${tail}`
      : `${W.name}${rk(W)} ${v(verb)} ${L.name}${rk(L)} ${sc}${tail}`;
    const body = [];
    const fW = pf(f, W.name), fL = pf(f, L.name);
    const pbp = st && !st.partial && st.n > 20 && st.runs ? st : null;
    const he1 = cap(he(fW, W.name));
    // 1. The final game: match points saved, a run that decided it, or a comeback inside it
    const finalG = (m.games || []).filter(over).length;
    if (pbp) {
      const mp = pbp.saved.mp[w] && pbp.mpAt.filter((x) => x.by === w).pop();
      const close = pbp.runs.filter((r) => r.side === w && r.game === finalG && r.endsGame && r.from[0] - r.from[1] <= 1).pop();
      const back = pbp.fight.find((x) => x.side === w && x.game === finalG);
      if (mp) body.push(`${he1} saved the last of them at ${mp.sc.join("-")} in game ${mp.game}.`);
      else if (close) body.push(`${sw} won the last ${num(close.n)} points of game ${finalG}, from ${close.from.join("-")}${close.from[0] < close.from[1] ? " down" : ""}.`);
      else if (back && back.down >= 3 && back.at) body.push(`${sw} came from ${back.at.join("-")} down in the ${finalG === best ? "deciding" : "last"} game.`);
    }
    // 2. The story around the match
    if (fL && fL.defending) body.push(`${sl}, the defending champion, ${plural(L.name) ? "are" : "is"} out.`);
    const sW = !m.team && streak(f, d, W.name, null), sL = !m.team && streak(f, d, L.name, m.end);
    if (sL && sL.t === "W" && sL.n >= 6) body.push(`It ends ${sl}'s run of ${sL.n} straight wins.`);
    else if (sW && sW.t === "W" && sW.n >= 6) body.push(`That is ${his(fW, W.name)} ${ordN(sW.n)} win in a row.`);
    const h = !m.team && h2h(f, d, W.name, L.name, null);
    if (h && h.n) {
      const before = [h.w[0] - 1, h.w[1]];
      const tally = h.w[0] === h.w[1] ? `That levels their head-to-head at ${h.w[0]}-${h.w[1]} ${h.span}.`
        : h.w[0] > h.w[1] ? `${sw} ${plural(W.name) ? "have" : "has"} now won ${wonOf(h.w[0], h.n)} ${h.span}.`
        : `${sl} still ${verbS(L.name, "lead")} their head-to-head ${h.w[1]}-${h.w[0]} ${h.span}.`;
      if (h.n === 1) body.push("Their first meeting in international events since at least 2021.");
      else if (before[0] === 0 && before[1] >= 2) body.push(`${sw}'s first win over ${sl} in ${num(h.n)} meetings ${h.span}.`);
      else if (h.last && h.last.e !== "this event" && h.last.win === 1) body.push(`Revenge for the ${h.last.r || "defeat"}${h.last.e ? ` at ${h.last.e}` : ""}${h.last.d ? ` in ${monthYr(h.last.d)}` : ""}. ${tally}`);
      else body.push(tally);
    }
    // 3. An earlier game, only when a run turned it, saved game points, or answered a lost game
    if (pbp) {
      const r = pbp.runs.filter((x) => x.side === w && x.game !== finalG && (x.gpSaved >= 2 || (x.from[1] - x.from[0] >= 2 && x.to[0] > x.to[1]) || (x.afterLosing && x.n >= 6 && x.from[0] <= x.from[1])))
        .sort((a, b) => b.n - a.n)[0];
      if (r) body.push(r.gpSaved >= 2 ? `In game ${r.game} ${sw} saved ${num(r.gpSaved)} game points from ${r.from.join("-")}.`
        : r.from[1] - r.from[0] >= 2 ? `In game ${r.game} ${sw} turned ${r.from.join("-")} into ${r.to.join("-")} with ${num(r.n)} points in a row.`
        : `${sw} hit back in game ${r.game} with ${num(r.n)} points in a row, from ${r.from.join("-")} to ${r.to.join("-")}.`);
      if (pbp.pts[1 - w] > pbp.pts[w]) body.push(`${sl} won more points, ${pbp.pts[1 - w]} to ${pbp.pts[w]}.`);
    }
    // 4. Colour
    const marathon = (m.games || []).find((g) => Math.max(...g) >= 14);
    if (marathon) body.push(`Game ${m.games.indexOf(marathon) + 1} went to ${Math.max(...marathon)}-${Math.min(...marathon)}.`);
    const mins0 = m.start && m.end ? Math.round((Date.parse(m.end) - Date.parse(m.start)) / 6e4) : 0;
    const longest = Math.max(0, ...(d.results || []).filter((x) => !x.team && x.start && x.end && x.code !== m.code).map((x) => (Date.parse(x.end) - Date.parse(x.start)) / 6e4));
    if (!m.team && mins0 >= 50 && mins0 > longest && (d.results || []).length >= 4) body.push(`At ${mins0} minutes it is the longest match of the event so far.`);
    const pth = !m.team && path(d, W.name, null);
    if (pth && pth.length >= 2 && pth.every((r) => r.won)) { const dropped = pth.reduce((a, r) => a + r.lost, 0); body.push(dropped === 0 ? `${he1} ${plural(W.name) ? "have" : "has"} not dropped a game all week.` : `${he1} ${plural(W.name) ? "have" : "has"} dropped ${num(dropped)} game${dropped === 1 ? "" : "s"} in ${num(pth.length)} matches this week.`); }
    if (fW && fW.age && fW.age <= 20 && fL && fL.age && fL.age - fW.age >= 5) body.push(`${sw} is ${fW.age}, ${fL.age - fW.age} years younger than ${sl}.`);
    body.splice(4);
    // what's next
    if (nx && !title) {
      const rd = String(nx.round || "").toLowerCase().replace(/s$/, "");
      const when = nx.when ? `, ${whenTxt(nx.when)}` : "";
      if (nx.opp) body.push(`Next: ${nx.opp} in the ${rd}${when}.`);
      else if (nx.pair) body.push(`Next: ${nx.pair[0]} or ${nx.pair[1]} in the ${rd}${when}.`);
      else if (/final$/.test(rd)) body.push(`${sw} ${plural(W.name) ? "are" : "is"} into the ${rd}.`);
    }
    const mins = m.start && m.end ? Math.round((Date.parse(m.end) - Date.parse(m.start)) / 6e4) : 0;
    const stats = [];
    if (st && !st.partial && st.n > 20 && st.srv) {
      const nmx = (i) => short(m.sides[i] || {}, m.sides[1 - i] || {});
      const pc = (x) => (x[1] ? Math.round((100 * x[0]) / x[1]) + "%" : "-");
      stats.push(`Points ${st.pts[w]}-${st.pts[1 - w]}`);
      if (st.srv[0][1] && st.srv[1][1]) {
        stats.push(`On serve: ${nmx(w)} ${pc(st.srv[w])}, ${nmx(1 - w)} ${pc(st.srv[1 - w])}`);
        stats.push(`On return: ${nmx(w)} ${pc([st.srv[1 - w][1] - st.srv[1 - w][0], st.srv[1 - w][1]])}, ${nmx(1 - w)} ${pc([st.srv[w][1] - st.srv[w][0], st.srv[w][1]])}`);
      }
      const gp = [w, 1 - w].filter((i) => st.chances[i]).map((i) => `${nmx(i)} ${Math.min(st.gamesWon[i], st.chances[i])}/${Math.max(st.chances[i], st.gamesWon[i])}`);
      if (gp.length) stats.push(`Game points taken: ${gp.join(", ")}`);
      const dz = st.deuce[0] + st.deuce[1];
      if (dz) stats.push(`Deuce games: ${dz} (${nmx(w)} ${st.deuce[w]}-${st.deuce[1 - w]})`);
      const cb = st.fight.slice().sort((a, b) => b.down - a.down)[0];
      if (cb && cb.at) stats.push(`Biggest comeback: ${nmx(cb.side)} from ${cb.at.join("-")}, game ${cb.game}`);
      if (st.best.n >= 4) stats.push(`Best run ${st.best.n} (${nmx(st.best.side)})`);
      if (st.tos.length) stats.push(`Time-out${st.tos.length > 1 ? "s" : ""}: ${st.tos.map((t) => `${nmx(t.by)} (${t.sc.join("-")}, game ${t.game})`).join(", ")}`);
    }
    if (mins > 5 && mins < 240) stats.push(`${mins} min`);
    const games = (m.games || []).map((g) => `${g[w]}-${g[1 - w]}`).join(", ");
    return { t: m.end || m.start, key: m.code, code: m.code, kind: title ? "title" : upset ? "upset" : "result", tag: title ? "Champion" : upset ? "Upset" : "Result",
      head, body: body.join(" "), sub: [m.label, m.team ? "" : games].filter(Boolean).join(" · "), stats: stats.join(" · "),
      alt: `${m.sides[0].name} v ${m.sides[1].name} has finished.`, upset, decider, mins, names: `${sw} v ${sl}` };
  }

  // Moments in a match on now, from its point by point: runs of five or more, game points saved, time-outs, games won
  function moments(id, m, st) {
    const out = [], A = m.sides[0], B = m.sides[1], nmS = (i) => short(m.sides[i], m.sides[1 - i]);
    if (!st || !st.raw) return out;
    const all = [];
    st.raw.forEach((g, gi) => g.forEach((p) => all.push({ ...p, game: gi + 1 })));
    // a time for each point. WTT gives none, so: a finished match spreads its points evenly between its start and end;
    // in a match on now, points already played when the page first saw them are spread between the start and then
    let times;
    const t0 = Date.parse(m.start || "");
    if (m.status !== "live" && m.end && t0) times = all.map((p, i) => t0 + ((i + 1) / all.length) * (Date.parse(m.end) - t0));
    else {
      const seen = S.livePbp[`${id}|${m.code}`] || st;
      seen.first = seen.first || { at: seen.at || Date.now(), n: all.length };
      seen.times = seen.times || [];
      const s0 = t0 || seen.first.at - 60000;
      all.forEach((p, i) => { if (!seen.times[i]) seen.times[i] = i < seen.first.n ? s0 + ((i + 1) / Math.max(1, seen.first.n)) * (seen.first.at - s0) : seen.at || Date.now(); });
      times = seen.times;
    }
    const iso = (i) => new Date(times[i]).toISOString();
    const won = [0, 0];
    let runSide = -1, runN = 0, runFrom = null;
    for (let i = 0; i < all.length; i++) {
      const p = all[i];
      if (p.k === "to") {
        const by = p.by, sc = by === 0 ? `${p.h}-${p.a}` : `${p.a}-${p.h}`;
        if (by === 0 || by === 1) out.push({ t: iso(i), key: `${m.code}|to${i}`, code: m.code, kind: "moment", tag: "Time-out", live: true,
          head: `Time-out: ${nmS(by)}, ${sc} in game ${p.game}`, sub: `${A.name} v ${B.name} · ${m.label || ""}` });
        continue;
      }
      if (p.k !== "p") continue;
      const prev = all.slice(0, i).reverse().find((x) => x.k === "p");
      const sameGame = prev && prev.game === p.game;
      if (p.w === runSide && sameGame) runN++;
      else { if (runN >= 5 && prev) pushRun(all.indexOf(prev)); runSide = p.w; runN = 1; runFrom = sameGame ? [prev.h, prev.a] : [0, 0]; }
      const gameOver = over([p.h, p.a]);
      if (gameOver) {
        const w = p.h > p.a ? 0 : 1;
        won[w]++;
        // game points the winner saved in this game
        const g = all.filter((x) => x.k === "p" && x.game === p.game);
        let sv = 0, svMP = false;
        g.forEach((x, j) => { if (x.tag && g[j + 1] && g[j + 1].w !== (x.h > x.a ? 0 : 1) && (x.h > x.a ? 0 : 1) !== w) { sv++; if (x.tag === "MP") svMP = true; } });
        const need = Math.ceil((m.best || 7) / 2);
        const lead = won[w] >= need ? `${verbS(m.sides[w].name, "win")} the match ${won[w]}-${won[1 - w]}` : won[0] === won[1] ? `${verbS(m.sides[w].name, "level")} at ${won[w]}-${won[1 - w]}` : won[w] > won[1 - w] ? `${verbS(m.sides[w].name, "lead")} ${won[w]}-${won[1 - w]}` : `${verbS(m.sides[w].name, "cut")} it to ${won[w]}-${won[1 - w]}`;
        const pt = svMP ? "match point" : "game point";
        const extra = sv ? `, after saving ${sv === 1 ? `a ${pt}` : `${num(sv)} ${pt}s`}` : runSide === w && runN >= 4 ? `, winning the last ${num(runN)} points` : "";
        const matchOver = m.status !== "live";
        if (won[w] >= need && m.status !== "live") continue;   // the result says it
        out.push({ t: iso(i), key: `${m.code}|g${p.game}`, code: m.code, kind: "moment", tag: `Game ${p.game}`, live: true,
          head: `${nmS(w)} ${verbS(m.sides[w].name, "take")} game ${p.game} ${Math.max(p.h, p.a)}-${Math.min(p.h, p.a)} and ${lead}${extra}`,
          sub: `${A.name} v ${B.name} · ${m.label || ""}`, done: matchOver });
        if (runN >= 5) { pushRun(i); runN = 0; runSide = -1; }
      }
    }
    if (runN >= 5) pushRun(all.length - 1, true);
    function me(x) { return runSide === 0 ? x : [x[1], x[0]]; }
    function pushRun(j, ongoing) {
      const p = all[j];
      if (!p || over([p.h, p.a])) return;   // a run that ended a game is told in that game's line
      // only runs that change the game: a deficit turned into a lead, game points saved, or level (or one point
      // either way) to a lead of four or more. A run that only stretches a lead is left to the stats line.
      const f0 = me(runFrom), f1 = me([p.h, p.a]);
      const turned = f0[1] - f0[0] >= 2 && f1[0] > f1[1], gps = f0[1] >= 10 && f0[1] > f0[0], pulled = Math.abs(f0[0] - f0[1]) <= 1 && f1[0] - f1[1] >= 4;
      if (!turned && !gps && !pulled) return;
      out.push({ t: iso(j), key: `${m.code}|run${j}`, code: m.code, kind: "moment", tag: "Run", live: true,
        head: (() => {
          const f0 = me(runFrom), f1 = me([p.h, p.a]), gpSaved = f0[1] >= 10 && f0[1] - f0[0] >= 1 ? Math.min(runN, f0[1] - f0[0]) : 0;
          if (gpSaved >= 2) return `${nmS(runSide)} ${verbS(m.sides[runSide].name, "save")} ${num(gpSaved)} game points in a row in game ${p.game}, from ${f0.join("-")} to ${f1.join("-")}`;
          return `${nmS(runSide)} ${ongoing ? `${verbS(m.sides[runSide].name, "have")} won` : verbS(m.sides[runSide].name, "win")} ${num(runN)} points in a row in game ${p.game}, from ${f0.join("-")} to ${f1.join("-")}`;
        })(),
        sub: `${A.name} v ${B.name} · ${m.label || ""}` });
    }
    return out;
  }

  function sessions(d, capped, f, dr, id) {
    const all = (d.results || []).concat(d.live || []).filter((m) => m.start).sort((a, b) => a.start.localeCompare(b.start));
    const groups = [];
    for (const m of all) { const g = groups[groups.length - 1]; if (g && Date.parse(m.start) - Date.parse(g[g.length - 1].start) < SESSION_GAP) g.push(m); else groups.push([m]); }
    if (capped) groups.shift();
    const out = [], now = Date.now();
    groups.forEach((g, i) => {
      const ends = g.map((m) => m.end || m.start).sort(), last = ends[ends.length - 1];
      const finished = g.every((m) => m.status !== "live") && (i < groups.length - 1 || now - Date.parse(last) > 30 * 6e4);
      if (!finished) return;
      const r = g.filter((m) => m.status !== "live").map((m) => resultLine(m, f, d, dr, id, false));
      const up = r.filter((x) => x.upset).length, dec = r.filter((x) => x.decider).length;
      const long = r.filter((x) => x.mins).sort((a, b) => b.mins - a.mins)[0];
      out.push({ t: last, key: `s|${g[0].start}|end`, kind: "summary", tag: "Session over", alt: "Session over.",
        head: `${g.length} match${g.length === 1 ? "" : "es"}, ${up ? `${up} upset${up === 1 ? "" : "s"}` : "no upsets"}, ${dec ? num(dec) : "none"} to a deciding game`,
        body: long && long.mins >= 45 ? `Longest: ${long.names}, ${long.mins} minutes.` : "" });
      if (i === groups.length - 1) { const c = comingUp(dr, last); if (c) out.push({ ...c, t: new Date(Date.parse(last) + 1000).toISOString() }); }
    });
    return out;
  }

  // The next session, from the draw: its start and first matches
  function comingUp(dr, after) {
    if (!dr || !dr.events) return null;
    const todo = [];
    for (const ev of Object.values(dr.events)) for (const r of ev.rounds || []) for (const m of r.matches || []) {
      if (!m.when || m.when <= after || m.winner === 0 || m.winner === 1) continue;
      todo.push({ when: m.when, ev: ev.name, round: r.round, players: (m.players || []).map((p) => (p && p.name ? (plural(p.name) ? short(p) : p.name) : null)) });
    }
    if (!todo.length) return null;
    todo.sort((a, b) => a.when.localeCompare(b.when));
    const first = Date.parse(todo[0].when), sess = todo.filter((x) => Date.parse(x.when) - first < 3 * 36e5).slice(0, 4);
    const line = (x) => `${hm(x.when)} ${x.players.every(Boolean) ? x.players.join(" v ") : "To be decided"}, ${x.ev.toLowerCase()} ${String(x.round).toLowerCase().replace(/s$/, "")}`;
    return { key: `next|${todo[0].when}`, kind: "next", tag: "Coming up", alt: `Next session: ${whenTxt(todo[0].when)}.`,
      head: `Next session: ${whenTxt(todo[0].when)}`, rows: sess.slice(0, 3).map(line), more: Math.max(0, sess.length - 3) };
  }

  // Every line for an event, newest first
  function lines(id, d, opts = {}) {
    const f = S.facts[id] || null, dr = S.draw[id] || null;
    const res = (d.results || []).filter((m) => m.sides && m.sides.length === 2 && m.score).map((m) => resultLine(m, f, d, dr, id, opts.detail && opts.detail.has(m.code)));
    const starts = opts.lite ? [] : (d.results || []).concat(d.live || []).filter((m) => m.start && m.sides && m.sides.length === 2).map((m) => preview(m, f, d));
    let mom = [];
    if (!opts.lite) for (const m of (d.live || []).filter((x) => !x.team).slice(0, 3)) mom = mom.concat(moments(id, m, detail(id, m.code, true)));
    // finished matches, game by game (hidden in Hide results mode until tapped)
    if (!opts.lite) for (const m of d.results || []) {
      if (m.team || !m.code) continue;
      const st = S.det[`${id}|${m.code}`];
      if (st && st.raw && !st.partial) mom = mom.concat(moments(id, { ...m, status: "final" }, st).map((x) => ({ ...x, done: true })));
    }
    const sess = opts.lite ? [] : sessions(d, (d.results || []).length >= (opts.cap || 150), f, dr, id);
    const since = Date.now() - 5 * 864e5;
    const rank = { next: 0, summary: 1, title: 2, upset: 2, result: 2, moment: 3, start: 4 };
    return res.concat(starts, mom, sess).filter((x) => x.t && Date.parse(x.t) > since)
      .sort((a, b) => b.t.localeCompare(a.t) || rank[a.kind] - rank[b.kind]);
  }

  function item(x, id) {
    // matches open point by point (data-match); other entries carry only a key for Hide results (data-key)
    const code = x.code ? `data-match="${esc(id)}|${esc(x.code)}"` : `data-key="lt|${esc(x.key)}"`;
    const hide = x.alt || (x.kind === "moment" && x.done) ? " lt-hide" : "";
    const cls = `lt-item lt-${x.kind}${hide}${x.kind === "moment" && x.done ? " lt-gdone" : ""}`;
    const tag = x.alt && (x.kind === "upset" || x.kind === "title") ? `<span class="lt-tag lt-out">${esc(x.tag)}</span><span class="lt-tag lt-alt">Result</span>` : `<span class="lt-tag">${esc(x.tag)}</span>`;
    return `<li class="${cls}" ${code}${x.code ? ' tabindex="0" role="button"' : ""}><time data-lt="hm" datetime="${esc(x.t)}">${hm(x.t)}</time><div>${tag}`
      + `<p class="lt-h lt-out">${esc(x.head)}${/[.!?]$/.test(x.head) ? "" : "."}</p>${x.alt ? `<p class="lt-h lt-alt">${esc(x.alt)} Tap to reveal.</p>` : ""}`
      + `${x.body ? `<p class="lt-b lt-out">${esc(x.body)}</p>` : ""}`
      + `${x.rows ? `<ul class="lt-rows lt-out">${x.rows.map((r) => `<li>${esc(r)}</li>`).join("")}</ul>` : ""}`
      + `${x.stats ? `<p class="lt-stats lt-out">${esc(x.stats)}</p>` : ""}`
      + `${x.sub ? `<p class="lt-sub${x.alt ? " lt-out" : ""}">${esc(x.sub)}</p>` : ""}</div></li>`;
  }

  // ---- Event pages. While play is on (a match live, or a result in the last 40 minutes) today's entries show, newest
  // six first; every finished day folds into "As it happened", like a newspaper's live blog
  function render(box, id, d) {
    S.rerender = () => render(box, id, box._d || d);
    box._d = d;
    loadOnce("facts", id, `/data/livetext/${id}.json`);
    loadOnce("draw", id, `/data/draws/${id}.json`);
    box._open = box._open || new Set();
    // point by point for the results on show: today's newest when play is on, and any day the reader opens
    const pre = lines(id, d, { detail: new Set() });
    const active = (d.live || []).length > 0 || pre.some((x) => (x.kind === "result" || x.kind === "upset") && Date.now() - Date.parse(x.t) < 40 * 6e4);
    const days = [];
    for (const x of pre) { const k = dayKey(x.t); let g = days.find((y) => y.k === k); if (!g) days.push((g = { k, t: x.t, items: [] })); g.items.push(x); }
    const want = new Set();
    days.forEach((g, i) => {
      const openNow = (i === 0 && active) || box._open.has(g.k);
      if (!openNow) return;
      g.items.filter((x) => x.code && (x.kind === "result" || x.kind === "upset" || x.kind === "title")).forEach((x) => want.add(x.code));
    });
    const L = lines(id, d, { detail: want });
    box.hidden = !L.length;
    if (!L.length) return;
    const byDay = [];
    for (const x of L) { const k = dayKey(x.t); let g = byDay.find((y) => y.k === k); if (!g) byDay.push((g = { k, t: x.t, items: [] })); g.items.push(x); }
    let html = "";
    byDay.forEach((g, i) => {
      if (i === 0 && active) {
        const shown = box._all ? g.items : g.items.slice(0, SHOW);
        html += `<ol class="lt-list" aria-live="polite">${shown.map((x) => item(x, id)).join("")}</ol>`;
        if (g.items.length > shown.length) html += `<button type="button" class="lt-more">Show all ${g.items.length} updates from today</button>`;
        return;
      }
      const ups = g.items.filter((x) => x.kind === "result" || x.kind === "upset" || x.kind === "title").length;
      const next = i === 0 ? g.items.find((x) => x.kind === "next") : null;
      html += `<details class="lt-day" data-day="${esc(g.k)}"${box._open.has(g.k) ? " open" : ""}><summary><span class="lt-ah">As it happened</span><b>${esc(dayName(g.t))}</b>`
        + `<span class="lt-n">${ups} result${ups === 1 ? "" : "s"}, ${g.items.length} updates</span></summary>`
        + (box._open.has(g.k) ? `<ol class="lt-list">${g.items.map((x) => item(x, id)).join("")}</ol>` : "") + `</details>`;
      if (next && !active) html = `<div class="lt-next" data-key="lt|${esc(next.key)}"><p class="lt-h">${esc(next.head)}</p><ul class="lt-rows lt-out">${next.rows.map((r) => `<li>${esc(r)}</li>`).join("")}</ul>`
        + `<p class="lt-alt">Tap to see who plays.</p>${next.more ? `<p class="lt-sub">And ${num(next.more)} more in the session.</p>` : ""}</div>` + html;
    });
    const wrap = box.querySelector(".lt-body");
    if (wrap.dataset.h !== html) {
      wrap.dataset.h = html;
      wrap.innerHTML = html;
      const more = wrap.querySelector(".lt-more");
      if (more) more.addEventListener("click", () => { box._all = true; render(box, id, box._d); });
      wrap.querySelectorAll("details.lt-day").forEach((det) => det.addEventListener("toggle", () => {
        if (det.open === box._open.has(det.dataset.day)) return;
        det.open ? box._open.add(det.dataset.day) : box._open.delete(det.dataset.day);
        render(box, id, box._d);
      }));
    }
    const st = box.querySelector(".lt-state");
    if (st) st.innerHTML = active ? '<span class="lv-dot"></span>Live' : "";
  }

  // Homepage: the newest three headlines (results, upsets, titles), linking to the event page
  function mini(id, d, url) {
    const L = lines(id, d, { lite: true, cap: 40 }).filter((x) => x.kind !== "start").slice(0, 3);
    if (!L.length) return "";
    return `<div class="lv-grp lt-mini"><span class="lab">Live text</span><ul>${L.map((x) =>
      `<li class="lt-item lt-${x.kind} lt-hide" data-match="${esc(id)}|${esc(x.code)}"><time>${hm(x.t)}</time> <span class="lt-out">${esc(x.head)}.</span><span class="lt-alt">${esc(x.alt)} Tap to reveal.</span></li>`).join("")}</ul>`
      + `<a class="lt-follow" href="${esc(url)}#live-text">Follow live text</a></div>`;
  }

  window.ElevenText = { render, mini, lines };
})();
