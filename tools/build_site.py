"""Builds the article pages, news archive, sitemap and robots.txt.

Cloudflare runs this as the build command on every deploy:  python3 tools/build_site.py
It uses only the Python standard library.

Input:  data/articles/*.json  (one file per full article; merged into main once approved)
Output: news/<slug>.html, news/index.html, data/article-index.json, sitemap.xml, robots.txt, feed.xml
"""
import json, os, glob, html, sys, re, unicodedata, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import components
import build_events
import build_rankings
import build_guides
import explainers
import build_clubs
import build_tags
import build_players
import people
import tags as tagmod

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SITE = os.environ.get("SITE_URL", "https://eleventabletennis.com")
import ledger
ledger.check()   # put back any published story that has gone missing: the archive is permanent
NEWS = json.load(open(os.path.join(ROOT, "data", "news.json"), encoding="utf-8"))
# One byline for everything: no individual writers are named anywhere on the site
TEAM = {"name": "Eleven Team", "bio": "", "photo": "", "colour": "#17202b", "initials": "ET"}
AUTHORS = {"team": TEAM}
EVENTS = build_events.load()
HUBS = {ev["id"]: ev for ev in EVENTS["events"]}
STORY_EVENT = {s["id"]: s["event"] for s in NEWS.get("stories", []) if s.get("event")}


def event_of(a):
    """The hub event an article or story belongs to, if any."""
    return HUBS.get(a.get("event") or STORY_EVENT.get(a.get("story_id"), ""))


def author_of(a):
    return TEAM
e = html.escape

# Self-hosted fonts (fonts/fonts.css, latin, latin-ext and vietnamese subsets): no outside connection before the page draws
FONTS = ('<link rel="preload" href="/fonts/bricolage-grotesque-latin-2ad848.woff2" as="font" type="font/woff2" crossorigin><link rel="preload" href="/fonts/figtree-latin-dab710.woff2" as="font" type="font/woff2" crossorigin><link rel="stylesheet" href="/fonts/fonts.css">')

NAV = """<header class="masthead"><div class="wrap masthead-inner">
<a class="wordmark" href="/" aria-label="Eleven home">Eleven<span class="ball" aria-hidden="true"></span></a>
<nav aria-label="Sections"><ul class="sections">
<li><a href="/">Home</a></li><li><a href="/events/">Tournaments</a></li><li><a href="/rankings.html">Players</a></li><li><a href="/clubs/">Club game</a></li>
<li><a href="/features/">Analysis</a></li><li><a href="/guide/">Guide</a></li>
</ul></nav>
<a class="kofi-btn" href="https://ko-fi.com/11tabletennis" target="_blank" rel="noopener" aria-label="Support Eleven on Ko-fi"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/></svg><span>Support</span></a>
<a class="sx-btn" href="/search.html" data-search-open aria-label="Search Eleven"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m15.5 15.5 5 5"/></svg><span>Search</span></a>
</div></header>"""

FOOT = """<div class="wrap ad-wrap"><div class="ad ad-leader" data-ad="bottom"></div></div>
<aside class="support-strip" aria-label="Support Eleven"><div class="wrap"><svg class="sup-ico" viewBox="0 0 40 40" aria-hidden="true"><circle cx="20" cy="20" r="20" fill="#C2410C"/><g transform="translate(3.8 4.2) scale(.79)"><path d="M13 25h8l1.4 13h-10.8z" fill="#fff" stroke="#17202b" stroke-width=".8"/><path d="M12.7 31.5h8.6l.5 3.5h-9.6z" fill="#2563EB"/><ellipse cx="17" cy="14" rx="12.5" ry="12" fill="#17202b"/><ellipse cx="17" cy="14" rx="12.5" ry="12" fill="none" stroke="#2563EB" stroke-width="1.8"/><path d="M17 20.8c-4-2.6-6.6-5-6.6-7.6a3.3 3.3 0 0 1 6.6-1.2 3.3 3.3 0 0 1 6.6 1.2c0 2.6-2.6 5-6.6 7.6z" fill="#FF6B1A"/><circle cx="33" cy="30" r="4.2" fill="#FDF0E7"/></g></svg><p><b>No betting ads. No selling your data. Just table tennis.</b> Reader support keeps Eleven running. <a href="https://ko-fi.com/11tabletennis" target="_blank" rel="noopener">Support Eleven</a></p></div></aside>
<footer class="footer"><div class="wrap"><p class="foot-mark">Eleven<span class="ball" aria-hidden="true"></span></p>
<nav class="foot-links" aria-label="Footer"><a href="/about.html">About</a><a href="https://ko-fi.com/11tabletennis" target="_blank" rel="noopener">Support Eleven</a><a href="/contact.html?topic=Club%20news">Send us club news</a><a href="/contact.html">Contact</a><a href="/events/">Tournaments</a><a href="/news/">News</a><a href="/guide/">Guide</a><a href="/schedule.html">Calendar</a><a href="/contact.html#advertise">Advertise</a><a href="/corrections.html">Corrections</a><a href="/privacy.html">Privacy</a><a href="/privacy.html" data-consent-open>Privacy settings</a></nav>
<p>Table tennis news, results and fixtures from around the world.</p></div></footer>"""


try:
    from zoneinfo import ZoneInfo
    UK = ZoneInfo("Europe/London")
except Exception:  # no tz database: fall back to UTC
    UK = dt.timezone.utc


def long_date(iso):
    d = dt.date.fromisoformat(iso[:10])
    return f"{d.day} {d:%B %Y}"


def pub_time(a):
    """Publication time in UK time, e.g. '26 October 2026, 16:46'."""
    raw = a.get("published")
    if not raw:
        return long_date(a["date"])
    t = dt.datetime.fromisoformat(raw.replace("Z", "+00:00")).astimezone(UK)
    return f"{t.day} {t:%B %Y}, {t:%H:%M}"



LEAGUE_POSTER = [(r"Champions League", "champions-league"), (r"Bundesliga|TTBL", "bundesliga"), (r"Super League|CTTSL", "super-league"),
                 (r"T\.? ?League", "t-league"), (r"Pro A\b", "pro-a"), (r"MLTT|Major League", "mltt"), (r"\bUTT\b|Ultimate Table Tennis", "utt"), (r"\bKTTP\b|Korea(?:n)? Pro(?:fessional)? (?:Table Tennis )?League", "kttp")]


def fallback_poster(a):
    """The picture a story with no photo, video or event poster shares with: its league's poster or a topic poster, as on the
    homepage (app.js fallbackPic), so every article has an image for Google and for link previews."""
    import re as _re
    text = f'{a.get("title", "")} {a.get("standfirst", "")}'
    if a.get("category") == "Clubs":
        m = next((slug for rx, slug in LEAGUE_POSTER if _re.search(rx, text, _re.I)), "champions-league")
        p = f"img/posters/league-{m}.jpg"
    elif _re.search(r"world (No|ranking)|rankings?\b", a.get("title", ""), _re.I):
        p = "img/posters/topic-rankings.jpg"
    elif a.get("category") == "England":
        p = "img/posters/topic-england.jpg"
    elif a.get("category") == "Equipment":
        p = "img/posters/topic-equipment.jpg"
    else:
        p = "img/posters/topic-news.jpg"
    return f"{SITE}/{p}" if os.path.exists(os.path.join(ROOT, p)) else None


def event_organiser(ev):
    """Who runs the event, for the structured data (Google warns when it is missing)."""
    words = f'{ev.get("series", "")} {ev.get("name", "")}'
    if re.search(r"\bWTT\b|\bSmash\b|\bChampions\b|\bContender\b|\bFeeder\b", words):
        return {"name": "World Table Tennis", "url": "https://www.worldtabletennis.com/"}
    if re.search(r"World (?:Team |Youth |Para )?Championships|World Cup|Mixed Team|ITTF", words):
        return {"name": "International Table Tennis Federation", "url": "https://www.ittf.com/"}
    if re.search(r"European|Europe Top|ETTU", words):
        return {"name": "European Table Tennis Union", "url": "https://www.ettu.org/"}
    return None


def event_summary(ev):
    """One-sentence description of an event page, for the meta description and the structured data."""
    place = ", ".join(x for x in (ev.get("city"), ev.get("country")) if x and x != "To be announced")
    when = build_events.dates(ev)
    td = build_events.teams.load(ev.get("wtt_id")) if ev.get("wtt_id") else None
    n = len((td or {}).get("teams") or {})
    title = f'{ev["name"]} {ev["year"]}'
    if n:
        who = f'{n} national teams of men and women' if "mixed" in (ev.get("series", "") + ev["name"]).lower() else f'{n} national teams'
        past = (ev.get("end") or ev.get("start") or "9") < dt.date.today().isoformat()
        return f'{who} {"played" if past else "play"} the {title}{" in " + place if place else ""}, {when}. Results, group tables and schedule.'
    ev_s = ev.get("events") or "table tennis"
    return f'{title}{" in " + place if place else ""}, {when}: {ev_s[0].lower() + ev_s[1:] if ev_s[:1].isupper() and not ev_s.startswith(("Men", "Women")) else ev_s}. Results, draw, schedule and news.'


def event_performers(ev):
    """The teams at a team event, or the singles players from the entry list (data/entries/<hub id>.json), as schema.org performers."""
    td = build_events.teams.load(ev.get("wtt_id")) if ev.get("wtt_id") else None
    teams = [{"@type": "SportsTeam", "name": t["name"]} for t in sorted(((td or {}).get("teams") or {}).values(), key=lambda t: t["name"])]
    if teams:
        return teams
    try:
        ent = json.load(open(os.path.join(ROOT, "data", "entries", ev["id"] + ".json"), encoding="utf-8"))
    except (OSError, ValueError):
        return []
    withdrawn = set(w.get("name") if isinstance(w, dict) else w for w in ent.get("withdrawn") or [])
    out_ = []
    for lst in ent.get("lists") or []:
        if "singles" not in (lst.get("event") or "").lower():
            continue
        out_ += [{"@type": "Person", "name": p["name"]} for p in lst.get("players") or [] if p.get("name") and p["name"] not in withdrawn]
    return out_[:64]


def event_ld(ev, poster):
    """SportsEvent structured data for a tournament page."""
    if not ev.get("start"):
        return ""
    known = ev.get("country") not in (None, "", "To be announced")
    if not known:
        return ""   # Google requires a location for event markup: leave it out until the host is announced
    ld = {"@context": "https://schema.org", "@type": "SportsEvent", "name": f'{ev["name"]} {ev["year"]}', "sport": "Table tennis",
          "startDate": ev["start"], "endDate": ev.get("end") or ev["start"], "eventStatus": "https://schema.org/EventScheduled",
          "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode", "url": f'{SITE}/events/{ev["id"]}.html',
          "description": event_summary(ev)}
    if ev.get("tickets"):   # optional ticket link in data/events.json
        ld["offers"] = {"@type": "Offer", "url": ev["tickets"], "availability": "https://schema.org/InStock", "validFrom": ev["start"]}
    perf = event_performers(ev)
    if perf:
        ld["performer"] = perf
    if known:
        ld["location"] = {"@type": "Place", "name": ev.get("venue") or ev["city"],
                          "address": {"@type": "PostalAddress", "addressLocality": ev["city"], "addressCountry": ev["country"]}}
    org = event_organiser(ev)
    if org:
        ld["organizer"] = {"@type": "SportsOrganization", **org}
    if poster:
        ld["image"] = [SITE + poster]
    return f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>'


def initials(name):
    return "".join(w[0] for w in name.split())[:2]


def avatar(au, size):
    if au.get("photo"):
        return f'<img class="avatar" src="{e(au["photo"])}" alt="" width="{size}" height="{size}">'
    if au.get("name") == "Eleven Team":   # the house byline: Eleven's ball, not initials
        return (f'<span class="avatar avatar-ball" style="width:{size}px;height:{size}px" aria-hidden="true">'
                f'<span style="width:{size*0.32:.0f}px;height:{size*0.32:.0f}px"></span></span>')
    return (f'<span class="avatar" style="width:{size}px;height:{size}px;font-size:{size*0.4:.0f}px;background:{e(au.get("colour", "var(--ink)"))};color:#fff" '
            f'aria-hidden="true">{e(au.get("initials") or initials(au["name"]))}</span>')


def hero(a):
    cov = feature_cover(a) if a.get("category") == "Features" else None
    if cov:
        return f'<figure class="article-hero feature-cover"><img src="{cov}" alt="{e(a.get("cover", {}).get("label", a["title"]))}" width="1600" height="900"></figure>'
    im = a.get("image") or {}
    ev = event_of(a)
    if im.get("type") != "photo" and ev and build_events.poster(ev):
        return (f'<figure class="article-hero poster">{build_events.picture(ev, ev["name"] + " " + ev["year"] + ": Eleven event poster", "/events/" + ev["id"] + ".html")}'
                f'<figcaption>{build_events.credit(ev)}</figcaption></figure>')
    if not im:
        return ""
    if im["type"] == "photo":
        cap = (e(im["caption"]) + ". " if im.get("caption") else "")
        return (f'<figure class="article-hero photo"><img src="{e(im["url"])}" alt="{e(im.get("alt", ""))}">'
                f'<figcaption>{cap}Photo: <a href="{e(im["page"])}" rel="noopener">{e(im["credit"])}</a>, '
                f'<a href="{e(im["licence_url"])}" rel="noopener">{e(im["licence"])}</a></figcaption></figure>')
    if im["type"] == "cartoon":
        path = os.path.join(ROOT, im["src"])
        svg = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
        return f'<figure class="article-hero art cartoon">{svg}</figure>'
    return ""


SECTIONS = [("/events/", ("/events", "/schedule")), ("/rankings.html", ("/players", "/rankings")), ("/clubs/", ("/clubs",)),
            ("/features/", ("/features",)), ("/guide/", ("/guide",))]


