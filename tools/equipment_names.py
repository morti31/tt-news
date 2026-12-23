"""Tidy product names copied from databases written in capitals ("HURRICANEⅢ NATIONAL RUBBER BLUE SPONGE" ->
"Hurricane 3 National (blue sponge)", "ZYRE-03" -> "Zyre 03"). Used when a setup comes from a database rather than
the maker (EQUIPMENT.md)."""
import re

ROMAN = {"Ⅰ": "1", "Ⅱ": "2", "Ⅲ": "3", "Ⅳ": "4", "Ⅴ": "5", "Ⅷ": "8"}
SHORT_KEEP = 3
WORD = {"NEO": "Neo", "PRO": "Pro", "SUN": "Sun", "OFF/S": "OFF/S"}   # all-capital words this long or shorter stay as they are (ALC, ZLC, VCO, OFF, MX)


def tidy(name):
    s = name or ""
    for k, v in ROMAN.items():
        s = s.replace(k, v)
    s = re.sub(r"\bHURRICANE\s*(\d)", r"HURRICANE \1", s, flags=re.I)
    s = re.sub(r"\bRUBBER\b", "", s, flags=re.I)
    s = re.sub(r"\bBLUE SPONGE\b", "(blue sponge)", s, flags=re.I)
    s = re.sub(r"\b(ZYRE)-(\d+)", r"\1 \2", s, flags=re.I)
    out = []
    for w in s.split():
        letters = re.sub(r"[^A-Za-zÀ-ÿ]", "", w)
        if w in WORD:
            w = WORD[w]
        elif letters and letters.isupper() and len(letters) > SHORT_KEEP:
            w = w[0] + w[1:].lower()
        out.append(w)
    return re.sub(r"\s+", " ", " ".join(out)).replace("( ", "(").strip()
