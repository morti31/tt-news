"""Builds img/flags/flags.webp and flags.css: every flag-icons 4x3 flag in one image, so a page with 150 flags makes one
request instead of 150 (the rankings page took 3.3 seconds loading flags one by one from jsDelivr).

Run by hand when flag-icons changes: npm pack flag-icons@7.2.3, unpack, then
  python3 tools/flag_sprite.py <unpacked package>/flags/4x3
Needs cairosvg and Pillow. Classes match flag-icons (<span class="fi fi-cn">), so no markup changes.
"""
import io, math, os, sys
import cairosvg
from PIL import Image

SRC = sys.argv[1]
ROOT = os.path.join(os.path.dirname(__file__), "..")
W, H = 40, 30   # drawn at twice the largest display size (about 20 x 15 px)
codes = sorted(f[:-4] for f in os.listdir(SRC) if f.endswith(".svg"))
cols = 16
rows = math.ceil(len(codes) / cols)
sheet = Image.new("RGBA", (cols * W, rows * H), (0, 0, 0, 0))
css = []
for i, c in enumerate(codes):
    png = cairosvg.svg2png(url=os.path.join(SRC, c + ".svg"), output_width=W, output_height=H)
    sheet.paste(Image.open(io.BytesIO(png)).convert("RGBA"), ((i % cols) * W, (i // cols) * H))
    x = (i % cols) / (cols - 1) * 100
    y = (i // cols) / (rows - 1) * 100 if rows > 1 else 0
    css.append(f".fi-{c}{{background-position:{x:.4g}% {y:.4g}%}}")
sheet.save(os.path.join(ROOT, "img", "flags", "flags.webp"), "WEBP", quality=88, method=6)
head = (".fi{background-image:url(/img/flags/flags.webp?v=1);background-repeat:no-repeat;"
        f"background-size:{cols * 100}% {rows * 100}%;position:relative;display:inline-block;width:1.333333em;line-height:1em}}"
        ".fi:before{content:\"\\00a0\"}")
open(os.path.join(ROOT, "img", "flags", "flags.css"), "w").write(head + "".join(css) + "\n")
print(len(codes), "flags,", os.path.getsize(os.path.join(ROOT, "img", "flags", "flags.webp")) // 1024, "KB")
