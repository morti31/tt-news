"""WTT's and the ITTF's finished live streams with the exact time each went on air: data/wtt-streams.json.

Event pages use it to link a finished match straight to its first serve in the table's stream (live.js), the way a
reader would scrub to it by hand. Times come from YouTube on GitHub's runners (run with tools/highlights_sync.py by
.github/workflows/highlights-sync.yml), so the Cloudflare worker never fetches or parses anything for it.

Stream titles look like "LIVE! | T1 | Day 2 | WTT Feeder Gdansk 2026 | Finals". Each saved stream:
{"id", "title", "table" ("T1", or null for a single-table stream), "tag" ("WTT Feeder Gdansk 2026"),
 "start", "end" (UTC, ISO), "channel"}. A stream's times never change, so known streams are not fetched again.
"""
import json, os, re, sys, datetime as dt, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from highlights_sync import CHANNELS, HEAD, get   # same channels, headers and fetcher

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "wtt-streams.json")
KEEP = 120


def tab_streams(channel):
    html = ""
    for u in (channel + "/streams", channel + "/streams?hl=en&gl=GB"):
        try:
            html = get(u)
        except Exception as e:
            print("streams tab failed:", u, e)
            continue
        if '"lockupViewModel":{' in html:
            break
    out = []
    for chunk in html.split('"lockupViewModel":{')[1:]:
        vid = re.search(r'"contentId":"([\w-]{11})"', chunk)
        title = re.search(r'"lockupMetadataViewModel":\{"title":\{"content":"((?:[^"\\]|\\.)*)"', chunk)
        if not (vid and title):
            continue
        try:
            t = json.loads('"%s"' % title.group(1))
        except ValueError:
            t = title.group(1)
        out.append({"id": vid.group(1), "title": t})
    return out


KEY = os.environ.get("YOUTUBE_API_KEY", "")


def api_times(ids):
    """{id: (start, end)} from the YouTube Data API (videos.list, liveStreamingDetails): 1 quota unit per 50 streams.
    YouTube asks GitHub's runners to sign in on the player and watch pages, so the API key is the reliable way."""
    out = {}
    for i in range(0, len(ids), 50):
        url = "https://www.googleapis.com/youtube/v3/videos?part=liveStreamingDetails&id=" + ",".join(ids[i:i + 50]) + "&key=" + KEY
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                for it in json.loads(r.read().decode()).get("items", []):
                    d = it.get("liveStreamingDetails") or {}
                    if d.get("actualStartTime") and d.get("actualEndTime"):
                        out[it["id"]] = (d["actualStartTime"], d["actualEndTime"])
        except Exception as e:
            print("YouTube Data API failed:", e)
    return out


def times(vid):
    """(start, end) in UTC ISO for a finished stream, or (None, None)."""
    body = json.dumps({"videoId": vid, "context": {"client": {"clientName": "WEB", "clientVersion": "2.20241126.01.00", "hl": "en", "gl": "GB"}}}).encode()
    try:
        req = urllib.request.Request("https://www.youtube.com/youtubei/v1/player?prettyPrint=false", data=body,
                                     headers={**HEAD, "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.loads(r.read().decode("utf-8", "ignore"))
        lb = ((d.get("microformat") or {}).get("playerMicroformatRenderer") or {}).get("liveBroadcastDetails") or {}
        if not lb and not getattr(times, "said", False):   # say once why YouTube gave no times
            times.said = True
            print("player API:", vid, (d.get("playabilityStatus") or {}).get("status"), (d.get("playabilityStatus") or {}).get("reason"), sorted(d)[:12])
        if lb.get("startTimestamp") and lb.get("endTimestamp"):
            return lb["startTimestamp"], lb["endTimestamp"]
    except Exception as e:
        print("player API failed:", vid, e)
    try:   # the watch page carries the same details
        html = get(f"https://www.youtube.com/watch?v={vid}&hl=en")
        s = re.search(r'"startTimestamp":"([^"]+)"', html)
        if not s and not getattr(times, "said2", False):
            times.said2 = True
            print("watch page:", vid, len(html), "playerResponse" in html, re.findall(r'"status":"([A-Z_]+)"', html)[:3])
        e = re.search(r'"endTimestamp":"([^"]+)"', html)
        if s and e:
            return s.group(1), e.group(1)
    except Exception as e:
        print("watch page failed:", vid, e)
    return None, None


def iso(t):
    return dt.datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse(title):
    parts = [x.strip() for x in title.split("|")]
    if len(parts) < 3 or not re.match(r"LIVE", parts[0], re.I):
        return None
    table = next((re.sub(r"(?i)^table\s*", "T", p) for p in parts[1:] if re.fullmatch(r"(?i)(T|Table\s*)\d+", p)), None)
    tag = next((p for p in parts if re.search(r"\b20\d\d\b", p)), None)
    if not tag:
        return None
    return {"table": table, "tag": re.sub(r"\s+Presented by.*$", "", tag).strip()}


def main():
    try:
        old = json.load(open(OUT)).get("streams", [])
    except Exception:
        old = []
    known = {s["id"]: s for s in old}
    rows, fetched, todo = [], 0, []
    for name, channel, _ in CHANNELS:
        for v in tab_streams(channel):
            if v["id"] in known:
                rows.append(known[v["id"]])
                continue
            p = parse(v["title"])
            if p:
                todo.append((name, v, p))
    got = api_times([v["id"] for _, v, _ in todo]) if KEY and todo else {}
    if not KEY:
        print("no YOUTUBE_API_KEY: trying YouTube's pages, which often ask GitHub to sign in")
    for name, v, p in todo:
        s, e = got.get(v["id"], (None, None))
        if not (s and e) and not KEY and fetched < 10:
            fetched += 1
            s, e = times(v["id"])
        if not (s and e):   # upcoming, still live, or unreadable: try again next run
            continue
        rows.append({"id": v["id"], "title": v["title"], **p, "start": iso(s), "end": iso(e), "channel": name})
    seen, out = set(), []
    for s in sorted(rows + old, key=lambda s: s["start"], reverse=True):
        if s["id"] not in seen:
            seen.add(s["id"])
            out.append(s)
    out = out[:KEEP]
    print(f"streams: {len(out)} saved, {len(todo)} new to look up, {len(got)} found through the API")
    if out == old:
        print("no change")
        return 0
    with open(OUT, "w") as f:
        json.dump({"updated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "streams": out}, f, ensure_ascii=False, indent=1)
        f.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
