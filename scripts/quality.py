"""Rules shared by selection, generation and the final notification boundary."""
import re
from difflib import SequenceMatcher

# Stock questions from early editions. Kept only to reject them as summaries.
QUESTIONS = [
    '作者用什么证据判断工作流有改进？注意区分实际测量和经验判断。',
    '这个案例有哪些环境约束？哪些做法可以在自己的仓库里复现？',
    '先核对支持的版本、权限和使用前提，再判断是否值得试用。',
    '关注评估对象、基线与样本范围，看看结论能否迁移到自己的任务。'
]

COMMUNITY = {'Hacker News', 'V2EX'}
PUSH_LIMIT = 3
MIN_EXCERPT = 55
MAX_SUMMARY = 90
PROMOTION = re.compile(
    r'\b(?:sponsored|advertorial|paid promotion|advertisement)\b|'
    r'[\[［【(（]\s*(?:推广|广告|自荐|软广|商业合作|ad|promo)\s*[\]］】)）]|'
    r'^(?:推广|广告|自荐|软广|ad|promo)\s*[:：丨|]', re.IGNORECASE)
CHINESE = re.compile('[一-鿿]')
PLACEHOLDER = re.compile(
    r'[?？]|阅读线索|暂无摘要|请查看原文|原文未提供|(?:材料|摘要|文中).{0,40}未(?:说明|提及|给出|提供)具体')


def promoted(item):
    return (PROMOTION.search(item['original']) or PROMOTION.search(item['excerpt'][:120])
            or (item['source'] in COMMUNITY and re.search(
                r'欢迎.{0,6}试用|邀请码|优惠码|注册即送|限时免费', item['excerpt'])))


def clean_excerpt(item):
    text = ' '.join(item['excerpt'].split())
    text = re.sub(r'^[A-Za-z]{3,9} \d{1,2}, \d{4}\s+[—–-]\s+', '', text)
    title = item['original']
    # Whole words only: the title 'Agent' must not cut 'Agents are' down to 's are'.
    if text.lower().startswith(title.lower()) and not re.match(r'(?a)\w\w', text[max(0, len(title)-1):]):
        text = text[len(title):].lstrip(' -—:：')
    text = re.split(r'\s+Tags:\s+', text, maxsplit=1, flags=re.IGNORECASE)[0]
    # Some research feeds start with a long PDF download / access preamble.
    section = re.search(r'\bExecutive summary\b\s*(?:Overview\b)?', text, re.IGNORECASE)
    if section and len(text[section.end():].strip()) >= MIN_EXCERPT:
        text = text[section.end():].strip()
    # HTML text nodes often leave spaces before punctuation around links.
    text = re.sub(r'\s+([,.;:!?，。；！？])', r'\1', text)
    text = re.sub(r'https?://\S+', '', text)
    text = re.sub(r'\s*(?:\d*\s*comments?|read more|continue reading|查看评论|阅读全文)[.…\s]*$',
                  '', text, flags=re.IGNORECASE)
    # A single teaser asking what an article covers cannot support a factual summary.
    if len(text) < 100 and re.fullmatch(r'(?:how|why|what|can|does)\s+[^.?!]+[.?]?', text, re.IGNORECASE):
        return ''
    return ' '.join(text.replace('<|', '').split())[:1200]


def repeated(title, summary):
    def key(text):
        return re.sub(r'[\W_]+', '', text.lower())
    return SequenceMatcher(None, key(title), key(summary)).ratio() >= .85


def field_error(value, field, source):
    """Validate the fields independently. Never log untrusted model responses."""
    if not isinstance(value, str) or len(CHINESE.findall(value)) < (2 if field == 'title' else 6):
        return 'missing_chinese'
    low, high = (4, 60) if field == 'title' else (16, MAX_SUMMARY)
    if not low <= len(value) <= high:
        return 'length'
    if re.search(r'https?[:/]|www\.|[<>@\x00-\x1f]|(.)\1{5}', value, re.IGNORECASE) or PROMOTION.search(value):
        return 'unsafe'
    if field == 'summary' and (value in QUESTIONS or PLACEHOLDER.search(value)):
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
    if '代理' in value and re.search(r'\bagents?\b', source, re.IGNORECASE):
        return 'agent_translation'
    return None


def pushable(item):
    """Also applied to older, edited and manually retried archives."""
    return (item['source'] not in COMMUNITY and not PROMOTION.search(item['original'])
            and item.get('mode') in ('AI 导读', '编辑选读')
            and len(CHINESE.findall(item['title'])) >= 2 and len(item['title']) <= 100
            and len(CHINESE.findall(item['summary'])) >= 6 and 16 <= len(item['summary']) <= MAX_SUMMARY
            and item['summary'] not in QUESTIONS and not PLACEHOLDER.search(item['summary'])
            and not any(PROMOTION.search(item[k]) for k in ('title', 'summary'))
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
