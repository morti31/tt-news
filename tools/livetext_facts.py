"""Facts for live text (livetext.js): data/livetext/<WTT event id>.json for each event on now (or within a day of it).

For every singles player in the draw (from a week before the event, for match previews): world ranking and its move over the last month,
this season's games, deciding games and record against the top 20, last five results, earlier editions of this event, blade, this season's singles record (outside this event), titles this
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


SERIES = ("mixed team world cup", "team world cup", "world cup", "wtt finals", "world team championships", "world championships",
          "olympic games", "european championships", "asian championships", "european games", "asian games")


def series(name):
    """Which run of events a name belongs to: one key for every WTT Finals or World Cup wherever it is held, otherwise the
    name without years or sponsors (so WTT Champions Montpellier 2025 and 2026 match)."""
    n = norm(re.sub(r"(?i)presented by.*$", "", str(name or "")))
    for k in SERIES:
        if k in n:
            return k
    return re.sub(r"\s+", " ", n).strip()


def reached(pid, ms):
    """How far a player went at one edition, from their singles matches there (in date order)."""
    last = ms[-1]
    won = pid in last["p"][last["w"]]
    r = last.get("r") or ""
    if won and r == "FNL":
        return {"r": "won", "by": None}
    rn = ROUNDS.get(r) or ("group stage" if r.startswith("GP") else "")
    return {"r": rn if not won else rn, "by": None if won else last["p"][last["w"]][0], "s": sorted(last.get("s") or [], reverse=True)}


def main(today=None):
    today = today or dt.date.today()
    hubs = load(os.path.join(ROOT, "data", "event-index.json"), {}) or {}
    live = {}
    for hid, h in hubs.items():
        if not h.get("wtt") or not h.get("start") or not h.get("end"):
            continue
        s, e = dt.date.fromisoformat(h["start"]), dt.date.fromisoformat(h["end"])
        if s - dt.timedelta(days=7) <= today <= e + dt.timedelta(days=1):   # previews from a week out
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
    # rank about four weeks ago, for "up six places in the last month"
    hist = (load(os.path.join(ROOT, "data", "ranking-history.json"), {}) or {}).get("weeks") or {}
    old = {}
    wk = [w for w in sorted(hist) if w <= (today - dt.timedelta(days=26)).isoformat()]
    if wk:
        for key in ("men", "women"):
            for row in hist[wk[-1]].get(key) or []:
                old[str(row[0])] = row[1]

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
            P = players[pid]
            if P["rank"] and pid in old:
                P["was"] = old[pid]
            elif P["rank"] and old:
                P["was"] = 0   # not in the top list a month ago
            # this season's numbers: games, deciding games, against the top 20
            g = [0, 0]; dec = [0, 0]; top = [0, 0]
            for m in season:
                me = 0 if pid in m["p"][0] else 1
                sc = m.get("s") or [0, 0]
                if len(sc) == 2:
                    g[0] += sc[me]; g[1] += sc[1 - me]
                    if abs(sc[0] - sc[1]) == 1 and max(sc) >= 3:
                        dec[0 if won(m) else 1] += 1
                orank = ranks.get(m["p"][1 - me][0])
                if orank and orank <= 20:
                    top[0 if won(m) else 1] += 1
            P["key"] = {"g": g, "dec": dec, "top": top}
            P["recent"] = [{"o": pname(m["p"][1 - (0 if pid in m["p"][0] else 1)][0]), "w": 1 if won(m) else 0,
                            "s": "-".join(str(x) for x in sorted(m.get("s") or [], reverse=not won(m))[::-1]) if not won(m) else "-".join(str(x) for x in sorted(m.get("s") or [], reverse=True)),
                            "e": evn.get(str(m.get("e")), ""), "r": ROUNDS.get(m.get("r") or "", "")} for m in reversed(mine[-5:])]
            # earlier editions of this event (any city for the WTT Finals and World Cups)
            here = series(hub.get("name"))
            eds = {}
            for m in mine:
                if series(evn.get(str(m.get("e")), "")) == here:
                    eds.setdefault(str(m.get("e")), []).append(m)
            past = []
            for e_id, ms in eds.items():
                rr = reached(pid, ms)
                past.append({"y": (ms[-1].get("d") or "")[:4], "e": evn.get(e_id, ""), "r": rr["r"], "by": pname(rr["by"]) if rr["by"] else None, "s": rr.get("s")})
            past.sort(key=lambda x: x["y"])
            if past:
                P["past"] = past[-4:]
                P["apps"] = len(past)
            # this season's best four events: furthest round, then the bigger event, then the latest
            DEPTH = {"won": 0, "final": 1, "semi-final": 2, "quarter-final": 3, "last 16": 4, "last 32": 5, "last 64": 6}
            def tier(n):
                n = n.lower()
                for i, k in enumerate((("smash", "olympic", "world championships", "wtt finals", "world cup"), ("champions",), ("star contender",), ("contender",))):
                    if any(x in n for x in k):
                        return i
                return 4
            by_ev = {}
            for m in season:
                by_ev.setdefault(str(m.get("e")), []).append(m)
            hl = []
            for e_id, ms in by_ev.items():
                ms.sort(key=lambda x: x.get("d") or "")
                rr = reached(pid, ms)
                name = evn.get(e_id, "")
                if name and "team" not in name.lower():   # singles events only
                    hl.append((DEPTH.get(rr["r"], 7), tier(name), -int((ms[-1].get("d") or "0000-00-00")[:10].replace("-", "")), {"e": name, "r": rr["r"], "d": (ms[-1].get("d") or "")[:10]}))
            hl.sort(key=lambda x: x[:3])
            if hl:
                P["best"] = [x[3] for x in hl[:4]]
            blade = ((prof[1].get("equipment") or {}).get("blade") or "").strip()
            if blade:
                P["blade"] = blade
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
                rec.setdefault("m", []).append(rec["last"])
                rec["m"] = rec["m"][-5:]
        out = {"event": wid, "updated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "ids": ids, "players": players, "h2h": h2h}
        json.dump(out, open(os.path.join(ROOT, "data", "livetext", f"{wid}.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        print(f"live text facts {wid}: {len(players)} players, {len(h2h)} head-to-heads")


if __name__ == "__main__":
    main(dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else None)
