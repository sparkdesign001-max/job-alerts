# Job alerts

Every 10 minutes GitHub Actions runs `scanner.py`, which checks LinkedIn's public job search and a list of company career boards (Greenhouse, Lever, Ashby, Workday) for new US postings that match the profile in `config.py`, then pushes each new match to an ntfy topic (repo secret `NTFY_TOPIC`). Jobs already alerted are kept in `state/seen.json`.

Edit `config.py` to change search terms, companies, or matching rules.
