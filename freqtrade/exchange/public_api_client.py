"""
公開 REST API 客戶端 - 派網和幣安
無需認證，直接拉取市場數據
"""

import requests
import time
from typing import Dict, List, Optional, Tuple
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

# 時間框架對應的毫秒數
TIMEFRAME_MS = {
    "1m": 60 * 1000,
    "5m": 5 * 60 * 1000,
    "15m": 15 * 60 * 1000,
    "30m": 30 * 60 * 1000,
    "1h": 60 * 60 * 1000,
    "4h": 4 * 60 * 60 * 1000,
    "1d": 24 * 60 * 60 * 1000,
}


class BinancePublicAPI:
    """幣安公開 API（無需金鑰）"""

    BASE_URL = "https://api.binance.com/api/v3"
    SPOT_BASE = "https://api.binance.com/api/v3"
    FUTURES_BASE = "https://fapi.binance.com/fapi/v1"

    @staticmethod
    def get_klines(
        symbol: str,
        interval: str,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
        limit: int = 1000,
    ) -> List[List]:
        """
        獲取 K 線數據（現貨）

        Args:
            symbol: 交易對，如 "BTCUSDT"
            interval: 時間框架，如 "15m", "4h", "1d"
            start_time: 開始時間戳（毫秒）
            end_time: 結束時間戳（毫秒）
            limit: 返回條數（最多 1000）

        Returns:
            K 線列表，每條為 [open_time, open, high, low, close, volume, ...]
        """
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit,
        }

        if start_time:
            params["startTime"] = start_time
        if end_time:
            params["endTime"] = end_time

        try:
            response = requests.get(
                f"{BinancePublicAPI.SPOT_BASE}/klines",
                params=params,
                timeout=10,
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            logger.error(f"[Binance] K線獲取失敗: {symbol} {interval} - {e}")
            return []

    @staticmethod
    def get_ticker(symbol: str) -> Optional[Dict]:
        """獲取當前行情（即時價格、成交量等）"""
        try:
            response = requests.get(
                f"{BinancePublicAPI.SPOT_BASE}/ticker/24hr",
                params={"symbol": symbol},
                timeout=10,
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            logger.error(f"[Binance] Ticker 獲取失敗: {symbol} - {e}")
            return None

    @staticmethod
    def get_order_book(symbol: str, limit: int = 5) -> Optional[Dict]:
        """獲取訂單簿（買一賣一等）"""
        try:
            response = requests.get(
                f"{BinancePublicAPI.SPOT_BASE}/depth",
                params={"symbol": symbol, "limit": limit},
                timeout=10,
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            logger.error(f"[Binance] 訂單簿獲取失敗: {symbol} - {e}")
            return None

    @staticmethod
    def get_bid_ask_spread(symbol: str) -> Optional[float]:
        """計算買賣價差（百分比）"""
        orderbook = BinancePublicAPI.get_order_book(symbol, limit=1)
        if not orderbook or not orderbook.get("bids") or not orderbook.get("asks"):
            return None

        bid = float(orderbook["bids"][0][0])
        ask = float(orderbook["asks"][0][0])
        spread = ((ask - bid) / bid) * 100

        return spread

    @staticmethod
    def get_24h_volume(symbol: str) -> Optional[float]:
        """獲取 24 小時成交量（USDT）"""
        ticker = BinancePublicAPI.get_ticker(symbol)
        if ticker:
            return float(ticker.get("quoteAssetVolume", 0))
        return None


class PionexPublicAPI:
    """
    派網公開 API（無需金鑰）

    文檔: https://www.pionex.com/docs/api-docs
    注意：派網 API 端點結構可能與幣安不同，請根據文檔調整
    """

    BASE_URL = "https://api.pionex.com"

    @staticmethod
    def get_klines(
        symbol: str,
        interval: str,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
        limit: int = 100,
    ) -> List[Dict]:
        """
        獲取 K 線數據（根據派網 API 文檔調整）

        Args:
            symbol: 交易對格式（根據派網文檔，可能是 "BTC_USDT" 或其他格式）
            interval: 時間框架（根據派網文檔，格式可能不同）
            start_time: 開始時間戳
            end_time: 結束時間戳
            limit: 返回條數

        Returns:
            K 線列表
        """
        logger.warning(
            "[Pionex] 派網 API 端點需要根據官方文檔調整。"
            "請參考: https://www.pionex.com/docs/api-docs"
        )
        return []

    @staticmethod
    def get_ticker(symbol: str) -> Optional[Dict]:
        """獲取當前行情（需根據派網文檔調整）"""
        logger.warning("[Pionex] 方法未實現，請根據官方 API 文檔提供端點")
        return None

    @staticmethod
    def get_order_book(symbol: str, limit: int = 20) -> Optional[Dict]:
        """獲取訂單簿（需根據派網文檔調整）"""
        logger.warning("[Pionex] 方法未實現，請根據官方 API 文檔提供端點")
        return None

    @staticmethod
    def get_bid_ask_spread(symbol: str) -> Optional[float]:
        """計算買賣價差（%）"""
        return None

    @staticmethod
    def get_24h_volume(symbol: str) -> Optional[float]:
        """獲取 24 小時成交量（USDT）"""
        return None

    @staticmethod
    def get_funding_rate(symbol: str) -> Optional[Dict]:
        """獲取資金費率（合約）"""
        logger.warning("[Pionex] 方法未實現，請根據官方 API 文檔提供端點")
        return None


class MarketDataAggregator:
    """市場數據聚合器 - 統一派網和幣安的數據格式"""

    @staticmethod
    def get_klines_unified(
        exchange: str,
        symbol: str,
        timeframe: str,
        limit: int = 100,
    ) -> List[Dict]:
        """
        統一接口獲取 K 線（支援派網和幣安）

        Args:
            exchange: "binance" 或 "pionex"
            symbol: 交易對（"BTCUSDT" for Binance, "BTC_USDT" for Pionex）
            timeframe: "15m", "4h", "1d"
            limit: 返回條數

        Returns:
            標準化 K 線列表 [{"time": ts, "open": ..., "high": ..., ...}, ...]
        """
        if exchange.lower() == "binance":
            klines = BinancePublicAPI.get_klines(symbol, timeframe, limit=limit)
            return [
                {
                    "time": int(k[0] / 1000),  # 轉換為秒
                    "open": float(k[1]),
                    "high": float(k[2]),
                    "low": float(k[3]),
                    "close": float(k[4]),
                    "volume": float(k[7]),
                    "trades": int(k[8]),
                }
                for k in klines
            ]

        elif exchange.lower() == "pionex":
            klines = PionexPublicAPI.get_klines(symbol, timeframe, limit=limit)
            return [
                {
                    "time": int(k["time"]),
                    "open": float(k["open"]),
                    "high": float(k["high"]),
                    "low": float(k["low"]),
                    "close": float(k["close"]),
                    "volume": float(k["volume"]),
                    "trades": int(k.get("trades", 0)),
                }
                for k in klines
            ]

        else:
            logger.error(f"不支援的交易所: {exchange}")
            return []

    @staticmethod
    def get_current_price(exchange: str, symbol: str) -> Optional[float]:
        """獲取當前價格"""
        if exchange.lower() == "binance":
            ticker = BinancePublicAPI.get_ticker(symbol)
            if ticker:
                return float(ticker.get("lastPrice", 0))

        elif exchange.lower() == "pionex":
            ticker = PionexPublicAPI.get_ticker(symbol)
            if ticker:
                return float(ticker.get("lastPrice", 0))

        return None

    @staticmethod
    def get_bid_ask_spread(exchange: str, symbol: str) -> Optional[float]:
        """獲取買賣價差（%）"""
        if exchange.lower() == "binance":
            return BinancePublicAPI.get_bid_ask_spread(symbol)
        elif exchange.lower() == "pionex":
            return PionexPublicAPI.get_bid_ask_spread(symbol)
        return None

    @staticmethod
    def get_24h_volume(exchange: str, symbol: str) -> Optional[float]:
        """獲取 24 小時成交量"""
        if exchange.lower() == "binance":
            return BinancePublicAPI.get_24h_volume(symbol)
        elif exchange.lower() == "pionex":
            return PionexPublicAPI.get_24h_volume(symbol)
        return None


# ════════ 便利函式 ════════


def fetch_binance_klines(symbol: str, timeframe: str, limit: int = 100) -> List[Dict]:
    """快速獲取幣安 K 線"""
    return MarketDataAggregator.get_klines_unified("binance", symbol, timeframe, limit)


def fetch_pionex_klines(symbol: str, timeframe: str, limit: int = 100) -> List[Dict]:
    """快速獲取派網 K 線"""
    return MarketDataAggregator.get_klines_unified("pionex", symbol, timeframe, limit)


def get_price(exchange: str, symbol: str) -> Optional[float]:
    """快速獲取當前價格"""
    return MarketDataAggregator.get_current_price(exchange, symbol)


def get_spread(exchange: str, symbol: str) -> Optional[float]:
    """快速獲取價差"""
    return MarketDataAggregator.get_bid_ask_spread(exchange, symbol)


if __name__ == "__main__":
    # ════════ 測試用例 ════════
    logging.basicConfig(level=logging.INFO)

    print("═" * 50)
    print("🔵 幣安 API 測試")
    print("═" * 50)

    # 獲取 BTC/USDT 15m K線
    print("\n📊 BTC/USDT 15m K線（最新 5 根）:")
    binance_klines = fetch_binance_klines("BTCUSDT", "15m", limit=5)
    for kline in binance_klines[-5:]:
        print(
            f"  時間: {datetime.fromtimestamp(kline['time']).strftime('%Y-%m-%d %H:%M')} | "
            f"開: {kline['open']:.2f} | 高: {kline['high']:.2f} | "
            f"低: {kline['low']:.2f} | 收: {kline['close']:.2f}"
        )

    # 獲取當前價格
    print("\n💰 BTC/USDT 當前價格:")
    price = get_price("binance", "BTCUSDT")
    if price:
        print(f"  ${price:.2f}")

    # 獲取買賣價差
    print("\n📈 BTC/USDT 買賣價差:")
    spread = get_spread("binance", "BTCUSDT")
    if spread:
        print(f"  {spread:.4f}%")

    # 獲取 24 小時成交量
    print("\n📊 BTC/USDT 24h 成交量:")
    volume = get_price("binance", "BTCUSDT")
    if volume:
        print(f"  ${volume:,.0f}")

    print("\n" + "═" * 50)
    print("🟠 派網 API 測試")
    print("═" * 50)

    # 獲取 BTC/USDT 15m K線（注意派網用下劃線）
    print("\n📊 BTC_USDT 15m K線（最新 5 根）:")
    pionex_klines = fetch_pionex_klines("BTC_USDT", "15m", limit=5)
    for kline in pionex_klines[-5:]:
        print(
            f"  時間: {datetime.fromtimestamp(kline['time']).strftime('%Y-%m-%d %H:%M')} | "
            f"開: {kline['open']:.2f} | 高: {kline['high']:.2f} | "
            f"低: {kline['low']:.2f} | 收: {kline['close']:.2f}"
        )

    # 獲取當前價格
    print("\n💰 BTC_USDT 當前價格:")
    price = get_price("pionex", "BTC_USDT")
    if price:
        print(f"  ${price:.2f}")

    # 獲取買賣價差
    print("\n📈 BTC_USDT 買賣價差:")
    spread = get_spread("pionex", "BTC_USDT")
    if spread:
        print(f"  {spread:.4f}%")

    print("\n✅ API 測試完成！")
