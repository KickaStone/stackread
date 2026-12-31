import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import rankings


def rows(day, names, cols=('rating', 'rating_lower', 'rating_upper'), sample='vote_count'):
    return [{'model_name': n, 'organization': 'lab', 'license': 'MIT' if i % 2 else 'Proprietary', cols[0]: 1500.0-i,
             cols[1]: 1490.0-i, cols[2]: 1510.0-i, sample: 900.0, 'rank': i+1.0, 'leaderboard_publish_date': day}
            for i, n in enumerate(names)]


NAMES = [f'Model {i} (High)' for i in range(12)]


def fetch(config, split, where, order, length=100):
    if config == 'agent':
        return [{'model_name': NAMES[0], 'cost_per_task_p50': 2.5}, {'model_name': NAMES[1], 'cost_per_task_p50': None}]
    args = (('index_score', 'index_score_ci_lower', 'index_score_ci_upper'), 'session_count') if config == 'agent_capability' else ()
    if split == 'latest':
        return rows('2026-12-28', NAMES, *args)
    if '<=' in where:
        assert "<='2026-12-21'" in where
        return rows('2026-12-20', NAMES[:1], *args)
    return rows('2026-12-20', [NAMES[1], NAMES[0], *NAMES[2:11]], *args)


class Rankings(unittest.TestCase):
    def test_board(self):
        agent = rankings.board(*rankings.BOARDS[0], fetch=fetch)
        self.assertEqual((agent['date'], agent['compared']), ('2026-12-28', '2026-12-20'))
        first, second, last = agent['rows'][0], agent['rows'][1], agent['rows'][-1]
        self.assertEqual((first['model'], first['effort'], first['previous'], first['cost'], first['open']),
                         ('Model 0', 'High', 2, 2.5, False))
        self.assertEqual((second['previous'], second['cost'], second['open']), (1, None, True))
        self.assertIsNone(last['previous'])

    def test_failed_board_keeps_its_last_copy(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'rankings.json'
            rankings.refresh(path, fetch)
            before = json.loads(path.read_text())
            self.assertEqual([b['slug'] for b in before], ['agent', 'webdev', 'text', 'chinese'])

            def broken(config, split, *args):
                if config == 'webdev':
                    raise OSError('down')
                found = fetch(config, split, *args)
                if config == 'text':
                    found[0]['rating'] = float('nan')
                return found
            rankings.refresh(path, broken)
            self.assertEqual(json.loads(path.read_text()), before)

    def test_first_run_without_data_fails(self):
        def down(*_):
            raise OSError('down')
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(RuntimeError):
                rankings.refresh(Path(folder)/'rankings.json', down)


if __name__ == '__main__':
    unittest.main()
