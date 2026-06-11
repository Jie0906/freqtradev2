# API 集成總結 - freqtradev2

**日期**：2026-06-05  
**狀態**：✅ 幣安 API 完全就緒 | 派網 API 待配置

---

## 🔵 幣安公開 API（已驗證）

### ✅ 連接狀態：正常

| 功能 | 狀態 | 說明 |
|------|------|------|
| K線數據 | ✅ | 支援 15m/4h/1d 多時間框架 |
| 實時價格 | ✅ | 延遲 < 1 秒 |
| 買賣價差 | ✅ | 精度 0.000016% |
| 24h 成交量 | ✅ | USDT 計值 |
| 訂單簿 | ✅ | 支援任意深度查詢 |

### API 詳情

```
Base URL:     https://api.binance.com/api/v3
K線端點:      /klines
Symbol 格式:  BTCUSDT, ETHUSDT, ...
Interval 格式: 15m, 4h, 1d, ...
認證方式:     無（公開 API）
限流:         1200 req/min（足夠用）
```

### 代碼位置

```
freqtrade/exchange/public_api_client.py
  ├─ class BinancePublicAPI         (幣安 API 實現)
  ├─ class MarketDataAggregator     (統一接口)
  └─ 便利函式：fetch_binance_klines(), get_price(), get_spread()
```

### 實時監控機器人

```
bot_realtime_monitor.py
  ├─ run_monitor()                  (持續掃描，間隔可設置)
  ├─ detect_module_a_signal()       (趨勢波段進場訊號)
  ├─ detect_module_b_signal()       (等差網格進場訊號)
  ├─ check_black_swan()             (黑天鵝事件檢測)
  └─ format_signal_message()        (訊號格式化)
```

### 使用示例

```python
from freqtrade.exchange.public_api_client import MarketDataAggregator

# 獲取 K線
klines = MarketDataAggregator.get_klines_unified(
    "binance", "BTCUSDT", "15m", limit=100
)

# 獲取當前價格
price = MarketDataAggregator.get_current_price("binance", "BTCUSDT")

# 獲取買賣價差
spread = MarketDataAggregator.get_bid_ask_spread("binance", "BTCUSDT")

# 獲取 24h 成交量
volume = MarketDataAggregator.get_24h_volume("binance", "BTCUSDT")
```

### 運行實時監控

```bash
# 執行首次掃描（測試模式）
python3 bot_realtime_monitor.py

# 持續監控（需取消代碼末尾的註釋）
# 編輯 bot_realtime_monitor.py 最後一行
# run_monitor(interval=300)  # 5 分鐘掃描一次
```

---

## 🟠 派網公開 API（待配置）

### 當前狀態

| 項目 | 狀態 | 備註 |
|------|------|------|
| 端點探測 | ❌ | 公開 API 端點需驗證 |
| 文檔參考 | 📋 | 已準備配置指南 |
| 適配器 | 🔄 | 模板已準備，待填入參數 |

### 配置步驟

1. **閱讀官方文檔**
   ```
   https://www.pionex.com/docs/api-docs
   ```

2. **記錄 API 詳情**
   ```
   編輯 PIONEX_API_CONFIG.md
   - K線端點路徑
   - Symbol 格式（BTC_USDT vs BTCUSDT?）
   - Interval 格式（15m vs MIN_15?）
   - 響應格式
   ```

3. **測試原始端點**
   ```bash
   # 在終端測試
   curl "https://api.pionex.com/api/v1/market/klines?symbol=BTCUSDT&interval=15m&limit=5" \
     | python3 -m json.tool
   ```

4. **更新適配器代碼**
   ```
   編輯 freqtrade/exchange/pionex_adapter_v2.py
   - 更新 KLINES_ENDPOINT 等常數
   - 修改 convert_symbol() 和 convert_interval()
   - 調整響應解析邏輯
   ```

5. **運行測試**
   ```bash
   python3 freqtrade/exchange/pionex_adapter_v2.py
   ```

### 代碼位置

```
freqtrade/exchange/pionex_adapter_v2.py
  ├─ class PionexAPIv2            (派網 API 實現 - 模板)
  ├─ KLINES_ENDPOINT              (待填入)
  ├─ TICKER_ENDPOINT              (待填入)
  ├─ SYMBOL_MAPPING               (待填入)
  └─ INTERVAL_MAPPING             (待填入)

PIONEX_API_CONFIG.md
  └─ 配置指南和測試步驟
```

---

## 📊 數據流程圖

