(async function () {
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const day = (iso) => new Date(iso + "T12:00:00");
  const fmt = (iso, o = { day: "numeric", month: "short" }) => day(iso).toLocaleDateString("en-GB", o);
  const today = new Date().toISOString().slice(0, 10);

  let data;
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
  try {
    data = await fetch("data/news-lite.json", { cache: "no-cache" }).then((r) => r.json());
    { const fr = await freshResults(); if (fr) data.results = fr; }
    const opt = (u) => fetch(u, { cache: "no-cache" }).then((r) => (r.ok ? r.json() : {})).catch(() => ({}));
    const [sch, arts, hubs, top, feats, tagmap, leadInfo] = await Promise.all([opt("data/schedule.json"), opt("data/article-index.json"), opt("data/event-index.json"), opt("data/top-stories.json"), opt("data/features.json"), opt("data/tags.json"), opt("data/lead.json")]);
    data.lead = (leadInfo && leadInfo.lead) || null;   // the build's choice: "top" story unless a newer one overtakes it
    data.tags = tagmap || {};
    data.features = Array.isArray(feats) ? feats : [];
    data.top = Array.isArray(top) ? top : [];
    data.events = sch.events || [];
    data.articles = arts;
    data.hubs = hubs;
  } catch (e) {
    $("lead").innerHTML = "<p>The news didn't load. Refresh the page to try again.</p>";
    return;
  }
  const hubs = data.hubs, arts = data.articles, authors = data.authors || {};

  // ---- Story pieces
  const stamp = (s) => ((arts[s.id] || {}).published) || s.published;
  const when = (s) => {
    const p = stamp(s);
    if (!p) return fmt(s.date);
    const t = new Date(p);
    const txt = t.toISOString().slice(0, 10) === today ? t.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" })
      : t.toLocaleDateString("en-GB", { day: "numeric", month: "short" });
    return `<time datetime="${esc(p)}">${txt}</time>`;
  };
  const who = () => "Eleven Team";
  const url = (s) => (arts[s.id] && arts[s.id].url) || `/news/${s.id}`;
  const kicker = (s) => {
    const hub = s.event && hubs[s.event];
    const daily = s.day && ["Preview", "Review"].includes(s.kind) ? `Day ${s.day} ${s.kind.toLowerCase()}` : s.kind === "Update" ? "Quick update" : "";
    const text = [hub ? hub.name : (s.category === "Features" ? "Analysis" : s.category), daily].filter(Boolean).join(" · ");
    return `<span class="kicker" style="color:var(--${s.category}, var(--ink))">${esc(text)}</span>`;
  };

  const tagRow = (s, n) => {
    // Never two editions of one event ("WTT Champions Frankfurt 2026" and "... 2025"): the first one stands
    const base = (name) => name.replace(/\s+(19|20)\d\d$/, "").toLowerCase(), had = new Set();
    const t = (data.tags[s.id] || []).filter(([name]) => !had.has(base(name)) && had.add(base(name))).slice(0, n);
    return t.length ? `<ul class="tags" aria-label="Tags">${t.map(([name, href, type]) => `<li><a class="tg tg-${esc(type)}" href="${esc(href)}">${esc(name)}</a></li>`).join("")}</ul>` : "";
  };

  // Picture order: official video, then the event poster (once per page), then a photo, then an illustration
  let seen = new Set();
  function art(s, size) {
    const full = arts[s.id];
    if (full && full.video) {
      return `<div class="pic video-art"><img src="https://i.ytimg.com/vi/${esc(full.video)}/${size === "big" ? "maxresdefault" : "hqdefault"}.jpg" alt="" loading="lazy"
        onerror="this.onerror=null;this.src='https://i.ytimg.com/vi/${esc(full.video)}/hqdefault.jpg'"><span class="yt-play" aria-hidden="true"></span></div>`;
    }
    const hub = s.event && hubs[s.event];
    if (hub && hub.poster && !seen.has(s.event)) {
      seen.add(s.event);
      const ws = hub.poster_w ? `<source type="image/webp" srcset="${esc(hub.poster_w)} 640w${hub.poster_w2 ? `, ${esc(hub.poster_w2)} 1280w` : ""}" sizes="${size === "big" ? "(max-width: 700px) 100vw, 760px" : "(max-width: 700px) 100vw, 360px"}">` : "";
      return `<div class="pic poster"><picture>${ws}<img src="${esc(hub.poster)}" alt="${esc(hub.name)} ${esc(hub.year)} poster" loading="lazy"></picture></div>`;
    }
    const im = s.image;
    if (im && im.type === "photo") return `<div class="pic photo"><img src="${esc(im.url)}" alt="${esc(im.alt || "")}" loading="lazy"></div>`;
    if (im && im.type === "cartoon") return `<div class="pic cartoon" data-cartoon="${esc(im.src)}"></div>`;
    return "";
  }

  // ---- On now: the big event of the moment, in its own soft colour, with live scores
  // An event whose finals have all been played is over, even on its last day: it leaves "On now"
  const done = (h) => !!(h && h.champions && h.champions.length);
  const liveEvents = data.events.filter((e) => e.start <= today && e.end >= today && hubs[e.id] && !done(hubs[e.id]))
    .sort((a, b) => (b.prestige || 0) - (a.prestige || 0));
  const liveEvent = liveEvents[0];
  const onHub = liveEvent && hubs[liveEvent.id];
  // A second event on at the same time (a Feeder during a bigger event) gets its own panel, always low down the page
  const liveEvent2 = liveEvents.find((e) => hubs[e.id] !== onHub);
  const onHub2 = liveEvent2 && hubs[liveEvent2.id];
  // Events without the top players (Feeder and Contender: schedule prestige under 2) sit just above Analysis instead of at
  // the top of the page, and rise to the top at the quarter-finals. Star Contender (most have a world top-10 player
  // entered) and everything above lead from day one.
  const MAJOR = 2;
  const topNext = $("onnow").nextElementSibling;   // where the panel sits when it leads the page
  let lowPanel = false;
  function placeOnNow() {
    const el = $("onnow"), anchor = $("feat-row") && $("feat-row").closest("main");
    if (lowPanel && anchor) anchor.parentNode.insertBefore(el, anchor);
    else if (topNext) topNext.parentNode.insertBefore(el, topNext);
    const el2 = $("onnow2");
    if (el2 && anchor) anchor.parentNode.insertBefore(el2, anchor);   // the second event always sits low, after the main one
    document.body.classList.toggle("onnow-low", lowPanel && !$("onnow").hidden);
    window.__panelHigh = !lowPanel;
    document.dispatchEvent(new Event("onnow-placed"));   // the top strip switches between "panel carries the scores" and the usual cards
  }
  function moveUp() { if (!lowPanel) return; lowPanel = false; placeOnNow(); }
  function renderOnNow() {
    if (!onHub) return;
    if (onHub2) {
      const el2 = document.createElement("section");
      el2.id = "onnow2"; el2.className = "onnow onnow-second"; el2.setAttribute("aria-label", "Also on now");
      $("onnow").after(el2);
    }
    panel(onHub, liveEvent, $("onnow"), "onnow-live", true);
    if (onHub2) panel(onHub2, liveEvent2, $("onnow2"), "onnow2-live", false);
  }
  function panel(onHub, liveEvent, el, boxId, primary) {
    const s = day(onHub.start), n = Math.round((day(onHub.end) - s) / 864e5) + 1;
    const dnum = Math.round((day(today) - s) / 864e5) + 1;
    // Quarter-finals fall on the third day from the end of a six-day event, the second from the end of a shorter one
    if (primary) lowPanel = (liveEvent.prestige || 0) < MAJOR && dnum < (n <= 5 ? n - 1 : n - 2);
    placeOnNow();
    const days = Array.from({ length: n }, (_, i) => {
      const d = new Date(s.getTime() + i * 864e5), iso = d.toISOString().slice(0, 10);
      const cls = [iso === today ? "now" : "", i === n - 1 ? "fin" : ""].join(" ");
      return `<div class="${cls}"><span>${d.toLocaleDateString("en-GB", { weekday: "short" })}</span><b>${String(d.getDate()).padStart(2, "0")}</b></div>`;
    }).join("");
    el.style.cssText = `--tint:${onHub.tint};--tint-rule:${onHub.tint_rule};--tint-ink:${onHub.tint_ink};--tier:${onHub.colour}`;
    el.innerHTML = `<div class="wrap onnow-inner">
      <div class="onnow-title"><span class="lab"><span class="live-dot"></span>On now · ${esc(onHub.series)}</span>
        ${onHub.group === "National"   // a national championship: name the competition (the city alone doesn't say which country's)
          ? `<h2 class="long"><a href="${esc(onHub.url)}">${esc(onHub.name)}</a></h2>
        <span class="lab sub">${esc(onHub.city)} · Day ${dnum} of ${n}</span>`
          : `<h2><a href="${esc(onHub.url)}">${esc(onHub.city)}</a></h2>
        <span class="lab sub">Day ${dnum} of ${n}${onHub.venue ? ` · ${esc(onHub.venue)}` : ""}</span>`}
        <div class="days">${days}</div>
        <a class="onnow-link" href="${esc(onHub.url)}">${onHub.group === "National" ? "Results, groups and format" : "Draw, results and schedule"}</a></div>
      <div class="onnow-live"><div class="onnow-stream" data-stream-q="${esc(onHub.stream_q || onHub.city)}"${onHub.stream_src ? ` data-stream-src="${esc(onHub.stream_src)}"` : ""} hidden></div>
        <div id="${boxId}" class="onnow-box"><span class="lab">Live and latest</span><div class="lv-strip"><p class="lv-wait">Scores appear here when play starts.</p></div></div></div>
    </div>`;
    if (onHub.wtt) liveScores(onHub, $(boxId), primary);
    else hubResults(onHub, $(boxId));
    const st = el.querySelector(".onnow-stream");
    if (st && window.ElevenStream) window.ElevenStream(st);
  }
  // ---- Champions League: on days with ties, its own panel with ETTU's YouTube stream (one button per tie on at once) and
  // the day's ties. It sits low down the page, like a Feeder, until the Final 4 (semi-finals and final), when it leads the
  // page, unless a tournament already leads it (then it drops back down)
  async function renderCL() {
    let rows = [];
    try { rows = await fetch("/data/club-strip.json", { cache: "no-cache" }).then((r) => (r.ok ? r.json() : [])); } catch (e) { return; }
    const localDay = (r) => (r.day ? r.when.slice(0, 10) : new Date(new Date(r.when).getTime() - new Date().getTimezoneOffset() * 6e4).toISOString().slice(0, 10));
    const localToday = new Date(Date.now() - new Date().getTimezoneOffset() * 6e4).toISOString().slice(0, 10);
    const ties = rows.filter((r) => r.lg === "champions-league" && localDay(r) === localToday).sort((a, b) => a.when.localeCompare(b.when) || a.comp.localeCompare(b.comp));
    if (!ties.length) return;
    const final4 = ties.some((r) => /semi|final/i.test(r.round) && !/quarter/i.test(r.round));
    const el = document.createElement("section");
    el.id = "onnow-cl"; el.className = "onnow onnow-second onnow-cl"; el.setAttribute("aria-label", "Champions League today");
    el.style.cssText = "--tint:#0b2f6b;--tint-rule:rgba(255,255,255,.22);--tint-ink:#fff;--tier:#0b2f6b";
    const rounds = [...new Set(ties.map((r) => `${r.comp === "Women" ? "Women's" : "Men's"} ${r.round.charAt(0).toLowerCase() + r.round.slice(1)}`))].join(" · ");
    const card = (r) => {
      const t = r.day ? "Time to be confirmed" : new Date(r.when).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", timeZoneName: "short" });
      const hw = r.score && r.score[0] > r.score[1];
      return `<a class="score-card" href="/clubs/champions-league#fixtures"><span class="ev">${r.comp === "Women" ? "Women" : "Men"}</span><span class="where">${esc(r.round)}</span>
        <span class="row${r.score && hw ? " won" : ""}"><span>${esc(r.home)}</span><b>${r.score ? r.score[0] : ""}</b></span><span class="row${r.score && !hw ? " won" : ""}"><span>${esc(r.away)}</span><b>${r.score ? r.score[1] : ""}</b></span>
        <span class="done-at">${r.score ? "Full time" : esc(t)}</span></a>`;
    };
    el.innerHTML = `<div class="wrap onnow-inner">
      <div class="onnow-title"><span class="lab"><span class="live-dot"></span>On now · Club competition</span>
        <h2 class="long"><a href="/clubs/champions-league">Champions League</a></h2>
        <span class="lab sub">${esc(rounds)}</span>
        <a class="onnow-link" href="/clubs/champions-league">Results, fixtures and tables</a></div>
      <div class="onnow-live"><div class="onnow-stream" data-stream-q="Champions League" data-stream-src="ettu" hidden></div>
        <div class="onnow-box"><div class="lv-grp lv-res"><span class="lab">Today's ties</span><div class="lv-strip" style="--n:${Math.min(4, ties.length)}">${ties.map(card).join("")}</div></div></div></div>
    </div>`;
    const place = () => {
      const anchor = $("feat-row") && $("feat-row").closest("main");
      const top = final4 && !(onHub && window.__panelHigh);
      if (top && topNext) topNext.parentNode.insertBefore(el, topNext);
      else if (anchor) anchor.parentNode.insertBefore(el, anchor);   // after the other low panels: they were placed before it
    };
    place();
    document.addEventListener("onnow-placed", place);   // a tournament rising to the top sends the Final 4 panel back down
    el.hidden = curCat !== "All";
    const st = el.querySelector(".onnow-stream");
    if (st && window.ElevenStream) window.ElevenStream(st);
  }
  // ---- Champions: once a big event is over, the news leads again and the winners get their own panel
  // under the top stories for three days (or until the next big event starts)
  const FLAGS = {"CHN": "cn", "TPE": "tw", "RUS": "ru", "JPN": "jp", "KOR": "kr", "PRK": "kp", "HKG": "hk", "MAC": "mo", "SGP": "sg", "IND": "in", "IRI": "ir", "KAZ": "kz", "UZB": "uz", "THA": "th", "MAS": "my", "INA": "id", "VIE": "vn", "PHI": "ph", "QAT": "qa", "KSA": "sa", "UAE": "ae", "BRN": "bh", "EGY": "eg", "NGR": "ng", "ALG": "dz", "TUN": "tn", "MAR": "ma", "RSA": "za", "FRA": "fr", "GER": "de", "SWE": "se", "DEN": "dk", "NOR": "no", "FIN": "fi", "ENG": "gb-eng", "SCO": "gb-sct", "WAL": "gb-wls", "GBR": "gb", "IRL": "ie", "POR": "pt", "ESP": "es", "ITA": "it", "AUT": "at", "SUI": "ch", "BEL": "be", "NED": "nl", "LUX": "lu", "POL": "pl", "CZE": "cz", "SVK": "sk", "SLO": "si", "CRO": "hr", "SRB": "rs", "BIH": "ba", "MNE": "me", "MKD": "mk", "GRE": "gr", "TUR": "tr", "ROU": "ro", "HUN": "hu", "BUL": "bg", "UKR": "ua", "MDA": "md", "LTU": "lt", "LAT": "lv", "EST": "ee", "ISR": "il", "BRA": "br", "ARG": "ar", "CHI": "cl", "PER": "pe", "COL": "co", "VEN": "ve", "ECU": "ec", "URU": "uy", "PAR": "py", "MEX": "mx", "CUB": "cu", "DOM": "do", "PUR": "pr", "GUA": "gt", "CAN": "ca", "USA": "us", "AUS": "au", "NZL": "nz", "FIJ": "fj", "ANG": "ao", "ANT": "ag", "BEN": "bj", "BLR": "by", "CIV": "ci", "CMR": "cm", "COD": "cd", "CGO": "cg", "CRC": "cr", "GHA": "gh", "GUI": "gn", "MAD": "mg", "MLT": "mt", "MON": "mc", "MRI": "mu", "NCL": "nc", "NRU": "nr", "PNG": "pg", "PYF": "pf", "TAH": "pf", "SEN": "sn", "SLE": "sl", "SYR": "sy", "TOG": "tg", "TTO": "tt", "ARM": "am", "AZE": "az", "GEO": "ge", "BAN": "bd", "PAK": "pk", "SRI": "lk", "NEP": "np", "KUW": "kw", "IRQ": "iq", "JOR": "jo", "LBN": "lb", "OMA": "om", "YEM": "ye", "KGZ": "kg", "TJK": "tj", "TKM": "tm", "MGL": "mn", "CAM": "kh", "LAO": "la", "MYA": "mm", "BRU": "bn", "MDV": "mv", "ISL": "is", "CYP": "cy", "ALB": "al", "KOS": "xk", "AND": "ad", "SMR": "sm", "LIE": "li", "GIB": "gi", "JEY": "je", "GGY": "gg", "IMN": "im", "FRO": "fo", "KEN": "ke", "UGA": "ug", "TAN": "tz", "ZAM": "zm", "ZIM": "zw", "ETH": "et", "SUD": "sd", "LBA": "ly", "BOT": "bw", "NAM": "na", "MOZ": "mz", "GAB": "ga", "CAF": "cf", "CHA": "td", "NIG": "ne", "MLI": "ml", "BUR": "bf", "GAM": "gm", "LBR": "lr", "SEY": "sc", "RWA": "rw", "BDI": "bi", "DJI": "dj", "SOM": "so", "ERI": "er", "MTN": "mr", "CPV": "cv", "STP": "st", "GEQ": "gq", "COM": "km", "LES": "ls", "SWZ": "sz", "MAW": "mw", "BOL": "bo", "PAN": "pa", "HON": "hn", "ESA": "sv", "NCA": "ni", "JAM": "jm", "BAR": "bb", "HAI": "ht", "GUY": "gy", "SUR": "sr", "BAH": "bs", "CAY": "ky", "BER": "bm", "ARU": "aw", "GRN": "gd", "LCA": "lc", "VIN": "vc", "SKN": "kn", "DMA": "dm", "ISV": "vi", "IVB": "vg", "SAM": "ws", "TGA": "to", "VAN": "vu", "SOL": "sb", "GUM": "gu", "COK": "ck", "ASA": "as", "KIR": "ki", "TUV": "tv", "PLW": "pw", "FSM": "fm", "MHL": "mh", "TLS": "tl", "BHU": "bt", "AFG": "af", "PLE": "ps"};
  const flagOf = (c) => (FLAGS[(c || "").toUpperCase()] ? `<span class="fi fi-${FLAGS[c.toUpperCase()]}" aria-hidden="true"></span>` : "");
  const plusDays = (iso, n) => new Date(day(iso).getTime() + n * 864e5).toISOString().slice(0, 10);
  const finished = onHub ? null : Object.entries(hubs)
    .filter(([id, h]) => id === Object.keys(hubs).find((k) => hubs[k] === h))   // each hub once, by its own id
    .filter(([, h]) => done(h) && !h.minor && h.end && h.start <= today && plusDays(h.end, 3) >= today)   // not Feeders or Contenders
    .sort((a, b) => b[1].end.localeCompare(a[1].end))[0];
  function renderChampions() {
    const el = $("champs");
    if (!el || !finished) return;
    const [id, h] = finished;
    const report = data.stories.filter((s) => s.event === id && s.kind === "Review")
      .sort((a, b) => (stamp(b) || b.date).localeCompare(stamp(a) || a.date))[0];
    const next = Object.values(hubs).filter((x, i, all) => all.indexOf(x) === i && x.start && x.start > today)
      .sort((a, b) => a.start.localeCompare(b.start))[0];
    const dates = `${day(h.start).toLocaleDateString("en-GB", { day: "numeric", month: "long" })} to ${day(h.end).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" })}`;
    const cards = h.champions.map((c) => `<div class="champ"><span class="champ-ev">${esc(c.event)} champion</span>
      <p class="champ-name">${flagOf(c.champion.nat)}${esc(c.champion.name)}</p>
      <p class="champ-final">Beat ${esc(c.runner_up.name)} ${esc(c.score)} in the final<span>${esc(c.games)}</span></p></div>`).join("");
    const nextTxt = next ? `<a class="champs-next" href="${esc(next.url)}">Next: ${esc(next.name)}, from ${esc(day(next.start).toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long" }))}</a>` : "";
    el.style.cssText = `--tier:${h.colour}`;
    el.innerHTML = `<div class="champs-head"><span class="lab">${esc(dates)}</span>
        <h2><a href="${esc(h.url)}">${esc(h.name)} ${esc(h.year)}: the champions</a></h2></div>
      <div class="champs">${cards}</div>
      <p class="champs-links">${report ? `<a href="${esc(url(report))}">Finals report</a>` : ""}<a href="${esc(h.url)}#draw">Results and draw</a><a href="${esc(h.url)}#watch">Highlights</a>${nextTxt}</p>`;
  }
  // Events WTT doesn't run (national championships and the like) have no live feed: show the latest results the
  // update runs put in news.json "results" for this event, team ties first with their matches after them
  function hubResults(onHub, box) {
    const id = (onHub.url || "").replace(/\.html$/, "").split("/").pop();
    const r = (data.results || []).find((x) => (x.url || "").replace(/\.html$/, "").endsWith("/" + id));
    if (!r || !box) return;
    const cards = r.matches.map((m) => {
      const sc = /^(\d+)-(\d+)$/.exec(m.score || "");
      if (!sc || !m.loser) return "";
      return `<a class="score-card" href="${esc(onHub.url)}#results"><span class="ev">${esc(m.round)}${m.tie ? ` · ${esc(m.tie)}` : ""}</span>
        <span class="row won"><span>${esc(m.winner)}</span><b>${sc[1]}</b></span><span class="row"><span>${esc(m.loser)}</span><b>${sc[2]}</b></span></a>`;
    }).filter(Boolean).slice(0, 8);
    if (cards.length) box.innerHTML = `<div class="lv-grp lv-res"><span class="lab">Latest results</span><div class="lv-strip" style="--n:${Math.min(4, cards.length)}">${cards.join("")}</div></div>`;
    if (!box.dataset.poll) {
      box.dataset.poll = "1";
      setInterval(async () => { if (document.hidden) return; const fr = await freshResults(); if (fr) { data.results = fr; hubResults(onHub, box); } }, 120000);
    }
  }
  async function liveScores(onHub, box, primary) {
    const tick = async () => {
      if (document.hidden) return;
      try {
        const d = await fetch(`/api/live?event=${encodeURIComponent(onHub.wtt)}`, { cache: "no-cache" }).then((r) => r.json());
        const scoreCard = (m) => {
          const live = m.status === "live";
          // A team tie has no games of its own: show the point score of the match being played inside it
          const lr = live && m.team ? (m.rubbers || []).filter((x) => x.status === "live").pop() : null;
          const g = lr ? (lr.games[lr.games.length - 1] || [0, 0]) : (m.games[m.games.length - 1] || [0, 0]);
          const sur = (n) => String(n || "").split(" / ").map((x) => x.trim().split(" ").pop()).join(" / ");
          const cur = lr ? `<span class="now">${esc(lr.kind)} · game ${lr.games.length}: ${esc(sur(lr.sides[0].name))} v ${esc(sur(lr.sides[1].name))}</span>` : "";
          const won = live ? -1 : (m.score[0] > m.score[1] ? 0 : 1);
          const wr = (s) => (s && s.rank ? `<span class="wr" title="World No ${s.rank}">${s.rank}</span>` : "");
          const side = (i) => `<span class="row${won === i ? " won" : ""}"><span>${flagOf(m.sides[i].nat)}${esc(m.sides[i].name)}${wr(m.sides[i])}</span><b>${m.score[i]}${live ? `<i class="pts">${g[i]}</i>` : ""}</b></span>`;
          return `<a class="score-card${live ? " is-live" : ""}" href="${esc(onHub.url)}#live" data-match="${esc(onHub.wtt)}|${esc(m.code)}"${!live && !m.team && m.start ? ` data-start="${esc(m.start)}" data-end="${esc(m.end || "")}" data-table="${esc(m.table || "")}"` : ""}><span class="ev">${live ? '<span class="live-dot"></span>Live · ' : "Result · "}${esc(m.label)}</span>${side(0)}${side(1)}${cur}</a>`;
        };
        // Live matches, then the next two fixtures beside the last two results, then (from the
        // quarter-finals) every semi-final and final, filled in as players go through
        const fx = window.ElevenFixtures ? await window.ElevenFixtures.get(onHub, d).catch(() => ({ next: [], knock: [] })) : { next: [], knock: [] };
        const live = d.live || [], done = (d.results || []).slice(0, 2);
        // The first quarter-final (played or on the way) lifts a lower-profile event to the top of the page
        if (primary && lowPanel && (fx.knock.length || [...live, ...(d.results || [])].some((m) => /quarter|semi|final/i.test(m.label || "")))) moveUp();
        if (!live.length && !done.length && !fx.next.length) return;
        const grp = (lab, cards, cls = "") => cards.length ? `<div class="lv-grp ${cls}"><span class="lab">${lab}</span><div class="lv-strip${cls ? "" : " one"}">${cards.join("")}</div></div>` : "";
        const F = window.ElevenFixtures;
        const html = grp('<span class="live-dot"></span>Live now', live.map(scoreCard), "lv-wide")
          + `<div class="lv-cols">${grp("Next up", fx.next.map((x) => F.card(x, onHub)))}${grp("Latest results", done.map(scoreCard))}</div>`
          + (fx.knock.length ? `<div class="lv-grp lv-knock"><span class="lab">Semi-finals and finals</span><div class="lv-ko">${fx.knock.map((k) =>
              `<div><h3>${esc(k.name)}</h3><div class="lv-strip one">${k.items.map((x) => F.card(x, onHub, { short: true })).join("")}</div></div>`).join("")}</div></div>` : "")
          + (!onHub.minor && window.ElevenText ? window.ElevenText.mini(onHub.wtt, d, onHub.url) : "");
        if (box.dataset.h !== html) { box.dataset.h = html; box.innerHTML = html; }
        if (window.ElevenReplay) { window.ElevenReplay.note(d); window.ElevenReplay.attach(box); }
        F.paint(onHub.wtt, d);   // expected start times when the table is running late   // Replay links on finished matches, from the first serve   // redraw only when something changed, so nothing flickers or loses a tap
      } catch (e) { console.error("live panel", e); /* keep the last scores showing */ }
    };
    tick();
    setInterval(tick, 15000);
    document.addEventListener("visibilitychange", tick);
  }

  // ---- Watch: official highlights, four at a time, rotating hourly and mixing men's and women's matches
  // Newest WTT match highlights for the event on now (or the latest one), straight from WTT's YouTube channel.
  // Falls back to the hand-picked list in news.json if the feed is empty or down.
  async function renderWatch() {
    const started = Object.values(hubs).filter((h) => h.start && h.start <= today && h.stream_q && !h.minor)
      .sort((a, b) => b.start.localeCompare(a.start));
    // Four clips, newest first, women and men in turn
    const pickFour = (vids) => {
      const w = vids.filter((v) => v.gender === "W"), m = vids.filter((v) => v.gender !== "W");
      const pick = [];
      for (let i = 0; pick.length < Math.min(4, vids.length) && i <= 16; i++) {
        const v = (i % 2 ? m : w)[Math.floor(i / 2)] || (i % 2 ? w : m)[Math.floor(i / 2)];
        if (v && !pick.includes(v)) pick.push(v);
      }
      return pick;
    };
    // 1. The event on now, live from WTT's YouTube channel through the worker (fresher than the saved file)
    if (onHub) {
      try {
        const d = await fetch(`/api/highlights?q=${encodeURIComponent((onHub.stream_src && onHub.highlights_q) || onHub.stream_q || `${onHub.city} ${onHub.year}`)}${onHub.stream_src ? `&src=${encodeURIComponent(onHub.stream_src)}` : ""}`).then((r) => r.json());
        const vids = (d.videos || []).filter((v) => v.id);
        if (vids.length >= 2) return drawWatch(pickFour(vids), onHub);
      } catch (e) { /* use the saved file */ }
    }
    // 2. The newest highlights WTT and the ITTF have posted, from data/wtt-highlights.json (saved every 30 minutes by GitHub, since YouTube
    //    sometimes answers the worker with nothing). The newest clip's hashtag ("WTTMuscat 2026") names the latest tournament.
    try {
      const f = await fetch("data/wtt-highlights.json", { cache: "no-cache" }).then((r) => (r.ok ? r.json() : {}));
      const all = (f.videos || []).filter((v) => v.id && v.tag);
      const squash = (x) => String(x).toLowerCase().replace(/\s/g, "");
      // WTT's hashtags name the host city ("WTTMuscat 2026"); the ITTF's round-ups name the event ("ITTF Mixed Team World Cup 2026").
      // The latest tournament is the one whose event page started last: the file's order can't say, because clips from a channel
      // YouTube gave no dates for sort below the other channel's, so the ITTF's older round-ups could lead over WTT's newer ones.
      const hubFor = (t) => { const key = squash(t); return Object.values(hubs).filter((h) => h.start && h.start <= today && !h.minor && key.includes(String(h.year)) && (key.includes(squash(h.city)) || key.includes(squash(h.name)))).sort((a, b) => b.start.localeCompare(a.start))[0]; };
      let tag = all.length && all[0].tag, best = "";
      for (const t of new Set(all.map((v) => v.tag))) { const h = hubFor(t); if (h && h.start > best) { best = h.start; tag = t; } }
      const vids = tag ? all.filter((v) => v.tag === tag) : [];
      if (vids.length >= 2) return drawWatch(pickFour(vids), hubFor(tag) || null);
    } catch (e) { /* use the hand-picked list */ }
    // 3. Last resort: the hand-picked list in news.json
    const fresh = plusDays(today, -14);
    const all = (data.highlights || []).filter((v) => v.id && ((onHub && hubs[v.event] === onHub) || v.date >= fresh));
    if (all.length < 2) return;
    const byDate = [...all].sort((a, b) => b.date.localeCompare(a.date));
    const ev = ((onHub && byDate.find((v) => hubs[v.event] === onHub)) || byDate[0]).event;
    let pool = byDate.filter((v) => v.event === ev).slice(0, 8);
    if (pool.length < 4) pool = pool.concat(byDate.filter((v) => !pool.includes(v))).slice(0, 8);
    const turn = Math.floor(Date.now() / 36e5);
    const groups = [pool.filter((v) => v.gender === "W"), pool.filter((v) => v.gender === "M"), pool.filter((v) => !["M", "W"].includes(v.gender))];
    const pick = [];
    for (let i = 0; pick.length < Math.min(4, pool.length) && i < 24; i++) {
      const src = groups[i % 3];
      if (!src.length) continue;
      const v = src[(turn + Math.floor(i / 3)) % src.length];
      if (!pick.includes(v)) pick.push(v);
    }
    drawWatch(pick, hubs[ev]);
  }
  let curCat = "All";
  function drawWatch(pick, hub) {
    $("watch").innerHTML = `<div class="wrap"><div class="sec-head"><h2 id="watch-h">Watch</h2>${hub ? `<a href="${esc(hub.url)}">${esc(hub.name)} ${esc(hub.year)} highlights</a>` : ""}</div><p class="sec-intro">Highlights and full matches from the past few days.</p>
      <div class="rail">${pick.map((v) => `<figure class="video">
        <button type="button" class="yt" data-yt="${esc(v.id)}" aria-label="Play video: ${esc(v.title)}">
          <img src="https://i.ytimg.com/vi/${esc(v.id)}/hqdefault.jpg" alt="" loading="lazy" width="480" height="360"><span class="yt-play" aria-hidden="true"></span>
        </button><figcaption>${esc(v.title)}<span>Video: ${esc(v.channel || "YouTube")}</span></figcaption></figure>`).join("")}</div></div>`;
    $("watch").hidden = curCat !== "All";
  }
  document.addEventListener("click", (ev) => {
    const b = ev.target.closest("#watch .yt");
    if (!b) return;
    const f = document.createElement("iframe");
    f.src = "https://www.youtube-nocookie.com/embed/" + b.dataset.yt + "?autoplay=1&rel=0";
    f.title = b.getAttribute("aria-label").replace("Play video: ", "");
    f.allow = "accelerometer; autoplay; encrypted-media; gyroscope; picture-in-picture; web-share";
    f.allowFullscreen = true;
    b.replaceWith(f);
  });

  // ---- Club competitions row, under Major events: each covered league's next round and last results (data/club-row.json)
  async function renderClubs() {
    let d;
    try { d = await fetch("/data/club-row.json", { cache: "no-cache" }).then((r) => (r.ok ? r.json() : null)); } catch (e) { d = null; }
    if (!d) return;
    const one = (rows) => { const seen = new Set(); return rows.filter((r) => { const k = r.lg + r.league; if (seen.has(r.lg) || seen.size >= 4) return false; seen.add(r.lg); return true; }); };
    const up = one((d.up || []).filter((r) => r.end >= today)), past = one(d.past || []);
    if (!up.length && !past.length) return;
    const span = (r) => r.start === r.end ? fmt(r.start, { weekday: "short", day: "numeric", month: "short" }) : `${fmt(r.start)} to ${fmt(r.end)}`;
    const tile = (r, recent) => `<a class="cl-tile" href="${esc(r.url)}" style="--lg:${esc(r.colour)}">
        <span class="cl-tile-top">${esc(r.league)}</span>
        <span class="cl-tile-body"><b>${esc(r.round || (recent ? "Latest results" : "Next round"))}</b>
        <span class="cl-tile-when">${!recent && r.start <= today ? '<span class="live-dot"></span>On now' : esc(recent ? "Finished " + fmt(r.end) : span(r))}</span>
        ${r.pick ? `<span class="cl-tile-pick">${recent ? "" : '<span class="small-label">Pick of the round</span>'}${esc(r.pick)}</span>` : ""}</span></a>`;
    const first = up.length ? "up" : "past";
    $("club-row").innerHTML = `<div class="sec-head"><h2 id="clrow-h">Club competitions</h2><a href="/clubs/">All leagues</a></div><p class="sec-intro">The weekly leagues in China, Germany, Japan, France and beyond.</p>
      <div class="ev-tabs" role="tablist" aria-label="Club competitions">
        <button type="button" role="tab" data-ev="up" aria-selected="${first === "up"}"${up.length ? "" : " disabled"}>Upcoming</button>
        <button type="button" role="tab" data-ev="past" aria-selected="${first === "past"}"${past.length ? "" : " disabled"}>Recent</button></div>
      <div class="cl-tiles" data-panel="up"${first === "up" ? "" : " hidden"}>${up.map((r) => tile(r, false)).join("")}</div>
      <div class="cl-tiles" data-panel="past"${first === "past" ? "" : " hidden"}>${past.map((r) => tile(r, true)).join("")}</div>`;
    $("club-row").querySelectorAll(".ev-tabs button").forEach((b) => b.addEventListener("click", () => {
      $("club-row").querySelectorAll(".ev-tabs button").forEach((x) => x.setAttribute("aria-selected", String(x === b)));
      $("club-row").querySelectorAll("[data-panel]").forEach((p) => { p.hidden = p.dataset.panel !== b.dataset.ev; });
    }));
    $("club-row").hidden = curCat !== "All";
  }

  // ---- Events row: upcoming (on now and next) and recent (just finished), as two tabs
  function renderEvents() {
    const uniq = (arr) => { const u = new Set(); return arr.filter((h) => !u.has(h.url) && u.add(h.url)); };
    const all = uniq(Object.values(hubs).filter((h) => h.end && h.start && !["WTT Feeder", "WTT Youth Contender", "WTT Youth Star Contender"].includes(h.series)));   // Feeders and Youth Contenders have pages but are not major events
    const up = all.filter((h) => h.end >= today).sort((a, b) => a.start.localeCompare(b.start)).slice(0, 4);
    const past = all.filter((h) => h.end < today).sort((a, b) => b.end.localeCompare(a.end)).slice(0, 4);
    if (!up.length && !past.length) return;
    const tile = (h, recent) => `<a class="ev-tile" href="${esc(h.url)}"><picture>${h.tile && h.tile_w ? `<source type="image/webp" srcset="${esc(h.tile_w)}">` : ""}<img src="${esc(h.tile || h.poster)}" alt="" loading="lazy"></picture>
        <h3>${esc(h.name)}</h3><span>${recent ? `Finished ${fmt(h.end)} · Results` : h.start <= today ? "On now" : `${fmt(h.start)} to ${fmt(h.end)}`}</span></a>`;
    const first = up.length ? "up" : "past";
    $("ev-row").innerHTML = `<div class="sec-head"><h2 id="evrow-h">Major events</h2><a href="/events/">All events</a></div><p class="sec-intro">The biggest dates of the season.</p>
      <div class="ev-tabs" role="tablist" aria-label="Major events">
        <button type="button" role="tab" data-ev="up" aria-selected="${first === "up"}"${up.length ? "" : " disabled"}>Upcoming</button>
        <button type="button" role="tab" data-ev="past" aria-selected="${first === "past"}"${past.length ? "" : " disabled"}>Recent</button></div>
      <div class="ev-tiles" data-panel="up"${first === "up" ? "" : " hidden"}>${up.map((h) => tile(h, false)).join("")}</div>
      <div class="ev-tiles" data-panel="past"${first === "past" ? "" : " hidden"}>${past.map((h) => tile(h, true)).join("")}</div>`;
    $("ev-row").querySelectorAll(".ev-tabs button").forEach((b) => b.addEventListener("click", () => {
      $("ev-row").querySelectorAll(".ev-tabs button").forEach((x) => x.setAttribute("aria-selected", String(x === b)));
      $("ev-row").querySelectorAll("[data-panel]").forEach((p) => { p.hidden = p.dataset.panel !== b.dataset.ev; });
    }));
  }

  // ---- Stories
  const stories = [...data.stories].sort((a, b) => (stamp(b) || b.date).localeCompare(stamp(a) || a.date));
  function render(cat) {
    seen = new Set();
    const list = cat === "All" ? stories : stories.filter((s) => s.category === cat);
    const lead = (cat === "All" && (list.find((s) => s.id === data.lead) || list.find((s) => s.top))) || list[0];
    const rest = list.filter((s) => s !== lead);
    $("lead").innerHTML = lead ? `<article class="big">${art(lead, "big") || fallbackPic(lead, true)}<div class="big-text">${kicker(lead)}
      <h1><a class="stretch" href="${esc(url(lead))}">${esc(lead.headline)}</a></h1><p>${esc(lead.summary)}</p>
      <span class="meta">${when(lead)} · By ${esc(who(lead))}</span>${tagRow(lead, 2)}</div></article>`
      : '<p class="empty">Nothing in this section yet. New stories arrive with each update.</p>';
    // Top stories: the weighted order worked out at build time (prestige, freshness, results, video, events on now)
    const rank = (s) => { const k = data.top.indexOf(s.id); return k < 0 ? 999 : k; };
    // Features (not guides) can be Top stories too, on the All view
    const featTops = cat === "All" ? data.features.map((f) => ({ id: f.slug, headline: f.top_title || f.title, published: f.published, date: (f.published || "").slice(0, 10), category: "Features" })) : [];
    const tops = [...rest, ...featTops].filter((s) => cat !== "All" || rank(s) < 999).sort((a, b) => rank(a) - rank(b)).slice(0, 5);
    // Latest: newest first, leaving out what Top stories already lists so the same headline doesn't appear twice
    const topIds = new Set(tops.map((s) => s.id));
    const more = rest.filter((s) => !topIds.has(s.id));
    $("second").innerHTML = tops.map((s) => `<li><a href="${esc(url(s))}">${esc(s.headline)}</a><span class="meta">${when(s)}</span></li>`).join("");
    $("second").closest(".tops").hidden = !tops.length;
    $("stories").innerHTML = latestColumns(more);
    $("empty").hidden = more.length > 0;
    fillCartoons();
    balance();
  }

  // Latest: three columns, Events, Clubs and Other news. Each has a picture card for its newest story and
  // three headlines under it. Every card has a picture: video, event poster, photo or illustration first, then
  // the league's poster for club stories and a topic poster for the rest (img/posters/league-*, topic-*).
  const LEAGUE_POSTER = [[/British (?:Clubs? )?League|\bBCL\b/i, "british-league"], [/Champions League/i, "champions-league"], [/Bundesliga|TTBL/i, "bundesliga"], [/Super League|CTTSL/i, "super-league"],
    [/T\.? ?League/i, "t-league"], [/Pro A\b/i, "pro-a"], [/MLTT|Major League/i, "mltt"], [/\bUTT\b|Ultimate Table Tennis/i, "utt"], [/\bKTTP\b|Korea(?:n)? Pro(?:fessional)? (?:Table Tennis )?League/i, "kttp"]];
  // The lead story always has a picture: with no video, poster, photo or illustration it takes this poster too.
  function fallbackPic(s, eager) {
    const text = `${s.headline} ${s.summary || ""}`;
    let src;
    if (s.event && hubs[s.event] && hubs[s.event].poster) src = hubs[s.event].poster;
    else if (s.category === "Clubs") { const m = LEAGUE_POSTER.find(([rx]) => rx.test(text)); src = `/img/posters/league-${m ? m[1] : "champions-league"}.jpg`; }
    else if (/world (No|ranking)|rankings?\b/i.test(s.headline)) src = "/img/posters/topic-rankings.jpg";
    else if (s.category === "England") src = "/img/posters/topic-england.jpg";
    else if (s.category === "Equipment") src = "/img/posters/topic-equipment.jpg";
    else src = "/img/posters/topic-news.jpg";
    if (!src.includes("?")) src += "?v=20261111";   // league and topic posters: bump when they are re-rendered
    return `<div class="pic poster"><img src="${esc(src)}" alt=""${eager ? "" : ' loading="lazy"'}></div>`;
  }
  function latestColumns(list) {
    const group = (s) => (s.category === "Clubs" ? "clubs" : s.event ? "events" : "other");
    const cols = [["events", "Tournaments", "/events/"], ["clubs", "Club game", "/clubs/"], ["other", "Other news", "/news/"]];
    return `<div class="l3">${cols.map(([k, title, href]) => {
      const items = list.filter((s) => group(s) === k).slice(0, 4);
      if (!items.length) return "";
      const [first, ...rest] = items;
      seen = new Set();
      const pic = art(first, "small") || fallbackPic(first);
      return `<section class="l3-col" aria-label="${esc(title)}"><h3 class="l3-h"><a href="${href}">${esc(title)}</a></h3>
        <article class="l3-card">${pic}<span class="l3-meta">${when(first)}${first.kind === "Update" ? " · Quick update" : ""}</span>
        <h4><a class="stretch" href="${esc(url(first))}">${esc(first.headline)}</a></h4>${tagRow(first, 2)}</article>
        <ul class="l3-list">${rest.map((s) => `<li><a href="${esc(url(s))}"><span class="l3-meta">${when(s)}</span><span class="l3-t">${esc(s.headline)}</span></a></li>`).join("")}</ul></section>`;
    }).join("")}</div>`;
  }

  // Latest stops where the sidebar stops, so the right-hand column never leaves white space beside it.
  // At least four stories always show; on phones (one column) the list is capped at eight.
  // The rest are a click away on the News page.
  function balance() {
    const list = $("stories"), aside = document.querySelector(".layout > aside");
    if (!list || !aside) return;
    if (list.querySelector(".l3")) {   // the three-column Latest is a fixed size: no trimming, one link to all news
      let more = $("latest-more");
      if (!more) { more = document.createElement("a"); more.id = "latest-more"; more.className = "panel-link latest-more"; more.href = "/news/"; list.after(more); }
      more.textContent = "More news"; more.hidden = false;
      return;
    }
    const items = [...list.children];
    items.forEach((el) => (el.hidden = false));
    const oneCol = getComputedStyle(list.closest(".layout")).gridTemplateColumns.split(" ").length < 2;
    let shown = items.length;
    if (oneCol) shown = Math.min(items.length, 8);
    else {
      // the aside may be stretched to the row's height, so measure its last panel rather than the aside itself
      const last = [...aside.children].filter((c) => !c.hidden && c.offsetHeight).pop();
      const limit = (last || aside).getBoundingClientRect().bottom;
      shown = items.filter((el) => el.getBoundingClientRect().bottom <= limit + 24).length;
      shown = Math.max(Math.min(4, items.length), shown);
    }
    items.forEach((el, i) => (el.hidden = i >= shown));
    let more = $("latest-more");
    if (!more) {
      more = document.createElement("a");
      more.id = "latest-more"; more.className = "panel-link latest-more"; more.href = "/news/";
      list.after(more);
    }
    more.textContent = "More news";
    more.hidden = shown >= items.length;
  }
  if (window.ResizeObserver) {
    let t;
    new ResizeObserver(() => { clearTimeout(t); t = setTimeout(balance, 120); }).observe(document.querySelector(".layout > aside") || document.body);
  }
  window.addEventListener("resize", () => balance());

  // Illustrations are inlined so they inherit the page's colours
  const cartoonCache = {};
  async function fillCartoons() {
    for (const el of document.querySelectorAll("[data-cartoon]:not(.filled)")) {
      const src = el.dataset.cartoon;
      try {
        cartoonCache[src] ??= fetch(src).then((r) => r.text());
        el.innerHTML = await cartoonCache[src];
        el.querySelector("svg")?.setAttribute("preserveAspectRatio", "xMidYMid slice");
        el.classList.add("filled");
      } catch (e) { /* leave the tinted panel showing */ }
    }
  }

  // Home shows everything; Clubs and Equipment filter the stories
  function show(cat) {
    curCat = cat;
    const home = cat === "All";
    $("onnow").hidden = !home || !onHub;
    if ($("onnow2")) $("onnow2").hidden = !home;
    if ($("onnow-cl")) $("onnow-cl").hidden = !home;
    if ($("champs")) $("champs").hidden = !home || !finished;
    // the "on now" section carries the live scores, so the scores strip steps aside on the homepage
    document.body.classList.toggle("has-onnow", home && !!onHub);
    document.body.classList.toggle("onnow-low", home && !!onHub && lowPanel);
    $("watch").hidden = !home || !$("watch").innerHTML;
    $("feat-row").hidden = !home || !$("feat-row").innerHTML;
    $("ev-row").hidden = !home || !$("ev-row").innerHTML;
    $("club-row").hidden = !home || !$("club-row").innerHTML;
    render(cat);
  }
  $("tabs").addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    document.querySelectorAll("#tabs button").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    show(b.dataset.cat);
  });
  const fromHash = () => {
    const h = decodeURIComponent(location.hash.slice(1));
    const cat = ["Clubs", "Equipment"].includes(h) ? h : "All";
    document.querySelectorAll("#tabs button").forEach((x) => x.setAttribute("aria-pressed", String(x.dataset.cat === cat)));
    show(cat);
  };
  // Analysis (the Features category): the newest three long reads
  function renderFeatures() {
    const fs = [...data.features].sort((a, b) => b.published.localeCompare(a.published)).slice(0, 3);
    if (!fs.length) return;
    $("feat-row").innerHTML = `<div class="sec-head"><h2 id="feat-h">Analysis</h2><a href="/features/">All analysis</a></div><p class="sec-intro">Longer reads on the players, the tactics and the history behind the results.</p><div class="feat-grid" style="--n:${fs.length}">` +
      fs.map((f) => `<article class="feat"><a href="${esc(f.url)}">${f.cover ? `<img src="${esc(f.cover)}" alt="" loading="lazy">` : ""}
        <span class="kicker" style="color:var(--ball)">${esc(f.kind)}</span><h3>${esc(f.title)}</h3><p>${esc(f.standfirst)}</p><span class="meta">By ${esc(f.author)}</span></a></article>`).join("") + "</div>";
  }
  renderOnNow();
  renderCL();
  renderChampions();
  renderFeatures();
  renderWatch();
  renderEvents();
  renderClubs();
  window.addEventListener("hashchange", () => { fromHash(); window.scrollTo(0, 0); });
  fromHash();
})();

// From the editor: a short note above Latest, from data/editor.json {"text", "until": "YYYY-MM-DD"} (Tom writes it; hidden when empty or past its date)
fetch("/data/editor.json", { cache: "no-cache" }).then((r) => r.ok ? r.json() : null).then((n) => {
  const el = document.getElementById("ed-note");
  if (!el || !n || !n.text || (n.until && n.until < new Date().toISOString().slice(0, 10))) return;
  el.innerHTML = '<p class="ed-kicker">From the editor</p><p>' + n.text.replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c])) + '</p><p class="ed-sign">Tom Mortimer</p>';
  el.hidden = false;
}).catch(() => {});
