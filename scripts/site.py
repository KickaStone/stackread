"""Build a self-contained site, stable dated links and an RSS 2.0 digest."""
from email.utils import format_datetime
from html import escape
import json
import re
import sys
import xml.etree.ElementTree as ET
from collect import ROOT, canonical, timestamp
from daily import TOPICS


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


def render(issues):
    # Only the local template is trusted. Escape text for its HTML sinks, then
    # serialize payload as a JS literal with no literal script delimiter.
    public = []
    for issue in issues:
        items = [{k:escape(v,quote=True) if isinstance(v,str) else v for k,v in a.items()}
                 for a in issue['articles']]
        public.append(dict(date=issue['date'],articles=items))
    data = json.dumps(public,ensure_ascii=False).replace('<',r'\u003c')
    script = 'const editions='+data+';\nconst topics='+json.dumps(TOPICS)+';\n'+read('daily-ui.js')
    html = read('template.html').replace('/*STYLE*/',read('style.css')).replace('<!--COVER-->',read('cover.svg'))
    html = html.replace('</head>','<link rel="alternate" type="application/rss+xml" title="栈读" href="feed.xml"></head>')
    html = html.replace('VOL. 01 <b>/</b> 精选样刊','每日更新 <b>/</b> <a href="feed.xml">订阅 RSS ↗</a>')
    html = html.replace('2026 年 12 月 23 日','<select id="edition" aria-label="选择简报日期"></select>')
    html = html.replace('约 7 分钟','<span id="duration"></span>')
    html = html.replace('专题样刊','AI 导读依据订阅摘要生成，请以原文为准')
    return html.replace('/*SCRIPT*/','\n'.join([read('sources.js'),script,read('app.js')]))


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
        body = ''.join('<p><a href="'+escape(a['url'])+'">'+escape(a['title'])+'</a> · '+
                       escape(a['source'])+'<br>'+escape(a['summary'])+'</p>' for a in issue['articles'])
        add(item,'description',body)
    ET.indent(root)
    return ET.tostring(root,encoding='utf-8',xml_declaration=True)


def build(base, out=ROOT/'dist'):
    issues = [json.loads(f.read_text()) for f in sorted((ROOT/'issues').glob('????-??-??.json'),reverse=True)]
    if not issues:
        raise RuntimeError('No editions')
    verify(issues)
    out.mkdir(exist_ok=True)
    (out/'index.html').write_text(render(issues))
    (out/'feed.xml').write_bytes(rss(issues,base.rstrip('/')+'/'))
    (out/'latest.json').write_text(json.dumps(issues[0],ensure_ascii=False))
    (out/'stackread.opml').write_text(read('stackread.opml'))
    print('Built',issues[0]['date'],'and',len(issues)-1,'back issues')


if __name__=='__main__':
    build(sys.argv[1] if len(sys.argv)>1 else 'https://kickastone.github.io/stackread/')