def nav_for(canonical, section=None):
    """The masthead with the current section marked, worked out from the page's address (or `section`, an href from SECTIONS,
    which story pages pass: event reports sit under Tournaments, club stories under Club game, analysis under Analysis).
    Anything else (news, tags) sits under Home."""
    path = "/" + canonical.split("://", 1)[-1].split("/", 1)[-1] if "://" in canonical else canonical
    cur = section or next((href for href, pre in SECTIONS if path.startswith(pre)), "/")
    return NAV.replace(f'<a href="{cur}">', f'<a href="{cur}" aria-current="page">', 1)


def search_kind(canonical):
    """Which section a page goes under in site search (build_search.py), or None to leave it out:
    index and list pages, tags, the homepage and the info pages stay out so results point at the real page."""
    path = "/" + canonical.split("://", 1)[-1].split("/", 1)[-1] if "://" in canonical else canonical
    rules = ((r"/news/(?!page-\d)[^/]+$", "News"), (r"/guide/[^/]+$", "Guide"), (r"/players/[^/]+$", "Players"),
             (r"/events/[^/]+\.html$", "Tournaments"), (r"/clubs/(?!index)[^/]+$", "Club game"), (r"/rankings(\.html)?$", "Players"))
    return next((k for pat, k in rules if re.match(pat, path)), None)


def search_mark(body, head, kind, when=None):
    """Mark a page's main content for the full-text index (Pagefind) and file it under a section."""
    if '<article class="article"' in body:
        body = body.replace('<article class="article"', '<article class="article" data-pagefind-body', 1)
    else:
        body = re.sub(r"<main\b", "<main data-pagefind-body", body, count=1)
    head += f'<meta data-pagefind-filter="section[content]" content="{e(kind)}">'
    if when:
        try:
            d = dt.datetime.fromisoformat(when.replace("Z", "+00:00"))
            head += (f'<meta data-pagefind-meta="date[content]" content="{d.day} {d:%b %Y}">'
                     f'<meta data-pagefind-sort="date[content]" content="{d:%Y-%m-%d}">')
        except ValueError:
            pass
    return body, head


def page(title, desc, canonical, body, extra_head="", news_cur=False, og_image=None, og_type="website", robots=None, search=None, search_date=None, section=None):
    kind = search if isinstance(search, str) else (None if search is False or (robots and "noindex" in robots) else search_kind(canonical))
    if kind:
        body, extra_head = search_mark(body, extra_head, kind, search_date)
    og_img = f'<meta property="og:image" content="{e(og_image)}">' if og_image else ""
    return f"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">{f'<meta name="robots" content="{robots}">' if robots else ""}
<link rel="canonical" href="{e(canonical)}">
<meta property="og:type" content="{og_type}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(canonical)}"><meta property="og:site_name" content="Eleven">{og_img}
<meta name="twitter:card" content="summary_large_image">
<link rel="alternate" type="application/rss+xml" title="Eleven" href="/feed.xml">
<link rel="icon" href="/favicon.ico" sizes="48x48"><link rel="icon" href="/img/icons/favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/img/icons/apple-touch-icon.png"><link rel="manifest" href="/site.webmanifest"><meta name="theme-color" content="#17202b">
{FONTS}
<link rel="stylesheet" href="/img/flags/flags.css?v=1">
<link rel="stylesheet" href="/styles.css">
<link rel="stylesheet" href="/search.css">
<script src="/prefs.js"></script>
{extra_head}
<meta name="google-adsense-account" content="ca-pub-7633315595642330">
<script src="/consent.js" defer></script>
</head>
<body>
{nav_for(canonical, section)}
<section class="ticker" aria-label="Latest scores"><div class="wrap ticker-inner" id="ticker"></div></section>
<div class="wrap ad-wrap"><div class="ad ad-leader" data-ad="top"></div></div>
{body}
{FOOT}
<script src="/localtime.js" defer></script>
<script src="/fixtures.js"></script>
<script src="/widgets.js"></script>
<script src="/clublive.js" defer></script>
<script src="/matchpop.js" defer></script>
<script src="/search.js" defer></script>
</body>
</html>
"""


def load_articles():
    arts = []
    for f in sorted(glob.glob(os.path.join(ROOT, "data", "articles", "*.json"))):
        a = json.load(open(f, encoding="utf-8"))
        a.setdefault("slug", os.path.splitext(os.path.basename(f))[0])
        arts.append(a)
    arts.sort(key=lambda a: a.get("published", a["date"]), reverse=True)
    return arts


def story_list(arts):
    """Every story on the site, lead story first then newest, with what the story lists need."""
    amap = {x.get("story_id"): x for x in arts}
    out = []
    for s in NEWS.get("stories", []):
        a = amap.get(s["id"])
        vids = (a or {}).get("videos") or s.get("videos") or []
        out.append({"id": s["id"], "slug": a["slug"] if a else s["id"], "url": f"/news/{a['slug'] if a else s['id']}.html",
                    "title": a["title"] if a else s["headline"], "category": s["category"], "top": s.get("top"),
                    "published": (a or {}).get("published") or s.get("published") or s["date"] + "T09:00:00Z",
                    "event": s.get("event") or (a or {}).get("event"), "video": vids[0]["id"] if vids else None,
                    "image": (a or {}).get("image") or s.get("image"), "author": "team"})
    out.sort(key=lambda i: i["published"], reverse=True)
    out.sort(key=lambda i: not i["top"])
    return out


PROFILES = {}    # player name -> /players/<slug>.html (everyone the roster allows a page)
ROSTER = None    # people.Roster: who gets a player page
TG = None        # the Tagger (tools/tags.py)
TAGFULL = {}     # story id or slug -> up to 8 tags, shown at the foot of the article
TAGMAP = {}      # story id or slug -> its 2 or 3 display tag slugs
TAG_ITEMS = []   # every story with all its tags, for the tag pages


def make_tags(arts):
    """Find the tags of every article and short story. Returns (tagger, display tags by story, items for tag pages)."""
    R = build_rankings.load()
    stories = NEWS.get("stories", [])
    ms = [m for a in arts for m in a.get("matches") or []] + [m for st in stories for m in st.get("matches") or []]
    teams = set()
    for f in glob.glob(os.path.join(ROOT, "data", "clubs", "*.json")):
        d = json.load(open(f, encoding="utf-8"))
        for g in (d.get("table") or {}).get("groups", []):
            teams.update(r["team"] for r in g.get("rows", []))
    tg = tagmod.Tagger(EVENTS["events"], R, ms, build_clubs.LEAGUES, teams, tagmod.load_registry())
    have = {a.get("story_id") for a in arts}
    rows = [(a.get("story_id") or a["slug"], a, " ".join(a["body"]), a.get("standfirst", ""), a["title"], a["slug"]) for a in arts]
    rows += [(st["id"], st, " ".join(st.get("body") or [st["summary"]]), st["summary"], st["headline"], st["id"]) for st in stories if st["id"] not in have]
    tagmap, items, full = {}, [], {}
    for key, a, body, stand, title, slug in rows:
        ev = event_of(a)
        sc = tg.score({"title": title, "standfirst": stand, "body": body, "event": ev["id"] if ev else None,
                       "matches": a.get("matches"), "manual": a.get("tags"), "date": a.get("published") or a.get("date")})
        disp = tg.pick(sc)
        tagmap[key] = disp
        full[key] = tagmod.footer(tg, sc)
        kind = LABEL.get(a.get("kind") or a["category"], a.get("kind") or a["category"])
        if a.get("day") and kind in ("Preview", "Review"):
            kind = day_label(a, kind, ev)
        items.append({"id": key, "url": f"/news/{slug}.html", "title": title, "summary": stand, "published": a.get("published") or a["date"] + "T09:00:00Z",
                      "when": pub_time(a), "category": a["category"], "kind": kind, "event": ev["id"] if ev else None, "tags": disp, "all": list(sc)})
    return tg, tagmap, items, full


def day_label(a, kind, ev):
    """"Day 3 review", or "Finals day review" when the piece covers the event's last day."""
    last = ev and ev.get("end") and a.get("date") == ev["end"]
    return f"Finals day {kind.lower()}" if last else f"Day {a['day']} {kind.lower()}"


STORIES = []
TOP = []   # story ids in Top stories order (see top_stories)

# How much each kind of event matters, on the schedule's 1 to 5 prestige scale
TIER_PRESTIGE = {"world": 5, "smash": 4, "continental": 3.5, "champions": 3, "star": 2, "contender": 1.5, "club": 2}
CATEGORY_PRESTIGE = {"Features": 3, "International": 2.5, "England": 2, "Clubs": 2, "Equipment": 1.5}


# A newer story that reverses an older one: the player withdraws, retires, loses or is ruled out after a story about
# them going through. The older story can't lead the site or sit high in Top stories while the newer one is further down.
REVERSAL = re.compile(r"\b(pulls? out|pulled out|withdraws?|withdrew|withdrawn|retires?|retired|ruled out|injur\w*|knocked out|"
                      r"crash(?:es|ed)? out|bows? out|bowed out|loses|lost|beaten|exits?|eliminated|disqualified|suspended|banned|"
                      r"misses|will miss|out of)\b", re.I)


def supersessions(stories):
    """{older story id: newer story id} for stories a later one overtakes.

    Automatic: the newer headline names a player and, within a few words, a reversal ("Fang Bo pulls out of ...") with no
    other player named in between; the older headline is led by the same player ("Fang Bo comes from a game down ...",
    or after a colon), is about the same event (or neither has one),
    and is no more than four days older. By hand: "supersedes": ["story-id", ...] on a story in data/news.json."""
    players = {}
    for slug_, t in (TG.tags.items() if TG else []):
        if t.get("type") == "player":
            players[t["name"]] = slug_
    names = sorted(players, key=len, reverse=True)
    ts = lambda i: dt.datetime.fromisoformat(i["published"].replace("Z", "+00:00"))
    out = {}
    raw = {x["id"]: x for x in NEWS.get("stories", [])}
    for new in stories:
        for old_id in raw.get(new["id"], {}).get("supersedes") or []:
            out[old_id] = new["id"]
        h = new["title"]
        subj = set()
        for n in names:
            i0 = h.find(n)
            if i0 < 0:
                continue
            m = REVERSAL.search(h, i0 + len(n), i0 + len(n) + 30)   # the player's own verb, straight after the name
            if m and not any(o != n and o not in n and h.find(o, i0 + len(n), m.start()) >= 0 for o in names):
                subj.add(n)
        if not subj:
            continue
        for old in stories:
            if old is new or old["id"] in out or ts(old) >= ts(new) or (ts(new) - ts(old)).days > 4:
                continue
            if (old.get("event") or None) != (new.get("event") or None):
                continue
            # the player is the subject of the older headline too: it starts with them, or with them after a colon
            lead_part = old["title"].rsplit(": ", 1)[-1]
            # singles and doubles are separate: losing a singles title doesn't undo a mixed doubles bronze
            if doubles(old["title"], names) != doubles(new["title"], names):
                continue
            if any(old["title"].startswith(n) or lead_part.startswith(n) for n in subj) and not REVERSAL.search(old["title"]):
                out[old["id"]] = new["id"]
    return out


def doubles(headline, names):
    """True for a doubles story: it says doubles or pair, or leads with two players joined by "and"."""
    if re.search(r"\bdoubles\b|\bpairs?\b|\bpartner", headline, re.I):
        return True
    return any(re.match(re.escape(n) + r" and ", headline) and any(headline.startswith(f"{n} and {o}") for o in names) for n in names)


SUPERSEDED = {}   # older story id -> the newer story that overtakes it (supersessions)


def lead_story(stories):
    """The story at the top of the home page: the one marked "top": true, unless a newer story overtakes it, in which case
    the newest story in that chain leads; with no story marked, the first of the weighted Top stories."""
    lead = next((i for i in stories if i.get("top")), None)
    if not lead:
        return TOP[0]["id"] if TOP else (stories[0]["id"] if stories else None)
    lid, seen = lead["id"], set()
    while lid in SUPERSEDED and lid not in seen:
        seen.add(lid)
        lid = SUPERSEDED[lid]
    return lid


INLINE_SOURCES_FROM = "2026-12-13"   # articles published from this day have no Sources list; they link inside the text


