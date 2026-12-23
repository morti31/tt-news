"""Player profiles: /players/<slug>.html for every player with a bio file in data/players, and /players/ (the index).

Called from build_site.py. Inputs:
  data/players/<slug>.json     the bio file (researched; see UPDATE.md "Player profiles")
  data/players/wtt.json        WTT's own record (date of birth, hand, grip, best rank), from tools/match_sync.py
  data/matches/*.json          Eleven's match database, from tools/match_sync.py
  data/leagues/<league>/*.json   club league ties and rubbers, from tools/league_sync.py
  data/rankings.json, data/ranking-history.json
  the stories and their tags (build_site.make_tags), the event pages (events.json)
"""
import glob, html, json, os, re, unicodedata, datetime as dt
import explainers
import components
import entity

e = html.escape
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
import names   # how Eleven writes player names: data/names.json
FAMILY_FIRST, FIXES = names.FAMILY_FIRST, names.FIXES
ROUNDS = {"FNL": "Final", "SFNL": "Semi-final", "QFNL": "Quarter-final", "8FNL": "Last 16", "R16": "Last 16", "R32": "Last 32", "R64": "Last 64",
          "R128": "Last 128", "BRNZ": "Bronze match"}
KINDS = {"MS": "Men's singles", "WS": "Women's singles", "MD": "Men's doubles", "WD": "Women's doubles", "XD": "Mixed doubles",
         "MT": "Men's team", "WT": "Women's team", "XT": "Mixed team"}
LEVELS = [("WTT Finals", r"WTT Finals|Cup Finals"), ("World Championships", r"World (Team )?(Table Tennis )?Championships"),
          ("World Cup", r"World Cup"), ("Olympic Games", r"Olympic"), ("Grand Smash", r"Smash"), ("WTT Champions", r"WTT Champions"),
          ("WTT Star Contender", r"Star Contender"), ("WTT Contender", r"WTT Contender"), ("WTT Feeder", r"Feeder")]


COUNTRIES = json.load(open(os.path.join(ROOT, "data", "countries.json"), encoding="utf-8")) if os.path.exists(os.path.join(ROOT, "data", "countries.json")) else {}
CATEGORIES = ["Olympic Games", "World Championships", "World Team Championships", "World Cup", "WTT Finals", "Grand Smash",
              "Continental and multi-sport", "WTT tour", "Other"]
TIMELINE_ROWS = ["Olympic Games", "World Championships", "World Team Championships", "World Cup", "WTT Finals", "Singapore Smash", "Saudi Smash", "China Smash",
                 "United States Smash", "Europe Smash"]
# Years each competition was held in the WTT era, where the match database can't tell (Olympics aren't in WTT's results)
HELD_FIXED = {"Olympic Games": {2021, 2024}, "World Championships": {2021, 2023, 2025}, "World Team Championships": {2022, 2024, 2026}, "World Cup": {2024, 2025, 2026}}
ROUND_SHORT = {"FNL": "F", "SFNL": "SF", "QFNL": "QF", "8FNL": "R16", "R16": "R16", "R32": "R32", "R64": "R64", "R128": "R128", "BRNZ": "SF"}
ROUND_RANK = {"W": 10, "F": 9, "SF": 8, "QF": 7, "R16": 6, "R32": 5, "R64": 4, "R128": 3, "Grp": 2, "Q": 1}


def smash_name(n):
    m = re.search(r"(Singapore|Saudi|China|United States|US|Europe)\s+Smash", n)
    if m:
        return ("United States" if m.group(1) == "US" else m.group(1)) + " Smash"
    return "Grand Smash"


def category(n):
    if re.search(r"Olympic", n) and "Youth" not in n:
        return "Olympic Games"
    if re.search(r"World (Team )?(Table Tennis )?Championships", n):
        return "World Team Championships" if "Team" in n or n.strip().endswith("team") else "World Championships"
    if re.search(r"World Cup", n) and "Mixed Team" not in n and "mixed team" not in n:
        return "World Cup"
    if re.search(r"WTT Finals|Cup Finals", n):
        return "WTT Finals"
    if "Smash" in n:
        return "Grand Smash"
    if re.search(r"Asian|European|Americas|African|Oceania|Pan American|Commonwealth|Europe Top", n):
        return "Continental and multi-sport"
    if re.search(r"WTT|Contender|Feeder|Champions", n):
        return "WTT tour"
    return "Other"


def timeline_row(n):
    c = category(n)
    if c == "Grand Smash":
        sn = smash_name(n)
        return sn if sn in TIMELINE_ROWS else None
    if c in ("Olympic Games", "World Championships", "World Team Championships", "World Cup", "WTT Finals"):
        return c
    return None


def slugify(s):
    import unicodedata
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


BD_RESULT = {"W": "Winner", "F": "Runner-up", "SF": "Semi-final", "QF": "Quarter-final", "R16": "Last 16", "R32": "Last 32", "R64": "Last 64",
             "R128": "Last 128", "GL": "Group stage", "G2L": "Group stage", "G3L": "Group stage", "GR3": "Group stage", "QR1": "Qualifying",
             "QR2": "Qualifying", "QR3": "Qualifying", "QR4": "Qualifying", "QER": "Qualifying", "ZPP": "Participation"}


DBL = {}


def best_dbl(pairs):
    """'Men's doubles world No. 7' for a player ranked only in doubles: their best pair ranking."""
    if not pairs:
        return None
    import doubles
    key_, pr = min(pairs, key=lambda t: t[1]["rank"])
    return f'{dict(doubles.EVENTS)[key_]} world No. {pr["rank"]}'


def load(path, default):
    return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else default


def wtt_name(raw, org):
    """'LIN Yun-Ju' + TPE -> 'Lin Yun-Ju'; 'LEBRUN Felix' + FRA -> 'Félix Lebrun'."""
    words = (raw or "").split()
    fam = " ".join(w[:1] + w[1:].lower() if w.isupper() else w for w in words if w.isupper() or w.replace("-", "").isupper())
    giv = " ".join(w for w in words if not (w.isupper() or w.replace("-", "").isupper()))
    fam = "-".join(p[:1].upper() + p[1:] for p in fam.split("-"))
    return names.fix(f"{fam} {giv}" if org in FAMILY_FIRST else f"{giv} {fam}")


def clean_event(n):
    n = re.sub(r"\s+[Pp]resented [Bb]y.*$", "", n or "")
    n = re.sub(r"\s+-\s+President.*$", "", n)
    n = re.sub(r"Men[’']s (&|and) Women[’']s ", "", n)
    n = n.replace("ITTF ", "").replace("World Team Table Tennis Championships Finals", "World Team Championships")
    return n.strip()


def level(name):
    for lab, rx in LEVELS:
        if re.search(rx, name):
            return lab
    return "Other"


def round_name(r):
    if r in ROUNDS:
        return ROUNDS[r]
    if r.startswith("GP") or r.startswith("RR"):
        return "Group"
    m = re.match(r"RND(\d)", r)
    return f"Qualifying round {m.group(1)}" if m else r


class DB:
    def __init__(self):
        mdir = os.path.join(ROOT, "data", "matches")
        self.events = load(os.path.join(mdir, "events.json"), {})
        self.players = load(os.path.join(mdir, "players.json"), {})
        self.matches = []
        for f in sorted(glob.glob(os.path.join(mdir, "[0-9][0-9][0-9][0-9].json"))):
            self.matches += load(f, [])
        self.by_player = {}
        for m in self.matches:
            for side in m["p"]:
                for pid in side:
                    self.by_player.setdefault(pid, []).append(m)

        self.club_by_player = self.load_leagues()
        cp = load(os.path.join(mdir, "continental", "players.json"), {})
        for k, v in cp.items():
            self.players.setdefault(k, v)

    LEAGUES = {"ttbl": "Bundesliga", "tleague": "T.League"}

    def load_leagues(self):
        """Club rubbers keyed by ITTF id. League players are matched to WTT's players by name, only where exactly one fits."""
        def key(n):
            n = unicodedata.normalize("NFKD", n or "").encode("ascii", "ignore").decode().lower()
            return " ".join(sorted(re.findall(r"[a-z]+", n)))
        by_name = {}
        for pid, (raw, org) in self.players.items():
            by_name.setdefault(key(raw), []).append(pid)
        out = {}
        for lg, label in self.LEAGUES.items():
            ldir = os.path.join(ROOT, "data", "leagues", lg)
            lp = load(os.path.join(ldir, "players.json"), {})
            ids = {}
            for k, v in lp.items():
                hit = by_name.get(key(v.get("name")), [])
                if len(hit) == 1:
                    ids[k] = hit[0]
            for f in sorted(glob.glob(os.path.join(ldir, "[0-9]*.json"))):
                for t in load(f, {}).get("ties", []):
                    for r in t.get("r", []):
                        for sd in (0, 1):
                            for x in r["p"][sd]:
                                if x in ids:
                                    out.setdefault(ids[x], []).append({"league": label, "tie": t, "r": r, "side": sd,
                                                                       "opp": [lp.get(o, {}).get("name", o) for o in r["p"][1 - sd]],
                                                                       "opp_ids": [ids.get(o) for o in r["p"][1 - sd]],
                                                                       "partner": [lp.get(o, {}).get("name", o) for o in r["p"][sd] if o != x]})
        for v in out.values():
            v.sort(key=lambda c: c["tie"].get("d") or "", reverse=True)
        return out

    def name(self, pid, profiles):
        if pid in profiles:
            return profiles[pid]["name"]
        raw, org = (self.players.get(pid) or [None, None])
        return wtt_name(raw, org) if raw else pid

    def org(self, pid):
        return (self.players.get(pid) or [None, None])[1]


def _title(n):
    """'Yuya OSHIMA' or 'Benedikt DUDA' -> 'Yuya Oshima'"""
    return " ".join(w.capitalize() if w.isupper() and len(w) > 1 else w for w in (n or "").split())


def age(born):
    if not born:
        return None
    b = dt.date.fromisoformat(born)
    t = dt.date.today()
    return t.year - b.year - ((t.month, t.day) < (b.month, b.day))


def long_date(iso):
    d = dt.date.fromisoformat(iso[:10])
    return f"{d.day} {d:%B %Y}"


def short_date(iso):
    d = dt.date.fromisoformat(iso[:10])
    return f"{d.day} {d:%b %Y}"


def player_card(p, rank=None, size="big"):
    """Eleven's player card: navy or plum base, the association's flag faded into the top corner, the orange stripe and the full name. No photo."""
    code = components.FLAGS.get((p.get("nat") or "").upper())
    bg = f'<span class="fi fi-{code} pc-flag" aria-hidden="true"></span>' if code else ""
    rk = f'<span class="pc-rank">No. {rank}</span>' if rank else ""
    g = e(p.get("gender") or "M").lower()
    return (f'<div class="pcard pcard-{size} pc-{g}" aria-hidden="true">{bg}'
            f'<span class="pc-name"><span class="pc-n2" style="--l:{max(len(w) for w in (p["name"] or "x").split())}">{e(p["name"])}</span></span>'
            f'<span class="pc-foot">{components.flag(p.get("nat"))}<span class="pc-nat">{e(p.get("nat") or "")}</span>{rk}</span></div>')


