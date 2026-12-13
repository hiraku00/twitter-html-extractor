"""日付と until 指定の変換ユーティリティ。日時はすべてJSTのnaiveなdatetimeで扱う。"""

import re
from datetime import date, datetime, timedelta, timezone

JST = timezone(timedelta(hours=9))
TWEET_DATETIME_FORMAT = '%Y/%m/%d %H:%M:%S'
_UNTIL_PATTERN = re.compile(r'until:(\d{4}-\d{2}-\d{2}_\d{2}:\d{2}:\d{2})_JST')


def now_jst() -> datetime:
    return datetime.now(JST).replace(tzinfo=None)


def parse_date(value: str) -> date | None:
    """YYMMDD または YYYY-MM-DD を date にする。不正な値は None。"""
    value = value or ''
    for pattern, date_format in ((r'\d{6}', '%y%m%d'), (r'\d{4}-\d{2}-\d{2}', '%Y-%m-%d')):
        if re.fullmatch(pattern, value):
            try:
                return datetime.strptime(value, date_format).date()
            except ValueError:
                return None
    return None


def yesterday_jst_yymmdd() -> str:
    return (now_jst().date() - timedelta(days=1)).strftime('%y%m%d')


def format_until(value: datetime) -> str:
    return value.strftime('until:%Y-%m-%d_%H:%M:%S_JST')


def parse_until(value: str) -> datetime | None:
    """'until:YYYY-MM-DD_HH:MM:SS_JST' を datetime にする。形式が違えば None。"""
    match = _UNTIL_PATTERN.fullmatch((value or '').strip())
    if not match:
        return None
    try:
        return datetime.strptime(match.group(1), '%Y-%m-%d_%H:%M:%S')
    except ValueError:
        return None


def oldest_datetime(tweets) -> datetime | None:
    """抽出したツイートの中で最も古い投稿日時を返す。"""
    values = []
    for tweet in tweets:
        try:
            values.append(datetime.strptime(tweet.get('datetime', ''), TWEET_DATETIME_FORMAT))
        except ValueError:
            continue
    return min(values, default=None)
