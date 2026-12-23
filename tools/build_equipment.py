"""The equipment hub: /equipment/ (blades and rubbers), /equipment/<slug>.html (one product), /equipment/pros.html.

Inputs (EQUIPMENT.md has the rules):
  data/equipment/products/<slug>.json   one blade or rubber: maker, kind, type, specs, maker figures, reviews
  data/players/*.json "equipment"       each player's setup with a source and the date it was confirmed
  data/rankings.json                    the world top 100 women and men, for "used by" and What the pros use

Everything shown is worked out here on every build: the critics' score (share of independent reviews that are
positive, shown from five counted reviews), each attribute's level (the mean of the reviews that rate it, shown from
three), and who uses each product. Nothing is typed into the pages by hand.

A product file:
{
  "slug": "butterfly-dignics-09c", "name": "Dignics 09C", "maker": "Butterfly", "kind": "rubber" | "blade",
  "type": "Tacky tensor rubber", "released": 2020, "aliases": ["D09C"],
  "ittf": {"approved": true, "url": "..."},                      rubbers only, from the ITTF's approved list
  "specs": [["Structure", "5-ply wood + 2 Arylate-Carbon"], ...],  the maker's facts
  "maker_figures": {"Speed": "79", "Spin": "96"}, "maker_scale": "Butterfly's own scale", "maker_url": "...",
  "summary": "Eleven's own one or two sentences on how reviewers describe it",
  "reviews": [{"source": "TableTennisDaily", "url": "...", "kind": "written" | "video", "date": "2025-03",
               "independent": true, "verdict": "positive" | "negative", "quote": "under 15 words, exact",
               "ratings": {"speed": 4, "spin": 5, "control": 3}}],          1 to 5, only what the review says
  "checked": "YYYY-MM-DD"
}
"""
import glob, html, json, os, re, unicodedata, datetime as dt

e = html.escape
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TOP = 100   # Tom, 23 Dec 2026: "What the pros use" covers the world top 100 women and men
MIN_SCORE, MIN_ATTR = 3, 2   # Tom, 23 Dec 2026: show a score from three counted reviews; every figure says how many it rests on
ATTRS = {"rubber": [("speed", "Speed"), ("spin", "Spin"), ("control", "Control"), ("hardness", "Hardness"), ("throw", "Throw"),
                    ("weight", "Weight"), ("durability", "Durability")],
         "blade": [("speed", "Speed"), ("control", "Control"), ("stiffness", "Stiffness"), ("feel", "Feel"), ("weight", "Weight")]}
WORDS = {"hardness": ("Very soft", "Soft", "Medium", "Hard", "Very hard"), "weight": ("Very light", "Light", "Medium", "Heavy", "Very heavy"),
         "stiffness": ("Very flexible", "Flexible", "Medium", "Stiff", "Very stiff"), "feel": ("Very muted", "Muted", "Medium", "Lively", "Very lively")}
LEVEL = ("Very low", "Low", "Medium", "High", "Very high")
MAKERS = ("butterfly", "dhs", "tibhar", "stiga", "donic", "andro", "xiom", "nittaku", "yasaka", "victas", "joola", "sanwei", "729", "friendship", "gewo", "palio")
LEAGUE_SIDES = (("blade", "Blade"), ("forehand", "Forehand"), ("backhand", "Backhand"))


def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\([^)]*\)", " ", s)
    words = [w for w in re.split(r"[^a-z0-9]+", s) if w and w not in MAKERS]
    return "".join(words)


def load_products():
    out = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "data", "equipment", "products", "*.json"))):
        p = json.load(open(f, encoding="utf-8"))
        p.setdefault("reviews", [])
        out[p["slug"]] = p
    return out


def matcher(products):
    keys = []
    for slug, p in products.items():
        for a in [p["name"]] + p.get("aliases", []):
            if norm(a):
                keys.append((norm(a), slug))
    keys.sort(key=lambda k: -len(k[0]))

    def match(text):
        n = norm(text)
        if not n:
            return None
        for k, slug in keys:
            if n == k:
                return slug
        for k, slug in keys:   # "Hurricane 3 National (blue sponge)" -> Hurricane 3 National; longest name first
            if n.startswith(k) and len(k) >= 5:
                return slug
        return None
    return match


