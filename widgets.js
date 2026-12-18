// Shared panels used on every page: the scores strip, world rankings and "Coming up".
// Each renders only if its container exists on the page.
// Live stream player: WTT's YouTube broadcast for an event, or the latest session to watch back
window.ElevenStream = function (el) {
  const q = el.dataset.streamQ || "", src = el.dataset.streamSrc || "", teams = el.dataset.streamTeams || "", link = el.dataset.link || "";
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  // "LIVE! | Infinity Arena I WTT Champions Montpellier 2026 | Session 1" -> "Session 1"
  const part = (t) => {
    const kd = /(\d+)일차/.exec(t);   // KTTA TV titles: "[LIVE] 2일차 3T ..." is day 2
    if (kd) return "Day " + kd[1];
    const bits = String(t).split("|").map((x) => x.trim()).filter((x) => /session|day|final/i.test(x)).map((x) => x.replace(/^DAY (\d+)$/, "Day $1"));
    const ss = /\bSS(\d)\b/.exec(t);   // fan streams end "... SS1" for the morning session
    if (ss) bits.push("session " + ss[1]);
    return bits.join(", ") || "Full session";
  };
  const hide = () => { el.hidden = true; el.innerHTML = ""; };
  // "Thu 01:00 GMT": when a scheduled stream starts, in the reader's own time zone ("today" when it is today)
  const startsAt = (iso) => {
    const d = new Date(iso), same = d.toDateString() === new Date().toDateString();
    const t = d.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", timeZoneName: "short" });
    return `${same ? "today" : d.toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short" })}, ${t}`;
  };
  let tables = [];
  function draw(s, i) {
    const live = s.status === "live", soon = s.status === "upcoming", v = tables[i] || s;
    const head = live ? '<span class="st-badge"><span class="live-dot"></span>Live</span>Watch live' : soon ? "Coming up on the stream" : "Catch up on the action";
    const thumb = `https://i.ytimg.com/vi/${esc(v.id)}/${live ? "hqdefault_live" : "hqdefault"}.jpg`;
    // one button per stream on at once: tables at a tournament, ties at a club competition
    const tabName = (t, j) => (t.table ? `Table ${t.table}` : t.label || `Match ${j + 1}`);
    const tabs = tables.length > 1 ? `<span class="st-tables">${tables.map((t, j) => `<button type="button" class="st-tab${j === i ? " on" : ""}" data-i="${j}">${esc(tabName(t, j))}</button>`).join("")}</span>` : "";
    const what = v.label ? `${v.label}${v.comp ? " · " + v.comp : ""}` : part(v.title);
    el.innerHTML = `<div class="stream${live ? " is-live" : ""}">
      <button type="button" class="st-play" data-yt="${esc(v.id)}" aria-label="Play: ${esc(v.title)}"><img src="${thumb}" alt="" loading="lazy"><span class="yt-play" aria-hidden="true"></span></button>
      <div class="st-cap"><b>${head}</b><span>${esc(what)}${soon && s.start ? ` · <b class="st-start">Starts ${esc(startsAt(s.start))}</b>` : soon && v.scheduled && !src ? ` · ${esc(v.scheduled)}` : ""}</span>${tabs}
      <a href="https://www.youtube.com/watch?v=${esc(v.id)}" target="_blank" rel="noopener">${esc(s.channel || "World Table Tennis")} on YouTube</a></div></div>`;
    el.dataset.state = JSON.stringify(s);
    el.hidden = false;
  }
  async function tick() {
    if (document.hidden || el.querySelector("iframe")) return;
    let s;
    try { s = await fetch(`/api/stream?q=${encodeURIComponent(q)}${src ? "&src=" + encodeURIComponent(src) : ""}${teams ? "&teams=" + encodeURIComponent(teams) : ""}`).then((r) => r.json()); } catch (e) { return; }
    if (!s || !s.id || s.status === "none") { hide(); return; }
    // streams from a channel other than WTT's or the ITTF's show only while live or about to start
    if (src && s.status === "replay") { hide(); return; }
    tables = [s, ...(s.more || [])];
    draw(s, 0);
  }
  el.addEventListener("click", (ev) => {
    const t = ev.target.closest(".st-tab");
    if (t) { draw(JSON.parse(el.dataset.state), +t.dataset.i); return; }
    const b = ev.target.closest(".st-play");
    if (!b) return;
    const f = document.createElement("iframe");
    f.src = "https://www.youtube-nocookie.com/embed/" + b.dataset.yt + "?autoplay=1&rel=0&enablejsapi=1&origin=" + encodeURIComponent(location.origin);
    f.title = b.getAttribute("aria-label");
    f.allow = "accelerometer; autoplay; encrypted-media; gyroscope; picture-in-picture; web-share";
    f.allowFullscreen = true;
    if (src) {
      // if YouTube refuses to play it here (blocked from embedding, taken down), take the player off the page
      f.addEventListener("load", () => { try { f.contentWindow.postMessage(JSON.stringify({ event: "listening", id: 1 }), "*"); } catch (e) {} });
      const onMsg = (m) => {
        if (m.source !== f.contentWindow) return;
        let d; try { d = typeof m.data === "string" ? JSON.parse(m.data) : m.data; } catch (e) { return; }
        if (d && d.event === "onError") { window.removeEventListener("message", onMsg); hide(); }
      };
      window.addEventListener("message", onMsg);
    }
    b.replaceWith(f);
  });
  tick();
  setInterval(tick, 60000);
};

