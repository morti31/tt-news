// Equipment hub, phase 2 (Tom, 24 December 2026): the players' score and rating form on product pages, players' scores
// on the hub's cards, the compare tool and the bat builder. Data: /equipment/data.json (built by tools/build_equipment.py)
// and /api/ratings (ratings.js).
(function () {
  const es = (x) => String(x == null ? "" : x).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const LEVEL = ["Very low", "Low", "Medium", "High", "Very high"];
  let dataP = null;
  const data = () => (dataP = dataP || fetch("/equipment/data.json").then((r) => r.json()));
  const bar = (lvl) => `<span class="eq-bar sm" aria-hidden="true">${[1, 2, 3, 4, 5].map((i) => `<i class="${i <= lvl ? "on" : ""}"></i>`).join("")}</span>`;
  const pct = (r) => Math.round((100 * r.rec) / r.n);

  // ---------- players' score on a product page
  // Players' ratings from other sites, counted only where the site has given permission (built into data.json as "ext").
  // Each site's overall rating becomes a 0-100 score; readers' ratings count as 100 (recommend) or 0; weighted by ratings.
  function combined(r, ext) {
    const en = (ext || []).reduce((a, x) => a + x.n, 0), rn = r ? r.n : 0;
    if (!en) return null;
    const val = Math.round(((ext || []).reduce((a, x) => a + x.score * x.n, 0) + (rn ? 100 * r.rec : 0)) / (en + rn));
    return { val, tot: en + rn, parts: ext.map((x) => `${x.n} on <a href="${es(x.url)}" rel="noopener">${es(x.site)}</a>`).concat(rn ? [`${rn} on Eleven`] : []) };
  }
  const extOf = (d, slug) => ((d.products || []).find((p) => p.slug === slug) || {}).ext || [];
  // One players' figure for cards, compare and builder: combined with other sites where allowed, else readers only.
  function pscore(r, ext, min) {
    const cb = combined(r, ext);
    if (cb && cb.tot >= min) return { txt: `<b>${cb.val}</b>/100`, n: cb.tot, val: cb.val };
    if (r && r.n >= min) return { txt: `<b>${pct(r)}%</b> recommend`, n: r.n, val: pct(r) };
    return null;
  }
  function showPlayers(slug, r, min, ext) {
    const box = document.querySelector(`[data-eq-players="${slug}"]`), sum = document.querySelector(`[data-eq-sum="${slug}"]`);
    const cb = combined(r, ext);
    if (box && cb && cb.tot >= min) {
      box.classList.remove("none");
      box.querySelector("b").textContent = cb.val;
      box.querySelector("span:last-child").innerHTML = `out of 100, from ${cb.tot} players&#8217; ratings: ${cb.parts.join(", ")}`;
    }
    if (!r) return;
    if (box && !(cb && cb.tot >= min)) {
      if (r.n >= min) {
        box.classList.remove("none");
        box.querySelector("b").textContent = pct(r) + "%";
        box.querySelector("span:last-child").textContent = `would recommend it, from ${r.n} players`;
      } else {
        box.querySelector("span:last-child").textContent = r.n ? `${r.n} of ${min} ratings needed for a score` : "No ratings yet: be the first";
      }
    }
    if (sum) {
      if (r.n >= min) {
        const rows = ["speed", "spin", "control"].filter((k) => r[k] && r[k].n >= min).map((k) => {
          const lvl = Math.max(1, Math.min(5, Math.round(r[k].avg)));
          return `<li><span class="eq-al">${k[0].toUpperCase() + k.slice(1)}</span>${bar(lvl)}<span class="eq-aw"><b>${LEVEL[lvl - 1]}</b> · ${r[k].avg} from ${r[k].n}</span></li>`;
        }).join("");
        const lv = r.levels || {}, lvt = [["beginner", "beginners"], ["club", "club players"], ["advanced", "advanced players"]].filter(([k]) => lv[k]).map(([k, w]) => `${lv[k]} ${w}`).join(", ");
        sum.innerHTML = `<p class="eq-plbig"><b>${pct(r)}%</b> of ${r.n} players would recommend it</p>${rows ? `<ul class="eq-attrs">${rows}</ul>` : ""}${lvt ? `<p class="small">Rated by ${es(lvt)}.</p>` : ""}`;
      } else {
        sum.innerHTML = `<p class="small">${r.n ? `${r.n} player${r.n === 1 ? " has" : "s have"} rated it so far. ` : ""}Readers&#8217; ratings appear here once ${min} players have rated it.</p>`;
      }
    }
  }
  function ratingForm(form) {
    const slug = form.dataset.eqForm, msg = form.querySelector(".eq-rate-msg");
    data().then((d) => fetch(`/api/ratings?p=${encodeURIComponent(slug)}`).then((r) => r.json()).then((r) => {
      showPlayers(slug, r, d.min_players, extOf(d, slug));
      if (r.mine) {
        const m = r.mine;
        const rb = form.querySelector(`input[name=rec][value="${m.rec}"]`); if (rb) rb.checked = true;
        ["speed", "spin", "control", "level"].forEach((k) => { const el = form.elements[k]; if (el && m[k] != null) el.value = String(m[k]); });
        form.elements.played.checked = true;
        msg.textContent = "You've rated this. Change anything and send again to update it.";
      }
    })).catch(() => {});
    form.addEventListener("submit", async () => {
      const rec = form.querySelector("input[name=rec]:checked");
      if (!rec) { msg.textContent = "Please say whether you'd recommend it."; return; }
      if (!form.elements.played.checked) { msg.textContent = "Please tick that you've played with it."; return; }
      const body = { p: slug, rec: Number(rec.value), played: true, website: form.elements.website.value, level: form.elements.level.value || null };
      ["speed", "spin", "control"].forEach((k) => { if (form.elements[k] && form.elements[k].value) body[k] = Number(form.elements[k].value); });
      msg.textContent = "Sending…";
      try {
        const r = await fetch("/api/ratings", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).then((x) => x.json());
        if (!r.ok) { msg.textContent = r.error || "That didn't go through. Please try again."; return; }
        msg.textContent = "Thanks, your rating is in.";
        const d = await data(); showPlayers(slug, r, d.min_players, extOf(d, slug));
      } catch (e) { msg.textContent = "That didn't go through. Please try again."; }
    });
  }
  document.querySelectorAll("[data-eq-form]").forEach(ratingForm);

  // ---------- players' scores on the hub's cards
  const cards = document.querySelectorAll(".eq-card[data-slug]");
  if (cards.length) {
    Promise.all([data(), fetch("/api/ratings/all").then((r) => r.json()).catch(() => ({}))]).then(([d, all]) => {
      cards.forEach((c) => {
        const p = c.querySelector(".eq-pl"), sc = pscore(all[c.dataset.slug], extOf(d, c.dataset.slug), d.min_players);
        if (sc && p) { p.hidden = false; p.innerHTML = `Players ${sc.txt} <span class="meta">from ${sc.n} ratings</span>`; c.dataset.players = sc.val; }
      });
    }).catch(() => {});
  }

  // ---------- compare
  const tool = document.querySelector("[data-eq-tool]");
  if (!tool) return;
  const params = new URLSearchParams(location.search);
  const form = tool.querySelector("form");
  const sync = (keys) => { const q = new URLSearchParams(); keys.forEach(([k, v]) => v && q.set(k, v)); try { history.replaceState(null, "", location.pathname + (q.toString() ? "?" + q : "")); } catch (e) {} };

  function attrRow(label, list, get) {
    return `<tr><th scope="row">${label}</th>${list.map((p) => `<td>${get(p) || '<span class="meta">–</span>'}</td>`).join("")}</tr>`;
  }
  async function compare() {
    const d = await data();
    const slugs = ["p1", "p2", "p3"].map((k) => form.elements[k].value).filter(Boolean);
    sync([["p", slugs.join(",")]]);
    const out = tool.querySelector(".eq-cmp");
    const list = slugs.map((s) => d.products.find((p) => p.slug === s)).filter(Boolean);
    if (list.length < 2) { out.innerHTML = '<p class="small">Pick two or three to compare. Comparing like with like works best: rubbers with rubbers, blades with blades.</p>'; return; }
    let all = {};
    try { all = await fetch("/api/ratings/all").then((r) => r.json()); } catch (e) {}
    const keys = [...new Set(list.flatMap((p) => Object.keys(p.attrs)))];
    const order = ["speed", "spin", "control", "hardness", "throw", "stiffness", "feel", "weight", "durability"].filter((k) => keys.includes(k));
    const figKeys = [...new Set(list.flatMap((p) => Object.keys(p.figs)))];
    const specKeys = [...new Set(list.flatMap((p) => p.specs.map((s) => s[0])))].filter((k) => k !== "Type" && k !== "Country of origin");
    const rows = [
      `<tr class="eq-cmp-head"><th scope="row"></th>${list.map((p) => `<th scope="col"><span class="eq-maker">${es(p.maker)}</span><a href="/equipment/${p.slug}.html">${es(p.name)}</a><span class="eq-type">${es(p.type)}</span></th>`).join("")}</tr>`,
      attrRow("Critics&#8217; score", list, (p) => p.critics.score != null ? `<b>${p.critics.score}%</b> <span class="meta">from ${p.critics.n} reviews</span>` : (p.critics.n ? `<span class="meta">${p.critics.n} review${p.critics.n === 1 ? "" : "s"} so far</span>` : "")),
      attrRow("Players&#8217; score", list, (p) => { const r = all[p.slug], sc = pscore(r, p.ext, d.min_players); return sc ? `${sc.txt} <span class="meta">from ${sc.n} ratings</span>` : (r ? `<span class="meta">${r.n} rating${r.n === 1 ? "" : "s"} so far</span>` : ""); }),
      ...order.map((k) => attrRow(list.map((p) => p.attrs[k] && p.attrs[k].label).find(Boolean) || k, list, (p) => p.attrs[k] ? `${bar(p.attrs[k].level)} ${es(p.attrs[k].word)} <span class="meta">${p.attrs[k].n} reviews</span>` : "")),
      attrRow("Top-100 players using it", list, (p) => p.used ? `<b>${p.used}</b> <span class="meta">${es(p.names.slice(0, 3).join(", "))}</span>` : ""),
      ...figKeys.map((k) => attrRow(`${es(k)} <span class="meta">(maker)</span>`, list, (p) => p.figs[k] != null ? es(p.figs[k]) : "")),
      ...specKeys.map((k) => attrRow(es(k), list, (p) => { const s = p.specs.find((x) => x[0] === k); return s ? es(s[1]) : ""; })),
    ];
    const mixed = new Set(list.map((p) => p.kind)).size > 1;
    out.innerHTML = `${mixed ? '<p class="small">You&#8217;re comparing a blade with a rubber, so some rows won&#8217;t line up.</p>' : ""}<div class="table-scroll"><table class="eq-cmp-table">${rows.join("")}</table></div>`;
  }

  // ---------- bat builder
  async function build() {
    const d = await data();
    const pick = { b: form.elements.b.value, f: form.elements.f.value, k: form.elements.k.value };
    sync([["b", pick.b], ["f", pick.f], ["k", pick.k]]);
    const out = tool.querySelector(".eq-bat");
    const P = (s) => d.products.find((p) => p.slug === s);
    const parts = [["Blade", P(pick.b), "blade"], ["Forehand", P(pick.f), "forehand"], ["Backhand", P(pick.k), "backhand"]];
    if (!parts.some((x) => x[1])) { out.innerHTML = '<p class="small">Choose a blade and rubbers, or load a top player&#8217;s bat to start from.</p>'; return; }
    let all = {};
    try { all = await fetch("/api/ratings/all").then((r) => r.json()); } catch (e) {}
    const partHtml = parts.map(([lab, p]) => {
      if (!p) return `<div class="eq-part empty"><p class="eq-kicker">${lab}</p><p class="small">Not chosen</p></div>`;
      const at = Object.values(p.attrs).slice(0, 4).map((a) => `<li><span>${es(a.label)}</span>${bar(a.level)}<em>${es(a.word)}</em></li>`).join("");
      const figs = Object.entries(p.figs).slice(0, 3).map(([k, v]) => `<div><dt>${es(k)}</dt><dd>${es(v)}</dd></div>`).join("");
      const r = all[p.slug];
      return `<div class="eq-part"><p class="eq-kicker">${lab}</p><h3><a href="/equipment/${p.slug}.html">${es(p.maker)} ${es(p.name)}</a></h3><p class="eq-type">${es(p.type)}</p>
        <p class="small">${p.critics.score != null ? `Critics <b>${p.critics.score}%</b> from ${p.critics.n} reviews` : `${p.critics.n || "No"} review${p.critics.n === 1 ? "" : "s"} counted so far`}${(() => { const sc = pscore(r, p.ext, d.min_players); return sc ? ` · Players ${sc.txt} from ${sc.n}` : ""; })()}</p>
        ${at ? `<ul class="eq-mini">${at}</ul>` : figs ? `<div class="eq-mfig"><span>${es(p.maker)}&#8217;s figures</span><dl>${figs}</dl></div>` : ""}</div>`;
    }).join("");
    // which top-100 players share the parts
    const has = (pro, side, slug) => slug && pro[side] && pro[side].p === slug;
    const same = d.pros.filter((pro) => ["blade", "forehand", "backhand"].every((side, i) => !parts[i][1] || has(pro, side, parts[i][1].slug)));
    const share = d.pros.map((pro) => ({ pro, n: parts.filter(([, p, side]) => p && has(pro, side, p.slug)).length })).filter((x) => x.n >= 2 && !same.includes(x.pro)).sort((a, b) => b.n - a.n || a.pro.rank - b.pro.rank);
    const nm = (pro) => `${pro.url ? `<a href="${es(pro.url)}">${es(pro.name)}</a>` : es(pro.name)} <span class="meta">No ${pro.rank} ${pro.g === "W" ? "women" : "men"}</span>`;
    const bat = (pro) => `<span class="meta">${["blade", "forehand", "backhand"].map((s) => pro[s] ? es(pro[s].text) : "–").join(" · ")}</span>`;
    const chosen = parts.filter((x) => x[1]).length;
    out.innerHTML = `<div class="eq-parts">${partHtml}</div>
      <section class="hub-sec"><h2 class="section-title">${chosen === 3 ? "Top players with this exact bat" : "Top players using these parts"}</h2>
      ${same.length ? `<ul class="eq-bat-users">${same.slice(0, 12).map((pro) => `<li>${nm(pro)} ${bat(pro)}</li>`).join("")}</ul>` : "<p>No top-100 player with a confirmed setup uses this combination.</p>"}</section>
      ${chosen >= 2 && share.length ? `<section class="hub-sec"><h2 class="section-title">Sharing ${chosen === 3 ? "two of the three" : "parts"}</h2><ul class="eq-bat-users">${share.slice(0, 10).map((x) => `<li>${nm(x.pro)} ${bat(x.pro)}</li>`).join("")}</ul></section>` : ""}
      <p class="small"><a href="/equipment/compare.html?p=${[pick.f, pick.k].filter(Boolean).join(",")}">Compare the two rubbers</a></p>`;
  }

  if (tool.dataset.eqTool === "compare") {
    (params.get("p") || "").split(",").filter(Boolean).slice(0, 3).forEach((s, i) => { form.elements["p" + (i + 1)].value = s; });
    form.addEventListener("change", compare);
    compare();
  } else {
    ["b", "f", "k"].forEach((k) => { if (params.get(k)) form.elements[k].value = params.get(k); });
    form.addEventListener("change", async (ev) => {
      if (ev.target.name === "pro" && ev.target.value) {
        const d = await data(), pro = d.pros.find((x) => x.slug === ev.target.value);
        if (pro) { form.elements.b.value = (pro.blade && pro.blade.p) || ""; form.elements.f.value = (pro.forehand && pro.forehand.p) || ""; form.elements.k.value = (pro.backhand && pro.backhand.p) || ""; }
        const miss = pro && ["blade", "forehand", "backhand"].filter((s) => pro[s] && !pro[s].p).map((s) => pro[s].text);
        const nt = tool.querySelector(".eq-load-note"); if (nt) nt.textContent = miss && miss.length ? `Not in the hub yet, so left blank: ${miss.join(", ")}.` : "";
      }
      build();
    });
    build();
  }
})();
