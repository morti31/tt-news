"""Flags repeated or near-duplicate paragraphs, duplicate headings and empty sections in an article.
Usage: python3 tools/check_repeats.py data/articles/<slug>.json [...]   Exit code 1 if anything is found."""
import json, re, sys, itertools
def check(path):
    d = json.load(open(path))
    prose = [(i, b) for i, b in enumerate(d["body"]) if isinstance(b, str) and not b.startswith(("- ", "{{", "Group "))]
    bad = []
    heads = [b for i, b in prose if b.startswith("## ")]
    if len(heads) != len(set(heads)):
        bad.append("duplicate heading")
    body = d["body"]
    for i, b in enumerate(body[:-1]):
        if isinstance(b, str) and b.startswith("## ") and isinstance(body[i + 1], str) and body[i + 1].startswith("## "):
            bad.append(f"empty section at item {i}")
    # real paragraphs only: labels, bold fixture lines and "Semi-finals:" captions are short and name the same players
    paras = [(i, b) for i, b in prose if not b.startswith(("## ", "**")) and len(b.split()) >= 15 and not b.rstrip().endswith(":")]
    for (i, a), (j, b) in itertools.combinations(paras, 2):
        A = set(re.findall(r"\w+", a.lower())); B = set(re.findall(r"\w+", b.lower()))
        sim = len(A & B) / max(1, min(len(A), len(B)))
        if sim > 0.8:
            bad.append(f"items {i} and {j} overlap ({sim:.0%})")
    return bad
if __name__ == "__main__":
    code = 0
    for p in sys.argv[1:]:
        for m in check(p):
            print(p, ":", m); code = 1
    sys.exit(code)
