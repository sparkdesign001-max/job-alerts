"""Probe a careers URL from the Actions runner and report what it looks like."""
import json, re, sys
sys.path.insert(0, ".")
from scanner import http

def ddo(page):
    m = re.search(r"phApp\.ddo\s*=\s*(\{.*?\});\s*phApp", page, re.S)
    return json.loads(m.group(1)) if m else None

for url in sys.argv[1:]:
    print("==", url)
    try:
        page = http(url, headers={"Accept": "text/html"})
    except Exception as e:
        print("  FETCH ERROR", e); continue
    d = ddo(page)
    if not d:
        print("  no phApp.ddo; markers:", [x for x in ("phenom", "workday", "icims", "greenhouse", "lever.co", "ashby", "successfactors", "oraclecloud", "taleo", "eightfold") if x in page.lower()])
        print("  head:", re.sub(r"\s+", " ", page[:300])); continue
    data = d["eagerLoadRefineSearch"]["data"]
    j = data["jobs"][0]
    print("  keys:", sorted(j))
    print("  sample:", {k: j.get(k) for k in ("title", "jobId", "jobSeqNo", "country", "postedDate", "dateCreated", "location")})
    sep = "&" if "?" in url else "?"
    p2 = ddo(http(url + sep + "from=10", headers={"Accept": "text/html"}))
    print("  page2 first:", p2["eagerLoadRefineSearch"]["data"]["jobs"][0]["title"] if p2 else None)
    base = re.match(r"(https://[^/]+/[a-z]{2}/[a-z]{2})", url).group(1)
    jp = http(f"{base}/job/{j['jobId']}", headers={"Accept": "text/html"})
    dd = ddo(jp)
    print("  detail keys:", list(dd)[:10] if dd else None)
    if dd and "jobDetail" in dd:
        jd = dd["jobDetail"]["data"]["job"]
        print("  detail desc len:", len(jd.get("description", "")), "keys:", sorted(jd)[:40])
