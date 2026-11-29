"""Team events (Mixed Team World Cup, World Team Championships, youth team events): every tie with the matches
inside it, and the group tables.

Writes data/teams/<WTT event id>.json, read by the event page's match centre (tools/match_centre.py) and its
Groups section (tools/build_events.py). Run from tools/wtt_sync.py every 30 minutes while a team event is on.

  {"event": "3378", "updated": ISO, "format": "games" | "rubbers",
   "teams": {"CHN": {"name": "China", "seed": 1, "group": "Group 1"}},
   "ties": [{"code", "when" (UTC), "round": "Group 1" | "semi-final" ..., "group": "Group 1" | null,
             "sides": ["CHN", "BRA"], "score": [8, 1], "winner": 0 | 1 | null,
             "rubbers": [{"code", "kind": "Mixed doubles", "sides": [{"name", "nat"}, ...], "games": [[11, 9], ...],
                          "score": [2, 1], "winner": 0 | 1 | null}]}],
   "groups": [{"name": "Group 1", "rows": [{"nat", "name", "p", "w", "l", "pts", "gf", "ga"}]}]}

"format": "games" when a tie is won by the first team to a number of games (the Mixed Team World Cup: first to
eight, every match three games, every game counts), "rubbers" when it is won by matches (best of five).
Team names are the country's name, never the federation's ("Japan", not "Japan Table Tennis Association 2").
"""
import json, os, re, datetime as dt
import names

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CMS = "https://wtt-website-api-vm-frontdoor-hhaec5epbhdyfugz.a01.azurefd.net/liveeventsapi/api/cms"
YOUNG = re.compile(r"-U1[135]")   # Eleven's age rule: no under-15 or younger
# Eleven's style for team names where it differs from data/countries.json (STYLE.md: Taiwan, South Korea)
TEAM_NAMES = {"TPE": "Taiwan", "KOR": "South Korea", "PRK": "North Korea", "HKG": "Hong Kong", "MAC": "Macao",
              "USA": "United States", "GBR": "Great Britain", "RUS": "Russia", "AIN": "Neutral athletes"}
_COUNTRIES = None


def team_name(nat, raw=""):
    """The country's name for a team: 'JPN' -> 'Japan'. Falls back to WTT's name without its seed number."""
    global _COUNTRIES
    if _COUNTRIES is None:
        p = os.path.join(ROOT, "data", "countries.json")
        _COUNTRIES = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
    nat = (nat or "").upper()
    return TEAM_NAMES.get(nat) or _COUNTRIES.get(nat) or re.sub(r"\s+\d+$", "", raw or nat)


def is_team(comp):
    """A WTT competitor that is a national team rather than a player or a doubles pair."""
    d = (comp or {}).get("Description") or {}
    ath = (((comp or {}).get("Composition") or {}).get("Athlete")) or []
    return (comp or {}).get("Type") == "T" and (len(ath) > 2 or re.search(r"\s\d+$", d.get("TeamName") or ""))


KIND = {("M", 1): "Men's singles", ("W", 1): "Women's singles", ("M", 2): "Men's doubles", ("W", 2): "Women's doubles", ("X", 2): "Mixed doubles"}


def _player(raw, org):
    words = (raw or "").split()
    fam = " ".join(w.capitalize() if not re.search(r"[A-Z]-[A-Z]", w) else "-".join(x.capitalize() for x in w.split("-")) for w in words if w.isupper() and len(w) > 1)
    giv = " ".join(w for w in words if not (w.isupper() and len(w) > 1))
    return names.fix((f"{fam} {giv}" if org in names.FAMILY_FIRST else f"{giv} {fam}").strip())


def _games(s):
    return [[int(a), int(b)] for a, b in (x.split("-") for x in (s or "").split(",") if x and x != "0-0")]


def _round(desc, code):
    """'Mixed Teams - Group 2 - Match 4' -> ('Group 2', 'Group 2'); 'U19 Boys' Teams - Final - Match 1' -> ('final', None)."""
    parts = desc.split(" - ")
    r = parts[1] if len(parts) > 1 else ""
    m = re.match(r"(?:Gr\.?|Group)\s*(\d+)", r)
    if m or code[22:24] == "GP":
        g = f"Group {int(m.group(1)) if m else int(code[24:26])}"
        return g, g
    low = r.lower().replace("semifinal", "semi-final").replace("quarterfinal", "quarter-final")
    return {"semi-finals": "semi-final", "quarter-finals": "quarter-final", "finals": "final"}.get(low, low), None


