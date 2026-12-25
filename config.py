#!/usr/bin/env python3
"""
設定ファイル
検索キーワードやその他の設定を管理
"""

import os
import re

# キーワードタイプ省略時に使うもの
DEFAULT_KEYWORD_TYPE = 'dtv'
DEFAULT_SEARCH_KEYWORD = '"dtv" "ビザ"'

# 旧名も受け付ける
KEYWORD_TYPE_ALIASES = {'default': DEFAULT_KEYWORD_TYPE}

# 検索キーワードの定義
SEARCH_KEYWORDS = {
    'dtv': DEFAULT_SEARCH_KEYWORD,
    'thai': '"dtv" "タイ"',
    'en': '"dtv" "visa"',
    'chikirin': '#ちきりんセレクトTV',
    'manekineko': 'from:thailandelitevi',
    'intmax': 'lang:ja "intmax"',
    'custom': None  # カスタムキーワード用
}

# キーワードタイプとprefixのマッピング
KEYWORD_PREFIX_MAPPING = {
    'dtv': 'dtv',               # data/input/dtv/ に保存
    'thai': 'thai',             # data/input/thai/ に保存
    'en': 'en',                 # data/input/en/ に保存
    'chikirin': 'chikirin',     # data/input/chikirin/ に保存
    'manekineko': 'manekineko', # data/input/manekineko/ に保存
    'intmax': 'intmax',         # data/input/intmax/ に保存
    'custom': 'custom'          # data/input/custom/ に保存
}

# ファイルパス設定
INPUT_FOLDER = "data/input"
OUTPUT_FOLDER = "data/output"

# prefix別のフォルダ設定
def get_prefix_folders(prefix):
    """prefixに基づいてフォルダパスを取得"""
    return {
        'input': f"{INPUT_FOLDER}/{prefix}",
        'output': f"{OUTPUT_FOLDER}/{prefix}",
        'txt': f"{OUTPUT_FOLDER}/{prefix}/txt",
        'json': f"{OUTPUT_FOLDER}/{prefix}/json",
        'csv': f"{OUTPUT_FOLDER}/{prefix}/csv"
    }

def get_keyword_folders(keyword_type):
    """キーワードタイプのフォルダパスを取得（未指定・不明なタイプは既定のフォルダ）"""
    keyword_type = KEYWORD_TYPE_ALIASES.get(keyword_type, keyword_type)
    return get_prefix_folders(KEYWORD_PREFIX_MAPPING.get(keyword_type, DEFAULT_KEYWORD_TYPE))

def get_input_dir(keyword_type, search_keyword=None):
    """HTMLの保存・読み込み先。カスタム検索キーワード指定時は searchkeyword フォルダ。"""
    if search_keyword:
        return f"{INPUT_FOLDER}/searchkeyword"
    return get_keyword_folders(keyword_type)['input']

# 年月フォルダ名（YYMM）の glob パターン
MONTH_DIR_PATTERN = '[0-9]' * 4

def dated_path(folder, stem, extension):
    """YYMMDD で始まる名前は年月フォルダ（YYMM）の下、それ以外は直下のパスにする。"""
    month = stem[:4] if re.match(r'\d{6}([_-]|$)', stem) else ''
    return os.path.join(folder, month, f"{stem}.{extension}")

# 検索クエリのテンプレート
SEARCH_QUERY_TEMPLATE_WITH_SINCE = 'since:{date}_00:00:00_JST {until_datetime} {keyword}'
SEARCH_QUERY_TEMPLATE_WITHOUT_SINCE = '{until_datetime} {keyword}'

# UI操作の待機秒数
WAIT_SECONDS = {
    'after_search_box_click': 0.4,
    'after_search_clear_click': 0.4,
    'after_clipboard_copy': 0.9,
    'after_search_paste': 0.4,
    # Xの検索結果はSPA描画のため、Enter直後に固定秒数だけ待つ
    'search_results_load': 2.0,
    'before_extension_click': 0.2,
    'extension_copy_complete': 2.0,
    'after_new_tab_open': 1,
    'after_url_paste': 0.5,
    # 詳細ページは検索結果より描画に時間がかかるため余裕を持たせる
    'detail_page_load': 4.0,
    'after_tab_close': 0.5,
    'before_automation_start': 0.2,
    'initial_page_load': 0.5,
}

# マウスポジション設定ファイルのパス（リポジトリ内 data/config/positions.json）
_PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
POSITION_CONFIG_PATH = os.path.join(_PROJECT_ROOT, 'data', 'config', 'positions.json')
