"""Competition pages: one Wikipedia-style page per recurring competition (World Championships, Olympic Games,
Mixed Team World Cup, WTT Finals, each Grand Smash and so on), at /competitions/<slug>.

Each competition is a file in data/competitions/<slug>.json (format below). Editions Eleven has an event page for
(data/events.json, found with "match", a regular expression on the event id, or "series") fill themselves in:
champions from the draw, host city and venue, prize money and ranking points. Older editions are entered by hand in
"editions"; a hand-entered year always wins over the automatic one, so a wrong draw can be corrected.

{
  "slug": "world-championships", "name": "World Table Tennis Championships", "short": "World Championships",
  "kicker": "Majors", "tier": "world", "organiser": "ITTF", "founded": "1926", "frequency": "...",
  "match": "^world-championships-\\d{4}$",   (or "series": "WTT Grand Smash"; "parent": "<slug>" for a Grand Smash)
  "children": ["singapore-smash", ...],       (an overview page lists its members' winners)
  "columns": ["Men's singles", "Women's singles", ...],   (winners table, in this order)
  "summary": ["paragraph", ...], "facts": [["Format", "..."], ...],
  "editions": [{"year": "1926", "city": "London", "country": "England", "venue": "Memorial Hall",
                "champions": {"Men's singles": "Roland Jacobi|HUN", "Men's doubles": "A|HUN / B|HUN", "Men's team": "Hungary|HUN"},
                "note": "..."}],
  "history": [{"h": "heading", "p": ["paragraph", ...]}],
  "sources": [{"name": "...", "url": "..."}]
}
Champion strings: "Name|NAT", doubles "Name|NAT / Name|NAT". Text fields take **bold** and [links](/path).

Header images: img/posters/comp-<slug>.jpg, drawn in the livery of the competition's latest edition with no dates,
venue or year (python3 tools/build_competitions.py --posters; needs Playwright, run locally or in an update run).
"""
import datetime
import collections, glob, html, json, os, re, sys

sys.path.insert(0, os.path.dirname(__file__))
import build_events, components

e = html.escape
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DIR = os.path.join(ROOT, "data", "competitions")


def load_all():
    out = []
    for f in sorted(glob.glob(os.path.join(DIR, "*.json"))):
        c = json.load(open(f, encoding="utf-8"))
        c.setdefault("slug", os.path.basename(f)[:-5])
        out.append(c)
    return out


def _md(s):
    return build_events._md(s)


def hubs_for(c, events):
    """Eleven's event pages that are editions of this competition, oldest first."""
    if c.get("match"):
        rx = re.compile(c["match"])
        hs = [ev for ev in events if rx.search(ev["id"])]
    elif c.get("series"):
        hs = [ev for ev in events if ev.get("series") == c["series"]]
    else:
        hs = []
    return sorted(hs, key=lambda ev: ev.get("start") or ev.get("end") or str(ev.get("year")))


def next_edition(c, comps, events, today):
    """The next (or current) edition with an Eleven page: (label, event), or None."""
    hs = list(hubs_for(c, events))
    for k in c.get("children") or []:
        hs += hubs_for(next((x for x in comps if x["slug"] == k), {}), events)
    hs = sorted((ev for ev in hs if (ev.get("end") or ev.get("start") or "") >= today and ev.get("start")), key=lambda ev: ev["start"])
    if not hs:
        return ("Next edition: " + c["next"], None) if c.get("next") else None
    ev = hs[0]
    d = datetime.date.fromisoformat(ev["start"])
    place = ev.get("city") or ""
    if ev.get("country") == "To be announced" or place in ("Europe", "United States", ""):
        place = "host city TBC"   # placeholder pages carry a country or region, not a city
    when = f"{d.strftime('%B %Y')}, {place}" if place == "host city TBC" else f"{place}, {d.strftime('%B %Y')}"
    return ("On now: " if ev["start"] <= today else "Next edition: ") + when, ev


