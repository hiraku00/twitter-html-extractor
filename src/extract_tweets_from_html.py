"""
保存したHTMLからツイートを抽出し、txt / JSON に保存する。
"""

import glob
import json
import os
import re
import sys
from datetime import datetime

from bs4 import BeautifulSoup

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config
from src.date_utils import JST, TWEET_DATETIME_FORMAT

EMPTY_RESULT_SELECTOR = '[data-testid="emptyState"]'

TWEET_SELECTORS = [
    'article[data-testid="tweet"]',
    'div[data-testid="tweet"]',
    'article',
    'div[role="article"]',
]

def extract_tweet_url(tweet_element):
    """ツイート要素からツイートURLを抽出"""
    # 複数の方法でURLを抽出を試みる

    # 方法1: ツイート内のリンクからstatusを含むURLを探す
    all_links = tweet_element.select('a[href]')
    for link in all_links:
        href = link.get('href', '')
        if href and ('/status/' in href or 'status/' in href):
            # 相対URLの場合は絶対URLに変換
            if href.startswith('/'):
                return f"https://x.com{href}"
            elif href.startswith('https://x.com/') or href.startswith('https://twitter.com/'):
                return href

    # 方法2: time要素の親からリンクを探す（タイムスタンプのリンク）
    time_element = tweet_element.select_one('time')
    if time_element:
        # time要素の親を遡ってリンクを探す
        parent = time_element.parent
        for _ in range(3):  # 3レベルまで遡る
            if parent and parent.name == 'a':
                href = parent.get('href', '')
                if href and ('/status/' in href or 'status/' in href):
                    if href.startswith('/'):
                        return f"https://x.com{href}"
                    elif href.startswith('https://x.com/') or href.startswith('https://twitter.com/'):
                        return href
            parent = parent.parent if parent else None

    # 方法3: ツイート全体からstatusを含む最初のリンクを探す
    for link in all_links:
        href = link.get('href', '')
        if href and 'status' in href:
            if href.startswith('/'):
                return f"https://x.com{href}"
            elif href.startswith('http'):
                return href

    # URLが見つからない場合
    return ""

def _tweet_text(tweet_element):
    """本文を1行に整形し、本文に現れないリンクを末尾に足して返す"""
    text_element = tweet_element.select_one('[data-testid="tweetText"]')
    if text_element is None:
        # 代替方法：テキストを含む要素を探す
        for span in tweet_element.select('span[dir="auto"]'):
            text = re.sub(r'\s+', ' ', span.get_text()).strip()
            if len(text) > 10 and not text.startswith(('@', '#')):
                return text
        return ''

    text = text_element.get_text()
    links = [a.get('href') for a in text_element.select('a[href^="http"]')]
    links += [a.get('href') for a in tweet_element.select('a[href^="https://t.co/"]')]
    extra = []
    for link in links:
        if link and link not in text and link not in extra:
            extra.append(link)
    if extra:
        text = text.strip() + ' ' + ' '.join(extra)
    return re.sub(r'\s+', ' ', text).strip()


def _tweet_datetime(tweet_element):
    """投稿日時をJSTの文字列にする"""
    time_element = tweet_element.select_one('time')
    value = time_element.get('datetime') if time_element else None
    if not value:
        return ''
    try:
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        return value
    return parsed.astimezone(JST).strftime(TWEET_DATETIME_FORMAT)


def is_empty_result(html_content):
    """Xが「検索結果はありません」を表示しているHTMLかどうか"""
    soup = BeautifulSoup(html_content, 'html.parser')
    return (soup.select_one(EMPTY_RESULT_SELECTOR) is not None
            and not any(soup.select_one(selector) for selector in TWEET_SELECTORS))


def parse_tweets(html_content):
    """HTML文字列からツイートデータを抽出する"""
    soup = BeautifulSoup(html_content, 'html.parser')

    tweet_elements = []
    for selector in TWEET_SELECTORS:
        tweet_elements = soup.select(selector)
        if tweet_elements:
            print(f"セレクタ '{selector}' で {len(tweet_elements)} 件のツイート要素を発見")
            break

    if not tweet_elements:
        if soup.select_one(EMPTY_RESULT_SELECTOR):
            return []
        print("ツイート要素が見つかりませんでした。HTMLの最初の1000文字:")
        print(html_content[:1000])
        return []

    tweets = []
    for i, tweet_element in enumerate(tweet_elements, start=1):
        try:
            user_name = tweet_element.select_one('[data-testid="User-Name"] span')
            tweet = {
                'id': i,
                'text': _tweet_text(tweet_element),
                'datetime': _tweet_datetime(tweet_element),
                'quote_url': extract_tweet_url(tweet_element),
                'user_name': user_name.get_text().strip() if user_name else '',
                'raw_html': str(tweet_element)[:500],  # デバッグ用
                'has_show_more': tweet_element.select_one('[data-testid="tweet-text-show-more-link"]') is not None,
            }
        except Exception as e:
            print(f"ツイート {i} の抽出でエラー: {e}")
            continue
        # テキストがあるツイートだけを有効とする
        if tweet['text']:
            tweets.append(tweet)
    return tweets


def extract_tweets_from_html(html_file_path):
    """HTMLファイルからツイートデータを抽出する"""
    with open(html_file_path, 'r', encoding='utf-8') as f:
        return parse_tweets(f.read())


