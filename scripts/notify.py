"""Verify the public issue, then deliver one Telegram message per edition."""
import json
import os
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen

from collect import ROOT
from quality import shortlist


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None


def issue_url(base, day):
    return base+'issues/'+day+'/'


def message(issue, base):
    items=shortlist(issue)
    if not items:
        return ''
    lines=['栈读 · AI 工程简报',issue['date']+'  /  '+str(len(items))+' 篇选读']
    for i,item in enumerate(items,1):
        label = '近期补读 · ' if item.get('backfill') else ''
        lines.extend(['', f"{i}. {item['title']}", item['summary'],
                      f"{label}{item['source']} · {item['date']}"])
    lines.extend(['','完整简报  '+issue_url(base,issue['date'])])
    return '\n'.join(lines)


def verify_live(issue, base):
    day=issue['date']
    for attempt in range(20):
        try:
            def read(path):
                with urlopen(base+path+'?verify='+str(time.time_ns()),timeout=10) as r:
                    return r.read(16_000_000)
            if json.loads(read('latest.json'))!=issue:
                raise ValueError('Unexpected live version')
            if day.encode() not in read('index.html'):
                raise ValueError('Outdated site')
            feed=ET.fromstring(read('feed.xml'))
            if issue['articles'] and feed.findtext('channel/item/link')!=issue_url(base,day):
                raise ValueError('Outdated feed')
            print('Verified public site, JSON and RSS for',day)
            return
        except (OSError,HTTPException,ValueError,ET.ParseError):
            if attempt<19:
                time.sleep(6)
    raise RuntimeError('Pages has not served the expected edition. Telegram skipped.')


def commit(state):
    rel=str(state.relative_to(ROOT))
    for args in [['add','--',rel],['commit','-m','Record Telegram delivery state '+state.stem,'--',rel],
                 ['push','origin','HEAD:main']]:
        subprocess.run(['git',*args],cwd=ROOT,check=True)


def send(token, chat, text):
    body=json.dumps({'chat_id':chat,'text':text,'link_preview_options':{'is_disabled':True}}).encode()
    req=Request('https://api.telegram.org/bot'+token+'/sendMessage',data=body,
                headers={'Content-Type':'application/json'})
    try:
        with build_opener(NoRedirect()).open(req,timeout=30) as response:
            return 'sent' if json.load(response).get('ok') is True else 'rejected'
    except HTTPError as e:
        print('Telegram returned HTTP',e.code)
        return 'rejected' if 400<=e.code<500 else 'pending'
    except Exception:
        # Network errors can include a token in the request URL. Never log them.
        return 'pending'


def deliver(issue, base, folder, persist=commit, post=send):
    state=folder/(issue['date']+'.txt')
    if state.exists():
        previous=state.read_text().strip()
        if previous in ('sent','skipped'):
            print('Delivery already resolved:',previous,'duplicate_prevented=1')
            return
        if previous!='rejected':
            raise RuntimeError('Check Telegram before manually resolving pending delivery.')
    folder.mkdir(exist_ok=True,parents=True)
    text=message(issue,base)
    if not text:
        state.write_text('skipped\n')
        persist(state)
        print('No eligible articles. Telegram skipped, messages_sent=0')
        return
    token=os.getenv('TELEGRAM_BOT_TOKEN','').strip()
    chat=os.getenv('TELEGRAM_CHAT_ID','').strip()
    if not token or not chat:
        print('::warning::Telegram disabled. Set both repository secrets, then run Daily again.')
        return
    state.write_text('pending\n')
    persist(state)
    status=post(token,chat,text)
    if status!='pending':
        state.write_text(status+'\n')
        persist(state)
    if status!='sent':
        raise RuntimeError('Telegram '+status+'. See delivery recovery in README.')
    print('Telegram delivery confirmed. messages_sent=1')


if __name__=='__main__':
    issue=json.loads(sorted((ROOT/'issues').glob('????-??-??.json'))[-1].read_text())
    base=sys.argv[1].rstrip('/')+'/'
    if '--preview' in sys.argv:
        print(message(issue,base) or 'No eligible articles. Telegram skipped.')
    else:
        verify_live(issue,base)
        if '--send' in sys.argv:
            deliver(issue,base,ROOT/'delivery')
