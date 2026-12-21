"""WTT's and the ITTF's official highlights for the home page's Watch section: data/wtt-highlights.json.

The Cloudflare worker (/api/highlights) reads WTT's YouTube channel live, but YouTube sometimes answers the worker with a
page that lists no videos, and then Watch fell back to the hand-picked clips in news.json, weeks old. GitHub's runners
do get the channel, so this script (run every 30 minutes by .github/workflows/highlights-sync.yml, started by Pulse)
saves the channel's newest match highlights as a static file the page can always read.

WTT's titles look like "Chen Yi vs Peng Yu-Han | WS R32 | #WTTMontpellier 2026". The ITTF (@ITTFWorld) posts session
round-ups for the events it runs itself (Mixed Team World Cup, World Championships), titled "Highlights | Day 1 |
Session 2 | ITTF Mixed Team World Cup 2026". Each saved clip:
{"id", "title" ("Chen Yi v Peng Yu-Han, women's singles last 32"), "gender" (M, W or X), "tag" ("WTTMontpellier 2026",
 "ITTF Mixed Team World Cup 2026"), "channel" ("World Table Tennis" or "ITTF"),
 "date" (YYYY-MM-DD, only for clips in the channel's RSS feed, else null)}, newest first across both channels.
A channel that can't be read keeps its clips from the previous file, so one channel failing never drops the other's.
The file is left alone when YouTube lists nothing, so a bad fetch never wipes it. Exit code 1 if nothing could be read at all.
"""
import json, os, re, sys, datetime as dt, urllib.request
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "wtt-highlights.json")
CHANNELS = [  # (name shown under the video, channel page, channel id for the RSS feed)
    ("World Table Tennis", "https://www.youtube.com/@WTTGlobal", "UC9ckyA_A3MfXUa0ttxMoIZw"),
    ("ITTF", "https://www.youtube.com/@ITTFWorld", "UC2ySPiV4DZp58qQ4KES2o1g"),
]
HEAD = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36",
        "Accept-Language": "en-GB,en;q=0.9", "Cookie": "CONSENT=YES+1; SOCS=CAI"}
EVENTS = {"MS": ("M", "men's singles"), "WS": ("W", "women's singles"), "MD": ("M", "men's doubles"),
          "WD": ("W", "women's doubles"), "XD": ("X", "mixed doubles")}
ROUNDS = {"F": "final", "Final": "final", "SF": "semi-final", "QF": "quarter-final", "R16": "last 16", "R32": "last 32", "R64": "last 64"}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=HEAD), timeout=30) as r:
        return r.read().decode("utf-8", "ignore")


def tab_videos(channel):
    html = ""
    for u in (channel + "/videos", channel + "/videos?hl=en&gl=GB"):
        try:
            html = get(u)
        except Exception as e:
            print("tab fetch failed:", u, e)
            continue
        if '"lockupViewModel":{' in html:
            break
    out = []
    for chunk in html.split('"lockupViewModel":{')[1:]:
        vid = re.search(r'"contentId":"([\w-]{11})"', chunk)
        title = re.search(r'"lockupMetadataViewModel":\{"title":\{"content":"((?:[^"\\]|\\.)*)"', chunk)
        if vid and title:
            try:
                t = json.loads('"%s"' % title.group(1))
            except Exception:
                t = title.group(1)
            out.append({"id": vid.group(1), "title": t, "date": None})
    return out


