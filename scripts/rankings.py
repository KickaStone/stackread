"""Refresh rankings.json from Arena's official leaderboard dataset (CC BY 4.0).

https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset
A board that cannot be read or checked keeps its last published copy.
"""
import json
import math
import re
import time
from datetime import date, timedelta
from http.client import HTTPException
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from collect import ROOT

API = 'https://datasets-server.huggingface.co/filter?'
DATASET = 'lmarena-ai/leaderboard-dataset'
TOP = 25
# slug, dataset config, category, column prefix for score and interval, sample-size column
BOARDS = [
    ('agent', 'agent_capability', 'overall', ('index_score', 'index_score_ci_lower', 'index_score_ci_upper'), 'session_count'),
    ('webdev', 'webdev', 'overall', ('rating', 'rating_lower', 'rating_upper'), 'vote_count'),
    ('text', 'text', 'overall', ('rating', 'rating_lower', 'rating_upper'), 'vote_count'),
    ('chinese', 'text', 'chinese', ('rating', 'rating_lower', 'rating_upper'), 'vote_count'),
]


def query(config, split, where, order, length=100):
    # The endpoint accepts simple comparisons only: no IN, no parentheses.
    url = API + urlencode(dict(dataset=DATASET, config=config, split=split, where=where, orderby=order, length=length))
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers={'User-Agent': 'feed-reader/1.0'}), timeout=30) as r:
                return [x['row'] for x in json.loads(r.read(4_000_000))['rows']]
        except (OSError, HTTPException, ValueError, KeyError):
            if attempt == 2:
                raise
            time.sleep(4 * (attempt + 1))


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError('Expected a number')
    return value


def label(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 100 or not value.isprintable():
        raise ValueError('Unexpected label')
    return value.strip()


def published(rows):
    dates = {str(r['leaderboard_publish_date'])[:10] for r in rows}
    if len(dates) != 1:
        raise ValueError('Expected one publication date')
    return date.fromisoformat(dates.pop()).isoformat()


def board(slug, config, category, scores, sample, fetch=query):
    where = f"\"category\"='{category}'"
    rows = fetch(config, 'latest', where, '"rank"')[:TOP]
    if len(rows) < 10:
        raise ValueError('Too few models')
    day = published(rows)
    out = []
    for r in rows:
        score, low, high = (round(number(r[c]), 1) for c in scores)
        if not low <= score <= high:
            raise ValueError('Score outside its interval')
        # "Claude Opus 5.6 (High)" names a model and a reasoning effort.
        name = re.fullmatch(r'(.+?)(?: \(([^()]{1,20})\))?', label(r['model_name']))
        out.append(dict(rank=int(number(r['rank'])), model=name[1], effort=name[2] or '', org=label(r['organization']),
                        open=label(r['license']).lower() != 'proprietary', score=score, low=low, high=high,
                        sample=int(number(r[sample])), cost=None, previous=None))
    if [r['rank'] for r in out] != sorted(r['rank'] for r in out) or out[0]['rank'] != 1:
        raise ValueError('Unexpected order')
    names = [r['model_name'] for r in rows]

    # Compare with the last board published at least a week earlier.
    cutoff = (date.fromisoformat(day) - timedelta(days=7)).isoformat()
    compared = None
    last = fetch(config, 'full', f"{where} AND \"leaderboard_publish_date\"<='{cutoff}'", '"leaderboard_publish_date" DESC', 1)
    if last:
        compared = published(last)
        then = fetch(config, 'full', f"{where} AND \"leaderboard_publish_date\"='{compared}'", '"rank"')
        before = {r['model_name']: int(number(r['rank'])) for r in then}
        for name, row in zip(names, out):
            row['previous'] = before.get(name)

    if slug == 'agent':
        costs = {r['model_name']: r['cost_per_task_p50'] for r in fetch('agent', 'latest', where, '"rank"')}
        for name, row in zip(names, out):
            if costs.get(name) is not None:
                row['cost'] = round(number(costs[name]), 4)
    return dict(slug=slug, date=day, compared=compared, rows=out)


def refresh(path=ROOT/'rankings.json', fetch=query):
    old = {b['slug']: b for b in json.loads(path.read_text())} if path.exists() else {}
    boards = []
    for spec in BOARDS:
        slug = spec[0]
        try:
            new = board(*spec, fetch=fetch)
            if slug in old and new['date'] < old[slug]['date']:
                raise ValueError('Older than the published copy')
            boards.append(new)
            print('Ranking', slug, new['date'], 'compared with', new['compared'])
        except (OSError, HTTPException, ValueError, KeyError, TypeError) as e:
            print(f'::warning::Ranking {slug} not refreshed ({type(e).__name__}: {e}). Keeping the last copy.')
            if slug in old:
                boards.append(old[slug])
    if not boards:
        raise RuntimeError('No ranking available')
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(boards, ensure_ascii=False, indent=1)+'\n')
    temp.replace(path)


if __name__ == '__main__':
    refresh()
