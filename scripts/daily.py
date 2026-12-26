"""Generate at most one dated edition per Tokyo day."""
import json
import re
import sys
from collections import Counter
from datetime import datetime, timedelta
from difflib import SequenceMatcher

from collect import JST, ROOT, UTC, collect, feeds, timestamp
from quality import (
    COMMUNITY,
    MIN_EXCERPT,
    PUSH_LIMIT,
    QUESTIONS,
    clean_excerpt,
    promoted,
    pushable,
)
from summarize import editor

WEB_LIMIT = 8
TOPICS = ['工程方法', '项目实战', 'Skills 与工具', '研究观察']
KEYWORDS = [
    r'\b(agent(?:s|ic)?|harness|workflow|prompt|context|evals?|testing|coding|traces?|debugging)\b|智能体|编程|评测',
    r'\b(building|built|production|case study|lessons|experience|rust|golang|sandbox(?:es)?|how we|shipped)\b|实战|复盘',
    r'\b(skills?|mcp|cli|codex|claude code|sdk|copilot|tools?)\b|开源|插件',
    r'\b(llms?|openai|artificial intelligence|ai|transformers?|inference|gpt|qwen|claude|gemini|deepseek|benchmarks?|machine learning|neural networks?|deep learning)\b|大模型|人工智能',
]
PRACTICE = [
    '挑一项重复工作，记录调整前后的耗时、人工干预次数和测试结果。',
    '在独立分支复现最小案例，记录成功条件和第一个失败点。',
    '选一个不含敏感数据的示例项目，比较引入工具前后的操作步骤。',
    '用一个自己熟悉的任务作对照，先定验收标准，再比较效果。'
]


RESEARCH = re.compile(r'\b(?:benchmarks?|stud(?:y|ies)|evaluat\w*|experiments?|measure\w*|'
                      r'assess\w*|datasets?|training|fine-tuning|latency|throughput)\b|'
                      r'评测|实验|基准|实测|训练|推理性能', re.IGNORECASE)
EXCLUDE = re.compile(r'\b(?:alpha|beta|rc|nightly|funding|webinar|hiring)\b|融资|招聘|抽奖', re.IGNORECASE)


def rank(a, now):
    title, source = a['original'], a['source']
    release = '/' in source
    if EXCLUDE.search(title) or (release and len(a['excerpt']) < 60):
        return None
    age = (now - timestamp(a['published'])).total_seconds()/3600
    if age < 0:
        return None
    text = title + ' ' + a['excerpt'][:380]
    if source in COMMUNITY and not re.search(
            r'\b(ai|agent(?:s|ic)?|claude|llms?|codex|openai|mcp|gpt|gemini|deepseek|qwen)\b|大模型|智能体',title,re.IGNORECASE):
        return None
    hits = [len(set(re.findall(p,text.lower())))+2*bool(re.search(p,title,re.IGNORECASE)) for p in KEYWORDS]
    # Merely mentioning a model name is not a finding or an engineering practice.
    if not release and not any(hits[:3]) and not (hits[3] and RESEARCH.search(text)):
        return None
    topic = 2 if release else hits.index(max(hits))
    score = min(16,sum(hits)*2) + (6 if topic<3 else 0) + (6 if release else 0)
    score += 4 if len(a['excerpt'])>65 else 0
    if source in COMMUNITY:
        score -= 13
    if source in ('Simon Willison','Latent Space','METR'):
        score += 5
    # A study about agents still belongs under research, even if 'agent' dominates the hits.
    if not release and re.search(
            r'\b(?:assessments?|studies|study|benchmarks?|evaluation|experiments?)\b|研究报告|评测', title, re.IGNORECASE):
        topic = 3
    return score - age/5, topic


