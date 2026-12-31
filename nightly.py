#!/usr/bin/env python3
"""Makes sure TARGET is checked late every evening (used by nightly.yml).

GitHub drops most scheduled runs, so a cron line for 10:45pm usually never fires.
Instead, any run that does start during the day waits here until 10:45pm Ottawa time
and then starts the normal booking check. A GitHub job can last 6 hours at most, so a
long wait is handed over to a fresh run.

Prints one word: "check" (start the booking check), "handoff" (start another waiting
run) or "stop" (nothing to do). With --done, prints "yes" once tonight's check is saved.
"""
import subprocess
import sys
import time
from datetime import datetime, timedelta

from check_bookings import TZ, last_check

START_HOUR = 8                    # don't start waiting before 8am
CHECK_AT = (22, 45)               # when to run the nightly check
DONE_FROM = (22, 30)              # a check at or after this counts as tonight's
MAX_WAIT = timedelta(hours=4, minutes=30)  # leaves time for retries within the 6 hours


def at(now, hm):
    return now.replace(hour=hm[0], minute=hm[1], second=0, microsecond=0)


def done(now, last):
    """Has tonight's late check been saved?"""
    return last is not None and last >= at(now, DONE_FROM)


def plan(now, last):
    """Return (how long to wait, what to do then)."""
    if now.hour < START_HOUR or done(now, last):
        return timedelta(0), "stop"
    wait = at(now, CHECK_AT) - now
    if wait > MAX_WAIT:
        return MAX_WAIT, "handoff"
    return max(wait, timedelta(0)), "check"


def main():
    now = datetime.now(TZ)
    if "--done" in sys.argv[1:]:
        print("yes" if done(now, last_check()) else "no")
        return
    wait, action = plan(now, last_check())
    print(f"now={now:%Y-%m-%d %H:%M}, waiting {wait}, then {action}", file=sys.stderr, flush=True)
    time.sleep(wait.total_seconds())
    if wait and action == "check":
        # Things may have changed while waiting: get the latest results and look again.
        subprocess.run(["git", "pull", "--ff-only", "--quiet"], check=True, stdout=sys.stderr)
        action = plan(datetime.now(TZ), last_check())[1]
    print(action)


if __name__ == "__main__":
    main()