def top_stories(stories, now=None):
    """Top stories by weight, not just time.

    score = freshness x (0.5 + importance + extras), then a diversity pass.
      freshness  halves every 18 hours, so a big story stays up for a day or two and then gives way
      importance the event's prestige (schedule 1 to 5, divided by 5); stories without an event use their section
      extras     +0.15 a full article, +0.1 match results, +0.1 official video, +0.25 the event is on now
      previews   day previews count 40% less
      diversity  each further story from the same event counts 25% less, so one tournament can't fill the list
      features   (not guides) compete too: prestige 3, freshness halves every 36 hours (they date more slowly than
                 results), and each further feature counts half, so at most one or two sit in the list at once
    """
    now = now or dt.datetime.now(dt.timezone.utc)
    sched = {ev["id"]: ev for ev in json.load(open(os.path.join(ROOT, "data", "schedule.json"), encoding="utf-8")).get("events", [])}
    today = now.date().isoformat()
    amap = {}
    for f in glob.glob(os.path.join(ROOT, "data", "articles", "*.json")):
        x = json.load(open(f, encoding="utf-8"))
        amap[x.get("story_id")] = x
    raw = {s["id"]: s for s in NEWS.get("stories", [])}
    scored = []
    for i in stories:
        # Major League Table Tennis (US) stories never lead the site (Tom, 13 December 2026); they stay in Latest and on their league page
        if (raw.get(i["id"], {}).get("league") == "mltt" or i["id"].startswith("mltt-")
                or re.search(r"\bMLTT\b|Major League Table Tennis", i.get("title") or raw.get(i["id"], {}).get("headline") or "")):
            continue
        hub = HUBS.get(i["event"] or "")
        if hub and hub.get("schedule_id") in sched and sched[hub["schedule_id"]].get("prestige"):
            prestige = sched[hub["schedule_id"]]["prestige"]
        elif hub:
            prestige = TIER_PRESTIGE.get(hub["tier"], 2.5)
        else:
            prestige = CATEGORY_PRESTIGE.get(i["category"], 2)
        age = max(0, (now - dt.datetime.fromisoformat(i["published"].replace("Z", "+00:00"))).total_seconds() / 3600)
        fresh = 0.5 ** (age / (36 if i.get("feature") else 18))
        art, s = amap.get(i["id"]), raw.get(i["id"], {})
        if i.get("feature"):
            art = {}   # a full article, no match cards
        extras = (0.15 if art is not None else 0) + (0.1 if (art or s).get("matches") else 0) + (0.1 if i["video"] else 0)
        over = bool(hub and components.champions(hub.get("draw")))   # every final played
        if hub and hub.get("start") and hub["start"] <= today <= hub["end"] and not over:
            extras += 0.25
        score = fresh * (0.5 + prestige / 5 + extras)
        if s.get("kind") == "Preview":   # a day preview is useful once play starts, then it gives way to results
            score *= 0.02 if over else 0.6   # once the tournament is over its previews drop right down
        if over and s.get("kind") == "Review" and i["published"][:10] >= (hub.get("end") or ""):
            score *= 1.5   # the finals report leads
        if i["id"] in SUPERSEDED:
            score *= 0.05   # a newer story overtakes it (a withdrawal after a win): it drops right down
        scored.append([score, i])
    out, per_event = [], {}
    pool = sorted(scored, key=lambda x: -x[0])
    while pool:
        for x in pool:   # re-weight by how many of the same event are already in
            k = "features" if x[1].get("feature") else (x[1]["event"] or x[1]["id"])
            x.append(x[0] * (0.5 if x[1].get("feature") else 0.75) ** per_event.get(k, 0))
        pool.sort(key=lambda x: -x[-1])
        best = pool.pop(0)
        out.append(best[1])
        k = "features" if best[1].get("feature") else (best[1]["event"] or best[1]["id"])
        per_event[k] = per_event.get(k, 0) + 1
        for x in pool:
            del x[-1]
    # A day preview stays in the top five until the day it previews is over, that is until its review is published
    # (Tom, 11 December 2026). Previews more than a day old are left to the normal ranking.
    yesterday = (now.date() - dt.timedelta(days=1)).isoformat()
    def day_of(sid):   # the story's day, else the article's, else the number in the id ("...-day5-preview")
        r = raw.get(sid, {})
        m = re.search(r"-day(\d+)-(?:preview|review)$", sid)
        return r.get("day") or (amap.get(sid) or {}).get("day") or (int(m.group(1)) if m else None)
    reviewed = {(r.get("event"), day_of(r["id"])) for r in raw.values() if r.get("kind") == "Review"}
    for st in [x for x in out if raw.get(x["id"], {}).get("kind") == "Preview" and x["id"] not in SUPERSEDED]:
        r = raw[st["id"]]
        hub = HUBS.get(st["event"] or "")
        if (r.get("date", "") >= yesterday and day_of(st["id"]) and (st["event"], day_of(st["id"])) not in reviewed
                and not (hub and components.champions(hub.get("draw")))):
            k = out.index(st)
            if k >= 5:
                out.insert(4, out.pop(k))
    return out


def story_thumb(i, seen):
    """Same picture order as the homepage: video, event poster (once per page), photo, illustration."""
    if i["video"]:
        return (f'<div class="pic video-art"><img src="https://i.ytimg.com/vi/{e(i["video"])}/hqdefault.jpg" alt="" loading="lazy">'
                f'<span class="yt-play" aria-hidden="true"></span></div>')
    ev = HUBS.get(i["event"] or "")
    if ev and build_events.poster(ev) and ev["id"] not in seen:
        seen.add(ev["id"])
        return f'<div class="pic poster"><img src="{build_events.poster(ev)}" alt="" loading="lazy"></div>'
    im = i["image"] or {}
    if im.get("type") == "photo":
        return f'<div class="pic photo"><img src="{e(im["url"])}" alt="" loading="lazy"></div>'
    if im.get("type") == "cartoon":
        return f'<div class="pic cartoon"><img src="/{e(im["src"])}" alt="" loading="lazy"></div>'
    return ""


def side_extras(a, ev0):
    """Sidebar panels kept in reserve for long stories, shown in this order until the columns line up."""
    out = []
    today = dt.date.today().isoformat()
    # Latest results: live from WTT for the event on now, otherwise the most recent event's finals
    prest = {e["id"]: e.get("prestige", 0) for e in json.load(open(os.path.join(ROOT, "data", "schedule.json"), encoding="utf-8")).get("events", [])}
    live = max((h for h in HUBS.values() if h.get("wtt_id") and h.get("start") and h["start"] <= today <= h["end"]),
               key=lambda h: prest.get(h.get("schedule_id"), 0), default=None)   # the most important event on now
    if live:
        out.append(f'<section class="panel" data-extra data-wtt="{e(live["wtt_id"])}"><h2 class="rule-title">Latest results</h2>'
                   f'<p class="small">{e(live["name"])}</p><ul class="lr"><li>Loading…</li></ul><a class="panel-link" href="/events/{live["id"]}.html#live">Live scores</a></section>')
    elif NEWS.get("results"):
        r = NEWS["results"][0]
        rows = "".join(f'<li><span class="lr-label">{e(m["round"])}</span><span class="won">{e(m["winner"])}</span><b>{e(m["score"])}</b><span>{e(m["loser"])}</span></li>'
                       for m in r["matches"][:6] if m.get("loser"))
        out.append(f'<section class="panel" data-extra><h2 class="rule-title">Latest results</h2><p class="small">{e(r["event"])}</p><ul class="lr">{rows}</ul></section>')
    # Watch: one official highlight, from this story's event if there is one
    hl = sorted(NEWS.get("highlights", []), key=lambda v: v["date"], reverse=True)
    own = [v for v in hl if ev0 and v.get("event") == ev0["id"]]
    pick = (own or hl or [None])[0]
    if pick and pick["id"] not in {v["id"] for v in a.get("videos") or []}:
        out.append(f'<section class="panel" data-extra><h2 class="rule-title">Watch</h2>{components.videos([pick]).replace("<h2 id=\"vid-h\">Watch</h2>", "")}</section>')
    # The next major event, with its poster
    nxt = sorted((h for h in HUBS.values() if h.get("start") and h["start"] > today and h is not ev0), key=lambda h: h["start"])
    if nxt and build_events.tile(nxt[0]):
        h = nxt[0]
        out.append(f'<section class="panel" data-extra><h2 class="rule-title">Next up</h2><a class="ev-tile" href="/events/{h["id"]}.html">'
                   f'<img src="{build_events.tile(h)}" alt="" loading="lazy"><h3>{e(h["name"])} {e(h["year"])}</h3><span>{e(build_events.dates(h))}</span></a></section>')
    out.append('<div class="ad ad-side" data-extra data-ad="sidebar3"></div>')
    return "\n".join(out)


import re


def linkify(text):
    """Plain paragraph text, with [words](/path or https://...) turned into links."""
    out, last = [], 0
    for m in re.finditer(r"\[([^\]]+)\]\(((?:https?://|/)[^)\s]+)\)", text):
        out.append(e(text[last:m.start()]))
        ext = m.group(2).startswith("http")
        out.append(f'<a href="{e(m.group(2))}"{" rel=\"noopener\"" if ext else ""}>{e(m.group(1))}</a>')
        last = m.end()
    out.append(e(text[last:]))
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", "".join(out))   # **bold** for match lines in previews


def chart(c):
    """A simple horizontal bar chart from {"title", "rows": [[label, value], ...], "unit", "note", "source"}."""
    rows = c.get("rows") or []
    top = max((float(v) for _, v in rows), default=1) or 1
    unit = c.get("unit", "")
    bars = "".join(f'<li><span class="ch-label">{e(str(k))}</span><span class="ch-bar"><i style="width:{100 * float(v) / top:.1f}%"></i></span>'
                   f'<b>{e(str(v))}{e(unit)}</b></li>' for k, v in rows)
    src = f'<p class="ch-source">Source: {linkify(c["source"])}</p>' if c.get("source") else ""
    note = f'<p class="ch-note">{linkify(c["note"])}</p>' if c.get("note") else ""
    return f'<figure class="chart"><figcaption>{e(c.get("title", ""))}</figcaption><ul>{bars}</ul>{note}{src}</figure>'


FEATURE_SECTIONS = (   # Analysis page sections, in order; an article's "section" field picks one (FEATURES.md)
    ("previews", "Previews", "Form guides and players to watch before the big events."),
    ("talking-points", "Talking points", "What we learned from each big event, straight after it ends."),
    ("lookbacks", "Lookbacks", "The history behind the events on the calendar: past finals, champions and great matches."),
    ("season", "Season", "Reviews of the year, Eleven's awards and what to look for in the season ahead."),
    ("data", "Data", "Original numbers: rankings, workloads, ages and money, counted by Eleven."),
    ("long-reads", "Long reads", "Features on the people, places and systems that shape the sport."),
    ("opinion", "Opinion", "Arguments about the game, clearly labelled as opinion."))
LABEL = {"Features": "Analysis", "Feature": "Analysis"}   # shown to readers; data keeps the old keys


def feature_cover(a):
    p = f"img/features/{a['slug']}.jpg"
    return "/" + p if os.path.exists(os.path.join(ROOT, p)) else None


def short_when(iso):
    t = dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(UK)
    return f"{t.day} {t:%b}, {t:%H:%M}"


def block(p):
    """One body item: "## Heading", a video marker, a list ("- item" lines), "*a note in italics*", or a paragraph."""
    m = re.fullmatch(r"\{\{groups:(\d+):([0-9T:Z-]+)\}\}", p.strip())   # group tables as they stood at a time (previews, reviews)
    if m:
        return build_events.standings_block(m.group(1), m.group(2))
    m = re.fullmatch(r"\{\{video:([\w-]{11})\|([^|{}]+)\|([^|{}]+)\}\}", p.strip())   # a YouTube video in the body: {{video:<id>|<caption>|<channel>}}
    if m:
        return components.video_inline({"id": m.group(1), "title": m.group(2).strip(), "channel": m.group(3).strip()})
    if p.startswith("## "):
        return f'<h2 class="body-h" id="{re.sub(r"[^a-z0-9]+", "-", p[3:].lower()).strip("-")}">{e(p[3:])}</h2>'
    if len(p) > 2 and p[0] == "*" and p[-1] == "*" and not p.startswith("**"):   # *a note in italics*, e.g. a closing line
        return f'<p class="body-note"><em>{linkify(p[1:-1])}</em></p>'
    if p.startswith("- "):
        items = [x[2:] for x in p.split("\n") if x.startswith("- ")]
        return '<ul class="body-list">' + "".join(f"<li>{linkify(x)}</li>" for x in items) + "</ul>"
    return f"<p>{linkify(p)}</p>"


CHOP = "https://defensive.eleventabletennis.com"
CHOP_WORDS = re.compile(r"\b(chop|chops|chopping|chopper|choppers|defender|defenders|defensive)\b", re.I)


def chop_players():
    try:
        return [p for p in json.load(open(os.path.join(ROOT, "data", "chop", "players.json"), encoding="utf-8")) if p.get("status") == "approved"]
    except Exception:
        return []


def chop_note(a):
    """"On The Chop": a link to the defenders' site under a story that names one of its players or is about chopping."""
    txt = " ".join([a.get("title", ""), a.get("standfirst", "")] + [str(b) for b in a.get("body", [])])
    named = [p for p in chop_players() if p["name"] in txt]
    if not named and len(CHOP_WORDS.findall(txt)) < 3:
        return ""
    def slug_(n):
        return re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", n).encode("ascii", "ignore").decode().lower()).strip("-")
    who = "".join(f'<a href="{CHOP}/defender/{slug_(p["name"])}.html">{e(p["name"])}</a>' for p in named[:4])
    return (f'<aside class="chop-note"><a class="chop-note-mark" href="{CHOP}/" aria-label="The Chop"><svg viewBox="0 0 40 40" aria-hidden="true"><circle cx="20" cy="20" r="18" fill="#0d5c4f"/>'
            f'<path d="M6 27 34 13" stroke="#f3efe4" stroke-width="4" stroke-linecap="round"/></svg></a>'
            f'<div><p class="chop-note-h"><a href="{CHOP}/">The Chop</a>: choppers and defenders</p>'
            f'<p class="chop-note-s">{"Profiles, form and fixtures: " if who else "Rankings, form, fixtures and the best writing on the defensive game."}</p>'
            f'{f"<p class=chop-note-l>{who}</p>" if who else ""}</div></aside>')


_COMPS = {}


def _comp_of(h):
    """The competition page an event belongs to, if any (a bare "World Championships" then links there, not to one edition)."""
    if "c" not in _COMPS:
        try:
            import build_competitions as _BC
            _COMPS["c"] = (_BC, _BC.load_all())
        except Exception:
            _COMPS["c"] = (None, [])
    bc, cs = _COMPS["c"]
    return bc.competition_of(h, cs) if bc else None


