"""Tell Bing (and the other IndexNow engines: Yandex, Seznam, Naver) about new and changed pages straight after a deploy.

Run twice by .github/workflows/deploy.yml (GitHub usage, a few seconds):
  python3 tools/indexnow.py snapshot   before the deploy: saves the live sitemaps' addresses and lastmod dates
  python3 tools/indexnow.py submit     after the deploy: sends every address that is new or has a newer lastmod

Google does not use IndexNow; it reads the sitemaps. The key file is /<KEY>.txt at the site root.
"""
import json, re, sys, urllib.request

SITE = "https://eleventabletennis.com"
KEY = "19b603601d2f24f70d2a0f4f61359fe3"
SNAP = "/tmp/indexnow-before.json"
MAPS = ("sitemap.xml", "news-sitemap.xml")


def parse(xml):
    out = {}
    for m in re.finditer(r"<loc>([^<]+)</loc>(?:<lastmod>([^<]+)</lastmod>)?", xml):
        out[m.group(1)] = m.group(2) or ""
    return out


def live():
    urls = {}
    for f in MAPS:
        try:
            req = urllib.request.Request(f"{SITE}/{f}", headers={"User-Agent": "Eleven-IndexNow"})
            urls.update(parse(urllib.request.urlopen(req, timeout=20).read().decode("utf-8")))
        except Exception as ex:
            print("could not read", f, ex)
    return urls


def built():
    urls = {}
    for f in MAPS:
        try:
            urls.update(parse(open(f, encoding="utf-8").read()))
        except FileNotFoundError:
            pass
    return urls


def main():
    if sys.argv[1:] == ["snapshot"]:
        json.dump(live(), open(SNAP, "w"))
        return
    try:
        before = json.load(open(SNAP))
    except Exception:
        print("no snapshot, nothing sent")
        return
    after = built()
    if not before:
        print("empty snapshot, nothing sent")
        return
    changed = [u for u, d in after.items() if u not in before or (d and d > before[u])]
    news = [u for u in changed if "/news/" in u]
    if news:
        changed.append(SITE + "/")
    changed = list(dict.fromkeys(changed))[:10000]
    if not changed:
        print("IndexNow: nothing new")
        return
    body = json.dumps({"host": "eleventabletennis.com", "key": KEY, "keyLocation": f"{SITE}/{KEY}.txt", "urlList": changed}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body, headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        r = urllib.request.urlopen(req, timeout=30)
        print(f"IndexNow: sent {len(changed)} addresses, answer {r.status}")
    except urllib.error.HTTPError as ex:
        print(f"IndexNow: {ex.code} {ex.read()[:200]!r}")
    for u in changed[:20]:
        print("  ", u)


if __name__ == "__main__":
    main()
