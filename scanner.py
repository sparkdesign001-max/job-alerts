#!/usr/bin/env python3
"""Scan job sources for new postings that match Aiswarya's profile and push each
new match to ntfy. Stdlib only. State (jobs already seen) lives in state/seen.json.

Env:
  NTFY_TOPIC   ntfy topic to publish to (required unless DRY_RUN=1)
  NTFY_SERVER  default https://ntfy.sh
  DRY_RUN=1    print matches, send nothing, still update state
  DEBUG=1      print per-source counts and errors
"""
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import config as C

STATE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "state", "seen.json")
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
DEBUG = os.environ.get("DEBUG") == "1"
DRY = os.environ.get("DRY_RUN") == "1"
LOG = []


def log(*a):
    msg = " ".join(str(x) for x in a)
    LOG.append(msg)
    if DEBUG:
        print(msg, flush=True)


def http(url, data=None, headers=None, timeout=20, retries=2):
    h = {"User-Agent": UA, "Accept": "application/json, text/html;q=0.9",
         "Accept-Language": "en-US,en;q=0.9"}
    h.update(headers or {})
    body = None
    if data is not None:
        body = json.dumps(data).encode()
        h["Content-Type"] = "application/json"
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, data=body, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and attempt < retries:
                time.sleep(4 * (attempt + 1))
                continue
            raise


def strip_tags(s):
    return html.unescape(re.sub(r"<[^>]+>", " ", s or "")).strip()


def job(source, jid, title, company, location, url, posted="", desc=""):
    return {
        "id": f"{source}:{jid}",
        "source": source,
        "title": re.sub(r"\s+", " ", strip_tags(title)),
        "company": re.sub(r"\s+", " ", strip_tags(company)),
        "location": re.sub(r"\s+", " ", strip_tags(location)),
        "url": url,
        "posted": posted,
        "desc": desc,
    }


# ---------------------------------------------------------------- sources

def linkedin(query):
    """LinkedIn public (logged-out) job search, newest first, paging until results run out."""
    out = []
    for n in range(C.LINKEDIN_PAGES):
        if n:
            time.sleep(2)
        params = {
            "keywords": query,
            "location": "United States",
            "geoId": "103644278",
            "f_TPR": f"r{C.LINKEDIN_WINDOW_SECONDS}",
            "f_E": C.LINKEDIN_EXPERIENCE,
            "sortBy": "DD",
            "start": str(10 * n),
        }
        url = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?" + urllib.parse.urlencode(params)
        page = http(url, headers={"Accept": "text/html"})
        cards = page.split("<li")[1:]
        for card in cards:
            m_id = re.search(r"urn:li:jobPosting:(\d+)", card)
            m_t = re.search(r'class="base-search-card__title"[^>]*>(.*?)</h3>', card, re.S)
            m_c = re.search(r'class="base-search-card__subtitle"[^>]*>(.*?)</h4>', card, re.S)
            m_l = re.search(r'class="job-search-card__location"[^>]*>(.*?)</span>', card, re.S)
            m_d = re.search(r'<time[^>]*>(.*?)</time>', card, re.S)
            if not (m_id and m_t):
                continue
            jid = m_id.group(1)
            ago = re.sub(r"\s+", " ", strip_tags(m_d.group(1))) if m_d else ""
            out.append(job("linkedin", jid, m_t.group(1), m_c.group(1) if m_c else "",
                           m_l.group(1) if m_l else "", f"https://www.linkedin.com/jobs/view/{jid}/", ago))
        if len(cards) < 10:
            break
    return out


def linkedin_description(j):
    jid = j["id"].split(":", 1)[1]
    page = http(f"https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{jid}", headers={"Accept": "text/html"})
    m = re.search(r'show-more-less-html__markup[^>]*>(.*?)</div>', page, re.S)
    text = m.group(1) if m else ""
    text = re.sub(r"<br\s*/?>|</p>|</li>", "\n", text)
    return re.sub(r"\n\s*\n+", "\n", strip_tags(text))


def phenom_ddo(page):
    m = re.search(r"phApp\.ddo\s*=\s*(\{.*?\});\s*phApp", page, re.S)
    if not m:
        raise ValueError("not a Phenom career site (no phApp.ddo)")
    return json.loads(m.group(1))


