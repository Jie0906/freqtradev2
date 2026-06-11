"""
實時市場監控機器人 - 基於幣安公開 API
持續監控 BTC/ETH 及其他主流幣種的交易訊號
"""

import logging
import time
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import pandas as pd
import numpy as np
from freqtrade.exchange.public_api_client import MarketDataAggregator, BinancePublicAPI
from freqtrade.exchange.pionex_adapter_v2 import PionexPublicAPI
from user_data.notify.discord_complete import (
    send_module_a_signal,
    send_module_b_signal,
    send_black_swan_warning,
    send_prewarning_alert,
    send_stoploss_triggered,
    send_takeprofit_triggered,
    send_market_summary,
    send_xstocks_force_close_warning,
    send_xstocks_opening_cooldown_notice,
    send_calendar_notification,
)

# 從 .env 加載配置
from dotenv import load_dotenv
load_dotenv()

DISCORD_TOKEN = os.getenv('DISCORD_TOKEN')
DISCORD_SIGNAL_CHANNEL = os.getenv('DISCORD_TRADING_SIGNAL_CHANNEL_ID')
DISCORD_WARNING_CHANNEL = os.getenv('DISCORD_RISK_WARNING_CHANNEL_ID')
DISCORD_MARKET_CHANNEL = os.getenv('DISCORD_MARKET_DATA_CHANNEL_ID')
DISCORD_BACKTEST_CHANNEL = os.getenv('DISCORD_BACKTEST_CHANNEL_ID')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
)
logger = logging.getLogger(__name__)

# ════════ 配置常數 ════════
TAKER_FEE = 0.0005  # 幣安手續費
ADX_PERIOD = 14
ADX_TRENDING_THRESHOLD = 25
ADX_RANGING_THRESHOLD = 20
ATR_MULTIPLIER = 3.0
ENTRY_VOLUME_MULTIPLIER = 1.5
EXIT_VOLUME_THRESHOLD = 0.8

# 監控的交易對（幣安格式）
WATCH_PAIRS = [
    "BTCUSDT",
    "ETHUSDT",
    "BNBUSDT",
    "SOLUSDT",
    "XRPUSDT",
    "ADAUSDT",
    "DOGEUSDT",
    "MATICUSDT",
]

# 時間框架
TIMEFRAMES = ["15m", "4h", "1d"]


