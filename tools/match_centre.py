"""Match centre for event pages: every match, by day, in the style of a live-score site.

One tab per day of the tournament. Each day lists its matches in order of play under its sessions,
with the time and table before a match, and the score and game scores after it. A filter shows all
matches or one event (women's or men's singles). Live scores and fresh results are added in the browser
by /live.js (rows carry data-key, the two players' names), and a played match opens point by point
(rows carry data-match, read by /matchpop.js).

Built from data/schedule.json (WTT's order of play and the session times) and data/draws/<id>.json
(players, seeds, scores and the times of played matches).
"""
import json, os, re, html, datetime as dt
import components, teams

e = html.escape
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
UK = components.UK
ROUNDS = {"last 64": "last 64", "last 32": "last 32", "last 16": "last 16", "quarter-finals": "quarter-final",
          "semi-finals": "semi-final", "final": "final"}


def key_of(names):
    return "|".join(sorted(n.strip().lower() for n in names))


def code_of(fid, wtt):
    """WTT's document code from a fixture id: 'wtt-3252-ttewsinglesr32001600' -> 'TTEWSINGLES-----------R32-001600----------'."""
    k = fid[len(f"wtt-{wtt}-"):].upper()
    if len(k) < 12 or not k[-6:].isdigit():
        return None
    return f"{k[:11]:-<22}{k[11:-6]}-{k[-6:]}".ljust(42, "-")


def _round(label):
    s = label.lower().replace("semifinal", "semi-final").replace("quarterfinal", "quarter-final")
    return ROUNDS.get(s, s)


ORDER = ["women's singles", "men's singles", "women's doubles", "men's doubles", "mixed doubles", "women's team", "men's team", "mixed team"]


def _gender(label):
    """Filter key for a match's event: w, m (singles, as before), or the event name for doubles and teams."""
    l = label.lower().strip()
    if l in ("women's singles", "women"):
        return "w"
    if l in ("men's singles", "men"):
        return "m"
    if not l:
        return "o"
    return re.sub(r"[^a-z]+", "-", l).strip("-")


def _uk(iso):
    return dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(UK)


def _people(draw):
    out = {}
    path = os.path.join(ROOT, "data", "rankings.json")
    if os.path.exists(path):
        rk = json.load(open(path, encoding="utf-8"))
        for g in ("men", "women"):
            for p in rk.get(g, []):
                out[p["name"].lower()] = {"nat": p["nat"], "rank": p["rank"]}
    for ev in (draw or {}).get("events", {}).values():
        for r in ev.get("rounds", []):
            for m in r.get("matches", []):
                for p in m.get("players") or []:
                    if p and p.get("name"):
                        out.setdefault(p["name"].lower(), {}).update({k: p[k] for k in ("nat", "seed") if p.get(k)})
    return out


def _parse_score(score, winner):
    """'3-2 (11:8,11:8,3:11,10:12,11:2)' -> ([3, 2], [[11, 8], ...]) from the first player's side."""
    if not score:
        return None, []
    head, _, rest = score.partition(" ")
    try:
        sets = [int(x) for x in head.replace("–", "-").split("-")]
    except ValueError:
        return None, []
    games = [[int(a), int(b)] for a, b in re.findall(r"(\d+):(\d+)", rest) if (a, b) != ("0", "0")]
    return sets, games


