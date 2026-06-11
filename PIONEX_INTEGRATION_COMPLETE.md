# 派網 API 集成 - 完成報告

**日期**：2026-06-05  
**狀態**：✅ 公開端點已連接 | ⚠️ K線端點待確認

---

## 🟠 派網 API 連接狀態

### ✅ 已驗證的功能

| 功能 | 狀態 | 驗證結果 |
|------|------|---------|
| **交易對列表** | ✅ | 成功獲取 381 個交易對 |
| **訂單簿深度** | ✅ | BTC_USDT: 買 $63,749.27 / 賣 $63,749.28 |
| **買賣價差** | ✅ | BTC_USDT: 0.000016% |
| **當前價格** | ✅ | BTC_USDT: $63,749.27 |
| **K線數據** | ⚠️ | 端點未在規格書的公開 API 部分明確列出 |

---

## 📊 派網 API 規格書核心信息

### 基礎信息
```
Base URL (REST): https://api.pionex.com
Base URL (WebSocket):
  - 公開市場數據: wss://ws.pionex.com/wsPub
  - 用戶數據 (認證): wss://ws.pionex.com/wsUA

Rate Limits: 100 請求/10 秒/IP
Response Format: {"result": true/false, "data": {...}, "msg": "error message"}
```

### 已實現的公開端點

#### 1️⃣ 獲取交易對信息
```
GET /api/v1/common/symbols
參數：無
響應：所有交易對的詳細信息（baseCurrency, quoteCurrency, precision 等）
```

#### 2️⃣ 獲取訂單簿
```
GET /api/v1/market/depth
參數：
  - symbol: 交易對（BTC_USDT 格式）
  - limit: 深度層級（預設 20）

響應格式：
{
  "result": true,
  "data": {
    "bids": [["96500.50", "0.2514"], ...],
    "asks": [["96502.00", "0.0850"], ...]
  }
}
```

#### 3️⃣ K線端點狀態
```
端點：GET /api/v1/market/klines
狀態：❌ 公開 API 規格書中未明確列出此端點

替代方案：
1. 使用 WebSocket /wsPub 訂閱市場數據
2. 聯繫派網技術支援確認完整的 API 文檔
3. 使用派網官方 SDK（如果有）
```

---

## 🔐 派網認證模式（供後續使用）

如需使用私有 API（交易、帳戶查詢等），需要：

### 認證頭部要求
```
Header: PIONEX-KEY = Your API Key
Header: PIONEX-SIGNATURE = HMAC-SHA256 簽名 (Hex encoded)

簽名算法：
GET    請求: GET + PATH + ? + 排序後的查詢參數（含 timestamp）
POST   請求: POST + PATH + ? + timestamp=xxxx + JSON Body
DELETE 請求: DELETE + PATH + ? + timestamp=xxxx + JSON Body
```

### 已支援的私有端點（預留）
- `/api/v1/account/balances` - 獲取帳戶余額
- `/api/v1/trade/order` - 下單
- `/api/v1/bot/bots` - 獲取機器人列表
- `/api/v1/bot/grid` - 建立網格交易機器人
- `/api/v1/bot/stop` - 停止機器人

---

## 💻 代碼實現現狀

### 已完成的類和方法

```python
# freqtrade/exchange/pionex_adapter_v2.py

class PionexPublicAPI:
    ✅ get_symbols()              # 獲取交易對列表
    ✅ get_order_book()           # 獲取訂單簿
    ✅ get_bid_ask_spread()       # 計算買賣價差
    ✅ get_ticker()               # 獲取行情數據
    ✅ get_current_price()        # 獲取當前價格
    ✅ get_24h_volume()           # 獲取 24h 成交量
    ⚠️ get_klines()              # K線 (端點未確認)

class MarketDataAggregator:
    ✅ get_klines_unified()       # 統一 K線接口
    ✅ get_bid_ask_spread()       # 統一價差接口
    ✅ get_current_price()        # 統一價格接口
```

### 可用的便利函式

```python
from freqtrade.exchange.pionex_adapter_v2 import (
    PionexPublicAPI,
    test_pionex_api
)

# 單獨使用派網
symbols = PionexPublicAPI.get_symbols()
orderbook = PionexPublicAPI.get_order_book("BTC_USDT")
spread = PionexPublicAPI.get_bid_ask_spread("BTC_USDT")
price = PionexPublicAPI.get_current_price("BTC_USDT")

# 運行連接測試
test_pionex_api()
```

---

## 🧪 測試結果（2026-06-05）

### 連接測試輸出
```
======================================================================
🟠 派網 (Pionex) API 連接測試
======================================================================

1️⃣  獲取交易對信息...
   ✅ 成功獲取 381 個交易對
     - AAPLX_USDT: SPOT
     - AAVE_ETH: SPOT
     - AAVE_USDT: SPOT
     - ACE_USDT: SPOT
     - ACH_USDT: SPOT

2️⃣  獲取 BTC_USDT 15m K線...
   ❌ 獲取失敗（端點未在規格書公開部分列出）

3️⃣  獲取 BTC_USDT 訂單簿...
   ✅ 成功獲取訂單簿
     最優買價: 63749.27
     最優賣價: 63749.28

4️⃣  計算買賣價差...
   ✅ BTC_USDT 買賣價差: 0.000016%

5️⃣  獲取當前價格...
   ✅ BTC_USDT 當前價格: $63,749.27

======================================================================
✅ 派網 API 測試完成
======================================================================
```

