"""Tailor Aiswarya's resume to one job with Claude, keeping her original Word formatting.

Claude may only reword, reorder and re-emphasize what is already in the resume.
Every edit is checked: numbers must already exist in the original line, and the
length must stay close to the original. Edits that fail the checks are dropped.
"""
import json
import os
import re

import anthropic
import docx

import config as C

RESUME_PATH = os.environ.get("RESUME_PATH", "/tmp/resume.docx")

SYSTEM = """You tailor a candidate's resume to a specific job posting.

Hard rules (the resume goes to real recruiters; a false claim could cost her the job):
- Only use facts already in the resume. Never add a tool, skill, employer, degree, certification, metric, date or responsibility that is not already stated in it.
- Keep every number exactly as written. Do not add numbers.
- You may: reword lines to use the posting's vocabulary where it truthfully describes the same work, reorder phrases or skills inside a line so the most relevant come first, and tighten wording.
- Keep each line within about 15% of its original length.
- Only edit lines where it clearly helps. Leaving a line unchanged is fine.
- Write in the same style as the resume: concise, past-tense bullets, no first person."""

SCHEMA = {
    "type": "object",
    "properties": {
        "fit_summary": {
            "type": "string",
            "description": "One or two sentences on why she fits, and any notable requirement she lacks.",
        },
        "fit_score": {"type": "integer", "description": "1 (poor fit) to 10 (excellent fit)"},
        "edits": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"id": {"type": "integer"}, "text": {"type": "string"}},
                "required": ["id", "text"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["fit_summary", "fit_score", "edits"],
    "additionalProperties": False,
}

SKIP_SECTIONS = ("PUBLICATIONS", "PROFESSIONAL SERVICE", "EDUCATION")


def editable_items(d):
    """Paragraphs Claude may rewrite: summary, experience/project bullets, skills lines."""
    items, section = [], ""
    for i, p in enumerate(d.paragraphs):
        style = p.style.name
        text = p.text.strip()
        if not text:
            continue
        if style == "Resume Heading":
            section = text.upper()
            continue
        if any(section.startswith(s) for s in SKIP_SECTIONS):
            continue
        if style == "Resume Body" and "SUMMARY" in section:
            items.append({"id": i, "kind": "summary", "text": text})
        elif style == "List Bullet":
            items.append({"id": i, "kind": "bullet", "text": text})
        elif style == "Resume Body" and "SKILLS" in section:
            label = "".join(r.text for r in p.runs if r.bold)
            rest = text[len(label.strip()):].strip() if text.startswith(label.strip()) else text
            items.append({"id": i, "kind": "skills", "label": label, "text": rest})
    return items


def context_lines(d):
    """Full resume as plain text, so Claude knows what's true."""
    return "\n".join(p.text for p in d.paragraphs if p.text.strip())


def numbers(s):
    return set(re.findall(r"\d+(?:[.,]\d+)*", s))


def proper_terms(s):
    """Tool or product names: all-caps tokens, CamelCase, and capitalized words mid-sentence."""
    out = set()
    for m in re.finditer(r"[A-Za-z][A-Za-z0-9+#./-]*", s):
        w = m.group(0).strip("./-")
        before = s[:m.start()].rstrip()
        sentence_start = not before or before[-1] in ".;:(|"
        if re.search(r"[A-Z].*[A-Z]|[0-9]", w) or (w[:1].isupper() and not sentence_start):
            out.add(w.lower())
    return out


def check_edit(orig, new, whole_resume):
    if not new.strip():
        return False
    if len(new) > len(orig) * 1.3 + 15 or len(new) < len(orig) * 0.6:
        return False
    if not numbers(new) <= numbers(orig):
        return False
    vocab = whole_resume.lower()
    return all(t in vocab for t in proper_terms(new))


def set_paragraph_text(p, new, keep_bold_prefix=False):
    runs = list(p.runs)
    if keep_bold_prefix:
        runs = [r for r in runs if not r.bold]
        new = " " + new.lstrip()
    if not runs:
        return
    runs[0].text = new
    for r in runs[1:]:
        r.text = ""


def tailor(job, out_dir):
    """Returns (path_to_docx or None, fit_summary, fit_score)."""
    d = docx.Document(RESUME_PATH)
    items = editable_items(d)
    by_id = {it["id"]: it for it in items}
    listing = "\n".join(f'[{it["id"]}] ({it["kind"]}) {it["text"]}' for it in items)
    prompt = (
        f"<resume>\n{context_lines(d)}\n</resume>\n\n"
        f"<editable_lines>\n{listing}\n</editable_lines>\n\n"
        f"<job>\nTitle: {job['title']}\nCompany: {job['company']}\nLocation: {job['location']}\n\n"
        f"{job.get('desc', '')[:12000]}\n</job>\n\n"
        "Tailor the editable lines to this job. Return edits by line id. For skills lines, return "
        "only the part after the label. Then give a short fit summary and a fit score."
    )
    client = anthropic.Anthropic()
    resp = client.beta.messages.create(
        model=C.TAILOR_MODEL,
        max_tokens=16000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        system=SYSTEM,
        output_config={"effort": "medium", "format": {"type": "json_schema", "schema": SCHEMA}},
        messages=[{"role": "user", "content": prompt}],
    )
    if resp.stop_reason in ("refusal", "max_tokens"):
        raise RuntimeError(f"tailoring stopped: {resp.stop_reason}")
    text = "".join(b.text for b in resp.content if b.type == "text")
    data = json.loads(text)
    applied = 0
    whole = context_lines(d)
    for e in data.get("edits", []):
        it = by_id.get(e.get("id"))
        if not it or not check_edit(it["text"], e["text"], whole) or e["text"].strip() == it["text"]:
            continue
        set_paragraph_text(d.paragraphs[it["id"]], e["text"].strip(), keep_bold_prefix=it["kind"] == "skills")
        applied += 1
    u = resp.usage
    print(f"    tailored {job['title']!r}: {applied} edits, in={u.input_tokens} out={u.output_tokens}")
    os.makedirs(out_dir, exist_ok=True)
    safe = re.sub(r"[^A-Za-z0-9]+", "_", job["company"]).strip("_")[:30] or "Job"
    path = os.path.join(out_dir, f"Aiswarya_Perumbilly_Resume_{safe}.docx")
    d.save(path)
    return path, data.get("fit_summary", ""), data.get("fit_score")
