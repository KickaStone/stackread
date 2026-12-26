from collections import Counter
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
import xml.etree.ElementTree as ET

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import collect, daily, notify, chat_id, summarize
import importlib.util
spec=importlib.util.spec_from_file_location('render_site',collect.ROOT/'scripts/site.py')
site=importlib.util.module_from_spec(spec)
spec.loader.exec_module(site)

NOW=datetime(2026,12,23,22,17,tzinfo=timezone.utc)
RSS=b"""<rss><channel><item><title>Agent workflows &amp; AI</title>
<link>https://example.org/p?utm_source=ad&amp;x=1</link><pubDate>Wed, 23 Dec 2026 14:20:00 GMT</pubDate>
<description>Example</description></item></channel></rss>"""

def sample():
    return collect.parse(RSS,'https://example.org','test')[0]

class Tests(unittest.TestCase):
    def test_summary_guard(self):
        item = dict(sample(), excerpt='Seven questions to test agent workflows and check assumptions before shipping.')
        raw = {'中文标题': 'An English title', '中文导读': '作者用七个问题检查工作流发布前的假设。',
               '依据': 'Seven questions to test agent workflows'}
        checked = summarize.rewrite(item, lambda *_: json.dumps(raw), Counter())
        self.assertNotIn('title', checked)
        self.assertIn('七', checked['summary'])
        raw.update(中文标题='发布前检查工作流的七个问题', 中文导读='作者说，检查后工作流的性能提高了99%。')
        self.assertEqual(summarize.rewrite(item, lambda *_: json.dumps(raw), Counter()),
                         {'title': raw['中文标题']})

    def test_chat_match(self):
        updates=[{'message':{'text':'other','chat':{'id':7}}},
                 {'message':{'text':'pair-me','chat':{'id':-13}}}]
        self.assertEqual(chat_id.find(updates,'pair-me'),-13)
        self.assertIsNone(chat_id.find(updates,'missing'))

    @patch.dict('os.environ',SKIP_MODEL='1')
    def test_next_day_and_empty(self):
        yesterday=daily.edition([sample()],20,[],NOW)
        new=dict(sample(),url='https://example.org/other',id='r'+'2'*20,
                 original='Improving MCP tools',published=NOW.isoformat())
        today=daily.edition([sample(),new],21,[yesterday],NOW+timedelta(days=1))
        self.assertEqual(len(today['articles']),1)
        self.assertEqual(today['articles'][0]['id'],new['id'])
        empty=daily.edition([],20,[yesterday,today],NOW+timedelta(days=2))
        xml=ET.fromstring(site.rss([empty,today,yesterday],'https://example.org/'))
        self.assertEqual([i.text for i in xml.findall('channel/item/link')],
                         ['https://example.org/?date=2026-12-25','https://example.org/?date=2026-12-24'])
        self.assertIn('Improving MCP tools',site.render([empty,today,yesterday]))
        with tempfile.TemporaryDirectory() as folder:
            notify.deliver(empty,'https://example.org/',Path(folder),persist=lambda _:None,
                           post=lambda *_:self.fail('empty edition'))
            self.assertEqual((Path(folder)/'2026-12-26.txt').read_text().strip(),'skipped')

    @patch.dict('os.environ',SKIP_MODEL='1')
    def test_daily_site(self):
        # Exercise the same build entry point as Pages with an empty latest day.
        first=daily.edition([sample()],20,[],NOW)
        latest=daily.edition([],20,[first],NOW+timedelta(days=1))
        base='https://example.org/stackread/'
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            out=root/'dist'
            (root/'issues').mkdir()
            for issue in (first,latest):
                (root/'issues'/(issue['date']+'.json')).write_text(json.dumps(issue))
            site.build(base,out,issues_dir=root/'issues')
            self.assertEqual({f.name for f in out.iterdir()},{'index.html','latest.json','feed.xml','stackread.opml'})
            self.assertEqual(json.loads((out/'latest.json').read_text()),latest)
            self.assertEqual((out/'feed.xml').read_bytes(),site.rss([latest,first],base))
            self.assertEqual((out/'stackread.opml').read_bytes(),(collect.ROOT/'stackread.opml').read_bytes())
            page=(out/'index.html').read_text()
            self.assertIn(site.edition_data([latest,first]),page)
            self.assertIn('<select id="edition"',page)
            self.assertIn('href="feed.xml"',page)
            self.assertIn('class="story-foot"',page)
            self.assertNotIn('class="cover"',page)
            self.assertNotIn('stackread:compare:',page)

    def test_parse(self):
        self.assertEqual(sample()['url'],'https://example.org/p?x=1')
        atom=b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>MCP</title><link href="/x"/><updated>2026-12-23T16:30:00Z</updated></entry></feed>'
        self.assertEqual(collect.parse(atom,'https://x.org','test')[0]['url'],'https://x.org/x')
        with self.assertRaises(ValueError):
            collect.canonical('javascript:alert(1)')
        with self.assertRaises(ValueError):
            collect.parse(b'<!DOCTYPE foo><rss/>','','')

    def test_ranking(self):
        sample1=sample()
        rows=[sample1,sample1,dict(sample1,id='2',original='Agents v1-beta'),
              dict(sample1,id='3',published='2027-01-01'),dict(sample1,id='4',published='2021-01-01')]
        self.assertEqual(len(daily.select(rows,[],NOW)),1)
        self.assertFalse(daily.select(rows,[{'articles':[sample1],'created':NOW.isoformat()}],NOW))

    @patch.dict('os.environ',SKIP_MODEL='1')
    def test_build(self):
        with tempfile.TemporaryDirectory() as folder:
            dest=Path(folder)
            daily.publish(dest,NOW,lambda:([dict(sample(),original='AI Agent </script><script>bad()')],20))
            daily.publish(dest,NOW,lambda:self.fail('should not fetch twice'))
            e=json.loads((dest/'2026-12-24.json').read_text())
            self.assertNotIn('</script><script>bad()',site.render([e]))
            doc=ET.fromstring(site.rss([e],'https://example.org/'))
            self.assertEqual(doc.findtext('channel/item/link'),'https://example.org/?date=2026-12-24')
            self.assertIn('&lt;/script&gt;',doc.findtext('channel/item/description'))
            site.verify([e])
            e['articles'][0]['url']='data:text/html,bad'
            with self.assertRaises(ValueError):
                site.verify([e])

    @patch.dict('os.environ',TELEGRAM_BOT_TOKEN='dummy',TELEGRAM_CHAT_ID='123',SKIP_MODEL='1')
    def test_delivery(self):
        issue=daily.edition([sample()],25,[],NOW)
        item=issue['articles'][0]
        item.update(mode='编辑选读',title='工作流测试',summary='一组回归测试检查发布前的代码和配置是否符合预期。')
        issue['push_ids']=[item['id']]
        with tempfile.TemporaryDirectory() as folder:
            states=[]
            def run(status):
                notify.deliver(issue,'https://example.org/',Path(folder),lambda p:states.append(p.read_text().strip()),lambda *_:status)
            with self.assertRaises(RuntimeError):
                run('rejected')
            run('sent')
            run('sent')
            self.assertEqual(states,['pending','rejected','pending','sent'])
            issue['date']='2026-12-25'
            with self.assertRaises(RuntimeError):
                run('pending')
            with self.assertRaises(RuntimeError):
                run('sent')
            self.assertEqual(states[-1],'pending')

    @patch.dict('os.environ',SKIP_MODEL='1')
    def test_preview_uses_the_archived_cutoff_and_only_prior_history(self):
        with tempfile.TemporaryDirectory() as folder:
            archive=Path(folder)/'issues'
            out=Path(folder)/'preview'
            past=NOW-timedelta(days=1)
            old=dict(sample(),published=past.isoformat())
            daily.publish(archive,past,lambda:([old],20))
            fresh=dict(sample(),id='r'+'3'*20,original='MCP tools')
            future=dict(sample(),id='r'+'4'*20,original='Testing Agent workflows',published=(NOW+timedelta(hours=1)).isoformat())
            daily.publish(archive,NOW,lambda:([fresh],20))
            daily.publish(archive,NOW+timedelta(days=1),lambda:([future],20))
            before={p:p.read_bytes() for p in archive.iterdir()}
            site.preview('https://example.org/','2026-12-24',lambda:([old,fresh,future],20),archive=archive,out=out)
            self.assertEqual(before,{p:p.read_bytes() for p in archive.iterdir()})
            issue=json.loads((out/'latest.json').read_text())
            self.assertEqual(issue['created'],NOW.isoformat())
            self.assertEqual([a['id'] for a in issue['articles']],[fresh['id']])
            self.assertNotIn(future['id'],(out/'index.html').read_text())
            self.assertNotIn('2026-12-25',(out/'feed.xml').read_text())
            self.assertIn('仅标题',(out/'feed.xml').read_text())
            self.assertIn('skipped',(out/'telegram.txt').read_text())
            self.assertFalse((Path(folder)/'delivery').exists())
