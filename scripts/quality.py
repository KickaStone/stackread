"""Rules shared by selection, generation and the final notification boundary."""
import re
from difflib import SequenceMatcher

COMMUNITY = {'Hacker News', 'V2EX'}
PUSH_LIMIT = 3
MIN_EXCERPT = 55
MAX_SUMMARY = 90
PROMOTION = re.compile(
    r'\b(?:sponsored|advertorial|paid promotion|advertisement)\b|'
    r'[\[【(（]\s*(?:推广|广告|自荐|软广|商业合作|ad|promo)\s*[\]】)）]|'
    r'^(?:推广|广告|自荐|软广|ad|promo)\s*[:：丨|]', re.I)
CHINESE = re.compile('[一-鿿]')


def clean_excerpt(item):
    text = ' '.join(item['excerpt'].split())
    title = item['original']
    if text.lower().startswith(title.lower()):
        text = text[len(title):].lstrip(' -—:：')
    text = re.split(r'\s+Tags:\s+', text, maxsplit=1, flags=re.I)[0]
    # Some research feeds start with a long PDF download / access preamble.
    section = re.search(r'\bExecutive summary\b\s*(?:Overview\b)?', text, re.I)
    if section and len(text[section.end():].strip()) >= MIN_EXCERPT:
        text = text[section.end():].strip()
    text = re.sub(r'https?://\S+', '', text)
    text = re.sub(r'\s*(?:\d*\s*comments?|read more|continue reading|查看评论|阅读全文)[.…\s]*$',
                  '', text, flags=re.I)
    return ' '.join(text.replace('<|', '').split())[:1200]


def repeated(title, summary):
    def key(text):
        return re.sub(r'[\W_]+', '', text.lower())
    return SequenceMatcher(None, key(title), key(summary)).ratio() >= .85


def field_error(value, field, source):
    """Validate the fields independently. Never log untrusted model responses."""
    if not isinstance(value, str) or not CHINESE.search(value):
        return 'missing_chinese'
    if not (4 <= len(value) <= 60 if field == 'title' else 16 <= len(value) <= MAX_SUMMARY):
        return 'length'
    if re.search(r'https?[:/]|www\.|[<>@\x00-\x1f]|(.)\1{5}', value, re.I) or PROMOTION.search(value):
        return 'unsafe'
    if field == 'summary' and re.search(r'[?？]|阅读线索|暂无摘要|请查看原文|原文未提供', value):
        return 'placeholder'
    # Exact numeric tokens: 9 is not supported by 90, nor 50% by 50.
    pattern = r'\d+(?:\.\d+)*%?'
    if set(re.findall(pattern, value)) - set(re.findall(pattern, source)):
        return 'number'
    # Preserve English names and acronyms. Allow simple plurals and common abbreviations.
    words = set(re.findall('[a-z]+', source.lower()))
    if 'pull request' in source.lower():
        words.add('pr')
    for word in re.findall('[a-z]{2,}', value.lower()):
        if word not in words and word+'s' not in words:
            return 'name'
    if '代理' in value and re.search(r'\bagents?\b', source, re.I):
        return 'agent_translation'
    return None


def pushable(item):
    """Also applied to older, edited and manually retried archives."""
    return (item['source'] not in COMMUNITY and not PROMOTION.search(item['original'])
            and item.get('mode') in ('AI 导读', '编辑选读')
            and CHINESE.search(item['title']) and len(item['title']) <= 100
            and CHINESE.search(item['summary']) and 16 <= len(item['summary']) <= MAX_SUMMARY
            and not re.search('[?？]', item['summary'])
            and not repeated(item['title'], item['summary']))


def shortlist(issue):
    # Legacy archives lack push_ids. An explicit empty list always means no push.
    allowed = issue.get('push_ids')
    selected, sources = [], set()
    for item in issue['articles']:
        if allowed is not None and item['id'] not in allowed:
            continue
        if item['source'] in sources or not pushable(item):
            continue
        selected.append(item)
        sources.add(item['source'])
        if len(selected) == PUSH_LIMIT:
            break
    return selected
