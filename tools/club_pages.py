"""Club pages: /clubs/teams/<slug>.html for every club in data/clubs/info/clubs.json.

Each page joins the researched history (founded, base, venue, coach, honours, European record, notable former players,
all cited) with this season's data from the league files: tables, results, fixtures and squads. Club names elsewhere on
the site link here through link() (build_clubs.pname for team names, the head-to-head grids, squads and player profiles).
"""
import json, os, re, unicodedata, datetime as dt, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
e = lambda s: html.escape(str(s), quote=True)
FLAGS = {"Germany": "de", "China": "cn", "Japan": "jp", "France": "fr", "Britain": "gb", "England": "gb-eng", "Scotland": "gb-sct",
         "Wales": "gb-wls", "Northern Ireland": "gb-nir", "United States": "us", "India": "in", "Poland": "pl", "Czech Republic": "cz",
         "Spain": "es", "Italy": "it", "Austria": "at", "Croatia": "hr", "Slovakia": "sk", "Hungary": "hu", "Romania": "ro",
         "Denmark": "dk", "Belgium": "be", "Portugal": "pt", "Sweden": "se", "Netherlands": "nl", "Luxembourg": "lu"}
_REG = {}


def key(n):
    n = unicodedata.normalize("NFKD", n or "").encode("ascii", "ignore").decode().lower()
    return " ".join(re.findall(r"[a-z0-9]+", n))


def clubs():
    if not _REG:
        try:
            data = json.load(open(os.path.join(ROOT, "data", "clubs", "info", "clubs.json"), encoding="utf-8"))["clubs"]
        except Exception:
            data = []
        _REG["list"] = data
        _REG["by"] = {key(n): c for c in data for n in [c["name"], *c.get("aliases", [])]}
    return _REG["list"]


def find(name):
    clubs()
    return _REG["by"].get(key(name))


def url(name):
    c = find(name)
    return f'/clubs/teams/{c["slug"]}.html' if c else None


def link(name, text=None):
    u = url(name)
    t = e(text if text is not None else name)
    return f'<a href="{u}">{t}</a>' if u else t


def _years(ys):
    ys = [str(y) for y in ys or []]
    return f' <span class="pl-sub">{len(ys)}: {e(", ".join(ys))}</span>' if len(ys) > 1 else (f' <span class="pl-sub">{e(ys[0])}</span>' if ys else "")


