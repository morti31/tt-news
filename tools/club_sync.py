"""Club league tables, fixtures and results, pulled from each league's official site.

Runs on GitHub (.github/workflows/club-sync.yml) and writes data/clubs/<competition>.json for the
competitions with a feed we can read:

  ttbl            Tischtennis Bundesliga (men)           ttbl.de, the page data behind its table and schedule
  dttbl-women     1. Bundesliga Damen (women)            DTTB click-TT (nuLiga), table and full schedule
  tleague-men     T.League men                           tleague.jp, table and schedule pages
  tleague-women   T.League women                         tleague.jp
  mltt            Major League Table Tennis (mixed)      web.mltt.com, the API behind its schedule and results
  bcl-men         British Clubs League, Premier (senior) Table Tennis England's TT Leagues site, its API
  bcl-women       British Clubs League, Premier (women)  the same
  kttp-men        Korea Pro League (KTTP), men's singles   kttp.kr: season ranking, schedule and results pages
  kttp-women      Korea Pro League (KTTP), women's singles kttp.kr

Other competitions (China Super League, UTT, Pro A, ETTU Champions League) have no feed we can read;
the scheduled update runs keep their files current by hand from official sources (see UPDATE.md).
Their files carry "auto": false and this script never touches them.

Each file:
  {"id", "auto": true, "updated", "season", "source": {"name", "url"},
   "table": {"columns": [...], "groups": [{"name"|null, "rows": [{"pos", "team", "p", "w", "l", "d"?, "for", "against", "diff", "pts"}]}], "note"?},
   "matches": [{"when": ISO UTC, "home", "away", "score": [h, a] | null, "status": "finished"|"live"|"scheduled", "round"?, "venue"?}]}

Usage: python3 tools/club_sync.py [competition ...]   (no arguments: all)
"""
import json, os, re, sys, html, datetime as dt
import urllib.request
from html.parser import HTMLParser
from zoneinfo import ZoneInfo

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "data", "clubs")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
UTC = dt.timezone.utc


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-GB,en;q=0.9"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read().decode("utf-8", "replace")


def iso(t):
    return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:00Z")


