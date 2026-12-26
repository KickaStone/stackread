"""Build a self-contained site, stable dated links and an RSS 2.0 digest."""
import json
import re
import xml.etree.ElementTree as ET
from datetime import date, datetime
from email.utils import format_datetime
from html import escape

from collect import JST, ROOT, UTC, canonical, collect, timestamp
from daily import TOPICS, edition
from notify import message


def read(name):
    return (ROOT/name).read_text()


def verify(issues):
    for issue in issues:
        if not re.fullmatch(r'\d{4}-\d\d-\d\d', issue['date']):
            raise ValueError('Invalid issue date')
        for a in issue['articles']:
            if not re.fullmatch('r[0-9a-f]{20}',a['id']) or a['topic'] not in range(len(TOPICS)):
                raise ValueError('Invalid article')
            if canonical(a['url']) != a['url']:
                raise ValueError('Invalid link')


def edition_data(issues):
    # Only the local template is trusted. Escape text for its HTML sinks, then
    # serialize payload as a JS literal with no literal script delimiter.
    public = []
    for issue in issues:
        items = [{k:escape(v,quote=True) if isinstance(v,str) else v for k,v in a.items()}
                 for a in issue['articles']]
        public.append(dict(date=issue['date'],articles=items))
    data = json.dumps(public,ensure_ascii=False).replace('<',r'\u003c')
    return 'const editions='+data+';\nconst topics='+json.dumps(TOPICS)+';'


def render(issues):
    # The daily layout is independent of the fixed sample built by build.mjs.
    script = '\n'.join([read('sources.js'), edition_data(issues), read('daily-ui.js'),
                        read('feed-ui.js'), read('app.js')])
    return (read('daily.html')
            .replace('/*STYLE*/', read('feed.css'))
            .replace('/*SCRIPT*/', script))


def rss_article(a):
    byline = escape(a['source'])
    if a.get('backfill'):
        byline += ' · 近期补读 · ' + escape(a['date'])
    if a.get('mode') in ('仅标题', '社区自述'):
        byline += ' · ' + a['mode']
    summary = '<br>'+escape(a['summary']) if a['summary'] else ''
    return '<p><a href="'+escape(a['url'])+'">'+escape(a['title'])+'</a> · '+byline+summary+'</p>'


def rss(issues, base):
    root=ET.Element('rss',version='2.0')
    channel=ET.SubElement(root,'channel')
    def add(el,key,text):
        ET.SubElement(el,key).text=text
    add(channel,'title','栈读 · AI 工程简报')
    add(channel,'link',base)
    add(channel,'description','每日精选 AI 工程、工具与项目实践')
    add(channel,'language','zh-CN')
    add(channel,'lastBuildDate',format_datetime(timestamp(issues[0]['created']),usegmt=True))
    for issue in issues[:30]:
        if not issue['articles']:
            continue
        item=ET.SubElement(channel,'item')
        url = base+'?date='+issue['date']
        add(item,'title',issue['date']+' · '+issue['articles'][0]['title'])
        add(item,'link',url)
        add(item,'guid',url)
        add(item,'pubDate',format_datetime(timestamp(issue['created']),usegmt=True))
        body = ''.join(rss_article(a) for a in issue['articles'])
        add(item,'description',body)
    ET.indent(root)
    return ET.tostring(root,encoding='utf-8',xml_declaration=True)


def build(base, out=ROOT/'dist', *, issues_dir=ROOT/'issues'):
    issues = [json.loads(f.read_text()) for f in sorted(issues_dir.glob('????-??-??.json'),reverse=True)]
    render_files(issues, base, out)


def render_files(issues, base, out):
    if not issues:
        raise RuntimeError('No editions')
    verify(issues)
    out.mkdir(exist_ok=True, parents=True)
    (out/'index.html').write_text(render(issues))
    (out/'feed.xml').write_bytes(rss(issues,base.rstrip('/')+'/'))
    (out/'latest.json').write_text(json.dumps(issues[0],ensure_ascii=False))
    (out/'stackread.opml').write_text(read('stackread.opml'))
    print('Built',issues[0]['date'],'and',len(issues)-1,'back issues')


def preview(base, day, fetch=collect, *, archive=ROOT/'issues', out=ROOT/'.cache/preview'):
    """Run the real selector with prior issues, without touching publication or delivery."""
    now = datetime.now(UTC)
    original = None
    if day:
        day = date.fromisoformat(day).isoformat()
        original = json.loads((archive/(day+'.json')).read_text())
        now = timestamp(original['created'])
    else:
        day = now.astimezone(JST).date().isoformat()
    history = [json.loads(p.read_text()) for p in sorted(archive.glob('????-??-??.json')) if p.stem < day]
    rows, count = fetch()
    if day != now.astimezone(JST).date().isoformat():
        raise ValueError('Unexpected archive date')
    print('Preview cutoff:', now.isoformat())
    if original:
        found = {a['id'] for a in rows if timestamp(a['published']) <= now}
        archived = {a['id'] for a in original['articles']}
        print('Archived links still in feeds:', len(found & archived), 'of', len(archived))
    issue = edition(rows, count, history, now)
    render_files([issue, *reversed(history)], base, out)
    (out/'telegram.txt').write_text((message(issue, base) or 'No eligible articles. Telegram skipped.')+'\n')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('base', nargs='?', default='https://kickastone.github.io/stackread/')
    parser.add_argument('--preview', nargs='?', const='', metavar='YYYY-MM-DD')
    parser.add_argument('--cached', action='store_true')
    args = parser.parse_args()
    if args.preview is None:
        build(args.base)
    else:
        fetch = (lambda: json.loads((ROOT/'.cache/items.json').read_text())) if args.cached else collect
        preview(args.base.rstrip('/')+'/', args.preview, fetch)
