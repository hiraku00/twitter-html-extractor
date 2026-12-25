"""抽出結果（JSONとtxt）を1つのCSVにまとめる。"""

import csv
import glob
import json
import os
import re
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config
from src.date_utils import TWEET_DATETIME_FORMAT

_ENTRY_SEPARATOR = '-' * 30
_HEADER_PREFIXES = ('抽出日時:', '抽出ツイート数:')


def parse_txt_to_tweets(txt_file_path):
    """txtファイルを解析してツイートデータを抽出する（JSONが無い古いデータ用）"""
    tweets = []
    current = {}

    def flush():
        if 'text' in current:
            tweets.append({**current, 'source_file': os.path.basename(txt_file_path)})
        current.clear()

    with open(txt_file_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            if line == _ENTRY_SEPARATOR:
                flush()
            elif line.startswith('ユーザー名: '):
                current['user_name'] = line.removeprefix('ユーザー名: ')
            elif line.startswith('日時: '):
                current['datetime'] = line.removeprefix('日時: ')
            elif line.startswith('ツイートURL: '):
                current['url'] = line.removeprefix('ツイートURL: ')
            elif (line.startswith(_HEADER_PREFIXES) or line == '=' * 50
                  or re.fullmatch(r'\d+\.', line) and 'text' not in current):
                continue
            else:
                current['text'] = f"{current['text']} {line}" if 'text' in current else line
    flush()
    return tweets


def load_json_tweets(json_file_path, source_file):
    """抽出時に保存したJSONを読み込む"""
    with open(json_file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return [
        {
            'user_name': tweet.get('user_name', ''),
            'datetime': tweet.get('datetime', ''),
            'url': tweet.get('quote_url', ''),
            # txtと同じく改行は空白にまとめる（全角空白は残す）
            'text': re.sub(r'[ \t]*[\r\n]+[ \t\r\n]*', ' ', tweet.get('text', '')).strip(),
            'source_file': source_file,
        }
        for tweet in data['tweets']
    ]


def load_stem_tweets(stem, txt_path, json_path):
    """同じ名前のtxtとJSONから1回分の抽出結果を読む。

    本文はJSONが正確なので優先する。txtとJSONは別の実行で上書きされ中身が
    食い違うことがあるため、txtにしかないURLのツイートは追加する。
    """
    source_file = f"{stem}.txt"
    from_json = None
    if json_path:
        try:
            from_json = load_json_tweets(json_path, source_file)
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            print(f"警告: {json_path} を読めません: {e}")
    from_txt = parse_txt_to_tweets(txt_path) if txt_path else []
    if from_json is None:
        return from_txt

    known = {tweet['url'] for tweet in from_json}
    return from_json + [t for t in from_txt if t.get('url') and t['url'] not in known]


def _sort_key(tweet):
    try:
        return datetime.strptime(tweet.get('datetime', ''), TWEET_DATETIME_FORMAT)
    except ValueError:
        return datetime.min


def _files_by_stem(folder, extension):
    paths = (glob.glob(os.path.join(folder, f"*.{extension}"))
             + glob.glob(os.path.join(folder, config.MONTH_DIR_PATTERN, f"*.{extension}")))
    # 同じ名前が両方にあれば、後から並ぶ年月フォルダ側を使う
    return {os.path.splitext(os.path.basename(path))[0]: path for path in paths}


def merge_all_txt_to_csv(keyword_type=config.DEFAULT_KEYWORD_TYPE):
    """指定キーワードタイプの抽出結果をまとめてCSVを作る。作成したら True。"""
    keyword_type = config.KEYWORD_TYPE_ALIASES.get(keyword_type, keyword_type)
    if keyword_type not in config.KEYWORD_PREFIX_MAPPING:
        print(f"エラー: 無効なキーワードタイプ '{keyword_type}'")
        print(f"使用可能なキーワードタイプ: {', '.join(config.KEYWORD_PREFIX_MAPPING)}")
        return False

    folders = config.get_keyword_folders(keyword_type)
    txt_files = _files_by_stem(folders['txt'], 'txt')
    json_files = _files_by_stem(folders['json'], 'json')
    stems = sorted(set(txt_files) | set(json_files))
    if not stems:
        print(f"{keyword_type}フォルダに抽出結果が見つかりません。")
        print(f"確認してください: {folders['txt']}/")
        return False

    print(f"{keyword_type}フォルダから {len(stems)} ファイルを処理します")
    all_tweets = []
    for stem in stems:
        all_tweets.extend(load_stem_tweets(stem, txt_files.get(stem), json_files.get(stem)))

    # 日時の昇順でソート
    all_tweets.sort(key=_sort_key)

    csv_filename = f"{keyword_type}_tweets.csv"
    os.makedirs(folders['csv'], exist_ok=True)
    csv_file = os.path.join(folders['csv'], csv_filename)

    with open(csv_file, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['ユーザー名', '日時', 'URL', 'ツイート内容', '元ファイル'])
        for tweet in all_tweets:
            writer.writerow([
                tweet.get('user_name', ''),
                tweet.get('datetime', ''),
                tweet.get('url', ''),
                tweet.get('text', ''),
                tweet.get('source_file', ''),
            ])

    print(f"マージ完了: {csv_file}")
    print(f"総ツイート数: {len(all_tweets)}")
    print(f"処理したファイル数: {len(stems)}")
    return True
