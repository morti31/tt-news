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
    body.innerHTML = `${current.back ? '<button type="button" class="mp-back">‹ Back to the tie</button>' : ""}<p class="mp-meta">${live ? `<span class="live-dot"></span>Live${m.game ? `, game ${m.game}` : ""}` : "Result"}<span>${esc(m.label)}${m.table ? ` · ${esc(m.table)}` : ""}</span></p>
      ${rp ? `<p class="mp-replay"><a class="rp-watch" href="${esc(rp)}" target="_blank" rel="noopener">Watch from the first serve</a></p>` : ""}
      ${scoreboard(m)}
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
      if (data.status === "live") timer = setTimeout(() => { if (!document.hidden) load(); else timer = setTimeout(load, 5000); }, 5000);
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
    const a = e.target.closest && e.target.closest("[data-match]");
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
