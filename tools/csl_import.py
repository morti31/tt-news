"""One-off import of China Super League singles results from a workbook of 11EDGE's tournament pages.

Usage: python3 tools/csl_import.py <workbook.xlsx>
Writes data/clubs/singles/cttsl-men.json and cttsl-women.json:
  {"id", "source": {"name": "11EDGE", "url"}, "note", "matches": [{"when", "home", "away", "score": [a, b], "games": ["11-9", ...]}]}
Player names are put in the order the squads use (Family Given), so profiles link. Matches without game scores keep an empty list.
Credited as 11EDGE, with the page address (UPDATE.md, "Results beyond WTT").
"""
import json, os, re, sys, unicodedata, datetime as dt
import openpyxl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URLS = {"Men": "https://11edge.io", "Women": "https://11edge.io"}


def key(n):
    n = unicodedata.normalize("NFKD", n or "").encode("ascii", "ignore").decode().lower()
    return " ".join(sorted(re.findall(r"[a-z]+", n)))


def main(path):
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb["All Matches"]
    head = [c.value for c in ws[1]]
    ix = {h: i for i, h in enumerate(head)}
    out = {"Men": [], "Women": []}
    for r in ws.iter_rows(min_row=2, values_only=True):
        if not r[ix["Gender"]]:
            continue
        g = r[ix["Gender"]]
        d, t = r[ix["Date (UTC)"]], r[ix["Time (UTC)"]]
        when = dt.datetime.combine(d.date() if hasattr(d, "date") else d, t).strftime("%Y-%m-%dT%H:%M:00Z")
        a, b = (int(x) for x in str(r[ix["Match score (home-away)"]]).split("-"))
        games = [r[ix[f"Set {i}"]] for i in range(1, 8) if r[ix[f"Set {i}"]]]
        out[g].append({"when": when, "home": r[ix["Home player"]], "away": r[ix["Away player"]], "score": [a, b], "games": games})
    for g, ms in out.items():
        cid = "cttsl-men" if g == "Men" else "cttsl-women"
        sq = json.load(open(os.path.join(ROOT, "data", "clubs", "squads", f"{cid}.json"), encoding="utf-8"))
        canon = {key(p["name"]): p["name"] for t in sq["teams"] for p in t["players"]}
        for m in ms:
            for s in ("home", "away"):
                m[s] = canon.get(key(m[s]), m[s])
        ms.sort(key=lambda m: m["when"])
        doc = {"id": cid, "source": {"name": "11EDGE", "url": URLS[g]},
               "note": "Singles matches recorded on 11EDGE's tournament page. Some matches carry the match score only, without game scores.", "matches": ms}
        os.makedirs(os.path.join(ROOT, "data", "clubs", "singles"), exist_ok=True)
        json.dump(doc, open(os.path.join(ROOT, "data", "clubs", "singles", f"{cid}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(cid, len(ms), "matches,", sum(1 for m in ms if m["games"]), "with game scores,", len({k for m in ms for k in (m['home'], m['away']) if key(k) not in canon}), "names not in squads")


if __name__ == "__main__":
    main(sys.argv[1])