class Tables(HTMLParser):
    """Every <table> on a page as rows of (cell text, cell html-ish attrs)."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables, self.stack = [], []
        self.cell = None
        self.links = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "table":
            self.stack.append([])
        elif tag == "tr" and self.stack:
            self.stack[-1].append([])
        elif tag in ("td", "th") and self.stack and self.stack[-1]:
            self.cell, self.links = [], []
        elif tag == "a" and self.cell is not None and a.get("href"):
            self.links.append(a["href"])
        elif tag == "br" and self.cell is not None:
            self.cell.append("\n")

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.cell is not None and self.stack and self.stack[-1]:
            text = re.sub(r"[ \t\r\xa0]+", " ", "".join(self.cell)).strip()
            self.stack[-1][-1].append({"text": text, "links": self.links})
            self.cell = None
        elif tag == "table" and self.stack:
            self.tables.append(self.stack.pop())

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)


def tables(page):
    p = Tables()
    p.feed(page)
    return p.tables


def num(s):
    m = re.search(r"-?\d+", str(s).replace("−", "-"))
    return int(m.group(0)) if m else None


# ---------------------------------------------------------------- TTBL (men)
TTBL = "https://www.ttbl.de"
TTBL_NAMES = {   # club names as the league writes them in English-language coverage
    "Borussia Düsseldorf": "Borussia Düsseldorf", "1. FC Saarbrücken-TT": "1. FC Saarbrücken",
    "TTF Liebherr Ochsenhausen": "TTF Ochsenhausen", "TTC Schwalbe Bergneustadt": "TTC Bergneustadt",
    "TSV Bad Königshofen": "TSV Bad Königshofen", "ASC Grünwettersbach": "ASC Grünwettersbach",
    "TTC OE Clarity-Tel.Syst.Bad Homburg": "TTC Bad Homburg", "Post SV Mühlhausen": "Post SV Mühlhausen",
    "TTC Zugbrücke Grenzau": "TTC Grenzau", "SV Werder Bremen": "Werder Bremen",
    "TTC RhönSprudel Fulda-Maberzell": "TTC Fulda-Maberzell", "BV Borussia 09 Dortmund": "Borussia Dortmund",
}


def next_data(page):
    m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', page, re.S)
    return json.loads(m.group(1))["props"]["pageProps"]


def ttbl():
    pp = next_data(get(f"{TTBL}/bundesliga/table"))
    season = pp["selectedSeason"]
    tag = f'{season["startYear"]}-{season["endYear"]}'
    name = lambda t: TTBL_NAMES.get(t["seasonTeam"]["name"], t["seasonTeam"]["name"])
    rows = [{"pos": t["rank"], "team": name(t), "p": t["matchCount"], "w": t["matchWins"], "l": t["matchLosses"],
             "for": t["gameWins"], "against": t["gameLosses"], "diff": t["gameDifference"], "pts": t["plusPoints"]}
            for t in sorted(pp["teams"], key=lambda t: t["rank"])]
    matches = []
    for g in pp["gamedays"]:
        try:
            day = next_data(get(f'{TTBL}/bundesliga/gameschedule/{tag}/{g["index"]}/all'))
        except Exception as e:
            print("ttbl gameday", g["index"], e)
            continue
        rnd = {"SemiFinals": "Semi-final", "Finals": "Final4"}.get(g["type"], f'Matchday {g["index"]}')
        for m in day["matches"]:
            st = m.get("matchState")
            status = "finished" if st == "Finished" else "live" if st in ("Live", "Running", "Started") else "scheduled"
            if not m.get("homeTeam") or not m.get("awayTeam"):
                continue
            matches.append({"when": iso(dt.datetime.fromtimestamp(m["timeStamp"], UTC)), "home": name(m["homeTeam"]), "away": name(m["awayTeam"]),
                            "score": [m["homeGames"], m["awayGames"]] if status != "scheduled" else None, "status": status,
                            "round": rnd, "venue": ((m.get("venue") or {}).get("place") or "").strip() or None,
                            **({"tbc": True} if m.get("isTimeToBeDefined") else {})})
    return {"season": f'{season["startYear"]}-{str(season["endYear"])[2:]}', "source": {"name": "TTBL", "url": f"{TTBL}/bundesliga/table"},
            "table": {"columns": ["p", "w", "l", "games", "pts"], "groups": [{"name": None, "rows": rows}],
                      "note": "Two points for a win. Places 1 to 4 go through to the play-offs."},
            "matches": matches, "events": kttp_events(gender, _KTTP["comps"], label),
            "_squad": {"note": "Players in KTTP's 2026 season ranking, by club, with their ranking place.",
                       "teams": [{"team": club, "players": [{"name": r["team"], "nat": "KOR", "rec": f"No. {r['pos']}"} for r in rows if r["club"] == club]}
                                 for club in sorted({r["club"] for r in rows})]}}


# ---------------------------------------------------------------- women's Bundesliga (DTTB click-TT)
NULIGA = "https://dttb.click-tt.de/cgi-bin/WebObjects/nuLigaTTDE.woa/wa/groupPage?championship=DTTB+{season}&group={group}"
DTTBL_GROUP = {"26/27": "518223"}   # 1. Bundesliga Damen; add the new group id each season (shown on the DTTB league page)
DTTBL_NAMES = {"SV DJK Kolbermoor": "SV DJK Kolbermoor", "TTC 1946 Weinheim": "TTC Weinheim", "ttc berlin eastside": "TTC Berlin Eastside",
               "TG 1953 Langenselbold": "TG Langenselbold", "TuS Fürstenfeldbruck": "TuS Fürstenfeldbruck", "TSV Dachau 65": "TSV Dachau",
               "TTG Bingen/Münster-Sarmsheim": "TTG Bingen/Münster-Sarmsheim", "ESV Weil": "ESV Weil"}
BERLIN = ZoneInfo("Europe/Berlin")


def dttbl_women():
    season = sorted(DTTBL_GROUP)[-1]
    url = NULIGA.format(season=season.replace("/", "%2F"), group=DTTBL_GROUP[season])
    nm = lambda s: DTTBL_NAMES.get(s.strip(), s.strip())
    rows = []
    for t in tables(get(url)):
        head = [c["text"] for c in t[0]]
        if "Mannschaft" in head and "Punkte" in head:
            for r in t[1:]:
                c = [x["text"] for x in r]
                if len(c) < 10 or not c[1].isdigit():
                    continue
                f, a = (int(x) for x in c[7].split(":"))
                rows.append({"pos": int(c[1]), "team": nm(c[2]), "p": int(c[3]), "w": int(c[4]), "d": int(c[5]), "l": int(c[6]),
                             "for": f, "against": a, "diff": f - a, "pts": int(c[9].split(":")[0])})
    matches, date = [], None
    for t in tables(get(url + "&displayTyp=gesamt&displayDetail=meetings")):
        head = [c["text"] for c in t[0]]
        if "Heimmannschaft" not in head:
            continue
        for r in t[1:]:
            c = [x["text"] for x in r]
            if len(c) < 7:
                continue
            if re.match(r"\d\d\.\d\d\.\d{4}", c[1]):
                date = c[1]
            tm = re.search(r"\d\d:\d\d", c[2])
            if not date or not tm:
                continue
            when = dt.datetime.strptime(f"{date} {tm.group(0)}", "%d.%m.%Y %H:%M").replace(tzinfo=BERLIN)
            sc = re.match(r"\s*(\d+):(\d+)", c[6])
            matches.append({"when": iso(when), "home": nm(c[4]), "away": nm(c[5]), "score": [int(sc.group(1)), int(sc.group(2))] if sc else None,
                            "status": "finished" if sc else "scheduled"})
    return {"season": "20" + season.replace("/", "-"), "source": {"name": "DTTB click-TT", "url": url},
            "table": {"columns": ["p", "w", "d", "l", "games", "pts"], "groups": [{"name": None, "rows": rows}],
                      "note": "Two points for a win, one for a draw."},
            "matches": matches}


# ---------------------------------------------------------------- T.League (Japan)
TL = "https://tleague.jp"
TL_TEAMS = {   # schedule slug or ranking id -> English name
    "kanazawa": "Kanazawa Port", "12": "Kanazawa Port", "ryukyu": "Ryukyu Asteeda", "4": "Ryukyu Asteeda",
    "km-tokyo": "Kinoshita Meister Tokyo", "2": "Kinoshita Meister Tokyo", "okayama": "Okayama Rivets", "3": "Okayama Rivets",
    "tt-saitama": "T.T Saitama", "1": "T.T Saitama", "shizuoka": "Shizuoka Jade", "11": "Shizuoka Jade",
    "top-nagoya": "Top Otome Pingpongs Nagoya", "6": "Top Otome Pingpongs Nagoya", "np-mallets": "Nippon Paint Mallets", "8": "Nippon Paint Mallets",
    "red-elf": "Nippon Life Red Elf", "7": "Nippon Life Red Elf", "ka-kanagawa": "Kinoshita Abyell Kanagawa", "5": "Kinoshita Abyell Kanagawa",
    "kyoto": "Kyoto Kaguya Rise", "10": "Kyoto Kaguya Rise", "kyushu": "Kyushu Karina", "9": "Kyushu Karina",
}
TOKYO = ZoneInfo("Asia/Tokyo")


def tl_team(links):
    for h in links:
        m = re.search(r"/team/([a-z0-9-]+)/|team\.php\?team=(\d+)", h)
        if m:
            k = m.group(1) or m.group(2)
            return TL_TEAMS.get(k, k)
    return None


def tleague(gender):
    year = dt.date.today().year if dt.date.today().month >= 7 else dt.date.today().year - 1
    rows = []
    t = tables(get(f"{TL}/ranking/index.php?gender={1 if gender == 'm' else 2}&year={year}"))[0]
    for r in t[1:]:
        c = [x["text"] for x in r]
        if len(c) < 11 or not c[0].strip().isdigit():
            continue
        team = tl_team(r[1]["links"]) or c[1]
        f, a = num(c[8]), num(c[9])
        rows.append({"pos": int(c[0]), "team": team, "pts": num(c[2]), "p": num(c[3]), "w": num(c[4]), "l": num(c[6]),
                     "for": f, "against": a, "diff": f - a})
    matches = []
    for t in tables(get(f"{TL}/schedule/?mw={gender}")):
        for r in t:
            c = [x["text"] for x in r]
            if len(c) < 5:
                continue
            d = re.search(r"(\d{4})年\s*(\d\d)月(\d\d)日.*?(\d\d):(\d\d)", c[0], re.S)
            if not d:
                continue
            home, away = tl_team(r[2]["links"]), tl_team(r[4]["links"])
            if not home or not away:
                continue
            when = dt.datetime(*(int(x) for x in d.groups()), tzinfo=TOKYO)
            sc = re.match(r"\s*(\d+)\s*-\s*(\d+)", c[3])
            matches.append({"when": iso(when), "home": home, "away": away, "score": [int(sc.group(1)), int(sc.group(2))] if sc else None,
                            "status": "finished" if sc else "scheduled"})
    return {"season": f"{year}-{str(year + 1)[2:]}", "source": {"name": "T.League", "url": f"{TL}/ranking/"},
            "table": {"columns": ["p", "w", "l", "matches", "pts"], "groups": [{"name": None, "rows": rows}],
                      "note": "Three points for a win (four for a 4-0 win), including wins after the Victory Match, and one for a loss after the Victory Match. The top two reach the play-off final."},
            "matches": matches}


# ---------------------------------------------------------------- Major League Table Tennis (US)
MLTT = "https://web.mltt.com/api"


def mltt():
    teams = json.loads(get(f"{MLTT}/teams"))
    teams = teams.get("data", teams) if isinstance(teams, dict) else teams
    region = {t["name"]: t.get("region") for t in teams}
    out, page = [], 1
    while page < 10:
        d = json.loads(get(f"{MLTT}/matches?limit=100&page={page}"))
        out += d["data"]
        if not d["pagination"].get("hasNextPage"):
            break
        page += 1
    # The season runs from September to April: everything from 1 August of the season's first year
    today = dt.date.today()
    y0 = today.year if today.month >= 8 else today.year - 1
    lo, hi = f"{y0}-08-01", f"{y0 + 1}-08-01"
    season = f"{y0}-{str(y0 + 1)[2:]}"
    now = dt.datetime.now(UTC)
    matches, rec = [], {}
    for m in out:
        if not (lo <= m.get("date", "") < hi):
            continue
        h, a = m["team1"]["name"], m["team2"]["name"]
        ph, pa = m["team1"].get("points"), m["team2"].get("points")
        when = dt.datetime.fromisoformat(m["startDateTime"].replace("Z", "+00:00"))
        done = ph is not None and pa is not None and (ph != pa or ph > 0)
        status = "finished" if done and when < now - dt.timedelta(hours=3) else "live" if done else "scheduled"
        matches.append({"when": iso(when), "home": h, "away": a, "score": [ph, pa] if done else None, "status": status, "venue": m.get("city")})
        if status == "finished":
            for t, us, them in ((h, ph, pa), (a, pa, ph)):
                r = rec.setdefault(t, {"team": t, "p": 0, "w": 0, "l": 0, "for": 0, "against": 0})
                r["p"] += 1; r["w"] += us > them; r["l"] += us < them; r["for"] += us; r["against"] += them
    for t in region:
        rec.setdefault(t, {"team": t, "p": 0, "w": 0, "l": 0, "for": 0, "against": 0})
    groups = []
    for g in ("East", "West"):
        rows = sorted((r for r in rec.values() if region.get(r["team"]) == g), key=lambda r: (-r["w"], r["l"], -(r["for"] / max(1, r["for"] + r["against"]))))
        for i, r in enumerate(rows, 1):
            r.update(pos=i, diff=r["for"] - r["against"])
        groups.append({"name": f"{g} Division", "rows": rows})
    return {"season": season, "source": {"name": "MLTT", "url": "https://www.mltt.com/league/standings"},
            "table": {"columns": ["p", "w", "l", "points"], "groups": groups,
                      "note": "Eleven's table from MLTT's published results: wins first, then share of points won."},
            "matches": matches}


# ---------------------------------------------------------------- British Clubs League (Table Tennis England)
# Fixtures and tables live on british.ttleagues.com. Its API answers on the old Azure address (the front-door one
# refuses scripts) with the site's host as the Tenant header. Each season is a new competition: update BCL_DIV
# with the Premier Division ids (API: competitions/all, then competitions/<id>/divisions).
TTL_API = "https://ttleagues-api.azurewebsites.net/api/"
BCL_DIV = {"bcl-men": (4527, 12800, "Senior British Club League 2026-27"), "bcl-women": (4589, 13039, "Womens British Club League 2026/27")}


def ttl(path):
    req = urllib.request.Request(TTL_API + path, headers={"User-Agent": UA, "Tenant": "british.ttleagues.com", "Entry": "1",
                                                          "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read().decode("utf-8"))


def bcl(k):
    comp, div, season_name = BCL_DIV[k]
    st = ttl(f"divisions/{div}/standings")
    rows = [{"pos": r["position"], "team": r["name"].strip(), "p": r["played"], "w": r["won"], "d": r["drawn"], "l": r["lost"],
             "for": r["setsFor"], "against": r["setsAgainst"], "diff": r["setsFor"] - r["setsAgainst"], "pts": r["points"]} for r in st]
    names = {r["entrantId"]: r["name"].strip() for r in st}   # fixtures use the entry's own name; the table's is the one shown
    nm = lambda side: names.get(side.get("id"), side["name"].strip())
    d = ttl(f"divisions/{div}/matches")
    ms = [m for g in d.get("groups", []) for m in g.get("matches", [])] + d.get("matches", [])
    matches, seen = [], set()
    for m in ms:
        if m["id"] in seen or m.get("bye"):
            continue
        seen.add(m["id"])
        when = m.get("time") or m.get("date")
        if not when or not m.get("home") or not m.get("away"):
            continue
        done = bool(m.get("hasResults") or m.get("approved") or m.get("submitted"))
        h, a = m["home"].get("score"), m["away"].get("score")
        matches.append({"when": iso(dt.datetime.fromisoformat(when.replace("Z", "+00:00"))), "home": nm(m["home"]),
                        "away": nm(m["away"]), "score": [h, a] if done and h is not None and a is not None else None,
                        "status": "finished" if done and h is not None else "scheduled"})
    # The league meets at weekend gatherings: label each match by its weekend ("Weekend 2")
    wk = lambda w: (dt.date.fromisoformat(w[:10]) - dt.timedelta(days=(dt.date.fromisoformat(w[:10]).weekday() - 5) % 7)).isoformat()
    order = sorted({wk(x["when"]) for x in matches})
    for x in matches:
        x["round"] = f"Weekend {order.index(wk(x['when'])) + 1}"
    yrs = re.search(r"(\d{4})\D(\d{2,4})", season_name)
    return {"season": f"{yrs[1]}-{yrs[2][-2:]}" if yrs else "", "source": {"name": "Table Tennis England, British Clubs League", "url": f"https://british.ttleagues.com/league/{comp}/division/{div}"},
            "table": {"columns": ["p", "w", "d", "l", "matches", "pts"], "groups": [{"name": "Premier Division", "rows": rows}],
                      "note": "Points as published by the league."},
            "matches": matches}


# ---- KTTP (Korea Professional Table Tennis League): kttp.kr, the federation's own schedule, results and ranking pages.
# A series of individual tournaments, not a round robin: the "table" is KTTP's season ranking, the matches are the
# men's and women's singles from each series and the Finals. Names are romanised (WTT spellings where the player is
# in data/players/wtt.json, else Revised Romanisation; KTTP_NAMES for the rest).
KTTP = "https://www.kttp.kr/bbs/board.php"
KTTP_TEAMS = {"국군체육부대": "Korea Armed Forces (Sangmu)", "미래에셋증권": "Mirae Asset Securities", "보람할렐루야": "Boram Hallelujah",
              "세아": "SeAH", "세아탁구단": "SeAH", "화성도시공사": "Hwaseong Urban Development Corp.", "한국마사회": "Korea Racing Authority", "대한항공": "Korean Air"}
KTTP_NAMES = {"유시우": "Yoo Siwoo", "이시온": "Lee Zion", "장우진": "Jang Woojin", "이은혜": "Lee Eunhye", "신유빈": "Shin Yubin", "최효주": "Choi Hyojoo",
              "남성빈": "Nam Seongbeen", "김병현": "Kim Byunghyeon"}
_RR_I = ["g", "kk", "n", "d", "tt", "r", "m", "b", "pp", "s", "ss", "", "j", "jj", "ch", "k", "t", "p", "h"]
_RR_V = ["a", "ae", "ya", "yae", "eo", "e", "yeo", "ye", "o", "wa", "wae", "oe", "yo", "u", "wo", "we", "wi", "yu", "eu", "ui", "i"]
_RR_F = ["", "k", "k", "k", "n", "n", "n", "t", "l", "l", "l", "l", "l", "l", "l", "l", "m", "p", "p", "t", "t", "ng", "t", "t", "k", "t", "p", "t"]
_SUR = {"이": "Lee", "박": "Park", "김": "Kim", "최": "Choi", "정": "Jung", "조": "Cho", "장": "Jang", "윤": "Yoon", "임": "Lim", "유": "Yoo", "신": "Shin",
        "오": "Oh", "한": "Han", "서": "Seo", "강": "Kang", "우": "Woo", "안": "An", "양": "Yang", "길": "Gil", "황": "Hwang", "백": "Baek", "남": "Nam",
        "허": "Heo", "지": "Ji", "심": "Shim", "문": "Moon", "권": "Kwon", "배": "Bae", "노": "Noh", "호": "Ho", "변": "Byun", "류": "Ryu", "전": "Jeon",
        "홍": "Hong", "송": "Song", "고": "Ko", "성": "Sung", "주": "Joo", "차": "Cha", "구": "Koo", "곽": "Kwak", "민": "Min", "하": "Ha", "엄": "Eom"}
_KOR = None


def _syl(c):
    n = ord(c) - 0xAC00
    return c if not 0 <= n < 11172 else _RR_I[n // 588] + _RR_V[(n % 588) // 28] + _RR_F[n % 28]


def _knorm(x):
    x = x.lower().replace(" ", "").replace("-", "")
    for a, b in (("oo", "u"), ("ee", "i"), ("lee", "i"), ("yoon", "yun"), ("yoo", "yu"), ("choi", "choe"), ("shin", "sin"), ("shim", "sim"), ("woo", "u"),
                 ("jung", "jeong"), ("cho", "jo"), ("lim", "im"), ("kwon", "gwon"), ("kang", "gang"), ("park", "bak"), ("kim", "gim"), ("noh", "no"),
                 ("moon", "mun"), ("byun", "byeon"), ("ryu", "yu"), ("hyun", "hyeon"), ("sung", "seong"), ("oh", "o")):
        x = x.replace(a, b)
    return x


def kname(k):
    """A Korean player's name in English: WTT's spelling where WTT knows the player, else Revised Romanisation."""
    global _KOR
    k = k.strip()
    if k in KTTP_NAMES:
        return KTTP_NAMES[k]
    if not re.fullmatch(r"[가-힣]{2,4}", k):
        return k
    rr = f"{_SUR.get(k[0], _syl(k[0]).capitalize())} {''.join(_syl(c) for c in k[1:]).capitalize()}"
    if _KOR is None:
        _KOR = {}
        try:
            for v in json.load(open(os.path.join(ROOT, "data", "players", "wtt.json"), encoding="utf-8")).values():
                if v.get("org") == "KOR" and " " in v.get("name", ""):
                    s_, g_ = v["name"].split(" ", 1)
                    disp = f"{s_.title()} {g_.replace(' ', '').title()}"
                    _KOR.setdefault(_knorm(disp), disp)
        except Exception:
            pass
    return _KOR.get(_knorm(rr), rr)


def kcomp(name):
    """'2026 KTTP 총재배 프로탁구리그 시리즈2' -> 'Series 2 (group stage)'; '...본선' -> 'Series 2'; FINALS -> 'Finals'."""
    if re.search(r"(?i)final", name):
        return "Finals"
    m = re.search(r"(?i)(?:시리즈|series)\s*(\d)", name)
    base = f"Series {m.group(1)}" if m else re.sub(r"^\d{4}\s*", "", name)
    return base if "본선" in name or not m or "-토너먼트" in name else base + " (group stage)"


def kround(r):
    r = r.strip()
    m = re.match(r"(\d+)강", r)
    if m:
        n = int(m.group(1))
        return {2: "Final", 4: "Semi-final", 8: "Quarter-final"}.get(n, f"Round of {n}")
    if "준결승" in r:
        return "Semi-final"
    if "결승" in r:
        return "Final"
    m = re.match(r"([A-Z\d]+)조", r)
    if m:
        return f"Group {m.group(1)}"
    if "동일팀" in r:   # same-club pairings, played first in a group
        return "Same-club match"
    return f"Round {r}" if r.isdigit() else r


def _ktext(x):
    return html.unescape(re.sub(r"<[^>]+>", " ", x)).split()


def kttp_schedule(cid, item):
    """One competition's singles schedule: [{date, time, status, kind, round, p1, p2, t1, t2, venue}]."""
    page = get(f"{KTTP}?bo_table=lgschedule&competition_id={cid}&home_jongmok1_id={item}")
    body = page[page.find('id="scheduleList"'):]
    body = body[:body.find("</tbody>")]
    out, date, time_ = [], None, None
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", body, re.S):
        tds = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)
        for td in tds:
            t = " ".join(_ktext(td))
            if re.fullmatch(r"\d{1,2}월\s*\d{1,2}일", t):
                date = t
            elif re.fullmatch(r"\d{1,2}:\d{2}\s*~\s*\d{1,2}:\d{2}", t):
                time_ = t.split("~")[0].strip()
        p1 = re.search(r'sche_player1_name">\s*([^<]*?)\s*<', tr)
        p2 = re.search(r'sche_player2_name">\s*([^<]*?)\s*<', tr)
        if not (p1 and p2 and date):
            continue
        logos = re.findall(r"team_logo/([^./']+)\.png", tr)
        rounds = re.findall(r'td_round">\s*([^<]*?)\s*<', tr)
        st = re.search(r"t_table_no'>([^<]*)<", tr)
        venue = re.search(r'td_place[^>]*>.*?<p[^>]*>\s*([^<]*?)\s*<', tr, re.S)
        kind = re.sub(r"\s+", "", rounds[0]) if rounds else ""
        if kind not in ("남자단식", "여자단식"):   # the site's filter lets some doubles and team rows through
            continue
        out.append({"date": date, "time": time_, "status": st.group(1).strip() if st else "", "kind": rounds[0] if rounds else "", "round": rounds[1] if len(rounds) > 1 else "",
                    "p1": p1.group(1), "p2": p2.group(1), "t1": logos[0] if logos else "", "t2": logos[1] if len(logos) > 1 else "", "venue": venue.group(1) if venue else ""})
    return out


