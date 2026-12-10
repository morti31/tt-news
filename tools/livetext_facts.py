"""Facts for live text (livetext.js): data/livetext/<WTT event id>.json for each event on now (or within a day of it).

For every singles player in the draw: world ranking, this season's singles record (outside this event), titles this
season, last five results, age, playing hand and profile link. For every pair of singles players in the same draw:
their head-to-head (outside this event) and their last meeting. The browser adds this event's own results from
/api/live, so nothing here goes stale during the day.

Runs in the deploy build (GitHub usage, a few seconds). No Claude usage, nothing for Cloudflare to work out.
"""
import datetime as dt, glob, json, os, re, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import names  # noqa: E402

ROUNDS = {"FNL": "final", "SFNL": "semi-final", "QFNL": "quarter-final", "8FNL": "last 16", "R32": "last 32", "R64": "last 64",
          "R128": "last 128", "RND1": "first round", "RND2": "second round", "RND3": "third round", "RND4": "fourth round", "QER": "qualifying"}


def load(p, default=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return default


def norm(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]+", " ", s).strip()


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", norm(s)).strip("-")


def event_names():
    """WTT event id -> the name Eleven uses ("WTT Champions Montpellier"), else WTT's own, tidied."""
    out = {}
    raw = load(os.path.join(ROOT, "data", "matches", "events.json"), {}) or {}
    for k, v in raw.items():
        n = re.sub(r"\s+", " ", str(v.get("name") or "")).strip()
        n = " ".join(w.capitalize() if w.isupper() and len(w) > 3 else w for w in n.split())
        out[k] = n
    for ev in (load(os.path.join(ROOT, "data", "events.json"), {}) or {}).get("events", []):
        if ev.get("wtt_id"):
            out[str(ev["wtt_id"])] = ev.get("name") or out.get(str(ev["wtt_id"]))
    return out


def main(today=None):
    today = today or dt.date.today()
    hubs = load(os.path.join(ROOT, "data", "event-index.json"), {}) or {}
    live = {}
    for hid, h in hubs.items():
        if not h.get("wtt") or not h.get("start") or not h.get("end"):
            continue
        s, e = dt.date.fromisoformat(h["start"]), dt.date.fromisoformat(h["end"])
        if s - dt.timedelta(days=2) <= today <= e + dt.timedelta(days=1):
            live[str(h["wtt"])] = {**h, "_id": hid}
    os.makedirs(os.path.join(ROOT, "data", "livetext"), exist_ok=True)
    if not live:
        return
    plist = load(os.path.join(ROOT, "data", "matches", "players.json"), {}) or {}
    by_name = {}
    for pid, (raw, org) in plist.items():
        if not str(pid).isdigit() or len(str(pid)) > 7:
            continue   # teams and federations
        by_name.setdefault(norm(names.from_wtt(raw, org)), pid)
    matches = []
    for f in sorted(glob.glob(os.path.join(ROOT, "data", "matches", "20*.json"))):
        matches += [m for m in load(f, []) if m.get("k") in ("MS", "WS") and len(m.get("p") or []) == 2 and m.get("w") in (0, 1)]
    matches.sort(key=lambda m: m.get("d") or "")
    evn = event_names()
    profiles = {}
    for f in glob.glob(os.path.join(ROOT, "data", "players", "*.json")):
        d = load(f, {})
        if isinstance(d, dict) and d.get("ittf_id"):
            profiles[str(d["ittf_id"])] = (os.path.basename(f)[:-5], d)
    ranks = {}
    rk = load(os.path.join(ROOT, "data", "rankings.json"), {}) or {}
    for key in ("men", "women"):
        for r in rk.get(key) or []:
            if isinstance(r, dict) and r.get("rank"):
                if r.get("ittf_id"):
                    ranks[str(r["ittf_id"])] = r["rank"]
                if r.get("name"):
                    ranks[norm(r["name"])] = r["rank"]
    year = str(today.year)

    for wid, hub in live.items():
        draw = load(os.path.join(ROOT, "data", "draws", f"{wid}.json"), {}) or {}
        players = {}
        groups = []
        for key, ev in (draw.get("events") or {}).items():
            if key not in ("men", "women"):
                continue
            g = set()
            for rnd in ev.get("rounds") or []:
                for m in rnd.get("matches") or []:
                    for p in m.get("players") or []:
                        if p and p.get("name") and " / " not in p["name"]:
                            g.add(p["name"])
            groups.append(sorted(g))
        # defending champions, from the entry list ("how": "Defending champion")
        ent = load(os.path.join(ROOT, "data", "entries", f"{hub.get('_id')}.json"), {}) or {}
        defending = {norm(p.get("name")) for l in ent.get("lists") or [] for p in l.get("players") or [] if "defending" in str(p.get("how") or "").lower()}
        pname = lambda pid: names.from_wtt(*plist[pid]) if pid in plist else ""
        ids = {}
        for nm in sorted({n for g in groups for n in g}):
            pid = by_name.get(norm(nm))
            if not pid:
                continue
            ids[norm(nm)] = pid
            mine = [m for m in matches if m.get("e") != wid and any(pid in side for side in m["p"])]
            season = [m for m in mine if (m.get("d") or "").startswith(year)]
            won = lambda m: pid in m["p"][m["w"]]
            prof = profiles.get(pid, (None, {}))
            age = None
            if prof[1].get("born"):
                try:
                    b = dt.date.fromisoformat(prof[1]["born"])
                    age = today.year - b.year - ((today.month, today.day) < (b.month, b.day))
                except ValueError:
                    pass
            streak, n = None, 0
            for m in reversed(mine):
                r = "W" if won(m) else "L"
                if streak in (None, r):
                    streak, n = r, n + 1
                else:
                    break
            last_loss = None
            for m in reversed(mine):
                if not won(m):
                    opp = [x for x in m["p"][m["w"]]][0]
                    last_loss = {"opp": pname(opp), "e": evn.get(str(m.get("e")), ""), "d": (m.get("d") or "")[:10]}
                    break
            players[pid] = {
                "name": nm, "slug": prof[0] or None, "rank": ranks.get(pid) or ranks.get(norm(nm)),
                "season": [sum(1 for m in season if won(m)), sum(1 for m in season if not won(m))],
                "titles": sum(1 for m in season if m.get("r") == "FNL" and won(m) and not m.get("tm")),
                "form": "".join("W" if won(m) else "L" for m in mine[-5:]),
                "age": age, "hand": (prof[1].get("hand") or "").lower() or None,
                "grip": (prof[1].get("grip") or "").lower() or None, "g": prof[1].get("gender"),
                "streak": [streak, n] if streak else None, "lastLoss": last_loss,
                "defending": norm(nm) in defending,
            }
        h2h = {}
        for g in groups:
            gid = [ids[norm(n)] for n in g if norm(n) in ids]
            gs = set(gid)
            for m in matches:
                if m.get("e") == wid:
                    continue
                a, b = m["p"][0][0] if m["p"][0] else None, m["p"][1][0] if m["p"][1] else None
                if a not in gs or b not in gs:
                    continue
                k = "|".join(sorted((a, b)))
                rec = h2h.setdefault(k, {"w": {a: 0, b: 0}, "last": None, "first": (m.get("d") or "")[:10]})
                rec["w"][m["p"][m["w"]][0]] = rec["w"].get(m["p"][m["w"]][0], 0) + 1
                rec["last"] = {"e": evn.get(str(m.get("e")), ""), "d": (m.get("d") or "")[:10], "r": ROUNDS.get(m.get("r"), ""),
                               "win": m["p"][m["w"]][0], "s": sorted(m.get("s") or [], reverse=True)}
        out = {"event": wid, "updated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "ids": ids, "players": players, "h2h": h2h}
        json.dump(out, open(os.path.join(ROOT, "data", "livetext", f"{wid}.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        print(f"live text facts {wid}: {len(players)} players, {len(h2h)} head-to-heads")


if __name__ == "__main__":
    main(dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else None)
