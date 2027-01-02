"""Event hub pages: one page per major tournament, plus the events index.

Called from build_site.py. Input: data/events.json (hub events and poster details), data/schedule.json
(fixtures), data/news.json and data/articles/*.json (stories and articles with "event": "<hub id>").
Output: events/<id>.html, events/<id>.ics, events/index.html, data/event-index.json.
"""
import json, os, re, datetime as dt, html
import explainers
import components
import match_centre
import posters
import teams

e = html.escape
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TIER_NAMES = {"world": "World event", "smash": "Grand Smash", "champions": "WTT Champions level", "continental": "Continental championships",
              "star": "WTT Star Contender", "contender": "WTT Contender", "club": "Club competition", "national": "National championships"}


# Events without the top players: off the homepage's "Major events" row, and no champions panel under the top stories
MINOR = {"WTT Feeder", "WTT Contender", "WTT Youth Contender", "WTT Youth Star Contender"}


def load():
    path = os.path.join(ROOT, "data", "events.json")
    data = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {"events": []}
    posters.assign_variants(data["events"])   # same photo and colour choices as the rendered posters
    return data


def credit(ev):
    return posters.credit(ev)


def _v(p):
    """/<p>?v=<content hash>: a re-rendered poster gets a new address, so browsers and the CDN never show an old one."""
    import hashlib
    return f"/{p}?v={hashlib.md5(open(os.path.join(ROOT, p), 'rb').read()).hexdigest()[:8]}"


def tile(ev):
    p = f"img/posters/{ev['id']}-sq.jpg"
    return _v(p) if os.path.exists(os.path.join(ROOT, p)) else None


def picture(ev, alt, link=None):
    """The poster as a responsive image: the square version on phones, the wide one elsewhere."""
    sq = tile(ev)
    sqw, ww = webp(ev["id"] + "-sq", 640), webp(ev["id"], 1280)
    src = (f'<source media="(max-width: 600px)" type="image/webp" srcset="{sqw}" width="1000" height="1000">' if sq and sqw else "")
    src += f'<source media="(max-width: 600px)" srcset="{sq}" width="1000" height="1000">' if sq else ""
    src += f'<source type="image/webp" srcset="{ww}">' if ww else ""
    img = f'<picture>{src}<img src="{poster(ev)}" alt="{e(alt)}" width="1600" height="900"></picture>'
    return f'<a href="{link}">{img}</a>' if link else img


def poster(ev):
    p = f"img/posters/{ev['id']}.jpg"
    return _v(p) if os.path.exists(os.path.join(ROOT, p)) else None


def webp(stem, w):
    """The WebP copy of a poster made by tools/poster_webp.py at build, or None when it hasn't been made."""
    p = f"img/posters/w/{stem}-{w}.webp"
    return _v(p) if os.path.exists(os.path.join(ROOT, p)) else None


def poster_img(ev, sizes, alt="", lazy=True, cls=""):
    """The wide poster with WebP copies at 640 and 1280px for browsers to choose from by `sizes`, the JPEG as fallback."""
    jpg = poster(ev)
    if not jpg:
        return ""
    a, b = webp(ev["id"], 640), webp(ev["id"], 1280)
    srcset = ", ".join(x for x in (a and f"{a} 640w", b and f"{b} 1280w") if x)
    src = f'<source type="image/webp" srcset="{srcset}" sizes="{sizes}">' if srcset else ""
    load = ' loading="lazy" decoding="async"' if lazy else ""
    return f'<picture{f" class={chr(34)}{cls}{chr(34)}" if cls else ""}>{src}<img src="{jpg}" alt="{e(alt)}"{load} width="1600" height="900"></picture>'


def dates(ev):
    if ev.get("dates_text") or not ev.get("start"):
        return ev.get("dates_text", "")
    a, b = dt.date.fromisoformat(ev["start"]), dt.date.fromisoformat(ev["end"])
    if a == b:
        return f"{a.day} {a:%B %Y}"
    return f"{a.day} to {b.day} {b:%B %Y}" if a.month == b.month else f"{a.day} {a:%B} to {b.day} {b:%B %Y}"


def status(ev, today):
    end = ev.get("end")
    if components.champions(ev.get("draw")) and ev.get("start") and ev["start"] <= today:
        return "past"   # every final played: the tournament is over, even on the last day
    if ev.get("start") and ev["start"] <= today <= end:
        return "now"
    return "past" if end and end < today else "next"


# Soft tints for the homepage's "on now" section, by poster colour: (background, rule, text)
TINTS = {"#d4213d": ("#fcedef", "#f2d3d8", "#5c0716"), "#f37021": ("#fdf1e8", "#f6dcc8", "#5e2205"),
         "#3a66e0": ("#eef2fb", "#d5ddf2", "#13235b"), "#12917a": ("#eaf6f2", "#cfe8df", "#063a30"),
         "#7a3cf0": ("#f2edfc", "#ddd1f6", "#2a1063"), "#0a84c4": ("#e9f4fa", "#cbe3f1", "#04263b"),
         "#d98a00": ("#fbf3e3", "#f0dfba", "#3a2200"), "#00a39b": ("#e7f6f5", "#c7e8e6", "#00302e"),
         "#2aa198": ("#e8f6f4", "#cbe9e5", "#0e4a46"), "#6b7586": ("#f1f2f5", "#dcdfe5", "#262c36"),
         "#23895c": ("#e9f5ef", "#cde7da", "#0b3a26")}


def index_entry(ev):
    c = posters.palette(ev)[0]
    bg, rule, ink = TINTS.get(c, ("#f1f3f7", "#dde1e8", "#111418"))
    return {"url": f"/events/{ev['id']}.html", "name": ev["name"], "year": ev["year"], "poster": poster(ev), "tile": tile(ev), "poster_w": webp(ev["id"], 640), "poster_w2": webp(ev["id"], 1280), "tile_w": webp(ev["id"] + "-sq", 640),
            "wtt": ev.get("wtt_id"), "series": ev["series"], **({"minor": 1} if ev.get("series") in MINOR else {}), "city": ev["city"], "venue": ev.get("venue"), "start": ev.get("start"),
            "end": ev.get("end"), "group": ev["group"], "stream_q": ev.get("stream_q") or f'{ev["city"]} {ev["year"]}', **({"stream_src": ev["stream_src"]} if ev.get("stream_src") else {}), **({"highlights_q": ev["highlights_q"]} if ev.get("highlights_q") else {}), "colour": c, "tint": bg, "tint_rule": rule, "tint_ink": ink,
            "champions": components.champions(ev.get("draw"))}


def event_index(data):
    """Hub lookup for the homepage and widgets, keyed by hub id and by schedule id. Every page loads this file, so it
    holds only what those scripts can use: events that are coming up or ended in the last 400 days."""
    out = {}
    cutoff = (dt.date.today() - dt.timedelta(days=400)).isoformat()
    recent = (dt.date.today() - dt.timedelta(days=14)).isoformat()
    for ev in data["events"]:
        if (ev.get("end") or "9999") < cutoff:
            continue
        out[ev["id"]] = index_entry(ev)
        if (ev.get("end") or "9999") < recent:
            out[ev["id"]]["champions"] = []   # only used to tell that an event on now (or just over) has finished
        if ev.get("schedule_id"):
            out[ev["schedule_id"]] = out[ev["id"]]
    return out


def _md(text):
    """Escape a paragraph and turn [words](/url) into links."""
    import re
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>', e(text))


def _cap(s):
    return s[:1].upper() + s[1:]


def _uk(iso):
    return dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(components.UK)