def custom_site(entry):
    """A company career-site search URL. Supports Phenom sites (careers.lilly.com and many
    other large employers) and Greenhouse/Lever/Ashby board links."""
    company, url = entry
    host = urllib.parse.urlparse(url).netloc
    path = [x for x in urllib.parse.urlparse(url).path.split("/") if x]
    if "greenhouse.io" in host:
        return greenhouse(path[0] if path else host.split(".")[0])
    if "lever.co" in host:
        return lever(path[0])
    if "ashbyhq.com" in host:
        return ashby(path[0])
    base = re.match(r"(https://[^/]+/[a-z]{2}/[a-z]{2})", url)
    base = base.group(1) if base else "https://" + host
    sep = "&" if "?" in url else "?"
    out = {}
    for n in range(C.CUSTOM_SITE_PAGES):
        if n:
            time.sleep(1)
        d = phenom_ddo(http(url + (f"{sep}from={10 * n}" if n else ""), headers={"Accept": "text/html"}))
        jobs = (d.get("eagerLoadRefineSearch") or {}).get("data", {}).get("jobs", [])
        for j in jobs:
            jid = j.get("jobId") or j.get("reqId")
            if not jid:
                continue
            locs = j.get("multi_location") or [j.get("location", "")]
            out[jid] = job("phenom", f"{host}:{jid}", j.get("title", ""), company, "; ".join(locs),
                           f"{base}/job/{jid}", j.get("postedDate", ""), "")
        if len(jobs) < 10:
            break
    return list(out.values())


def phenom_description(j):
    d = phenom_ddo(http(j["url"], headers={"Accept": "text/html"}))
    text = ((d.get("jobDetail") or {}).get("data") or {}).get("job", {}).get("description", "")
    text = re.sub(r"<br\s*/?>|</p>|</li>|</h\d>", "\n", text)
    return re.sub(r"\n\s*\n+", "\n", strip_tags(text))


