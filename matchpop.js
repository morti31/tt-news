// Match centre: tap any WTT score card (homepage, scores strip, event pages) and the match opens
// in a pop-up over the page, point by point, instead of sending you to another page.
// Cards opt in with data-match="<WTT event id>|<document code>". Live matches refresh every 5 seconds.
// The pop-up has its own address (#match=...), so it can be shared and the back button closes it.
(function () {
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const FLAGS = {"CHN": "cn", "TPE": "tw", "RUS": "ru", "JPN": "jp", "KOR": "kr", "PRK": "kp", "HKG": "hk", "MAC": "mo", "SGP": "sg", "IND": "in", "IRI": "ir", "KAZ": "kz", "UZB": "uz", "THA": "th", "MAS": "my", "INA": "id", "VIE": "vn", "PHI": "ph", "QAT": "qa", "KSA": "sa", "UAE": "ae", "BRN": "bh", "EGY": "eg", "NGR": "ng", "ALG": "dz", "TUN": "tn", "MAR": "ma", "RSA": "za", "FRA": "fr", "GER": "de", "SWE": "se", "DEN": "dk", "NOR": "no", "FIN": "fi", "ENG": "gb-eng", "SCO": "gb-sct", "WAL": "gb-wls", "GBR": "gb", "IRL": "ie", "POR": "pt", "ESP": "es", "ITA": "it", "AUT": "at", "SUI": "ch", "BEL": "be", "NED": "nl", "LUX": "lu", "POL": "pl", "CZE": "cz", "SVK": "sk", "SLO": "si", "CRO": "hr", "SRB": "rs", "BIH": "ba", "MNE": "me", "MKD": "mk", "GRE": "gr", "TUR": "tr", "ROU": "ro", "HUN": "hu", "BUL": "bg", "UKR": "ua", "MDA": "md", "LTU": "lt", "LAT": "lv", "EST": "ee", "ISR": "il", "BRA": "br", "ARG": "ar", "CHI": "cl", "PER": "pe", "COL": "co", "VEN": "ve", "ECU": "ec", "URU": "uy", "PAR": "py", "MEX": "mx", "CUB": "cu", "DOM": "do", "PUR": "pr", "GUA": "gt", "CAN": "ca", "USA": "us", "AUS": "au", "NZL": "nz", "FIJ": "fj", "ANG": "ao", "ANT": "ag", "BEN": "bj", "BLR": "by", "CIV": "ci", "CMR": "cm", "COD": "cd", "CGO": "cg", "CRC": "cr", "GHA": "gh", "GUI": "gn", "MAD": "mg", "MLT": "mt", "MON": "mc", "MRI": "mu", "NCL": "nc", "NRU": "nr", "PNG": "pg", "PYF": "pf", "TAH": "pf", "SEN": "sn", "SLE": "sl", "SYR": "sy", "TOG": "tg", "TTO": "tt", "ARM": "am", "AZE": "az", "GEO": "ge", "BAN": "bd", "PAK": "pk", "SRI": "lk", "NEP": "np", "KUW": "kw", "IRQ": "iq", "JOR": "jo", "LBN": "lb", "OMA": "om", "YEM": "ye", "KGZ": "kg", "TJK": "tj", "TKM": "tm", "MGL": "mn", "CAM": "kh", "LAO": "la", "MYA": "mm", "BRU": "bn", "MDV": "mv", "ISL": "is", "CYP": "cy", "ALB": "al", "KOS": "xk", "AND": "ad", "SMR": "sm", "LIE": "li", "GIB": "gi", "JEY": "je", "GGY": "gg", "IMN": "im", "FRO": "fo", "KEN": "ke", "UGA": "ug", "TAN": "tz", "ZAM": "zm", "ZIM": "zw", "ETH": "et", "SUD": "sd", "LBA": "ly", "BOT": "bw", "NAM": "na", "MOZ": "mz", "GAB": "ga", "CAF": "cf", "CHA": "td", "NIG": "ne", "MLI": "ml", "BUR": "bf", "GAM": "gm", "LBR": "lr", "SEY": "sc", "RWA": "rw", "BDI": "bi", "DJI": "dj", "SOM": "so", "ERI": "er", "MTN": "mr", "CPV": "cv", "STP": "st", "GEQ": "gq", "COM": "km", "LES": "ls", "SWZ": "sz", "MAW": "mw", "BOL": "bo", "PAN": "pa", "HON": "hn", "ESA": "sv", "NCA": "ni", "JAM": "jm", "BAR": "bb", "HAI": "ht", "GUY": "gy", "SUR": "sr", "BAH": "bs", "CAY": "ky", "BER": "bm", "ARU": "aw", "GRN": "gd", "LCA": "lc", "VIN": "vc", "SKN": "kn", "DMA": "dm", "ISV": "vi", "IVB": "vg", "SAM": "ws", "TGA": "to", "VAN": "vu", "SOL": "sb", "GUM": "gu", "COK": "ck", "ASA": "as", "KIR": "ki", "TUV": "tv", "PLW": "pw", "FSM": "fm", "MHL": "mh", "TLS": "tl", "BHU": "bt", "AFG": "af", "PLE": "ps"};
  // Player names link to their profile when we have one (data/profiles.json maps name to page)
  const plain = (n) => String(n).normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
  let profiles = {};
  fetch("/data/profiles.json").then((r) => (r.ok ? r.json() : {})).then((d) => { profiles = Object.fromEntries(Object.entries(d).map(([k, v]) => [plain(k), v])); }).catch(() => {});
  const who = (name) => String(name || "").split(" / ").map((n) => { const u = profiles[plain(n)]; return u ? `<a class="mp-prof" href="${esc(u)}">${esc(n.trim())}</a>` : esc(n.trim()); }).join(" / ");
  const flag = (c) => (FLAGS[c] ? `<span class="fi fi-${FLAGS[c]}" aria-hidden="true"></span>` : "");
  // Second references by surname: family name first for Chinese, Korean and similar names (as the worker writes them)
  const FAMILY_FIRST = new Set(["CHN", "TPE", "KOR", "HKG", "MAC", "PRK"]);
  const surname = (s) => {
    if (String(s.name).includes(" / ")) return s.name.split(" / ").map((n) => n.trim().split(/\s+/).pop()).join("/");
    const w = String(s.name || "").trim().split(/\s+/);
    return FAMILY_FIRST.has(s.nat) ? w[0] : w[w.length - 1];
  };

  let dlg, current = null, timer = null, chosen = null, data = null;

  function shell() {
    if (dlg) return dlg;
    dlg = document.createElement("dialog");
    dlg.className = "mp";
    dlg.setAttribute("aria-label", "Match centre");
    dlg.innerHTML = '<div class="mp-in"><button type="button" class="mp-x" aria-label="Close">×</button><div class="mp-body"><p class="mp-wait">Loading the match…</p></div></div>';
    document.body.appendChild(dlg);
    dlg.querySelector(".mp-x").addEventListener("click", () => close());
    dlg.addEventListener("click", (e) => {
      if (e.target === dlg) return close();           // the backdrop
      if (e.target.closest(".mp-back")) return history.back();   // a match opened from a tie: back to the tie
      const v = e.target.closest("[data-view]");
      if (v && current) { current.view = v.dataset.view; draw(); return; }
      const t = e.target.closest("[data-game]");
      if (t) { chosen = Number(t.dataset.game); draw(); }
    });
    dlg.addEventListener("cancel", (e) => { e.preventDefault(); close(); });   // Esc
    return dlg;
  }

  function scoreboard(m) {
    const live = m.status === "live", won = live ? null : m.score[0] > m.score[1] ? 0 : 1;
    const row = (i) => {
      const s = m.sides[i] || {};
      const cells = m.games.map((g, k) => {
        const cur = live && k === m.games.length - 1;
        return `<td class="${cur ? "cur" : ""}${!cur && g[i] > g[1 - i] ? " gw" : ""}">${g[i]}</td>`;
      }).join("");
      return `<tr class="mp-side s${i}${won === i ? " won" : ""}"><th scope="row"><span class="mp-chip"></span>${flag(s.nat)}<span class="mp-name">${who(s.name)}</span>${s.rank ? `<span class="wr" title="World No ${s.rank}">${s.rank}</span>` : ""}${live && m.server === i ? '<span class="mp-serve" title="Serving"></span>' : ""}</th><td class="sets">${m.score[i]}</td>${cells}</tr>`;
    };
    return `<table class="mp-board"><caption class="sr-only">${esc(m.sides.map((s) => s.name).join(" v "))}</caption><tbody>${row(0)}${row(1)}</tbody></table>`;
  }

  // The lead through a game as a step line: above the middle, the first player is ahead
  function momentum(pts) {
    const p = pts.filter((x) => x.k === "p");
    if (!p.length) return "";
    const W = 600, H = 70, mid = H / 2, step = W / Math.max(p.length, 11);
    const max = Math.max(3, ...p.map((x) => Math.abs(x.h - x.a)));
    const y = (d) => mid - (d / max) * (mid - 6);
    let d = `M0 ${mid}`, x = 0;
    for (const q of p) { const yy = y(q.h - q.a); d += ` H${(x += step).toFixed(1)} V${yy.toFixed(1)}`; }
    return `<svg class="mp-mom" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" aria-hidden="true"><line x1="0" x2="${W}" y1="${mid}" y2="${mid}" class="axis"/><path d="${d}"/></svg>`;
  }

  // WTT's server field usually names the server of the next point, so a point's server is the previous point's field
  function servers(pts) {
    const ps = pts.filter((x) => x.k === "p");
    const shifted = ps.length > 2 && ps[0].s !== ps[1].s && ps[1].s === ps[2].s;
    const out = new Map();
    ps.forEach((x, i) => out.set(x, shifted ? (i ? ps[i - 1].s : x.s) : x.s));
    return out;
  }

  // Replays from the first serve, anywhere a finished match is shown (the same rule as live.js on event pages): the
  // stream that was on air when the match started, from data/wtt-streams.json (saved by GitHub), a few seconds early
  const R = (() => {
    let S = null, p = null;
    const load = () => p || (p = fetch("/data/wtt-streams.json").then((r) => (r.ok ? r.json() : {})).then((d) => (S = d.streams || [])).catch(() => (S = [])));
    const q0 = () => { const q = document.querySelector("[data-replay-q], [data-stream-q]"); return q ? (q.dataset.replayQ || q.dataset.streamQ || "") : ""; };
    // WTT's start time is the scheduled one; a match that follows another on its table really starts when that one
    // ends, so take the latest finish on the same table before this match ended (fed from /api/live by note())
    const ends = {};
    const note = (d) => [...((d && d.results) || [])].forEach((m) => { const e = Date.parse(m.end); if (!isNaN(e)) (ends[m.table || ""] = ends[m.table || ""] || new Set()).add(e); });
    function begin(start, end, table) {
      let t = Date.parse(start);
      const e = Date.parse(end), prev = isNaN(e) ? [] : [...(ends[table || ""] || [])].filter((x) => x > t && x < e - 300000);
      return prev.length ? Math.max(t, ...prev) : t;
    }
    function url(start, table, q, end) {
      const t = begin(start, end, table), words = String(q || q0()).toLowerCase().split(/\s+/).filter(Boolean);
      if (!S || !S.length || isNaN(t) || !words.length) return "";
      const tb = table ? String(table).replace(/^table\s*/i, "T").replace(/\s+/g, "").toUpperCase() : "";
      // stream tags drop the year when it sits after "Presented by" ("WTT Finals Hong Kong"): years count only if the tag has one
      const fits = (tag) => words.every((w) => tag.includes(w) || (/^\d{4}$/.test(w) && !/\b20\d\d\b/.test(tag)));
      const hits = S.filter((s) => fits(s.tag.toLowerCase()) && Date.parse(s.start) <= t && t < Date.parse(s.end));
      const s = (tb && hits.find((x) => x.table && x.table.toUpperCase() === tb)) || (hits.length === 1 && (!tb || !hits[0].table) ? hits[0] : null);
      return s ? `https://www.youtube.com/watch?v=${encodeURIComponent(s.id)}&t=${Math.max(0, Math.round((t - Date.parse(s.start)) / 1000) - 20)}s` : "";
    }
    // Cards drawn as links (the homepage's On now) get a span that opens YouTube, since a link can't hold a link
    function attach(root) {
      const rows = (root || document).querySelectorAll("[data-start]:not([data-rp])");
      if (rows.length) load().then(() => rows.forEach((el) => {
        el.dataset.rp = "1";
        const u = url(el.dataset.start, el.dataset.table, "", el.dataset.end), at = u && el.querySelector(".ev, .mc-label, .lv-meta > span:last-child");
        if (!at) return;
        at.insertAdjacentHTML("beforeend", el.closest("a") ? ` <span class="rp-watch" role="link" tabindex="0" data-href="${esc(u)}">Replay</span>` : ` <a class="rp-watch" href="${esc(u)}" target="_blank" rel="noopener">Replay</a>`);
      }));
    }
    const go = (e) => { const x = e.target.closest && e.target.closest("span.rp-watch[data-href]"); if (!x) return; e.preventDefault(); e.stopPropagation(); window.open(x.dataset.href, "_blank", "noopener"); };
    document.addEventListener("click", go, true);
    document.addEventListener("keydown", (e) => { if (e.key === "Enter") go(e); }, true);
    return { load, url, attach, note, has: (ev) => !!Object.keys(ends).length };
  })();
  window.ElevenReplay = R;

  function pointList(m, pts, isLastGame) {
    const names = m.sides.map(surname);
    const rows = [], sv = servers(pts);
    let run = 0, last = null;
    pts.forEach((q, i) => {
      if (q.k === "to") { rows.push(`<li class="mp-to">Time-out${q.by !== null && q.by !== undefined ? `: ${esc(names[q.by])}` : ""} at ${q.h}-${q.a}</li>`); return; }
      run = q.w === last ? run + 1 : 1; last = q.w;
      const next = pts.slice(i + 1).find((x) => x.k === "p");
      const runEnds = !next || next.w !== q.w;
      const tag = q.tag === "MP" ? "Match point" : q.tag === "GP" ? "Game point" : "";
      const end = Math.max(q.h, q.a) >= 11 && Math.abs(q.h - q.a) >= 2;
      rows.push(`<li class="mp-pt w${q.w}${end ? " end" : ""}"><span class="mp-sc"><b class="${q.w === 0 ? "on" : ""}">${q.h}</b>-<b class="${q.w === 1 ? "on" : ""}">${q.a}</b></span>
        <span class="mp-who"><span class="mp-chip"></span>${esc(names[q.w])}${sv.get(q) !== null && sv.get(q) !== undefined ? `<small>${sv.get(q) === q.w ? "on serve" : "on return"}</small>` : ""}</span>
        <span class="mp-tags">${end ? `<em>${m.status !== "live" && last === q.w && isLastGame && !next ? "Match" : "Game"} ${esc(names[q.w])}</em>` : tag ? `<em>${tag}</em>` : ""}${runEnds && run >= 4 ? `<em class="run">${run} in a row</em>` : ""}</span></li>`);
    });
    return `<ol class="mp-pts">${rows.reverse().join("")}</ol>`;   // newest first
  }

  // A team tie (Mixed Team World Cup, World Team Championships): the countries and the tie score, then every match inside it
  // as on the event page's match centre. Tap a match to open it point by point; Back returns to the tie.
  function teamView(m, live) {
    const won = live ? null : m.score[0] > m.score[1] ? 0 : m.score[1] > m.score[0] ? 1 : null;
    const row = (i) => { const s = m.sides[i] || {}; return `<tr class="mp-side s${i}${won === i ? " won" : ""}"><th scope="row">${flag(s.nat)}<span class="mp-name">${esc(s.name)}</span></th><td class="sets">${m.score[i]}</td></tr>`; };
    const rub = (x) => {
      const w = x.status === "live" ? -1 : x.score[0] > x.score[1] ? 0 : x.score[1] > x.score[0] ? 1 : -1;
      const games = x.games.map((g) => `<span><i class="${g[0] > g[1] ? "w" : ""}">${g[0]}</i><i class="${g[1] > g[0] ? "w" : ""}">${g[1]}</i></span>`).join("");
      return `<li class="mc-rub${x.status === "live" ? " is-live" : ""}" data-match="${esc(current.event)}|${esc(x.code)}" tabindex="0" role="button"><span class="mc-label">${esc(x.kind || "")}${x.status === "live" ? " · Live" : ""}</span>` +
        `<span class="mc-main">${x.sides.map((sd, i) => `<span class="mc-p${w === i ? " won" : ""}"><span class="nm">${esc(sd.name)}</span></span>`).join("")}</span>` +
        `<span class="mc-sets">${x.score.map((v, i) => `<b class="${w === i ? "won" : ""}">${v}</b>`).join("")}</span><span class="mc-games">${games}</span></li>`;
    };
    const rubs = m.rubbers || [];
    return `<p class="mp-meta">${live ? '<span class="live-dot"></span>Live' : "Result"}<span>${esc(m.label)}${m.table ? ` · ${esc(m.table)}` : ""}</span></p>
      <table class="mp-board"><caption class="sr-only">${esc(m.sides.map((s) => s.name).join(" v "))}</caption><tbody>${row(0)}${row(1)}</tbody></table>
      ${rubs.length ? `<p class="mp-hint">${rubs.length} match${rubs.length === 1 ? "" : "es"}, point by point. Tap a match to open it.</p><ol class="mc-rub-list mp-rubs">${rubs.map(rub).join("")}</ol>` : '<p class="mp-wait">Matches appear here as they are played.</p>'}
      <p class="mp-foot">${live ? "Updates every few seconds. " : ""}Data from World Table Tennis.${current.hub ? ` <a href="${esc(current.hub)}">Event page</a>` : ""}</p>`;
  }

  function draw() {
    const m = data, body = dlg.querySelector(".mp-body");
    if (!m) return;
    const live = m.status === "live";
    if (m.team) { body.innerHTML = teamView(m, live); return; }
    const games = m.points || [];
    const g = chosen !== null && games[chosen] ? chosen : games.length - 1;
    const tabs = games.map((_, i) => `<button type="button" data-game="${i}" aria-pressed="${i === g}">G${i + 1}<span>${(m.games[i] || []).join("-")}</span></button>`).join("");
    const pts = games[g] || [];
    // Points won come from the game score, which is always right; the record of points can start late (the match
    // was already on when Eleven began recording it), so serve counts show only when it holds every point of the game
    const pp = pts.filter((x) => x.k === "p"), sc = m.games[g] || [0, 0];
    const won = [Number(sc[0]) || 0, Number(sc[1]) || 0];
    const whole = pp.length > 0 && pp[0].h + pp[0].a === 1 && pp.length === won[0] + won[1];
    const sv = servers(pts), srv = pp.filter((x) => sv.get(x) === x.w).reduce((t, x) => (t[x.w]++, t), [0, 0]);
    const first = pp[0], from = first && !whole ? (first.w === 0 ? [first.h - 1, first.a] : [first.h, first.a - 1]) : null;
    const key = (i) => `${esc(names[i])} won ${won[i]} point${won[i] === 1 ? "" : "s"}${whole ? ` (${srv[i]} on serve)` : ""}`;
    const names = m.sides.map(surname);
    if (!live && m.start && !m.team && !R.tried) {
      R.tried = true;   // stream times and the day's finishes, once a visit, then draw again with the link
      Promise.all([R.load(), R.has() ? null : fetch(`/api/live?event=${encodeURIComponent(current.event)}&all=1`).then((r) => r.json()).then(R.note).catch(() => {})])
        .then(() => { if (data === m) draw(); });
    }
    const rp = !live && m.start && !m.team ? R.url(m.start, m.table, "", m.end) : "";
    // Singles: the pre-match preview stays a tap away, live and after the match
    const canPv = m.sides.length === 2 && m.sides.every((x) => x && x.name && !/ \/ /.test(x.name)) && /singles/i.test(m.label || "");
    const sw = canPv ? `<div class="mp-view" role="group" aria-label="View"><button type="button" data-view="match" aria-pressed="${current.view !== "preview"}">${live ? "Live" : "Match"}</button><button type="button" data-view="preview" aria-pressed="${current.view === "preview"}">Preview</button></div>` : "";
    if (canPv && current.view === "preview") {
      const head = `${current.back ? '<button type="button" class="mp-back">‹ Back to the tie</button>' : ""}<p class="mp-meta">${live ? `<span class="live-dot"></span>Live${m.game ? `, game ${m.game}` : ""}` : "Result"}<span>${esc(m.label)}${m.table ? ` · ${esc(m.table)}` : ""}</span></p>${scoreboard(m)}${sw}`;
      if (current.pvFor !== m.code) { current.pvFor = m.code; current.pvHtml = '<p class="mp-wait">Loading the preview…</p>'; matchPreview(m); }
      const html = head + `<div class="mp-pv">${current.pvHtml}</div>`;
      if (body.dataset.h !== html) { body.dataset.h = html; body.innerHTML = html; if (window.ElevenLocalTime) window.ElevenLocalTime(body); }
      return;
    }
    body.dataset.h = "";
    body.innerHTML = `${current.back ? '<button type="button" class="mp-back">‹ Back to the tie</button>' : ""}<p class="mp-meta">${live ? `<span class="live-dot"></span>Live${m.game ? `, game ${m.game}` : ""}` : "Result"}<span>${esc(m.label)}${m.table ? ` · ${esc(m.table)}` : ""}</span></p>
      ${rp ? `<p class="mp-replay"><a class="rp-watch" href="${esc(rp)}" target="_blank" rel="noopener">Watch from the first serve</a></p>` : ""}
      ${scoreboard(m)}
      ${sw}
      ${games.length ? `<div class="mp-tabs" role="group" aria-label="Game">${tabs}</div>
      <div class="mp-game"><div class="mp-key"><span class="s0"><span class="mp-chip"></span>${key(0)}</span><span class="s1"><span class="mp-chip"></span>${key(1)}</span></div>
        ${from && (from[0] || from[1]) ? `<p class="mp-wait">Point by point from ${from[0]}-${from[1]}. ${live ? "Earlier points appear when the match finishes." : ""}</p>` : ""}
        ${pp.length ? pointList(m, pts, g === games.length - 1) : `<p class="mp-wait">${won[0] + won[1] ? `Game ${g + 1} finished ${won[0]}-${won[1]}. ` : ""}${live ? "Its points were played before Eleven started recording this match and appear when the match finishes." : "There is no point-by-point record for this game."}</p>`}</div>` : live ? '<p class="mp-wait">Point-by-point appears here once the first rally is played.</p>' : '<p class="mp-wait">There is no point-by-point record for this match. World Table Tennis does not publish one for every match inside a team tie, and Eleven saves its own only from 30 November 2026.</p>'}
      ${!live && m.partial && games.length ? '<p class="mp-wait">Only part of this match was recorded point by point.</p>' : ""}
      <p class="mp-foot">${live ? "Updates every few seconds. " : ""}Data from World Table Tennis.${current.hub ? ` <a href="${esc(current.hub)}">Event page</a>` : ""}</p>`;
  }

  async function load() {
    if (!current) return;
    try {
      const r = await fetch(`/api/match?event=${encodeURIComponent(current.event)}&code=${encodeURIComponent(current.code)}`, { cache: "no-store" });
      if (!r.ok) throw new Error(r.status);
      data = await r.json();
      draw();
      clearTimeout(timer);
      if (data.status === "live") timer = setTimeout(() => { if (!document.hidden) load(); else timer = setTimeout(load, 8000); }, 8000);
    } catch (e) {
      if (!data) dlg.querySelector(".mp-body").innerHTML = '<p class="mp-wait">This match isn\'t available right now. Try again in a moment.</p>';
      timer = setTimeout(load, 10000);
    }
  }

  function open(event, code, hub, push = true, back = false) {
    shell();
    current = { event, code, hub, back }; chosen = null; data = null;
    dlg.querySelector(".mp-body").innerHTML = '<p class="mp-wait">Loading the match…</p>';
    if (!dlg.open) dlg.showModal();
    document.documentElement.classList.add("mp-open");
    if (push) history.pushState({ mp: true }, "", `#match=${event}:${code}`);
    load();
  }

  function close(fromHistory) {
    if (!dlg || !dlg.open) return;
    dlg.close();
    clearTimeout(timer); current = null;
    document.documentElement.classList.remove("mp-open");
    if (!fromHistory) {
      if (history.state && history.state.mp) history.back();
      else history.replaceState(null, "", location.pathname + location.search);
    }
  }

  // ---- Preview of a match not yet started: tap a fixture (homepage Next up, event schedule). Written in the browser from
  // data/livetext/<event>.json (built by GitHub with each deploy), this event's results and the draw. No Claude usage.
  const PV = { facts: {}, live: {}, draw: {}, ranks: null };
  const getJ = (u) => fetch(u).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  const once = (box, k, u) => box[k] || (box[k] = getJ(u));
  const nrm = (s) => plain(s);
  const NUM = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"];
  const nw = (n) => (n >= 0 && n <= 10 ? NUM[n] : String(n));
  const pct = (a, b) => (a + b ? Math.round((100 * a) / (a + b)) + "%" : "–");
  const monYr = (d) => (d ? new Date(d + "T12:00:00Z").toLocaleDateString("en-GB", { month: "long", year: "numeric" }) : "");
  const ord = (n) => n + (["th", "st", "nd", "rd"][(n % 100 >> 3) ^ 1 && n % 10] || "th");

  async function openPreview(info, push = true) {
    shell();
    clearTimeout(timer);
    current = { event: info.ev, code: null, hub: info.hub, back: false, preview: info }; chosen = null; data = null;
    const body = dlg.querySelector(".mp-body");
    body.innerHTML = '<p class="mp-wait">Loading the preview…</p>';
    if (!dlg.open) dlg.showModal();
    document.documentElement.classList.add("mp-open");
    if (push) history.pushState({ mp: true }, "", "#preview");
    const [f, d, dr, rk] = await Promise.all([once(PV.facts, info.ev, `/data/livetext/${info.ev}.json`),
      getJ(`/api/live?event=${encodeURIComponent(info.ev)}&all=1`), once(PV.draw, info.ev, `/data/draws/${info.ev}.json`),
      PV.ranks || (PV.ranks = getJ("/data/rankings.json"))]);
    if (!current || current.preview !== info) return;
    // Already under way or finished: show the match itself
    const pair = [nrm(info.a), nrm(info.b)];
    const same = (m) => m.sides && m.sides.length === 2 && m.sides.every((x) => pair.includes(nrm(x.name)));
    const started = d && [...(d.live || []), ...(d.results || [])].find((m) => same(m) && m.code && (!info.when || !m.start || Math.abs(Date.parse(m.start) - Date.parse(info.when)) < 18 * 36e5));
    if (started) return open(info.ev, started.code, info.hub, false);
    body.innerHTML = previewHtml(info, f || {}, d || {}, dr || {}, rk || {});
    if (window.ElevenLocalTime) window.ElevenLocalTime(body);
  }

  async function matchPreview(m) {
    const ev = current.event, code = m.code;
    const [f, d, dr, rk] = await Promise.all([once(PV.facts, ev, `/data/livetext/${ev}.json`),
      getJ(`/api/live?event=${encodeURIComponent(ev)}&all=1`), once(PV.draw, ev, `/data/draws/${ev}.json`),
      PV.ranks || (PV.ranks = getJ("/data/rankings.json"))]);
    if (!current || current.pvFor !== code) return;
    // only what was known before this match: drop it and anything that finished after it started
    const t0 = Date.parse(m.start) || Date.now();
    const before = { ...(d || {}), live: [], results: ((d && d.results) || []).filter((x) => x.code !== code && Date.parse(x.end) < t0) };
    const h1 = document.querySelector("h1");
    const info = { ev, a: m.sides[0].name, b: m.sides[1].name, label: m.label, when: m.start, table: m.table || "", hub: current.hub, pre: true,
      evName: document.querySelector("[data-wtt-live], [data-lt]") && h1 ? h1.textContent.trim() : "", nat: { [m.sides[0].name]: m.sides[0].nat || "", [m.sides[1].name]: m.sides[1].nat || "" } };
    current.pvHtml = f ? previewHtml(info, f, before, dr || {}, rk || {}) : '<p class="mp-wait">There is no preview for this match.</p>';
    if (data === m || (data && data.code === code)) draw();
  }

  function previewHtml(info, f, d, dr, rk) {
    const ids = f.ids || {}, PL = f.players || {};
    const rkOf = (n) => { for (const g of ["men", "women"]) for (const r of rk[g] || []) if (nrm(r.name) === nrm(n)) return r; return {}; };
    const side = (n) => { const pid = ids[nrm(n)], p = (pid && PL[pid]) || {}, r = rkOf(n); return { name: n, pid, p, rank: p.rank || r.rank, nat: info.nat[n] || r.nat || "" }; };
    const A = side(info.a), B = side(info.b), S2 = [A, B];
    const sn = (X) => surname({ name: X.name, nat: X.nat });
    const pair2 = [nrm(A.name), nrm(B.name)];
    const he = (X) => (X.p.g === "W" ? "she" : X.p.g === "M" ? "he" : "they"), his = (X) => (X.p.g === "W" ? "her" : X.p.g === "M" ? "his" : "their");
    const kind = /^women/i.test(info.label) ? "women" : /^men/i.test(info.label) ? "men" : "";
    const round = info.label.split(", ").slice(1).join(", ");
    // this event's results so far, for each player
    const mine = (X) => (d.results || []).filter((m) => !m.team && m.sides && m.sides.some((s) => nrm(s.name) === nrm(X.name))).slice().reverse();
    const best = (() => { const mx = (d.results || []).filter((m) => !m.team && kind && m.label && m.label.toLowerCase().startsWith(kind)).map((m) => Math.max(...m.score)); return mx.length ? 2 * Math.max(...mx) - 1 : 0; })();
    // ---- lede
    const lede = [`${who(A.name)} faces ${who(B.name)}${round ? ` in the ${esc(round)}` : ""}${info.evName ? ` of ${esc(info.evName)}` : ""}.`];
    if (best >= 3) lede.push(`It is best of ${nw(best)} games.`);
    if (A.rank && B.rank) { const hi = A.rank < B.rank ? A : B, lo = hi === A ? B : A; lede.push(`${esc(sn(hi))} is ${lo.rank - hi.rank} place${lo.rank - hi.rank === 1 ? "" : "s"} higher in the world rankings.`); }
    // ---- notes
    const notes = [];
    const seed = (X) => { for (const ev of Object.values(dr.events || {})) for (const m of ((ev.rounds || [])[0] || {}).matches || []) for (const p of m.players || []) if (p && nrm(p.name) === nrm(X.name) && p.seed) return p.seed; return null; };
    S2.forEach((X) => {
      const bits = [];
      if (X.p.defending) bits.push("the defending champion");
      const sd = seed(X); if (sd) bits.push(`the ${ord(sd)} seed`);
      if (bits.length) notes.push(`${esc(sn(X))} is ${bits.join(" and ")}.`);
      if (X.p.age && (X.p.age <= 20 || X.p.age >= 35)) notes.push(`${esc(sn(X))} is ${X.p.age}.`);
    });
    const lefty = S2.filter((X) => X.p.hand === "left"); if (lefty.length === 1) notes.push(`${esc(sn(lefty[0]))} is the only left-hander.`); else if (lefty.length === 2) notes.push("Both are left-handed.");
    const pen = S2.filter((X) => X.p.grip === "penhold"); if (pen.length === 1) notes.push(`${esc(sn(pen[0]))} plays with the penhold grip.`);
    S2.forEach((X) => { if (X.p.blade) notes.push(`${esc(sn(X))} uses the ${esc(X.p.blade)} blade.`); });
    // who the winner plays next, from the draw
    const nx = (() => {
      const ev = kind && (dr.events || {})[kind]; if (!ev) return "";
      for (let r = 0; r < ev.rounds.length; r++) {
        const ms = ev.rounds[r].matches || [];
        const i = ms.findIndex((x) => (x.players || []).filter(Boolean).length === 2 && x.players.every((p) => p && pair2.includes(nrm(p.name))));
        if (i < 0) continue;
        if (r === ev.rounds.length - 1) return "The winner takes the title.";
        const nr = ev.rounds[r + 1], sib = (ms[i ^ 1] || {}).players || [];
        const o = ((nr.matches || [])[i >> 1] || {}).players || [];
        const opp = o[(i % 2) ^ 1];
        const rn = String(nr.round || "next round").toLowerCase();
        if (opp && opp.name) return `The winner plays ${who(opp.name)} in the ${esc(rn)}.`;
        if (sib.filter(Boolean).length === 2) return `The winner plays ${who(sib[0].name)} or ${who(sib[1].name)} in the ${esc(rn)}.`;
        return "";
      }
      return "";
    })();
    // ---- form, per player
    const chips = (X) => (X.p.recent || []).slice().reverse().map((r) => `<span class="pv-f ${r.w ? "w" : "l"}" title="${esc(`${r.w ? "Beat" : "Lost to"} ${r.o} ${r.s}, ${r.e}${r.r ? `, ${r.r}` : ""}`)}">${r.w ? "W" : "L"}</span>`).join("");
    const formP = (X, Y) => {
      const p = X.p, out = [];
      if (X.rank) {
        const mv = p.was ? p.was - X.rank : 0;
        out.push(`${esc(sn(X))} is world no. ${X.rank}${p.was === 0 ? ", new to the top of the list this month" : mv >= 2 ? `, up ${mv} places in the last month` : mv <= -2 ? `, down ${-mv} places in the last month` : ""}.`);
      }
      if (p.season && p.season[0] + p.season[1]) out.push(`This season ${he(X)} has won ${p.season[0]} of ${p.season[0] + p.season[1]} singles matches in international events${p.titles ? ` and ${p.titles} title${p.titles === 1 ? "" : "s"}` : ""}.`);
      const r0 = (p.recent || [])[0];
      if (r0) out.push(`Before this event ${he(X)} ${r0.w ? "beat" : "lost to"} ${who(r0.o)} ${esc(r0.s)}${r0.r ? ` in the ${esc(r0.r)}` : ""}${r0.e ? ` of ${esc(r0.e)}` : ""}.`);
      const here = mine(X);
      if (!here.length && p.streak && p.streak[0] === "W" && p.streak[1] >= 5) out.push(`That is ${nw(p.streak[1])} wins in a row.`);
      const wk = here.map((m) => { const i = m.sides.findIndex((s) => nrm(s.name) === nrm(X.name)), o = m.sides[1 - i]; const w = m.score[i] > m.score[1 - i]; return `${w ? "beat" : "lost to"} ${who(o.name)} ${m.score[i]}-${m.score[1 - i]}`; });
      const dropped = here.reduce((t, m) => { const i = m.sides.findIndex((s) => nrm(s.name) === nrm(X.name)); return t + m.score[1 - i]; }, 0);
      // a winning run carried into this week (results newest first)
      let run = 0; for (const m of here) { const i = m.sides.findIndex((s) => nrm(s.name) === nrm(X.name)); if (m.score[i] > m.score[1 - i]) run++; else break; }
      if (run === here.length && p.streak && p.streak[0] === "W") run += p.streak[1];
      const week = wk.length ? `<p class="lt-hide pv-week" data-key="pv|${esc(X.name)}|${here.length}">This week: ${wk.join(", ")}${here.length > 1 ? `, dropping ${nw(dropped)} game${dropped === 1 ? "" : "s"}` : ""}.${run >= 5 ? ` That makes ${nw(run)} wins in a row.` : ""}</p>` : "";
      return `<div class="pv-pl"><h4>${flag(X.nat)}${who(X.name)}${X.rank ? `<span class="wr">${X.rank}</span>` : ""}${chips(X) ? `<span class="pv-chips" aria-label="Last five">${chips(X)}</span>` : ""}</h4>${out.length ? `<p>${out.join(" ")}</p>` : ""}${week}</div>`;
    };
    // ---- head to head
    const h2h = (() => {
      if (!A.pid || !B.pid) return "";
      const rec = (f.h2h || {})[[A.pid, B.pid].sort().join("|")];
      const list = ((rec && rec.m) || []).map((x) => ({ d: x.d, e: String(x.e || "").replace(/^ittf-attu\s+/i, "ITTF-ATTU "), r: x.r, w: x.win === A.pid ? 0 : 1, s: x.s }));
      for (const m of (d.results || []).slice().reverse()) if (m.sides && m.sides.every((s) => pair2.includes(nrm(s.name)))) {
        const iA = nrm(m.sides[0].name) === nrm(A.name) ? 0 : 1, wA = m.score[iA] > m.score[1 - iA];
        list.push({ d: (m.end || "").slice(0, 10), e: "this event", r: "", w: wA ? 0 : 1, s: [Math.max(...m.score), Math.min(...m.score)] });
      }
      const w = rec ? [rec.w[A.pid] || 0, rec.w[B.pid] || 0] : [0, 0];
      if (!(w[0] + w[1]) && !list.length) return `<p>They have not met in international singles since at least 2021.</p>`;
      const n = w[0] + w[1], top = w[0] === w[1] ? null : w[0] > w[1] ? A : B;
      const sp = rec && rec.first ? (rec.first.slice(0, 4) <= "2021" ? "since 2021" : `since ${rec.first.slice(0, 4)}`) : "";
      const head = top ? `${esc(sn(top))} leads ${Math.max(...w)}-${Math.min(...w)} in international singles ${sp}.` : `They are level at ${w[0]}-${w[1]} in international singles ${sp}.`;
      const rows = list.slice(-5).reverse().map((x) => `<li><span>${esc(x.d ? monYr(x.d) : "")}</span><span>${esc(x.e)}${x.r ? `, ${esc(x.r)}` : ""}</span><b>${esc(sn(x.w === 0 ? A : B))} ${x.s.join("-")}</b></li>`).join("");
      return `<p>${head}</p><ul class="pv-h2h">${rows}</ul>`;
    })();
    // ---- key numbers (this season)
    const K = (X) => X.p.key || null;
    const row = (lab, fa, fb) => `<tr><td>${fa}</td><th scope="row">${lab}</th><td>${fb}</td></tr>`;
    const keyT = K(A) || K(B) ? `<table class="pv-key"><thead><tr><th>${esc(sn(A))}</th><th></th><th>${esc(sn(B))}</th></tr></thead><tbody>
      ${row("Matches won", ...S2.map((X) => (X.p.season ? `${pct(...X.p.season)} <small>${X.p.season[0]}/${X.p.season[0] + X.p.season[1]}</small>` : "–")))}
      ${row("Games won", ...S2.map((X) => (K(X) ? pct(...K(X).g) : "–")))}
      ${row("Deciding games", ...S2.map((X) => (K(X) ? `${K(X).dec[0]}-${K(X).dec[1]}` : "–")))}
      ${row("v world top 20", ...S2.map((X) => (K(X) ? `${K(X).top[0]}-${K(X).top[1]}` : "–")))}
      ${row("Titles", ...S2.map((X) => (X.p.titles != null ? X.p.titles : "–")))}
    </tbody></table><p class="pv-note">International singles this season, before this event.</p>` : "";
    // ---- earlier editions
    const pastP = (X) => {
      const ps = X.p.past || [];
      if (!ps.length) return X.p.key ? `${esc(sn(X))} is making ${his(X)} debut at this event.` : "";
      const l = ps[ps.length - 1];
      const how = l.r === "won" ? "won the title" : l.by ? `lost to ${who(l.by)}${l.s ? ` ${l.s.slice().reverse().join("-")}` : ""}${l.r ? ` in the ${esc(l.r)}` : ""}` : l.r ? `reached the ${esc(l.r)}` : "played";
      const wins = ps.filter((x) => x.r === "won").length;
      return `${esc(sn(X))} has played it ${nw(X.p.apps)} time${X.p.apps === 1 ? "" : "s"} before${wins ? `, winning ${wins === 1 ? "once" : `${nw(wins)} times`}` : ""}; in ${esc(l.y)}${l.e ? ` (${esc(l.e)})` : ""} ${he(X)} ${how}.`;
    };
    const past = S2.map(pastP).filter(Boolean);
    // this season's four best events for each player
    const RL = { won: "Won", final: "Runner-up", "semi-final": "Semi-final", "quarter-final": "Quarter-final" };
    const yr = String(f.updated || new Date().toISOString()).slice(0, 4);
    const hlP = (X) => (X.p.best || []).length ? `<div class="pv-pl"><h4>${flag(X.nat)}${who(X.name)}</h4><ul class="pv-hl">${X.p.best.map((b) =>
      `<li><b class="${b.r === "won" ? "w" : ""}">${esc(RL[b.r] || (b.r ? b.r[0].toUpperCase() + b.r.slice(1) : ""))}</b><span>${esc(b.e)}</span><span>${esc(monYr(b.d).split(" ")[0].slice(0, 3))}</span></li>`).join("")}</ul></div>` : "";
    const hl = hlP(A) + hlP(B);
    const sec = (t, h) => (h ? `<section class="pv-sec"><h3>${t}</h3>${h}</section>` : "");
    const eta = window.ElevenFixtures && window.ElevenFixtures.etaFor(String(info.ev), info.a, info.b);
    const whenTxt = eta ? esc(eta.after ? `${eta.text}, ${eta.at}` : eta.at === "delayed" ? `${eta.text}, delayed` : eta.text) : info.when ? `<time datetime="${esc(info.when)}" data-lt="dhm"></time>` : "Time to be confirmed";
    if (info.pre) return `<p class="pv-note pv-pre">The preview as it stood before the match.</p>
      <p class="pv-lede">${lede.join(" ")}</p>
      ${sec("Form", formP(A, B) + formP(B, A))}
      ${sec("Head to head", h2h)}
      ${sec("Key numbers", keyT)}
      ${sec(`${yr} highlights`, hl)}
      ${sec("At this event before", past.length ? `<p>${past.join(" ")}</p>` : "")}
      ${sec("Match notes", notes.length || nx ? `<p>${notes.join(" ")}</p>${nx ? `<p class="lt-hide" data-key="pv|next|${esc(info.a)}">${nx}</p>` : ""}` : "")}`;
    return `<p class="mp-meta"><span>Preview</span><span>${esc(info.label)} · ${whenTxt}${info.table ? ` · ${esc(info.table)}` : ""}</span></p>
      <div class="pv-vs">${S2.map((X) => `<p>${flag(X.nat)}<span class="mp-name">${who(X.name)}</span>${X.rank ? `<span class="wr" title="World No ${X.rank}">${X.rank}</span>` : ""}</p>`).join('<span class="pv-v">v</span>')}</div>
      <p class="pv-lede">${lede.join(" ")}</p>
      ${sec("Form", formP(A, B) + formP(B, A))}
      ${sec("Head to head", h2h)}
      ${sec("Key numbers", keyT)}
      ${sec(`${yr} highlights`, hl)}
      ${sec("At this event before", past.length ? `<p>${past.join(" ")}</p>` : "")}
      ${sec("Match notes", notes.length || nx ? `<p>${notes.join(" ")}</p>${nx ? `<p class="lt-hide" data-key="pv|next|${esc(info.a)}">${nx}</p>` : ""}` : "")}
      <p class="mp-foot">Data from World Table Tennis and Eleven's records since 2021.${info.hub ? ` <a href="${esc(info.hub)}">Event page</a>` : ""}</p>`;
  }

  // Fixture cards and event-page schedule rows with two named singles players open a preview
  document.addEventListener("click", (e) => {
    if (!e.target.closest) return;
    const a = e.target.closest && e.target.closest("[data-preview]");
    if (!a || e.metaKey || e.ctrlKey || e.shiftKey) return;
    const link = e.target.closest("a"); if (link && link !== a) return;   // a player's name: their profile
    if (a.classList.contains("done") || a.classList.contains("is-live")) return;   // started since: the match opens instead
    e.stopImmediatePropagation();
    e.preventDefault();
    try { openPreview(JSON.parse(a.dataset.preview)); } catch (err) { /* bad card */ }
  }, true);
  // Event pages: schedule rows still to come ("Sora Matsushima v Darko Jorgic, men's singles, last 16")
  function scheduleRows() {
    const hub = document.querySelector("[data-wtt-live], [data-lt]");
    const ev = hub && (hub.dataset.wttLive || hub.dataset.lt);
    if (!ev) return;
    const evName = (document.querySelector("h1") || {}).textContent || "";
    document.querySelectorAll("#schedule .fx-list li:not([data-preview])").forEach((li) => {
      const t = li.querySelector("time"), sp = li.querySelector("span");
      if (!t || !sp || Date.parse(t.getAttribute("datetime")) < Date.now() - 3 * 36e5) return;
      const [pairTxt, ...lab] = sp.textContent.split(", ");
      if (!/ v /.test(pairTxt) || / \/ /.test(pairTxt) || !/singles/i.test(lab.join(" "))) return;
      const [a, b] = pairTxt.split(" v ").map((x) => x.trim());
      li.dataset.preview = JSON.stringify({ ev, a, b, label: lab.join(", ").replace(/^./, (c) => c.toUpperCase()), when: t.getAttribute("datetime"), table: "", hub: location.pathname, evName: evName.trim(), nat: {} });
      li.classList.add("pv-row"); li.tabIndex = 0; li.setAttribute("role", "button");
    });
  }
  // ...and draw boxes not yet played, with two named singles players (the draw on the page is as of the last deploy,
  // so a match played since opens as a match: openPreview checks the live results first)
  function drawBoxes() {
    const hub = document.querySelector("[data-wtt-live], [data-lt]");
    const ev = hub && (hub.dataset.wttLive || hub.dataset.lt);
    if (!ev) return;
    const evName = ((document.querySelector("h1") || {}).textContent || "").trim();
    document.querySelectorAll("[data-draw-panel] .br-slot").forEach((slot) => {
      const box = slot.querySelector(".br-match");
      if (!box || box.dataset.preview || box.querySelector(".won, .lost, .pending")) return;
      const ps = [...box.querySelectorAll(".br-p")].map((p) => ({ name: ((p.querySelector(".nm") || {}).textContent || "").trim(), nat: ((p.querySelector(".nat") || {}).textContent || "").trim() }));
      if (ps.length !== 2 || ps.some((p) => !p.name || / \/ /.test(p.name))) return;
      const panel = slot.closest("[data-draw-panel]"), kind = (panel.getAttribute("aria-label") || "").replace(/ draw$/, "");
      if (!/singles/i.test(kind)) return;
      const rd = ((slot.closest(".br-round") || {}).querySelector ? (slot.closest(".br-round").querySelector("h3") || {}).textContent : "") || "";
      const t = slot.querySelector("time");
      box.dataset.preview = JSON.stringify({ ev, a: ps[0].name, b: ps[1].name, label: `${kind}, ${rd.toLowerCase()}`, when: t ? t.getAttribute("datetime") : "", table: "", hub: location.pathname, evName, nat: { [ps[0].name]: ps[0].nat, [ps[1].name]: ps[1].nat } });
      box.classList.add("pv-row"); box.tabIndex = 0; box.setAttribute("role", "button"); box.setAttribute("aria-label", `Preview: ${ps[0].name} v ${ps[1].name}`);
    });
  }
  // ...and the Matches list: rows not yet played (live.js gives a row data-match once it starts, and that wins)
  function matchRows() {
    const hub = document.querySelector("[data-wtt-live], [data-lt]");
    const ev = hub && (hub.dataset.wttLive || hub.dataset.lt);
    if (!ev) return;
    const evName = ((document.querySelector("h1") || {}).textContent || "").trim();
    document.querySelectorAll(".mc-row:not(.done):not(.is-live):not(.mc-team):not([data-preview])").forEach((r) => {
      const ps = [...r.querySelectorAll(".mc-p")].map((p) => ({ name: ((p.querySelector(".nm") || {}).textContent || "").trim(), nat: (((p.querySelector(".fi") || {}).className || "").match(/fi-(\w+)/) || [])[1] || "" }));
      if (ps.length !== 2 || ps.some((p) => !p.name || / \/ /.test(p.name))) return;
      const [label, table] = ((r.querySelector(".mc-label") || {}).textContent || "").split(" · ");
      if (!/singles/i.test(label || "")) return;
      const t = r.querySelector(".mc-time time");
      const nat = {}; ps.forEach((p) => { const c = Object.keys(FLAGS).find((k) => FLAGS[k] === p.nat); if (c) nat[p.name] = c; });
      r.dataset.preview = JSON.stringify({ ev, a: ps[0].name, b: ps[1].name, label: label.trim(), when: t ? t.getAttribute("datetime") : "", table: (table || "").trim(), hub: location.pathname, evName, nat });
      r.classList.add("pv-row"); r.tabIndex = 0; r.setAttribute("role", "button");
    });
  }
  const hooks = () => { scheduleRows(); drawBoxes(); matchRows(); };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", hooks); else hooks();
  window.ElevenPreview = { open: openPreview };

  // Any card with data-match opens here, wherever it was drawn and however late
  document.addEventListener("click", (e) => {
    if (e.target.closest(".rp-watch")) return;   // a replay link opens YouTube, not the point-by-point pop-up
    const a = e.target.closest("[data-match]");
    if (!a || e.metaKey || e.ctrlKey || e.shiftKey) return;
    const [event, code] = a.dataset.match.split("|");
    if (!event || !code) return;
    e.preventDefault();
    const inTie = !!(dlg && dlg.open && dlg.contains(a));   // a match tapped inside a tie's pop-up
    open(event, code, a.dataset.hub || (a.getAttribute("href") || "").split("#")[0] || (inTie && current ? current.hub : ""), true, inTie);
  });
  document.addEventListener("keydown", (e) => {
    const a = e.target.closest && e.target.closest("[data-match], [data-preview]");
    if (a && (e.key === "Enter" || e.key === " ") && a.tagName !== "A") { e.preventDefault(); a.click(); }
  });
  const fromHash = () => {
    const m = /^#match=(\d+):([A-Z0-9-]+)$/.exec(location.hash);
    if (m) open(m[1], m[2], "", false); else close(true);
  };
  window.addEventListener("popstate", fromHash);
  if (location.hash.startsWith("#match=")) fromHash();
  window.ElevenMatch = { open, close };
})();