def kttp_results(names):
    """{(competition, frozenset(players)): (scores by player, games, status)} from the results pages, newest first,
    stopping once a page holds none of the competitions in names."""
    res = {}
    key = lambda x: re.sub(r"\s+", "", x)
    want = {key(n) for n in names}
    for pg in range(1, 60):
        page = get(f"{KTTP}?bo_table=cp_result&page={pg}")
        blocks = page.split('class="game-div_container result_page"')[1:]
        if not blocks:
            break
        hit = False
        for b in blocks:
            comp = re.search(r'game-div_info_div_entry_span">\s*([^<|]*?)\s*\|', b)
            if not comp or key(comp.group(1)) not in want:
                continue
            hit = True
            st = re.search(r"</i>\s*([^<]*?)\s*</span>", b)
            sides = []
            for half in re.split(r'game-div_result_div_player2', b)[:2]:
                nm = re.search(r'player_name">\s*([^<]*?)\s*<', half)
                nums = re.findall(r"<span[^>]*>\s*(\d+)\s*</span>", half[half.find("player_name"):]) if nm else []
                sides.append((nm.group(1) if nm else "", [int(x) for x in nums]))
            if not all(n for n, _ in sides):
                continue
            pl = [re.sub(r"\s+", "", n) for n, _ in sides]   # "이다은(한국마사회)": name and club, as two players can share a name
            sets = [v[0] if v else 0 for _, v in sides]
            g1, g2 = sides[0][1][1:], sides[1][1][1:]
            games = [[a, b_] for a, b_ in zip(g1, g2)]
            res[(key(comp.group(1)), frozenset(pl))] = ({pl[0]: sets[0], pl[1]: sets[1]}, {pl[0]: 0, pl[1]: 1}, games, st.group(1).strip() if st else "")
        if not hit and pg > 1:
            break
    return res


