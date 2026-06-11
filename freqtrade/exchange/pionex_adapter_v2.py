"""
派網公開 API 客戶端 - 完整實現
根據派網官方 REST K線 API 規格書實現

API 規格：
- Endpoint: GET https://api.pionex.com/api/v1/market/klines
- 無需認證
- Rate Limit: 100 requests per 10 seconds per IP
- Max records per request: 500
- History limit: ~10,000 records
"""

import requests
import logging
from typing import Dict, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class PionexPublicAPI:
    """派網公開 API（無需認證）"""

    BASE_URL = "https://api.pionex.com"
    TIMEOUT = 10
    MAX_KLINES_PER_REQUEST = 500  # API 單次最多 500 條

    # ════════ API 端點 ════════
    SYMBOLS_ENDPOINT = "/api/v1/common/symbols"  # 獲取交易對信息
    DEPTH_ENDPOINT = "/api/v1/market/depth"  # 獲取訂單簿
    KLINES_ENDPOINT = "/api/v1/market/klines"  # 獲取 K線（REST）
    TICKER_ENDPOINT = "/api/v1/market/ticker"  # 獲取行情

    # ════════ Interval 映射 ════════
    # 派網支援的 K線週期格式
    INTERVAL_MAP = {
        "1m": "1M",
        "5m": "5M",
        "15m": "15M",
        "30m": "30M",
        "1h": "60M",
        "4h": "4H",
        "8h": "8H",
        "12h": "12H",
        "1d": "1D",
        "1w": "1W",
        "1M": "1M",
        "1mo": "m",
    }

    # ════════ Symbol 格式轉換 ════════
    @staticmethod
    def convert_symbol(symbol: str) -> str:
        """轉換幣安格式 (BTCUSDT) 為派網格式 (BTC_USDT)"""
        if "_" not in symbol and len(symbol) > 4:
            # 支援的引用幣列表
            for quote in ["USDT", "USDC", "BUSD", "TUSD", "USDP", "ETH", "BTC"]:
                if symbol.endswith(quote):
                    base = symbol[: -len(quote)]
                    return f"{base}_{quote}"
        return symbol

    @classmethod
    def convert_interval(cls, interval: str) -> str:
        """轉換時間框架格式到派網格式"""
        return cls.INTERVAL_MAP.get(interval.lower(), interval.upper())

    @classmethod
    def get_symbols(cls) -> List[Dict]:
        """獲取所有交易對信息"""
        try:
            response = requests.get(
                f"{cls.BASE_URL}{cls.SYMBOLS_ENDPOINT}",
                timeout=cls.TIMEOUT,
            )
            response.raise_for_status()
            data = response.json()

            if data.get("result"):
                return data.get("data", {}).get("symbols", [])
            else:
                logger.error(f"[Pionex] 獲取交易對失敗: {data.get('msg')}")
                return []

        except Exception as e:
            logger.error(f"[Pionex] 獲取交易對失敗: {e}")
            return []

    @classmethod
    def get_klines(
        cls,
        symbol: str,
        interval: str,
        limit: int = 100,
        end_time: Optional[int] = None,
    ) -> List[Dict]:
        """
        獲取 K 線數據（派網 REST API）

        Args:
            symbol: 交易對（如 "BTCUSDT" 或 "BTC_USDT"）
            interval: 時間框架（1m, 5m, 15m, 30m, 1h, 4h, 8h, 12h, 1d, 1w, 1M, 1mo）
            limit: 返回條數（1-500，預設 100）
            end_time: 結束時間戳（毫秒，不填則為當前時間）

        Returns:
            標準化 K線列表，每條為 {
                "time": timestamp_seconds,
                "open": float,
                "high": float,
                "low": float,
                "close": float,
                "volume": float,
            }
        """
        symbol = cls.convert_symbol(symbol)
        interval = cls.convert_interval(interval)
        limit = min(max(limit, 1), cls.MAX_KLINES_PER_REQUEST)  # 限制在 1-500

        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit,
        }

        if end_time:
            params["endTime"] = end_time

        try:
            response = requests.get(
                f"{cls.BASE_URL}{cls.KLINES_ENDPOINT}",
                params=params,
                timeout=cls.TIMEOUT,
            )
            response.raise_for_status()
            data = response.json()

            if not data.get("result"):
                logger.error(
                    f"[Pionex] K線獲取失敗 ({symbol} {interval}): "
                    f"{data.get('msg', 'Unknown error')}"
                )
                return []

            klines_raw = data.get("data", {}).get("klines", [])

            # 標準化 K線格式
            normalized = []
            for k in klines_raw:
                try:
                    normalized.append({
                        "time": int(k.get("time", 0)) // 1000,  # 毫秒 → 秒
                        "open": float(k.get("open", 0)),
                        "high": float(k.get("high", 0)),
                        "low": float(k.get("low", 0)),
                        "close": float(k.get("close", 0)),
                        "volume": float(k.get("volume", 0)),
                    })
                except (ValueError, TypeError) as e:
                    logger.warning(f"[Pionex] K線解析警告: {e}")
                    continue

            return normalized

        except requests.RequestException as e:
            logger.error(f"[Pionex] K線獲取失敗 ({symbol} {interval}): {e}")
            return []

    @classmethod
    def get_order_book(cls, symbol: str, limit: int = 20) -> Optional[Dict]:
        """
        獲取訂單簿深度

        Args:
            symbol: 交易對
            limit: 深度層級（預設 20）

        Returns:
            訂單簿結構：{"bids": [...], "asks": [...]}
        """
        symbol = cls.convert_symbol(symbol)

        try:
            response = requests.get(
                f"{cls.BASE_URL}{cls.DEPTH_ENDPOINT}",
                params={"symbol": symbol, "limit": limit},
                timeout=cls.TIMEOUT,
            )
            response.raise_for_status()
            data = response.json()

            if not data.get("result"):
                logger.error(f"[Pionex] 訂單簿獲取失敗 ({symbol}): {data.get('msg')}")
                return None

            book = data.get("data", {})

            return {
                "bids": [[float(b[0]), float(b[1])] for b in book.get("bids", [])],
                "asks": [[float(a[0]), float(a[1])] for a in book.get("asks", [])],
            }

        except Exception as e:
            logger.error(f"[Pionex] 訂單簿獲取失敗 ({symbol}): {e}")
            return None

    @classmethod
    def get_bid_ask_spread(cls, symbol: str) -> Optional[float]:
        """
        計算買賣價差（百分比）

        Args:
            symbol: 交易對

        Returns:
            價差百分比（e.g., 0.05 for 0.05%）
        """
        orderbook = cls.get_order_book(symbol, limit=1)
        if not orderbook or not orderbook.get("bids") or not orderbook.get("asks"):
            return None

        bid = float(orderbook["bids"][0][0])
        ask = float(orderbook["asks"][0][0])
        spread = ((ask - bid) / bid) * 100

        return spread

    @classmethod
    def get_ticker(cls, symbol: str) -> Optional[Dict]:
        """獲取 24 小時行情數據（注：派網文檔未明確列出 ticker 端點，此為預留）"""
        symbol = cls.convert_symbol(symbol)

        try:
            response = requests.get(
                f"{cls.BASE_URL}{cls.TICKER_ENDPOINT}",
                params={"symbol": symbol},
                timeout=cls.TIMEOUT,
            )
            response.raise_for_status()
            data = response.json()

            if data.get("result"):
                return data.get("data")
            else:
                logger.warning(f"[Pionex] Ticker 獲取失敗: {data.get('msg')}")
                return None

        except Exception as e:
            logger.warning(f"[Pionex] Ticker 獲取失敗: {e}")
            return None

    @classmethod
    def get_24h_volume(cls, symbol: str) -> Optional[float]:
        """獲取 24 小時成交量"""
        ticker = cls.get_ticker(symbol)
        if ticker:
            try:
                return float(ticker.get("quoteAssetVolume", 0))
            except (ValueError, TypeError):
                return None
        return None

    @classmethod
    def get_current_price(cls, symbol: str) -> Optional[float]:
        """獲取當前價格"""
        # 通過訂單簿的中間價估算
        orderbook = cls.get_order_book(symbol, limit=1)
        if orderbook and orderbook.get("bids") and orderbook.get("asks"):
            bid = float(orderbook["bids"][0][0])
            ask = float(orderbook["asks"][0][0])
            return (bid + ask) / 2
        return None


