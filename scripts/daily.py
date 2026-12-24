"""Generate at most one dated edition per Tokyo day."""
from collections import Counter
from datetime import datetime, timedelta
from difflib import SequenceMatcher
import json
import re
import sys
from collect import ROOT, JST, UTC, collect, timestamp, feeds
from summarize import summarize

TOPICS = ['工程方法', '项目实战', 'Skills 与工具', '研究观察']
KEYWORDS = [
    r'\b(agent(s|ic)?|harness|workflow|prompt|context|evals?|testing|coding|traces?|debugging)\b|智能体|编程|评测',
    r'\b(building|built|production|case study|lessons|experience|rust|golang|sandbox(es)?|how we|shipped)\b|实战|复盘',
    r'\b(skills?|mcp|cli|codex|claude code|sdk|copilot|tools?)\b|开源|插件',
    r'\b(llms?|openai|artificial intelligence|ai|transformers?|inference|gpt|qwen|claude|gemini|deepseek|benchmarks?|machine learning)\b|大模型|人工智能',
]
QUESTIONS = [
    '作者用什么证据判断工作流有改进？注意区分实际测量和经验判断。',
    '这个案例有哪些环境约束？哪些做法可以在自己的仓库里复现？',
    '先核对支持的版本、权限和使用前提，再判断是否值得试用。',
    '关注评估对象、基线与样本范围，看看结论能否迁移到自己的任务。'
]
PRACTICE = [
    '挑一项重复工作，记录调整前后的耗时、人工干预次数和测试结果。',
    '在独立分支复现最小案例，记录成功条件和第一个失败点。',
    '选一个不含敏感数据的示例项目，比较引入工具前后的操作步骤。',
    '用一个自己熟悉的任务作对照，先定验收标准，再比较效果。'
]


def rank(a, now):
    title = a['original']
    if re.search(r'(?i)(?:\b(?:alpha|beta|rc|nightly|sponsored|funding|webinar|hiring)\b|融资|招聘|抽奖)', title):
        return None
    release = '/' in a['source']
    if release and len(a['excerpt'])<60:
        return None
    age = (now - timestamp(a['published'])).total_seconds()/3600
    if age < 0:
        return None
    text = title + ' ' + a['excerpt'][:380]
    if a['source'] in ('V2EX','Hacker News') and not re.search(
            r'\b(ai|agent(s|ic)?|claude|llms?|codex|openai|mcp|gpt|gemini|deepseek|qwen)\b|大模型|智能体',title,re.I):
        return None
    hits = [len(set(re.findall(p,text.lower())))+2*bool(re.search(p,title,re.I)) for p in KEYWORDS]
    if not any(hits) and not release:
        return None
    topic = 2 if release else hits.index(max(hits))
    score = min(16,sum(hits)*2) + (6 if topic<3 else 0) + (6 if release else 0)
    score += 4 if len(a['excerpt'])>65 else 0
    if a['source'] in ('V2EX','Hacker News'):
        score -= 13
    if a['source'] in ('Simon Willison','Latent Space','METR'):
        score += 5
    return score - age/5, topic


def select(rows, history, now, limit=8):
    recent = [a for issue in history[-30:] for a in issue['articles']]
    seen = {a['id'] for a in recent}
    titles = [a['original'].lower() for a in recent]
    start = now-timedelta(hours=72)
    if history:
        start = max(now-timedelta(days=7), min(now-timedelta(hours=36),
                    timestamp(history[-1]['created'])-timedelta(hours=3)))
    choices = []
    for a in rows:
        if a['id'] in seen or timestamp(a['published']) < start:
            continue
        result = rank(a,now)
        if result:
            score, topic = result
            choices.append((score,dict(a,topic=topic)))
    counts, selected = Counter(), []
    for score,a in sorted(choices,key=lambda x:-x[0]):
        source = a['source']
        title = a['original'].lower()
        if counts[source] >= (1 if '/' in source or source in ('Hacker News','V2EX') else 2) or a['id'] in seen:
            continue
        if any(SequenceMatcher(None,title,t).ratio()>.89 for t in titles):
            continue
        counts[source]+=1
        titles.append(title)
        seen.add(a['id'])
        selected.append(a)
        if len(selected)>=limit:
            break
    return selected


def edition(rows, count, history, now):
    items = select(rows,history,now)
    translations = summarize(items)
    for a,zh in zip(items,translations,strict=True):
        t = a['topic']
        a['date'] = timestamp(a['published']).astimezone(JST).strftime('%Y.%m.%d')
        a['title'] = zh['title'] if zh else a['original']
        if '/' in a['source'] and a['source'].split('/')[-1].lower() not in a['title'].lower():
            a['title'] = a['source'].split('/')[-1] + ' · ' + a['title']
        a['summary'] = zh['summary'] if zh and zh.get('summary') else QUESTIONS[t]
        a['mode'] = 'AI 导读' if zh and zh.get('summary') else '阅读线索'
        a['note'] = QUESTIONS[t] if a['mode']=='AI 导读' else '本条保留原始标题，请查看来源以核实具体信息。'
        a['tryIt'] = PRACTICE[t]
        del a['excerpt']
    return {'date': now.astimezone(JST).date().isoformat(), 'created':now.isoformat(),
            'active':count,'total':len(feeds()),'articles':items}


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