def _utc(s):
    m = re.match(r"(\d+)/(\d+)/(\d+) (\d+):(\d+)", s or "")
    return f"{m[3]}-{int(m[1]):02d}-{int(m[2]):02d}T{int(m[4]):02d}:{m[5]}:00Z" if m else None


def tables(teams, ties, until=None):
    """Group tables from the ties played so far (two points for a win, one for a defeat). `until` is an ISO UTC time:
    only ties that started before it count, which gives the standings as they stood then (used by previews and reviews)."""
    ties = {k: v for k, v in ties.items() if not until or (v.get("when") or "") < until}
    groups = {}
    for nat, t in teams.items():
        if t.get("group"):
            groups.setdefault(t["group"], {})[nat] = {"nat": nat, "name": t["name"], "p": 0, "w": 0, "l": 0, "pts": 0, "gf": 0, "ga": 0}
    for t in ties.values():
        if t["group"] not in groups or t["winner"] is None:
            continue
        for i in (0, 1):
            row = groups[t["group"]].get(t["sides"][i])
            if not row:
                continue
            row["p"] += 1
            row["gf"] += t["score"][i]
            row["ga"] += t["score"][1 - i]
            if t["winner"] == i:
                row["w"] += 1; row["pts"] += 2
            else:
                row["l"] += 1; row["pts"] += 1
    seed = lambda n: teams.get(n, {}).get("seed") or 99
    beat = {(t["sides"][t["winner"]], t["sides"][1 - t["winner"]]) for t in ties.values() if t["group"] and t["winner"] is not None}
    def order(rows):
        rows = sorted(rows, key=lambda r: (-r["pts"], -(r["gf"] - r["ga"]), -r["gf"], seed(r["nat"])))
        # two teams level on points: the winner of the tie between them goes above (the ITTF's first tie-break)
        for i in range(len(rows) - 1):
            a, b = rows[i], rows[i + 1]
            level = [r for r in rows if r["pts"] == a["pts"]]
            if len(level) == 2 and a["pts"] == b["pts"] and (b["nat"], a["nat"]) in beat:
                rows[i], rows[i + 1] = b, a
        return rows
    gl = [{"name": g, "rows": order(list(rows.values()))} for g, rows in sorted(groups.items())]
    return gl