def _fixtures(ev, schedule):
    fx = sorted((f for f in schedule.get("fixtures", []) if ev.get("schedule_id") and f.get("event_id") == ev["schedule_id"]), key=lambda f: f["start"])
    if not fx:
        return ""
    days, out = {}, []
    for f in fx:
        days.setdefault(_uk(f["start"]).date(), []).append(f)
    prefix = ev["name"] + ": "
    for d, items in days.items():
        rows = "".join(f'<li><time datetime="{e(f["start"])}" data-lt="hm">{_uk(f["start"]):%H:%M}</time><span>{e(_cap(f["name"].removeprefix(prefix)))}</span></li>' for f in items)
        out.append(f'<div class="fx-day"><h3>{d:%A} {d.day} {d:%B}</h3><ul class="fx-list">{rows}</ul></div>')
    return f'<section class="hub-sec" id="schedule"><h2 class="section-title">Schedule</h2><p class="small"><span data-tz-note>Times are UK time.</span> Times are approximate: sessions and matches can start late or run over. Session and match times from the organiser and published order of play.</p>{"".join(out)}</section>'


def _rank(m):
    lab = m.get("label", "").lower()
    if "semi" in lab:
        return 1
    if "quarter" in lab:
        return 2
    return 0 if "final" in lab else 3


