#!/usr/bin/env python3
"""
ブラウザを操作してX(Twitter)の検索結果・詳細ページのHTMLを取得する。
"""

import os
import re
import sys
import time
from datetime import date, datetime

import pyautogui
import pyperclip
from bs4 import BeautifulSoup

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config
from src.date_utils import format_until

def navigate_to_twitter_search(search_query, search_box_pos):
    """Twitterの検索ボックスに検索クエリを入力する

    Args:
        search_query (str): 検索クエリ
        search_box_pos (dict): 検索ボックスと×ボタンの座標 {'x': int, 'y': int}
    """
    # 拡張機能のポップアップなどが残っていると、最初のクリックが吸われることがある。
    pyautogui.press('esc')
    time.sleep(config.WAIT_SECONDS['before_extension_click'])

    # 検索ボックスをクリックしてフォーカス
    pyautogui.click(search_box_pos['x'], search_box_pos['y'])
    time.sleep(config.WAIT_SECONDS['after_search_box_click'])

    # 検索欄右端の×ボタンをクリックして既存の検索文字列をクリアする。
    # ここではcmd+Aを使わない。座標クリック後にフォーカスが外れていると
    # ページ全体が選択されるため、従来どおり×ボタン操作に任せる。
    pyautogui.click(search_box_pos['x'], search_box_pos['y'])
    time.sleep(config.WAIT_SECONDS['after_search_clear_click'])

    # クリップボードへのコピー完了を確認してから、検索欄へ貼り付ける。
    # hotkey() ではCommandの押下とvの送信が近すぎて、環境によっては
    # Commandが認識されず「v」だけが検索欄へ入力されることがある。
    pyperclip.copy(search_query)
    time.sleep(config.WAIT_SECONDS['after_clipboard_copy'])
    if pyperclip.paste() != search_query:
        pyperclip.copy(search_query)
        time.sleep(config.WAIT_SECONDS['after_clipboard_copy'])

    pyautogui.click(search_box_pos['x'], search_box_pos['y'])
    time.sleep(config.WAIT_SECONDS['after_search_box_click'])
    paste_clipboard()
    time.sleep(config.WAIT_SECONDS['after_search_paste'])
    pyautogui.press('enter')
    time.sleep(config.WAIT_SECONDS['search_results_load'])  # 検索結果が表示されるのを待つ

def copy_html_with_extension(extension_button_pos):
    """ブラウザ拡張ボタンを押してHTMLをクリップボードにコピー"""
    x, y = extension_button_pos['x'], extension_button_pos['y']

    # クリック前に少し待機
    time.sleep(config.WAIT_SECONDS['before_extension_click'])

    # 拡張ボタンをクリック
    pyautogui.click(x, y)
    print(f"拡張ボタンクリック位置: ({x}, {y})")
    time.sleep(config.WAIT_SECONDS['extension_copy_complete'])  # コピーが完了するのを待つ

    # クリップボードからHTMLを取得
    html_content = pyperclip.paste()

    # 次の検索やタブ操作にフォーカスを戻すため、拡張機能のポップアップを閉じる。
    pyautogui.press('esc')
    time.sleep(config.WAIT_SECONDS['before_extension_click'])

    # HTMLの内容を検証
    if not html_content or len(html_content) < 500:
        print("エラー: HTMLの取得に失敗しました。拡張ボタンの位置を確認してください。")
        return None

    return html_content


def get_tweet_status_id(tweet_url):
    """ツイートURLからstatus IDを取得する"""
    match = re.search(r'/status/(\d+)', tweet_url or '')
    return match.group(1) if match else None


def validate_detail_html_for_tweet(html_content, tweet_url):
    """コピーしたHTMLが対象ツイートの詳細ページか確認する"""
    status_id = get_tweet_status_id(tweet_url)
    if not status_id:
        return False, "ツイートURLからstatus IDを取得できませんでした", None

    soup = BeautifulSoup(html_content, 'html.parser')
    canonical = soup.find('link', rel='canonical')
    canonical_url = canonical.get('href', '') if canonical else ''
    title = soup.find('title')
    title_text = title.get_text(strip=True) if title else ''

    if '/search?' in canonical_url or ' - 検索 / X' in title_text:
        return False, f"検索一覧HTMLをコピーしています: canonical={canonical_url}", soup

    if status_id not in canonical_url:
        return False, f"対象外の詳細HTMLです: expected_status={status_id}, canonical={canonical_url}", soup

    return True, canonical_url, soup


def close_detail_tab():
    """拡張機能のポップアップを閉じてから詳細タブを閉じる"""
    # 拡張ボタン押下後にポップアップへフォーカスが残る場合があるため、
    # 先にEscapeでポップアップを閉じてからタブを閉じる。
    pyautogui.press('esc')
    time.sleep(config.WAIT_SECONDS['before_extension_click'])
    # hotkey() ではCommandの認識前にwが送られる場合があるため、
    # 検索入力と同じくキーイベントを明示的に分ける。
    press_chrome_shortcut('w')
    time.sleep(config.WAIT_SECONDS['after_tab_close'])


def press_chrome_shortcut(key):
    """macOSでCommandショートカットを確実に送る"""
    pyautogui.keyDown('command')
    time.sleep(0.1)
    pyautogui.press(key)
    time.sleep(0.1)
    pyautogui.keyUp('command')


def paste_clipboard():
    """macOSでクリップボードを貼り付ける"""
    pyautogui.keyDown('command')
    time.sleep(0.1)
    pyautogui.press('v')
    time.sleep(0.1)
    pyautogui.keyUp('command')


