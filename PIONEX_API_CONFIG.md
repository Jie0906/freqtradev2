# 派網 API 配置指南

**官方文檔**: https://www.pionex.com/docs/api-docs

## 待驗證的信息

根據派網官方文檔，請在此記錄以下信息，然後更新 `pionex_adapter_v2.py`：

### 1. 基礎信息

| 項目 | 值 | 備註 |
|------|-----|------|
| **API Base URL** | `https://api.pionex.com` | 待驗證 |
| **API 版本** | v1 或 v2 | 根據文檔 |
| **認證方式** | 無（公開 API） | 無需 API Key |

### 2. K線端點

```
路徑: ______________________  (例: /api/v1/market/klines)
HTTP 方法: GET
參數:
  - symbol: ________________  (格式: BTC_USDT? BTCUSDT? BTC-USDT?)
  - interval: ________________ (格式: 15m? MIN_15? m15?)
  - limit: 100
  - startTime: (可選，毫秒還是秒?)
  - endTime: (可選)

響應格式:
{
  "result": __________,
  "code": __________,
  "data": [
    {
      "time": __________ (毫秒還是秒?),
      "open": __________,
      "high": __________,
      "low": __________,
      "close": __________,
      "volume": __________
    }
  ]
}
```

### 3. Ticker 端點（24h 行情）

```
路徑: ______________________
HTTP 方法: GET
參數:
  - symbol: ________________

響應格式示例:
{
  ...字段名稱...
}
```

### 4. 訂單簿端點

```
路徑: ______________________
HTTP 方法: GET
參數:
  - symbol: ________________
  - limit: (買賣深度)

響應格式示例:
{
  "bids": [...],
  "asks": [...]
}
```

### 5. Symbol 格式轉換表

根據派網文檔，填入格式轉換規則：

```python
SYMBOL_MAPPING = {
    "BTCUSDT": "你查到的格式",
    "ETHUSDT": "你查到的格式",
    # 更多交易對...
}
```

### 6. Interval 格式轉換表

根據派網文檔，填入時間框架轉換規則：

```python
INTERVAL_MAPPING = {
    "1m": "派網格式",
    "5m": "派網格式",
    "15m": "派網格式",
    "30m": "派網格式",
    "1h": "派網格式",
    "4h": "派網格式",
    "1d": "派網格式",
}
```

---

## 測試步驟

### 第一步：在終端測試原始 API

```bash
# 測試 K線端點
curl "https://api.pionex.com/api/v1/market/klines?symbol=BTCUSDT&interval=15m&limit=5" \
  | python3 -m json.tool

# 測試 Ticker 端點
curl "https://api.pionex.com/api/v1/market/ticker?symbol=BTCUSDT" \
  | python3 -m json.tool

# 測試訂單簿端點
curl "https://api.pionex.com/api/v1/market/depth?symbol=BTCUSDT&limit=5" \
  | python3 -m json.tool
```

### 第二步：根據實際響應調整配置

記錄下實際的：
- 響應狀態碼和格式
- 字段名稱
- 數據類型（如時間戳是毫秒還是秒）
- Symbol 和 Interval 的正確格式

### 第三步：更新代碼

編輯 `freqtrade/exchange/pionex_adapter_v2.py`，根據你記錄的信息：

1. 更新 `KLINES_ENDPOINT` 等常數
2. 修改 `convert_symbol()` 和 `convert_interval()` 方法
3. 調整 `get_klines()` 等方法中的響應解析邏輯

### 第四步：測試運行

```bash
python3 freqtrade/exchange/pionex_adapter_v2.py
```

---

## 已驗證的 API（幣安）

✅ **幣安公開 API** 已完全驗證並工作正常：

```
Base URL: https://api.binance.com/api/v3
K線端點: /klines
Symbol 格式: BTCUSDT
Interval 格式: 15m, 4h, 1d
```

示例：
```bash
curl "https://api.binance.com/api/v3/klines?symbol=BTCUSDT&interval=15m&limit=5" \
  | python3 -m json.tool
```

即使派網 API 有問題，幣安的数据已经可用于实时监控。

---

## 聯繫派網技術支援

如果文檔不夠清楚，可以聯繫派網：
- 官網: https://www.pionex.com
- API 文檔: https://www.pionex.com/docs/api-docs
- 技術論壇 / 社群