_DB = None


_YOUTH = None


def youth_matches():
    """{ittf id: [youth match, newest first]} from data/matches/youth (tools/youth_sync.py)."""
    global _YOUTH
    if _YOUTH is None:
        _YOUTH = {}
        for f in sorted(glob.glob(os.path.join(ROOT, "data", "matches", "youth", "[0-9]*.json"))):
            for m in json.load(open(f, encoding="utf-8")):
                if m.get("a") == "U15":   # Eleven's age rule: no under-15 coverage (The Chop shows them for approved players)
                    continue
                for side in m.get("p") or []:
                    for pid_ in side:
                        _YOUTH.setdefault(pid_, []).append(m)
        for v in _YOUTH.values():
            v.sort(key=lambda m: m.get("d") or "", reverse=True)
    return _YOUTH


_CONT = None
CONT_EVENTS = {}


def continental_matches():
    """{player id: [continental match, newest first]} from data/matches/continental (tools/continental_sync.py)."""
    global _CONT
    if _CONT is None:
        _CONT = {}
        cdir = os.path.join(ROOT, "data", "matches", "continental")
        CONT_EVENTS.update(load(os.path.join(cdir, "events.json"), {}))
        for f in sorted(glob.glob(os.path.join(cdir, "[0-9]*.json"))):
            for m in json.load(open(f, encoding="utf-8")):
                for side in m.get("p") or []:
                    for pid_ in side:
                        _CONT.setdefault(pid_, []).append(m)
        for v in _CONT.values():
            v.sort(key=lambda m: m.get("d") or "", reverse=True)
    return _CONT


def database():
    global _DB
    if _DB is None:
        _DB = DB()
    return _DB


