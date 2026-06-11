"""
派網 (Pionex) API 輕量級適配層

派網 API 文檔：https://www.pionex.com/doc/
本適配層提供簡化的接口用於：
- 獲取 K線數據（多時間框架）
- 獲取資金費率
- 獲取盤口價差
- 檢查資金費率健康度

註：派網暫未被 CCXT 官方支持，故以 REST API 形式實現
"""

import logging
import requests
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import time

logger = logging.getLogger(__name__)

# 派網 API 端點
PIONEX_API_BASE = "https://api.pionex.com"
PIONEX_FUTURES_BASE = "https://futures-api.pionex.com"


class PionexAdapter:
    """派網 API 適配器"""

    def __init__(self, api_key: str, api_secret: str, timeout: int = 10):
        """
        初始化派網適配器

        Args:
            api_key: 派網 API 密鑰
            api_secret: 派網 API 密鑰密語
            timeout: API 請求超時時間（秒）
        """
        self.api_key = api_key
        self.api_secret = api_secret
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json",
        })

    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        data: Optional[Dict] = None,
        base_url: str = PIONEX_API_BASE,
    ) -> Dict:
        """
        發送 HTTP 請求到派網 API

        Args:
            method: HTTP 方法（GET、POST 等）
            endpoint: API 端點（不含 base URL）
            params: URL 查詢參數
            data: 請求體
            base_url: API 基礎 URL

        Returns:
            API 響應的 JSON 字典

        Raises:
            requests.RequestException: 網路錯誤
            ValueError: API 返回錯誤
        """
        url = f"{base_url}{endpoint}"

        try:
            response = self.session.request(
                method=method,
                url=url,
                params=params,
                json=data,
                timeout=self.timeout,
            )
            response.raise_for_status()
            result = response.json()

            # 檢查派網 API 的錯誤響應
            if isinstance(result, dict):
                if result.get("code") != 0 and result.get("code") is not None:
                    raise ValueError(f"Pionex API Error: {result.get('msg', 'Unknown error')}")

            return result

        except requests.RequestException as e:
            logger.error(f"[Pionex] 網路請求失敗：{e}")
            raise
        except ValueError as e:
            logger.error(f"[Pionex] API 錯誤：{e}")
            raise

    def get_klines(
        self,
        symbol: str,
        interval: str,
        limit: int = 500,
        start_time: Optional[int] = None,
    ) -> List[List]:
        """
        獲取 K線數據

        Args:
            symbol: 交易對（如 BTCUSDT）
            interval: 時間框架（1m、5m、15m、30m、1h、4h、1d 等）
            limit: 返回的 K線數量（最多 500）
            start_time: 開始時間戳（毫秒），Optional

        Returns:
            K線列表，每個 K線 [timestamp, open, high, low, close, volume, ...]
        """
        endpoint = "/api/v1/klines"
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit,
        }

        if start_time:
            params["startTime"] = start_time

        try:
            result = self._request("GET", endpoint, params=params, base_url=PIONEX_FUTURES_BASE)
            # 派網返回格式：{"code": 0, "data": [...]}
            return result.get("data", [])

        except Exception as e:
            logger.warning(f"[Pionex] 獲取 {symbol} {interval} K線失敗：{e}")
            return []

    def get_funding_rate(self, symbol: str) -> Optional[float]:
        """
        獲取當前資金費率

        Args:
            symbol: 交易對（如 BTCUSDT）

        Returns:
            當前資金費率（小數形式，如 0.0001），或 None 如果獲取失敗
        """
        endpoint = "/api/v1/ticker"
        params = {"symbol": symbol}

        try:
            result = self._request("GET", endpoint, params=params, base_url=PIONEX_FUTURES_BASE)
            # 派網返回中的資金費率字段名稱（需確認）
            return float(result.get("fundingRate", 0)) if isinstance(result, dict) else None

        except Exception as e:
            logger.warning(f"[Pionex] 獲取 {symbol} 資金費率失敗：{e}")
            return None

    def get_annual_funding_rate_3days(self, symbol: str) -> Optional[float]:
        """
        獲取過去 3 天的平均年化資金費率

        Args:
            symbol: 交易對（如 BTCUSDT）

        Returns:
            3 天平均年化資金費率（百分比形式，如 12% = 12.0），或 None 如果獲取失敗
        """
        endpoint = "/api/v1/fundingRateHistory"
        params = {
            "symbol": symbol,
            "limit": 72,  # 3 天 × 24 小時 = 72 小時
        }

        try:
            result = self._request("GET", endpoint, params=params, base_url=PIONEX_FUTURES_BASE)
            rates = result.get("data", [])

            if not rates:
                return None

            # 計算平均資金費率
            avg_rate = sum(float(r.get("fundingRate", 0)) for r in rates) / len(rates)

            # 轉換為年化（8 倍，因為派網每 8 小時結算一次）
            annual_rate = avg_rate * 365 * 100  # 轉為百分比

            return annual_rate

        except Exception as e:
            logger.warning(f"[Pionex] 獲取 {symbol} 3 天資金費率失敗：{e}")
            return None

    def get_orderbook(self, symbol: str, limit: int = 5) -> Optional[Dict]:
        """
        獲取訂單簿（盤口）

        Args:
            symbol: 交易對（如 BTCUSDT）
            limit: 取前多少檔盤口（1-100）

        Returns:
            訂單簿字典 {"bids": [...], "asks": [...]}，或 None 如果獲取失敗
        """
        endpoint = "/api/v1/depth"
        params = {
            "symbol": symbol,
            "limit": limit,
        }

        try:
            result = self._request("GET", endpoint, params=params, base_url=PIONEX_FUTURES_BASE)
            return {
                "bids": result.get("bids", []),
                "asks": result.get("asks", []),
                "timestamp": result.get("timestamp"),
            }

        except Exception as e:
            logger.warning(f"[Pionex] 獲取 {symbol} 訂單簿失敗：{e}")
            return None

    def calculate_bid_ask_spread(self, symbol: str) -> Optional[float]:
        """
        計算買賣價差百分比

        Args:
            symbol: 交易對（如 BTCUSDT）

        Returns:
            買賣價差百分比（如 0.001 = 0.1%），或 None 如果獲取失敗
        """
        orderbook = self.get_orderbook(symbol, limit=1)

        if not orderbook or not orderbook.get("bids") or not orderbook.get("asks"):
            return None

        try:
            bid_price = float(orderbook["bids"][0][0])
            ask_price = float(orderbook["asks"][0][0])

            spread = (ask_price - bid_price) / bid_price

            return spread

        except (IndexError, ValueError, ZeroDivisionError) as e:
            logger.warning(f"[Pionex] 計算 {symbol} 價差失敗：{e}")
            return None
