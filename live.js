// Live scores from WTT (through Eleven's /api/live), used on event pages and in the scores strip.
// Each [data-wtt-live] element gets the matches on now plus the latest results, refreshed every 15 seconds.
(function () {
  const FLAGS = {"CHN": "cn", "TPE": "tw", "RUS": "ru", "JPN": "jp", "KOR": "kr", "PRK": "kp", "HKG": "hk", "MAC": "mo", "SGP": "sg", "IND": "in", "IRI": "ir", "KAZ": "kz", "UZB": "uz", "THA": "th", "MAS": "my", "INA": "id", "VIE": "vn", "PHI": "ph", "QAT": "qa", "KSA": "sa", "UAE": "ae", "BRN": "bh", "EGY": "eg", "NGR": "ng", "ALG": "dz", "TUN": "tn", "MAR": "ma", "RSA": "za", "FRA": "fr", "GER": "de", "SWE": "se", "DEN": "dk", "NOR": "no", "FIN": "fi", "ENG": "gb-eng", "SCO": "gb-sct", "WAL": "gb-wls", "GBR": "gb", "IRL": "ie", "POR": "pt", "ESP": "es", "ITA": "it", "AUT": "at", "SUI": "ch", "BEL": "be", "NED": "nl", "LUX": "lu", "POL": "pl", "CZE": "cz", "SVK": "sk", "SLO": "si", "CRO": "hr", "SRB": "rs", "BIH": "ba", "MNE": "me", "MKD": "mk", "GRE": "gr", "TUR": "tr", "ROU": "ro", "HUN": "hu", "BUL": "bg", "UKR": "ua", "MDA": "md", "LTU": "lt", "LAT": "lv", "EST": "ee", "ISR": "il", "BRA": "br", "ARG": "ar", "CHI": "cl", "PER": "pe", "COL": "co", "VEN": "ve", "ECU": "ec", "URU": "uy", "PAR": "py", "MEX": "mx", "CUB": "cu", "DOM": "do", "PUR": "pr", "GUA": "gt", "CAN": "ca", "USA": "us", "AUS": "au", "NZL": "nz", "FIJ": "fj", "ANG": "ao", "ANT": "ag", "BEN": "bj", "BLR": "by", "CIV": "ci", "CMR": "cm", "COD": "cd", "CGO": "cg", "CRC": "cr", "GHA": "gh", "GUI": "gn", "MAD": "mg", "MLT": "mt", "MON": "mc", "MRI": "mu", "NCL": "nc", "NRU": "nr", "PNG": "pg", "PYF": "pf", "TAH": "pf", "SEN": "sn", "SLE": "sl", "SYR": "sy", "TOG": "tg", "TTO": "tt", "ARM": "am", "AZE": "az", "GEO": "ge", "BAN": "bd", "PAK": "pk", "SRI": "lk", "NEP": "np", "KUW": "kw", "IRQ": "iq", "JOR": "jo", "LBN": "lb", "OMA": "om", "YEM": "ye", "KGZ": "kg", "TJK": "tj", "TKM": "tm", "MGL": "mn", "CAM": "kh", "LAO": "la", "MYA": "mm", "BRU": "bn", "MDV": "mv", "ISL": "is", "CYP": "cy", "ALB": "al", "KOS": "xk", "AND": "ad", "SMR": "sm", "LIE": "li", "GIB": "gi", "JEY": "je", "GGY": "gg", "IMN": "im", "FRO": "fo", "KEN": "ke", "UGA": "ug", "TAN": "tz", "ZAM": "zm", "ZIM": "zw", "ETH": "et", "SUD": "sd", "LBA": "ly", "BOT": "bw", "NAM": "na", "MOZ": "mz", "GAB": "ga", "CAF": "cf", "CHA": "td", "NIG": "ne", "MLI": "ml", "BUR": "bf", "GAM": "gm", "LBR": "lr", "SEY": "sc", "RWA": "rw", "BDI": "bi", "DJI": "dj", "SOM": "so", "ERI": "er", "MTN": "mr", "CPV": "cv", "STP": "st", "GEQ": "gq", "COM": "km", "LES": "ls", "SWZ": "sz", "MAW": "mw", "BOL": "bo", "PAN": "pa", "HON": "hn", "ESA": "sv", "NCA": "ni", "JAM": "jm", "BAR": "bb", "HAI": "ht", "GUY": "gy", "SUR": "sr", "BAH": "bs", "CAY": "ky", "BER": "bm", "ARU": "aw", "GRN": "gd", "LCA": "lc", "VIN": "vc", "SKN": "kn", "DMA": "dm", "ISV": "vi", "IVB": "vg", "SAM": "ws", "TGA": "to", "VAN": "vu", "SOL": "sb", "GUM": "gu", "COK": "ck", "ASA": "as", "KIR": "ki", "TUV": "tv", "PLW": "pw", "FSM": "fm", "MHL": "mh", "TLS": "tl", "BHU": "bt", "AFG": "af", "PLE": "ps"};
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const flag = (c) => (FLAGS[c] ? `<span class="fi fi-${FLAGS[c]}" aria-hidden="true"></span>` : "");
  const time = (iso) => iso ? new Date(iso).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" }) : "";

  // World ranking (top 100 only), added by /api/live from data/rankings.json
  const wr = (s) => (s && s.rank ? `<span class="wr" title="World No ${s.rank}">${s.rank}</span>` : "");

  // The matches inside a team tie: one line each, opening point by point
  const rubberLine = (x, event) => {
    const w = x.status === "live" ? -1 : x.score[0] > x.score[1] ? 0 : x.score[1] > x.score[0] ? 1 : -1;
    const games = x.games.map((g) => `<span><i class="${g[0] > g[1] ? "w" : ""}">${g[0]}</i><i class="${g[1] > g[0] ? "w" : ""}">${g[1]}</i></span>`).join("");
    return `<li class="mc-rub${x.status === "live" ? " is-live" : ""}" data-match="${esc(event)}|${esc(x.code)}" tabindex="0" role="button"><span class="mc-label">${esc(x.kind || "")}${x.status === "live" ? " · Live" : ""}</span>` +
      `<span class="mc-main">${x.sides.map((sd, i) => `<span class="mc-p${w === i ? " won" : ""}"><span class="nm">${esc(sd.name)}</span></span>`).join("")}</span>` +
      `<span class="mc-sets">${x.score.map((v, i) => `<b class="${w === i ? "won" : ""}">${v}</b>`).join("")}</span><span class="mc-games">${games}</span></li>`;
  };

  function card(m, event) {
    if (m.team) {   // a team tie: the two countries and the tie score, then its matches
      const live = m.status === "live", won = live ? null : m.score[0] > m.score[1] ? 0 : 1;
      const row = (i) => `<tr class="${won === i ? "lv-won" : ""}"><th scope="row">${flag(m.sides[i].nat)}<span class="lv-name">${esc(m.sides[i].name)}</span></th><td class="lv-sets">${m.score[i]}</td></tr>`;
      return `<article class="lv-card lv-team${live ? " is-live" : ""}"><p class="lv-meta"><span>${live ? '<span class="lv-dot"></span>Live' : "Result"}</span><span>${esc(m.label)}${m.table ? ` · ${esc(m.table)}` : ""}</span></p>
        <table class="lv-table"><caption class="sr-only">${esc(m.sides.map((x) => x.name).join(" v "))}</caption><tbody>${row(0)}${row(1)}</tbody></table>
        <ol class="mc-rub-list">${(m.rubbers || []).map((x) => rubberLine(x, event)).join("")}</ol></article>`;
    }
    const live = m.status === "live";
    const won = live ? null : m.score[0] > m.score[1] ? 0 : 1;
    const row = (i) => {
      const s = m.sides[i] || {};
      const cells = m.games.map((g, k) => {
        const cur = live && k === m.games.length - 1;
        const w = !cur && g[i] > g[1 - i];
        return `<td class="${cur ? "lv-cur" : ""}${w ? " lv-gw" : ""}">${g[i]}</td>`;
      }).join("");
      return `<tr class="${won === i ? "lv-won" : ""}"><th scope="row">${flag(s.nat)}<span class="lv-name">${esc(s.name)}</span>${wr(s)}<span class="lv-nat">${esc(s.nat)}</span>${live && m.server === i ? '<span class="lv-serve" title="Serving"></span>' : ""}</th>
        <td class="lv-sets">${m.score[i]}</td>${cells}</tr>`;
    };
    const meta = live ? `<span class="lv-dot"></span>Live${m.game ? `, game ${m.game}` : ""}` : "Result";
    return `<article class="lv-card${live ? " is-live" : ""}"${!live && m.start ? ` data-start="${esc(m.start)}" data-end="${esc(m.end || "")}" data-table="${esc(m.table || "")}"` : ""}${event && m.code ? ` data-match="${esc(event)}|${esc(m.code)}" tabindex="0" role="button" aria-label="${esc(m.sides.map((x) => x.name).join(" v "))}: point by point"` : ""}><p class="lv-meta"><span>${meta}</span><span>${esc(m.label)}${m.table ? ` · ${esc(m.table)}` : ""}</span></p>
      <table class="lv-table"><caption class="sr-only">${esc(m.sides.map((s) => s.name).join(" v "))}</caption><tbody>${row(0)}${row(1)}</tbody></table>${context(m) ? `<p class="lv-ctx">${esc(context(m))}</p>` : ""}${!live && m.end ? `<p class="done-at">${esc(new Date(m.end).toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short" }))}, ${esc(new Date(m.end).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" }))}</p>` : ""}</article>`;
  }

  // A line of context under a live singles match, from figures worked out at build time (tools/live_stats.py, inlined
  // on the page as data-stats), so this does a lookup and no sums: "Players 2-0 down win 6% of best-of-five matches".
  let STATS;
  const stats = () => {
    if (STATS === undefined) { try { STATS = JSON.parse((document.querySelector("[data-stats]") || {}).dataset?.stats || "null"); } catch (e) { STATS = null; } }
    return STATS;
  };
  function context(m) {
    const S = stats();
    if (!S || m.team || m.status !== "live" || !m.score || / \/ /.test(m.sides.map((x) => x.name).join(""))) return "";
    const [a, b] = m.score.map(Number);
    const best = m.best || (Math.max(a, b) >= 3 ? 7 : 5);
    const T = S["bo" + best];
    if (!T) return "";
    const span = S.from && S.to ? `${S.from} to ${S.to}` : "recent seasons";
    if (a === b) {
      if (!a || !T.first_game) return "";
      return `The winner of the first game has won ${Math.round(T.first_game)}% of best-of-${best === 7 ? "seven" : "five"} singles matches since ${S.from}.`;
    }
    const c = T.comeback[`${Math.max(a, b)}-${Math.min(a, b)}`];
    if (!c) return "";
    return `Players ${Math.min(a, b)}-${Math.max(a, b)} down have come back to win ${c.pct < 10 ? c.pct : Math.round(c.pct)}% of best-of-${best === 7 ? "seven" : "five"} singles matches (${c.n.toLocaleString("en-GB")} matches, ${span}).`;
  }

  // Replays from the first serve: a finished match links to its table's stream at the moment it started. The streams
  // and the times they went on air come from data/wtt-streams.json (saved by GitHub, tools/streams_sync.py), so this is
  // one small static file and a comparison of dates, with nothing worked out by the worker.
  let STREAMS = null, streamsP = null;
  const loadStreams = () => streamsP || (streamsP = fetch("/data/wtt-streams.json").then((r) => (r.ok ? r.json() : {})).then((d) => (STREAMS = d.streams || [])).catch(() => (STREAMS = [])));
  const replayQ = () => { const q = document.querySelector("[data-replay-q], [data-stream-q]"); return q ? (q.dataset.replayQ || q.dataset.streamQ || "") : ""; };
  function replayUrl(start, table) {
    const t = Date.parse(start), words = replayQ().toLowerCase().split(/\s+/).filter(Boolean);
    if (!STREAMS || !STREAMS.length || isNaN(t) || !words.length) return "";
    const tb = table ? String(table).replace(/^table\s*/i, "T").replace(/\s+/g, "").toUpperCase() : "";
    const hits = STREAMS.filter((s) => words.every((w) => s.tag.toLowerCase().includes(w)) && Date.parse(s.start) <= t && t < Date.parse(s.end));
    const s = (tb && hits.find((x) => x.table && x.table.toUpperCase() === tb)) || (hits.length === 1 && (!tb || !hits[0].table) ? hits[0] : null);
    if (!s) return "";
    const off = Math.max(0, Math.round((t - Date.parse(s.start)) / 1000) - 20);   // a few seconds early, so the first serve isn't missed
    return `https://www.youtube.com/watch?v=${encodeURIComponent(s.id)}&t=${off}s`;
  }
  function replays() {
    if (window.ElevenReplay) { window.ElevenReplay.attach(document); return; }   // matchpop.js: the same rule, with real start times
    const rows = document.querySelectorAll("[data-start]:not([data-rp])");
    if (!rows.length) return;
    loadStreams().then(() => rows.forEach((el) => {
      el.dataset.rp = "1";
      const u = replayUrl(el.dataset.start, el.dataset.table);
      const at = u && el.querySelector(".mc-label, .lv-meta > span:last-child");
      if (at) at.insertAdjacentHTML("beforeend", ` <a class="rp-watch" href="${esc(u)}" target="_blank" rel="noopener">Replay</a>`);
    }));
  }

  // The match centre's rows (data-key = the two players' names): live scores and fresh results go straight in
  const rowKey = (m) => m.sides.map((x) => String(x.name).trim().toLowerCase()).sort().join("|");
  function overlay(d, id) {
    const rows = {};
    document.querySelectorAll(".mc-row[data-key]").forEach((r) => (rows[r.dataset.key] = r));
    for (const m of (d.results || []).concat(d.live || [])) {
      const r = rows[rowKey(m)];
      if (!r) continue;
      const live = m.status === "live";
      // the row lists players in its own order; line the score up with it
      const names = [...r.querySelectorAll(".mc-p .nm")].map((x) => x.textContent.trim().toLowerCase());
      const flip = names.length === 2 && names[0] === String(m.sides[1].name).trim().toLowerCase();
      const sc = flip ? [m.score[1], m.score[0]] : m.score;
      const gs = m.games.map((g) => (flip ? [g[1], g[0]] : g));
      const won = live ? -1 : (sc[0] > sc[1] ? 0 : 1);
      r.classList.toggle("is-live", live);
      r.classList.toggle("done", !live);
      if (!live && m.start) { r.dataset.start = m.start; r.dataset.end = m.end || ""; r.dataset.table = m.table || ""; }
      r.querySelector(".mc-time time").textContent = live ? "Live" : "Result";
      r.querySelectorAll(".mc-p").forEach((p, i) => p.classList.toggle("won", won === i));
      r.querySelector(".mc-sets").innerHTML = sc.map((v, i) => `<b class="${won === i ? "won" : ""}">${v}</b>`).join("");
      r.querySelector(".mc-games").innerHTML = gs.map((g, k) => {
        const cur = live && k === gs.length - 1;
        return `<span class="${cur ? "cur" : ""}"><i class="${!cur && g[0] > g[1] ? "w" : ""}">${g[0]}</i><i class="${!cur && g[1] > g[0] ? "w" : ""}">${g[1]}</i></span>`;
      }).join("");
      if (m.team) {   // its matches, in the list under the row (lined up with the row's order of countries)
        const wrap = r.nextElementSibling;
        if (wrap && wrap.classList.contains("mc-rubs-wrap")) {
          const rubs = (m.rubbers || []).map((x) => (flip ? { ...x, sides: [x.sides[1], x.sides[0]], score: [x.score[1], x.score[0]], games: x.games.map((g) => [g[1], g[0]]) } : x));
          const list = wrap.querySelector(".mc-rub-list"), sum = wrap.querySelector("summary");
          if (list && rubs.length) {
            list.innerHTML = rubs.map((x) => rubberLine(x, id)).join("");
            if (sum) sum.textContent = `${rubs.length} match${rubs.length === 1 ? "" : "es"}, point by point`;
            if (live) wrap.querySelector("details").open = true;
          }
        }
        continue;
      }
      if (m.code && !r.dataset.match) { r.dataset.match = `${id}|${m.code}`; r.tabIndex = 0; r.setAttribute("role", "button"); }
      else if (m.code) r.dataset.match = `${id}|${m.code}`;
    }
  }

  async function get(id, all) {
    const r = await fetch(`/api/live?event=${encodeURIComponent(id)}${all ? "&all=1" : ""}`, { cache: "no-store" });
    if (!r.ok) throw new Error(r.status);
    return r.json();
  }

  // Event pages
  document.querySelectorAll("[data-wtt-live]").forEach((el) => {
    const id = el.dataset.wttLive;
    const now = el.querySelector(".lv-now"), done = el.querySelector(".lv-done"), note = el.querySelector(".lv-note");
    async function tick() {
      if (document.hidden) return;
      try {
        const d = await get(id, !!document.querySelector(".mc"));
        now.innerHTML = d.live.length ? d.live.map((m) => card(m, id)).join("") : '<p class="lv-empty">No match in play right now. Scores appear here as soon as the next one starts.</p>';
        if (done) done.innerHTML = d.results.slice(0, 12).map((m) => card(m, id)).join("");
        overlay(d, id);
        if (window.ElevenReplay) window.ElevenReplay.note(d);
        replays();
        if (window.ElevenFixtures) window.ElevenFixtures.paint(id, d);   // expected start times when the table is running late
        const lt = document.querySelector(`[data-lt="${id}"]`);
        if (lt && window.ElevenText) window.ElevenText.render(lt, id, d);
        note.textContent = `Updated ${time(d.updated)}. Live data from World Table Tennis.`;
        el.hidden = done ? !(d.live.length || d.results.length) : !d.live.length;   // "Live now" only while a match is on
        document.querySelectorAll("[data-live-link]").forEach((a) => (a.hidden = el.hidden));   // the "Live" jump link follows the section
      } catch (e) {
        note.textContent = "Live scores are unavailable at the moment. They will return automatically.";
      }
    }
    tick();
    setInterval(tick, 15000);
    document.addEventListener("visibilitychange", tick);
  });

  // Event pages without live scores (finished events): fill in the match centre once, so every played match
  // has its result and opens point by point
  if (!document.querySelector("[data-wtt-live]")) document.querySelectorAll(".mc[data-wtt]").forEach((el) => get(el.dataset.wtt, true).then((d) => { overlay(d, el.dataset.wtt); if (window.ElevenReplay) window.ElevenReplay.note(d); replays(); }).catch(() => {}));

  document.querySelectorAll("[data-stream-q]").forEach((el) => { if (window.ElevenStream && !el.closest(".onnow") && !el.hasAttribute("data-stream-auto")) window.ElevenStream(el); });

  // Scores strip: matches in play lead the strip, linking to the event page
  window.ElevenLive = { get, card };
})();
