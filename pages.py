"""Static job pages for GitHub Pages: one page per alerted job plus a list of recent jobs.

Each job page shows the description and two buttons:
  Tailor resume  -> opens Claude with a tailoring prompt and the job description
  Apply          -> opens the real job posting / application page
"""
import hashlib
import html
import json
import os
import time
import urllib.parse
from datetime import datetime
from zoneinfo import ZoneInfo

import config as C

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs")
INDEX_JSON = os.path.join(ROOT, "jobs.json")
KEEP_DAYS = 30
MAX_Q_URL = 14000  # keep claude.ai/new?q= links well under URL length limits

PROMPT = """Act as a senior healthcare recruiter, ATS optimization specialist and resume writer. Tailor my resume to the job below so it gives me the best truthful chance of an interview.

Source: my original .docx in this project's files. If you can't access it, stop and ask me to attach it. Never rebuild my resume from memory or earlier chats.

1. Truthfulness (most important)
My resume is the only source of truth. You may reword, condense, reorder and re-emphasize what is there, and use the posting's terms where they truthfully describe my work. Do NOT add or exaggerate any skill, tool, certification, responsibility, project, employer, date or metric, and keep every number, date and identifier exactly as written. Don't present coursework or brief exposure as hands-on professional experience. Every line must be defensible in an interview.

2. Analyze the job first
From the description, find the 15 most important ATS keywords (skills, tools, domain terms, responsibilities), ranked by importance, plus what the organization actually needs (its focus, data, systems, patients or customers). Classify each keyword: direct match, equivalent match, partial match, or missing. Use the posting's exact wording wherever my resume supports it.

3. Align with the role and the organization
Make the link between my real experience and their needs obvious. Examples of emphasis (not permission to add anything): for an EHR or clinical data role, lead with my EHR and clinical data work; for a research or real-world data role, lead with OMOP, cohort building and SQL/Python/R analysis; for an interoperability role, lead with FHIR and data integration; for a reporting role, lead with Power BI/Tableau dashboards and stakeholder reporting.

4. Summary: rewrite it in 2-3 lines around the job title and its top supported keywords. Natural and specific, no buzzwords.

5. Experience: keep employers and dates exactly as written. Put the most relevant bullet first under each role, at most 5 bullets per role, cut repetition, and keep bullets concise (about 2 lines each). Job titles: small tweaks are allowed when they make sense, such as matching the posting's wording or adding an accurate descriptor (e.g. "Research Assistant, Health Informatics"), but the title must still truthfully reflect my actual role and level: no seniority bumps and no new or different role.

6. Projects: put the projects closest to this job first and make their relevance explicit. Never imply I worked for this employer or used its internal systems.

7. Skills: keep my categories, put the matching skills first, use the posting's exact names when accurate, never add unsupported keywords.

8. Length and style: keep the SAME page count as my original (don't pad or overflow). Shorten by rewriting, not by shrinking fonts, margins or spacing. Write like an experienced health data professional, not like AI: clear, direct, strong varied verbs, no keyword stuffing.

9. Formatting: edit a copy of my original .docx itself (change only the text inside the existing paragraphs and runs). Keep fonts, sizes, bold/italics, margins, spacing, bullets, indentation, tabs, alignment, headings, tables, headers and footers. Generate the PDF from that final .docx.

10. Checks before delivery (only say a check passed if you actually did it): same page count as the original; render and look at every page; nothing cut off, overlapping or accidentally removed; all numbers, employers and dates unchanged; PDF matches the .docx. If anything is broken, fix it and regenerate.

Deliver, in this order:
1. Tailored resume as a downloadable PDF.
2. The edited .docx.
3. ATS keyword table for the 15 keywords: Keyword | Original resume | Tailored resume (match / partial / no match). Count only direct and equivalent matches as covered, and report coverage before and after (e.g. "6/15 before, 11/15 after"), plus important keywords I still can't claim. Be honest.
4. Requirements I meet (with the supporting experience), partially meet, and don't meet, flagging any must-have that could screen me out.
5. Job titles changed: each original next to its new version, so I can confirm. Say "none" if none changed.
6. Results of the checks above.

Job: {title}
Company: {company}
Location: {location}
Link: {url}

Job description:
{desc}"""


def page_id(job):
    return hashlib.sha1(job["id"].encode()).hexdigest()[:12]


def base_url():
    return C.PAGES_BASE_URL.rstrip("/")


def page_url(job):
    return f"{base_url()}/j/{page_id(job)}.html"


