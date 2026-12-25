"""検索結果0件と抽出失敗の区別"""

import contextlib
import io
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.extract_tweets_from_html import extract


class TestExtractWithoutTweets(unittest.TestCase):
    def run_extract(self, body):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, '250101.html')
            with open(path, 'w', encoding='utf-8') as f:
                f.write(f'<html><body>{body}</body></html>')
            with contextlib.redirect_stdout(io.StringIO()) as out:
                return extract(path, 'dtv'), out.getvalue()

    def test_empty_result_page_returns_empty_list(self):
        tweets, output = self.run_extract('<div data-testid="emptyState">検索結果はありません</div>')
        self.assertEqual(tweets, [])
        self.assertIn('0件', output)

    def test_unknown_page_returns_none(self):
        tweets, _ = self.run_extract('<div>問題が発生しました</div>')
        self.assertIsNone(tweets)


if __name__ == '__main__':
    unittest.main()