def autolink(blocks, a):
    """Internal links for SEO: the first mention in a story of each event page (by name, name and year, or host
    city) and of the world rankings becomes a link. Text already inside a link, headings and quotes stay as they are."""
    targets = []
    cities = {}
    for h in HUBS.values():
        cities[h.get("city")] = cities.get(h.get("city"), 0) + 1
    try:
        cdata = json.load(open(os.path.join(ROOT, "data", "countries.json"), encoding="utf-8"))
        countries = {(v.get("name") if isinstance(v, dict) else v) for v in cdata.values()} | {"Japan", "China", "United States", "Korea", "Europe"}
    except Exception:
        countries = {"Japan", "China", "United States", "Korea", "Europe"}
    own = a.get("event")
    for h in sorted(HUBS.values(), key=lambda h: (h["id"] != own, h.get("start") or "")):   # the story's own event first
        if not h.get("start"):
            continue
        # the bare name ("Mixed Team World Cup") only for the story's own event; a city only when it isn't a country
        names = [f'{h["name"]} {h["year"]}'] + ([h["name"]] if h["id"] == own or (not own and not _comp_of(h)) else []) \
            + ([h["city"]] if h.get("city") and cities[h["city"]] == 1 and h["city"] not in countries else [])
        targets.append((f'/events/{h["id"]}.html', names))
    # competition pages (/competitions/<slug>): the competition named on its own, not an edition of it
    try:
        import build_competitions as _BC
        for c in _BC.load_all():
            targets.append((f'/competitions/{c["slug"]}.html', c.get("link_names") or [c["name"], c.get("short", c["name"])]))
    except Exception:
        pass
    targets.append(("/rankings.html", ["world rankings", "world ranking", "world number one", "world No 1"]))
    targets.append((CHOP + "/", ["choppers", "chopper", "defensive players", "defensive style"]))
    targets += [(u, [n]) for n, u in PROFILES.items()]
    done, used, out, inlink = set(), set(), [], False
    for b in blocks:
        if not b.startswith(("<p>", "<ul")):
            out.append(b)
            continue
        parts = re.split(r"(<[^>]+>)", b)
        for i, t in enumerate(parts):
            if t.startswith("<"):
                if t.startswith("<a "):
                    inlink = True
                elif t == "</a>":
                    inlink = False
                continue
            if inlink or not t.strip():
                continue
            for url, names in targets:
                if url in done:
                    continue
                for n in names:
                    if n in used:
                        continue
                    # not "Los Angeles 2028" or "Brisbane Olympics": a host city followed by another year or the Olympics
                    tail = "" if re.search(r"\d{4}$", n) else r"(?!\s+(?:19|20)\d\d)(?!\s+Olympic)"
                    if url.startswith("/competitions/"):
                        tail += r"(?!\s+[A-Z0-9])"   # "WTT Finals Hong Kong" or "World Championships 2025" is an edition, not the competition
                    # first match outside a link already added in this run of text, and never "Team World Cup" inside "Mixed Team World Cup"
                    m = next((x for x in re.finditer(r"(?<![\w-])(?<!Mixed )" + re.escape(html.escape(n)) + r"(?![\w-])" + tail, t)
                              if t[:x.start()].count("<a ") == t[:x.start()].count("</a>")), None)
                    if m:
                        used.add(n)
                        t = t[:m.start()] + f'<a href="{url}">{m.group(0)}</a>' + t[m.end():]
                        done.add(url)
                        break
            parts[i] = t
        out.append("".join(parts))
    return out


def km_title(a):
    """Heading for the headline results: "Key matches" for early rounds, the round's own name once the
    matches shown are all from the quarter-finals, semi-finals or final."""
    rounds = set()
    for m in a.get("matches") or []:
        l = (m.get("label") or "").lower().replace("semifinal", "semi-final").replace("quarterfinal", "quarter-final")
        r = l.rsplit(", ", 1)[-1]
        rounds.add("final" if r in ("final", "finals") else r)
    if rounds == {"final"}:
        return "The finals" if len(a["matches"]) > 1 else "The final"
    if rounds <= {"final", "semi-final"} and "semi-final" in rounds:
        return "Semi-finals and finals" if "final" in rounds else "The semi-finals"
    if rounds == {"quarter-final"}:
        return "The quarter-finals"
    return "Key matches"


def key_matches(a, ev):
    """The headline results of a day review, labelled as a selection, with links to the full results."""
    sb = components.scoreboard(a.get("matches"))
    if not sb:
        return ""
    links = []
    if any(re.match(r"results in full", p[3:], re.I) for p in a["body"] if p.startswith("## ")):
        links.append('<a href="#results-in-full">The day\'s results in full</a>')
    if ev:
        links.append(f'<a href="/events/{e(ev["id"])}.html#matches">All matches and results: {e(ev["name"])} {e(ev["year"])}</a>')
    return (f'<div class="key-matches"><h2 class="km-title">{e(km_title(a))}</h2>'
            f'{f"<p class=km-links>{chr(32).join(links)}</p>" if links else ""}{sb}</div>')


def words_of(a):
    return sum(len(p.split()) for p in a.get("body") or [])


NEWS_PER_PAGE = 20   # stories per page on /news/
MIN_WORDS = 400   # the length of a full article (UPDATE.md); shorter quick updates are indexed too, since 14 Nov 2026


REL_WEIGHT = {"player": 4, "club": 3, "tournament": 3, "league": 3, "country": 1}


def related(cur, a, pool, n=16):
    """Related news for a story page, best first: the story that overtakes this one (if any), then stories sharing its
    players, event, club or league and country (players weigh most), counting less the further apart in time they are
    (half every three weeks). Topped up with the newest stories if fewer than n are related."""
    mine = set(TAGFULL.get(cur, []) or TAGFULL.get(a["slug"], []))
    ev = a.get("event")
    when = lambda i: dt.datetime.fromisoformat(i["published"].replace("Z", "+00:00"))
    t0 = dt.datetime.fromisoformat((a.get("published") or a["date"] + "T09:00:00Z").replace("Z", "+00:00"))
    scored = []
    for i in pool:
        theirs = set(TAGFULL.get(i["id"], []) or TAGFULL.get(i["slug"], []))
        sc = sum(REL_WEIGHT.get(TG.tags[t]["type"], 1) for t in mine & theirs if t in TG.tags)
        if ev and i.get("event") == ev:
            sc += 5
        if SUPERSEDED.get(cur) == i["id"]:
            sc += 1000
        if sc:
            gap = abs((when(i) - t0).total_seconds()) / 86400
            scored.append((sc * 0.5 ** (gap / 21), i))
    scored.sort(key=lambda x: -x[0])
    out = [i for _, i in scored if _ >= 1.5][:n]
    out += [i for i in pool if i not in out][:max(0, n - len(out))]
    return out


def later_note(cur):
    """At the top of a story a newer one has overtaken (a win, then a withdrawal): point the reader to the newer story."""
    new = next((i for i in STORIES if i["id"] == SUPERSEDED.get(cur)), None)
    if not new:
        return ""
    return (f'<p class="later-note"><span class="small-label">Update</span> <a href="{new["url"]}">{e(new["title"])}</a>'
            f' <span class="meta">{short_when(new["published"])}</span></p>')


def league_table_html(a):
    """The league table as it stood when a club story was published (a snapshot in "league_table", see tools/league_table.py)."""
    lt = a.get("league_table")
    if not lt or not (lt.get("table") or {}).get("groups"):
        return ""
    page = lt.get("page")
    more = f' <a href="{e(page)}">Latest table</a>' if page else ""
    rd = lt.get("round") or {}
    res = ""
    if rd.get("matches"):
        rows = "".join(build_clubs.match_row(m, with_day=True) for m in rd["matches"])
        left = sum(1 for m in rd["matches"] if m.get("score") is None)
        res = (f'<section class="article-table"><h2>{e(rd["name"])}: {"results so far" if left else "results"}</h2>'
               f'<ol class="cl-list">{rows}</ol></section>')
    return res + (f'<section class="article-table"><h2>{e(lt.get("label") or "League table")}</h2>'
            f'{f"<p class=small-label>{e(lt["as_of"])}</p>" if lt.get("as_of") else ""}'
            f'{build_clubs.table_html({"table": lt["table"]}, (lt.get("label") or "League").replace(" table", ""))}<p class="cl-note">{more.strip()}</p></section>')


