"""Results kept by hand for events WTT does not run (national championships and the like).

data/event-results/<hub id>.json, named by the hub's "results_file": true. The update runs keep it up to date. It gives
the event page the same Matches section as WTT events (day tabs, team ties with their matches beneath them, a player
search), group tables, a format explainer and the fixtures still to come. Format of the file:

  "sessions": {"1": "<UTC start of round 1>", ...}     optional, orders the day's ties
  "groups":   [{"event": "Men's team", "name": "Group F" or null, "teams": [...]}]
  "ties":     [{"date", "round", "event", "sides": [a, b], "score": [x, y], "rubbers": [{"sides", "score", "games"}],
               "when" optional UTC time, "stage" optional ("quarter-final" etc. for knockouts)}]
  "loose":    individual matches from a team event whose tie is not known yet: {"date", "event", "sides", "score"}
  "singles":  [{"date", "event": "Women's singles", "round": "last 32", "sides", "score", "games"}]
  "fixtures": [{"date", "event", "sides", "when" optional, "stage" optional, "note" optional: shown under a played tie
               whose score is not out yet, e.g. "Fujian won; score not published yet"}]
  "format":   optional list of paragraphs replacing the default explanation
  "note", "sources", "updated"
  "nat": "KOR"                                         optional country code of the teams (default CHN)
                                                        (the note and sources are kept for the record only: Tom asked on 20 December 2026
                                  for no explanatory text under the matches, so the page does not show them)
"""
import json, os, html, datetime as dt
import components

e = html.escape
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def load(ev):
    if not ev.get("results_file"):
        return None
    p = os.path.join(ROOT, "data", "event-results", f'{ev["id"]}.json')
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def _key(names):
    return "|".join(sorted(n.strip().lower() for n in names))


def _group_of(d, team, event):
    for g in d.get("groups") or []:
        if g.get("event") == event and team in g["teams"]:
            return g
    return None


def _gname(d, g):
    if not g:
        return "Group stage"
    if g.get("name"):
        return g["name"]
    named = [x for x in d.get("groups") or [] if x.get("event") == g.get("event")]
    return "Group stage"


def _wait(f):
    """A fixture whose session started over three hours ago has been played: say the result is still to come, not the matches."""
    if not f.get("when"):
        return ""
    try:
        t = dt.datetime.fromisoformat(f["when"].replace("Z", "+00:00"))
    except ValueError:
        return ""
    return "Played; result not published yet" if dt.datetime.now(dt.timezone.utc) - t > dt.timedelta(hours=3) else ""


def rows(ev):
    """Rows in match_centre's format."""
    d = load(ev)
    if not d:
        return []
    sess = d.get("sessions") or {}
    out = []
    side = lambda n: {"name": n, "nat": d.get("nat", "CHN")}
    for i, t in enumerate(d.get("ties") or []):
        when = t.get("when") or sess.get(str(t.get("round"))) or f'{t["date"]}T09:00:00Z'
        g = _group_of(d, t["sides"][0], t["event"])
        gn = _gname(d, g)
        rnd = t.get("stage") or (f'{gn}, round {t["round"]}' if t.get("round") else gn)
        s = t.get("score")
        played = bool(s) and s[0] != s[1]
        full = not s or len(t.get("rubbers") or []) >= sum(s)   # only some matches known: no match numbers, the order is not known
        rubs = [{"sides": [{"name": r["sides"][0]}, {"name": r["sides"][1]}], "score": r["score"], "winner": 0 if r["score"][0] > r["score"][1] else 1,
                 "games": r.get("games") or [], "code": None, "kind": f"Match {j + 1}" if full else ""} for j, r in enumerate(t.get("rubbers") or [])]
        out.append({"when": when, "table": "", "code": None, "event": t["event"], "round": rnd,
                    "players": [side(n) for n in t["sides"]], "key": _key(t["sides"]) + f"|{i}",
                    "sets": s if played else None, "games": [], "winner": (0 if s[0] > s[1] else 1) if played else None,
                    "rubbers": rubs, "team": True, "rub_note": "" if rubs else "Match-by-match scores not published yet",
                    "rub_total": sum(s) if played else None})
    by_date = {}
    for m in d.get("loose") or []:   # one collapsed block a day: matches from the ties above, not yet matched to their tie
        by_date.setdefault((m["date"], m["event"]), []).append(m)
    for (date, event), ms in by_date.items():
        rubs = [{"sides": [{"name": n} for n in m["sides"]], "score": m["score"], "winner": 0 if m["score"][0] > m["score"][1] else 1,
                 "games": m.get("games") or [], "code": None, "kind": ""} for m in ms]
        out.append({"when": f"{date}T23:00:00Z", "table": "", "code": None, "event": event, "round": "", "players": [], "key": None,
                    "sets": None, "games": [], "winner": None, "rubbers": rubs, "team": True, "rub_note": "", "block":
                    f"More {event.lower()} matches from the ties above, not yet placed in their tie"})
    for m in d.get("singles") or []:
        s = m.get("score")
        played = bool(s) and s[0] != s[1]
        out.append({"when": m.get("when") or f'{m["date"]}T09:00:00Z', "table": "", "code": None, "event": m["event"], "round": m.get("round", ""),
                    "players": [{"name": n} for n in m["sides"]], "key": _key(m["sides"]) + "|" + m["date"],
                    "sets": s if played else None, "games": m.get("games") or [], "winner": (0 if s[0] > s[1] else 1) if played else None})
    for f in d.get("fixtures") or []:
        g = _group_of(d, f["sides"][0], f["event"])
        out.append({"when": f.get("when") or f'{f["date"]}T01:00:00Z', "table": "", "code": None, "event": f["event"],
                    "round": f.get("stage") or (f'{_gname(d, g)}, round {f["round"]}' if f.get("round") else _gname(d, g)), "players": [side(n) for n in f["sides"]],
                    "key": _key(f["sides"]) + "|" + f["date"], "sets": None, "games": [], "winner": None, "team": "team" in f["event"].lower(),
                    "rubbers": [], "tbc": not f.get("when"), "wait_note": f.get("note") or _wait(f)})
    return sorted(out, key=lambda r: r["when"])


