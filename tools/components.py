"""Match centre components for article and story pages: scoreboard, draw bracket and video highlights.

Data shapes (all optional on an article in data/articles/*.json or a story in data/news.json):

"matches": [                                   # first match is shown large; the rest as compact results
  {"label": "Men's singles final", "event": "Asian Championships, Tashkent",
   "sides": [{"name": "Tomokazu Harimoto", "nat": "JPN"}, {"name": "Li Tianyang", "nat": "CHN"}],
   "score": [3, 2],                            # games (singles) or rubbers (team), in side order
   "games": [[1, 11], [9, 11], [11, 7]],        # optional point scores per game, in side order
   "rubbers": [                                 # team ties only: each rubber has the same shape
     {"sides": [{"name": "Zhou Qihao"}, {"name": "Kang Dong-soo"}], "score": [3, 1], "games": [[11, 8], ...]}]}]

"draw": "3250"                                  # file in data/draws/, refreshed during the event

"videos": [{"id": "4waydbwXrog", "title": "...", "channel": "TT11TV"}]   # YouTube IDs, official or rights-holder channels only
"""
import html, json, os, datetime as dt

e = html.escape
# ITTF country codes to flag-icons codes. TPE (Chinese Taipei) uses the Taiwan flag file.
# Other neutral athletes (BLR, AIN) get no flag, just the code.
# Historical teams (img/flags, drawn by Eleven, styled in styles.css): Yugoslavia, the Soviet Union, East Germany and the unified Korea team. Also: Czechoslovakia (TCH) flew the flag the Czech Republic kept in 1993, and West Germany (FRG) the same tricolour as Germany
FLAGS = {"TCH": "cz", "FRG": "de", "SIN": "sg", "YUG": "x-yug", "URS": "x-urs", "GDR": "x-gdr", "COR": "x-cor", "CHN": "cn", "TPE": "tw", "RUS": "ru", "JPN": "jp", "KOR": "kr", "PRK": "kp", "HKG": "hk", "MAC": "mo", "SGP": "sg", "IND": "in", "IRI": "ir", "KAZ": "kz", "UZB": "uz", "THA": "th", "MAS": "my", "INA": "id", "VIE": "vn", "PHI": "ph", "QAT": "qa", "KSA": "sa", "UAE": "ae", "BRN": "bh", "EGY": "eg", "NGR": "ng", "ALG": "dz", "TUN": "tn", "MAR": "ma", "RSA": "za", "FRA": "fr", "GER": "de", "SWE": "se", "DEN": "dk", "NOR": "no", "FIN": "fi", "ENG": "gb-eng", "SCO": "gb-sct", "WAL": "gb-wls", "GBR": "gb", "IRL": "ie", "POR": "pt", "ESP": "es", "ITA": "it", "AUT": "at", "SUI": "ch", "BEL": "be", "NED": "nl", "LUX": "lu", "POL": "pl", "CZE": "cz", "SVK": "sk", "SLO": "si", "CRO": "hr", "SRB": "rs", "BIH": "ba", "MNE": "me", "MKD": "mk", "GRE": "gr", "TUR": "tr", "ROU": "ro", "HUN": "hu", "BUL": "bg", "UKR": "ua", "MDA": "md", "LTU": "lt", "LAT": "lv", "EST": "ee", "ISR": "il", "BRA": "br", "ARG": "ar", "CHI": "cl", "PER": "pe", "COL": "co", "VEN": "ve", "ECU": "ec", "URU": "uy", "PAR": "py", "MEX": "mx", "CUB": "cu", "DOM": "do", "PUR": "pr", "GUA": "gt", "CAN": "ca", "USA": "us", "AUS": "au", "NZL": "nz", "FIJ": "fj", "ANG": "ao", "ANT": "ag", "BEN": "bj", "BLR": "by", "CIV": "ci", "CMR": "cm", "COD": "cd", "CGO": "cg", "CRC": "cr", "GHA": "gh", "GUI": "gn", "MAD": "mg", "MLT": "mt", "MON": "mc", "MRI": "mu", "NCL": "nc", "NRU": "nr", "PNG": "pg", "PYF": "pf", "TAH": "pf", "SEN": "sn", "SLE": "sl", "SYR": "sy", "TOG": "tg", "TTO": "tt", "ARM": "am", "AZE": "az", "GEO": "ge", "BAN": "bd", "PAK": "pk", "SRI": "lk", "NEP": "np", "KUW": "kw", "IRQ": "iq", "JOR": "jo", "LBN": "lb", "OMA": "om", "YEM": "ye", "KGZ": "kg", "TJK": "tj", "TKM": "tm", "MGL": "mn", "CAM": "kh", "LAO": "la", "MYA": "mm", "BRU": "bn", "MDV": "mv", "ISL": "is", "CYP": "cy", "ALB": "al", "KOS": "xk", "AND": "ad", "SMR": "sm", "LIE": "li", "GIB": "gi", "JEY": "je", "GGY": "gg", "IMN": "im", "FRO": "fo", "KEN": "ke", "UGA": "ug", "TAN": "tz", "ZAM": "zm", "ZIM": "zw", "ETH": "et", "SUD": "sd", "LBA": "ly", "BOT": "bw", "NAM": "na", "MOZ": "mz", "GAB": "ga", "CAF": "cf", "CHA": "td", "NIG": "ne", "MLI": "ml", "BUR": "bf", "GAM": "gm", "LBR": "lr", "SEY": "sc", "RWA": "rw", "BDI": "bi", "DJI": "dj", "SOM": "so", "ERI": "er", "MTN": "mr", "CPV": "cv", "STP": "st", "GEQ": "gq", "COM": "km", "LES": "ls", "SWZ": "sz", "MAW": "mw", "BOL": "bo", "PAN": "pa", "HON": "hn", "ESA": "sv", "NCA": "ni", "JAM": "jm", "BAR": "bb", "HAI": "ht", "GUY": "gy", "SUR": "sr", "BAH": "bs", "CAY": "ky", "BER": "bm", "ARU": "aw", "GRN": "gd", "LCA": "lc", "VIN": "vc", "SKN": "kn", "DMA": "dm", "ISV": "vi", "IVB": "vg", "SAM": "ws", "TGA": "to", "VAN": "vu", "SOL": "sb", "GUM": "gu", "COK": "ck", "ASA": "as", "KIR": "ki", "TUV": "tv", "PLW": "pw", "FSM": "fm", "MHL": "mh", "TLS": "tl", "BHU": "bt", "AFG": "af", "PLE": "ps"}


