"""main.py の引数解析と実行フローのテスト（ブラウザ操作・クリップボードはモック）"""

import contextlib
import io
import os
import sys
import unittest
from datetime import datetime
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import main

POSITIONS = {'search_box': {'x': 1, 'y': 2}, 'extension_button': {'x': 3, 'y': 4}}


def parse(*argv):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return main.parse_arguments(list(argv))


class TestParseArguments(unittest.TestCase):
    def test_all_with_date(self):
        args = parse('all', '250826', '--search-keyword', 'from:test')
        self.assertEqual((args.date, args.no_date, args.search_keyword), ('250826', False, 'from:test'))

    def test_hyphenated_date_is_normalized(self):
        self.assertEqual(parse('html', '2025-08-26').date, '250826')

    def test_omitted_date_becomes_yesterday(self):
        with patch.object(main, 'yesterday_jst_yymmdd', return_value='250101'):
            self.assertEqual(parse('all').date, '250101')

    def test_no_date_overrides_date(self):
        args = parse('all', '250830', '--no-date', '-k', 'manekineko')
        self.assertIsNone(args.date)
        self.assertEqual(args.keyword_type, 'manekineko')

    def test_multiple_keyword_types(self):
        self.assertEqual(parse('merge', '--k', 'thai,en').keyword_type, 'thai,en')

    def test_rejects_invalid_values(self):
        for argv in (['all', '-k', 'nope'], ['all', '2508'], ['all', '-c', '0'], ['extract']):
            with self.subTest(argv=argv), self.assertRaises(SystemExit):
                parse(*argv)


class RunTestCase(unittest.TestCase):
    """ブラウザ操作と抽出を差し替えてコマンドを実行する"""

    def setUp(self):
        self.queries = []
        self.paths = []
        self.copied = []
        self.results = []

        def fake_create(query, positions, path):
            self.queries.append(query)
            self.paths.append(path)
            return True

        for name, replacement in (
            ('create_search_html', fake_create),
            ('extract', lambda *a: self.results.pop(0)),
            ('resolve_positions', lambda confirm=True: POSITIONS),
        ):
            patcher = patch.object(main, name, replacement)
            patcher.start()
            self.addCleanup(patcher.stop)
        for name, replacement in (
            ('paste', lambda: 'until:2025-05-08_16:54:40_JST'),
            ('copy', self.copied.append),
        ):
            patcher = patch.object(main.pyperclip, name, replacement)
            patcher.start()
            self.addCleanup(patcher.stop)

    def run_command(self, *argv):
        args = parse(*argv)
        with contextlib.redirect_stdout(io.StringIO()):
            return args.func(args)


def tweets(*datetimes):
    return [{'datetime': value} for value in datetimes]


class TestRun(RunTestCase):
    def test_all_copies_oldest_until(self):
        self.results = [tweets('2025/08/26 10:00:00', '2025/08/26 09:00:00', '2025/08/26 11:00:00')]
        self.assertTrue(self.run_command('all', '250826'))
        self.assertEqual(self.copied, ['until:2025-08-26_09:00:00_JST'])
        self.assertEqual(self.paths, ['data/input/dtv/2508/250826.html'])

    def test_search_keyword_uses_its_own_folder(self):
        self.results = [tweets('2025/08/26 10:00:00')]
        self.run_command('all', '250826', '--search-keyword', 'from:test')
        self.assertEqual(self.paths, ['data/input/searchkeyword/2508/250826.html'])

    def test_no_date_reads_clipboard_once_for_all_keywords(self):
        self.results = [tweets('2025/05/01 10:00:00'), tweets('2025/05/02 10:00:00')]
        self.run_command('all', '--no-date', '-k', 'thai,en')
        self.assertEqual([q.split()[0] for q in self.queries], ['until:2025-05-08_16:54:40_JST'] * 2)

    def test_continuous_goes_further_back_each_time(self):
        self.results = [tweets('2025/08/26 12:00:00'), tweets('2025/08/26 08:00:00'),
                        tweets('2025/08/25 20:00:00')]
        self.assertTrue(self.run_command('all', '250826', '-c', '3'))
        self.assertIn('since:2025-08-26_00:00:00_JST', self.queries[0])
        self.assertTrue(self.queries[1].startswith('until:2025-08-26_12:00:00_JST '))
        self.assertTrue(self.queries[2].startswith('until:2025-08-26_08:00:00_JST '))
        self.assertEqual(len(set(self.paths)), 3)

    def test_continuous_stops_without_progress(self):
        self.results = [tweets('2025/08/26 12:00:00'), tweets('2025/08/26 12:00:00')]
        self.run_command('all', '250826', '-c', '5')
        self.assertEqual(len(self.queries), 2)

    def test_continuous_retries_after_failure(self):
        self.results = [None, tweets('2025/08/26 12:00:00')]
        self.assertTrue(self.run_command('all', '250826', '-c', '2'))
        self.assertEqual(self.queries[0], self.queries[1])

    def test_continuous_returns_false_when_nothing_succeeds(self):
        self.results = [None, None]
        self.assertFalse(self.run_command('all', '250826', '-c', '2'))

    def test_zero_results_is_success(self):
        self.results = [[]]
        self.assertTrue(self.run_command('all', '250826'))
        self.assertEqual(self.copied, [])

    def test_continuous_stops_on_zero_results(self):
        self.results = [tweets('2025/08/26 12:00:00'), []]
        self.assertTrue(self.run_command('all', '250826', '-c', '5'))
        self.assertEqual(len(self.queries), 2)

    def test_extract_does_not_fall_back_to_other_keyword_folder(self):
        self.assertFalse(self.run_command('extract', '990101', '-k', 'chikirin'))


class TestUntil(unittest.TestCase):
    def test_invalid_clipboard_falls_back_to_now(self):
        now = datetime(2025, 1, 2, 3, 4, 5)
        with patch.object(main.pyperclip, 'paste', return_value='until:invalid'), \
             patch.object(main, 'now_jst', return_value=now), \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main.resolve_until(), now)


if __name__ == '__main__':
    unittest.main()
