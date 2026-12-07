"""Which individual events starting in the next 21 days still have no player list on their event page?

Run in every news run (UPDATE.md "Entry lists"): python3 tools/check_entries.py
Lists 3-star-and-up events (Star Contender, Champions, Grand Smash, Finals, World Cup, World Championships, continental
championships, Olympic Games) with no data/entries/<event id>.json and no published draw. Exits 1 if any are missing,
so a run can't miss a field WTT or the ITTF has announced. Team events use data/squads instead and are skipped.
"""
import datetime as dt, json, os, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TIERS = {"star", "champions", "smash", "world", "continental"}


def main():
    today = dt.date.today()
    evs = json.load(open(os.path.join(ROOT, "data", "events.json"), encoding="utf-8"))["events"]
    miss = []
    for ev in evs:
        if ev.get("tier") not in TIERS or not ev.get("start") or "team" in f'{ev.get("name", "")} {ev.get("events", "")}'.lower():
            continue
        start = dt.date.fromisoformat(ev["start"])
        if not (today <= start <= today + dt.timedelta(days=21)):
            continue
        dp = os.path.join(ROOT, "data", "draws", f'{ev.get("draw")}.json')
        has_draw = bool(ev.get("draw")) and os.path.exists(dp) and '"name": "' in open(dp, encoding="utf-8").read()   # a draw with players in it
        if os.path.exists(os.path.join(ROOT, "data", "entries", f'{ev["id"]}.json')) or has_draw:
            continue
        miss.append(f'{ev["id"]} (starts {ev["start"]})')
    for m in miss:
        print("No player list yet:", m)
    if not miss:
        print("Every event starting in the next 21 days has its player list or draw.")
    return 1 if miss else 0


if __name__ == "__main__":
    sys.exit(main())