def flag(code):
    f = FLAGS.get((code or "").upper())
    return f'<span class="fi fi-{f}" aria-hidden="true"></span>' if f else ""


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

try:
    from zoneinfo import ZoneInfo
    UK = ZoneInfo("Europe/London")
except Exception:
    UK = dt.timezone.utc


def _winner(score):
    if not score or len(score) != 2 or score[0] == score[1]:
        return None
    return 0 if score[0] > score[1] else 1


def _side(p, won, align):
    nat = f'<span class="sb-nat">{flag(p.get("nat"))}{e(p.get("nat", ""))}</span>' if p.get("nat") else ""
    return f'<div class="sb-side {align}{" won" if won else ""}"><span class="sb-name">{e(p["name"])}</span>{nat}</div>'


def _games_table(m):
    games = m.get("games") or []
    if not games:
        return ""
    head = "".join(f"<th scope=\"col\">{i + 1}</th>" for i in range(len(games)))
    rows = ""
    for s, p in enumerate(m["sides"]):
        cells = "".join(f'<td class="{"g-won" if g[s] > g[1 - s] else ""}">{g[s]}</td>' for g in games)
        rows += f'<tr><th scope="row">{e(p["name"])}</th>{cells}</tr>'
    return f'<div class="sb-games-wrap"><table class="sb-games"><caption class="sr-only">Points per game</caption><thead><tr><th scope="col">Game</th>{head}</tr></thead><tbody>{rows}</tbody></table></div>'


