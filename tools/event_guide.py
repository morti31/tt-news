"""Long-form guide for a big future event (data/event-guides/<event id>.json), shown on its hub page.

Wikipedia-style reference sections (events, schedule, qualification, venue, history) written by hand, plus two that build
themselves: "rankings" (current world top ten) and "host" (the host nation's best-ranked players). Used for the
Olympic Games; any event can have one.

{"seo_title", "seo_desc", "countdown": ISO UTC start, "strip": [[big, small]], "lead": [md], "facts": [[label, md]],
 "sections": [{"id", "title", "top": bool, "paras": [md], "table": {"head", "rows"}, "sub": {"title", "table"}, "note", "dynamic"}],
 "sources": [[title, url]]}
"""
import json, os, datetime as dt
from html import escape as e

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
COUNTRY = {"United States": "USA"}


def load(eid):
    p = os.path.join(ROOT, "data", "event-guides", f"{eid}.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def _md(s):
    import build_events
    return build_events._md(s)


def _table(t, first_head=True):
    head = "".join(f'<th scope="col">{e(h)}</th>' for h in t["head"])
    rows = "".join("<tr>" + "".join((f'<th scope="row">{_md(c)}</th>' if i == 0 and first_head else f"<td>{_md(c)}</td>") for i, c in enumerate(r)) + "</tr>"
                   for r in t["rows"])
    return f'<div class="cp-scroll"><table class="cp-table eg-table"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>'


def _players(rows):
    import components
    return "".join(f'<li><span class="eg-rk">{r["rank"]}</span><span class="eg-who">{components.flag(r.get("nat"))}{components.player_link(r["name"])}</span>'
                   f'<span class="eg-pts">{r.get("points", "")}</span></li>' for r in rows)


def _dynamic(kind, ev):
    p = os.path.join(ROOT, "data", "rankings.json")
    if not os.path.exists(p):
        return ""
    r = json.load(open(p, encoding="utf-8"))
    when = r.get("date", "")
    try:
        when = f'{dt.date.fromisoformat(when):%-d %B %Y}'
    except ValueError:
        pass
    if kind == "rankings":
        cols = [("Men", r.get("men", [])[:10]), ("Women", r.get("women", [])[:10])]
    else:
        code = COUNTRY.get(ev.get("country"), "")
        cols = [("Men", [x for x in r.get("men", []) if x.get("nat") == code][:5]), ("Women", [x for x in r.get("women", []) if x.get("nat") == code][:5])]
    cols = [(g, rows) for g, rows in cols if rows]
    if not cols:
        return ""
    lists = "".join(f'<div><h3>{g}</h3><ol class="eg-list">{_players(rows)}</ol></div>' for g, rows in cols)
    return f'<div class="eg-cols">{lists}</div><p class="small">ITTF world ranking of {e(when)}. <a href="/rankings.html">Full rankings</a>.</p>'


def section(s, ev):
    body = "".join(f"<p>{_md(p)}</p>" for p in s.get("paras") or [])
    if s.get("dynamic"):
        dyn = _dynamic(s["dynamic"], ev)
        if not dyn:
            return ""
        body += dyn
    if s.get("table"):
        body += _table(s["table"])
    if s.get("sub"):
        body += f'<h3 class="eg-sub">{e(s["sub"]["title"])}</h3>' + _table(s["sub"]["table"])
    if s.get("note"):
        body += f'<p class="small eg-note">{_md(s["note"])}</p>'
    return f'<section class="hub-sec eg-sec" id="{e(s["id"])}"><h2 class="section-title">{e(s["title"])}</h2>{body}</section>'


def render(ev, st):
    """{'top': html beside the sidebar, 'below': html full width, 'jump': [(id, label)], 'facts': [(label, html)]} or None."""
    g = load(ev["id"])
    if not g:
        return None
    strip = ""
    if g.get("countdown") and st == "next":
        start = dt.datetime.fromisoformat(g["countdown"].replace("Z", "+00:00"))
        days = max(0, (start.date() - dt.date.today()).days)
        cells = [(f'<b data-countdown="{e(g["countdown"])}">{days:,}</b>', "days to go")] + [(f"<b>{e(a)}</b>", b) for a, b in g.get("strip") or []]
        strip = '<div class="eg-strip">' + "".join(f"<div>{a}<span>{e(b)}</span></div>" for a, b in cells) + "</div>"
    lead = "".join(f"<p>{_md(p)}</p>" for p in g.get("lead") or [])
    lead = f'<section class="hub-sec eg-lead" id="about">{strip}{lead}</section>' if (lead or strip) else ""
    top, below, jump = [lead], [], [("about", "About")] if lead else []
    for s in g.get("sections") or []:
        h = section(s, ev)
        if h:
            (top if s.get("top") else below).append(h)
            jump.append((s["id"], s.get("short") or s["title"]))
    if g.get("sources"):
        below.append('<section class="hub-sec eg-sources" id="sources"><h2 class="section-title">Sources</h2><ol class="small">' +
                     "".join(f'<li><a href="{e(u)}" rel="noopener">{e(t)}</a></li>' for t, u in g["sources"]) + "</ol></section>")
    script = ('<script>document.querySelectorAll("[data-countdown]").forEach(function(b){var d=Math.ceil((new Date(b.dataset.countdown)-new Date())/864e5);'
              'if(d>=0)b.textContent=d.toLocaleString("en-GB");});</script>') if strip else ""
    return {"top": "".join(top), "below": "".join(below) + script, "jump": jump,
            "facts": [(k, _md(v)) for k, v in g.get("facts") or []], "seo_title": g.get("seo_title"), "seo_desc": g.get("seo_desc"), "h1": g.get("h1")}
