import feedparser
import requests
import os
import smtplib
from email.mime.text import MIMEText
from datetime import datetime, timedelta, timezone

GMAIL_ADDRESS = os.environ['GMAIL_ADDRESS']
GMAIL_APP_PASSWORD = os.environ['GMAIL_APP_PASSWORD']

JST = timezone(timedelta(hours=9))

TRUSTED_SOURCES = [
    '日本経済新聞', 'NHK', '朝日新聞', '毎日新聞', '読売新聞', '産経新聞',
    '東洋経済', 'ダイヤモンド', '楽待', '健美家', 'SUUMO', 'ライフル',
    'Reuters', '共同通信', '時事通信', 'Bloomberg', 'Yahoo!ニュース',
    'マネーポスト', 'プレジデント', 'AERA',
]

RSS_QUERIES = [
    'マンション 価格 高騰',
    'マンション 値上がり エリア',
    'マンション 高単価 成約',
    '不動産 マンション 相場 上昇',
    'マンション 供給 希少',
    'マンション 再開発 値上がり',
]

def fetch_news():
    articles = []
    seen_titles = set()
    cutoff = datetime.now(JST) - timedelta(hours=24)

    for query in RSS_QUERIES:
        url = f'https://news.google.com/rss/search?q={requests.utils.quote(query)}&hl=ja&gl=JP&ceid=JP:ja'
        feed = feedparser.parse(url)

        for entry in feed.entries:
            title = entry.get('title', '').strip()
            link = entry.get('link', '')
            source = entry.get('source', {}).get('title', '')
            published = entry.get('published_parsed')

            if not title or title in seen_titles:
                continue

            if published:
                pub_dt = datetime(*published[:6], tzinfo=timezone.utc).astimezone(JST)
                if pub_dt < cutoff:
                    continue

            is_trusted = any(s in source for s in TRUSTED_SOURCES)
            seen_titles.add(title)
            articles.append({
                'title': title,
                'link': link,
                'source': source,
                'trusted': is_trusted,
            })

    return articles

def build_body(articles):
    trusted = [a for a in articles if a['trusted']]
    others = [a for a in articles if not a['trusted']][:3]
    display = (trusted[:8] + others) if trusted else others

    lines = []
    if not display:
        return '本日は該当ニュースがありませんでした。'

    for i, a in enumerate(display, 1):
        badge = '✅' if a['trusted'] else '⚠️'
        src = f"[{a['source']}] " if a['source'] else ''
        lines.append(f"{badge} {i}. {src}{a['title']}")
        lines.append(f"   {a['link']}")
        lines.append('')

    lines.append('✅=大手メディア  ⚠️=要確認')
    return '\n'.join(lines)

def send_gmail(body):
    date_str = datetime.now(JST).strftime('%m/%d')
    msg = MIMEText(body, 'plain', 'utf-8')
    msg['Subject'] = f'🏢 {date_str} マンションニュース朝刊'
    msg['From'] = GMAIL_ADDRESS
    msg['To'] = GMAIL_ADDRESS

    with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
        smtp.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
        smtp.send_message(msg)
    print('メール送信完了')

def main():
    articles = fetch_news()
    body = build_body(articles)
    send_gmail(body)
    print(f'完了: {len(articles)}件収集')

if __name__ == '__main__':
    main()