def calendar(ev, schedule, site, stamp):
    """Per-event .ics with the tournament and its timed fixtures."""
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Eleven//Event calendar//EN", "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
             f"X-WR-CALNAME:Eleven: {ev['name']} {ev['year']}", "REFRESH-INTERVAL;VALUE=DURATION:PT6H"]
    esc = lambda s: str(s).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")
    place = esc(ev.get("venue") and f"{ev['venue']}, {ev['city']}, {ev['country']}" or f"{ev['city']}, {ev['country']}")
    if ev.get("start"):
        a, b = dt.date.fromisoformat(ev["start"]), dt.date.fromisoformat(ev["end"]) + dt.timedelta(days=1)
        lines += ["BEGIN:VEVENT", f"UID:{ev.get('schedule_id', ev['id'])}@eleven-tt", f"DTSTAMP:{stamp}", f"DTSTART;VALUE=DATE:{a:%Y%m%d}",
                  f"DTEND;VALUE=DATE:{b:%Y%m%d}", "SUMMARY:" + esc(ev["name"]), "DESCRIPTION:" + esc(f"{site}/events/{ev['id']}.html"),
                  "LOCATION:" + place, "TRANSP:TRANSPARENT", "END:VEVENT"]
    for f in schedule.get("fixtures", []):
        if not ev.get("schedule_id") or f.get("event_id") != ev["schedule_id"]:
            continue
        s = dt.datetime.fromisoformat(f["start"].replace("Z", "+00:00"))
        en = dt.datetime.fromisoformat(f["end"].replace("Z", "+00:00")) if f.get("end") else s + dt.timedelta(hours=2)
        lines += ["BEGIN:VEVENT", f"UID:{f['id']}@eleven-tt", f"DTSTAMP:{stamp}", f"DTSTART:{s:%Y%m%dT%H%M%SZ}", f"DTEND:{en:%Y%m%dT%H%M%SZ}",
                  "SUMMARY:" + esc(f["name"]), "LOCATION:" + place, "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def is_team_event(ev):
    """Team tournaments: the World Team Championships, the Mixed Team World Cup, team World Cups and the like."""
    return "team" in f'{ev.get("name", "")} {ev.get("events", "")}'.lower()


def squads_sec(ev, st):
    """Squad lists for a team tournament, from data/squads/<event id>.json (UPDATE.md, "Team tournament squads"):
    one card per team with its players (world ranking and profile link added at build time), the source and the date it
    was named, then the teams still to name theirs. A team event with no file yet says squads are still to come."""
    path = os.path.join(ROOT, "data", "squads", f'{ev["id"]}.json')
    try:
        sq = json.load(open(path, encoding="utf-8"))
    except Exception:
        sq = None
    if not sq:
        if not is_team_event(ev) or st == "past":
            return ""
        return ('<section class="hub-sec" id="squads"><h2 class="section-title">Squads</h2>'
                '<p class="hub-empty">Squads will appear here as the teams name them.</p></section>')
    try:
        profiles = json.load(open(os.path.join(ROOT, "data", "profiles.json"), encoding="utf-8"))
    except Exception:
        profiles = {}
    try:
        R = json.load(open(os.path.join(ROOT, "data", "rankings.json"), encoding="utf-8"))
        ranks = {g: {r["name"]: r["rank"] for r in R.get(g, [])} for g in ("men", "women")}
        week = R.get("week")
    except Exception:
        ranks, week = {"men": {}, "women": {}}, None
    def person(p, g):
        rk = ranks["men" if g == "M" else "women"].get(p["name"])
        nm = f'<a href="{e(profiles[p["name"]])}">{e(p["name"])}</a>' if p["name"] in profiles else e(p["name"])
        rk_html = f'<span class="sq-rk">World No {rk}</span>' if rk else ""
        note = f'<span class="sq-note">{e(p["note"])}</span>' if p.get("note") else ""
        return f"<li>{nm}{rk_html}{note}</li>"
    def when(d):
        try:
            x = dt.date.fromisoformat(d)
            return f"{x.day} {x:%B}"
        except Exception:
            return ""
    cards = []
    for t in sq.get("teams", []):
        cols = ""
        for g, lab in (("W", "Women"), ("M", "Men")):
            lab = (t.get("labels") or {}).get(g, lab)
            ps = [p for p in t.get("players", []) if p.get("gender") == g]
            if ps:
                cols += f'<div><h4>{lab}</h4><ul>{"".join(person(p, g) for p in ps)}</ul></div>'
        src = t.get("source") or {}
        named = f'Named {when(t["named"])}' if t.get("named") else "Named"
        foot = f'{named} by <a href="{e(src.get("url", "#"))}" rel="noopener">{e(src.get("name", ""))}</a>' if src else named
        extra = f'<p class="sq-team-note">{e(t["note"])}</p>' if t.get("note") else ""
        story = f' · <a href="{e(t["story"])}">Squad story</a>' if t.get("story") else ""
        cards.append(f'<li class="sq-team"><h3>{components.flag(t.get("nat"))}{e(t["team"])}</h3>{extra}<div class="sq-cols">{cols}</div>'
                     f'<p class="sq-src">{foot}{story}</p></li>')
    wait = sq.get("awaiting") or []
    total = sq.get("teams_total")
    others = (total or 0) - len(sq.get("teams", [])) - len(wait)
    names = wait + ([f"{others} other team{'s' if others != 1 else ''}"] if others > 0 else [])
    joined = ", ".join(names[:-1]) + (" and " if len(names) > 1 else "") + names[-1] if names else ""
    wait_html = f'<p class="sq-wait"><b>Still to name their squads:</b> {e(joined)}.</p>' if joined else ""
    lede = (f'<p class="small">{len(sq.get("teams", []))} of {total} teams have named their players. ' if total else '<p class="small">') + \
        (f"World rankings from week {e(str(week))}." if week else "") + "</p>"
    return (f'<section class="hub-sec" id="squads"><h2 class="section-title">Squads</h2>{lede}'
            f'<ul class="sq-grid">{"".join(cards)}</ul>{wait_html}</section>')


def entries_sec(ev, st):
    """Who is playing an individual event, from data/entries/<event id>.json (UPDATE.md, "Entry lists"): one list per
    event (men's singles, women's singles, mixed doubles ...) in the order the organiser gives (numbered unless the list has "unordered": true), with how each player
    qualified, world ranking and profile link, then withdrawals and replacements. Shown before and during the event;
    once the draw is out the draw section carries the same names, and the list stays as a record."""
    try:
        en = json.load(open(os.path.join(ROOT, "data", "entries", f'{ev["id"]}.json'), encoding="utf-8"))
    except Exception:
        return ""
    try:
        profiles = json.load(open(os.path.join(ROOT, "data", "profiles.json"), encoding="utf-8"))
    except Exception:
        profiles = {}
    try:
        R = json.load(open(os.path.join(ROOT, "data", "rankings.json"), encoding="utf-8"))
        ranks = {g: {r["name"]: r["rank"] for r in R.get(g, [])} for g in ("men", "women")}
    except Exception:
        ranks = {"men": {}, "women": {}}
    out = {(w.get("event"), w.get("name")) for w in en.get("withdrawn", [])}
    def one(n, g):
        nm = f'<a href="{e(profiles[n])}">{e(n)}</a>' if n in profiles else e(n)
        rk = (ranks.get(g) or {}).get(n) if g else None
        return nm, rk
    lists = []
    for L in en.get("lists", []):
        g = "men" if L["event"].lower().startswith("men") else "women" if L["event"].lower().startswith("women") else None
        rows = []
        for i, p in enumerate(L.get("players", []), 1):
            names, nats = p["name"].split(" / "), (p.get("nat") or "").split("/")
            cells = []
            for j, n in enumerate(names):
                gg = g or ("men" if j == 0 else "women") if L["event"].lower().startswith("mixed") else g
                nm, rk = one(n, gg)
                cells.append(f'{components.flag(nats[j] if j < len(nats) else nats[0])}{nm}{f" <span class=sq-rk>World No {rk}</span>" if rk else ""}')
            gone = " en-out" if (L["event"], p["name"]) in out else ""
            how = f'<span class="en-how">{e(p["how"])}</span>' if p.get("how") else ""
            pts = f'<span class="en-pts">{p["points"]:,} pts</span>' if isinstance(p.get("points"), int) else ""
            rows.append(f'<li class="en-row{gone}"><span class="en-n">{"" if L.get("unordered") else i}</span><span class="en-who">{" / ".join(cells)}</span>{pts}{how}</li>')
        basis = f'<p class="small">{_md(L["basis"])}</p>' if L.get("basis") else ""
        lists.append(f'<div class="en-list"><h3>{e(L["event"])}</h3>{basis}<ul class="en-rows">{"".join(rows)}</ul></div>')
    wd = "".join(f'<li>{e(w["name"])} ({e(w.get("event", ""))}){", replaced by " + e(w["replaced_by"]) if w.get("replaced_by") else ""}'
                 f'{" on " + e(w["date"]) if w.get("date") else ""}{(": " + e(w["note"])) if w.get("note") else ""}</li>'
                 for w in en.get("withdrawn", []))
    wd = f'<h3>Withdrawals</h3><ul class="en-wd">{wd}</ul>' if wd else ""
    src = en.get("source") or {}
    upd = ""
    try:
        d = dt.date.fromisoformat(en.get("updated", ""))
        upd = f"Updated {d.day} {d:%B %Y}. "
    except Exception:
        pass
    foot = f'<p class="sq-src">{upd}Source: <a href="{e(src.get("url", "#"))}" rel="noopener">{e(src.get("name", ""))}</a>' + \
        (f' · <a href="{e(en["story"])}">Eleven\'s story</a>' if en.get("story") else "") + "</p>" if src else ""
    lede = f'<p class="small">{_md(en["note"])}</p>' if en.get("note") else ""
    return (f'<section class="hub-sec" id="players"><h2 class="section-title">Players</h2>{lede}'
            f'<div class="en-grid">{"".join(lists)}</div>{wd}{foot}</section>')


# ---- Prize money and ranking points (data/prizes.json from tools/prize_sync.py, WTT's own breakdowns)
# Singles ranking points for events WTT's breakdown files don't cover, read from the ITTF ranking's own entries in
# data/ranking-breakdown.json (2026 results at these events): World Cup Macao 2026, Asian and European Championships 2026.
OTHER_POINTS = {
    "World Cup": [("Champion", 1500), ("Finalist", 1050), ("Semifinals", 680), ("Quarterfinals", 450), ("Round of 16", 300)],
    "Continental": [("Champion", 500), ("Finalist", 350), ("Semifinals", 175), ("Quarterfinals", 90), ("Round of 16", 45)],
}
PLACES = {"Champion": "Winner", "Finalist": "Runner-up", "Semifinals": "Semi-finals", "Quarterfinals": "Quarter-finals"}


_PZ = {}


def _prizes():
    if "p" not in _PZ:
        try:
            _PZ["p"] = json.load(open(os.path.join(ROOT, "data", "prizes.json"), encoding="utf-8")).get("events") or {}
        except Exception:
            _PZ["p"] = {}
    return _PZ["p"]


def _all_events():
    if "e" not in _PZ:
        _PZ["e"] = json.load(open(os.path.join(ROOT, "data", "events.json"), encoding="utf-8"))["events"]
    return _PZ["e"]


def prize_sec(ev, all_events=None):
    """Prize money and ranking points by round. WTT events use WTT's published breakdown for the event; where WTT has
    published only a total, the round-by-round points come from the latest event of the same series that has one."""
    P = _prizes()
    rec = P.get(str(ev.get("wtt_id") or "")) or {}
    total, cur = rec.get("total") or ev.get("prize_total"), rec.get("currency") or ev.get("prize_currency") or "US$"
    rounds, borrowed = rec.get("rounds") or [], None
    series = ev.get("series") or ""
    if not rounds and (series.startswith("WTT") or "Smash" in ev.get("name", "")):
        # same series, nearest earlier event with a published breakdown: points only (prize splits vary with the fund)
        pool = [x for x in (all_events or []) if x.get("series") == series and x.get("id") != ev.get("id") and (P.get(str(x.get("wtt_id") or "")) or {}).get("rounds")
                and (x.get("start") or "") <= (ev.get("start") or "9")]
        if pool:
            src = max(pool, key=lambda x: x.get("start") or "")
            same_fund = bool(total) and P[str(src["wtt_id"])].get("total") == total   # same fund: WTT's split carries over
            rounds = [{**r, "prize": r.get("prize") if same_fund else None} for r in P[str(src["wtt_id"])]["rounds"]]
            borrowed = src
    if not rounds:
        key = "World Cup" if series in ("ITTF World Cup",) else "Continental" if ev.get("group") == "Continental" and "Championships" in ev.get("name", "") and "Team" not in ev.get("name", "") else None
        if key and (ev.get("start") or "") >= "2026":
            rounds = [{"event": "Singles", "place": p, "prize": None, "points": n} for p, n in OTHER_POINTS[key]]
            borrowed = "ittf"
    team = bool(teams.load(ev.get("wtt_id"))) or "Team" in ev.get("name", "") or "team" in (ev.get("events") or "").lower()
    if not (total or rounds or team):
        return "", "", {}
    money = lambda n: f"{cur}{n:,}" if n is not None else "–"
    same = series.startswith("WTT") or "Smash" in ev.get("name", "")
    lead = f'<p class="pz-total"><b>{money(total)}</b> total prize fund{", the same for men and women" if same else ""}.</p>' if total else ""
    by = {}
    for r in rounds:
        by.setdefault(r.get("event") or "Singles", []).append(r)
    show_prize = any(r.get("prize") is not None for r in rounds)
    place = lambda x: PLACES.get(x) or re.sub(r"^Group #(\d)$", lambda m: f"{m.group(1)}{'rd' if m.group(1) == '3' else 'th'} in group", x)
    def tables(col):
        out = []
        for name, rs in by.items():
            rows = "".join(f'<tr><th scope="row">{e(place(r["place"]))}</th><td>{money(r.get("prize")) if col == "prize" else (r["points"] if r.get("points") is not None else "–")}</td></tr>' for r in rs)
            out.append(f'<div class="cl-comp"><table class="cl-table pz-table"><caption>{e(name)}</caption><thead><tr><th scope="col">Reached</th>'
                       f'<th scope="col">{"Prize, each" if col == "prize" else "Ranking points"}</th></tr></thead><tbody>{rows}</tbody></table></div>')
        return f'<div class="cl-tables">{"".join(out)}</div>' if out else ""
    mnotes, rnotes = [], []
    if show_prize and not borrowed:
        mnotes.append("Prize money per player, as published by World Table Tennis for this event. Doubles prizes are per pair.")
    elif show_prize and isinstance(borrowed, dict):
        mnotes.append(f"WTT has not yet published the split for this event. The fund is the same as at {e(borrowed['name'])} {e(borrowed['year'])}, so the split shown is that event's, per player (doubles per pair).")
    elif not total:
        mnotes.append("The prize fund has not been published.")
    if rounds and not borrowed:
        rnotes.append("Ranking points per player or pair, as published by World Table Tennis for this event.")
    elif isinstance(borrowed, dict):
        rnotes.append(f"WTT has not yet published the breakdown for this event, so the ranking points shown are those at {e(borrowed['name'])} {e(borrowed['year'])}, the latest {e(series)} with a published breakdown.")
    elif borrowed == "ittf":
        rnotes.append("Singles ranking points as awarded in the ITTF world ranking for 2026 events of this kind.")
    if team:
        rnotes.append("At team events, ranking points are shared among each team's players under the ITTF's ranking regulations, so they differ from player to player.")
    money_sec = (f'<section class="hub-sec" id="prize-money"><h2 class="section-title">Prize money</h2>{lead}{tables("prize") if show_prize else ""}'
                 f'<p class="small">{" ".join(mnotes)}</p></section>') if (total or show_prize) else ""
    rank_sec = (f'<section class="hub-sec" id="ranking-points"><h2 class="section-title">Ranking Points</h2>{tables("points")}'
                f'<p class="small">{" ".join(rnotes)} See how <a href="/guide/how-table-tennis-world-rankings-work.html">the world rankings work</a>.</p></section>') if (rounds or team) else ""
    def mini(col):
        grp = next((rs for n, rs in by.items() if "ingles" in n), None) or next(iter(by.values()), [])
        rows = [r for r in grp if r.get(col) is not None][:6]
        if not rows:
            return ""
        cell = (lambda r: money(r["prize"])) if col == "prize" else (lambda r: str(r["points"]))
        return '<span class="pz-mini">' + "".join(f'<span><i>{e(place(r["place"]))}</i><b>{e(cell(r))}</b></span>' for r in rows) + "</span>"
    note = lambda: (" (as at " + e(borrowed["name"]) + " " + str(borrowed["year"]) + ")") if isinstance(borrowed, dict) else ""
    heads = {"prize": (f"<b>{e(money(total))}</b> total" if total else "") + (mini("prize") if show_prize else "") + (f'<em class="small">{note().strip()}</em>' if show_prize and isinstance(borrowed, dict) else ""),
             "points": mini("points") + (f'<em class="small">{note().strip()}</em>' if note() and mini("points") else "") or ("Shared among team players" if team else "")}
    return money_sec, rank_sec, heads


def rules_sec(ev):
    """Short "How it works" panel for team events (any event with a teams file), so every team tournament page explains its format."""
    td = teams.load(ev.get("wtt_id"))
    if not td:
        return ""
    q = ev.get("qualify") or 0
    if td.get("format") == "games":
        n = len(td.get("teams") or [])
        grp = len(td.get("groups") or [])
        pts = [
            f"<li><b>A tie</b> is the meeting of two teams: five matches in a fixed pattern. Mixed doubles first, then a men's singles and a women's singles, then men's and women's doubles. A player takes part in at most two.</li>",
            "<li><b>Games, not matches, win it.</b> Every match is three games and all three are played, because each game counts. The first team to win eight games takes the tie, so a later match can stop after one or two games. The longest tie is 8-7.</li>",
            "<li><b>The table.</b> " + (f"{n} teams in {grp} groups, each team playing every other in its group. " if n and grp else "Teams play a round robin. ") + "A win earns two points and a defeat one." + (f" The top {q} in each group go to the semi-finals; the rest play placing ties." if q else "") + "</li>",
        ]
    else:
        pts = ["<li><b>A tie</b> is a series of individual matches between two teams, and the first team to win a majority of them wins the tie. The order of play and whether a doubles is included depend on the event.</li>",
               "<li><b>The table.</b> Group tables give points for ties won; the event's playing system sets how many teams go through.</li>"]
    return ('<section class="hub-sec" id="rules"><h2 class="section-title">How it works</h2><ul class="hub-rules">' + "".join(pts) +
            '</ul><p class="small">Full guide: <a href="/guide/team-table-tennis-format.html">how team matches work</a>.</p></section>')


def group_tables(groups, games, q=0):
    """The group tables as on the event page: one table per group, top `q` shaded."""
    out = []
    for g in groups:
        rows = "".join(
            f'<tr{" class=q" if q and i < q else ""}><td class="pos">{i + 1}</td><th scope="row">{components.flag(r["nat"])}{e(r["name"])}</th>'
            f'<td>{r["p"]}</td><td>{r["w"]}</td><td>{r["l"]}</td><td>{r["gf"]}-{r["ga"]}</td><td class="pts">{r["pts"]}</td></tr>'
            for i, r in enumerate(g["rows"]))
        out.append(f'<div class="cl-comp"><table class="cl-table"><caption>{e(g["name"])}</caption><thead><tr><th scope="col" class="pos">#</th>'
                   f'<th scope="col">Team</th><th scope="col" title="Played">P</th><th scope="col" title="Won">W</th><th scope="col" title="Lost">L</th>'
                   f'<th scope="col" title="{"Games won and lost" if games else "Matches won and lost"}">{"Games" if games else "Matches"}</th>'
                   f'<th scope="col" title="Points">Pts</th></tr></thead><tbody>{rows}</tbody></table></div>')
    return f'<div class="cl-tables">{"".join(out)}</div>'


def h2h_grids(groups, ties, start):
    """Head-to-head grids beside the group tables (events from 2026): each group is a round robin."""
    if (start or "") < "2026":
        return ""
    import build_clubs
    meets = [(t["sides"][0], t["sides"][1], *(t["score"] if t.get("winner") is not None else (None, None))) for t in ties if t.get("group")]
    out = "".join(build_clubs.grid_html([(r["nat"], components.flag(r["nat"]) + e(r["name"])) for r in g["rows"]], meets, f'{g["name"]}: head to head')
                  for g in groups)
    return (f'<div class="cl-tables">{"".join(f"<div class=cl-comp>{x}</div>" for x in re.findall(r"<div class=.hh-wrap.>.*?</table></div>", out, re.S))}</div>'
            '<p class="small">Each row reads across: that team\'s score against the team numbered above, green for a win, grey for a defeat. A blank cell means the tie is still to come.</p>') if out else ""


def standings_block(wid, until):
    """Body marker {{groups:<WTT id>:<UTC time>}} in a preview or review: the group tables as they stood at that time."""
    td = teams.load(wid)
    if not td:
        return ""
    ev = next((x for x in load()["events"] if x.get("wtt_id") == str(wid) and x.get("qualify")), None) or {}
    q = ev.get("qualify") or 0
    games = td.get("format") == "games"
    gl = teams.tables(td["teams"], {t["code"]: t for t in td["ties"]}, until)
    note = (f'<p class="small">Two points for a win and one for a defeat.{f" The top {q} in each group, shaded, go through." if q else ""} '
            f'Level teams are ordered by the result between them, then by {"game" if games else "match"} difference.</p>')
    ev_ = next((x for x in load()["events"] if x.get("wtt_id") == str(wid)), {})
    ties_ = [t for t in td["ties"] if (t.get("when") or "") < until]
    return f'<div class="body-standings">{group_tables(gl, games, q)}{note}{h2h_grids(gl, ties_, ev_.get("start"))}</div>'


def groups_sec(ev):
    """Group tables for a team event, from data/teams/<WTT id>.json (tools/teams.py): two points for a win, one for a
    defeat. "qualify" on the event page marks how many from each group go through."""
    td = teams.load(ev.get("wtt_id"))
    if not td or not td.get("groups"):
        return ""
    q = ev.get("qualify") or 0
    games = td.get("format") == "games"
    qnote = f" The top {q} in each group, shaded, go through." if q else ""
    return (f'<section class="hub-sec" id="groups"><h2 class="section-title">Groups</h2>{group_tables(td["groups"], games, q)}'
            f'<p class="small">Two points for a win and one for a defeat.{qnote} Teams level on points are ordered by the result between them, '
            f'then by {"game" if games else "match"} difference; the ITTF\'s full tie-break rules decide the final places. Updated every 30 minutes from World Table Tennis.</p>'
            f'{h2h_grids(td["groups"], td["ties"], ev.get("start"))}</section>')


def _comps():
    if "c" not in _PZ:
        import build_competitions
        _PZ["c"] = build_competitions.load_all()
    return _PZ["c"]


def updated_stamp(ev):
    """When this event's official data (draw, team results) last changed, as an ISO time, or None."""
    stamps = []
    if ev.get("draw"):
        path = os.path.join(components.ROOT, "data", "draws", f'{ev["draw"]}.json')
        if os.path.exists(path):
            stamps.append(json.load(open(path, encoding="utf-8")).get("updated"))
    td = teams.load(ev.get("wtt_id")) if ev.get("wtt_id") else None
    if td:
        stamps.append(td.get("updated"))
    stamps = [s for s in stamps if s]
    return max(stamps) if stamps else None


def updated_line(ev, st):
    """'Results updated 6 December 2026, 14:13 UK time' for the top of an event page (readers and AI assistants both check freshness)."""
    s = updated_stamp(ev)
    if not s:
        return ""
    t = dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(components.UK)
    label = "Final results" if st == "past" else "Results and schedule"
    return (f'<p class="hub-updated">{label} updated <time datetime="{t.isoformat(timespec="minutes")}">'
            f'{t.day} {t:%B %Y}, {t:%H:%M}</time> UK time.</p>')


_STATS = None
def live_stats_attr():
    """The live context figures (tools/live_stats.py), inlined so the live scores fetch nothing extra."""
    global _STATS
    if _STATS is None:
        try:
            import live_stats
            d = live_stats.build()
            _STATS = json.dumps({k: d[k] for k in ("from", "to", "bo5", "bo7")}, separators=(",", ":"))
        except Exception:
            _STATS = ""
    return _STATS


def hub(ev, items, schedule, today, news):
    """items: list of (story_or_article dict, url, published, author name), newest first."""
    st = status(ev, today)
    pill = {"now": '<span class="hub-status now">On now</span>', "next": '<span class="hub-status">Coming up</span>',
            "past": '<span class="hub-status past">Finished</span>'}[st]
    img = poster(ev)
    hero = f'<figure class="hub-poster">{picture(ev, ev["name"] + " " + ev["year"] + " poster")}<figcaption>{credit(ev)}</figcaption></figure>' if img else ""
    where = ev["city"] if ev["city"] == ev["country"] else f'{ev["city"]}, {ev["country"]}'
    place = f'{ev["venue"]}, {where}' if ev.get("venue") else where
    live = ""
    cal = f'<a class="btn" href="/events/{ev["id"]}.ics">Add to calendar</a>' if ev.get("start") and st != "past" else ""

    # Results: every match reported in this event's stories, finals first, each match once
    seen, matches = set(), []
    for it, *_ in items:
        for m in it.get("matches") or []:
            key = (m.get("label"), tuple(p["name"] for p in m.get("sides", [])))
            if key not in seen:
                seen.add(key)
                matches.append(m)
    matches.sort(key=_rank)
    # Equal prominence: big side-by-side cards only once there is both a men's and a women's result;
    # until then every result is listed at the same size
    genders = {components._gender(m) for m in matches}
    board = components.scoreboard(matches) if {"M", "W"} <= genders else (
        '<section class="scoreboard" aria-label="Results"><div class="sb-more">' + "".join(components.compact_with_rubbers(m) for m in matches) + "</div></section>")
    # Live scores straight from WTT while the event is on (refreshed in the browser by /live.js)
    live_sec = ""
    # only from the day before the first day (Asian events start the previous evening UK time), never weeks ahead
    import datetime as _dt
    _eve = (_dt.date.fromisoformat(ev["start"]) - _dt.timedelta(days=1)).isoformat() if ev.get("start") else "9999"
    if ev.get("stream_src") and not ev.get("wtt_id") and st != "past" and today >= _eve:
        # an event WTT doesn't run, streamed by another channel (worker.js EXTRA_CHANNELS): the stream only, hidden unless playable
        live_sec = f'<section class="hub-sec hub-stream-sec" id="watch-live"><div id="stream" class="hub-stream" data-stream-q="{e(ev.get("stream_q") or ev["name"] + " " + str(ev["year"]))}" data-stream-src="{e(ev["stream_src"])}" hidden></div></section>'
    if ev.get("wtt_id") and st != "past" and today >= _eve:
        # The stream (live, else the latest session to catch up on) sits first, outside the live scores, so it stays
        # on the page between matches; the live text follows the scores
        live_sec = (f'<section class="hub-sec hub-stream-sec" id="watch-live"><div id="stream" class="hub-stream" data-stream-q="{e(ev.get("stream_q") or ev["city"] + " " + ev["year"])}" hidden></div></section>'
                    f'<section class="hub-sec lv" id="live" data-wtt-live="{e(ev["wtt_id"])}" data-stats="{e(live_stats_attr())}" hidden>'
                    '<h2 class="section-title"><span class="lv-dot"></span>Live now</h2><div class="lv-now"></div><p class="small lv-note"></p></section>'
                    f'<section class="hub-sec lt" id="live-text" data-lt="{e(ev["wtt_id"])}" hidden><h2 class="section-title">Live text <span class="lt-state"></span></h2>'
                    '<div class="lt-body"></div></section>')
    champs = (components.champions(ev.get("draw")) or ev.get("champions") or []) if st == "past" else []
    champ_sec = ""
    if champs:
        def final_line(c):
            if c.get("walkover"):
                return f'Won the final against {e(c["runner_up"]["name"])} by walkover'
            if c.get("note") and not c["runner_up"].get("name"):
                return e(c["note"])
            if not c.get("score"):
                return f'Beat {e(c["runner_up"]["name"])} in the final'
            return f'Beat {e(c["runner_up"]["name"])} {e(c["score"])} in the final<span>{e(c["games"])}</span>'
        plural = lambda c: "s" if (" / " in c["champion"]["name"] or "team" in c["event"].lower() or "doubles" in c["event"].lower()) else ""
        cards = "".join(f'''<div class="champ"><span class="champ-ev">{e(c["event"])} champion{plural(c)}</span>
<p class="champ-name">{components.flag(c["champion"].get("nat"))}{e(c["champion"]["name"])}</p>
<p class="champ-final">{final_line(c)}</p></div>''' for c in champs)
        champ_sec = (f'<section class="hub-sec champs-sec" id="champions"><h2 class="section-title">Champions</h2>'
                     f'<div class="champs" style="--tier:{TIERS.get(ev["tier"], "#17202b")}">{cards}</div></section>')
    # How it was won: a short account of a finished event, for events Eleven did not cover day by day
    story_sec = ""
    if ev.get("story") and st == "past":
        paras = "".join(f"<p>{_md(p)}</p>" for p in ev["story"])
        story_sec = f'<section class="hub-sec hub-story" id="story"><h2 class="section-title">How it was won</h2>{paras}</section>'
    # Matches: every match by day, with times, scores and point by point (replaces the results board and schedule)
    mc = match_centre.section(ev, schedule, today) if ev.get("start") and (ev.get("wtt_id") or ev.get("draw") or ev.get("results_file")) else ""
    results = "" if mc else (f'<section class="hub-sec" id="results"><h2 class="section-title">Results</h2>{board}</section>' if matches else "")
    draw = components.draw(ev.get("draw"))
    draw = f'<section class="hub-sec" id="draw">{draw}</section>' if draw else ""
    vids, vseen = [], set()
    for it, *_ in items:
        for v in it.get("videos") or []:
            if v["id"] not in vseen:
                vseen.add(v["id"])
                vids.append(v)
    # Events streamed by another channel ("stream_src"): hlchan.js adds that channel's uploads for the event (Tom, 23 Dec 2026)
    hl_live = ""
    if ev.get("stream_src") and not ev.get("wtt_id"):
        hq = ev.get("highlights_q") or ev.get("stream_q") or f'{ev["name"]} {ev["year"]}'
        hl_live = (f'<div class="hl-chan" data-hl-src="{e(ev["stream_src"])}" data-hl-q="{e(hq)}" data-hl-have="{e(" ".join(v["id"] for v in vids))}"></div>'
                   '<script src="/hlchan.js" defer></script>')
    # Always present, so the homepage's Highlights link lands here even before the first video
    watch = (f'<section class="hub-sec" id="watch">{components.videos(vids)}</section>' if vids else "" if (st == "past" or ev.get("tier") == "national") else
             '<section class="hub-sec" id="watch"><h2 class="section-title">Highlights</h2><p class="hub-empty">WTT highlights will appear here as matches are played.</p></section>')
    if hl_live:
        watch = (watch[:-len("</section>")] + hl_live + "</section>") if watch else f'<section class="hub-sec" id="watch" hidden><h2 class="section-title">Highlights</h2>{hl_live}</section>'
    stories = "".join(f'''<li class="archive-item"><a href="{e(url)}"><h3>{e(it.get("title") or it.get("headline"))}</h3>
<p>{e(it.get("standfirst") or it.get("summary", ""))}</p><time>{e(byline)}</time></a></li>''' for it, url, pub, byline in items)
    news_sec = f'<section class="hub-sec" id="news"><h2 class="section-title">News</h2><ul class="archive hub-news">{stories}</ul></section>' if items else ""
    fixtures = "" if mc else _fixtures(ev, schedule)
    squads = squads_sec(ev, st)
    if not squads or "hub-empty" in squads:  # a team and singles event with only a player list shows the list, not "Squads will appear"
        squads = (entries_sec(ev, st) if st != "past" or not ev.get("draw") else "") or squads
    import event_results
    groups = groups_sec(ev) or event_results.groups_sec(ev)
    rules = rules_sec(ev) or event_results.rules_sec(ev)
    prizes, rankings, pheads = prize_sec(ev, _all_events())
    if ev.get("tier") == "national":   # domestic events give no world ranking points (explained under How it works)
        rankings, pheads = "", {**pheads, "points": "None (domestic event)"}
    empty = "" if (mc or groups or results or draw or fixtures or items or champ_sec or story_sec or squads) else '<p class="hub-empty">The draw, schedule and news will appear here as the event approaches.</p>'
    import event_guide
    guide = event_guide.render(ev, st)
    if guide and st == "next":
        rankings, pheads = "", {}   # the guide explains the event itself; the generic team-event points note does not apply
    jump = "".join(f'<a href="#{k}"' + (' data-live-link hidden' if k == "live" else "") + f'>{v}</a>' for k, v, sec in (("champions", "Champions", champ_sec), ("story", "How it was won", story_sec), ("live", "Live", "" if mc else live_sec), ("matches", "Matches", mc), ("groups", "Groups", groups), ("rules", "Format", rules), ("results", "Results", results), ("draw", "Draw", draw), ("squads" if "id=\"squads\"" in squads else "players", "Squads" if "id=\"squads\"" in squads else "Players", squads), ("schedule", "Schedule", fixtures), ("prize-money", "Prize Money", prizes), ("ranking-points", "Ranking Points", rankings),
                                                                ("watch", "Watch", watch), ("news", "News", news_sec)) if sec)
    if guide:
        jump = "".join(f'<a href="#{k}">{e(v)}</a>' for k, v in guide["jump"]) + jump
    try:   # the competition this edition belongs to (data/competitions): its winners, history and records
        import build_competitions
        comp = build_competitions.competition_of(ev, _comps())
    except Exception:
        comp = None
    comp_link = f'<a href="/competitions/{comp["slug"]}.html">{e(comp["name"])}: all editions</a>' if comp else ""
    facts = "".join(f"<dt>{k}</dt><dd>{v if k in ('Prize money', 'Ranking points', 'Competition') else e(v)}</dd>" for k, v in (("Competition", comp_link), ("Dates", dates(ev)), ("Venue", place), ("Events", ev.get("events", "")),
                                                                   ("Level", ev.get("level") or TIER_NAMES.get(ev["tier"], "")),
                                                                   ("Prize money", pheads.get("prize", "")), ("Ranking points", pheads.get("points", ""))) if v)
    if guide:
        facts += "".join(f"<dt>{e(k)}</dt><dd>{v}</dd>" for k, v in guide["facts"])
    # The sidebar sits beside the first sections only (live scores and results, or whatever comes first);
    # the long sections (draw, schedule, highlights, news) run full width below it, so there is no
    # empty column on the right.
    # Squads sit high before play starts (the reader's first question) and after the matches once it has
    order = [x for x in ((champ_sec, story_sec, live_sec, mc, groups, rules, results, draw, squads, fixtures, prizes, rankings, watch, news_sec) if st != "next" else
                         (draw, squads, champ_sec, story_sec, live_sec, mc, groups, rules, results, fixtures, prizes, rankings, watch, news_sec)) if x]
    top = [x for x in (champ_sec, story_sec, live_sec, mc, results) if x] or ([] if guide else order[:1])
    if guide:
        empty = ""
    top_html = (guide["top"] if guide else "") + empty + "".join(top)
    below_html = "".join(x for x in order if x not in top and x not in (watch, news_sec)) + (guide["below"] if guide else "") + "".join(x for x in (watch, news_sec) if x in order and x not in top)
    body = f"""<main class="wrap hub">
<nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> / <a href="/events/">Tournaments</a> / {e(ev["group"])}</nav>
<div class="hub-top{" has-poster" if hero else ""}">{hero}
<header class="hub-head" style="--tier:{TIERS.get(ev["tier"], "#17202b")}">
  <div><p class="hub-kicker">{pill}<span>{e(ev["group"])}</span></p>
  <h1>{e(guide["h1"]) if guide and guide.get("h1") else e(ev["name"]) + " " + e(ev["year"])}</h1>
  <p class="hub-meta">{e(dates(ev))}<span aria-hidden="true"> · </span>{e(place)}</p>
  {updated_line(ev, st)}</div>
  <div class="hub-actions">{live}{cal}</div>
</header></div>
{f'<nav class="hub-jump" aria-label="On this page">{jump}</nav>' if jump else ""}
<div class="hub-grid"><div class="hub-main">
{top_html}
</div>
<aside class="article-side">
  <section class="panel hub-facts"><h2 class="panel-title">Event guide</h2><dl>{facts}</dl></section>
  <aside class="support-cta"><svg class="sup-ico" viewBox="0 0 40 40" aria-hidden="true"><g class="sup-fg" transform="rotate(40 20 20)"><ellipse cx="20" cy="14" rx="11" ry="11.5"/><path d="M17 24h6l-.6 13a2.4 2.4 0 0 1-4.8 0z"/></g><circle cx="35.5" cy="5.5" r="3.4" fill="#FF6B1A"/></svg><p><b>Keep Eleven going.</b> Free, independent, no betting ads. Support from readers keeps the site running. <a href="https://ko-fi.com/11tabletennis" target="_blank" rel="noopener">Support Eleven</a></p></aside>
  <div class="ad ad-side" data-ad="sidebar"></div>
  <section class="panel"><h2 class="panel-title">Coming up</h2><ul id="events" class="events" data-count="5"></ul>
    <a class="panel-link" href="/events/">All events</a></section>
</aside></div>
{f'<div class="hub-full">{below_html}</div>' if below_html else ""}
{explainers.combined(explainers.for_event(ev), explainers.analysis(tags=[ev["id"]], words=[ev["name"]], keys=[f'event:{ev["name"]} {ev.get("series", "")} {ev.get("group", "")}'] + ([f'country:{ev["country"]}'] if ev.get("tier") == "national" else []), n=2))}
</main>
{components.SCRIPT if (vids or ev.get("draw") or mc) else ""}
{'<script src="/livetext.js" defer></script>' if live_sec else ""}
{'<script src="/live.js" defer></script>' if (live_sec or (mc and ev.get("wtt_id"))) else ""}"""
    return body


TIERS = {"world": "#d4213d", "smash": "#f37021", "champions": "#3a66e0", "continental": "#12917a", "star": "#2aa198", "contender": "#6b7586", "club": "#23895c", "national": "#b8862a"}


def index_page(data, today):
    """Upcoming and Past tabs. Upcoming: on now, the next three tournaments as posters, then every later event as a slim row by
    month (majors as large black rows, 4-star events a little larger than the rest). Past: the same rows, a year at a time."""
    import poster_tiers
    groups = data.get("groups", ["WTT Series", "Majors", "Continental"])

    def short(ev):
        if not ev.get("start"):
            return ev.get("dates_text", "")
        a, b = dt.date.fromisoformat(ev["start"]), dt.date.fromisoformat(ev["end"])
        return f"{a.day} {a:%b}" if a == b else f"{a.day} {a:%b} to {b.day} {b:%b}"

    def stars(ev):
        if ev.get("tier") in ("continental", "national"):   # no star rating on continental and national events (Tom, 15 December 2026)
            return ""
        n = poster_tiers.stars(ev)
        full = int(n)
        return (f'<span class="ev-stars" aria-label="{n:g} stars">' + "★" * full + ('<i class="half">★</i>' if n > full else "")
                + f'<i class="off">{"★" * (5 - full - (1 if n > full else 0))}</i></span>')

    def attrs(ev):
        return f'data-g="{e(ev["group"])}" data-s="{e(ev.get("series", ""))}"'

    def label(ev):
        return ev["series"] if ev.get("series") else ev["group"]

    def winners(ev):
        """Past events: the singles champions (men's and women's side by side), else the team or mixed-team winner."""
        ch = components.champions(ev.get("draw")) or ev.get("champions") or []
        sing = lambda c: re.search(r"(?i)(men's|women's|boys'|girls') singles", c.get("event") or "")
        pick = [c for c in ch if sing(c)]
        if not pick:
            pick = [c for c in ch if "team" in (c.get("event") or "").lower()][:2] or ch[:1]
        if not pick:
            return ""
        pick.sort(key=lambda c: (not re.search(r"(?i)\b(men|boys)", c["event"]), c["event"]))   # men's first, as on the event pages
        def lab(c):
            x = c["event"]
            if re.fullmatch(r"(?i)(men's|women's) singles", x):
                return "Men" if x.lower().startswith("men") else "Women"
            return x.replace(" Singles", "").replace(" singles", "").replace("Mixed team", "").strip()
        return ('<span class="ev-win"><span class="ev-win-h">Winners</span><span class="ev-win-l">' + "".join(
            f'<span>{"<b>" + e(lab(c)) + "</b>" if lab(c) else ""}{components.flag(c["champion"].get("nat", ""))}{e(c["champion"]["name"])}</span>' for c in pick) + "</span></span>")

    def row(ev):
        n = poster_tiers.stars(ev)
        size = "major" if ev["group"] == "Majors" else "big" if n >= 4 else "small"
        img = poster(ev)
        return f"""<li class="evl-row ev-{size} ev-item" {attrs(ev)}><a href="/events/{ev["id"]}.html">
{poster_img(ev, "190px") if img else '<span class="ev-noimg"></span>'}
<span class="ev-txt"><span class="ev-kicker">{'<b class="ev-major">Major</b>' if size == "major" else ""}{e(label(ev))}</span>
<span class="ev-name">{e(ev["name"])}</span><span class="ev-city">{e(ev["city"])}</span>{winners(ev) if status(ev, today) == "past" else ""}</span>
<span class="ev-when">{stars(ev)}<span class="ev-dates">{e(short(ev))}</span></span></a></li>"""

    def months(evs, newest_first=False):
        out, cur = [], None
        for ev in evs:
            d = dt.date.fromisoformat(ev.get("start") or ev.get("end"))
            key = (d.year, d.month)
            if key != cur:
                if cur:
                    out.append("</ul></div>")
                cur = key
                out.append(f'<div class="ev-month"><h3 class="ev-month-h">{d:%B %Y}</h3><ul class="ev-rows">')
            out.append(row(ev))
        if cur:
            out.append("</ul></div>")
        return "".join(out)

    by_start = lambda ev: ev.get("start") or ev.get("end")
    now = sorted((ev for ev in data["events"] if status(ev, today) == "now"), key=by_start)
    nxt = sorted((ev for ev in data["events"] if status(ev, today) == "next"), key=by_start)
    past = sorted((ev for ev in data["events"] if status(ev, today) == "past"), key=by_start, reverse=True)

    on = "".join(f"""<li class="ev-now ev-item" {attrs(ev)}><a href="/events/{ev["id"]}.html">
{poster_img(ev, "(max-width: 600px) 100vw, 260px", lazy=False)}
<span class="ev-txt"><span class="ev-live"><span class="live-dot"></span>On now</span><span class="ev-name">{e(ev["name"])}</span>
<span class="ev-city">{e(short(ev))} · Draw, results and schedule</span></span></a></li>""" for ev in now)
    feat = "".join(f"""<li class="ev-feat ev-item{' is-major' if ev['group'] == 'Majors' else ''}" {attrs(ev)}><a href="/events/{ev["id"]}.html">
{poster_img(ev, "(max-width: 600px) 100vw, 420px")}
<span class="ev-txt">{stars(ev)}<span class="ev-name">{e(ev["name"])}</span><span class="ev-city">{e(short(ev))} · {e(ev["city"])}</span></span></a></li>""" for ev in nxt[:3])

    upcoming = ""
    if on:
        upcoming += f'<section class="hub-sec ev-sec"><h2 class="section-title">On now</h2><ul class="ev-nows">{on}</ul></section>'
    if feat:
        upcoming += f'<section class="hub-sec ev-sec"><h2 class="section-title">Next up</h2><ul class="ev-feats">{feat}</ul></section>'
    if nxt[3:]:
        upcoming += f'<section class="hub-sec ev-sec"><h2 class="section-title">Later</h2>{months(nxt[3:])}</section>'

    years = {}
    for ev in past:
        years.setdefault(dt.date.fromisoformat(by_start(ev)).year, []).append(ev)
    year_nav = ('<nav class="hub-jump ev-years" aria-label="Years">' + "".join(f'<a href="#y{y}">{y}</a>' for y in years) + "</nav>") if len(years) > 1 else ""
    past_html = year_nav + "".join(f'<section class="hub-sec ev-year ev-sec" id="y{y}"><h2 class="section-title">{y} <span class="ev-count">{len(evs)} event{"s" if len(evs) != 1 else ""}</span></h2>{months(evs)}</section>'
                                   for y, evs in years.items())

    import build_clubs
    now_utc = dt.datetime.now(dt.timezone.utc)
    res_html, fix_html = build_clubs.latest(now_utc)
    res_html = res_html or '<p class="cl-none">No club results in the last 10 days.</p>'
    fix_html = fix_html or '<p class="cl-none">No club fixtures published at the moment.</p>'
    chips = "".join(f'<a href="/clubs/{lg["slug"]}.html"><span class="fi fi-{lg["flag"]}" aria-hidden="true"></span>{e(lg["name"])}</a>' for lg in build_clubs.LEAGUES)
    clubs_html = (f'<p class="small">Results and fixtures from the club leagues Eleven covers. For tables, squads and every match of the season, pick a league.</p>'
                  f'<nav class="cl-chips" aria-label="Leagues">{chips}</nav>'
                  f'<div class="cl-hub-top"><section class="hub-sec" id="club-results"><h2 class="section-title">Latest results</h2>{res_html}</section>'
                  f'<section class="hub-sec" id="club-fixtures"><h2 class="section-title">Coming up</h2>{fix_html}'
                  f'<p class="small"><span data-tz-note>Times are UK time.</span> Times can change, so check with the clubs before travelling.</p></section></div>'
                  f'<p><a class="panel-link" href="/clubs/">All club tables, results and fixtures</a></p>')
    filt = "".join(f'<button data-g="{e(g)}" aria-pressed="false">{e(g)}</button>' for g in groups)
    order = ["WTT Grand Smash", "WTT Finals", "WTT Champions", "WTT Star Contender", "WTT Contender", "WTT Feeder", "WTT Youth Star Contender", "WTT Youth Contender"]
    present = {ev.get("series") for ev in data["events"] if ev["group"] == "WTT Series"}
    levels = "".join(f'<button data-s="{e(x)}" aria-pressed="false">{e(x.replace("WTT ", "", 1))}</button>' for x in order if x in present)
    return f"""<main class="wrap">
<section class="sched-head"><div><h1>Tournaments</h1><p class="lede">Draws, results, schedules and news for every tournament. For every winner, host and record of the recurring titles, from the World Championships to the Grand Smashes, see <a href="/competitions/">Competitions</a>.</p>
<p class="ev-intro">Listed below are the international tournaments: the majors (Grand Smashes, the World Championships, World Cups, World Youth Championships and the Olympic Games), the rest of the WTT Series (WTT Champions, Star Contenders, Contenders, Feeders and the WTT Finals), the WTT Youth Contenders (under-17 and under-19 events) and the continental championships. Club fixtures and results are in the <a href="#clubs" data-tab-link="clubs">Club fixtures</a> tab, and each league's tables, results and fixtures are in <a href="/clubs/">Club game</a>.</p></div></section>
{explainers.block(explainers.pick(["events"]), "top")}
{components.tour_tabs("upcoming")}
<div class="ev-filters"><div class="toggle sched-filter ev-filter" role="group" aria-label="Filter events"><button data-g="" aria-pressed="true">All</button>{filt}</div>
<div class="toggle sched-filter ev-levels" role="group" aria-label="Filter WTT events by level" hidden><button data-s="" aria-pressed="true">All WTT</button>{levels}</div></div>
<div class="ev-panel" id="upcoming">{upcoming}</div>
<div class="ev-panel" id="past" hidden>{past_html}<p class="hub-empty ev-none" hidden>No events of this kind that year.</p></div>
<div class="ev-panel" id="clubs" hidden>{clubs_html}</div>
<p class="hub-empty ev-none-up" hidden>No upcoming events of this kind yet.</p>
{explainers.analysis_block(explainers.analysis(words=explainers.HUB_WORDS["events"], keys=["page:events"], n=2), title="Go deeper")}
<p class="small">The <a href="/schedule.html">full calendar</a> has every tournament and club competition date, and you can add it to your own calendar.</p>
</main>
<script>
let G = "", S = "", Y = "", T = "upcoming";
const levels = document.querySelector(".ev-levels");
const years = [...document.querySelectorAll(".ev-year")], ytabs = [...document.querySelectorAll(".ev-years a")];
function fromHash() {{
  const h = location.hash.slice(1);
  if (h === "past" || years.some((s) => s.id === h)) T = "past"; else if (h === "clubs") T = "clubs"; else if (h === "upcoming" || !h) T = "upcoming";
  if (years.some((s) => s.id === h)) Y = h;
  if (!Y && years[0]) Y = years[0].id;
}}
function apply() {{
  document.querySelectorAll(".ev-tabs a[data-tab]").forEach((a) => a.setAttribute("aria-selected", String(a.dataset.tab === T)));
  document.getElementById("upcoming").hidden = T !== "upcoming";
  document.getElementById("past").hidden = T !== "past";
  document.getElementById("clubs").hidden = T !== "clubs";
  document.querySelector(".ev-filters").hidden = T === "clubs";
  levels.hidden = G !== "WTT Series";
  document.querySelectorAll(".ev-filter button").forEach((x) => x.setAttribute("aria-pressed", String(x.dataset.g === G)));
  levels.querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", String(x.dataset.s === S)));
  document.querySelectorAll(".ev-item").forEach((c) => {{ c.hidden = (!!G && c.dataset.g !== G) || (!!S && c.dataset.s !== S); }});
  document.querySelectorAll(".ev-month").forEach((m) => {{ m.hidden = ![...m.querySelectorAll(".ev-item")].some((c) => !c.hidden); }});
  document.querySelectorAll("#upcoming .ev-sec").forEach((s) => {{ s.hidden = ![...s.querySelectorAll(".ev-item")].some((c) => !c.hidden); }});
  document.querySelector(".ev-none-up").hidden = T !== "upcoming" || [...document.querySelectorAll("#upcoming .ev-item")].some((c) => !c.hidden);
  let any = true;
  years.forEach((sec) => {{
    const has = [...sec.querySelectorAll(".ev-month")].some((m) => !m.hidden);
    sec.hidden = !has || (ytabs.length > 0 && sec.id !== Y);
    if (sec.id === Y) any = has;
    const tab = ytabs.find((a) => a.getAttribute("href") === "#" + sec.id);
    if (tab) {{ tab.setAttribute("aria-selected", String(sec.id === Y)); tab.classList.toggle("none", !has); }}
  }});
  document.querySelector(".ev-none").hidden = any;
}}
document.querySelectorAll(".ev-tabs a[data-tab]").forEach((a) => a.addEventListener("click", (ev) => {{
  ev.preventDefault(); T = a.dataset.tab; history.replaceState(null, "", "#" + T); apply();
}}));
document.querySelectorAll("a[data-tab-link]").forEach((a) => a.addEventListener("click", (ev) => {{
  ev.preventDefault(); T = a.dataset.tabLink; history.replaceState(null, "", "#" + T); apply();
  document.querySelector(".ev-tabs").scrollIntoView({{ behavior: "smooth", block: "start" }});
}}));
ytabs.forEach((a) => a.addEventListener("click", (ev) => {{
  ev.preventDefault(); Y = a.getAttribute("href").slice(1); history.replaceState(null, "", "#" + Y); apply();
}}));
window.addEventListener("hashchange", () => {{ fromHash(); apply(); }});
fromHash(); apply();
document.querySelector(".ev-filter").addEventListener("click", (ev) => {{
  const b = ev.target.closest("button"); if (!b) return;
  G = b.dataset.g; S = ""; apply();
}});
levels.addEventListener("click", (ev) => {{
  const b = ev.target.closest("button"); if (!b) return;
  S = b.dataset.s; apply();
}});
</script>"""