def calculate_adx(dataframe: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    """計算 ADX 指標"""
    high = dataframe["high"]
    low = dataframe["low"]
    close = dataframe["close"]

    # 計算 TR（真實波幅）
    tr1 = high - low
    tr2 = abs(high - close.shift())
    tr3 = abs(low - close.shift())
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

    # 計算 DM（方向運動）
    up = high.diff()
    down = -low.diff()

    plus_dm = pd.Series(np.where((up > down) & (up > 0), up, 0), index=high.index)
    minus_dm = pd.Series(np.where((down > up) & (down > 0), down, 0), index=low.index)

    # 平滑 TR 和 DM（Wilder 平滑法）
    atr = tr.rolling(window=period).mean()
    plus_di = 100 * (plus_dm.rolling(window=period).mean() / atr)
    minus_di = 100 * (minus_dm.rolling(window=period).mean() / atr)

    # 計算 ADX
    di_diff = abs(plus_di - minus_di)
    di_sum = plus_di + minus_di
    di_ratio = 100 * di_diff / (di_sum + 1e-8)

    adx = di_ratio.rolling(window=period).mean()

    dataframe["atr"] = atr
    dataframe["adx"] = adx
    dataframe["plus_di"] = plus_di
    dataframe["minus_di"] = minus_di

    return dataframe


def get_market_klines(symbol: str, timeframe: str, limit: int = 100, exchange: str = "binance") -> Optional[pd.DataFrame]:
    """
    獲取 K 線數據並轉換為 DataFrame

    Args:
        symbol: 交易對
        timeframe: 時間框架
        limit: 數量
        exchange: 交易所（"binance" 或 "pionex"）
    """
    try:
        if exchange.lower() == "pionex":
            klines = PionexPublicAPI.get_klines(symbol, timeframe, limit)
        else:
            klines = MarketDataAggregator.get_klines_unified("binance", symbol, timeframe, limit)

        if not klines:
            return None

        df = pd.DataFrame(klines)
        df["time"] = pd.to_datetime(df["time"], unit="s")
        return df.set_index("time")

    except Exception as e:
        logger.error(f"[{symbol}] K線獲取失敗 ({timeframe}): {e}")
        return None


def analyze_market_regime(symbol: str, exchange: str = "pionex") -> Dict:
    """
    分析市場狀態（趨勢市 vs 區間市）

    Args:
        symbol: 交易對
        exchange: 優先使用的交易所（"pionex" 或 "binance"）
    """
    result = {
        "symbol": symbol,
        "regime": None,
        "adx_1d": None,
        "adx_4h": None,
        "exchange": exchange,
    }

    # 獲取 1D ADX
    df_1d = get_market_klines(symbol, "1d", limit=50, exchange=exchange)
    if df_1d is not None and len(df_1d) >= 14:
        df_1d = calculate_adx(df_1d)
        adx_1d = df_1d["adx"].iloc[-1]
        result["adx_1d"] = adx_1d

        # 判定市場狀態
        if adx_1d > ADX_TRENDING_THRESHOLD:
            result["regime"] = "TRENDING"
        elif adx_1d < ADX_RANGING_THRESHOLD:
            result["regime"] = "RANGING"
        else:
            result["regime"] = "TRANSITION"

    # 獲取 4H ADX
    df_4h = get_market_klines(symbol, "4h", limit=50, exchange=exchange)
    if df_4h is not None and len(df_4h) >= 14:
        df_4h = calculate_adx(df_4h)
        adx_4h = df_4h["adx"].iloc[-1]
        result["adx_4h"] = adx_4h

    return result


def detect_module_a_signal(symbol: str) -> Optional[Dict]:
    """
    檢測 Module A 進場訊號（趨勢波段）

    條件：
    - 1D ADX > 25（趨勢市）
    - 4H 突破 84 根（14 天）高/低點
    - 4H 成交量 > 20 根平均的 1.5 倍
    """
    # 檢查市場狀態
    regime = analyze_market_regime(symbol)
    if regime["regime"] != "TRENDING":
        return None

    # 獲取 4H K線
    df_4h = get_market_klines(symbol, "4h", limit=100)
    if df_4h is None or len(df_4h) < 84:
        return None

    # 計算指標
    df_4h = calculate_adx(df_4h)

    # 計算 84 根最高最低點
    hl_high = df_4h["high"].rolling(window=84).max().iloc[-1]
    hl_low = df_4h["low"].rolling(window=84).min().iloc[-1]

    current_high = df_4h["high"].iloc[-1]
    current_low = df_4h["low"].iloc[-1]

    # 成交量檢查
    vol_ma = df_4h["volume"].rolling(window=20).mean().iloc[-1]
    current_vol = df_4h["volume"].iloc[-1]

    # 判定進場訊號
    signal = None
    direction = None

    # 突破上方
    if current_high > hl_high and current_vol > vol_ma * ENTRY_VOLUME_MULTIPLIER:
        signal = True
        direction = "LONG"

    # 突破下方
    elif current_low < hl_low and current_vol > vol_ma * ENTRY_VOLUME_MULTIPLIER:
        signal = True
        direction = "SHORT"

    if signal:
        return {
            "symbol": symbol,
            "signal_type": "MODULE_A",
            "direction": direction,
            "entry_price": current_high if direction == "LONG" else current_low,
            "stop_loss": hl_low if direction == "LONG" else hl_high,
            "confidence": min(
                100,
                (current_vol / (vol_ma * ENTRY_VOLUME_MULTIPLIER)) * 50 + 50,
            ),
            "adx_1d": regime["adx_1d"],
            "adx_4h": df_4h["adx"].iloc[-1],
            "volume_ratio": current_vol / (vol_ma + 1e-8),
            "timestamp": datetime.now(),
        }

    return None


def detect_module_b_signal(symbol: str) -> Optional[Dict]:
    """
    檢測 Module B 進場訊號（等差網格）

    條件：
    - 1D ADX < 20（區間市）
    - 4H 價格回落至箱體下半部
    - 4H 成交量 < 20 根平均（縮量止跌）
    """
    # 檢查市場狀態
    regime = analyze_market_regime(symbol)
    if regime["regime"] != "RANGING":
        return None

    # 獲取 4H K線
    df_4h = get_market_klines(symbol, "4h", limit=100)
    if df_4h is None or len(df_4h) < 84:
        return None

    # 計算指標
    df_4h = calculate_adx(df_4h)

    # 計算 84 根最高最低點（箱體邊界）
    pu = df_4h["high"].rolling(window=84).max().iloc[-1]
    pl = df_4h["low"].rolling(window=84).min().iloc[-1]
    p_mid = (pu + pl) / 2

    current_price = df_4h["close"].iloc[-1]

    # 成交量檢查
    vol_ma = df_4h["volume"].rolling(window=20).mean().iloc[-1]
    current_vol = df_4h["volume"].iloc[-1]

    # 判定進場訊號
    if current_price <= p_mid and current_vol < vol_ma * EXIT_VOLUME_THRESHOLD:
        # 計算風控參數
        p_start = current_price
        p_stop = pl * 0.995  # 0.5% 安全緩衝

        return {
            "symbol": symbol,
            "signal_type": "MODULE_B",
            "direction": "LONG",  # 只做多（網格下方止跌）
            "entry_price": p_start,
            "pu": pu,
            "pl": pl,
            "p_stop": p_stop,
            "confidence": min(
                100,
                ((vol_ma / (current_vol + 1e-8)) - 1) * 50 + 50,
            ),
            "adx_1d": regime["adx_1d"],
            "adx_4h": df_4h["adx"].iloc[-1],
            "volume_ratio": current_vol / (vol_ma + 1e-8),
            "timestamp": datetime.now(),
        }

    return None


def check_black_swan(symbol: str) -> Optional[Dict]:
    """檢測黑天鵝事件（15M 波幅突增）"""
    df_15m = get_market_klines(symbol, "15m", limit=200)
    if df_15m is None or len(df_15m) < 50:
        return None

    df_15m = calculate_adx(df_15m)

    atr_current = df_15m["atr"].iloc[-1]
    atr_avg = df_15m["atr"].tail(100).mean()

    multiplier = atr_current / (atr_avg + 1e-8)

    if multiplier > ATR_MULTIPLIER:
        return {
            "symbol": symbol,
            "event": "BLACK_SWAN_DETECTED",
            "atr_current": atr_current,
            "atr_avg": atr_avg,
            "multiplier": multiplier,
            "timestamp": datetime.now(),
        }

    return None


def format_signal_message(signal: Dict) -> str:
    """格式化訊號信息為文字"""
    if signal["signal_type"] == "MODULE_A":
        return (
            f"🎯 **Module A 趨勢波段訊號**\n"
            f"交易對: {signal['symbol']}\n"
            f"方向: {'🟢 做多' if signal['direction'] == 'LONG' else '🔴 做空'}\n"
            f"進場價: ${signal['entry_price']:.2f}\n"
            f"止損價: ${signal['stop_loss']:.2f}\n"
            f"信心度: {signal['confidence']:.1f}%\n"
            f"1D ADX: {signal['adx_1d']:.1f}\n"
            f"4H ADX: {signal['adx_4h']:.1f}\n"
            f"成交量倍數: {signal['volume_ratio']:.2f}x\n"
            f"時間: {signal['timestamp'].strftime('%Y-%m-%d %H:%M:%S')}"
        )

    elif signal["signal_type"] == "MODULE_B":
        return (
            f"📊 **Module B 網格交易訊號**\n"
            f"交易對: {signal['symbol']}\n"
            f"進場價: ${signal['entry_price']:.2f}\n"
            f"箱體上限 (Pu): ${signal['pu']:.2f}\n"
            f"箱體下限 (Pl): ${signal['pl']:.2f}\n"
            f"止損價: ${signal['p_stop']:.2f}\n"
            f"信心度: {signal['confidence']:.1f}%\n"
            f"1D ADX: {signal['adx_1d']:.1f}\n"
            f"4H ADX: {signal['adx_4h']:.1f}\n"
            f"成交量倍數: {signal['volume_ratio']:.2f}x\n"
            f"時間: {signal['timestamp'].strftime('%Y-%m-%d %H:%M:%S')}"
        )

    return ""


def run_monitor(interval: int = 300):
    """
    持續監控所有交易對

    Args:
        interval: 檢查間隔（秒），預設 5 分鐘
    """
    logger.info("=" * 60)
    logger.info("🚀 實時市場監控機器人啟動")
    logger.info("=" * 60)
    logger.info(f"監控交易對: {', '.join(WATCH_PAIRS)}")
    logger.info(f"檢查間隔: {interval} 秒")
    logger.info("=" * 60)

    iteration = 0

    try:
        while True:
            iteration += 1
            current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            logger.info(f"\n[迭代 #{iteration}] 掃描時間: {current_time}")

            signals = []
            anomalies = []

            for symbol in WATCH_PAIRS:
                # 檢測 Module A 訊號
                sig_a = detect_module_a_signal(symbol)
                if sig_a:
                    signals.append(sig_a)
                    logger.info(f"  ✅ {symbol}: Module A 訊號檢測到！")

                # 檢測 Module B 訊號
                sig_b = detect_module_b_signal(symbol)
                if sig_b:
                    signals.append(sig_b)
                    logger.info(f"  ✅ {symbol}: Module B 訊號檢測到！")

                # 檢測黑天鵝
                swan = check_black_swan(symbol)
                if swan:
                    anomalies.append(swan)
                    logger.warning(
                        f"  ⚠️ {symbol}: 黑天鵝事件！"
                        f"波幅倍數 {swan['multiplier']:.2f}x"
                    )

            # 輸出訊號並發送 Discord 通知
            if signals:
                logger.info(f"\n{'=' * 60}")
                logger.info(f"🎯 檢測到 {len(signals)} 個訊號")
                logger.info("=" * 60)
                for signal in signals:
                    message = format_signal_message(signal)
                    logger.info(f"\n{message}")

                    # 發送 Discord 通知
                    if DISCORD_TOKEN and DISCORD_SIGNAL_CHANNEL:
                        try:
                            if signal["signal_type"] == "MODULE_A":
                                send_module_a_signal(
                                    token=DISCORD_TOKEN,
                                    channel_id=DISCORD_SIGNAL_CHANNEL,
                                    symbol=signal['symbol'],
                                    direction=signal['direction'],
                                    entry_price=signal['entry_price'],
                                    stop_loss=signal['stop_loss'],
                                    confidence=signal['confidence'],
                                    adx_1d=signal['adx_1d'],
                                    adx_4h=signal['adx_4h'],
                                    volume_ratio=signal['volume_ratio'],
                                )
                            elif signal["signal_type"] == "MODULE_B":
                                send_module_b_signal(
                                    token=DISCORD_TOKEN,
                                    channel_id=DISCORD_SIGNAL_CHANNEL,
                                    symbol=signal['symbol'],
                                    entry_price=signal['entry_price'],
                                    pu=signal['pu'],
                                    pl=signal['pl'],
                                    p_stop=signal['p_stop'],
                                    n=int(signal.get('n', 50)),
                                    l=signal.get('l', 1.0),
                                    margin=signal.get('margin', 100),
                                    confidence=signal['confidence'],
                                    adx_1d=signal['adx_1d'],
                                    volume_ratio=signal['volume_ratio'],
                                )
                        except Exception as e:
                            logger.error(f"Discord 通知發送失敗: {e}")

            # 輸出異常並發送警告
            if anomalies:
                logger.warning(f"\n{'=' * 60}")
                logger.warning(f"⚠️ 檢測到 {len(anomalies)} 個異常")
                logger.warning("=" * 60)
                for anom in anomalies:
                    logger.warning(
                        f"  {anom['symbol']}: {anom['event']} "
                        f"(倍數: {anom['multiplier']:.2f}x)"
                    )

                # 發送黑天鵝警告
                if DISCORD_TOKEN and DISCORD_WARNING_CHANNEL:
                    try:
                        symbols = [a['symbol'].replace('_USDT', '').replace('USDT', '') for a in anomalies]
                        send_black_swan_warning(
                            token=DISCORD_TOKEN,
                            channel_id=DISCORD_WARNING_CHANNEL,
                            symbols=symbols,
                            details=f"發現 {len(anomalies)} 個交易對異常波幅"
                        )
                    except Exception as e:
                        logger.error(f"Discord 警告發送失敗: {e}")

            # 等待下一次掃描
            logger.info(f"\n⏳ 等待 {interval} 秒後進行下一次掃描...")
            time.sleep(interval)

    except KeyboardInterrupt:
        logger.info("\n\n❌ 監控機器人已停止")
    except Exception as e:
        logger.error(f"\n❌ 發生錯誤: {e}", exc_info=True)


if __name__ == "__main__":
    # 立即運行一次掃描（用於測試）
    logger.info("\n" + "=" * 60)
    logger.info("🔍 執行首次掃描...")
    logger.info("=" * 60)

    for symbol in WATCH_PAIRS[:2]:  # 只測試 BTC 和 ETH
        logger.info(f"\n【{symbol}】")

        # 分析市場狀態
        regime = analyze_market_regime(symbol)
        logger.info(f"  市場狀態: {regime['regime']}")
        adx_1d_str = f"{regime['adx_1d']:.2f}" if regime['adx_1d'] else 'N/A'
        adx_4h_str = f"{regime['adx_4h']:.2f}" if regime['adx_4h'] else 'N/A'
        logger.info(f"  1D ADX: {adx_1d_str}")
        logger.info(f"  4H ADX: {adx_4h_str}")

        # 檢測訊號
        sig_a = detect_module_a_signal(symbol)
        if sig_a:
            logger.info(f"  ✅ Module A 訊號: {sig_a['direction']}")

        sig_b = detect_module_b_signal(symbol)
        if sig_b:
            logger.info(f"  ✅ Module B 訊號: 進場價 ${sig_b['entry_price']:.2f}")

        # 檢測黑天鵝
        swan = check_black_swan(symbol)
        if swan:
            logger.warning(f"  ⚠️ 黑天鵝: 波幅倍數 {swan['multiplier']:.2f}x")

    logger.info("\n" + "=" * 60)
    logger.info("✅ 首次掃描完成")
    logger.info("=" * 60)

    # 取消下面這行註釋可啟動持續監控
    # run_monitor(interval=300)