def _chips(games):
    if not games:
        return ""
    return '<span class="chips">' + "".join(f'<span class="chip">{g[0]}–{g[1]}</span>' for g in games) + "</span>"


def _tag(p):
    """The small tag after a name: the player's team in a domestic tie (a province or club), else the country code."""
    if p.get("team"):
        return f' <small>{e(p["team"])}</small>'
    return f' <small>{flag(p["nat"])}{e(p["nat"])}</small>' if p.get("nat") else ""


def _compact(m, label=None):
    w = _winner(m.get("score"))
    a, b = m["sides"]
    score = f'{m["score"][0]}–{m["score"][1]}' if m.get("score") else "v"
    lab = label if label is not None else m.get("label", "")
    return f"""<div class="sb-row">
  {f'<span class="sb-row-label">{e(lab)}</span>' if lab else ""}
  <span class="sb-row-a{" won" if w == 0 else ""}">{e(a["name"])}{_tag(a)}</span>
  <span class="sb-row-score">{score}</span>
  <span class="sb-row-b{" won" if w == 1 else ""}">{e(b["name"])}{_tag(b)}</span>
  {_chips(m.get("games"))}
</div>"""


def _gender(m):
    label = (m.get("label") or "").lower()
    if label.startswith("women") or label.startswith("girls"):
        return "W"
    if label.startswith("men") or label.startswith("boys"):
        return "M"
    return None


def _with_team_nats(r, m):
    """Players in a team tie inherit their team's country, so each match shows a flag. In a domestic tie
    (match "domestic": true, e.g. provinces at the Chinese National Championships) they show their team's name instead."""
    sides = []
    for i, p in enumerate(r["sides"]):
        p = dict(p)
        if not p.get("nat") and m["sides"][i].get("nat"):
            p["nat"] = m["sides"][i]["nat"]
        if m.get("domestic") and not p.get("team"):
            p["team"] = m["sides"][i]["name"]
        sides.append(p)
    return {**r, "sides": sides}


def _detail(m):
    if m.get("rubbers"):
        tie = f'{m["sides"][0]["name"]} v {m["sides"][1]["name"]}'
        full = not m.get("score") or len(m["rubbers"]) >= sum(m["score"])   # only some matches known: their order isn't either
        return ('<div class="sb-rubbers">' + "".join(_compact(_with_team_nats(r, m), label=f"{tie}, match {i + 1}" if full else tie)
                                                    for i, r in enumerate(m["rubbers"])) + "</div>")
    return _games_table(m)


def compact_with_rubbers(m):
    """A result row, followed by each match of a team tie so it is clear they belong to the tie."""
    return _compact(m) + (_detail(m) if m.get("rubbers") else "")


def _headline(m, i=0, show_event=True, with_detail=True):
    w = _winner(m.get("score"))
    a, b = m["sides"]
    meta = "".join(f"<span>{e(x)}</span>" for x in (m.get("label"), m.get("event") if show_event else None) if x)
    s = m.get("score") or ["", ""]
    detail = _detail(m) if with_detail else ""
    return f"""<div class="sb-top h{i}">
    <div class="sb-meta">{meta}</div>
    <div class="sb-main">
      {_side(a, w == 0, "left")}
      <div class="sb-score" aria-label="{s[0]} to {s[1]}"><b>{s[0]}</b><i aria-hidden="true">–</i><b>{s[1]}</b></div>
      {_side(b, w == 1, "right")}
    </div>
    <p class="sb-status">{e(m.get("status", "Final result"))}</p>
  </div>
  <div class="sb-detail h{i}">{detail}</div>"""