def rows(ev, schedule):
    """Every known match of the event as a dict, with a time where one is known."""
    if ev.get("results_file"):   # an event WTT doesn't run: results kept by hand (tools/event_results.py)
        import event_results
        return event_results.rows(ev), []
    wtt = ev.get("wtt_id") or ev.get("draw")
    draw = None
    if ev.get("draw"):
        path = os.path.join(ROOT, "data", "draws", f'{ev["draw"]}.json')
        draw = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else None
    people = _people(draw)
    if ev.get("end") and ev["end"] < dt.date.today().isoformat():   # a finished event: today's world ranks would mislead
        people = {k: {x: y for x, y in v.items() if x != "rank"} for k, v in people.items()}
    sid = ev.get("schedule_id")
    fx = [f for f in schedule.get("fixtures", []) if sid and f.get("event_id") == sid and not re.search(r"-U1[135]", f.get("code") or "")]
    sessions = [f for f in fx if not f["id"].startswith("wtt-") and " v " not in f["name"]]

    # The draw, by pair of players
    drawn = {}
    for g, dev in ((draw or {}).get("events") or {}).items():
        for r in dev.get("rounds", []):
            for m in r.get("matches", []):
                ps = m.get("players") or []
                if len(ps) == 2 and all(ps):
                    drawn[key_of([p["name"] for p in ps])] = {"event": dev["name"], "round": _round(r["round"]), "m": m}

    # One table in use: name the venue instead of "Table 1"
    tables = {f.get("detail") for f in fx if f.get("detail")}
    venue = ev.get("venue") if len(tables) <= 1 else None
    out, used = [], set()
    prefix = ev["name"] + ": "
    for f in fx:
        if not (wtt and f["id"].startswith(f"wtt-{wtt}-")):
            continue
        rest = f["name"].removeprefix(prefix)
        if " v " in rest.split(", ")[0]:
            pair, *lab = rest.split(", ")
            names = [n.strip() for n in pair.split(" v ")]
        else:   # players not known yet: "Women's Singles, Semifinal, Match 1"
            names, lab = [], [x for x in rest.split(", ") if not x.lower().startswith("match ")]
        label = ", ".join(lab)
        k = key_of(names) if names else None
        d = drawn.get(k) if k else None
        if k:
            used.add(k)
        sets, games = _parse_score((d or {}).get("m", {}).get("score"), (d or {}).get("m", {}).get("winner"))
        out.append({"when": f["start"], "table": venue or f.get("detail") or "", "code": f.get("code") or code_of(f["id"], wtt),
                    "event": (lab[0][:1].upper() + lab[0][1:]) if lab else "", "round": _round(lab[1]) if len(lab) > 1 else "",
                    "players": [{"name": n, **people.get(n.lower(), {})} for n in names], "key": k,
                    "sets": sets, "games": games, "winner": (d or {}).get("m", {}).get("winner")})
    # Played matches whose order-of-play entry has gone: time and score from the draw
    for k, d in drawn.items():
        m = d["m"]
        if k in used or not m.get("when"):
            continue
        sets, games = _parse_score(m.get("score"), m.get("winner"))
        out.append({"when": m["when"], "table": "", "code": None, "event": d["event"], "round": d["round"],
                    "players": [{**people.get(p["name"].lower(), {}), **p} for p in m["players"]], "key": k,
                    "sets": sets, "games": games, "winner": m.get("winner")})
    tdata = teams.load(wtt)
    if tdata:
        out = _with_team_file(out, tdata, ev, venue)
    else:
        out += _team_ties(ev, wtt, {r["key"] for r in out if r["key"]} | set(drawn))
    return sorted(out, key=lambda r: r["when"]), sessions


