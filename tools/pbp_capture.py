"""Point by point for team ties that WTT doesn't keep.

For ITTF team events such as the Mixed Team World Cup, WTT's match cards hold only the last five actions of each match
inside a tie, during play and afterwards, so the full point-by-point record is lost once a match ends. (Singles,
doubles and the World Youth Championships team events keep it, as ActionsProgressionByGame.) This job watches the
team events on now, reads each live match's card every few seconds and saves every action it sees to
data/pbp/<WTT event id>/<match code>.json, committing as it goes. The Worker's /api/match falls back to these files
when WTT's own record is empty (worker.js, matchDetail).

Run by .github/workflows/pbp-capture.yml, which Pulse starts every 10 minutes while a team event is on. The job
stops by itself when nothing has been live for 40 minutes, or after five and a half hours.

File: {"event", "code", "sides": [{"name", "nat"}, ...], "updated", "final": true once the match is over,
       "actions": [{"n": sequence number, "Period": "G1", "ActionType": "PT", "ScoreH", "ScoreA",
                    "IsWinner": "H"|"A", "ServerCompetitor": "H"|"A", "TimeoutStatus", "TimeoutRequestedBy": "H"|"A"}]}
"""
import json, os, subprocess, sys, time, datetime as dt
sys.path.insert(0, os.path.dirname(__file__))
import teams
from wtt_sync import get, CMS

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FULL = "?no_cache=true&require_full_msg=true&require_play_by_play_full=true"


def events_on(today):
    doc = json.load(open(os.path.join(ROOT, "data", "events.json"), encoding="utf-8"))
    out = []
    for ev in doc["events"]:
        if ev.get("wtt_id") and ev.get("start") and ev["start"] <= today <= ev["end"] and teams.load(ev["wtt_id"]):
            out.append(str(ev["wtt_id"]))
    return out


def path(wid, code):
    return os.path.join(ROOT, "data", "pbp", wid, code.rstrip("-") + ".json")


def load(wid, code):
    try:
        return json.load(open(path(wid, code), encoding="utf-8"))
    except (OSError, ValueError):
        return None


def side_map(card, tie_ids):
    """Every id WTT may use for a side (the pair's or player's id, the team's id) -> 'H' or 'A'."""
    out = {"H": "H", "A": "A"}
    for c in card.get("competitiors") or []:
        hs = c.get("competitorType") or c.get("competitiorType")
        if hs not in ("H", "A"):
            continue
        out[str(c.get("competitiorId"))] = hs
        for p in c.get("players") or []:
            out[str(p.get("playerId"))] = hs
        org = (c.get("competitiorOrg") or "").upper()
        for tid, torg in tie_ids.items():
            if torg == org:
                out[tid] = hs
    return out


