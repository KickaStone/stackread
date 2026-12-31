import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from check_schedule import skip_reason


class ScheduleTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / 'issues').mkdir()
        (self.root / 'delivery').mkdir()
        self.issue = self.root / 'issues/2026-12-27.json'
        self.state = self.root / 'delivery/2026-12-27.txt'

    def check(self, utc):
        return skip_reason(self.root, datetime.fromisoformat(utc))

    def test_delayed_ticks_use_tokyo_time_and_leave_room_for_generation(self):
        # The UTC date is still the 26th when Tokyo reaches the first slot.
        self.assertTrue(self.check('2026-12-26T21:59:59Z'))
        self.assertIsNone(self.check('2026-12-26T22:00:00Z'))
        self.assertIsNone(self.check('2026-12-26T23:49:30Z'))
        self.assertIsNone(self.check('2026-12-27T08:59:17Z'))
        self.assertIsNone(self.check('2026-12-27T14:39:59Z'))
        self.assertTrue(self.check('2026-12-27T14:40:00Z'))
        self.assertTrue(self.check('2026-12-27T15:00:00Z'))

    def test_early_and_late_retries_do_not_reopen_a_delivered_day(self):
        self.issue.write_text('{}')
        for state in ['sent', 'skipped']:
            with self.subTest(state=state):
                self.state.write_text(state + '\n')
                self.assertTrue(self.check('2026-12-26T22:37:00Z'))
                self.assertTrue(self.check('2026-12-27T02:20:27Z'))
                self.assertIsNone(self.check('2026-12-27T22:00:00Z'))

    def test_recovery_after_partial_runs(self):
        self.issue.write_text('{}')
        now = '2026-12-26T23:49:30Z'
        # An archive alone does not prove that Pages or Telegram succeeded.
        self.assertIsNone(self.check(now))
        self.state.write_text('rejected\n')
        self.assertIsNone(self.check(now))
        self.state.write_text('pending\n')
        self.assertIn('pending', self.check(now))
        self.state.write_text('sent\n')
        self.issue.unlink()
        self.assertIsNone(self.check(now))