def article_page(a, others, brief=False):
    AUTHOR = author_of(a)
    url = f"{SITE}/news/{a['slug']}.html"
    words = sum(len(p.split()) for p in a["body"])
    kind = LABEL.get(a.get("kind") or a["category"], a.get("kind") or a["category"])
    if a.get("day") and kind in ("Preview", "Review"):   # daily tournament coverage: "Day 2 preview"
        kind = day_label(a, kind, event_of(a))
    if kind == "Update":   # short story, indexed like the rest (see UPDATE.md)
        kind = "Quick update"
    tag = f'<span class="tag" style="color:var(--{e(a["category"])}, var(--ink))">{e(kind)}'
    tag += "</span>"
    ev = event_of(a)
    crumb = (f'<a href="/events/">Tournaments</a> / <a href="/events/{ev["id"]}.html">{e(ev["name"])} {e(ev["year"])}</a>' if ev
             else f'<a href="/#{e(a["category"])}">{e(LABEL.get(a["category"], a["category"]))}</a>')
    ps = autolink([block(p) for p in a["body"]], a)
    for ch in sorted(a.get("charts") or [], key=lambda c: -c.get("after", 0)):
        ps.insert(min(ch.get("after", len(ps)), len(ps)), chart(ch))
    # Highlights sit after the second paragraph, like a broadcaster's match report
    vids = a.get("videos") or []
    # The first official video becomes the lead image; any others go in the Watch section
    ps.insert(min(2, len(ps)), components.videos(vids[1:]))
    paras = "\n".join(x for x in ps if x)
    sources = "".join(f'<li><a href="{e(s["url"])}" rel="noopener">{e(s["name"])}</a></li>' for s in a["sources"])
    # From 13 December 2026 (Tom) articles link their sources inside the text, as the BBC and the Guardian do, and have no Sources list.
    # Older articles keep the list until every source is linked in their text.
    if a.get("published", a.get("date", ""))[:10] >= INLINE_SOURCES_FROM or all(s["url"] in json.dumps(a.get("body") or []) for s in a["sources"]):
        sources = ""
    cur = a.get("story_id") or a["slug"]
    pool = [i for i in STORIES if i["id"] != cur and i["slug"] != a["slug"]]
    tops = [i for i in TOP if i["id"] != cur and i["slug"] != a["slug"]][:5]
    rest = related(cur, a, pool)
    tops_html = "".join(f'<li><a href="{i["url"]}">{e(i["title"])}</a><time class="meta" data-ago datetime="{i["published"]}">{short_when(i["published"])}</time></li>' for i in tops)
    ev0 = event_of(a)
    seen = {ev0["id"]} if ev0 else set()   # this story's own poster is already at the top
    more_html = "".join(
        f'<article class="promo promo-text"><div><span class="kicker" style="color:var(--{e(i["category"])}, var(--ink))">'
        f'{e(HUBS[i["event"]]["name"] if i["event"] in HUBS else LABEL.get(i["category"], i["category"]))}</span>'
        f'<h3><a class="stretch" href="{i["url"]}">{e(i["title"])}</a></h3><span class="meta">{short_when(i["published"])} · By {e(TEAM["name"])}</span>{build_tags.chips(TG, TAGMAP.get(i["id"], []), 2)}</div></article>'
        for i in rest[:16])
    extras = side_extras(a, ev0)
    img = a.get("image") or {}
    ld = {
        "@context": "https://schema.org",
        "@type": {"Opinion": "OpinionNewsArticle", "Analysis": "AnalysisNewsArticle"}.get(a.get("kind"), "NewsArticle"),
        "headline": a["title"][:110], "description": a["standfirst"],
        "datePublished": a.get("published", a["date"] + "T09:00:00Z"), "dateModified": a.get("modified", a.get("published", a["date"] + "T09:00:00Z")),
        "author": [{"@type": "Organization", "name": AUTHOR["name"], "url": SITE}],
        "publisher": {"@type": "NewsMediaOrganization", "name": "Eleven", "url": SITE,
                      "logo": {"@type": "ImageObject", "url": f"{SITE}/img/icons/eleven-logo.png", "width": 600, "height": 60}},
        "mainEntityOfPage": url, "articleSection": a["category"], "wordCount": words, "inLanguage": "en-GB",
    }
    # Google wants large images in several shapes: the photo, video still or event poster (wide and square)
    images = []
    if img.get("type") == "photo":
        images.append(img["url"])
    if vids:
        images.append(f"https://i.ytimg.com/vi/{vids[0]['id']}/maxresdefault.jpg")
    if feature_cover(a):
        images.append(SITE + feature_cover(a))
    if ev0 and build_events.poster(ev0):
        images += [SITE + build_events.poster(ev0)] + ([SITE + build_events.tile(ev0)] if build_events.tile(ev0) else [])
    if not images and fallback_poster(a):
        images.append(fallback_poster(a))
    if images:
        ld["image"] = images
    head = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>'
    body = f"""<main class="wrap article-wrap">
<article class="article">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> / {crumb}</nav>
  {tag}
  <h1>{e(a['title'])}</h1>
  {f'<p class="standfirst">{e(a["standfirst"])}</p>' if a.get("standfirst") else ""}
  {later_note(cur)}
  <div class="article-byline"><span class="byline">{avatar(AUTHOR, 36)}<span>By {e(AUTHOR['name'])}</span></span><time datetime="{e(a.get('published', a['date']))}">{pub_time(a)}</time></div>
  {key_matches(a, ev)}
  {components.video_hero(vids[0]) if vids else hero(a)}
  <div class="article-body">
{paras}
  </div>
  {league_table_html(a)}
  {components.social(a.get("social"))}
  {components.draw(a.get("draw"))}
  {f'<a class="event-link" href="/events/{ev["id"]}.html" style="--tier:{build_events.TIERS.get(ev["tier"], "#17202b")}"><span class="small-label">Event guide</span><b>{e(ev["name"])} {e(ev["year"])}</b><span>Results, draw, schedule and all the news</span></a>' if ev else ""}
  {explainers.combined(explainers.for_story(a, ev), explainers.analysis(next((it["all"] for it in TAG_ITEMS if it["url"] == f"/news/{a['slug']}.html"), []), exclude=f"/news/{a['slug']}.html", n=1))}
  {chop_note(a)}
  {correction_note(a)}
  <aside class="support-cta"><svg class="sup-ico" viewBox="0 0 40 40" aria-hidden="true"><circle cx="20" cy="20" r="20" fill="#C2410C"/><g transform="translate(3.8 4.2) scale(.79)"><path d="M13 25h8l1.4 13h-10.8z" fill="#fff" stroke="#17202b" stroke-width=".8"/><path d="M12.7 31.5h8.6l.5 3.5h-9.6z" fill="#2563EB"/><ellipse cx="17" cy="14" rx="12.5" ry="12" fill="#17202b"/><ellipse cx="17" cy="14" rx="12.5" ry="12" fill="none" stroke="#2563EB" stroke-width="1.8"/><path d="M17 20.8c-4-2.6-6.6-5-6.6-7.6a3.3 3.3 0 0 1 6.6-1.2 3.3 3.3 0 0 1 6.6 1.2c0 2.6-2.6 5-6.6 7.6z" fill="#FF6B1A"/><circle cx="33" cy="30" r="4.2" fill="#FDF0E7"/></g></svg><p><b>Keep Eleven going.</b> Free, independent, no betting ads. Support from readers keeps the site running. <a href="https://ko-fi.com/11tabletennis" target="_blank" rel="noopener">Support Eleven</a></p></aside>
  {f'<section class="article-sources"><h2>Sources</h2><ul>{sources}</ul></section>' if sources else '<div class="article-sources article-end"></div>'}
  {build_tags.topics(TG, TAGFULL.get(a.get("story_id") or a["slug"], []))}
  <section class="comments" id="comments" data-pagefind-ignore><h2>Comments <span class="cm-count"></span></h2>
    <ol class="cm-list"><li class="small">Loading comments…</li></ol>
    <form class="cm-form"><label>Name <input name="name" maxlength="40" required autocomplete="nickname"></label>
      <label>Comment <textarea name="text" maxlength="1500" rows="4" required></textarea></label>
      <label class="cm-hp" aria-hidden="true">Leave this empty <input name="email_confirm" tabindex="-1" autocomplete="off"></label>
      <button type="submit">Post comment</button><p class="cm-note small" role="status">No account needed. Comments are checked before they appear; please keep them civil and on topic.</p></form>
    <script src="/discuss.js" defer></script></section>
  {f'<section class="more-news"><div class="sec-head"><h2>Related news</h2><a href="/news/">All news</a></div><div class="promos" id="more-news">{more_html}</div></section>' if more_html else ""}
</article>
<aside class="article-side">
  <div class="ad ad-side" data-ad="sidebar"></div>
  {f'<section class="panel author"><div class="author-head">{avatar(AUTHOR, 56)}<div><p class="small-label">Writer</p><h2 class="panel-title">{e(AUTHOR["name"])}</h2></div></div><p class="author-bio">{e(AUTHOR["bio"])}</p></section>' if AUTHOR.get("bio") else ""}
  {f'<section class="panel tops"><h2 class="rule-title">Top stories</h2><ol>{tops_html}</ol></section>' if tops_html else ''}
  <section class="panel"><h2 class="panel-title">World rankings</h2>
    <div class="toggle" id="rank-toggle" role="group" aria-label="Rankings"><button data-g="men" aria-pressed="true">Men</button><button data-g="women" aria-pressed="false">Women</button></div>
    <div id="rank-lead" class="rank-lead"></div><ol id="rankings" class="rankings"></ol><p class="small" id="rank-week"></p></section>
  <section class="panel"><h2 class="panel-title">Coming up</h2><ul id="events" class="events" data-count="5"></ul>
    <a class="panel-link" href="/schedule.html">Full schedule and calendar</a></section>
  {extras}
  <div class="side-end"><div class="ad ad-side" data-ad="sidebar2"></div></div>
</aside>
</main>
<section class="wrap more-wide" hidden><div class="sec-head"><h2>Related news</h2><a href="/news/">All news</a></div><div class="more-grid" id="more-grid"></div></section>
{components.SCRIPT}
<script>
// Balance the two columns, BBC style:
// 1. a long story: add sidebar panels (latest results, a video, the next event) until the sidebar reaches the end of the story
// 2. a short story: add "More news" under it until it reaches the end of the sidebar
// 3. anything left over runs full width below both columns
(function () {{
  var side = document.querySelector(".article-side"), end = document.querySelector(".article-sources");
  var list = document.getElementById("more-news"), grid = document.getElementById("more-grid");
  if (!side || !end) return;
  var extras = [].slice.call(side.querySelectorAll("[data-extra]"));
  var items = list ? [].slice.call(list.querySelectorAll(".promo")) : [];
  var bottom = function (el) {{ return el.getBoundingClientRect().bottom; }};
  var sideEnd = function () {{ var k = side.querySelector(".side-end"); return k.getBoundingClientRect().top; }};
  function fit() {{
    var stacked = side.getBoundingClientRect().top > end.getBoundingClientRect().top;
    extras.forEach(function (x) {{ x.hidden = true; }});
    items.forEach(function (x) {{ list.appendChild(x); x.hidden = false; }});
    if (list) list.closest(".more-news").hidden = false;
    if (stacked) {{
      items.forEach(function (x, k) {{ x.hidden = k >= 6; }});
    }} else {{
      for (var i = 0; i < extras.length && sideEnd() < bottom(end) - 60; i++) extras[i].hidden = false;
      var shown = 0;
      items.forEach(function (x) {{ x.hidden = true; }});
      for (var j = 0; j < items.length; j++) {{
        if (bottom(list.closest(".more-news")) > sideEnd() + 40 && shown > 0) break;
        if (shown === 0 && bottom(end) > sideEnd() - 120) break;
        items[j].hidden = false; shown++;
      }}
      if (list) list.closest(".more-news").hidden = shown === 0;
    }}
    var left = stacked ? [] : items.filter(function (x) {{ return x.hidden; }}).slice(0, 8);
    grid.innerHTML = "";
    left.forEach(function (x) {{ var c = x.cloneNode(true); c.hidden = false; grid.appendChild(c); }});
    grid.closest(".more-wide").hidden = !left.length;
    // one "More news" heading: if the list under the story is showing, the full-width row just continues it
    grid.closest(".more-wide").classList.toggle("continues", !!list && !list.closest(".more-news").hidden);
  }}
  fit();
  window.addEventListener("load", fit);
  window.addEventListener("resize", function () {{ clearTimeout(fit.r); fit.r = setTimeout(fit, 150); }});
  new MutationObserver(function () {{ clearTimeout(fit.t); fit.t = setTimeout(fit, 250); }}).observe(side, {{ childList: true, subtree: true }});
  // Latest results panel: live from WTT while an event is on
  var lr = side.querySelector("[data-wtt]");
  if (lr) fetch("/api/live?event=" + lr.dataset.wtt).then(function (r) {{ return r.json(); }}).then(function (d) {{
    var ms = (d.live || []).concat(d.results || []).slice(0, 6);
    if (!ms.length) return;
    lr.querySelector("ul").innerHTML = ms.map(function (m) {{
      var w = m.status === "live" ? -1 : (m.score[0] > m.score[1] ? 0 : 1);
      var nm = function (i) {{ return '<span class="' + (w === i ? "won" : "") + '">' + m.sides[i].name.replace(/[<>&]/g, "") + "</span>"; }};
      return '<li><span class="lr-label">' + (m.status === "live" ? '<span class="live-dot"></span>Live · ' : "") + m.label + "</span>" + nm(0) + "<b>" + m.score[0] + "–" + m.score[1] + "</b>" + nm(1) + "</li>";
    }}).join("");
  }}).catch(function () {{}});
}})();
</script>"""
    og = img.get("url") if img.get("type") == "photo" else (SITE + build_events.poster(ev) if ev and build_events.poster(ev) else None)
    if feature_cover(a):
        og = SITE + feature_cover(a)
    if not og and vids:
        og = f"https://i.ytimg.com/vi/{vids[0]['id']}/maxresdefault.jpg"
    og = og or fallback_poster(a)
    # SEO: a search title and description can differ from the headline and standfirst
    desc = a.get("description") or a.get("standfirst") or (a["body"][0] if a["body"] else a["title"])
    # Every story is indexed, quick updates included (Tom's decision, 14 Nov 2026)
    return page(f"{a.get('seo_title') or a['title']} | Eleven", desc[:300], url, body, head, og_image=og, og_type="article",
                search="Analysis" if a.get("category") == "Features" else "News", search_date=a.get("published", a.get("date")),
                section="/features/" if a.get("category") == "Features" else "/events/" if a.get("event") else "/clubs/" if a.get("category") == "Clubs" else None)


