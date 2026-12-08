"""Continental results for player profiles: African, Asian, Pan American and Oceania championships and games from the
ITTF results system (results.ittf.com, static JSON), and the European Championships, Europe Top 16 Cup and European
Team Championships from the ETTU results pages (ttm.co.at, static HTML, one page per day).

Kept apart from the WTT match database (tools/match_sync.py) so news, records and the senior record on profiles are
unchanged. Profiles show them in their own "Continental events" list.

Writes data/matches/continental/<year>.json  (matches in match_sync's format)
       data/matches/continental/events.json  (event id -> name, continent, start, end, n, source url, done)
       data/matches/continental/players.json (player id -> [name as WTT spells it, association]; ids are ITTF ids, or
                                              "x:<ASSOC>:<name key>" for ETTU players that could not be matched to one)
Singles and doubles are stored; team ties are counted in events.json ("teams": n) but not stored.
Runs from .github/workflows/continental-sync.yml: python3 tools/continental_sync.py [--backfill]
"""
import json, os, re, sys, time, unicodedata, html, datetime as dt, urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CDIR = os.path.join(ROOT, "data", "matches", "continental")
MDIR = os.path.join(ROOT, "data", "matches")
ITTF = "https://results.ittf.com/ittf-web-results/html"
TTM = "https://www.ttm.co.at/results"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"}
YEARS = range(2022, 2027)

# ITTF tournament descriptions that are continental senior events (youth, para and veteran editions left out)
ITTF_KEEP = re.compile(r"African Championships|Africa Championships|Asian (Table Tennis )?Championships|Pan American Championships|"
                       r"Oceania .*Championships|ITTF-Oceania|Asian Games|Pan American Games|All African Games|Africa Cup|Asian Cup|"
                       r"Pan American Cup|Oceania Cup|Pacific Games|Commonwealth", re.I)
ITTF_SKIP = re.compile(r"Junior|Youth|Cadet|Para|Veteran|Masters|U1[0-9]|U2[01]|Hopes|Development|Sub-?Region|Central|Caribbean|Southeast|"
                       r"West Asian|South Asian|East Asian|Central Asian|Arab|Maghreb|North America|Latin|Mercosur|Andean|Francophone", re.I)
ETTU = [  # code, name, continent, years it ran
    ("ec2022", "European Championships", 2022), ("ec2024", "European Championships", 2024), ("ec2026", "European Championships", 2026),
    ("ec2023", "European Team Championships", 2023), ("ec2025", "European Team Championships", 2025),
    ("et16c2022", "Europe Top 16 Cup", 2022), ("et16c2023", "Europe Top 16 Cup", 2023), ("et16c2024", "Europe Top 16 Cup", 2024),
    ("et16c2025", "Europe Top 16 Cup", 2025), ("et16c2026", "Europe Top 16 Cup", 2026),
]
SKIP_TTE = {"TTE3265", "TTE02896"}   # duplicate listings of TTE3104 and TTE2896
KIND = {"M.SINGLES": "MS", "W.SINGLES": "WS", "M.DOUBLES": "MD", "W.DOUBLES": "WD", "X.DOUBLES": "XD"}
PHASE = {"FNL": "FNL", "SFL": "SFNL", "QFL": "QFNL", "R16": "R16", "R32": "R32", "R64": "R64", "R128": "R128", "BRZ": "BRNZ", "3RD": "BRNZ"}
CONT = [("Africa", r"Africa"), ("Asia", r"Asia"), ("Pan America", r"Pan Am"), ("Oceania", r"Ocean|Pacific"), ("Europe", r"Europe")]


def fetch(url, tries=3):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as err:
            if err.code in (403, 404):
                return None
            if i == tries - 1:
                return None
        except Exception:
            if i == tries - 1:
                return None
        time.sleep(3 * (i + 1))


def load(path, default):
    return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else default


def pkey(n):
    n = unicodedata.normalize("NFKD", n or "").encode("ascii", "ignore").decode().lower()
    return " ".join(sorted(re.findall(r"[a-z]+", n)))


def continent(name):
    for c, rx in CONT:
        if re.search(rx, name, re.I):
            return c
    return ""


def eve_date(s):
    m = re.search(r"(\d{4}-\d\d-\d\d)", s or "")
    return m.group(1) if m else ""