def _with_team_file(out, td, ev, venue):
    """Team events with data/teams/<id>.json: each tie row gets the countries, the tie score and the matches inside
    it (each opening point by point); ties no longer on WTT's order of play are added from the file."""
    ties = {t["code"]: t for t in td.get("ties", [])}
    tm = td.get("teams", {})
    side = lambda nat: {"name": tm.get(nat, {}).get("name") or teams.team_name(nat), "nat": nat,
                        **({"seed": tm[nat]["seed"]} if tm.get(nat, {}).get("seed") else {})}
    seen = set()
    for r in out:
        t = ties.get((r.get("code") or "").ljust(42, "-"))
        if not t:
            continue
        seen.add(t["code"])
        r.update(players=[side(n) for n in t["sides"]], key=key_of([side(n)["name"] for n in t["sides"]]),
                 sets=t["score"] if t["winner"] is not None or t["rubbers"] else None, games=[], winner=t["winner"],
                 rubbers=t["rubbers"], team=True, round=(t["group"] or t["round"] or r["round"]).lower() if t.get("group") else r["round"])
    for code, t in ties.items():
        if code in seen or not t.get("when"):
            continue
        out.append({"when": t["when"], "table": venue or "", "code": code, "event": r_event(t, ev), "round": (t["group"] or t["round"] or "").lower(),
                    "players": [side(n) for n in t["sides"]], "key": key_of([side(n)["name"] for n in t["sides"]]),
                    "sets": t["score"], "games": [], "winner": t["winner"], "rubbers": t["rubbers"], "team": True})
    for r in out:   # team rows that WTT has not filled in yet still read as teams
        if "TEAM" in (r.get("code") or "") and not r.get("team"):
            r["team"] = True
    return out


def r_event(t, ev):
    c = t["code"]
    return {"X": "Mixed teams", "M": "Men's teams", "W": "Women's teams"}.get(c[3], "Teams")


TEAM_KINDS = {"WT": "Women's team", "MT": "Men's team", "XT": "Mixed team"}
KINDS = {"WS": "Women's singles", "MS": "Men's singles", "WD": "Women's doubles", "MD": "Men's doubles", "XD": "Mixed doubles"}
import names
FAMILY_FIRST = names.FAMILY_FIRST


def _db_name(raw, nat):
    """'LEBRUN Felix' -> 'Felix Lebrun'; Chinese, Korean and similar names keep the family name first."""
    words = (raw or "").split()
    fam = " ".join(w.capitalize() for w in words if w.isupper() and len(w) > 1)
    giv = " ".join(w for w in words if not (w.isupper() and len(w) > 1))
    return names.fix(f"{fam} {giv}" if nat in FAMILY_FIRST else f"{giv} {fam}")


def _team_ties(ev, wtt, have):
    """The matches the draw doesn't hold, from the match database (data/matches/<year>.json): qualifying and group
    stages, and team ties in the group stage, so a finished event shows every day's matches, not just the main draw."""
    if not wtt or not ev.get("start"):
        return []
    path = os.path.join(ROOT, "data", "matches", f'{ev["start"][:4]}.json')
    pl_path = os.path.join(ROOT, "data", "matches", "players.json")
    if not (os.path.exists(path) and os.path.exists(pl_path)):
        return []
    db = json.load(open(path, encoding="utf-8"))
    db = db if isinstance(db, list) else db.get("matches", [])
    names = json.load(open(pl_path, encoding="utf-8"))
    cpath = os.path.join(ROOT, "data", "countries.json")   # IOC code -> country name
    countries = json.load(open(cpath, encoding="utf-8")) if os.path.exists(cpath) else {}
    mine = [m for m in db if str(m.get("e")) == str(wtt) and m.get("d")]
    team_event = any(m.get("k") in TEAM_KINDS for m in mine)
    out = []
    for m in mine:
        r = str(m.get("r", ""))
        stage = "group stage" if r.startswith("GP") else "qualifying" if r.startswith("RND") else None
        if not stage:
            continue   # main-draw matches come from the draw and the order of play
        if team_event and m.get("k") not in TEAM_KINDS:
            continue   # the rubbers inside a team tie
        if not team_event and m.get("k") not in KINDS:
            continue
        sides = []
        for ids in m.get("p") or []:
            if m.get("k") in TEAM_KINDS:
                raw, nat = names.get(ids[0]) or ["", ""] if ids else ["", ""]
                sides.append({"name": countries.get(nat) or re.sub(r"\s+\d+$", "", raw), "nat": nat})
            else:
                ppl = [names.get(x) or ["", ""] for x in ids]
                sides.append({"name": " / ".join(_db_name(a, b) for a, b in ppl), "nat": ppl[0][1] if ppl else ""})
        if len(sides) != 2 or not all(x["name"] for x in sides):
            continue
        k = key_of([x["name"] for x in sides])
        if k in have:
            continue
        if m.get("k") in TEAM_KINDS:
            last = (m.get("g") or "").split(",")[-1]
            try:
                sets = [int(x) for x in last.split("-")]
            except ValueError:
                sets = None
            games = []
        else:
            sets = m.get("s") if isinstance(m.get("s"), list) and len(m["s"]) == 2 else None
            games = [[int(a), int(b)] for a, b in re.findall(r"(\d+)-(\d+)", m.get("g") or "")]
        when = m["d"]
        if when.endswith("L"):   # venue time: to UTC with the event's offset
            t = dt.datetime.fromisoformat(when[:-1]) - dt.timedelta(hours=ev.get("utc_offset") or 0)
            when = t.strftime("%Y-%m-%dT%H:%M:%SZ")
        elif not when.endswith("Z") and "+" not in when[10:]:
            when += "Z"
        out.append({"when": when, "table": "", "code": None, "event": (TEAM_KINDS | KINDS)[m["k"]], "round": stage,
                    "players": sides, "key": k + "|" + m["d"], "sets": sets, "games": games, "winner": m.get("w")})
    return out