class MarketDataAggregator:
    """市場數據聚合器 - 統一派網和幣安的數據接口"""

    @staticmethod
    def get_klines_unified(
        exchange: str,
        symbol: str,
        timeframe: str,
        limit: int = 100,
    ) -> List[Dict]:
        """統一接口獲取 K線"""
        if exchange.lower() == "pionex":
            return PionexPublicAPI.get_klines(symbol, timeframe, limit)
        else:
            logger.error(f"不支援的交易所: {exchange}")
            return []

    @staticmethod
    def get_bid_ask_spread(exchange: str, symbol: str) -> Optional[float]:
        """獲取買賣價差"""
        if exchange.lower() == "pionex":
            return PionexPublicAPI.get_bid_ask_spread(symbol)
        return None

    @staticmethod
    def get_current_price(exchange: str, symbol: str) -> Optional[float]:
        """獲取當前價格"""
        if exchange.lower() == "pionex":
            return PionexPublicAPI.get_current_price(symbol)
        return None


# ════════ 測試和便利函式 ════════

def test_pionex_api():
    """測試派網 API 連接"""
    logging.basicConfig(level=logging.INFO)

    print("\n" + "=" * 70)
    print("🟠 派網 (Pionex) API 連接測試")
    print("=" * 70)

    # 1. 獲取交易對信息
    print("\n1️⃣  獲取交易對信息...")
    symbols = PionexPublicAPI.get_symbols()
    if symbols:
        print(f"   ✅ 成功獲取 {len(symbols)} 個交易對")
        # 顯示前 5 個
        for s in symbols[:5]:
            print(f"     - {s.get('symbol')}: {s.get('type')}")
    else:
        print("   ❌ 獲取失敗")

    # 2. 獲取 K線
    print("\n2️⃣  獲取 BTC_USDT 15m K線...")
    klines = PionexPublicAPI.get_klines("BTCUSDT", "15m", limit=5)
    if klines:
        print(f"   ✅ 成功獲取 {len(klines)} 根 K線")
        for k in klines[-3:]:
            time_str = datetime.fromtimestamp(k["time"]).strftime("%Y-%m-%d %H:%M")
            print(
                f"     {time_str} | O:{k['open']:>8.2f} H:{k['high']:>8.2f} "
                f"L:{k['low']:>8.2f} C:{k['close']:>8.2f}"
            )
    else:
        print("   ❌ 獲取失敗")

    # 3. 獲取訂單簿
    print("\n3️⃣  獲取 BTC_USDT 訂單簿...")
    orderbook = PionexPublicAPI.get_order_book("BTCUSDT", limit=5)
    if orderbook:
        print("   ✅ 成功獲取訂單簿")
        print(f"     最優買價: {orderbook['bids'][0][0]}")
        print(f"     最優賣價: {orderbook['asks'][0][0]}")
    else:
        print("   ❌ 獲取失敗")

    # 4. 獲取買賣價差
    print("\n4️⃣  計算買賣價差...")
    spread = PionexPublicAPI.get_bid_ask_spread("BTCUSDT")
    if spread is not None:
        print(f"   ✅ BTC_USDT 買賣價差: {spread:.6f}%")
    else:
        print("   ❌ 計算失敗")

    # 5. 獲取當前價格
    print("\n5️⃣  獲取當前價格...")
    price = PionexPublicAPI.get_current_price("BTCUSDT")
    if price:
        print(f"   ✅ BTC_USDT 當前價格: ${price:,.2f}")
    else:
        print("   ❌ 獲取失敗")

    print("\n" + "=" * 70)
    print("✅ 派網 API 測試完成")
    print("=" * 70)


if __name__ == "__main__":
    test_pionex_api()