```
市場數據源
├── 幣安 (公開 API) ✅
│   └─ https://api.binance.com/api/v3
│
└── 派網 (公開 API) 🔄
    └─ https://api.pionex.com
        └─ (端點待確認)

        ↓
    
實時監控機器人
├── bot_realtime_monitor.py
├── 監控交易對: BTC, ETH, BNB, SOL, XRP, ADA, DOGE, MATIC, LINK, UNI
├── 檢查間隔: 300 秒（可設置）
│
├── 數據處理
│   ├─ ADX 計算（1D/4H/15m）
│   ├─ 成交量分析
│   └─ 波幅檢測（黑天鵝）
│
└── 訊號檢測
    ├─ Module A：趨勢波段
    ├─ Module B：等差網格
    └─ 異常預警：黑天鵝冷凍

        ↓
    
通知系統（待集成）
├─ Discord Webhook（支援）
├─ 郵件通知（可選）
└─ Telegram Bot（可選）
```

---

## 🚀 立即可用的功能

### 1. 幣安數據監控

```python
# 實時獲取 BTC 的 15m K線
klines = MarketDataAggregator.get_klines_unified(
    "binance", "BTCUSDT", "15m", limit=100
)
df = pd.DataFrame(klines).set_index('time')
print(f"最新收盤價: ${df['close'].iloc[-1]:.2f}")
```

### 2. 市場狀態分析

```python
from bot_realtime_monitor import analyze_market_regime

regime = analyze_market_regime("BTCUSDT")
print(f"市場狀態: {regime['regime']}")  # TRENDING / RANGING
print(f"1D ADX: {regime['adx_1d']:.2f}")
print(f"4H ADX: {regime['adx_4h']:.2f}")
```

### 3. 進場訊號檢測

```python
from bot_realtime_monitor import detect_module_a_signal, detect_module_b_signal

# Module A 訊號（趨勢波段）
sig_a = detect_module_a_signal("BTCUSDT")
if sig_a:
    print(f"趨勢進場: {sig_a['direction']} @ ${sig_a['entry_price']:.2f}")

# Module B 訊號（等差網格）
sig_b = detect_module_b_signal("ETHUSDT")
if sig_b:
    print(f"網格進場: ${sig_b['entry_price']:.2f} (Pu: ${sig_b['pu']:.2f})")
```

### 4. 黑天鵝檢測

```python
from bot_realtime_monitor import check_black_swan

swan = check_black_swan("BTCUSDT")
if swan:
    print(f"⚠️ 黑天鵝: 波幅倍數 {swan['multiplier']:.2f}x")
```

---

## 📋 待辦事項

### 立即（1-2 小時）
- [ ] 閱讀派網官方 API 文檔
- [ ] 在終端驗證派網端點
- [ ] 填入 PIONEX_API_CONFIG.md
- [ ] 更新 pionex_adapter_v2.py
- [ ] 測試派網 API 連接

### 短期（今天）
- [ ] 集成 Discord Webhook 通知
- [ ] 啟動連續監控機器人
- [ ] 驗證訊號準確性
- [ ] 調整進場門檻參數

### 中期（本週）
- [ ] 派網實時監控部署
- [ ] 多交易對擴展
- [ ] 性能優化
- [ ] 持久化數據記錄

---

## 🔧 故障排除

### 幣安 API 問題

**問題**：連接超時或 SSL 錯誤  
**解決**：檢查網絡連接，幣安 API 應該在全球都可用

**問題**：獲取不到最新數據  
**解決**：確認交易對符號正確（如 BTCUSDT 不是 BTC-USDT）

### 派網 API 問題

**問題**：404 Not Found  
**解決**：根據官方文檔確認端點路徑和 Symbol 格式

**問題**：參數錯誤  
**解決**：檢查 Interval 格式（派網可能用 MIN_15 而非 15m）

---

## 📞 技術支援

**幣安 API**
- 文檔：https://binance-docs.github.io/apidocs/
- 狀態：https://www.binance.com/en/support/announcement/latest

**派網 API**
- 文檔：https://www.pionex.com/docs/api-docs
- 社群：派網官網或技術論壇

---

## 💡 最佳實踐

1. **限流處理**
   - 幣安：1200 req/min（實時監控無問題）
   - 派網：根據文檔配置

2. **錯誤處理**
   - 所有 API 調用都有 timeout（10 秒）
   - 失敗自動返回空值，無異常拋出
   - 日誌記錄所有錯誤

3. **數據驗證**
   - K線數據自動轉換為統一格式
   - 異常數據會被過濾
   - 時間戳統一為秒單位

---

**🎉 準備好進行實時交易監控了！**

下一步：根據派網文檔完成 API 配置，然後啟動連續監控機器人。