def _player(p, won):
    if not p:
        return '<span class="mc-p tbd">To be decided</span>'
    rank = f'<span class="wr" title="World No {p["rank"]}">{p["rank"]}</span>' if p.get("rank") else ""
    return f'<span class="mc-p{" won" if won else ""}">{components.flag(p.get("nat"))}<span class="nm">{e(p["name"])}</span>{rank}</span>'


def _row(r, wtt):
    if r.get("block"):   # a collapsed list of matches under a heading (event_results: matches not yet placed in a tie)
        return f'<li class="mc-sess"><span>{e(r["block"])}</span></li>' + rubbers_html(r, wtt)
    t = _uk(r["when"])
    played = r["sets"] is not None and r["winner"] in (0, 1)
    ps = r["players"] + [None] * (2 - len(r["players"]))
    names = "".join(_player(p, played and r["winner"] == i) for i, p in enumerate(ps[:2]))
    sets = "".join(f'<b class="{"won" if played and r["winner"] == i else ""}">{r["sets"][i] if played else ""}</b>' for i in range(2))
    games = "".join(f'<span><i class="{"w" if g[0] > g[1] else ""}">{g[0]}</i><i class="{"w" if g[1] > g[0] else ""}">{g[1]}</i></span>' for g in r["games"]) if played else ""
    label = " · ".join(x for x in (f'{r["event"]}, {r["round"]}' if r["round"] else r["event"], r["table"]) if x)
    attrs = f' data-key="{e(r["key"])}"' if r["key"] else ""
    if r["code"] and r["key"]:
        attrs += f' data-match="{e(str(wtt))}|{e(r["code"])}" tabindex="0" role="button"'
    status = "Result" if played else ("TBC" if r.get("tbc") else f"{t:%H:%M}")
    if r.get("team"):   # a team tie: no point by point of its own; its matches open one by one below it
        attrs = f' data-key="{e(r["key"])}"' if r["key"] else ""
        attrs += f' data-tie="{e(str(wtt))}|{e(r["code"])}"' if r.get("code") else ""
    nats = " ".join(sorted({n for p in ps if p for n in str(p.get("nat") or "").replace("/", " ").split() if n}))
    attrs += f' data-nats="{e(nats)}"' if nats else ""
    row = f'''<li class="mc-row{" done" if played else ""}{" mc-team" if r.get("team") else ""}" data-g="{_gender(r["event"])}"{attrs}>
<span class="mc-time"><time datetime="{e(r["when"])}" data-lt="hm">{status}</time></span>
<span class="mc-main"><span class="mc-label">{e(label)}</span>{names}</span>
<span class="mc-sets">{sets}</span><span class="mc-games">{games}</span></li>'''
    if r.get("team"):
        row += rubbers_html(r, wtt)
    return row


