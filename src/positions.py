"""マウスポジションの保存・読み込み・取得。"""

import json
import os
import sys

import config

_PROMPTS = {
    'search_box': '検索ボックス(✗ボタンの位置)',
    'extension_button': 'ブラウザ拡張ボタン',
}


def load_positions() -> dict | None:
    """保存済みの位置を返す。未保存・不完全な場合は None（座標は0や負でもよい）。"""
    try:
        with open(config.POSITION_CONFIG_PATH, 'r', encoding='utf-8') as f:
            positions = json.load(f)
        return {name: {'x': positions[name]['x'], 'y': positions[name]['y']} for name in _PROMPTS}
    except FileNotFoundError:
        return None
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"警告: マウスポジションの読み込みに失敗しました: {e}")
        return None


def save_positions(positions: dict) -> None:
    try:
        os.makedirs(os.path.dirname(config.POSITION_CONFIG_PATH), exist_ok=True)
        with open(config.POSITION_CONFIG_PATH, 'w', encoding='utf-8') as f:
            json.dump(positions, f, indent=2)
    except OSError as e:
        print(f"警告: マウスポジションの保存に失敗しました: {e}")


def capture_positions() -> dict:
    """ユーザーにマウスを置いてもらい、各位置を取得して保存する。"""
    import pyautogui

    print("\n=== 位置設定 ===")
    positions = {}
    for name, label in _PROMPTS.items():
        input(f"{label}にマウスを移動させて、Enterキーを押してください...")
        point = pyautogui.position()
        positions[name] = {'x': point.x, 'y': point.y}
        print(f"{label}の位置を記録しました: {positions[name]}")
    save_positions(positions)
    return positions


def resolve_positions(confirm: bool = True) -> dict:
    """使用する位置を決める。

    保存済みがあれば使う（confirm かつ対話環境では使うかを確認する）。
    保存済みがなければ新しく取得する。
    """
    saved = load_positions()
    if saved:
        if confirm and sys.stdin.isatty():
            if input("保存された位置を使用しますか？ [Y/n]: ").strip().lower() in ('n', 'no'):
                return capture_positions()
        return saved
    print("保存されている位置情報が見つかりませんでした。新しい位置を設定します。")
    return capture_positions()
