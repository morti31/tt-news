"""China Super League individual statistics from tabletennis.media (men only: it publishes no women's table).

Writes data/clubs/stats/cttsl-men.json: {"id", "source": {"name", "url"}, "updated", "season", "players": [{"rank", "name", "wl": [w, l], "dif", "pct"}]}
Run daily by .github/workflows/club-sync.yml (the squads step). One request. Keeps the last good file if the page
comes back without the table. Shown on /clubs/cttsl.html (Player statistics) and on each player's profile (Club tab).
"""
import json, os, re, html, sys, datetime as dt, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEASON = dt.date.today().year
URL = f"https://tabletennis.media/tournaments/{SEASON}-chinese-super-league/"
OUT = os.path.join(ROOT, "data", "clubs", "stats", "cttsl-men.json")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"


def clean(x):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", x))).strip()


def parse(s):
    i = s.find("INDIVIDUAL STATISTICS")
    if i < 0:
        return []
    g = s[i:i + 200000]
    g = g[:g.find("</div>")]
    cols = [[clean(c) for c in p.split("<br>")] for p in re.findall(r"<p[^>]*>(.*?)</p>", g, re.S)]
    head = {c[0].upper(): c[1:] for c in cols if c}
    names, wl, dif, pct = head.get("PLAYER"), head.get("W/L"), head.get("DIF"), head.get("WIN %")
    if not names or not wl or len(names) != len(wl):
        return []
    out = []
    for n, (name, w) in enumerate(zip(names, wl)):
        m = re.match(r"(\d+)\s*[-–]\s*(\d+)", w)
        if not name or not m:
            continue
        out.append({"rank": n + 1, "name": name, "wl": [int(m[1]), int(m[2])],
                    "dif": int(m[1]) - int(m[2]), "pct": round(100 * int(m[1]) / max(1, int(m[1]) + int(m[2])))})
    return out


def main(path=None):
    if path:
        s = open(path, encoding="utf-8").read()
    else:
        with urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": UA}), timeout=40) as r:
            s = r.read().decode("utf-8", "replace")
    rows = parse(s)
    if not rows:
        print("csl stats: no table, keeping the last file")
        return
    old = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    new = {"id": "cttsl-men", "season": SEASON, "source": {"name": "tabletennis.media", "url": URL},
           "updated": old.get("updated"), "note": "Individual win-loss records as tabletennis.media publishes them.", "players": rows}
    if {**old, "updated": None} != {**new, "updated": None}:
        new["updated"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:00Z")
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        json.dump(new, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"csl stats: {len(rows)} players")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