def rubbers_html(r, wtt):
    """The matches inside a team tie, under its row: each one opens point by point. Filled in again live by /live.js."""
    rubs = r.get("rubbers") or []
    if not rubs and r.get("rub_note"):   # hand-kept results with no match-by-match scores: nothing to open
        return ""
    items = "".join(_rubber(x, wtt) for x in rubs)
    n = len(rubs)
    point = "" if r.get("rub_note") is not None else ", point by point"
    summary = f"{n} match{'es' if n != 1 else ''}{point}" if n else (r.get("rub_note") or r.get("wait_note") or "Matches appear here as they are played")
    if n and r.get("rub_total") and n < r["rub_total"]:   # hand-kept tie with only some of its matches known
        summary = f"{n} of {r['rub_total']} matches known"
    return (f'<li class="mc-rubs-wrap" data-g="{_gender(r["event"])}" data-tie-of="{e(r.get("code") or "")}"><details class="mc-rubs"{" open" if n and not r.get("winner") in (0, 1) and not r.get("block") else ""}>'
            f'<summary>{e(summary)}</summary><ol class="mc-rub-list">{items}</ol></details></li>')


def _rubber(x, wtt):
    w = x.get("winner")
    side = lambda i: f'<span class="mc-p{" won" if w == i else ""}"><span class="nm">{e(x["sides"][i]["name"])}</span></span>'
    games = "".join(f'<span><i class="{"w" if g[0] > g[1] else ""}">{g[0]}</i><i class="{"w" if g[1] > g[0] else ""}">{g[1]}</i></span>' for g in x.get("games") or [])
    sc = "".join(f'<b class="{"won" if w == i else ""}">{x["score"][i]}</b>' for i in (0, 1))
    attrs = f' data-match="{e(str(wtt))}|{e(x["code"])}" tabindex="0" role="button"' if x.get("code") else ""
    return (f'<li class="mc-rub"{attrs}>'
            f'<span class="mc-label">{e(x.get("kind") or "")}</span><span class="mc-main">{side(0)}{side(1)}</span>'
            f'<span class="mc-sets">{sc}</span><span class="mc-games">{games}</span></li>')


def _foot(ev):
    if ev.get("results_file"):
        return ""   # Tom, 20 December 2026: no explanatory note under the matches of events WTT doesn't run
    return ('<span data-tz-note>Times are UK time.</span> Times are approximate: matches can start late or run over, so a match may not have started '
            'when its time passes. Tap a played match for point by point. Order of play and results from World Table Tennis.')