def scoreboard(matches):
    """Headline result(s), then the rest as an equal-weight list.

    Rule: never give one gender's result prominence over the other. When a story
    covers both men's and women's events, the first men's and first women's results
    are shown side by side at the same size. A story about one gender's events only
    keeps a single headline.
    """
    if not matches:
        return ""
    men = next((m for m in matches if _gender(m) == "M"), None)
    women = next((m for m in matches if _gender(m) == "W"), None)
    if men and women:
        heads = [m for m in matches if m is men or m is women]  # keep the story's own order
    else:
        heads = [matches[0]]
    rest = [m for m in matches if not any(m is h for h in heads)]
    pair = len(heads) == 2
    # In a pair, extra detail sits under the cards only if both have it; otherwise it moves
    # down to the results list so neither headline outweighs the other.
    details_under = not pair or all(_detail(h) for h in heads)
    moved = "" if details_under else "".join(
        f'<h3 class="sb-sub">{e(h.get("label", ""))}: match by match</h3>{_detail(h)}' for h in heads if _detail(h))
    more = ""
    if rest or moved:
        more = '<div class="sb-more"><h2 class="sb-more-title">More results</h2>' + moved + "".join(compact_with_rubbers(x) for x in rest) + "</div>"
    event = next((h.get("event") for h in heads if h.get("event")), None)
    strip = f'<div class="sb-event">{e(event)}</div>' if pair and event else ""
    return f"""<section class="scoreboard{" sb-pair" if pair else ""}" aria-label="Results">
  {strip}
  <div class="sb-heads">{"".join(_headline(h, i, show_event=not pair, with_detail=details_under) for i, h in enumerate(heads))}</div>
  {more}
</section>"""


def _uk_time(iso):
    t = dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(UK)
    return f"{t:%a} {t.day} {t:%b}, {t:%H:%M}"


LINKS = {}   # people.key(name) -> profile URL, set by build_site once the roster is known; names matching two players stay plain


def set_links(by_name):
    import people
    seen = {}
    LINKS.clear()
    for n, u in by_name.items():
        k = people.key(n)
        if k in seen and seen[k] != u:
            seen[k] = None
        else:
            seen[k] = u
    LINKS.update({k: u for k, u in seen.items() if u})


def player_link(name):
    """A player's name as a link to their profile when they have one; a doubles pair ("A / B") links each partner."""
    import people
    out = []
    for part in (name or "").split(" / "):
        u = LINKS.get(people.key(part))
        out.append(f'<a href="{e(u)}">{e(part)}</a>' if u else e(part))
    return " / ".join(out)


def _bracket(ev):
    cols = []
    for rd in ev["rounds"]:
        boxes = []
        for m in rd["matches"]:
            ps = m.get("players") or [None, None]
            scores = (m.get("score") or "").split(" ")[0].replace("–", "-").split("-") if m.get("score") else ["", ""]   # "3-0 (11:6,...)" -> games won
            if len(scores) != 2:
                scores = ["", ""]
            rows = []
            for i, p in enumerate(ps):
                if not p:
                    rows.append('<div class="br-p pending"><span class="nm">To be decided</span></div>')
                    continue
                seed = f'<span class="seed">{p["seed"]}</span>' if p.get("seed") else '<span class="seed"></span>'
                won = " won" if m.get("winner") == i else (" lost" if m.get("winner") is not None else "")
                rows.append(f'<div class="br-p{won}">{seed}<span class="nm">{player_link(p["name"])}</span><span class="nat">{flag(p["nat"])}{e(p["nat"])}</span><span class="sc">{e(scores[i].strip())}</span></div>')
            when = f'<span class="br-when"><time datetime="{m["when"]}" data-lt="dhm">{_uk_time(m["when"])}</time></span>' if m.get("when") and m.get("winner") is None else ""
            boxes.append(f'<div class="br-slot">{when}<div class="br-match">{"".join(rows)}</div></div>')
        cols.append(f'<div class="br-round"><h3>{e(rd["round"])}</h3><div class="br-matches">{"".join(boxes)}</div></div>')
    return "".join(cols)