def build_prompt(job, desc):
    return PROMPT.format(title=job["title"], company=job["company"], location=job["location"],
                         url=job["url"], desc=desc.strip() or "(No description found. Please read it at the link above.)")


def claude_new_url(job):
    """claude.ai/new?q=... with the description shortened until the link fits."""
    desc = job.get("desc", "")
    note = "\n\n[Description shortened. The full text is at the link above.]"
    cut = len(desc)
    while True:
        d = desc if cut >= len(desc) else desc[:cut].rsplit(" ", 1)[0] + note
        url = "https://claude.ai/new?q=" + urllib.parse.quote(build_prompt(job, d))
        if len(url) <= MAX_Q_URL or cut <= 0:
            return url
        cut -= 500


CSS = """
:root{--bg:#f6f7f9;--card:#fff;--ink:#1d2330;--muted:#5d6675;--line:#e3e6eb;--accent:#c05a2b;--accent2:#1f5fbf}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
main{max-width:860px;margin:0 auto;padding:28px 20px 60px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:24px 26px}
h1{font-size:1.6rem;line-height:1.25;margin:0 0 6px}.meta{color:var(--muted);margin:0 0 18px}
.btns{display:flex;flex-wrap:wrap;gap:10px;margin:4px 0 6px}
.btn{display:inline-block;padding:12px 18px;border-radius:10px;font-weight:600;text-decoration:none;border:0;cursor:pointer;font-size:1rem}
.primary{background:var(--accent);color:#fff}.secondary{background:var(--accent2);color:#fff}.ghost{background:#eef0f3;color:var(--ink)}
.hint{color:var(--muted);font-size:.9rem;margin:8px 0 0;min-height:1.2em}
.desc{margin-top:22px;border-top:1px solid var(--line);padding-top:18px;white-space:pre-wrap;word-wrap:break-word}
.tag{display:inline-block;background:#fdf0e9;color:var(--accent);border-radius:999px;padding:2px 10px;font-size:.8rem;font-weight:600;margin-left:6px;vertical-align:middle}
.setp{margin-top:18px;border-top:1px solid var(--line);padding-top:12px}.setp summary{cursor:pointer;color:var(--muted);font-size:.92rem}
a.back{color:var(--muted);font-size:.9rem;text-decoration:none;display:inline-block;margin-bottom:14px}
table{width:100%;border-collapse:collapse}td{padding:12px 8px;border-bottom:1px solid var(--line);vertical-align:top}
.applied{background:#e6f4ea;color:#1f7a3d}
.appliedbar{display:none;align-items:center;gap:10px;flex-wrap:wrap;margin:6px 0 0;padding:10px 14px;background:#e6f4ea;border-radius:10px;color:#1f7a3d;font-weight:600}
.appliedbar button{background:none;border:0;color:var(--muted);text-decoration:underline;cursor:pointer;font-size:.9rem;padding:0}
tr.isapplied td a{color:var(--muted)}
td a{color:var(--ink);font-weight:600;text-decoration:none}td a:hover{color:var(--accent2)}.small{color:var(--muted);font-size:.88rem}
"""


SET_HTML = """<details class="setp"><summary id="setsum">Set my Claude project for this browser</summary>
<p class="small">Paste the link of your "Job applications" project in Claude (it starts with https://claude.ai/project/). It's saved only in this browser, so each laptop opens its own Claude.</p>
<input id="projurl" type="url" placeholder="https://claude.ai/project/..." style="width:100%;padding:10px;border:1px solid #ccd;border-radius:8px;font-size:1rem">
<div class="btns" style="margin-top:8px"><button class="btn ghost" id="saveproj">Save</button><button class="btn ghost" id="clearproj">Clear</button></div>
<p class="hint" id="projmsg"></p></details>
<details class="setp"><summary>Share the applied list between laptops</summary>
<p class="small" id="syncstate"></p>
<p class="small">One-time setup on each laptop, using the same key on both: <a href="https://github.com/settings/tokens/new?scopes=gist&amp;description=Job%20alerts%20applied%20list" target="_blank" rel="noopener">create a GitHub key</a> with only the "gist" box ticked (pick "No expiration"), copy it and paste it here. The list is kept in a secret gist on that GitHub account, and the key is saved only in this browser.</p>
<input id="synctoken" type="password" placeholder="ghp_..." autocomplete="off" style="width:100%;padding:10px;border:1px solid #ccd;border-radius:8px;font-size:1rem">
<div class="btns" style="margin-top:8px"><button class="btn ghost" id="savesync">Save</button><button class="btn ghost" id="clearsync">Turn off sync</button></div>
<p class="hint" id="syncmsg"></p></details>"""