def parse_champ(s):
    """"A|CHN / B|JPN" -> {"name": "A / B", "nat": "CHN/JPN"}"""
    if isinstance(s, dict):
        return s
    parts = [p.strip() for p in str(s).split(" / ")]
    names, nats = [], []
    for p in parts:
        n, _, nat = p.partition("|")
        names.append(n.strip())
        nats.append(nat.strip())
    nat = nats[0] if len(set(nats)) == 1 else "/".join(nats)
    return {"name": " / ".join(names), "nat": nat}


def _norm_event(x):
    x = (x or "").strip()
    x = re.sub(r"(?i)^mixed team$", "Mixed team", x)
    return x[:1].upper() + x[1:].lower().replace("men's", "men's")


def editions(c, events, today):
    """Every edition, newest first: hand-entered years merged with Eleven's event pages."""
    by = {}
    for h in hubs_for(c, events):
        y = str(h.get("year") or (h.get("start") or "")[:4])
        if c.get("split"):   # an overview of several competitions: one row per event, not per year
            y = f'{y}|{h["id"]}'
        ch = {}
        fin = {}
        for x in components.champions(h.get("draw")) or h.get("champions") or []:
            if x.get("champion", {}).get("name"):
                ch[_norm_event(x["event"])] = x["champion"]
                if (x.get("runner_up") or {}).get("name"):
                    fin[_norm_event(x["event"])] = {"runner_up": x["runner_up"], "score": x.get("score") or ("w/o" if x.get("walkover") else "")}
        st = build_events.status(h, today)
        ed = by.setdefault(y, {"year": y.split("|")[0], "champions": {}, "finals": {}, "hubs": []})
        ed["hubs"].append(h)
        ed["finals"].update({k: v for k, v in fin.items() if k not in ed["finals"]})
        ed.setdefault("city", h["city"])
        ed.setdefault("country", h.get("country", ""))
        if h.get("venue"):
            ed.setdefault("venue", h["venue"])
        ed["champions"].update({k: v for k, v in ch.items() if k not in ed["champions"]})
        ed["status"] = st
        ed.setdefault("start", h.get("start"))
    for x in c.get("editions", []):
        y = str(x["year"])
        ed = by.setdefault(y, {"year": y, "champions": {}, "finals": {}, "hubs": []})
        for k in ("city", "country", "venue", "note", "start"):
            if x.get(k):
                ed[k] = x[k]
        for k, v in (x.get("champions") or {}).items():
            ed["champions"][_norm_event(k)] = parse_champ(v)
        for k, v in (x.get("finals") or {}).items():
            ed["finals"][_norm_event(k)] = {"runner_up": parse_champ(v["runner_up"]), "score": v.get("score", "")}
        ed.setdefault("status", "past")
    return sorted(by.values(), key=lambda d: (d["year"], d.get("start") or ""), reverse=True)


def final_line(f):
    if not f:
        return ""
    sc = f' {e(f["score"])}' if f.get("score") else ""
    return f'<span class="cp-fin">bt {e(f["runner_up"]["name"])}{sc}</span>'



def who(ch, link=True):
    if not ch:
        return '<span class="cp-none">–</span>'
    nats = (ch.get("nat") or "").split("/")
    names = ch["name"].split(" / ")
    if len(names) == len(nats) and len(names) > 1:
        return " / ".join(f'{components.flag(n)}{e(m)}' for m, n in zip(names, nats))
    return f'{components.flag(nats[0])}{e(ch["name"])}'


def columns(c, eds):
    if c.get("columns"):
        return c["columns"]
    seen = []
    for ed in eds:
        for k in ed["champions"]:
            if k not in seen:
                seen.append(k)
    order = ["Men's singles", "Women's singles", "Men's doubles", "Women's doubles", "Mixed doubles", "Men's team", "Women's team", "Mixed team"]
    return sorted(seen, key=lambda k: order.index(k) if k in order else 99)