def score(p):
    counted = [r for r in p["reviews"] if r.get("independent") and r.get("verdict") in ("positive", "negative")]
    pos = sum(r["verdict"] == "positive" for r in counted)
    return (round(100 * pos / len(counted)) if len(counted) >= MIN_SCORE else None), pos, len(counted)


def attrs(p):
    out = []
    for k, label in ATTRS.get(p["kind"], []):
        vals = [r["ratings"][k] for r in p["reviews"] if isinstance((r.get("ratings") or {}).get(k), (int, float))]
        if len(vals) >= MIN_ATTR:
            m = sum(vals) / len(vals)
            lvl = max(1, min(5, round(m)))
            out.append({"k": k, "label": label, "mean": m, "level": lvl, "word": WORDS.get(k, LEVEL)[lvl - 1], "n": len(vals)})
        else:
            out.append({"k": k, "label": label, "mean": None, "level": 0, "word": "Not enough reviews yet", "n": len(vals)})
    return out


def setups(products, rankings, roster_urls):
    """Every player bio with equipment, matched to products. Returns (players, users by product slug)."""
    match = matcher(products)
    rank = {}
    for g, code in (("women", "W"), ("men", "M")):
        for p in (rankings or {}).get(g, []):
            rank[p.get("ittf_id")] = (p["rank"], code)
    players, users = [], {}
    for f in sorted(glob.glob(os.path.join(ROOT, "data", "players", "*.json"))):
        if os.path.basename(f) in ("wtt.json", "wanted.json"):
            continue
        try:
            d = json.load(open(f, encoding="utf-8"))
        except ValueError:
            continue
        eq = d.get("equipment") if isinstance(d, dict) else None
        if not eq:
            continue
        slug = os.path.basename(f)[:-5]
        rk, g = rank.get(d.get("ittf_id"), (None, d.get("gender")))
        row = {"name": d["name"], "nat": d.get("nat"), "slug": slug, "url": roster_urls.get(slug), "rank": rk, "g": g or d.get("gender"),
               "confirmed": eq.get("confirmed"), "source": eq.get("source"), "sponsor": eq.get("sponsor"), "slots": {}}
        for side, _ in LEAGUE_SIDES:
            if eq.get(side):
                pid = match(eq[side])
                row["slots"][side] = (eq[side], pid)
                if pid:
                    users.setdefault(pid, []).append((row, side))
        for x in eq.get("other") or []:
            pid = match(x)
            row["slots"].setdefault("other", []).append((x, pid))
            if pid:
                users.setdefault(pid, []).append((row, "other"))
        players.append(row)
    return players, users


SIDE_WORD = {"blade": "Blade", "forehand": "Forehand", "backhand": "Backhand", "other": "Side not stated"}


def srclink(url, word="source"):
    return f' · <a href="{e(url)}" rel="noopener">{word}</a>' if url else ""


def plink(pid, text):
    return f'<a href="/equipment/{pid}.html">{e(text)}</a>' if pid else e(text)


def short_date(iso):
    iso = (iso or "")[:10]
    try:
        d = dt.date.fromisoformat(iso if len(iso) == 10 else iso + "-01")
        return f"{d:%b} {d.year}"
    except ValueError:
        return iso[:4]


def lc1(t):
    """Lower-case the first word only, so names inside a type ("Chinese tacky rubber") keep their capitals."""
    w = t.split(" ", 1)
    return (w[0].lower() if w[0][1:2].islower() and w[0] not in ("Chinese", "Japanese", "German", "European") else w[0]) + (" " + w[1] if len(w) > 1 else "")


def merged_pre(u):
    m = {}
    for pl, side in u:
        m.setdefault(pl["slug"], [pl, []])[1].append(side)
    return [tuple(v) for v in m.values()]


def bar(level, small=False):
    return ('<span class="eq-bar' + (' sm' if small else '') + '" aria-hidden="true">' +
            "".join(f'<i class="{"on" if i <= level else ""}"></i>' for i in range(1, 6)) + "</span>")


