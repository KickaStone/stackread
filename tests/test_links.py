import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import collect


class Links(unittest.TestCase):
    def test_broken_hosts_are_rejected(self):
        for link in ['https://example.org:99999/a', 'https://example.org:abc/a', 'https://exa mple.org/a',
                     'https://%zz/a', 'https://a<b.org/', 'https://1.2.3.999/', 'https://[::1/', 'javascript:alert(1)']:
            with self.subTest(link), self.assertRaises(ValueError):
                collect.canonical(link)

    def test_valid_hosts_are_kept(self):
        for link in ['https://example.org:8443/a', 'http://127.0.0.1/a', 'https://例子.中国/a', 'https://[::1]/a',
                     'https://sub_domain.example.org/a?x=1']:
            with self.subTest(link):
                self.assertEqual(collect.canonical(link), link)

    def test_one_broken_link_only_drops_its_own_entry(self):
        entry = '<entry><title>MCP</title><link href="%s"/><updated>2026-12-23T16:30:00Z</updated></entry>'
        feed = '<feed xmlns="http://www.w3.org/2005/Atom">'+entry % 'https://x.org:99999/a'+entry % '/ok'+'</feed>'
        self.assertEqual([a['url'] for a in collect.parse(feed.encode(), 'https://x.org', 'test')], ['https://x.org/ok'])

    def test_archived_links_stay_valid(self):
        for path in (ROOT/'issues').glob('*.json'):
            for a in json.loads(path.read_text())['articles']:
                self.assertEqual(collect.canonical(a['url']), a['url'])


if __name__ == '__main__':
    unittest.main()