def find_latest_html(input_dir):
    """年月フォルダと直下から、最も新しいHTMLファイルを返す。無ければ None。"""
    paths = (glob.glob(os.path.join(input_dir, '*.html'))
             + glob.glob(os.path.join(input_dir, config.MONTH_DIR_PATTERN, '*.html')))
    return max(paths, key=os.path.getmtime, default=None)


def format_tweet_text(text):
    """ツイートテキストをフォーマット（箇条書き対応）"""
    # 箇条書き（・）を検出して改行を追加
    lines = text.split(' ')
    formatted_lines = []

    for line in lines:
        if line.startswith('・'):
            # 箇条書きの場合は改行を追加
            formatted_lines.append('\n' + line)
        else:
            formatted_lines.append(line)

    return ' '.join(formatted_lines)

def save_tweets_to_files(tweets, base_filename="extracted_tweets", keyword_type=None):
    """ツイートデータをtxtとJSONに保存する"""
    folders = config.get_keyword_folders(keyword_type)
    txt_path = config.dated_path(folders['txt'], base_filename, 'txt')
    json_path = config.dated_path(folders['json'], base_filename, 'json')
    os.makedirs(os.path.dirname(txt_path), exist_ok=True)
    os.makedirs(os.path.dirname(json_path), exist_ok=True)

    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(f"抽出日時: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"抽出ツイート数: {len(tweets)}\n")
        f.write("=" * 50 + "\n")

        for tweet in tweets:
            f.write(f"{tweet['id']}.\n")
            if tweet['user_name']:
                f.write(f"ユーザー名: {tweet['user_name']}\n")
            if tweet['datetime']:
                f.write(f"日時: {tweet['datetime']}\n")
            if tweet['quote_url']:
                f.write(f"ツイートURL: {tweet['quote_url']}\n")
            # 箇条書きをフォーマット
            f.write(f"{format_tweet_text(tweet['text'])}\n")
            f.write("-" * 30 + "\n")

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({
            'extraction_time': datetime.now().isoformat(),
            'tweet_count': len(tweets),
            'tweets': tweets
        }, f, ensure_ascii=False, indent=2)

    print(f"結果を {txt_path} と {json_path} に保存しました。")


def print_tweets(tweets):
    """抽出結果を画面に表示する"""
    print("\n抽出されたツイート:")
    print("=" * 50)
    for tweet in tweets:
        print(f"{tweet['id']}.")
        if tweet['user_name']:
            print(f"ユーザー名: {tweet['user_name']}")
        if tweet['datetime']:
            print(f"日時: {tweet['datetime']}")
        if tweet['quote_url']:
            print(f"ツイートURL: {tweet['quote_url']}")
        if tweet.get('has_show_more'):
            print("さらに表示ボタン: あり")
        if tweet.get('is_complete'):
            print("完全なテキスト: あり")
        print(format_tweet_text(tweet['text']))
        print("-" * 30)


def append_chikirin_results_to_watch_list(tweets, keyword_type):
    """ちきりんセレクトTVの取得結果をdashboardのwatch-list APIへ反映する。"""
    if keyword_type != 'chikirin':
        return

    from src.chikirin_watch_list_api import WatchListApiError, append_chikirin_tweets_to_dashboard

    try:
        result = append_chikirin_tweets_to_dashboard(tweets)
    except WatchListApiError as e:
        print(f"警告: dashboardへの登録に失敗しました: {e}")
        return
    print(
        f"dashboardに {result['created']} 件のちきりんセレクトTVを登録しました"
        f"（スキップ: {result['skipped']}件、エラー: {result['errors']}件）。"
    )


def extract(html_path, keyword_type, positions=None):
    """HTMLからツイートを抽出して保存する。

    positions を渡すと「さらに表示」ツイートの全文を詳細ページから取得する。
    出力ファイル名はHTMLファイル名と同じになる。
    抽出結果のリストを返す。検索結果が0件なら空リスト（ファイルは保存しない）、抽出に失敗したら None。
    """
    print(f"{html_path} からツイートを抽出しています...")
    with open(html_path, 'r', encoding='utf-8') as f:
        html_content = f.read()
    tweets = parse_tweets(html_content)
    if not tweets:
        if is_empty_result(html_content):
            print("検索結果は0件でした。")
            return []
        print("ツイートを抽出できませんでした。")
        return None

    stem = os.path.splitext(os.path.basename(html_path))[0]
    truncated = sum(tweet['has_show_more'] for tweet in tweets)
    if positions:
        try:
            from src.create_twitter_html_all import process_detail_pages
            detail_dir = os.path.join(os.path.dirname(html_path), 'detail')
            complete_texts = process_detail_pages(tweets, positions['extension_button'], detail_dir, stem)
        except Exception as e:
            print(f"詳細ページ処理でエラー: {e}")
            complete_texts = {}
        for tweet in tweets:
            if tweet['quote_url'] in complete_texts:
                tweet['text'] = complete_texts[tweet['quote_url']]
                tweet['is_complete'] = True
    elif truncated:
        print(f"注意: {truncated} 件は本文が省略されています（--detail で詳細ページから全文を取得できます）")

    print(f"\n抽出完了: {len(tweets)} 件のツイートを抽出しました")
    save_tweets_to_files(tweets, stem, keyword_type)
    append_chikirin_results_to_watch_list(tweets, keyword_type)
    print_tweets(tweets)
    return tweets
