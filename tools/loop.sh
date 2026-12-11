#!/usr/bin/env bash
# Runs the scan every 10 minutes inside one long Actions job, because GitHub's own
# cron often skips runs for hours. Stops before the 6-hour job limit; the workflow
# then starts a fresh loop.
set -u
git config user.name "job-scan-bot"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
end=$(( $(date +%s) + ${LOOP_MINUTES:-345} * 60 ))
while :; do
  start=$(date +%s)
  echo "::group::scan $(date -u +%H:%M)"
  rm -f /tmp/outbox.json
  git pull -q --rebase -X theirs || true
  if python3 scanner.py; then
    git add state docs
    if ! git diff --cached --quiet; then
      git commit -q -m "Update seen jobs and job pages [skip ci]"
      for i in 1 2 3; do git pull -q --rebase -X theirs && git push -q && break; sleep 5; done
    fi
    if [ -f /tmp/outbox.json ]; then
      url=$(python3 -c "import json;b=json.load(open('/tmp/outbox.json'));print(next((m['click'] for m in b if m['kind']=='job'),''))")
      if [ -n "$url" ]; then
        for i in $(seq 1 30); do [ "$(curl -s -o /dev/null -w '%{http_code}' "$url")" = 200 ] && break; sleep 5; done
      fi
      python3 scanner.py notify || echo "notify failed"
    fi
  else
    echo "scan failed, will retry next round"
  fi
  echo "::endgroup::"
  next=$(( start + 600 ))
  [ $next -ge $end ] && break
  sleep $(( next - $(date +%s) > 0 ? next - $(date +%s) : 0 ))
done
echo "loop finished"