def ittf_matches(tte, day, players):
    raw = fetch(f"{ITTF}/{tte}/match/d{day}.json")
    out, teams = [], 0
    if not raw:
        return out, teams
    try:
        rows = json.loads(raw)
    except ValueError:
        return out, teams
    for m in rows:
        key = m.get("Key") or ""
        kp = key.split(".")
        ev, ph = (".".join(kp[:2]).rstrip("-") if len(kp) > 1 else ""), (kp[2].rstrip("-") if len(kp) > 2 else "")
        if m.get("IsTeam") or "TEAM" in ev:
            teams += 1
            continue
        k = KIND.get(ev)
        h, a = m.get("Home") or {}, m.get("Away") or {}
        if not k or not (h.get("Win") or a.get("Win")):
            continue
        sides = []
        for s in (h, a):
            mem = s.get("Members") or [s]
            ids = []
            for p in mem:
                if not p.get("Reg"):
                    break
                players[p["Reg"]] = [p.get("Desc", ""), p.get("Org", "")]
                ids.append(p["Reg"])
            sides.append(ids)
        n = 2 if k[1] == "D" else 1
        if any(len(s) != n for s in sides):
            continue
        sp = [(x.get("Res"), y.get("Res")) for x, y in zip(h.get("Splits") or [], a.get("Splits") or [])]
        g = ",".join(f"{x}-{y}" for x, y in sp if x not in ("", None) and y not in ("", None))
        try:
            sc = [int(h.get("Res")), int(a.get("Res"))]
        except (TypeError, ValueError):
            sc = None
        t = (m.get("RTime") or "")[:5]
        d = f"{day}T{t}:00L" if re.fullmatch(r"\d\d:\d\d", t) else day
        mm = {"k": k, "r": PHASE.get(ph, ph or ("GP" if "GRP" in key else "")), "d": d, "p": sides, "w": 0 if h.get("Win") else 1}
        if sc:
            mm["s"] = sc
        if g:
            mm["g"] = g
        else:
            mm["wo"] = 1
        out.append(mm)
    return out, teams


def sync_ittf(evs, matches, players, backfill):
    for y in YEARS:
        idx = fetch(f"{ITTF}/champs_d{y}.json")
        if not idx:
            print("no index", y)
            continue
        for t in json.loads(idx):
            name = (t.get("Desc") or "").strip()
            tte = t.get("Champ") or ""
            if not tte.startswith("TTE") or tte in SKIP_TTE or not ITTF_KEEP.search(name) or ITTF_SKIP.search(name):
                continue
            eid = "c-" + tte
            if evs.get(eid, {}).get("done") and not backfill:
                continue
            cj = fetch(f"{ITTF}/{tte}/champ.json")
            if not cj:
                continue
            try:
                champ = json.loads(cj)
            except ValueError:
                continue
            days = sorted(set(re.findall(r"\d{4}-\d\d-\d\d", json.dumps(champ.get("dates") or champ.get("Dates") or []))))
            if not days:
                days = sorted(set(re.findall(r"\d{4}-\d\d-\d\d", cj)))
            n = tm = 0
            got = []
            for day in days:
                ms, teams = ittf_matches(tte, day, players)
                for m in ms:
                    m["e"] = eid
                got += ms
                tm += teams
            matches[eid] = got
            end = days[-1] if days else ""
            evs[eid] = {"name": name, "continent": continent(name), "year": y, "start": days[0] if days else "", "end": end, "n": len(got),
                        "teams": tm, "url": f"{ITTF}/{tte}/results.html", "src": "ittf",
                        "done": bool(end) and end < (dt.date.today() - dt.timedelta(days=2)).isoformat()}
            print(eid, name, len(got), "singles/doubles,", tm, "team ties")


def ettu_name(s):
    s = html.unescape(re.sub(r"<[^>]+>", "", s)).replace("\xa0", " ").strip()
    fam, _, giv = s.partition(",")
    return f"{fam.strip()} {giv.strip()}".strip()


def ettu_round(span):
    m = re.search(r'data-i18n="([^"]*)"', span)
    key = m.group(1).lower() if m else ""
    o = re.search(r'"entries"\s*:\s*"(\d+)"', span)
    if o:
        return {"2": "FNL", "4": "SFNL", "8": "QFNL", "16": "R16", "32": "R32", "64": "R64", "128": "R128"}.get(o.group(1), "")
    for w, r in (("semi", "SFNL"), ("quarter", "QFNL"), ("third", "BRNZ"), ("bronze", "BRNZ"), ("final", "FNL")):
        if w in key:
            return r
    return "GP" if "group" in key or "rr" in key else ""