SET_JS = r"""
const KEY = 'claudeProjectUrl';
function getProject() { return localStorage.getItem(KEY) || DEFAULT_PROJECT; }
(function () {
  const inp = document.getElementById('projurl'), msg = document.getElementById('projmsg'),
        sum = document.getElementById('setsum');
  const show = () => { const p = getProject(); inp.value = p; sum.textContent = p
      ? 'Claude project set for this browser (change)' : 'Set my Claude project for this browser'; };
  document.getElementById('saveproj').onclick = () => {
    const v = inp.value.trim();
    if (!/^https:\/\/claude\.ai\//.test(v)) { msg.textContent = 'That should be a claude.ai link.'; return; }
    localStorage.setItem(KEY, v); msg.textContent = 'Saved for this browser.'; show();
  };
  document.getElementById('clearproj').onclick = () => { localStorage.removeItem(KEY); msg.textContent = 'Cleared.'; show(); };
  show();
})();
"""


APPLIED_JS = r"""
// Applied jobs: {pid: {on, t}} in localStorage, optionally synced through a secret GitHub gist
// so both laptops share one list. Per job, the newest change wins.
const AKEY = 'appliedJobs', TKEY = 'appliedSyncToken', GKEY = 'appliedGistId', GFILE = 'job-alerts-applied.json';
let onAppliedChange = () => {};
function rawApplied() {
  try {
    const a = JSON.parse(localStorage.getItem(AKEY)) || {};
    for (const k in a) if (typeof a[k] === 'number') a[k] = {on: true, t: a[k]};
    return a;
  } catch (e) { return {}; }
}
function getApplied() { const a = rawApplied(), o = {}; for (const k in a) if (a[k].on) o[k] = a[k].t; return o; }
function mergeApplied(x, y) { const o = Object.assign({}, x); for (const k in y) if (!o[k] || y[k].t > o[k].t) o[k] = y[k]; return o; }
function setApplied(pid, on) {
  const a = rawApplied(); a[pid] = {on: on, t: Date.now()};
  localStorage.setItem(AKEY, JSON.stringify(a)); syncApplied();
}
function appliedDate(ts) { return new Date(ts).toLocaleDateString(undefined, {month: 'short', day: 'numeric'}); }
function syncOn() { return !!localStorage.getItem(TKEY); }
async function gh(path, opts) {
  opts = opts || {};
  const r = await fetch('https://api.github.com' + path, Object.assign({}, opts, {cache: 'no-store', headers: {
    'Authorization': 'Bearer ' + localStorage.getItem(TKEY), 'Accept': 'application/vnd.github+json'}}));
  if (!r.ok) { const e = new Error('GitHub error ' + r.status); e.status = r.status; throw e; }
  return r.json();
}
async function gistId() {
  let id = localStorage.getItem(GKEY); if (id) return id;
  for (let page = 1; page <= 10; page++) {
    const list = await gh('/gists?per_page=100&page=' + page);
    const g = list.find(g => g.files && g.files[GFILE]);
    if (g) { id = g.id; break; }
    if (list.length < 100) break;
  }
  if (!id) id = (await gh('/gists', {method: 'POST', body: JSON.stringify({description: 'Job alerts: applied jobs',
    public: false, files: {[GFILE]: {content: '{}'}}})})).id;
  localStorage.setItem(GKEY, id); return id;
}
let syncMsg = '';
async function syncApplied() {
  if (!syncOn()) return;
  try {
    const id = await gistId(), g = await gh('/gists/' + id);
    let remote = {}; try { remote = JSON.parse((g.files[GFILE] || {}).content || '{}'); } catch (e) {}
    const merged = mergeApplied(remote, rawApplied());
    localStorage.setItem(AKEY, JSON.stringify(merged));
    if (JSON.stringify(merged) !== JSON.stringify(remote))
      await gh('/gists/' + id, {method: 'PATCH', body: JSON.stringify({files: {[GFILE]: {content: JSON.stringify(merged)}}})});
    syncMsg = '';
  } catch (e) {
    if (e.status === 404) localStorage.removeItem(GKEY);
    syncMsg = e.status === 401 ? 'Sync key not accepted. Paste a new one below.' : 'Couldn\'t sync just now (' + e.message + '). Will retry next time.';
  }
  showSync(); onAppliedChange();
}
function showSync() {
  const st = document.getElementById('syncstate'); if (!st) return;
  st.textContent = syncMsg || (syncOn() ? 'Applied list is shared across your laptops.' : 'Applied list is saved only in this browser.');
}
(function () {
  const inp = document.getElementById('synctoken'), msg = document.getElementById('syncmsg');
  if (!inp) return;
  document.getElementById('savesync').onclick = async () => {
    const v = inp.value.trim();
    if (!/^(ghp_|github_pat_)/.test(v)) { msg.textContent = 'That should start with ghp_.'; return; }
    localStorage.setItem(TKEY, v); localStorage.removeItem(GKEY); inp.value = ''; msg.textContent = 'Syncing...';
    await syncApplied(); msg.textContent = syncMsg ? '' : 'Saved. This browser now shares the applied list.';
  };
  document.getElementById('clearsync').onclick = () => {
    localStorage.removeItem(TKEY); localStorage.removeItem(GKEY); msg.textContent = 'Sync turned off for this browser.'; showSync();
  };
  showSync();
})();
"""