def kttp_ranking(item):
    page = get(f"{KTTP}?bo_table=ranking&home_jongmok1_id={item}")
    rows, pos = [], 0
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S):
        c = [" ".join(_ktext(td)) for td in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
        c = [x for x in c if x]
        if len(c) == 4 and c[0].isdigit() and c[3].isdigit():
            pos = int(c[0]); c = c[1:]
        elif len(c) == 3 and c[2].isdigit():
            pass
        else:
            continue
        rows.append({"pos": pos, "team": kwho(c[0], c[1]), "club": KTTP_TEAMS.get(c[1], c[1]), "pts": int(c[2])})
    return rows


# KTTP knockout draws: each competition's bracket page (page.php?hid=tournament2) names the winner, runner-up and
# semi-finalists and holds the whole draw as a JS array. Ids are fixed per draw; new ones are found by scanning on.
KTTP_DRAWS = {27: (89, 90), 31: (91, 92), 33: (93, 94), 34: (95, 96), 35: (106, 107)}   # competition -> (men's, women's singles draw)
KTTP_PAGE = "https://www.kttp.kr/bbs/page.php?hid=tournament2&bo_table=tournament&competition_id={c}&tournament_id={t}"


def _kwho_s(raw):
    m = re.match(r"\s*([가-힣]{2,4})\s*(?:\(([^)]*)\))?", raw or "")
    return kwho(m.group(1), (m.group(2) or "").strip()) if m else (raw or "").strip()


def kttp_draw(cid, tid):
    page = get(KTTP_PAGE.format(c=cid, t=tid))
    if "tournamentData" not in page:
        return None
    one = lambda cls: [_kwho_s(x) for x in re.findall(cls + r'">[^<]*</span>\s*<span>([^<]*)', page)[:1]]
    third = []
    for x in re.findall(r'class="winner_3rd[^"]*"[^>]*>([^<]*)', page):
        n = _kwho_s(x)
        if n not in third:
            third.append(n)
    data = re.search(r"win\.tournamentData = (\[.*?\])\s*;", page, re.S)
    rounds = []
    if data:
        try:
            arr = json.loads(data.group(1).replace("&nbsp;", ""))
        except ValueError:
            arr = []
        for ri, games in enumerate(arr[:-1]):
            n = len(games)
            title = {1: "Final", 2: "Semi-finals", 4: "Quarter-finals"}.get(n, f"Round of {2 * n}")
            ms = []
            for g in games:
                if len(g) != 2 or not all((x.get("name") or "").strip() for x in g):
                    continue
                a, b = g
                sa, sb = [int(str(x.get("score") or 0) or 0) for x in (a, b)]
                if sa == sb == 0:
                    continue
                ms.append({"home": _kwho_s(a["name"]), "away": _kwho_s(b["name"]), "score": [sa, sb]})
            if ms:
                rounds.append({"name": title, "matches": ms})
    return {"champion": one("winner_status_txt")[0] if one("winner_status_txt") else None,
            "runner_up": (one("winner_status_2_txt") or [None])[0], "third": third, "rounds": rounds}


def kttp_events(gender, comps, label):
    out = []
    for cid, cname in comps:
        pair = KTTP_DRAWS.get(int(cid))
        if not pair:
            continue
        d = kttp_draw(cid, pair[0 if gender == "m" else 1])
        if d and d["champion"]:
            out.append({"name": label[cid], "champion": d["champion"], "runner_up": d["runner_up"], "third": d["third"], "rounds": d["rounds"]})
    return out


_KTTP = {}
KTTP_SHORT = {"국군체육부대": "Sangmu", "미래에셋증권": "Mirae Asset", "보람할렐루야": "Boram", "세아": "SeAH", "세아탁구단": "SeAH", "화성도시공사": "Hwaseong",
              "한국마사회": "KRA", "대한항공": "Korean Air"}
KTTP_TWINS = {"이다은"}   # names two players share this season: the club goes in brackets


def kwho(name, club):
    return f"{kname(name)} ({KTTP_SHORT.get(club, KTTP_TEAMS.get(club, club))})" if name in KTTP_TWINS else kname(name)


def kttp(gender):
    """KTTP men's (133) or women's (134) singles: season ranking as the table, every series match as the matches."""
    item = 133 if gender == "m" else 134
    if "comps" not in _KTTP:
        page = get(f"{KTTP}?bo_table=lgschedule")
        comps = re.findall(r'<option\s+value="(\d+)"[^>]*>\s*((?:19|20)\d\d[^<]*?)\s*</option>', page)
        year = max(c[1][:4] for c in comps)
        _KTTP["year"] = year
        _KTTP["comps"] = [(cid, html.unescape(n)) for cid, n in comps if n.startswith(year)]
        _KTTP["res"] = kttp_results([n for _, n in _KTTP["comps"]])
    year, kst = _KTTP["year"], ZoneInfo("Asia/Seoul")
    squash = lambda x: re.sub(r"\s+", "", x)
    label = {}
    for cid, cname in _KTTP["comps"]:
        lab = kcomp(cname)
        if lab.startswith("2") or not lab.startswith(("Series", "Finals")):   # "KTTP 총재배 프로탁구리그 본선": the main draw of the numbered series it shares a name with
            stem = squash(cname).replace("본선", "")
            sib = next((n for _, n in _KTTP["comps"] if n != cname and squash(n).startswith(stem) and re.search(r"(?i)(?:시리즈|series)\s*\d", n)), None)
            lab = kcomp(sib).replace(" (group stage)", "") if sib else lab
        label[cid] = lab.replace(" (group stage)", "")
    matches = []
    for cid, cname in _KTTP["comps"]:
        for r in kttp_schedule(cid, item):
            mo, da = map(int, re.findall(r"\d+", r["date"]))
            hh, mi = map(int, r["time"].split(":")) if r["time"] else (12, 0)
            when = dt.datetime(int(year), mo, da, hh, mi, tzinfo=kst).astimezone(UTC).strftime("%Y-%m-%dT%H:%M:00Z")
            k1, k2 = f'{r["p1"]}({r["t1"]})', f'{r["p2"]}({r["t2"]})'
            got = _KTTP["res"].get((re.sub(r"\s+", "", cname), frozenset((k1, k2))))
            done = "종료" in r["status"] or (got and "종료" in got[3])
            live = not done and (("경기중" in r["status"]) or (got and "경기중" in got[3]))
            score = [got[0].get(k1, 0), got[0].get(k2, 0)] if got else None
            if got and not done and not live:
                score = None
            m = {"singles": True, "when": when, "home": kwho(r["p1"], r["t1"]), "away": kwho(r["p2"], r["t2"]), "score": score if (done or live) else None,
                 "status": "finished" if done and score else "live" if live else "scheduled",
                 "round": (f"{label[cid]} group stage, {kround(r['round'])}" if re.fullmatch(r"\d+|[A-Z\d]+조|동일팀.*", r["round"].strip())
                           else f"{label[cid]}, {kround(r['round']).lower()}")}
            if m["status"] == "scheduled" and when < (dt.datetime.now(UTC) - dt.timedelta(days=2)).strftime("%Y-%m-%dT%H:%M"):
                continue   # long past with no result: not played (a withdrawal), so not a fixture
            if not r["time"]:
                m["date_only"] = True
            if got and got[2]:
                flip = got[1][k1] == 1
                m["games"] = [f"{b}-{a}" if flip else f"{a}-{b}" for a, b in got[2] if a or b]
            matches.append(m)
    rows = kttp_ranking(item)
    return {"season": year, "source": {"name": "KTTP", "url": "https://www.kttp.kr"},
            "table": {"columns": ["club", "pts"], "who": "Player", "groups": [{"name": None, "rows": rows}],
                      "note": "KTTP's season ranking: points from each series, with the top 16 qualifying for the Finals."},
            "matches": matches}


SOURCES = {"bcl-men": lambda: bcl("bcl-men"), "bcl-women": lambda: bcl("bcl-women"), "ttbl": ttbl, "dttbl-women": dttbl_women, "tleague-men": lambda: tleague("m"), "tleague-women": lambda: tleague("w"), "mltt": mltt, "kttp-men": lambda: kttp("m"), "kttp-women": lambda: kttp("w")}


def kttp_due(k):
    """KTTP fetches about 40 pages, so run it once a day (03:00 UTC) unless matches are on within two days."""
    now = dt.datetime.now(UTC)
    if now.hour == 3:
        return True
    try:
        ms = json.load(open(os.path.join(OUT, f"{k}.json"), encoding="utf-8")).get("matches") or []
    except Exception:
        return True
    lo, hi = (now - dt.timedelta(days=1)).strftime("%Y-%m-%dT%H"), (now + dt.timedelta(days=2)).strftime("%Y-%m-%dT%H")
    return any(lo <= (m.get("when") or "") <= hi and m.get("status") != "finished" for m in ms)


def main(which):
    os.makedirs(OUT, exist_ok=True)
    bad = 0
    for k in which or SOURCES:
        if k.startswith("kttp") and not which and not kttp_due(k):
            continue
        try:
            d = SOURCES[k]()
        except Exception as e:   # keep the last good file
            print(f"{k}: failed, {e}")
            bad += 1
            continue
        if not d["table"]["groups"] or not any(g["rows"] for g in d["table"]["groups"]):
            print(f"{k}: no table, keeping the last file")
            bad += 1
            continue
        d["matches"].sort(key=lambda m: m["when"])
        path = os.path.join(OUT, f"{k}.json")
        if k.startswith("kttp") and os.path.exists(path):   # a page that half-loaded must not wipe the season: keep the last good matches
            prev = json.load(open(path, encoding="utf-8")).get("matches") or []
            if len(d["matches"]) < 0.8 * len(prev):
                print(f"{k}: only {len(d['matches'])} matches parsed against {len(prev)} kept, keeping the old matches")
                d["matches"] = prev
            pe = json.load(open(path, encoding="utf-8")).get("events") or []
            if len(d.get("events") or []) < len(pe):   # same for the champions and draws
                print(f"{k}: {len(d.get('events') or [])} events fetched against {len(pe)} kept, keeping the old events")
                d["events"] = pe
        sq = d.pop("_squad", None)
        if sq:   # the club page's Squads section reads data/clubs/squads/<id>.json
            os.makedirs(os.path.join(OUT, "squads"), exist_ok=True)
            sp = os.path.join(OUT, "squads", f"{k}.json")
            old_sq = json.load(open(sp, encoding="utf-8")) if os.path.exists(sp) else {}
            new_sq = {"id": k, "auto": True, "updated": old_sq.get("updated"), "source": d["source"], **sq}
            if {**old_sq, "updated": None} != {**new_sq, "updated": None}:
                new_sq["updated"] = dt.datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:00Z")
                json.dump(new_sq, open(sp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        path = os.path.join(OUT, f"{k}.json")
        old = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
        new = {"id": k, "auto": True, "updated": old.get("updated"), **d}
        if {**old, "updated": None} != {**new, "updated": None}:
            new["updated"] = dt.datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:00Z")
            json.dump(new, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            print(f"{k}: {sum(len(g['rows']) for g in d['table']['groups'])} teams, {len(d['matches'])} matches")
        else:
            print(f"{k}: unchanged")
    return bad


if __name__ == "__main__":
    sys.exit(1 if main(sys.argv[1:]) == len(sys.argv[1:] or SOURCES) else 0)