def sync_ettu(evs, matches, players, by_name, backfill):
    for code, name, y in ETTU:
        eid = "c-" + code
        if evs.get(eid, {}).get("done") and not backfill:
            continue
        idx = fetch(f"{TTM}/{code}/dates.html")
        if not idx:
            continue
        days = re.findall(r'href="(\d{4}-\d\d-\d\d)\.html"', idx)
        got, skipped = [], 0
        for day in days:
            page = fetch(f"{TTM}/{code}/{day}.html")
            if not page:
                continue
            for tb in page.split("<tbody>")[1:]:
                hd = re.search(r'<tr class="header">(.*?)</tr>', tb, re.S)
                if not hd:
                    continue
                k = (re.search(r'<span class="event">([A-Z]+)</span>', hd.group(1)) or [0, ""])[1]
                if k not in ("MS", "WS", "MD", "WD", "XD"):
                    skipped += 1
                    continue
                grp = (re.search(r'<span class="group">([^<]*)</span>', hd.group(1)) or [0, ""])[1]
                rs = re.search(r'<span class="round"([^>]*)>', hd.group(1))
                rnd = ettu_round(rs.group(0)) if rs else ""
                if re.search(r"group|round robin|stage", grp, re.I) and not rnd:
                    rnd = "GP"
                for mt in re.findall(r'<tr class="match">(.*?)</tr>', tb, re.S):
                    left = re.search(r'<div class="left">(.*?)</div></div>', mt, re.S)
                    right = re.search(r'<div class="right( winner)?">(.*?)</div></div>', mt, re.S)
                    if not left or not right:
                        continue
                    win = 1 if right.group(1) else (0 if 'class="left winner"' in mt else None)
                    sides = []
                    for blk in (left.group(1), right.group(2)):
                        ids = []
                        for pl in re.findall(r'<div class="player">(.*?)</div>', blk + "</div>", re.S):
                            nm = re.search(r'<span class="name">(.*?)</span>', pl, re.S)
                            org = re.search(r'<span class="assoc">(.*?)</span>', pl)
                            if not nm or not org:
                                continue
                            full, o = ettu_name(nm.group(1)), org.group(1).strip()
                            hit = [h for h in by_name.get(pkey(full), []) if h[1] == o]
                            if len(hit) == 1:
                                pid = hit[0][0]
                            else:
                                pid = f"x:{o}:{pkey(full).replace(' ', '-')}"
                                fam, _, giv = html.unescape(nm.group(1)).replace("\xa0", " ").partition(",")
                                players[pid] = [f"{fam.strip()} {giv.strip()}".strip(), o]
                            ids.append(pid)
                        sides.append(ids)
                    n = 2 if k[1] == "D" else 1
                    if win is None or any(len(s) != n for s in sides):
                        continue
                    res = re.search(r'<td class="result"><div class="left">(\d*)</div><div class="right">(\d*)</div>', mt)
                    games = re.findall(r'<td class="game"><div class="left[^"]*">(\d+)</div><div class="right[^"]*">(\d+)</div></td>', mt)
                    mm = {"e": eid, "k": k, "r": rnd, "d": day, "p": sides, "w": win}
                    if res and res.group(1) != "" and res.group(2) != "":
                        mm["s"] = [int(res.group(1)), int(res.group(2))]
                    if games:
                        mm["g"] = ",".join(f"{a}-{b}" for a, b in games)
                    else:
                        mm["wo"] = 1
                    got.append(mm)
        matches[eid] = got
        end = days[-1] if days else ""
        evs[eid] = {"name": f"{name} {y}", "continent": "Europe", "year": y, "start": days[0] if days else "", "end": end, "n": len(got),
                    "teams": skipped, "url": f"{TTM}/{code}/", "src": "ettu",
                    "done": bool(end) and end < (dt.date.today() - dt.timedelta(days=2)).isoformat()}
        print(eid, name, y, len(got), "singles/doubles,", skipped, "team or other tables")


def main():
    backfill = "--backfill" in sys.argv
    os.makedirs(CDIR, exist_ok=True)
    evs = load(os.path.join(CDIR, "events.json"), {})
    players = load(os.path.join(CDIR, "players.json"), {})
    by_name = {}
    for pid, (raw, org) in load(os.path.join(MDIR, "players.json"), {}).items():
        by_name.setdefault(pkey(raw), []).append((pid, org))
    old = {}
    for f in os.listdir(CDIR):
        if re.fullmatch(r"\d{4}\.json", f):
            for m in load(os.path.join(CDIR, f), []):
                old.setdefault(m["e"], []).append(m)
    matches = {}
    for fn, args in ((sync_ittf, (evs, matches, players, backfill)), (sync_ettu, (evs, matches, players, by_name, backfill))):
        try:
            fn(*args)
        except Exception as err:
            print("failed", fn.__name__, repr(err))
    allm = {k: v for k, v in {**old, **matches}.items() if k[2:] not in SKIP_TTE}
    evs = {k: v for k, v in evs.items() if k[2:] not in SKIP_TTE}
    years = {}
    for eid, ms in allm.items():
        for m in ms:
            years.setdefault((m.get("d") or "")[:4] or str(evs.get(eid, {}).get("year")), []).append(m)
    for y, ms in years.items():
        ms.sort(key=lambda m: (m.get("d") or "", m["e"]))
        json.dump(ms, open(os.path.join(CDIR, f"{y}.json"), "w", encoding="utf-8"), separators=(",", ":"), ensure_ascii=False)
    json.dump(evs, open(os.path.join(CDIR, "events.json"), "w", encoding="utf-8"), indent=0, ensure_ascii=False, sort_keys=True)
    json.dump(players, open(os.path.join(CDIR, "players.json"), "w", encoding="utf-8"), separators=(",", ":"), ensure_ascii=False, sort_keys=True)
    print("events", len(evs), "matches", sum(len(v) for v in allm.values()))


if __name__ == "__main__":
    main()