def champions(ref):
    """Winners of each event in a finished draw: [{event, champion, runner_up, score, games}], or [] if any final is unplayed."""
    if not ref:
        return []
    path = os.path.join(ROOT, "data", "draws", f"{ref}.json")
    if not os.path.exists(path):
        return []
    out = []
    for key, ev in json.load(open(path, encoding="utf-8"))["events"].items():
        rounds = ev.get("rounds") or []
        fin = rounds[-1] if rounds and rounds[-1].get("round", "").lower() == "final" else None
        m = fin and fin.get("matches") and fin["matches"][0]
        if not m or m.get("winner") not in (0, 1) or not m.get("score"):
            return []
        w = m["winner"]
        sc, _, games = m["score"].partition(" ")
        a, b = sc.split("-")
        gl = [g for g in (x.split(":") for x in games.strip("()").split(",") if ":" in x) if g != ["0", "0"]]
        if gl and all(sorted(g) == ["0", "11"] for g in gl):   # WTT records a walkover as 11-0 games
            out.append({"key": key, "event": ev["name"], "champion": m["players"][w], "runner_up": m["players"][1 - w],
                        "score": "", "games": "", "walkover": True, "when": m.get("when")})
            continue
        out.append({"key": key, "event": ev["name"], "champion": m["players"][w], "runner_up": m["players"][1 - w],
                    "score": f"{max(a, b)}-{min(a, b)}", "games": ", ".join(f"{g[w]}-{g[1 - w]}" for g in (x.split(":") for x in games.strip("()").split(",") if ":" in x) if g != ["0", "0"]), "when": m.get("when")})
    return out


def draw(ref):
    if not ref:
        return ""
    path = os.path.join(ROOT, "data", "draws", f"{ref}.json")
    if not os.path.exists(path):
        return ""
    d = json.load(open(path, encoding="utf-8"))
    evs = list(d["events"].items())
    tabs = ""
    if len(evs) > 1:
        tabs = '<div class="toggle draw-toggle" role="group" aria-label="Draw">' + "".join(
            f'<button type="button" data-draw="{k}" aria-pressed="{"true" if i == 0 else "false"}">{e(v["name"])}</button>' for i, (k, v) in enumerate(evs)) + "</div>"
    panels = "".join(
        f'<div class="bracket" data-draw-panel="{k}"{"" if i == 0 else " hidden"} tabindex="0" aria-label="{e(v["name"])} draw">{_bracket(v)}</div>' for i, (k, v) in enumerate(evs))
    upd = dt.datetime.fromisoformat(d["updated"].replace("Z", "+00:00")).astimezone(UK)
    return f"""<section class="draw" aria-labelledby="draw-h">
  <div class="draw-head"><h2 id="draw-h">The draw</h2>{tabs}</div>
  <p class="draw-note">Seeds shown in grey. <span data-tz-note>Times are UK time.</span> Times are approximate. Scroll sideways to follow each round.</p>
  {panels}
  <p class="draw-note">Official draw from <a href="{e(d["source"])}" rel="noopener">World Table Tennis</a>, updated {upd.day} {upd:%B}, {upd:%H:%M}.</p>
</section>"""


def thumb(vid):
    """HD thumbnail, falling back to the standard one if the upload has no HD version."""
    return (f'<img src="https://i.ytimg.com/vi/{e(vid)}/maxresdefault.jpg" alt="" '
            f'onerror="this.onerror=null;this.src=\'https://i.ytimg.com/vi/{e(vid)}/hqdefault.jpg\'">')


def video_hero(v):
    """Lead image for a story with official video: the video's own preview, playing in place."""
    return f"""<figure class="article-hero video-hero">
  <button type="button" class="yt" data-yt="{e(v['id'])}" aria-label="Play video: {e(v['title'])}">
    {thumb(v['id'])}<span class="yt-play" aria-hidden="true"></span>
    <span class="yt-label"><span class="yt-badge">Watch</span>{e(v['title'])}</span>
  </button>
  <figcaption>Video: {e(v.get('channel', 'YouTube'))}</figcaption>
</figure>"""


