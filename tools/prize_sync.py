#!/usr/bin/env python3
"""Prize money and ranking points for every event page, from WTT's own website data.

Writes data/prizes.json: {"updated": ..., "events": {"<WTT id>": {"total": 500000, "currency": "US$",
  "rounds": [{"event": "Singles", "place": "Champion", "prize": 40000, "points": 1000}, ...]}}}

Sources (the same files worldtabletennis.com reads for its "Ranking Points and Prize Money Breakdown" tab):
  - websitestaticapifiles/general/event_prizemoney_list.json: the total prize fund of every WTT event
  - liveeventsapi/api/cms/event_points_breakdown/list/<id>: prize and points per round, where WTT has published them
Runs on GitHub (the WTT API is not reachable from everywhere): .github/workflows/prize-sync.yml, daily.
"""
import json, os, sys, datetime as dt

sys.path.insert(0, os.path.dirname(__file__))
from wtt_sync import get  # same headers and decompression as the main WTT sync

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "prizes.json")
LIST = "https://wtt-web-frontdoor-cthahjeqhbh6aqe3.a01.azurefd.net/websitestaticapifiles/general/event_prizemoney_list.json"
BREAKDOWN = "https://wtt-website-api-vm-frontdoor-hhaec5epbhdyfugz.a01.azurefd.net/liveeventsapi/api/cms/event_points_breakdown/list/{}"


def num(x):
    try:
        return int(float(str(x).replace(",", "").strip()))
    except (TypeError, ValueError):
        return None


def main():
    events = json.load(open(os.path.join(ROOT, "data", "events.json"), encoding="utf-8"))["events"]
    ids = sorted({str(e["wtt_id"]) for e in events if e.get("wtt_id")})
    old = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {"events": {}}
    out = {"updated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:00Z"), "events": dict(old.get("events") or {})}
    try:
        rows = get(LIST)[0]["rows"]
    except Exception as err:
        print("Prize list unavailable:", err)
        rows = []
    totals = {str(r["eventId"]): r for r in rows}
    for wid in ids:
        rec = dict(out["events"].get(wid) or {})
        t = totals.get(wid)
        if t and num(t.get("prizeMoney")):
            rec["total"], rec["currency"] = num(t["prizeMoney"]), t.get("currencyName") or "US$"
        try:
            b = get(BREAKDOWN.format(wid))
            data = json.loads(b[0]["ranking_data"]) if b and b[0].get("ranking_data") else []
            rounds = [{"event": r.get("subEventName") or "Singles", "place": r.get("place") or "", "prize": num(r.get("prizeMoney")),
                       "points": num(r.get("points"))} for r in data if r.get("place")]
            if rounds:
                rec["rounds"] = rounds
        except Exception as err:
            print(wid, "breakdown unavailable:", err)
        if rec:
            out["events"][wid] = rec
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{sum(1 for v in out['events'].values() if v.get('total'))} totals, {sum(1 for v in out['events'].values() if v.get('rounds'))} breakdowns")


if __name__ == "__main__":
    main()