def select(rows, history, now, limit=WEB_LIMIT, stats=None):
    """Rank the usual window first, then a bounded reserve for failed or missing summaries."""
    if stats is None:
        stats = Counter()
    recent = [a for issue in history[-30:] for a in issue['articles']]
    seen = {a['id'] for a in recent}
    titles = [a['original'].lower() for a in recent]
    start = now-timedelta(hours=72)
    if history:
        start = max(now-timedelta(days=7), min(now-timedelta(hours=36),
                    timestamp(history[-1]['created'])-timedelta(hours=3)))
    earliest = min(start, now-timedelta(hours=96))
    choices = []
    for row in rows:
        published = timestamp(row['published'])
        if not earliest <= published <= now:
            continue
        stats['in_window'] += 1
        if row['id'] in seen:
            stats['history'] += 1
            continue
        if promoted(row):
            stats['promotion'] += 1
            continue
        a = dict(row, excerpt=clean_excerpt(row))
        result = rank(a, now)
        if result is None:
            stats['off_topic_or_excluded'] += 1
            continue
        score, a['topic'] = result
        if score <= 0 and a['source'] in COMMUNITY:
            stats['low_signal_community'] += 1
            continue
        a['candidate'] = score > 0 and a['source'] not in COMMUNITY and len(a['excerpt']) >= MIN_EXCERPT
        a['backfill'] = published < start
        if a['backfill'] and not a['candidate']:
            stats['weak_reserve'] += 1
            continue
        stats['candidates'] += 1
        choices.append((score, a))

    choices.sort(key=lambda x: (x[1]['backfill'], not x[1]['candidate'], -x[0]))
    counts, selected = Counter(), []
    windows = Counter()
    for _, a in choices:
        source = a['source']
        title = a['original'].lower()
        if windows[a['backfill']] >= (2*PUSH_LIMIT if a['backfill'] else limit):
            stats['window_limit'] += 1
            continue
        if counts[source] >= (1 if '/' in source or source in COMMUNITY else 2):
            stats['source_limit'] += 1
            continue
        if a['id'] in seen or any(SequenceMatcher(None,title,t).ratio()>.89 for t in titles):
            stats['duplicate'] += 1
            continue
        windows[a['backfill']] += 1
        counts[source] += 1
        titles.append(title)
        seen.add(a['id'])
        selected.append(a)
    return selected


def article(item, draft):
    a = dict(item)
    del a['excerpt'], a['candidate']
    t = a['topic']
    a['date'] = timestamp(a['published']).astimezone(JST).strftime('%Y.%m.%d')
    a['title'] = draft.get('title', a['original'])
    if '/' in a['source'] and a['source'].split('/')[-1].lower() not in a['title'].lower():
        a['title'] = a['source'].split('/')[-1] + ' · ' + a['title']
    a['summary'] = draft.get('summary', '')
    a['mode'] = 'AI 导读' if a['summary'] else '仅标题'
    if a['summary'] and a['source'] in COMMUNITY:
        a['mode'] = '社区自述'
    a['note'] = QUESTIONS[t]
    a['tryIt'] = PRACTICE[t]
    return a


def edition(rows, count, history, now):
    stats = Counter(candidates=0, promotion=0, short_excerpt=0, retry=0)
    candidates = select(rows, history, now, stats=stats)
    picks, other, sources = [], [], set()
    with editor(stats) as generate:
        for item in candidates:
            source = item['source']
            if item['backfill']:
                if len(picks) == PUSH_LIMIT:
                    break
                if source in sources:
                    stats['same_source'] += 1
                    continue
            draft = {}
            if len(item['excerpt']) >= MIN_EXCERPT:
                draft = generate(item)
            else:
                stats['short_excerpt'] += 1
            a = article(item, draft)
            if item['candidate'] and pushable(a) and source not in sources and len(picks) < PUSH_LIMIT:
                sources.add(source)
                picks.append(a)
            elif not item['backfill']:
                if source in sources:
                    stats['same_source'] += 1
                other.append(a)
            else:
                stats['invalid_reserve'] += 1
    # A successful reserve pick can displace a lower-priority web-only link.
    articles = (picks + other)[:WEB_LIMIT]
    stats.update(feeds=count, candidate_sources=len({a['source'] for a in candidates}),
                 web=len(articles), summaries=sum(bool(a['summary']) for a in articles),
                 backfill=sum(a['backfill'] for a in picks), push=len(picks))
    print('Quality:', json.dumps(stats, sort_keys=True))
    if not picks:
        print('No qualified notification. Publishing web and RSS only.')
    return {'date': now.astimezone(JST).date().isoformat(), 'created':now.isoformat(),
            'active':count,'total':len(feeds()),'articles':articles,
            'push_ids': [a['id'] for a in picks]}


def publish(path, now, fetch=collect):
    path.mkdir(exist_ok=True,parents=True)
    day = now.astimezone(JST).date().isoformat()
    dest = path/(day+'.json')
    if dest.exists():
        print('Edition already built:',day)
        return
    history = [json.loads(f.read_text()) for f in sorted(path.glob('????-??-??.json'))]
    rows, count = fetch()
    issue = edition(rows,count,history,now)
    dest.with_suffix('.tmp').write_text(json.dumps(issue,ensure_ascii=False,indent=2)+'\n')
    dest.with_suffix('.tmp').replace(dest)
    print(day, len(issue['articles']), 'articles')


if __name__=='__main__':
    fetch = (lambda: json.loads((ROOT/'.cache/items.json').read_text())) if '--cached' in sys.argv else collect
    publish(ROOT/'issues',datetime.now(UTC),fetch)