def video_inline(v):
    """One video inside an article body, under the section it belongs to (body marker {{video:<id>|<caption>|<channel>}})."""
    return f"""<figure class="video body-video">
  <button type="button" class="yt" data-yt="{e(v['id'])}" aria-label="Play video: {e(v['title'])}">
    <img src="https://i.ytimg.com/vi/{e(v['id'])}/hqdefault.jpg" alt="" loading="lazy" width="480" height="360">
    <span class="yt-play" aria-hidden="true"></span>
  </button>
  <figcaption>{e(v['title'])}<span>Video: {e(v.get('channel', 'YouTube'))}</span></figcaption>
</figure>"""


def videos(vs):
    if not vs:
        return ""
    items = "".join(f"""<figure class="video">
  <button type="button" class="yt" data-yt="{e(v['id'])}" aria-label="Play video: {e(v['title'])}">
    <img src="https://i.ytimg.com/vi/{e(v['id'])}/hqdefault.jpg" alt="" loading="lazy" width="480" height="360">
    <span class="yt-play" aria-hidden="true"></span>
  </button>
  <figcaption>{e(v['title'])}<span>Video: {e(v.get('channel', 'YouTube'))}</span></figcaption>
</figure>""" for v in vs)
    return f'<section class="videos" aria-labelledby="vid-h"><h2 id="vid-h">Watch</h2><div class="video-grid{" one" if len(vs) == 1 else ""}">{items}</div></section>'


def social(posts):
    """Official Instagram or X posts, shown through each platform's own embed code (which keeps the
    photo with its owner and credits the account). Only official accounts: WTT, ITTF, federations,
    clubs, leagues and the players themselves."""
    if not posts:
        return ""
    items, scripts = [], set()
    for p in posts:
        url = e(p["url"])
        if p["platform"] == "instagram":
            items.append(f'<blockquote class="instagram-media" data-instgrm-permalink="{url}" data-instgrm-version="14"><a href="{url}" rel="noopener">View this post from {e(p.get("account", "Instagram"))} on Instagram</a></blockquote>')
            scripts.add('<script async src="https://www.instagram.com/embed.js"></script>')
        elif p["platform"] == "x":
            items.append(f'<blockquote class="twitter-tweet" data-dnt="true" data-conversation="none"><a href="{url}" rel="noopener">View this post from {e(p.get("account", "X"))} on X</a></blockquote>')
            scripts.add('<script async src="https://platform.twitter.com/widgets.js" charset="utf-8"></script>')
    return f'<section class="social" aria-labelledby="soc-h"><h2 id="soc-h">From the event</h2><div class="social-grid">{"".join(items)}</div>{"".join(sorted(scripts))}</section>'


