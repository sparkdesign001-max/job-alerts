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
    """LinkedIn public (logged-out) job search. Entry level + internship + associate."""
    params = {
        "keywords": query,
        "location": "United States",
        "geoId": "103644278",
        "f_TPR": f"r{C.LINKEDIN_WINDOW_SECONDS}",
        "f_E": "1,2,3",
        "sortBy": "DD",
        "start": "0",
    }
    url = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?" + urllib.parse.urlencode(params)
    page = http(url, headers={"Accept": "text/html"})
    out = []
    for card in page.split("<li")[1:]:
        m_id = re.search(r"urn:li:jobPosting:(\d+)", card)
        m_t = re.search(r'class="base-search-card__title"[^>]*>(.*?)</h3>', card, re.S)
        m_c = re.search(r'class="base-search-card__subtitle"[^>]*>(.*?)</h4>', card, re.S)
        m_l = re.search(r'class="job-search-card__location"[^>]*>(.*?)</span>', card, re.S)
        m_d = re.search(r'datetime="([^"]+)"', card)
        if not (m_id and m_t):
            continue
        jid = m_id.group(1)
        out.append(job("linkedin", jid, m_t.group(1), m_c.group(1) if m_c else "",
                       m_l.group(1) if m_l else "", f"https://www.linkedin.com/jobs/view/{jid}/",
                       m_d.group(1) if m_d else ""))
    return out


def linkedin_description(j):
    jid = j["id"].split(":", 1)[1]
    page = http(f"https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{jid}", headers={"Accept": "text/html"})
    m = re.search(r'show-more-less-html__markup[^>]*>(.*?)</div>', page, re.S)
    text = m.group(1) if m else ""
    text = re.sub(r"<br\s*/?>|</p>|</li>", "\n", text)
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
    run_no = int(time.time() // 600)
    # Rotate LinkedIn queries so each run only makes a few requests.
    qs = C.LINKEDIN_QUERIES
    n = C.LINKEDIN_QUERIES_PER_RUN
    start = (run_no * n) % len(qs)
    picked = [qs[(start + i) % len(qs)] for i in range(min(n, len(qs)))]
    if os.environ.get("ALL_LINKEDIN") == "1":
        picked = qs
    tasks += [("linkedin", q, linkedin) for q in picked]
    tasks += [("greenhouse", t, greenhouse) for t in C.GREENHOUSE]
    tasks += [("lever", t, lever) for t in C.LEVER]
    tasks += [("ashby", t, ashby) for t in C.ASHBY]
    tasks += [("workday", w[0], lambda w=w: workday(w)) for w in C.WORKDAY]

    def go(t):
        kind, name, fn = t
        try:
            res = fn(name) if kind != "workday" else fn()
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
    health_co = j["source"] in ("greenhouse", "lever", "ashby", "workday") or any(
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


def ntfy(title, message, click=None, tags=None, priority=3):
    topic = os.environ.get("NTFY_TOPIC", "")
    server = os.environ.get("NTFY_SERVER", "https://ntfy.sh").rstrip("/")
    payload = {"topic": topic, "title": title[:250], "message": message[:3500],
               "tags": tags or [], "priority": priority}
    if click:
        payload["click"] = click
        payload["actions"] = [{"action": "view", "label": "Open job", "url": click}]
    if DRY or not topic:
        print("NTFY>", json.dumps(payload, ensure_ascii=False))
        return
    http(server, data=payload, headers={"Accept": "application/json"})


def can_tailor():
    return bool(os.environ.get("ANTHROPIC_API_KEY")) and os.path.exists(
        os.environ.get("RESUME_PATH", "/tmp/resume.docx"))


def prepare_tailored(jobs, st):
    """Tailor resumes for these jobs in parallel, within the daily cap. Returns {id: (path, fit, score)}."""
    if not jobs or not can_tailor():
        return {}
    import tailor  # needs anthropic + python-docx, installed in the workflow
    today = time.strftime("%Y-%m-%d")
    used = st.get("tailored_day") == today and st.get("tailored_count", 0) or 0
    budget = max(0, C.MAX_TAILORED_PER_DAY - used)
    picked = jobs[:budget]

    def one(j):
        try:
            if j["source"] == "linkedin" and not j.get("desc"):
                j["desc"] = linkedin_description(j)
            if len(j.get("desc", "")) < 200:
                return j["id"], None
            return j["id"], tailor.tailor(j, "/tmp/tailored")
        except Exception as e:  # noqa: BLE001
            print(f"    tailoring failed for {j['title']!r}: {type(e).__name__}: {e}")
            return j["id"], None

    with ThreadPoolExecutor(max_workers=4) as ex:
        res = dict(ex.map(one, picked))
    st["tailored_day"] = today
    st["tailored_count"] = used + sum(1 for v in res.values() if v)
    return {k: v for k, v in res.items() if v}


def send_job_alert(j, tailored):
    intern = " (internship)" if re.search(r"intern|co-?op", j["title"], re.I) else ""
    title = f"{j['title']}{intern}"
    body = f"{j['company']}\n{j['location']}\nvia {j['source'].title()}"
    if not tailored:
        ntfy(title, body, click=j["url"], tags=["briefcase"], priority=4)
        return
    path, fit, score = tailored
    if fit:
        body += f"\n\nFit {score}/10: {fit}"
    body += "\n\nTailored resume attached (download it, the link expires in a few hours)."
    ntfy_attach(path, title, body, j["url"])


def ntfy_attach(path, title, message, click):
    topic = os.environ.get("NTFY_TOPIC", "")
    server = os.environ.get("NTFY_SERVER", "https://ntfy.sh").rstrip("/")
    q = {"title": title[:250], "message": message[:3500], "click": click, "tags": "briefcase,page_facing_up",
         "priority": "4", "filename": os.path.basename(path),
         "actions": f"view, Open job, {click}"}
    if DRY or not topic:
        print("NTFY ATTACH>", path, json.dumps(q, ensure_ascii=False))
        return
    with open(path, "rb") as f:
        data = f.read()
    req = urllib.request.Request(f"{server}/{topic}?" + urllib.parse.urlencode(q), data=data, method="PUT",
                                 headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        r.read()


def main():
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
        print(f"  NEW [{j['score']}] {j['title']} | {j['company']} | {j['location']} | {j['url']}")

    if not os.environ.get("NTFY_TOPIC") and not DRY:
        new = new[:20]
    if first_run:
        ntfy("Job alerts are live",
             f"Watching {len(matched)} matching jobs that are already open. "
             "You'll get a notification for each new match from now on.",
             tags=["white_check_mark"])
        # Still surface the best few from the last day so the first run is useful.
        new = [j for j in new if j["source"] == "linkedin"][:C.FIRST_RUN_SEND]

    to_send = new[:C.MAX_ALERTS_PER_RUN]
    sent = len(to_send)
    tailored = prepare_tailored(to_send, st)
    for j in to_send:
        send_job_alert(j, tailored.get(j["id"]))
    extra = len(new) - sent
    if extra > 0:
        ntfy(f"+{extra} more new job matches",
             "\n".join(f"• {j['title']} at {j['company']}" for j in new[sent:sent + 15]),
             tags=["briefcase"])
    if not os.environ.get("NTFY_TOPIC") and not DRY:
        print("NTFY_TOPIC secret is not set yet: nothing sent, state not saved.")
        return
    save_state(st)
    if errors:
        print("Many sources failed:\n" + "\n".join(errors))


if __name__ == "__main__":
    sys.exit(main())