def source_label(j):
    if j["source"] == "phenom":
        return f"{j['company']} careers"
    return {"linkedin": "LinkedIn"}.get(j["source"], j["source"].title())


ET = ZoneInfo("America/New_York")


def et(ts, fmt):
    """Format a timestamp in US Eastern time (EST/EDT handled automatically)."""
    return datetime.fromtimestamp(ts, ET).strftime(fmt)


def esc(s):
    return html.escape(s or "", quote=True)


def head(title):
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta name="robots" content="noindex,nofollow"><title>{esc(title)}</title>'
            f'<style>{CSS}</style></head><body><main>')


def job_page(job):
    prompt = build_prompt(job, job.get("desc", ""))
    intern = '<span class="tag">Internship</span>' if job.get("intern") else ""
    posted = et(job["alerted_at"], "%b %d, %Y, %-I:%M %p %Z")
    data = json.dumps({"prompt": prompt, "quick": claude_new_url(job)}).replace("</", "<\\/")
    default_project = json.dumps(C.CLAUDE_PROJECT_URL.strip())
    return head(f"{job['title']} at {job['company']}") + f"""
<a class="back" href="../index.html">&larr; All recent jobs</a>
<div class="card">
<h1>{esc(job['title'])}{intern}</h1>
<p class="meta">{esc(job['company'])} &middot; {esc(job['location'])} &middot; via {esc(source_label(job))} &middot; alerted {posted}</p>
<div class="btns">
<button class="btn primary" id="tailor">Tailor resume in Claude</button>
<a class="btn secondary" id="apply" href="{esc(job['url'])}" target="_blank" rel="noopener">Apply on {esc(source_label(job))}</a>
<button class="btn ghost" id="copy">Copy prompt</button>
<button class="btn ghost" id="markapplied">Mark as applied</button>
</div>
<div class="appliedbar" id="appliedbar"><span id="appliedtext">&#10003; Applied</span>
<button id="undoapplied">Not applied? Undo</button></div>
<p class="hint" id="hint"></p>
<div id="modal" style="display:none;position:fixed;inset:0;background:rgba(20,24,32,.55);align-items:center;justify-content:center;padding:16px;z-index:9">
<div class="card" style="max-width:520px;width:100%">
<h2 style="margin:0 0 10px;font-size:1.3rem">Tailor in your Claude project</h2>
<p id="copyok" style="margin:0 0 10px;color:#1f7a3d;font-weight:600">&#10003; Prompt copied to your clipboard.</p>
<p id="copyfail" style="display:none;margin:0 0 10px;color:#b3261e;font-weight:600">Couldn't copy automatically. Press Ctrl+C or Cmd+C now to copy the selected text below.</p>
<ol style="margin:0 0 14px;padding-left:20px"><li>Click <b>Open my Claude project</b>.</li>
<li>Click the message box in the project and press <b id="key">Ctrl+V</b>.</li>
<li>Press Enter. Claude uses the resume saved in the project.</li></ol>
<textarea id="prompttext" readonly style="width:100%;height:90px;font-size:.8rem;border:1px solid #ccd;border-radius:8px;padding:8px"></textarea>
<div class="btns" style="margin-top:12px"><button class="btn primary" id="goproj">Open my Claude project</button>
<button class="btn ghost" id="goquick">New chat with prompt filled in instead</button>
<button class="btn ghost" id="closemodal">Cancel</button></div>
<p class="small" style="margin:8px 0 0">Claude can't fill in a project chat from a link, so the paste step is needed there. "New chat" fills the prompt for you, but you'll need to attach the resume.</p>
</div></div>
<div class="desc">{esc(job.get('desc') or 'No description was found. Open the job posting with the Apply button.')}</div>
__SET__
</div>
<script>
const D = {data};
const PID = {json.dumps(page_id(job))};
const DEFAULT_PROJECT = {default_project};
__SETJS__
__APPLIEDJS__
function showApplied() {{
  const ts = getApplied()[PID];
  document.getElementById('appliedbar').style.display = ts ? 'flex' : 'none';
  document.getElementById('markapplied').style.display = ts ? 'none' : 'inline-block';
  if (ts) document.getElementById('appliedtext').textContent = '\u2713 Applied on ' + appliedDate(ts) + (syncOn() ? '' : ' (saved in this browser)');
}}
onAppliedChange = showApplied;
document.getElementById('apply').addEventListener('click', () => {{ if (!getApplied()[PID]) setApplied(PID, true); showApplied(); }});
document.getElementById('markapplied').onclick = () => {{ setApplied(PID, true); showApplied(); }};
document.getElementById('undoapplied').onclick = () => {{ setApplied(PID, false); showApplied(); }};
showApplied(); syncApplied();
const hint = document.getElementById('hint');
async function copy() {{
  try {{ await navigator.clipboard.writeText(D.prompt); return true; }} catch (e) {{ return false; }}
}}
hint.textContent = getProject()
  ? 'Copies the prompt, then shows you how to paste it into your Claude project.'
  : 'Opens Claude with the prompt filled in. Set your Claude project below so your resume is always included.';
const modal = document.getElementById('modal');
const isMac = /Mac|iPhone|iPad/.test(navigator.platform);
document.getElementById('key').textContent = isMac ? 'Cmd+V' : 'Ctrl+V';
document.getElementById('tailor').onclick = async () => {{
  const project = getProject();
  if (!project) {{ copy(); window.open(D.quick, '_blank', 'noopener'); return; }}
  const ok = await copy();
  document.getElementById('copyok').style.display = ok ? 'block' : 'none';
  document.getElementById('copyfail').style.display = ok ? 'none' : 'block';
  const ta = document.getElementById('prompttext'); ta.value = D.prompt;
  if (!ok) setTimeout(() => {{ ta.focus(); ta.select(); }}, 50);
  modal.style.display = 'flex';
}};
document.getElementById('goproj').onclick = () => {{
  window.open(getProject(), '_blank', 'noopener'); modal.style.display = 'none';
}};
document.getElementById('goquick').onclick = () => {{
  window.open(D.quick, '_blank', 'noopener'); modal.style.display = 'none';
}};
document.getElementById('closemodal').onclick = () => {{ modal.style.display = 'none'; }};
document.getElementById('copy').onclick = async () => {{
  hint.textContent = (await copy()) ? 'Prompt copied.' : 'Copy failed. Select the text manually.';
}};
</script>
</main></body></html>""".replace("__SET__", SET_HTML).replace("__SETJS__", SET_JS).replace("__APPLIEDJS__", APPLIED_JS)


