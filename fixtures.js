// Fixtures for the live score sections (homepage "On now" panel and the scores strip):
//   next   the next two matches on the order of play that haven't started
//   knock  the men's and women's singles semi-finals and final, once that draw's quarter-finals have all been played, filled in as
//          players go through ("Winner of Calderano v Moregardh" until the semi-final is played)
// Built from data/schedule.json (WTT order of play, synced every 30 minutes), data/draws/<id>.json
// (the draw) and the /api/live reply the page has already fetched, so results show at once.
(function () {
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const FLAGS = {"CHN": "cn", "TPE": "tw", "RUS": "ru", "JPN": "jp", "KOR": "kr", "PRK": "kp", "HKG": "hk", "MAC": "mo", "SGP": "sg", "IND": "in", "IRI": "ir", "KAZ": "kz", "UZB": "uz", "THA": "th", "MAS": "my", "INA": "id", "VIE": "vn", "PHI": "ph", "QAT": "qa", "KSA": "sa", "UAE": "ae", "BRN": "bh", "EGY": "eg", "NGR": "ng", "ALG": "dz", "TUN": "tn", "MAR": "ma", "RSA": "za", "FRA": "fr", "GER": "de", "SWE": "se", "DEN": "dk", "NOR": "no", "FIN": "fi", "ENG": "gb-eng", "SCO": "gb-sct", "WAL": "gb-wls", "GBR": "gb", "IRL": "ie", "POR": "pt", "ESP": "es", "ITA": "it", "AUT": "at", "SUI": "ch", "BEL": "be", "NED": "nl", "LUX": "lu", "POL": "pl", "CZE": "cz", "SVK": "sk", "SLO": "si", "CRO": "hr", "SRB": "rs", "BIH": "ba", "MNE": "me", "MKD": "mk", "GRE": "gr", "TUR": "tr", "ROU": "ro", "HUN": "hu", "BUL": "bg", "UKR": "ua", "MDA": "md", "LTU": "lt", "LAT": "lv", "EST": "ee", "ISR": "il", "BRA": "br", "ARG": "ar", "CHI": "cl", "PER": "pe", "COL": "co", "VEN": "ve", "ECU": "ec", "URU": "uy", "PAR": "py", "MEX": "mx", "CUB": "cu", "DOM": "do", "PUR": "pr", "GUA": "gt", "CAN": "ca", "USA": "us", "AUS": "au", "NZL": "nz", "FIJ": "fj", "ANG": "ao", "ANT": "ag", "BEN": "bj", "BLR": "by", "CIV": "ci", "CMR": "cm", "COD": "cd", "CGO": "cg", "CRC": "cr", "GHA": "gh", "GUI": "gn", "MAD": "mg", "MLT": "mt", "MON": "mc", "MRI": "mu", "NCL": "nc", "NRU": "nr", "PNG": "pg", "PYF": "pf", "TAH": "pf", "SEN": "sn", "SLE": "sl", "SYR": "sy", "TOG": "tg", "TTO": "tt", "ARM": "am", "AZE": "az", "GEO": "ge", "BAN": "bd", "PAK": "pk", "SRI": "lk", "NEP": "np", "KUW": "kw", "IRQ": "iq", "JOR": "jo", "LBN": "lb", "OMA": "om", "YEM": "ye", "KGZ": "kg", "TJK": "tj", "TKM": "tm", "MGL": "mn", "CAM": "kh", "LAO": "la", "MYA": "mm", "BRU": "bn", "MDV": "mv", "ISL": "is", "CYP": "cy", "ALB": "al", "KOS": "xk", "AND": "ad", "SMR": "sm", "LIE": "li", "GIB": "gi", "JEY": "je", "GGY": "gg", "IMN": "im", "FRO": "fo", "KEN": "ke", "UGA": "ug", "TAN": "tz", "ZAM": "zm", "ZIM": "zw", "ETH": "et", "SUD": "sd", "LBA": "ly", "BOT": "bw", "NAM": "na", "MOZ": "mz", "GAB": "ga", "CAF": "cf", "CHA": "td", "NIG": "ne", "MLI": "ml", "BUR": "bf", "GAM": "gm", "LBR": "lr", "SEY": "sc", "RWA": "rw", "BDI": "bi", "DJI": "dj", "SOM": "so", "ERI": "er", "MTN": "mr", "CPV": "cv", "STP": "st", "GEQ": "gq", "COM": "km", "LES": "ls", "SWZ": "sz", "MAW": "mw", "BOL": "bo", "PAN": "pa", "HON": "hn", "ESA": "sv", "NCA": "ni", "JAM": "jm", "BAR": "bb", "HAI": "ht", "GUY": "gy", "SUR": "sr", "BAH": "bs", "CAY": "ky", "BER": "bm", "ARU": "aw", "GRN": "gd", "LCA": "lc", "VIN": "vc", "SKN": "kn", "DMA": "dm", "ISV": "vi", "IVB": "vg", "SAM": "ws", "TGA": "to", "VAN": "vu", "SOL": "sb", "GUM": "gu", "COK": "ck", "ASA": "as", "KIR": "ki", "TUV": "tv", "PLW": "pw", "FSM": "fm", "MHL": "mh", "TLS": "tl", "BHU": "bt", "AFG": "af", "PLE": "ps"};
  const flag = (c) => (FLAGS[c] ? `<span class="fi fi-${FLAGS[c]}" aria-hidden="true"></span>` : "");
  const j = (u) => fetch(u, { cache: "no-store" }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  const key = (code) => String(code || "").replace(/-/g, "").toLowerCase();   // WTT document code, as in fixture ids
  const surname = (p) => {
    const w = String(p.name || "").trim().split(/\s+/);
    return ["CHN", "TPE", "KOR", "HKG", "MAC", "PRK"].includes(p.nat) ? w[0] : w[w.length - 1];
  };
  const same = (a, b) => a && b && a.toLowerCase() === b.toLowerCase();

  const store = {};
  let lastPeople = {};
  async function base(hub) {
    const hit = store[hub.wtt];
    if (hit && Date.now() - hit.t < 5 * 6e4) return hit.v;
    const [sch, draw, rk] = await Promise.all([j("/data/schedule.json"), j(`/data/draws/${hub.wtt}.json`), j("/data/rankings.json")]);
    const people = {};
    for (const g of ["men", "women"]) for (const p of (rk && rk[g]) || []) people[p.name.toLowerCase()] = { nat: p.nat, rank: p.rank };
    for (const ev of Object.values((draw && draw.events) || {}))
      for (const r of ev.rounds || []) for (const m of r.matches || []) for (const p of m.players || [])
        if (p && p.name && !people[p.name.toLowerCase()]) people[p.name.toLowerCase()] = { nat: p.nat };
    const fx = ((sch && sch.fixtures) || []).filter((f) => f.id.startsWith(`wtt-${hub.wtt}-`));
    const tables = new Set(fx.map((f) => f.detail).filter(Boolean));
    if (tables.size <= 1 && hub.venue) fx.forEach((f) => { if (f.detail) f.detail = hub.venue; });   // one table: name the venue
    const v = { fx, draw, people };
    store[hub.wtt] = { t: Date.now(), v };
    return v;
  }

  function parseFixture(f, hub, people) {
    // "WTT Champions Frankfurt: Sofia Polcanova v Miwa Harimoto, women's singles, last 32"
    const rest = f.name.slice(f.name.indexOf(": ") + 2);
    // Later rounds before the players are known: "WTT Champions Frankfurt: Women's Singles, Semifinal, Match 2"
    const named = rest.includes(" v ");
    const [pair, ...lab] = rest.split(", ");
    const sides = named ? pair.split(" v ").map((n) => ({ name: n.trim(), ...(people[n.trim().toLowerCase()] || {}) })) : [{ tbd: "To be decided" }, { tbd: "To be decided" }];
    const label = (named ? lab : [pair, ...lab.filter((x) => !/^match \d+$/i.test(x))]).join(", ").replace(/semifinal/i, "semi-final").replace(/quarterfinal/i, "quarter-final");
    return { kind: "fixture", id: f.id.slice(`wtt-${hub.wtt}-`.length), when: f.start, table: f.detail || "", label: label[0].toUpperCase() + label.slice(1), sides };
  }

  // Which side of a draw match won: from the draw, or from a WTT result with the same two players
  function winnerOf(m, done) {
    if (!m || !m.players || !m.players[0] || !m.players[1]) return null;
    if (m.winner === 0 || m.winner === 1) return m.winner;
    const r = done.find((x) => x.sides.length === 2 && m.players.every((p) => x.sides.some((s) => same(s.name, p.name))));
    if (!r) return null;
    const w = r.score[0] > r.score[1] ? 0 : 1;
    return same(r.sides[w].name, m.players[0].name) ? 0 : 1;
  }

  function slot(prev, i, done, prevName) {
    // Side i of a match in the next round: the winner of match i in the previous round, or who that is between
    const m = prev && prev.matches && prev.matches[i];
    const w = winnerOf(m, done);
    if (w !== null) return { ...m.players[w] };
    if (m && m.players && m.players[0] && m.players[1]) return { tbd: `Winner of ${surname(m.players[0])} v ${surname(m.players[1])}` };
    return { tbd: `Winner of ${prevName} ${i + 1}` };
  }

  async function get(hub, liveData) {
    const { fx, draw, people } = await base(hub);
    lastPeople = people;
    const live = (liveData && liveData.live) || [], done = (liveData && liveData.results) || [];
    const started = new Set(live.concat(done).map((m) => key(m.code)));
    const soon = Date.now() - 3 * 36e5;   // a fixture three hours past its time without a result is dropped
    const next = fx.filter((f) => !started.has(f.id.slice(`wtt-${hub.wtt}-`.length)) && new Date(f.start).getTime() > soon)
      .sort((a, b) => a.start.localeCompare(b.start)).slice(0, 2).map((f) => parseFixture(f, hub, people));

    // Knockout block: the semi-finals and final of the men's or women's singles, once that draw's quarter-finals have all been
    // played (doubles and mixed never count), until both finals are played
    const knock = [];
    let allDone = true;
    for (const [g, ev] of Object.entries((draw && draw.events) || {})) {
      if (g !== "women" && g !== "men") continue;
      const rounds = ev.rounds || [], idx = (n) => rounds.findIndex((r) => r.round.toLowerCase().startsWith(n));
      const qf = rounds[idx("quarter")], sf = rounds[idx("semi")], fin = rounds[idx("final")];
      if (!qf || !sf || !fin) continue;
      if (!qf.matches.length || !qf.matches.every((m) => winnerOf(m, done) !== null)) continue;
      const prefix = g === "women" ? "ttewsingles" : "ttemsingles";
      const card = (round, label, i, sidesFrom) => {
        const sides = [0, 1].map((s) => (round.matches[i] && round.matches[i].players && round.matches[i].players[s]) ? { ...round.matches[i].players[s] } : slot(sidesFrom, 2 * i + s, done, sidesFrom === qf ? "quarter-final" : "semi-final"));
        sides.forEach((s) => s.name && Object.assign(s, people[s.name.toLowerCase()] || {}, s));
        const code = `${prefix}${label === "Final" ? "fnl" : "sfnl"}000${i + 1}00`;
        const f = fx.find((x) => x.id.endsWith(code));
        const m = live.concat(done).find((x) => key(x.code) === code)
          || (sides.every((s) => s.name) ? live.concat(done).find((x) => sides.every((s) => x.sides.some((y) => same(y.name, s.name)))) : null);
        if (!m || m.status !== "final") allDone = false;
        return { kind: "knock", label: `${ev.name}, ${label.toLowerCase()}`, short: label, when: f ? f.start : null, table: f ? f.detail || "" : "", sides, match: m || null };
      };
      knock.push({ name: ev.name, items: [card(sf, "Semi-final", 0, qf), card(sf, "Semi-final", 1, qf), card(fin, "Final", 0, sf)] });
    }
    return { next, knock: knock.length && !allDone ? knock : [] };
  }

  const when = (iso) => {
    if (!iso) return "Time to be confirmed";
    const d = new Date(iso), uk = {};
    const today = new Date().toLocaleDateString("en-GB", uk) === d.toLocaleDateString("en-GB", uk);
    const t = d.toLocaleTimeString("en-GB", { ...uk, hour: "2-digit", minute: "2-digit" });
    return today ? t : `${d.toLocaleDateString("en-GB", { ...uk, weekday: "short" })} ${t}`;
  };
  const wr = (s) => (s && s.rank ? `<span class="wr" title="World No ${s.rank}">${s.rank}</span>` : "");

  // A fixture card in the same style as the score cards: names on the left, the start time on the right
  function card(it, hub, opts = {}) {
    const people = lastPeople;
    const m = it.match;
    if (m) {   // already under way or played: a normal score card that opens point by point
      const live = m.status === "live", won = live ? -1 : (m.score[0] > m.score[1] ? 0 : 1);
      const side = (i) => `<span class="row${won === i ? " won" : ""}"><span>${flag(m.sides[i].nat)}${esc(m.sides[i].name)}${wr(m.sides[i])}</span><b>${m.score[i]}</b></span>`;
      return `<a class="score-card${live ? " is-live" : ""}" href="${esc(hub.url)}#live" data-match="${esc(hub.wtt)}|${esc(m.code)}"><span class="ev">${live ? '<span class="live-dot"></span>Live · ' : "Result · "}${esc(opts.short ? it.short : it.label)}</span>${opts.where ? `<span class="where">${esc(hub.name)}</span>` : ""}${side(0)}${side(1)}</a>`;
    }
    const row = (s) => s.tbd ? `<span class="row tbd"><span>${esc(s.tbd)}</span></span>`
      : / \/ /.test(s.name || "") ? `<span class="row pair"><span>${s.name.split(" / ").map((n) => { const p = (people || {})[n.toLowerCase()] || {}; return `<span class="pl">${flag(p.nat)}${esc(n)}</span>`; }).join("")}</span></span>`
      : `<span class="row"><span>${flag(s.nat)}${esc(s.name)}${wr(s)}</span></span>`;
    // two named singles players: tapping opens a preview of the match (matchpop.js)
    const named = it.sides.length === 2 && it.sides.every((s) => s && s.name && !/ \/ /.test(s.name)) && /singles/i.test(it.label || "");
    const pv = named ? ` data-preview="${esc(JSON.stringify({ ev: String(hub.wtt), a: it.sides[0].name, b: it.sides[1].name, label: it.label, when: it.when || "", table: it.table || "", hub: hub.url, evName: hub.name || "", nat: { [it.sides[0].name]: it.sides[0].nat || "", [it.sides[1].name]: it.sides[1].nat || "" } }))}"` : "";
    return `<a class="score-card fx-card" href="${esc(hub.url)}#schedule" data-code="${esc(it.id || "")}" data-table="${esc(it.table || "")}"${pv}><span class="ev">${esc((opts.prefix || "") + (opts.short && it.short ? it.short : it.label))}</span>${opts.where ? `<span class="where">${esc(hub.name)}</span>` : ""}
      <span class="fx-when${it.when ? "" : " tbc"}">${esc(when(it.when))}${it.table ? ` · ${esc(it.table)}` : ""}</span>${row(it.sides[0] || { tbd: "To be decided" })}${row(it.sides[1] || { tbd: "To be decided" })}</a>`;
  }


  // ---- Expected start times. WTT's start time is the planned slot and never moves when the match before overruns, so a
  // match can show 11:40 at 11:55. Each table plays its matches in order (data/schedule.json lists the table of every
  // match, one table at the Finals, many at a Feeder), so a match can't start before the one ahead of it on its table
  // ends. From the live score we know how far that match has to go; from today's finished matches how long a game takes
  // here. All in the browser, from data the page already has: no Claude, GitHub or extra Cloudflare usage.
  const TURN = 5 * 6e4;                       // between one match ending and the next starting
  const memo = {};                            // last answer per event, for the match preview
  const nameKey = (a, b) => [a, b].map((x) => String(x || "").trim().toLowerCase()).sort().join("|");
  // expected games still to play in a best of `best` at a-b, each game a coin toss
  const expGames = (a, b, best) => {
    const w = Math.ceil(best / 2), M = {};
    const f = (x, y) => (x >= w || y >= w ? 0 : M[x + "," + y] ?? (M[x + "," + y] = 1 + 0.5 * f(x + 1, y) + 0.5 * f(x, y + 1)));
    return f(a, b);
  };
  const hm = (t) => new Date(t).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", ...((window.ElevenPrefs || {}).tz === "uk" ? { timeZone: "Europe/London" } : {}) });
  const short = (m) => m.sides.map((x) => surname(x)).join(" v ");

  async function eta(wtt, liveData, now = Date.now()) {
    const { fx } = await base({ wtt });
    const live = (liveData && liveData.live) || [], done = (liveData && liveData.results) || [];
    const byCode = {};
    live.forEach((m) => (byCode[key(m.code)] = m)); done.forEach((m) => (byCode[key(m.code)] = m));
    const fid = (f) => f.id.slice(`wtt-${wtt}-`.length);
    const day = (t) => new Date(t).toLocaleDateString("en-GB", { timeZone: "Europe/London" });
    const today = day(now);
    const tables = {};
    fx.filter((f) => f.start && day(f.start) === today).forEach((f) => (tables[f.detail || "?"] = tables[f.detail || "?"] || []).push(f));
    const bestSeen = Math.max(0, ...live.concat(done).map((m) => m.best || 0)) || 5;
    // how long a game takes here today: finished matches whose real start we can tell (the later of their slot and the
    // end of the match before on their table)
    const per = [];
    for (const list of Object.values(tables)) {
      list.sort((a, b) => a.start.localeCompare(b.start));
      let prevEnd = 0;
      for (const f of list) {
        const m = byCode[fid(f)];
        if (!m || m.status === "live") { prevEnd = 0; continue; }
        const e = Date.parse(m.end), st = Math.max(Date.parse(f.start), prevEnd ? prevEnd + TURN : 0), g = (m.score || []).reduce((t, x) => t + x, 0);
        if (!isNaN(e) && g && e > st) per.push((e - st) / g);
        prevEnd = isNaN(e) ? 0 : e;
      }
    }
    per.sort((a, b) => a - b);
    const game = Math.min(14, Math.max(6, per.length >= 3 ? per[per.length >> 1] / 6e4 : 9)) * 6e4;
    const out = { byCode: {}, byPair: {} };
    for (const [table, list] of Object.entries(tables)) {
      let free = null, before = null;   // when the table is free; the match ahead
      for (const f of list) {
        const m = byCode[fid(f)], slot = Date.parse(f.start);
        if (m && m.status !== "live") { free = Date.parse(m.end) || null; before = { m, state: "done" }; continue; }
        if (m) {   // on now: what's left, from the score and how far into the current game it is
          const g = m.games[m.games.length - 1] || [0, 0], into = Math.min(0.9, (g[0] + g[1]) / 18);
          free = now + Math.max(0, expGames(m.score[0], m.score[1], m.best || bestSeen) - into) * game;
          before = { m, state: "live" };
          continue;
        }
        // not started
        const est = Math.max(slot, free ? free + TURN : slot);
        let r = null;
        if (before && before.state === "live") r = { est: Math.max(est, now + TURN), after: short(before.m), text: `After ${short(before.m)}`, at: `about ${hm(Math.max(est, now + TURN))}` };
        else if (slot < now && (!before || before.state === "done")) r = { est: now, text: list.length > 1 && Object.keys(tables).length > 1 ? `Next on ${table}` : "Up next", at: now - slot > 45 * 6e4 ? "delayed" : "due now" };
        else if (est - slot >= 5 * 6e4) r = { est, text: `Expected about ${hm(est)}`, at: `about ${hm(est)}` };
        if (r) {
          r.slot = slot;
          out.byCode[fid(f)] = r;
          const nm = f.name.slice(f.name.indexOf(": ") + 2).split(", ")[0].split(" v ");
          if (nm.length === 2) out.byPair[nameKey(nm[0], nm[1])] = r;
        }
        free = Math.max(est, now) + expGames(0, 0, bestSeen) * game;
        before = { state: "waiting" };
      }
    }
    memo[wtt] = out;
    return out;
  }

  // Rewrite the start times on the page: homepage fixture cards, the event page's Matches list and draw
  async function paint(wtt, liveData) {
    let E;
    try { E = await eta(String(wtt), liveData); } catch (e) { return; }
    const set = (el, txt, title) => { if (el && el.textContent !== txt) el.textContent = txt; if (el && title) el.title = title; };
    document.querySelectorAll(`.fx-card[data-code]`).forEach((c) => {
      const r = E.byCode[c.dataset.code], w = c.querySelector(".fx-when");
      if (!w) return;
      if (!w.dataset.orig) w.dataset.orig = w.textContent;
      set(w, r ? `${r.text}${r.after ? ` · ${r.at}` : r.at === "delayed" ? " · delayed" : ""}${c.dataset.table ? ` · ${c.dataset.table}` : ""}` : w.dataset.orig, r ? `Planned for ${hm(r.slot)}` : "");
    });
    document.querySelectorAll(".mc-row[data-match]:not(.done):not(.is-live)").forEach((row) => {
      const r = E.byCode[key(row.dataset.match.split("|")[1])], t = row.querySelector(".mc-time time");
      if (!t) return;
      if (!t.dataset.orig) t.dataset.orig = t.textContent;
      set(t, r ? (r.after ? hm(r.est) : r.at === "due now" ? "Next" : r.at === "delayed" ? "Delayed" : hm(r.est)) : t.dataset.orig, r ? `Planned for ${hm(r.slot)}` : "");
      t.classList.toggle("eta", !!r);
      let n = row.querySelector(".mc-eta");
      if (r && r.after) { if (!n) { n = document.createElement("span"); n.className = "mc-eta"; row.querySelector(".mc-label").after(n); } set(n, `${r.text}, ${r.at}`); }
      else if (n) n.remove();
    });
    document.querySelectorAll("[data-draw-panel] .br-slot").forEach((slot) => {
      const t = slot.querySelector(".br-when time"), nm = [...slot.querySelectorAll(".br-p .nm")].map((x) => x.textContent.trim());
      if (!t || nm.length !== 2) return;
      const r = E.byPair[nameKey(nm[0], nm[1])];
      if (!t.dataset.orig) t.dataset.orig = t.textContent;
      set(t, r ? (r.after ? `${r.text}, ${r.at}` : r.at === "due now" ? r.text : r.at === "delayed" ? "Delayed" : r.text) : t.dataset.orig, r ? `Planned for ${hm(r.slot)}` : "");
    });
  }
  const etaFor = (wtt, a, b) => (memo[wtt] && memo[wtt].byPair[nameKey(a, b)]) || null;

  window.ElevenFixtures = { get, card, eta, paint, etaFor };
})();