def build(wid, get):
    """Fetch the event's team ties from WTT and return the data for data/teams/<wid>.json, or None for an event
    with no team ties. `get` is wtt_sync.get (WTT's API needs its headers and decompression)."""
    units = [u for block in (get(f"{CMS}/GetEventSchedule/{wid}") or []) for u in (block.get("Competition") or {}).get("Unit", [])]
    units = [u for u in units if "TEAM" in u.get("Code", "") and not YOUNG.search(u["Code"])]
    results = [r for r in (get(f"{CMS}/GetOfficialResult?EventId={wid}&include_match_card=true&take=300") or [])
               if "TEAM" in (r.get("documentCode") or "") and not YOUNG.search(r.get("documentCode") or "")]
    if not units and not results:
        return None
    gender, teams = {}, {}
    to_games = any(u.get("TeamMatchWinnerNumberOfGames") for u in units)
    for u in units:
        desc = next((x["Value"] for x in u.get("ItemDescription", []) if x.get("Language") == "ENG"), "")
        _, group = _round(desc, u["Code"].ljust(42, "-"))
        for s in ((u.get("StartList") or {}).get("Start") or []):
            c = s.get("Competitor") or {}
            nat = (c.get("Organization") or c.get("Organisation") or "").upper()
            if not nat or not is_team(c):
                continue
            t = teams.setdefault(nat, {"name": team_name(nat, (c.get("Description") or {}).get("TeamName"))})
            if c.get("Seed"):
                t["seed"] = c["Seed"]
            if group:
                t["group"] = group
            for a in ((c.get("Composition") or {}).get("Athlete") or []):
                gender[str(a.get("Code"))] = ((a.get("Description") or {}).get("Gender") or "")[:1]
    if any("Mixed" in (r.get("subEventType") or "") for r in results):
        to_games = True
    ties = {}
    for r in results:
        mc = r.get("match_card") or {}
        comps = mc.get("competitiors") or []
        if len(comps) != 2:
            continue
        orgs = [(c.get("competitiorOrg") or "").upper() for c in comps]
        code = (r.get("documentCode") or "").ljust(42, "-")
        rnd, group = _round(mc.get("subEventDescription") or "", code)
        tie_gender = code[3]
        rubs, tot, won = [], [0, 0], [0, 0]
        for x in ((mc.get("teamParentData") or {}).get("extended_info") or {}).get("matches") or []:
            mr = x.get("match_result") or {}
            cs = mr.get("competitiors") or []
            if len(cs) != 2:
                continue
            ro = [(c.get("competitiorOrg") or (c.get("players") or [{}])[0].get("playerOrgCode") or "").upper() for c in cs]
            flip = ro[0] == orgs[1] or ro[1] == orgs[0]
            ps = [[p for p in (c.get("players") or []) if p.get("playerId")] for c in cs]
            gs = _games(mr.get("resultsGameScores") or mr.get("gameScores"))
            if not gs:
                continue
            sides = [{"name": " / ".join(_player(p.get("playerName"), p.get("playerOrgCode") or ro[i]) for p in ps[i]), "nat": ro[i]} for i in range(2)]
            if flip:
                sides, gs = sides[::-1], [g[::-1] for g in gs]
            sc = [sum(1 for g in gs if g[0] > g[1]), sum(1 for g in gs if g[1] > g[0])]
            n = len(ps[0])
            gk = tie_gender
            if gk == "X":
                gs_ = {gender.get(str(p.get("playerId"))) for p in ps[0] + ps[1]}
                gk = "X" if n == 2 and len(gs_ - {None, ""}) > 1 else next(iter(gs_ - {None, ""}), "")
            kind = KIND.get((gk, n), "Doubles" if n == 2 else "Singles")
            full = len(gs) == 3 if to_games else True
            done = (mr.get("resultStatus") or "").upper() == "OFFICIAL"
            w = (0 if sc[0] > sc[1] else 1) if done and sc[0] != sc[1] else None
            rubs.append({"code": (mr.get("documentCode") or "").ljust(42, "-"), "kind": kind, "sides": sides, "games": gs, "score": sc, "winner": w})
            tot[0] += sc[0]; tot[1] += sc[1]
            if w is not None:
                won[w] += 1
        score = tot if to_games else won
        status = (mc.get("resultStatus") or "").upper()
        winner = (0 if score[0] > score[1] else 1) if status == "OFFICIAL" and score[0] != score[1] else None
        for i, o in enumerate(orgs):
            teams.setdefault(o, {"name": team_name(o, comps[i].get("competitiorName"))})
            if group:
                teams[o]["group"] = group
        ties[code] = {"code": code, "when": _utc((mc.get("matchDateTime") or {}).get("startDateUTC")), "round": rnd, "group": group,
                      "sides": orgs, "score": score, "winner": winner, "rubbers": rubs}
    gl = tables(teams, ties)
    return {"event": str(wid), "updated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:00Z"),
            "format": "games" if to_games else "rubbers", "teams": teams,
            "ties": sorted(ties.values(), key=lambda t: t["when"] or ""), "groups": gl}


def path(wid):
    return os.path.join(ROOT, "data", "teams", f"{wid}.json")


def load(wid):
    try:
        return json.load(open(path(wid), encoding="utf-8")) if wid else None
    except (OSError, ValueError):
        return None


def save(wid, data):
    """Write the file if anything but the timestamp changed. Returns True if it did."""
    old = load(wid) or {}
    if {k: v for k, v in old.items() if k != "updated"} == {k: v for k, v in data.items() if k != "updated"}:
        return False
    os.makedirs(os.path.dirname(path(wid)), exist_ok=True)
    json.dump(data, open(path(wid), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return True
