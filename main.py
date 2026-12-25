#!/usr/bin/env python3
"""
Twitter HTML Extractor メインプログラム

Xの検索結果HTMLを取得し、ツイートを抽出してtxt / JSON / CSVに保存します。
使い方は `python main.py --help` を参照してください。
"""

import argparse
import os
import sys
import traceback

import pyperclip

import config
from src.create_twitter_html_all import build_search_query, create_search_html
from src.date_utils import (format_until, now_jst, oldest_datetime, parse_date,
                            parse_until, yesterday_jst_yymmdd)
from src.extract_tweets_from_html import extract, find_latest_html
from src.merge_all_txt_to_csv import merge_all_txt_to_csv
from src.positions import resolve_positions

EPILOG = """
使用例:
  python main.py all -k manekineko            # 前日(JST)分を取得して抽出
  python main.py all 250827 -k chikirin,thai  # 日付と複数キーワードを指定
  python main.py all --no-date -c 10          # 現在(またはクリップボードのuntil)から10回遡る
  python main.py html 250701 -k chikirin      # HTML作成のみ
  python main.py extract 250701 -k chikirin   # 既存HTMLから抽出
  python main.py merge -k chikirin            # 抽出結果をCSVに結合
"""


def keyword_types_arg(value):
    """カンマ区切りのキーワードタイプを検証する（argparse用）"""
    invalid = [kt for kt in split_keyword_types(value) if kt not in config.KEYWORD_PREFIX_MAPPING]
    if invalid:
        choices = ', '.join(config.KEYWORD_PREFIX_MAPPING)
        raise argparse.ArgumentTypeError(f"無効なキーワードタイプ: {', '.join(map(repr, invalid))}. 有効な選択肢: {choices}")
    return value


def split_keyword_types(value):
    names = (kt.strip() for kt in value.split(','))
    return [config.KEYWORD_TYPE_ALIASES.get(kt, kt) for kt in names]


def date_arg(value):
    """YYMMDD（または YYYY-MM-DD）を YYMMDD にそろえる（argparse用）"""
    parsed = parse_date(value)
    if parsed is None:
        raise argparse.ArgumentTypeError(f"無効な日付形式です: {value!r}（YYMMDD形式で指定してください）")
    return parsed.strftime('%y%m%d')