def build(page, site, tag_items, hubs, R, roster, tg):
    """Writes players/<slug>.html and players/index.html for every player the roster allows (tools/people.py).
    Returns sitemap rows and {ittf id: url} for links elsewhere."""
    import build_tags
    profiles = {(p.get("ittf_id") or "slug:" + p["slug"]): p for p in roster.pages.values()}
    RANK_DATE = ((R or {}).get("date") or "")[:10]
    if not profiles:
        return [], {}
    slugs_for = {}
    for tslug, u in roster.urls.items():
        slugs_for.setdefault(u, set()).add(tslug)
    wtt = load(os.path.join(ROOT, "data", "players", "wtt.json"), {})
    hist = load(os.path.join(ROOT, "data", "ranking-history.json"), {"weeks": {}})
    import switches
    bdown = load(os.path.join(ROOT, "data", "ranking-breakdown.json"), {}) if switches.on("wtt") else {}   # events behind each player's ranking points (WTT)
    global DBL
    import doubles
    DBL = doubles.players(singles=R)   # each player's doubles world rankings
    db = database()
    hub_by_wtt = {str(h.get("wtt_id") or h.get("draw")): h for h in hubs.values() if h.get("wtt_id") or h.get("draw")}
    ranks = {}
    for g in ("men", "women"):
        for p in (R or {}).get(g, []):
            ranks[p.get("ittf_id")] = p
    urls = {pid: f"/players/{p['slug']}.html" for pid, p in profiles.items() if not pid.startswith("slug:")}
    os.makedirs(os.path.join(ROOT, "players"), exist_ok=True)
    for old in glob.glob(os.path.join(ROOT, "players", "*.html")):
        os.remove(old)
    out_urls = []

    def who(pid):
        n = db.name(pid, profiles)
        f = components.flag(db.org(pid) or (profiles.get(pid) or {}).get("nat"))
        return f'{f}<a href="{urls[pid]}">{e(n)}</a>' if pid in urls else f'{f}{e(n)}'

    def ev_link(eid):
        continental_matches()
        ev = db.events.get(eid) or CONT_EVENTS.get(eid) or {}
        nm = clean_event(ev.get("name") or f"Event {eid}")
        h = hub_by_wtt.get(eid)
        return f'<a href="/events/{h["id"]}.html">{e(nm)}</a>' if h else e(nm)

    # Club squads this season (data/clubs/squads): player -> the teams they are registered with, and each competition's matches
    import build_clubs, club_pages, people
    squad_of, comp_matches = {}, {}
    for lg in build_clubs.LEAGUES:
        for cid, tag, title in lg["comps"]:
            sq, comp = build_clubs.load_squads(cid) or {}, build_clubs.load(cid) or {}
            comp_matches[cid] = comp.get("matches") or []
            for t in sq.get("teams", []):
                for pl in t.get("players", []):
                    squad_of.setdefault(people.key(pl["name"]), []).append((lg, tag, t["team"], cid, pl.get("nat")))

    # Singles played between named players in club leagues, from the clubs' own data: the Korea Pro League (every match is singles)
    # and any competition with a data/clubs/singles file (the China Super League)
    pid_by_key = {}
    for pid_, p_ in profiles.items():
        pid_by_key.setdefault(people.key(p_["name"]), []).append(pid_)
    kttp_by_pid = {}
    lg_of = {cid: lg for lg in build_clubs.LEAGUES for cid, _, _ in lg["comps"]}
    feeds = []
    for cid in ("kttp-men", "kttp-women"):
        feeds.append((cid, [m for m in (build_clubs.load(cid) or {}).get("matches") or [] if m.get("singles") and m.get("score") is not None and m.get("status") == "finished"],
                      "/clubs/kttp.html", lambda m: m.get("round") or ""))
    for cid in lg_of:
        sg = build_clubs.load_singles(cid)
        if sg and cid not in ("kttp-men", "kttp-women"):
            feeds.append((cid, sg["matches"], f'/clubs/{lg_of[cid]["slug"]}.html', lambda m: ""))
    for cid, matches_, url_, sub_ in feeds:
        for m in matches_:
            names_ = (m["home"], m["away"])
            ids_ = [(pid_by_key.get(people.key(n)) or [None, None]) for n in names_]
            ids_ = [x[0] if len(x) == 1 else None for x in ids_]
            sc = m["score"]
            for sd in (0, 1):
                if ids_[sd]:
                    kttp_by_pid.setdefault(ids_[sd], []).append({
                        "league": lg_of[cid]["name"],
                        "tie": {"d": m["when"], "url": url_, "home": names_[0], "away": names_[1], "s": sc, "sub": sub_(m)},
                        "r": {"k": "S", "s": sc, "g": ",".join(m.get("games") or []), "w": 0 if sc[0] > sc[1] else 1},
                        "side": sd, "opp": [names_[1 - sd]], "opp_ids": [ids_[1 - sd]], "partner": []})

    # National championships and other events WTT doesn't run (data/event-results, tools/event_results.py): every match
    # with a named player, for the Results tab (Tom, 22 December 2026)
    nat_by_pid = {}
    for f_ in sorted(glob.glob(os.path.join(ROOT, "data", "event-results", "*.json"))):
        hid_ = os.path.basename(f_)[:-5]
        h_ = hubs.get(hid_) or {}
        d_ = load(f_, {})
        hname_ = h_.get("name") or hid_.replace("-", " ").title()
        items_ = []
        for m in d_.get("singles") or []:
            items_.append((m, f'{m.get("event", "")}, {m.get("round") or m.get("stage") or ""}'.strip(", "), None))
        for t in d_.get("ties") or []:
            stage_ = t.get("stage") or (f'group round {t["round"]}' if t.get("round") else "group stage")
            tie_ = f'{t["sides"][0]} {t["score"][0]}-{t["score"][1]} {t["sides"][1]}' if t.get("score") else None
            for r in t.get("rubbers") or []:
                items_.append((dict(r, date=t.get("date"), when=t.get("when")), f'{t.get("event", "")}, {stage_}', tie_))
        for m in d_.get("loose") or []:
            items_.append((m, m.get("event", ""), None))
        for m, what_, tie_ in items_:
            sc_ = m.get("score")
            if not sc_ or len(m.get("sides") or []) != 2 or sc_[0] == sc_[1]:
                continue
            for sd in (0, 1):
                for nm in str(m["sides"][sd]).split(" / "):
                    hit = pid_by_key.get(people.key(nm.strip())) or []
                    if len(hit) != 1:
                        continue
                    partner = [x.strip() for x in str(m["sides"][sd]).split(" / ") if x.strip() != nm.strip()]
                    nat_by_pid.setdefault(hit[0], []).append({
                        "d": m.get("when") or m.get("date") or "", "hub": hid_, "hname": hname_, "what": what_, "tie": tie_,
                        "opp": [x.strip() for x in str(m["sides"][1 - sd]).split(" / ")], "partner": partner,
                        "won": sc_[sd] > sc_[1 - sd], "s": (sc_[sd], sc_[1 - sd]),
                        "games": ", ".join(f"{g[sd]}-{g[1 - sd]}" for g in m.get("games") or [] if len(g) == 2),
                        "singles": "/" not in str(m["sides"][0])})

    # Individual club statistics, worked out from each competition's singles results
    cstats = {}
    for lg in build_clubs.LEAGUES:
        for cid, tag, title in lg["comps"]:
            st = build_clubs.load_stats(cid)
            for row in (st or {}).get("players", []):
                cstats.setdefault(people.key(row["name"]), []).append((lg, tag, st, row, len(st["players"])))

    # Next tournament match: published draws with a time and no score yet
    now_utc = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M")
    next_by_pid = {}
    for f in glob.glob(os.path.join(ROOT, "data", "draws", "*.json")):
        d_ = load(f, {})
        evname = d_.get("event")
        evname = clean_event(evname.get("name", "") if isinstance(evname, dict) else str(evname or ""))
        eid_ = os.path.basename(f)[:-5]
        for ev_ in (d_.get("events") or {}).values():
            for rd_ in ev_.get("rounds", []):
                for m in rd_.get("matches", []):
                    w_ = m.get("when") or ""
                    pl_ = m.get("players") or []
                    if m.get("score") or not w_ or w_[:16] < now_utc or len(pl_) != 2:
                        continue
                    for i, x in enumerate(pl_):
                        hit = pid_by_key.get(people.key((x or {}).get("name"))) or []
                        if len(hit) == 1:
                            o = pl_[1 - i] or {}
                            next_by_pid.setdefault(hit[0], []).append({"when": w_, "event": evname, "eid": eid_, "what": f'{ev_.get("name", "")}, {rd_.get("round", "")}'.strip(", "),
                                                                       "v": o.get("name") or "TBC", "vnat": o.get("nat")})

    # Defensive styles researched for The Chop (data/chop/players.json): label, the sources' own description, a link
    CHOP_STYLE = {"chopper": "Classical chopper", "modern": "Modern defender", "allround": "Defensive all-rounder"}
    chop_by_pid = {str(c.get("ittf_id")): c for c in load(os.path.join(ROOT, "data", "chop", "players.json"), []) if c.get("ittf_id")}

    # Videos from World Table Tennis's YouTube channel (tools/player_videos.py and The Chop's archive), newest first
    vids_by_name = {}
    seen_v = set()
    for v in load(os.path.join(ROOT, "data", "videos", "players.json"), []) + load(os.path.join(ROOT, "data", "chop", "videos.json"), []):
        if v["id"] in seen_v:
            continue
        seen_v.add(v["id"])
        for n in v.get("players", []):
            vids_by_name.setdefault(n, []).append(v)
    for v_ in vids_by_name.values():
        v_.sort(key=lambda v: v["date"], reverse=True)

    import build_equipment   # blades and rubbers on profiles link to the equipment hub
    EQ_MATCH = build_equipment.matcher(build_equipment.load_products())

    for pid, p in profiles.items():
        ms = sorted(db.by_player.get(pid, []) + [m for m in continental_matches().get(pid, []) if not m.get("wo")],
                    key=lambda m: m.get("d") or "", reverse=True)

        def side_of(m):
            return 0 if pid in m["p"][0] else 1

        def won(m):
            return m.get("w") == side_of(m)

        singles = [m for m in ms if m["k"][1] in "S" and not m.get("wo")]
        team_s = [m for m in ms if m["k"][1] == "T" and len(m["p"][0]) == 1 and not m.get("wo")]
        doubles = [m for m in ms if m["k"][1] == "D" and not m.get("wo")]
        rk = ranks.get(pid)
        w = wtt.get(pid, {})
        born = p.get("born") or (lambda d: f"{d[6:10]}-{d[0:2]}-{d[3:5]}" if d and len(d) >= 10 else None)(w.get("dob"))
        hand = p.get("hand") or (w.get("hand") or "").replace(" Hand", "") or None
        grip = p.get("grip")   # WTT's grip field is unreliable (it lists Dang Qiu as penhold), so only researched values
        ms_stat = next((s for s in w.get("stats", []) if s.get("SubeventCode") in ("MS", "WS")), {})
        best = None
        if ms_stat.get("best_rank"):
            try:
                best = f'No. {ms_stat["best_rank"]} ({dt.date(int(ms_stat["best_rank_year"]), int(ms_stat["best_rank_month"]), 1):%B %Y})'
            except Exception:
                best = f'No. {ms_stat["best_rank"]}'
        # Career high: from Eleven's weekly ranking history (WTT's own "best rank" field is unreliable)
        career_high = None
        hist_ranks = [(wk, row[1]) for wk, gs in sorted(hist.get("weeks", {}).items()) for g in gs.values() for row in g if row[0] == pid]
        if hist_ranks and len(hist_ranks) >= 8:
            r_best = min(r for _, r in hist_ranks)
            first = next(wk for wk, r in hist_ranks if r == r_best)
            career_high = f"No. {r_best} ({dt.date.fromisoformat(first):%B %Y}, since records began)"
        now = [c for c in p.get("clubs") or [] if c.get("current")]
        club_txt = "; ".join(c["club"] + (f' ({c["league"]})' if c.get("league") else "") for c in now) or None
        teams_ = [t for t in squad_of.get(people.key(p["name"]), []) if not t[4] or not p.get("nat") or t[4] == p["nat"]]
        if not club_txt and teams_:   # no researched club: the squads the player is registered with this season
            seen_t = []
            for lg_, tag_, team_, cid_, _ in teams_:
                if team_ not in [x[0] for x in seen_t]:
                    seen_t.append((team_, lg_["name"]))
            club_txt = "; ".join(f"{t} ({l})" for t, l in seen_t[:3])
            now = seen_t
        club_html = None
        if club_txt:
            if p.get("clubs") and any(c.get("current") for c in p["clubs"]):
                club_html = "; ".join(club_pages.link(c["club"]) + (f' ({e(c["league"])})' if c.get("league") else "") for c in p["clubs"] if c.get("current"))
            else:
                club_html = "; ".join(f"{club_pages.link(t)} ({e(l)})" for t, l in now[:3])

        # ---- header
        mv = ""
        if rk and rk.get("prev"):
            d = rk["prev"] - rk["rank"]
            mv = f' <span class="mv {"up" if d > 0 else "down"}">{"▲" + str(d) if d > 0 else "▼" + str(-d)}</span>' if d else ""   # no change: nothing
        import doubles as doubles_mod
        dbl = (DBL.get(pid) or {}).get("pairs", [])
        dbl_txt = "; ".join(f'No. {pr["rank"]} in {dict(doubles_mod.EVENTS)[key_].lower()} with '
                            + " / ".join(x["name"] for x in pr["players"] if x.get("ittf_id") != pid)
                            for key_, pr in sorted(dbl, key=lambda t: t[1]["rank"])) or None
        facts = [("World ranking", f'No. {rk["rank"]}, {rk["points"]:,} points' if rk else ("Unranked in singles" if dbl else "Not in the world rankings")),
                 ("Doubles ranking", dbl_txt),
                 ("Career high", career_high), ("Age", f'{age(born)} (born {long_date(born)})' if born else (f'Born {p["born_year"]}' if p.get("born_year") else None)),
                 ("Birthplace", p.get("birthplace")), ("Height", f'{p["height_cm"]} cm' if p.get("height_cm") else None),
                 ("Plays", ", ".join(x for x in (f"{hand}-handed" if hand else None, grip) if x) or None),
                 ("Style", p.get("style")), ("Coach", p.get("coach")),
                 ("Clubs" if len(now) > 1 else "Club", club_txt)]
        dl = "".join(f"<dt>{k}</dt><dd>{club_html if k in ('Club', 'Clubs') and club_html else e(v)}</dd>" for k, v in facts if v)
        gl = {"M": "Men", "W": "Women"}.get(p.get("gender"))
        head = f'''<header class="pl-head">{player_card(p, rk["rank"] if rk else None)}
<div class="pl-id"><p class="small-label">{f"{gl} · " if gl else ""}{components.flag(p.get("nat"))} {e(p.get("nat") or "")}</p>
<h1>{e(p["name"])}</h1>
<p class="pl-rank">{f'World No. {rk["rank"]}{mv}' if rk else (best_dbl(dbl) or "Not in the world rankings")}</p></div>
<dl class="pl-facts">{dl}</dl></header>'''

        # ---- season by season (singles, with team-event singles counted separately)
        years = sorted({(m.get("d") or "")[:4] for m in ms if m.get("d")}, reverse=True)
        rows, chart = [], []
        for y in years:
            s = [m for m in singles if (m.get("d") or "")[:4] == y]
            d_ = [m for m in doubles if (m.get("d") or "")[:4] == y]
            if not s and not d_:
                continue
            sw = sum(won(m) for m in s)
            dw = sum(won(m) for m in d_)
            titles = sum(1 for m in s if m["r"] == "FNL" and won(m))
            finals = sum(1 for m in s if m["r"] == "FNL")
            pct = round(100 * sw / len(s)) if s else None
            rows.append(f'<tr><th scope="row">{y}</th><td>{len(s)}</td><td>{sw}-{len(s) - sw}</td><td><b>{f"{pct}%" if pct is not None else "–"}</b></td>'
                        f'<td>{titles}</td><td>{finals}</td><td>{f"{dw}-{len(d_) - dw}" if d_ else "–"}</td></tr>')
            if pct is not None:
                chart.append((y, pct, len(s)))
        # youth events by year and age group (U17, U19, U21), kept apart from the senior rows
        yall = [m for m in youth_matches().get(pid, []) if not m.get("wo")]
        yrows = []
        for y in sorted({(m.get("d") or "")[:4] for m in yall if m.get("d")}, reverse=True):
            for ag in sorted({m.get("a") or "Youth" for m in yall if (m.get("d") or "")[:4] == y}, key=lambda a: a, reverse=True):
                grp = [m for m in yall if (m.get("d") or "")[:4] == y and (m.get("a") or "Youth") == ag]
                s = [m for m in grp if len(m["p"][0]) == 1 and m["k"][1:2] != "T"]
                d_ = [m for m in grp if len(m["p"][0]) == 2]
                if not s and not d_:
                    continue
                sw, dw = sum(won(m) for m in s), sum(won(m) for m in d_)
                fin = [m for m in s if m["r"] == "FNL"]
                pct = round(100 * sw / len(s)) if s else None
                yrows.append(f'<tr><th scope="row">{y}</th><td>{e(ag)}</td><td>{len(s)}</td><td>{f"{sw}-{len(s) - sw}" if s else "–"}</td><td><b>{f"{pct}%" if pct is not None else "–"}</b></td>'
                             f'<td>{sum(won(m) for m in fin)}</td><td>{len(fin)}</td><td>{f"{dw}-{len(d_) - dw}" if d_ else "–"}</td></tr>')
        ytable = (f'<h3 class="pl-sub">Youth events</h3><div class="table-scroll"><table class="pl-table"><thead><tr><th scope="col">Year</th><th scope="col">Age group</th><th scope="col">Singles</th>'
                  f'<th scope="col">Won-lost</th><th scope="col">Win %</th><th scope="col">Titles</th><th scope="col">Finals</th><th scope="col">Doubles</th></tr></thead><tbody>{"".join(yrows)}</tbody></table></div>'
                  f'<p class="small">WTT Youth and ITTF junior events since 2025 (under-17, under-19 and under-21), main draw and qualifying, walkovers left out. Counted separately from the senior record.</p>') if yrows else ""
        bars = "".join(f'<div class="pl-bar"><span class="pl-bar-y">{y}</span><span class="pl-bar-t"><span class="pl-bar-f" style="width:{pc}%"></span></span>'
                       f'<span class="pl-bar-v">{pc}%<small> of {n}</small></span></div>' for y, pc, n in sorted(chart))
        senior = (f'<div class="pl-bars" aria-label="Singles win percentage by year">{bars}</div>'
                  f'<div class="table-scroll"><table class="pl-table"><thead><tr><th scope="col">Year</th><th scope="col">Singles</th><th scope="col">Won-lost</th><th scope="col">Win %</th>'
                  f'<th scope="col">Titles</th><th scope="col">Finals</th><th scope="col">Doubles</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
                  f'<p class="small">WTT events and continental championships and cups from {min(years) if years else ""}, main draw and qualifying, walkovers left out. Team-event matches are listed under recent matches but not counted here.</p>') if rows else ""
        season = (f'<section class="hub-sec" id="seasons"><h2 class="section-title">Season by season</h2>'
                  + (f'<h3 class="pl-sub">Senior events</h3>' if senior and ytable else "") + senior + ytable + '</section>') if (senior or ytable) else ""

        # ---- recent matches
        def mrow(m):
            sd = side_of(m)
            opp = m["p"][1 - sd]
            partner = [x for x in m["p"][sd] if x != pid]
            res = "W" if won(m) else "L"
            sc = "w/o" if m.get("wo") else (f'{m["s"][sd]}-{m["s"][1 - sd]}' if m.get("s") else "")
            games = ""
            if m.get("g"):
                gs = [g.split("-") for g in m["g"].split(",")]
                games = ", ".join(f"{a}-{b}" if sd == 0 else f"{b}-{a}" for a, b in gs if a and b)
            when = (m.get("d") or "")[:10]
            what = KINDS.get(m["k"], m["k"]) + (", " + round_name(m["r"]) if m.get("r") else "")
            if m.get("a"):
                what = f'{m["a"]} {what}'
            with_ = f' <span class="pl-with">with {" / ".join(who(x) for x in partner)}</span>' if partner else ""
            return (f'<tr class="{"pl-w" if res == "W" else "pl-l"}"><td class="pl-date">{e(short_date(when)) if when else ""}</td>'
                    f'<td>{ev_link(m["e"])}<span class="pl-sub">{e(what)}</span></td>'
                    f'<td>{" / ".join(who(x) for x in opp)}{with_}</td><td class="pl-res"><b>{res}</b> {e(sc)}<span class="pl-sub">{e(games)}</span></td></tr>')
        def mtable(rows_):
            return (f'<div class="table-scroll"><table class="pl-table pl-matches"><thead><tr><th scope="col">Date</th><th scope="col">Event</th>'
                    f'<th scope="col">Opponent</th><th scope="col">Result</th></tr></thead><tbody>{"".join(mrow(m) for m in rows_)}</tbody></table></div>')
        allm = ms
        recent = allm[:20]
        recent_sec = (f'<section class="hub-sec" id="recent"><h2 class="section-title">Recent matches</h2>{mtable(recent)}'
                      f'<p class="small">Official results from World Table Tennis, plus continental championships and cups (ITTF and ETTU) since 2022. Times are UK dates.</p></section>') if recent else ""
        latest_sec = (f'<section class="hub-sec"><h2 class="section-title">Latest results</h2>{mtable(allm[:5])}{entity.tab_link("results", "All results")}</section>') if allm else ""
        # ---- season highlights: the four best singles events of the season (the previous one until March), furthest round
        # first, then the bigger event, then the latest; shown only with a quarter-final or better. Same rule as the match preview.
        today_ = dt.date.today()
        hy = str(today_.year if today_.month >= 3 else today_.year - 1)
        DEPTH = {"FNL": 1, "SFNL": 2, "QFNL": 3, "8FNL": 4, "R32": 5, "R64": 6}
        def tier(n):
            n = n.lower()
            for i, k in enumerate((("smash", "olympic", "world championships", "wtt finals", "world cup"), ("champions",), ("star contender",), ("contender",))):
                if any(x in n for x in k):
                    return i
            return 4
        by_ev = {}
        for m in singles:
            if (m.get("d") or "")[:4] == hy:
                by_ev.setdefault(m["e"], []).append(m)
        hl = []
        for eid, evm in by_ev.items():
            evm.sort(key=lambda m: (m.get("d") or "", -DEPTH.get(m.get("r"), 9)))
            last = evm[-1]
            d_ = 0 if last.get("r") == "FNL" and won(last) else DEPTH.get(last.get("r"), 7)
            nm = clean_event(((db.events.get(eid) or CONT_EVENTS.get(eid) or {}).get("name")) or "")
            if nm and "team" not in nm.lower():
                hl.append((d_, tier(nm), -int((last.get("d") or "0")[:10].replace("-", "") or 0), eid, last))
        hl.sort(key=lambda x: x[:3])
        hl = hl[:4]
        HL = {0: "Won", 1: "Runner-up", 2: "Semi-final", 3: "Quarter-final"}
        hl_sec = (f'<section class="hub-sec" id="highlights"><h2 class="section-title">{hy} highlights</h2><ul class="pl-hl">'
                  + "".join(f'<li><b class="{"w" if x[0] == 0 else ""}">{e(HL.get(x[0]) or round_name(x[4]["r"]).capitalize())}</b><span>{ev_link(x[3])}</span>'
                            f'<span>{dt.date.fromisoformat(x[4]["d"][:10]):%b}</span></li>' for x in hl)
                  + '</ul></section>') if hl and hl[0][0] <= 3 else ""

        # ---- youth events (tools/youth_sync.py: U17 and older), kept apart from the senior record
        yms = youth_matches().get(pid, [])[:15]
        youth_sec = (f'<section class="hub-sec" id="youth"><h2 class="section-title">Youth events</h2>{mtable(yms)}'
                     f'<p class="small">Under-17, under-19 and under-21 matches at WTT Youth and junior events since 2025, from World Table Tennis. '
                     f'Youth events can carry world ranking points; they are not counted in the senior records above.</p></section>') if yms else ""

        # ---- club matches, from the leagues' own results
        club = sorted(db.club_by_player.get(pid, []) + kttp_by_pid.get(pid, []), key=lambda c: c["tie"].get("d") or "", reverse=True)
        league_sec = ""
        if club:
            def crow(c):
                t, r, sd = c["tie"], c["r"], c["side"]
                won_ = r["w"] == sd
                gs = [g.split("-") for g in (r.get("g") or "").split(",") if "-" in g]
                games = ", ".join(f"{a}-{b}" if sd == 0 else f"{b}-{a}" for a, b in gs)
                mine, theirs = (t["home"], t["away"]) if sd == 0 else (t["away"], t["home"])
                opp = " / ".join(who(oid) if oid else e(_title(on)) for on, oid in zip(c["opp"], c["opp_ids"]))
                with_ = f' <span class="pl-with">with {" / ".join(e(_title(x)) for x in c["partner"])}</span>' if c["partner"] else ""
                tie_sc = f'{t["s"][sd]}-{t["s"][1 - sd]}'
                return (f'<tr class="{"pl-w" if won_ else "pl-l"}"><td class="pl-date">{e(short_date(t["d"])) if t.get("d") else ""}</td>'
                        f'<td><a href="{e(t["url"])}" rel="noopener">{e(c["league"])}</a><span class="pl-sub">{e(t["sub"]) if "sub" in t else f"{e(mine)} {e(tie_sc)} {e(theirs)}"}</span></td>'
                        f'<td>{opp}{with_}</td><td class="pl-res"><b>{"W" if won_ else "L"}</b> {r["s"][sd]}-{r["s"][1 - sd]}<span class="pl-sub">{e(games)}</span></td></tr>')
            recs = {}
            for c in club:
                if c["r"]["k"] != "S":
                    continue
                recs.setdefault(c["league"], [0, 0])[0 if c["r"]["w"] == c["side"] else 1] += 1
            rec_txt = "; ".join(f"{lg}: {w}-{l} in singles" for lg, (w, l) in recs.items())
            league_sec = (f'<section class="hub-sec" id="club-matches"><h2 class="section-title">Club matches</h2>'
                        f'<p class="small">{e(rec_txt)}, all seasons on record.</p><div class="table-scroll"><table class="pl-table pl-matches"><thead><tr>'
                        f'<th scope="col">Date</th><th scope="col">League</th><th scope="col">Opponent</th><th scope="col">Result</th></tr></thead><tbody>{"".join(crow(c) for c in club[:20])}</tbody></table></div>'
                        f'<p class="small">Official results from the leagues: {e(" and ".join(sorted({c["league"].replace("Bundesliga", "the Tischtennis Bundesliga").replace("T.League", "the T.League").replace("Korea Pro League", "the Korea Pro League") for c in club})))}.</p></section>')

        # ---- the player's clubs this season: team results and fixtures from the Clubs pages' data (who played is not recorded there)
        team_sec, club_next = "", None
        if teams_:
            now_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M")
            since_iso = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=120)).strftime("%Y-%m-%dT%H:%M")
            res, fix, seen_m = [], [], set()
            for lg_, tag_, team_, cid_, _ in teams_:
                for m in comp_matches.get(cid_, []):
                    if team_ not in (m.get("home"), m.get("away")) or not m.get("when") or (cid_, m["when"], m["home"]) in seen_m:
                        continue
                    seen_m.add((cid_, m["when"], m["home"]))
                    row = (m["when"], lg_, tag_, team_, m)
                    if m.get("score") is not None and m.get("status") != "live":
                        res.append(row)
                    elif m["when"] >= now_iso[:10]:
                        fix.append(row)
            res.sort(key=lambda r: r[0], reverse=True)
            fix.sort(key=lambda r: r[0])
            club_next = fix[0] if fix else None

            def trow(r):
                when, lg_, tag_, team_, m = r
                home = m["home"] == team_
                sc = m.get("score")
                if sc is not None:
                    mine, theirs = (sc[0], sc[1]) if home else (sc[1], sc[0])
                    out_ = "W" if mine > theirs else ("L" if mine < theirs else "D")
                    res_td = f'<td class="pl-res"><b>{out_}</b> {mine}-{theirs}</td>'
                    cls_ = "pl-w" if out_ == "W" else "pl-l"
                else:
                    res_td, cls_ = f'<td class="pl-res"><span class="pl-sub">{e(build_clubs.uk(when).strftime("%H:%M")) if not m.get("date_only") else ""}</span></td>', ""
                opp = m["away"] if home else m["home"]
                return (f'<tr class="{cls_}"><td class="pl-date">{e(short_date(when))}</td>'
                        f'<td><a href="/clubs/{lg_["slug"]}.html">{e(lg_["name"])}</a><span class="pl-sub">{e(", ".join(x for x in (tag_ if tag_ != "Mixed" else None, m.get("round")) if x))}</span></td>'
                        f'<td>{club_pages.link(team_)} <span class="pl-sub">{"v" if home else "at"} {club_pages.link(opp)}</span></td>{res_td}</tr>')
            rows_ = [trow(r) for r in fix[:3][::-1]] + [trow(r) for r in res[:8]]
            if rows_:
                team_sec = (f'<section class="hub-sec" id="club-team"><h2 class="section-title">Club fixtures and results</h2>'
                            f'<div class="table-scroll"><table class="pl-table pl-matches"><thead><tr><th scope="col">Date</th><th scope="col">Competition</th>'
                            f'<th scope="col">Match</th><th scope="col">Result</th></tr></thead><tbody>{"".join(rows_)}</tbody></table></div>'
                            f'<p class="small">Team results for the clubs {e(p["name"])} is registered with this season, from the leagues and the ETTU. '
                            f'They show how the team did, whether or not {e(p["name"])} played.</p></section>')

        # ---- at a glance: form, next match, how they play
        form_ms = sorted([m for m in singles + team_s if m.get("d")], key=lambda m: m["d"], reverse=True)[:10]

        def form_li(m):
            sd = side_of(m)
            w_ = won(m)
            opp_ = " / ".join(db.name(x, profiles) for x in m["p"][1 - sd])
            sc_ = f'{m["s"][sd]}-{m["s"][1 - sd]}' if m.get("s") else ""
            evn = clean_event((db.events.get(m["e"]) or {}).get("name") or "")
            tip = f'{"Won" if w_ else "Lost"} {sc_} v {opp_}, {evn}, {short_date(m["d"])}'
            return f'<li class="pl-f {"w" if w_ else "l"}" title="{e(tip)}"><span class="sr-only">{e(tip)}</span><b aria-hidden="true">{"W" if w_ else "L"}</b></li>'
        form_html = ""
        if form_ms:
            fw = sum(won(m) for m in form_ms)
            form_html = (f'<div class="pl-gl-item"><h3>Form</h3><ol class="pl-form" aria-label="Last {len(form_ms)} singles, newest first">{"".join(form_li(m) for m in form_ms)}</ol>'
                         f'<p class="pl-gl-sub">{fw} won from the last {len(form_ms)} singles, newest first</p></div>')
        nx = sorted(next_by_pid.get(pid, []), key=lambda x: x["when"])
        next_html = ""
        if nx:
            x = nx[0]
            h_ = hub_by_wtt.get(x["eid"])
            evl = f'<a href="/events/{h_["id"]}.html">{e(x["event"])}</a>' if h_ else e(x["event"])
            next_html = (f'<div class="pl-gl-item"><h3>Next match</h3><p class="pl-gl-big">v {components.flag(x.get("vnat"))}{e(x["v"])}</p>'
                         f'<p class="pl-gl-sub">{evl}, {e(x["what"])} · <time datetime="{e(x["when"])}" data-lt="dhm">{e(build_clubs.uk(x["when"]).strftime("%a %-d %b, %H:%M"))}</time></p></div>')
        elif club_next:
            when, lg_, tag_, team_, m = club_next
            opp = m["away"] if m["home"] == team_ else m["home"]
            next_html = (f'<div class="pl-gl-item"><h3>Next club match</h3><p class="pl-gl-big">{e(team_)} {"v" if m["home"] == team_ else "at"} {e(opp)}</p>'
                         f'<p class="pl-gl-sub"><a href="/clubs/{lg_["slug"]}.html">{e(lg_["name"])}</a> · {e(short_date(when))}</p></div>')
        wg = (w.get("grip") or "").strip().lower().replace(" ", "")
        grip_ = grip or ("Shakehand" if wg.startswith("shake") else None)   # WTT's penhold entries are unreliable; shakehand only
        ch_ = chop_by_pid.get(str(pid))
        style_ = CHOP_STYLE.get((ch_ or {}).get("style")) or p.get("style")
        chips = [x for x in (f"{hand}-handed" if hand else None, f"{grip_} grip" if grip_ else None, style_) if x]
        play_html = ""
        if chips:
            quote = ""
            if ch_ and ch_.get("wording"):
                wd = ch_["wording"][0]
                quote = f'<p class="pl-gl-q">“{e(wd["text"])}”<span>{e(wd.get("source", ""))}</span></p>'
            chop_lk = (f'<p class="pl-gl-sub"><a href="https://defensive.eleventabletennis.com/defender/{slugify(ch_["name"])}.html">Full profile on The Chop</a>, Eleven\'s site for defensive players</p>'
                       if ch_ and ch_.get("status", "approved") == "approved" else "")
            play_html = (f'<div class="pl-gl-item"><h3>How they play</h3><ul class="pl-chips">{"".join(f"<li>{e(c)}</li>" for c in chips)}</ul>{quote}{chop_lk}</div>')
        glance_sec = (f'<section class="hub-sec pl-glance" aria-label="At a glance">{form_html}{next_html}{play_html}</section>'
                      if (form_html or next_html or play_html) else "")

        # ---- videos: World Table Tennis's YouTube uploads that name the player, click to play
        vids = vids_by_name.get(p["name"], [])

        def vcard(v):
            return (f'<li class="pl-vid"><button type="button" class="yt" data-yt="{e(v["id"])}" aria-label="Play video: {e(v["title"])}">'
                    f'<img src="https://i.ytimg.com/vi/{e(v["id"])}/hqdefault.jpg" alt="" loading="lazy" width="480" height="360"><span class="yt-play" aria-hidden="true"></span></button>'
                    f'<p class="pl-vid-t">{e(v["title"])}</p><p class="pl-gl-sub">{e(dt.date.fromisoformat(v["date"][:10]).strftime("%b %Y") if v.get("approx") else short_date(v["date"]))} · {e(v.get("channel", "YouTube"))}</p></li>')
        vid_note = '<p class="small">From World Table Tennis\'s YouTube channel, newest first. Videos play from YouTube when selected.</p>'
        vid_tab = f'<ul class="pl-vids">{"".join(vcard(v) for v in vids[:24])}</ul>{vid_note}' if vids else ""
        vid_over = (f'<section class="hub-sec"><h2 class="section-title">Latest videos</h2><ul class="pl-vids">{"".join(vcard(v) for v in vids[:3])}</ul>'
                    f'{entity.tab_link("videos", f"All {min(len(vids), 24)} videos") if len(vids) > 3 else ""}</section>') if vids else ""

        # ---- honours: championship medals (researched) and titles (from the database), the Grand Smashes on their own
        medal = {"Gold": "g", "Silver": "s", "Bronze": "b", "Winner": "g", "Runner-up": "s", "Semi-final": "b"}
        groups, seen_h = {}, set()

        def add(cat, year, label, result, link=None):
            key = (cat, year, label.lower())
            if key in seen_h:
                return
            seen_h.add(key)
            groups.setdefault(cat, []).append((year, label, result, link))
        for h in p.get("honours") or []:
            comp, _, disc = h["event"].partition(", ")
            cat = category(comp)
            label = (comp + " " if cat in ("Grand Smash", "Continental and multi-sport", "Other") else "") + (disc or "")
            add(cat, h["year"], label.strip() or ("Team" if cat == "World Team Championships" else comp), h["result"])
        for m in ms:
            if m["r"] != "FNL" or not won(m) or m["k"][1] not in "SD":
                continue
            nm = clean_event((db.events.get(m["e"]) or {}).get("name") or "")
            cat = category(nm)
            # A rubber won in a team final is not a title: team medals come from the researched honours
            if cat == "World Team Championships" or re.search(r"\bteam", nm, re.I):
                continue
            yr = int((m.get("d") or "0000")[:4])
            disc = KINDS.get(m["k"], "").split(" ", 1)[1] if " " in KINDS.get(m["k"], "") else ""
            if cat in ("Grand Smash",):
                label = smash_name(nm) + " " + disc
            elif cat == "WTT tour":
                label = re.sub(r"\s*\d{4}$", "", nm) + " " + disc
            else:
                label = disc
            add(cat, yr, label.strip(), "Gold", ev_link(m["e"]))

        def hli(x, cat):
            year, label, result, link = x
            res = result
            if cat in ("Grand Smash", "WTT Finals", "WTT tour"):
                res = {"Gold": "Winner", "Silver": "Runner-up", "Bronze": "Semi-final"}.get(result, result)
            lab = e(label[:1].upper() + label[1:])
            if link:
                lab = f'{lab} <span class="pl-sub">{link}</span>'
            return f'<li><span class="md md-{medal.get(res, "x")}">{e(res)}</span> <b>{year}</b> {lab}</li>'
        cats = [c for c in CATEGORIES if c in groups]
        hon_html = "".join(f'<div class="pl-tgroup"><h3>{e(c)} <span>{len(groups[c])}</span></h3><ul>{"".join(hli(x, c) for x in sorted(groups[c], key=lambda x: -x[0]))}</ul></div>' for c in cats)

        # ---- performance timeline (singles), like a tennis player's Grand Slam table
        rows_t, yrs = {}, set()
        for m in singles:
            nm = clean_event((db.events.get(m["e"]) or {}).get("name") or "")
            row = timeline_row(nm)
            if not row:
                continue
            yr = int((m.get("d") or "0000")[:4])
            yrs.add(yr)
            cur = rows_t.setdefault(row, {}).get(yr)
            res = "W" if m["r"] == "FNL" and won(m) else ROUND_SHORT.get(m["r"], "Q" if m["r"].startswith("RND") else "Grp" if m["r"][:2] in ("GP", "RR") else m["r"])
            if cur is None or ROUND_RANK.get(res, 0) > ROUND_RANK.get(cur, 0):
                rows_t[row][yr] = res
        # World Team Championships: the team's finish, from the rubbers the player played (medals below add W, F and SF)
        for m in team_s:
            nm = clean_event((db.events.get(m["e"]) or {}).get("name") or "")
            if timeline_row(nm) != "World Team Championships":
                continue
            yr = int((m.get("d") or "0000")[:4])
            res = "F" if m["r"] == "FNL" else ROUND_SHORT.get(m["r"], "Grp" if m["r"][:2] in ("GP", "RR") else None)
            if not res:
                continue
            yrs.add(yr)
            cur = rows_t.setdefault("World Team Championships", {}).get(yr)
            if cur is None or ROUND_RANK.get(res, 0) > ROUND_RANK.get(cur, 0):
                rows_t["World Team Championships"][yr] = res
        for h in p.get("honours") or []:
            comp, _, disc = h["event"].partition(", ")
            if disc and disc.lower() != "singles" and "Team Championships" not in comp:
                continue
            row = timeline_row(comp)
            if not row:
                continue
            res = {"Gold": "W", "Silver": "F", "Bronze": "SF"}.get(h["result"])
            if res and (h["year"] not in rows_t.get(row, {}) or ROUND_RANK.get(res, 0) > ROUND_RANK.get(rows_t[row][h["year"]], 0)):
                rows_t.setdefault(row, {})[h["year"]] = res
                yrs.add(h["year"])
        timeline = ""
        if rows_t:
            ylist = list(range(max(min(yrs), dt.date.today().year - 6), dt.date.today().year + 1))
            order_rows = [r for r in TIMELINE_ROWS if r in rows_t]
            # which competitions were held in which years: fixed list, or any event of that name in the match database
            covered = {int(v["start"][:4]) for v in db.events.values() if v.get("n") and v.get("start")}
            held = {r: set(ys) for r, ys in HELD_FIXED.items()}
            for v in db.events.values():
                if v.get("n") and v.get("start"):
                    rr = timeline_row(clean_event(v.get("name") or ""))
                    if rr and rr not in HELD_FIXED:
                        held.setdefault(rr, set()).add(int(v["start"][:4]))

            for v in load(os.path.join(ROOT, "data", "schedule.json"), {}).get("events", []):   # events still to come this year
                rr = timeline_row(v.get("name") or "")
                if rr and v.get("start"):
                    held.setdefault(rr, set()).add(int(v["start"][:4]))
            for h in hubs.values():
                rr = timeline_row(h.get("name") or "")
                if rr and h.get("start"):
                    held.setdefault(rr, set()).add(int(h["start"][:4]))

            def cell(r, y):
                v = rows_t[r].get(y)
                if v:
                    return f'<td class="tl-{v.lower()}">{v}</td>'
                if (r in HELD_FIXED or y in covered) and y not in held.get(r, set()) and y <= dt.date.today().year:
                    return '<td class="tl-nh">Not held</td>'
                return '<td class="tl-x">–</td>'
            head_t = "".join(f'<th scope="col">{y}</th>' for y in ylist)
            body_t = ""
            for r in order_rows:
                cells = "".join(cell(r, y) for y in ylist)
                wins = sum(1 for v in rows_t[r].values() if v == "W")
                body_t += f'<tr><th scope="row">{e(r)}</th>{cells}<td class="tl-tot">{wins}</td></tr>'
            timeline = (f'<h3 class="pl-h3">At the majors and Grand Smashes</h3><div class="table-scroll"><table class="pl-tl"><thead><tr><th scope="col"></th>{head_t}<th scope="col">Titles</th></tr></thead>'
                        f'<tbody>{body_t}</tbody></table></div><p class="small">W won, F final, SF semi-final, QF quarter-final, R16 last 16 and so on; Grp group stage, Q qualifying, – did not play or no record, Not held: no event that year. Singles, except the World Team Championships, which show the team\'s finish in years the player played or won a medal. '
                        f'Full results from {min(y for y in yrs if any(y in v for v in rows_t.values()))} from World Table Tennis\'s records; earlier years show medals only.</p>')
        titles_sec = ""
        if hon_html or timeline:
            titles_sec = f'<section class="hub-sec" id="medals"><h2 class="section-title">Honours</h2>{timeline}<div class="pl-tgroups">{hon_html}</div></section>'

        # ---- head to head with the players met most
        h2h = {}
        for m in singles + team_s:
            o = m["p"][1 - side_of(m)][0]
            a = h2h.setdefault(o, [0, 0])
            a[0 if won(m) else 1] += 1
        top = sorted(h2h.items(), key=lambda kv: (-(kv[1][0] + kv[1][1]), -kv[1][0]))[:10]
        h2h_sec = (f'<section class="hub-sec" id="h2h"><h2 class="section-title">Head to head</h2><p class="small">Singles against the players met most often.</p>'
                   f'<ul class="pl-h2h">{"".join(f"<li><span>{who(o)}</span><b>{w_}-{l_}</b></li>" for o, (w_, l_) in top)}</ul></section>') if top else ""

        # ---- ranking history
        pts = []
        for wk, gs in sorted(hist.get("weeks", {}).items()):
            for g in gs.values():
                for row in g:
                    if row[0] == pid:
                        pts.append((wk, row[1]))
        rank_sec = ""
        # one point a month: the ranking in the last week published that month
        by_month = {}
        for wk, r in pts:
            by_month[wk[:7]] = (wk, r)
        mpts = [by_month[k] for k in sorted(by_month)]
        if len(mpts) >= 3:
            W_, H_, L_, R_, T_, B_ = 640, 230, 44, 28, 14, 26
            months_ = [dt.date(int(w[:4]), int(w[5:7]), 1) for w, _ in mpts]
            n_ = len(mpts)
            X = lambda k: L_ + k * (W_ - L_ - R_) / (n_ - 1)
            best_ = min(r for _, r in mpts)
            worst_ = max(r for _, r in mpts)
            step_ = next((t for t in (1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000) if (worst_ - 1) / t <= 5), 1000)
            hi_ = max(step_ + 1, -(-(worst_ - 1) // step_) * step_ + 1) if worst_ > 1 else 2
            Y = lambda r: T_ + (r - 1) / max(1, hi_ - 1) * (H_ - T_ - B_)
            ticks_ = sorted({1} | {v for v in range(step_, hi_ + 1, step_)})
            grid = "".join(f'<line x1="{L_}" x2="{W_ - R_}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="g"/><text x="{L_ - 6}" y="{Y(v) + 4:.1f}" text-anchor="end">{v}</text>' for v in ticks_)
            every = 1 if n_ <= 8 else (2 if n_ <= 16 else (3 if n_ <= 24 else 6))
            xl = "".join(f'<line x1="{X(k):.1f}" x2="{X(k):.1f}" y1="{T_}" y2="{H_ - B_}" class="g v"/><text x="{X(k):.1f}" y="{H_ - 8}" text-anchor="{"end" if X(k) > W_ - 30 else "middle"}">'
                         f'{d:%b}{f" {d.year}" if k == 0 or d.month == 1 else ""}</text>' for k, d in enumerate(months_) if k % every == 0 or k == n_ - 1)
            path = "M" + " L".join(f"{X(k):.1f} {Y(r):.1f}" for k, (_, r) in enumerate(mpts))
            bi = next(k for k, (_, r) in enumerate(mpts) if r == best_)
            bx, by = X(bi), Y(best_)
            lx, ly = X(n_ - 1), Y(mpts[-1][1])
            anchor = "end" if bx > W_ - 110 else ("start" if bx < L_ + 60 else "middle")
            now_label = f'<text x="{lx - 8:.1f}" y="{ly - 9:.1f}" text-anchor="end" class="n">No. {mpts[-1][1]}</text>' if bi != n_ - 1 else ""
            dots = "".join(f'<circle cx="{X(k):.1f}" cy="{Y(r):.1f}" r="2.5" fill="currentColor"/>' for k, (_, r) in enumerate(mpts))
            rank_sec = (f'<section class="hub-sec" id="ranking-chart"><h2 class="section-title">World ranking</h2><svg class="pl-rk" viewBox="0 0 {W_} {H_}" role="img" '
                        f'aria-label="World ranking at the end of each month, from No. {worst_} at its lowest to No. {best_} at its best">{grid}{xl}'
                        f'<path d="{path}" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/>{dots}'
                        f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="4.5" class="b"/><text x="{bx:.1f}" y="{by - 10:.1f}" text-anchor="{anchor}" class="n">Best: No. {best_}, {months_[bi]:%b %Y}</text>'
                        f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="4.5" fill="currentColor"/>{now_label}</svg>'
                        f'<p class="small">Singles ranking at the end of each month since {months_[0]:%B %Y}.</p></section>')
        elif mpts:
            rank_sec = (f'<section class="hub-sec" id="ranking-chart"><h2 class="section-title">World ranking</h2><p>No. {mpts[-1][1]} in singles at the end of {dt.date(int(mpts[-1][0][:4]), int(mpts[-1][0][5:7]), 1):%B %Y}'
                        f'{f", best of the period No. {min(r for _, r in pts)}" if min(r for _, r in pts) != mpts[-1][1] else ""}.</p>' + '</section>')

        # ---- where the ranking points come from (WTT's breakdown): the counted results first, biggest first
        bd = bdown.get(pid) or {}
        evs = [x for x in bd.get("events", []) if x.get("event")]
        import ranking_moves
        if evs and rk:
            evs.sort(key=lambda x: (not x["counted"], -(x.get("points") or 0)))
            def bd_row(x):
                nm = ranking_moves.short(x["event"])
                raw = x.get("result") or ""
                res = BD_RESULT.get(re.sub(r"-\d+%$", "", raw), raw) + (" (team)" if raw.endswith("%") else "")
                exp = ""
                try:
                    exp = short_date(dt.datetime.strptime(x["expires"][:10], "%m/%d/%Y").date().isoformat())
                except Exception:
                    pass
                return (f'<tr class="{"" if x["counted"] else "pl-dim"}"><td>{e(nm)}<span class="pl-sub">{e(res)}{"" if x["counted"] else " · not counted"}</span></td>'
                        f'<td><b>{x.get("points") or 0:,}</b></td><td class="pl-date">{e(exp)}</td></tr>')
            total = sum(x.get("points") or 0 for x in evs if x["counted"])
            notes = []
            ch = ranking_moves.changes(pid)[:2]
            if ch:
                notes.append("<b>This week</b> " + "; ".join(e(f"{a:+,} {b}") for a, b in ch))
            dr = ranking_moves.dropping(pid)
            if dr:
                notes.append("<b>Dropping off soon</b> " + "; ".join(e(f"{pts:,} on {ranking_moves.day(d)} ({ev})") for d, pts, ev in dr))
            notes_html = "".join(f'<li>{n}</li>' for n in notes)
            rank_sec += (f'<section class="hub-sec" id="ranking-points"><h2 class="section-title">Where the ranking points come from</h2>'
                         f'<p class="small">{total:,} points from {sum(1 for x in evs if x["counted"])} counted results ({e(bd.get("week", ""))}). '
                         f'A player\'s best results over 12 months count, and each drops off a year after the event. Greyed results don\'t count.</p>'
                         + (f'<ul class="pl-rknotes">{notes_html}</ul>' if notes else "") +
                         f'<div class="table-scroll"><table class="pl-table"><thead><tr><th scope="col">Event</th><th scope="col">Points</th>'
                         f'<th scope="col">Drops off</th></tr></thead><tbody>{"".join(bd_row(x) for x in evs)}</tbody></table></div>'
                         f'<p class="small">From World Table Tennis\'s ranking records.</p></section>')

        # ---- clubs, equipment
        clubs = p.get("clubs") or []
        club_list = ""
        if clubs:
            lis = "".join(f'<li><b>{club_pages.link(c["club"])}</b>{" · " + e(c["league"]) if c.get("league") else ""}<span class="pl-sub">{e(" to ".join(x for x in (str(c.get("from") or ""), str(c.get("to") or "")) if x) or ("Current" if c.get("current") else ""))}</span></li>' for c in reversed(clubs))
            club_list = f'<section class="hub-sec" id="club-history"><h2 class="section-title">Clubs</h2><ul class="pl-list">{lis}</ul></section>'
        eq = p.get("equipment") or {}
        eq_rows = [(k, eq.get(x)) for k, x in (("Blade", "blade"), ("Forehand", "forehand"), ("Backhand", "backhand")) if eq.get(x)]
        eq_rows += [("Rubber", x) for x in eq.get("other") or []]
        eq_rows += [("Sponsor", eq["sponsor"])] if eq.get("sponsor") else []
        eq_sec = ""
        if eq_rows:
            src = f' <a href="{e(eq["source"])}" rel="noopener">Source</a>' if eq.get("source") else ""
            def kit(k, v):   # each blade and rubber links to its page in the equipment hub (tools/build_equipment.py)
                pid = EQ_MATCH(v) if k != "Sponsor" else None
                return f'<a href="/equipment/{pid}.html">{e(v)}</a>' if pid else e(v)
            eq_sec = (f'<section class="panel" id="equipment"><h2 class="panel-title">{e(p["name"])}&#8217;s bat</h2><dl class="pl-facts pl-eq">{"".join(f"<dt>{k}</dt><dd>{kit(k, v)}</dd>" for k, v in eq_rows)}</dl>'
                      f'<p class="small">{e(eq["note"]) + ". " if eq.get("note") else ""}Last confirmed {long_date(eq["confirmed"])}.{src} Players change equipment, so this can go out of date. '
                      f'<a href="/equipment/pros.html#{e(p["slug"])}">What the pros use</a></p></section>')

        # ---- news: every story tagged with this player (any spelling the roster maps here)
        mine = slugs_for.get(f"/players/{p['slug']}.html", set()) | {slugify(p["name"])}
        news = sorted((it for it in tag_items if mine & set(it["all"])), key=lambda it: it["published"], reverse=True)
        skip = next(iter(mine & set(news[0]["all"])), None) if news else None
        news_tab = (f'<ul class="archive">{"".join(build_tags.story_li(tg, it, skip) for it in news)}</ul>') if news else ""
        news_over = ""
        if news:
            lis = "".join(f'<li><a href="{e(it["url"])}">{e(it["title"])}</a><span class="meta">{e(it["when"])}</span></li>' for it in news[:4])
            news_over = (f'<section class="hub-sec"><h2 class="section-title">Latest news</h2><ul class="pl-news">{lis}</ul>'
                         f'{entity.tab_link("news", f"All {len(news)} stories") if len(news) > 4 else ""}</section>')

        # Two kinds of written context (UPDATE.md): "background", lasting facts that read on from the summary, and "notes",
        # dated news (an injury, a club move) shown as "Latest on <name>" for eight weeks, newest first, then dropped.
        bg_list = p.get("background") or []
        if isinstance(bg_list, str):
            bg_list = [bg_list]
        note_list = p.get("notes") or []
        if isinstance(note_list, (str, dict)):
            note_list = [note_list]
        MON_ = {m: i for i, m in enumerate(("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"), 1)}
        def note_date(n):   # an older plain-text note: the last date it names ("9 November 2026", "November 2026")
            if isinstance(n, dict):
                return n.get("date") or ""
            hits = [(int(y), MON_[mo], int(dd or 1)) for dd, mo, y in re.findall(r"(?:(\d{1,2}) )?(" + "|".join(MON_) + r") (20\d\d)", n)]
            return "%04d-%02d-%02d" % max(hits) if hits else ""
        latest = []
        for n in note_list:
            d_ = note_date(n)
            txt = n.get("text", "") if isinstance(n, dict) else n
            if not d_:
                bg_list = bg_list + [txt]   # undated: lasting context
            elif d_ >= (dt.date.today() - dt.timedelta(days=56)).isoformat():
                latest.append((d_, txt))
        latest.sort(reverse=True)
        background = "".join(f"<p>{e(n)}</p>" for n in bg_list)
        latest_box = (f'<section class="hub-sec pl-latest"><h2 class="section-title">Latest on {e(p["name"])}</h2><ul>'
                      + "".join(f'<li><time datetime="{d_}">{dt.date.fromisoformat(d_):%-d %b}</time><p>{e(t)}</p></li>' for d_, t in latest)
                      + '</ul></section>') if latest else ""
        notes_text = " ".join([x[1] for x in latest] + bg_list).lower()
        def host(u):
            return re.sub(r"^https?://(www[.])?", "", u).split("/")[0]
        srcs = ", ".join(f'<a href="{e(u)}" rel="noopener">{e(host(u))}</a>' for u in p.get("sources") or [])
        if p.get("generated"):
            src_line = "Results, rankings and playing details from World Table Tennis. Eleven has not written a biography for this player yet."
        else:
            src_line = (f'Results, rankings and playing details from World Table Tennis. Biography, clubs, equipment and championship medals from {srcs or "published sources"}, '
                        f'checked {long_date(p.get("checked", dt.date.today().isoformat()))}.')
        hon_over = ""
        if groups:
            n_titles = sum(1 for c in groups for x in groups[c] if x[2] in ("Gold", "Winner"))
            big = [c for c in CATEGORIES[:6] if c in groups]
            hon_over = (f'<section class="hub-sec"><h2 class="section-title">Honours</h2><p>{n_titles} {"title or gold medal" if n_titles == 1 else "titles and gold medals"} on record'
                        f'{", including " + ", ".join(big[:3]) if big else ""}.</p>{entity.tab_link("honours", "All honours")}</section>')
        # ---- a short written summary from what the data shows, so every profile opens with prose (no researched facts needed)
        today_ = dt.date.today()
        country = COUNTRIES.get(p.get("nat") or "", p.get("nat") or "")
        if country.startswith(("United ", "Netherlands", "Czech Republic", "Philippines", "Dominican Republic", "Democratic Republic", "Republic of", "Maldives", "Bahamas", "Cook Islands", "Central African", "Faroe", "Cayman", "Seychelles", "Comoros", "Gambia", "Solomon", "Marshall", "British Virgin", "US Virgin")):
            country = "the " + country
        a_ = age(born) if born else None
        desc = " ".join(x for x in (f"{a_}-year-old" if a_ else None, f"{hand.lower()}-handed" if hand else None) if x)
        art = "an" if desc[:1] in ("8",) or desc.startswith(("11-", "18-")) else "a"
        s1 = f'{e(p["name"])} is {art} {desc + " " if desc else ""}player from {e(country)}'
        rk_bits = []
        if rk:
            rk_bits.append(f'No. {rk["rank"]} in the world in singles')
        for key_, pr in sorted(dbl, key=lambda t: t[1]["rank"])[:2]:
            partner_ = " / ".join(who(x["ittf_id"]) if x.get("ittf_id") in urls else e(x["name"]) for x in pr["players"] if x.get("ittf_id") != pid)
            rk_bits.append(f'No. {pr["rank"]} in {dict(doubles_mod.EVENTS)[key_].lower()} with {partner_}')
        if rk_bits:
            s1 += ", ranked " + (" and ".join(rk_bits) if len(rk_bits) < 3 else ", ".join(rk_bits[:-1]) + " and " + rk_bits[-1])
        sents = [s1 + "."]
        he_ = {"W": "She", "F": "She"}.get(p.get("gender") or "", "He")
        def at_(eid):   # "at the World Championships", "at WTT Champions Frankfurt"
            n_ = clean_event(((db.events.get(eid) or CONT_EVENTS.get(eid) or {}).get("name")) or "")
            return ("" if n_.startswith(("WTT", "ITTF-ATTU", "ITTF")) or "Smash" in n_ else "the ") + ev_link(eid)
        his_ = {"W": "Her", "F": "Her"}.get(p.get("gender") or "", "His")
        if hist_ranks and len(hist_ranks) >= 8 and (not rk or r_best < rk["rank"]):
            sents.append(f"{his_} highest singles ranking since {dt.date.fromisoformat(hist_ranks[0][0]):%B %Y} is No. {r_best}, in {dt.date.fromisoformat(first):%B %Y}.")
        yr_ = str(today_.year)
        s_y = [m for m in singles if (m.get("d") or "")[:4] == yr_]
        d_y = [m for m in doubles if (m.get("d") or "")[:4] == yr_]
        rec = []
        if s_y:
            sw_ = sum(won(m) for m in s_y)
            rec.append(f'{sw_} of {len(s_y)} singles {"match" if len(s_y) == 1 else "matches"}')
        if d_y:
            dw_ = sum(won(m) for m in d_y)
            rec.append(f'{dw_} of {len(d_y)} in doubles' if s_y else f'{dw_} of {len(d_y)} doubles {"match" if len(d_y) == 1 else "matches"}')
        if rec:
            sents.append(f"In {yr_} {he_.lower()} has won {' and '.join(rec)} at international events.")
        # The shape of the season, from the results: singles titles and finals this year (team events left out). No line about
        # breaks: multi-sport events (Asian Games) aren't in the results, so a gap in them isn't a gap in the season
        ev_name = lambda eid: clean_event(((db.events.get(eid) or CONT_EVENTS.get(eid) or {}).get("name")) or "")
        fins = [m for m in s_y if m.get("r") == "FNL" and "team" not in ev_name(m["e"]).lower()]
        tit = [ev_name(m["e"]) for m in sorted(fins, key=lambda m: m.get("d") or "") if won(m)]
        lost_f = [ev_name(m["e"]) for m in fins if not won(m)]
        def andl(xs):
            xs = [re.sub(r"\s+20\d\d$", "", x) for x in xs]
            return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]
        story = ""
        NUMW = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]
        nw_ = lambda n: NUMW[n] if n < len(NUMW) else str(n)
        if tit:
            story = (f"{he_} has won {nw_(len(tit))} singles title{'s' if len(tit) > 1 else ''} this year, at {andl(tit)}" if len(tit) <= 4
                     else f"{he_} has won {nw_(len(tit))} singles titles this year, including {andl(tit[-3:])}")
            if lost_f:
                story += f", and lost {'the final' if len(lost_f) == 1 else nw_(len(lost_f)) + ' more finals'} at {andl(lost_f)}" if len(lost_f) <= 2 else f", and reached {nw_(len(lost_f))} more finals"
        elif lost_f:
            story = f"{he_} has reached {nw_(len(lost_f))} final{'s' if len(lost_f) > 1 else ''} this year, at {andl(lost_f)}, without winning one"
        if story:
            sents.append(story + ".")
        deep = {"FNL": 5, "SFNL": 4, "BRNZ": 4, "QFNL": 3, "8FNL": 2, "R16": 2}
        cut = (today_ - dt.timedelta(days=365)).isoformat()
        runs = []
        for m in ms:
            if (m.get("d") or "") < cut or m["k"][1] not in "SD" or m.get("q") or m["r"] not in deep or m.get("wo"):
                continue
            nm_ = clean_event((db.events.get(m["e"]) or {}).get("name") or "")
            if "team" in nm_.lower():   # a team event's rubbers say nothing about how far the player got
                continue
            lv = next((i for i, (lab, rx) in enumerate(LEVELS) if re.search(rx, nm_)), len(LEVELS))
            runs.append((deep[m["r"]] + (1 if m["r"] == "FNL" and won(m) else 0), -lv, m.get("d") or "", m))
        if runs and not tit:   # with a title this year, the season line already says it
            score, _, _, m = max(runs, key=lambda t: t[:3])
            kind_ = KINDS.get(m["k"], "").lower()
            partner_ = [x for x in m["p"][side_of(m)] if x != pid]
            with_txt = f' with {" / ".join(who(x) for x in partner_)}' if partner_ else ""
            reach = {6: f"winning the {kind_}", 5: f"reaching the {kind_} final", 4: f"reaching the {kind_} semi-finals",
                     3: f"reaching the {kind_} quarter-finals", 2: f"reaching the last 16 of the {kind_}"}[score]
            sents.append(f"{his_} best result in the last 12 months was {reach} at {at_(m['e'])}{with_txt}.")
        # Only for unranked players: a ranked player with no recent match here has played events WTT's results don't carry
        if ms and not rk and not dbl and (ms[0].get("d") or "")[:10] < (today_ - dt.timedelta(days=180)).isoformat():
            last_ = dt.date.fromisoformat(ms[0]["d"][:10])
            sents.append(f"{his_} last match on record was at {at_(ms[0]['e'])} in {last_:%B %Y}.")
        summary_sec = f'<section class="hub-sec pl-summary"><p>{" ".join(sents)}</p>{background}</section>'
        overview = glance_sec + summary_sec + latest_box + hl_sec + latest_sec + vid_over + news_over + hon_over
        nat_sec = ""
        nat_ = sorted(nat_by_pid.get(pid, []), key=lambda x: x["d"], reverse=True)
        if nat_:
            pid_of = lambda n: (pid_by_key.get(people.key(n)) or [None, None])
            def nrow(x):
                opp = " / ".join(who(pid_of(n)[0]) if len(pid_of(n)) == 1 and pid_of(n)[0] in urls else e(n) for n in x["opp"])
                with_ = f' <span class="pl-with">with {" / ".join(e(n) for n in x["partner"])}</span>' if x["partner"] else ""
                sub_ = e(x["what"]) + (f" · {e(x['tie'])}" if x["tie"] else "")
                return (f'<tr class="{"pl-w" if x["won"] else "pl-l"}"><td class="pl-date">{e(short_date(x["d"])) if x["d"] else ""}</td>'
                        f'<td><a href="/events/{e(x["hub"])}.html">{e(x["hname"])}</a><span class="pl-sub">{sub_}</span></td>'
                        f'<td>{opp}{with_}</td><td class="pl-res"><b>{"W" if x["won"] else "L"}</b> {x["s"][0]}-{x["s"][1]}<span class="pl-sub">{e(x["games"])}</span></td></tr>')
            sw = sum(1 for x in nat_ if x["singles"] and x["won"]); sl = sum(1 for x in nat_ if x["singles"] and not x["won"])
            nat_sec = (f'<section class="hub-sec" id="national-matches"><h2 class="section-title">National championships</h2>'
                       f'<p class="small">Won {sw}, lost {sl} in singles, team matches included.</p>'
                       f'<div class="table-scroll"><table class="pl-table pl-matches"><thead><tr><th scope="col">Date</th><th scope="col">Event</th>'
                       f'<th scope="col">Opponent</th><th scope="col">Result</th></tr></thead><tbody>{"".join(nrow(x) for x in nat_[:30])}</tbody></table></div></section>')
        results_tab = recent_sec + nat_sec + youth_sec + season + rank_sec
        rank_tab = rank_sec if (rank_sec or rk) else ""
        if rk and not rank_sec:
            rank_tab = f'<p>World No. {rk["rank"]} with {rk["points"]:,} points.</p>'
        st_rows = []
        for lg_, tag_, st_, row_, n_ in cstats.get(people.key(p["name"]), []):
            w_, l_ = row_["wl"]
            src_ = st_.get("source") or {}
            st_rows.append(f'<li><a href="/clubs/{lg_["slug"]}.html#players"><b>{e(lg_["name"])} {e(str(st_.get("season", "")))}</b></a>{" (" + e(tag_.lower()) + ")" if tag_ not in ("Mixed",) else ""}: '
                           f'won {w_}, lost {l_} ({"+" if row_["dif"] > 0 else ""}{row_["dif"]}, {row_["pct"]}%), {row_["rank"]}{"th" if 10 <= row_["rank"] % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(row_["rank"] % 10, "th")} of {n_} in the individual standings'
                           f'<span class="pl-sub">From <a href="{e(src_.get("url", "#"))}" rel="noopener">{e(src_.get("name", ""))}</a></span></li>')
        stats_sec = (f'<section class="hub-sec" id="club-stats"><h2 class="section-title">Club statistics</h2><ul class="pl-list">{"".join(st_rows)}</ul></section>') if st_rows else ""
        club_tab = club_list + stats_sec + team_sec + league_sec
        tabs = [("overview", "Overview", overview or f'<p>{e(p["name"])} has no results on record yet.</p>'), ("news", "News", news_tab),
                ("results", "Results", results_tab), ("honours", "Honours", titles_sec), ("videos", "Videos", vid_tab), ("clubs", "Club", club_tab)]
        body = entity.page([("/", "Home"), ("/players/", "Players"), (None, p["name"])], head, tabs,
                           aside=f'{eq_sec}<div class="ad ad-side" data-ad="sidebar"></div>', cls="pl-page")
        xp_ = explainers.combined(explainers.pick(["player"] + (["player-kit"] if p.get("equipment") else [])),
                                  explainers.analysis(tags=[p["slug"]], words=[p["name"]], keys=["player:" + p["name"], "page:players"], n=2))
        body = body.replace("</main>", f'{xp_}<p class="small pl-src">{src_line}</p></main>', 1) + components.SCRIPT
        # Stub profiles outside the world top 400 are kept out of search for now (Tom, 14 December 2026, after AdSense's
        # "low-value content" refusal); full profiles and ranked top-400 stubs stay indexed. To be reviewed in April 2027.
        thin = bool(p.get("stub") or p.get("generated")) and not (rk and int(rk.get("rank") or 999) <= 400)
        # Search wording: people search "<name> ranking", "<name> age" and "<name> table tennis" (Search Console, Nov 2026)
        title = (f'{p["name"]}: world ranking No. {rk["rank"]}, results and profile | Eleven' if rk
                 else f'{p["name"]}: world ranking, results and profile | Eleven')
        who_line = f'{p["name"]} ({p.get("nat")}{f", age {a_}" if a_ else ""})'
        # Meta description: who they are in a sentence, then what the page offers (about 150 characters)
        sing = {"M": "men's", "W": "women's", "F": "women's"}.get(p.get("gender") or "", "")
        lead = f'{p["name"]} is {f"{'an' if str(a_).startswith(('8', '11', '18')) else 'a'} {a_}-year-old" if a_ else "a"} table tennis player from {country.replace("Chinese Taipei", "Taiwan")}' if country else f'{p["name"]} is a table tennis player'
        if rk:
            lead += f', ranked world No. {rk["rank"]}{f" in {sing} singles" if sing else ""}'
        desc = lead + ". Results, titles, rankings and news on Eleven."
        if rk:
            # "<name> ranking" is the search: answer it in the first words (Search Console, Dec 2026)
            as_of = dt.date.fromisoformat(RANK_DATE[:10]).strftime("%B %Y") if RANK_DATE else ""
            desc = f'{p["name"]} is world No. {rk["rank"]}{f" in {sing} singles" if sing else ""}{f" ({as_of} ITTF ranking)" if as_of else ""}. '
            if country:
                from_ = f"{a_}-year-old from" if a_ else "Table tennis player from"
                desc += f'{from_} {country.replace("Chinese Taipei", "Taiwan")}. '
            desc += "Results, titles and news on Eleven."
        person = {"@context": "https://schema.org", "@type": "ProfilePage", "url": f"{site}/players/{p['slug']}.html",
                  "mainEntity": {k: v for k, v in {"@type": "Person", "name": p["name"], "birthDate": born or (str(p["born_year"]) if p.get("born_year") else None),
                                                   "nationality": p.get("nat") or None, "jobTitle": "Table tennis player",
                                                   "url": f"{site}/players/{p['slug']}.html"}.items() if v}}
        ld_head = f'<script type="application/ld+json">{json.dumps(person, ensure_ascii=False)}</script>'
        open(os.path.join(ROOT, "players", p["slug"] + ".html"), "w", encoding="utf-8").write(page(title, desc, f"{site}/players/{p['slug']}.html", body, ld_head, robots="noindex,follow" if thin else None))
        if not thin:
            # lastmod: the newest match on the page, or the ranking week for ranked players, so Google sees real changes
            lm_ = max([(ms[0].get("d") or "")[:10] if ms else "", RANK_DATE if rk else ""]) or dt.date.today().isoformat()
            out_urls.append((f"{site}/players/{p['slug']}.html", min(lm_, dt.date.today().isoformat())))

    # ---- index
    def group(g):
        ps = sorted((p for p in profiles.values() if p.get("gender") == g), key=lambda p: ((ranks.get(p.get("ittf_id")) or {}).get("rank", 999), p["name"]))
        top = [p for p in ps if (ranks.get(p.get("ittf_id")) or {}).get("rank", 999) <= 10]
        rest = [p for p in ps if p not in top]
        cards = "".join(f'<li class="pl-tile" data-q="{e((p["name"] + " " + (p.get("nat") or "") + " " + COUNTRIES.get(p.get("nat") or "", "")).lower())}"><a href="/players/{p["slug"]}.html">{player_card(p, (ranks.get(p.get("ittf_id")) or {}).get("rank"), "small")}'
                        f'<span class="sr-only">{e(p["name"])}</span></a></li>' for p in top)
        lis = "".join(f'<li data-q="{e((p["name"] + " " + (p.get("nat") or "") + " " + COUNTRIES.get(p.get("nat") or "", "")).lower())}"><span class="rk-pos">{(ranks.get(p.get("ittf_id")) or {}).get("rank", "")}</span>{components.flag(p.get("nat"))}'
                      f'<a href="/players/{p["slug"]}.html">{e(p["name"])}</a><span class="rk-nat">{e(p.get("nat") or "")}</span></li>' for p in rest)
        return f'<ul class="pl-tiles">{cards}</ul>' + (f'<ul class="pl-all" data-page="50" data-skip="{len(top)}">{lis}</ul>' if lis else "")
    idx = f'''<main class="wrap pl-page">{components.subnav("players", "/players/")}<section class="sched-head"><div><h1>Players</h1>
<p class="lede">Every player in the world rankings: results, season-by-season records, titles, head to heads and the latest news.</p></div></section>
<label class="rk-search"><span class="sr-only">Find a player or country</span><input id="pl-q" type="search" placeholder="Find a player or country, e.g. England" autocomplete="off"></label>
<div class="pl-tabs" role="tablist" aria-label="Rankings"><button role="tab" id="t-women" aria-controls="women" aria-selected="true">Women</button><button role="tab" id="t-men" aria-controls="men" aria-selected="false">Men</button></div>
<section class="hub-sec pl-panel" id="women" role="tabpanel" aria-labelledby="t-women"><h2 class="sr-only">Women</h2>{group("W")}</section>
<section class="hub-sec pl-panel" id="men" role="tabpanel" aria-labelledby="t-men"><h2 class="sr-only">Men</h2>{group("M")}</section>
<script>(function(){{var q=document.getElementById('pl-q');q.addEventListener('input',function(){{var v=q.value.trim().toLowerCase();document.querySelectorAll('.pl-panel [data-q]').forEach(function(x){{x.hidden=!!v&&x.dataset.q.indexOf(v)<0;}});document.querySelectorAll('.pl-all').forEach(function(l){{l.classList.toggle('pg-all',!!v);}});}});}})();
(function(){{var tabs=document.querySelectorAll('.pl-tabs button');function show(id){{tabs.forEach(function(t){{var on=t.getAttribute('aria-controls')===id;t.setAttribute('aria-selected',on);document.getElementById(t.getAttribute('aria-controls')).hidden=!on;}});}}
tabs.forEach(function(t){{t.addEventListener('click',function(){{var id=t.getAttribute('aria-controls');show(id);history.replaceState(null,'','#'+id);}});}});show(location.hash==='#men'?'men':'women');}})();</script></main>''' + components.PAGER
    open(os.path.join(ROOT, "players", "index.html"), "w", encoding="utf-8").write(
        page("Players: profiles of the world's best | Eleven", "Profiles of the top table tennis players: results, records, titles and news.", f"{site}/players/", idx))
    out_urls.append((f"{site}/players/", dt.date.today().isoformat()))
    return out_urls, urls
