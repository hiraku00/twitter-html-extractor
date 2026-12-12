#!/usr/bin/env python3
"""
create_twitter_html_all.pyのテスト
"""

import unittest
import sys
import os
import tempfile
import shutil
from datetime import date, datetime
from unittest.mock import patch, MagicMock

# プロジェクトルートをパスに追加
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

class TestCreateTwitterHtmlAuto(unittest.TestCase):

    def setUp(self):
        """テスト前の準備"""
        self.temp_dir = tempfile.mkdtemp()
        self.original_cwd = os.getcwd()
        os.chdir(self.temp_dir)

        # テスト用のディレクトリ構造を作成
        os.makedirs('data/input', exist_ok=True)
        os.makedirs('data/output/txt', exist_ok=True)
        os.makedirs('data/output/json', exist_ok=True)
        os.makedirs('data/output/csv', exist_ok=True)

        # pyautogui全体をモック
        self.pyautogui_patcher = patch('src.create_twitter_html_all.pyautogui', new=MagicMock())
        self.mock_pyautogui = self.pyautogui_patcher.start()

    def tearDown(self):
        """テスト後のクリーンアップ"""
        os.chdir(self.original_cwd)
        shutil.rmtree(self.temp_dir)
        self.pyautogui_patcher.stop()

    def test_build_search_query_with_date(self):
        from src.create_twitter_html_all import build_search_query

        self.assertEqual(
            build_search_query('kw', search_date=date(2025, 1, 15)),
            'since:2025-01-15_00:00:00_JST until:2025-01-15_23:59:59_JST kw',
        )

    def test_build_search_query_with_until(self):
        from src.create_twitter_html_all import build_search_query

        self.assertEqual(
            build_search_query('kw', until=datetime(2025, 5, 8, 16, 54, 40)),
            'until:2025-05-08_16:54:40_JST kw',
        )

    def test_create_search_html_saves_file(self):
        from src import create_twitter_html_all as module

        positions = {'search_box': {'x': 1, 'y': 2}, 'extension_button': {'x': 3, 'y': 4}}
        with patch.object(module, 'navigate_to_twitter_search'), \
             patch.object(module, 'copy_html_with_extension', return_value='<html>テスト</html>'), \
             patch.object(module.time, 'sleep'):
            self.assertTrue(module.create_search_html('q', positions, 'data/input/250115.html'))

        with open('data/input/250115.html', encoding='utf-8') as f:
            self.assertEqual(f.read(), '<html>テスト</html>')

    def test_create_search_html_fails_without_html(self):
        from src import create_twitter_html_all as module

        positions = {'search_box': {'x': 1, 'y': 2}, 'extension_button': {'x': 3, 'y': 4}}
        with patch.object(module, 'navigate_to_twitter_search'), \
             patch.object(module, 'copy_html_with_extension', return_value=None), \
             patch.object(module.time, 'sleep'):
            self.assertFalse(module.create_search_html('q', positions, 'data/input/250115.html'))

        self.assertFalse(os.path.exists('data/input/250115.html'))

    def test_validate_detail_html_for_tweet_accepts_matching_status(self):
        """対象ツイートの詳細HTMLだけを受理するテスト"""
        from src.create_twitter_html_all import validate_detail_html_for_tweet

        html_content = """
        <html>
          <head>
            <title>tweet / X</title>
            <link rel="canonical" href="https://x.com/user/status/12345">
          </head>
          <body><div data-testid="tweetText">hello</div></body>
        </html>
        """

        ok, message, soup = validate_detail_html_for_tweet(
            html_content,
            "https://x.com/user/status/12345",
        )

        self.assertTrue(ok)
        self.assertEqual(message, "https://x.com/user/status/12345")
        self.assertIsNotNone(soup.select_one('[data-testid="tweetText"]'))

    def test_validate_detail_html_for_tweet_rejects_search_results(self):
        """検索一覧HTMLを詳細HTMLとして受理しないテスト"""
        from src.create_twitter_html_all import validate_detail_html_for_tweet

        html_content = """
        <html>
          <head>
            <title>intmax - 検索 / X</title>
            <link rel="canonical" href="https://x.com/search?src=typed_query&amp;q=intmax">
          </head>
          <body><div data-testid="tweetText">list item</div></body>
        </html>
        """

        ok, message, soup = validate_detail_html_for_tweet(
            html_content,
            "https://x.com/user/status/12345",
        )

        self.assertFalse(ok)
        self.assertIn("検索一覧HTML", message)
        self.assertIsNotNone(soup)

    def test_open_detail_url_uses_new_tab_and_selects_url_bar(self):
        """詳細URLを入力する前に毎回新規タブとURL欄を選択する"""
        from src.create_twitter_html_all import open_detail_url_in_new_tab

        with patch('src.create_twitter_html_all.pyperclip.copy') as mock_copy:
            open_detail_url_in_new_tab("https://x.com/user/status/12345")

        self.assertEqual(
            self.mock_pyautogui.keyDown.call_args_list,
            [unittest.mock.call('command'), unittest.mock.call('command'), unittest.mock.call('command')],
        )
        self.assertEqual(
            self.mock_pyautogui.press.call_args_list,
            [unittest.mock.call('t'), unittest.mock.call('l'), unittest.mock.call('v'), unittest.mock.call('enter')],
        )
        self.assertEqual(
            self.mock_pyautogui.keyUp.call_args_list,
            [unittest.mock.call('command'), unittest.mock.call('command'), unittest.mock.call('command')],
        )
        mock_copy.assert_called_once_with("https://x.com/user/status/12345")

if __name__ == '__main__':
    unittest.main()