def winners_table(c, eds, cols):
    rows = []
    for ed in eds:
        hub = ed["hubs"][0] if ed["hubs"] else None
        yr = f'<a href="/events/{hub["id"]}.html">{e(ed["year"])}</a>' if hub else e(ed["year"])
        where = (f'<a href="/competitions/{e(ed["comp"])}.html">{e(ed["comp_name"])}</a><span class="cp-ctry">' + e(ed.get("city", "")) + "</span>") if ed.get("comp") else e(ed.get("city", ""))
        if ed.get("country") and ed.get("country") != ed.get("city"):
            where += f'<span class="cp-ctry">{e(ed["country"])}</span>'
        if ed.get("status") in ("next", "now") and not ed["champions"]:
            cells = f'<td colspan="{len(cols)}" class="cp-up">{"On now" if ed["status"] == "now" else "Coming up"}: {e(build_events.dates(hub)) if hub else ""}</td>'
        elif ed.get("note") and not ed["champions"]:
            cells = f'<td colspan="{len(cols)}" class="cp-up">{_md(ed["note"])}</td>'
        else:
            cells = "".join(f"<td>{who(ed['champions'].get(k))}{final_line(ed['finals'].get(k)) if c.get('finals', True) else ''}</td>" for k in cols)
        note = f'<tr class="cp-note"><td></td><td colspan="{len(cols) + 1}">{_md(ed["note"])}</td></tr>' if ed.get("note") and ed["champions"] else ""
        rows.append(f'<tr><th scope="row">{yr}</th><td class="cp-where">{where}</td>{cells}</tr>{note}')
    head = "".join(f"<th scope=\"col\">{e(k)}</th>" for k in cols)
    return (f'<div class="cp-scroll"><table class="cp-table"><thead><tr><th scope="col">Year</th><th scope="col">Host</th>{head}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def records(eds, cols):
    """Most titles by player and by country, worked out from the winners table."""
    players, nations, per = collections.Counter(), collections.Counter(), {}
    natof = {}
    for ed in eds:
        for k, ch in ed["champions"].items():
            if k not in cols or not ch or k.lower().startswith("third"):
                continue
            team = "team" in k.lower()
            names = [ch["name"]] if team else ch["name"].split(" / ")
            nats = (ch.get("nat") or "").split("/")
            for i, n in enumerate(names):
                if not team:
                    players[n] += 1
                    natof[n] = nats[i] if i < len(nats) else nats[0]
                    per.setdefault(k, collections.Counter())[n] += 1
            for nt in set(nats if not team else nats[:1]):
                if nt:
                    nations[nt] += 1
    out = []
    top = [(n, k) for n, k in players.most_common(10) if k >= 2]
    if top:
        out.append('<div class="cp-rec"><h3>Most titles, all events</h3><ol>' + "".join(
            f'<li>{components.flag(natof.get(n, ""))}{e(n)} <b>{k}</b></li>' for n, k in top) + "</ol></div>")
    for k in cols:
        if "singles" in k.lower() and per.get(k):
            best = [(n, x) for n, x in per[k].most_common(5) if x >= 2]
            if best:
                out.append(f'<div class="cp-rec"><h3>Most {e(k.lower())} titles</h3><ol>' + "".join(
                    f'<li>{components.flag(natof.get(n, ""))}{e(n)} <b>{x}</b></li>' for n, x in best) + "</ol></div>")
    if nations:
        import teams
        nm = lambda n: {"YUG": "Yugoslavia", "URS": "Soviet Union", "TCH": "Czechoslovakia", "FRG": "West Germany", "GDR": "East Germany", "COR": "Korea (unified team)", "SAA": "Saar"}.get(n) or teams.team_name(n)
        out.append('<div class="cp-rec"><h3>Titles by country</h3><ol>' + "".join(
            f'<li>{components.flag(n)}{e(nm(n))} <b>{k}</b></li>' for n, k in nations.most_common(10)) + "</ol></div>")
    return f'<div class="cp-recs">{"".join(out)}</div>' if out else ""


def prize_trend(eds):
    P = build_events._prizes()
    rows = []
    for ed in eds:
        for h in ed["hubs"]:
            rec = P.get(str(h.get("wtt_id") or "")) or {}
            total = rec.get("total") or h.get("prize_total")
            if total:
                cur = rec.get("currency") or h.get("prize_currency") or "US$"
                rows.append(f'<tr><th scope="row"><a href="/events/{h["id"]}.html">{e(ed["year"])}</a></th><td>{e(h["city"])}</td><td>{cur}{total:,}</td></tr>')
    if len(rows) < 2:
        return ""
    return ('<h3 class="cp-sub">Prize fund by edition</h3><div class="cp-scroll"><table class="cp-table cp-narrow"><thead><tr><th>Year</th><th>Host</th><th>Total prize fund</th></tr></thead><tbody>'
            + "".join(rows) + "</tbody></table></div>")


def header_img(c):
    p = os.path.join(ROOT, "img", "posters", f'comp-{c["slug"]}.jpg')
    return f'/img/posters/comp-{c["slug"]}.jpg' if os.path.exists(p) else ""


def page(c, comps, events, items, today):
    """items: (story, url, published, byline) for every story about any edition, newest first."""
    eds = editions(c, events, today)
    if c.get("children"):
        members = [x for x in comps if x["slug"] in c["children"]]
        for ed in eds:
            for h in ed["hubs"]:
                k = competition_of(h, members)
                if k:
                    ed["comp"], ed["comp_name"] = k["slug"], k.get("short") or k["name"]
    cols = columns(c, eds)
    past = [d for d in eds if d["champions"]]
    upcoming = [d for d in reversed(eds) if d.get("status") in ("next", "now") and d["hubs"]]
    nxt = upcoming[0]["hubs"][0] if upcoming else None
    latest = past[0] if past else None
    img = header_img(c)
    hero = (f'<figure class="hub-poster"><img src="{img}" alt="{e(c["name"])}: Eleven competition artwork" width="1600" height="900"></figure>' if img else "")
    first = min((d["year"] for d in eds), default=c.get("founded", ""))

    summary = "".join(f"<p>{_md(p)}</p>" for p in c.get("summary", []))
    cur = ""
    if latest and not c.get("children"):
        cards = "".join(f'''<div class="champ"><span class="champ-ev">{e(k)}</span><p class="champ-name">{who(latest["champions"][k])}</p></div>'''
                        for k in cols if latest["champions"].get(k))
        lk = f'<a href="/events/{latest["hubs"][0]["id"]}.html">{e(latest["year"])} {e(latest.get("city", ""))}</a>' if latest["hubs"] else f'{e(latest["year"])} {e(latest.get("city", ""))}'
        cur = (f'<section class="hub-sec champs-sec" id="champions"><h2 class="section-title">{"Last champions" if c.get("ended") else "Current champions"}</h2>'
               f'<p class="cp-lede">From the {lk} edition.</p><div class="champs" style="--tier:{build_events.TIERS.get(c.get("tier"), "#17202b")}">{cards}</div></section>')
    ended = f'<p class="cp-ended"><b>No longer held.</b> {_md(c["ended"])}</p>' if c.get("ended") else ""
    about = f'<section class="hub-sec hub-story" id="about"><h2 class="section-title">About</h2>{ended}{summary}</section>' if (summary or ended) else ""

    kids = ""
    if c.get("children"):
        bys = {x["slug"]: x for x in comps}
        li = []
        for s in c["children"]:
            k = bys.get(s)
            if k:
                ke = editions(k, events, today)
                kp = [d for d in ke if d["champions"]]
                li.append(f'<li class="archive-item"><a href="/competitions/{s}.html"><h3>{e(k["name"])}</h3>'
                          f'<p>{e(k.get("tagline", ""))}{" · No longer held" if k.get("ended") else ""}</p><time>{len(kp)} edition{"s" if len(kp) != 1 else ""} played'
                          f'{", latest " + e(kp[0]["year"]) if kp else ""}</time></a></li>')
        kids = f'<section class="hub-sec" id="members"><h2 class="section-title">{e(c.get("children_title", "The events"))}</h2><ul class="archive hub-news">{"".join(li)}</ul></section>'

    win = f'<section class="hub-sec" id="winners"><h2 class="section-title">Winners by year</h2>{winners_table(c, eds, cols)}</section>' if eds else ""
    rec = records(eds, cols)
    rec = f'<section class="hub-sec" id="records"><h2 class="section-title">Records</h2>{rec}<p class="cp-small">Counted from the winners table on this page.</p></section>' if rec else ""

    # Prize money and ranking points: the next edition if its breakdown is out, else the latest one played
    pz_ev = None
    for d in ([upcoming[0]] if upcoming else []) + past:
        for h in d["hubs"]:
            pr, rk, _ = build_events.prize_sec(h, events)
            if pr or rk:
                pz_ev = (h, pr, rk)
                break
        if pz_ev:
            break
    money = ""
    if pz_ev or c.get("prize_note"):
        h, pr, rk = pz_ev or (None, "", "")
        lead = f'<p class="cp-lede">For the <a href="/events/{h["id"]}.html">{e(h["name"])} {e(h["year"])}</a>.</p>' if h else ""
        note = f"<p>{_md(c['prize_note'])}</p>" if c.get("prize_note") else ""
        strip = lambda s: re.sub(r'<section class="hub-sec"[^>]*>|</section>$', "", s)
        money = (f'<section class="hub-sec" id="prize-money"><h2 class="section-title">Prize money and ranking points</h2>{note}{lead}'
                 f'{strip(pr)}{strip(rk)}{prize_trend(eds)}</section>')

    hist = "".join(f'<h3 class="cp-sub">{e(x["h"])}</h3>' + "".join(f"<p>{_md(p)}</p>" for p in x["p"]) for x in c.get("history", []))
    hist = f'<section class="hub-sec hub-story" id="history"><h2 class="section-title">History</h2>{hist}</section>' if hist else ""
    stories = "".join(f'''<li class="archive-item"><a href="{e(url)}"><h3>{e(it.get("title") or it.get("headline"))}</h3>
<p>{e(it.get("standfirst") or it.get("summary", ""))}</p><time>{e(byline)}</time></a></li>''' for it, url, pub, byline in items[:12])
    news = f'<section class="hub-sec" id="news"><h2 class="section-title">News</h2><ul class="archive hub-news">{stories}</ul></section>' if items else ""
    src = "".join(f'<li><a href="{e(s["url"])}" rel="nofollow">{e(s["name"])}</a></li>' for s in c.get("sources", []))
    src = f'<section class="hub-sec" id="sources"><h2 class="section-title">Sources</h2><ul class="cp-src">{src}</ul></section>' if src else ""

    facts = [("Status", "No longer held" if c.get("ended") else ""), ("How often", c.get("how_often") if not c.get("ended") else ""), ("Organiser", c.get("organiser")), ("First held", c.get("founded") or first), ("Held", c.get("frequency")),
             ("Editions", f"{len(past)} played" if past else "")]
    facts += [tuple(x) for x in c.get("facts", [])]
    if latest:
        facts.append(("Latest", f'{latest["year"]}, {latest.get("city", "")}'))
    if nxt:
        facts.append(("Next", f'{build_events.dates(nxt)}, {nxt["city"]}'))
    if c.get("parent"):
        par = next((x for x in comps if x["slug"] == c["parent"]), None)
        if par:
            facts.append(("Part of", f'<a href="/competitions/{par["slug"]}.html">{e(par["name"])}</a>'))
    dl = "".join(f"<dt>{e(k)}</dt><dd>{v if '<a ' in str(v) else _md(str(v))}</dd>" for k, v in facts if v)
    nxt_btn = f'<a class="btn" href="/events/{nxt["id"]}.html">{e(nxt["name"])} {e(nxt["year"])}</a>' if nxt else ""

    secs = [("about", "About", about), ("champions", "Champions", cur), ("members", c.get("children_title", "Events"), kids), ("winners", "Winners", win),
            ("records", "Records", rec), ("prize-money", "Prize money", money), ("history", "History", hist), ("news", "News", news), ("sources", "Sources", src)]
    jump = "".join(f'<a href="#{k}">{v}</a>' for k, v, s in secs if s)
    top = "".join(s for k, _, s in secs[:3] if s)
    below = "".join(s for k, _, s in secs[3:] if s)
    meta = " · ".join(x for x in (f'First held {c.get("founded") or first}' if (c.get("founded") or first) else "", c.get("frequency", "")) if x)
    return f"""<main class="wrap hub comp">
<nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> / <a href="/events/">Tournaments</a> / <a href="/competitions/">Competitions</a></nav>
<div class="hub-top{" has-poster" if hero else ""}">{hero}
<header class="hub-head" style="--tier:{build_events.TIERS.get(c.get("tier"), "#17202b")}">
  <div><p class="hub-kicker">{'<span class="hub-status past">No longer held</span>' if c.get("ended") else ""}<span>{e(c.get("kicker", "Competition"))}</span></p>
  <h1>{e(c["name"])}</h1>
  <p class="hub-meta">{e(meta)}</p></div>
  <div class="hub-actions">{nxt_btn}</div>
</header></div>
<nav class="hub-jump" aria-label="On this page">{jump}</nav>
<div class="hub-grid"><div class="hub-main">
{top}
</div>
<aside class="article-side">
  <section class="panel hub-facts"><h2 class="panel-title">At a glance</h2><dl>{dl}</dl></section>
  <div class="ad ad-side" data-ad="sidebar"></div>
</aside></div>
<div class="hub-full">{below}</div>
</main>"""


# Index order: biggest titles first, within and across sections
RANK = ["olympic-games", "world-championships", "world-team-championships", "world-cup", "mixed-team-world-cup",
        "wtt-finals", "wtt-grand-smash", "china-smash", "singapore-smash", "europe-smash", "united-states-smash",
        "asian-games", "asian-championships", "european-championships", "european-games", "pan-american-games",
        "pan-american-championships", "african-championships", "oceania-championships", "team-world-cup", "saudi-smash"]
GROUP_RANK = ["Majors", "WTT Series", "Grand Smashes", "Continental"]


def index(comps, events, today):
    comps = sorted(comps, key=lambda c: RANK.index(c["slug"]) if c["slug"] in RANK else len(RANK))
    groups = collections.OrderedDict((g, []) for g in GROUP_RANK)
    for c in comps:
        if not c.get("ended"):
            groups.setdefault(c.get("kicker", "Competitions"), []).append(c)
    groups = collections.OrderedDict((g, cs) for g, cs in groups.items() if cs)
    gone = [c for c in comps if c.get("ended")]
    if gone:
        groups["No longer held"] = gone   # retired competitions sit together at the bottom
    out = []
    for g, cs in groups.items():
        li = []
        for c in cs:
            eds = [d for d in editions(c, events, today) if d["champions"]]
            img = header_img(c)
            li.append(f'<li class="evl-row ev-big ev-item"><a href="/competitions/{c["slug"]}.html">'
                      f'{f"<img src={chr(34)}{img}{chr(34)} alt={chr(34)}{chr(34)} loading=lazy width=1600 height=900>" if img else "<span class=ev-noimg></span>"}'
                      f'<span class="ev-txt"><span class="ev-kicker">{e(c.get("kicker", "Competitions"))}</span><span class="ev-name">{e(c["name"])}</span>'
                      f'<span class="ev-city">{e(c.get("tagline", ""))}</span>'
                      f'{(lambda n: f"<span class=ev-next>{e(n[0])}</span>" if n else "")(None if c.get("ended") else next_edition(c, comps, events, today))}</span>'
                      f'<span class="ev-when"><span class="ev-often">{e(c.get("how_often", ""))}</span><span class="ev-dates">{"Since " + e(c.get("founded", "")) if c.get("founded") and not c.get("ended") else ""}{" · " if c.get("founded") and not c.get("ended") and eds else ""}{str(len(eds)) + (" editions" if len(eds) != 1 else " edition") if eds else ""}</span></span></a></li>')
        out.append(f'<div class="ev-month"><h3 class="ev-month-h">{e(g)}</h3><ul class="ev-rows">{"".join(li)}</ul></div>')
    return f"""<main class="wrap"><nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> / <a href="/events/">Tournaments</a> / Competitions</nav>
<section class="sched-head"><div><h1>Competitions</h1><p class="lede">The sport's recurring titles, from the World Championships to the Grand Smashes: every winner, host and record, and links to each edition on Eleven.</p></div></section>
<div class="evl">{"".join(out)}</div></main>"""


def competition_of(ev, comps):
    """The competition an event page belongs to (for its "All editions" link)."""
    for c in comps:
        if c.get("match") and re.search(c["match"], ev["id"]):
            return c
    for c in comps:
        if c.get("series") and ev.get("series") == c["series"] and not c.get("children"):
            return c
    return None


# ---- Header images -------------------------------------------------------------------------------------------

def render_posters(only=None):
    import posters as P
    events = json.load(open(os.path.join(ROOT, "data", "events.json"), encoding="utf-8"))["events"]
    P.assign_variants(events)
    comps = load_all()
    font = os.path.join(ROOT, "tools", "BricolageGrotesque-variable.woff2")
    import base64
    b64 = base64.b64encode(open(font, "rb").read()).decode()
    css = (f"@font-face{{font-family:'Bricolage Grotesque';src:url(data:font/woff2;base64,{b64}) format('woff2');font-weight:200 800;font-stretch:75% 100%}}"
           "html,body{margin:0;background:#000}svg{display:block}")
    # no dates, venue or year on a competition's artwork
    P.date_range = lambda ev: "" if ev.get("_comp") else _dr(ev)
    P.place = lambda ev: "" if ev.get("_comp") else _pl(ev)
    import poster_tiers
    _info = poster_tiers._info
    poster_tiers._info = lambda ev, *a, **k: [] if ev.get("_comp") else _info(ev, *a, **k)   # no dates, venue or events row
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        pg = browser.new_page(viewport={"width": P.W, "height": P.H})
        for c in comps:
            if only and c["slug"] not in only:
                continue
            hs = hubs_for(c, events) or ([ev for ev in events if ev.get("series") == c.get("series")] if c.get("series") else [])
            if c.get("look_event"):
                hs = [ev for ev in events if ev["id"] == c["look_event"]] or hs
            if not hs:
                print("no edition to take the livery from:", c["slug"])
                continue
            base = dict(hs[-1] if not c.get("look_event") else hs[0])
            style = base.get("style") or P.look(base)   # the livery of its latest edition, decided before the year is blanked
            # the big word is the competition, the small line above it the circuit or organiser
            base.update({"_comp": True, "year": "", "city": c.get("poster_title") or c.get("short") or c["name"], "events": "",
                         "venue": "", "series": c.get("poster_kicker") or base.get("series", ""),
                         "name": c.get("poster_name") or c["name"]})
            art = re.sub(r"<text[^>]*>(?:DATES|VENUE|EVENTS|Dates|Venue|Events)</text>", "", P.svg(base, style))   # labels of the empty date row
            pg.set_content(f"<html><head><style>{css} svg{{width:{P.W}px;height:{P.H}px}}</style></head><body>{art}</body></html>")
            pg.evaluate("document.fonts.ready.then(() => document.fonts.size)")
            pg.wait_for_timeout(300)
            pg.screenshot(path=os.path.join(ROOT, "img", "posters", f'comp-{c["slug"]}.jpg'), type="jpeg", quality=84)
            print("artwork:", c["slug"], style)
        browser.close()


def _dr(ev):
    import posters
    return posters.__dict__["_orig_date_range"](ev)


def _pl(ev):
    import posters
    return posters.__dict__["_orig_place"](ev)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--posters"]:
        import posters
        posters._orig_date_range, posters._orig_place = posters.date_range, posters.place
        render_posters(sys.argv[2:] or None)
