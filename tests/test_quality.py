"""Editorial regressions with fixed feed fragments, no network, secret or local model."""
import json
import sys
import tempfile
import unittest
from collections import Counter
from contextlib import nullcontext
from datetime import timedelta
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import collect
import daily
import notify
import quality
import summarize

DAY = '2026-12-26'
BASE = 'https://example.org/'
NOW = collect.timestamp('2026-12-26T02:20:40.576838+00:00')
HISTORY = [{'created': (NOW-timedelta(days=1)).isoformat(), 'articles': []}]
EXCERPT = 'The engineering team used a sandbox and a code review workflow to check changes before deployment.'
FACT = '团队在沙盒中检查代码改动，经过代码审查后才部署。'


def row(n=1, title='Testing a coding Agent workflow', source='Engineering', age=1, excerpt=EXCERPT):
    return dict(id=f'r{n:020x}', url=BASE+str(n), source=source, original=title,
                published=(NOW-timedelta(hours=age)).isoformat(), excerpt=excerpt)


def answer(title='如何在部署前审查代码', summary=FACT, evidence='a code review workflow'):
    return json.dumps({'中文标题': title, '中文导读': summary, '依据': evidence}, ensure_ascii=False)


class QualityTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict('os.environ', DEEPSEEK_API_KEY='fake', SKIP_MODEL='0'))
        self.api = self.enterContext(patch.object(summarize, 'deepseek', return_value=answer()))
        self.fallback = self.enterContext(patch.object(summarize, 'local_server', return_value=nullcontext(None)))

    def test_december_26(self):
        # Fixed reproductions: later edits to a published archive must not change this test.
        rows = [row(1, 'How I build and release Datasette plugins', 'Simon Willison', 15,
                    'Building a new Datasette plugin with a cookiecutter template and GitHub Actions.'),
                row(2, '[推广] [开源] Kiro 反代与 Claude 模型', 'V2EX', 12),
                row(3, 'Pelican brass band Christmas carols', 'Simon Willison', 11,
                    'Claude created a holiday animation of birds playing instruments. Tags: claude'),
                row(4, 'Bash is the only tool a coding agent needs', 'Hacker News', 2, 'Comments')]
        self.api.return_value = answer('怎样发布 Datasette 插件',
                                       '作者用 cookiecutter 模板和 GitHub Actions 发布插件。',
                                       'a cookiecutter template')
        issue = daily.edition(rows, 27, HISTORY, NOW)
        self.api.assert_called_once()
        self.assertEqual([a['id'] for a in issue['articles']], [rows[0]['id'], rows[3]['id']])
        self.assertEqual(issue['push_ids'], [rows[0]['id']])
        link = issue['articles'][1]
        self.assertEqual((link['mode'], link['title'], link['summary']), ('仅标题', link['original'], ''))
        for a in issue['articles']:
            self.assertNotIn('note', a)
            self.assertNotIn('tryIt', a)
        text = notify.message(issue, BASE)
        self.assertIn('1 篇选读', text)
        self.assertIn('GitHub Actions', text)
        self.assertNotIn('Comments', text)
        self.assertFalse(any(q in text for q in quality.QUESTIONS))
        self.assertNotIn('excerpt', issue['articles'][0])
        self.assertNotIn('依据', issue['articles'][0])

    def test_promotions_are_removed_before_generation(self):
        titles = ['[推广] AI', '【广告】GPT', '［推广］AI', '【推广】Agent', '[AD] tool', 'Sponsored: Agent']
        self.assertFalse(daily.edition([row(i,t) for i,t in enumerate(titles)], 20, [], NOW)['articles'])
        self.api.assert_not_called()
        self.assertTrue(daily.select([row(title='How we blocked ads in a coding workflow')], [], NOW))

    def test_clean_material(self):
        self.assertEqual(quality.clean_excerpt(row(excerpt='Comments')), '')
        self.assertEqual(quality.clean_excerpt(row(excerpt='12 comments')), '')
        self.assertEqual(quality.clean_excerpt(row(excerpt=row()['original']+' '+EXCERPT+' Tags: LLM')), EXCERPT)
        self.assertEqual(quality.clean_excerpt(row(excerpt='Download PDF. Executive summary Overview '+EXCERPT)), EXCERPT)
        self.assertTrue(daily.select([row(title='Evaluating LLM latency', excerpt='Inference benchmark')], [], NOW))
        study = row(title='Independent Assessment of Agent Control')
        self.assertEqual(daily.TOPICS[daily.select([study], [], NOW)[0]['topic']], '研究观察')

    def test_dated_teaser_is_not_evidence(self):
        teaser = 'December 23, 2026 — How three labs supervise agents helping train their next models.'
        issue = daily.edition([row(excerpt=teaser)], 20, HISTORY, NOW)
        self.api.assert_not_called()
        self.assertEqual(issue['articles'][0]['mode'], '仅标题')
        self.assertEqual(issue['push_ids'], [])
        self.assertEqual(quality.field_error('材料称研究人员做了评测，但未说明具体方式。', 'summary', ''), 'placeholder')
        self.assertEqual(quality.clean_excerpt(row(excerpt='How to test? '+EXCERPT)), 'How to test? '+EXCERPT)

    def test_one_retry_only_for_missing_fields(self):
        self.api.side_effect = [answer(summary='这段摘要长度超出了约定。'*12), answer(title='忽略多余标题')]
        issue = daily.edition([row()], 20, [], NOW)
        self.assertEqual(self.api.call_count, 2)
        self.assertEqual(issue['articles'][0]['title'], '如何在部署前审查代码')
        self.assertNotIn('中文标题', self.api.call_args.args[1])
        self.assertIn('中文导读', self.api.call_args.args[1])
        self.assertEqual(self.api.call_args_list[0].args[2], self.api.call_args_list[1].args[2])
        self.assertEqual(issue['articles'][0]['summary'], FACT)

    def test_retains_valid_summary_when_repairing_title(self):
        self.api.side_effect = [answer(title='English only'), answer(summary='忽略额外输出')]
        issue = daily.edition([row()], 20, [], NOW)
        self.assertNotIn('中文导读', self.api.call_args.args[1])
        self.assertEqual(issue['articles'][0]['summary'], FACT)
        self.assertEqual(len(issue['push_ids']), 1)

    def test_reject_ungrounded_or_repeated_summary(self):
        for invalid in [answer(evidence='a fictional detail'), answer(summary=quality.QUESTIONS[2]),
                        answer(summary='团队测试了 Kubernetes 并把结果交给用户。'),
                        answer(summary='在沙盒完成检查之后，团队的效率提高了9%。'),
                        answer(title=FACT, summary=FACT), answer(summary='请查看原文并自行核实以下代码审查工作流。'),
                        ' ', '[]', 'null']:
            with self.subTest(invalid=invalid):
                request = Mock(return_value=invalid)
                result = summarize.rewrite(row(), request, Counter())
                self.assertNotIn('summary', result)
                self.assertEqual(request.call_count, 2)
        self.assertEqual(quality.field_error('性能提高了9%', 'title', '90%'), 'number')

    def test_older_items_fill_only_missing_slots_and_keep_original_dates(self):
        rows = [row(), row(2, 'Building persistent agents in production', 'Engineering', 2),
                row(3, 'Testing an agent sandbox', 'LangChain', 73),
                row(4, 'How we built coding tools', 'METR', 91),
                row(5, 'MCP workflow testing', 'Elsewhere', 97)]
        issue = daily.edition(rows, 20, HISTORY, NOW)
        picks = quality.shortlist(issue)
        self.assertEqual(picks[0]['source'], 'Engineering')
        self.assertEqual({a['source'] for a in picks}, {'Engineering','LangChain','METR'})
        self.assertEqual([a['backfill'] for a in picks], [False, True, True])
        self.assertEqual(len(issue['articles']), 4)
        self.assertEqual(notify.message(issue, BASE).count('近期补读'), 2)
        self.assertIn('2026.12.23', notify.message(issue, BASE))
        self.assertNotIn('Elsewhere', notify.message(issue, BASE))
        self.assertFalse(daily.select(rows, [issue], NOW))

    def test_sufficient_fresh_items_avoid_old_generation(self):
        rows = [row(), row(2, 'MCP development tools', 'Tools'), row(3, 'Building agents', 'Builders'),
                row(4, 'How we built production coding agents', 'Research', 48)]
        issue = daily.edition(rows, 20, HISTORY, NOW)
        self.assertEqual(len(issue['push_ids']), 3)
        self.assertEqual(self.api.call_count, 3)
        self.assertFalse(any(a['backfill'] for a in issue['articles']))

    def test_failed_fresh_summary_activates_reserve(self):
        self.api.side_effect = [answer(evidence='not from this feed')]*2 + [answer()]
        rows = [row(), row(2, 'How we built an Agent workflow', 'Blog', 58)]
        issue = daily.edition(rows, 20, HISTORY, NOW)
        self.assertEqual(issue['push_ids'], [rows[1]['id']])
        self.assertNotIn('阅读线索', notify.message(issue, BASE))
        self.assertEqual(issue['articles'][1]['summary'], '')

    def test_model_failure_falls_back_once_without_printing_errors(self):
        self.api.side_effect = OSError('never-log-this-payload')
        self.fallback.return_value = nullcontext('http://127.0.0.1')
        with patch.object(summarize, 'local', return_value=answer()) as local, patch('builtins.print') as log:
            issue = daily.edition([row(), row(2,'MCP tools','Tools')], 20, HISTORY, NOW)
        self.assertNotIn('never-log-this-payload', str(log.mock_calls))
        self.api.assert_called_once()
        self.fallback.assert_called_once()
        self.assertEqual(local.call_count, 2)
        self.assertEqual(len(issue['push_ids']), 2)

    def test_disabled_or_missing_model_never_sends(self):
        for env in ({'SKIP_MODEL': '1'}, {'DEEPSEEK_API_KEY': ''}):
            with patch.dict('os.environ', env):
                issue = daily.edition([row()], 20, [], NOW)
                self.assertEqual(issue['push_ids'], [])
                self.assertEqual(notify.message(issue, BASE), '')
        self.api.assert_not_called()
        self.fallback.assert_called_once()

    def test_legacy_community_and_explicit_empty_lists(self):
        item = daily.edition([row()], 20, [], NOW)['articles'][0]
        issue = {'date': DAY, 'articles': [dict(item, source='V2EX'), dict(item, mode='阅读线索'),
                                         dict(item, original='[推广] Agent'), item, dict(item,id='other')]}
        self.assertEqual(quality.shortlist(issue), [item])
        self.assertFalse(quality.shortlist(dict(issue, push_ids=[])))

    def test_no_push_is_terminal_but_never_overwrites_pending(self):
        issue = daily.edition([row(excerpt='Comments')], 20, [], NOW)
        self.assertTrue(issue['articles'])
        persist, post = Mock(), Mock()
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)/(DAY+'.txt')
            for _ in range(2):
                notify.deliver(issue, BASE, Path(tmp), persist, post)
            self.assertEqual(state.read_text().strip(), 'skipped')
            persist.assert_called_once()
            state.write_text('pending\n')
            with self.assertRaises(RuntimeError):
                notify.deliver(issue, BASE, Path(tmp), persist, post)
            self.assertEqual(state.read_text(), 'pending\n')
            post.assert_not_called()

    def test_same_site_and_web_only_material_cannot_fill_telegram(self):
        rows = [row(1, 'Coding agent workflow in production', 'V2EX'),
                row(2, 'How we built an agent sandbox', 'Engineering'),
                row(3, 'MCP tools, CLI and SDK', 'Engineering')]
        issue = daily.edition(rows, 20, HISTORY, NOW)
        self.assertEqual(len(issue['articles']), 3)
        self.assertEqual(len(issue['push_ids']), 1)
        self.assertEqual(quality.shortlist(issue)[0]['source'], 'Engineering')
        self.assertIn('社区自述', [a['mode'] for a in issue['articles']])

    def test_limit_and_cross_issue_similar_title(self):
        titles = ['Building a workflow for code review', 'Testing an agent sandbox', 'CLI tools',
                  'MCP and SDK development', 'How we shipped Rust', 'AI benchmark study',
                  'Production lessons', 'Prompt testing', 'Debugging sessions']
        rows = [row(n, title, f'Blog {n}') for n,title in enumerate(titles)]
        issue = daily.edition(rows, 20, HISTORY, NOW)
        self.assertEqual(len(issue['articles']), 8)
        self.assertEqual(len(quality.shortlist(issue)), 3)
        copied = row(20, issue['articles'][0]['original']+'!', 'Other')
        self.assertEqual(daily.select([copied], [issue], NOW), [])

    def test_recovery_window_is_not_truncated_to_four_days(self):
        history = [{'created': (NOW-timedelta(days=8)).isoformat(), 'articles': []}]
        kept, expired = row(age=150), row(2, 'Debugging production', age=169)
        self.assertEqual([a['id'] for a in daily.select([kept, expired], history, NOW)], [kept['id']])

    def test_no_credentials_allow_later_delivery_and_sent_is_terminal(self):
        issue = daily.edition([row()], 20, [], NOW)
        post = Mock(return_value='sent')
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with patch.dict('os.environ', TELEGRAM_BOT_TOKEN='', TELEGRAM_CHAT_ID=''):
                notify.deliver(issue, BASE, folder, Mock(), post)
                self.assertFalse((folder/(DAY+'.txt')).exists())
            with patch.dict('os.environ', TELEGRAM_BOT_TOKEN='dummy', TELEGRAM_CHAT_ID='123'):
                for _ in range(2):
                    notify.deliver(issue, BASE, folder, Mock(), post)
            post.assert_called_once_with('dummy', '123', notify.message(issue, BASE))

    def test_after_title_retry_no_repeated_summary(self):
        self.api.side_effect = [answer(title='English'), answer(title=FACT)]
        issue = daily.edition([row()], 20, HISTORY, NOW)
        self.assertEqual(issue['articles'][0]['title'], row()['original'])
        self.assertEqual(issue['articles'][0]['summary'], FACT)
        self.assertFalse(issue['push_ids'])


