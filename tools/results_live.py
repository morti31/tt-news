"""Copy the score strip's results from data/news.json into the small data/results-live.json.

The homepage score strip and "On now" panel read this file straight from GitHub (raw.githubusercontent.com),
so new scores show within a few minutes of being pushed instead of waiting 20 to 40 minutes for the site deploy.
Run by .github/workflows/results-live.yml on every push that changes data/news.json.
"""
import json, os, datetime as dt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
news = json.load(open(os.path.join(ROOT, "data", "news.json"), encoding="utf-8"))
out = {"results": news.get("results", [])}
p = os.path.join(ROOT, "data", "results-live.json")
old = None
try:
    old = json.load(open(p, encoding="utf-8")).get("results")
except Exception:
    pass
if old != out["results"]:
    out["updated"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("results-live.json updated")
else:
    print("no change")
