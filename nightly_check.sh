#!/usr/bin/env bash
# Starts the booking check, confirms its result was saved, then updates the dashboard.
# Retries until midnight. GitHub doesn't fire "workflow_run" for runs that a workflow
# starts itself, so the retry and the dashboard update have to be done here.
set -euo pipefail

for attempt in 1 2 3 4; do
  if [ "$(TZ=America/Toronto date +%H)" -lt 22 ]; then break; fi  # past midnight
  echo "Attempt $attempt"
  gh workflow run check.yml --ref main -f tasks=target || true
  for _ in $(seq 10); do
    sleep 30
    git pull --ff-only --quiet || true
    if [ "$(python3 nightly.py --done)" = yes ]; then
      echo "Tonight's check is saved."
      gh workflow run publish-tracker-data.yml --ref main
      exit 0
    fi
  done
  sleep 480
done
echo "::error::Tonight's TARGET check was not saved."
exit 1
