# /// script
# requires-python = ">=3.12"
# dependencies = ["croniter==8.0.1", "PyYAML==6.0.5"]
# ///
"""Replay the actual workflow timetable offline with `uv run tests/schedule_replay.py`."""
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml
from croniter import croniter

workflow = Path(__file__).resolve().parents[1] / '.github/workflows/daily.yml'
rules = yaml.load(workflow.read_text(), Loader=yaml.BaseLoader)['on']['schedule']
tokyo = ZoneInfo('Asia/Tokyo')
start = datetime(2026, 12, 27, tzinfo=tokyo)
slots = []
for rule in rules:
    zone = ZoneInfo(rule.get('timezone', 'UTC'))
    events = croniter(rule['cron'], (start - timedelta(seconds=1)).astimezone(zone))
    while (tick := events.get_next(datetime).astimezone(tokyo)) < start + timedelta(days=1):
        slots.append(tick.hour * 60 + tick.minute)

slots.sort()
opening = 7 * 60
assert opening in slots
assert len(slots) == 29
# At 08:49 Tokyo on Dec 27 neither of the two morning runs had appeared.
recovery = [s for s in slots if s >= opening and s not in (opening, opening + 17, opening + 77)]
hour, minute = divmod(recovery[0], 60)
print(f'Next opportunity without the 07:00, 07:17 and 08:17 checks, {hour:02}:{minute:02} JST')
print('Checks available by 08:49 JST', sum(s <= 8 * 60 + 49 for s in recovery))
assert set(range(opening + 17, opening + 138, 20)).issubset(slots)
assert opening + 257 in slots  # Retain the old 11:17 fallback.

# Apply one common delay to every tick. This is a model, not a delivery guarantee.
waits = [min((s + delay - opening) % 1440 for s in slots) for delay in range(1440)]
print(f'{len(slots)} checks, maximum wait with uniform delay {max(waits)} minutes')
assert max(waits) < 60
assert all(b - a >= 5 for a, b in zip(slots, slots[1:] + [slots[0] + 1440]))