def rss_videos(channel_id):
    try:
        root = ET.fromstring(get(f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"))
    except Exception as e:
        print("rss fetch failed:", e)
        return []
    ns = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
    return [{"id": en.find("yt:videoId", ns).text, "title": en.find("a:title", ns).text or "",
             "date": (en.find("a:published", ns).text or "")[:10]} for en in root.findall("a:entry", ns)]


def parse(v):
    parts = [x.strip() for x in v["title"].split("|")]
    if len(parts) < 3 or not re.search(r" vs ", parts[0], re.I) or re.match(r"(LIVE|FULL MATCH)", v["title"], re.I):
        return None
    code, *rest = parts[1].split()
    if code not in EVENTS:
        return None
    rnd = " ".join(rest)
    m = re.match(r"#?(\w+)(?:\s+(\d{4}))?", parts[-1])   # "#WTTMuscat 2026" (WTT sometimes types "2026o"): hashtag and year only
    if not m:
        return None
    tag = m.group(1) + (" " + m.group(2) if m.group(2) else "")
    gender, name = EVENTS[code]
    title = re.sub(r" vs ", " v ", parts[0], flags=re.I) + ", " + name + " " + ROUNDS.get(rnd, rnd)
    return {"id": v["id"], "title": title.strip(), "gender": gender, "tag": tag, "date": v.get("date")}


ITTF_TEAMS = {"Korea Republic": "South Korea", "Chinese Taipei": "Taiwan", "Hong Kong, China": "Hong Kong",
              "Hong Kong China": "Hong Kong", "USA": "United States"}


def parse_ittf(v):
    """"Highlights | Day 1 | Session 2 | ITTF Mixed Team World Cup 2026" -> a session round-up clip;
    "Korea Republic vs Great Britain at the ITTF Mixed Team World Cup Chengdu 2026 Presented by ..." -> a tie's highlights,
    tagged "ITTF Mixed Team World Cup 2026" like the round-ups (the host city is dropped)."""
    tie = re.match(r"^(.+?) vs (.+?) at the (ITTF .+?\b(20\d\d))\b", v["title"], re.I)
    if tie and not re.match(r"LIVE", v["title"], re.I):
        name = re.sub(r"^(ITTF .*?(?:Cup|Championships|Finals|Games))(?:\s+[A-Z][\w-]*)*\s+20\d\d$", r"\1", tie.group(3))
        a, b = (ITTF_TEAMS.get(x.strip(), x.strip()) for x in tie.group(1, 2))
        return {"id": v["id"], "title": f"{a} v {b}, {re.sub(r'^ITTF ', '', name)}", "gender": "X",
                "tag": f"{name} {tie.group(4)}", "date": v.get("date")}
    # "Top Points Day 4 - ITTF Mixed Team World Cup Chengdu 2026 Presented by ...": the ITTF's daily round-up (from day 3 of the 2026 Mixed Team World Cup)
    top = re.match(r"^Top Points Day (\d+)\s*[-:]\s*(ITTF .+?\b(20\d\d))\b", v["title"], re.I)
    if top:
        name = re.sub(r"^(ITTF .*?(?:Cup|Championships|Finals|Games))(?:\s+[A-Z][\w-]*)*\s+20\d\d$", r"\1", top.group(2))
        return {"id": v["id"], "title": f"{re.sub(r'^ITTF ', '', name)} top points, day {top.group(1)}", "gender": "X",
                "tag": f"{name} {top.group(3)}", "date": v.get("date")}
    parts = [x.strip() for x in v["title"].split("|")]
    if len(parts) < 3 or parts[0].lower() != "highlights":
        return None
    tag = parts[-1]
    if not re.search(r"\b20\d\d\b", tag):   # the event's name and year close the title; anything else is not a round-up
        return None
    event = re.sub(r"\s*\b20\d\d\b.*$", "", re.sub(r"^ITTF\s+", "", tag)).strip()
    middle = ", ".join(x[:1].lower() + x[1:] for x in parts[1:-1] if x)
    return {"id": v["id"], "title": f"{event} {middle} highlights", "gender": "X", "tag": tag, "date": v.get("date")}


def read_channel(name, channel, channel_id):
    """The channel's match highlights, newest first, each with a sort date (its own, or the nearest newer dated clip's)."""
    parser = parse_ittf if name == "ITTF" else parse
    tab, rss = tab_videos(channel), rss_videos(channel_id)
    dates = {v["id"]: v["date"] for v in rss}
    seen, rows = set(), []
    for v in tab + rss:           # the tab is newest first and longer; the feed adds exact dates and covers a tab that failed
        if v["id"] in seen:
            continue
        seen.add(v["id"])
        v["date"] = v["date"] or dates.get(v["id"])
        rows.append(v)
    # the tab lists newest first, so an undated clip is no newer than the dated clip above it and no older than the one below
    last = ""
    for v in rows:
        last = v["date"] or last
        v["sort"] = last
    nxt = ""
    for v in reversed(rows):
        nxt = v["date"] or nxt
        v["sort"] = v["sort"] or nxt
    vids = []
    for v in rows:
        p = parser(v)
        if p:
            p["channel"], p["sort"] = name, v["sort"]
            vids.append(p)
    print(f"{name}: tab {len(tab)} videos, feed {len(rss)}, {len(vids)} highlights")
    return vids


def event_end(tag, events, today):
    """The last day of the tournament a clip is tagged with, from data/events.json ("" if none matches).
    For tournaments none of whose clips has a date left: WTT's feed holds only its 15 newest uploads."""
    year = re.search(r"20\d\d", tag)
    if not year:
        return ""
    flat = lambda x: re.sub(r"[^a-z]", "", (x or "").lower())
    t, ends = flat(tag), []
    for e in events:
        if str(e.get("year")) != year.group(0) or not e.get("end") or e.get("start", "") > today:
            continue
        keys = ["wtt" + flat(e.get("city"))] if e.get("series") else []
        keys.append(flat(e.get("name")))
        if any(k and k != "wtt" and k in t for k in keys):
            ends.append(min(e["end"], today))
    return max(ends, default="")


def main():
    old = {}
    try:
        old = json.load(open(OUT))
    except Exception:
        pass
    vids = []
    for name, channel, channel_id in CHANNELS:
        got = read_channel(name, channel, channel_id)
        if not got:   # unreadable (or nothing posted): keep what the file already had for this channel
            got = [dict(v, channel=name, sort=v.get("date") or "") for v in old.get("videos", []) if v.get("channel", CHANNELS[0][0]) == name]
            print(f"{name}: nothing read, keeping {len(got)} saved clips")
        vids += got
    if not vids:
        print("nothing read: leaving the file as it is")
        return 1 if not os.path.exists(OUT) else 0
    # An undated clip only has an upper bound on its age, which can put an old tournament above the latest one
    # (the ITTF's Mixed Team World Cup clips outranked the WTT Finals, December 2026). Rank tournaments by their
    # newest clip with a real date first; anything just posted is in the RSS feed, so it has one.
    newest = {}
    for v in vids:
        if v.get("date"):
            newest[v["tag"]] = max(newest.get(v["tag"], ""), v["date"])
    try:
        with open(os.path.join(os.path.dirname(OUT), "events.json")) as f:
            events = json.load(f).get("events", [])
    except Exception as e:
        print("events.json not read:", e)
        events = []
    today = dt.date.today().isoformat()
    for tag in {v["tag"] for v in vids} - set(newest):
        newest[tag] = event_end(tag, events, today)
    vids.sort(key=lambda v: (newest.get(v["tag"], ""), v["sort"]), reverse=True)   # stable: ties keep WTT ahead of the ITTF
    for v in vids:
        del v["sort"]
    out = {"updated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "channel": "World Table Tennis and ITTF", "videos": vids[:60]}
    if old.get("videos") == out["videos"]:
        print("no change")
        return 0
    with open(OUT, "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("wrote", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
