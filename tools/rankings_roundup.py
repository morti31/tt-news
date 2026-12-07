"""Facts for the weekly rankings roundup, from data/rankings.json and last week's copy in git history.

Run by the news run (UPDATE.md, "Weekly rankings roundup"): python3 tools/rankings_roundup.py [--json]
Prints the week's changes for men and women: number one, moves inside the top 10, new top-10, top-50 and top-100 names,
the biggest climbers and fallers, points gained and lost, and every English, Scottish and Welsh player in the top 300.
It only reads files, so it costs nothing on Cloudflare and a second or two of GitHub or Claude time.
"""
import json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = ("ENG", "SCO", "WAL", "GBR")


def last_week(cur):
    """The newest committed rankings.json from an earlier week, or None."""
    log = subprocess.run(["git", "log", "--format=%H", "-n", "80", "--", "data/rankings.json"], cwd=ROOT,
                         capture_output=True, text=True).stdout.split()
    for h in log:
        try:
            old = json.loads(subprocess.run(["git", "show", f"{h}:data/rankings.json"], cwd=ROOT, capture_output=True, text=True).stdout)
        except ValueError:
            continue
        if old.get("week") != cur.get("week") or old.get("date") != cur.get("date"):
            return old
    return None


def changes(now, before):
    old = {p.get("ittf_id") or p["name"]: p for p in before or []}
    rows = []
    for p in now:
        o = old.get(p.get("ittf_id") or p["name"])
        prev = o["rank"] if o else p.get("prev")
        rows.append({**p, "prev": prev, "move": (prev - p["rank"]) if prev else None,
                     "gain": (p["points"] - o["points"]) if o and o.get("points") is not None and p.get("points") is not None else None})
    top = lambda n: [r for r in rows if r["rank"] <= n]
    entered = lambda n: [r for r in top(n) if not r["prev"] or r["prev"] > n]
    left = [o for k, o in old.items() if o["rank"] <= 100 and not any((r.get("ittf_id") or r["name"]) == k and r["rank"] <= 100 for r in rows)]
    moved = [r for r in top(100) if r["move"]]
    return {
        "number_one": {"name": rows[0]["name"], "nat": rows[0]["nat"], "points": rows[0]["points"], "new": rows[0]["move"] is not None and rows[0]["move"] > 0,
                       "lead": rows[0]["points"] - rows[1]["points"] if len(rows) > 1 else None},
        "top10": [{k: r[k] for k in ("rank", "prev", "name", "nat", "points", "gain")} for r in top(10)],
        "new_top10": [r["name"] for r in entered(10)],
        "new_top50": [r["name"] for r in entered(50)],
        "new_top100": [r["name"] for r in entered(100)],
        "left_top100": [o["name"] for o in left],
        "climbers": [{k: r[k] for k in ("rank", "prev", "move", "name", "nat", "gain")} for r in sorted(moved, key=lambda r: -r["move"])[:6] if r["move"] > 0],
        "fallers": [{k: r[k] for k in ("rank", "prev", "move", "name", "nat", "gain")} for r in sorted(moved, key=lambda r: r["move"])[:6] if r["move"] < 0],
        "biggest_gains": [{k: r[k] for k in ("rank", "name", "nat", "gain")} for r in sorted((r for r in top(100) if r["gain"]), key=lambda r: -r["gain"])[:6]],
        "home_players": [{k: r[k] for k in ("rank", "prev", "name", "nat", "points")} for r in rows if r["nat"] in HOME and r["rank"] <= 300],
    }


def main():
    cur = json.load(open(os.path.join(ROOT, "data", "rankings.json"), encoding="utf-8"))
    old = last_week(cur)
    out = {"week": cur.get("week"), "date": cur.get("date"), "label": cur.get("label"), "url": cur.get("url"),
           "compared_with": {"week": old.get("week"), "date": old.get("date")} if old else None}
    for g in ("men", "women"):
        out[g] = changes(cur[g], (old or {}).get(g))
    if "--json" in sys.argv:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return
    print(f"{out['label']} (compared with week {out['compared_with']['week'] if old else '?'})")
    for g in ("men", "women"):
        c = out[g]
        n1 = c["number_one"]
        print(f"\n{g.upper()}: No 1 {n1['name']} ({n1['nat']}) {n1['points']} pts, lead {n1['lead']}{' (new No 1)' if n1['new'] else ''}")
        print("  Top 10: " + "; ".join(f"{r['rank']} {r['name']} ({r['prev'] or 'new'}){'' if r['gain'] is None else ' %+d' % r['gain']}" for r in c["top10"]))
        for k in ("new_top10", "new_top50", "new_top100", "left_top100"):
            if c[k]:
                print(f"  {k}: {', '.join(c[k])}")
        print("  Climbers: " + "; ".join(f"{r['name']} {r['prev']}->{r['rank']}" for r in c["climbers"]))
        print("  Fallers: " + "; ".join(f"{r['name']} {r['prev']}->{r['rank']}" for r in c["fallers"]))
        print("  Biggest points gains: " + "; ".join(f"{r['name']} +{r['gain']}" for r in c["biggest_gains"]))
        print("  England, Scotland, Wales: " + "; ".join(f"{r['rank']} {r['name']} ({r['prev'] or 'new'})" for r in c["home_players"]))


if __name__ == "__main__":
    main()
