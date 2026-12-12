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
    return `<a class="score-card fx-card" href="${esc(hub.url)}#schedule"${pv}><span class="ev">${esc((opts.prefix || "") + (opts.short && it.short ? it.short : it.label))}</span>${opts.where ? `<span class="where">${esc(hub.name)}</span>` : ""}
      <span class="fx-when${it.when ? "" : " tbc"}">${esc(when(it.when))}${it.table ? ` · ${esc(it.table)}` : ""}</span>${row(it.sides[0] || { tbd: "To be decided" })}${row(it.sides[1] || { tbd: "To be decided" })}</a>`;
  }

  window.ElevenFixtures = { get, card };
})();
