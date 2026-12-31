"""Fixed reproductions of defects found in review. No network, secret or model."""
import json
import sys
import tempfile
import unittest
from http.client import IncompleteRead
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import collect
import daily
import notify
import quality
import rankings

NOW = collect.timestamp('2026-12-26T02:00:00+00:00')


class Regressions(unittest.TestCase):
    def test_text_after_the_last_ampersand_is_kept(self):
        self.assertEqual(collect.plain('Lessons from R&D'), 'Lessons from R&D')
        self.assertEqual(collect.plain('<p>First.</p>Built at AT&amp;T'), 'First. Built at AT&T')
        self.assertEqual(collect.plain('<p>First.</p>Built at AT&T'), 'First. Built at AT&T')
        # A tag cut off by the size limit is still dropped, not shown as text.
        self.assertEqual(collect.plain('Intro <img src="data:'+'A'*13000+'">'), 'Intro')

    def test_canonical_links_pass_the_archive_check(self):
        for link in ['https://x.org/a #part', 'https://x.org/a ?', 'https://x.org/a?', 'https://x.org/a\u00a0#part']:
            with self.subTest(link):
                once = collect.canonical(link)
                self.assertEqual(once, 'https://x.org/a')
                self.assertEqual(collect.canonical(once), once)

    def test_atom_html_titles_are_decoded(self):
        feed = ('<feed xmlns="http://www.w3.org/2005/Atom"><entry><title type="%s">%s</title>'
                '<link href="https://x.org/a"/><updated>2026-12-23T16:30:00Z</updated></entry></feed>')
        def title(kind, text):
            return collect.parse((feed % (kind, text)).encode(), 'https://x.org', 'test')[0]['original']
        self.assertEqual(title('html', 'Agents &amp;amp; &lt;em&gt;evals&lt;/em&gt;'), 'Agents & evals')
        self.assertEqual(title('text', 'Using Vec&lt;T&gt; in Rust'), 'Using Vec<T> in Rust')

    def test_english_keywords_next_to_chinese_text(self):
        def rank(title):
            return daily.rank(dict(original=title, source='V2EX', published='2026-12-26T01:00:00+00:00',
                                   excerpt='分享一些经验'*12), NOW)
        self.assertIsNotNone(rank('用 Codex 写代码'))
        self.assertEqual(rank('用Codex写代码'), rank('用 Codex 写代码'))
        self.assertIsNotNone(rank('开源了一个AI编程工具'))
        self.assertIsNone(rank('周末去哪里吃饭'))
        self.assertIsNone(rank('某AI公司hiring工程师'))

    def test_title_is_only_removed_from_the_excerpt_as_whole_words(self):
        text = 'Agents are now used by the whole team to review changes before they ship to production.'
        self.assertEqual(quality.clean_excerpt(dict(original='Agent', excerpt=text)), text)
        self.assertEqual(quality.clean_excerpt(dict(original='Release notes', excerpt='Release notes: '+text)), text)
        self.assertEqual(quality.clean_excerpt(dict(original='发布说明', excerpt='发布说明本次更新修复了问题')), '本次更新修复了问题')

    def test_interrupted_ranking_response_keeps_the_last_copy(self):
        response = MagicMock()
        response.__enter__.return_value.read.side_effect = IncompleteRead(b'')
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'rankings.json'
            before = (ROOT/'rankings.json').read_bytes()
            path.write_bytes(before)
            with patch.object(rankings, 'urlopen', return_value=response) as opened, patch.object(rankings.time, 'sleep'):
                rankings.refresh(path)
            self.assertEqual(json.loads(path.read_bytes()), json.loads(before))
            self.assertEqual(opened.call_count, 3*len(rankings.BOARDS))

    def test_interrupted_live_check_is_retried(self):
        response = MagicMock()
        response.__enter__.return_value.read.side_effect = IncompleteRead(b'')
        with patch.object(notify, 'urlopen', return_value=response) as opened, patch.object(notify.time, 'sleep'):
            with self.assertRaises(RuntimeError):
                notify.verify_live({'date': '2026-12-26', 'articles': []}, 'https://example.org/')
        self.assertEqual(opened.call_count, 20)


if __name__ == '__main__':
    unittest.main()