SCRIPT = """<script>
// Match centre filters together: the event buttons, "Find a player" and the country list (remembered on this browser)
function mcApply(box) {
  var on = box.querySelector('.mc-filter button[aria-pressed="true"]'), g = on ? on.dataset.g : "all";
  var q = ((box.querySelector(".mc-q") || {}).value || "").trim().toLowerCase(), c = (box.querySelector(".mc-nat") || {}).value || "";
  box.querySelectorAll(".mc-row").forEach(function (r) {
    var n = r.nextElementSibling, sub = n && n.classList.contains("mc-rubs-wrap") ? n.textContent : "";   // a tie's matches count too
    var ok = (g === "all" || r.dataset.g === g) && (!q || (r.textContent + " " + sub).toLowerCase().indexOf(q) >= 0)
      && (!c || (" " + (r.dataset.nats || "") + " ").indexOf(" " + c + " ") >= 0);
    r.hidden = !ok;
    if (sub || (n && n.classList.contains("mc-rubs-wrap"))) n.hidden = !ok;
  });
  box.querySelectorAll(".mc-day").forEach(function (p) {
    var none = !p.querySelector(".mc-row:not([hidden])"), msg = p.querySelector(".mc-none");
    if (none && !msg) p.insertAdjacentHTML("beforeend", '<p class="mc-none">No matches on this day for that search.</p>');
    if (!none && msg) msg.remove();
  });
}
document.addEventListener("input", function (ev) { var b = ev.target.closest(".mc-q"); if (b) mcApply(b.closest(".mc")); });
document.addEventListener("change", function (ev) {
  var s = ev.target.closest(".mc-nat");
  if (!s) return;
  try { localStorage.setItem("eleven-mc-nat", s.value); } catch (e) {}
  mcApply(s.closest(".mc"));
});
document.addEventListener("DOMContentLoaded", function () {
  var c = ""; try { c = localStorage.getItem("eleven-mc-nat") || ""; } catch (e) {}
  if (!c) return;
  document.querySelectorAll(".mc .mc-nat").forEach(function (s) {
    if (s.querySelector('option[value="' + c + '"]')) { s.value = c; mcApply(s.closest(".mc")); }
  });
});
document.addEventListener("click", function (ev) {
  var b = ev.target.closest(".yt");
  if (b) {
    var f = document.createElement("iframe");
    f.src = "https://www.youtube-nocookie.com/embed/" + b.dataset.yt + "?autoplay=1&rel=0";
    f.title = b.getAttribute("aria-label").replace("Play video: ", "");
    f.allow = "accelerometer; autoplay; encrypted-media; gyroscope; picture-in-picture; web-share";
    f.allowFullscreen = true;
    b.replaceWith(f);
    return;
  }
  var d = ev.target.closest(".mc-tabs button");
  if (d) {   // match centre: one day at a time
    var mc = d.closest(".mc");
    mc.querySelectorAll(".mc-tabs button").forEach(function (x) { x.setAttribute("aria-selected", String(x === d)); });
    mc.querySelectorAll(".mc-day").forEach(function (p) { p.hidden = p.dataset.day !== d.dataset.day; });
    return;
  }
  var g = ev.target.closest(".mc-filter button");
  if (g) {   // match centre: all matches or one event
    var box = g.closest(".mc");
    box.querySelectorAll(".mc-filter button").forEach(function (x) { x.setAttribute("aria-pressed", String(x === g)); });
    mcApply(box);
    return;
  }
  var t = ev.target.closest(".draw-toggle button");
  if (t) {
    var s = t.closest(".draw");
    s.querySelectorAll(".draw-toggle button").forEach(function (x) { x.setAttribute("aria-pressed", String(x === t)); });
    s.querySelectorAll("[data-draw-panel]").forEach(function (p) { p.hidden = p.dataset.drawPanel !== t.dataset.draw; });
  }
});
</script>"""


SUBNAVS = {"events": [("/events/", "Tournaments"), ("/schedule.html", "Schedule and calendar")],
           "players": [("/rankings.html", "World rankings"), ("/players/", "Player profiles")],
           "guide": [("/guide/", "Guides"), ("/#Equipment", "Equipment news")]}


def tour_tabs(cur):
    """The Tournaments section's tabs: Upcoming, Past and Club fixtures (the events index, switched by its script) and Full calendar (the schedule)."""
    tabs = (("upcoming", "/events/#upcoming", "Upcoming"), ("past", "/events/#past", "Past events"), ("clubs", "/events/#clubs", "Club fixtures"),
            ("calendar", "/schedule.html", "Full calendar"))
    short = {"past": "Past", "clubs": "Clubs", "calendar": "Calendar"}   # labels on phones, so four tabs fit on one line
    label = lambda k, t: f'<span class="t-long">{t}</span><span class="t-short">{short[k]}</span>' if k in short else t
    return ('<nav class="ev-tabs" aria-label="Tournaments">' + "".join(
        f'<a href="{u}"{f' data-tab="{k}"' if k != "calendar" else ""} aria-selected="{str(k == cur).lower()}"{' aria-current="page"' if k == cur else ""}>{label(k, t)}</a>'
        for k, u, t in tabs) + "</nav>")


