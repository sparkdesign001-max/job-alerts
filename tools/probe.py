"""Probe a careers URL from the Actions runner and report what it looks like."""
import json, re, sys, urllib.request
sys.path.insert(0, ".")
from scanner import http
for url in sys.argv[1:]:
    print("==", url)
    try:
        page = http(url, headers={"Accept": "text/html"})
    except Exception as e:
        print("  FETCH ERROR", e); continue
    print("  bytes", len(page))
    m = re.search(r"phApp\.ddo\s*=\s*(\{.*?\});\s*phApp", page, re.S)
    if m:
        d = json.loads(m.group(1))
        print("  phenom keys", list(d)[:20])
        for k, v in d.items():
            if isinstance(v, dict) and "data" in v and isinstance(v["data"], dict) and "jobs" in v["data"]:
                jobs = v["data"]["jobs"]
                print("  ", k, "jobs:", len(jobs), "total:", v["data"].get("totalHits") or v.get("totalHits"))
                if jobs: print("   sample:", json.dumps(jobs[0])[:900])
    else:
        print("  no phApp.ddo; markers:", [x for x in ("phenom", "workday", "icims", "greenhouse", "lever.co", "ashby", "successfactors", "oraclecloud", "taleo") if x in page.lower()])
        print("  head:", re.sub(r"\s+", " ", page[:400]))