def section(ev, schedule, today_iso=None):
    """The Matches section, or "" if there is nothing to show."""
    matches, sessions = rows(ev, schedule)
    if not matches and not ev.get("results_file"):   # hand-kept events show their day tabs from the start
        return ""
    wtt = ev.get("wtt_id") or ev.get("draw")
    start, end = dt.date.fromisoformat(ev["start"]), dt.date.fromisoformat(ev["end"])
    days = [start + dt.timedelta(days=i) for i in range((end - start).days + 1)]
    today = dt.date.fromisoformat(today_iso) if today_iso else dt.datetime.now(UK).date()
    pick = today if start <= today <= end else (start if today < start else end)
    by_day = {d: [] for d in days}
    for r in matches:
        d = _uk(r["when"]).date()
        if d in by_day:
            by_day[d].append(r)
    sess_by_day = {d: sorted((s for s in sessions if _uk(s["start"]).date() == d), key=lambda s: s["start"]) for d in days}

    tabs, panels = [], []
    for d in days:
        n = len(by_day[d])
        sel = d == pick
        tabs.append(f'<button type="button" role="tab" data-day="{d.isoformat()}" aria-selected="{str(sel).lower()}">'
                    f'<span>{"Today" if d == today else f"{d:%a}"}</span><b>{d.day} {d:%b}</b><small>{n} match{"es" if n != 1 else ""}</small></button>')
        items, ss = [], sess_by_day[d]
        for i, s in enumerate(ss):   # matches under the session they fall in
            nxt = _uk(ss[i + 1]["start"]) if i + 1 < len(ss) else None
            mine = [r for r in by_day[d] if _uk(r["when"]) >= _uk(s["start"]) - dt.timedelta(minutes=5) and (nxt is None or _uk(r["when"]) < nxt - dt.timedelta(minutes=5))]
            name = s["name"].removeprefix(ev["name"] + ": ")
            name = name[:1].upper() + name[1:]
            items.append(f'<li class="mc-sess"><span>{e(name)}</span><time datetime="{e(s["start"])}" data-lt="hm">{_uk(s["start"]):%H:%M}</time></li>')
            items += [_row(r, wtt) for r in mine]
        if not ss:
            items += [_row(r, wtt) for r in by_day[d]]
        else:   # anything before the first session
            first = _uk(ss[0]["start"]) - dt.timedelta(minutes=5)
            early = [r for r in by_day[d] if _uk(r["when"]) < first]
            items = [_row(r, wtt) for r in early] + items
        note = "" if by_day[d] else (('<p class="mc-empty">Scores for this day have not been published.</p>' if d < today else
                                      '<p class="mc-empty">The matches for this day appear here once the organisers or score services publish them.</p>') if ev.get("results_file") else
                                     '<p class="mc-empty">The matches for this day appear here once WTT publishes the order of play, usually the evening before.</p>')
        panels.append(f'<div class="mc-day" role="tabpanel" data-day="{d.isoformat()}"{"" if d == pick else " hidden"}><ol class="mc-list">{"".join(items)}</ol>{note}</div>')

    names = {}
    for r in matches:
        g = _gender(r["event"])
        if g != "o":
            names.setdefault(g, r["event"][:1].upper() + r["event"][1:].lower())
    keys = sorted(names, key=lambda g: ORDER.index(names[g].lower()) if names[g].lower() in ORDER else 99)
    filt = ""
    if len(keys) > 1:
        filt = '<div class="toggle mc-filter" role="group" aria-label="Show">' + '<button type="button" data-g="all" aria-pressed="true">All</button>' + "".join(
            f'<button type="button" data-g="{g}" aria-pressed="false">{e(names[g])}</button>' for g in keys) + "</div>"
    nat_set = sorted({n for r in matches for p in (r.get("players") or []) if p for n in str(p.get("nat") or "").replace("/", " ").split() if re.fullmatch(r"[A-Z]{3}", n)})
    if len(matches) > 8:   # find a player or a country: filters every day's list as you type
        filt += ('<div class="mc-find"><label class="sr-only" for="mc-q">Find a player</label><input id="mc-q" class="mc-q" type="search" placeholder="Find a player" autocomplete="off">'
                 + (f'<label class="sr-only" for="mc-nat">Country</label><select id="mc-nat" class="mc-nat"><option value="">All countries</option>'
                    + "".join(f'<option value="{n}">{e(nm)}</option>' for nm, n in sorted((teams.team_name(n) or n, n) for n in nat_set)) + "</select>" if len(nat_set) > 1 else "")
                 + "</div>")
    return f'''<section class="hub-sec mc" id="matches" aria-labelledby="matches-h"{f' data-wtt="{e(str(ev["wtt_id"]))}"' if ev.get("wtt_id") else ""} data-replay-q="{e(ev.get("stream_q") or (ev.get("city", "") + " " + str(ev.get("year", ""))).strip())}">
<div class="mc-head"><h2 class="section-title" id="matches-h">Matches</h2>{filt}</div>
<div class="mc-tabs" role="tablist" aria-label="Day">{"".join(tabs)}</div>
{"".join(panels)}
{f'<p class="small mc-note">{_foot(ev)}</p>' if _foot(ev) else ""}
</section>'''
