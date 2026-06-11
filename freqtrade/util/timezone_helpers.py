"""
時區轉換與美股時間相關工具函式
支持 A 組（Crypto）和 B 組（xStocks/美股代幣）的時區轉換
"""

from datetime import datetime, timedelta
import pytz
from freqtrade.util.trading_constants import (
    CRYPTO_1D_TAIWAN_HOUR,
    XSTOCKS_1D_TAIWAN_HOUR_EDT,
    XSTOCKS_1D_TAIWAN_HOUR_EST,
    XSTOCKS_NYSE_OPEN_HOUR_EDT,
    XSTOCKS_NYSE_CLOSE_HOUR_EDT,
    XSTOCKS_NYSE_OPEN_HOUR_EST,
    XSTOCKS_NYSE_CLOSE_HOUR_EST,
)

# 時區定義
UTC_TZ = pytz.UTC
TAIPEI_TZ = pytz.timezone('Asia/Taipei')
US_EASTERN_TZ = pytz.timezone('US/Eastern')


def is_daylight_saving_time(dt: datetime) -> bool:
    """
    檢查給定日期是否處於美股夏令時期間

    夏令時：3月第二個週日 ~ 11月第一個週日

    Args:
        dt: 要檢查的日期（任何時區）

    Returns:
        True 如果在夏令時期間，False 如果在冬令時期間
    """
    # 轉換為 US/Eastern 時區以自動處理夏冬令時
    dt_eastern = dt.astimezone(US_EASTERN_TZ)

    # 檢查時區 DST 狀態
    # 如果 tzname 包含 'EDT'（Eastern Daylight Time），則為夏令時
    return 'EDT' in dt_eastern.tzname()


def get_1d_cutoff_time_taiwan(dt: datetime, group: str = 'A') -> datetime:
    """
    獲取 1D K線的結算時點（台灣時間）

    A 組（Crypto）：固定 UTC 00:00 → 台灣 08:00
    B 組（xStocks）：NYSE 收盤時間 → 台灣次日 04:00(EDT) 或 05:00(EST)

    Args:
        dt: 參考日期時間（任何時區）
        group: 'A'（Crypto）或 'B'（xStocks）

    Returns:
        該日期對應的 1D K線結算時間（台灣時區）
    """
    # 轉換為台灣時區
    dt_taipei = dt.astimezone(TAIPEI_TZ)

    if group.upper() == 'A':
        # A 組：1D 在台灣時間 08:00 結算
        # 即 UTC 00:00
        cutoff = dt_taipei.replace(hour=CRYPTO_1D_TAIWAN_HOUR, minute=0, second=0, microsecond=0)

        # 如果當前時間已過 08:00，則下一個結算點在明天
        if dt_taipei.hour >= CRYPTO_1D_TAIWAN_HOUR:
            cutoff += timedelta(days=1)

        return cutoff

    elif group.upper() == 'B':
        # B 組：1D 在 NYSE 收盤時結算 → 台灣次日 04:00(EDT) 或 05:00(EST)
        is_dst = is_daylight_saving_time(dt)
        cutoff_hour = XSTOCKS_1D_TAIWAN_HOUR_EDT if is_dst else XSTOCKS_1D_TAIWAN_HOUR_EST

        cutoff = dt_taipei.replace(hour=cutoff_hour, minute=0, second=0, microsecond=0)

        # B 組結算點在「次日」
        if dt_taipei.hour >= cutoff_hour or (dt_taipei.hour < cutoff_hour and cutoff_hour >= 24):
            # 如果已超過當日結算時間，則移到次日
            cutoff += timedelta(days=1)

        return cutoff

    else:
        raise ValueError(f"Invalid group: {group}. Use 'A' or 'B'.")


