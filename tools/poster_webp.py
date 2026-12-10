"""Smaller WebP copies of the posters for lists and phones (img/posters/w/<name>-640.webp and -1280.webp), made at build.

The originals are 1600px JPEGs (88 KB on average); the tournaments index showed dozens of them at thumbnail size.
build_events.poster_picture() points browsers at these copies and keeps the JPEG as the fallback. Copies are remade
when a poster's contents change (img/posters/w/manifest.json holds each poster's hash). The folder is not committed:
deploy.yml keeps it in the GitHub Actions cache, so a deploy only converts new or re-rendered posters.
"""
import glob, hashlib, json, os
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SRC = os.path.join(ROOT, "img", "posters")
OUT = os.path.join(SRC, "w")
WIDTHS = (640, 1280)


def main():
    os.makedirs(OUT, exist_ok=True)
    mf_path = os.path.join(OUT, "manifest.json")
    try:
        mf = json.load(open(mf_path))
    except (OSError, ValueError):
        mf = {}
    made = 0
    for f in sorted(glob.glob(os.path.join(SRC, "*.jpg"))):
        stem = os.path.basename(f)[:-4]
        h = hashlib.md5(open(f, "rb").read()).hexdigest()[:10]
        if mf.get(stem) == h and all(os.path.exists(os.path.join(OUT, f"{stem}-{w}.webp")) for w in WIDTHS):
            continue
        im = Image.open(f).convert("RGB")
        for w in WIDTHS:
            if im.width <= w and w != WIDTHS[0]:
                im.save(os.path.join(OUT, f"{stem}-{w}.webp"), "WEBP", quality=78, method=4)
                continue
            im.resize((w, round(im.height * w / im.width)), Image.LANCZOS).save(os.path.join(OUT, f"{stem}-{w}.webp"), "WEBP", quality=78, method=4)
        mf[stem] = h
        made += 1
    json.dump(mf, open(mf_path, "w"), indent=0, sort_keys=True)
    print(f"poster WebP copies: {made} made, {len(mf)} in all")


if __name__ == "__main__":
    main()
