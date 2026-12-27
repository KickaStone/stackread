"""Decide whether a scheduled Daily run needs to do any work."""
import os
from datetime import datetime, time
from pathlib import Path

from collect import JST, ROOT


def skip_reason(root: Path, now: datetime) -> str | None:
    local = now.astimezone(JST)
    if local.time() < time(7, 17):
        return 'Before the 07:17 Tokyo edition.'
    # Keep the full 20-minute generate job within this Tokyo date.
    if local.time() >= time(23, 40):
        return 'Too close to Tokyo midnight to start generation.'

    day = local.date().isoformat()
    issue = root / 'issues' / f'{day}.json'
    state = root / 'delivery' / f'{day}.txt'
    if not issue.is_file() or not state.is_file():
        return None
    status = state.read_text().strip()
    if status in ('sent', 'skipped'):
        return f'{day} already resolved. duplicate_prevented=1'
    if status == 'pending':
        return f'::warning::{day} delivery pending. Check Telegram before resolving it.'
    return None


if __name__ == '__main__':
    now = datetime.now(JST)
    print(f"Checking {os.environ['SCHEDULE']} at {now.isoformat()}")
    reason = skip_reason(ROOT, now)
    if reason:
        print(reason)
        with open(os.environ['GITHUB_OUTPUT'], 'a') as out:
            print('done=true', file=out)
