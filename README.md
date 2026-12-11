# Job alerts

Every 10 minutes GitHub Actions runs `scanner.py`, which checks LinkedIn's public job search and a list of company career boards (Greenhouse, Lever, Ashby) for new US postings that match the profile in `config.py`.

For each new match it writes a job page under `docs/` (served by GitHub Pages) with the description and two buttons: **Tailor resume in Claude** and **Apply**. Then it pushes an ntfy notification (repo secret `NTFY_TOPIC`) that opens that page. `docs/index.html` lists the last 30 days of matches.

Jobs already alerted are kept in `state/seen.json`. Edit `config.py` to change search terms, companies, matching rules, or the Claude Project link.