// Club competition pages carry their stream players as [data-stream-auto] (live.js starts the event-page ones)
(function () {
  const go = () => document.querySelectorAll("[data-stream-auto]").forEach((el) => window.ElevenStream(el));
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", go); else go();
})();

(async function () {
  const $ = (id) => document.getElementById(id);
  if (!$("ticker") && !$("rankings") && !$("events") && !document.querySelector("[data-ad]")) return;
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const day = (iso) => new Date(iso + "T12:00:00");
  const fmt = (iso, o = { day: "numeric", month: "short" }) => day(iso).toLocaleDateString("en-GB", o);
  const today = new Date().toISOString().slice(0, 10);
  const FLAGS = {"CHN": "cn", "TPE": "tw", "RUS": "ru", "JPN": "jp", "KOR": "kr", "PRK": "kp", "HKG": "hk", "MAC": "mo", "SGP": "sg", "IND": "in", "IRI": "ir", "KAZ": "kz", "UZB": "uz", "THA": "th", "MAS": "my", "INA": "id", "VIE": "vn", "PHI": "ph", "QAT": "qa", "KSA": "sa", "UAE": "ae", "BRN": "bh", "EGY": "eg", "NGR": "ng", "ALG": "dz", "TUN": "tn", "MAR": "ma", "RSA": "za", "FRA": "fr", "GER": "de", "SWE": "se", "DEN": "dk", "NOR": "no", "FIN": "fi", "ENG": "gb-eng", "SCO": "gb-sct", "WAL": "gb-wls", "GBR": "gb", "IRL": "ie", "POR": "pt", "ESP": "es", "ITA": "it", "AUT": "at", "SUI": "ch", "BEL": "be", "NED": "nl", "LUX": "lu", "POL": "pl", "CZE": "cz", "SVK": "sk", "SLO": "si", "CRO": "hr", "SRB": "rs", "BIH": "ba", "MNE": "me", "MKD": "mk", "GRE": "gr", "TUR": "tr", "ROU": "ro", "HUN": "hu", "BUL": "bg", "UKR": "ua", "MDA": "md", "LTU": "lt", "LAT": "lv", "EST": "ee", "ISR": "il", "BRA": "br", "ARG": "ar", "CHI": "cl", "PER": "pe", "COL": "co", "VEN": "ve", "ECU": "ec", "URU": "uy", "PAR": "py", "MEX": "mx", "CUB": "cu", "DOM": "do", "PUR": "pr", "GUA": "gt", "CAN": "ca", "USA": "us", "AUS": "au", "NZL": "nz", "FIJ": "fj", "ANG": "ao", "ANT": "ag", "BEN": "bj", "BLR": "by", "CIV": "ci", "CMR": "cm", "COD": "cd", "CGO": "cg", "CRC": "cr", "GHA": "gh", "GUI": "gn", "MAD": "mg", "MLT": "mt", "MON": "mc", "MRI": "mu", "NCL": "nc", "NRU": "nr", "PNG": "pg", "PYF": "pf", "TAH": "pf", "SEN": "sn", "SLE": "sl", "SYR": "sy", "TOG": "tg", "TTO": "tt", "ARM": "am", "AZE": "az", "GEO": "ge", "BAN": "bd", "PAK": "pk", "SRI": "lk", "NEP": "np", "KUW": "kw", "IRQ": "iq", "JOR": "jo", "LBN": "lb", "OMA": "om", "YEM": "ye", "KGZ": "kg", "TJK": "tj", "TKM": "tm", "MGL": "mn", "CAM": "kh", "LAO": "la", "MYA": "mm", "BRU": "bn", "MDV": "mv", "ISL": "is", "CYP": "cy", "ALB": "al", "KOS": "xk", "AND": "ad", "SMR": "sm", "LIE": "li", "GIB": "gi", "JEY": "je", "GGY": "gg", "IMN": "im", "FRO": "fo", "KEN": "ke", "UGA": "ug", "TAN": "tz", "ZAM": "zm", "ZIM": "zw", "ETH": "et", "SUD": "sd", "LBA": "ly", "BOT": "bw", "NAM": "na", "MOZ": "mz", "GAB": "ga", "CAF": "cf", "CHA": "td", "NIG": "ne", "MLI": "ml", "BUR": "bf", "GAM": "gm", "LBR": "lr", "SEY": "sc", "RWA": "rw", "BDI": "bi", "DJI": "dj", "SOM": "so", "ERI": "er", "MTN": "mr", "CPV": "cv", "STP": "st", "GEQ": "gq", "COM": "km", "LES": "ls", "SWZ": "sz", "MAW": "mw", "BOL": "bo", "PAN": "pa", "HON": "hn", "ESA": "sv", "NCA": "ni", "JAM": "jm", "BAR": "bb", "HAI": "ht", "GUY": "gy", "SUR": "sr", "BAH": "bs", "CAY": "ky", "BER": "bm", "ARU": "aw", "GRN": "gd", "LCA": "lc", "VIN": "vc", "SKN": "kn", "DMA": "dm", "ISV": "vi", "IVB": "vg", "SAM": "ws", "TGA": "to", "VAN": "vu", "SOL": "sb", "GUM": "gu", "COK": "ck", "ASA": "as", "KIR": "ki", "TUV": "tv", "PLW": "pw", "FSM": "fm", "MHL": "mh", "TLS": "tl", "BHU": "bt", "AFG": "af", "PLE": "ps"};
  const flag = (c) => (FLAGS[(c || "").toUpperCase()] ? `<span class="fi fi-${FLAGS[c.toUpperCase()]}" aria-hidden="true"></span>` : "");
  // "Tomokazu Harimoto (JPN)" -> name with a flag before it
  const withFlag = (s) => { const m = /^(.*?)\s*\(([A-Z]{3})\)$/.exec(s || ""); return m ? `${flag(m[2])}${esc(m[1])}` : esc(s); };

  let news = {}, sched = {};
  try { news = await fetch("/data/news-lite.json", { cache: "no-cache" }).then((r) => r.json()); } catch (e) {}
  // The newest scores, straight from GitHub: the update runs push them there minutes after a match, while the
  // site deploy takes 20 to 40 minutes. Falls back to the copy in news-lite.json if GitHub is slow or unreachable.
  const freshResults = async () => {
    try {
      const ctl = new AbortController(); const t = setTimeout(() => ctl.abort(), 4000);
      const j = await fetch("https://raw.githubusercontent.com/morti31/tt-news/main/data/results-live.json", { cache: "no-cache", signal: ctl.signal }).then((r) => (r.ok ? r.json() : null));
      clearTimeout(t);
      return j && Array.isArray(j.results) ? j.results : null;
    } catch (e) { return null; }
  };
  { const fr = await freshResults(); if (fr) news.results = fr; }
  try { sched = await fetch("/data/schedule.json", { cache: "no-cache" }).then((r) => r.json()); } catch (e) {}
  const events = sched.events || news.events || [];
  let hubs = {};
  { try { hubs = await fetch("/data/event-index.json", { cache: "no-cache" }).then((r) => (r.ok ? r.json() : {})); } catch (e) {} }

  // Scores strip, led by anything on now with a link to live scores
  if ($("ticker")) {
    const over = (id) => !!(hubs[id] && hubs[id].champions && hubs[id].champions.length);   // every final played
    // Club competitions on now link to their league page on Eleven; WTT events without a page link to WTT
    const LEAGUE_PAGE = [[/Champions League/i, "champions-league"], [/Super League/i, "super-league"], [/T\.? ?League/i, "t-league"], [/TTBL|Bundesliga/i, "bundesliga"],
      [/Pro A\b/i, "pro-a"], [/British (?:Clubs? )?League/i, "british-league"], [/MLTT|Major League/i, "mltt"], [/\bUTT\b|Ultimate Table Tennis/i, "utt"]];
    const leaguePage = (e) => { if (hubs[e.id] || !/club|league/i.test(`${e.series} ${e.type}`)) return null; const m = LEAGUE_PAGE.find(([rx]) => rx.test(e.name)); return m ? `/clubs/${m[1]}` : null; };
    // Where an "On now" card goes, best first: Eleven's event page, Eleven's league page, Eleven's latest story on the
    // event, then (WTT events only) WTT's live scores, else Eleven's schedule. Never WTT for events WTT doesn't run.
    const core = (n) => n.split(", ")[0].replace(/^ETTU /, "").replace(/\s+(Men|Women|Mixed)$/i, "").toLowerCase();
    const storyFor = (e) => {
      const key = core(e.name), from = e.start + "T00:00:00Z";
      return (news.stories || []).filter((s) => (s.published || s.date || "") >= from.slice(0, 10) && `${s.headline} ${s.summary || ""}`.toLowerCase().includes(key))
        .sort((a, b) => (b.published || b.date).localeCompare(a.published || a.date))[0];
    };
    const target = (e) => {
      if (hubs[e.id]) return { url: hubs[e.id].url, sub: hubs[e.id].group === "National" ? "Results, groups and format" : "Draw, results and schedule" };
      const lp = leaguePage(e);
      if (lp) return { url: lp, sub: "Fixtures and results" };
      const st = storyFor(e);
      if (st) return { url: `/news/${st.id}`, sub: "Latest report" };
      if (e.series === "WTT") return { url: news.live_results_url || "https://www.worldtabletennis.com/", sub: "Live scores on WTT", ext: true };
      return { url: "/schedule", sub: [e.city, e.country].filter(Boolean).join(", ") || "On the schedule" };
    };
    const cards = events.filter((e) => e.start <= today && e.end >= today && !over(e.id)).map((e) => {
      const t = target(e);
      // A long name is split so the card keeps the strip's width: "ETTU Champions League Women, Stage 2 Round 1"
      // shows as "Champions League Women" with the stage on the line below
      const [head, ...rest] = e.name.split(", ");
      const title = head.replace(/^ETTU /, ""), stage = rest.join(", ");
      const sub = t.sub === "Latest report" || !stage ? t.sub : stage;
      return `<a class="score-card live-card" data-url="${esc(t.url)}" href="${esc(t.url)}"${t.ext ? ' target="_blank" rel="noopener"' : ""}>
        <span class="ev"><span class="live-dot"></span>On now</span>
        <span class="row won"><span>${esc(title)}</span></span>
        <span class="row"><span>${esc(sub)}</span></span></a>`;
    });
    (news.results || []).forEach((r) => r.matches.forEach((m) => {
      const sc = /^(\d+)-(\d+)$/.exec(m.score || "");
      if (!sc || !m.loser) return;
      // A match inside a team tie carries "tie" ("Henan 3-0 Anhui, match 1"), shown in place of the event name
      const own = /eleventabletennis\.com|^\//.test(r.url || "");
      cards.push(`<a class="score-card${m.tie ? " rubber-card" : ""}" href="${esc(r.url)}"${own ? "" : ' target="_blank" rel="noopener"'}>
        <span class="ev" title="${esc(r.event)}">${esc(m.round)}</span><span class="where">${esc(m.tie || r.event)}</span>
        <span class="row won"><span>${withFlag(m.winner)}</span><b>${sc[1]}</b></span>
        <span class="row"><span>${withFlag(m.loser)}</span><b>${sc[2]}</b></span></a>`);
    }));
    // Club leagues: results of the last two days and the next fixtures (data/club-strip.json, built from data/clubs).
    // Cards sit after the WTT cards; each links to the league's page.
    const clubCards = [];
    try {
      const rows = await fetch("/data/club-strip.json", { cache: "no-cache" }).then((r) => (r.ok ? r.json() : []));
      const nowMs = Date.now();
      const stamp = (r) => new Date(r.when).getTime();
      const when = (r) => r.day ? fmt(r.when.slice(0, 10), { weekday: "short", day: "numeric", month: "short" })
        : new Date(r.when).toLocaleString("en-GB", { weekday: "short", hour: "2-digit", minute: "2-digit" });
      const label = (r) => `${r.league}${r.comp && r.comp !== "Mixed" ? " " + r.comp.toLowerCase() : ""}`;
      const done = rows.filter((r) => r.score && stamp(r) <= nowMs + 36e5 && stamp(r) >= nowMs - 2 * 864e5).sort((a, b) => stamp(b) - stamp(a)).slice(0, 8);
      const next = rows.filter((r) => !r.score && (r.day ? r.when.slice(0, 10) >= today : stamp(r) >= nowMs - 3 * 36e5) && stamp(r) <= nowMs + 2 * 864e5).sort((a, b) => stamp(a) - stamp(b)).slice(0, 6);
      // League "On now" cards (Fixtures and results) appear only on days that league has a match; no separate "Next" fixture cards
      const playing = new Set(rows.filter((r) => r.when.slice(0, 10) === today).map((r) => r.lg));
      for (let k = cards.length - 1; k >= 0; k--) {
        const m = /class="score-card live-card" href="\/clubs\/([^".]+)(?:\.html)?"/.exec(cards[k]);
        if (m && !playing.has(m[1])) cards.splice(k, 1);
      }
      done.forEach((r) => {
        const hw = r.score[0] > r.score[1];
        clubCards.push(`<a class="score-card" href="/clubs/${esc(r.lg)}"><span class="ev" title="${esc(r.round)}">${esc(label(r))}</span><span class="where">${esc(r.round)}</span>
        <span class="row${hw ? " won" : ""}"><span>${esc(r.home)}</span><b>${r.score[0]}</b></span><span class="row${hw ? "" : " won"}"><span>${esc(r.away)}</span><b>${r.score[1]}</b></span><span class="done-at">${esc(new Date(r.when).toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short", ...(r.day ? { timeZone: "UTC" } : {}) }))}</span></a>`);
      });
      // Bundesliga ties about to start or in play: a card that clublive.js fills with the live score (hidden until there is one)
      rows.filter((r) => r.lg === "bundesliga" && !r.score && !r.day && stamp(r) - 6e5 <= nowMs && nowMs <= stamp(r) + 5 * 36e5).forEach((r) => {
        clubCards.unshift(`<a class="score-card" hidden data-cl="${esc(r.when)}" data-home="${esc(r.home)}" href="/clubs/bundesliga"><span class="ev">Bundesliga</span><span class="where">${esc(r.round)}</span>
        <span class="row"><span>${esc(r.home)}</span><b>0</b></span><span class="row"><span>${esc(r.away)}</span><b>0</b></span></a>`);
      });
    } catch (e) {}
    // Club cards come straight after the "On now" cards, ahead of older stored results
    const firstOld = cards.findIndex((c) => !c.includes("live-card"));
    cards.splice(firstOld < 0 ? cards.length : firstOld, 0, ...clubCards);
    $("ticker").innerHTML = cards.join("");
    if (!cards.length) $("ticker").closest(".ticker").hidden = true;

    // Slim scrolling: hidden scrollbar, fade at the edges, arrow buttons on desktop
    const strip = $("ticker"), shell = strip.closest(".ticker");
    shell.classList.add("has-arrows");
    shell.insertAdjacentHTML("beforeend", '<button class="tk-arrow prev" aria-label="Earlier scores" hidden>&#8249;</button><button class="tk-arrow next" aria-label="More scores">&#8250;</button>');
    const prev = shell.querySelector(".prev"), next = shell.querySelector(".next");
    const edges = () => {
      prev.hidden = strip.scrollLeft < 8;
      next.hidden = strip.scrollLeft + strip.clientWidth >= strip.scrollWidth - 8;
      shell.classList.toggle("at-start", prev.hidden);
      shell.classList.toggle("at-end", next.hidden);
    };
    prev.addEventListener("click", () => strip.scrollBy({ left: -strip.clientWidth * 0.8, behavior: "smooth" }));
    next.addEventListener("click", () => strip.scrollBy({ left: strip.clientWidth * 0.8, behavior: "smooth" }));
    strip.addEventListener("scroll", edges, { passive: true });
    window.addEventListener("resize", edges);
    new MutationObserver(edges).observe(strip, { childList: true });
    edges();

    // Events WTT doesn't run, streamed by another channel ("stream_src" on the hub): a "Watch live" card leads the
    // strip while a stream is live and playable, and goes when it ends
    const streamHubs = events.filter((e) => e.start <= today && e.end >= today && hubs[e.id] && hubs[e.id].stream_src && !hubs[e.id].wtt).map((e) => [e.id, hubs[e.id]]);
    // the Champions League on days with ties: ETTU's own YouTube streams
    try {
      const cl = await fetch("/data/club-strip.json", { cache: "no-cache" }).then((r) => (r.ok ? r.json() : []));
      const near = (r) => Math.abs(new Date(r.when).getTime() - Date.now()) < 864e5;
      if (cl.some((r) => r.lg === "champions-league" && near(r)))
        streamHubs.push(["champions-league", { url: "/clubs/champions-league", name: "Champions League", stream_q: "Champions League", stream_src: "ettu", group: "Club", sub: "Results, fixtures and tables", unit: "ties" }]);
    } catch (e) {}
    if (streamHubs.length) {
      const watchCards = async () => {
        if (document.hidden) return;
        for (const [id, hub] of streamHubs) {
          let st = null;
          try { st = await fetch(`/api/stream?q=${encodeURIComponent(hub.stream_q || hub.city)}&src=${encodeURIComponent(hub.stream_src)}`).then((r) => r.json()); } catch (e) { continue; }
          const old = document.getElementById("wc-" + id);
          // while the Watch live card shows, it stands in for the event's own "On now" card
          const onCard = [...$("ticker").querySelectorAll(".live-card")].find((c) => c.dataset.url === hub.url || (c.getAttribute("href") || "").replace(/\.html$/, "") === hub.url);
          if (!st || st.status !== "live") { if (old) old.remove(); if (onCard) onCard.hidden = false; continue; }
          if (onCard) onCard.hidden = true;
          if (old) continue;
          const n = 1 + (st.more || []).length;
          $("ticker").insertAdjacentHTML("afterbegin", `<div class="score-card watch-card" id="wc-${esc(id)}"><a class="wc-stream" href="${esc(hub.url)}#watch-live"><span class="ev"><span class="live-dot"></span>Watch live</span><span class="where">${esc(hub.name)}</span><span class="row won"><span>${n > 1 ? `${n} ${hub.unit || "tables"} live` : "Live stream"}</span><b>▶</b></span></a><a class="wc-sub" href="${esc(hub.url)}">${hub.sub || (hub.group === "National" ? "Results, groups and format" : "Draw, results and schedule")}</a></div>`);
          $("ticker").closest(".ticker").hidden = false;
          $("ticker").scrollLeft = 0;
        }
      };
      watchCards();
      setTimeout(watchCards, 4000); setTimeout(watchCards, 12000);   // the strip is rebuilt as its other feeds arrive
      setInterval(watchCards, 60000);
    }

    // Matches in play (and the latest finished ones) from WTT, for events with an Eleven event page
    // An event stays here for three days after it ends, so its finals open point by point too
    const since = new Date(Date.now() - 3 * 864e5).toISOString().slice(0, 10);
    const liveHubs = events.filter((e) => e.start <= today && e.end >= since && hubs[e.id] && hubs[e.id].wtt).map((e) => hubs[e.id])
      .sort((a, b) => ((a.champions || []).length ? 1 : 0) - ((b.champions || []).length ? 1 : 0) || b.start.localeCompare(a.start));   // events in progress first
    // Those events' stored results (which link out to WTT) give way to WTT's own cards
    if (liveHubs.length) {
      const names = new Set(liveHubs.map((h) => h.name));
      cards.splice(0, cards.length, ...cards.filter((c) => ![...names].some((n) => c.includes(`title="${esc(n)}"`))));
      $("ticker").innerHTML = cards.join("");
    }
    if (liveHubs.length) {
      // "Women's singles, round of 32" -> "Women's singles R32", so the label fits the card
      const short = (l) => String(l).replace(/, (?:round of|last) (\d+)/i, " R$1").replace(/, quarter-?finals?/i, " QF").replace(/, semi-?finals?/i, " SF").replace(/, final$/i, " final");
      const wr = (s) => (s && s.rank ? `<span class="wr" title="World No ${s.rank}">${s.rank}</span>` : "");
      // "Thu 12 Nov, 11:10": the date and the time the match finished, in the reader's time zone
      const doneAt = (iso) => { const d = new Date(iso); return `${d.toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short" })}, ${d.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" })}`; };
      const mcard = (m, hub) => {
        const live = m.status === "live", g = m.games[m.games.length - 1] || [0, 0];
        const won = live ? -1 : (m.score[0] > m.score[1] ? 0 : 1);
        const side = (i) => `<span class="row${won === i ? " won" : ""}"><span>${flag(m.sides[i].nat)}${esc(m.sides[i].name)}${wr(m.sides[i])}</span><b>${m.score[i]}${live ? `<i class="pts">${g[i]}</i>` : ""}</b></span>`;
        return `<a class="score-card${live ? " is-live" : ""}" href="${esc(hub.url)}#live" data-match="${esc(hub.wtt)}|${esc(m.code)}"><span class="ev">${live ? '<span class="live-dot"></span>' : ""}${esc(short(m.label))}</span><span class="where">${esc(hub.name)}</span>${side(0)}${side(1)}${!live && m.end ? `<span class="done-at">${esc(doneAt(m.end))}</span>` : ""}</a>`;
      };
      const refresh = async () => {
        if (document.hidden) return;
        // Per event: live matches, the next two fixtures, the last two results, then (from the
        // quarter-finals) every semi-final and final, then older results
        let extra = [];
        for (const hub of liveHubs) {
          try {
            const d = await fetch(`/api/live?event=${encodeURIComponent(hub.wtt)}`, { cache: "no-cache" }).then((r) => r.json());
            const F = window.ElevenFixtures;
            const fx = F ? await F.get(hub, d).catch(() => ({ next: [], knock: [] })) : { next: [], knock: [] };
            const res = (d.results || []).slice(0, 10).map((m) => mcard(m, hub));
            extra = extra.concat((d.live || []).map((m) => mcard(m, hub)), fx.next.map((x) => F.card(x, hub, { prefix: "Next · ", where: true })), res.slice(0, 2),
              ...fx.knock.map((k) => k.items.map((x) => F.card(x, hub, { where: true }))), res.slice(2));
          } catch (e) {}
        }
        if (!extra.length) return;
        let on = cards.filter((c) => c.includes("live-card"));
        const watched = new Set();
        for (const hub of liveHubs) {
          try {
            const st = await fetch(`/api/stream?q=${encodeURIComponent(hub.stream_q || hub.city)}`).then((r) => r.json());
            if (st.status === "live" && !(hub.champions && hub.champions.length)) {
              watched.add(hub.url);
              on.unshift(`<div class="score-card watch-card"><a class="wc-stream" href="${esc(hub.url)}#stream"><span class="ev"><span class="live-dot"></span>Watch live</span><span class="where">${esc(hub.name)}</span><span class="row won"><span>Stream from the arena</span><b>▶</b></span></a><a class="wc-sub" href="${esc(hub.url)}">Draw, results and schedule</a></div>`);
            }
          } catch (e) {}
        }
        // An event with a live stream gets no separate "On now" card: its Watch live card links to the draw, results and schedule
        on = on.filter((c) => !c.includes("live-card") || ![...watched].some((u) => c.includes(`data-url="${esc(u)}"`)));
        const html = on.concat(extra, cards.filter((c) => !c.includes("live-card"))).join("");
        if ($("ticker").dataset.h !== html) { $("ticker").dataset.h = html; $("ticker").innerHTML = html; }   // no redraw when unchanged
        $("ticker").closest(".ticker").hidden = !html;
      };
      refresh();
      setInterval(refresh, 30000);
      document.addEventListener("onnow-placed", refresh);
    }
  }

  // World rankings: leader card, then points with a bar against the No. 1
  if ($("rankings") && news.rankings) {
    const f = (n) => Number(n || 0).toLocaleString("en-GB");
    const move = (p, i) => {
      if (!p.prev) return "";
      const d = p.prev - (i + 1);
      if (d > 0) return `<span class="mv up" title="Up ${d}">▲${d}</span>`;
      if (d < 0) return `<span class="mv down" title="Down ${-d}">▼${-d}</span>`;
      return "";
    };
    let prof = {};
    const nm = (p) => prof[p.name] ? `<a href="${prof[p.name].replace(/\.html$/, "")}">${esc(p.name)}</a>` : esc(p.name);
    const ranks = (g) => {
      const list = news.rankings[g] || [];
      if (!list.length) return;
      const top = list[0], max = top.points || 1;
      const lead = $("rank-lead");
      if (lead) lead.innerHTML = `<div class="rl"><span class="rl-label">${g === "men" ? "Men's" : "Women's"} world No. 1</span><span class="rl-name">${flag(top.nat)}${nm(top)}</span></div>
        <div class="rl-score"><b class="rl-pts">${f(top.points)}</b><span>points</span></div>`;
      $("rankings").innerHTML = list.slice(lead ? 1 : 0).map((p, k) => {
        const i = k + (lead ? 1 : 0);
        return `<li><span class="rk">${i + 1}</span><span class="who"><span class="nm">${nm(p)}</span><span class="nt">${flag(p.nat)}${esc(p.nat)}${move(p, i)}</span></span>
          <span class="pts">${p.points ? f(p.points) : ""}</span>
          ${p.points ? `<span class="bar"><i style="width:${Math.round(p.points / max * 100)}%"></i></span>` : ""}</li>`;
      }).join("");
    };
    if ($("rank-week")) $("rank-week").innerHTML = `${esc(news.rankings.week)}. <a href="/rankings">Full rankings</a>`;
    $("rank-toggle")?.addEventListener("click", (e) => {
      const b = e.target.closest("button");
      if (!b) return;
      document.querySelectorAll("#rank-toggle button").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
      ranks(b.dataset.g);
    });
    ranks("men");
    fetch("/data/profiles.json").then((r) => r.json()).then((d) => {
      prof = d || {};
      const on = document.querySelector('#rank-toggle button[aria-pressed="true"]');
      ranks(on ? on.dataset.g : "men");
    }).catch(() => {});
  }

  // Coming up
  if ($("events")) {
    const n = Number($("events").dataset.count || 7);
    const upcoming = events.filter((e) => e.end >= today).sort((a, b) => a.start.localeCompare(b.start)).slice(0, n);
    // Every event with a page of its own links to it: an event page, else its club league's page
    const LEAGUES = [[/Champions League/i, "champions-league"], [/Super League/i, "super-league"], [/T\.? ?League/i, "t-league"], [/TTBL|Bundesliga/i, "bundesliga"],
      [/Pro A\b/i, "pro-a"], [/British (?:Clubs? )?League/i, "british-league"], [/MLTT|Major League/i, "mltt"], [/\bUTT\b|Ultimate Table Tennis/i, "utt"]];
    const pageOf = (e) => {
      if (hubs[e.id]) return hubs[e.id].url;
      const m = /club|league/i.test(`${e.series} ${e.type} ${e.name}`) && LEAGUES.find(([rx]) => rx.test(e.name));
      return m ? `/clubs/${m[1]}` : null;
    };
    $("events").innerHTML = upcoming.map((e) => {
      const now = e.start <= today;
      // "ETTU Champions League Women, Stage 2 Round 1": the competition as the name, the stage on the line below
      const [head, ...rest] = e.name.split(", ");
      const title = head.replace(/^ETTU /, ""), stage = rest.join(", ").replace(/^./, (c) => c.toUpperCase());
      const dates = now ? `<b class="on-now"><span class="live-dot"></span>On now</b> until ${fmt(e.end)}` : e.start === e.end ? fmt(e.start) : `${fmt(e.start)} to ${fmt(e.end)}`;
      const href = pageOf(e);
      return `<li class="${now ? "now" : ""}${href ? " linked" : ""}"><div class="cal"><b>${day(e.start).getDate()}</b><span>${fmt(e.start, { month: "short" })}</span></div>
        <div><span class="name">${href ? `<a class="stretch" href="${esc(href)}">${esc(title)}</a>` : esc(title)}</span>${stage ? `<span class="when stage">${esc(stage)}</span>` : ""}<span class="when">${dates}</span></div></li>`;
    }).join("");
  }

  // Advertising slots: fill from data/ads.json; empty slots are removed
  const slots = document.querySelectorAll("[data-ad]");
  if (slots.length) {
    let ads = {};
    try { ads = await fetch("/data/ads.json", { cache: "no-cache" }).then((r) => r.json()); } catch (e) {}
    slots.forEach((el) => {
      const code = ads[el.dataset.ad];
      if (code) {
        const range = document.createRange();
        el.innerHTML = '<span class="ad-label">Advertisement</span>';
        el.appendChild(range.createContextualFragment(code)); // runs any ad scripts
        el.classList.add("filled");
      } else {
        // No ad code yet: show nothing (no placeholder, no gap). Paste code into data/ads.json to bring a slot back.
        const wrap = el.closest(".ad-wrap");
        (wrap || el).remove();
      }
    });
  }
})();

// "3 hours ago" on timestamps marked data-ago (Top stories); the built text stays as the fallback.
(() => {
  const els = document.querySelectorAll("time[data-ago]");
  if (!els.length) return;
  const ago = (iso) => {
    const m = Math.round((Date.now() - new Date(iso)) / 60000);
    if (!(m >= 0)) return null;
    if (m < 1) return "Just now";
    if (m < 60) return `${m} minute${m === 1 ? "" : "s"} ago`;
    const h = Math.floor(m / 60);
    if (h < 24) return `${h} hour${h === 1 ? "" : "s"} ago`;
    const d = Math.floor(h / 24);
    return d < 7 ? `${d} day${d === 1 ? "" : "s"} ago` : null;
  };
  const run = () => els.forEach((t) => { const a = ago(t.getAttribute("datetime")); if (a) t.textContent = a; });
  run();
  setInterval(run, 60000);
})();