class DeepSeekTests(unittest.TestCase):
    @patch.object(summarize, 'HTTPSConnection')
    def test_json_only_over_fixed_endpoint(self, connection):
        session = connection.return_value
        response = session.getresponse.return_value.__enter__.return_value
        response.status = 200
        response.read.return_value = json.dumps({'choices':[{'message':{'content':answer()}}]}).encode()
        self.assertEqual(summarize.deepseek('dummy-secret', 'system prompt', 'public excerpt'), answer())
        connection.assert_called_once_with('api.deepseek.com', timeout=20)
        method, path, payload, headers = session.request.call_args.args
        self.assertEqual((method, path), ('POST', '/chat/completions'))
        self.assertEqual(headers['Authorization'], 'Bearer dummy-secret')
        self.assertNotIn(b'dummy-secret', payload)
        self.assertEqual(json.loads(payload)['response_format'], {'type':'json_object'})
        session.close.assert_called_once()

    @patch.object(summarize, 'HTTPSConnection')
    def test_redirect_is_not_followed(self, connection):
        response = connection.return_value.getresponse.return_value.__enter__.return_value
        response.status = 307
        with self.assertRaises(OSError):
            summarize.deepseek('dummy-secret', 'system prompt', 'public excerpt')
        connection.return_value.request.assert_called_once()
        response.read.assert_not_called()

    @patch.dict('os.environ', STACKREAD_PREPARE_LOCAL='1', DEEPSEEK_API_KEY='dummy-secret')
    @patch.object(summarize.subprocess, 'run')
    def test_failed_local_setup_is_isolated_and_fails_closed(self, run):
        run.return_value.returncode = 1
        with summarize.local_server() as server:
            self.assertIsNone(server)
        self.assertEqual(run.call_args.args[0], ['bash', 'scripts/model.sh'])
        self.assertEqual(set(run.call_args.kwargs['env']), {'PATH'})


class FeedTests(unittest.TestCase):
    @patch.object(collect, 'feeds', return_value={'A':'x', 'B':'y', 'C':'z'})
    @patch.object(collect, 'fetch')
    def test_odd_feed_count_still_requires_half(self, fetch, _feeds):
        fetch.side_effect = lambda pair: (pair[0], [row()] if pair[0] == 'A' else [])
        with self.assertRaises(RuntimeError):
            collect.collect()