def is_us_market_open(dt: datetime) -> bool:
    """
    檢查美股市場是否開盤

    交易時間：
    - 週一～週五 09:30~16:00（紐約時間 EDT/EST）
    - 週六、週日休市
    - 公告節假日休市（此函式不考慮公告節假日）

    Args:
        dt: 要檢查的日期時間（任何時區）

    Returns:
        True 如果市場開盤中，False 如果市場休市
    """
    # 轉換為 US/Eastern 時區
    dt_eastern = dt.astimezone(US_EASTERN_TZ)

    # 檢查是否為週末（週六=5, 週日=6）
    if dt_eastern.weekday() >= 5:
        return False

    # 獲取開盤和收盤時間
    is_dst = is_daylight_saving_time(dt)
    open_hour = XSTOCKS_NYSE_OPEN_HOUR_EDT if is_dst else XSTOCKS_NYSE_OPEN_HOUR_EST
    close_hour = XSTOCKS_NYSE_CLOSE_HOUR_EDT if is_dst else XSTOCKS_NYSE_CLOSE_HOUR_EST

    # 檢查時間是否在交易時間內（09:30~16:00）
    current_hour = dt_eastern.hour + dt_eastern.minute / 60
    market_open_time = open_hour + 30 / 60  # 09:30
    market_close_time = close_hour  # 16:00

    return market_open_time <= current_hour < market_close_time


def us_market_hours_remaining(dt: datetime) -> int:
    """
    計算距離美股收盤還有多少分鐘

    如果市場已收盤，返回負數（代表已收盤）
    如果市場未開盤，返回距離開盤的分鐘數（負數）

    Args:
        dt: 參考日期時間（任何時區）

    Returns:
        距離收盤的分鐘數（負數表示已超過）
    """
    dt_eastern = dt.astimezone(US_EASTERN_TZ)
    is_dst = is_daylight_saving_time(dt)
    close_hour = XSTOCKS_NYSE_CLOSE_HOUR_EDT if is_dst else XSTOCKS_NYSE_CLOSE_HOUR_EST

    # 構造當日收盤時間
    close_time = dt_eastern.replace(hour=close_hour, minute=0, second=0, microsecond=0)

    # 計算時差（分鐘）
    remaining = (close_time - dt_eastern).total_seconds() / 60

    return int(remaining)


def convert_utc_to_taipei(dt_utc: datetime) -> datetime:
    """
    將 UTC 時間轉換為台灣時間

    Args:
        dt_utc: UTC 時間（應具有 UTC 時區信息）

    Returns:
        台灣時間
    """
    if dt_utc.tzinfo is None:
        dt_utc = UTC_TZ.localize(dt_utc)

    return dt_utc.astimezone(TAIPEI_TZ)


def convert_us_eastern_to_taipei(dt_eastern: datetime) -> datetime:
    """
    將美東時間轉換為台灣時間

    自動處理夏冬令時

    Args:
        dt_eastern: 美東時間（應具有 US/Eastern 時區信息）

    Returns:
        台灣時間
    """
    if dt_eastern.tzinfo is None:
        dt_eastern = US_EASTERN_TZ.localize(dt_eastern)

    return dt_eastern.astimezone(TAIPEI_TZ)


def convert_taipei_to_utc(dt_taipei: datetime) -> datetime:
    """
    將台灣時間轉換為 UTC 時間

    Args:
        dt_taipei: 台灣時間（應具有 Asia/Taipei 時區信息）

    Returns:
        UTC 時間
    """
    if dt_taipei.tzinfo is None:
        dt_taipei = TAIPEI_TZ.localize(dt_taipei)

    return dt_taipei.astimezone(UTC_TZ)


def get_nyse_close_time_utc(date_taipei: datetime) -> datetime:
    """
    獲取指定台灣日期對應的 NYSE 收盤時間（UTC）

    Args:
        date_taipei: 台灣日期（只取日期部分）

    Returns:
        該日期的 NYSE 收盤時間（UTC）
    """
    # 確保輸入具有時區信息
    if date_taipei.tzinfo is None:
        date_taipei = TAIPEI_TZ.localize(date_taipei)

    # NYSE 時間比台灣晚約 12~13 小時
    # 台灣次日 04:00(EDT) / 05:00(EST) = NYSE 同日 16:00(EDT) / 16:00(EST)
    # 所以先轉換到上一天的 US/Eastern 時區

    dt_eastern = date_taipei.astimezone(US_EASTERN_TZ)
    is_dst = is_daylight_saving_time(dt_eastern)

    # NYSE 收盤時間：同一個 US/Eastern 日期的 16:00
    close_hour = XSTOCKS_NYSE_CLOSE_HOUR_EDT if is_dst else XSTOCKS_NYSE_CLOSE_HOUR_EST
    close_time_eastern = dt_eastern.replace(hour=close_hour, minute=0, second=0, microsecond=0)

    return close_time_eastern.astimezone(UTC_TZ)