def positive_int(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("1以上の回数を指定してください")
    return number


def build_parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument('--keyword-type', '-k', type=keyword_types_arg, default=config.DEFAULT_KEYWORD_TYPE,
                        help='キーワードタイプ（カンマ区切りで複数指定可）')
    common.add_argument('--verbose', '-v', action='store_true', help='エラー時に詳細を表示')

    search = argparse.ArgumentParser(add_help=False)
    search.add_argument('--search-keyword', help='カスタム検索キーワード')

    dated = argparse.ArgumentParser(add_help=False)
    dated.add_argument('date', nargs='?', type=date_arg, help='日付 (YYMMDD形式)')
    dated.add_argument('--no-date', action='store_true', help='日付を使わない（dateより優先）')

    parser = argparse.ArgumentParser(description='Twitter HTML Extractor', epilog=EPILOG,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    subparsers = parser.add_subparsers(dest='command', required=True, title='サブコマンド')

    html = subparsers.add_parser('html', parents=[dated, common, search], help='HTMLファイルを作成')
    html.set_defaults(func=run_html_command)

    extract_parser = subparsers.add_parser('extract', parents=[dated, common, search],
                                           help='HTMLからツイートを抽出（--no-date は最新のHTML）')
    extract_parser.add_argument('--detail', action='store_true',
                                help='「さらに表示」の全文をブラウザ操作で取得する')
    extract_parser.set_defaults(func=run_extract_command)

    merge = subparsers.add_parser('merge', parents=[common], help='抽出結果をCSVに結合')
    merge.set_defaults(func=run_merge_command)

    all_parser = subparsers.add_parser('all', parents=[dated, common, search], help='HTML作成と抽出を実行')
    all_parser.add_argument('--continuous', '-c', type=positive_int, metavar='COUNT',
                            help='取得した最古のツイートより前へ、指定回数だけ遡って繰り返す')
    all_parser.set_defaults(func=run_all_command)
    return parser


def parse_arguments(argv=None):
    """コマンドライン引数を解析し、日付の省略を解決する"""
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == 'merge':
        return args

    if args.no_date:
        args.date = None
    elif args.date is None:
        if args.command == 'extract':
            parser.error("日付 (YYMMDD) か --no-date を指定してください")
        args.date = yesterday_jst_yymmdd()
        print(f"日付未指定のため前日(JST)を使用します: {args.date}")
    return args


def resolve_keywords(args):
    """キーワードタイプごとの検索語を決める（custom は一度だけ入力を求める）"""
    keywords = {}
    for keyword_type in split_keyword_types(args.keyword_type):
        if args.search_keyword:
            keywords[keyword_type] = args.search_keyword
        elif keyword_type == 'custom':
            keywords[keyword_type] = input("検索キーワードを入力してください: ")
        else:
            keywords[keyword_type] = config.SEARCH_KEYWORDS.get(keyword_type, config.DEFAULT_SEARCH_KEYWORD)
    return keywords


def resolve_until():
    """クリップボードの until を使う。無ければ現在時刻。

    抽出するとクリップボードが上書きされるため、実行の最初に一度だけ呼ぶこと。
    """
    until = parse_until(pyperclip.paste())
    if until:
        print(f"クリップボードからuntil日時を取得: {format_until(until)}")
        return until
    until = now_jst()
    print(f"現在時刻のuntil日時を使用: {format_until(until)}")
    return until


def html_path(args, keyword_type, stem):
    return config.dated_path(config.get_input_dir(keyword_type, args.search_keyword), stem, 'html')


def create_html(args, keyword_type, keyword, positions, *, date=None, until=None, stem=None):
    """検索してHTMLを保存し、そのパスを返す。失敗したら None。"""
    search_date = parse_date(date) if date else None
    stem = stem or (search_date or until).strftime('%y%m%d')
    path = html_path(args, keyword_type, stem)
    query = build_search_query(keyword, search_date=search_date, until=until)
    return path if create_search_html(query, positions, path) else None


def extract_and_copy_until(path, keyword_type, positions):
    """抽出して、次回検索用の until をクリップボードにコピーする。戻り値は extract と同じ。"""
    tweets = extract(path, keyword_type, positions)
    oldest = oldest_datetime(tweets or [])
    if oldest:
        try:
            pyperclip.copy(format_until(oldest))
            print(f"\nuntil日付をクリップボードにコピーしました: {format_until(oldest)}")
        except pyperclip.PyperclipException as e:
            print(f"クリップボードへのコピーに失敗しました: {e}")
    return tweets


def for_each_keyword(keyword_types, action, verbose):
    """キーワードタイプごとに action を実行する。全て成功したら True。"""
    success = True
    for keyword_type in keyword_types:
        print(f"\n--- キーワードタイプ '{keyword_type}' ---")
        try:
            ok = action(keyword_type)
        except Exception as e:
            print(f"エラーが発生しました: {e}")
            if verbose:
                traceback.print_exc()
            ok = False
        if not ok:
            print(f"キーワードタイプ '{keyword_type}' の処理に失敗しました")
            success = False
    return success


def run_html_command(args):
    keywords = resolve_keywords(args)
    until = None if args.date else resolve_until()
    positions = resolve_positions()
    return for_each_keyword(
        keywords,
        lambda kt: create_html(args, kt, keywords[kt], positions, date=args.date, until=until),
        args.verbose)


def run_extract_command(args):
    positions = resolve_positions() if args.detail else None

    def action(keyword_type):
        if args.date:
            path = html_path(args, keyword_type, args.date)
        else:
            path = find_latest_html(config.get_input_dir(keyword_type, args.search_keyword))
        if not path or not os.path.exists(path):
            folder = config.get_input_dir(keyword_type, args.search_keyword)
            print(f"エラー: HTMLファイルが見つかりません: {path or folder + '/YYMM/*.html'}")
            return False
        return extract_and_copy_until(path, keyword_type, positions) is not None

    return for_each_keyword(split_keyword_types(args.keyword_type), action, args.verbose)


def run_merge_command(args):
    return for_each_keyword(split_keyword_types(args.keyword_type), merge_all_txt_to_csv, args.verbose)


def run_all_command(args):
    if args.continuous:
        return run_continuous_mode(args)

    keywords = resolve_keywords(args)
    until = None if args.date else resolve_until()
    positions = resolve_positions()

    def action(keyword_type):
        path = create_html(args, keyword_type, keywords[keyword_type], positions,
                           date=args.date, until=until)
        return bool(path) and extract_and_copy_until(path, keyword_type, positions) is not None

    return for_each_keyword(keywords, action, args.verbose)


def run_continuous_mode(args):
    """1回目は指定条件で取得し、以降は前回の最古ツイートより前へ遡る。

    1回以上成功すれば True。
    """
    print(f"連続実行モードを開始します (最大{args.continuous}回)")
    keywords = resolve_keywords(args)
    first_until = None if args.date else resolve_until()
    positions = resolve_positions(confirm=False)

    next_until = {}
    active = list(keywords)
    success_count = 0

    for i in range(args.continuous):
        if not active:
            break
        print(f"\n=== 実行 {i + 1}/{args.continuous} ===")

        def action(keyword_type):
            nonlocal success_count
            previous = next_until.get(keyword_type)
            if previous is None:
                path = create_html(args, keyword_type, keywords[keyword_type], positions,
                                   date=args.date, until=first_until)
            else:
                # 同じ日の結果を上書きしないよう、時刻までファイル名に含める
                path = create_html(args, keyword_type, keywords[keyword_type], positions,
                                   until=previous, stem=previous.strftime('%y%m%d_%H%M%S'))
            if not path:
                return False
            tweets = extract_and_copy_until(path, keyword_type, positions)
            if tweets is None:
                return False
            success_count += 1
            oldest = oldest_datetime(tweets)
            if not tweets or oldest is None or (previous and oldest >= previous):
                print(f"'{keyword_type}' はこれ以上遡れないため終了します")
                active.remove(keyword_type)
            else:
                next_until[keyword_type] = oldest
            return True

        for_each_keyword(list(active), action, args.verbose)

    print(f"\n連続実行を完了しました (成功: {success_count}回)")
    return success_count > 0


def main(argv=None):
    """メインエントリーポイント"""
    args = parse_arguments(argv)
    try:
        if not args.func(args):
            sys.exit(1)
    except KeyboardInterrupt:
        print("\n処理を中断しました")
        sys.exit(1)
    except Exception as e:
        print(f"エラー: {e}")
        if args.verbose:
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
