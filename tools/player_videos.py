"""Videos for player profiles: World Table Tennis YouTube uploads whose titles name a player with a profile.

Archive: data/players/videos.json, newest first ({"id", "title", "channel", "date", "players": [profile names]}),
kept to the latest 40 per player so the file stays small.

Two modes (both GitHub Actions only, no API key; the repo is public, so the minutes are free):
  python3 tools/player_videos.py            every run of chop-videos.yml (every 3 hours): WTT's feed, the latest
                                             15 uploads, matched against every profile name. One request.
  python3 tools/player_videos.py --search   on the 1st of each month: searches the channel for the top 100 men and
                                             top 100 women, to catch videos the feed missed on busy event days and
                                             older ones. About 200 requests, with pauses (around 6 minutes).
Matching: every word of the player's name must be in the title ("Wang Chuqin vs Lin Shidong | MS F"). Where one
matched name sits inside a longer one in the same title (Lin Yun inside Lin Yun-Ju), only the longer counts.
"""
import json, os, sys, re, time, html, unicodedata
import chop_videos as cv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "players", "videos.json")
CHANNELS = [{"name": "World Table Tennis", "handle": "@WTTGlobal", "id": "UC9ckyA_A3MfXUa0ttxMoIZw"}]
KEEP = 40


def words(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return frozenset(re.findall(r"[a-z]+", s))


def names():
    """Every player with a profile: the bio files in data/players (one per profiled player) and the rankings."""
    import glob
    prof = []
    for f in glob.glob(os.path.join(ROOT, "data", "players", "*.json")):
        try:
            n = json.load(open(f, encoding="utf-8")).get("name")
        except Exception:
            continue
        if isinstance(n, str):
            prof.append(n)
    r = json.load(open(os.path.join(ROOT, "data", "rankings.json"), encoding="utf-8"))
    prof += [x["name"] for g in ("men", "women") for x in r.get(g, [])]
    out = {}
    for n in prof:
        w = words(n)
        if len(w) >= 2:
            out.setdefault(w, n)
    return out


def match(title, idx):
    t = words(title)
    hit = [(w, n) for w, n in idx.items() if w <= t]
    return sorted({n for w, n in hit if not any(w < w2 for w2, _ in hit)})


def top(n=100):
    r = json.load(open(os.path.join(ROOT, "data", "rankings.json"), encoding="utf-8"))
    out = []
    for g in ("men", "women", "M", "W", "MS", "WS"):
        rows = r.get(g) if isinstance(r, dict) else None
        if isinstance(rows, dict):
            rows = rows.get("rows") or rows.get("players")
        if rows:
            out += [x.get("name") for x in rows[:n] if x.get("name")]
    return out


def main(search):
    idx = names()
    have = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else []
    by_id = {v["id"]: v for v in have}
    added = 0
    for ch in CHANNELS:
        found = {}
        try:
            for v in cv.feed(ch["id"]):
                found[v["id"]] = v
        except Exception as err:
            print("feed", err)
        if search:
            for p in top():
                try:
                    for v in cv.search(ch["handle"], p):
                        found.setdefault(v["id"], v)
                except Exception as err:
                    print("search", p, err)
                time.sleep(1.5)
        for vid, v in found.items():
            title = html.unescape(v["title"])
            ps = match(title, idx)
            if not ps:
                continue
            if vid in by_id:
                x = by_id[vid]
                x["players"] = sorted(set(x["players"]) | set(ps))
                if x.get("approx") and v.get("date"):
                    x["date"] = v["date"]; x.pop("approx", None)
                continue
            d, approx = v.get("date"), False
            if not d:
                d, approx = cv.from_ago(v.get("ago")), True
            if not d:
                continue
            by_id[vid] = {"id": vid, "title": title, "channel": ch["name"], "date": d, "players": ps}
            if approx:
                by_id[vid]["approx"] = True
            added += 1
    allv = sorted(by_id.values(), key=lambda v: v["date"], reverse=True)
    count, keep = {}, []
    for v in allv:   # the latest KEEP per player; a video stays while any of its players still needs it
        need = [p for p in v["players"] if count.get(p, 0) < KEEP]
        for p in v["players"]:
            count[p] = count.get(p, 0) + 1
        if need:
            keep.append(v)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(keep, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    open(OUT, "a").write("\n")
    print(f"player videos: {added} new, {len(keep)} kept, {len(count)} players")


if __name__ == "__main__":
    main("--search" in sys.argv)
