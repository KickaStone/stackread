"""Find the intended chat by matching a random phrase. No writes or web logs."""
from getpass import getpass
import json
import re
import secrets
from urllib.request import Request, build_opener
from notify import NoRedirect


def find(updates, phrase):
    for entry in updates:
        message = entry.get('message') or entry.get('channel_post') or {}
        if message.get('text') == phrase and 'id' in message.get('chat', {}):
            return message['chat']['id']


def main():
    token = getpass('在本机输入 Bot Token（不回显，不保存） ').strip()
    if not re.fullmatch(r'\d+:[\w-]+',token):
        raise SystemExit('Token 格式不正确。')
    phrase = '/stackread_'+secrets.token_hex(5)
    print('请打开目标 Telegram 对话，确认机器人已加入，再发送下面这一行。')
    print(phrase)
    input('发完后按回车查询 ')
    req = Request('https://api.telegram.org/bot'+token+'/getUpdates',data=b'timeout=10')
    try:
        with build_opener(NoRedirect()).open(req,timeout=18) as r:
            result = json.load(r)
    except Exception:
        raise SystemExit('无法查询。请检查网络、Token 和机器人是否已接入 Webhook。') from None
    chat = find(result.get('result',[]),phrase)
    if chat is None:
        raise SystemExit('未匹配到这条消息。确认命令已发到正确的机器人，且无其他程序消费更新。')
    print('请将以下数字单独保存到 GitHub Actions 的 TELEGRAM_CHAT_ID 密钥。')
    print(chat)


if __name__=='__main__':
    main()
