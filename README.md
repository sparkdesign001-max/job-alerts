# Job alerts

Every 10 minutes GitHub Actions runs `scanner.py`, which checks LinkedIn's public job search and a list of company career boards (Greenhouse, Lever, Ashby, Workday) for new US postings that match the profile in `config.py`, then pushes each new match to an ntfy topic (repo secret `NTFY_TOPIC`). Jobs already alerted are kept in `state/seen.json`.

Edit `config.py` to change search terms, companies, or matching rules.

## Tailored resumes

When the `ANTHROPIC_API_KEY` and `RESUME_KEY` secrets are set, each alert also carries a fit summary and a copy of the resume tailored to that job (`tailor.py`), attached to the ntfy notification. The resume is stored encrypted in `private/resume.docx.enc`; `RESUME_KEY` unlocks it at run time. Claude may only reword and reorder what's already in the resume; edits that add numbers or tool names not in the original are dropped.
