"""Pro setups and product specifications from Butterfly's own pages (the equipment hub, EQUIPMENT.md).

Butterfly's sponsoring pages (butterfly-global.com/en/sponsoring/detail/<player>.html) list each sponsored player's
equipment "as of" a date, in the order blade, forehand rubber, backhand rubber (checked against Lin Yun-ju, December
2026: Viscaria Super ALC, Zyre 03 forehand, Dignics 05 backhand). A rubber from another maker is not listed, so a page
with one Butterfly rubber says nothing about which side it is on. Its product pages give the specification table.

  python3 tools/equipment_butterfly.py            update every bio that has a "butterfly" page slug, and the products
  python3 tools/equipment_butterfly.py --find     print Butterfly pages that match a ranked player without one

A bio's equipment is replaced when Butterfly's "as of" date is from 2024 or later and either newer than the bio's
"confirmed" date or the bio's source is a secondary one (Wikipedia, a database or a shop). Facts only (names, codes, figures): never copy Butterfly's descriptions or photos.
"""
import glob, html, json, os, re, sys, unicodedata, urllib.request, datetime as dt

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BASE = "https://www.butterfly-global.com"
UA = {"User-Agent": "Mozilla/5.0 (compatible; Eleven equipment hub; +https://eleventabletennis.com/about)"}
PROD = os.path.join(ROOT, "data", "equipment", "products")


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40).read().decode("utf-8", "replace")


def slugify(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def player_page(slug):
    url = f"{BASE}/en/sponsoring/detail/{slug}.html"
    h = get(url)
    asof = re.search(r"as of\s*([A-Za-z]+ \d+, \d{4})", h)
    i = h.find("playersDetail_product")
    seg = h[i:i + 40000]
    seg = seg[:seg.find("More info")] if "More info" in seg else seg[:15000]
    items = re.findall(r'href="(/en/products/detail/(\d+)\.html)"[^>]*>.*?imgSet_caption">\s*(.*?)\s*</div>', seg, re.S)
    when = dt.datetime.strptime(asof.group(1), "%B %d, %Y").date().isoformat() if asof else None
    return url, when, [(BASE + u, code, html.unescape(name)) for u, code, name in items]


def product_page(url):
    """The specification table: Name, Code, Type, Speed, Spin, Arc, Sponge hardness, Sponge thickness (rubbers);
    Type, Reaction property, Vibration property, Structure, Thickness, Head size (blades)."""
    h = get(url)
    i = h.find("<main")
    s = re.sub(r"<script.*?</script>|<style.*?</style>", "", h[i:], flags=re.S)
    cells = [html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", c))).strip()
             for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", s, re.S)]
    spec = {}
    for k, v in zip(cells[::2], cells[1::2]):
        if k and v and k not in spec:
            spec[k] = v
    return spec


def product_record(url, code, name, kind):
    slug = "butterfly-" + slugify(name)
    path = os.path.join(PROD, slug + ".json")
    p = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {
        "slug": slug, "name": name, "maker": "Butterfly", "kind": kind, "aliases": [], "reviews": []}
    try:
        spec = product_page(url)
    except Exception as ex:
        print("  product page failed:", name, ex)
        spec = {}
    p["maker_url"] = url
    if kind == "rubber":
        p["type"] = p.get("type") or spec.get("Type", "").replace("pimples-in", "rubber").strip().capitalize() or "Rubber"
        p["specs"] = [[k, spec[k]] for k in ("Type", "Technology", "Sponge thickness", "Sheet color", "Country of origin") if spec.get(k)]
        p["maker_figures"] = {k: spec[k] for k in ("Speed", "Spin", "Arc", "Sponge hardness") if spec.get(k)}
    else:
        p["type"] = p.get("type") or spec.get("Type", "Blade").capitalize()
        p["specs"] = [[k, spec[k]] for k in ("Type", "Structure", "Thickness", "Head size", "Country of origin") if spec.get(k)]
        p["maker_figures"] = {k: spec[k] for k in ("Reaction property", "Vibration property") if spec.get(k)}
    p["maker_scale"] = "Butterfly's own scale"
    p["checked"] = dt.date.today().isoformat()
    os.makedirs(PROD, exist_ok=True)
    json.dump(p, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(path, "a").write("\n")
    return slug


def main():
    bios = []
    for f in sorted(glob.glob(os.path.join(ROOT, "data", "players", "*.json"))):
        if os.path.basename(f) in ("wtt.json", "wanted.json"):
            continue
        d = json.load(open(f, encoding="utf-8"))
        if isinstance(d, dict) and d.get("butterfly"):
            bios.append((f, d))
    done = {}
    for f, d in bios:
        try:
            url, when, items = player_page(d["butterfly"])
        except Exception as ex:
            print("failed:", d["name"], ex)
            continue
        if not items or not when or when < "2024-01-01":
            print("skipped (none listed or before 2024):", d["name"], when)
            continue
        eq = d.get("equipment") or {}
        weak = any(w in (eq.get("source") or "") for w in ("wikipedia.org", "tabletennis-reference.com", "revspin.net", "paddlepalace.com"))
        if eq.get("confirmed", "") > when and eq.get("source") != url and not weak:   # a newer official source wins
            print("kept newer setup:", d["name"])
            continue
        blades = [(u, c, n) for u, c, n in items if c.startswith(("2", "3"))]
        rubbers = [(u, c, n) for u, c, n in items if not c.startswith(("2", "3"))]
        new = {"sponsor": "Butterfly", "confirmed": when, "source": url}
        if blades:
            new["blade"] = blades[0][2]
        elif eq.get("blade") and eq.get("source") != url:
            new["blade"] = eq["blade"]   # Butterfly lists no blade (a custom one): keep what another source said
            new["blade_source"] = eq.get("blade_source") or eq.get("source")
        if len(rubbers) >= 2:
            new["forehand"], new["backhand"] = rubbers[0][2], rubbers[1][2]
        elif rubbers:
            new["other"] = [rubbers[0][2]]
            new["note"] = "Butterfly lists one rubber and doesn't say which side it is on"
        for u, c, n in items:
            if u not in done:
                done[u] = product_record(u, c, n, "blade" if c.startswith(("2", "3")) else "rubber")
        d["equipment"] = new
        raw = open(f, encoding="utf-8").read()
        open(f, "w", encoding="utf-8").write(json.dumps(d, ensure_ascii=False, indent=1) + ("\n" if raw.endswith("\n") else ""))
        print("updated:", d["name"], when, " / ".join(n for _, _, n in items))


if __name__ == "__main__":
    main()