def page(c, leagues, load, load_squads, match_row, player_link):
    """Body HTML for one club."""
    names = {key(n) for n in [c["name"], *c.get("aliases", [])]}
    mine = lambda n: key(n) in names
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M")
    # ---- this season, from the league files
    season_rows, res, fix, squads, coach_sq = [], [], [], [], None
    for lg in leagues:
        for cid, tag, title in lg["comps"]:
            if cid.startswith("kttp"):
                continue
            d = load(cid) or {}
            label = f'{lg["name"]}{"" if tag == "Mixed" else " (" + tag.lower() + ")"}'
            for g in (d.get("table") or {}).get("groups") or []:
                for r in g.get("rows") or []:
                    if mine(r["team"]):
                        rec = f'P{r.get("p", 0)} W{r.get("w", 0)} L{r.get("l", 0)}' + (f', {r["pts"]} pts' if r.get("pts") is not None else "")
                        season_rows.append(f'<li><a href="/clubs/{lg["slug"]}.html">{e(label)}</a> {e(d.get("season") or "")}'
                                           f'<span class="pl-sub">{e(g.get("name") + ": " if g.get("name") else "")}{_ord(r["pos"])} of {len(g["rows"])}, {e(rec)}</span></li>')
            for m in d.get("matches") or []:
                if m.get("label") or m.get("singles") or not (mine(m.get("home", "")) or mine(m.get("away", ""))):
                    continue
                (res if m.get("score") is not None else fix).append((m, label))
            sq = load_squads(cid) or {}
            for t in sq.get("teams") or []:
                if mine(t["team"]):
                    squads.append((label, t, sq.get("source") or {}))
                    coach_sq = coach_sq or t.get("coach")
    # a Champions League tie from yesterday to three days ahead: ETTU streams it on YouTube, so the page carries a player
    # for it (shown only while it is live or about to start; worker.js matches the stream by the two clubs' names)
    soon = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1)).strftime("%Y-%m-%d"), (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=3)).strftime("%Y-%m-%d")
    cl_tie = sorted([m for m, lab in fix if lab.startswith("Champions League") and soon[0] <= (m.get("when") or "")[:10] <= soon[1]], key=lambda m: m.get("when") or "")
    stream_sec = (f'<section class="hub-sec hub-stream-sec" id="watch-live"><div class="hub-stream" data-stream-auto data-stream-src="ettu" '
                  f'data-stream-teams="{e(cl_tie[0]["home"])}|{e(cl_tie[0]["away"])}" hidden></div></section>') if cl_tie else ""
    res.sort(key=lambda x: x[0].get("when") or "", reverse=True)
    fix = sorted([x for x in fix if (x[0].get("when") or "9999") >= now[:10]], key=lambda x: x[0].get("when") or "9999")
    # ---- facts
    flag = FLAGS.get(c.get("country") or "", "")
    facts = [("Founded", c.get("founded")), ("Based in", ", ".join(x for x in (c.get("city"), c.get("country")) if x)), ("Home venue", c.get("venue")),
             ("Coach", c.get("coach") or coach_sq), ("Website", c.get("website") and f'<a href="{e(c["website"])}" rel="noopener">{e(re.sub(r"^https?://(www\.)?", "", c["website"]).rstrip("/"))}</a>')]
    dl = "".join(f"<dt>{k}</dt><dd>{v if k == 'Website' else e(v)}</dd>" for k, v in facts if v)
    about = f'<p class="cl-about">{e(c["about"])}</p>' if c.get("about") else ""
    hl = lambda h: f'<li><b>{e(h["title"])}</b>{_years(h.get("years")) if h.get("years") else (" <span class=pl-sub>" + e(h["text"]) + "</span>" if h.get("text") else "")}</li>'
    hon = "".join(hl(h) for h in c.get("honours") or [])
    eur = "".join(hl(h) for h in c.get("europe") or [])
    nota = "".join(f'<li>{player_link(n)}</li>' for n in c.get("notable") or [])
    sec = lambda i, t, body: f'<section class="hub-sec" id="{i}"><h2 class="section-title">{t}</h2>{body}</section>' if body else ""
    sq_html = "".join(
        f'<div class="cl-squad"><h4>{e(label)}</h4><ul>{"".join("<li>" + player_link(p["name"]) + "</li>" for p in t["players"])}</ul>'
        f'{coach_p(t)}'
        f'<p class="cl-note">From <a href="{e(src.get("url", "#"))}" rel="noopener">{e(src.get("name", ""))}</a>.</p></div>' for label, t, src in squads)
    rl = lambda xs: '<ol class="cl-list">' + "".join(match_row(m, None, lab, with_day=True) for m, lab in xs) + "</ol>"
    srcs = ", ".join(f'<a href="{e(s["url"])}" rel="noopener">{e(s["name"])}</a>' for s in c.get("sources") or [])
    body = f'''<main class="wrap cl-page cl-club">
<p class="crumbs"><a href="/">Home</a> / <a href="/clubs/">Club game</a> / {e(c["name"])}</p>
<header class="hub-head cl-head"><div><span class="ev-group">{f'<span class="fi fi-{flag}" aria-hidden="true"></span> ' if flag else ""}{e(c.get("country") or "")}</span>
<h1>{e(c["name"])}</h1></div></header>
{stream_sec}
<div class="cl-club-top">{f'<dl class="pl-facts">{dl}</dl>' if dl else ""}{about}</div>
{sec("honours", "Honours", f'<ul class="pl-list">{hon}</ul>' if hon else "")}
{sec("europe", "In Europe", f'<ul class="pl-list">{eur}</ul>' if eur else "")}
{sec("season", "This season", f'<ul class="pl-list">{"".join(season_rows)}</ul>' if season_rows else "")}
{sec("fixtures", "Next matches", rl(fix[:6]) if fix else "")}
{sec("results", "Results", (rl(res[:10]) + (f'<details class="cl-all"><summary>All {len(res)} results this season</summary>{rl(res[10:])}</details>' if len(res) > 10 else "")) if res else "")}
{sec("squad", "Squad", f'<div class="cl-squads">{sq_html}</div>' if sq_html else "")}
{sec("notable", "Notable former players", f'<ul class="cl-notable">{nota}</ul>' if nota else "")}
<p class="small">{f"History from {srcs}. " if srcs else ""}This season's tables, results and squads come from the league pages linked above.</p>
</main>'''
    desc = f'{c["name"]}' + (f', the {c.get("city")} table tennis club' if c.get("city") else " table tennis club") + ": history, honours, squad, results and fixtures."
    return body, desc


def coach_p(t):
    return f'<p class="cl-coach">Coach: {e(t["coach"])}</p>' if t.get("coach") else ""


def _ord(n):
    n = int(n)
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def index_html():
    """A-Z of every club, grouped by country, for the Club game hub."""
    by = {}
    for c in clubs():
        by.setdefault(c.get("country") or "Other", []).append(c)
    blocks = "".join(f'<div class="cl-az"><h3>{f"""<span class="fi fi-{FLAGS[k]}" aria-hidden="true"></span> """ if k in FLAGS else ""}{e(k)}</h3><ul>'
                     + "".join(f'<li><a href="/clubs/teams/{c["slug"]}.html">{e(c["name"])}</a></li>' for c in sorted(v, key=lambda c: key(c["name"]))) + '</ul></div>'
                     for k, v in sorted(by.items()))
    return f'<section class="hub-sec" id="all-clubs"><h2 class="section-title">All clubs</h2><div class="cl-azs">{blocks}</div></section>'


def build(page_fn, site, leagues, load, load_squads, match_row, player_link):
    os.makedirs(os.path.join(ROOT, "clubs", "teams"), exist_ok=True)
    today = dt.date.today().isoformat()
    urls = []
    for c in clubs():
        body, desc = page(c, leagues, load, load_squads, match_row, player_link)
        open(os.path.join(ROOT, "clubs", "teams", f'{c["slug"]}.html'), "w", encoding="utf-8").write(
            page_fn(f'{c["name"]}: history, squad and results | Eleven', desc, f'{site}/clubs/teams/{c["slug"]}.html', body))
        urls.append((f'{site}/clubs/teams/{c["slug"]}.html', today))
    return urls