---

## 📌 K線數據獲取方案

由於派網公開 REST API 規格書未明確列出 K線端點，提供以下替代方案：

### 方案 1️⃣：使用 WebSocket (推薦)
```
連接：wss://ws.pionex.com/wsPub

訂閱K線：
{
  "cmd": "req",
  "topic": "market.kline",
  "symbol": "BTC_USDT",
  "params": {
    "interval": "15m"
  }
}

優點：實時更新，低延遲
缺點：需要 WebSocket 連接和消息處理
```

### 方案 2️⃣：聯繫派網技術支援
```
確認以下信息：
1. K線公開 API 端點 (REST)
2. 支援的時間框架格式
3. 響應數據結構
4. Rate limits 限制

聯繫：
- 官網: https://www.pionex.com
- 文檔: https://www.pionex.com/docs/api-docs
```

### 方案 3️⃣：使用幣安 K線（備選）
```
由於派網和幣安的 BTC_USDT 價格同步，
可暫時使用幣安的 K線數據進行測試：

from freqtrade.exchange.public_api_client import BinancePublicAPI

klines = BinancePublicAPI.get_klines("BTCUSDT", "15m", limit=100)
```

---

## 🚀 立即可用的功能

### 1. 派網流動性檢查
```python
from freqtrade.exchange.pionex_adapter_v2 import PionexPublicAPI

# 檢查交易對是否存在
symbols = PionexPublicAPI.get_symbols()
btc_usdt = next((s for s in symbols if s['symbol'] == 'BTC_USDT'), None)

# 檢查買賣價差
spread = PionexPublicAPI.get_bid_ask_spread("BTCUSDT")
if spread and spread < 0.1:  # 價差 < 0.1%
    print("✅ 流動性充足，可以交易")
```

### 2. 派網訂單簿監控
```python
# 監控派網訂單簿深度
orderbook = PionexPublicAPI.get_order_book("BTC_USDT", limit=20)

bid = float(orderbook['bids'][0][0])
ask = float(orderbook['asks'][0][0])
mid_price = (bid + ask) / 2

print(f"派網 BTC_USDT: ${mid_price:,.2f}")
```

### 3. 多交易所價格對比
```python
from freqtrade.exchange.public_api_client import BinancePublicAPI
from freqtrade.exchange.pionex_adapter_v2 import PionexPublicAPI

binance_price = BinancePublicAPI.get_ticker("BTCUSDT")['lastPrice']
pionex_price = PionexPublicAPI.get_current_price("BTCUSDT")

print(f"幣安: ${binance_price}")
print(f"派網: ${pionex_price}")
print(f"價差: ${abs(binance_price - pionex_price):.2f}")
```

---

## 📋 後續步驟

### 優先級 1（立即）
- ✅ 驗證派網公開 API（已完成）
- ⏳ 聯繫派網技術支援，確認 K線 REST API 端點

### 優先級 2（本週）
- 實現 WebSocket K線 訂閱（如 REST 不可用）
- 集成派網訂單簿監控到實時機器人
- 多交易所流動性對比

### 優先級 3（本月）
- 實現派網交易下單（POST /api/v1/trade/order）
- 實現派網網格機器人創建（POST /api/v1/bot/grid）
- 帳戶余額監控（GET /api/v1/account/balances）

---

## 🔄 推薦架構

### 當前狀態（已實現）
```
實時監控機器人
├─ 幣安 K線數據 ✅
│  ├─ 15m、4h、1d 多時間框架
│  └─ ADX、ATR 等指標計算
│
├─ 派網流動性檢查 ✅
│  ├─ 訂單簿深度
│  ├─ 買賣價差
│  └─ 當前價格
│
└─ 進場訊號生成 ✅
   ├─ Module A（趨勢）
   └─ Module B（網格）
```

### 完整狀態（待補充）
```
新增：派網 K線數據
├─ 方案 1: WebSocket 實時訂閱
├─ 方案 2: REST API（確認端點後）
└─ 方案 3: 備用幣安 K線
```

---

## 📞 技術聯繫

**派網官方資源**
- 官網：https://www.pionex.com
- API 文檔：https://www.pionex.com/docs/api-docs
- 社群：派網官方論壇或 Discord

**建議查詢信息**
1. 完整的公開 API 端點列表（包括 K線）
2. K線請求的最小粒度和限制
3. 是否支援 WebSocket K線 訂閱
4. 歷史數據查詢的方式

---

## 💡 備註

- 派網的公開 API 規格書可能不完整，建議直接聯繫技術支援
- 目前已實現的功能足以進行流動性檢查和價格監控
- K線數據可暫時使用幣安公開 API（BTC_USDT 價格同步）
- 未來可擴展為完整的派網交易機器人

---

**✅ 派網 API 集成状態：公開端點已可用**  
**⏳ 待完成：K線端點確認**  
**🎯 優先級：中等（可暫用幣安數據替代）**