def index_page(entries):
    rows = []
    for e in entries:
        when = et(e["alerted_at"], "%b %d, %-I:%M %p %Z")
        tag = ' <span class="tag">Internship</span>' if e.get("intern") else ""
        rows.append(f'<tr data-pid="{e["pid"]}"><td><a href="j/{e["pid"]}.html">{esc(e["title"])}</a>{tag}<br>'
                    f'<span class="small">{esc(e["company"])} &middot; {esc(e["location"])}</span></td>'
                    f'<td class="small" style="white-space:nowrap">{when}</td></tr>')
    body = "".join(rows) or '<tr><td class="small">No jobs yet.</td></tr>'
    return head("Recent job matches") + f"""
<div class="card"><h1>Recent job matches</h1>
<p class="meta">Newest first, last {KEEP_DAYS} days. Open a job to tailor her resume or apply.</p>
<p class="small" id="appliedsum" style="display:none;margin:-8px 0 12px"><span id="appliedcount"></span> &middot;
<label><input type="checkbox" id="hideapplied"> Hide applied jobs</label></p>
<table>{body}</table>__SET__</div>
<script>const DEFAULT_PROJECT = {json.dumps(C.CLAUDE_PROJECT_URL.strip())};__SETJS__
__APPLIEDJS__
(function () {{
  const rows = document.querySelectorAll('tr[data-pid]'), hide = document.getElementById('hideapplied');
  const render = () => {{
    const a = getApplied(); let n = 0;
    rows.forEach(r => {{
      const old = r.querySelector('.tag.applied'); if (old) old.remove();
      const ts = a[r.dataset.pid]; r.classList.toggle('isapplied', !!ts); if (!ts) return; n++;
      const t = document.createElement('span'); t.className = 'tag applied';
      t.textContent = 'Applied ' + appliedDate(ts); r.querySelector('a').after(t);
    }});
    document.getElementById('appliedsum').style.display = n ? 'block' : 'none';
    document.getElementById('appliedcount').textContent = n + ' applied' + (syncOn() ? '' : ' (saved in this browser)');
    rows.forEach(r => {{ r.style.display = hide.checked && r.classList.contains('isapplied') ? 'none' : ''; }});
  }};
  hide.checked = localStorage.getItem('hideApplied') === '1';
  hide.onchange = () => {{ localStorage.setItem('hideApplied', hide.checked ? '1' : '0'); render(); }};
  onAppliedChange = render; render(); syncApplied();
}})();</script>
</main></body></html>""".replace("__SET__", SET_HTML).replace("__SETJS__", SET_JS).replace("__APPLIEDJS__", APPLIED_JS)