def card(p, sc, used50, at, names):
    s, pos, n = sc
    have = [a for a in at if a["mean"] is not None]
    ring = (f'<div class="eq-score"><span class="eq-ring"><b>{s}%</b></span><span>{n} reviews</span></div>' if s is not None else "")
    lines = "".join(f'<li><span>{e(a["label"])}</span>{bar(a["level"], True)}<em>{e(a["word"])}</em></li>' for a in have[:3])
    figs = list((p.get("maker_figures") or {}).items())[:3]
    mfig = ("" if lines or not figs else
            f'<div class="eq-mfig"><span>{e(p["maker"])}&#8217;s figures</span><dl>' +
            "".join(f"<div><dt>{e(k)}</dt><dd>{e(str(v))}</dd></div>" for k, v in figs) + "</dl></div>")
    who = (f'<p class="eq-who">{e(", ".join(names[:2]))}{f" and {len(names) - 2} more" if len(names) > 2 else ""}</p>' if names else "")
    status = "" if s is not None else f'<p class="eq-wait">{f"{n} review" + ("s" if n != 1 else "") + " so far" if n else "Reviews being gathered"}</p>'
    data = " ".join(f'data-{a["k"]}="{a["level"]}"' for a in at)
    return (f'<li class="eq-card" data-kind="{p["kind"]}" data-score="{s if s is not None else -1}" data-pros="{used50}" data-name="{e(p["name"].lower())}" {data}>'
            f'<a href="/equipment/{p["slug"]}.html"><div class="eq-card-head"><div><span class="eq-maker">{e(p["maker"])}</span>'
            f'<h3>{e(p["name"])}</h3><span class="eq-type">{e(p.get("type", ""))}</span></div>{ring}</div>'
            f'{f"<ul class={chr(34)}eq-mini{chr(34)}>{lines}</ul>" if lines else ""}{mfig}{status}'
            + (f'<div class="eq-pros"><p><b>{used50}</b> of the world top {TOP} women and men use it</p>{who}</div>' if used50 else f'<div class="eq-pros"><p>No top-{TOP} player confirmed yet</p></div>')
            + '</a></li>')


