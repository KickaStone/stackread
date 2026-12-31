"""Read only the configured feeds. Never fetch links found in a feed."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, urlunsplit, parse_qsl, urlencode
from urllib.request import Request, urlopen
import hashlib
import json
import re
import time
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JST = timezone(timedelta(hours=9))
UTC = timezone.utc


def feeds():
    doc = ET.parse(ROOT / 'stackread.opml')
    sources = {x.get('text'): x.get('xmlUrl') for x in doc.findall('.//outline')}
    sources['OpenAI News'] = 'https://openai.com/news/rss.xml'
    sources['BAIR Blog'] = 'https://bair.berkeley.edu/blog/feed.xml'
    for repo in ['openai/codex', 'anthropics/claude-code', 'obra/superpowers', 'github/spec-kit']:
        sources[repo] = f'https://github.com/{repo}/releases.atom'
    return sources


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def plain(value):
    p = Text()
    # The parser holds back text after a late '&' until it sees a space. close() would
    # release it too, but would also print a tag cut off by the limit as text.
    p.feed(value[:12000] + ' ')
    return ' '.join(' '.join(p.parts).split())


def canonical(link):
    u = urlsplit(link.strip())
    if u.scheme not in ('http', 'https') or not u.hostname or u.username or '\\' in link:
        raise ValueError('unsafe link')
    # Browsers refuse these hosts. Reading port also raises ValueError when it is invalid.
    if u.port == 0 or re.search(r'[\s\x00-\x1f\x7f%<>^|]', u.hostname) or (
            re.fullmatch(r'[\d.]+', u.hostname) and not re.fullmatch(r'(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)(?:\.|$)){4}', u.hostname)):
        raise ValueError('invalid host')
    q = [(k, v) for k, v in parse_qsl(u.query, keep_blank_values=True)
         if not k.lower().startswith('utm_') and k not in ('fbclid', 'gclid')]
    # Dropping '#part' can expose a trailing space, which site.verify would then reject.
    return urlunsplit((u.scheme, u.netloc.lower(), u.path or '/', urlencode(q), '')).strip()


def timestamp(s):
    try:
        d = datetime.fromisoformat(s.strip().replace('Z', '+00:00'))
    except ValueError:
        d = parsedate_to_datetime(s)
    return (d if d.tzinfo else d.replace(tzinfo=UTC)).astimezone(UTC)


def parse(raw, base, source):
    if len(raw) > 8_000_000 or b'<!DOCTYPE' in raw.upper() or b'\x00' in raw:
        raise ValueError('unsupported XML')
    doc = ET.fromstring(raw)
    if doc.tag.split('}')[-1] not in ('rss', 'feed', 'RDF'):
        raise ValueError('unexpected document')
    out = []
    for item in (doc.findall('.//{*}entry') + doc.findall('.//{*}item'))[:150]:
        def field(*names):
            for name in names:
                value = item.findtext('{*}' + name)
                if value and value.strip():
                    return value.strip()
            return ''
        try:
            d = timestamp(field('published', 'pubDate', 'date', 'updated'))
            link = next((a.get('href') or a.text for a in item.findall('{*}link')
                         if a.get('rel','alternate') == 'alternate'), None)
            title = field('title')
            # Atom marks titles that contain escaped HTML. Other titles are plain text.
            if next((t.get('type') for t in item.findall('{*}title') if (t.text or '').strip()), '') == 'html':
                title = plain(title)
            if not link or not title:
                continue
            url = canonical(urljoin(base, link))
            title = ' '.join(title.split())[:210]
            excerpt = plain(field('summary', 'description', 'content', 'encoded'))[:1600]
            out.append(dict(source=source, original=title, url=url, published=d.isoformat(),
                            excerpt=excerpt, id='r'+hashlib.sha256(url.encode()).hexdigest()[:20]))
        except (ValueError, TypeError, OverflowError):
            continue
    return out


def fetch(pair):
    source, url = pair
    for attempt in range(2):
        try:
            req = Request(url, headers={'User-Agent':'StackRead/1.0 (+https://github.com/KickaStone/stackread)'})
            with urlopen(req, timeout=15) as r:
                items = parse(r.read(8_000_001), r.url, source)
            if not items:
                raise ValueError('no dated entries')
            return source, items
        except Exception as exc:
            if attempt:
                print('Feed unavailable:', source, getattr(exc, 'code', type(exc).__name__))
            else:
                time.sleep(1)
    return source, []


def collect():
    sources = feeds()
    with ThreadPoolExecutor(6) as pool:
        data = dict(pool.map(fetch, sources.items()))
    active = [k for k, v in data.items() if v]
    print(f'{len(active)}/{len(data)} feeds available')
    if 2 * len(active) < len(data):
        raise RuntimeError('Too few sources available. Keeping existing publication.')
    return [a for items in data.values() for a in items], len(active)


if __name__ == '__main__':
    rows, count = collect()
    (ROOT / '.cache').mkdir(exist_ok=True)
    (ROOT / '.cache/items.json').write_text(json.dumps([rows,count],ensure_ascii=False))
    for name in feeds():
        dates = [x['published'] for x in rows if x['source']==name]
        print(name,max(dates,default='-')[:16])