def subnav(group, cur):
    """The second row of links under a top-level section (Events, Players, Guide)."""
    links = "".join(f'<a href="{u}"{' aria-current="page"' if u == cur else ""}>{t}</a>' for u, t in SUBNAVS[group])
    return f'<nav class="subnav" aria-label="{group.title()}">{links}</nav>'


# Pagination for long lists: any element with data-page="N" shows N children at a time, with numbered pages under it.
# Without JavaScript every row shows. A list whose container has the class "pg-all" (a search in progress) shows
# every row that is not hidden, and its page buttons step aside.
PAGER = """<script>(function(){document.querySelectorAll('[data-page]').forEach(function(list){
// data-skip: items shown above the list on the first page (the players page's top-10 cards), so page one holds n-skip rows and the labels count them
var n=+list.dataset.page,skip=+(list.dataset.skip||0),items=[].slice.call(list.children),lead=skip?list.previousElementSibling:null;
function pg(k){return k<n-skip?0:1+Math.floor((k-(n-skip))/n);}
var pages=items.length?pg(items.length-1)+1:0,cur=0,total=items.length+skip;if(pages<2)return;
function label(i){return (i*n+1)+'\u2013'+Math.min(total,(i+1)*n);}
// One compact row: previous, a menu of ranges, next. Fits a phone on one line whatever the list length.
var nav=document.createElement('nav');nav.className='pager';nav.setAttribute('aria-label','Pages');
var opts='';for(var j=0;j<pages;j++)opts+='<option value="'+j+'">'+label(j)+'</option>';
nav.innerHTML='<button type="button" class="pg-step" data-d="-1" aria-label="Previous page">&lsaquo;<span class="pg-word"> Previous</span></button>'+
'<label class="pg-pick"><span class="sr-only">Show</span><select>'+opts+'</select><span class="pg-of">of '+total+'</span></label>'+
'<button type="button" class="pg-step" data-d="1" aria-label="Next page"><span class="pg-word">Next </span>&rsaquo;</button>';
var host=list.closest('table')||list;host.after(nav);
var sel=nav.querySelector('select'),prev=nav.querySelector('[data-d="-1"]'),next=nav.querySelector('[data-d="1"]');
function go(i,scroll){cur=Math.max(0,Math.min(pages-1,i));items.forEach(function(el,k){el.classList.toggle('pg-off',pg(k)!==cur);});if(lead)lead.hidden=cur>0;
sel.value=cur;prev.disabled=!cur;next.disabled=cur>=pages-1;
if(scroll)(list.closest('section')||host).scrollIntoView({block:'start'});}
nav.addEventListener('click',function(ev){var b=ev.target.closest('.pg-step');if(b&&!b.disabled)go(cur+(+b.dataset.d),true);});
sel.addEventListener('change',function(){go(+sel.value,true);});
list.pagerGo=go;go(0,false);});})();</script>"""


# The reader-support box (Ko-fi), shown straight after the text of news, analysis and guide pages
SUPPORT_CTA = '<aside class="support-cta"><svg class="sup-ico" viewBox="0 0 40 40" aria-hidden="true"><g class="sup-fg" transform="rotate(40 20 20)"><ellipse cx="20" cy="14" rx="11" ry="11.5"/><path d="M17 24h6l-.6 13a2.4 2.4 0 0 1-4.8 0z"/></g><circle cx="35.5" cy="5.5" r="3.4" fill="#FF6B1A"/></svg><p><b>Keep Eleven going.</b> Free, independent, no betting ads. Support from readers keeps the site running. <a href="https://ko-fi.com/11tabletennis" target="_blank" rel="noopener">Support Eleven</a></p></aside>'