def main():
    global STORIES
    arts = load_articles()
    STORIES = story_list(arts)
    global TG, TAGMAP, TAG_ITEMS, TAGFULL, PROFILES, ROSTER
    TG, TAGMAP, TAG_ITEMS, TAGFULL = make_tags(arts)
    explainers.set_items(TAG_ITEMS, {f"/news/{a['slug']}.html": {"cover": feature_cover(a), "related": a.get("related")}
                                     for a in arts if a.get("category") == "Features" and feature_cover(a)})
    # Who gets a player page (tools/people.py): decided once, before any page links to anyone
    ROSTER = people.Roster(TG, TAG_ITEMS, build_rankings.load(), build_players.database())
    build_tags.ENTITY.update(ROSTER.urls)
    build_tags.BLOCKED.update(ROSTER.blocked)
    ROSTER.write_wanted()
    PROFILES.update(ROSTER.by_name())
    components.set_links(PROFILES)
    json.dump(PROFILES, open(os.path.join(ROOT, "data", "profiles.json"), "w", encoding="utf-8"), ensure_ascii=False)   # squads, match popup, rankings widget
    write_redirects()
    import names   # one spelling per player everywhere: the worker's copy, and a warning for any story that reverses a name
    names.write_live()
    for w in names.check([(f"data/articles/{x}", open(os.path.join(ROOT, "data", "articles", x), encoding="utf-8").read())
                          for x in os.listdir(os.path.join(ROOT, "data", "articles")) if x.endswith(".json")]
                         + [("data/news.json", open(os.path.join(ROOT, "data", "news.json"), encoding="utf-8").read())]):
        print("name warning:", w)
    json.dump({k: [[TG.tags[x]["name"], build_tags.url(TG, x), TG.tags[x]["type"]] for x in v if x not in build_tags.BLOCKED] for k, v in TAGMAP.items() if v},
              open(os.path.join(ROOT, "data", "tags.json"), "w", encoding="utf-8"), ensure_ascii=False)
    global TOP
    # A feature's "top_title" (the newsy headline, see FEATURES.md) is used only where it shows as a Top story
    feats = [{"id": a["slug"], "slug": a["slug"], "url": f"/news/{a['slug']}.html", "title": a.get("top_title") or a["title"], "category": "Features", "top": False,
              "published": a.get("published", a["date"] + "T09:00:00Z"), "event": None, "video": None, "image": a.get("image"), "author": "team", "feature": True}
             for a in arts if a.get("category") == "Features"]
    global SUPERSEDED
    SUPERSEDED = supersessions(STORIES)
    for o, n in SUPERSEDED.items():
        print(f"superseded: {o} -> {n}")
    TOP = top_stories(STORIES + feats)
    lead_id = lead_story(STORIES)
    json.dump([i["id"] for i in TOP], open(os.path.join(ROOT, "data", "top-stories.json"), "w"))
    json.dump({"lead": lead_id, "superseded": SUPERSEDED}, open(os.path.join(ROOT, "data", "lead.json"), "w"))
    os.makedirs(os.path.join(ROOT, "news"), exist_ok=True)
    for old in glob.glob(os.path.join(ROOT, "news", "*.html")):   # start clean: merged or removed stories leave no stale pages
        os.remove(old)
    for a in arts:
        others = [o for o in arts if o["slug"] != a["slug"]]
        open(os.path.join(ROOT, "news", a["slug"] + ".html"), "w", encoding="utf-8").write(article_page(a, others))

    def archive_item(a):
        return (f"""<li class="archive-item"><a href="/news/{e(a['slug'])}.html"><span class="tag" style="color:var(--{e(a['category'])}, var(--ink))">{e(LABEL.get(a['category'], a['category']))}</span>
<h2>{e(a['title'])}</h2><p>{e(a['standfirst'])}</p><time datetime="{e(a.get('published', a['date']))}">By {e(author_of(a)["name"])}, {pub_time(a)}</time></a>{build_tags.chips(TG, TAGMAP.get(a.get("story_id") or a["slug"], []))}</li>""")

    def page_url(n):
        return "/news/" if n == 1 else f"/news/page-{n}.html"

    pages = max(1, -(-len(arts) // NEWS_PER_PAGE))
    for n in range(1, pages + 1):
        chunk = arts[(n - 1) * NEWS_PER_PAGE:n * NEWS_PER_PAGE]
        items = "".join(archive_item(a) for a in chunk)
        nums = []
        for i in range(1, pages + 1):
            nums.append(f'<span class="pager-num" aria-current="page">{i}</span>' if i == n else f'<a class="pager-num" href="{page_url(i)}">{i}</a>')
        pager = ""
        if pages > 1:
            prev = f'<a class="pager-step" rel="prev" href="{page_url(n - 1)}">&larr; Newer</a>' if n > 1 else '<span class="pager-step off">&larr; Newer</span>'
            nxt = f'<a class="pager-step" rel="next" href="{page_url(n + 1)}">Older &rarr;</a>' if n < pages else '<span class="pager-step off">Older &rarr;</span>'
            pager = f'<nav class="pager" aria-label="News pages">{prev}<span class="pager-nums">{"".join(nums)}</span>{nxt}</nav>'
        lede = "Every news story published on Eleven, newest first." if pages == 1 else \
            f"Every news story published on Eleven, newest first. Page {n} of {pages}."
        archive = f"""<main class="wrap"><section class="sched-head"><div><h1>News</h1><p class="lede">{lede}</p></div></section>
<ul class="archive">{items or '<li class="empty">No news yet.</li>'}</ul>{pager}</main>"""
        links = (f'<link rel="prev" href="{SITE}{page_url(n - 1)}">' if n > 1 else "") + (f'<link rel="next" href="{SITE}{page_url(n + 1)}">' if n < pages else "")
        title = "News | Eleven" if n == 1 else f"News, page {n} | Eleven"
        out = "index.html" if n == 1 else f"page-{n}.html"
        open(os.path.join(ROOT, "news", out), "w", encoding="utf-8").write(
            page(title, "Every table tennis story on Eleven, newest first: tournament reports, previews and reviews, club game results, quick updates and analysis.", f"{SITE}{page_url(n)}", archive, extra_head=links, news_cur=True))

    index = {a.get("story_id", a["slug"]): {"slug": a["slug"], "url": f"/news/{a['slug']}.html", "published": a.get("published"),
                                            **({"video": a["videos"][0]["id"]} if a.get("videos") else {})} for a in arts}

    # Short stories without a full article get a short page of their own
    briefs, brief_urls = 0, []
    for s in NEWS.get("stories", []):
        if s["id"] in index:
            continue
        brief = {"slug": s["id"], "title": s["headline"], "standfirst": s["summary"] if s.get("body") else "", "category": s["category"], "date": s["date"],
                 "body": s.get("body") or [s["summary"]], "sources": s.get("sources", [])}
        for k in ("lang", "image", "published", "modified", "corrections", "matches", "videos", "draw", "social", "event", "kind", "day", "league_table"):
            if s.get(k):
                brief[k] = s[k]
        open(os.path.join(ROOT, "news", s["id"] + ".html"), "w", encoding="utf-8").write(article_page(brief, arts, brief=True))
        index[s["id"]] = {"slug": s["id"], "url": f"/news/{s['id']}.html", "brief": True,
                          **({"video": s["videos"][0]["id"]} if s.get("videos") else {})}
        briefs += 1
        brief_urls.append(brief)
    json.dump(index, open(os.path.join(ROOT, "data", "article-index.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # A light copy of data/news.json for the homepage and the scores strip on every page (app.js, widgets.js): the newest
    # 120 stories with only the fields they draw, about a tenth of the full file
    LITE = ("id", "headline", "summary", "category", "kind", "day", "event", "published", "date", "top", "image", "score", "league", "lang")
    lite = {k: v for k, v in NEWS.items() if k != "stories"}
    newest = sorted(NEWS.get("stories", []), key=lambda x: x.get("published") or x.get("date") or "", reverse=True)[:120]
    lite["stories"] = [{k: x[k] for k in LITE if k in x} for x in newest]
    for x in lite["stories"]:
        if isinstance(x.get("image"), dict):   # the homepage only needs the picture itself
            x["image"] = {k: v for k, v in x["image"].items() if k in ("type", "url", "src", "alt")}
    json.dump(lite, open(os.path.join(ROOT, "data", "news-lite.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    hubs = build_hubs(arts)
    feats = [a for a in arts if a.get("category") == "Features"]
    fdata = [{"slug": a["slug"], "url": f"/news/{a['slug']}.html", "title": a["title"], "top_title": a.get("top_title") or a["title"], "standfirst": a.get("standfirst", ""), "kind": LABEL.get(a.get("kind", "Feature"), a.get("kind", "Feature")),
              "published": a.get("published", a["date"]), "cover": feature_cover(a), "author": author_of(a)["name"],
              "section": a.get("section") or ("opinion" if a.get("kind") == "Opinion" else "long-reads")} for a in feats]
    json.dump(fdata, open(os.path.join(ROOT, "data", "features.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.makedirs(os.path.join(ROOT, "features"), exist_ok=True)
    card = lambda f: f'''<li class="ev-card"><a href="{f["url"]}">{f'<img src="{f["cover"]}" alt="" loading="lazy" width="1600" height="900">' if f["cover"] else ""}
<span class="ev-group" style="--tier:#f37021">{e(f["kind"])}</span><h3>{e(f["title"])}</h3><p>{e(f["standfirst"])}</p></a></li>'''
    groups = [(k, n, d, [f for f in fdata if f["section"] == k]) for k, n, d in FEATURE_SECTIONS]
    groups = [g for g in groups if g[3]]
    jump = "".join(f'<a href="#{k}">{n}</a>' for k, n, d, fs in groups)
    secs = "".join(f'<section class="an-sec" id="{k}"><h2 class="section-title">{n}</h2><p class="small an-desc">{d}</p><ul class="ev-cards">{"".join(card(f) for f in fs)}</ul></section>' for k, n, d, fs in groups)
    fbody = f"""<main class="wrap"><section class="sched-head"><div><h1>Analysis</h1><p class="lede">Previews, lookbacks, data and long reads on table tennis around the world.</p></div></section>
{f'<nav class="hub-jump an-jump" aria-label="Sections">{jump}</nav>' if len(groups) > 1 else ""}{secs or '<p class="empty">The first analysis pieces are on their way.</p>'}</main>"""
    open(os.path.join(ROOT, "features", "index.html"), "w", encoding="utf-8").write(
        page("Analysis: table tennis long reads, opinion and data | Eleven", "Long reads on table tennis: analysis, opinion and original data from Eleven.", f"{SITE}/features/", fbody))

    open(os.path.join(ROOT, "about.html"), "w", encoding="utf-8").write(about_page())
    R = build_rankings.load()
    if R:
        with_article = {a.get("story_id") for a in arts}
        items = [(a.get("published", a["date"]), f"/news/{a['slug']}.html", " ".join([a["title"], a.get("standfirst", ""), *a["body"]])) for a in arts]
        items += [(s.get("published", s["date"]), f"/news/{s['id']}.html", " ".join([s["headline"], s["summary"], *(s.get("body") or [])]))
                  for s in NEWS.get("stories", []) if s["id"] not in with_article]
        items.sort(key=lambda x: x[0], reverse=True)
        desc = f'The official ITTF world table tennis rankings, {R["label"].split(", ", 1)[1]}: every ranked man and woman with points and movement.'
        open(os.path.join(ROOT, "rankings.html"), "w", encoding="utf-8").write(
            page("Table tennis world rankings (ITTF and WTT): men, women and doubles | Eleven", desc, f"{SITE}/rankings.html", build_rankings.body(R, items, tag_links()).replace('<main class="wrap rk">', '<main class="wrap rk">' + components.subnav("players", "/rankings.html"), 1)))
    open(os.path.join(ROOT, "contact.html"), "w", encoding="utf-8").write(contact_page())
    open(os.path.join(ROOT, "privacy.html"), "w", encoding="utf-8").write(privacy_page())
    corr = [(f"/news/{a['slug']}.html", a["title"], a.get("corrections") or []) for a in arts]
    corr += [(f"/news/{x['id']}.html", x["headline"], x.get("corrections") or []) for x in NEWS.get("stories", []) if x["id"] not in {a.get("story_id") for a in arts}]
    open(os.path.join(ROOT, "corrections.html"), "w", encoding="utf-8").write(corrections_page(corr))
    open(os.path.join(ROOT, "404.html"), "w", encoding="utf-8").write(not_found_page())

    today = dt.date.today().isoformat()
    urls = [(f"{SITE}/", today), (f"{SITE}/schedule.html", today), (f"{SITE}/rankings.html", ((R or {}).get("date") or today)[:10]), (f"{SITE}/about.html", today), (f"{SITE}/contact.html", today), (f"{SITE}/privacy.html", today), (f"{SITE}/corrections.html", today), (f"{SITE}/news/", arts[0]["date"] if arts else today)]
    urls += [(f"{SITE}/news/page-{n}.html", today) for n in range(2, max(1, -(-len(arts) // NEWS_PER_PAGE)) + 1)]
    urls += [(f"{SITE}/news/{a['slug']}.html", a.get("modified", a["date"])[:10]) for a in arts]
    urls += [(f"{SITE}/news/{b['slug']}.html", b.get("modified", b["date"])[:10]) for b in brief_urls]
    urls += [(f"{SITE}/features/", today)]
    def hub_lastmod(h):
        # Real change dates so Google trusts lastmod: finished events stop changing the day after they end (or with their
        # newest story); events on now or within a fortnight change daily; later ones change with their newest story
        ev = HUBS.get(h) or {}
        start, end = ev.get("start") or today, ev.get("end") or ev.get("start") or today
        newest = max([(a.get("modified") or a.get("published") or a["date"])[:10] for a in arts if a.get("event") == h] or [""])
        soon = (dt.date.today() + dt.timedelta(days=14)).isoformat()
        if end < today:
            return min(today, max(newest, (dt.date.fromisoformat(end) + dt.timedelta(days=1)).isoformat()))
        if start <= soon:
            return today
        return newest or today[:8] + "01"
    urls += [(f"{SITE}/events/", today)] + [(f"{SITE}/events/{h}.html", hub_lastmod(h)) for h in hubs]
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    sm += "".join(f"  <url><loc>{e(u)}</loc><lastmod>{d}</lastmod></url>\n" for u, d in urls) + "</urlset>\n"
    open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8").write(sm)
    open(os.path.join(ROOT, "robots.txt"), "w", encoding="utf-8").write("".join(f"User-agent: {u}\nDisallow: /\n\n" for u in ("Keenable", "LinkupBot", "Baiduspider", "meta-webindexer")) + f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\nSitemap: {SITE}/news-sitemap.xml\n"
                                                                   "Sitemap: https://defensive.eleventabletennis.com/chop-sitemap.xml\n")
    # Google News sitemap: every story from the last two days, quick updates included
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=2)
    recent = [a for a in arts + brief_urls if dt.datetime.fromisoformat(a.get("published", a["date"] + "T09:00:00Z").replace("Z", "+00:00")) >= cutoff]
    ns = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">']
    for a in recent:
        ns.append(f"  <url><loc>{SITE}/news/{e(a['slug'])}.html</loc><news:news><news:publication><news:name>Eleven</news:name><news:language>en</news:language></news:publication>"
                  f"<news:publication_date>{e(a.get('published', a['date'] + 'T09:00:00Z'))}</news:publication_date><news:title>{e(a['title'])}</news:title></news:news></url>")
    ns.append("</urlset>")
    open(os.path.join(ROOT, "news-sitemap.xml"), "w", encoding="utf-8").write("\n".join(ns) + "\n")
    try:   # shocks and upsets for the news runs (STYLE.md, "Shocks and upsets")
        import upsets
        upsets.main()
    except Exception as ex:
        print("upsets: skipped,", ex)
    try:   # Competition pages: /competitions/<slug> (tools/build_competitions.py, data/competitions)
        import build_competitions as BC
        comps = BC.load_all()
        os.makedirs(os.path.join(ROOT, "competitions"), exist_ok=True)
        today_c = dt.datetime.now(UK).date().isoformat()
        with_art = {a.get("story_id") for a in arts}
        for c in comps:
            ids = {h["id"] for h in BC.hubs_for(c, EVENTS["events"])}
            for k in c.get("children", []):
                kc = next((x for x in comps if x["slug"] == k), None)
                if kc:
                    ids |= {h["id"] for h in BC.hubs_for(kc, EVENTS["events"])}
            items = [(a, f"/news/{a['slug']}.html", a.get("published", a["date"]), f"By {author_of(a)['name']}, {pub_time(a)}") for a in arts if (event_of(a) or {}).get("id") in ids]
            items += [(x, f"/news/{x['id']}.html", x.get("published", x["date"]), f"By {author_of(x)['name']}, {pub_time(x)}") for x in NEWS.get("stories", []) if x.get("event") in ids and x["id"] not in with_art]
            items.sort(key=lambda x: x[2], reverse=True)
            body = BC.page(c, comps, EVENTS["events"], items, today_c)
            img = BC.header_img(c)
            desc = c.get("description") or f'{c["name"]}: every winner and host since {c.get("founded", "the start")}, records, prize money, ranking points and news.'
            open(os.path.join(ROOT, "competitions", c["slug"] + ".html"), "w", encoding="utf-8").write(
                page(f'{c["name"]}: winners, history and records | Eleven', desc, f'{SITE}/competitions/{c["slug"]}.html', body, og_image=SITE + img if img else None))
            urls.append((f'{SITE}/competitions/{c["slug"]}', today_c))
        open(os.path.join(ROOT, "competitions", "index.html"), "w", encoding="utf-8").write(
            page("Competitions: winners, history and records | Eleven", "The sport's recurring titles: every winner, host and record, from the World Championships to the Grand Smashes.",
                 f"{SITE}/competitions/", BC.index(comps, EVENTS["events"], today_c)))
        urls.append((f"{SITE}/competitions/", today_c))
        print("competitions:", len(comps))
    except Exception as ex:
        import traceback
        traceback.print_exc()
        print("competitions: skipped,", ex)
    urls += build_guides.build(page, SITE, AUTHORS, avatar, linkify)
    # The schedule page is hand-written: its "Explained" block is filled in between markers
    sp = os.path.join(ROOT, "schedule.html")
    st = open(sp, encoding="utf-8").read()
    st = re.sub(r"<!--xp-->.*?<!--/xp-->", lambda m: "<!--xp-->" + explainers.block(explainers.pick(["events"]), "top") + "<!--/xp-->", st, flags=re.S)
    open(sp, "w", encoding="utf-8").write(st)
    # Club pages: stories with their summary and league, for the league news lists
    extra = {s["id"]: s for s in NEWS.get("stories", [])}
    club_stories = [{**i, "summary": extra.get(i["id"], {}).get("summary", ""), "league": extra.get(i["id"], {}).get("league")} for i in story_list(arts)]
    club_stories.sort(key=lambda i: i["published"], reverse=True)
    urls += build_clubs.build(page, SITE, club_stories)
    urls += build_tags.build(page, SITE, TG, TAG_ITEMS, build_rankings.load(), HUBS)
    try:   # The Chop, the defensive-players site at /defensive/ (tools/build_chop.py)
        import build_chop
        print("The Chop:", build_chop.build())
    except Exception as ex:
        print("The Chop: skipped,", ex)
    purls, _ = build_players.build(page, SITE, TAG_ITEMS, HUBS, build_rankings.load(), ROSTER, TG)
    urls += purls
    import build_search   # site search: search-index.json and search.html (the full-text index is built by Pagefind after this)
    build_search.build(page, SITE, arts, EVENTS["events"], build_clubs.LEAGUES)
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    sm += "".join(f"  <url><loc>{e(u)}</loc><lastmod>{d}</lastmod></url>\n" for u, d in urls) + "</urlset>\n"
    open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8").write(sm)

    def rfc822(a):
        d = dt.datetime.fromisoformat(a.get("published", a["date"] + "T09:00:00+00:00").replace("Z", "+00:00"))
        return d.strftime("%a, %d %b %Y %H:%M:%S +0000")
    rss = ['<?xml version="1.0" encoding="UTF-8"?>', '<rss version="2.0"><channel>', "<title>Eleven</title>", f"<link>{SITE}/</link>",
           "<description>Table tennis news from around the world</description>", "<language>en-gb</language>"]
    for a in arts[:30]:
        rss.append(f"<item><title>{e(a['title'])}</title><link>{SITE}/news/{e(a['slug'])}.html</link><guid>{SITE}/news/{e(a['slug'])}.html</guid>"
                   f"<pubDate>{rfc822(a)}</pubDate><description>{e(a['standfirst'])}</description></item>")
    rss.append("</channel></rss>")
    open(os.path.join(ROOT, "feed.xml"), "w", encoding="utf-8").write("\n".join(rss) + "\n")
    print(f"built {len(arts)} articles, {briefs} short pages, archive, sitemap ({len(urls)} URLs), robots.txt, feed.xml")


REDIRECT_MARK = "# --- generated by build_site.py: tags that now live on their own page (do not edit below) ---"


def write_redirects():
    """Old /tag/<slug> links for players go to the profile, and for events without stories to the event page.
    These go to data/tag-redirects.json, which worker.js answers: Cloudflare refuses a _redirects file of more than
    2,000 rules, and there is one of these for every player. _redirects keeps only the hand-written rules above the marker."""
    path = os.path.join(ROOT, "_redirects")
    hand = open(path, encoding="utf-8").read().split(REDIRECT_MARK)[0].rstrip("\n") if os.path.exists(path) else ""
    moves = {slug: u for slug, u in sorted(build_tags.ENTITY.items())}
    # An event with no stories of its own has no topic page: old links to one go to the event page
    used = {s for it in TAG_ITEMS for s in it["all"]}
    for ev in EVENTS["events"]:
        if ev["id"] not in used and (ev.get("start") or "") >= "2024":
            moves[ev["id"]] = f'/events/{ev["id"]}.html'
    # An undated event tag (/tag/wtt-feeder-chennai) goes to its latest dated tag page (/tag/wtt-feeder-chennai-2026):
    # Google found the undated forms in old links and reports them as 404s (Search Console, December 2026)
    latest = {}
    for s_ in used:
        m_ = re.match(r"(.+)-(20\d\d)$", s_)
        if m_ and m_.group(1) not in used and m_.group(1) not in moves:
            latest[m_.group(1)] = max(latest.get(m_.group(1), ""), s_)
    moves.update({base: f"/tag/{s_}" for base, s_ in latest.items()})
    json.dump(moves, open(os.path.join(ROOT, "data", "tag-redirects.json"), "w", encoding="utf-8"), separators=(",", ":"))
    # A quick update that grew into a full article keeps its story id but moves to the article's slug: the old
    # /news/<story id> address (shared, indexed) would otherwise be a 404. Only stories with an article are listed,
    # and those never get a quick-update page of their own, so no live page is ever redirected.
    moved, taken = [], {l.split()[0] for l in hand.splitlines() if l.strip() and not l.startswith("#")}
    for a in load_articles():
        sid = a.get("story_id")
        if sid and sid != a["slug"]:
            moved += [f'{src} /news/{a["slug"]} 301' for src in (f"/news/{sid}.html", f"/news/{sid}") if src not in taken]
    gen = (f"\n{REDIRECT_MARK}\n# Generated by tools/build_site.py: quick updates that became full articles under a new slug\n"
           + "\n".join(moved)) if moved else ""
    open(path, "w", encoding="utf-8").write(hand + gen + "\n")
    rules = sum(1 for l in (hand + gen).splitlines() if l.strip() and not l.startswith("#"))
    if rules > 1800:
        print(f"redirects warning: _redirects has {rules} rules; Cloudflare refuses more than 2,000")


def tag_links():
    """Player and country tags that have stories, for the rankings page."""
    have = {s for it in TAG_ITEMS for s in it["all"]}
    pl = {t["name"]: build_tags.url(TG, s) for s, t in TG.tags.items() if t["type"] == "player" and s in have and s not in build_tags.BLOCKED}
    pl.update(PROFILES)
    co = {t["code"]: build_tags.url(TG, s) for s, t in TG.tags.items() if t["type"] == "country" and s in have}
    return {"p": pl, "c": co}


def hub_held(ev, schedule):
    """Minor events (under 3 stars) more than a month away are kept out of search until a month before they start
    (Tom, 14 December 2026, AdSense "low-value content"): their pages are dates and little else that far out."""
    import poster_tiers   # the stars shown on the site: Feeder 1, Contender 2, Star Contender 3, Champions and continental 4
    return poster_tiers.stars(ev) < 3 and (ev.get("start") or "") > (dt.date.today() + dt.timedelta(days=30)).isoformat()


def build_hubs(arts):
    """Event hub pages, their calendars, the events index and data/event-index.json."""
    os.makedirs(os.path.join(ROOT, "events"), exist_ok=True)
    schedule = json.load(open(os.path.join(ROOT, "data", "schedule.json"), encoding="utf-8"))
    today = dt.datetime.now(UK).date().isoformat()
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    with_article = {a.get("story_id") for a in arts}
    for ev in EVENTS["events"]:
        items = []
        for a in arts:
            if event_of(a) is ev:
                items.append((a, f"/news/{a['slug']}.html", a.get("published", a["date"]), f"By {author_of(a)['name']}, {pub_time(a)}"))
        for s in NEWS.get("stories", []):
            if s.get("event") == ev["id"] and s["id"] not in with_article:
                items.append((s, f"/news/{s['id']}.html", s.get("published", s["date"]), f"By {author_of(s)['name']}, {pub_time(s)}"))
        items.sort(key=lambda x: x[2], reverse=True)
        body = build_events.hub(ev, items, schedule, today, NEWS)
        place = ev.get("venue") or ev["city"]
        import event_guide
        g = event_guide.load(ev["id"]) or {}
        desc = g.get("seo_desc") or event_summary(ev)
        poster = build_events.poster(ev)
        open(os.path.join(ROOT, "events", ev["id"] + ".html"), "w", encoding="utf-8").write(
            page(f'{g["seo_title"]} | Eleven' if g.get("seo_title") else f'{ev["name"]} {ev["year"]}: results, draw and schedule | Eleven', desc, f'{SITE}/events/{ev["id"]}.html', body,
                 event_ld(ev, poster), og_image=SITE + poster if poster else None, robots="noindex,follow" if hub_held(ev, schedule) else None))
        if ev.get("start"):
            open(os.path.join(ROOT, "events", ev["id"] + ".ics"), "w", encoding="utf-8", newline="").write(build_events.calendar(ev, schedule, SITE, stamp))
    open(os.path.join(ROOT, "events", "index.html"), "w", encoding="utf-8").write(
        page("Tournaments | Eleven", "Every major table tennis tournament: WTT events, World Championships, World Cups and continental championships, with draws, results, schedules and news.", f"{SITE}/events/", build_events.index_page(EVENTS, today)))
    json.dump(build_events.event_index(EVENTS), open(os.path.join(ROOT, "data", "event-index.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return [ev["id"] for ev in EVENTS["events"] if not hub_held(ev, schedule)]


def long_day(iso):
    d = dt.date.fromisoformat(iso[:10])
    return f"{d.day} {d:%B %Y}"


def correction_note(a):
    """'Correction': what was changed, and when, on a story corrected after it went live (see /corrections.html)."""
    cs = [c for c in a.get("corrections") or [] if c.get("text") and c.get("date")]
    if not cs:
        return ""
    items = "".join(f'<p><time datetime="{e(c["date"])}">{long_day(c["date"])}</time>: {e(c["text"])}</p>' for c in cs)
    return (f'<section class="article-correction" id="correction"><h2>{"Correction" if len(cs) == 1 else "Corrections"}</h2>{items}'
            f'<p class="small">How Eleven handles mistakes: <a href="/corrections.html">corrections policy</a>.</p></section>')


def not_found_page():
    """404.html: Cloudflare serves it for any address with no page (wrangler.jsonc, "not_found_handling")."""
    latest = "".join(f'<li><a href="{i["url"]}">{e(i["title"])}</a><span class="meta">{short_when(i["published"])}</span></li>'
                     for i in sorted(STORIES, key=lambda i: i["published"], reverse=True)[:6])
    links = "".join(f'<li><a href="{u}"><b>{e(t)}</b><span>{e(d)}</span></a></li>' for u, t, d in (
        ("/", "Home", "The latest news and scores"), ("/events/", "Tournaments", "Draws, results and schedules"),
        ("/rankings.html", "Players", "World rankings and profiles"), ("/clubs/", "Club game", "League tables, results and fixtures"),
        ("/features/", "Analysis", "Longer reads"), ("/guide/", "Guide", "How table tennis works")))
    body = f"""<main class="wrap nf">
<section class="nf-head"><p class="small-label">Error 404</p><h1>Sorry, we can't find that page</h1>
<p class="lede">It may have moved, or the address may have a typo. Every story we've published is still on the site, so try the latest news or one of the sections below.</p></section>
<div class="nf-grid"><section><h2 class="rule-title">Latest news</h2><ol class="nf-latest">{latest}</ol><a class="panel-link" href="/news/">All news</a></section>
<section><h2 class="rule-title">Sections</h2><ul class="nf-links">{links}</ul></section></div>
</main>"""
    return page("Page not found | Eleven", "The page you were looking for isn't on Eleven.", f"{SITE}/404.html", body, robots="noindex")


def corrections_page(items):
    """The corrections policy, with every correction made to a story listed under it, newest first."""
    rows = sorted(((c["date"], url, title, c["text"]) for url, title, cs in items for c in cs if c.get("date") and c.get("text")), reverse=True)
    log = "".join(f'<li><time datetime="{e(d)}">{long_day(d)}</time> <a href="{e(u)}">{e(t)}</a><span>{e(x)}</span></li>' for d, u, t, x in rows)
    body = f"""<main class="wrap info-wrap">
<section class="sched-head"><div><h1>Corrections</h1>
<p class="lede">How Eleven puts mistakes right, and every correction we have made.</p></div></section>
<div class="info-grid"><div class="info-body">
<h2>Our approach</h2>
<p>Eleven checks every name, score, date and quote against its source before a story is published. When something still turns out to be wrong, we correct it as quickly as we can and say so. Corrections are handled by the editor, Tom Mortimer.</p>
<h2>How we correct</h2>
<p><strong>Factual errors</strong>, such as a wrong score, result, name, date, ranking or quote, or a quote credited to the wrong person, are corrected in the story. A note at the foot of the story says what was wrong and when it was fixed, and the correction is listed below.</p>
<p><strong>Small slips</strong>, such as spelling, typing or style mistakes that do not change the meaning, are fixed without a note.</p>
<p><strong>Updates</strong> are different from corrections. When a story develops, for example a result comes in or a player withdraws, we update the story and change its date, without a correction note.</p>
<p>We do not delete stories to hide mistakes. A story is only taken down for legal reasons, and if that happens we say so here.</p>
<h2>Tell us</h2>
<p>If you spot a mistake, tell us through the <a href="/contact.html">contact page</a>, with a link to the story and, if you can, a source. We check every report and reply when a correction is made.</p>
<h2>Corrections made</h2>
{f'<ul class="corr-log">{log}</ul>' if log else '<p>No corrections yet.</p>'}
</div></div>
</main>"""
    return page("Corrections | Eleven", "How Eleven corrects mistakes, and a list of every correction made to a story.", f"{SITE}/corrections.html", body)


def about_page():
    body = f"""<main class="wrap info-wrap">
<section class="sched-head"><div><h1>About Eleven</h1>
<p class="lede">Table tennis news from around the world, for people who love the sport.</p></div></section>
<div class="info-grid"><div class="info-body">
<h2>A note from the editor</h2>
<p>I started Eleven because I couldn't find what I wanted to read. I've spent years as a sports journalist, writing for The Guardian, ESPN, The Independent, Sky Sports and the BBC, and I play table tennis recreationally at a club in Birmingham. But following the sport in English meant chasing results across federation sites, translating Chinese and Japanese reports, and missing most of the club game entirely.</p>
<p>So Eleven puts it in one place: the big tournaments, the leagues in China, Germany, Japan and France, the English game, rankings, live scores and a calendar you can add to your phone. It's free to read. No betting ads, ever. We won't sell your data or anything like that. Just pure table tennis, for the fans.</p>
<p class="info-sign"><em>Tom Mortimer, editor</em></p>
<h2>How we work</h2>
<p>We read coverage in English, Chinese, Japanese, Korean, German and French, and link to the original whenever a story relies on someone else's reporting. If something has been reported but not confirmed, we say so. Rankings come from the official ITTF list, and fixtures from organisers' published schedules.</p>
<h2>Spotted a mistake?</h2>
<p>Tell us through the <a href="/contact.html">contact page</a> and we'll fix it and note the change at the foot of the story. Every correction is listed on the <a href="/corrections.html">corrections page</a>.</p>
<h2>Support Eleven</h2>
<p>Eleven is independent and free to read, with no betting ads and no selling your data. Support from readers helps keep the site running. <a href="https://ko-fi.com/11tabletennis" target="_blank" rel="noopener">Support Eleven on Ko-fi</a>. Reading and sharing it helps just as much.</p>
<h2>Photos and illustrations</h2>
<p>Photos are used under Creative Commons and other free licences, with the photographer and licence credited on each image. Illustrations are drawn for Eleven.</p>
</div>
</div>
</main>"""
    return page("About | Eleven", "About Eleven: independent table tennis news, results, rankings and fixtures from around the world, for the fans.", f"{SITE}/about.html", body)


def privacy_page():
    body = """<main class="wrap info-wrap">
<section class="sched-head"><div><h1>Privacy and cookies</h1>
<p class="lede">What Eleven and The Chop collect, who handles it and the choices you have. Last updated 22 November 2026.</p></div></section>
<div class="info-grid"><div class="info-body">
<h2>Who we are</h2>
<p>Eleven (eleventabletennis.com) is a table tennis news site run by the Eleven Team. It also runs The Chop (defensive.eleventabletennis.com), and this policy covers both. We are the controller of the personal data described here. To ask about your data, use the <a href="/contact">contact page</a>.</p>
<h2>What we collect</h2>
<p><strong>Contact form.</strong> If you write to us, we receive your name, email address, the topic and your message. We use them only to reply and to keep a record of the conversation, and we keep them for as long as that is needed. The form is delivered by Web3Forms, which passes the message to our inbox.</p>
<p><strong>Visit data.</strong> Our host, Cloudflare, processes your IP address and basic request details to deliver the site and keep it secure. We also use Cloudflare Web Analytics to count visits. It does not use cookies and does not follow you across other sites, so it runs whatever you choose in the cookie banner.</p>
<p><strong>Fonts and icons.</strong> Pages load fonts from Google Fonts and flag icons from the jsDelivr network, so your browser sends its IP address to those providers when a page opens. The Chop plays videos through YouTube's privacy-enhanced player only after you click a video.</p>
<h2>Our promise on your data</h2>
<p>We do not sell your data, rent it or share it with anyone for their own use. We collect nothing beyond what is described on this page, and we use it for nothing except running Eleven and The Chop and making them better for readers. There are no accounts, no sign-ups and no profiles built about you.</p>
<h2>Cookies</h2>
<p>When you first visit, a banner asks you to accept or reject cookies. Nothing that sets cookies loads until you accept. If you reject, or ignore the banner, only the essential cookie that remembers your choice is set, and the site works the same.</p>
<p><strong>Why we use Google Analytics.</strong> If you accept, Google Tag Manager loads Google Analytics. It tells us which stories, players and tournaments readers want, so we can write more of what helps you and tailor what we publish to your interests. It also shows which countries readers visit from, so we can cover the events, leagues and times that matter where you are. We read the results as totals, not as information about named people.</p>
<p><strong>Your choice.</strong> We store it in a cookie called eleven_consent for six months, shared between Eleven and The Chop. Change it at any time with the Privacy settings link in the footer of every page. Rejecting after accepting removes the Google cookies we can reach, and you can clear the rest in your browser.</p>
<h2>Our legal basis</h2>
<p>We handle contact messages because it is in our legitimate interest to answer the people who write to us. We rely on your consent for analytics cookies, and you can withdraw it at any time. Site security and delivery are also legitimate interests.</p>
<h2>Who receives your data</h2>
<p>Cloudflare (hosting and visit counts), Web3Forms (the contact form), Google (fonts, and analytics only if you accept), YouTube (videos on The Chop) and jsDelivr (icons). Some of these providers are based outside the UK. They use recognised safeguards for those transfers. We do not sell personal data.</p>
<h2>Your rights</h2>
<p>Under UK data protection law you can ask to see the data we hold about you, correct it, delete it, restrict or object to its use, and receive a copy. Contact us through the <a href="/contact">contact page</a> and we will reply within a month. If you are unhappy with how we handle your data, you can complain to the Information Commissioner's Office at <a href="https://ico.org.uk" rel="noopener">ico.org.uk</a>.</p>
<h2>Changes</h2>
<p>We will update this page if what we collect changes, and change the date at the top.</p>
</div></div>
</main>"""
    return page("Privacy and cookies | Eleven", "How Eleven handles personal data and cookies.", f"{SITE}/privacy.html", body)


def contact_page():
    key = NEWS.get("contact", {}).get("web3forms_key", "")
    body = f"""<main class="wrap info-wrap">
<section class="sched-head"><div><h1>Contact</h1>
<p class="lede">Story tips, corrections, advertising or anything else. Send us a message and we'll get back to you.</p></div></section>
<div class="info-grid"><div>
<form class="panel contact-form" id="contact-form" data-key="{e(key)}" novalidate>
  <input type="hidden" name="subject" value="New message from Eleven">
  <input type="checkbox" name="botcheck" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">
  <label>Your name<input name="name" required autocomplete="name"></label>
  <label>Email<input name="email" type="email" required autocomplete="email" placeholder="name@example.com"></label>
  <label>What's it about?<select name="topic">
    <option>General enquiry</option><option>Story tip</option><option>Club news</option><option>Correction</option><option>Advertising</option></select></label>
  <label>Message<textarea name="message" rows="6" required></textarea></label>
  <p class="form-error" id="form-error" role="alert" hidden></p>
  <button class="btn btn-primary" type="submit">Send message</button>
  <p class="form-done" id="form-done" role="status" hidden>Message sent. Thanks, we'll reply as soon as we can.</p>
</form></div>
<aside class="info-side">
<section class="panel"><h2 class="panel-title">Corrections</h2><p class="author-bio">Choose "Correction", include the link to the story and tell us what needs fixing. Corrections and story tips go to the editor, Tom Mortimer.</p></section>
<section class="panel" id="advertise"><h2 class="panel-title">Advertise with Eleven</h2><p class="author-bio">Eleven reaches table tennis players and fans across the UK and beyond. Choose "Advertising" and tell us what you have in mind.</p></section>
</aside></div>
</main>
<script>
(function () {{
  const form = document.getElementById("contact-form"), err = document.getElementById("form-error"), done = document.getElementById("form-done");
  const topic = new URLSearchParams(location.search).get("topic") || (location.hash === "#advertise" ? "Advertising" : "");
  if (topic) [...form.topic.options].forEach((o) => {{ if (o.text === topic) o.selected = true; }});
  const show = (m) => {{ err.textContent = m; err.hidden = !m; }};
  form.addEventListener("input", () => show(""));
  form.addEventListener("submit", async (ev) => {{
    ev.preventDefault();
    if (!form.name.value.trim()) return show("Enter your name.");
    if (!/^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$/.test(form.email.value)) return show("Enter a valid email address.");
    if (!form.message.value.trim()) return show("Write a message first.");
    if (!form.dataset.key) return show("The contact form isn't switched on yet. Please try again soon.");
    const data = new FormData(form); data.append("access_key", form.dataset.key);
    data.set("subject", "Eleven: " + form.topic.value);
    const btn = form.querySelector("button"); btn.disabled = true; btn.textContent = "Sending";
    try {{
      const r = await fetch("https://api.web3forms.com/submit", {{ method: "POST", body: data }}).then((x) => x.json());
      if (!r.success) throw new Error(r.message);
      form.querySelectorAll("label, button").forEach((x) => x.hidden = true); done.hidden = false;
    }} catch (e) {{ show("Your message didn't send. Check your connection and try again."); btn.disabled = false; btn.textContent = "Send message"; }}
  }});
}})();
</script>"""
    return page("Contact | Eleven", "Contact Eleven with story tips, corrections or advertising enquiries.", f"{SITE}/contact.html", body)


def check_schedule():
    """Warn about schedule entries that would break the page or the calendar feed."""
    s = json.load(open(os.path.join(ROOT, "data", "schedule.json"), encoding="utf-8"))
    ids, problems = set(), []
    for ev in s.get("events", []):
        try:
            if dt.date.fromisoformat(ev["end"]) < dt.date.fromisoformat(ev["start"]):
                problems.append(f'{ev["id"]}: ends before it starts')
        except (KeyError, ValueError) as err:
            problems.append(f'{ev.get("id", "?")}: bad or missing date ({err})')
        if ev.get("id") in ids:
            problems.append(f'{ev["id"]}: duplicate id')
        ids.add(ev.get("id"))
    for fx in s.get("fixtures", []):
        if fx.get("event_id") not in ids:
            problems.append(f'fixture {fx.get("id")}: unknown event_id {fx.get("event_id")}')
        try:
            dt.datetime.fromisoformat(fx["start"].replace("Z", "+00:00"))
        except (KeyError, ValueError):
            problems.append(f'fixture {fx.get("id")}: bad start time')
    for p in problems:
        print("schedule warning:", p)
    return problems


CLEAN_RE = re.compile(r"(?<=[\"'(=\s>])((?:https://(?:eleventabletennis\.com|tt-news\.tommorti\.workers\.dev))?/(?:[\w\-]+/)*)([\w\-]+)\.html")


def clean_url(text):
    """Cloudflare serves /news/x.html at /news/x (and redirects the .html form), so every URL Eleven
    publishes uses the clean form: /news/x, /rankings, /guide/ (for guide/index.html)."""
    return CLEAN_RE.sub(lambda m: m.group(1) + ("" if m.group(2) == "index" else m.group(2)), text)


def clean_urls():
    files = [os.path.join(ROOT, f) for f in ("sitemap.xml", "news-sitemap.xml", "feed.xml", "rankings.html", "about.html", "contact.html", "privacy.html",
                                             "corrections.html", "calendar.ics", "search.html", "index.html", "schedule.html", "404.html")]
    for d in ("news", "events", "features", "guide", "tag", "players", "clubs", "competitions"):
        files += glob.glob(os.path.join(ROOT, d, "*.html")) + glob.glob(os.path.join(ROOT, d, "*.ics"))
    files += [os.path.join(ROOT, "data", f) for f in ("article-index.json", "event-index.json", "top-stories.json", "lead.json", "features.json", "tags.json")]
    for f in files:
        if os.path.exists(f):
            t = open(f, encoding="utf-8").read()
            c = clean_url(t)
            if c != t:
                open(f, "w", encoding="utf-8").write(c)


def prerender_home():
    """The homepage is drawn by app.js, so without this its HTML holds no stories: search engines' first pass, link
    previews and readers on slow connections would see an empty page. Writes the lead story, Top stories and the
    newest headlines into index.html; app.js replaces them with the full layout as soon as it runs."""
    path = os.path.join(ROOT, "index.html")
    news = json.load(open(os.path.join(ROOT, "data", "news.json"), encoding="utf-8"))
    arts = json.load(open(os.path.join(ROOT, "data", "article-index.json"), encoding="utf-8"))
    top = json.load(open(os.path.join(ROOT, "data", "top-stories.json"), encoding="utf-8"))
    feats = {f["slug"]: f for f in json.load(open(os.path.join(ROOT, "data", "features.json"), encoding="utf-8"))}
    url = lambda s: (arts.get(s["id"]) or {}).get("url") or f"/news/{s['id']}"
    stamp = lambda s: (arts.get(s["id"]) or {}).get("published") or s.get("published") or s.get("date") or ""
    stories = sorted(news.get("stories", []), key=stamp, reverse=True)
    if not stories:
        return
    try:
        lead_id = json.load(open(os.path.join(ROOT, "data", "lead.json"), encoding="utf-8")).get("lead")
    except Exception:
        lead_id = None
    lead = next((s for s in stories if s["id"] == lead_id), None) or next((s for s in stories if s.get("top")), stories[0])
    rest = [s for s in stories if s is not lead]
    by_id = {s["id"]: (s["headline"], url(s)) for s in rest}
    by_id.update({k: (f.get("top_title") or f["title"], f["url"]) for k, f in feats.items()})
    tops = [by_id[k] for k in top if k in by_id][:5]
    lead_html = (f'<!--pre--><article class="big"><div class="big-text"><h1><a class="stretch" href="{e(url(lead))}">{e(lead["headline"])}</a></h1>'
                 f'<p>{e(lead.get("summary") or "")}</p></div></article><!--/pre-->')
    tops_html = "<!--pre-->" + "".join(f'<li><a href="{e(u)}">{e(h)}</a></li>' for h, u in tops) + "<!--/pre-->"
    latest_html = ('<!--pre--><ul class="pre-list">' + "".join(f'<li><a href="{e(url(s))}">{e(s["headline"])}</a></li>' for s in rest[:10])
                   + "</ul><!--/pre-->")
    t = open(path, encoding="utf-8").read()
    for open_tag, close_tag, inner in (('<div id="lead">', "</div>", lead_html), ('<ol id="second">', "</ol>", tops_html),
                                       ('<div id="stories" class="promos">', "</div>", latest_html)):
        t = re.sub(re.escape(open_tag) + r"(?:<!--pre-->.*?<!--/pre-->)?" + re.escape(close_tag), lambda m: open_tag + inner + close_tag, t, count=1, flags=re.S)
    open(path, "w", encoding="utf-8").write(t)


def version_assets():
    """Browsers keep styles.css and the scripts for a long time, so a fix could stay invisible to returning readers.
    Every page names each file with a short hash of its contents (/widgets.js?v=ab12cd34): a changed file gets a new address."""
    import hashlib
    names = ("styles.css", "consent.js", "img/flags/flags.css", "fonts/fonts.css", "prefs.js", "widgets.js", "live.js", "livetext.js", "app.js", "fixtures.js", "matchpop.js", "schedule.js", "localtime.js", "search.js", "search.css")
    ver = {n: hashlib.md5(open(os.path.join(ROOT, n), "rb").read()).hexdigest()[:8] for n in names if os.path.exists(os.path.join(ROOT, n))}
    rx = re.compile(r'((?:src|href)=")(/?)(' + "|".join(re.escape(n) for n in ver) + r')(?:\?v=\w+)?(")')
    files = glob.glob(os.path.join(ROOT, "*.html"))
    for d in ("news", "events", "features", "guide", "tag", "players", "clubs", "competitions", "p0", "pt"):
        files += glob.glob(os.path.join(ROOT, d, "**", "*.html"), recursive=True)
    for f in files:
        t = open(f, encoding="utf-8").read()
        c = rx.sub(lambda m: f"{m.group(1)}{m.group(2)}{m.group(3)}?v={ver[m.group(3)]}{m.group(4)}", t)
        if c != t:
            open(f, "w", encoding="utf-8").write(c)


if __name__ == "__main__":
    main()
    check_schedule()
    # Rebuild the subscribable calendar on every deploy so it always matches data/schedule.json
    import runpy
    runpy.run_path(os.path.join(ROOT, "tools", "build_calendar.py"), run_name="__main__")
    # Facts for live text: head-to-heads, season records and form for the players of events on now (livetext.js)
    runpy.run_path(os.path.join(ROOT, "tools", "livetext_facts.py"), run_name="__main__")
    clean_urls()
    prerender_home()
    version_assets()