def capture(wid, code, tie_ids, store):
    card = get(f"{CMS}/GetMatchCardDetails/{wid}/{code}{FULL}")
    if not isinstance(card, dict):
        return None
    msgs = [x.get("MessagePayLoad") or {} for x in ((card.get("full_msg") or {}).get("PlayByPlay") or [])]
    if any((m.get("Competition") or {}).get("ActionsProgressionByGame") for m in msgs):
        return "wtt"   # WTT keeps this one itself
    sm = side_map(card, tie_ids)
    rec = store.setdefault(code, load(wid, code) or {"event": wid, "code": code, "actions": []})
    rec["sides"] = [{"name": " / ".join(p.get("playerName", "") for p in c.get("players") or []), "nat": c.get("competitiorOrg")} for c in card.get("competitiors") or []]
    have = {a["n"] for a in rec["actions"]}
    for m in msgs:
        a = (m.get("Competition") or {}).get("Actions") or {}
        n = m.get("SequenceNumber")
        if n is None or n in have or not a.get("ActionType"):
            continue
        rec["actions"].append({"n": int(n), "Period": a.get("Period"), "ActionType": a.get("ActionType"), "ScoreH": a.get("ScoreH"), "ScoreA": a.get("ScoreA"),
                               "IsWinner": sm.get(str(a.get("IsWinner"))) if a.get("IsWinner") else None,
                               "ServerCompetitor": sm.get(str(a.get("ServerCompetitor"))) if a.get("ServerCompetitor") else None,
                               "TimeoutStatus": a.get("TimeoutStatus"),
                               "TimeoutRequestedBy": sm.get(str(a.get("TimeoutRequestedBy"))) if a.get("TimeoutRequestedBy") else None})
    rec["actions"].sort(key=lambda a: a["n"])
    # A point's own message often leaves out the server: carry it from the last action that named one
    srv = None
    for a in rec["actions"]:
        if a["ServerCompetitor"]:
            srv = a["ServerCompetitor"]
        elif a["ActionType"] == "PT":
            a["ServerCompetitor"] = srv
    rec["final"] = (card.get("resultStatus") or "").upper() == "OFFICIAL"
    rec["updated"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return "live" if not rec["final"] else "final"


def save(wid, store):
    n = 0
    for code, rec in store.items():
        p = path(wid, code)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        old = load(wid, code)
        if old == rec:
            continue
        json.dump(rec, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        n += 1
    return n


def commit():
    subprocess.run(["git", "add", "data/pbp"], cwd=ROOT)
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT).returncode == 0:
        return
    subprocess.run(["git", "commit", "-q", "-m", f"Point by point {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M}"], cwd=ROOT)
    for _ in range(3):
        if subprocess.run(["git", "pull", "-q", "--rebase", "origin", "main"], cwd=ROOT).returncode == 0 and \
           subprocess.run(["git", "push", "-q", "origin", "HEAD:main"], cwd=ROOT).returncode == 0:
            return
        time.sleep(10)


def main():
    t0 = time.time()
    limit = float(os.environ.get("CAPTURE_MINUTES", "330")) * 60
    ids = events_on(dt.date.today().isoformat())
    if not ids:
        print("No team event on today")
        return
    stores = {w: {} for w in ids}
    finished = {w: set() for w in ids}
    last_live, last_commit = time.time(), time.time()
    while time.time() - t0 < limit:
        live_any = False
        for wid in ids:
            try:
                live = get(f"{CMS}/GetLiveResult?EventId={wid}&include_match_card=true") or []
            except Exception as err:
                print("live list unavailable:", err)
                live = []
            for x in live:
                card = x.get("match_card") or {}
                tp = (card.get("teamParentData") or {}).get("extended_info") or {}
                if not tp.get("matches"):
                    continue
                tie_ids = {str(c.get("competitiorId")): (c.get("competitiorOrg") or "").upper() for c in card.get("competitiors") or []}
                for m in tp["matches"]:
                    mr = m.get("match_result") or {}
                    code = (m.get("value") or m.get("Value") or mr.get("documentCode") or "").ljust(42, "-")
                    if not code.strip("-") or code in finished[wid]:
                        continue
                    if not any(g not in ("0-0", "") for g in (mr.get("gameScores") or "").split(",")) and (mr.get("resultStatus") or "").upper() != "OFFICIAL":
                        continue   # not started
                    try:
                        st = capture(wid, code, tie_ids, stores[wid])
                    except Exception as err:
                        print(code, "unavailable:", err)
                        continue
                    if st == "live":
                        live_any = True
                    elif st in ("final", "wtt"):
                        finished[wid].add(code)
        if live_any:
            last_live = time.time()
        if time.time() - last_commit > 600:
            if sum(save(w, stores[w]) for w in ids):
                commit()
            last_commit = time.time()
        if time.time() - last_live > 40 * 60:
            print("Nothing live for 40 minutes: stopping")
            break
        time.sleep(3 if live_any else 60)
    if sum(save(w, stores[w]) for w in ids):
        commit()


if __name__ == "__main__":
    main()