def greenhouse(token):
    d = json.loads(http(f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true"))
    name = token
    out = []
    for j in d.get("jobs", []):
        name = j.get("company_name") or name
        out.append(job("greenhouse", j["id"], j["title"], name,
                       (j.get("location") or {}).get("name", ""), j["absolute_url"],
                       j.get("first_published") or j.get("updated_at", ""),
                       strip_tags(html.unescape(j.get("content", "")))))
    return out


def lever(token):
    d = json.loads(http(f"https://api.lever.co/v0/postings/{token}?mode=json"))
    out = []
    for j in d:
        cat = j.get("categories") or {}
        locs = cat.get("allLocations") or [cat.get("location", "")]
        loc = "; ".join(x for x in locs if x)
        if j.get("workplaceType") == "remote" and "remote" not in loc.lower():
            loc = (loc + "; Remote").strip("; ")
        desc = j.get("descriptionPlain", "") + "\n" + "\n".join(
            x.get("text", "") + "\n" + strip_tags(x.get("content", "")) for x in j.get("lists") or [])
        out.append(job("lever", j["id"], j["text"], token, loc, j["hostedUrl"],
                       str(j.get("createdAt", "")), desc + "\n" + (j.get("additionalPlain") or "")))
    return out


def ashby(token):
    d = json.loads(http(f"https://api.ashbyhq.com/posting-api/job-board/{token}"))
    out = []
    for j in d.get("jobs", []):
        loc = j.get("location", "") or ""
        if j.get("isRemote") and "remote" not in loc.lower():
            loc += "; Remote"
        extra = [x.get("location", "") for x in j.get("secondaryLocations") or []]
        loc = "; ".join([loc] + extra)
        out.append(job("ashby", j["id"], j["title"], token, loc, j.get("jobUrl", ""),
                       j.get("publishedAt", ""), j.get("descriptionPlain", "")))
    return out


def workday(entry):
    """entry = (Company name, host, tenant, site). Searches each WORKDAY_QUERY."""
    company, host, tenant, site = entry
    api = f"https://{host}/wday/cxs/{tenant}/{site}/jobs"
    out = {}
    for q in C.WORKDAY_QUERIES:
        d = json.loads(http(api, data={"appliedFacets": {}, "limit": 20, "offset": 0, "searchText": q}))
        for j in d.get("jobPostings", []):
            path = j.get("externalPath", "")
            if not path:
                continue
            out[path] = job("workday", f"{tenant}{path}", j.get("title", ""), company,
                            j.get("locationsText", ""), f"https://{host}/en-US/{site}{path}",
                            j.get("postedOn", ""))
    return list(out.values())


def run_sources():
    tasks = []
    picked = C.LINKEDIN_QUERIES
    tasks += [("linkedin", q, linkedin) for q in picked]
    tasks += [("greenhouse", t, greenhouse) for t in C.GREENHOUSE]
    tasks += [("lever", t, lever) for t in C.LEVER]
    tasks += [("ashby", t, ashby) for t in C.ASHBY]
    tasks += [("workday", w[0], lambda w=w: workday(w)) for w in C.WORKDAY]
    tasks += [("custom", f"{c[0]} {c[1]}", lambda c=c: custom_site(c)) for c in C.CUSTOM_SITES]

    def go(t):
        kind, name, fn = t
        try:
            res = fn(name) if kind not in ("workday", "custom") else fn()
            return kind, name, res, None
        except Exception as e:  # noqa: BLE001
            return kind, name, [], f"{type(e).__name__}: {e}"

    def sequential(ts):
        # LinkedIn and Workday rate-limit bursts, so call them one at a time.
        out = []
        for i, t in enumerate(ts):
            if i:
                time.sleep(2.5)
            out.append(go(t))
        return out

    seq_li = [t for t in tasks if t[0] == "linkedin"]
    seq_wd = [t for t in tasks if t[0] == "workday"]
    par = [t for t in tasks if t[0] not in ("linkedin", "workday")]
    jobs, errors = [], []
    with ThreadPoolExecutor(max_workers=10) as ex:
        f_li = ex.submit(sequential, seq_li)
        f_wd = ex.submit(sequential, seq_wd)
        results = list(ex.map(go, par)) + f_li.result() + f_wd.result()
    for kind, name, res, err in results:
        log(f"[{kind}] {name}: {len(res)} jobs" + (f"  ERROR {err}" if err else ""))
        if err:
            errors.append(f"{kind}:{name}: {err}")
        jobs += res
    return jobs, errors


# ---------------------------------------------------------------- matching

def norm(s):
    return " " + re.sub(r"[^a-z0-9+#]+", " ", (s or "").lower()) + " "


def is_us(loc):
    if not loc.strip():
        return True
    L = norm(loc)
    if any(norm(x) in L for x in C.NON_US_HINTS):
        if not any(norm(x) in L for x in ("united states", "usa", " us ")):
            return False
    if "remote" in L or "united states" in L or " usa " in L or " us " in L:
        return True
    if any(f" {s.lower()} " in L for s in C.US_STATE_CODES):
        return True
    return any(norm(s) in L for s in C.US_STATE_NAMES)


def score(j):
    """Return (score, reason) or (None, reason) if rejected."""
    t = norm(j["title"])
    comp = norm(j["company"])
    for bad in C.TITLE_EXCLUDE:
        if norm(bad) in t:
            return None, f"excluded:{bad}"
    strong = [k for k in C.TITLE_STRONG if norm(k) in t]
    generic = [k for k in C.TITLE_GENERIC if norm(k) in t]
    health_co = j["source"] in ("greenhouse", "lever", "ashby", "workday", "phenom") or any(
        norm(h) in comp for h in C.HEALTH_COMPANY_HINTS)
    if strong:
        s = 10 + 2 * len(strong)
    elif generic and health_co:
        s = 6
    else:
        return None, "no title match"
    intern = any(norm(k) in t for k in ("intern", "internship", "co op", "coop", "co-op"))
    if intern:
        s += 1
    return s, ",".join(strong or generic)


def match(jobs):
    out = []
    for j in jobs:
        if not is_us(j["location"]):
            continue
        s, why = score(j)
        if s is None:
            continue
        j["score"], j["why"] = s, why
        out.append(j)
    return out


# ---------------------------------------------------------------- state + notify

def load_state():
    try:
        with open(STATE_FILE) as f:
            return json.load(f)
    except FileNotFoundError:
        return None


def save_state(st):
    cutoff = time.time() - C.FORGET_AFTER_DAYS * 86400
    st["seen"] = {k: v for k, v in st["seen"].items() if v >= cutoff}
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, "w") as f:
        json.dump(st, f, indent=0, sort_keys=True)


def dedupe_key(j):
    return "tc:" + norm(j["title"]).strip() + "|" + norm(j["company"]).strip()


def ntfy(title, message, click=None, tags=None, priority=3, actions=None):
    topic = os.environ.get("NTFY_TOPIC", "")
    server = os.environ.get("NTFY_SERVER", "https://ntfy.sh").rstrip("/")
    payload = {"topic": topic, "title": title[:250], "message": message[:3500],
               "tags": tags or [], "priority": priority}
    if click:
        payload["click"] = click
        payload["actions"] = actions or [{"action": "view", "label": "Open job", "url": click}]
    if DRY or not topic:
        print("NTFY>", json.dumps(payload, ensure_ascii=False))
        return
    http(server, data=payload, headers={"Accept": "application/json"})


def fetch_descriptions(jobs):
    """LinkedIn search cards have no description, so fetch each one (slowly, to avoid 429s)."""
    for i, j in enumerate(jobs):
        if j["source"] in ("linkedin", "phenom") and not j.get("desc"):
            if i:
                time.sleep(2)
            try:
                j["desc"] = linkedin_description(j) if j["source"] == "linkedin" else phenom_description(j)
            except Exception as e:  # noqa: BLE001
                log(f"description failed for {j['url']}: {e}")


OUTBOX = os.environ.get("OUTBOX", "/tmp/outbox.json")


def queue(kind, **kw):
    try:
        with open(OUTBOX) as f:
            box = json.load(f)
    except FileNotFoundError:
        box = []
    box.append(dict(kind=kind, **kw))
    with open(OUTBOX, "w") as f:
        json.dump(box, f)


def job_alert_payload(j, page):
    from pages import source_label
    title = j["title"] + (" (internship)" if j.get("intern") else "")
    return {"title": title, "message": f"{j['company']}\n{j['location']}\nvia {source_label(j)}",
            "click": page, "apply": j["url"]}


def notify():
    """Send queued alerts. Runs after the job pages are pushed and deployed."""
    try:
        with open(OUTBOX) as f:
            box = json.load(f)
    except FileNotFoundError:
        print("nothing to send")
        return
    for m in box:
        if m["kind"] == "job":
            ntfy(m["title"], m["message"], click=m["click"], tags=["briefcase"], priority=4,
                 actions=[{"action": "view", "label": "Tailor resume", "url": m["click"]},
                          {"action": "view", "label": "Apply", "url": m["apply"]}])
        else:
            ntfy(m["title"], m["message"], click=m.get("click"), tags=m.get("tags", ["briefcase"]))
    print(f"sent {len(box)} notifications")


def rebuild_pages(pages):
    """Re-render existing job pages with the current template and prompt."""
    with open(pages.INDEX_JSON) as f:
        entries = json.load(f)
    missing = {e["pid"] for e in entries
               if not os.path.exists(os.path.join(pages.ROOT, "j", f"{e['pid']}.json"))}
    recover = {}
    if missing:
        jobs, _ = run_sources()
        for j in match(jobs):
            pid = pages.page_id(j)
            if pid in missing and pid not in recover:
                recover[pid] = j
        fetch_descriptions(list(recover.values()))
    pages.rebuild(recover)


def main():
    if sys.argv[1:] == ["notify"]:
        return notify()
    import pages
    if os.environ.get("REBUILD") == "1":
        return rebuild_pages(pages)
    st = load_state()
    first_run = st is None
    st = st or {"seen": {}}
    jobs, errors = run_sources()
    matched = match(jobs)
    matched.sort(key=lambda j: -j["score"])
    now = time.time()
    new = []
    for j in matched:
        k1, k2 = j["id"], dedupe_key(j)
        if k1 in st["seen"] or k2 in st["seen"]:
            st["seen"][k1] = st["seen"][k2] = now
            continue
        st["seen"][k1] = st["seen"][k2] = now
        new.append(j)
    print(f"fetched={len(jobs)} matched={len(matched)} new={len(new)} errors={len(errors)} first_run={first_run}")
    for j in new:
        print(f"  NEW [{j['score']}] {j['title']} | {j['company']} | {j['location']} | posted {j.get('posted') or '?'} | {j['url']}")
    if first_run:
        queue("note", title="Job alerts are live",
              message=f"Watching {len(matched)} matching jobs that are already open. "
                      "You'll get a notification for each new match from now on.",
              tags=["white_check_mark"])
        new = [j for j in new if j["source"] == "linkedin"][:C.FIRST_RUN_SEND]

    if os.environ.get("TEST_ALERT") == "1" and not new and matched:
        new = [dict(matched[0], title="[Test] " + matched[0]["title"])]
    to_send = new[:C.MAX_ALERTS_PER_RUN]
    for j in new:
        j["intern"] = bool(re.search(r"intern|co-?op", j["title"], re.I))
    fetch_descriptions(to_send)
    # Every new match gets a page (and shows on the list), even past the per-run alert limit.
    urls = pages.publish(new)
    for j in to_send:
        queue("job", **job_alert_payload(j, urls[j["id"]]))
    extra = len(new) - len(to_send)
    if extra > 0:
        queue("note", title=f"+{extra} more new job matches",
              message="\n".join(f"• {j['title']} at {j['company']}" for j in new[len(to_send):len(to_send) + 15]),
              click=pages.base_url() + "/index.html")
    save_state(st)
    if errors:
        print("Some sources failed:\n" + "\n".join(errors))


if __name__ == "__main__":
    sys.exit(main())
