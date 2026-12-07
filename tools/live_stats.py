"""Context figures for live matches, worked out once per build so the live scores never do any sums.

From Eleven's match database (data/matches/<year>.json, senior singles since 2021) it counts, for best-of-five and
best-of-seven matches, how often a player who is behind in games goes on to win from each score (0-1, 0-2, 1-2 ...),
and how often the winner of the first game wins the match. Output: data/live-stats.json, a few hundred bytes, which
build_events inlines into each event page's live section. Called from build_site.py; also runs on its own.
"""
import glob, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "live-stats.json")


def games(m):
    """[(a, b), ...] game scores, or None for a walkover or a match with no game scores."""
    out = []
    for g in (m.get("g") or "").split(","):
        try:
            a, b = (int(x) for x in g.split("-"))
        except ValueError:
            return None
        out.append((a, b))
    return out or None


def build():
    tally = {}   # (best_of, "lead-trail") -> [matches, trailing player won]
    first = {}   # best_of -> [matches, first-game winner won]
    years = []
    for f in sorted(glob.glob(os.path.join(ROOT, "data", "matches", "20[0-9][0-9].json"))):
        years.append(int(os.path.basename(f)[:4]))
        for m in json.load(open(f, encoding="utf-8")):
            if m.get("k") not in ("MS", "WS") or m.get("w") not in (0, 1):
                continue
            gs = games(m)
            s = m.get("s") or []
            if not gs or len(s) != 2 or max(s) not in (3, 4) or len(gs) != sum(s):
                continue
            bo = 2 * max(s) - 1
            w = m["w"]
            if sum(1 for a, b in gs if (a > b) == (w == 0)) != max(s):
                continue   # game scores that don't add up to the result
            ga = gb = 0
            seen = set()
            for a, b in gs[:-1]:
                ga, gb = ga + (a > b), gb + (b > a)
                if ga == gb or (ga, gb) in seen:
                    continue
                seen.add((ga, gb))
                lead, trail = max(ga, gb), min(ga, gb)
                trailer = 0 if ga < gb else 1
                t = tally.setdefault((bo, f"{lead}-{trail}"), [0, 0])
                t[0] += 1
                t[1] += w == trailer
            fw = 0 if gs[0][0] > gs[0][1] else 1
            f1 = first.setdefault(bo, [0, 0])
            f1[0] += 1
            f1[1] += fw == w
    pct = lambda a, b: round(100 * b / a, 1) if a else None
    out = {"from": min(years) if years else None, "to": max(years) if years else None, "what": "senior singles in Eleven's database"}
    for bo in (5, 7):
        out[f"bo{bo}"] = {
            "matches": first.get(bo, [0])[0],
            "first_game": pct(*first.get(bo, [0, 0])),
            "comeback": {k: {"n": v[0], "pct": pct(*v)} for (b, k), v in sorted(tally.items()) if b == bo and v[0] >= 50},
        }
    json.dump(out, open(OUT, "w", encoding="utf-8"), indent=1)
    return out


if __name__ == "__main__":
    print(json.dumps(build(), indent=1))