def open_detail_url_in_new_tab(tweet_url):
    """新規タブを開き、URL欄を選択して詳細URLへ移動する"""
    press_chrome_shortcut('t')
    time.sleep(config.WAIT_SECONDS['after_new_tab_open'])

    # URL欄を明示的に選択する。前のページのフォーカスを引き継がない。
    press_chrome_shortcut('l')
    time.sleep(config.WAIT_SECONDS['after_clipboard_copy'])
    pyperclip.copy(tweet_url)
    paste_clipboard()
    time.sleep(config.WAIT_SECONDS['after_url_paste'])
    pyautogui.press('enter')
    time.sleep(config.WAIT_SECONDS['detail_page_load'])


def process_detail_pages(tweets_data, extension_button_pos, detail_dir, file_stem):
    """「さらに表示」ボタンがあるツイートの詳細ページを処理し、URLごとの全文を返す"""
    complete_texts = {}

    show_more_tweets = [tweet for tweet in tweets_data if tweet.get('has_show_more', False)]
    if not show_more_tweets:
        print("「さらに表示」ボタンのあるツイートはありません")
        return complete_texts

    print(f"「さらに表示」ボタンのあるツイートを {len(show_more_tweets)} 件処理します")

    for tweet in show_more_tweets:
        tweet_url = tweet.get('quote_url')
        if not tweet_url:
            print(f"ツイートURLが見つからないためスキップ: {tweet.get('id', '不明')}")
            continue

        try:
            print(f"\n詳細ページ処理中: {tweet_url}")
            detail_processed = False

            for attempt in range(1, 4):
                if attempt > 1:
                    print(f"詳細ページ取得をリトライします ({attempt}/3): {tweet_url}")

                # 残っているポップアップやフォーカスを逃がしてから新規タブを開く。
                pyautogui.press('esc')
                time.sleep(config.WAIT_SECONDS['before_extension_click'])

                open_detail_url_in_new_tab(tweet_url)

                # 詳細ページでHTMLをコピー
                html_content = copy_html_with_extension(extension_button_pos)

                if not html_content:
                    print("詳細ページからHTMLの取得に失敗しました")
                    close_detail_tab()
                    continue

                is_detail_html, detail_message, soup = validate_detail_html_for_tweet(html_content, tweet_url)
                if not is_detail_html:
                    print(f"警告: {detail_message}")
                    close_detail_tab()
                    continue

                print(f"詳細ページHTMLを確認しました: {detail_message}")
                text_container = soup.select_one('[data-testid="tweetText"]')
                if text_container:
                    complete_text = normalize_detail_text(text_container.get_text(separator='\n'))
                    print(f"詳細ページからテキスト取得完了（{len(complete_text)}文字）")
                    complete_texts[tweet_url] = complete_text

                    # 詳細ページのHTMLも保存
                    path = os.path.join(detail_dir, f"{file_stem}_{get_tweet_status_id(tweet_url)}.html")
                    save_html(html_content, path)
                    print(f"詳細ページのHTMLを保存しました: {path}")
                else:
                    print("詳細ページからテキスト要素が見つかりませんでした")
                detail_processed = True

                # 拡張機能のポップアップを閉じてから詳細タブを閉じる
                close_detail_tab()
                break

            if not detail_processed:
                print(f"詳細ページの取得に失敗したためスキップします: {tweet_url}")

        except Exception as e:
            print(f"詳細ページ処理中にエラー発生: {e}")
            # エラー時はタブを閉じて続行
            try:
                close_detail_tab()
            except Exception as close_error:
                print(f"詳細タブを閉じられませんでした: {close_error}")

    return complete_texts


def normalize_detail_text(text):
    """詳細ページから取得した本文の改行と空白を整える"""
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    text = re.sub(r'[ \t]+\n', '\n', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r'[ \t]{2,}', ' ', text)
    return re.sub(r' ?\n ?', '\n', text).strip()


def save_html(html_content, filepath):
    """HTMLをファイルに保存する（親ディレクトリは作成する）"""
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(html_content)


def build_search_query(keyword, *, search_date: date | None = None, until: datetime | None = None):
    """検索クエリを組み立てる。

    search_date 指定時はその日の0:00:00〜23:59:59、until 指定時はそれ以前を検索する。
    """
    if search_date is not None:
        date_text = search_date.strftime('%Y-%m-%d')
        return config.SEARCH_QUERY_TEMPLATE_WITH_SINCE.format(
            date=date_text, until_datetime=f"until:{date_text}_23:59:59_JST", keyword=keyword)
    if until is None:
        raise ValueError("search_date か until のどちらかを指定してください")
    return config.SEARCH_QUERY_TEMPLATE_WITHOUT_SINCE.format(
        until_datetime=format_until(until), keyword=keyword)


def create_search_html(search_query, positions, filepath):
    """検索を実行し、結果ページのHTMLを filepath に保存する。成功したら True。"""
    print(f"検索クエリ: {search_query}")
    print("\n=== 自動化開始 ===")
    time.sleep(config.WAIT_SECONDS['before_automation_start'])

    print("Twitterの検索を実行中...")
    navigate_to_twitter_search(search_query, positions['search_box'])

    print("ページの読み込みを待機中...")
    time.sleep(config.WAIT_SECONDS['initial_page_load'])

    print("HTMLをコピー中...")
    html_content = copy_html_with_extension(positions['extension_button'])
    if not html_content:
        return False

    save_html(html_content, filepath)
    print(f"HTMLファイルを保存しました: {filepath}")
    return True