def tables(d):
    out = []
    ties = d.get("ties") or []
    for g in d.get("groups") or []:
        rec = {t: {"name": t, "nat": d.get("nat", "CHN"), "p": 0, "w": 0, "l": 0, "gf": 0, "ga": 0, "pts": 0} for t in g["teams"]}
        for t in ties:
            a, b = t["sides"]
            if t.get("event") != g["event"] or a not in rec or b not in rec or t.get("stage") or not t.get("score"):
                continue
            x, y = t["score"]
            for me, us, them in ((a, x, y), (b, y, x)):
                r = rec[me]
                r["p"] += 1; r["gf"] += us; r["ga"] += them
                r["w" if us > them else "l"] += 1
                r["pts"] += 2 if us > them else 1
        rows = sorted(rec.values(), key=lambda r: (-r["pts"], -(r["gf"] - r["ga"]), -r["gf"], r["name"]))
        name = g.get("name") or "Group, letter not published: " + ", ".join(sorted(g["teams"]))
        out.append({"name": f'{g["event"]}, {name}' if g.get("name") else f'{g["event"]}: ' + " / ".join(sorted(g["teams"])), "rows": rows})
    return out


def groups_sec(ev):
    d = load(ev)
    if not d or not d.get("groups"):
        return ""
    import build_events
    gl = tables(d)
    unnamed = any(not g.get("name") for g in d["groups"])
    some = any(g.get("name") for g in d["groups"])
    return (f'<section class="hub-sec" id="groups"><h2 class="section-title">Groups</h2>{build_events.group_tables(gl, False, 1)}'
            '<p class="small">Each tie won earns two points and each tie lost one, the usual system for team events; teams level on points are '
            'ordered here by matches won and lost, and the organisers\' rules decide the final places. The group winner, shaded, is sure of a place in '
            'the knockout stage.' + ((' Group letters are shown where a published report gives them; the other groups are named by their teams until one does.' if some else
              ' The organisers have not published the group letters online, so groups are named by their teams until they do.') if unnamed else "")
            + ' Worked out from the results above.</p></section>')


DEFAULT_FORMAT = [
    "<b>Who plays.</b> Provincial and city teams from 27 delegations: 69 men's and women's teams and about 350 players. Strong provinces enter more than one team, so \"Beijing 2\" is Beijing's second team.",
    "<b>Team event first.</b> The team groups were played over three rounds on 16 and 17 December. Sixteen teams in each event reached the knockout stage, the group winners among them; the last 16 and quarter-finals were played on 18 December, the semi-finals on 19 December and the finals on 20 December, when Jiangsu won the women's title and Zhejiang the men's.",
    "<b>A tie</b> is played in the Swaythling Cup format: three players a side, up to five singles matches, and the first team to win three takes the tie. Each team's top two players can play twice. Each match is best of five games.",
    "<b>Singles.</b> Qualifying rounds ran alongside the team event from 16 to 18 December. The main draw began on 19 December; the top 16 seeds in each event joined in the last 32 on 21 December, and Wen Ruibo and Kuai Man are the top seeds. The doubles titles were decided in Changsha in July.",
    "<b>Timetable</b> (UK time; Fuzhou is eight hours ahead). Play runs in two sessions a day, from about 01:00 and 09:00. 18 December: team last 16 (01:00) and quarter-finals (09:00). 19 December: women's team semi-finals (02:00), men's team semi-finals (09:00), singles main draw round 1. 20 December: women's team final (02:00), men's team final (09:00). 21 December: singles second round (02:00) and last 32 (10:00). 22 December: singles last 16 (02:00) and quarter-finals (10:00). 23 December: singles semi-finals (02:00 men, 04:00 women), men's final (10:00), women's final (12:00).",
    "<b>Ranking points.</b> None. The National Championships are a domestic event and do not count towards the ITTF world rankings. The title still carries weight: the field includes several of the world's top 25 players, among them Kuai Man, Chen Yi, Wen Ruibo and Zhou Qihao.",
]


def rules_sec(ev):
    d = load(ev)
    if not d:
        return ""
    pts = d.get("format") or DEFAULT_FORMAT
    return ('<section class="hub-sec" id="rules"><h2 class="section-title">How it works</h2><ul class="hub-rules">' + "".join(f"<li>{p}</li>" for p in pts)
            + '</ul><p class="small">Full guide: <a href="/guide/team-table-tennis-format.html">how team matches work</a>.</p></section>')


def note(ev):
    d = load(ev)
    if not d:
        return ""
    src = " · ".join(f'<a href="{e(s["url"])}" rel="noopener">{e(s["name"])}</a>' for s in d.get("sources") or [])
    return f'{e(d.get("note", ""))} Sources: {src}.' if src else e(d.get("note", ""))