def build(page, site, rankings, roster_urls, guides_kit=None):
    products = load_products()
    if not products:
        return []
    os.makedirs(os.path.join(ROOT, "equipment"), exist_ok=True)
    for old in glob.glob(os.path.join(ROOT, "equipment", "*.html")):
        os.remove(old)
    players, users = setups(products, rankings, roster_urls)
    top = [pl for pl in players if pl["rank"] and pl["rank"] <= TOP]
    urls = []
    today = dt.date.today().isoformat()

    def who(pl):
        nm = f'<a href="{e(pl["url"])}">{e(pl["name"])}</a>' if pl.get("url") else e(pl["name"])
        return nm

    info = {}
    for slug, p in products.items():
        sc, at = score(p), attrs(p)
        u = users.get(slug, [])
        used50 = len({pl["slug"] for pl, _ in u if pl["rank"] and pl["rank"] <= TOP})
        info[slug] = (sc, at, u, used50)

    # ---- product pages
    for slug, p in products.items():
        sc, at, u, used50 = info[slug]
        s, pos, n = sc
        neg = n - pos
        shop = [r for r in p["reviews"] if not r.get("independent")]
        rev_sorted = sorted(p["reviews"], key=lambda r: r.get("date") or "", reverse=True)

        def rrow(r):
            v = r.get("verdict")
            cls = "pos" if v == "positive" and r.get("independent") else "neg" if v == "negative" and r.get("independent") else "nc"
            mark = {"pos": "+", "neg": "−", "nc": "·"}[cls]
            q = f'<q>{e(r["quote"])}</q>' if r.get("quote") else ""
            note = "" if r.get("independent") else " · shop or sponsored review, not counted"
            return (f'<li class="eq-rev {cls}"><span class="eq-mark" aria-label="{e(v or "")}">{mark}</span><div>{q}'
                    f'<p class="meta"><a href="{e(r["url"])}" rel="noopener">{e(r["source"])}</a> · {"Video" if r.get("kind") == "video" else "Written"} review'
                    f'{" · " + e(short_date(r["date"])) if r.get("date") else ""}{note}</p></div></li>')
        reviews_html = "".join(rrow(r) for r in rev_sorted)
        shown = [a for a in at if a["mean"] is not None]
        plays = "".join(f'<li><span class="eq-al">{e(a["label"])}</span>{bar(a["level"])}<span class="eq-aw"><b>{e(a["word"])}</b>'
                        f'{(" · " + str(a["n"]) + (" reviews" if a["n"] != 1 else " review")) if a["n"] else ""}</span></li>' for a in shown)
        if not shown:
            plays = (f'<li class="eq-none">Speed, {"spin, " if p["kind"] == "rubber" else ""}control and the rest appear here once {MIN_ATTR} independent reviews rate them. '
                     f'The reviews collected so far give a verdict without rating them.</li>' if any(r.get("independent") for r in p["reviews"]) else
                     f'<li class="eq-none">Speed, {"spin, " if p["kind"] == "rubber" else ""}control and the rest appear here once {MIN_ATTR} independent reviews rate them.</li>')
        figs = "".join(f"<dt>{e(k)}</dt><dd>{e(str(v))}</dd>" for k, v in (p.get("maker_figures") or {}).items())
        specs = "".join(f"<dt>{e(k)}</dt><dd>{e(str(v))}</dd>" for k, v in (p.get("specs") or []))
        merged = {}
        for pl, side in u:   # one row per player: "Forehand and backhand"
            merged.setdefault(pl["slug"], [pl, []])[1].append(side)
        u_sorted = sorted(((pl, sides) for pl, sides in merged.values()), key=lambda x: (x[0]["rank"] or 999, x[0]["name"]))
        users_html = "".join(f'<li><span class="eq-rk">{("No " + str(pl["rank"])) if pl["rank"] else ""}</span><span>{who(pl)} <span class="meta">{e(pl.get("nat") or "")}</span>'
                             f'<span class="eq-side">{e(" and ".join(SIDE_WORD[x] for x in side).capitalize())}{" · " + ("women" if pl["g"] == "W" else "men") if pl["rank"] else ""}</span></span>'
                             f'<span class="meta">{e(short_date(pl["confirmed"]))}{srclink(pl.get("source"))}</span></li>'
                             for pl, side in u_sorted)
        badges = []
        if p["kind"] == "rubber" and (p.get("ittf") or {}).get("approved"):
            badges.append(f'<a class="eq-badge ok" href="{e(p["ittf"].get("url", "#"))}" rel="noopener">ITTF approved</a>')
        if p.get("released"):
            badges.append(f'<span class="eq-badge">Released {e(str(p["released"]))}</span>')
        score_box = (f'<div class="eq-crit"><span class="eq-lab">Critics</span><b>{s}%</b><span>positive, from {n} independent reviews</span></div>' if s is not None else
                     f'<div class="eq-crit none"><span class="eq-lab">Critics</span><b>–</b><span>{"Not enough independent reviews yet" if n else "Reviews being gathered"}{f" ({n} so far)" if n else ""}</span></div>')
        pros_box = (f'<a class="eq-usebox" href="#users"><b>{used50}</b><span>of the world top {TOP} women and men use it</span></a>' if used50 else "")
        summary = f'<p class="lede">{e(p["summary"])}</p>' if p.get("summary") else ""
        # "At a glance": a plain account built only from the data on this page (no claims of Eleven's own)
        hard = next((v for k, v in (p.get("specs") or []) if k.lower().startswith("sponge hardness")), None)
        sides = {}
        for pl, side in u:
            if pl["rank"] and pl["rank"] <= TOP:
                for x in side if isinstance(side, list) else [side]:
                    sides[x] = sides.get(x, 0) + 1
        ranked = [pl for pl, _ in sorted(merged_pre(u), key=lambda x: x[0]["rank"] or 999) if pl["rank"] and pl["rank"] <= TOP] if u else []
        g1 = f'{e(p["maker"])}&#8217;s {e(p["name"])} is {"an" if (p.get("type") or "x")[0].lower() in "aeiou" else "a"} {e(lc1(p.get("type") or ("rubber" if p["kind"] == "rubber" else "blade")))}' + (f' with a {e(hard)} sponge' if hard else "") + "."
        if used50:
            nm = ", ".join(e(pl["name"]) for pl in ranked[:3])
            sd = " and ".join(f'{c} on the {SIDE_WORD[k].lower()}' for k, c in sides.items() if k in ("forehand", "backhand"))
            g1 += f' {used50} of the world top {TOP} women and men use it{f" ({sd})" if sd and p["kind"] == "rubber" else ""}, including {nm}.'
        if n:
            g1 += f' Eleven has counted {n} independent review{"s" if n != 1 else ""} so far: {pos} positive, {n - pos} negative.'
        glance = f'<p class="eq-glance">{g1}</p>' if not p.get("summary") else ""
        kind_word = "Rubbers" if p["kind"] == "rubber" else "Blades"
        body = f"""<main class="wrap eq-page">
<nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> / <a href="/equipment/">Equipment</a> / <a href="/equipment/#{p["kind"]}s">{kind_word}</a></nav>
<div class="eq-top"><div>
<p class="eq-kicker">{e(p["maker"])} · {e(p.get("type", ""))}</p>
<h1>{e(p["name"])}</h1>
{summary}{glance}
<div class="eq-badges">{"".join(badges)}</div>
</div>
<aside class="eq-scores">{score_box}{pros_box}</aside></div>

<section class="hub-sec"><h2 class="section-title">How it plays</h2>
<p class="small">From the reviews below; each line shows how many reviews it rests on. The maker's own figures use its own scale, so they sit apart.</p>
<div class="eq-plays"><ul class="eq-attrs">{plays}</ul>
{f'<div class="eq-figs"><h3>{e(p["maker"])}&#8217;s figures</h3><dl>{figs}</dl><p class="small">{e(p.get("maker_scale", ""))}{srclink(p.get("maker_url"), "maker&#8217;s page")}</p></div>' if figs else ""}</div></section>

<div class="eq-two">
<section class="hub-sec" id="reviews"><h2 class="section-title">The reviews</h2>
<p class="small">{f"{pos} positive, {neg} negative. " if n else ""}{"Shop and sponsored reviews are shown but not counted. " if shop else ""}Each links to the full review.</p>
{f'<ul class="eq-revs">{reviews_html}</ul>' if reviews_html else '<p>No reviews collected yet. Eleven adds published reviews every week.</p>'}
</section>
<section class="hub-sec" id="users"><h2 class="section-title">Who uses it</h2>
<p class="small">Ranked players with a source for their setup and the date it was confirmed.</p>
{f'<ul class="eq-users">{users_html}</ul>' if users_html else '<p>No ranked player is confirmed using it yet.</p>'}
</section></div>

{f'<section class="hub-sec"><h2 class="section-title">The maker&#8217;s details</h2><dl class="eq-specs">{specs}</dl></section>' if specs else ""}
<p class="small eq-foot"><a href="/equipment/">All blades and rubbers</a> · <a href="/equipment/pros.html">What the pros use</a> · <a href="/guide/#kit">Equipment guides</a></p>
</main>"""
        url = f"{site}/equipment/{slug}.html"
        # Search (Tom, 22 December 2026): rank for what only Eleven has, the critics' score and which top players use it.
        # Indexed once a page has a critics' score or three top-100 users; thinner pages wait (AdSense refused thin pages).
        indexable = s is not None or used50 >= 3
        names = [pl["name"] for pl, _ in u_sorted if pl["rank"] and pl["rank"] <= TOP]
        names = list(dict.fromkeys(names))
        used = (f"used by {', '.join(names[:3])}{' and ' + str(len(names) - 3) + f' more of the world top {TOP}' if len(names) > 3 else ''}" if names else "")
        lead = f"{s}% positive from {n} independent reviews" + (f", {used}" if used else "") if s is not None else used
        desc = (f"{p['maker']} {p['name']}: {lead}. " if lead else f"{p['maker']} {p['name']}. ") + "How it plays for speed, spin and control, and the maker's details."
        title = (f"{p['maker']} {p['name']} review: {s}% critics' score, speed, spin and who uses it" if s is not None
                 else f"{p['maker']} {p['name']}: which pros use it, speed, spin and reviews")
        crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Equipment", "item": f"{site}/equipment/"},
            {"@type": "ListItem", "position": 2, "name": f"{p['maker']} {p['name']}", "item": url}]}
        head = f'<script type="application/ld+json">{json.dumps(crumbs, ensure_ascii=False)}</script>'
        open(os.path.join(ROOT, "equipment", f"{slug}.html"), "w", encoding="utf-8").write(
            page(f"{title} | Eleven", desc[:300], url, body, extra_head=head,
                 robots=None if indexable else "noindex, follow"))
        if indexable:
            urls.append((url, p.get("checked", today)))

    # ---- the hub
    order = sorted(products, key=lambda k: (-(info[k][0][0] if info[k][0][0] is not None else -1), -info[k][3], products[k]["name"]))
    def top_names(k):
        return list(dict.fromkeys(pl["name"] for pl, _ in sorted(info[k][2], key=lambda x: x[0]["rank"] or 999) if pl["rank"] and pl["rank"] <= TOP))
    cards = "".join(card(products[k], info[k][0], info[k][3], info[k][1], top_names(k)) for k in order)
    reviewed = sum(1 for k in products if info[k][0][0] is not None)
    lvl_opts = '<option value="0">Any</option><option value="3">Medium and above</option><option value="4">High and above</option><option value="5">Very high</option>'
    tw, tm = sum(1 for pl in top if pl["g"] == "W"), sum(1 for pl in top if pl["g"] == "M")
    body = f"""<main class="wrap eq-home">
<section class="sched-head"><div><h1>Equipment</h1>
<p class="lede">Blades and rubbers rated by the published reviews, profiled for speed, spin and control, and matched to the world&#8217;s best players who use them.</p></div></section>
<form class="eq-filters" aria-label="Filter blades and rubbers" onsubmit="return false">
<div class="eq-kinds" role="group" aria-label="Show"><button type="button" data-k="rubber" aria-pressed="true">Rubbers</button><button type="button" data-k="blade" aria-pressed="false">Blades</button></div>
<label>Speed <select data-f="speed">{lvl_opts}</select></label>
<label class="rub-only">Spin <select data-f="spin">{lvl_opts}</select></label>
<label>Control <select data-f="control">{lvl_opts}</select></label>
<label class="eq-sort">Sort <select data-sort><option value="pros">Used by the pros</option><option value="score">Critics&#8217; score</option><option value="name">Name</option></select></label>
</form>
<p class="small eq-count" aria-live="polite"></p>
<ul class="eq-cards" id="eq-cards">{cards}</ul>
<section class="eq-pros-band"><div><p class="eq-kicker">What the pros use</p><h2>The blades and rubbers of the world top {TOP}, women and men</h2>
<p>{tw} women&#8217;s and {tm} men&#8217;s setups confirmed so far, each with a source and a date.</p><a class="eq-btn" href="/equipment/pros.html">See the full list</a></div></section>
<p class="small">How the scores work: each published review is read and counted as positive or negative; the critics&#8217; score is the share that are positive, shown once there are {MIN_SCORE} independent reviews. Shop and sponsored reviews are listed but not counted. Speed, spin and the other attributes come from what each review says, shown once {MIN_ATTR} reviews cover them. {reviewed} of {len(products)} products have a score so far.</p>
</main>
<script>
(function(){{var L=document.getElementById('eq-cards'),c=[].slice.call(L.children),k='rubber',f=document.querySelector('.eq-filters'),n=document.querySelector('.eq-count');
try{{var h=location.hash.replace('#','');if(h==='blades')k='blade';}}catch(x){{}}
function run(){{var s=f.querySelector('[data-sort]').value,sel=[].slice.call(f.querySelectorAll('[data-f]')),shown=0;
c.sort(function(a,b){{if(s==='name')return a.dataset.name<b.dataset.name?-1:1;return (+b.dataset[s])-(+a.dataset[s])||(+b.dataset.pros)-(+a.dataset.pros);}});
c.forEach(function(x){{var ok=x.dataset.kind===k;sel.forEach(function(q){{var v=+q.value;if(v&&!(+(x.dataset[q.dataset.f]||0)>=v))ok=false;}});x.hidden=!ok;if(ok)shown++;L.appendChild(x);}});
f.querySelectorAll('.eq-kinds button').forEach(function(b){{b.setAttribute('aria-pressed',b.dataset.k===k);}});
f.querySelectorAll('.rub-only').forEach(function(x){{x.hidden=k!=='rubber';}});
n.textContent=shown+(k==='rubber'?' rubbers':' blades')+(sel.some(function(q){{return +q.value;}})?' match. Filters use the reviews, so products still waiting for reviews drop out.':'');}}
f.addEventListener('change',run);f.querySelectorAll('.eq-kinds button').forEach(function(b){{b.addEventListener('click',function(){{k=b.dataset.k;try{{history.replaceState(null,'','#'+k+'s');}}catch(x){{}}run();}});}});run();}})();
</script>"""
    open(os.path.join(ROOT, "equipment", "index.html"), "w", encoding="utf-8").write(
        page("Table tennis equipment: blade and rubber reviews, ratings and what the pros use | Eleven",
             "Blades and rubbers rated from the published reviews, with speed, spin and control profiles and the setups of the world's top table tennis players.",
             f"{site}/equipment/", body))
    urls.append((f"{site}/equipment/", today))

    # ---- what the pros use
    def counts(g, side):
        tally, known = {}, 0
        for pl in top:
            if pl["g"] != g or side not in pl["slots"]:
                continue
            known += 1
            text, pid = pl["slots"][side]
            key = pid or "raw:" + norm(text)
            t = tally.setdefault(key, [0, products[pid]["name"] if pid else text, pid])
            t[0] += 1
        return sorted(tally.values(), key=lambda t: (-t[0], t[1])), known

    blocks = []
    for side, label in (("forehand", "Forehand rubbers"), ("backhand", "Backhand rubbers"), ("blade", "Blades")):
        cols = []
        for g, gl in (("W", "Women"), ("M", "Men")):
            rows, known = counts(g, side)
            mx = rows[0][0] if rows else 1
            lis = "".join(f'<li><span>{plink(pid, nm)}</span>'
                          f'<span class="eq-hbar"><i style="width:{round(100 * c / mx)}%"></i></span><b>{c}</b></li>' for c, nm, pid in rows[:8])
            cols.append(f'<div><h3>{gl}<span class="meta">{known} of {TOP} confirmed</span></h3>{('<ol class="eq-count-list">' + lis + '</ol>') if lis else "<p>None confirmed yet.</p>"}</div>')
        blocks.append(f'<section class="hub-sec" id="{side}"><h2 class="section-title">{label}</h2><div class="eq-gcols">{"".join(cols)}</div></section>')

    def cell(pl, side):
        if side not in pl["slots"]:
            return '<td class="meta">–</td>'
        text, pid = pl["slots"][side]
        return f'<td>{plink(pid, text)}</td>'
    tables = []
    for g, gl in (("W", "Women"), ("M", "Men")):
        rows = sorted([pl for pl in top if pl["g"] == g], key=lambda pl: pl["rank"])
        trs = "".join(f'<tr id="{e(pl["slug"])}"><td>{pl["rank"]}</td><td>{who(pl)} <span class="meta">{e(pl.get("nat") or "")}</span></td>{cell(pl, "blade")}{cell(pl, "forehand")}{cell(pl, "backhand")}'
                      f'<td class="meta">{e(short_date(pl["confirmed"]))}{srclink(pl.get("source"))}</td></tr>' for pl in rows)
        tables.append(f'<div><h3>{gl}</h3><div class="table-scroll"><table class="eq-table"><thead><tr><th scope="col">Rank</th><th scope="col">Player</th><th scope="col">Blade</th><th scope="col">Forehand</th><th scope="col">Backhand</th><th scope="col">Confirmed</th></tr></thead><tbody>{trs}</tbody></table></div></div>')
    body = f"""<main class="wrap eq-pros-page">
<nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> / <a href="/equipment/">Equipment</a> / What the pros use</nav>
<section class="sched-head"><div><h1>What the pros use</h1>
<p class="lede">The blades and rubbers of the world top {TOP} women and men. Every setup has a source and the date it was last confirmed; players whose setup can&#8217;t be confirmed are left out rather than guessed.</p></div></section>
<nav class="eq-jump" aria-label="On this page"><a href="#forehand">Forehand rubbers</a><a href="#backhand">Backhand rubbers</a><a href="#blade">Blades</a><a href="#setups">Every setup</a></nav>
{"".join(blocks)}
<section class="hub-sec" id="setups"><h2 class="section-title">Every setup</h2><div class="eq-gcols">{"".join(tables)}</div>
<p class="small">Players change rubbers often and some use custom blades, so a setup can go out of date between checks. Rankings from {e(str((rankings or {}).get("date", "")))}.</p></section>
</main>"""
    open(os.path.join(ROOT, "equipment", "pros.html"), "w", encoding="utf-8").write(
        page("What the pros use: the blades and rubbers of the top 100 table tennis players | Eleven",
             f"The bats of the world's best table tennis players: blade, forehand and backhand rubber for the top {TOP} women and men, from {top[0]['name'] if top else 'the No 1'} down, each with a source and date.",
             f"{site}/equipment/pros.html", body))
    urls.append((f"{site}/equipment/pros.html", today))
    return urls