JOB_FIELDS = ("id", "source", "title", "company", "location", "url", "desc", "intern", "alerted_at", "posted")


def write_job(j):
    """Write the page plus a JSON copy of the (public) job data, so pages can be rebuilt later."""
    pid = page_id(j)
    with open(os.path.join(ROOT, "j", f"{pid}.html"), "w") as f:
        f.write(job_page(j))
    with open(os.path.join(ROOT, "j", f"{pid}.json"), "w") as f:
        json.dump({k: j.get(k) for k in JOB_FIELDS}, f)


def rebuild(recover=None):
    """Re-render every saved page with the current template. `recover` maps page id -> job
    for older pages that have no JSON copy yet."""
    os.makedirs(os.path.join(ROOT, "j"), exist_ok=True)
    with open(INDEX_JSON) as f:
        entries = json.load(f)
    n = 0
    for e in entries:
        path = os.path.join(ROOT, "j", f"{e['pid']}.json")
        if os.path.exists(path):
            with open(path) as f:
                j = json.load(f)
        elif recover and e["pid"] in recover:
            j = dict(recover[e["pid"]], title=e["title"], intern=e.get("intern", False),
                     alerted_at=e["alerted_at"])
        else:
            print(f"  can't rebuild {e['pid']} ({e['title']}): no saved data")
            continue
        write_job(j)
        n += 1
    with open(os.path.join(ROOT, "index.html"), "w") as f:
        f.write(index_page(entries))
    print(f"rebuilt {n} of {len(entries)} pages")


def publish(jobs):
    """Write pages for these jobs and refresh the index. Returns {job id: page url}."""
    os.makedirs(os.path.join(ROOT, "j"), exist_ok=True)
    try:
        with open(INDEX_JSON) as f:
            entries = json.load(f)
    except FileNotFoundError:
        entries = []
    now = time.time()
    urls = {}
    for j in jobs:
        j["alerted_at"] = now
        pid = page_id(j)
        write_job(j)
        entries = [e for e in entries if e["pid"] != pid]
        entries.insert(0, {"pid": pid, "title": j["title"], "company": j["company"],
                           "location": j["location"], "intern": j.get("intern", False), "alerted_at": now})
        urls[j["id"]] = page_url(j)
    cutoff = now - KEEP_DAYS * 86400
    keep = [e for e in entries if e["alerted_at"] >= cutoff]
    keep_ids = {e["pid"] for e in keep}
    for name in os.listdir(os.path.join(ROOT, "j")):
        if name.rsplit(".", 1)[0] not in keep_ids:
            os.remove(os.path.join(ROOT, "j", name))
    with open(INDEX_JSON, "w") as f:
        json.dump(keep, f, indent=0)
    with open(os.path.join(ROOT, "index.html"), "w") as f:
        f.write(index_page(keep))
    with open(os.path.join(ROOT, "robots.txt"), "w") as f:
        f.write("User-agent: *\nDisallow: /\n")
    with open(os.path.join(ROOT, ".nojekyll"), "w") as f:
        f.write("")
    return urls
